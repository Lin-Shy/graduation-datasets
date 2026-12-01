from __future__ import annotations
import argparse
import json
from pathlib import Path
from .task_loader import ROOT,task,tasks,dump,load
from .split_audit import audit_splits
from .source_audit import audit_sources
from .scoring import evaluate,aggregate,reference_gate
from .staging import stage,detect_private_inputs
from .reporting import report


def main(argv=None):
    parser=argparse.ArgumentParser(description='Independent BlastFoam-Agent-Bench evaluator')
    parser.add_argument('--root',type=Path,default=ROOT)
    sub=parser.add_subparsers(dest='command',required=True)
    for name in ('audit','report'):
        p=sub.add_parser(name);p.add_argument('--output',type=Path);p.add_argument('--require-ready',action='store_true')
    p=sub.add_parser('score');p.add_argument('--task',required=True);p.add_argument('--case',required=True,type=Path);p.add_argument('--evidence',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    p=sub.add_parser('stage');p.add_argument('--task',required=True);p.add_argument('--destination',required=True,type=Path);p.add_argument('--receipt',required=True,type=Path)
    p=sub.add_parser('leak-check');p.add_argument('directory',type=Path)
    p=sub.add_parser('aggregate');p.add_argument('scores',nargs='+',type=Path);p.add_argument('--output',required=True,type=Path)
    p=sub.add_parser('collect-run');p.add_argument('--task',required=True);p.add_argument('--case',required=True,type=Path);p.add_argument('--evidence',required=True,type=Path);p.add_argument('--plan',required=True,type=Path);p.add_argument('--initial-receipt',required=True,type=Path)
    args=parser.parse_args(argv);root=args.root.resolve()
    try:
        if args.command in {'audit','report'}:
            result=report(root) if args.command=='report' else {'split_audit':audit_splits(root),'source_audit':audit_sources(root),'ready':sum(not reference_gate(t,root) for t in tasks(root))}
            if args.output:dump(args.output,result)
            print(json.dumps(result,ensure_ascii=False,indent=2))
            return 0 if result['split_audit']['passed'] and result['source_audit']['passed'] and (not args.require_ready or result['ready']==30) else 2
        if args.command=='score':
            result=evaluate(task(args.task,root),args.case,args.evidence,root);dump(args.output,result)
            print(json.dumps({'task':args.task,'evaluability':result['evaluability'],'strict_pass':result['strict_pass']}))
            return 0 if result['strict_pass'] else 2
        if args.command=='stage':
            if args.receipt.resolve().is_relative_to(args.destination.resolve()):raise ValueError('receipt_must_remain_private')
            result=stage(task(args.task,root),args.destination,root);dump(args.receipt,result)
        elif args.command=='leak-check':
            result={'private_files':detect_private_inputs(args.directory,root)}
            print(json.dumps(result));return 2 if result['private_files'] else 0
        elif args.command=='aggregate':
            result=aggregate([load(p) for p in args.scores]);dump(args.output,result)
        elif args.command=='collect-run':
            from .collect_evidence import run
            t=task(args.task,root);errors=reference_gate(t,root)
            if errors:raise ValueError('task_not_ready:'+','.join(errors))
            result=run(args.case,args.evidence,t['id'],root/t['private_contract'],load(args.plan),load(args.initial_receipt)['initial_input_sha256'])
        return 0
    except (ValueError,OSError,KeyError,TypeError) as error:
        print(json.dumps({'error':str(error)},ensure_ascii=False));return 2


if __name__=='__main__':raise SystemExit(main())

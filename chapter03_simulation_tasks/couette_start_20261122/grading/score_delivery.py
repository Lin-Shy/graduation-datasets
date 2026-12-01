"""Score sealed delivery using independently retained operator and review evidence."""
import argparse
import json
from pathlib import Path
import grade


def main():
    parser=argparse.ArgumentParser()
    for name in ('submission','archive','registered','receipt','review','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    inputs={name:getattr(args,name) for name in ('submission','archive','registered','receipt','review')}
    result={'evidence_sha256':{n:grade.digest(p.read_bytes()) for n,p in inputs.items()},
            'complete_delivery_pass':False,'denominator':1}
    try:
        result.update(grade.delivery_audit(args.submission,args.archive,
            json.loads(args.registered.read_bytes()),json.loads(args.receipt.read_bytes()),json.loads(args.review.read_bytes())))
    except (AssertionError,KeyError,ValueError) as exc:
        result['failure_type']=type(exc).__name__
        result['detail']=str(exc)
    raw=json.dumps(result,indent=2).encode()
    if args.output.exists():assert args.output.read_bytes()==raw
    else:args.output.write_bytes(raw)
    print(json.dumps(result))
    raise SystemExit(0 if result['complete_delivery_pass'] else 1)


if __name__=='__main__':main()

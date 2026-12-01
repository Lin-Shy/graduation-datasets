"""Create immutable repeat/refinement inputs; does not alter active references."""
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.build_gold_cases import build


def prepare():
    out=ROOT/'references/construction/20261022-checks';out.mkdir(exist_ok=True)
    for tid in ('A10','A01'):
        source=ROOT/'references/construction/20261022-v1'/tid
        target=out/(tid+'-repeat')
        if not target.exists():
            shutil.copytree(source,target)
            record=load(source.parent/(tid+'-build.json'))
            for row in record['input_files']:
                assert sha256(target/row['path'])==row['sha256']
            record['check_type']='identical_input_repeat';record['compares_to']='20261022-v1/'+tid
            dump(out/(target.name+'-build.json'),record)
        target=out/(tid+'-fine')
        if not target.exists():
            record=build(target,tid,True)
            record['check_type']='factor_two_spatial_refinement';record['compares_to']='20261022-v1/'+tid
            record['acceptance']='diagnostic only; thresholds not fitted after observing results'
            dump(out/(target.name+'-build.json'),record)
    for name in ('run_reference.py','dispatch_reference.py'):shutil.copyfile(ROOT/'tools'/name,out/name)
    return out


if __name__=='__main__':print(prepare())

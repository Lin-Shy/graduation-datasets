"""Beyer fixed overlapping groups: never pool alternative height interpretations."""
import argparse,csv,importlib.util,json
from pathlib import Path
core_path=Path(__file__).with_name('score_reference_core_snapshot.py')
loader=importlib.util.spec_from_file_location('beyer_fixed_core',core_path)
core=importlib.util.module_from_spec(loader);loader.loader.exec_module(core)
def analyze(package,case):
 result=core.analyze(package,case)
 assert len(result['required_sensors'])==19 and result['fixed_APE_denominator']==43
 assert {k:sum(r['trial']==k for r in result['rows'])for k in result['per_trial_MAPE_percent']}=={'all17_figure_height':17,'all17_table_height':17,'ground9':9}
 result['pooled_MAPE_percent']=None
 result['pooled_MAPE_not_defined_reason']='Overlapping9/17/17 groups and alternative source-height interpretations are reported separately, never pooled or selected by error.'
 result['unique_published_reference_count']=17
 return result
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--package',type=Path,required=True);parser.add_argument('--case',type=Path,required=True);args=parser.parse_args()
 result=analyze(args.package,args.case);out=args.package/'diagnostics';out.mkdir(exist_ok=True)
 (out/'peak_comparison.json').write_text(json.dumps(result,indent=2)+'\n')
 with (out/'peak_comparison.csv').open('w',newline='',encoding='utf-8-sig')as f:
  writer=csv.DictWriter(f,fieldnames=list(result['rows'][0]));writer.writeheader();writer.writerows(result['rows'])
 print(json.dumps({'status':result['status'],'per_group_MAPE_percent':result['per_trial_MAPE_percent'],'pooled_MAPE_percent':None}))

"""One-time curation of the specification's 30 candidates; not a Gold generator.

Refuses to overwrite task manifests. Edit curated manifests directly thereafter.
All physical numbers remain null until supported by evidence.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256

COMMIT='4e6ee07a0c1fc4629ee7206804f4f1fe802ec64c'
DEV={'B03-1','B03-2','B07-1','B07-2','A01','A04'}
PARENTS=[
 ('B01','自由场单爆源','free-field','freeField',['open_field'],['改变爆源区域尺度','改变爆源空间位置并更新观测测点'],'官方 freeField 含 ground wall 和两个 symmetry 边界，不是无地面自由场；必须派生并验证真正自由场母案例。'),
 ('B02','近地面空气爆炸','free-field','freeField',['ground_reflection'],['改变爆源离地高度','改变爆源相对地面和测点的位置关系'],'需验证离地爆源与地面反射条件，冻结两个变体目标及探针。'),
 ('B03','双装药多相爆轰','two-charge','twoChargeDetonation',['multi_charge'],['改变两个装药区的几何相对关系','改变第二装药激活或起爆模型目标配置'],'需完整母案例运行、两个变化工况和跨文件起爆模型核对。'),
 ('B04','竖直防护墙后爆炸载荷','beyer-wall',None,['barrier'],['改变防护墙高度','改变爆源与墙体相对距离'],'锁定版无 blastWall 教程；需依据 Beyer 原报告恢复同类型母案例，不改变物理覆盖。'),
 ('B05','单体建筑外部爆炸','building-tutorial','building3D',['building_external'],['改变建筑高度','改变建筑与爆源相对位置'],'目录包含 L_Wall.stl；需独立核实几何是否满足单体建筑目标及完整运行。'),
 ('B06','建筑群外部爆炸','building-tutorial','building3DWorkshop',['multi_building','building_external'],['改变建筑间距','改变建筑布局与对应观测要求'],'Workshop 存在不等于建筑群已验证；需构建多建筑母案例并核对独立性。'),
 ('B07','ERDC 内部空气爆炸','erdc',None,['internal_blast'],['改变内部爆源位置','改变内部通道或开口几何参数'],'锁定版无 expValidation；internalDetonation 不能自动认定 ERDC 同工况，需恢复报告匹配案例。'),
 ('B08','城市直街爆炸','fouchier-urban',None,['street_canyon'],['改变街道宽度','改变两侧建筑高度'],'缺直街母案例与原始工况几何；派生变体只能使用自身 Gold。'),
 ('B09','通风受限房间爆炸','self-vented-room',None,['internal_blast','venting'],['改变通风开口面积','改变室内爆源位置'],'需自建可运行母案例并冻结内部、开口、外部测点，实验来源明确 unavailable。'),
 ('B10','双防护墙爆炸','beyer-wall',None,['barrier','ground_reflection'],['改变两墙间距','改变爆源相对双墙位置'],'需依据防护墙资料派生双墙母案例并验证二次反射时间窗。'),
]
ADVANCED=[
 ('A01','双箱体或双建筑障碍物爆炸','self-double-obstacle',['multi_building','barrier'],'self-designed','Gold-only；需独立设计并验证几何和目标工况。'),
 ('A02','半圆柱障碍物冲击波反射与绕射','gavart-hemicylinder',['curved_obstacle'],'gavart','论文两尺度条件须选择其一；原始波形未取得，禁止以图代原始数据。'),
 ('A03','半受限钢筒内部爆炸','kristoffersen-cylinder',['internal_blast','venting'],'mendeley','已选择 Di200mm/series1 四次重复试验；测点映射、基准压强、触发与有效窗口待核验。'),
 ('A04','直角建筑转角后方爆炸载荷','gajewski-corner',['building_external','barrier'],'gajewski','需选择一个固定实验工况并转录表格；原始传感器文件未取得。'),
 ('A05','1:5 缩尺城市十字路口爆炸','johansson-intersection',['junction','multi_building'],'johansson','作者机构页面确认 25 测点；缺全文、几何及可分发数值数据。'),
 ('A06','1:200 缩尺 T 型街口爆炸','fouchier-urban',['junction','street_canyon'],'fouchier','DOI 元数据已核对；全文、工况、测点及定量数据未验证。'),
 ('A07','1:50 缩尺复杂城市街区爆炸','brittle-city',['complex_cityscape'],'brittle','原论文获取被拒；题名、学位类型与单位不得依据冲突的二手引文定案。'),
 ('A08','RECONASS 全尺度建筑外部爆炸','reconass-fullscale',['full_scale','building_external'],'reconass','官方说明不是可下载完整 case；缺几何和原始压力记录。'),
 ('A09','两层坡屋顶建筑爆炸载荷','xiao-gable',['full_scale','building_external'],'xiao','只评价刚性壁面爆炸流场载荷；全文、33 测点细节与原始文件待核验。'),
 ('A10','地下双腔室连通通道爆炸','self-underground-chambers',['internal_blast','venting'],'self-designed','Gold-only；需设计并验证双腔室与连通通道，禁止虚构实验。'),
]


def main():
    if list((ROOT/'tasks').glob('*/task.yaml')):raise SystemExit('task manifests already exist; refusing overwrite')
    corpus=ROOT.parents[2]/'raw-corpus/blastfoam/blastFoam_tutorials/blastFoam'
    # ROOT = chapter03_simulation_tasks/benchmark; corpus belongs to graduation-datasets.
    corpus=ROOT.parents[1]/'raw-corpus/blastfoam/blastFoam_tutorials/blastFoam'
    snapshots={}
    for name in ('freeField','twoChargeDetonation','building3D','building3DWorkshop'):
        source=corpus/name
        destination=ROOT/'parent_cases/snapshots'/name
        shutil.copytree(source,destination)
        files=[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p),'size_bytes':p.stat().st_size} for p in sorted(destination.rglob('*')) if p.is_file()]
        snapshots[name]=files
    all_tasks=[]
    for pid,title,family,upstream,tags,variants,issue in PARENTS:
        files=snapshots.get(upstream,[])
        source_ids=['blastfoam']
        if pid in {'B04','B10'}:source_ids+=['beyer']
        if pid=='B07':source_ids+=['erdc','joachim']
        if pid=='B08':source_ids+=['fouchier']
        if pid=='B09':source_ids=['self-designed']
        parent={'id':pid,'name':title,'upstream_directory':('tutorials/blastFoam/'+upstream) if upstream else None,
                'source_commit':COMMIT if upstream else None,'snapshot':'parent_cases/snapshots/'+upstream if upstream else None,
                'files':files,'runnable_verified':False,'physical_semantics_verified':False,'status':'blocked','unresolved':[issue],
                'source_refs':source_ids,'source_family_id':family,
                'alternative_candidate':{'type':'same_coverage_derived_parent','description':issue,'adopted':False}}
        dump(ROOT/f'parent_cases/{pid}/reference.yaml',parent)
        for j,change in enumerate(variants,1):
            t=make_task(f'{pid}-{j}',title+'：'+change,'basic',family,tags,source_ids,issue)
            t['parent_case_id']=pid;t['agent_input']['initial_case_manifest']=f'parent_cases/{pid}/reference.yaml'
            t['agent_input']['instruction_zh']=f'在提供的已验证 {title} 母案例副本中，{change}。按冻结的目标工况更新相关配置和网格，真实执行 blastFoam，交付压力时程、峰值和到达时间及最终场；不得修改其他指定物理条件。当前候选的精确参数尚未核验，禁止直接作为正式题面执行。'
            t['change_dimensions']=['source','geometry','mesh','probe/postprocess']
            t['asset_hashes']=[f['sha256'] for f in files if f['path'].endswith('.stl')]
            t['provenance']['source_commit']=COMMIT if upstream else None
            all_tasks.append(t)
    for tid,title,family,tags,source,issue in ADVANCED:
        t=make_task(tid,title,'advanced',family,tags,[source],issue)
        t['agent_input']['instruction_zh']=f'从空白 case 目录建立{title}的完整 blastFoam 数值仿真。根据允许提供的物理与几何资料自行创建场、物性、边界、网格和控制配置，完成求解与指定测点后处理。默认 docs_only，不复制教程工程。当前候选尚缺冻结工况，不得推测参数执行正式评测。'
        t['change_dimensions']=['source','geometry','mesh','boundary','materials','time_controls','probe/postprocess']
        if tid=='A03':
            t['experiment_id']='mendeley-zv7y78twd9-v2-Di200-series1'
            t['reference']['experiment_refs']=['references/experiments/mendeley-zv7y78twd9-v2/experiment_metadata.yaml']
            t['reference']['experimental_available_form']='raw_timeseries'
        elif tid in {'A02','A04'}:t['reference']['experimental_available_form']='published_figures_not_extracted'
        else:t['reference']['experimental_available_form']='unavailable' if source=='self-designed' else 'unverified'
        all_tasks.append(t)
    for t in all_tasks:
        dump(ROOT/f"tasks/{t['id']}/task.yaml",t)
        dump(ROOT/t['private_contract'],{'task_id':t['id'],'frozen':False,'condition_id':t['experiment_id'],
             'required_files':['system/controlDict','system/fvSchemes','system/fvSolution','constant/phaseProperties'],
             'configuration_assertions':[],'geometry_assertions':[],'required_fields':['p','rho','U'],
             'minimum_physical_end_time_s':None,'probes':[],'comparisons':[],'field_bounds':[],
             'resources':None,'coordinate_system':None,'pressure_definition':None,'initial_input_sha256':None,
             'threshold_policy':'per-task evidence and sensitivity review; no universal 10 percent default'})
        dump(ROOT/t['reference']['gold_manifest'],{'task_id':t['id'],'status':'pending_gold','files':[],'series':[],
            'condition_id':t['experiment_id'],'solver_commit':None,'environment':None,'run_evidence':None,
            'human_review':None,'sensitivity_review':None,'self_score':None,'negative_controls':None,'repeatability':None,
            'experiments':[],'unresolved':t['unresolved']})
    for split in ('dev','test'):
        path=ROOT/f'splits/{split}.txt';path.parent.mkdir(exist_ok=True)
        path.write_text('\n'.join(sorted(t['id'] for t in all_tasks if t['split']==split))+'\n',encoding='utf8')
    dump(ROOT/'benchmark.yaml',{'name':'BlastFoam-Agent-Bench','version':'v1.0','status':'construction_not_official_release',
          'planned':30,'levels':{'basic':20,'advanced':10},'splits':{'dev':6,'test':24},
          'advanced_reference_policy':'docs_only','alternative_policy':'docs_and_readonly_tutorials',
          'split_frozen':False,'split_changes':[],'strict_stages':['C','M','E','O','P','N'],
          'spec_sha256':sha256(ROOT.parents[2]/'BlastFoam_Agent_Benchmark_Implementation_Spec_v1.md'),
          'design_sha256':sha256(ROOT.parents[2]/'graduation-thesis-materials/graduation-research/chapters/chapter03.md'),
          'generated_source':'tools/build_candidates.py','test_reference_visibility':'evaluator_only'})


def make_task(tid,title,level,family,tags,sources,issue):
    return {'id':tid,'name':title,'version':'1.0.0-candidate','level':level,'split':'dev' if tid in DEV else 'test',
      'parent_case_id':None,'source_family_id':family,'experiment_id':None,'asset_hashes':[],
      'source_refs':sources,'scenario_tags':tags,'change_dimensions':[],'scorable_quantities':['pressure_history','peak_overpressure','arrival_time','field_snapshot'],
      'status':'blocked','source_verification':'partially_verified' if sources!=['self-designed'] else 'self_designed_pending_validation',
      'agent_input':{'instruction_zh':None,'input_mode':'existing_case' if level=='basic' else 'empty_case',
         'initial_case_manifest':None,'permitted_reference_policy':'case_and_docs' if level=='basic' else 'docs_only',
         'allowed_geometry_assets':[],'target_conditions':None,'required_deliverables':['complete_case','solver_outputs','pressure_histories','postprocessing_report'],
         'public_materials':[]},
      'runtime':{'blastfoam_version':'6.2.0','blastfoam_commit':COMMIT,'openfoam_version':'9','solver':'blastFoam','resource_profile_id':None},
      'private_contract':f'references/contracts/{tid}.yaml',
      'reference':{'gold_status':'pending_gold','gold_manifest':f'references/gold/{tid}/reference.yaml','experiment_refs':[],
                   'experimental_available_form':'unavailable','thresholds_frozen':False},
      'provenance':{'source_commit':None,'input_sha256':None,'curated_by':'Codex / specification v1.0; not human scientific validation'},
      'unresolved':[issue,'目标参数、测点、时间窗和资源契约未冻结；缺任务匹配 Gold、敏感性与重复性复核。'],
      'readiness_evidence':[],'protocol_id':'docs_only'}


if __name__=='__main__':main()

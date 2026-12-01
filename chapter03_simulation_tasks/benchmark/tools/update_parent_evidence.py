"""Reconcile existing parent registrations; preserve upstream snapshot metadata."""
from pathlib import Path
import sys
import shutil
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.update_construction_progress import identity


def restart_matches_original(original_build,original_run,restarted_build,restarted_run):
    """Operator evidence only: authenticate saved-checkpoint origin and new run."""
    old=load(original_build);new=load(restarted_build);receipt=load(restarted_run);restart=new.get('restart',{})
    return bool(restart.get('original_physical_input_identity_sha256')==identity(old)
        and restart.get('original_build_sha256')==sha256(original_build)
        and restart.get('original_run_receipt_sha256')==sha256(original_run)
        and receipt.get('build_sha256')==sha256(restarted_build)
        and new.get('end_time_s')==old.get('end_time_s'))


def update():
    changes=[]
    for number in range(1,11):
        pid=f'B{number:02}';group='20261022-freefield' if number==1 else '20261022-v1' if number==3 else '20261022-historical' if number==7 else f'20261022-fixed-b{number:02}'
        path=ROOT/'parent_cases'/pid/'reference.yaml';parent=load(path)
        base=ROOT/'references/construction'/group;record=base/(pid+'-parent-build.json');b=load(record)
        runroot=ROOT/'references/runs'/group;audit=runroot/(pid+'-parent-audit.json')
        if not audit.exists() and number==2:
            alternate=ROOT/'references/runs/20261022-v1';other=alternate/(pid+'-parent-build.json')
            if other.exists() and identity(load(other))==identity(b):runroot=alternate;audit=runroot/(pid+'-parent-audit.json')
        complete=False
        restart_origin=None
        if number==7:
            recovered=ROOT/'references/runs/20261022-b07-recovery';new_audit=recovered/(pid+'-parent-audit.json')
            if new_audit.exists() and restart_matches_original(runroot/(pid+'-parent-build.json'),
                    runroot/(pid+'-parent-run.json'),recovered/(pid+'-parent-build.json'),recovered/(pid+'-parent-run.json')):
                restart_origin={'original_build':{'path':(runroot/(pid+'-parent-build.json')).relative_to(ROOT).as_posix(),
                    'sha256':sha256(runroot/(pid+'-parent-build.json'))},
                    'original_run':{'path':(runroot/(pid+'-parent-run.json')).relative_to(ROOT).as_posix(),
                    'sha256':sha256(runroot/(pid+'-parent-run.json'))},
                    'restarted_build':{'path':(recovered/(pid+'-parent-build.json')).relative_to(ROOT).as_posix(),
                    'sha256':sha256(recovered/(pid+'-parent-build.json'))}}
                runroot=recovered;audit=new_audit
        if audit.exists():
            actual=load(audit);complete=actual['engineering_checks_passed'] and actual['solver_completed']
            complete=complete and (restart_origin is not None or identity(load(runroot/(pid+'-parent-build.json')))==identity(b))
        parent['candidate_initial_case']={'path':(base/(pid+'-parent')).relative_to(ROOT).as_posix(),
            'build_record':record.relative_to(ROOT).as_posix(),'sha256':sha256(record),
            'physical_input_identity_sha256':identity(b),'target_time_s':b['end_time_s']}
        public=ROOT/'public/parent_cases'/pid/group/'case'
        for row in b['input_files']:
            original=base/(pid+'-parent')/row['path'];target=public/row['path']
            if sha256(original)!=row['sha256']:raise ValueError('initial_input_changed')
            if target.exists():
                if sha256(target)!=row['sha256']:raise ValueError('public_parent_revision_conflict')
            else:
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(original,target)
        if 'previous_upstream_registration' not in parent:
            parent['previous_upstream_registration']={'snapshot':parent.get('snapshot'),'files':parent.get('files',[])}
        parent['snapshot']=public.relative_to(ROOT).as_posix()
        parent['source_family_id']=load(ROOT/'tasks'/(pid+'-1')/'task.yaml')['source_family_id']
        parent['files']=[{'path':(public/r['path']).relative_to(ROOT).as_posix(),'sha256':r['sha256']} for r in b['input_files']]
        parent['public_initial_files_verified']=True
        parent['runnable_verified']=complete;parent['physical_semantics_verified']=False
        parent['status']='blocked'
        parent['complete_run_evidence']={'path':audit.relative_to(ROOT).as_posix(),'sha256':sha256(audit)} if complete else None
        parent['latest_run_diagnostic']={'path':audit.relative_to(ROOT).as_posix(),'sha256':sha256(audit)} if audit.exists() else None
        parent['restart_lineage_evidence']=restart_origin
        parent['unresolved']=['真实完整母案例输出已归档，科学验收仍待完成' if complete else '母案例完整求解/导出尚未归档；远端进度另见continuation-progress.json',
            '两个变体必须各自输入身份匹配并完成Gold、分辨率/边界敏感性、重复性、评分器与人工审核']
        reason={1:'上游freeField有地面与对称边界；改建无地面、无对称的三维全空间开边界场景。',
            2:'作者设计真实刚性地面反射：分别改变离地高度与水平源位置，旧B02-2改半径原型不用于评分。',
            3:'保留官方双装药及5e-4s结束时间；两变体分别改变RDX位置与TNT活化阈值；说明性TNT参数未冒称标定。',
            4:'历史blastWall已恢复；当前小尺度墙为同物理覆盖作者数值候选，尚未认定Beyer实验复现。',
            5:'L_Wall是内部L形建筑；另建外部单体建筑，改变建筑高度/源位置。',
            6:'Workshop并不证明多建筑；另建三个建筑并分别改变间距/布局。',
            7:'从官方历史expValidation恢复轴对称腔体/隧道并迁移字典；现已取得Joachim原报告并区分缩尺/静总压，当前数值测点与5ms窗口仍不匹配原表长时指标。',
            8:'自建直街两排刚性建筑；改变街宽/建筑高度，不用T型或不同实验工况作为Gold。',
            9:'自建有有限厚墙、开口及外传播域的房间；无实验误差声明。',
            10:'自建双墙、改变间距/源位置，保留3ms窗口；二次反射的事件辨识仍待科学核验。'}[number]
        parent['semantic_revision_20261022']={'basis':reason,'scientific_adoption':'pending',
            'task_ids_preserved':[pid+'-1',pid+'-2'],'private_reference_not_public_agent_input':True}
        dump(path,parent);changes.append({'parent_id':pid,**parent['semantic_revision_20261022']})
    dump(ROOT/'docs/semantic_changes_20261022.json',{'date':'2026-10-22','split_changed':(ROOT/'splits/construction_family_revision_20261022.json').exists(),
        'split_change_evidence':'splits/construction_family_revision_20261022.json',
        'reason':'Correct documented scenario/input errors while preserving IDs and explosion-physics coverage.',
        'changes':changes,'advanced_revisions':[
            {'task':'A01/A10','change':'Independent 3D box-obstacle / connected two-chamber inputs; author numerical references, no claimed experiment.'},
            {'task':'A01/A10','change':'Conservative sphere volume fractions in a separate revision after actual source-volume audit; original runs retained, no fitted pressure threshold.'},
            {'task':'A03','change':'22g C4 numerical source includes explicit author assumption of approx2g cap equivalence; not independently measured mass. Trigger and pressure-baseline definitions remain unresolved.'}]})
    print('updated',len(changes),'existing parent registrations')


if __name__=='__main__':update()

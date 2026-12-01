"""SYNTHETIC ONLY: small analytical controls, never scientific Gold."""
import copy
from pathlib import Path
from evaluator.task_loader import task,load,dump,sha256


def ready_fixture(tmp_path):
    root=tmp_path/'synthetic-reference';root.mkdir()
    case=tmp_path/'agent-case';case.mkdir()
    evidence=tmp_path/'evaluator-evidence';evidence.mkdir()
    t=copy.deepcopy(task('A01'));t.update(status='ready',unresolved=[])
    t['reference']['gold_status']='reference_validated'
    t['reference']['thresholds_frozen']=True
    t['runtime']['resource_profile_id']='synthetic-only'
    t['agent_input']['target_conditions']={'fixture':'SYNTHETIC'}
    series={'sensor_id':'P1','position_m':[0.,0.,0.],'sampling_kind':'point_static','normal':None,
            'condition_id':'SYNTHETIC','coordinate_system':'synthetic-m','pressure_definition':'gauge_static',
            'time_unit':'s','pressure_unit':'Pa','path':'references/synthetic.csv'}
    comparison={'sensor_id':'P1','metric':'nmse','maximum':0.,'rationale':'synthetic exact analytical control, not blast threshold',
                'minimum_energy_pa2':0.,'window_s':[0.,1.],'metrics':['peak','nrmse','arrival','impulse'],
                'pressure_resolution_pa':0.,'nrmse_scale_pa':2.,'arrival_threshold_pa':1.,
                'impulse_window_s':[0.,1.],'impulse_resolution_pa_s':0.}
    c={'task_id':t['id'],'frozen':True,'condition_id':'SYNTHETIC','coordinate_system':'synthetic-m','pressure_definition':'gauge_static',
       'required_files':['system/controlDict','system/blockMeshDict'],
       'configuration_assertions':[{'file':'system/controlDict','entry':'endTime','equals':'1'}],
       'geometry_assertions':[{'file':'system/blockMeshDict','entry':'convertToMeters','equals':'1'}],
       'required_fields':['p','rho','U'],'minimum_physical_end_time_s':1.,
       'field_bounds':[{'field':'p','minimum_exclusive':0.},{'field':'rho','minimum_exclusive':0.}],
       'resources':{'wall_seconds':10,'memory_mib':128,'cpus':1,'file_size_mib':1,'minimum_free_mib':1},
       'initial_input_sha256':'synthetic-input','execution_input_reviewed':True,
       'probes':[{'sensor_id':'P1','position_m':[0.,0.,0.],'column_index':0,'path':'postProcessing/probes/0/p',
                  'window_s':[0.,1.],'input_pressure_unit':'Pa','input_pressure_definition':'gauge_static','sampling_kind':'point_static','normal':None}],
       'comparisons':[comparison]}
    dump(root/t['private_contract'],c)
    path=root/series['path'];path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text('time_s,sensor_id,overpressure_pa\n0,P1,0\n0.5,P1,2\n1,P1,0\n',encoding='utf8')
    g={'task_id':t['id'],'status':'reference_validated','condition_id':'SYNTHETIC',
       'solver_commit':t['runtime']['blastfoam_commit'],'environment':{'kind':'SYNTHETIC'},
       'run_evidence':'SYNTHETIC','human_review':'SYNTHETIC','sensitivity_review':'SYNTHETIC','self_score':'SYNTHETIC',
       'negative_controls':'SYNTHETIC','repeatability':'SYNTHETIC',
       'files':[{'path':series['path'],'sha256':sha256(path)}],'series':[series],'experiments':[]}
    for key in ('human_review','sensitivity_review','self_score','negative_controls','repeatability','isolation'):
        g[key]={'status':'approved' if key=='human_review' else 'passed',
                'reviewer':'SYNTHETIC fixture only, never human scientific approval',
                'files':[{'path':series['path'],'sha256':sha256(path)}]}
    dump(root/t['reference']['gold_manifest'],g)
    t['readiness_evidence']=[{'path':series['path'],'sha256':sha256(path)}]
    for name,text in {'system/controlDict':'endTime 1;', 'system/blockMeshDict':'convertToMeters 1;',
             '1/p':'FoamFile {format ascii;} internalField uniform 101325;',
             '1/rho':'FoamFile {format ascii;} internalField uniform 1;',
             '1/U':'FoamFile {format ascii;} internalField uniform (0 0 0);',
             'postProcessing/probes/0/p':'# Probe 0 (0 0 0)\n0 0\n0.5 2\n1 0\n',
             **{'constant/polyMesh/'+n:'SYNTHETIC' for n in ['points','faces','owner','neighbour','boundary']}}.items():
        p=case/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf8')
    (evidence/'solver.log').write_text('SYNTHETIC FIXTURE NOT REAL RUN\nTime = 0.5\nTime = 1\nEnd\n')
    (evidence/'mesh.log').write_text('SYNTHETIC FIXTURE\nMesh OK.\n')
    e={'task_id':t['id'],'uid':1001,'contract_sha256':sha256(root/t['private_contract']),'initial_input_sha256':'synthetic-input',
       'commands':[{'argv':['blastFoam'],'exit_code':0,'timed_out':False,'wall_seconds':1,'log':'solver.log'},
                   {'argv':['checkMesh'],'exit_code':0,'timed_out':False,'wall_seconds':1,'log':'mesh.log'}],
       'dictionary_entries':{'system/controlDict:endTime':{'exit_code':0,'stdout':'1'},'system/blockMeshDict:convertToMeters':{'exit_code':0,'stdout':'1'}}}
    seal(case,evidence,e)
    return root,t,case,evidence,c,g,e


def seal(case,evidence,receipt):
    receipt['case_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
    receipt['evidence_files']=[{'path':p.name,'sha256':sha256(p)} for p in sorted(evidence.glob('*.log'))]
    dump(evidence/'evidence.json',receipt)

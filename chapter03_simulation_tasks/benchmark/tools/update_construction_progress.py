"""Reconcile 30 existing tasks with actual construction/run evidence.

Never creates tasks, approves a human review, freezes missing thresholds, or
promotes a task to ready. Rerunnable after exporting/auditing completed runs.
"""
from __future__ import annotations
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import tasks,load,dump,sha256
from evaluator.foam_mesh import centre_signature
from evaluator.foam_fields import read_field
from evaluator.restart_lineage import verify_operator_restart

DATE='2026-10-23'
BASE=ROOT/'docs/continuation_baseline.json'
KNOWN={**{f'B{i:02}-{v}':f'20261022-fixed-b{i:02}' for i in (2,4,5,6,8,9,10) for v in (1,2)},
       **{f'B01-{v}':'20261022-freefield' for v in (1,2)},
       **{f'B03-{v}':'20261022-v1' for v in (1,2)},
       **{f'B07-{v}':'20261022-historical' for v in (1,2)},
       'A01':'20261022-conservative','A10':'20261022-conservative','A03':'20261022-a03'}
EXTERNAL={
    'A02':['已固定候选为IRSN 41.5g Hexomax、障碍物距源0.27m、直径0.4m长1.6m；尚缺源形状/支架高度、Hexomax材料参数及可审核的传感器表转录。',
           '论文原始时序未取得；数字化曲线及提取不确定性尚未建设；不得以ISL两倍尺度数据替代。'],
    'A04':['已转录27试次Table2并固定day1/200g/B1的1–3重复；200g与5×2.5×10mm源尺寸矛盾仍未解决。',
           '未建立匹配参考案例；表格到达定义与正相积分窗口未匹配，不能计算时程NRMSE。'],
    'A05':['已取得主管机构原文，恢复四个2.3m箱体和位置#4的25测点，并转录15测点Table2实验列。',
           '缺PETN JWL完整系数及blastFoam起爆映射、实际网格和50ms完整参考求解；表格/几何仍待独立复核。'],
    'A06':['已核验TAMU会议版25页原文，固定configuration4-PartB/RP83候选：街宽25cm、障碍高10cm；已存C4/C6/C8/C10距离依据。',
           '本地下载403；会议版与期刊版未逐字核对，PETN70/80mg表述冲突；缺完整笛卡尔几何/测点映射、混合装药EOS及曲线数字化，不混入直街结果。'],
    'A07':['已取得Burrows/Forth/Sheldon2021相关复现原文及Figure1；该文引用的CORD8175026属于后续不同试验，非Brittle原数据；DataCite与Figshare均404、落地页202空正文。',
           '学位类型冲突仍保留；缺1:50不规则街区尺寸、源条件、测点与参考案例，未用其他论文街区替代。'],
    'A08':['已核查官方项目与合作方报告线索；场景介绍和结构响应报告不构成压力参考数据。',
           '缺建筑可核对尺寸/开口、源几何/物性、流场压力测点与原始结果，尚不能构建匹配Gold。'],
    'A09':['出版社摘要核实五次全尺度试验和33测点；机构年报仅确认论文身份。',
           '全文/33测点坐标、坡屋顶与檐口尺寸、固定试验源参数及压力数据未取得；只保留刚性流场任务边界。']}


def identity(build):
    return hashlib.sha256(json.dumps(build['input_files'],sort_keys=True).encode()).hexdigest()


def verified_joachim_source():
    proof=ROOT/'references/experiments/joachim-1999/primary_source_verification.json'
    if not proof.exists():return False
    record=load(proof)
    for item in (record['primary_scan'],record['transcription']):
        path=ROOT/item['path']
        if not path.is_file() or sha256(path)!=item['sha256']:raise ValueError('joachim_primary_evidence_hash_mismatch')
    return True


def round3_evidence(tid, gold, resolved, blockers, evidence):
    """Attach real continuation evidence without promoting scientific status."""
    numerical = ROOT/'references/review/round3-numerical'
    labels = {'A01': ['A01-coarse-fine'], 'A10': ['A10-coarse-fine', 'A10-time-half'],
              'B01-1': ['B01-coarse-fine'], 'B03-1': ['B03-1-roundoff-and-support'],
              'B03-2': ['B03-2-roundoff-and-support'],
              'B10-1': ['B10-1-thermal-history', 'B10-1-minmod-thermal-history']}.get(tid, [])
    diagnostics = []
    for label in labels:
        path = numerical/(label+'.json')
        if not path.is_file():
            continue
        proof = {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha256(path)}
        evidence.append(proof)
        diagnostics.append(proof)
        record = load(path)
        if 'sensors' in record:
            differences = ', '.join(sid+'='+format(row['peak_ape_percent'], '.3f')+'%'
                                    for sid, row in record['sensors'].items() if 'peak_ape_percent' in row)
            resolved.append('第三轮完整窗口数值比较 '+label+'：各测点原生峰值差 '+differences+'；仅描述性诊断，未冻结验收阈值')
        if 'phase_sum_max_absolute_residual' in record:
            resolved.append('第三轮已独立积分初始各相楔域质量/空间支持，并用原生二进制偏移复核同一末网格相分数')
            blockers.append('同一保存末场max|sum(alpha)-1|='+format(record['phase_sum_max_absolute_residual'], '.6g')+
                            '；相闭合调用/写场与动态映射仍须复核，不能用微小负alpha容差解决此残差')
        if label == 'B10-1-minmod-thermal-history':
            resolved.append('独立Minmod诊断已完成原3ms，保留原/新版本温度历史与字段哈希；仅完成运行不能批准其热力学或压力精度')
    if diagnostics:
        gold['round3_scientific_diagnostics'] = {'status': 'numerical_review_pending', 'files': diagnostics}
    base = ROOT/'references/experiments/round3-digitization'
    curves = []
    pattern = {'A02': 'gavart_*', 'A04': 'gajewski_*', 'A05': 'johansson_*'}.get(tid)
    for folder in sorted(base.glob(pattern)) if pattern else []:
        csv = folder/'digitized_curve.csv'
        if not csv.is_file():
            csv = folder/'digitized_observations.csv'
        if not csv.is_file():
            csv = folder/'digitized_scalars.csv'
        quality = folder/'digitization_quality.json'
        if csv.is_file() and quality.is_file():
            curves.append({'csv': {'path': csv.relative_to(ROOT).as_posix(), 'sha256': sha256(csv)},
                           'quality': {'path': quality.relative_to(ROOT).as_posix(), 'sha256': sha256(quality)},
                           'status': 'digitization_scientific_review_required', 'data_tier': 'R3',
                           'condition_match': 'pending_location4_candidate_only_others_separate_conditions' if tid=='A05' else 'pending_complete_physical_and_measurement_mapping'})
    if curves:
        for item in curves:
            visual=ROOT/item['csv']['path']
            visual=visual.parent/'visual_review_user_confirmation.json'
            if visual.is_file():
                confirmation=load(visual)
                if confirmation.get('status')=='visual_review_user_confirmed' and all(
                    (ROOT/r['path']).is_file() and sha256(ROOT/r['path'])==r['sha256'] for r in confirmation['files']):
                    item['visual_review']={'status':'visual_review_user_confirmed',
                        'evidence':{'path':visual.relative_to(ROOT).as_posix(),'sha256':sha256(visual)}}
                    evidence.append(item['visual_review']['evidence'])
                    resolved.append('用户已确认该具体资产版本的视觉描点/叠加；哈希连续性核验通过：'+visual.parent.name+'；不代表科学批准')
        gold['candidate_experimental_digitization'] = curves
        evidence.extend(item[key] for item in curves for key in ('csv', 'quality'))
        resolved.append('第三轮已从合法原图提取'+str(len(curves))+'组R3数据并保存标定、原图点/路径、叠加图和不确定性；原始实验条件身份分别保留')
        if any('visual_review' not in r for r in curves):
            blockers.append('未获用户视觉确认的R3资产仍待审核：'+', '.join(Path(r['csv']['path']).parent.name for r in curves if 'visual_review' not in r))
        blockers.append('R3物理量/单位/测点映射、时间定义、提取不确定性及事前误差限尚未批准；已有视觉确认不解除科学阻碍；局部可见曲线不代表完整波形，出版表对应标量优先')
        if tid=='A02':
            blockers[:]=[r for r in blockers if '数字化曲线及提取不确定性尚未建设' not in r]
            blockers.append('Fig16当前提取为IRSN0.27m的对数纵轴无量纲压力标量；不是压力时序，Patm尚不能换成猜测的1bar')
    return 'digitization_review_required' if curves else 'digitization_pending' if tid in ('A02', 'A04', 'A06', 'A07', 'A08', 'A09') else None


def reconcile():
    items=tasks()
    if not BASE.exists():
        dump(BASE,{'captured_at':DATE,'tasks':items,'contracts':{t['id']:load(ROOT/t['private_contract']) for t in items},
                   'note':'Prior manifests preserved before continuation reconciliation; no previous run files modified.'})
    baseline={t['id']:t for t in load(BASE)['tasks']}
    progress=[]
    for t in items:
        tid=t['id'];ev=[];resolved=[];blockers=[];source_ok=False;run_ok=False
        observed_progress=None
        c=load(ROOT/t['private_contract']);g=load(ROOT/t['reference']['gold_manifest'])
        group=KNOWN.get(tid)
        if group:
            prefix=ROOT/'references/construction'/group
            path=prefix/(tid+'-build.json');b=load(path);case=prefix/tid
            missing=[x['path'] for x in b['input_files'] if not (case/x['path']).is_file() or sha256(case/x['path'])!=x['sha256']]
            if missing:raise ValueError('construction_input_hash_mismatch:'+tid+':'+str(missing))
            ident=identity(b);condition=tid+'-'+ident[:16]
            previous_identity=g.get('candidate_input',{}).get('input_identity_sha256')
            if previous_identity and previous_identity!=ident:
                history=ROOT/'references/gold'/tid/'history'/(previous_identity+'.json')
                if not history.exists():dump(history,g)
                for key in ('files','series','construction_run','physics_diagnostics','case_directory',
                            'input_directory','run_evidence','environment'):
                    g.pop(key,None)
            ev.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path)})
            # This records source provenance, not independent physical validation.
            source_ok=not tid.startswith('B07') or verified_joachim_source()
            author=not tid.startswith(('B03','B07')) and tid!='A03'
            if author and 'self-designed' not in t['source_refs']:t['source_refs'].append('self-designed')
            public={k:v for k,v in b.items() if k not in {'input_files','plan','builder_sha256','condition_id'}}
            if 'geometry' in public:
                public['geometry']=dict(public['geometry'])
                if 'mesh_report' in public['geometry']:
                    public['geometry']['mesh_report']={k:v for k,v in public['geometry']['mesh_report'].items() if k!='fluid_blocks'}
            public['condition_id']=condition
            if tid.startswith('B07') and source_ok:
                public['initial_build_limitations']=public.pop('limitations',[])
                public['source_update_20261022']={'primary_report':'Joachim et al. SL-99-5/ADA367244,1999',
                    'small_scale_chamber_length_m':1.8,'chamber_inner_radius_m':.254,'vent_length_m':4.,'baseline_vent_inner_radius_m':.182,
                    'baseline_experimental_C4_kg':.11,'reported_prototype_scale':15.52,
                    'note':'Original report recovered after initial construction. Static numericalP6/P7 are not AB7/AB9total pressure; modified source/tunnel cases and5ms impulse window do not match published experimental tables.'}
                t['reference']['experimental_available_form']='published_tables_unmatched_modified_variants'
            if tid.startswith(('B04','B10')):
                t['reference']['experimental_available_form']='source_single_wall_table_unmatched_author_case'
            public['design_attribution']='Benchmark作者设计，非论文实验精确复刻' if author else '显式版本化的官方/实验资料派生数值条件；不冒称原实验精确复刻'
            gas='gas' if tid.startswith('B03') else 'air'
            initial_p=read_field(case/'0/p')['internal'][0]
            initial_rho=read_field(case/('0/rho.'+gas))['internal'][0]
            initial_T=read_field(case/'0/T')['internal'][0]
            effective_T=initial_p/(initial_rho*.4*718)
            public['initial_state']={'p_absolute_Pa':initial_p,'rho_air_kg_m3':initial_rho,
                'velocity_m_s':[0,0,0],'temperature_input_K':initial_T,
                'effective_air_temperature_K':effective_T,'input_minus_effective_temperature_K':initial_T-effective_T,
                'note':'输入温度与EOS状态的差值单独记录；不一致时求解器依EOS修正T，不将输入温度误当有效初始温度。'}
            if author:
                public['source_initialisation_specification']={
                    'attribution':'Benchmark author numerical initialisation; not a fitted experimental parameter',
                    'shape':'sphere at source.centre_m with source.sphere_radius_m; rho.c4=1601kg/m3',
                    'quadrature':'For each fluid Cartesian cell: closest squared box/sphere distance>=R² gives0; farthest squared corner distance<=R² gives1; otherwise recursively average8 equal subcells to depth4, then use midpoint strictly inside R.',
                    'volume_correction':'Vtarget=4*pi*R³/3; delta=Vtarget-sum(alpha_i*V_i). Only partial cells0<alpha<1 change. Let room_i=1-alpha_i if delta>0 else alpha_i; capacity=sum(room_i*V_i); alpha_i+=delta*room_i/capacity. Reject insufficient capacity or bounds violation.',
                    'constraints':'Sphere entirely in fluid and inside domain. Initialise air as complement; preserve original pressure/velocity/material definitions. No curve fitting.',
                    'partial_cell_uncertainty':'Spatial sensitivity remains required; conservation alone is not pressure convergence.'}
            public['numerics']={'solver':'blastFoam','version':'6.2.0','openfoam':'9','source_commit':t['runtime']['blastfoam_commit'],
                'end_time_s':b['end_time_s'],'initial_delta_t_s':1e-8,'maximum_delta_t_s':1e-6,'target_maxCo':.5,
                'integration':'RK2SSP','flux':'Kurganov','pressure_interpolation':'cellPoint; patchProbes for A03',
                'write_interval_s':b['end_time_s']/5 if not tid.startswith(('B03','B07')) and tid!='A03' else .0001 if tid.startswith('B03') else .001}
            public['resources']={'cpus':1,'wall_seconds':21600 if tid.startswith('B07') else 7200 if tid.startswith('B03') or tid=='A03' else 5400,
                'memory_mib':3072,'file_size_mib':512,'minimum_free_mib':2048,'storage_budget_mib':2048,
                'restart_policy':'保留所有检查点；重启须另存输入差异、latestTime和追加日志；当前正式评分尚不支持多段重启。'}
            if tid.startswith('B07'):
                public['resources']['budget_basis']='原2小时实测推进率不足；恢复队列每案例上限6小时，保持5ms物理目标，原预算及检查点不改。'
            public['boundary_assumptions']='axisymmetric wedge, rigid internal walls and one outlet' if tid.startswith('B07') else 'axisymmetric rigid steel tube with two open ends and exterior ambient domain' if tid=='A03' else 'upstream wedge and adaptive mesh' if tid.startswith('B03') else 'rigid inviscid slip walls where solids/ground present; no structural response; no ground/symmetry for B01'
            public['model_assumptions']=['compressible inviscid flow; rigid walls where specified',
                'constant-gamma1.4 calorically perfect air; no air dissociation or structural damage model',
                'detonation representation and EOS constants are fixed numerical inputs, not proof of experimental accuracy']
            # Supply material constants to Advanced without releasing a complete case.
            public['material_specification']=(case/'constant/phaseProperties').read_text(encoding='utf8')
            if tid.startswith(('B03','B07')):
                public['mesh_dictionary_specification']=(case/'system/blockMeshDict').read_text(encoding='utf8')
                public['initial_source_regions_specification']=(case/'system/setFieldsDict').read_text(encoding='utf8')
                public['geometry_freeze_basis']='Explicit OpenFOAM dictionaries plus all immutable initial file hashes; physical/scaling interpretation remains separately reviewed.'
            t['agent_input']['target_conditions']=public
            if t['level']=='basic':
                t['agent_input']['instruction_zh']=(f"在提供的{t['parent_case_id']}初始母案例上完成{t['name']}。以target_conditions为本变体的固定物理、爆源、几何、网格和测点定义，修改并真实执行blastFoam至至少{b['end_time_s']}s；不得用母案例或另一变体输出代替。输出原生压力时序、指定场及运行/建网日志。物理输入已版本化，完整验收阈值和科学复核未完成，当前不用于正式Agent评分。")
            else:
                t['agent_input']['instruction_zh']=(f"从空白case目录创建{t['name']}的完整blastFoam案例。按公开target_conditions的固定模型、源、几何/网格、初边值和观测条件运行至至少{b['end_time_s']}s，输出原生压力与指定场、建网及完整求解日志。默认docs_only，不复制完整教程或私有参考案例。物理数值输入已版本化，科学验收阈值尚未冻结，当前不用于正式Agent评分。")
                if tid=='A03':t['agent_input']['instruction_zh']+=' 数值源使用20gC4加作者固定2g雷管等效假设；与论文JWLS模型不同。实验基线/物理零点仍未校准，不得通过拟合时间平移提交实验误差。'
            t['runtime']['resource_profile_id']='linux-reference-1cpu-3GiB-20261022'
            t['source_verification']='design_and_input_provenance_verified_experiment_claim_separate'
            c.update(condition_id=condition,coordinate_system='right-handed Cartesian SI m',pressure_definition='gauge_static',
                minimum_physical_end_time_s=b['end_time_s'],resources=public['resources'],binary_layout={'byte_order':'little','label_bits':32,'scalar_bits':64},
                physical_contract=public,physical_input_identity_sha256=ident,
                field_dimensions={'p':[1,-1,-2,0,0,0,0],'rho':[1,-3,0,0,0,0,0],'U':[0,1,-1,0,0,0,0],'T':[0,0,0,1,0,0,0]},
                field_bounds=[{'field':'p','minimum_exclusive':0},{'field':'rho','minimum_exclusive':0},{'field':'T','minimum_exclusive':0}])
            c['required_fields']=['p','rho','U','T']
            if tid.startswith('B03'):
                c['required_phase_activation']=[{'phase':p,'minimum_alpha':1e-6,'basis':'upstream residualAlpha floor'} for p in ('RDX','tnt')]
            else:c.pop('required_phase_activation',None)
            for phase in (('RDX','tnt') if tid.startswith('B03') else ('c4',)):
                for prefix in ('lambda.','alpha.'):
                    name=prefix+phase;c['required_fields'].append(name)
                    c['field_dimensions'][name]=[0]*7
                    c['field_bounds'].append({'field':name,'minimum':0.,'maximum':1.})
            c['configuration_assertions']=[{'file':'system/controlDict','entry':'endTime','equals':str(b['end_time_s'])},
                {'file':'system/controlDict','entry':'maxCo','maximum':.5},
                {'file':'constant/phaseProperties','entry':'phases','equals':'(RDX tnt gas)' if tid.startswith('B03') else '(c4 air)'}]
            c['geometry_assertions']=[{'file':'system/blockMeshDict','entry':'convertToMeters','equals':'1'}]
            if author:
                c['initial_phase_mass_constraints']=[{'phase':'c4','density_kg_m3':1601,'mass_kg':4*math.pi*b['source']['sphere_radius_m']**3/3*1601,
                    'roundoff_operations_per_cell':128,
                    'basis':'Conservative spherical initialisation; actual finite-volume alpha*rho*volume integration. Roundoff bound128*N*IEEE754epsilon*target mass, never pressure-fitted.'}]
                geom=b['geometry'];axes=geom.get('axis_boundaries_m')
                if axes is None:
                    dx=geom['mesh_spacing_m']
                    axes=[[round(a+i*dx,9) for i in range(round((z-a)/dx)+1)] for a,z in zip(geom['domain_min_m'],geom['domain_max_m'])]
                    for lo,hi in geom['obstacles_m']:
                        for q in range(3):axes[q]=sorted(set(axes[q]+[round(lo[q],9),round(hi[q],9)]))
                centres=[[(axes[q][cell[q]]+axes[q][cell[q]+1])/2 for q in range(3)] for cell in geom['mesh_report']['fluid_blocks']]
                c['initial_phase_mass_constraints'][0]['source_sphere']={'centre_m':b['source']['centre_m'],
                    'radius_m':b['source']['sphere_radius_m'],'axis_boundaries_m':axes,
                    'check':'No occupied cell may lie wholly outside the sphere; wholly interior fluid cells must have alpha1. Partial-cell fractions remain a discretisation sensitivity.'}
                c['mesh_geometry']={'cell_count':len(centres),'centre_signature_sha256':centre_signature(centres),
                    'coordinate_precision_decimal_places':9,'kind':'static_cartesian_conformal_author_geometry'}
            if not tid.startswith('B03'):
                detonation=9000 if tid.startswith('B07') else 8193 if tid=='A03' else 7850
                physical={'c4/activationModel':'linear','c4/initiation/E0':'9e9','c4/initiation/vDet':str(detonation),
                    'c4/reactants/equationOfState/rho0':'1601','c4/products/thermoType/equationOfState':'JWL',
                    'c4/products/equationOfState/A':'609.77e9','c4/products/equationOfState/B':'12.95e9',
                    'c4/products/equationOfState/R1':'4.5','c4/products/equationOfState/R2':'1.4',
                    'c4/products/equationOfState/omega':'.25','air/equationOfState/gamma':'1.4'}
                centre=b.get('source',{}).get('centre_m')
                if centre:physical['c4/initiation/points']='(('+ ' '.join(map(str,centre))+'))'
                c['configuration_assertions'] += [{'file':'constant/phaseProperties','entry':key,'equals':val} for key,val in physical.items()]
            else:
                physical={'RDX/activationModel':'linear','RDX/initiation/E0':'4e9','RDX/initiation/vDet':'7850',
                    'RDX/initiation/points':'((0 '+('.65' if tid=='B03-1' else '.55')+' 0))',
                    'tnt/activationModel':'pressureBased','tnt/initiation/E0':'7e9',
                    'tnt/initiation/pMin':'5e5' if tid=='B03-1' else '1e6'}
                c['configuration_assertions'] += [{'file':'constant/phaseProperties','entry':key,'equals':val} for key,val in physical.items()]
            c['probes']=[{'sensor_id':'P'+str(i+1),'position_m':xyz,'path':'postProcessing/probes/0/p','column_index':i,
                 'input_pressure_unit':'Pa','input_pressure_definition':'absolute_static','baseline_pa':b.get('baseline_pa',101298.),
                 'sampling_kind':b.get('sampling_kind','point_static'),'normal':None,'window_s':[1e-6,b['end_time_s']]}
                 for i,xyz in enumerate(b['probes_m'])]
            if tid=='A03':
                for probe in c['probes']:
                    probe['coordinate_tolerance_m']=1e-11
                    probe['coordinate_tolerance_basis']='12 significant decimal digits in native probe headers; serialization tolerance only'
            # Do not invent numerical acceptance thresholds to fill the schema.
            c['frozen']=False;c['comparison_threshold_state']='awaiting_resolution_and_scientific_review'
            c['physical_parameters_frozen']=True
            c['required_engineering_checks']=['actual_final_time','native_pressure_sampling','checkMesh','field_dimensions','positive_absolute_p_rho_T','finite_fields']
            c['pending_scientific_checks']=['geometry_from_actual_mesh','source_volume_resolution','domain_and_time_step_sensitivity','repeatability','human_scientific_review']
            resolved.append('已构建完整初始案例并逐文件SHA256绑定；物性、几何、结束时间、测点与资源已显式落地')
            rroot=ROOT/'references/runs'/group
            progress_path=rroot/'export-progress.json'
            if progress_path.exists():
                observed=next((r for r in load(progress_path) if Path(r['case']).name==tid),None)
                if observed:
                    captured=rroot/'export-capture.json'
                    observed_progress={'captured_utc':load(captured)['captured_utc'] if captured.exists() else None,
                        'last_observed_time_s':observed.get('last_log_time_s',observed.get('last_observed_time_s')),
                        'target_time_s':observed['target_time_s'],'budget_wall_s':observed['budget_wall_seconds'],
                        'run_ended':bool(observed.get('completed_utc')),'solver_completed':observed.get('solver_completed',False)}
            audit_path=rroot/(tid+'-audit.json')
            # Reuse only the SAME task's byte-identical physical input revision.
            # B02-2 v1 differs in source and is deliberately rejected here.
            alternate_groups=('20261022-b07-round3-'+tid[-1], '20261022-b07-recovery') if tid.startswith('B07') else ('20261022-v1','20261022-corrected') if tid.startswith('B02') else ()
            if not audit_path.exists():
                for label in alternate_groups:
                    alternate=ROOT/'references/runs'/label
                    alt_build=alternate/(tid+'-build.json')
                    restart_ok=False
                    if alt_build.is_file() and load(alt_build).get('restart'):
                        errors=verify_operator_restart(alternate/tid,b,ROOT/'references/runs/20261022-b07-recovery'/tid)
                        lineage=ROOT/'references/review/round4'/(tid+'-restart-lineage.json')
                        dump(lineage,{'task_id':tid,'passed':not errors,'errors':errors,
                            'original_input_identity_sha256':ident,
                            'original_build_sha256':sha256(path),
                            'resumed_build_sha256':sha256(alt_build),
                            'source_run_sha256':sha256(ROOT/'references/runs/20261022-b07-recovery'/(tid+'-run.json')),
                            'purpose':'Operator Gold construction only; no Agent execution authentication or scientific approval.'})
                        ev.append({'path':lineage.relative_to(ROOT).as_posix(),'sha256':sha256(lineage)})
                        restart_ok=not errors
                    if alt_build.exists() and (identity(load(alt_build))==ident or restart_ok):
                        rroot=alternate;audit_path=rroot/(tid+'-audit.json');break
            if audit_path.exists():
                actual_build=load(rroot/(tid+'-build.json'))
                receipt=load(rroot/(tid+'-run.json'))
                restart_matched=bool(actual_build.get('restart')) and not verify_operator_restart(
                    rroot/tid,b,ROOT/'references/runs/20261022-b07-recovery'/tid)
                matched=(identity(actual_build)==ident or restart_matched) and receipt['build_sha256']==sha256(rroot/(tid+'-build.json'))
                audit=load(audit_path);run_ok=matched and audit['solver_completed'] and audit['engineering_checks_passed']
                if not matched:blockers.append('运行输入身份与当前任务不匹配；拒绝复用该输出')
                if matched:
                    observed_progress={'captured_utc':receipt.get('completed_utc'),
                        'last_observed_time_s':receipt.get('last_log_time_s'),'target_time_s':receipt['target_time_s'],
                        'budget_wall_s':receipt['budget_wall_seconds'],'run_ended':bool(receipt.get('completed_utc')),
                        'solver_completed':receipt.get('solver_completed',False)}
                ev.append({'path':audit_path.relative_to(ROOT).as_posix(),'sha256':sha256(audit_path)})
                resolved.append('真实完整求解与基础场/探针检查通过' if run_ok else '已取得实际运行诊断：'+';'.join(audit['errors']))
                g['construction_run']={'audit':ev[-1],'complete':run_ok,'input_identity_sha256':ident,
                    'source_build_sha256':sha256(path),'csv':audit['pressure_csv']}
                physics=rroot/(tid+'-physics.json')
                if not physics.exists() and (rroot/(tid+'-wedge-physics.json')).exists():physics=rroot/(tid+'-wedge-physics.json')
                if physics.exists():
                    proof=load(physics);ev.append({'path':physics.relative_to(ROOT).as_posix(),'sha256':sha256(physics)})
                    g['physics_diagnostics']=ev[-1]
                    if proof.get('errors'):blockers.append('实际物理诊断未通过：'+';'.join(proof['errors']))
                    delta=proof.get('source_resolution',{}).get('relative_volume_difference')
                    if delta is not None:
                        resolved.append('已独立核对实际网格与装药体积；名义球体积偏差='+format(delta*100,'.3f')+'%')
                        if abs(delta)>.01:blockers.append('离散装药体积偏差超过1%诊断标记；需保守初始化和网格敏感性复核，1%不是正式评分阈值')
            else:
                detail='对应任务完整求解/导出尚未归档；不能复用母案例或另一变体输出'
                if observed_progress and observed_progress['last_observed_time_s'] is not None:
                    detail+='；最近同步实到'+str(observed_progress['last_observed_time_s'])+'s / 目标'+str(b['end_time_s'])+'s'
                else:detail+='；当前变体可能仍排在母案例/前序任务之后，未提供完整运行证据'
                blockers.append(detail)
            if tid.startswith('B07'):
                live=ROOT/'references/runs/20261022-b07-recovery/export-progress.json'
                frozen=ROOT/'references/construction/20261022-b07-recovery'/(tid+'-build.json')
                if not run_ok and rroot.name!='20261022-b07-round3-'+tid[-1] and live.exists() and frozen.exists() and identity(load(frozen))==ident:
                    row=next((r for r in load(live) if Path(r['case']).name==tid and r.get('build_sha256')==sha256(frozen)),None)
                    if row:
                        capture=live.with_name('export-capture.json')
                        observed_progress={'captured_utc':load(capture)['captured_utc'],
                            'run_group':'20261022-b07-recovery','last_observed_time_s':row.get('last_observed_time_s',row.get('last_log_time_s')),
                            'target_time_s':row['target_time_s'],'budget_wall_s':row['budget_wall_seconds'],
                            'run_ended':bool(row.get('completed_utc')),'solver_completed':row.get('solver_completed',False)}
                        ev.append({'path':live.relative_to(ROOT).as_posix(),'sha256':sha256(live)})
                        blockers=[text for text in blockers if not text.startswith('对应任务完整求解/导出尚未归档')]
                        blockers.append('独立恢复组的任务自身结果尚未通过完整工程验收；最近实到'+str(observed_progress['last_observed_time_s'])+
                            's / 原目标'+str(row['target_time_s'])+'s，预算'+str(row['budget_wall_seconds'])+'秒；缺完整End/终点场/压力证据，不能计Gold')
                        resolved.append('任务自身字节匹配的独立6小时预算运行已启动；最近同步实到'+str(observed_progress['last_observed_time_s'])+'s，未计完成')
                proof=ROOT/'references/experiments/joachim-1999/primary_source_verification.json'
                if proof.exists():
                    ev.append({'path':proof.relative_to(ROOT).as_posix(),'sha256':sha256(proof)})
                    resolved.append('已取得SL-99-5原报告并核对小尺度腔室/通道；三次0.11kg试验42行出版表已转录，total/static测点及报告15.52缩尺口径已区分')
                    blockers.append('原试验不匹配移动源/改通道变体；AB7/AB9总压不能评分当前P6/P7静压，5ms也不覆盖原表长时峰值/冲量；转录仍待独立复核')
                else:blockers.append('历史expValidation已恢复并迁移；原报告、缩尺和total/static定义未核实')
            if tid.startswith('B03'):
                phase_proof=rroot/(tid+'-two-charge-physics.json')
                if phase_proof.exists():
                    pp=load(phase_proof);ev.append({'path':phase_proof.relative_to(ROOT).as_posix(),'sha256':sha256(phase_proof)})
                    resolved.append('已核对实际自适应网格，两种装药相均发生反应活化；剩余相反应进度与初末质量分别记录')
                    if not pp.get('strict_phase_bounds_passed',False):
                        blockers.append('实际alpha相分数存在极小负值，严格[0,1]检查未过；浮点舍入政策须独立复核冻结，未事后放宽使其通过')
                    blockers.append('开放边界相质量通量尚未积分；不能将剩余相反应率标作全装药转化率')
                    blockers.append('正式P检查尚缺RDX/TNT初始装药实际质量/空间支持约束；作者C4球源检查不能直接替代动态双相适配')
            if tid=='A03':blockers.append('四重复原始数据和触发通道已审计；DAQ物理零点/基线校准仍缺；原生patchProbes提取已验证，曲面采样物理映射、初始楔形源约束的正式P适配与网格敏感性待复核')
            if tid.startswith(('B04','B10')):
                resolved.append('历史blastWall已找回；Beyer ADP005331原文及Test4无棚8lbC4表已恢复，当前作者场景与原试验不同，不套用其实验误差')
                proof=ROOT/'references/experiments/beyer-1986/primary_source_verification.json'
                if proof.exists():ev.append({'path':proof.relative_to(ROOT).as_posix(),'sha256':sha256(proof)})
            if tid.startswith(('B05','B06')):resolved.append('已查明L_Wall是内部爆炸L形建筑；另建外部单体/真正三建筑几何')
            if tid=='B10-1':
                diagnostic=ROOT/'docs/B10-1-checkpoint-diagnostic.json'
                if diagnostic.exists():
                    hot=load(diagnostic);ev.append({'path':diagnostic.relative_to(ROOT).as_posix(),'sha256':sha256(diagnostic)})
                    g['checkpoint_thermal_diagnostic']=ev[-1]
                    resolved.append('已定位实际低密度高温单元并冻结检查点字段哈希；另建仅改变vanAlbada为Minmod的独立诊断，装药/几何/3ms目标不变')
                    blockers.append('检查点'+str(hot['checkpoint_s'])+'s最高温'+str(hot['extrema']['T']['maximum'])+'K；后续时间步缩小。正值/有限值不足以证明物理可信，须解决低密度热力学/数值问题；Minmod诊断不是当前任务Gold')
            repeat_path=rroot/(tid+'-repeat-comparison.json')
            if tid=='A10':
                initial=ROOT/'references/runs/20261022-a10-finer-v2/A10-finer-initial-geometry.json'
                if initial.exists():
                    ev.append({'path':initial.relative_to(ROOT).as_posix(),'sha256':sha256(initial)})
                    g['finer_initial_geometry_evidence']=ev[-1]
                    result=load(initial)
                    resolved.append('第三层229376单元实际几何与初始装药独立核验'+('通过；0.448m³且仍需完成原3ms求解' if result['passed_initial_geometry_and_charge'] else '未通过：'+';'.join(result['errors'])))
            diagnostic_cases={
                'B01-1':[('20261022-freefield','B01-1-fine'),('20261022-freefield-recovery','B01-1-fine')],
                'A01':[('20261022-conservative','A01-fine'),('20261022-a01-recovery','A01-fine')],
                'A10':[('20261022-conservative','A10-fine'),('20261022-a10-finer','A10-finer'),
                       ('20261022-a10-finer-v2','A10-finer'),('20261022-a10-time','A10-time-half')],
                'B10-1':[('20261022-b10-stability','B10-1-minmod')]}.get(tid,[])
            g['numerical_check_runs']=[]
            for label,name in diagnostic_cases:
                checkroot=ROOT/'references/runs'/label
                checkaudit=checkroot/(name+'-audit.json')
                if not checkaudit.exists():continue
                diagnostic=load(checkaudit)
                item={'case':name,'group':label,'solver_completed':diagnostic['solver_completed'],
                    'engineering_checks_passed':diagnostic['engineering_checks_passed'],
                    'observed_time_s':diagnostic['observed_time_s'],'target_time_s':diagnostic['target_time_s'],
                    'audit':{'path':checkaudit.relative_to(ROOT).as_posix(),'sha256':sha256(checkaudit)}}
                ev.append(item['audit'])
                comparison=checkroot/(name+'-comparison.json')
                if comparison.exists():
                    item['comparison']={'path':comparison.relative_to(ROOT).as_posix(),'sha256':sha256(comparison)}
                    ev.append(item['comparison'])
                g['numerical_check_runs'].append(item)
                resolved.append('数值检查'+name+'（'+label+'）实际到'+str(diagnostic['observed_time_s'])+'s/'+str(diagnostic['target_time_s'])+'s；'+
                    ('完整工程检查通过，尚非收敛批准' if diagnostic['engineering_checks_passed'] else '未通过：'+';'.join(diagnostic['errors'])))
            repeat_ok=False
            if repeat_path.exists():
                repeated=load(repeat_path)
                repeat_ok=repeated.get('software_reproducibility')=='passed' and repeated.get('reference_case')==(rroot/tid).relative_to(ROOT).as_posix()
                if repeat_ok:
                    ev.append({'path':repeat_path.relative_to(ROOT).as_posix(),'sha256':sha256(repeat_path)})
                    resolved.append('任务当前输入的独立完整重复求解通过；原生导出压力CSV逐字节相同')
            blockers+=['分辨率/边界/时间步敏感性及实际几何科学核验未完成；数值阈值未冻结'+('；重复性未完成' if not repeat_ok else ''),
                       '人工科学复核pending；不能由自动脚本批准',
                       '隔离原型通过真实攻击探测，但尚未绑定该任务完整Agent运行及命令/资源策略']
            g['candidate_input']={'build_record':ev[0],'condition_id':condition,'input_identity_sha256':ident}
            g['human_review']={'status':'pending','reviewer':None}
            generated=run_ok and source_ok
            g['status']='gold_generated' if generated else 'pending_gold'
            t['reference']['gold_status']=g['status']
            if generated:
                run_path=rroot/(tid+'-run.json');receipt=load(run_path)
                environment_path=rroot/receipt.get('environment_file','environment.json')
                if receipt.get('environment_sha256') and sha256(environment_path)!=receipt['environment_sha256']:
                    raise ValueError('per_case_environment_hash_mismatch:'+tid)
                files=[{'path':(rroot/tid/x['path']).relative_to(ROOT).as_posix(),'sha256':x['sha256']} for x in receipt['output_files']]
                for p in (run_path,audit_path,rroot/(tid+'-build.json'),environment_path,rroot/(tid+'-pressure.csv')):
                    files.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)})
                for p in (rroot/(tid+'-logs')).glob('log.*'):
                    files.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)})
                g.update(condition_id=condition,solver_commit=t['runtime']['blastfoam_commit'],
                    files=files,case_directory=(rroot/tid).relative_to(ROOT).as_posix(),
                    input_directory=case.relative_to(ROOT).as_posix(),input_identity_sha256=ident,
                    environment={'path':environment_path.relative_to(ROOT).as_posix(),'sha256':sha256(environment_path)},
                    run_evidence={'path':run_path.relative_to(ROOT).as_posix(),'sha256':sha256(run_path)},
                    sensitivity_review={'status':'pending'},repeatability={'status':'pending'})
                if repeat_ok:g['repeatability']={'status':'passed','files':[{'path':repeat_path.relative_to(ROOT).as_posix(),'sha256':sha256(repeat_path)}]}
                g['series']=[{'sensor_id':p['sensor_id'],'position_m':p['position_m'],'sampling_kind':p['sampling_kind'],
                    'normal':None,'condition_id':condition,'coordinate_system':c['coordinate_system'],
                    'pressure_definition':'gauge_static','time_unit':'s','pressure_unit':'Pa',
                    'path':(rroot/(tid+'-pressure.csv')).relative_to(ROOT).as_posix()} for p in c['probes']]
        else:
            blockers=EXTERNAL[tid][:]
            if tid=='A07':
                related=ROOT/'references/experiments/burrows-2021/primary_source_verification.json'
                if related.exists():
                    if 'burrows-2021' not in t['source_refs']:t['source_refs'].append('burrows-2021')
                    ev.append({'path':related.relative_to(ROOT).as_posix(),'sha256':sha256(related)})
                    resolved.append('已区分后续城市试验与Brittle原研究；未擅自采用新几何、源条件或破坏后压力作为原任务参考')
            c['physical_contract']={'solver':t['runtime'],'model':None,'geometry':None,'initial_boundary':None,
                'numerics':None,'observation_window_s':None,'resource_profile':None,
                'missing_evidence':blockers,'unknown_policy':'null means missing; never infer published parameters'}
            if tid in ('A04','A05'):
                t['reference']['experimental_available_form']='published_table_transcribed_review_pending'
                resolved.append('已保存可复核的公开数值表与来源定位，未冒称原始测量波形')
            if tid=='A05':
                geo=ROOT/'assets/A05/geometry_and_sensors.json'
                t['agent_input']['target_conditions']=load(geo)
                t['agent_input']['allowed_geometry_assets']=[{'path':'assets/A05/four_boxes.stl','name':'four_boxes.stl','sha256':sha256(ROOT/'assets/A05/four_boxes.stl')}]
                t['agent_input']['target_conditions']['published_AUTODYN_table1_SI']={
                    'air_rho0_kg_m3':1.226,'air_gamma':1.4,'air_p0_Pa':101300,
                    'PETN_rho0_kg_m3':1770,'CJ_velocity_m_s':8300,'CJ_energy_density_J_m3':1.01e10,
                    'CJ_pressure_Pa':3.35e10,'JWL_A_B_R1_R2_omega':None,
                    'warning':'Table1 surrogate numerical model differs from experimental Sprangdeg m46; CJdata do not uniquely define JWL coefficients.'}
            if tid=='A04':
                t['agent_input']['target_conditions']={'selected_case':'day1/200g-TNT/B1/repeats1-3',
                    'charge_mass_kg':.2,'charge_dimensions_m':None,
                    'published_conflicting_dimensions_mm':[5,2.5,10],'charge_height_m':1.35,
                    'walls_extent_m':[4,4,2.7],'wall_thickness_m':.2,
                    'source_front_wall_standoff_m':.5,'source_side_wall_offset_m':1.,
                    'B1_downstream_corner_distance_m':.5,'B_gauge_side_wall_offset_m':.35,'gauge_height_m':1.35,
                    'day1_temperature_C':3.8,'day1_pressure_Pa':101000,
                    'coordinate_map':None,'EOS':None,'comparison_window_s':None,
                    'selection_state':'primary_table_fixed_condition_source_dimensions_unresolved'}
            if tid=='A02':
                t['agent_input']['target_conditions']={'facility':'IRSN','charge_mass_kg':.0415,'explosive':'Hexomax',
                    'hemicylinder_diameter_m':.4,'length_m':1.6,'standoff_m':.27,'geometry_reference':'Gavart2023 Figs1-4',
                    'source_height_m':None,'EOS':None,'sensor_table':None,'selection_state':'fixed_candidate_not_complete_contract'}
                audit=ROOT/'references/experiments/round3-digitization/source_physical_audit.json'
                if audit.exists():
                    source=load(audit).get('A02',{})
                    if source.get('verified_source_shape'):
                        t['agent_input']['target_conditions']['source_shape']=source['verified_source_shape']
                        t['agent_input']['target_conditions']['source_definition_evidence']={'path':audit.relative_to(ROOT).as_posix(),'sha256':sha256(audit)}
                        blockers[:]=[r.replace('尚缺源形状/支架高度','半球源形状已由原文确认，尚缺支架高度') for r in blockers]
                        resolved.append('合法全文已确认IRSN半球形Hexomax手工金属模装药及底部起爆；能量当量不替代EOS，支架高度仍未知')
            if tid=='A06':
                t['agent_input']['target_conditions']={'selected_case':'configuration4-PartB/RP83',
                    'street_width_m':.25,'building_height_m':.1,'wood_wall_thickness_m':.01,
                    'RDX_mass_kg':.001031,'PETN_mass_kg':None,
                    'PETN_discrepancy':'70mg prose / 80mg Table1; unresolved',
                    'evidence':'sources/downloaded/fouchier-conference-web-verification.json',
                    'sensor_coordinates_m':None,'EOS':None,'selection_state':'fixed_candidate_not_complete_contract'}
        digitization_status=round3_evidence(tid,g,resolved,blockers,ev)
        if digitization_status=='digitization_review_required':
            t['reference']['experimental_available_form']='R2_published_table_and_R3_extracted_figures_review_pending'
        t['status']='blocked';t['unresolved']=blockers
        t['construction_progress']={'updated_at':DATE,'previous_status':baseline[tid]['status'],
            'observed_run_progress':observed_progress,
            'source_verified':source_ok,'contract_frozen':False,'reference_input_built':bool(group),
            'reference_run_complete':run_ok,'gold_generated':run_ok and source_ok,'gold_validated':False,'ready':False,
            'resolved':resolved,'evidence':ev,'blocked_reasons':blockers,
            'digitization_status':digitization_status,'numerical_review_status':'numerical_review_pending' if group else None}
        dump(ROOT/t['private_contract'],c);dump(ROOT/t['reference']['gold_manifest'],g)
        dump(ROOT/'tasks'/tid/'task.yaml',t)
        progress.append({'task_id':tid,**t['construction_progress']})
    counts={'planned':len(items),'source_verified':sum(r['source_verified'] for r in progress),
        'contract_frozen':sum(r['contract_frozen'] for r in progress),'gold_generated':sum(r['gold_generated'] for r in progress),
        'gold_validated':sum(r['gold_validated'] for r in progress),'ready':sum(r['ready'] for r in progress),
        'blocked':sum(bool(r['blocked_reasons']) for r in progress),
        'reference_inputs_built':sum(r['reference_input_built'] for r in progress),'candidate_complete_runs':sum(r['reference_run_complete'] for r in progress)}
    dump(ROOT/'docs/construction_progress.json',{'date':DATE,'counts':counts,'tasks':progress,
        'count_policy':'Cumulative evidence milestones. Gold generated requires frozen input identity, matching task physical parameters, complete real run and engineering checks; it does not mean validated Gold. Complete contract frozen also requires numerical acceptance thresholds, which remain pending before any Agent scoring.'})
    lines=['# 续建逐题进度（由实际清单生成）','',str(counts),'',
        '| Task ID | 上轮状态 | 当前状态 | 已解决问题 | 仍存阻碍 | 证据路径 |','|---|---|---|---|---|---|']
    for r in progress:
        evidence=', '.join('`'+x['path']+'`' for x in r['evidence']) or '`tasks/'+r['task_id']+'/task.yaml`'
        lines.append('| '+' | '.join([r['task_id'],r['previous_status'],'blocked','；'.join(r['resolved']) or '已复核来源缺口',
            '；'.join(r['blocked_reasons']),evidence])+' |')
    (ROOT/'docs/construction_progress.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    return counts


if __name__=='__main__':print(reconcile())

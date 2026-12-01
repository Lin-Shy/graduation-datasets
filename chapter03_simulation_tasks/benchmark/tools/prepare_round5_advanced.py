"""Explicitly separate experiment-inspired author candidates, not reproductions.

Neither directory is registered as an official A04/A07 reference or experiment.
Model coefficients are copied from the archived C4 tutorial, not fitted to data.
"""
from pathlib import Path
import copy,hashlib,json,math,re,shutil,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from tools.build_gold_cases import header,structured_mesh,control
from tools.prepare_round5_basic import axes_at_spacing
from tools.conservative_source import regions

GROUP='20261025-advanced-author-candidates'
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)}
def candidate(tid):
    name=tid+'-inspired-author-v1';out=ROOT/'references/construction'/GROUP;case=out/name
    if case.exists():raise ValueError('existing_candidate_refused')
    old=ROOT/'references/construction/20261022-fixed-b02'
    shutil.copytree(old/'B02-1',case);b=copy.deepcopy(load(old/'B02-1-build.json'))
    if tid=='A04':
        lo=[-1.5,-1.5,0.];hi=[4.6,4.6,3.4]
        boxes=[([0.,0.,0.],[4.,4.,2.7])]
        centre=[-.5,1.,1.35];mass=.2;probes=[[-.35,-.35,1.35],[.5,-.35,1.35],[1.,-.35,1.35],[1.5,-.35,1.35]]
        end=.005;dx=.2
        source=ROOT/'sources/downloaded/round3-gajewski-fulltext.txt'
        borrowed=['4 m by 4 m external footprint and 2.7 m height','source/gauge height 1.35 m',
                  '0.5 m front-wall standoff and 1 m side offset interpreted in the author coordinate system']
        assumptions=['Rigid solid exterior replaces concrete slab interior; no structural response.',
          '0.2 kg SPHERICAL C4 is an author surrogate, not the experimental TNT brick and not TNT-equivalent calibrated mass.',
          'B-labelled author probe coordinates implement an explicit geometric interpretation, not a verified transcription of all experimental probes.',
          'Ambient 101298 Pa and 300 K are tutorial conditions, not day1 weather; 5 ms is an author diagnostic window.',
          'The printed mm charge dimensions remain unresolved; no mm-to-cm correction is asserted.']
    else:
        lo=[-.6,-.6,0.];hi=[1.8,1.4,.8]
        boxes=[([.2,-.5,0.],[.5,-.15,.45]),([.2,.15,0.],[.45,.55,.6]),
               ([.7,-.55,0.],[.95,-.1,.65]),([.7,.2,0.],[1.05,.6,.4]),
               ([1.2,-.4,0.],[1.5,0.,.5]),([1.25,.3,0.],[1.55,.8,.65])]
        centre=[0.,0.,.3];mass=4*math.pi*.075**3*1601/3
        probes=[[.55,0.,.3],[1.1,.1,.3],[1.65,.1,.3],[.6,.9,.3]];end=.0015;dx=.05
        # Task progress metadata is mutable. Bind the candidate's historical
        # context to immutable captured bytes, never to the live task document.
        source=out/'context/A07-original-task.yaml';source.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT/'tasks/A07/task.yaml',source)
        borrowed=['qualitative irregular-street blast propagation problem only']
        assumptions=['All six building boxes, domain, source and sensors are author-designed dimensions.',
          'This is not Brittle 1:50 geometry and is not Burrows experimental data.',
          'C4 Murnaghan/JWL tutorial model and rigid inviscid walls; no experimental accuracy or structural response claim.']
    geom={'domain_min_m':lo,'domain_max_m':hi,'obstacles_m':boxes,'closed':False,'ground':True,'mesh_spacing_m':dx}
    axes=axes_at_spacing(geom,dx)
    if tid=='A04':
        # Actual locally resolved charge support; no subcell point-source claim.
        for q in range(3):
            axes[q]=sorted(set(axes[q]+[round(centre[q]+i*.02,12) for i in range(-5,6)]))
    def solid(x,y,z):return any(all(a<d<c for a,d,c in zip(l,(x,y,z),h)) for l,h in boxes)
    mesh,report=structured_mesh(axes,solid,True)
    geom.update(axis_boundaries_m=axes,mesh_report=report)
    radius=(mass/(1601*4*math.pi/3))**(1/3)
    source_spec={**b['source'],'centre_m':centre,'sphere_radius_m':radius,'author_mass_kg':mass}
    body,method=regions(geom,source_spec);source_spec['volume_initialisation']=method
    (case/'system/blockMeshDict').write_text(mesh,encoding='utf8')
    (case/'system/setFieldsDict').write_text(header('setFieldsDict')+'defaultFieldValues (volScalarFieldValue alpha.c4 0);\nregions (\n'+body+'\n);\n',encoding='utf8')
    (case/'system/controlDict').write_text(control(end,probes),encoding='utf8')
    phase=(case/'constant/phaseProperties').read_text()
    phase=re.sub(r'points\s*\([^;]*;', 'points (('+' '.join(map(str,centre))+'));',phase)
    (case/'constant/phaseProperties').write_text(phase,encoding='utf8')
    b.update(condition_id=name,geometry=geom,source=source_spec,probes_m=probes,end_time_s=end,
        provenance='EXPERIMENT-INSPIRED AUTHOR-DESIGNED NUMERICAL CANDIDATE; NOT EXPERIMENT DATA',
        intended_official_task=tid,official_task_replacement=False,data_tier='R0_candidate_only',
        candidate_identity=name,plan=[['blockMesh'],['setFields'],['checkMesh']],
        full_solver_plan_pending_numerical_preflight=[['blastFoam']],limitations=assumptions,
        borrowed_from_primary_source=borrowed,source_evidence=[proof(source)],
        experiment_comparison_eligible=False,gold_generated=False,human_approval='pending')
    b['input_files']=[{'path':p.relative_to(case).as_posix(),'sha256':sha256(p)} for p in sorted(case.rglob('*')) if p.is_file()]
    b['input_identity_sha256']=hashlib.sha256(json.dumps(b['input_files'],sort_keys=True).encode()).hexdigest()
    b['condition_id']=name+'-'+b['input_identity_sha256'][:16];b['builder_sha256']=sha256(Path(__file__))
    dump(out/(name+'-build.json'),b)
    return {'group':GROUP,'case':name,'wall_seconds':1200}

if __name__=='__main__':
    jobs=[candidate(t) for t in ('A04','A07')];out=ROOT/'references/construction'/GROUP
    for name in ('run_reference.py','round5_remote_queue.py'):shutil.copyfile(ROOT/'tools'/name,out/name)
    dump(out/'plan.json',{'jobs':jobs,'maximum_total_cpu_jobs':5,'maximum_wall_seconds':14400,
        'disk_reserve_bytes':2*1024**3,'scope':'mesh_source_check_only_no_complete_gold_claim'})
    with tarfile.open(out.with_name(GROUP+'-input.tar.gz'),'w:gz') as tar:
        for p in out.iterdir():tar.add(p,arcname=p.name)
    print({j['case']:load(out/(j['case']+'-build.json'))['geometry']['mesh_report']['cells'] for j in jobs})

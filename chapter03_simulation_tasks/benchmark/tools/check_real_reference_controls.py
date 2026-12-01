"""Component positive/negative controls on a real solver result, not a ready score."""
from pathlib import Path
import argparse
import copy
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
from evaluator.case_validator import validate_configuration
from evaluator.mesh_validator import validate_mesh
from evaluator.execution_validator import validate_execution
from evaluator.output_validator import validate_output
from evaluator.physical_validator import validate_physical
from evaluator.table_metrics import compare_observations
from evaluator.foam_fields import read_field
from evaluator.foam_mesh import read_mesh


def dictionaries(case,contract):
    result={}
    for a in contract['configuration_assertions']+contract['geometry_assertions']:
        argv=['foamDictionary',str(case/a['file']),'-entry',a['entry'],'-value']
        p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
        result[a['file']+':'+a['entry']]={'argv':argv,'exit_code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
    return result


def check(case,contract_path,output):
    contract=load(contract_path);run=load(case.parent/(case.name+'-run.json'));results={}
    with tempfile.TemporaryDirectory(prefix='real-reference-controls-') as temp:
        temp=Path(temp);work=temp/'case';shutil.copytree(case,work)
        logs=temp/'logs';shutil.copytree(case.parent/(case.name+'-logs'),logs)
        evidence={'uid':run['uid'],'commands':[dict(r,log=Path(r['log']).name) for r in run['commands']]}
        evidence['dictionary_entries']=dictionaries(work,contract)
        validators={'C':lambda:validate_configuration(work,contract,evidence),
            'M':lambda:validate_mesh(work,contract,evidence,logs),
            'E':lambda:validate_execution(work,contract,evidence,logs),
            'O':lambda:validate_output(work,contract)[0],'P':lambda:validate_physical(work,contract)}
        for name,validator in validators.items():results['real_reference_'+name]={'passed':not (errors:=validator()),'errors':errors}
        p=work/'0/alpha.c4';saved=p.read_bytes()
        subprocess.run(['foamDictionary',str(p),'-entry','internalField','-set','uniform 0'],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        errors=validate_physical(work,contract)
        results['wrong_initial_charge_mass']={'passed':'initial_phase_mass_mismatch:c4' in errors,'errors':errors}
        p.write_bytes(saved)
        mesh=read_mesh(work/'constant/polyMesh',contract['binary_layout'])
        values=read_field(p,contract['binary_layout'])['internal']
        if len(values)!=mesh['cell_count']:raise ValueError('control_needs_nonuniform_initial_source')
        sphere=contract['initial_phase_mass_constraints'][0]['source_sphere']
        source=next(i for i,a in enumerate(values) if a>0)
        target=next(i for i,a in enumerate(values) if a==0 and
            sum((x-c)**2 for x,c in zip(mesh['cell_centres_m'][i],sphere['centre_m']))>(3*sphere['radius_m'])**2 and
            abs(mesh['cell_volumes_m3'][i]-mesh['cell_volumes_m3'][source])<=128*sys.float_info.epsilon*mesh['cell_volumes_m3'][source])
        values[source],values[target]=values[target],values[source]
        entry='nonuniform List<scalar> '+str(len(values))+' ('+' '.join(format(a,'.17g') for a in values)+')'
        subprocess.run(['foamDictionary',str(p),'-entry','internalField','-set',entry],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        errors=validate_physical(work,contract)
        results['wrong_source_location_same_mass']={'passed':'initial_phase_outside_source_sphere:c4' in errors and
            'initial_phase_mass_mismatch:c4' not in errors,'errors':errors,
            'moved_cell_indices':[source,target],'actual_cell_volumes_m3':[mesh['cell_volumes_m3'][i] for i in (source,target)]}
        p.write_bytes(saved)
        p=work/'0/rho.c4';saved=p.read_bytes()
        subprocess.run(['foamDictionary',str(p),'-entry','internalField','-set','uniform 800.5'],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        errors=validate_physical(work,contract)
        results['wrong_initial_charge_density']={'passed':'initial_phase_density_mismatch:c4' in errors,'errors':errors};p.write_bytes(saved)
        subprocess.run(['foamDictionary',str(p),'-entry','dimensions','-set','[0 0 0 0 0 0 0]'],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        errors=validate_physical(work,contract)
        results['wrong_initial_density_units']={'passed':any('initial_phase_dimensions_mismatch' in e for e in errors),'errors':errors};p.write_bytes(saved)
        p=work/'constant/phaseProperties';saved=p.read_bytes()
        p.write_text(re.sub(r'vDet\s+7850\s*;','vDet 1;',saved.decode()))
        altered={**evidence,'dictionary_entries':dictionaries(work,contract)}
        errors=validate_configuration(work,contract,altered)
        results['wrong_detonation_speed']={'passed':any('c4/initiation/vDet' in e for e in errors),'errors':errors}
        p.write_bytes(saved)
        p=work/'constant/polyMesh/points';saved=p.read_bytes()
        m=re.search(rb'\n\s*\d+\s*\(',saved[saved.index(b'FoamFile'):])
        offset=saved.index(b'FoamFile')+m.end()
        changed=bytearray(saved);x=struct.unpack_from('<d',changed,offset)[0];struct.pack_into('<d',changed,offset,x+.01);p.write_bytes(changed)
        errors=validate_mesh(work,contract,evidence,logs)
        results['wrong_actual_geometry']={'passed':bool(errors),'errors':errors};p.write_bytes(saved)
        p=logs/'log.blastFoam';saved=p.read_bytes()
        text=saved.decode();times=list(re.finditer(r'^Time = .*$',text,re.M));cut=times[len(times)//2].start()
        p.write_text(text[:cut]+'\nEnd\n')
        errors=validate_execution(work,contract,evidence,logs)
        results['short_physical_time']={'passed':'solver_log_time_incomplete' in errors,'errors':errors};p.write_bytes(saved)
        errors=validate_execution(work,contract,{'uid':run['uid'],'success':True},logs)
        results['self_reported_success']={'passed':'no_solver_process_receipt' in errors,'errors':errors}
        p=work/'postProcessing/probes/0/p';saved=p.read_bytes();p.unlink()
        errors=validate_output(work,contract)[0]
        results['missing_pressure']={'passed':bool(errors),'errors':errors};p.write_bytes(saved)
        for key,val in [('input_pressure_unit','kPa'),('input_pressure_definition','unknown')]:
            bad=copy.deepcopy(contract);bad['probes'][0][key]=val
            errors=validate_output(work,bad)[0]
            results[key]={'passed':bool(errors),'errors':errors}
        absent=compare_observations(None,{},{});results['missing_experiment']={'passed':absent['status']=='not_evaluable','result':absent}
    report={'kind':'actual_solver_result_component_controls','case':str(case),'contract_sha256':sha256(contract_path),
        'harness_sha256':sha256(Path(__file__)),
        'validator_source_files':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p)} for p in sorted((ROOT/'evaluator').glob('*.py'))],
        'run_sha256':sha256(case.parent/(case.name+'-run.json')),'results':results,
        'passed':all(x['passed'] for x in results.values()),
        'limitation':'Does not approve scientific validity, freeze thresholds, perform official N scoring or promote readiness.'}
    dump(output,report);print(json.dumps(report,indent=2));return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--case',type=Path,required=True);p.add_argument('--contract',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raise SystemExit(0 if check(a.case,a.contract,a.output)['passed'] else 1)

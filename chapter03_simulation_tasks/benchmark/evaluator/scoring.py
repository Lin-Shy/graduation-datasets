from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import math
from . import __version__
from .task_loader import ROOT,load,safe_path,sha256
from .schemas import STAGES,validate_task,validate_contract
from .case_validator import validate_configuration
from .mesh_validator import validate_mesh
from .execution_validator import validate_execution
from .output_validator import validate_output,read_csv_series
from .physical_validator import validate_physical
from .numerical_metrics import nmse,rmse
from .experimental_metrics import compare_history,summarize_ape
from .table_metrics import compare_observations
from .experimental_reference import compare_reference


def verify_files(root,records):
    errors=[]
    if not records:return ['empty_hash_manifest']
    for record in records:
        try:
            p=safe_path(root,record['path'])
            if not p.is_file() or sha256(p)!=record['sha256']:errors.append('hash_mismatch:'+record['path'])
        except (ValueError,OSError,KeyError) as e:errors.append('invalid_hash_record:'+str(e))
    return errors


def reference_gate(t,root):
    errors=validate_task(t)
    if t.get('status')!='ready':return ['task_not_ready:'+str(t.get('status'))]
    try:
        c=load(safe_path(root,t['private_contract']))
        errors+=validate_contract(c)
        gold=load(safe_path(root,t['reference']['gold_manifest']))
        if gold.get('status')!='reference_validated' or gold.get('condition_id')!=c.get('condition_id'):errors.append('gold_not_validated_or_condition_mismatch')
        for key in ('solver_commit','environment','run_evidence','human_review','sensitivity_review','self_score','negative_controls','repeatability','isolation'):
            if not gold.get(key):errors.append('gold_missing:'+key)
        for key in ('human_review','sensitivity_review','self_score','negative_controls','repeatability','isolation'):
            proof=gold.get(key)
            state='approved' if key=='human_review' else 'passed'
            if not isinstance(proof,dict) or proof.get('status')!=state:
                errors.append('gold_unapproved_evidence:'+key);continue
            if key=='human_review' and not proof.get('reviewer'):errors.append('gold_missing_reviewer')
            errors+=['gold_evidence:'+key+':'+e for e in verify_files(root,proof.get('files',[]))]
        if gold.get('solver_commit')!=t['runtime']['blastfoam_commit']:errors.append('gold_solver_commit_mismatch')
        errors+=verify_files(root,gold.get('files',[]))
        errors+=verify_files(root,t.get('readiness_evidence',[]))
        expected=set(x['sensor_id'] for x in c.get('probes',[]))
        if expected!={x['sensor_id'] for x in gold.get('series',[])}:errors.append('gold_sensor_set_mismatch')
        if expected!={x['sensor_id'] for x in c.get('comparisons',[])}:errors.append('comparison_sensor_set_mismatch')
    except (ValueError,OSError,KeyError,TypeError) as e:errors.append('invalid_reference:'+str(e))
    return errors


def attach_experimental_comparisons(result,gold,series,root,*,agent_available):
    """Gold scientific accuracy remains available when an Agent run fails."""
    experiments=gold.get('experiments',[])
    if not experiments:
        result['experiment_metrics']={'status':'not_applicable','reason':'no_condition_matched_experimental_reference'}
        return
    result['experiment_metrics']={}
    used=set()
    for index,experiment in enumerate(experiments):
        reference=experiment.get('reference') if experiment.get('form') in {'published_scalar_table','digitized_scalar_table'} else experiment.get('series')
        sid=experiment.get('sensor_id') or (reference or {}).get('sensor_id')
        rid=experiment.get('reference_id',sid)
        if rid in used:rid=f'{sid}:{index+1}'
        used.add(rid)
        metrics={'sensor_id':sid,'reference_id':rid}
        for kind in ('gold_vs_experiment','agent_vs_experiment'):
            if kind=='agent_vs_experiment' and (not agent_available or sid not in series):
                metrics[kind]={'status':'missing_due_to_agent_failure','comparison_kind':kind,'formal_scoring_eligible':False}
                result['missing_metrics'].append({'sensor_id':sid,'reference_id':rid,'comparison_kind':kind,'status':'missing_due_to_agent_failure'})
                continue
            try:
                if reference is None:raise ValueError('missing_experimental_reference')
                if kind=='gold_vs_experiment':
                    prediction=next(g for g in gold['series'] if g['sensor_id']==sid)
                else:prediction=series[sid]
                metrics[kind]=compare_reference(reference,prediction,experiment['contract'],comparison_kind=kind,root=root)
            except (ValueError,OSError,KeyError,StopIteration,TypeError) as error:
                metrics[kind]={'status':'not_evaluable','formal_scoring_eligible':False,'comparison_kind':kind,'reasons':[str(error)]}
        result['experiment_metrics'][rid]=metrics
        for row in result['per_sensor_metrics']:
            if row['sensor_id']==sid:
                row.setdefault('experimental_references',{})[rid]=metrics
    summary={}
    def select_scalar_rows(side,history_name,table_name):
        # Fixed source priority; never select the reference with smaller error.
        # Multiple trials at the same tier need an explicit aggregation contract.
        grouped=defaultdict(list)
        for rid,row in result['experiment_metrics'].items():
            value=row[side]
            metric=value.get(history_name,value.get('metrics',{}).get(table_name))
            if metric is not None:
                grouped[row['sensor_id']].append(({'R1':0,'R2':1,'R3':2}.get(value.get('data_tier'),3),rid,metric))
        selected=[];sources={};ambiguous=[]
        for sid,rows in grouped.items():
            best=min(row[0] for row in rows)
            preferred=[row for row in rows if row[0]==best]
            if len(preferred)!=1:
                ambiguous.append(sid);continue
            _,rid,metric=preferred[0]
            selected.append(metric);sources[sid]=rid
        return selected,sources,ambiguous
    for side in ('agent_vs_experiment','gold_vs_experiment'):
        values=[row[side] for row in result['experiment_metrics'].values()]
        available=[v for v in values if v.get('status') in {'ok','partial'}]
        summary[side]={'total_sensors':len({row.get('sensor_id') for row in result['experiment_metrics'].values()}),
            'total_references':len(experiments),'available_references':len(available),
            'available_sensors':len({row.get('sensor_id') for row in result['experiment_metrics'].values() if row[side].get('status') in {'ok','partial'}}),
            'scalar_reference_policy':'R1_then_R2_then_R3_per_sensor;equal_tier_references_require_explicit_trial_aggregation',
            'status':'ok' if len(available)==len(experiments) and all(v.get('status')=='ok' for v in values) else 'partial' if available else 'not_evaluable'}
        for name in ('peak_ape_percent','impulse_ape_percent'):
            table_name='peak_overpressure_error' if name.startswith('peak') else 'positive_impulse_error'
            rows,sources,ambiguous=select_scalar_rows(side,name,table_name)
            scalar=summarize_ape(rows)
            scalar.update(reference_ids=sources,ambiguous_sensors=ambiguous)
            summary[side][name.replace('ape','ape_or_mape')]=scalar
        # Arrival metrics have different low-level representations; convert the
        # history value to the same status/value structure before source selection.
        for row in result['experiment_metrics'].values():
            if 'arrival_error_s' in row[side]:
                row[side]['arrival_error']={'status':'ok','value':row[side]['arrival_error_s'],'unit':'s'}
        arrival_rows,arrival_sources,arrival_ambiguous=select_scalar_rows(side,'arrival_error','arrival_time_error')
        arrival=[row['value'] for row in arrival_rows if row.get('status')=='ok']
        summary[side]['arrival_MAE_s']=math.fsum(arrival)/len(arrival) if arrival else None
        summary[side]['arrival_reference_ids']=arrival_sources
        summary[side]['arrival_ambiguous_sensors']=arrival_ambiguous
    result['experiment_summary']=summary


def evaluate(t,case,evidence_root,root=ROOT):
    case=Path(case).resolve();evidence_root=Path(evidence_root).resolve()
    result={'task_id':t['id'],'level':t['level'],'split':t['split'],'source_family_id':t['source_family_id'],
            'benchmark_version':'v1.0','comparison_kind':'agent_vs_gold','evaluability':'not_evaluable','strict_pass':None,
            'stage_pass':dict.fromkeys(STAGES),'gold_metrics':{},'experiment_metrics':{},'per_sensor_metrics':[],
            'missing_metrics':[],'failure_reasons':[],'evidence_paths':[],'reference_hashes':{},
            'evaluator_version':__version__,'reference_policy':t.get('protocol_id','docs_only')}
    gate=reference_gate(t,root)
    if gate:
        result['failure_reasons']=gate
        if t.get('status')=='ready':result['evaluability']='invalid_reference'
        return result
    result['evaluability']='ready'
    result['strict_pass']=False
    contract=load(safe_path(root,t['private_contract']))
    gold=load(safe_path(root,t['reference']['gold_manifest']))
    result['reference_hashes']={r['path']:r['sha256'] for r in gold['files']}
    try:
        if evidence_root.is_relative_to(case) or case.is_relative_to(evidence_root):raise ValueError('evidence_must_be_outside_agent_case')
        evidence=load(evidence_root/'evidence.json')
        if evidence.get('task_id')!=t['id'] or evidence.get('contract_sha256')!=sha256(safe_path(root,t['private_contract'])):raise ValueError('receipt_task_or_contract_mismatch')
        if evidence.get('initial_input_sha256')!=contract['initial_input_sha256']:raise ValueError('initial_input_mismatch')
        for row in evidence.get('case_files',[]):safe_path(case,row['path'])
        errors=verify_files(case,evidence.get('case_files',[]))+verify_files(evidence_root,evidence.get('evidence_files',[]))
        actual={p.relative_to(case).as_posix() for p in case.rglob('*') if p.is_file()}
        if actual!={r['path'] for r in evidence.get('case_files',[])}:errors.append('case_manifest_incomplete')
        if errors:raise ValueError(';'.join(errors))
        result['evidence_paths']=[str(evidence_root/'evidence.json')]
    except (ValueError,OSError,KeyError) as e:
        result['stage_pass']=dict.fromkeys(STAGES,False)
        result['failure_reasons']=['untrusted_or_missing_execution_evidence:'+str(e)]
        attach_experimental_comparisons(result,gold,{},root,agent_available=False)
        return result
    validators={
        'configuration':lambda:validate_configuration(case,contract,evidence),
        'mesh':lambda:validate_mesh(case,contract,evidence,evidence_root),
        'execution':lambda:validate_execution(case,contract,evidence,evidence_root),
        'physical':lambda:validate_physical(case,contract),
    }
    for stage,validator in validators.items():
        try:errors=validator()
        except (ValueError,OSError,KeyError,TypeError) as e:errors=[str(e)]
        result['stage_pass'][stage]=not errors
        result['failure_reasons'] += [stage+':'+e for e in errors]
    errors,series=validate_output(case,contract)
    result['stage_pass']['output']=not errors
    result['failure_reasons'] += ['output:'+e for e in errors]
    numeric_errors=[]
    # Validate each reference independently before using candidate failures as explanations.
    for target in gold['series']:
        sid=target['sensor_id']
        comparison=next(x for x in contract['comparisons'] if x['sensor_id']==sid)
        try:
            reference=read_csv_series(root,target)
            self_metrics=compare_history(reference,reference,comparison)
            if comparison['metric']=='nmse':
                try:
                    nmse(self_metrics['aligned']['reference_pa'],self_metrics['aligned']['reference_pa'],minimum_energy=comparison['minimum_energy_pa2'])
                except ValueError as error:
                    if not str(error).startswith('near_zero_reference_energy') or not comparison.get('absolute_fallback'):raise
        except (ValueError,OSError,KeyError) as e:
            result['evaluability']='invalid_reference';result['strict_pass']=None
            result['failure_reasons'].append('invalid_gold_series:'+sid+':'+str(e))
            return result
        if sid not in series:
            numeric_errors.append('missing_agent_sensor:'+sid);continue
        try:
            metrics=compare_history(reference,series[sid],comparison)
            aligned=metrics.pop('aligned')
            if comparison['metric']=='nmse':
                try: metrics['nmse']=nmse(aligned['reference_pa'],aligned['prediction_pa'],minimum_energy=comparison['minimum_energy_pa2'])
                except ValueError as error:
                    if not str(error).startswith('near_zero_reference_energy'):raise
                    fallback=comparison.get('absolute_fallback')
                    if not fallback:raise
                    metrics['rmse']=rmse(aligned['reference_pa'],aligned['prediction_pa'])
                    passed=metrics['rmse']<=fallback['maximum_rmse_pa']
                else:passed=metrics['nmse']<=comparison['maximum']
            elif comparison['metric']=='rmse':
                metrics['rmse']=rmse(aligned['reference_pa'],aligned['prediction_pa'])
                passed=metrics['rmse']<=comparison['maximum']
            else:
                value=metrics[comparison['metric']]
                if isinstance(value,dict):
                    if value['status']!='ok':raise ValueError('gold_metric_not_applicable')
                    value=value['value']
                passed=value<=comparison['maximum']
            if not passed:numeric_errors.append('gold_disagreement:'+sid)
            result['gold_metrics'][sid]=metrics
            result['per_sensor_metrics'].append({'sensor_id':sid,'gold':metrics,'aligned':aligned})
        except (ValueError,KeyError) as e:numeric_errors.append(sid+':'+str(e))
    result['stage_pass']['gold_numeric']=not numeric_errors
    result['failure_reasons']+=['gold_numeric:'+e for e in numeric_errors]
    result['strict_pass']=all(result['stage_pass'].values())
    attach_experimental_comparisons(result,gold,series,root,agent_available=result['stage_pass']['execution'])
    return result


def aggregate(results):
    keys=[(r['task_id'],r['split'],r['reference_policy']) for r in results]
    if len(keys)!=len(set(keys)):raise ValueError('duplicate_task_submission:aggregate_repetitions_separately')
    groups=defaultdict(list)
    for r in results:groups[(r['split'],r['reference_policy'])].append(r)
    output={}
    for (split,policy),rows in groups.items():
        eligible=[r for r in rows if r['evaluability']=='ready']
        rates={}
        for level in ('basic','advanced'):
            subset=[r for r in eligible if r['level']==level]
            rates[level]={'numerator':sum(bool(r['strict_pass']) for r in subset),'denominator':len(subset),
                          'SSR':sum(bool(r['strict_pass']) for r in subset)/len(subset) if subset else None}
        output[split+':'+policy]={'submitted':len(rows),'evaluable':len(eligible),'not_evaluable':len(rows)-len(eligible),
             'SSR':sum(bool(r['strict_pass']) for r in eligible)/len(eligible) if eligible else None,
             'by_level':rates,'SSR_Balanced':sum(rates[l]['SSR'] for l in rates)/2 if all(rates[l]['SSR'] is not None for l in rates) else None,
             'marginal_stage_rates':{s:sum(r['stage_pass'][s] is True for r in eligible)/len(eligible) if eligible else None for s in STAGES},
             'by_source_family':{f:{'denominator':len([r for r in eligible if r['source_family_id']==f]),
                                   'passed':sum(bool(r['strict_pass']) for r in eligible if r['source_family_id']==f)} for f in {r['source_family_id'] for r in rows}}}
    return output

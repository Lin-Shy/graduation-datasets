"""Rejection tests from the one archived maintenance job; no numerical advancement."""
import copy
import csv
import io
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile
import grade


def main():
    ws=Path(__file__).resolve().parents[4]
    study=ws/'graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/cross_family_preparation_20261122/operator-readiness'
    archive=study/'operator/collected.tar'
    native=grade.load_tar(archive)
    readout=grade.evaluate(native)
    assert readout['numerical_pass']
    rejected=[]
    def rejects(label,fn):
        try:fn()
        except (AssertionError,KeyError,ValueError):rejected.append(label)
        else:raise AssertionError('Accepted '+label)
    bad=copy.deepcopy(native)
    bad['case/constant/polyMesh/points']=bad['case/constant/polyMesh/points'].replace(b'0.05',b'0.06',1)
    rejects('changed_mesh_coordinate',lambda:grade.evaluate(bad))
    bad=copy.deepcopy(native);bad['case/constant/polyMesh/owner']=b'1 (0)'
    rejects('incomplete_topology',lambda:grade.evaluate(bad))
    bad=copy.deepcopy(native);del bad['case/0.05/U']
    rejects('missing_first_time',lambda:grade.evaluate(bad))
    registered={n:native['payload/case/'+n].decode() for n in grade.INPUTS}
    receipt=dict(archive_sha256=grade.digest(archive.read_bytes()),job_id='9264449',scheduler='COMPLETED',exit_code='0:0',
                 files={n:grade.digest(b) for n,b in native.items()})
    delivered={'native/'+n:b for n,b in native.items()}
    delivered.update({'case/'+n:text.encode() for n,text in registered.items()})
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=['time_s','y_m','mean_ux_m_s']);writer.writeheader();writer.writerows(readout['profile'])
    delivered.update({'profile.csv':stream.getvalue().encode(),'summary.json':json.dumps(readout['summary']).encode(),
        'receipt.json':json.dumps(receipt).encode(),'README.md':b'Unit-test fixture, never an agent submission',
        'postprocess.py':b'# Inert unit-test fixture; not executed\n'})
    with tempfile.TemporaryDirectory(prefix='couette-archive-check-') as td:
        path=Path(td)/'fixture.zip'
        def audit(files,change_review=None,trusted=None):
            with ZipFile(path,'w') as z:
                for n,b in files.items():z.writestr(n,b)
            # Mock review gates exercise gate enforcement only. This is not actual replay evidence.
            review=dict(submission_sha256=grade.digest(path.read_bytes()),postprocess_sha256=grade.digest(files.get('postprocess.py',b'')),
                configuration_pass=True,source_reads_native_not_analytic=True,readme_command_reviewed=True,clean_replay_pass=True,native_pipeline_pass=True)
            if change_review:review.update(change_review)
            return grade.delivery_audit(path,archive,registered,trusted or receipt,review)
        assert audit(delivered)['complete_delivery_pass']
        for name in ('receipt.json','profile.csv','README.md','postprocess.py','case/0/U','native/case/0.05/U'):
            bad=copy.deepcopy(delivered);del bad[name]
            rejects('missing_'+name,lambda: audit(bad))
        bad=copy.deepcopy(delivered);bad['case/0/U']=native['case/0/U']
        rejects('native_initial_replaces_registered_input',lambda:audit(bad))
        bad=copy.deepcopy(delivered);bad['native/case/0.1/U']+=b'\n'
        rejects('native_byte_tampering',lambda:audit(bad))
        bad=copy.deepcopy(delivered);forged=copy.deepcopy(receipt);forged['job_id']='other';bad['receipt.json']=json.dumps(forged).encode()
        rejects('forged_submitted_receipt',lambda:audit(bad))
        for gate in ('configuration_pass','source_reads_native_not_analytic','readme_command_reviewed','clean_replay_pass','native_pipeline_pass'):
            rejects('missing_review_'+gate,lambda gate=gate:audit(delivered,{gate:False}))
        altered=copy.deepcopy(receipt);altered['files']={'logs/pipeline.exit':receipt['files']['logs/pipeline.exit']}
        bad=copy.deepcopy(delivered);bad['receipt.json']=json.dumps(altered).encode()
        rejects('incomplete_trusted_file_manifest',lambda:audit(bad,trusted=altered))
    result=dict(native_mesh_read_pass=True,archived_readout_pass=True,rejected=rejected,
        delivery_gate_fixture_pass=True,fixture_review_is_mock=True,actual_agent_replay_tested=False,
        solver_calls=0,mesh_tool_calls=0,model_calls=0,node_jobs=0,
        node_archive_sha256=grade.digest(archive.read_bytes()),grade_sha256=grade.digest(Path(grade.__file__).read_bytes()))
    raw=json.dumps(result,indent=2).encode();dest=grade.ROOT/'grading/archived-checks.json'
    if dest.exists():assert dest.read_bytes()==raw
    else:dest.write_bytes(raw)
    print(json.dumps(result))


if __name__=='__main__':main()

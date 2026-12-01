"""Parser and rejection checks with analytic fixtures; no solver or mesh generation."""
import copy
import io
import csv
import json
from unittest.mock import patch
import grade


def encode(values,components):
    kind='vector' if components==3 else 'scalar'
    content='\n'.join('('+' '.join(map(str,row))+')' if components==3 else str(row[0]) for row in values)
    return f'internalField nonuniform List<{kind}> {len(values)} (\n{content}\n);'.encode()


def main():
    assert grade.field(b'internalField uniform (0 0 0);',3,128)==[[0.,0.,0.]]*128
    assert grade.field(b'internalField uniform 0;',1,128)==[[0.]]*128
    assert grade.outer_list(b'FoamFile {format ascii;} 3 (0 1 2)')==(3,'0 1 2')
    rejected=[]
    def reject(name,fn):
        try:
            fn()
        except (AssertionError,ValueError,KeyError):
            rejected.append(name)
        else:
            raise AssertionError('Accepted counterexample: '+name)
    reject('binary',lambda:grade.field(b'FoamFile {format binary;} internalField uniform 0;',1,128))
    reject('wrong_count',lambda:grade.field(b'internalField nonuniform List<scalar> 2 (0 0);',1,128))
    reject('nonfinite',lambda:grade.field(b'internalField uniform 1e999;',1,128))
    # This is a mock coordinate map for testing readout gates, not generated mesh data.
    coords=[[(ix+.5)*.025,(iy+.5)*.1/64,.005] for iy in range(64) for ix in range(2)]
    indices=[(ix,iy) for iy in range(64) for ix in range(2)]
    native={'case/constant/polyMesh/'+n:b'mocked only' for n in ('points','faces','owner','neighbour','boundary')}
    native.update({'case/0/U':b'internalField uniform (0 0 0);','case/0/p':b'internalField uniform 0;'})
    for t in (.05,.1):
        native[f'case/{t}/U']=encode([[grade.analytic(c[1],t),0,0] for c in coords],3)
        native[f'case/{t}/p']=b'internalField uniform 0;'
    with patch.object(grade,'centres',return_value=(coords,indices)):
        expected=grade.evaluate(native)
        assert expected['numerical_pass']
        for name,mutate in [
            ('steady_instead_of_transient',lambda c:[.2*c[1]/.1,0,0]),
            ('wrong_sign',lambda c:[-grade.analytic(c[1],.05),0,0]),
            ('transverse_velocity',lambda c:[grade.analytic(c[1],.05),2e-6,0]),
            ('x_spread',lambda c:[grade.analytic(c[1],.05)+(2e-6 if c[0]>.025 else 0),0,0])]:
            bad=copy.deepcopy(native);bad['case/0.05/U']=encode([mutate(c) for c in coords],3)
            assert not grade.evaluate(bad)['numerical_pass'];rejected.append(name)
        missing=copy.deepcopy(native);del missing['case/0.05/p']
        reject('missing_time_field',lambda:grade.evaluate(missing))
        bad=copy.deepcopy(native);bad['case/0/U']=b'internalField uniform (0.1 0 0);'
        reject('wrong_initial_state',lambda:grade.evaluate(bad))
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=['time_s','y_m','mean_ux_m_s']);writer.writeheader();writer.writerows(expected['profile'])
    profile=stream.getvalue().encode();summary=json.dumps(expected['summary']).encode()
    grade.compare_outputs(profile,summary,expected)
    reject('profile_row_order',lambda:grade.compare_outputs(('\n'.join(stream.getvalue().splitlines()[::-1])).encode(),summary,expected))
    bad=copy.deepcopy(expected['summary']);bad['times'][0]['volume_mean_ux_m_s']+=1e-6
    reject('incorrect_summary',lambda:grade.compare_outputs(profile,json.dumps(bad).encode(),expected))
    result=dict(analytic_fixture_pass=True,rejected=rejected,solver_calls=0,mesh_tool_calls=0,
                native_mesh_parser_verified=False,scope='Offline parser and numeric/readout gates; full provenance/replay awaits node archive',
                grade_sha256=grade.digest(grade.Path(grade.__file__).read_bytes()))
    output=grade.ROOT/('grading/offline-checks-'+result['grade_sha256'][:12]+'.json')
    raw=json.dumps(result,indent=2).encode()
    if output.exists():assert output.read_bytes()==raw
    else:output.write_bytes(raw)
    print(json.dumps(result))


if __name__=='__main__':main()

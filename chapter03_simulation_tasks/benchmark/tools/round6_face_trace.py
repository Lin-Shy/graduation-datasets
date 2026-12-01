"""Observe Kurganov interpolation only during the original C4 activation flux."""
from pathlib import Path
import json,shlex,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import sha256
out=ROOT/'references/review/round6/native-face-trace-build-v3';out.mkdir(exist_ok=False)
old=ROOT/'references/review/round6/native-trace-build'
source=(ROOT/'references/review/round6/native-activation-trace-build-v3/thermoTrace.C').read_text()
source=source.replace('void Foam::twoPhaseFluidBlastThermo::calculate()',
    'static bool r6activationFluxContext=false;\nstatic long r6activationFluxCall=0;\nvoid Foam::twoPhaseFluidBlastThermo::calculate()',1)
needle='    volScalarField deltaAlphaRhoLambda(fvc::div(alphaRhoPhiPtr_(), lambda_));'
assert source.count(needle)==1
source=source.replace(needle,'    r6activationFluxContext=true;r6activationFluxCall=r6actcall;\n'+needle+'\n    r6activationFluxContext=false;',1)
native=ROOT/'references/review/round6/native-flux-paths/src/finiteVolume/fluxSchemes/fluxSchemes/Kurganov/KurganovFluxScheme.C'
s=native.read_text();body=s[s.index('Foam::scalar Foam::fluxSchemes::Kurganov::interpolate'):];body=body[:body.index('// *************************************************************************')]
needle='    if (mag(phi) > small)'
setup=r'''
    auto r6write=[&](scalar value){
      if(!r6activationFluxContext || patchi!=-1)return;
      label owner=mesh_.owner()[facei],neighbour=mesh_.neighbour()[facei];
      if(owner!=3347 && neighbour!=3347 && owner!=3348 && neighbour!=3348)return;
      static std::ofstream output("faceTrace-lambda.csv");static bool first=true;
      if(first){output.precision(17);output<<"time_s,activation_call,face,owner,neighbour,fOwn,fNei,aphivOwn,aphivNei,phi_sum,interpolated_lambda,C4_mass_flux_kg_s,lambda_mass_flux_kg_s\n";first=false;}
      scalar massFlux=mesh_.lookupObject<surfaceScalarField>("alphaRhoPhi.c4")[facei];
      output<<mesh_.time().value()<<','<<r6activationFluxCall<<','<<facei<<','<<owner<<','<<neighbour<<','<<fOwn<<','<<fNei<<','<<aphivOwn<<','<<aphivNei<<','<<phi<<','<<value<<','<<massFlux<<','<<massFlux*value<<'\n';output.flush();
    };
'''
assert body.count(needle)==1;body=body.replace(needle,setup+needle,1)
needle='        return (fOwn*aphivOwn + fNei*aphivNei)/phi;'
body=body.replace(needle,'        scalar value=(fOwn*aphivOwn + fNei*aphivNei)/phi;\n        r6write(value);return value;',1)
fallback='''    return
        getValue(facei, patchi, aOwn_)*fOwn
      + getValue(facei, patchi, aNei_)*fNei;'''
assert body.count(fallback)==1
body=body.replace(fallback,'''    scalar fallback=getValue(facei, patchi, aOwn_)*fOwn + getValue(facei, patchi, aNei_)*fNei;
    r6write(fallback);return fallback;''',1)
source+='\n#include "KurganovFluxScheme.H"\n'+body
(out/'thermoTrace.C').write_text(source,encoding='utf8')
remote='/home/agent/principia/benchmark-build/diagnostic-20261027-face-trace-v3';code=(old/'remote-build.py').read_text()
with tarfile.open(out/'input.tar','w') as tar:tar.add(out/'thermoTrace.C',arcname='thermoTrace.C')
r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code,remote,sha256(old/'native/twoPhaseFluidBlastThermo.C')])],input=(out/'input.tar').read_bytes(),capture_output=True,timeout=420)
(out/'transport.stderr.log').write_bytes(r.stderr)
if r.returncode:raise SystemExit(r.stderr.decode(errors='replace'))
subprocess.run(['scp','-q','yan_yun_agent:'+remote+'/build-evidence.tar.gz',str(out/'build-evidence.tar.gz')],check=True)
with tarfile.open(out/'build-evidence.tar.gz') as tar:
    for m in tar.getmembers():
        if Path(m.name).is_absolute() or '..' in Path(m.name).parts or not(m.isfile() or m.isdir()):raise ValueError('unsafe_evidence')
    tar.extractall(out,filter='data')
d=json.loads(r.stdout);print('face trace build',d['exit_code'],d['library_sha256'])

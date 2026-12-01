"""Build an observation-only activation/RK trace beside the original thermo trace."""
from pathlib import Path
import json,shlex,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import sha256
out=ROOT/'references/review/round6/native-activation-trace-build-v3';out.mkdir(exist_ok=False)
old=ROOT/'references/review/round6/native-trace-build'
native=next(p for p in (ROOT/'references/review/round6/native-execution-paths/src').rglob('activationModel.C') if 'lnInclude' not in p.parts)
s=native.read_text();start=s.index('void Foam::activationModel::solve()');end=s.index('\nFoam::tmp<Foam::volScalarField> Foam::activationModel::initESource()',start);body=s[start:end]
needle='    dimensionedScalar smallRho("small", dimDensity, 1e-10);'
setup=r'''
    static std::ofstream r6act("activationTrace-summary.csv"),r6acell("activationTrace-cells.csv");
    static label r6actcall=0;++r6actcall;
    if(r6actcall==1){
      r6act<<"time_s,call,RK_step,stage,phase_mass_kg,activated_mass_kg,lambda_min,lambda_max\n";
      r6acell<<"time_s,call,RK_step,stage,cell,alphaRho,prevIterAlphaRho,lambda,lambda_enter,dt_s,div_alphaRhoPhi_lambda,ddtLambda_before_advection\n";
      r6act.precision(17);r6acell.precision(17);
    }
    scalarField r6enter(lambda_.primitiveField());
    scalarField r6div(lambda_.size(),0.0),r6ddt(lambda_.size(),0.0);
    auto r6log=[&](const char* stage){
      scalar m=0,b=0;
      forAll(lambda_,i){scalar w=alphaRhoPtr_()[i]*mesh().V()[i];m+=w;b+=w*lambda_[i];}
      r6act<<mesh().time().value()<<','<<r6actcall<<','<<this->step()<<','<<stage<<','<<m<<','<<b<<','<<min(lambda_).value()<<','<<max(lambda_).value()<<'\n';
      forAll(lambda_,i){
        if(alphaRhoPtr_()[i]>1e-10 && (mag(lambda_[i]-r6enter[i])>1e-6 || i==3347 || i==3348))
          r6acell<<mesh().time().value()<<','<<r6actcall<<','<<this->step()<<','<<stage<<','<<i<<','<<alphaRhoPtr_()[i]<<','<<alphaRhoPtr_().prevIter()[i]<<','<<lambda_[i]<<','<<r6enter[i]<<','<<dT.value()<<','<<r6div[i]<<','<<r6ddt[i]<<'\n';
      }
      r6act.flush();r6acell.flush();
    };
    r6log("enter");
'''
assert body.count(needle)==1;body=body.replace(needle,needle+setup,1)
body=body.replace('    const volScalarField lambdaOld(lambda_);','    const volScalarField lambdaOld(lambda_);\n    r6log("after_storeAndBlendOld");',1)
body=body.replace('    this->storeAndBlendDelta(deltaAlphaRhoLambda);','    r6div=deltaAlphaRhoLambda.primitiveField();r6log("raw_Riemann_divergence");\n    this->storeAndBlendDelta(deltaAlphaRhoLambda);\n    r6div=deltaAlphaRhoLambda.primitiveField();r6log("RK_blended_Riemann_divergence");',1)
body=body.replace('    volScalarField& ddtLambda = ddtLambda_.ref();','    volScalarField& ddtLambda = ddtLambda_.ref();\n    r6ddt=ddtLambda.primitiveField();',1)
body=body.replace('    this->correct();','    r6log("before_correct1");\n    this->correct();\n    r6log("after_correct1");',1)
body=body.replace('    //- Solve advection','    r6log("before_advection");\n    //- Solve advection',1)
body=body.replace('    //- Compute actual delta','    r6log("after_advection");\n    //- Compute actual delta',1)
needle='    lambda_.correctBoundaryConditions();';pos=body.rfind(needle);body=body[:pos]+body[pos:].replace(needle,needle+'\n    r6log("final");',1)
source=(old/'thermoTrace.C').read_text()+'\n#include "activationModel.H"\n#include "fvcDiv.H"\n'+body
(out/'thermoTrace.C').write_text(source,encoding='utf8')
remote='/home/agent/principia/benchmark-build/diagnostic-20261027-activation-trace-v3'
code=(old/'remote-build.py').read_text()
with tarfile.open(out/'input.tar','w') as tar:tar.add(out/'thermoTrace.C',arcname='thermoTrace.C')
r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code,remote,sha256(old/'native/twoPhaseFluidBlastThermo.C')])],input=(out/'input.tar').read_bytes(),capture_output=True,timeout=420)
(out/'transport.stderr.log').write_bytes(r.stderr)
if r.returncode:raise SystemExit(r.stderr.decode(errors='replace'))
subprocess.run(['scp','-q','yan_yun_agent:'+remote+'/build-evidence.tar.gz',str(out/'build-evidence.tar.gz')],check=True)
with tarfile.open(out/'build-evidence.tar.gz') as tar:
    for m in tar.getmembers():
        if Path(m.name).is_absolute() or '..' in Path(m.name).parts or not(m.isfile() or m.isdir()):raise ValueError('unsafe_evidence')
    tar.extractall(out,filter='data')
d=json.loads(r.stdout);print('activation trace build',d['exit_code'],d['library_sha256'])

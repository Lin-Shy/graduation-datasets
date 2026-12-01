"""Build an isolated ELF method interposer; upstream files stay untouched."""
from pathlib import Path
import json,shlex,subprocess,sys,tarfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256
out=ROOT/'references/review/round6/native-trace-build';out.mkdir(parents=True,exist_ok=True)
remote='/home/agent/principia/benchmark-build/diagnostic-20261027-thermo-trace-v1'
original=ROOT/'references/review/round5/native-sampling-thermo/twoPhaseFluidBlastThermo.C'
src=original.read_text();start=src.index('void Foam::twoPhaseFluidBlastThermo::calculate()');end=src.index('// * * *',start);body=src[start:end].rstrip()
setup=r'''
    static std::ofstream r6summary("thermoTrace-summary.csv");
    static std::ofstream r6details("thermoTrace-cells.csv");
    static unsigned long r6call=0;
    if (!r6call) {
        r6summary << "time_s,call,cells,Tmin,Tmax,clamped_cells,delta_internal_energy_J,total_internal_energy_before_J,total_internal_energy_after_J,C4_mass_in_clamped_cells_kg,air_mass_in_clamped_cells_kg\n";
        r6details << "time_s,call,cell,x,y,z,alpha_c4,rho_c4,alpha_air,rho_air,rho,lambda,he_before_J_kg,he_floor_J_kg,he_after_J_kg,T_root_K,T_after_K,linear_caloric_T_before_K,p_before_Pa,p_after_Pa,cell_volume_m3\n";
        r6summary.precision(17);r6details.precision(17);
    }
    ++r6call;
    const bool r6noReset=std::getenv("ROUND6_THERMO_MODE") && std::string(std::getenv("ROUND6_THERMO_MODE"))=="noEnergyReset";
    scalarField r6before(heCells);
    scalarField r6root(TCells);
    scalarField r6oldp(this->p_.primitiveField());
    scalarField r6floor(TCells.size(),0.0);
    scalarField r6linearT(TCells.size(),0.0);
    std::vector<label> r6selected;
    scalar r6mass1=0.0,r6mass2=0.0;
    label r6count=0;
    THEEqn_.setCells();
'''
body=body.replace('    THEEqn_.setCells();',setup,1)
body=body.replace('    if (min(T_).value() <= this->TLow_)','    r6root = TCells;\n    if (min(T_).value() <= this->TLow_)',1)
old='''                TCells[celli] = this->TLow_;
                heCells[celli] = this->cellHE(this->TLow_, celli);'''
new=r'''                ++r6count;
                r6floor[celli]=this->cellHE(this->TLow_,celli);
                scalar r6cv=this->cellHE(this->TLow_+1.0,celli)-r6floor[celli];
                r6linearT[celli]=r6cv!=0 ? this->TLow_+(r6before[celli]-r6floor[celli])/r6cv : 0.0;
                r6mass1 += alpha1_[celli]*rho1_[celli]*mesh().V()[celli];
                r6mass2 += alpha2_[celli]*rho2_[celli]*mesh().V()[celli];
                if (r6selected.size()<12) r6selected.push_back(celli);
                TCells[celli] = this->TLow_;
                if (!r6noReset) heCells[celli] = this->cellHE(this->TLow_, celli);'''
if body.count(old)!=1:raise ValueError('native_clamp_signature_changed')
body=body.replace(old,new,1).replace('            phe = this->he(pT, patchi);','            if (!r6noReset) phe = this->he(pT, patchi);',1)
tail=r'''
    scalar r6dq=0.0,r6e0=0.0,r6e1=0.0;
    forAll(heCells,i) {
        scalar w=this->rho_[i]*mesh().V()[i];
        r6dq += w*(heCells[i]-r6before[i]);r6e0 += w*r6before[i];r6e1 += w*heCells[i];
    }
    r6summary << mesh().time().value() << ',' << r6call << ',' << TCells.size() << ',' << min(TCells) << ',' << max(TCells) << ',' << r6count << ',' << r6dq << ',' << r6e0 << ',' << r6e1 << ',' << r6mass1 << ',' << r6mass2 << '\n';
    for (label i:r6selected) {
        const vector& c=mesh().C()[i];scalar l=-1;
        if (mesh().foundObject<volScalarField>("lambda.c4")) l=mesh().lookupObject<volScalarField>("lambda.c4")[i];
        r6details << mesh().time().value() << ',' << r6call << ',' << i << ',' << c.x() << ',' << c.y() << ',' << c.z() << ',' << alpha1_[i] << ',' << rho1_[i] << ',' << alpha2_[i] << ',' << rho2_[i] << ',' << this->rho_[i] << ',' << l << ',' << r6before[i] << ',' << r6floor[i] << ',' << heCells[i] << ',' << r6root[i] << ',' << TCells[i] << ',' << r6linearT[i] << ',' << r6oldp[i] << ',' << this->p_[i] << ',' << mesh().V()[i] << '\n';
    }
    r6summary.flush();r6details.flush();
'''
body=body[:body.rfind('}')]+tail+'}\n'
text='#include "twoPhaseFluidBlastThermo.H"\n#include "Equation.H"\n#include <fstream>\n#include <cstdlib>\n#include <string>\n#include <vector>\n'+body
(out/'thermoTrace.C').write_text(text,encoding='utf8')
code=r'''from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,resource,subprocess,sys,tarfile
root=Path(sys.argv[1]);root.mkdir(exist_ok=False)
with tarfile.open(fileobj=sys.stdin.buffer,mode='r|') as tar:
 for member in tar:
  if not member.isfile() or Path(member.name).name!=member.name:raise ValueError('unsafe_build_member')
  (root/member.name).write_bytes(tar.extractfile(member).read())
base=Path('/data/OpenFOAM/blastfoam');d=base/'src/thermodynamicModels';source=d/'derived/twoPhaseFluidBlastThermo/twoPhaseFluidBlastThermo.C'
if hashlib.sha256(source.read_bytes()).hexdigest()!=sys.argv[2]:raise ValueError('upstream_source_changed')
paths=[source,source.with_suffix('.H'),source.parent/'twoPhaseFluidBlastThermoI.H',d/'basic/blastThermo/blastThermo.C',base/'src/compressibleSystem/twoPhaseCompressibleSystem/twoPhaseCompressibleSystem.C',base/'src/compressibleSystem/compressibleSystem/compressibleSystem.C',d/'Make/options',d/'Make/files']
captured=[]
for p in paths:
 if p.is_file():
  raw=p.read_bytes();folder=root/'native';folder.mkdir(exist_ok=True);(folder/p.name).write_bytes(raw)
  captured.append({'remote_path':str(p),'name':p.name,'sha256':hashlib.sha256(raw).hexdigest()})
(root/'Make').mkdir();(root/'Make/files').write_text('thermoTrace.C\nLIB = '+str(root/'libRound6ThermoTrace')+'\n')
options=(d/'Make/options').read_text()
options=options.replace('EXE_INC = \\','EXE_INC = \\\n    -I'+str(d/'lnInclude')+' \\',1)
options+='\nLIB_LIBS += -L$(BLAST_LIBBIN) -lblastThermodynamics\n';(root/'Make/options').write_text(options)
def limits():
 resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3));resource.setrlimit(resource.RLIMIT_CPU,(300,310));resource.setrlimit(resource.RLIMIT_FSIZE,(128*1024**2,128*1024**2))
argv=['/bin/bash','-c','source /data/OpenFOAM/OpenFOAM-9/etc/bashrc; source /data/OpenFOAM/blastfoam/etc/bashrc; wmake libso']
with (root/'build.log').open('w') as f:r=subprocess.run(argv,cwd=root,stdout=f,stderr=subprocess.STDOUT,timeout=360,preexec_fn=limits,env={**os.environ,'WM_NCOMPPROCS':'1'})
lib=root/'libRound6ThermoTrace.so'
receipt={'utc':datetime.now(timezone.utc).isoformat(),'remote_root':str(root),'exit_code':r.returncode,'source_captures':captured,
 'upstream_sources_modified':False,'scope':'Isolated method interposition. Observe must prove native-state equivalence. noEnergyReset is a deliberately nonphysical causal control, never a proposed official replacement.',
 'library_sha256':hashlib.sha256(lib.read_bytes()).hexdigest() if lib.exists() else None}
(root/'build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
with tarfile.open(root/'build-evidence.tar.gz','w:gz') as tar:
 for name in ('native','thermoTrace.C','Make','build.log','build-receipt.json'):tar.add(root/name,arcname=name)
print(json.dumps(receipt))
'''
(out/'remote-build.py').write_text(code,encoding='utf8')
with tarfile.open(out/'input.tar','w') as tar:tar.add(out/'thermoTrace.C',arcname='thermoTrace.C')
r=subprocess.run(['ssh','-o','BatchMode=yes','yan_yun_agent',shlex.join(['/data/miniconda3/bin/python3','-c',code,remote,sha256(original)])],input=(out/'input.tar').read_bytes(),capture_output=True,timeout=420)
(out/'transport.stderr.log').write_bytes(r.stderr)
if r.returncode:raise SystemExit(r.stderr.decode(errors='replace') or 'remote_build_transport_failed')
subprocess.run(['scp','-q','yan_yun_agent:'+remote+'/build-evidence.tar.gz',str(out/'build-evidence.tar.gz')],check=True)
with tarfile.open(out/'build-evidence.tar.gz') as tar:
 for m in tar.getmembers():
  if Path(m.name).is_absolute() or '..' in Path(m.name).parts or not(m.isfile() or m.isdir()):raise ValueError('unsafe_build_evidence')
 tar.extractall(out,filter='data')
d=json.loads(r.stdout);print('isolated trace build',d['exit_code'],d['library_sha256'])

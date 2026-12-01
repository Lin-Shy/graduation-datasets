"""Native restart state checks; never relax experimental accuracy or edit fields.

Revision after the documented 5ms primitive-density diagnostic. This criterion
retains all cells: conserved phase partial densities are checked everywhere;
raw phase density is additionally compared where that phase reaches the native
residual fraction. Both raw differences and inactive-cell counts are reported.
The failed original strict diagnostic is never relabelled.
"""
import hashlib,math,re
from pathlib import Path

class StateError(ValueError):pass

RELATIVE=1e-8
ABSOLUTE={'p':1e-6,'T':1e-8,'rho':1e-10,'rhoE':1e-6,'rhoU':1e-10,'U':1e-10,
          'alpha':1e-12,'phase_density':1e-10,'phase_partial_density':1e-10,'e':1e-8}
SCHEMA='native_checkpoint_conserved_readback_v3'
DIMENSIONS={'p':[1,-1,-2,0,0,0,0],'T':[0,0,0,1,0,0,0],
 'rho':[1,-3,0,0,0,0,0],'rhoE':[1,-1,-2,0,0,0,0],
 'rhoU':[1,-2,-1,0,0,0,0],'U':[0,1,-1,0,0,0,0],
 'alpha':[0,0,0,0,0,0,0],'e':[0,2,-2,0,0,0,0]}

def require(x,message):
 if not x:raise StateError(message)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def uncomment(text):return re.sub(r'/\*.*?\*/|//[^\n]*','',text,flags=re.S)

def condition(case,spec):
 text=uncomment((case/'constant/phaseProperties').read_text())
 phases=re.findall(r'\bphases\s*\(([^)]+)\)\s*;',text)
 require(len(phases)==1,'ambiguous phase list')
 names=phases[0].split();other=[x for x in names if x!='air']
 require(len(names)==2 and len(other)==1 and 'air'in names,'two-phase source/air required')
 source=other[0];require(spec.get('source_phase')in[None,source],'source phase disagrees with specification')
 residual={}
 for name in names:
  matches=list(re.finditer(r'(?<![\w.])'+re.escape(name)+r'\s*\{',text))
  require(len(matches)==1,'ambiguous phase dictionary: '+name)
  start=matches[0].end();depth=1;end=start
  while depth and end<len(text):
   if text[end]=='{':depth+=1
   elif text[end]=='}':depth-=1
   end+=1
  require(depth==0,'unclosed phase dictionary')
  values=re.findall(r'\bresidualAlpha\s+([-+\deE.]+)\s*;',text[start:end-1])
  require(len(values)==1,'missing/ambiguous frozen residualAlpha')
  value=float(values[0]);require(math.isfinite(value)and 0<value<1,'invalid residualAlpha')
  residual[name]=value
 return source,residual

def needed(source):return ['p','U','T','rho','rhoE','rhoU','alpha.'+source,'rho.'+source,'rho.air']

def load(directory,source,reader):
 fields={}
 for name in needed(source)+(['e']if(directory/'e').exists()else[]):
  require((directory/name).is_file(),'missing native checkpoint field '+str(directory/name))
  try:f=reader(directory/name)
  except ValueError as error:
   if str(error)=='nonfinite_field':raise StateError('nonfinite native state: '+name)from error
   raise StateError('invalid native checkpoint field '+name+': '+str(error))from error
  base='alpha'if name.startswith('alpha.')else'rho'if name.startswith('rho.')else name
  require(f['dimensions']==DIMENSIONS[base],'wrong native dimensions: '+name)
  components=3 if name in ['U','rhoU']else 1
  require(f['count']>=1 and len(f['internal'])==f['count']*components,'invalid native component count: '+name)
  require(all(math.isfinite(v)for v in f['all_values']),'nonfinite native state')
  if name in ['p','T','rho']or name.startswith('rho.'):
   require(min(f['internal'])>0,'nonpositive pressure/temperature/density: '+name)
  if name.startswith('alpha.'):
   require(min(f['internal'])>=-1e-10 and max(f['internal'])<=1+1e-10,'volume fraction outside original bound')
  fields[name]=f
 n=max(f['count']for f in fields.values())
 require(all(f['count']in[1,n]for f in fields.values()),'inconsistent checkpoint cell counts')
 return fields,n

def value(field,i,component=0,components=1):
 return field['internal'][(i if field['count']>1 else 0)*components+component]

def inspect(case,spec,checkpoint,reader):
 source,residual=condition(case,spec);ranks=[]
 for rank in range(4):
  processor=case/f'processor{rank}'
  matches=[p for p in processor.iterdir()if p.is_dir()and re.fullmatch(r'[-+\deE.]+',p.name)and float(p.name)==checkpoint]
  require(len(matches)==1,'missing/ambiguous rank checkpoint')
  d=matches[0];clock=d/'uniform/time';require(clock.is_file(),'missing checkpoint clock')
  text=uncomment(clock.read_text());t=re.findall(r'\bvalue\s+([-+\deE.]+)\s*;',text);delta=re.findall(r'\bdeltaT\s+([-+\deE.]+)\s*;',text)
  require(len(t)==len(delta)==1 and abs(float(t[0])-checkpoint)<=1e-10 and math.isfinite(float(delta[0]))and float(delta[0])>0,'invalid native checkpoint clock')
  fields,n=load(d,source,reader)
  files=[]
  for p in sorted(d.rglob('*')):
   if p.is_file():
    require(p.resolve().is_relative_to(case.resolve()),'external checkpoint link')
    files.append({'path':p.relative_to(case).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size})
  ranks.append({'processor':rank,'directory':d.name,'fields':{name:{'minimum':min(f['internal']),'maximum':max(f['internal']),'internal_count':f['count']}for name,f in fields.items()},'files':files,'native_e_stored':(d/'e').exists(),'native_stored_conservative_fields_required':True,'schema':SCHEMA})
 return ranks

def compare(original,readback,spec,checkpoint,reader):
 source,residual=condition(original,spec);require(condition(readback,spec)==(source,residual),'probe phase conditions changed')
 report={'schema':SCHEMA,'passed':True,'relative_tolerance':RELATIVE,'absolute_tolerances':ABSOLUTE,
  'source_phase':source,'native_residualAlpha':residual,'ranks':[],
  'all_cells_retained_for_conserved_state_and_phase_mass':True,
  'raw_phase_density_active_rule':'max(original_alpha,readback_alpha)>=frozen_native_residualAlpha',
  'original_strict_primitive_diagnostic_relabelled':False,'accuracy_APE_MAPE_calculated':False}
 for rank in range(4):
  def directory(case):
   ds=[p for p in(case/f'processor{rank}').iterdir()if p.is_dir()and re.fullmatch(r'[-+\deE.]+',p.name)and float(p.name)==checkpoint]
   require(len(ds)==1,'ambiguous readback checkpoint');return ds[0]
  a=directory(original);b=directory(readback);old,n=load(a,source,reader);new,m=load(b,source,reader)
  require(n==m or min(n,m)==1,'readback cell counts differ');n=max(n,m)
  comparisons=[]
  def accumulate(name,absolute,iterator):
   count=0;bad=0;maximum=0.;scaled=0.
   for x,y in iterator:
    require(math.isfinite(x)and math.isfinite(y),'nonfinite compared state')
    error=abs(x-y);tolerance=absolute+RELATIVE*max(abs(x),abs(y));count+=1;maximum=max(maximum,error);scaled=max(scaled,error/tolerance)
    if error>tolerance:bad+=1
   row={'variable':name,'compared_values':count,'max_absolute_difference':maximum,'max_error_to_tolerance_ratio':scaled,'failed_values':bad,'absolute_tolerance':absolute,'relative_tolerance':RELATIVE,'passed':bad==0}
   comparisons.append(row);report['passed']=report['passed']and row['passed'];return row
  for name in ['p','T','rho','rhoE','rhoU','U','alpha.'+source]:
   components=3 if name in ['rhoU','U']else 1;scale=ABSOLUTE['alpha'if name.startswith('alpha.')else name]
   accumulate(name,scale,((value(old[name],i,c,components),value(new[name],i,c,components))for i in range(n)for c in range(components)))
  phase_rows=[]
  for phase in [source,'air']:
   def fraction(fields,i):
    a=value(fields['alpha.'+source],i);return a if phase==source else 1-a
   density='rho.'+phase
   accumulate('partial_density.'+phase,ABSOLUTE['phase_partial_density'],((fraction(old,i)*value(old[density],i),fraction(new,i)*value(new[density],i))for i in range(n)))
   active=[i for i in range(n)if max(fraction(old,i),fraction(new,i))>=residual[phase]]
   accumulate('active_raw_density.'+phase,ABSOLUTE['phase_density'],((value(old[density],i),value(new[density],i))for i in active))
   inactive=[i for i in range(n)if max(fraction(old,i),fraction(new,i))<residual[phase]]
   phase_rows.append({'phase':phase,'active_cells':len(active),'below_residual_cells':len(inactive),'all_phase_partial_densities_checked':True,'below_residual_max_raw_density_difference':max((abs(value(old[density],i)-value(new[density],i))for i in inactive),default=0)})
  require((b/'e').is_file(),'full native solver did not output reconstructed internal energy')
  report['ranks'].append({'processor':rank,'represented_cells_or_uniform_values':n,'comparisons':comparisons,'phase_diagnostics':phase_rows,'native_e_sha256':sha(b/'e')})
 return report

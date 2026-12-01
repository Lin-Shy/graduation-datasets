"""Conformal Cartesian rigid boxes and bounded conservative spherical source."""
import itertools,math
try:from conservative_source_snapshot import sphere_fraction
except ImportError:from tools.conservative_source import sphere_fraction
def vec(v):return '('+' '.join(format(x,'.15g')for x in v)+')'
def header(name,kind='dictionary'):return f'FoamFile {{ version 2.0; format ascii; class {kind}; object {name}; }}\n'
def build(case,axes,counts,solids,centre,radius,mass,rho,phase):
 assert all(a[0]<c-radius and c+radius<a[-1]for a,c in zip(axes,centre))
 assert not any(all(a-radius<c<b+radius for a,b,c in zip(lo,hi,centre))for lo,hi in solids),'Source bounding sphere intersects a solid'
 vertices=list(itertools.product(*axes));ids={v:i for i,v in enumerate(vertices)};shape=[len(a)-1 for a in axes]
 def occupied(idx):
  mid=[(axes[q][idx[q]]+axes[q][idx[q]+1])/2 for q in range(3)]
  return any(all(a<x<b for a,b,x in zip(lo,hi,mid))for lo,hi in solids)
 solid={idx:occupied(idx)for idx in itertools.product(*[range(n)for n in shape])}
 faces=[(0,-1,[0,4,7,3]),(0,1,[1,2,6,5]),(1,-1,[0,1,5,4]),(1,1,[3,7,6,2]),(2,-1,[0,3,2,1]),(2,1,[4,5,6,7])]
 patches={'ground':[],'wall':[],'outlet':[]};blocks=[];cells=0
 for idx,is_solid in solid.items():
  if is_solid:continue
  lo=[axes[q][idx[q]]for q in range(3)];hi=[axes[q][idx[q]+1]for q in range(3)]
  vv=[(lo[0],lo[1],lo[2]),(hi[0],lo[1],lo[2]),(hi[0],hi[1],lo[2]),(lo[0],hi[1],lo[2]),(lo[0],lo[1],hi[2]),(hi[0],lo[1],hi[2]),(hi[0],hi[1],hi[2]),(lo[0],hi[1],hi[2])]
  vi=[ids[v]for v in vv];nn=[counts[q][idx[q]]for q in range(3)];cells+=math.prod(nn)
  blocks.append('hex ('+' '.join(map(str,vi))+') ('+' '.join(map(str,nn))+') simpleGrading (1 1 1)')
  for q,d,face in faces:
   adj=list(idx);adj[q]+=d;adj=tuple(adj)
   if not 0<=adj[q]<shape[q]:patch='ground'if q==2 and d==-1 else'outlet'
   elif solid[adj]:patch='wall'
   else:continue
   patches[patch].append('('+' '.join(str(vi[v])for v in face)+')')
 text=header('blockMeshDict')+'convertToMeters 1;\nvertices (\n'+'\n'.join(vec(v)for v in vertices)+'\n);\nblocks (\n'+'\n'.join(blocks)+'\n);\nedges ();\nboundary (\n'
 for patch,ff in patches.items():text+=patch+' { type '+('patch'if patch=='outlet'else'wall')+'; faces (\n'+'\n'.join(ff)+'\n); }\n'
 (case/'system/blockMeshDict').write_text(text+');\nmergePatchPairs ();\n')
 expanded=[[ax[j]+(ax[j+1]-ax[j])*i/n for j,n in enumerate(counts[q])for i in range(n)]+[ax[-1]]for q,ax in enumerate(axes)]
 nearby=[[(a,b)for a,b in zip(ax,ax[1:])if b>centre[q]-radius and a<centre[q]+radius]for q,ax in enumerate(expanded)]
 source=[]
 for xyz in itertools.product(*nearby):
  lo=[x[0]for x in xyz];hi=[x[1]for x in xyz];alpha=sphere_fraction(lo,hi,centre,radius)
  if alpha:source.append([lo,hi,alpha,math.prod(b-a for a,b in xyz)])
 target=mass/rho;initial=math.fsum(r[2]*r[3]for r in source);delta=target-initial
 capacity=math.fsum((1-r[2]if delta>0 else r[2])*r[3]for r in source if r[2]<1);assert capacity>=abs(delta)
 regions=[]
 for row in source:
  lo,hi,alpha,vol=row
  if alpha<1:alpha+=delta*(1-alpha if delta>0 else alpha)/capacity;row[2]=alpha
  assert 0<=alpha<=1
  aa=[a+(b-a)*1e-6 for a,b in zip(lo,hi)];bb=[b-(b-a)*1e-6 for a,b in zip(lo,hi)]
  regions.append('boxToCell { box '+vec(aa)+' '+vec(bb)+f'; fieldValues (volScalarFieldValue alpha.{phase} {alpha:.17g}); }}')
 actual=math.fsum(r[2]*r[3]*rho for r in source);assert math.isclose(actual,mass,rel_tol=1e-12)
 (case/'system/setFieldsDict').write_text(header('setFieldsDict')+f'defaultFieldValues (volScalarFieldValue alpha.{phase} 0); regions (\n'+'\n'.join(regions)+'\n);\n')
 return {'cells':cells,'blocks':len(blocks),'source_cells':len(source),'local_mass_kg':actual,'source_volume_correction_relative':delta/target,'patches':list(patches)}

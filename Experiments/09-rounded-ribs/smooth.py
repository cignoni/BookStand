"""Localized Laplacian fairing of experiment 08's hole rims. Units mm."""
from pathlib import Path
import sys,os,json,tempfile,subprocess
from contextlib import chdir
import numpy as np
from scipy.spatial import cKDTree
from shapely import Polygon
source=Path('../08-stress-lloyd').resolve()
sys.path.insert(0,str(source))
with chdir(source):
    from lloyd import model,post
model.holes=[Polygon(p) for p in json.loads((source/'results/fine/design.json').read_text())['holes']]
# Unit right angle, equally spaced neighbours down the two rays. Each
# synchronous Laplacian pass leaves the difference of coordinates invariant.
def kernel(steps=64,pitch=.125):
    u=np.arange(-100,101)*pitch
    xy=np.maximum(0,np.c_[u,-u])
    for _ in range(steps):
        xy[1:-1]=.5*xy[1:-1]+.25*(xy[:-2]+xy[2:])
    return u[100:],xy[100:,1]
distance,delta=kernel()

def samples(poly):
    p=np.asarray(poly.exterior.coords)
    a,b=p[:-1],p[1:]
    # Orientation independent, outward from opening into material.
    e=b-a
    l=np.linalg.norm(e,axis=1)
    n=e[:,[1,0]]*[1,-1]/l[:,None]*(1 if poly.exterior.is_ccw else -1)
    v=n+np.roll(n,1,axis=0)
    v/=np.linalg.norm(v,axis=1)[:,None]
    return np.vstack([np.linspace([*x,*r],[*y,*s],int(np.ceil(d/.035)),endpoint=False)
                      for x,y,r,s,d in zip(a,b,v,np.roll(v,-1,axis=0),l)])
rim=np.vstack([samples(p) for p in model.holes])
tree=cKDTree(rim[:,:2])

def coords(uv,factor,strength):
    # factor ranges from -1 to 1 across thickness. Restrict smoothing
    # to the nearest rim and fade to zero at the centre of thin walls.
    s,z=uv.T
    normal=(model.curve(s+.0001)-model.curve(s-.0001))[:,::-1]*[1,-1]/.0002
    half=model.t(s)/2
    original=np.c_[model.curve(s)+normal*(half*factor)[:,None],z]
    if not strength: return original
    d,idx=tree.query(uv,distance_upper_bound=1.65)
    use=d<1.65
    near=rim[idx[use]]
    vector=near[:,2:]
    along=np.maximum(0,((uv[use]-near[:,:2])*vector).sum(axis=1))
    depth=half[use]*(1-abs(factor[use]))
    scale=np.minimum(1,half[use]/1.58)*strength
    shift=np.interp((along+depth)/scale,distance,delta)*scale
    shift*=np.clip((1.65-d[use])/.35,0,1)
    tang=normal[use][:,::-1]*[-1,1]
    move=np.c_[tang*vector[:,:1]-normal[use]*np.sign(factor[use,None]),vector[:,1]]
    original[use]+=move*shift[:,None]
    return original

def solid(grid,strength):
    uv=grid['uv']
    K=len(grid['force'])
    return np.vstack([coords(uv[:k],np.full(k,f),strength)
                      for f,k in [(-1,len(uv)),(1,len(uv)),(0,len(uv)),(-.5,K),(.5,K)]])
def boundary(tri,N,K):
    skin=post.boundary(tri,N)[:8*len(tri)]
    edges=tri[:,[[0,1,3],[1,2,4],[2,0,5]]].reshape(-1,3)
    _,i,k=np.unique(edges[:,2],return_index=True,return_counts=True)
    a,b,m=edges[i[k==1]].T
    faces=[skin]
    for lo,hi,c in [(0,2*N,3*N),(2*N,N,3*N+K)]:
        q=np.c_[a+lo,m+lo,b+lo,b+c,b+hi,m+hi,a+hi,a+c]
        faces.append(q[:,[[0,1,7],[1,2,3],[3,4,5],[5,6,7],[1,3,5],[1,5,7]]].reshape(-1,3))
    return np.vstack(faces)

def solve(h,strength,tag):
    folder=Path(tempfile.mkdtemp(prefix='ribs09-'))
    print(folder,flush=True)
    with chdir(folder): model.mesh(h,2)
    grid=np.load(folder/'grid.npz')
    xyz=solid(grid,strength)
    N=len(grid['uv'])
    K=len(grid['force'])
    faces=boundary(grid['tri'],N,K)
    ids=np.unique(faces)
    for name in ['grip','slide']:
        deck=folder/(name+'.inp')
        tail=deck.read_text().split('*ELEMENT',1)[1]
        with deck.open('w') as stream:
            stream.write('*NODE,NSET=ALL\n')
            for i,(x,y,z) in enumerate(xyz,1): stream.write(f'{i},{x:.10f},{y:.10f},{z:.10f}\n')
            stream.write('*ELEMENT'+tail)
        with (folder/(name+'.log')).open('w') as log:
            subprocess.run([os.environ.get('CCX','ccx'),name],cwd=folder,stdout=log,stderr=subprocess.STDOUT,
                           env=dict(os.environ,OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1'),check=True)
        assert 'Job finished' in (folder/(name+'.log')).read_text()
        fields=post.read(folder/(name+'.frd'),len(xyz))
        x,y,z,xy,yz,zx=fields['STRESS'].T
        vm=np.sqrt(.5*((x-y)**2+(y-z)**2+(z-x)**2)+3*(xy**2+yz**2+zx**2))
        d=np.linalg.norm(fields['DISP'],axis=1)
        R=fields['FORC'][2*N:2*N+K]-np.c_[grid['force'],np.zeros(K)]
        reactions=np.array([R[grid[k]].sum(axis=0) for k in ['front','rear']])
        assert np.allclose(reactions.sum(axis=0),[0,9.81,0],atol=.0002)
        peak=ids[vm[ids].argmax()]
        areas=np.linalg.norm(np.cross(xyz[faces[:,1]]-xyz[faces[:,0]],xyz[faces[:,2]]-xyz[faces[:,0]]),axis=1)
        weights=np.bincount(faces.ravel(),np.repeat(areas,3),minlength=len(xyz))
        order=vm.argsort()
        p99=vm[order[np.searchsorted(weights[order].cumsum(),weights.sum()*.99)]]
        report=dict(h=h,strength=strength,wedges=2*len(grid['tri']),mid_mm=d[2*N:3*N].max(),
                    peak_MPa=vm[peak],p99_MPa=p99,location=xyz[peak].tolist(),reactions_N=reactions.tolist())
        print(name,report,flush=True)
        Path(tag+'_'+name+'.json').write_text(json.dumps(report,indent=2))
        post.export(tag+'_'+name,xyz,faces,vm,d)
if __name__=='__main__': solve(float(sys.argv[1]),float(sys.argv[2]),sys.argv[3])

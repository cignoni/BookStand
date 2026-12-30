from model import *
from plyfile import PlyData,PlyElement
from matplotlib import colormaps

def read(path,count):
    fields={}
    active=False
    for line in path.open():
        if line.startswith(' -4'):
            name=line.split()[1]
            active=name in ['DISP','STRESS','FORC']
            if active: fields[name]=np.full((count,6 if name=='STRESS' else 3),np.nan)
        elif line.startswith(' -3'): active=False
        elif active and line.startswith(' -1'):
            fields[name][int(line[3:13])-1]=[float(line[k:k+12]) for k in range(13,len(line.rstrip()),12)]
    assert all(np.isfinite(x).all() for x in fields.values())
    return fields

def boundary(tri,N):
    top=tri[:,[[0,3,5],[1,4,3],[2,5,4],[3,4,5]]].reshape(-1,3)
    edges=tri[:,[[0,1,3],[1,2,4],[2,0,5]]].reshape(-1,3)
    _,i,k=np.unique(edges[:,2],return_index=True,return_counts=True)
    a,b,m=edges[i[k==1]].T
    # Subdivide each 8-node boundary quad using its four mid-edge nodes.
    q=np.c_[a,m,b,b+2*N,b+N,m+N,a+N,a+2*N]
    sides=q[:,[[0,1,7],[1,2,3],[3,4,5],[5,6,7],[1,3,5],[1,5,7]]].reshape(-1,3)
    return np.vstack([top+N,top[:,::-1],sides])

def export(name,xyz,faces,stress,disp):
    ids,index=np.unique(faces.ravel(),return_inverse=True)
    faces=index.reshape(-1,3)
    edges=faces[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    assert np.all(np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)[1]==2)
    assert len(np.unique(edges,axis=0))==len(edges)
    vs=np.empty(len(ids),dtype=[(k,'f4') for k in 'x y z quality von_mises_MPa displacement_mm'.split()]+[(k,'u1') for k in ['red','green','blue']])
    rgb=colormaps['inferno'](np.clip(stress[ids]/2,0,1),bytes=True)[:,:3]
    for k,data in zip(vs.dtype.names,[*xyz[ids].T,stress[ids],stress[ids],disp[ids],*rgb.T]): vs[k]=data
    fs=np.empty(len(faces),dtype=[('vertex_indices','i4',(3,))])
    fs['vertex_indices']=faces
    path=Path('meshes')/(name+'.ply')
    PlyData([PlyElement.describe(vs,'vertex'),PlyElement.describe(fs,'face')],byte_order='<',
            comments=['mm, undeformed, quality = von_mises_MPa, colors 0 to 2 MPa']).write(path)
    check=PlyData.read(path)
    assert np.array_equal(check['vertex'].data,vs)
    assert np.array_equal(np.stack(check['face']['vertex_indices']),faces)

def process(folder,label,save):
    grid=np.load(folder/'grid.npz')
    uv,tri,xyz,area=(grid[k] for k in ['uv','tri','xyz','area'])
    N=len(uv)
    for name in ['grip','slide']:
        fields=read(folder/(name+'.frd'),len(xyz))
        x,y,z,xy,yz,zx=fields['STRESS'].T
        vm=np.sqrt(.5*((x-y)**2+(y-z)**2+(z-x)**2)+3*(xy**2+yz**2+zx**2))
        d=length(fields['DISP'],axis=1)
        K=len(grid['force'])
        R=fields['FORC'][2*N:2*N+K]-np.c_[grid['force'],np.zeros(len(grid['force']))]
        reactions=np.array([R[grid[k]].sum(axis=0) for k in ['front','rear']])
        assert np.allclose(reactions.sum(axis=0),[0,9.81,0],atol=.0002),reactions
        # Compare upper/lower face envelope over the developed sheet.
        envelope=np.maximum(vm[:N],vm[N:2*N])
        cells=boundary(tri,N)[:4*len(tri)]-N
        v=envelope[cells].mean(axis=1)
        idx=v.argsort()
        p99=v[idx[np.searchsorted(np.cumsum(np.repeat(area/4,4)[idx]),.99*area.sum())]]
        faces=boundary(tri,N)
        peak=np.unique(faces)[vm[np.unique(faces)].argmax()]
        metrics=dict(elements=len(tri)*(2 if len(xyz)>2*N+K else 1),mid_mm=d[2*N:2*N+K].max(),max_mm=d.max(),peak_MPa=vm[peak],p99_MPa=p99,
                     peak_xyz=xyz[peak].tolist(),reactions_N=reactions.tolist())
        print(label,name,metrics,flush=True)
        Path(label+'_'+name+'.json').write_text(json.dumps(metrics,indent=2))
        if save:
            assert len(xyz)==2*N+K
            export(name,xyz,faces,vm,d)
            np.savez_compressed('meshes/'+name+'.npz',uv=uv,faces=cells,stress=envelope)
if __name__=='__main__': process(Path(sys.argv[1]),sys.argv[2],'--ply' in sys.argv)

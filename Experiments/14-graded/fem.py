import sys,os,subprocess
from contextlib import chdir
sys.path.insert(0,'../13-arched-silhouette')
from silhouette import *
from arches import smooth
from smooth import post,solid,boundary
def solve(h,strength,tag):
    folder=Path(tempfile.mkdtemp(prefix='ribs09-'))
    print(folder,flush=True)
    with chdir(folder): model.mesh(h,2)
    grid=np.load(folder/'grid.npz')
    xyz=sculpt(solid(grid,strength))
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
        np.savez_compressed('results/'+tag+'_'+name+'.npz',uv=grid['uv'],stress=np.maximum(vm[:N],vm[N:2*N]))
        if tag.startswith('trial'): continue
        post.export(tag+'_'+name,xyz,faces,vm,d)

if __name__=='__main__':
    install(layout())
    solve(1.8,1,'baseline13')

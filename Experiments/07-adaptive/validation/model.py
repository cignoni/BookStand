"""Generate solid CalculiX decks from experiment 07. Run from validation/."""
import sys
sys.path.insert(0,'..')
from optimize import build
from design import *
import gmsh
from functools import cache
root=Path('../results')
holes,t=build(np.load(root/'weights.npy'),json.loads((root/'selected.json').read_text())['parameters'])
contact=breaks[3]+bend*np.radians(lean)
def mesh(h,layers=1):
    gmsh.initialize([])
    gmsh.option.setNumber('General.Terminal',0)
    gmsh.model.add('adaptive')
    g=gmsh.model.geo
    @cache
    def point(a,b):
        near=any(x-.01<=a<=y+.01 for x,y in zip(breaks[[1,3,5]],breaks[[2,4,6]]))
        return g.addPoint(a,b,0,min(h,1.6) if near else h)
    @cache
    def line(i,j): return g.addLine(i,j)
    def loop(xy):
        ids=[point(*p) for p in xy]
        return g.addCurveLoop([line(i,j) if i<j else -line(j,i) for i,j in zip(ids,ids[1:]+ids[:1])])
    cuts=np.sort(np.r_[breaks,contact,breaks[3]-20])
    for a,b in zip(cuts,cuts[1:]):
        loops=[loop([(a,0),(b,0),(b,width),(a,width)])]
        for poly in holes:
            if a<poly.centroid.x<b:
                loops.append(loop(poly.simplify(h*.018).exterior.coords[:-1]))
        g.addPlaneSurface(loops)
    g.synchronize()
    gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary',0)
    gmsh.option.setNumber('Mesh.MeshSizeMax',h)
    gmsh.model.mesh.generate(2)
    gmsh.model.mesh.setOrder(2)
    ids,xyz,_=gmsh.model.mesh.getNodes()
    tris=gmsh.model.mesh.getElementsByType(9)[1].reshape(-1,6)
    gmsh.finalize()
    corners,idx=np.unique(tris[:,:3],return_inverse=True)
    order=np.r_[corners,np.setdiff1d(ids,corners)]
    lookup=np.zeros(int(ids.max())+1,int)
    lookup[ids]=np.arange(len(ids))
    uv=xyz.reshape(-1,3)[lookup[order],:2]
    lookup[order]=np.arange(len(order))
    tri=lookup[tris]
    N=len(uv)
    K=len(corners)
    s,z=uv.T
    normal=(curve(s+.0001)-curve(s-.0001))[:,::-1]*[1,-1]/.0002
    mid=np.c_[curve(s),z]
    off=np.c_[normal*t(s)[:,None]/2,np.zeros(N)]
    nodes=np.vstack([mid-off,mid+off,mid[:K]])
    c=tri[:,:3]
    m=tri[:,3:]
    wedge=np.c_[c,c+N,m,m+N,c+2*N]
    if layers==2:
        # Keep outer face and midplane corner indices identical to the single layer.
        nodes=np.vstack([mid-off,mid+off,mid,mid[:K]-off[:K]/2,mid[:K]+off[:K]/2])
        wedge=np.vstack([np.c_[c,c+2*N,m,m+2*N,c+3*N],
                         np.c_[c+2*N,c+N,m+2*N,m+N,c+3*N+K]])
    # Lump each patch over the three midplane corner locations.
    v=uv[c]
    cent=v.mean(axis=1)
    area=np.linalg.det(v[:,1:]-v[:,:1])/2
    assert area.min()>0
    f=np.zeros((K,2))
    for a,b,d in [(breaks[3]-20,breaks[3],-u*u[1]),(breaks[4]+75,breaks[4]+155,n*n[1]*-1)]:
        use=(cent[:,0]>=a)&(cent[:,0]<=b)&(abs(cent[:,1]-75)<=65)
        np.add.at(f,c[use],9.81*d*area[use,None,None]/(3*area[use].sum()))
    assert np.allclose(f.sum(axis=0),[0,-9.81])
    front=np.where(abs(s[:K]-contact)<1e-6)[0]
    rear=np.where(abs(s[:K]-breaks[-1])<1e-6)[0]
    assert len(front)>5 and len(rear)>5
    np.savez('grid.npz',xyz=nodes,uv=uv,tri=tri,area=area,front=front,rear=rear,force=f)
    print('nodes, wedges, area, load moment',len(nodes),len(c),area.sum(),np.sum(mid[:K,0]*f[:,1]-mid[:K,1]*f[:,0]),flush=True)
    for name in ['grip','slide']:
        with open(name+'.inp','w') as stream:
            def out(x): print(x,file=stream)
            out('*NODE,NSET=ALL')
            for i,(x,y,z) in enumerate(nodes,1): out(f'{i},{x:.10f},{y:.10f},{z:.10f}')
            out('*ELEMENT,TYPE=C3D15,ELSET=BODY')
            for i,w in enumerate(wedge+1,1): out(str(i)+','+','.join(map(str,w)))
            out('*MATERIAL,NAME=PLA\n*ELASTIC\n2500.,0.35\n*SOLID SECTION,ELSET=BODY,MATERIAL=PLA\n*BOUNDARY')
            for i in front: out(f'{i+2*N+1},1,2')
            for i in rear: out(f'{i+2*N+1},{1 if name=="grip" else 2},2')
            out(f'{front[np.argmin(abs(uv[front,1]-75))]+2*N+1},3,3')
            out('*STEP\n*STATIC\n*CLOAD')
            for i,j in zip(*np.nonzero(f)): out(f'{i+2*N+1},{j+1},{f[i,j]:.12g}')
            out('*NODE FILE\nU,RF\n*EL FILE\nS\n*END STEP')
if __name__=='__main__': mesh(float(sys.argv[1]))

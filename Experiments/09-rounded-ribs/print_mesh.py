"""Generate a closed sideways-print STL with local rim refinement."""
from smooth import *
import gmsh
def skin():
    gmsh.initialize([])
    gmsh.option.setNumber('General.Terminal',0)
    gmsh.model.add('skin')
    g=gmsh.model.geo
    def loop(points,size):
        ids=[g.addPoint(x,y,0,size) for x,y in points]
        return g.addCurveLoop([g.addLine(a,b) for a,b in zip(ids,ids[1:]+ids[:1])])
    end=model.breaks[-1]
    outline=loop([(0,0),(end,0),(end,150),(0,150)],1.8)
    cuts=[loop(p.simplify(.009).exterior.coords[:-1],.48) for p in model.holes]
    g.addPlaneSurface([outline]+cuts)
    g.synchronize()
    def size(dim,tag,s,z,y,lc):
        if any(a-1<s<b+1 for a,b in zip(model.breaks[[1,3,5]],model.breaks[[2,4,6]])):
            return min(.65,lc)
        return min(1.8,lc)
    gmsh.model.mesh.setSizeCallback(size)
    gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary',0)
    gmsh.model.mesh.generate(2)
    gmsh.model.mesh.setOrder(2)
    ids,xyz,_=gmsh.model.mesh.getNodes()
    tri=gmsh.model.mesh.getElementsByType(9)[1].reshape(-1,6)
    gmsh.finalize()
    lookup=np.zeros(int(ids.max())+1,int)
    lookup[ids]=np.arange(len(ids))
    tri=lookup[tri]
    return xyz.reshape(-1,3)[:,:2],tri[:,[[0,3,5],[1,4,3],[2,5,4],[3,4,5]]].reshape(-1,3)

def surface(uv,faces,strength):
    N=len(uv)
    nodes=[coords(uv,np.full(N,j),strength) for j in [-1,1]]
    triangles=[faces[:,::-1],faces+N]
    edges=faces[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    _,idx,count=np.unique(np.sort(edges,axis=1),axis=0,return_index=True,return_counts=True)
    ids,inverse=np.unique(edges[idx[count==1]].ravel(),return_inverse=True)
    i,j=inverse.reshape(-1,2).T
    last=ids
    s=uv[ids,0]
    for k in range(1,17):
        if k==16: current=ids+N
        else:
            current=2*N+(k-1)*len(ids)+np.arange(len(ids))
            v=coords(uv[ids],np.full(len(ids),k/8-1),strength)
            # Round the free ends of the lip and rear foot as in 08.
            for end,sign in [(0,-1),(model.breaks[-1],1)]:
                use=abs(s-end)<1.e-6
                tangent=(model.curve(s[use]+.001)-model.curve(s[use]-.001))/.002
                normal=tangent[:,::-1]*[1,-1]
                theta=np.pi*k/16
                v[use,:2]=model.curve(s[use])+1.2*(sign*np.sin(theta)*tangent-np.cos(theta)*normal)
            nodes.append(v)
        triangles.extend([np.c_[last[i],last[j],current[j]],np.c_[last[i],current[j],current[i]]])
        last=current
    return np.vstack(nodes).astype('f4'),np.vstack(triangles)

def write(path,v,f):
    edges=f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    key=edges[:,0]*len(v)+edges[:,1]
    assert len(np.unique(key))==len(key)
    assert np.array_equal(np.sort(key),np.sort(edges[:,1]*len(v)+edges[:,0]))
    assert len(v)-len(edges)//2+len(f)==2-2*42
    assert len(np.unique(v,axis=0))==len(v)
    a,b,c=v[f].astype(float).transpose(1,0,2)
    n=np.cross(b-a,c-a)
    mass=np.sum(n*a)*.00124/6
    lengths=np.linalg.norm(n,axis=1)
    assert lengths.min()>1e-10 and mass>0
    print(path,len(f),mass,np.ptp(v,axis=0))
    if path:
        raw=np.zeros(len(f),dtype=[('normal','<3f4'),('tri','<9f4'),('attr','<u2')])
        raw['normal']=n/lengths[:,None]
        raw['tri']=v[f].reshape(-1,9)
        with open(path,'wb') as stream:
            stream.write(bytes(80)+len(f).to_bytes(4,'little'))
            raw.tofile(stream)
if __name__=='__main__':
    uv,f=skin()
    write(None,*surface(uv,f,0))
    write('exports/rounded.stl',*surface(uv,f,1))

"""Generate complementary material volumes with identical interface triangles."""
import sys
sys.path.insert(0,'../16-falesiana')
from logo import *
DEPTH=.80
import logo as source
from shapely import Point, MultiPolygon, box

WIDTH=.68
def mark():
    source.OFFSET=0.
    original=source.mark()
    letter=max(original.geoms,key=lambda p:p.bounds[3])
    outer=next(p for p in original.geoms if p.interiors)
    a,b,c,d=outer.bounds
    x,y=(a+c)/2,(b+d)/2
    radius=(c-a+d-b)/4
    def disk(i):
        return Point(x,y).buffer(radius-i*WIDTH,quad_segs=32)
    ring=disk(0)-disk(1)
    reverse_c=(disk(2)-disk(3))-box(a-1,y-WIDTH/2,x,y+WIDTH/2)
    assert abs(ring.distance(reverse_c)-WIDTH)<.001
    shape=orient_polygons(MultiPolygon([letter,ring,reverse_c]))
    assert shape.is_valid
    return shape

def engrave(v,f):
    h=(v[:,:2]-m.A)@m.u
    depth=(v[:,:2]-m.A)@m.n
    x=v[:,2].astype(float)
    rise=RISE*np.exp(-((x-75)/17)**2)*np.clip(1+h/10,0,1)*(depth<3)
    v[:,:2]+=rise[:,None]*m.u
    h+=rise
    sel=(depth<-.80)&(h>=-10.0001)&(h<RISE+.001)&(abs(x-75)<17)
    cut=sel[f].all(axis=1)
    edges=f[cut][:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    boundary=set(map(tuple,edges))-set(map(tuple,edges[:,::-1]))
    nxt=dict(boundary)
    loop=[next(iter(nxt))]
    while loop[-1] in nxt:loop.append(nxt.pop(loop[-1]))
    assert not nxt and loop[0]==loop[-1]
    uv=np.c_[x,h]
    face=Polygon(uv[loop])
    logo=mark()
    print('logo',logo.bounds,logo.area,face.boundary.distance(logo),flush=True)
    assert face.is_valid and face.contains(logo) and face.exterior.is_ccw
    interp=LinearNDInterpolator(uv[sel],depth[sel])
    ids={(tuple(uv[i]),0):i for i in loop}
    verts=[]
    tris=[]
    def index(p,k):
        key=(tuple(p),k)
        if key not in ids:
            ids[key]=len(v)+len(verts)
            verts.append([*p,k])
        return ids[key]
    for part,k in [(face.difference(logo),0),(logo,1)]:
        if k==1: seam=len(tris)
        for tri in orient_polygons(constrained_delaunay_triangles(part)).geoms:
            tris.append([index(p,k) for p in tri.exterior.coords[:-1]])
    top=[[index(p,0) for p in tri.exterior.coords[:-1]] for tri in orient_polygons(constrained_delaunay_triangles(logo)).geoms]
    for poly in logo.geoms:
        for ring in [poly.exterior,*poly.interiors]:
            for p,q in zip(ring.coords,ring.coords[1:]):
                a,b,c,d=index(p,0),index(q,0),index(q,1),index(p,1)
                tris.extend([[a,b,c],[a,c,d]])
    z,y,k=np.array(verts).T
    dist=interp(z,y)+DEPTH*k
    assert np.isfinite(dist).all()
    xyz=np.c_[m.A+y[:,None]*m.u+dist[:,None]*m.n,z]
    faces=np.vstack([f[~cut],tris])
    allv=np.vstack([v,xyz]).astype('f4')
    def compact(t):
        used,idx=np.unique(t.ravel(),return_inverse=True)
        return allv[used],idx.reshape(-1,3)
    insert=np.vstack([top,np.array(tris[seam:])[:,::-1]])
    outside=np.vstack([f[~cut],tris[:seam],top])
    return compact(faces),compact(insert),compact(outside)

if __name__=='__main__':
    install(design())
    v,f=pm.surface(*pm.skin(),1)
    body,accent,outer=engrave(sculpt(v),f)
    write('exports/stand.stl',*body)
    import tempfile
    with tempfile.NamedTemporaryFile(suffix='.stl') as tmp:
        write(tmp.name,*outer)
        check_both(tmp.name)
    # Three disjoint solids including a ring give Euler characteristic 4.
    v,f=accent
    assert len(v)-len(f)//2==4
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    g=coo_matrix((np.ones(f.size),(f.ravel(),np.roll(f,1,axis=1).ravel())),shape=(len(v),len(v)))
    count,labels=connected_components(g,directed=False)
    assert count==3
    for j in range(count):
        ids,t=np.unique(f[labels[f[:,0]]==j].ravel(),return_inverse=True)
        m.holes=[None]*(1-(len(ids)-len(t)//6)//2)
        write(None,v[ids],t.reshape(-1,3))
    import struct
    a,b,c=v[f].transpose(1,0,2)
    normals=np.cross(b-a,c-a)
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    with open('exports/monogram.stl','wb') as out:
        out.write(bytes(80)+struct.pack('<I',len(f)))
        for n,t in zip(normals,v[f]): out.write(n.tobytes()+t.tobytes()+bytes(2))
    print('Z',v[:,2].min(),v[:,2].max())
    np.savez('parts.npz',v=body[0],f=body[1],a=v,t=f)

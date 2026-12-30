"""Engrave the supplied SVG path in the front lip of experiment 15."""
import sys
import xml.etree.ElementTree as ET
from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen
from shapely import Polygon, constrained_delaunay_triangles, orient_polygons
from shapely.affinity import affine_transform
from scipy.interpolate import LinearNDInterpolator
sys.path.insert(0,'../15-uniform-curves')
from curves import model as m, np, install, design, pm, sculpt, write, check_both
HEIGHT, RISE, DEPTH, OFFSET = 13.5, 8.5, .34, .15

def mark():
    pen=RecordingPen()
    parse_path(ET.parse('../logo officina falesiana.svg').find('.//{*}path').get('d'),pen)
    shape=Polygon()
    for cmd,v in pen.value:
        if cmd=='moveTo': points=[v[0]]
        elif cmd=='lineTo': points.append(v[0])
        elif cmd=='curveTo':
            t=np.linspace(0,1,25)[1:,None]
            points.extend(np.hstack([(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3])@np.array([points[-1],*v]))
        elif cmd=='closePath': shape=shape.symmetric_difference(Polygon(points).buffer(0))
        else: raise ValueError(cmd)
    a,b,c,d=shape.bounds
    s=HEIGHT/(d-b)
    return orient_polygons(affine_transform(shape,[s,0,0,-s,75-s*(a+c)/2,-1.3+s*(b+d)/2]).buffer(OFFSET).simplify(.012))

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
        for tri in orient_polygons(constrained_delaunay_triangles(part)).geoms:
            tris.append([index(p,k) for p in tri.exterior.coords[:-1]])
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
    used,idx=np.unique(faces.ravel(),return_inverse=True)
    return np.vstack([v,xyz]).astype('f4')[used],idx.reshape(-1,3)

if __name__=='__main__':
    install(design())
    v,f=pm.surface(*pm.skin(),1)
    path='exports/falesiana.stl'
    write(path,*engrave(sculpt(v),f))
    check_both(path)

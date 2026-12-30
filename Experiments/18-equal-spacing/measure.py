"""Measure intervals on the face of the exported colour insert."""
from inlay import *
raw=np.fromfile('exports/monogram.stl',offset=84,dtype=[('n','<3f4'),('p','<9f4'),('a','<u2')])
p=raw['p'][raw['n'][:,:2]@m.n<-.9].reshape(-1,3,3)
from shapely import union_all, LineString
uv=np.stack([p[:,:,2],(p[:,:,:2]-m.A)@m.u],axis=-1)
part=union_all([Polygon(t) for t in uv])
ring=next(q for q in part.geoms if q.interiors)
x,y=ring.centroid.coords[0]
for dx,dy in [(1,0),(0,1),(0,-1)]:
    line=LineString([(x,y),(x+dx*3.2,y+dy*3.2)])
    inner,outer=sorted((line.intersection(part)).geoms,key=lambda q:q.distance(Point(x,y)))
    widths=[inner.length,outer.distance(inner),outer.length]
    print('C, gap, ring',widths)
    assert np.allclose(widths,WIDTH,atol=.002)

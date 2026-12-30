"""Roof coordinates are developed profile length s and printer Z, in mm."""
import sys
sys.path.insert(0,'../09-rounded-ribs')
import print_mesh as pm
import smooth
from smooth import model, Polygon, np, cKDTree, Path
from shapely import affinity, box
original=model.holes.copy()
rise=1.09
radius=1.25

def arch(p):
    a,b,c,d=p.bounds
    # Retain greatest area under two steep flanks meeting at the upper boundary.
    def candidate(x):
        z=p.intersection(box(x,b-1,x+.00001,d+1)).bounds[3]
        return p.intersection(Polygon([(x,z),(x-100,z-100*rise),(x+100,z-100*rise)]))
    q=max((candidate(x) for x in np.linspace(a+.2,c-.2,61)),key=lambda g:g.area)
    return q.buffer(-radius).buffer(radius,quad_segs=8).simplify(.015)

def install(holes):
    model.holes=holes
    smooth.rim=np.vstack([smooth.samples(p) for p in holes])
    smooth.tree=cKDTree(smooth.rim[:,:2])

def stats(holes):
    print('area',sum(p.area for p in holes),'minimum web',min(a.distance(b) for i,a in enumerate(holes) for b in holes[:i]))
def recover(roofs,max_drop=18):
    from shapely import union_all
    result=roofs.copy()
    for i in sorted(range(len(roofs)),key=lambda i:roofs[i].centroid.y):
        p=roofs[i]
        a,b,c,d=p.bounds
        pad=max(0,min(max_drop,b-(8 if i<23 else 5)))
        # Extrude only the lower contour. Protect existing material between holes.
        extended=p.union(affinity.translate(p,yoff=-pad)).convex_hull
        protect=[q.buffer(max(3.45,min(original[i].distance(original[j]),9))+.08,quad_segs=12)
                 for j,q in enumerate(result) if i!=j and q.distance(extended)<10]
        q=extended.difference(union_all(protect))
        if q.geom_type!='Polygon': q=max(q.geoms,key=lambda g:g.area)
        r=1.8 if i<23 else 1.3
        q=q.buffer(-r).buffer(r,quad_segs=10).simplify(.025)
        if q.geom_type=='Polygon' and q.area>p.area: result[i]=q
    return result

def roof_stats(p):
    # Traverse clockwise so the opening roof runs left to right.
    v=np.array(p.exterior.coords)
    if p.exterior.is_ccw:v=v[::-1]
    dx,dz=np.diff(v,axis=0).T
    bad=dx>abs(dz)+1e-6
    runs=np.split(np.roll(dx*bad,-np.argmin(bad)),np.where(~np.roll(bad,-np.argmin(bad)))[0])
    return max(a.sum() for a in runs)

def design():
    roofs=[affinity.translate(arch(p),yoff=0 if p.centroid.x<240 else 2.8) for p in original]
    holes=recover(roofs,26)
    holes=[p.buffer(-1.8).buffer(1.8,quad_segs=9).simplify(.02) if i<23 else p for i,p in enumerate(holes)]
    assert all(p.is_valid and not p.interiors and p.bounds[1]>=4.9 and p.bounds[3]<146.5 for p in holes)
    assert max(map(roof_stats,holes))<3.3
    assert min(a.distance(b) for i,a in enumerate(holes) for b in holes[:i])>=3.39
    return holes

def print_stl():
    holes=design()
    stats(holes)
    install(holes)
    uv,f=pm.skin()
    pm.write('exports/arched.stl',*pm.surface(uv,f,1))

if __name__=='__main__': print_stl()

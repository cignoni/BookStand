"""Uniform centroidal Voronoi openings with smooth, reversible roofs."""
import sys
sys.path.insert(0,'../14-graded')
from graded import (model, panels, gain, sag, CROWN_DROP, warp, flip, install,
                    pm, sculpt, write, check_both, roof_stats)
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.ndimage import gaussian_filter1d
from shapely import Polygon, MultiPoint, voronoi_polygons, intersection

ROWS, ACROSS = 14,10
WEB = 1.95
SIGMA = 1.65
TARGET = 6.85

def cells(spec):
    foot,top,sign,_=spec
    z=np.linspace(4,146,101)
    frame=Polygon([(foot+5*sign,4),*zip(top+sign*(gain*sag(z,CROWN_DROP)-5),z),(foot+5*sign,146)])
    seeds=[]
    for i in range(ROWS):
        for j in range(ACROSS):
            h=4+142*(j+.5+(-1)**i*.23)/ACROSS
            x=foot+sign*(5+(i+.5)*(abs(top-foot)-10+gain*sag(h,CROWN_DROP))/ROWS)
            seeds.append((x,h))
    pts=np.array(seeds)+np.random.default_rng(42+sign).uniform(-1.35,1.35,(len(seeds),2))
    for k in range(5):
        regions=intersection(voronoi_polygons(MultiPoint(pts),ordered=True).geoms,frame)
        pts=np.array([p.centroid.coords[0] for p in regions])
    return regions

def round_loop(p,z,sigma):
    # Gaussian convolution of a periodic arc-length parametrization.
    v=np.asarray(p.exterior.coords)
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(v,axis=0),axis=1))]
    u=np.arange(256)*t[-1]/256
    xy=np.array([np.interp(u,t,c) for c in v.T]).T
    xy=gaussian_filter1d(xy,sigma*256/t[-1],axis=0,mode='wrap')
    return MultiPoint(np.vstack([xy,xy*[1,-1]+[0,2*z]])).convex_hull

def opening(cell):
    p=cell.buffer(-WEB/2)
    _,b,_,d=p.bounds
    def overlap(z): return p.intersection(flip(p,z))
    z=minimize_scalar(lambda h:-overlap(h).area,bounds=(b,d),method='bounded').x
    q=round_loop(overlap(z),z,SIGMA)
    corrected=roof_stats(q)>TARGET
    if corrected:
        # A parabolic cap has unit slope at +/-R. Round the joins too.
        a,b,c,d=q.bounds
        x=np.linspace(a,c,129)
        for radius in (3.15,2.85,2.55,2.25):
            y=d-(x-(a+c)/2)**2/(2*radius)
            upper=Polygon([*zip(x,y),(c,b-30),(a,b-30)])
            r=round_loop(q.intersection(upper).intersection(flip(upper,z)),z,.64)
            if roof_stats(r)<=TARGET: break
        q=r
    assert q.is_valid and q.area>20 and q.symmetric_difference(flip(q,z)).area<1e-5
    return q,corrected

def design():
    holes,corrected=zip(*(opening(p) for spec in panels for p in cells(spec)))
    print(len(holes),sum(corrected),'adjusted, max span',max(map(roof_stats,holes)),
          'open area',sum(p.area for p in holes),flush=True)
    return [Polygon(warp(np.array(p.segmentize(.55).exterior.coords),True)).simplify(.007) for p in holes]

if __name__=='__main__':
    install(design())
    v,f=pm.surface(*pm.skin(),1)
    path='exports/curves.stl'
    write(path,sculpt(v),f)
    check_both(path)

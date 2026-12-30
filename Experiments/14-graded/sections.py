from graded import *
from shapely.ops import polygonize
from shapely import LineString, Point
import matplotlib.pyplot as plt

def sections(tag):
    data=read(tag)
    tri=np.memmap('exports/'+tag+'.stl',mode='r',offset=84,dtype=[('n','<3f4'),('p','<9f4'),('a','<u2')])['p'].reshape(-1,3,3)
    centers=tri.mean(axis=1)
    tree=cKDTree(centers)
    samples={}
    for key,(_,_,x,z,y,w) in data['edges'].items():
        panel=int(key[0])
        a,b=np.array([x,z]),np.array([y,w])
        if np.linalg.norm(a-b)<10: continue
        mid=(a+b)/2
        unit=(b-a)/np.linalg.norm(b-a)
        def vector(v): return np.r_[(model.u if panel==0 else -back)*v[0],v[1]]
        origin=model.B if panel==0 else model.F
        center=np.r_[origin,0]+vector(mid-[panels[panel][0],0])
        along=vector(unit)
        across=vector(unit[::-1]*[-1,1])
        normal=np.r_[model.n if panel==0 else model.unit(model.rear),0]
        p=tri[tree.query_ball_point(center,9)]-center
        dist=p@along
        p=p[(dist.max(axis=1)>0)&(dist.min(axis=1)<=0)]
        def cut(p,q):
            x,y=p@along,q@along
            use=(x>0)!=(y>0)
            return p[use]+(q-p)[use]*(x[use]/(x-y)[use])[:,None]
        pts=cut(p.reshape(-1,3),np.roll(p,1,axis=1).reshape(-1,3))
        xy=np.round(pts@np.stack([across,normal]).T,5)
        for g in polygonize([LineString(r) for r in xy.reshape(-1,2,2)]):
            if g.contains(Point(0,0)):
                samples[key]=(4*np.pi*g.area/g.length**2,g)
    return samples
if __name__=='__main__':
    s=sections(sys.argv[1])
    print(len(s),np.percentile([v[0] for v in s.values()],[10,50,90]))
    print(sorted((v[0],k) for k,v in s.items())[-5:])

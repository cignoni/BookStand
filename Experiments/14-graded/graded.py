"""Generate variable density Voronoi cells on the actual curved-outline panels."""
from fem import *
from dense import gaussian_filter,cKDTree,MultiPoint,voronoi_polygons,clip,cap
from scipy.optimize import minimize_scalar
from shapely import intersection
from shapely.affinity import scale
import csv
front=model.breaks[4]
rear=model.breaks[-1]
panels=[(front,model.breaks[5],1,[7,6,5,4,4,5,6,7]),(rear,model.breaks[6],-1,[7,6,5,4,5,6,7])]
back=model.unit(90+model.rear)
bis=-(model.u+back)
bis/=np.linalg.norm(bis)
gain=(bis@model.u)/(-bis[1]-bis@model.n)
def warp(xy,reverse=False):
    x,z=xy.T
    sign=np.where(x<model.breaks[5]+10,1,-1)
    tangent=np.where(sign==1,model.breaks[5],model.breaks[6])
    ratio=1+gain*sag(z,CROWN_DROP)/78
    return np.c_[x+sign*np.maximum(0,(x-tangent)*sign+78)*((1/ratio if reverse else ratio)-1),z]

def envelope(tag):
    a,b=[np.load('results/'+tag+'_'+name+'.npz') for name in ('grip','slide')]
    uv=warp(a['uv'])
    stress=np.maximum(a['stress'],b['stress'])
    q=np.indices((436,151)).reshape(2,-1).T
    return stress[cKDTree(uv).query(q)[1]].reshape(436,151)

def sites(spec,field):
    foot,top,sign,counts=spec
    z=np.linspace(4,146,101)
    frame=Polygon([(foot+5*sign,4),*zip(top+sign*(gain*sag(z,CROWN_DROP)-5),z),(foot+5*sign,146)])
    span=abs(top-foot)
    seeds=[]
    for i,m in enumerate(counts):
        v=(i+.5)/len(counts)
        for j in range(m):
            h=(j+.5)/m
            seeds.append([foot+sign*(5+v*(span-10+gain*sag(h*142+4,CROWN_DROP))),4+142*h])
    pts=np.array(seeds)+np.random.default_rng(len(counts)).uniform(-1.6,1.6,(sum(counts),2))
    xy=np.mgrid[min(foot,top):max(foot,top):.8,4:146:.8].reshape(2,-1).T
    from shapely import contains_xy
    xy=xy[contains_xy(frame,*xy.T)]
    rad=((xy[:,0]-foot)*sign/span-.48)**2/.46**2+((xy[:,1]-75)/71)**2
    weight=.10+rad**1.65+.35*gaussian_filter(field,7)[tuple(xy.astype(int).T)]**2
    for _ in range(7):
        idx=cKDTree(pts).query(xy)[1]
        centers=np.stack([np.bincount(idx,weight*c)/np.bincount(idx,weight) for c in xy.T],axis=1)
        pts=.25*pts+.75*centers
    return pts,frame

def symmetric(core):
    def symmetric_part(z):
        return core.intersection(flip(core,z))
    _,b,_,d=core.bounds
    z=minimize_scalar(lambda z:-symmetric_part(z).area,bounds=(b,d),method='bounded').x
    upper=cap(symmetric_part(z).simplify(.025),3.7)
    pair=upper.intersection(flip(upper,z))
    p=pair.buffer(1.95,quad_segs=7)
    v=np.asarray(p.exterior.coords[:-1])
    v=v[v[:,1]>z+1.e-6]
    return MultiPoint(np.vstack([v,v*[1,-1]+[0,2*z]])).convex_hull

def design(source='baseline13',factor=1.,boost=1.5,previous=None):
    raw=envelope(source)
    sm=gaussian_filter(raw,2.4)
    result=dict(sites=[],edges={},holes=[],physical=[])
    for panel,spec in enumerate(panels):
        pts,frame=sites(spec,raw)
        if previous: pts=np.array(previous['sites'][panel])
        result['sites'].append(pts.tolist())
        cells=intersection(voronoi_polygons(MultiPoint(pts),ordered=True).geoms,frame)
        for i,cell in enumerate(cells):
            xy=np.array(cell.exterior.coords[:-1])
            poly=list(xy)
            for p,q in zip(xy,np.roll(xy,-1,axis=0)):
                mid=(p+q)/2
                normal=np.array([p[1]-q[1],q[0]-p[0]])/np.linalg.norm(q-p)
                if (pts[i]-mid)@normal>0:normal=-normal
                dist=np.linalg.norm(pts-mid,axis=1)
                nbr=np.flatnonzero((abs(dist-dist[i])<1e-6)&(np.arange(len(pts))!=i))
                stress=np.percentile(sm[tuple(np.rint(np.linspace(p,q,21)).astype(int).T)],85)
                if len(nbr):
                    j=nbr[0]
                    key=f'{panel}-{min(i,j)}-{max(i,j)}'
                    lower=np.clip((133-mid[0])/38,0,1)
                    w=(2.0+2.5*stress+.45*abs(normal[1])+boost*lower)*factor
                    if previous:
                        w=previous['edges'][key][0]*np.clip(stress/.72,.48,1.75)**.35*factor+boost*lower
                    w=np.clip(w,2.5,7.6)
                    inset=w/2
                    result['edges'][key]=[w,stress,*p,*q]
                else:inset=1.45+1.55*stress
                poly=clip(poly,normal,mid@normal-inset-1.95)
            shape=symmetric(Polygon(poly))
            assert shape.area>40 and roof_stats(shape)<7.45
            result['physical'].append(list(shape.exterior.coords))
            result['holes'].append(warp(np.array(shape.segmentize(.7).exterior.coords),True).tolist())
    return result

def rounded(uv,factor,strength):
    # Apply the same 1D Laplacian profile in print and FEM meshes.
    s,z=uv.T
    normal=(model.curve(s+.0001)-model.curve(s-.0001))[:,::-1]*[1,-1]/.0002
    half=model.t(s)/2
    xyz=np.c_[model.curve(s)+normal*(half*factor)[:,None],z]
    if not strength: return xyz
    dist,idx=smooth.tree.query(uv,distance_upper_bound=1.85)
    mask=dist<1.85
    rim=smooth.rim[idx[mask]]
    n=rim[:,2:]
    along=np.maximum(0,((uv[mask]-rim[:,:2])*n).sum(axis=1))
    depth=half[mask]*(1-abs(factor[mask]))
    scale=np.minimum(1.12,half[mask]/1.38)*strength
    u=(along+depth)/scale
    # Taper before the midplane or the medial line between adjacent rims.
    delta=np.interp(u,smooth.distance,smooth.delta)
    shift=scale*delta
    tangent=normal[mask][:,::-1]*[-1,1]
    across=shift*np.clip((1.24-dist[mask])/.55,0,1)
    inward=shift*np.clip(abs(factor[mask])*2,0,1)*np.clip((1.85-dist[mask])/.65,0,1)
    xyz[mask]+=np.c_[tangent*n[:,:1],n[:,1]]*across[:,None]
    xyz[mask,:2]-=normal[mask]*np.sign(factor[mask,None])*inward[:,None]
    return xyz

base_wall=model.t
def activate(d,steps=196):
    from scipy.interpolate import PchipInterpolator
    if 'wall' in d:
        adjustment=PchipInterpolator([0,24,46,80,113,145,185,230,258,292,330,375,410,435],d['wall'])
        model.t=lambda s:base_wall(s)*adjustment(s)
    else: model.t=base_wall
    holes=[Polygon(p).simplify(.009) for p in d['holes']]
    install(holes)
    smooth.distance,smooth.delta=smooth.kernel(steps)
    pm.coords=smooth.coords=rounded

def trial(tag,d,h=3.3):
    activate(d)
    Path('results/'+tag+'.json').write_text(json.dumps(d))
    solve(h,1,tag)

def read(tag):
    return json.loads(Path('results/'+tag+'.json').read_text())

def print_model(tag):
    d=read(tag)
    activate(d)
    uv,f=pm.skin()
    v,f=pm.surface(uv,f,1)
    w=sculpt(v)
    path='exports/'+tag+'.stl'
    write(path,w,f)
    check_both(path)

if __name__=='__main__':
    trial('trial1',design())
    trial('trial2',design('trial1',1.14,.28,read('trial1')))
    d=design('trial2',1.04,.1,read('trial2'))
    d['wall']=[1,.94,1,1,1.08,1.10,1.145,1.15,1.13,1.11,1.04,.93,.95,1]
    trial('trial3',d)
    d=design('trial3',1.045,.14,read('trial3'))
    d['wall']=[1,.94,1,1,1.08,1.12,1.21,1.22,1.19,1.16,1.06,1,.95,1]
    trial('trial4',d)
    d['wall']=[1,.85,.94,1,1.10,1.12,1.20,1.21,1.18,1.15,1.06,.96,.93,1]
    trial('graded',d,1.8)
    print_model('graded')

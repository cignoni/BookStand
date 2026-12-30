"""Constrained Lloyd and shared-edge sizing on the developed 08 profile."""
import sys,json
from pathlib import Path
sys.path.insert(0,'../10-arched')
from arches import np,model,Polygon,install,smooth,pm,roof_stats
from lloyd import gaussian_filter,cKDTree,MultiPoint,voronoi_polygons,box,clip,stress_grid,solve,mass
from shapely import intersection
panels=[(*model.breaks[4:6],9,7),(*model.breaks[6:8],8,7)]
LIMIT=8.
GUARD=1.0
R=2.05

def cap(core,limit):
    # A convex roof's shallow part lies between the two 45 degree tangencies.
    # Limit its extent on the eroded polygon, then restore the corner radius.
    p=np.asarray(core.exterior.coords[:-1])
    left=p[np.argmax(p[:,1]-p[:,0])]
    right=p[np.argmax(p[:,1]+p[:,0])]
    if right[0]-left[0]<=limit: return core
    # Maximize retained area among translated bevel pairs of the allowed width.
    # Contacts sit on the upper envelope, with steep flanks extending outwards.
    x=np.linspace(left[0],right[0]-limit,11)
    slope=1.13
    def heights(xs):
        a,b=p,np.roll(p,-1,axis=0)
        use=abs(b[:,0]-a[:,0])>1e-8
        a,b=a[use],b[use]
        k=(xs[:,None]-a[:,0])/(b[:,0]-a[:,0])
        return np.max(np.where((k>=-1e-6)&(k<=1.000001),a[:,1]+k*(b[:,1]-a[:,1]),-np.inf),axis=1)
    l=heights(x)-slope*x
    r=heights(x+limit)+slope*(x+limit)
    # Choose the least material added using vertical quadrature.
    grid=np.linspace(p[:,0].min(),p[:,0].max(),60)
    cut=np.maximum(0,heights(grid)-np.minimum(l[:,None]+slope*grid,r[:,None]-slope*grid))
    k=np.argmin(cut.sum(axis=1))
    v=clip(list(p),np.array([-slope,1]),l[k])
    return Polygon(clip(v,np.array([slope,1]),r[k]))

def seed(a,b,n,m):
    rng=np.random.default_rng(n+471)
    return np.array([[a+5+(i+.5+.19*(-1)**j)*(b-a-10)/n,4+(j+.5)*142/m]
                     for j in range(m) for i in range(n)])+rng.uniform(-2.8,2.8,(n*m,2))

def panel(pts,par,field,scale,boost):
    a,b,n,m=par
    frame=box(a+5,4,b-5,146)
    cells=intersection(voronoi_polygons(MultiPoint(pts),ordered=True).geoms,frame)
    edges={}; holes=[]; loss=0; raw=[]
    for i,cell in enumerate(cells):
        xy=np.array(cell.exterior.coords[:-1])
        poly=list(xy)
        for p,q in zip(xy,np.roll(xy,-1,axis=0)):
            mid=(p+q)/2
            normal=np.array([p[1]-q[1],q[0]-p[0]])/np.linalg.norm(q-p)
            if (pts[i]-mid)@normal>0: normal=-normal
            dist=np.linalg.norm(pts-mid,axis=1)
            neighbors=np.flatnonzero((abs(dist-dist[i])<1e-6)&(np.arange(len(pts))!=i))
            sample=np.linspace(p,q,21)
            stress=np.percentile(field[tuple(np.rint(sample).astype(int).T)],85)
            if len(neighbors):
                j=neighbors[0]
                key=f'{min(i,j)}-{max(i,j)}'
                axial=abs(normal[1])
                target=scale*(1.9+1.85*stress+.45*axial)+boost*(.3+.7*axial)*np.clip((135-mid[0])/35,0,1)
                inset=float(np.clip(target,2.35,5.6))/2
                edges[key]=[2*inset,stress]
            else: inset=1.4+1.4*stress
            poly=clip(poly,normal,mid@normal-inset-R)
        if len(poly)<3: raise ValueError('cell collapsed')
        core=Polygon(poly)
        before=core.buffer(R,quad_segs=6)
        raw.append(roof_stats(before))
        for margin in [0,.5,1.25,2.25]:
            roof=cap(core,LIMIT-GUARD-R*np.sqrt(2)-margin).buffer(R,quad_segs=6)
            if roof_stats(roof)<=LIMIT-GUARD: break
        if roof_stats(roof)>LIMIT-GUARD or roof.area<32: raise ValueError('infeasible roof')
        holes.append(roof)
        loss+=before.area-roof.area
    return holes,edges,loss,raw

def relax(index,field,old,steps,scale,boost):
    par=panels[index]
    a,b,n,m=par
    pts=seed(*par) if old is None else np.array(old['sites'][index])
    xy=np.mgrid[a+5:b-5:.8,4:146:.8].reshape(2,-1).T
    weights=.19+gaussian_filter(field,6)[tuple(np.rint(xy).astype(int).T)]**2
    sm=gaussian_filter(field,2)
    log=[]
    for iteration in range(steps):
        ids=cKDTree(pts).query(xy)[1]
        centers=np.stack([np.bincount(ids,weights*c)/np.bincount(ids,weights) for c in xy.T],axis=1)
        options=[]
        for alpha in [.35,.8,1.12]:
            trial=pts+alpha*(centers-pts)
            try: holes,edges,loss,raw=panel(trial,par,sm,scale,boost)
            except ValueError: continue
            cost=np.average(cKDTree(trial).query(xy)[0]**2,weights=weights)
            # Penalize roof area sacrificed, even when both layouts pass the hard cap.
            options.append((cost+.012*loss,alpha,trial,holes,edges,loss,raw))
        if not options: raise RuntimeError('No feasible update')
        _,alpha,pts,holes,edges,loss,raw=min(options,key=lambda o:o[0])
        log.append([alpha,loss,max(raw),max(map(roof_stats,holes))])
    return pts.tolist(),holes,edges,log,raw

def run(tag,previous=None,steps=4,scale=1,h=4,boost=0):
    root=Path('results',previous) if previous else Path('../08-stress-lloyd/results/fine')
    old=json.loads((root/'design.json').read_text()) if previous else None
    field=stress_grid(root/'meshes')
    sides=[relax(i,field,old,steps,scale,boost) for i in range(2)]
    holes=sides[0][1]+sides[1][1]
    gap=min(p.distance(q) for i,p in enumerate(holes) for q in holes[:i])
    assert gap>2.349
    design=dict(sites=[s[0] for s in sides],edges={str(i)+'-'+k:v for i,s in enumerate(sides) for k,v in s[2].items()},
                history=[s[3] for s in sides],original_spans=sides[0][4]+sides[1][4],minimum_gap=gap,
                grams=mass(holes,model.t),holes=[list(p.exterior.coords) for p in holes])
    print('gap',gap,'span',max(map(roof_stats,holes)),flush=True)
    solve(tag,design,h)


def selected():
    data=json.loads(Path('results/second/design.json').read_text())
    holes=[Polygon(x) for x in data['holes']]
    install(holes)
    return data,holes

if __name__=='__main__':
    run('first')
    run('second','first',2,.96,3.5,1.7)
    selected()
    smooth.solve(1.8,1,'dense')

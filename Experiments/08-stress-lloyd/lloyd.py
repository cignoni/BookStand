"""08. Solve from this directory. Reuse 07's geometry and solver unmodified."""
import os,sys,subprocess,tempfile,csv
from contextlib import chdir
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from shapely import Polygon, MultiPoint, voronoi_polygons, box
prev=Path('../07-adaptive/validation').resolve()
sys.path.insert(0,str(prev))
with chdir(prev):
    import model,post
    from design import breaks,width,generate,json
    from optimize import mass
panels=[(breaks[4],breaks[5],23),(breaks[6],breaks[7],19)]
def stress_grid(directory):
    a,b=[np.load(directory/(case+'.npz')) for case in ('grip','slide')]
    assert np.array_equal(a['uv'],b['uv'])
    xy=np.indices((436,151)).reshape(2,-1).T
    # Extend into voids by nearest skin vertex before smoothing.
    nearest=cKDTree(a['uv']).query(xy)[1]
    return np.maximum(a['stress'],b['stress'])[nearest].reshape(436,151)

def sites(a,b,count,field,panel,old=None,steps=8):
    frame=box(a+5,4,b-5,width-4)
    xy=np.mgrid[a+5:b-5:.65,4:width-4:.65].reshape(2,-1).T+.325
    xy=xy[(xy[:,0]<b-5)&(xy[:,1]<width-4)]
    smoothed=gaussian_filter(field,7)
    weights=.15+smoothed[tuple(np.rint(xy).astype(int).T)]**2
    pts=np.random.default_rng(108+panel).uniform(frame.bounds[:2],frame.bounds[2:],(count,2)) if old is None else old
    for _ in range(steps):
        ids=cKDTree(pts).query(xy)[1]
        centers=np.stack([np.bincount(ids,weights*c)/np.bincount(ids,weights) for c in xy.T],axis=1)
        pts=.2*pts+.8*centers
    return pts,frame

def clip(vertices,normal,limit):
    result=[]
    for p,q in zip(vertices,vertices[1:]+vertices[:1]):
        d,e=p@normal-limit,q@normal-limit
        if d<=0: result.append(p)
        if (d<=0)!=(e<=0): result.append(p+(q-p)*d/(d-e))
    return result

def layout(field,old=None,steps=8,scale=1,manual=None,rim=0):
    sm=gaussian_filter(field,2)
    holes=[]; edges={}; points=[]
    for panel,params in enumerate(panels):
        pts,frame=sites(*params,field,panel,None if old is None else np.array(old['sites'][panel]),steps)
        points.append(pts.tolist())
        cells=[c.intersection(frame) for c in voronoi_polygons(MultiPoint(pts),ordered=True).geoms]
        for i,cell in enumerate(cells):
            # Inset each side by half its own shared width plus the rounding radius.
            poly=list(map(np.array,cell.exterior.coords[:-1]))
            xy=np.array(poly)
            for p,q in zip(xy,np.roll(xy,-1,axis=0)):
                mid=(p+q)/2
                normal=np.array([p[1]-q[1],q[0]-p[0]])/np.linalg.norm(q-p)
                if (pts[i]-mid)@normal>0: normal=-normal
                dist=np.linalg.norm(pts-mid,axis=1)
                neighbors=np.flatnonzero((abs(dist-dist[i])<1e-6)&(np.arange(len(pts))!=i))
                if len(neighbors):
                    j=neighbors[0]
                    key=f'{panel}-{min(i,j)}-{max(i,j)}'
                    if key not in edges:
                        sample=np.linspace(p,q,41)
                        stress=np.percentile(sm[tuple(np.rint(sample).astype(int).T)],85)
                        target=(3.25+3.1*stress)*scale
                        if old and key in old['edges']:
                            before=old['edges'][key]['width']
                            target=before*(np.clip(stress/.83,.4,1.8)**.32)*scale
                        value=float(np.clip(target,3.4,8.5))
                        if manual: value=manual.get(key,value)
                        edges[key]=dict(width=value,stress=stress,p=p.tolist(),q=q.tolist())
                    inset=edges[key]['width']/2
                else:
                    sample=np.linspace(p,q,41)
                    load=np.percentile(sm[tuple(np.rint(sample).astype(int).T)],85)
                    inset=2.2+rim*max(0,load-.4)
                poly=clip(poly,normal,mid@normal-inset-4.5)
            if len(poly)<3: raise ValueError('collapsed cell')
            holes.append(Polygon(poly).buffer(4.5,quad_segs=7))
    assert min(h.distance(g) for i,h in enumerate(holes) for g in holes[:i])>=3.399
    return holes,dict(sites=points,edges=edges,grams=mass(holes,model.t),holes=[list(h.exterior.coords) for h in holes])

def solve(tag,design,h,save=False):
    model.holes=[Polygon(p) for p in design['holes']]
    out=Path('results',tag).resolve()
    out.mkdir(exist_ok=True)
    (out/'design.json').write_text(json.dumps(design))
    print(tag,'mass',design['grams'],'edges',len(design['edges']),flush=True)
    with tempfile.TemporaryDirectory() as work:
        with chdir(work):
            model.mesh(h)
            for name in ['grip','slide']:
                with open(name+'.log','w') as log:
                    subprocess.run([os.environ.get('CCX','ccx'),name],stdout=log,stderr=subprocess.STDOUT,
                        env=dict(os.environ,OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1'),check=True)
                assert 'Job finished' in Path(name+'.log').read_text()
        with chdir(out):
            Path('meshes').mkdir(exist_ok=True)
            post.process(Path(work),'solid',True)
            if save:
                import zipfile
                with zipfile.ZipFile('inputs.zip','w',zipfile.ZIP_DEFLATED) as z:
                    for f in ['grid.npz','grip.inp','slide.inp','grip.log','slide.log']: z.write(Path(work)/f,f)
def trial(tag,source=None,steps=8,scale=1,h=4,rim=0):
    root=Path('results',source) if source else prev
    old=json.loads((root/'design.json').read_text()) if source else None
    _,design=layout(stress_grid(root/'meshes'),old,steps,scale,rim=rim)
    solve(tag,design,h)


def reinforce(tag,source,boost,scale,rim,h=4):
    root=Path('results',source)
    old=json.loads((root/'design.json').read_text())
    field=stress_grid(root/'meshes')
    _,proposal=layout(field,old,0,scale,rim=rim)
    sizes={}
    for key,e in proposal['edges'].items():
        a,b=np.array(e['p']),np.array(e['q'])
        s=(a[0]+b[0])/2
        # Bias updates toward ribs spanning the length of the lower back.
        along=abs((b-a)[0])/np.linalg.norm(b-a)
        sizes[key]=min(10,e['width']+boost*(.4+.6*along)*np.clip((162-s)/45,0,1))
    _,design=layout(field,old,0,scale,sizes,rim)
    solve(tag,design,h)

if __name__=='__main__':
    trial('first')
    trial('second','first',2,1.18)
    trial('third','second',1,1.21,rim=2)
    trial('fourth','third',0,1.17,rim=3)
    reinforce('fifth','fourth',2.2,1.18,3.8)
    reinforce('sixth','fourth',1.55,1.19,3.8,2.5)
    solve('fine',json.loads(Path('results/sixth/design.json').read_text()),1.65,True)

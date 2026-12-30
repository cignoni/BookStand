"""Mirror each 11 opening locally across its own build-height midline."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,'../11-bridge-aware')
from export import write,spans
from dense import cap,model, Polygon, np, json, R, LIMIT, pm, install, roof_stats
from shapely.affinity import scale
from scipy.optimize import minimize_scalar
base=Path('../11-bridge-aware')
original=[Polygon(x) for x in json.loads((base/'results/second/design.json').read_text())['holes']]

def flip(p,z):
    return scale(p,yfact=-1,origin=(0,z))

def mirror(p):
    # Work on inset contours to keep a continuous round at the waist.
    core=p.buffer(-R*.96)
    a,b,c,d=core.bounds
    def overlap(z): return core.intersection(flip(core,z))
    z=minimize_scalar(lambda y:-overlap(y).area,bounds=(b,d),method='bounded').x
    upper=cap(overlap(z).simplify(.015),3.7)
    q=upper.intersection(flip(upper,z)).buffer(R*.96,quad_segs=7)
    # Remove floating point slivers by mirroring one half explicitly.
    points=np.array(q.exterior.coords[:-1])
    half=points[points[:,1]>z+1e-6]
    q=Polygon(np.vstack([half,half*[1,-1]+[0,2*z]])).convex_hull
    assert q.is_valid and q.symmetric_difference(flip(q,z)).area<1e-6
    assert q.area>25 and max(roof_stats(q),roof_stats(flip(q,z)))<LIMIT
    return q

def check(path):
    raw=np.fromfile(path,dtype=[('n','<3f4'),('p','<9f4'),('a','<u2')],offset=84)
    raw['n'][:,2]*=-1
    raw['p'][:,2::3]=150-raw['p'][:,2::3]
    with tempfile.NamedTemporaryFile(suffix='.stl') as tmp:
        tmp.write(bytes(84))
        tmp.flush()
        raw.tofile(tmp)
        tmp.flush()
        for label,file in [('original',path),('flipped',tmp.name)]:
            data=spans(file)
            print(label,len(data),data[0])
            np.savetxt(label+'.csv',data,delimiter=',',header='projected_mm,depth,height,print_z')
            assert len(data)==len(original) and data[0][0]<=LIMIT

if __name__=='__main__':
    holes=list(map(mirror,original))
    print('areas',sum(p.area for p in original),sum(p.area for p in holes),flush=True)
    install(holes)
    path='exports/mirrored.stl'
    write(path,*pm.surface(*pm.skin(),1))
    check(path)

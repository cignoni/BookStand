"""Constrained search over stress-weighted cell offsets and thickness ramps."""
from design import *
from simulate import run
from shapely import contains_xy,union_all
import sys
from functools import partial

def sensitivity(data):
    # Envelope around each opening over both support conditions.
    s,z=data['s'],data['z']
    stress=np.maximum(data['grip'],data['slide'])
    return np.array([np.nanpercentile(stress[contains_xy(h.buffer(6),
                     (s[1:]+s[:-1])[:,None]/2,(z[1:]+z[:-1])/2)],95) for h in original])

def build(weights,x):
    if x is None: return original,baseline
    front,rear_cut,low,high,leg,tail,heel=x
    def thickness(s):
        knots=[0,12,30,44,55,59,66,79,107,137,156,182,222,239,259,282,308,346,390,423,434.51]
        values=[2.4,1.65,1.65,2.1,2.4,2.4,heel,low,low,2.45,high-.25,high,high,2.85,leg,leg,leg-.1,leg-.4,tail,tail,2.4]
        i=np.clip(np.searchsorted(knots,s)-1,0,len(knots)-2)
        a=np.array(knots)
        v=np.array(values)
        t=(s-a[i])/(a[i+1]-a[i])
        return v[i]+(v[i+1]-v[i])*t*t*(3-2*t)
    holes=[]
    for h,w in zip(original,weights):
        delta=front+1.6*(1.07-w) if h.centroid.x<breaks[5] else rear_cut+1.4*(.58-w)
        holes.append(h.buffer(np.clip(delta,-1.2,1.15),quad_segs=3))
    return holes,thickness

def mass(holes,t):
    # Integrate through the thickness on the developed sheet.
    s=np.arange(.125,breaks[-1],.25)
    z=np.arange(.125,width,.25)
    solid=~contains_xy(union_all(holes),s[:,None],z)
    return (solid.sum(axis=1)@t(s)*.25**2+width*np.pi*wall**2/4)*.00124

def evaluate(step,x,weights):
    holes,t=build(weights,x)
    metrics,data=run(step,holes,t)
    g=mass(holes,t)
    print(step,x,round(g,2),np.round(metrics,3),flush=True)
    return g,metrics,data

if __name__=='__main__':
    base=evaluate(1.5,None,None)
    weights=sensitivity(base[2])
    np.save('results/weights.npy',weights)
    np.savez('results/baseline.npz',**base[2])
    # Two-stage constrained enumeration. Reduce the rear leg or upper
    # thickness in steps, keeping material around the lower ribs.
    coarse=evaluate(2,None,None)
    pool=[
        [.1,1.1,3.5,2.95,3,1.65,3.25],
        [.35,1.1,3.55,3,3,1.65,3.2],
        [.55,1.1,3.75,3.1,2.9,1.65,3.35],
        [.45,1.15,3.55,3.1,3.05,1.65,3.2],
        [.6,1.15,3.6,3.2,3.05,1.65,3.2],
        [.45,1.15,3.55,3.05,2.95,1.65,3.25],
        [.48,1.15,3.6,3,2.9,1.65,3.25],
        [.4,1.15,3.55,3,2.9,1.65,3.2],
        [.5,.95,3.6,3.05,2.85,1.65,3.25],
        [.35,1,3.55,2.95,2.85,1.65,3.25],
        [.5,1.1,3.65,3.1,2.95,1.65,3.3],
        [.3,1,3.55,3.05,3,1.65,3.3],
        [.45,.9,3.55,3.15,3,1.65,3.25],
        [.25,.85,3.55,3.05,2.95,1.65,3.25]]
    history=[]
    best=base[0]
    for x in sorted(pool,key=lambda v:mass(*build(weights,v))):
        g,y,_=evaluate(2,x,weights)
        row=dict(parameters=x,grams=g,coarse=y.tolist())
        history.append(row)
        if g<best and np.all(y<=coarse[1]*1.05):
            g,y,data=evaluate(1.5,x,weights)
            row['fine']=y.tolist()
            if np.all(y<=base[1]):
                best=g
                generate(*build(weights,x))
                np.savez('results/selected.npz',**data)
                Path('results/selected.json').write_text(json.dumps(row,indent=2))
        Path('results/search.json').write_text(json.dumps(history,indent=2))
    assert best<base[0], 'No feasible improvement'
    # Independent refinement after the candidate selection.
    chosen=json.loads(Path('results/selected.json').read_text())['parameters']
    for candidate in [None,chosen]:
        _,y,data=evaluate(1.25,candidate,weights)
        np.savez('results/check'+str(candidate is None)+'.npz',**data)
        if candidate is None: limits=y
        else: assert np.all(y<=limits)

"""A circular crown and a lower retaining lip, measured in the front view."""
import sys
sys.path.insert(0,'../12-mirrored-arches')
from mirrored import *
from export import spans
CROWN_DROP=22.0
LIP_DROP=8.5

def sag(z,drop):
    if drop==0: return np.zeros_like(z)
    half=model.width/2
    radius=(half**2+drop**2)/(2*drop)
    return radius-np.sqrt(radius**2-(z-half)**2)

def sculpt(v):
    assert 0<=LIP_DROP<model.lip-model.bend and 0<=CROWN_DROP<=28
    xy=v[:,:2].astype(float)
    z=np.clip(v[:,2].astype(float),0,model.width)
    # Compress only the straight shank and translate its small rounded cap.
    h=(xy-model.A)@model.u
    lip=(xy-model.A)@model.n<3
    shift=sag(z,LIP_DROP)*np.clip(1+h/(model.lip-model.bend),0,1)
    xy[lip]-=shift[lip,None]*model.u
    # Lower the tangent top arc and increase its radius so both bearing
    # planes remain unchanged. Its centre travels along the angle bisector.
    back=model.unit(90+model.rear)
    bisector=-(model.u+back)
    bisector/=np.linalg.norm(bisector)
    growth=bisector@model.n
    dist=sag(z,CROWN_DROP)/(-bisector[1]-growth)
    offset=xy-model.O
    top=((offset@model.u)>=0)&((offset@back)>=0)
    active=top|(xy[:,1]>92)
    front=(offset@(model.n+model.unit(model.rear)))<0
    for tangent,at,mask in [(model.u,model.T,front),(back,model.D,~front)]:
        side=active&~top&mask
        s=(xy[side]-at)@tangent
        ratio=np.clip(1+s/78,0,1)
        xy[side]+=tangent*(dist[side]*ratio*(bisector@tangent))[:,None]
    radial=offset[top]/np.linalg.norm(offset[top],axis=1)[:,None]
    xy[top]+=dist[top,None]*(bisector+growth*radial)
    return np.c_[xy,z].astype('f4')

def layout():
    from dense import cap
    from mirrored import flip
    back=model.unit(90+model.rear)
    bisector=-(model.u+back)
    bisector/=np.linalg.norm(bisector)
    gain=(bisector@model.u)/(-bisector[1]-bisector@model.n)
    result=[]
    for p in map(mirror,original):
        a,b,c,d=p.bounds
        z=(b+d)/2
        sign=1 if c<model.breaks[5] else -1
        tangent=model.breaks[5 if sign==1 else 6]
        def transform(v,reverse=False):
            x,y=v.T
            h=(x-tangent)*sign+78
            ratio=1+gain*sag(y,CROWN_DROP)/78
            return np.c_[x+sign*np.maximum(h,0)*((1/ratio if reverse else ratio)-1),y]
        if max((a-tangent)*sign,(c-tangent)*sign)<-78:
            result.append(p)
            continue
        # Reserve a symmetric aperture inside the deformed local panel.
        tmp=Polygon(transform(np.array(p.segmentize(.5).exterior.coords)))
        inner=tmp.intersection(flip(tmp,z)).buffer(-1.6).simplify(.045)
        # Erode mildly concave sections before building the two shoulders.
        upper=cap(inner.convex_hull,3.55)
        q=upper.intersection(flip(upper,z)).buffer(1.6,quad_segs=8)
        result.append(Polygon(transform(np.array(q.segmentize(.65).exterior.coords),True)).simplify(.008))
    return result

def check_both(path):
    raw=np.fromfile(path,dtype=[('n','<3f4'),('p','<9f4'),('a','<u2')],offset=84)
    with tempfile.NamedTemporaryFile(suffix='.stl') as tmp:
        # Reflect in print Z. Only the vertical component of the face normal
        # and the projected roof length enter the overhang calculation.
        raw['n'][:,2]*=-1
        raw['p'][:,2::3]=150-raw['p'][:,2::3]
        tmp.write(bytes(84))
        tmp.flush()
        raw.tofile(tmp)
        tmp.flush()
        for label,file in [('original',path),('flipped',tmp.name)]:
            data=spans(file)
            print(label,len(data),data[0])
            np.savetxt(label+'.csv',data,delimiter=',',header='projected_mm,depth,height,print_z')
            # A single opening can contribute several disconnected shallow patches.
            assert data[0][0]<=LIMIT

if __name__=='__main__':
    install(layout())
    v,f=pm.surface(*pm.skin(),1)
    path='exports/silhouette.stl'
    write(path,sculpt(v),f)
    check_both(path)

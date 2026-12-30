"""Linear quadrilateral shell model. Units N and mm."""
from design import *
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from shapely import contains_xy,union_all
import sys
E,nu=2500,.35
Q=E/(1-nu**2)*np.array([[1,nu,0],[nu,1,0],[0,0,(1-nu)/2]])
G=5/6*E/(2*(1+nu))
def element(a,b,t):
    # Local translations and two rotations of the surface normal.
    # Bilinear membrane and bending. Interpolate shear from edge midpoints.
    X=np.array([-1,1,1,-1])
    Y=np.array([-1,-1,1,1])
    K=np.zeros((20,20))
    for x in [-1/np.sqrt(3),1/np.sqrt(3),0]:
        for y in [-1/np.sqrt(3),1/np.sqrt(3),0]:
            if (x==0)!=(y==0): continue
            dx=X*(1+y*Y)/(2*a)
            dy=Y*(1+x*X)/(2*b)
            m=np.zeros((3,20))
            m[0,0::5]=m[2,1::5]=dx
            m[1,1::5]=m[2,0::5]=dy
            k=np.roll(m,3,axis=1)
            h=np.zeros((2,20))
            h[0,2::5],h[1,2::5]=dx,dy
            h[0,3::5],h[1,4::5]=(1+y*Y)/4,(1+x*X)/4
            if x:
                K+=a*b*t/4*(m.T@Q@m+t*t/12*k.T@Q@k+G*h.T@h)
    return K,Q@(m+t*k/2),Q@(m-t*k/2)

def run(step,graded):
    s=samples(step)
    # Resolve the front tangent point explicitly so the lever arm is mesh independent.
    contact=breaks[3]+bend*np.radians(lean)
    s=np.unique(np.r_[s,contact])
    z=np.linspace(0,width,int(np.ceil(width/step))+1)
    b=z[1]
    sc=(s[1:]+s[:-1])/2
    zc=(z[1:]+z[:-1])/2
    mask=~contains_xy(union_all(holes),sc[:,None],zc)
    nd=len(s)*len(z)*5
    force=np.zeros(nd)
    rows=[];cols=[];vals=[];sections=[]
    # Normal reactions from a frictionless 240 x 30 mm book.
    for i,(p,q,t) in enumerate(zip(curve(s),curve(s[1:]),thickness(sc,graded))):
        j=np.where(mask[i])[0]
        ids=(i*len(z)+j[:,None]+[0,len(z),len(z)+1,1])
        dofs=(5*ids[:,:,None]+np.arange(5)).reshape(-1,20)
        a=length(q-p)
        x,y=(q-p)/a
        R=np.eye(5)
        R[:3,:3]=[[x,y,0],[0,0,1],[y,-x,0]]
        rot=np.kron(np.eye(4),R)
        K,P,M=element(a,b,t)
        K=rot.T@K@rot
        r,c=np.nonzero(K)
        rows.append(dofs[:,r].ravel());cols.append(dofs[:,c].ravel())
        vals.append(np.tile(K[r,c],len(j)))
        sections.append((dofs,P@rot,M@rot))
    K=coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(nd,nd)).tocsr()
    for lo,hi,direction in [(breaks[3]-20,breaks[3],-u*u[1]),
                            (breaks[4]+75,breaks[4]+155,n*np.sin(np.radians(lean)))]:
        valid=(sc[:,None]>=lo)&(sc[:,None]<=hi)&(abs(zc-width/2)<=65)&mask
        i,j=np.where(valid)
        for corner in [0,1,len(z),len(z)+1]:
            for k in range(2):
                force[(i*len(z)+j+corner)*5+k]+=9.81*direction[k]/(4*len(i))
    front=np.argmin(curve(s)[:np.searchsorted(s,breaks[4])+1,1])
    foot=front*len(z)*5+np.arange(len(z))*5
    rearfoot=nd-len(z)*5+np.arange(len(z))*5
    for slide in [False,True]:
        free=K.diagonal()>0
        free[np.r_[foot,foot+1,rearfoot+1,foot[len(z)//2]+2]]=False
        if not slide: free[rearfoot]=False
        d=np.zeros(nd)
        d[free]=spsolve(K[free][:,free],force[free])
        reaction=K@d-force
        assert abs(sum(reaction[foot+1])+sum(reaction[rearfoot+1])-9.81)<1e-5
        stress=np.full(mask.shape,np.nan)
        def vm(v):
            x,y,t=v.T
            return np.sqrt(x*x+y*y-x*y+3*t*t)
        for i,(ids,p,m) in enumerate(sections):
            stress[i,mask[i]]=np.maximum(vm(d[ids]@p.T),vm(d[ids]@m.T))
        peak=np.unravel_index(np.nanargmax(stress),stress.shape)
        name=('graded' if graded else 'uniform')+('_slide' if slide else '_grip')
        disp=np.linalg.norm(d.reshape(-1,5)[:,:3],axis=1).max()
        print(step,name,'max mm, p99, max MPa, s, z, rear N horizontal/vertical',
              np.round([disp,np.nanpercentile(stress,99),np.nanmax(stress),sc[peak[0]],zc[peak[1]],reaction[rearfoot].sum(),reaction[rearfoot+1].sum()],3),flush=True)
        print('region maxima',np.round([np.nanmax(stress[(sc>a)&(sc<b)]) for a,b in zip(breaks,breaks[1:])],2),flush=True)
        np.savez('results/'+name+'.npz',s=s,z=z,stress=stress)
if __name__=='__main__':
    Path('results').mkdir(exist_ok=True)
    for h in sys.argv[1:] or [3,2,1.5]:
        for mode in [False,True]: run(float(h),mode)

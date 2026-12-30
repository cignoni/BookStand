from smooth import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely import LineString
# Slice the exported triangles perpendicular to the selected edge.
tri=np.memmap('exports/rounded.stl',mode='r',offset=84,dtype=[('n','<3f4'),('p','<9f4'),('a','<u2')])['p'].reshape(-1,3,3)
fig,axes=plt.subplots(1,2,figsize=(10,4))
for ax,row in zip(axes,[11,12]):
    a,b=np.genfromtxt(source/'edges.csv',delimiter=',',skip_header=1)[row,3:7].reshape(2,2)
    mid=(a+b)/2
    unit=(b-a)/np.linalg.norm(b-a)
    def vector(v): return np.r_[model.u*v[0],v[1]]
    center=np.r_[model.curve(mid[:1])[0],mid[1]]
    along=vector(unit)
    across=vector(unit[::-1]*[-1,1])
    normal=np.r_[model.n,0]
    p=tri[np.all(abs(tri-center)<7,axis=(1,2))]-center
    def cut(p,q):
        x,y=p@along,q@along
        use=(x>0)!=(y>0)
        return p[use]+(q-p)[use]*(x[use]/(x-y)[use])[:,None]
    pts=cut(p.reshape(-1,3),np.roll(p,1,axis=1).reshape(-1,3))
    xy=pts@np.stack([across,normal]).T
    xy=xy[np.argsort(np.arctan2(xy[:,1],xy[:,0]))]
    w=np.genfromtxt(source/'edges.csv',delimiter=',',skip_header=1)[row,7]
    h=model.t(mid[:1])[0]
    z=np.linspace(-w/2,w/2,120)
    thick=model.t(mid[0]+z*unit[1])/2
    ax.fill(xy[:,0],xy[:,1],color='#4daf9c',edgecolor='#15544c',lw=1.5)
    ax.plot(np.r_[z,z[::-1],z[0]],np.r_[thick,-thick[::-1],thick[0]],'--',color='#833f23',lw=1.6)
    ax.set(aspect='equal',xlim=(-2.65,2.65),ylim=(-2.2,2.2),title=f'{w:.2f} mm wide   /   {h:.2f} mm thick at centre')
    ax.axis('off')
fig.suptitle('Cross-sections through two backrest ribs',fontsize=17,weight='bold')
fig.text(.5,.05,'Dashed outline   ·   original profile                 Green   ·   section of the rounded STL',ha='center',fontsize=12)
fig.savefig('exports/sections.png',dpi=125)

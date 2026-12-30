from sections import *
from matplotlib.collections import LineCollection
d=read('graded')
stats=sections('graded')
order=sorted(stats,key=lambda k:stats[k][0])
fig,axs=plt.subplots(1,3,figsize=(10,3.8))
for ax,q in zip(axs,[.25,.5,.9]):
    key=order[round(q*(len(order)-1))]
    circ,g=stats[key]
    x,y=np.array(g.exterior.coords).T
    x-=g.centroid.x
    y-=g.centroid.y
    ax.fill(x,y,color='#39877e',ec='#13504f')
    ax.add_patch(plt.Circle((0,0),np.sqrt(g.area/np.pi),fill=False,ls='--',ec='#ef993e',lw=1.8))
    ax.set(aspect='equal',xlim=(-3.5,3.5),ylim=(-2.8,2.8),title=f'{int(q*100)}th percentile    ·    {circ:.3f}')
    ax.axis('off')
fig.suptitle('Rib sections cut from the exported STL',weight='bold',fontsize=16)
fig.text(.5,.065,'Green   ·   STL section          Dashed   ·   circle of equal area          Circularity of a circle = 1',ha='center')
fig.tight_layout(rect=(0,.08,1,.97))
fig.savefig('exports/sections.png',dpi=140)
with open('edges.csv','w') as stream:
    writer=csv.writer(stream)
    writer.writerow(['panel-site-site','nominal_width_mm','driving_MPa','s1','z1','s2','z2','midpoint_circularity'])
    for k,e in d['edges'].items(): writer.writerow([k,*e,stats[k][0] if k in stats else ''])
print('width',np.percentile([e[0] for e in d['edges'].values()],[0,50,100]))
for i,p in enumerate(d['sites']):
    v=np.array(p)
    foot,top,sign,_=panels[i]
    r=((v[:,0]-foot)/(top-foot)-.5)**2+((v[:,1]-75)/150)**2
    print(i,len(v),sum(r<.25**2))
fig,axs=plt.subplots(2,2,figsize=(8,9))
fig.subplots_adjust(left=.075,right=.96,top=.89,bottom=.10,hspace=.08,wspace=.04)
for j,tag in enumerate(['baseline13','graded']):
    for i,case in enumerate(['grip','slide']):
        ax=axs[i,j]
        m=post.PlyData.read('meshes/'+tag+'_'+case+'.ply')
        pts=m['vertex']
        xyz=np.stack([pts[c] for c in 'xyz'],axis=1)
        uv=np.c_[(xyz[:,:2]-model.B)@model.u,xyz[:,2]]
        f=np.stack(m['face']['vertex_indices'])
        side=((xyz[:,:2]-model.B)@model.n<=-0.1)&(uv[:,0]>0)&(np.abs((xyz[:,:2]-model.B)@model.n)<2.5)
        f=f[side[f].all(1)]
        im=ax.tripcolor(uv[:,1],uv[:,0],f,pts['quality'],shading='gouraud',vmin=0,vmax=1.6,cmap='inferno')
        ax.set(aspect='equal',xlim=(0,150),ylim=(0,177),xticks=[],yticks=[])
        if i==0:ax.set_title(['13   ·   Original','14   ·   Graded density'][j],fontsize=14)
        if j==0:ax.set_ylabel(['Both feet grip','Rear foot slides'][i],fontsize=12)
        for sp in ax.spines.values():sp.set_visible(False)
fig.suptitle('Book-facing surface under a 1 kg book',fontsize=17,weight='bold')
fig.colorbar(im,cax=fig.add_axes([.21,.06,.65,.017]),orientation='horizontal',label='von Mises stress (MPa)')
fig.savefig('exports/stress.png',dpi=130)

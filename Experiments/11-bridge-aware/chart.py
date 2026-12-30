from dense import *
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
d,holes=selected()
fig,axes=plt.subplots(1,2,figsize=(11,5.8))
for i,(a,b,_,_) in enumerate(panels):
    ax=axes[i]
    ax.set(aspect='equal',facecolor='#245c61',xlim=(a,b),ylim=(0,150),xticks=[],yticks=[])
    ax.set_title(['Book support   ·   63 openings','Rear leg   ·   56 openings'][i])
    for p in holes:
        if not a<p.centroid.x<b:continue
        v=np.asarray(p.exterior.coords)
        if p.exterior.is_ccw:v=v[::-1]
        ax.fill(*v.T,color='white')
        x,z=np.diff(v,axis=0).T
        ax.add_collection(LineCollection(np.stack([v[:-1],v[1:]],axis=1)[x>abs(z)],colors='#ff9152',linewidths=2.2))
fig.suptitle('Sideways print   ·   Layers build upwards',fontsize=17,weight='bold')
fig.text(.5,.04,'Orange marks downward edges shallower than 45° on the developed profiles.',ha='center',fontsize=12)
fig.subplots_adjust(left=.025,right=.975,bottom=.102,top=.88,wspace=.04)
fig.savefig('exports/roofs.png',dpi=125)

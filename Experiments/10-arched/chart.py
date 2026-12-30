from arches import *
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
fig,axs=plt.subplots(2,2,figsize=(10,9))
for col,group in enumerate([original,design()]):
    for row,(lo,hi) in enumerate([(4,5),(6,7)]):
        ax=axs[row,col]
        a,b=model.breaks[[lo,hi]]
        ax.set(xlim=(a,b),ylim=(0,150),aspect='equal',facecolor='#245c61',xticks=[],yticks=[])
        if row==0: ax.set_title(['09   ·   Original','10   ·   Pointed arches'][col],fontsize=14)
        if not col: ax.set_ylabel(['Book support','Rear leg'][row],fontsize=13)
        for p in group:
            if not a<p.centroid.x<b:continue
            v=np.array(p.exterior.coords)
            if p.exterior.is_ccw:v=v[::-1]
            ax.fill(*v.T,color='white')
            x,z=np.diff(v,axis=0).T
            ax.add_collection(LineCollection(np.stack([v[:-1],v[1:]],axis=1)[x>abs(z)],colors='#ff9152',linewidths=2.8))
fig.suptitle('Sideways print   ·   Layers build upwards',fontsize=18,weight='bold')
fig.text(.5,.028,'Orange marks downward edges shallower than 45° on the developed profiles.',ha='center',fontsize=12)
fig.subplots_adjust(left=.06,right=.98,top=.89,bottom=.07,wspace=.02,hspace=.08)
fig.savefig('exports/roofs.png',dpi=115)

from lloyd import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
fine=Path('results/fine')
d=json.loads((fine/'design.json').read_text())
fig,axs=plt.subplots(2,3,figsize=(11,8.75))
fig.subplots_adjust(left=.057,right=.982,top=.886,bottom=.115,wspace=.065,hspace=.095)
for i,(a,b,count) in enumerate(panels):
    for j,directory in enumerate([prev/'meshes',fine/'meshes']):
        m,n=[np.load(directory/(case+'.npz')) for case in ('grip','slide')]
        uv=m['uv']
        im=axs[i,j].tripcolor(uv[:,1],uv[:,0]-a,m['faces'],np.maximum(m['stress'],n['stress']),
                  shading='gouraud',vmin=0,vmax=1.8,cmap='inferno')
    ax=axs[i,2]
    ax.set_facecolor('#e3ebe9')
    for cell in d['holes']:
        k=np.array(cell)
        if a<k[0,0]<b: ax.fill(k[:,1],k[:,0]-a,color='white')
    seg=[];w=[]
    for key,e in d['edges'].items():
        if key.startswith(str(i)+'-'):
            seg.append((np.array([e['p'],e['q']])-[a,0])[:,::-1])
            w.append(e['width'])
    col=LineCollection(seg,array=np.array(w),cmap='viridis',linewidths=np.array(w)*.60,capstyle='round',clim=(3.4,10))
    ax.add_collection(col)
    p=np.array(d['sites'][i])
    ax.scatter(p[:,1],p[:,0]-a,s=10,c='#253342')
    for j,axis in enumerate(axs[i]):
        axis.set(xlim=(0,width),ylim=(0,b-a),aspect='equal',xticks=[],yticks=[])
        if i==1: axis.invert_yaxis()
        for spine in axis.spines.values(): spine.set_visible(False)
    axs[i,0].set_ylabel(['Book support','Rear leg'][i],fontsize=13)
for ax,title in zip(axs[0],['07   ·   Original stress','08   ·   Adaptive stress','08   ·   Sites and rib widths']):
    ax.set_title(title,fontsize=13)
fig.suptitle('Stress across the two panels under a 1 kg book',fontsize=18,y=.974)
fig.colorbar(im,cax=fig.add_axes([.09,.064,.55,.014]),orientation='horizontal',label='Higher von Mises stress across both faces and support cases (MPa)')
fig.colorbar(col,cax=fig.add_axes([.715,.064,.23,.014]),orientation='horizontal',label='Assigned rib width (mm)')
fig.savefig('exports/comparison.png',dpi=125)

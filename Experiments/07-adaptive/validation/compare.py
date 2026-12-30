from model import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axs=plt.subplots(2,2,figsize=(8,8.9),sharex=True,sharey=True)
fig.subplots_adjust(left=.1,right=.98,bottom=.115,top=.893,hspace=.14,wspace=.02)
style=dict(cmap='inferno',vmin=0,vmax=1.8)
old=np.load(root/'checkFalse.npz')
for i,name in enumerate(['grip','slide']):
    d=np.load('meshes/'+name+'.npz')
    a,b=axs[i]
    a.pcolormesh(old['z'],old['s']-breaks[4],old[name],**style)
    im=b.tripcolor(d['uv'][:,1],d['uv'][:,0]-breaks[4],d['faces'],d['stress'],shading='gouraud',**style)
    for ax in (a,b):
        ax.set(xlim=(0,width),ylim=(0,back_length),aspect='equal')
        ax.tick_params(length=0,pad=4)
    a.set_ylabel(['Both feet grip','Rear foot slides'][i],weight='bold')
axs[0,0].set_title('07 shell  ·  1.25 mm')
axs[0,1].set_title('CalculiX solid  ·  1.65 mm')
fig.suptitle('Backrest stress under a 1 kg book',fontsize=17,weight='bold',y=.99)
fig.text(.53,.947,'Width and distance above the shelf bend in mm',ha='center')
fig.colorbar(im,cax=fig.add_axes([.21,.062,.65,.016]),orientation='horizontal',label='Higher face von Mises stress (MPa)')
fig.savefig('comparison.png',dpi=150)

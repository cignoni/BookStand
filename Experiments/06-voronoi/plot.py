from design import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axes=plt.subplots(2,2,figsize=(7.8,9.5),sharex=True,sharey=True)
fig.subplots_adjust(left=.11,right=.97,bottom=.15,top=.88,hspace=.22,wspace=.10)
for ax,key,caption in zip(axes.flat,['uniform_grip','graded_grip','uniform_slide','graded_slide'],
                        ['Uniform  /  grip','Variable  /  grip','Uniform  /  sliding rear','Variable  /  sliding rear']):
    data=np.load('results/'+key+'.npz')
    s=data['s']-breaks[4]
    z=data['z']
    stress=data['stress']
    im=ax.pcolormesh(z,s,stress,cmap='magma',vmin=0,vmax=3.2)
    ax.set(ylim=(0,breaks[5]-breaks[4]),xlim=(0,width),aspect='equal')
    ax.set_title(caption,loc='left',fontsize=12,fontweight='bold')
    ax.tick_params(length=0,pad=5,labelsize=9)
    for spine in ax.spines.values(): spine.set_visible(False)
    i,j=np.unravel_index(np.nanargmax(stress),stress.shape)
    ax.scatter(z[j]+.75,(s[i]+s[i+1])/2,s=190,facecolors='none',edgecolors='#00e6ff',linewidths=1.6)
fig.text(.1,.957,'Where the book loads the backrest',fontsize=19,weight='bold')
fig.text(.1,.924,'1 kg book   /   circles mark the highest computed stress   /   1.5 mm mesh',fontsize=10)
fig.text(.025,.52,'Distance up the back from the shelf bend (mm)',rotation=90,ha='center',va='center')
fig.text(.54,.107,'Across the stand (mm)',ha='center')
fig.colorbar(im,cax=fig.add_axes([.21,.06,.65,.015]),orientation='horizontal',label='Surface von Mises stress (MPa)')
fig.savefig('exports/stress.png',dpi=150)

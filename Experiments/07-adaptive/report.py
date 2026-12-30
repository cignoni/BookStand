from optimize import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

x=json.loads(Path('results/selected.json').read_text())['parameters']
holes,t=build(np.load('results/weights.npy'),x)
print('Minimum rib',min(a.distance(b) for i,a in enumerate(holes) for b in holes[:i]))
print('Opening area',sum(h.area for h in original),sum(h.area for h in holes))
fig=plt.figure(figsize=(10,6.6),layout='constrained')
gs=fig.add_gridspec(2,3,height_ratios=[2.6,1])
for i,key in enumerate(['baseline','selected']):
    d=np.load('results/'+key+'.npz')
    ax=fig.add_subplot(gs[0,i])
    im=ax.pcolormesh(d['z'],d['s']-breaks[4],np.maximum(d['grip'],d['slide']),cmap='inferno',vmin=0,vmax=1.8)
    ax.set(ylim=(0,back_length),aspect='equal',title=['06    Original','07    Adaptive'][i])
    ax.set_ylabel('Height along back (mm)' if not i else '')
    if i: fig.colorbar(im,ax=ax,shrink=.8,label='Stress (MPa)')
ax=fig.add_subplot(gs[0,2])
for h in holes:
    ax.fill(h.exterior.xy[1],h.exterior.xy[0]-breaks[4],color='#e29656')
for h in original:
    ax.fill(h.exterior.xy[1],h.exterior.xy[0]-breaks[4],color='white')
ax.set(facecolor='#194b50',ylim=(0,back_length),xlim=(0,width),aspect='equal',title='Orange shows extra cutout')
ax=fig.add_subplot(gs[1,:])
s=samples(.5)
ax.plot(s,baseline(s),color='#808080',ls='--',label='06')
ax.plot(s,t(s),color='#146964',lw=2.5,label='07')
ax.set(xlim=(0,s[-1]),ylim=(1.4,4.2),ylabel='Wall (mm)')
ax.set_xticks([0,40,150,249,351,434],['Lip','Shelf','Backrest','Crown','Rear leg','Foot'])
ax.legend(ncol=2,frameon=False)
fig.suptitle('Backrest stress under a 1 kg book   /   Higher of the two support cases',fontsize=15)
fig.savefig('exports/comparison.png',dpi=150)

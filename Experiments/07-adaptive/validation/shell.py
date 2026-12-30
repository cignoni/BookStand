"""Recheck the original solver and export its element-centre scalars."""
from post import *
from simulate import run
old=np.load(root/'checkFalse.npz')
y,data=run(1.25,holes,t)
print(y)
for name in ['grip','slide']:
    stress=data[name]
    assert np.allclose(stress,old[name],equal_nan=True)
    s,z=data['s'],data['z']
    xyz=np.c_[np.repeat(curve(s),len(z),axis=0),np.tile(z,len(s))]
    i,j=np.where(np.isfinite(stress))
    ids,inv=np.unique((i*len(z)+j)[:,None]+[0,len(z),len(z)+1,1],return_inverse=True)
    vs=np.array(list(map(tuple,xyz[ids])),dtype=[(k,'f4') for k in 'xyz'])
    fs=np.empty(len(i),dtype=[('vertex_indices','i4',(4,)),('quality','f4'),('von_mises_MPa','f4'),
                                ('red','u1'),('green','u1'),('blue','u1')])
    fs['vertex_indices']=inv.reshape(-1,4)
    fs['quality']=fs['von_mises_MPa']=stress[i,j]
    fs['red'],fs['green'],fs['blue'],_=colormaps['inferno'](np.clip(stress[i,j]/2,0,1),bytes=True).T
    path=Path('meshes')/('shell_'+name+'.ply')
    PlyData([PlyElement.describe(vs,'vertex'),PlyElement.describe(fs,'face')],byte_order='<',
            comments=['07 midsurface mm, face quality = larger face stress MPa']).write(path)
    check=PlyData.read(path)
    for k in fs.dtype.names: assert np.array_equal(np.stack(check['face'][k]),fs[k])

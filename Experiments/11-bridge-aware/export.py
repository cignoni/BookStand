from dense import *
from check import spans
import csv
def write(path,v,f):
    edges=f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    key=edges[:,0]*len(v)+edges[:,1]
    assert len(np.unique(key))==len(key)
    assert np.array_equal(np.sort(key),np.sort(edges[:,1]*len(v)+edges[:,0]))
    assert len(v)-len(edges)//2+len(f)==2-2*len(model.holes)
    assert len(np.unique(v,axis=0))==len(v)
    a,b,c=v[f].astype(float).transpose(1,0,2)
    n=np.cross(b-a,c-a)
    mass=np.sum(n*a)*.00124/6
    lengths=np.linalg.norm(n,axis=1)
    assert lengths.min()>1e-10 and mass>0
    print(path,len(f),mass,np.ptp(v,axis=0))
    if path:
        raw=np.zeros(len(f),dtype=[('normal','<3f4'),('tri','<9f4'),('attr','<u2')])
        raw['normal']=n/lengths[:,None]
        raw['tri']=v[f].reshape(-1,9)
        with open(path,'wb') as stream:
            stream.write(bytes(80)+len(f).to_bytes(4,'little'))
            raw.tofile(stream)

if __name__=='__main__':
    data,holes=selected()
    uv,faces=pm.skin()
    write('exports/dense.stl',*pm.surface(uv,faces,1))
    groups=spans('exports/dense.stl')
    print(len(groups),groups[:3])
    with open('roofs.csv','w') as stream:
        writer=csv.writer(stream)
        writer.writerow(['projected_mm','depth','height','print_z'])
        writer.writerows(groups)
    assert groups[0][0] <= LIMIT

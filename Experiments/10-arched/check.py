"""Measure the span of connected shallow downward facets, along each wall."""
from arches import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import csv

def spans(file):
    raw=np.memmap(file,mode='r',offset=84,dtype=[('n','<3f4'),('p','<9f4'),('a','<u2')])
    facets=raw['p'][raw['n'][:,2]<-np.sqrt(.5)].reshape(-1,3,3).astype(float)
    xyz,inv=np.unique(facets.reshape(-1,3),axis=0,return_inverse=True)
    links=inv.reshape(-1,3)[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    graph=coo_matrix((np.ones(len(links)),links.T),shape=(len(xyz),len(xyz)))
    count,labels=connected_components(graph,directed=False)
    groups=[]
    for i in range(count):
        q=xyz[labels==i]
        # Along-panel horizontal projection. Ignore build plate.
        if q[:,2].max()<.01:continue
        axis=model.u if (q[:,:2].mean(axis=0)-model.O)@model.n<0 else model.unit(model.rear-90)
        groups.append([np.ptp(q[:,:2]@axis),*q.mean(axis=0)])
    return sorted(groups,reverse=True)

if __name__=='__main__':
    for name,file in [('09','../09-rounded-ribs/exports/rounded.stl'),('10','exports/arched.stl')]:
        groups=spans(file)
        with open('roofs'+name+'.csv','w') as stream:
            out=csv.writer(stream)
            out.writerow(['projected_mm','depth','height','print_z'])
            out.writerows(groups)
        print(name,len(groups),np.round(groups[:6],2))

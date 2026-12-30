from export import *
import gmsh
def skin(p):
    gmsh.initialize([])
    gmsh.option.setNumber('General.Terminal',0)
    gmsh.model.add('skin')
    g=gmsh.model.geo
    def loop(points,size):
        ids=[g.addPoint(x,y,0,size) for x,y in points]
        return g.addCurveLoop([g.addLine(a,b) for a,b in zip(ids,ids[1:]+ids[:1])])
    end=model.breaks[-1]
    a,b,c,d=p.bounds
    outline=loop([(a-4,b-3),(c+4,b-3),(c+4,d+3),(a-4,d+3)],.55)
    cuts=[loop(p.simplify(.009).exterior.coords[:-1],.48) for p in model.holes]
    g.addPlaneSurface([outline]+cuts)
    g.synchronize()
    def size(dim,tag,s,z,y,lc):
        if any(a-1<s<b+1 for a,b in zip(model.breaks[[1,3,5]],model.breaks[[2,4,6]])):
            return min(.65,lc)
        return min(1.8,lc)
    gmsh.model.mesh.setSizeCallback(size)
    gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary',0)
    gmsh.model.mesh.generate(2)
    gmsh.model.mesh.setOrder(2)
    ids,xyz,_=gmsh.model.mesh.getNodes()
    tri=gmsh.model.mesh.getElementsByType(9)[1].reshape(-1,6)
    gmsh.finalize()
    lookup=np.zeros(int(ids.max())+1,int)
    lookup[ids]=np.arange(len(ids))
    tri=lookup[tri]
    return xyz.reshape(-1,3)[:,:2],tri[:,[[0,3,5],[1,4,3],[2,5,4],[3,4,5]]].reshape(-1,3)


_,holes=selected()
_,x,y,z=np.loadtxt('roofs.csv',delimiter=',',skiprows=1)[0]
center=model.breaks[4]+(np.array([x,y])-model.B)@model.u
p=min(holes,key=lambda p:p.exterior.distance(__import__('shapely').Point(center,z)))
print('opening',holes.index(p))
install([p])
uv,faces=skin(p)
v,f=pm.surface(uv,faces,1)
v-=v.min(axis=0)
write('exports/test-bridge.stl',v,f)
print(spans('exports/test-bridge.stl')[0])

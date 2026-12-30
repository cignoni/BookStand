import bpy
from mathutils import Vector
from pathlib import Path
out=Path(__file__).resolve().parent/'exports'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=6
sc.cycles.use_denoising=True
sc.render.resolution_x=1152
sc.render.resolution_y=820
sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.38,.42,.46)
bpy.ops.wm.stl_import(filepath=str(out/'silhouette.stl'))
o=bpy.context.object
def mat(o,color):
    m=bpy.data.materials.new('matte')
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(*color,1)
    o.data.materials.append(m)
mat(o,(.085,.29,.45))
bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,-.05,0),rotation=(-1.57079633,0,0))
mat(bpy.context.object,(.78,.76,.71))
def look(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
for pos,energy,size in [((-180,320,240),1600000,190),((210,180,60),750000,150)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    lamp=bpy.context.object
    lamp.data.energy=energy
    lamp.data.shape='DISK'
    lamp.data.size=size
    look(lamp,(60,80,75))
bpy.ops.object.camera_add(location=(-360,245,340))
sc.camera=bpy.context.object
sc.camera.data.type='ORTHO'
sc.camera.data.ortho_scale=324
look(sc.camera,(60,85,75))
from mathutils import Matrix
back=(sc.camera.location-Vector((60,85,75))).normalized()
right=Vector((0,1,0)).cross(back).normalized()
sc.camera.rotation_euler=Matrix((right,back.cross(right),back)).transposed().to_euler()
sc.render.filepath=str(out/'display.png')
bpy.ops.render.render(write_still=True)
# Matched front views so the rear panel stays behind the book support.
bpy.ops.wm.stl_import(filepath=str(out.parents[1]/'12-mirrored-arches/exports/mirrored.stl'))
old=bpy.context.object
mat(old,(.085,.29,.45))
old.location.z-=97
o.location.z+=97
sc.camera.location=(-480,140,75)
look(sc.camera,(60,86,75))
back=(sc.camera.location-Vector((60,86,75))).normalized()
right=Vector((0,1,0)).cross(back).normalized()
sc.camera.rotation_euler=Matrix((right,back.cross(right),back)).transposed().to_euler()
sc.camera.data.ortho_scale=396
sc.render.resolution_x=1500
sc.render.resolution_y=866
sc.render.filepath=str(out/'comparison.png')
bpy.ops.render.render(write_still=True)

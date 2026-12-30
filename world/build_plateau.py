import bpy, bmesh, math, random
from mathutils import Vector, noise

random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)

def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

clear()

# ---- Monolith: tapered obsidian slab with bevels, slight lean, cracks ----
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
mono = bpy.context.active_object
mono.name = "Monolith"
mono.scale = (0.55, 0.42, 2.0)
mono.location = (0, 0, 2.0)
bpy.ops.object.transform_apply(scale=True)
# taper top
bm = bmesh.new()
bm.from_mesh(mono.data)
for v in bm.verts:
    if v.co.z > 0:
        v.co.x *= 0.78
        v.co.y *= 0.8
    v.co.x += 0.03 * math.sin(v.co.z * 1.7)
    # shear a little toward the plateau edge
    v.co.y += 0.02 * v.co.z
bm.to_mesh(mono.data)
bm.free()
bpy.context.view_layer.objects.active = mono
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.bevel(offset=0.045, offset_pct=0, segments=4, affect='EDGES')
bpy.ops.object.mode_set(mode='OBJECT')
# cracks: displace along noise for a slightly fractured face
sub = mono.modifiers.new("Subsurf", 'SUBSURF')
sub.levels = 1
sub.render_levels = 2
disp_tex = bpy.data.textures.new("MonoNoise", type='CLOUDS')
disp_tex.noise_scale = 0.4
dm = mono.modifiers.new("Crack", 'DISPLACE')
dm.texture = disp_tex
dm.strength = 0.012
bpy.ops.object.modifier_apply(modifier=sub.name)
bpy.ops.object.modifier_apply(modifier=dm.name)
bpy.ops.object.shade_smooth()
mono.data.materials.append(bpy.data.materials.new("Obsidian"))

# ---- Plateau: rounded mesa rim with displaced basalt ----
bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=7.0, depth=2.2, location=(0, 0, -1.1))
plat = bpy.context.active_object
plat.name = "Plateau"
bpy.context.view_layer.objects.active = plat
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.subdivide(number_cuts=4)
bpy.ops.object.mode_set(mode='OBJECT')
bm = bmesh.new()
bm.from_mesh(plat.data)
for v in bm.verts:
    r = math.hypot(v.co.x, v.co.y)
    ang = math.atan2(v.co.y, v.co.x)
    n = noise.noise(Vector((v.co.x * 0.25, v.co.y * 0.25, v.co.z * 0.5)))
    # top flattens toward center, edge slumps down with a rough skirt
    if v.co.z > -0.2:
        v.co.z += 0.12 * n - 0.02 * max(0, r - 5)
        v.co.z += 0.05 * noise.noise(Vector((v.co.x * 0.9, v.co.y * 0.9, 3.0)))
    else:
        v.co.z += 0.25 * n
    # ragged skirt radius
    wobble = 1.0 + 0.06 * noise.noise(Vector((math.cos(ang) * 1.3, math.sin(ang) * 1.3, v.co.z * 0.3)))
    if v.co.z < 0.1:
        v.co.x *= wobble
        v.co.y *= wobble
bm.to_mesh(plat.data)
bm.free()
bpy.ops.object.shade_smooth()
plat.data.materials.append(bpy.data.materials.new("Basalt"))

# ---- Export ----
import os
out = os.path.join(os.getcwd(), "assets")
os.makedirs(out, exist_ok=True)
bpy.ops.object.select_all(action='DESELECT')
mono.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, "monolith.glb"), export_format='GLB', use_selection=True, export_apply=True)
bpy.ops.object.select_all(action='DESELECT')
plat.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, "plateau.glb"), export_format='GLB', use_selection=True, export_apply=True)
print("EXPORT OK", os.listdir(out))

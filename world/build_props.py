import bpy, bmesh, math, random, sys
from mathutils import Vector, noise

random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, col, rough=0.5, metal=0.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = es
    return m

M_GLASS = mat('obsidian', (0.02, 0.02, 0.03), 0.12, 0.2)
M_STONE = mat('basalt', (0.12, 0.11, 0.115), 0.85)
M_EMBER = mat('ember', (1.0, 0.35, 0.05), 0.4, 0, (1.0, 0.4, 0.08), 6.0)

def finish(obj, m, smooth=True):
    obj.data.materials.append(m)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if smooth:
        bpy.ops.object.shade_smooth()
    obj.select_set(False)

def displaced_from_bm(bm, name, strength, scale, seed=0, ridged=False):
    for v in bm.verts:
        p = v.co * scale + Vector((seed, seed * 1.3, seed * 0.7))
        n = noise.noise(p) * 0.6 + noise.noise(p * 2.3) * 0.28 + noise.noise(p * 5.1) * 0.12
        if ridged:
            n = 1 - abs(n) * 2
        v.co += v.normal * n * strength
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob

# ---- Monolith: tall faceted shard, faces planar-cut via beveled box + displacement
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
for v in bm.verts:
    v.co.x *= 2.2
    v.co.y *= 1.5
    v.co.z *= 9.0
    # taper top, skew
    t = (v.co.z + 4.5) / 9.0
    v.co.x *= (1.0 - 0.38 * t)
    v.co.y *= (1.0 - 0.3 * t)
    v.co.x += 0.5 * t * t
    if v.co.z > 4.0:
        v.co.z += v.co.x * 0.35  # slanted cut top
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=14, use_grid_fill=True)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
# strong facet noise
for v in bm.verts:
    p = v.co * 0.9
    n = noise.noise(p) * 0.55 + noise.noise(p * 2.4) * 0.3 + noise.noise(p * 6) * 0.08
    # quantize for fracture-plane look
    q = round(n * 5) / 5.0
    v.co += v.normal * (q * 0.32 + n * 0.05)
me = bpy.data.meshes.new('monolith')
bm.to_mesh(me); bm.free()
mono = bpy.data.objects.new('monolith', me)
bpy.context.collection.objects.link(mono)
mono.location = (0, 0, 4.4)
bpy.context.view_layer.objects.active = mono
bev = mono.modifiers.new('bev', 'BEVEL'); bev.width = 0.04; bev.segments = 2
finish(mono, M_GLASS)
# flat-ish facets: use auto smooth via edge split
es = mono.modifiers.new('es', 'EDGE_SPLIT'); es.split_angle = math.radians(35)

# ---- Ember fissure strips: thin displaced ribbons hugging the monolith base & faces
def fissure(name, pts, w):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = w
    cu.bevel_resolution = 2
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    return ob

fis = []
def wander(start, steps, step, seed):
    random.seed(seed)
    p = Vector(start); pts = [tuple(p)]
    ang = random.uniform(0, 6.28)
    for i in range(steps):
        ang += random.uniform(-0.8, 0.8)
        p += Vector((math.cos(ang) * step, math.sin(ang) * step, 0))
        pts.append(tuple(p))
    return pts
# ground fissures radiating from monolith base (ground at z=0)
for i in range(7):
    a = i / 7 * 6.28 + random.uniform(-0.3, 0.3)
    s = Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, 0.06))
    pts = []
    p = s.copy(); ang = a
    for k in range(10):
        ang += random.uniform(-0.55, 0.55)
        p += Vector((math.cos(ang) * 0.9, math.sin(ang) * 0.9, 0))
        pts.append((p.x, p.y, 0.05))
    f = fissure('fiss%d' % i, [tuple(s)] + pts, 0.045 + random.random() * 0.03)
    fis.append(f)
for f in fis:
    f.data.materials.append(M_EMBER)

# ---- Rocks: 5 variants
def rock(name, r, sx, sy, sz, seed):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    ob = displaced_from_bm(bm, name, r * 0.55, 1.2 / r, seed, ridged=False)
    # flatten bottom
    for v in ob.data.vertices:
        if v.co.z < -r * sz * 0.35:
            v.co.z = -r * sz * 0.35
    ob.modifiers.new('es', 'EDGE_SPLIT').split_angle = math.radians(30)
    finish(ob, M_STONE, smooth=True)
    return ob

for i in range(5):
    ro = rock('rock%d' % i, 0.6 + 0.15 * i, 1.0 + 0.3 * random.random(), 0.8 + 0.4 * random.random(), 0.7 + 0.3 * random.random(), 3 + i * 7)
    ro.location = (i * 3 - 100, 0, 0)  # parked far; placed in JS by name

# ---- Slab (flat plinth stone) variants
for i in range(3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 3.0 + i; v.co.y *= 2.4 + i * 0.4; v.co.z *= 0.45
        v.co.x += random.uniform(-0.25, 0.25); v.co.y += random.uniform(-0.25, 0.25)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    ob = displaced_from_bm(bm, 'slab%d' % i, 0.18, 1.1, 11 + i * 5)
    ob.modifiers.new('bev', 'BEVEL').width = 0.08
    ob.modifiers.new('es', 'EDGE_SPLIT').split_angle = math.radians(30)
    finish(ob, M_STONE)
    ob.location = (i * 5 - 100, 8, 0)

# ---- Spire cluster: small obsidian shards
for i in range(4):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=5, radius1=0.5 + 0.15 * i, radius2=0.05, depth=2.2 + i * 0.9)
    for v in bm.verts:
        v.co.x += random.uniform(-0.08, 0.08); v.co.y += random.uniform(-0.08, 0.08)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    ob = displaced_from_bm(bm, 'shard%d' % i, 0.12, 1.5, 21 + i * 3)
    ob.modifiers.new('bev', 'BEVEL').width = 0.02
    ob.modifiers.new('es', 'EDGE_SPLIT').split_angle = math.radians(30)
    finish(ob, M_GLASS)
    ob.location = (i * 3 - 100, 16, 0)

# ---- Ring: broken floating halo segments (ancient arc) around monolith
for i in range(6):
    a0 = i / 6 * 6.283 + 0.08
    a1 = (i + 1) / 6 * 6.283 - 0.08
    bm = bmesh.new()
    seg = 18
    R, W, H = 7.0, 0.42, 0.28
    rings = []
    for k in range(seg + 1):
        a = a0 + (a1 - a0) * k / seg
        c, s = math.cos(a), math.sin(a)
        ring = []
        for (dr, dz) in ((-W, -H), (W, -H), (W, H), (-W, H)):
            ring.append(bm.verts.new(((R + dr) * c, (R + dr) * s, dz)))
        rings.append(ring)
    for k in range(seg):
        for j in range(4):
            bm.faces.new((rings[k][j], rings[k][(j + 1) % 4], rings[k + 1][(j + 1) % 4], rings[k + 1][j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    ob = displaced_from_bm(bm, 'arc%d' % i, 0.07, 1.4, 40 + i * 4)
    ob.modifiers.new('bev', 'BEVEL').width = 0.03
    ob.modifiers.new('es', 'EDGE_SPLIT').split_angle = math.radians(35)
    finish(ob, M_STONE)

bpy.ops.export_scene.gltf(filepath='assets/props.glb', export_format='GLB', export_apply=True)
print('done', [o.name for o in bpy.data.objects])

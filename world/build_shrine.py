import bpy, bmesh, math, sys, random
sys.path.append('/app/world-kit')
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, color, rough=0.5, metal=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission'].default_value = emit
        b.inputs['Emission Strength'].default_value = estr
    return m

stone = mat('Stone', (0.16, 0.14, 0.13, 1), 0.85)
stone2 = mat('StoneLight', (0.33, 0.29, 0.25, 1), 0.7)
metal = mat('DarkMetal', (0.05, 0.045, 0.045, 1), 0.28, 0.9)
amber = mat('AmberGlow', (1.0, 0.45, 0.08, 1), 0.3, 0.0, (1.0, 0.4, 0.05, 1), 6.0)
core = mat('CoreGlow', (1.0, 0.7, 0.3, 1), 0.2, 0.0, (1.0, 0.6, 0.15, 1), 10.0)
moss = mat('Moss', (0.06, 0.09, 0.05, 1), 0.95)

def finish(obj, m, bevel=0.03, sub=0, smooth=True):
    obj.data.materials.clear()
    obj.data.materials.append(m)
    if bevel:
        md = obj.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 3; md.limit_method = 'ANGLE'
    if sub:
        md = obj.modifiers.new('sub', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    if smooth:
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth()
    return obj

def cyl(r, h, z, verts=48, m=stone, bevel=0.04, name='cyl'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(0, 0, z))
    o = bpy.context.active_object; o.name = name
    return finish(o, m, bevel)

def box(sx, sy, sz, loc, m=stone, bevel=0.05, rot=0, name='box'):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object; o.name = name
    o.scale = (sx / 2, sy / 2, sz / 2); o.rotation_euler[2] = rot
    bpy.ops.object.transform_apply(scale=True)
    return finish(o, m, bevel)

# terraced base
cyl(9.0, 0.6, 0.3, 64, stone, 0.08, 'base0')
cyl(7.6, 0.5, 0.85, 64, stone2, 0.07, 'base1')
cyl(6.2, 0.5, 1.35, 64, stone, 0.07, 'base2')
cyl(4.6, 0.4, 1.8, 64, stone2, 0.06, 'base3')

# glowing amber inlay rings
for i, (r, w, z) in enumerate([(8.2, 0.12, 0.62), (6.9, 0.1, 1.12), (5.4, 0.1, 1.62)]):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=w, major_segments=96, minor_segments=8, location=(0, 0, z))
    o = bpy.context.active_object; o.name = f'ring{i}'
    o.scale[2] = 0.35
    finish(o, amber, 0)

# stairs on +Y side
for i in range(5):
    box(2.2, 1.0, 0.25, (0, -(9.0 + 0.0) + 0.0 + i * 0 , 0), stone, 0.03, name='tmp')
    bpy.data.objects.remove(bpy.context.active_object, do_unlink=True)

# pillars ring with broken tops
n = 10
for i in range(n):
    a = i / n * math.tau
    r = 7.0
    x, y = math.cos(a) * r, math.sin(a) * r
    h = random.choice([4.2, 5.0, 3.2, 4.6, 5.4])
    box(0.9, 0.9, h, (x, y, 1.1 + h / 2), stone2, 0.07, a, f'pillar{i}')
    box(1.2, 1.2, 0.25, (x, y, 1.1 + 0.125), stone, 0.04, a, f'pbase{i}')
    box(1.15, 1.15, 0.22, (x, y, 1.1 + h + 0.1), stone, 0.04, a, f'pcap{i}')
    # amber slit
    box(0.12, 0.95, h * 0.6, (x - 0.0, y, 1.1 + h * 0.5), amber, 0.0, a + math.pi / 2, f'pslit{i}')
    # tall cut: rotate so slit faces center
    bpy.context.active_object.location = (x * 0.97, y * 0.97, 1.1 + h * 0.5)

# lintels connecting some pillars
for i in range(0, n, 2):
    a0 = i / n * math.tau; a1 = (i + 1) / n * math.tau
    r = 7.0
    p0 = (math.cos(a0) * r, math.sin(a0) * r); p1 = (math.cos(a1) * r, math.sin(a1) * r)
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    box(L + 0.6, 0.8, 0.5, (cx, cy, 1.1 + 3.0 + 0.2 + 2.0), stone, 0.06, ang, f'lintel{i}')

# central monolith: dark metal tapered slab with glowing seam
bpy.ops.mesh.primitive_cube_add(location=(0, 0, 4.9))
o = bpy.context.active_object; o.name = 'monolith'
o.scale = (0.9, 0.5, 2.8)
bpy.ops.object.transform_apply(scale=True)
bm = bmesh.new(); bm.from_mesh(o.data)
for v in bm.verts:
    if v.co.z > 0: v.co.x *= 0.6; v.co.y *= 0.7
bm.to_mesh(o.data); bm.free()
finish(o, metal, 0.05)
box(0.07, 0.56, 4.4, (0, 0, 4.8), core, 0.0, 0, 'seam')
bpy.context.active_object.scale = (1, 1, 1)

# floating orbit rings around monolith
for i, (r, tilt, z) in enumerate([(2.2, 0.5, 6.0), (2.9, -0.4, 5.6), (3.5, 0.9, 5.2)]):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.07, major_segments=96, minor_segments=10, location=(0, 0, z))
    o = bpy.context.active_object; o.name = f'orbit{i}'
    o.rotation_euler = (tilt, 0.3 * i, 0)
    finish(o, metal if i != 1 else amber, 0)

# core orb
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.5, location=(0, 0, 7.9))
o = bpy.context.active_object; o.name = 'orb'
finish(o, core, 0)

# rubble and moss scatter
for i in range(40):
    a = random.random() * math.tau; r = random.uniform(5.0, 8.5)
    s = random.uniform(0.15, 0.5)
    z = 1.8 if r < 4.8 else (1.4 if r < 6.4 else (0.95 if r < 7.8 else 0.6))
    box(s * random.uniform(1, 2), s * random.uniform(1, 2), s, (math.cos(a) * r, math.sin(a) * r, z + 0.2 + s / 2), random.choice([stone, stone2, moss]), 0.04, random.random() * 3, f'rub{i}')

# floating shards in the air
for i in range(14):
    a = random.random() * math.tau; r = random.uniform(10, 15)
    s = random.uniform(0.3, 0.9)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=s, location=(math.cos(a) * r, math.sin(a) * r, random.uniform(2, 9)))
    o = bpy.context.active_object; o.name = f'shard{i}'
    o.scale = (1, 0.8, 1.6)
    o.rotation_euler = (random.random(), random.random(), random.random())
    finish(o, random.choice([stone, metal, amber]), 0, smooth=False)

# low ground disc
cyl(30, 0.4, -0.2, 64, moss, 0.0, 'ground')

# Export: Blender Z-up to glTF Y-up
bpy.ops.export_scene.gltf(filepath='assets/shrine.glb', export_format='GLB', export_apply=True, export_yup=True)
print('EXPORTED')

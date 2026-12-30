import bpy, math, random, os
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)

def stone_mat(name, base, rough=0.8, scale=5.0, bump=0.35, dark=0.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes['Principled BSDF']
    tc = nodes.new('ShaderNodeTexCoord')
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 9.0
    noise.inputs['Roughness'].default_value = 0.62
    vor = nodes.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = scale * 1.7
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (base[0]*dark, base[1]*dark, base[2]*dark, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (base[0], base[1], base[2], 1)
    bmp = nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = bump
    links.new(tc.outputs['Object'], noise.inputs['Vector'])
    links.new(tc.outputs['Object'], vor.inputs['Vector'])
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    links.new(vor.outputs['Distance'], bmp.inputs['Height'])
    links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = rough
    return m

def glow_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color
    b.inputs['Emission'].default_value = color
    b.inputs['Emission Strength'].default_value = strength
    b.inputs['Roughness'].default_value = 0.25
    return m

def metal_mat(name, color, rough=0.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color
    b.inputs['Metallic'].default_value = 0.95
    b.inputs['Roughness'].default_value = rough
    return m

S1 = stone_mat('StoneDark', (0.20, 0.18, 0.16, 1), 0.82)
S2 = stone_mat('StoneWarm', (0.38, 0.32, 0.27, 1), 0.74, scale=7.0)
S3 = stone_mat('StoneCrack', (0.27, 0.24, 0.22, 1), 0.88, scale=3.5, bump=0.6)
MET = metal_mat('Iron', (0.06, 0.055, 0.05, 1), 0.34)
AMB = glow_mat('AmberRing', (1.0, 0.42, 0.08, 1), 7.0)
CORE = glow_mat('CoreOrb', (1.0, 0.72, 0.35, 1), 22.0)

def smooth(o, bevel=0.05, segs=3):
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    if bevel:
        bv = o.modifiers.new('bev', 'BEVEL')
        bv.width = bevel; bv.segments = segs; bv.limit_method = 'ANGLE'
    bpy.ops.object.shade_smooth()
    o.select_set(False)
    return o

def cyl(r, h, z, mat, verts=72, bevel=0.06, name='c'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(0, 0, z))
    o = bpy.context.active_object; o.name = name
    o.data.materials.append(mat)
    return smooth(o, bevel)

def box(sx, sy, sz, loc, mat, rot=0, bevel=0.06, name='b'):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object; o.name = name
    o.scale = (sx / 2, sy / 2, sz / 2)
    o.rotation_euler[2] = rot
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    o.data.materials.append(mat)
    return smooth(o, bevel)

# Terraced plinth, Blender Z up
cyl(9.0, 0.7, 0.35, S1, name='plinth0')
cyl(7.7, 0.6, 1.0, S2, name='plinth1')
cyl(6.3, 0.6, 1.65, S1, name='plinth2')
cyl(4.9, 0.5, 2.2, S2, name='plinth3')

# Amber inlay rings on the terraces
for i, (r, z) in enumerate([(8.35, 0.72), (7.0, 1.32), (5.55, 1.92)]):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.07, major_segments=128, minor_segments=12, location=(0, 0, z))
    o = bpy.context.active_object; o.name = f'inlay{i}'
    o.data.materials.append(AMB)
    smooth(o, 0)

# Ring of broken pillars
n = 10
for i in range(n):
    a = i / n * math.tau
    r = 6.2
    x, y = math.cos(a) * r, math.sin(a) * r
    h = random.choice([4.6, 5.6, 3.4, 5.0, 6.2])
    box(0.95, 0.95, h, (x, y, 2.45 + h / 2), S2, a, 0.06, f'pillar{i}')
    box(1.3, 1.3, 0.3, (x, y, 2.45 + 0.15), S1, a, 0.04, f'pbase{i}')
    if i % 3 != 2:
        box(1.25, 1.25, 0.3, (x, y, 2.45 + h + 0.15), S1, a, 0.05, f'pcap{i}')

# Central obelisk, tapered, with a cracked top
box(2.2, 2.2, 6.4, (0, 0, 2.45 + 3.2), S3, 0.0, 0.1, 'obelisk')
box(1.7, 1.7, 0.6, (0, 0, 2.45 + 6.7), S1, math.pi / 4, 0.08, 'obcap')

# Iron orbit rings around the core
for i, (r, z, tilt) in enumerate([(2.9, 9.0, 1.1), (3.5, 9.0, 0.35), (2.5, 9.0, 0.0)]):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.075, major_segments=128, minor_segments=12, location=(0, 0, z))
    o = bpy.context.active_object; o.name = f'orbit{i}'
    o.rotation_euler = (tilt, 0.4 * i, 0.6 * i)
    o.data.materials.append(AMB if i == 1 else MET)
    smooth(o, 0)

# Core orb
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=0.62, location=(0, 0, 9.0))
o = bpy.context.active_object; o.name = 'orb'
o.data.materials.append(CORE)
smooth(o, 0)

# Rubble scatter
for i in range(46):
    a = random.random() * math.tau
    r = random.uniform(5.4, 8.6)
    s = random.uniform(0.18, 0.55)
    z = 2.2 if r < 5.6 else (1.65 if r < 6.9 else (1.0 if r < 7.9 else 0.35))
    box(s * random.uniform(1, 2), s * random.uniform(1, 2), s * 0.8,
        (math.cos(a) * r, math.sin(a) * r, z + s * 0.4), random.choice([S1, S2, S3]),
        random.random() * 3, 0.05, f'rub{i}')

# Ground disk
cyl(40, 0.2, -0.25, S3, 96, 0.0, 'ground')

# Lighting: warm low sun from one side, cool rim from behind
bpy.ops.object.light_add(type='SUN', location=(0, 0, 20))
sun = bpy.context.active_object
sun.data.energy = 3.2
sun.data.color = (1.0, 0.72, 0.45)
sun.rotation_euler = (math.radians(58), 0, math.radians(-38))

bpy.ops.object.light_add(type='AREA', location=(-14, 16, 10))
rim = bpy.context.active_object
rim.data.energy = 900
rim.data.size = 6
rim.data.color = (0.55, 0.7, 1.0)
rim.rotation_euler = (math.radians(60), 0, math.radians(-135))

bpy.ops.object.light_add(type='POINT', location=(0, 0, 9.0))
core_l = bpy.context.active_object
core_l.data.energy = 420
core_l.data.color = (1.0, 0.6, 0.25)
core_l.data.shadow_soft_size = 0.6

# Dark dusk world
w = bpy.data.worlds.new('Dusk')
bpy.context.scene.world = w
w.use_nodes = True
bg = w.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.03, 0.025, 0.04, 1)
bg.inputs['Strength'].default_value = 0.6

# Camera
bpy.ops.object.camera_add(location=(19.0, -23.0, 8.5))
cam = bpy.context.active_object
cam.data.lens = 38
target = (0, 0, 4.2)
d = (target[0] - cam.location.x, target[1] - cam.location.y, target[2] - cam.location.z)
yaw = math.atan2(-d[0], d[1])
pitch = math.atan2(d[2], math.hypot(d[0], d[1]))
cam.rotation_euler = (math.pi / 2 + pitch, 0, yaw)
bpy.context.scene.camera = cam

# Cycles render
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 24
sc.cycles.use_denoising = False
sc.render.resolution_x = 960
sc.render.resolution_y = 540
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
sc.view_settings.exposure = 0.2
os.makedirs('assets', exist_ok=True)
sc.render.filepath = os.path.abspath('assets/shrine-v2.png')
bpy.ops.render.render(write_still=True)

bpy.ops.export_scene.gltf(filepath='assets/shrine-v2.glb', export_format='GLB', export_apply=True, export_yup=True)
print('DONE')

"""Build the SH030 look-development still, not a replacement for the animatic.

Run with Blender 5.3 --factory-startup --python-exit-code 1 -P scripts/build_styleframe.py.
The two painted cards are packed in the file. The receiver, mount, gantry,
handrails, conduits, cable runs, lights, airborne motes and cameras are 3D.
"""

import json
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'config/project.json').read_text(encoding='utf-8'))
FORMAT = CFG['format']
OUT = ROOT / CFG['paths']['shots'] / 'sh030_signal_v2.blend'
RNG = random.Random(7053)
PI = math.pi
rad = math.radians

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'SH030 | SIGNAL 07 | style study'
scene.render.resolution_x = FORMAT['width']
scene.render.resolution_y = FORMAT['height']
scene.render.resolution_percentage = 100
scene.render.fps = FORMAT['fps']
scene.frame_start = scene.frame_end = 420
scene.frame_set(420)
scene.render.engine = 'CYCLES'
scene.cycles.samples = CFG['render']['samples_test']
scene.cycles.use_denoising = True
scene.cycles.adaptive_threshold = .012
scene.cycles.max_bounces = 5
scene.cycles.transparent_max_bounces = 6
scene.cycles.sample_clamp_indirect = 4
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.color_depth = '8'
scene.render.filepath = '//../../renders/raw/sh030_v2/signal_'
# Both illustrations are display-referred sRGB. Avoid a second filmic rolloff.
scene.view_settings.view_transform = 'Standard'
scene['kiva_status'] = '2.5D look development ONLY | static pose, no rig'
scene['kiva_character'] = 'Kestrel 07 / survey team / receiving the return pulse'
scene['kiva_frame'] = 'SH030 f420: alternate framing. Previz v1 remains untouched.'


def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


plates = collection('01 | MATTE & PORTRAIT | 2D cards')
device = collection('02 | S07 | receiver · detachable 3D prop')
deck = collection('03 | dock · pipes · handrail')
towers = collection('04 | truss · overhead cables')
atmos = collection('05 | drift · signals')
lights = collection('06 | practical & studio lights')
cameras = collection('07 | lenses')


def obj(name, data, loc, col, parent=None, angles=None):
    ob = bpy.data.objects.new(name, data)
    col.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    if angles is not None:
        ob.rotation_euler = tuple(map(rad, angles))
    return ob


def geo(name, verts, faces, mat, loc, col, parent=None, angles=None, bevel=0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    ob = obj(name, mesh, loc, col, parent, angles)
    if bevel:
        mod = ob.modifiers.new('Machined edges', 'BEVEL')
        mod.width, mod.segments = bevel, 3
        mod.harden_normals = True
        ob.modifiers.new('Hard surface normals', 'WEIGHTED_NORMAL')
    return ob


def box(name, loc, size, mat, col, parent=None, bevel=0, angles=None):
    x, y, z = [v / 2 for v in size]
    verts = [(a, b, c) for c in (-z, z) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + [
        (i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    return geo(name, verts, faces, mat, loc, col, parent, angles, bevel)


def tube(name, start, end, r, mat, col, parent=None, bevel=0, n=24):
    a, b = Vector(start), Vector(end)
    h = (b - a).length / 2
    pts = [(r * math.cos(i * 2 * PI / n), r * math.sin(i * 2 * PI / n), z)
           for z in (-h, h) for i in range(n)]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    ob = geo(name, pts, faces, mat, (a + b) / 2, col, parent, bevel=bevel)
    ob.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler()
    for face in ob.data.polygons[2:]:
        face.use_smooth = True
    return ob


def cable(name, points, r, mat, col, parent=None):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.materials.append(mat)
    data.bevel_depth = r
    data.bevel_resolution = 3
    data.resolution_u = 16
    curve = data.splines.new('BEZIER')
    curve.bezier_points.add(len(points)-1)
    for knot, pos in zip(curve.bezier_points, points):
        knot.co = pos
        knot.handle_left_type = knot.handle_right_type = 'AUTO'
    return obj(name, data, (0, 0, 0), col, parent)


def color(value):
    return tuple(((int(value[i:i+2], 16) / 255 + .055) / 1.055) ** 2.4
                 for i in (0, 2, 4)) + (1,)


def finish(name, hex_color, metal=0, rough=.42, glow=0, grain=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = color(hex_color)
    nt = mat.node_tree
    p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = mat.diffuse_color
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rough
    if glow:
        p.inputs['Emission Color'].default_value = mat.diffuse_color
        p.inputs['Emission Strength'].default_value = glow
    if grain:
        coord = nt.nodes.new('ShaderNodeTexCoord')
        coord.location = (-900, 0)
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.location = (-690, 0)
        noise.inputs['Scale'].default_value = grain
        noise.inputs['Detail'].default_value = 5
        nt.links.new(coord.outputs['Object'], noise.inputs['Vector'])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.location = (-370, -300)
        bump.inputs['Strength'].default_value = .35
        bump.inputs['Distance'].default_value = .06 / grain
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs[0], p.inputs['Normal'])
        wear = nt.nodes.new('ShaderNodeValToRGB')
        wear.location = (-400, 60)
        for el, stop, factor in zip(wear.color_ramp.elements, (.35, .63), (.42, 1.5)):
            el.position = stop
            el.color = tuple(min(v*factor, 1) for v in mat.diffuse_color[:3]) + (1,)
        nt.links.new(noise.outputs['Fac'], wear.inputs[0])
        nt.links.new(wear.outputs[0], p.inputs['Base Color'])
    return mat


metal = finish('Gunmetal | storm blue', '475364', .82, .26, grain=45)
steel = finish('Titanium | brushed', '9da8ae', .88, .29, grain=380)
shell = finish('Cast basalt | powder coat', '343d47', .35, .36, grain=180)
rubber = finish('Cable sheathing', '151c26', .06, .48)
black = finish('Black chrome', '191e29', .84, .19)
orange = finish('Signal orange | chipped enamel', 'f37521', .18, .38, grain=72)
screen_print = finish('Ivory | silkscreen', 'e1dfce', .1, .34)
amber = finish('Amber | standby', 'ff821a', .25, .26, 3.8)
signal = finish('Signal peak', 'ffb95a', .15, .2, 10)
blue = finish('Cyan | return', '7bdbff', .15, .24, 2.8)
smoke = finish('Far steel | atmospheric lift', '343f50', .3, .52, .28)

scene.world = bpy.data.worlds.new('Overcast | open shade')
sky = scene.world.node_tree.nodes['Background']
sky.inputs['Color'].default_value = (.31, .45, .68, 1)
sky.inputs['Strength'].default_value = .47


def aim(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()


def lens(name, loc, target, mm, focus, stop):
    cam = bpy.data.cameras.new(name)
    cam.sensor_fit = 'HORIZONTAL'
    cam.sensor_width, cam.lens = 36, mm
    cam.clip_start, cam.clip_end = .01, 400
    cam.dof.use_dof = True
    cam.dof.focus_distance = focus
    cam.dof.aperture_fstop = stop
    cam.dof.aperture_blades = 8
    ob = obj(name, cam, loc, cameras)
    aim(ob, target)
    return ob


Z = 1.37
HERO = 2.45
FOCAL = 48
aspect = FORMAT['width'] / FORMAT['height']
scene.camera = lens('SH030_listen', (0, 0, Z), (0, 1, Z), FOCAL, HERO, 6.3)


def frame(u, v, depth):
    """Place at screen coordinates u,v (left/top origin) at a fixed camera depth."""
    width = depth * 36 / FOCAL
    return Vector(((u-.5)*width, depth, Z + (.5-v)*width/aspect))


def card(name, relative_path, left, top, width, depth, gain, cutout=False):
    image = bpy.data.images.load(str(ROOT / relative_path))
    image.alpha_mode = 'STRAIGHT'
    image.pack()
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    output = nt.nodes.new('ShaderNodeOutputMaterial')
    output.location = (520, 200)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.location = (-700, 150)
    tex.image = image
    tex.extension = 'CLIP'
    multiply = nt.nodes.new('ShaderNodeVectorMath')
    multiply.operation = 'MULTIPLY'
    multiply.inputs[1].default_value = gain
    multiply.location = (-350, 260)
    multiply.label = 'Plate match • scene linear'
    nt.links.new(tex.outputs['Color'], multiply.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission')
    em.location = (-80, 260)
    nt.links.new(multiply.outputs[0], em.inputs[0])
    surface = em.outputs[0]
    if cutout:
        clear = nt.nodes.new('ShaderNodeBsdfTransparent')
        clear.location = (-80, 70)
        alpha = nt.nodes.new('ShaderNodeMixShader')
        alpha.location = (220, 200)
        nt.links.new(tex.outputs['Alpha'], alpha.inputs[0])
        nt.links.new(clear.outputs[0], alpha.inputs[1])
        nt.links.new(surface, alpha.inputs[2])
        surface = alpha.outputs[0]
    nt.links.new(surface, output.inputs[0])
    mat.cycles.emission_sampling = 'NONE'
    size = width * depth * 36 / FOCAL
    height = size * image.size[1] / image.size[0]
    ob = geo(name, [(0, 0, -height), (size, 0, -height), (size, 0, 0), (0, 0, 0)],
             [(0, 1, 2, 3)], mat, frame(left, top, depth), plates)
    uv = ob.data.uv_layers.new()
    for i, coords in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = coords
    ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    ob['source'] = relative_path
    return ob


card('DMP • crescent array', 'assets/environments/relay_valley.png',
     -.005, -.005, 1.01, 105, (.93, .97, 1.02))
card('KESTREL 07 • contact | static RGBA', 'assets/characters/kestrel_07_signal.png',
     .379, .083, .599, HERO, (.97, 1.01, 1.09), True)


def area(name, pos, target, tint, watts, size, height=None):
    light = bpy.data.lights.new(name, 'AREA')
    light.energy, light.color = watts, color(tint)[:3]
    light.shape = 'RECTANGLE' if height else 'DISK'
    light.size = size
    if height:
        light.size_y = height
    ob = obj(name, light, pos, lights)
    aim(ob, target)
    return ob


area('Break in clouds | rim', (-3.9, 4.5, 2.3), (0, 2.6, 1), 'ffaf62', 810, 2.4, .45)
area('Cold skylight', (1, 1.2, 4.5), (-.55, 2.6, 1.1), 'a9d8ff', 140, 3.7)
area('Bounce off deck', (-2.4, 1.2, .75), (0, 2.8, .96), 'ffb06d', 43, 1.3, .24)


def receiver():
    """Optical field scanner. Local -Y is the lens axis; metres throughout."""
    root = obj('S07 | grab here', None, frame(.218, .828, 2.63), device, angles=(-10, -9, 29))
    root.empty_display_size = .08

    def part(name, loc, dims, mat, edge=.001, rot=None):
        return box(name, loc, dims, mat, device, root, edge, rot)

    def disc(name, x, z, y, r, thick, mat, edge=.0003, sides=48):
        return tube(name, (x, y, z), (x, y-thick, z), r, mat, device, root, edge, sides)

    part('S07 | rubber overmould', (0, 0, 0), (.115, .072, .219), rubber, .014)
    part('S07 | pressure shell', (0, -.007, 0), (.108, .073, .208), shell, .011)
    part('S07 | perimeter gasket', (0, -.043, 0), (.097, .006, .19), black, .003)
    part('S07 | service hatch', (0, -.046, 0), (.092, .005, .186), metal, .002)
    for s in (-1, 1):
        part('S07 | shock rail', (s*.054, -.005, 0), (.012, .064, .165), black, .005)
        for j in range(10):
            part('S07 | heat sink', (s*.06, -.004, .034-j*.007), (.004, .042, .004), shell)
        part('S07 | slide lock', (s*.058, -.015, .062), (.009, .027, .015), orange, .002)
        part('S07 | eyelet', (s*.034, 0, .114), (.014, .022, .032), metal, .003)
        for z in (-.082, .082, -.036, .038):
            disc('S07 | fastener', s*.037, z, -.048, .0035, .0016, steel, .0003, 16)
            disc('S07 | socket', s*.037, z, -.0495, .0018, .0002, black, 0, 6)
    tube('S07 | sling bar', (-.04, 0, .126), (.04, 0, .126), .005, black, device, root)
    part('S07 | braided loop', (0, 0, .122), (.043, .016, .02), rubber, .004)
    part('S07 | LCD', (0, -.049, .064), (.056, .003, .021), black)
    for j in range(6):
        part('S07 | readout', (-.019 + j*.0077, -.051, .064), (.0045, .001, .009),
             amber if j < 4 else shell, .0003)
    part('S07 | orange witness mark', (-.028, -.049, -.062), (.008, .002, .025), orange)
    for j in range(7):
        part('S07 | grille', (-.01+j*.006, -.049, -.071), (.003, .002, .01), rubber)
    font = bpy.data.curves.new('Scanner stencil', 'FONT')
    font.body = 'S / 07'
    font.size = .012
    font.materials.append(screen_print)
    obj('S07 | stencil', font, (-.014, -.049, -.059), device, root, (90, 0, 0))
    # Stepped barrel, milled focus ring and concentric coated lens.
    disc('S07 | bezel', 0, 0, -.047, .046, .01, black, .002, 80)
    disc('S07 | rim', 0, 0, -.057, .044, .007, steel, .001, 80)
    disc('S07 | grip', 0, 0, -.064, .043, .009, shell, .001, 80)
    for i in range(48):
        a = i * 2*PI / 48
        part('S07 | knurl', (.043*math.sin(a), -.068, .043*math.cos(a)),
             (.003, .009, .003), black, .0004, (0, math.degrees(a), 0))
    disc('S07 | thread', 0, 0, -.073, .038, .002, black, .0005, 80)
    disc('S07 | status ring', 0, 0, -.075, .035, .001, amber, 0, 96)
    disc('S07 | inner rim', 0, 0, -.076, .0339, .002, black, .0005, 96)
    optic = finish('S07 • dichroic glass', '472c1a', .63, .1)
    nt = optic.node_tree
    p = nt.nodes['Principled BSDF']
    coords = nt.nodes.new('ShaderNodeTexCoord')
    coords.location = (-1170, 300)
    xy = nt.nodes.new('ShaderNodeVectorMath')
    xy.operation = 'MULTIPLY'
    xy.inputs[1].default_value = (1/.031, 0, 1/.031)
    xy.location = (-950, 300)
    nt.links.new(coords.outputs['Object'], xy.inputs[0])
    radius = nt.nodes.new('ShaderNodeVectorMath')
    radius.operation = 'LENGTH'
    radius.location = (-730, 300)
    nt.links.new(xy.outputs[0], radius.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.location = (-495, 300)
    ramp.color_ramp.elements[0].color = color('0b141e')
    ramp.color_ramp.elements[1].color = color('191111')
    for r, hex_value in [(.24, '1f1211'), (.26, '834115'), (.32, '411b03'), (.50, '995114'),
                         (.63, '421601'), (.69, 'd36b04'), (.82, '381606'), (.93, 'b14906')]:
        ramp.color_ramp.elements.new(r).color = color(hex_value)
    nt.links.new(radius.outputs['Value'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value = .75
    p.inputs['Coat Weight'].default_value = .62
    p.inputs['Coat Roughness'].default_value = .045
    # Convex surface: radius and sag are separate so the rim is flush.
    verts = [(0, -.088, 0)]
    faces = []
    for k in range(1, 17):
        t = k / 16
        for i in range(64):
            a = i * 2*PI / 64
            verts.append((.031*t*math.cos(a), -.088+.01*t*t, .031*t*math.sin(a)))
            b = 1+(k-1)*64
            j = (i+1) % 64
            faces.append((0, b+i, b+j) if k == 1 else (b+i-64, b+i, b+j, b+j-64))
    glass = geo('S07 | asphere', verts, faces, optic, (0, 0, 0), device, root)
    for poly in glass.data.polygons:
        poly.use_smooth = True
    # Fine reticle follows the convex lens rather than floating in front of it.
    def etched(r, a):
        return (.031*r*math.cos(a), -.08806+.01*r*r, .031*r*math.sin(a))

    ink = finish('S07 | reticle', 'ffa43d', .32, .21, 1.2)
    for i in range(32):
        a = i * 2*PI/32
        tube('S07 | ticks', etched(.85 if i % 4 == 0 else .92, a), etched(.967, a),
             .00016, ink, device, root, n=8)
        if i % 8 == 0:
            cable('S07 | etched axis', [etched(r, a) for r in (.11, .26, .4, .55, .7, .85)],
                  .0001, ink, device, root)
            cable('S07 | graticule', [etched(.424, a+.1+j*(PI/2-.2)/12) for j in range(13)],
                  .000105, ink, device, root)
    disc('S07 | zero', 0, 0, -.0881, .00055, .00015, signal, 0, 16)
    return root


prop = receiver()


def gantry():
    # The rail recedes to the right. Dark edge below the valley, warm glints on top.
    def rail(x, dz=0, back=0):
        return Vector((x, 3.38 + x*.53 + back, 1.012+dz))

    for z, r, mat in [(0, .031, metal), (-.086, .011, steel), (-.24, .025, metal)]:
        tube('Handrail | long', rail(-2, z), rail(3, z), r, mat, deck)
    for x in (-.865, -.26, .45, 1.18):
        box('Post', rail(x, -.36), (.061, .07, .72), shell, deck, bevel=.006, angles=(0, 0, 28))
        for i, offset in enumerate((-.06, -.035, .035, .06)):
            tube('Clamp | collar', rail(x+offset-.01), rail(x+offset+.01), .036,
                 orange if i == 1 else black, deck, bevel=.001)
        box('Marker housing', rail(x, -.055, -.038), (.051, .028, .09), metal, deck,
            bevel=.005, angles=(0, 0, 28))
        for j in range(3):
            box('Marker | light', rail(x+.01, -.033-.012*j, -.055), (.032, .005, .004),
                amber if x < 0 else blue, deck, bevel=.001, angles=(0, 0, 28))
    # Desk charger clamped over the rail, coiled lead falling away below.
    base = prop.location
    tube('Dock | cantilever', base + Vector((0, .036, -.045)), rail(base.x, -.04),
         .031, black, deck, bevel=.002)
    box('Dock | foot', base+Vector((0, 0, -.113)), (.146, .105, .042),
        metal, deck, bevel=.008, angles=(0, -9, 29))
    cable('Dock | shielded lead', [base+Vector((-.058, 0, -.04)), (-.69, 2.64, .96),
                                   (-.72, 2.68, .69), (-.55, 2.81, .55)], .01, rubber, deck)
    for i in range(3):
        cable('Service loop', [rail(-.86, -.05, .06+i*.03), rail(-.63, -.14-i*.06, .1),
                               rail(-.35, -.14-i*.04, .1), rail(-.26, -.04, .07)],
              .008 if i else .013, rubber, deck)
    # Out-of-focus nearest plumbing, far right industrial framing and wire silhouettes.
    for i in range(3):
        tube('Intake pipe', frame(-.15, .89+.085*i, 1.15), frame(.39, 1.14+.065*i, 1.45),
             .022, metal if i else black, deck)
    for u in (.954, 1.016):
        for du in (-.018, .018):
            tube('Mast | conduit', frame(u+du, 1.12, 8), frame(u+du+.052, -.13, 8),
                 .037 if du < 0 else .024, smoke, towers)
        for i in range(6):
            box('Mast | brace', frame(u+.039-.01*i, .05+.198*i, 8),
                (.32, .2, .082), metal, towers, bevel=.008)
    for i in range(3):
        cable('Hanging feeder', [frame(.54+.07*i, -.24, 8), frame(.79+.022*i, .003+.022*i, 8),
                                 frame(1.02, .108+.034*i, 8)], .007+.003*i, smoke, towers)


gantry()

# Sparse points of backlit dust in the air; avoid eyes and jawline.
for i in range(78):
    u, v = RNG.random(), RNG.random()
    if .43 < u < .97 and v > .07:
        continue
    depth = RNG.choice([RNG.uniform(.65, 1.68), RNG.uniform(3.5, 9.5)])
    p = frame(u, v, depth)
    radius = depth * RNG.uniform(.00009, .00051)
    tube('Wind | backscatter', p, p+Vector((radius*2.7, 0, radius)), radius,
         RNG.choice([amber, screen_print, screen_print, signal]), atmos, n=6)

# Optional close lens for inspecting the receiver in the same scene.
detail = prop.location + Vector((-.003, -.835, .014))
lens('INSERT_S07', detail, prop.location+Vector((-.056, 0, .011)), 59,
     (detail-prop.location).length-.065, 16)

# Blender 5.3 compositor stack: only bloom on HDR highlights, no baked-in titles.
tree = bpy.data.node_groups.new('Optics • local halation', 'CompositorNodeTree')
tree.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
src = tree.nodes.new('CompositorNodeRLayers')
src.location = (-360, 0)
glare = tree.nodes.new('CompositorNodeGlare')
glare.inputs['Type'].default_value = 'Fog Glow'
glare.inputs['Quality'].default_value = 'High'
glare.inputs['Threshold'].default_value = .83
glare.inputs['Size'].default_value = .37
glare.inputs['Strength'].default_value = .19
out = tree.nodes.new('NodeGroupOutput')
out.location = (320, 0)
tree.links.new(src.outputs['Image'], glare.inputs['Image'])
tree.links.new(glare.outputs['Image'], out.inputs['Image'])
scene.compositor_effects.new('SH030 | optics').node_group = tree

for area_ui in bpy.context.screen.areas:
    if area_ui.type == 'VIEW_3D':
        space = area_ui.spaces.active
        space.region_3d.view_perspective = 'CAMERA'
        space.overlay.show_overlays = False
        space.shading.type = 'MATERIAL'
        space.shading.use_scene_world = True
        space.shading.use_scene_lights = True

OUT.parent.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
print(f'[kiva] SH030 saved {OUT} | {len(scene.objects)} objects | {len(device.objects)} scanner parts')

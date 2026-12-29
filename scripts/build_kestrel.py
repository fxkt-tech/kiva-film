"""KESTREL 07 • dimensional bust study. Run inside Blender 5.3 with -P.

All modelling coordinates are in centimetres relative to the chin. The root
converts them to metres. No portrait cards or third-party assets are loaded.
"""

import json
import math
import random
import sys
from bisect import bisect_right
from functools import lru_cache
from math import sin, cos, pi, exp, sqrt, radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
CFG = json.loads((ROOT / 'config/project.json').read_text(encoding='utf8'))
OUT = ROOT / 'assets/characters/kestrel_07_bust.blend'
RNG = random.Random(705)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'KESTREL 07 | Portrait lab'
scene.render.resolution_x = CFG['format']['width']
scene.render.resolution_y = CFG['format']['height']
scene.render.resolution_percentage = 100
scene.render.fps = CFG['format']['fps']
scene.frame_start = 1
scene.render.engine = 'CYCLES'
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.cycles.sample_clamp_indirect = 4
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.filepath = '//../../renders/raw/kestrel_orbit/kestrel_'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = -.28


def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


CTRL = collection('00 • Placement')
FACE = collection('01 • Face sculpt and neck')
EYES = collection('02 • Eyes and details')
HAIR = collection('03 • Silver | layered locks')
KIT = collection('04 • Pins and radio')
SUIT = collection('05 • Field jacket and harness')
STAGE = collection('06 • Turntable studio')


def obj(name, data, col, parent=None, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, data)
    col.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob


ROOT_CTRL = obj('K07 | centimetres to metres', None, CTRL)
ROOT_CTRL.scale = (.01,)*3
HEAD = obj('K07 | head', None, CTRL, ROOT_CTRL)
BODY = obj('K07 | chest', None, CTRL, ROOT_CTRL)


@lru_cache(None)
def rgb(s):
    return tuple(((int(s[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(x+(y-x)*t for x, y in zip(a, b))


def material(name, base, rough=.5, metal=0, painted=False, fill=0, spec=.32):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb(base), 1.)
    nt = m.node_tree
    bs = nt.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = m.diffuse_color
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Specular IOR Level'].default_value = spec
    if painted:
        paint = nt.nodes.new('ShaderNodeVertexColor')
        paint.layer_name = 'Tint'
        paint.location = (-490, 260)
        nt.links.new(paint.outputs['Color'], bs.inputs['Base Color'])
        nt.links.new(paint.outputs['Color'], bs.inputs['Emission Color'])
    else:
        bs.inputs['Emission Color'].default_value = m.diffuse_color
    bs.inputs['Emission Strength'].default_value = fill
    return m


skin = material('Porcelain | hand tinted', 'f2b69a', .57, painted=True, fill=.085, spec=.25)
earskin = material('Pinna', 'd78874', .59)
lip = material('Rosewood | satin', 'cf7069', .44, painted=True, fill=.046)
mouth = material('Lip parting', '501f27', .75, spec=.1)
line = material('Liner | brown black', '221321', .65, spec=.1)
brow = material('Brows', '543b3b', .68, spec=.1)
fold = material('Soft crease', 'a65352', .74, spec=.1)
flesh = material('Lid edge', 'e49b86', .6, spec=.16)
freckle = material('Sun spots', 'bd7560', .76, spec=.16)
lash_light = material('Lower lashes', '633638', .65, spec=.1)


def mesh(name, vs, fs, mat, col=FACE, parent=HEAD, tint=None, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vs, [], fs)
    data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set('use_smooth', [True]*len(fs))
    if tint is not None:
        attr = data.color_attributes.new(name='Tint', type='FLOAT_COLOR', domain='POINT')
        attr.data.foreach_set('color', np.array(tint, dtype=np.float32).ravel())
    return obj(name, data, col, parent)


def grid(n, rows, loop=False, flip=False):
    faces = []
    for j in range(rows-1):
        for i in range(n if loop else n-1):
            a, b = j*n+i, j*n+(i+1)%n
            faces.append((a, a+n, b+n, b) if flip else (a, b, b+n, a+n))
    return faces


def sphere(name, pos, size, mat, col=FACE, parent=HEAD, sides=32, rings=20):
    vs = []
    for j in range(rings+1):
        v = (j/rings-.5)*(pi-.001)
        for i in range(sides):
            u = 2*pi*i/sides
            vs.append((size[0]*sin(u)*cos(v), -size[1]*cos(u)*cos(v), size[2]*sin(v)))
    ob = mesh(name, vs, grid(sides, rings+1, True), mat, col, parent)
    ob.location = pos
    return ob


def stroke(name, pts, r, mat, col=EYES, radii=None, parent=HEAD):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.materials.append(mat)
    data.bevel_depth = r
    data.bevel_resolution = 2
    data.resolution_u = 3
    data.use_fill_caps = True
    sp = data.splines.new('BEZIER')
    sp.bezier_points.add(len(pts)-1)
    for i, (p, v) in enumerate(zip(sp.bezier_points, pts)):
        p.co = v
        p.handle_left_type = p.handle_right_type = 'AUTO'
        if radii is not None:
            p.radius = radii[i]
    return obj(name, data, col, parent)


def cubic(a, b, c, d, t):
    return b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)))


def spline(points, t):
    n = len(points)-1
    t = max(0., min(1., t))*n
    i = min(int(t), n-1)
    return cubic(points[max(0, i-1)], points[i], points[i+1], points[min(i+2, n)], t-i)


def g(x, width):
    return exp(-(x/width)**2)


# z, half-width, front, back, depth of the widest section. Unevenly spaced
# samples give the underside of the jaw and the chin enough resolution.
SECTIONS = [
    (-.14, .08, -6.35, -6.14, -6.22), (.02, 1.17, -7.04, -4.7, -5.84),
    (.45, 2.23, -7.7, -2.42, -4.57), (1.25, 3.48, -7.93, .97, -3.27),
    (2.12, 4.55, -7.71, 3.3, -1.65), (3.28, 5.64, -7.86, 5.3, -.55),
    (4.38, 6.26, -7.98, 6.85, .0), (5.6, 6.66, -8.09, 8.08, .22),
    (7.5, 7.18, -8.35, 9.3, .46), (9.5, 7.46, -8.31, 10.02, .54),
    (11.2, 7.52, -8.39, 10.5, .61), (13.5, 7.66, -8.65, 10.69, .66),
    (15.8, 7.51, -8.24, 10.35, .76), (17.85, 6.92, -7.15, 9.57, .95),
    (19.8, 5.56, -5.3, 7.96, 1.18), (21.2, 3.45, -2.7, 5.65, 1.38),
    (21.87, 1.3, -.12, 3.11, 1.49), (22, .05, 1.45, 1.55, 1.5)]


@lru_cache(12000)
def section(z):
    k = max(0, min(len(SECTIONS)-2, bisect_right(SECTIONS, (z, 100))-1))
    a, b = SECTIONS[max(0, k-1)], SECTIONS[k]
    c, d = SECTIONS[k+1], SECTIONS[min(len(SECTIONS)-1, k+2)]
    h = c[0]-b[0]
    t = (z-b[0])/h
    return tuple(b[i]+(c[i]-b[i])*t*t*(3-2*t)+h*t*(1-t)*(
        (1-t)*(c[i]-a[i])/(c[0]-a[0])-t*(d[i]-b[i])/(d[0]-b[0])) for i in range(1, 5))


def face_y(x, z):
    w, front, _, cy = section(z)
    x = abs(x)
    r = min(1, x/w)
    y = cy+(front-cy)*sqrt(1-r*r)*(1+.23*r*r)
    # Zygomatic plane, orbital hollow and supraorbital ridge.
    y += .54*g(x-3.54, 2.03)*g(z-10.0, 1.14)
    y -= .32*g(x-3.76, 2.25)*g(z-8.05, 1.54)
    y -= .19*g(x-3.35, 2.33)*g(z-11.94, .75)
    # Bridge, rounded tip, alae, columella and philtrum.
    y -= (.77*g(z-8.6, 2.13)+.18*g(z-10.9, 1.3))*g(x, .92)
    y -= 1.48*g(z-6.98, .93)*g(x, .86)+.32*g(z-6.37, .5)*g(x, .32)
    y -= .57*g(x-.85, .49)*g(z-6.47, .46)
    y += .12*g(z-6, .32)*g(x, .96)
    y -= .53*g(z-4.18, 1.28)*g(x, 2.05)+.1*g(z-5.06, .55)*g(x-.23, .18)
    y += .13*g(z-4, .39)*g(x-2, .4)
    y -= .16*g(z-1.42, .69)*g(x, 1.5)
    return y


def complexion(x, z):
    x = abs(x)
    c = rgb('f3be9f')
    for amount, shade in [(.48*g(x-4.5, 2.1)*g(z-7.9, 1.36), 'e97d77'),
                          (.48*g(x, 1.46)*g(z-6.8, .91), 'ed8c76'),
                          (.37*g(x-3.65, 2.34)*g(z-9.17, .7), 'cf7c71'),
                          (.6*g(x-3.73, 2.23)*g(z-10.96, .88), 'bb6662'),
                          (.46*g(x, 2.0)*g(z-3.91, .78), 'ec7f75'),
                          (.25*g(x, 3.)*g(z-12, 1.26), 'ffdbc4')]:
        c = mix(c, rgb(shade), amount)
    return (*c, 1.)


def head_mesh():
    pts, colors = [], []
    n, m = 224, 222
    for j in range(m+1):
        z = -.14+22.14*j/m
        width, _, rear, cy = section(z)
        for i in range(n):
            a = 2*pi*i/n
            x = width*sin(a)
            if cos(a) > 0:
                y = face_y(x, z)
                # Blend pigment around the plane of the ear, keeping the cheek
                # continuous at the silhouette during the profile views.
                c = mix((*rgb('e9aa8b'), 1), complexion(x, z), min(1., cos(a)*2.7))
            else:
                y, c = cy-(rear-cy)*cos(a), (*rgb('e9aa8b'), 1)
            pts.append((x, y, z))
            colors.append(c)
    fs = grid(n, m+1, True)+[tuple(reversed(range(n))), tuple(range(n*m, n*(m+1)))]
    mesh('Face | orbital planes, nose and jaw', pts, fs, skin, tint=colors)
    neck = [(-12, 9.6, 6.9, 1.4), (-9, 6.35, 5.6, 1.32), (-7, 4.85, 4.64, 1.25),
            (-4, 4.12, 4.34, 1.16), (-1, 4.02, 4.18, 1.04), (2, 4.46, 4.49, .85),
            (5, 5.04, 5, .53)]
    vs = [(w*sin(2*pi*i/72), cy-d*cos(2*pi*i/72), z) for z, w, d, cy in neck for i in range(72)]
    ob = mesh('Neck', vs, grid(72, len(neck), True), skin, parent=BODY,
              tint=[(*rgb('e5a487'), 1)]*len(vs))
    ob.modifiers.new('Throat', 'SUBSURF').levels = 2
    for s in (-1, 1):
        sphere('Ear', (s*7.31, .06, 9.13), (.94, 1.61, 2.43), earskin)
        sphere('Ear | concha', (s*8.01, -.28, 9.08), (.21, .94, 1.67), fold)
        stroke('Ear | helix', [(s*8, -1, 10.2), (s*8, .19, 11.03), (s*7.97, 1, 10.13),
                (s*8, .96, 8.8), (s*7.95, .15, 7.2)], .175, earskin, FACE, [.36, 1, 1, .9, .25])
        nostril = [(.43, 6.24), (.62, 6.32), (.83, 6.36), (1.01, 6.29), (1.11, 6.23)]
        stroke('Nostril', [(s*x, face_y(x,z)-.014,z) for x,z in nostril], .063, fold, FACE,
               [.12, 1., 1, .72, .03])
        for _ in range(29):
            x, z = RNG.uniform(.54, 5.55), RNG.gauss(7.96, .38)
            r = RNG.uniform(.02, .057)
            sphere('Freckle', (s*x, face_y(x, z)-.003, z), (r, .014, r*.8), freckle, sides=8, rings=5)


def lips():
    for upper in (True, False):
        pts, paint = [], []
        for j in range(13):
            t = j/12
            for i in range(97):
                u = i/48-1
                x = u*2.15
                soft = max(0, 1-u*u)
                z = 3.91+.067*u*u+.035*cos(u*2*pi)
                if upper:
                    z += (.425+.123*g(abs(u)-.28, .18)-.066*g(u, .12))*soft**1.25*t
                    tint = mix(rgb('a84846'), rgb('e38778'), t**1.75)
                else:
                    z -= (.097+.474*t)*soft**1.4
                    tint = mix(rgb('ba5355'), rgb('f19c88'), sin(t*2.3)**.7)
                bulge = soft*(.245*(1-t)+(.193 if upper else .24)*sin(t*pi))
                pts.append((x, face_y(x,z)-bulge-.012, z))
                paint.append((*tint, 1))
        mesh('Lip | '+('top' if upper else 'bottom'), pts, grid(97, 13, flip=not upper), lip, tint=paint)
    pts = []
    for j in range(2):
        for i in range(97):
            u = i/48-1
            x = u*2.16
            z = 3.91+.067*u*u+.035*cos(u*2*pi)+(j-.8)*.16*(1-u*u)**.81
            pts.append((x, face_y(x,z)-.248*(1-u*u)-.015, z))
    mesh('Quiet breath', pts, grid(97, 2), mouth)


def eye_material():
    # Painted procedurally in the eye's own curved patch UV space; no photos.
    mat = material('Iris | amber sunburst', '8b5018', .28, fill=.16, spec=.1)
    nt = mat.node_tree
    bs = nt.nodes['Principled BSDF']
    attr = nt.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'Tint'
    attr.location = (-500, 300)
    nt.links.new(attr.outputs[0], bs.inputs['Base Color'])
    nt.links.new(attr.outputs[0], bs.inputs['Emission Color'])
    return mat


iris = eye_material()


def eye_color(s, x, z, t, v):
    dx, dz = s*(x-3.39)/.858, (z-10.09)/.927
    r, a = math.hypot(dx, dz), math.atan2(dz, dx)
    if r > 1:
        c = mix(rgb('feeceb'), rgb('d58778'), abs(2*t-1)**3)
        c = mix(c, rgb('947c8c'), .67*v**4)
    else:
        stria = sin(73*a+sin(a*16)+r*4)*.06+sin(103*a)*.045+sin(33*a)*.08
        c = mix(rgb('4f2816'), rgb('ea9625'), min(1, max(0, .26-.71*dz+stria+.25*g(r-.59,.11))))
        c = mix(c, rgb('2d1b25'), min(1, max(0, (r-.8)*6)+.60*max(0,dz)))
        if r < .435:
            c = rgb('201322')
        if r < .82 and dz > .2:
            c = mix(c, rgb('574158'), .5)
        for xx, zz, radius in [(-.31,.33,.138), (-.12,.42,.049), (.37,-.46,.06)]:
            if math.hypot(dx-xx, dz-zz) < radius:
                c = (2.8, 2.7, 2.4)
    return (*c, 1.)


def eye(s):
    def border(t):
        base = 9.74+.46*t
        f = max(0, sin(t*pi))
        return base-.56*f**.8, base+.81*f**.91

    def pt(t, v, off=0, dy=0):
        lo, hi = border(t)
        x = 1.51+4.02*t
        z = lo+(hi-lo)*v+off
        bulge = .59*max(0, sin(t*pi))**.81*(.56+.44*4*v*(1-v))
        return (s*x, face_y(x,z)-.02-bulge-dy, z)

    vs, colors = [], []
    for j in range(81):
        v = j/80
        for i in range(161):
            t = i/160
            x, y, z = pt(t, v)
            vs.append((x,y,z))
            colors.append(eye_color(s, abs(x), z, t, v))
    mesh('Amber gaze', vs, grid(161, 81, flip=s<0), iris, EYES, tint=colors)
    for upper in (True, False):
        # Bridge the eye perimeter to the surrounding facial planes.
        vs = []
        for j in range(9):
            v = j/8
            for i in range(65):
                t = i/64
                x, y, z = pt(t, float(upper))
                dz = v*(.49 if upper else -.33)*sin(t*pi)**.65
                vs.append((x, y*(1-v)+(face_y(x,z+dz)+.017)*v-.046*sin(v*pi), z+dz))
        mesh('Lid | rim', vs, grid(65,9,flip=(s<0)==upper), flesh, EYES)
    for upper, thick, mat in [(True, .127, line), (False, .046, lash_light)]:
        tvals = [i/32 for i in range(33)]
        pts = [pt(t, float(upper), dy=.024) for t in tvals]
        weights = [(.11+(.92 if upper else .7)*t+.34*sin(t*pi)) for t in tvals]
        if upper:
            for x, z in [(5.9,10.36),(6.13,10.59),(6.31,10.81)]:
                pts.append((s*x, face_y(x,z)-.047,z))
            weights += [.89,.48,.02]
        stroke('Wing' if upper else 'Waterline', pts, thick, mat, radii=weights)
    ts = [.05+i*.9/24 for i in range(25)]
    stroke('Upper lid crease', [pt(t,1,.38*sin(t*pi)**.5+.09, -.19*sin(t*pi)) for t in ts],
           .031, fold, radii=[sin(i*pi/24)**.6 for i in range(25)])
    for k in range(8):
        t = .7+k*.038
        x, y, z = pt(t, 1, dy=.038)
        stroke('Silk lash', [(x,y,z), (x+.17*s,y-.12,z+.092), (x+s*(.21+k*.028),y-.18,z+.31)],
               .051, line, radii=[1,.72,.01])
    # Sculpted eyebrow with a sharp outer tail.
    vs = []
    for j in range(6):
        v = j/5
        for i in range(57):
            t = i/56
            x = 1.24+t*4.85
            z = 11.42+.94*sin(t*pi*.76)-.37*t**4+(v-.5)*(.63-.27*t)*min(1,(1-t)*4,t*12+.25)
            vs.append((s*x,face_y(x,z)-.044-.06*sin(v*pi),z))
    mesh('Brow | blade', vs, grid(57,6,flip=s<0), brow, EYES)


head_mesh()
lips()
eye(1)
eye(-1)


def build_character():
    import kestrel_hair
    import kestrel_radio
    kestrel_hair.build(HEAD, HAIR, KIT, mesh, material, stroke, grid, spline, rgb, mix)
    kestrel_radio.build(HEAD, KIT)
    if '--head-only' not in sys.argv:
        import kestrel_jacket
        kestrel_jacket.build(BODY, SUIT)


def aim(o, p):
    o.rotation_euler = (Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()


def lamp(name, pos, size, power, color, target=(0, 0, .04)):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape = 'DISK'
    data.color = rgb(color)
    data.energy, data.size = power, size
    o = obj(name, data, STAGE, loc=pos)
    aim(o, target)
    return o


def studio():
    world = bpy.data.worlds.new('Slate | cyclorama')
    scene.world = world
    nt = world.node_tree
    bg = nt.nodes['Background']
    bg.inputs['Strength'].default_value = .28
    bg.inputs['Color'].default_value = (.57,.7,1,1)
    bg.location = (-120, 330)
    sky = nt.nodes.new('ShaderNodeBackground')
    sky.location = (-120, 100)
    coords = nt.nodes.new('ShaderNodeTexCoord')
    coords.location = (-1200, 100)
    split = nt.nodes.new('ShaderNodeSeparateXYZ')
    split.location = (-990,100)
    remap = nt.nodes.new('ShaderNodeMapRange')
    remap.inputs['From Min'].default_value = -.17
    remap.inputs['From Max'].default_value = .15
    remap.location = (-785,100)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.location = (-490,100)
    ramp.color_ramp.elements[0].color = (*rgb('8096a7'),1)
    ramp.color_ramp.elements[1].color = (*rgb('18202f'),1)
    ramp.color_ramp.elements.new(.55).color = (*rgb('405771'),1)
    rays = nt.nodes.new('ShaderNodeLightPath')
    rays.location = (-120,700)
    blender = nt.nodes.new('ShaderNodeMixShader')
    blender.location = (170,320)
    out = nt.nodes['World Output']
    out.location = (400,320)
    nt.links.new(coords.outputs['Generated'], split.inputs[0])
    nt.links.new(split.outputs[2], remap.inputs[0])
    nt.links.new(remap.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], sky.inputs[0])
    nt.links.new(rays.outputs[0], blender.inputs[0])
    nt.links.new(bg.outputs[0], blender.inputs[1])
    nt.links.new(sky.outputs[0], blender.inputs[2])
    nt.links.new(blender.outputs[0], out.inputs[0])
    lamp('Key | scrim', (-.39,-.62,.51), .55, 10.8, 'ffdfc5')
    lamp('Cool fill', (.58,-.50,.22), .74, 3.35, 'c5dbff')
    lamp('Rim | sodium', (-.48,.5,.18), .28, 27, 'ff9a45')
    lamp('Sky | edge', (.68,.55,.49), .46, 15, 'b1d6ff')


def cameras():
    def camera(name, mm):
        data = bpy.data.cameras.new(name)
        data.lens = mm
        data.clip_start = .01
        data.sensor_fit = 'HORIZONTAL'
        return obj(name, data, STAGE)

    cam = camera('K07_orbit', 74)
    scene.camera = cam
    cam.rotation_mode = 'QUATERNION'
    edit = bpy.context.preferences.edit
    saved_interpolation = edit.keyframe_new_interpolation_type
    edit.keyframe_new_interpolation_type = 'LINEAR'
    frames = 8*scene.render.fps
    scene.frame_end = frames
    last = None
    for f in range(1, frames+2):
        t = 2*pi*(f-1)/frames
        a = radians(33)-t+.39*sin(t)
        d = 2.14-.07*cos(t)
        cam.location = (d*sin(a), -d*cos(a), .04+.088*sin(t))
        target = Vector((0,0,.001-.008*(1-cos(t))))
        q = (target-cam.location).to_track_quat('-Z','Y')
        if last is not None and q.dot(last)<0:
            q.negate()
        cam.rotation_quaternion = last = q
        cam.keyframe_insert('location',frame=f)
        cam.keyframe_insert('rotation_quaternion', frame=f)
    edit.keyframe_new_interpolation_type = saved_interpolation
    close = camera('K07_portrait', 86)
    close.location = (.87,-1.58,.013)
    aim(close, (-.021,-.015,.057))
    for frame, name in [(1,'01 | radio'), (28,'02 | front'), (69,'03 | fringe'),
                        (106,'04 | back'), (154,'05 | earpiece')]:
        scene.timeline_markers.new(name, frame=frame)
    scene.frame_set(1)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.region_3d.view_perspective = 'CAMERA'
            space.overlay.show_overlays = False
            space.shading.type = 'MATERIAL'
            space.shading.use_scene_world = True
            space.shading.use_scene_lights = True


build_character()
studio()
cameras()
scene.render.use_persistent_data = True
scene['Status'] = 'Sculpt / static bust. Camera loop, not a facial rig.'
scene['Coordinate space'] = 'Chin origin; front -Y, +Z up. Head / chest controls in cm under a 0.01 root.'
if '--head-only' in sys.argv:
    OUT = ROOT/'renders/raw/kestrel_dev/head.blend'
OUT.parent.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
print('[kiva] saved', OUT, len(scene.objects), 'objects')

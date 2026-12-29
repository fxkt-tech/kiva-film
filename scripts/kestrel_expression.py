"""KESTREL 07, SH030: eyelid, brow and eye animation in head-local cm.

Call animate(scene) once on the unanimated v3 mesh. No runtime callbacks.
"""
from math import sin, pi

import bpy
import numpy as np
from mathutils import Vector


# The slow holds are punctuated by fast saccades, not a continuous drift.
GAZE = [(1, -.19, -.23), (12, -.18, -.225), (15, .02, -.09),
        (18, -.006, -.115), (21, -.01, -.116), (24, -.224, -.212),
        (29, -.208, -.201), (41, -.21, -.203), (43, -.166, -.182),
        (54, -.17, -.18), (58, -.188, -.171), (69, -.186, -.166),
        (71, -.19, -.16), (74, -.295, .283), (79, -.258, .221),
        (93, -.25, .218), (95, -.269, .239), (100, -.262, .23), (120, -.256, .224)]

BLINK = [(1, .073), (12, .067), (15, .0), (19, .013), (20, .195),
         (21, .786), (22, 1.), (23, 1.), (24, .542), (25, .218),
         (27, .066), (34, .083), (51, .08), (56, .139), (61, .095),
         (68, .082), (69, .166), (70, .471), (71, .908), (72, 1.),
         (73, 1.), (74, .674), (75, .298), (77, .035), (79, 0.),
         (89, .017), (105, .02), (120, .027)]

BROW = [(1, -.19), (12, -.16), (17, .61), (22, .09), (29, .21),
        (41, -.01), (56, -.37), (63, -.25), (69, -.23), (72, -.32),
        (80, .93), (89, .55), (103, .43), (120, .39)]


def _rgb(c):
    return np.array([((int(c[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (0, 2, 4)])


def _mix(a, b, weight):
    return a + (b-a)*np.clip(weight, 0., 1.)[..., None]


def _iris():
    """Regenerate the original amber painting beyond the visible lid boundary."""
    size = 256
    u = ((np.arange(size)+.5)/size-.5)*2.1
    x, z = np.meshgrid(u, u)
    r, a = np.hypot(x, z), np.arctan2(z, x)
    stria = np.sin(73*a+np.sin(16*a)+4*r)*.06+np.sin(103*a)*.045+np.sin(33*a)*.08
    c = _mix(_rgb('4f2816'), _rgb('ea9625'), .26-.71*z+stria+.25*np.exp(-((r-.59)/.11)**2))
    c = _mix(c, _rgb('2d1b25'), np.maximum(0., (r-.8)*6)+.60*np.maximum(0., z))
    c[r < .435] = _rgb('201322')
    mask = (r < .82) & (z > .2)
    c[mask] = (c[mask]+_rgb('574158'))*.5
    for xx, zz, radius in [(-.31, .33, .138), (-.12, .42, .049), (.37, -.46, .06)]:
        c[np.hypot(x-xx, z-zz) < radius] = (2.8, 2.7, 2.4)
    pixels = np.dstack((c, r <= 1.)).astype(np.float32)
    image = bpy.data.images.new('K07 | amber sunburst', size, size, alpha=True, float_buffer=True)
    image.alpha_mode = 'STRAIGHT'
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()
    return image


def _gaze(eyes):
    # Sclera tint stays registered to the corners, glints move with each pupil.
    v, t = np.mgrid[0:1:81j, 0:1:161j]
    c = _mix(_rgb('feeceb'), _rgb('d58778'), abs(2*t-1)**3)
    c = _mix(c, _rgb('947c8c'), .67*v**4)
    colors = np.dstack((c, np.ones_like(v))).astype(np.float32).ravel()
    for eye in eyes:
        data = eye.data
        data.color_attributes['Tint'].data.foreach_set('color', colors)
        x = 3.39 if data.vertices[0].co.x > 0 else -3.39
        attr = data.attributes.new('Socket', 'FLOAT_VECTOR', 'POINT')
        attr.data.foreach_set('vector', np.tile(np.float32([x, 0., 10.09]), len(data.vertices)))

    tree = eyes[0].active_material.node_tree
    wire = tree.links.new

    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = (x, y)
        return n

    # Use deformed local coordinates, not UVs: closing lids crop the disc
    # progressively rather than flattening its pupil and the specular dots.
    coords = node('TexCoord', -1850, 270)
    center = node('Attribute', -1850, -20)
    center.attribute_name = 'Socket'
    local = node('VectorMath', -1620, 260)
    local.operation = 'SUBTRACT'
    wire(coords.outputs['Object'], local.inputs[0])
    wire(center.outputs['Vector'], local.inputs[1])
    shift = node('VectorMath', -1410, 260)
    shift.operation = 'SUBTRACT'
    shift.name = shift.label = 'Gaze | X Z (cm)'
    wire(local.outputs[0], shift.inputs[0])
    offset = shift.inputs[1]
    for frame, x, z in GAZE:
        offset.default_value = (x, 0., z)
        for axis in (0, 2):
            offset.keyframe_insert('default_value', index=axis, frame=frame)
    uv = node('Mapping', -1190, 260)
    uv.inputs['Rotation'].default_value[0] = -pi/2
    uv.inputs['Scale'].default_value = (1/(2.1*.858), 0., 1/(2.1*.927))
    uv.inputs['Location'].default_value = (.5, .5, 0.)
    wire(shift.outputs[0], uv.inputs[0])
    iris = node('TexImage', -960, 260)
    iris.image = _iris()
    iris.extension = 'CLIP'
    wire(uv.outputs[0], iris.inputs[0])
    blend = node('MixRGB', -410, 260)
    base = next(n for n in tree.nodes if n.type == 'VERTEX_COLOR')
    base.location = (-663, 16)
    wire(iris.outputs['Alpha'], blend.inputs[0])
    wire(base.outputs['Color'], blend.inputs[1])
    wire(iris.outputs['Color'], blend.inputs[2])
    for socket in ('Base Color', 'Emission Color'):
        wire(blend.outputs[0], tree.nodes['Principled BSDF'].inputs[socket])


def _key(ob, brow=False):
    ob.shape_key_add(name='Basis', from_mix=False)
    key = ob.shape_key_add(name='Listen' if brow else 'Blink', from_mix=False)
    if brow:
        key.slider_min = -1.
    for frame, value in BROW if brow else BLINK:
        key.value = value
        key.keyframe_insert('value', frame=frame)
    return key.data


def _close(eye, parts):
    # The meeting arc is 20% above the lower rim of the open eye. The upper
    # and lower skin bridges stretch to it, keeping their outer edges fixed.
    side = 1 if eye.data.vertices[0].co.x > 0 else -1
    edge = [eye.data.vertices[16*161+i].co.copy() for i in range(161)]

    def arc(x):
        a = min(160., max(0., (abs(x)-1.51)*160/4.02))
        i = min(int(a), 159)
        return edge[i].lerp(edge[i+1], a-i)

    for i, p in enumerate(_key(eye)):
        # A hairline sliver inside the liner avoids a fully degenerate surface.
        p.co = edge[i % 161]+Vector((0., 0., (i//161-16)*.00008))
    for ob in parts:
        label = ob.name.partition('.')[0]
        if label == 'Brow | blade':
            for i, p in enumerate(_key(ob, True)):
                t = (i % 57)/56
                lift = (.245+.04*side)*(1.-.84*t*t)
                p.co += Vector((0., -.085*lift, lift))
        elif label == 'Lid | rim':
            for i, p in enumerate(_key(ob)):
                t = i//65/8
                root = ob.data.vertices[i % 65].co
                p.co += (arc(root.x)-root)*(1-t)
                p.co.y -= .025*sin(pi*t)
        else:
            pts = _key(ob)
            root = pts[0].co.copy()
            for i, p in enumerate(pts):
                old = p.co.copy()
                if label == 'Silk lash':
                    target = arc(root.x)+Vector((old.x-root.x, -.04-.12*i, -.125*i))
                elif label == 'Upper lid crease':
                    target = old+Vector((0., -.012, -.31*sin(pi*i/24)))
                elif i > 32:
                    target = old+Vector((0., -.013, -.16*(i-32)))
                else:
                    target = arc(old.x)
                    target.y -= .039 if label == 'Wing' else .012
                delta = target-old
                p.co = target
                p.handle_left += delta
                p.handle_right += delta


def animate(scene):
    """Install the 120-frame eye performance in SH030 v3's eye collection."""
    eyes = [scene.objects[n] for n in ('Amber gaze', 'Amber gaze.001')]
    objects = eyes[0].users_collection[0].objects
    for eye in eyes:
        x = eye.data.vertices[0].co.x
        parts = []
        for ob in objects:
            if ob in eyes:
                continue
            data = ob.data
            pts = data.vertices if ob.type == 'MESH' else data.splines[0].bezier_points
            if pts[0].co.x*x > 0:
                parts.append(ob)
        _close(eye, parts)
    _gaze(eyes)

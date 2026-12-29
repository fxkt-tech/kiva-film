"""Insert the bust into a copy of the SH030 look-dev scene, replacing the actor card.

Run with the original sh030_signal_v2.blend loaded. This is a static lighting
study; it has no arm performance or character animation.
"""

from math import radians, sin
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'scenes/shots/sh030_signal_v2.blend'
ASSET = ROOT/'assets/characters/kestrel_07_bust.blend'
OUT = ROOT/'scenes/shots/sh030_signal_v3.blend'
scene = bpy.context.scene
if Path(bpy.data.filepath).resolve() != SOURCE.resolve():
    raise RuntimeError(f'Open {SOURCE.name} before staging')

card = next(o for o in scene.objects if o.get('source') == 'assets/characters/kestrel_07_signal.png')
old_mesh = card.data
old_material = card.active_material
bpy.data.objects.remove(card, do_unlink=True)
if not old_mesh.users:
    bpy.data.meshes.remove(old_mesh)
if not old_material.users:
    bpy.data.materials.remove(old_material)
old_image = bpy.data.images.get('kestrel_07_signal.png')
if old_image and not old_image.users:
    bpy.data.images.remove(old_image)
next(c for c in scene.collection.children if c.name.startswith('01 |')).name = '01 | Valley • distant matte'

# Append local collections, not a linked reference to an external .blend.
actor = bpy.data.collections.new('08 | KESTREL 07 • 3D bust')
scene.collection.children.link(actor)
with bpy.data.libraries.load(str(ASSET), link=False) as (available, loaded):
    loaded.collections = [n for n in available.collections if not n.startswith('06 •')]
for group in loaded.collections:
    actor.children.link(group)

root = actor.all_objects['K07 | centimetres to metres']
root.location = (.153,1.155,1.331)
root.rotation_euler = (radians(2),radians(-4),radians(-23))
head = actor.all_objects['K07 | head']
head.rotation_euler = (radians(-14),radians(1),radians(-27))
pivot = Vector((0,1.3,1.9))
head.location = pivot-head.rotation_euler.to_matrix()@pivot


def breeze(p):
    # Sculpt a wind pose in head space. Keep the cap, hair roots, temple clips
    # and ear clear. Treat mesh locks and their companion curves identically.
    x, y, z = p
    front = max(0, min(1, (-y-2)/4))*max(0, min(1, -x/5))
    back = max(0, min(1, (y-3)/7))
    a = front*max(0, min(1, (17-z)/17))**1.65
    b = back*max(0, min(1, (18-z)/11))**1.7
    return Vector((-1.4*a+.45*b, -1.7*a+3.1*b, (1.08+.42*sin(x))*a+2.8*b))


for strand in next(c for c in actor.children if c.name.startswith('03 •')).objects:
    if strand.type == 'MESH' and not strand.name.startswith('Root'):
        for v in strand.data.vertices:
            v.co += breeze(v.co)
    elif strand.type == 'CURVE':
        for spline in strand.data.splines:
            for knot in spline.bezier_points:
                knot.co += breeze(knot.co)

scene.name = 'SH030 | SIGNAL 07 | 3D actor test'
scene['kiva_status'] = 'Dimensional head and shoulders; static. Distant landscape is a matte.'
scene['kiva_frame'] = 'SH030 f420 | prior to touching the earpiece'
scene['kiva_character'] = 'Kestrel 07 / survey team / first return'
camera = scene.objects['SH030_listen']
scene.camera = camera
camera.data.dof.focus_distance = 1.105
camera.data.dof.aperture_fstop = 9.5
scene.objects['Break in clouds | rim'].data.energy = 470
scene.objects['Cold skylight'].data.energy = 110
scene.objects['Bounce off deck'].data.energy = 27


def key(name, at, size, power, color):
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.energy = power
    lamp.shape = 'DISK'
    lamp.size = size
    lamp.color = color
    ob = bpy.data.objects.new(name, lamp)
    next(c for c in scene.collection.children if c.name.startswith('06 |')).objects.link(ob)
    ob.location = at
    ob.rotation_euler = (Vector((.12,1.22,1.44))-ob.location).to_track_quat('-Z','Y').to_euler()


key('Amber | through cloud', (-.47,1.24,1.71), .38, 3.2, (1,.62,.365))
key('Bounce | face', (.19,.6,1.61), .49, 1.16, (.86,.91,1.0))
key('Halo | dusk edge', (-.16,1.63,1.57), .21, 15, (1,.42,.12))
scene.render.filepath = '//../../renders/raw/sh030_v3/signal_'
assert not any(o.get('source','').startswith('assets/characters/') for o in scene.objects)
assert head.parent == root and len(actor.children) == 6
bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True)
print('[kiva] 3D actor in SH030',len(actor.all_objects),'objects /',OUT.name)

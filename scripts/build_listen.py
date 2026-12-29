"""SH030 | first return. Build a five second acting clip from the v3 still.

Run inside Blender 5.3 with sh030_signal_v3.blend loaded. All geometry, keys
and shaders are local to the new shot. No frame-change callbacks are needed.
"""

import math
import random
import sys
from math import sin, cos, pi
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from kestrel_arm import animate, smooth

SOURCE = ROOT/'scenes/shots/sh030_signal_v3.blend'
OUT = ROOT/'scenes/shots/sh030_listen.blend'
if Path(bpy.data.filepath).resolve()!=SOURCE.resolve():
    raise RuntimeError(f'Run with {SOURCE.name} loaded')
scene = bpy.context.scene
scene.name = 'SH030 | FIRST RETURN | acting test'
scene.render.fps = 24
scene.frame_start,scene.frame_end = 1,120
scene.frame_set(1)
scene.render.engine = 'CYCLES'
scene.render.use_persistent_data = True
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = .32
scene.render.filepath = '//../../renders/raw/sh030_listen/act_'
scene.cycles.samples = 32
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = True
scene['kiva_frame'] = 'Local 001-120, 24 fps. Performance test only; independent of the animatic.'
scene['kiva_status'] = 'Upper body rig, wrist IK baked, posed glove; valley matte'
scene['kiva_character'] = 'KESTREL 07 / tracking an unexpected reply'
for frame,name in [(1,'Standby'),(10,'S07 | return'),(21,'React'),(34,'Raise'),
                   (56,'Contact'),(72,'Listen'),(79,'Find the array'),(105,'Hold')]:
    scene.timeline_markers.new(name,frame=frame)


def key(obj,prop,keys):
    for frame,value in keys:
        setattr(obj,prop,value)
        obj.keyframe_insert(prop,frame=frame)


def signal():
    """Never key a shared material: only the receiver and earpiece respond."""
    def pulse(obj,keys,copy_from=None):
        obj.active_material = (copy_from or obj.active_material).copy()
        bs = obj.active_material.node_tree.nodes['Principled BSDF']
        key(bs.inputs['Emission Strength'],'default_value',keys)
        return bs
    lights = sorted((o for o in scene.objects if o.name.startswith('S07 | readout')),
                    key=lambda o:o.location.x)
    amber = lights[0].active_material
    for i,light in enumerate(lights):
        k = 6+2*i
        pulse(light,[(1,.03),(k-1,.04),(k,10),(k+3,4),(30,3.8),(52,3.8),
                     (56,9),(64,3.5),(120,3.5)],amber)
    pulse(scene.objects['S07 | status ring'],[(1,.13),(8,.16),(12,17),(17,1.3),
          (21,9),(27,1.5),(51,2),(56,12),(62,3.5),(120,3.5)])
    pulse(scene.objects['S07 | asphere'],[(1,.19),(8,.25),(12,5.9),(17,.49),
          (21,3.4),(27,.65),(50,.69),(56,4.6),(62,.88),(120,.88)])
    led = pulse(scene.objects['Radio / Glass light guide'],[(1,.2),(13,.3),(16,14),(20,1),
                (24,9),(28,1.4),(54,1.4),(57,18),(63,6.1),(72,4.1),(120,4.1)])
    key(led.inputs['Emission Color'],'default_value',[(1,(1.,.34,.04,1)),(55,(1.,.34,.04,1)),
        (60,(.11,.86,1.,1)),(120,(.08,.72,1.,1))])
    pulse(scene.objects['Radio / Status pin'],[(1,.18),(14,.22),(16,9),(30,.7),(56,3.5),(120,3.5)])


def atmosphere():
    rng = random.Random(705)
    for ob in scene.objects:
        if ob.name.startswith('Wind | backscatter'):
            pos = ob.location.copy()
            speed, phase = rng.uniform(.032,.115),rng.random()*2*pi
            for f in range(1,122,8):
                u = (f-1)/120
                ob.location = pos+Vector((-.5*u*speed,0,speed*(.6*u+.07*sin(8*u+phase))))
                ob.keyframe_insert('location',frame=f)


def hair_breeze():
    # Two local shape keys produce a travelling wave rather than rotating the
    # whole haircut. Both mesh locks and fine companion splines use the same
    # continuous vector field. Fixed roots and a protected zone at the radio.
    hair = next(c for c in bpy.data.collections if 'layered locks' in c.name)
    def offset(p,mode):
        x,y,z = p
        w = smooth(-z,-17,-1)*smooth(-x,2,6)*smooth(-y,0,6)
        rear = smooth(y,5,12)*smooth(-z,-18,-9)
        amp = w+.46*rear
        phase = .2*z+.12*y+.13*x+mode*pi/2
        return amp*Vector((1.22*sin(phase),.82*sin(phase+.82),.83*cos(phase-.42)))
    wave = [[],[]]
    for f in range(1,122,3):
        t = (f-1)/24
        amp = .3+.38*math.exp(-((f-29)/13)**2)+.55*math.exp(-((f-85)/12)**2)
        for i in range(2):
            wave[i].append((f,amp*sin(4.4*t+.45*sin(5*t)+i*pi/2)+.085*sin(t*9.1+i)))
    for ob in hair.objects:
        if ob.name.startswith(('Root','Nape')):
            continue
        if ob.type=='CURVE':
            points = [p for sp in ob.data.splines for p in sp.bezier_points]
        else:
            points = ob.data.vertices
        if not any((p.co.x<-2 and p.co.y<0 and p.co.z<17) or
                   (p.co.y>5 and p.co.z<18) for p in points):
            continue
        ob.shape_key_add(name='Basis',from_mix=False)
        for mode in range(2):
            shape = ob.shape_key_add(name=('Wind • drift','Wind • lag')[mode],from_mix=False)
            shape.slider_min = -1
            for p in shape.data:
                d = offset(p.co,mode)
                p.co += d
                if ob.type=='CURVE':
                    p.handle_left += d
                    p.handle_right += d
            key(shape,'value',wave[mode])


def camera_move():
    # The long matte does not need to rotate with the camera. Extend it about
    # its centre for the move, keeping the antenna in the left third.
    matte = next(o for o in scene.objects if o.get('source')=='assets/environments/relay_valley.png')
    for v in matte.data.vertices:
        v.co.x = (v.co.x+matte.location.x)*1.12-matte.location.x
        v.co.z = (v.co.z+matte.location.z-1.37)*1.12+1.37-matte.location.z
    # At the opening pan's extremum keep both the bottom and right edges
    # just outside the image, including a margin for the out-of-focus rays.
    matte.location += Vector((2.55,0,-1.34))
    cam = scene.objects['SH030_listen']
    cam.name = 'SH030 | Listen • dolly'
    scene.camera = cam
    cam.data.dof.use_dof = True
    for f in range(1,121):
        u = smooth(f,-14,136)
        push = smooth(f,48,124)
        cam.location = (-.064+.102*u,-.091+.121*u,1.36+.027*u)
        target = Vector((-.014+.042*u,1.155,1.334+.038*u+.016*push))
        cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens = 46.5+6.6*push
        cam.keyframe_insert('location',frame=f)
        cam.keyframe_insert('rotation_euler',frame=f)
        cam.data.keyframe_insert('lens',frame=f)
        near = 1.142-cam.location.y-.045*smooth(f,1,33)+.008*push
        cam.data.dof.focus_distance = 2.64+(near-2.64)*smooth(f,9,26)
        cam.data.dof.aperture_fstop = 6.3+3.1*smooth(f,10,26)
        cam.data.dof.keyframe_insert('focus_distance',frame=f)
        cam.data.dof.keyframe_insert('aperture_fstop',frame=f)


def build():
    import kestrel_expression
    import listen_foley
    col = bpy.data.collections.new('09 | Acting • armature and gloves')
    scene.collection.children.link(col)
    edit = bpy.context.preferences.edit
    original = edit.keyframe_new_interpolation_type
    try:
        edit.keyframe_new_interpolation_type = 'LINEAR'
        animate(scene,col)
        camera_move()
        edit.keyframe_new_interpolation_type = 'BEZIER'
        kestrel_expression.animate(scene)
        signal()
        atmosphere()
        hair_breeze()
    finally:
        edit.keyframe_new_interpolation_type = original
    listen_foley.mix()
    seq = scene.sequence_editor_create()
    strip = seq.strips.new_sound('SH030 | Valley and receiver',str(listen_foley.OUT),1,1)
    strip.volume = 1.5
    strip.sound.pack()
    scene.sync_mode = 'AUDIO_SYNC'
    scene.render.use_sequencer = False  # keep the moving 3D camera as the picture source
    scene.frame_set(88)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True)
    print('[kiva] SH030 saved',OUT.name,len(scene.objects),'objects')


build()

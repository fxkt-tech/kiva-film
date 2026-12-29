"""Reopen SH030 in Blender and check frame coverage, blink and touch geometry."""

import bpy
import sys
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
from mathutils.bvhtree import BVHTree


def tree(ob, transform=None):
    vertices = [v.co if transform is None else transform @ v.co for v in ob.data.vertices]
    return BVHTree.FromPolygons(vertices, [p.vertices[:] for p in ob.data.polygons])


def verify(scene):
    assert (scene.frame_start,scene.frame_end,scene.render.fps,scene.render.fps_base)==(1,120,24,1.)
    assert not bpy.data.libraries
    media = [im for im in bpy.data.images if im.source == 'FILE' and im.users]
    assert media and all(im.packed_file for im in media)
    sound = next(strip for strip in scene.sequence_editor.strips if strip.type=='SOUND')
    assert sound.sound.packed_file and sound.left_handle==1 and sound.duration==120
    objs = scene.objects
    rig = objs['K07 | Performance']
    assert set(rig.pose.bones.keys()) == {'Chest','Head','Upper.L','Fore.L','Hand.L'}
    matte = next(ob for ob in objs if ob.get('source')=='assets/environments/relay_valley.png')
    button = objs['Radio / Push to listen']
    dial = tree(button)
    tips = [objs['Glove | '+name] for name in ('index','middle')]
    coat = objs['07 | Field shell / open front']
    collar = tree(coat)
    wrist = [objs['Glove | '+name] for name in ('wrist strap','thumb','palm','ring','little')]
    eye = objs['Amber gaze']
    blink = eye.data.shape_keys.key_blocks['Blink']
    blink_frames = []
    samples = [[],[]]
    collisions = set()
    bg_margin = 1.
    for frame in range(1,121):
        scene.frame_set(frame)
        points = [world_to_camera_view(scene, scene.camera, matte.matrix_world @ v.co)
                  for v in matte.data.vertices]
        ll, lr, ur, ul = points
        bg_margin = min(bg_margin,-ll.x,-ul.x,-ll.y,-lr.y,lr.x-1,ur.x-1,ur.y-1,ul.y-1)
        if blink.value >= .999:
            blink_frames.append(frame)
        if frame < 36:
            continue
        for ob in wrist:
            rel = coat.matrix_world.inverted() @ ob.matrix_world
            if collar.overlap(tree(ob,rel)):
                collisions.add((frame,ob.name))
        for i,ob in enumerate(tips):
            rel = button.matrix_world.inverted() @ ob.matrix_world
            # Nearest surface distance in cm on the actual curved mesh, not
            # the distance between empty objects. Reject triangle crossings.
            if dial.overlap(tree(ob,rel)):
                collisions.add((frame,ob.name))
            if frame >= 56:
                gap = min(dial.find_nearest(rel @ v.co)[3] for v in ob.data.vertices if v.co.z>16)
                samples[i].append(gap*10)
    print('[kiva] frames 1-120 | closed lids',blink_frames,'| matte overscan',round(bg_margin,4))
    print('[kiva] packed media:',[i.name for i in media])
    print('[kiva] collisions:',len(collisions),sorted(collisions)[:10])
    for finger,values in zip(tips,samples):
        print('[kiva]',finger.name,'frames 56-120 nearest vertex range (mm):',min(values),max(values))
        assert len(values)==65 and max(values)<.1
    assert not collisions and bg_margin>0 and blink_frames==[22,23,72,73]
    print('[kiva] CHECK_OK')


verify(bpy.context.scene)
if '--mixdown' in sys.argv:
    dst = Path(__file__).resolve().parents[1]/'renders/comp/sh030_listen_fx.wav'
    dst.parent.mkdir(exist_ok=True,parents=True)
    result = bpy.ops.sound.mixdown(filepath=str(dst),check_existing=False,container='WAV',
                                   codec='PCM',channels='STEREO',format='S16',mixrate=48000)
    assert result=={'FINISHED'} and dst.stat().st_size>=960000

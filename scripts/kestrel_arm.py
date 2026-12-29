"""Left arm, hand contact and baked two-segment IK for the SH030 close-up.

The armature is in the bust's local centimetres. The existing upper sleeve and
trim are a rigid group, the new gathered cuff is built from the wrist toward
the elbow. The grip is a posed hand, not a general-purpose finger rig.
"""

import math
from math import cos, sin, pi, radians, sqrt

import bpy
from mathutils import Matrix, Vector, Euler


V = Vector
T = Matrix.Translation
PIVOT = V((0, 1.3, 1.9))
SHOULDER = V((17.75, 1.2, -15.1))
ELBOW = V((22.5, 1.4, -41.7))
WRIST = ELBOW+V((0, 0, -25.1))
UPPER = (ELBOW-SHOULDER).length
FORE = (WRIST-ELBOW).length


def smooth(f, a, b):
    t = min(1., max(0., (f-a)/(b-a)))
    return t*t*(3-2*t)


def rotation(angles):
    return Euler(tuple(map(radians, angles)), 'XYZ').to_matrix().to_4x4()


def empty(name, col):
    o = bpy.data.objects.new(name, None)
    col.objects.link(o)
    o.empty_display_size = 1.
    return o


def sleeve(col, parent, hand):
    """Lathed fabric sections, with irregular gathered folds and inset welts."""
    def material(name):
        return bpy.data.materials['K07 / '+name]

    cloth = material('Ceramic / ripstop')
    knit = material('Graphite / base layer')
    seam = material('Sand / topstitch')
    tape = material('Bone / binding')
    carbon = material('Carbon / shoulder guard')
    skin = bpy.data.materials.new('Wrist | warm')
    skin.diffuse_color = (.75,.382,.268,1)
    bs = skin.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = skin.diffuse_color
    bs.inputs['Roughness'].default_value = .58

    def surface(name, mat, profile, folds=None, n=80, refine=1):
        vs, fs = [], []
        for i, (z, rx, ry) in enumerate(profile):
            for j in range(n):
                a = j*2*pi/n
                h = 0 if folds is None else folds(z,a)
                vs.append(((rx+h)*cos(a), (ry+h)*sin(a), z))
                if i:
                    b = (i-1)*n+j
                    c = (i-1)*n+(j+1)%n
                    fs.append((b,b+n,c+n,c))
        fs += [tuple(range(n)), tuple(reversed(range(len(vs)-n,len(vs))))]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vs,[],fs)
        mesh.materials.append(mat)
        mesh.polygons.foreach_set('use_smooth', [True]*len(fs))
        ob = bpy.data.objects.new('Sleeve.L | '+name,mesh)
        col.objects.link(ob)
        ob.parent = parent
        if refine:
            mod = ob.modifiers.new('Soft binding', 'SUBSURF')
            mod.levels = mod.render_levels = refine
        return ob

    # Both controls share an origin. Blend their frames through the exposed
    # wrist; a rigid tube otherwise cuts through the tilted glove strap.
    wrist = surface('Wrist', skin, [(.64,1.6,2.15),(-.44,1.79,2.42),(-1.09,1.86,2.44),
                    (-1.68,1.94,2.52),(-2.28,2.02,2.6),(-2.91,2.12,2.72),
                    (-3.54,2.18,2.8),(-4.33,2.23,2.85),(-5.14,2.28,2.9)])
    weights = wrist.vertex_groups.new(name='Glove blend')
    for v in wrist.data.vertices:
        weights.add([v.index],smooth(v.co.z,-3.68,-1.06),'REPLACE')
    hook = wrist.modifiers.new('Follow glove edge','HOOK')
    hook.object = hand
    hook.matrix_inverse = Matrix.Identity(4)
    hook.vertex_group = weights.name
    wrist.modifiers.move(1,0)
    surface('Rib knit', knit, [(-3.37,2.27,2.9),(-3.42,2.56,3.12),(-3.67,2.6,3.16),
                              (-5.35,2.74,3.22),(-7.71,2.93,3.59),(-8.14,2.88,3.54)],
            lambda z,a:.061*sin(a*46+.1*z), n=184)
    for z,rx,ry,mat in [(-3.37,2.62,3.18,carbon),(-6.92,2.97,3.57,carbon),
                        (-7.29,3.24,3.92,tape),(-7.54,3.54,4.14,seam)]:
        surface('Welt', mat, [(z+.08,rx-.21,ry-.21),(z+.045,rx,ry),(z-.11,rx,ry),
                               (z-.15,rx-.18,ry-.18)])

    def wrinkles(z, a):
        amt = min(1., max(0., (-z-7)*.47), max(0., (z+30)*.4))
        return amt*(.35*sin(2.04*z+2.55*cos(2*a+.18*z))+.29*cos(.92*z+3*a)
                    +.18*cos(9*a+.54*z)+.12*sin(2.86*z-4*a))

    profile = [(-7.22,3.04,3.61),(-7.4,3.38,4.05),(-7.62,3.84,4.37)]
    for i in range(66):
        t = i/65
        r = 4.1+1.67*(1-math.exp(-7*t))+.45*t
        profile.append((-7.81-18.7*t,r,r+.61))
    profile += [(-28.14,5.63,6.03),(-29.83,4.44,4.91),(-30.8,2.12,2.34),(-31,.5,.5)]
    surface('Gathered shell',cloth,profile,wrinkles)
    for a in (-1.71, .72):
        path = bpy.data.curves.new('Turned seam', 'CURVE')
        path.dimensions = '3D'
        path.bevel_depth = .047
        path.bevel_resolution = 2
        path.materials.append(seam)
        sp = path.splines.new('POLY')
        sp.points.add(len(profile)-1)
        for p,(z,rx,ry) in zip(sp.points,profile):
            h = wrinkles(z,a)+.021
            p.co = ((rx+h)*cos(a),(ry+h)*sin(a),z,1)
        ob = bpy.data.objects.new('Sleeve.L | Seam',path)
        col.objects.link(ob)
        ob.parent = parent


def make_rig(root, col):
    data = bpy.data.armatures.new('K07 | Listen')
    rig = bpy.data.objects.new('K07 | Performance',data)
    col.objects.link(rig)
    rig.parent = root
    rig.show_in_front = True
    data.display_type = 'STICK'
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,p,q,parent in [('Chest',(0,1.3,-32),PIVOT,None),
                            ('Head',PIVOT,(0,1.3,16),'Chest'),
                            ('Upper.L',SHOULDER,ELBOW,'Chest'),
                            ('Fore.L',ELBOW,WRIST,'Upper.L'),
                            ('Hand.L',WRIST,WRIST+V((0,0,16.9)),'Fore.L')]:
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = p,q
        if parent:
            bone.parent = data.edit_bones[parent]
            bone.use_connect = name != 'Upper.L'
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.select_set(False)
    return rig


def attach(ob, rig, bone_name, rest):
    # Bone parenting uses the tail, whereas matrix_local refers to the head.
    bone = rig.data.bones[bone_name]
    ob.parent = rig
    ob.parent_type = 'BONE'
    ob.parent_bone = bone_name
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = T((0,-bone.length,0)) @ bone.matrix_local.inverted() @ rest


def rig_transforms(f):
    """Return rest-to-pose transforms in armature space (centimetres)."""
    inhale = sin(2*pi*(f-22)/92)
    listen = smooth(f,24,54)
    lean = smooth(f,16,34)-smooth(f,70,100)
    chest = T((-.21*listen, -.43*lean-.12*inhale, .24*inhale+.46*listen))
    chest @= rotation((.37*inhale+lean,-1.23*listen,-2.5*listen))
    detect = smooth(f,10,19)
    settle = smooth(f,19,33)
    press = smooth(f,48,59)
    lift = smooth(f,72,101)
    relax = smooth(f,100,120)
    orient = (9.1-5.8*detect+3.1*settle-5.9*listen+1.4*press-16.7*lift+1.15*relax+.34*inhale,
              -1.32+1.89*detect+3.2*press-2.85*lift+.37*inhale,
              -21.8-6.7*detect+7.3*listen-6.2*lift-1.6*relax)
    head = T(PIVOT) @ rotation(orient) @ T(-PIVOT)
    radio = head @ T((8,-.4,9.4)) @ rotation((0,0,-15))
    # The tips stop in the local space of the earpiece, not at a fixed world
    # coordinate. As the actor looks up, wrist and elbow must follow along.
    palm = rotation((20,0,0)) @ rotation((0,-34,0))
    # The tangent to the curved fingertip lands just off the dial centre.
    goal = radio @ T((2.191,0,.03)) @ palm @ T((.8,0,-16.9))
    swing = smooth(f,18,56)
    arc = sin(pi*swing)
    wrist = V((22,-14,-56)).lerp(goal.translation,swing)
    wrist += V((5.1,-13.6,5.8))*arc
    wrist += V((.27,-.21,.04))*(smooth(f,46,52)-smooth(f,52,56))
    start = rotation((101,-11,-16)).to_quaternion()
    pose = start.slerp(goal.to_quaternion(),smooth(f,20,52)).to_matrix().to_4x4()
    # Two-sphere intersection, with the bend plane turning toward the camera
    # during the lift. The elbow pole follows the wrist but never flips sides.
    d = wrist-SHOULDER
    length = d.length
    assert abs(UPPER-FORE) < length < UPPER+FORE, (f,length)
    direction = d.normalized()
    pole = V((.34+.44*swing+.07*arc,0,0))+V((0,-d.z,d.y)).normalized()
    pole = (pole-direction*pole.dot(direction)).normalized()
    along = (UPPER**2-FORE**2+length**2)/(2*length)
    elbow = SHOULDER+direction*along+pole*sqrt(UPPER**2-along**2)
    upper_q = (ELBOW-SHOULDER).rotation_difference(elbow-SHOULDER)
    upper = T(SHOULDER) @ upper_q.to_matrix().to_4x4() @ T(-SHOULDER)
    z = (wrist-elbow).normalized()
    y = z.cross(V((1,0,0))).normalized()
    x = y.cross(z)
    # Fore.L points down (-Z) at rest, unlike the +Z-oriented cuff model.
    fore = T(wrist) @ Matrix((x,-y,-z)).transposed().to_4x4() @ T(-WRIST)
    hand = T(wrist) @ pose @ T(-WRIST)
    return {'Chest':chest, 'Head':chest@head, 'Upper.L':chest@upper,
            'Fore.L':chest@fore, 'Hand.L':chest@hand}


def animate(scene, col):
    from kestrel_glove import build
    root = scene.objects['K07 | centimetres to metres']
    body, head = scene.objects['K07 | chest'], scene.objects['K07 | head']
    rig = make_rig(root,col)
    attach(body,rig,'Chest',Matrix.Identity(4))
    attach(head,rig,'Head',Matrix.Identity(4))
    upper = empty('K07 | Sleeve.L',col)
    attach(upper,rig,'Upper.L',Matrix.Identity(4))
    for ob in list(body.children):
        if not any(x in ob.name for x in ('Wind shell / sleeve','Sleeve /','Transfer / bound border',
                                           'Squad / heat transfer')):
            continue
        if (ob.bound_box[0][0]+ob.bound_box[6][0])>0:
            ob.parent = upper
    assert len(upper.children)==18, [o.name for o in upper.children]
    lower = empty('K07 | Cuff.L',col)
    attach(lower,rig,'Fore.L',T(WRIST) @ rotation((180,0,0)))
    hand = empty('K07 | Press.L',col)
    attach(hand,rig,'Hand.L',T(WRIST))
    sleeve(col,lower,hand)
    build(hand,col)
    rig['Action'] = 'Rigid group bind | analytic two-bone solve baked at 24 fps | fixed grip'
    last = {}
    for f in range(scene.frame_start,scene.frame_end+1):
        transforms = rig_transforms(f)
        for name,delta in transforms.items():
            bone = rig.pose.bones[name]
            rest = bone.bone.matrix_local
            parent = transforms[bone.parent.name] if bone.parent else Matrix.Identity(4)
            basis = rest.inverted() @ parent.inverted() @ delta @ rest
            q = basis.to_quaternion()
            if name in last and q.dot(last[name]) < 0:
                q.negate()
            last[name] = q
            bone.rotation_mode = 'QUATERNION'
            bone.rotation_quaternion = q
            bone.keyframe_insert('rotation_quaternion', frame=f,group=name)
            if not bone.parent or not bone.bone.use_connect:
                bone.location = basis.translation
                bone.keyframe_insert('location',frame=f,group=name)
    return rig

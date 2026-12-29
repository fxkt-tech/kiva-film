"""KESTREL 07 left-ear field radio, in head-local centimetres (front = -Y)."""

from math import cos, radians, sin, tau

import bpy


def build(parent, collection):
    """Return the earpad pivot. The local +X axis points out of the earcup."""
    root = bpy.data.objects.new('K07 | Radio.L • pad pivot', None)
    collection.objects.link(root)
    root.parent = parent
    root.location = (8.0, -.4, 9.4)
    root.rotation_euler.z = radians(-15)
    root.empty_display_size = .6

    def finish(name, rgb, metal, rough, glow=0):
        mat = bpy.data.materials.new('Radio / ' + name)
        mat.diffuse_color = tuple(((v / 255 + .055) / 1.055) ** 2.4 for v in rgb) + (1,)
        p = mat.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value = mat.diffuse_color
        p.inputs['Metallic'].default_value = metal
        p.inputs['Roughness'].default_value = rough
        if glow:
            p.inputs['Emission Color'].default_value = mat.diffuse_color
            p.inputs['Emission Strength'].default_value = glow
        return mat

    pad = finish('Elastomer', (25, 26, 33), .02, .55)
    dark = finish('Seal', (12, 14, 20), .18, .41)
    casing = finish('Anodised graphite', (55, 60, 71), .68, .28)
    edge = finish('Burnished rim', (99, 108, 121), .85, .23)
    dial = finish('Ceramic touch surface', (47, 49, 58), .29, .38)
    orange = finish('Poppy enamel', (255, 112, 15), .22, .29, .28)
    led = finish('Amber return', (255, 155, 44), .08, .24, 3.1)

    def shell(name, profile, mat, *, axis=(0, 0), count=96, annular=False):
        # Turn a section about X. Listed from the inboard edge to the outer
        # face, then back along the bore for the open-centred bezels.
        points = [(x, axis[0] + r*cos(tau*j/count), axis[1] + r*sin(tau*j/count))
                  for x, r in profile for j in range(count)]
        faces = []
        for i in range(len(profile) if annular else len(profile)-1):
            a, b = i*count, ((i+1) % len(profile))*count
            for j in range(count):
                k = (j+1) % count
                faces.append((a+j, a+k, b+k, b+j))
        if not annular:
            faces.extend((tuple(reversed(range(count))), tuple(range(len(points)-count, len(points)))))
        mesh = bpy.data.meshes.new('Radio / ' + name)
        mesh.from_pydata(points, [], faces)
        mesh.materials.append(mat)
        for face in mesh.polygons:
            face.use_smooth = len(face.vertices) == 4
        ob = bpy.data.objects.new(mesh.name, mesh)
        collection.objects.link(ob)
        ob.parent = root
        return ob

    def ring(name, x, r, width, depth, mat):
        # A rounded rectangular trim section with a small polished lip.
        b = min(width, depth)*.23
        shell(name, [(x-depth, r-b), (x-depth+b, r), (x-b, r), (x, r-b),
                     (x, r-width+b), (x-b, r-width), (x-depth+b, r-width),
                     (x-depth, r-width+b)], mat, annular=True)

    shell('Memory pad', [(-.59, 2.22), (-.55, 2.51), (-.43, 2.71), (-.25, 2.83),
                         (.02, 2.88), (.27, 2.83), (.45, 2.72), (.53, 2.5),
                         (.49, 1.76), (.34, 1.54), (-.32, 1.5), (-.52, 1.77)], pad, annular=True)
    shell('Driver', [(.29, 2.51), (.4, 2.69), (.45, 2.74), (.62, 2.75), (.76, 2.69)], dark)
    ring('Rear seam', .59, 2.775, .07, .065, casing)
    shell('Die-cast housing', [(.66, 2.64), (.71, 2.8), (.8, 2.87), (1.0, 2.89),
                               (1.24, 2.83), (1.47, 2.73), (1.64, 2.59), (1.69, 2.49)], casing)
    ring('Body split', 1.025, 2.9, .06, .048, dark)
    ring('Turned edge', 1.515, 2.737, .09, .052, edge)
    shell('Face frame', [(1.52, 2.61), (1.61, 2.65), (1.74, 2.57),
                         (1.83, 2.46), (1.89, 2.32), (1.9, 2.21)], dark)
    ring('Enamel inlay', 1.953, 2.29, .262, .163, orange)
    ring('Glass light guide', 1.965, 2.08, .041, .063, led)
    ring('Seal lip', 1.978, 2.025, .078, .11, dark)
    shell('Push to listen', [(1.88, 1.94), (1.951, 1.978), (1.999, 1.921),
                              (2.024, 1.83), (2.068, 1.46), (2.106, .9),
                              (2.12, .4), (2.122, .16)], dial)
    ring('Centre detent', 2.135, .166, .04, .028, dark)
    shell('Status pin', [(2.12, .064), (2.143, .063), (2.156, .048)], led, count=24)

    # Three tiny recessed fasteners on the face frame and two tactile keys on
    # the forward rim. Round button axes are radial rather than axial.
    for angle in (30, 150, 270):
        pos = (2.405*cos(radians(angle)), 2.405*sin(radians(angle)))
        shell('Fastener', [(1.795, .069), (1.865, .062), (1.872, .052)], edge, axis=pos, count=16)
        shell('Hex drive', [(1.87, .036), (1.876, .035)], dark, axis=pos, count=6)
    for angle in (167, 181):
        for name, section, mat in [('Key gasket', [(2.77, .23), (2.917, .22), (2.935, .19)], dark),
                                   ('Key', [(2.92, .161), (2.976, .158), (2.998, .13)], casing)]:
            key = shell(name, section, mat, count=32)
            key.location.x = 1.19
            key.rotation_euler = (0, -radians(angle), tau/4)
    return root

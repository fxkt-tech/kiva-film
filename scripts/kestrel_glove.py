"""K07 left survey gauntlet. Rest pose in cm, in the wrist bone's space."""
from math import cos, sin, radians, tau, copysign, pi

import bpy
from mathutils import Vector


def build(parent, collection):
    """Construct the posed glove; return the index and middle contact meshes."""
    def material(name, color, rough, grain=0., metal=0.):
        mat = bpy.data.materials.new('G07 | ' + name)
        tree = mat.node_tree
        shader = tree.nodes.get('Principled BSDF')
        mat.diffuse_color = (*color, 1.)
        shader.inputs['Base Color'].default_value = mat.diffuse_color
        shader.inputs['Roughness'].default_value = rough
        shader.inputs['Metallic'].default_value = metal
        if grain:
            coord = tree.nodes.new('ShaderNodeTexCoord')
            tex = tree.nodes.new('ShaderNodeTexNoise')
            bump = tree.nodes.new('ShaderNodeBump')
            coord.location, tex.location, bump.location = (-890, 50), (-675, 50), (-400, 50)
            tex.inputs['Scale'].default_value = 15.
            tex.inputs['Detail'].default_value = 2.
            bump.inputs['Strength'].default_value = grain
            bump.inputs['Distance'].default_value = .018
            tree.links.new(coord.outputs['Object'], tex.inputs['Vector'])
            tree.links.new(tex.outputs['Fac'], bump.inputs['Height'])
            tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
        return mat

    hide = material('storm leather', (.030, .036, .050), .47, .24)
    mesh = material('air spacer', (.055, .066, .086), .71, .46)
    grip = material('micro suede grip', (.014, .016, .023), .64, .29)
    welt = material('rolled binding', (.012, .015, .023), .43)
    pad = material('flex guards', (.043, .048, .061), .35, .12, .14)
    thread = material('braid', (.104, .113, .137), .65)
    mark = material('tangerine', (.90, .154, .021), .42)

    def obj(name, verts, faces, mat):
        data = bpy.data.meshes.new('G07 | ' + name)
        data.from_pydata(verts, [], faces)
        data.materials.append(mat)
        data.polygons.foreach_set('use_smooth', [True] * len(faces))
        data.update()
        ob = bpy.data.objects.new('Glove | ' + name, data)
        collection.objects.link(ob)
        ob.parent = parent
        return ob

    def smooth(rows, steps=4):
        # Interpolating splines preserve both specified contact vertices.
        values = [rows[0], *rows, rows[-1]]
        for i in range(len(rows)-1):
            for k in range(steps):
                t = k / steps
                yield tuple(b + .5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a)))
                            for a,b,c,d in zip(*values[i:i+4]))
        yield rows[-1]

    def surface(name, grid, mat, closed=True):
        width = len(grid[0])
        last = width * (len(grid)-1)
        faces = [(i+j, i+(j+1)%width, i+width+(j+1)%width, i+width+j)
                 for i in range(0, last, width) for j in range(width if closed else width-1)]
        if closed:
            faces.extend((tuple(reversed(range(width))), tuple(range(last, last+width))))
        return obj(name, [p for row in grid for p in row], faces, mat)

    def tube(name, paths, radius, mat, n=6):
        vertices, faces = [], []
        for path in paths:
            ref = Vector((0,0,1))
            points = [Vector(p) for p in path]
            for i, p in enumerate(points):
                tangent = (points[min(i+1, len(points)-1)] - points[max(i-1, 0)]).normalized()
                if abs(tangent.dot(ref)) > .999:
                    ref = tangent.orthogonal()
                side = tangent.cross(ref).normalized()
                ref = side.cross(tangent)
                base = len(vertices)
                vertices.extend(p+radius*(ref*cos(k*tau/n)+side*sin(k*tau/n)) for k in range(n))
                if i:
                    faces.extend((base-n+k,base-n+(k+1)%n,base+(k+1)%n,base+k) for k in range(n))
        obj(name, vertices, faces, mat)

    def point(row, angle, power=1., offset=0.):
        # Cross-section rotates as the finger flexes towards the palm.
        x,y,z,rx,ry,flex = row[:6]
        f = radians(flex)
        a, b = cos(angle), sin(angle)
        u = (rx+offset)*copysign(abs(a)**power, a)
        v = (ry+offset)*copysign(abs(b)**power, b)
        return Vector((x+u*cos(f), y+v, z+u*sin(f)))

    def shell(name, rows, mat, power=.86, sides=32):
        return surface(name, [[point(r, j*tau/sides, power) for j in range(sides)] for r in rows], mat)

    # The outer metacarpals curl inwards first; a shallow crown shapes the dorsum.
    palm = list(smooth([(0,0,-1.,1.85,2.52,0), (0,0,.7,1.79,2.51,0),
                        (.01,-.05,1.64,1.81,2.56,0), (-.04,-.06,2.06,1.72,2.61,0),
                        (-.02,0,2.43,1.79,2.71,0), (-.02,0,2.78,1.74,2.8,0),
                        (-.03,.08,4.83,1.72,3.23,0), (.03,.09,6.6,1.65,3.49,0),
                        (.1,.09,7.88,1.56,3.52,0), (.19,.13,8.75,1.42,3.42,0),
                        (.29,.33,9.24,1.13,3.02,0), (.35,.56,9.56,.68,2.54,0),
                        (.39,.57,9.68,.22,1.82,0)]))
    shell('palm', palm, hide, .76, 48)
    tube('side joins', [[point(r, a, .76) for r in palm[6:40]] for a in (-1.18,1.18)], .036, welt)

    # A shaped, bound mesh insert with a bias-cut woven face.
    panel = []
    for i,r in enumerate(palm[18:35]):
        width = [.54,.68,.77,.80,.83,.85,.86,.86,.85,.84,.83,.81,.78,.74,.68,.58,.43][i]
        panel.append([point(r, width*(j/24-1), .76, .058) for j in range(49)])
    surface('breathable yoke', panel, mesh, False)
    outline = [*panel[0], *[r[-1] for r in panel[1:]], *panel[-1][-2::-1], *[r[0] for r in panel[-2::-1]]]
    tube('yoke binding', [outline], .091, welt, 8)
    tube('yoke lockstitch', [[p+Vector((.084,0,0)) for p in outline[i:i+2]] for i in range(0,len(outline)-1,2)], .017, thread)
    bias = []
    for direction in (1,-1):
        for start in range(-32,81,3):
            run = [r[start+direction*2*i] for i,r in enumerate(panel) if 0 <= start+direction*2*i <=48]
            if len(run)>1:
                bias.append(run)
    tube('bias weave', bias, .016, grip, 5)

    cuff = list(smooth([(0,0,-1.2,1.94,2.61,0),(0,0,-1.12,2.11,2.81,0),
                       (0,0,-.93,2.14,2.84,0),(0,0,.88,2.06,2.78,0),
                       (0,0,1.11,2.07,2.78,0),(0,0,1.19,1.91,2.62,0)]))
    shell('wrist strap', cuff, mesh, .89, 48)
    tube('strap binding', [[point(cuff[i],j*tau/64,.89) for j in range(65)] for i in (5,15)], .094, welt, 8)
    tab = [[point(r, -1.61+j*.052, .89, .078) for j in range(39)] for r in cuff[6:15]]
    surface('fastening tab', tab, hide, False)
    tube('tab piping', [[r[-1] for r in tab],tab[0],tab[-1]], .06, welt)
    tube('location bars', [[r[j+i//4] for i,r in enumerate(tab[2:7])] for j in (20,24)], .060, mark, 8)

    def finger(name, keys, joints):
        rows = list(smooth(keys))
        if name in {'index', 'middle'}:
            # Keep the interpolant just inside the tangent plane either side of the pad.
            rows = [(x, y, z, min(rx, x + .8 - .23*(z-16.9)**2) if 16.65 < z < 17.12 else rx, ry, f)
                    for x, y, z, rx, ry, f in rows]
        ob = shell(name, rows, hide, .88)
        ob.data.materials.append(grip)
        for poly in ob.data.polygons[:-2]:
            if 10 <= poly.index%32 < 22:
                poly.material_index = 1
        tube(name+' seams', [[point(r, a,.88,.008) for r in rows[3:-3]] for a in (-1.16,1.16)], .027, welt)
        tube(name+' topstitch', [[point(r,a,.88,.017) for r in rows[k:k+2]]
             for a in (-1.04,1.04) for k in range(6,len(rows)-5,2)], .013, thread, 5)
        # Each guard narrows and sinks back into the leather on all four sides.
        for k, span, bulge in joints:
            guard = []
            for i in range(-span,span+1):
                row = rows[k*4+i]
                w = .91*(1-.46*(i/span)**4)
                guard.append([point(row,w*j/12,.88,bulge*(1-(i/span)**2)*(1-(j/12)**4)-.01)
                              for j in range(-12,13)])
            surface(name+' guard',guard,pad,False)
            tube(name+' flex lines', [[point(rows[k*4+span+delta], j*.067,.88,.009) for j in range(-12,13)]
                                       for delta in (1,3)], .023, grip)
        return ob

    def extended(name, sign):
        y = .84*sign
        return finger(name, [(.62,1.44+y,7.97,1.,.96,0),(.72,1.42+y,8.66,.983,.91,0),
                         (.78,1.35+y,9.33,.96,.885,0),(.79,1.23+y,9.96,.862,.831,0),
                         (.73,.93+y,11.31,.815,.782,0),(.61,.71+y,12.12,.789,.769,0),
                         (.55,.58+y,12.59,.841,.792,0),(.48,.46+y,12.98,.792,.744,0),
                         (.35,.22+y,14.01,.724,.709,0),(.27,.105+y,14.69,.728,.709,0),
                         (.225,.05+y,15.03,.743,.712,0),(.136,.008+y,15.48,.698,.698,0),
                         (.056,y,16.18,.732,.713,0),(.016,y,16.62,.779,.69,0),(0.,y,16.9,.8,.655,0),
                         (.005,y,17.22,.69,.553,0),(.032,y,17.47,.47,.377,0),
                         (.043,y,17.60,.207,.175,0),(.042,y,17.63,.045,.045,0)],
                       [(2,6,.17),(6,5,.078),(10,4,.063)])

    index, middle = extended('index',1), extended('middle',-1)
    finger('ring',[(.49,-1.,7.82,.964,.896,0),(.58,-1.12,8.42,.97,.882,8),
                   (.5,-1.20,9.09,.935,.871,32),(.03,-1.32,9.69,.856,.799,53),
                   (-.79,-1.46,10.22,.798,.777,61),(-1.73,-1.51,10.67,.75,.73,70),
                   (-2.32,-1.49,10.75,.789,.722,93),(-2.87,-1.44,10.54,.706,.68,126),
                   (-3.29,-1.36,9.84,.671,.656,154),(-3.52,-1.27,9.19,.686,.651,168),
                   (-3.55,-1.22,8.68,.623,.639,187),(-3.36,-1.17,7.94,.634,.62,200),
                   (-3.13,-1.1,7.49,.511,.51,209),(-2.94,-1.03,7.29,.21,.23,214),
                   (-2.88,-1.,7.24,.05,.05,214)],[(2,6,.164),(6,5,.099),(9,4,.048)])
    finger('little',[(.27,-2.46,7.34,.83,.78,0),(.31,-2.55,7.98,.85,.794,13),
                    (.19,-2.69,8.65,.871,.791,36),(-.31,-2.78,9.12,.765,.734,60),
                    (-1.13,-2.83,9.5,.715,.702,72),(-1.91,-2.89,9.71,.679,.675,83),
                    (-2.36,-2.88,9.62,.70,.661,110),(-2.77,-2.81,9.23,.631,.622,146),
                    (-3.,-2.74,8.56,.578,.581,168),(-3.04,-2.66,8.06,.599,.598,189),
                    (-2.91,-2.61,7.66,.542,.558,205),(-2.58,-2.55,7.15,.565,.549,219),
                    (-2.32,-2.51,6.88,.432,.414,229),(-2.09,-2.48,6.76,.18,.17,236),
                    (-2.,-2.47,6.71,.04,.04,236)],[(2,6,.149),(6,5,.082),(9,4,.046)])

    # Rotating the thumb's section about its stride keeps the pad opposed to the fingers.
    rows = list(smooth([(-.51,1.63,2.92,.96,1.13),(-.92,1.94,4.03,1.27,1.45),
                        (-1.41,2.33,5.53,1.28,1.27),(-2.04,2.54,6.34,1.04,1.069),
                        (-2.67,2.57,7.04,.982,.966),(-3.22,2.32,7.82,.91,.908),
                        (-3.63,1.83,8.38,.872,.856),(-3.81,1.44,8.63,.91,.838),
                        (-3.84,.92,8.78,.818,.781),(-3.77,.35,8.84,.806,.754),
                        (-3.71,.015,8.82,.637,.583),(-3.64,-.231,8.78,.39,.357),
                        (-3.59,-.309,8.76,.062,.052)]))
    thumb = []
    for i,r in enumerate(rows):
        axis = (Vector(rows[min(i+1,len(rows)-1)][:3])-Vector(rows[max(i-1,0)][:3])).normalized()
        a = axis.cross(Vector((1,0,0))).normalized()
        b = axis.cross(a)
        thumb.append([Vector(r[:3])+r[3]*cos(tau*j/32)*a+r[4]*sin(tau*j/32)*b for j in range(32)])
    surface('thumb', thumb, hide)
    tube('thumb welt', [[r[j] for r in thumb[6:-4]] for j in (2,18)], .033, welt)
    return index, middle

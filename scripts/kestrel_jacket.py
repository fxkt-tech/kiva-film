"""KESTREL 07 / survey shell. Coordinates in centimetres, chin at the origin.

The cutting patterns below share a surface evaluator with the seam paths,
printed transfers, teeth and bound hems. d is drop from chin; a = 0 faces -Y.
"""

from math import asin, cos, exp, pi, sin

import bpy
from mathutils import Vector


def _sample(rows, d):
    """Cubic section interpolation, with nonuniform spacing at tight folds."""
    i = 0
    while i < len(rows) - 2 and rows[i+1][0] < d:
        i += 1
    a, b = rows[max(0, i-1)], rows[i]
    c, e = rows[i+1], rows[min(i+2, len(rows)-1)]
    w = c[0] - b[0]
    u = min(1., max(0., (d-b[0])/w))
    return tuple(b[j] + (c[j]-b[j])*u*u*(3-2*u)
                 + w*u*(1-u)*((1-u)*(c[j]-a[j])/(c[0]-a[0])
                              - u*(e[j]-b[j])/(e[0]-b[0]))
                 for j in range(1, len(b)))


def _material(label, color, rough=.61, metal=0, cloth=0):
    mat = bpy.data.materials.new('K07 / '+label)
    c = tuple((int(color[i:i+2], 16)/255.)**2.2 for i in (0, 2, 4)) + (1.,)
    mat.diffuse_color = c
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    bs = nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = c
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = rough
    if cloth:
        bs.inputs['Sheen Weight'].default_value = .10 if cloth > 0 else .045
        tex = nodes.new('ShaderNodeTexCoord')
        noise = nodes.new('ShaderNodeTexNoise')
        bump = nodes.new('ShaderNodeBump')
        ramp = nodes.new('ShaderNodeValToRGB')
        tex.location, noise.location = (-1050, 80), (-830, 80)
        bump.location, ramp.location = (-470, -260), (-490, 180)
        noise.inputs['Scale'].default_value = abs(cloth)
        noise.inputs['Detail'].default_value = 1.7
        bump.inputs['Strength'].default_value = .22
        bump.inputs['Distance'].default_value = .012
        ramp.color_ramp.elements[0].color = tuple(v*.72 for v in c[:3])+(1.,)
        ramp.color_ramp.elements[1].color = tuple(v*1.22 for v in c[:3])+(1.,)
        link(tex.outputs['Object'], noise.inputs['Vector'])
        link(noise.outputs['Fac'], bump.inputs['Height'])
        link(noise.outputs['Fac'], ramp.inputs['Fac'])
        link(bump.outputs[0], bs.inputs['Normal'])
        link(ramp.outputs[0], bs.inputs['Base Color'])
    return mat


def build(parent, collection):
    """Create the shell, compression layer and survey harness below parent."""
    chalk = _material('Ceramic / ripstop', 'DED7CA', cloth=9)
    tape = _material('Bone / binding', 'F3E9DA', cloth=11)
    seam = _material('Sand / topstitch', '938778')
    lining = _material('Signal / storm lining', 'F96B13', cloth=-12)
    orange = _material('Signal / heat transfer', 'FF6C09', .36)
    charcoal = _material('Carbon / shoulder guard', '373841', cloth=-8)
    black = _material('Ink / transfer', '222126', .52)
    jersey = _material('Graphite / base layer', '32333D', cloth=-15)
    web = _material('Harness / woven', '29282D', cloth=-8)
    rubber = _material('Seal / rubber', '18181D', .53)
    alloy = _material('Slider / smoked alloy', '77777D', .32, .78)

    def obj(name, data, mat):
        ob = bpy.data.objects.new('07 | '+name, data)
        collection.objects.link(ob)
        ob.parent = parent
        data.materials.append(mat)
        return ob

    def mesh(name, vs, fs, mat, smooth=True, thick=0., bevel=0.):
        data = bpy.data.meshes.new(name)
        data.from_pydata(vs, [], fs)
        data.update()
        if smooth:
            data.polygons.foreach_set('use_smooth', [True]*len(fs))
        ob = obj(name, data, mat)
        if thick:
            mod = ob.modifiers.new('Backing', 'SOLIDIFY')
            mod.thickness, mod.offset = thick, -1
        if bevel:
            mod = ob.modifiers.new('Radiused edges', 'BEVEL')
            mod.width, mod.segments = bevel, 3
            mod.harden_normals = True
        return ob

    def sheet(name, mat, fn, n, m, flip=False, closed=False, **kw):
        stride = n if closed else n+1
        vs = [fn(i/n, j/m) for j in range(m+1) for i in range(stride)]
        fs = []
        for j in range(m):
            for i in range(n):
                k, l = j*stride+i, j*stride+(i+1)%stride
                f = (k, k+stride, l+stride, l)
                fs.append(f[::-1] if flip else f)
        return mesh(name, vs, fs, mat, **kw)

    def welt(name, mat, coords, r, loop=False):
        crv = bpy.data.curves.new(name, 'CURVE')
        crv.dimensions = '3D'
        crv.bevel_resolution, crv.bevel_depth = 1, r
        crv.use_fill_caps = True
        path = crv.splines.new('POLY')
        path.points.add(len(coords)-1)
        for p, xyz in zip(path.points, coords):
            p.co = (*xyz, 1.)
        path.use_cyclic_u = loop
        return obj(name, crv, mat)

    def line(name, mat, fn, r, samples=80):
        return welt(name, mat, [fn(i/samples) for i in range(samples+1)], r)

    def blocks(name, mat, specs, bevel=0.):
        vs, fs = [], []
        for center, x, y, z in specs:
            k = len(vs)
            for c in (-1, 1):
                for a, b in ((-1,-1), (1,-1), (1,1), (-1,1)):
                    vs.append(Vector(center)+(Vector(x)*a+Vector(y)*b+Vector(z)*c)*.5)
            fs += [tuple(k+i for i in f) for f in ((3,2,1,0), (4,5,6,7), (0,1,5,4),
                                                   (1,2,6,5), (2,3,7,6), (3,0,4,7))]
        return mesh(name, vs, fs, mat, False, bevel=bevel)

    def box(name, mat, center, size, bevel=0.):
        x, y, z = size
        return blocks(name, mat, [(center, (x,0,0), (0,y,0), (0,0,z))], bevel)

    # d, half-width, depth radius, centre y. Thicker knit at the neck band.
    knit = [(2.8,4.78,4.85,1.), (3.15,4.81,4.91,1.), (5.8,4.95,5.15,1.),
            (7.4,5.7,5.58,1.), (8.5,6.6,6.,1.), (10,11,6.6,1.), (13,15,7.8,1),
            (17,15.9,8.64,.8), (20,14.9,9.3,.16), (25,14.7,10.05,-.56),
            (30,14.45,9.6,-.4), (34,13.8,8.8,.24), (43,11.9,8.05,.5)]

    def inner(a, d, h=0):
        x, y, yc = _sample(knit, d)
        h += .125*sin(d*3.4+sin(a*3.5)*2)*exp(-((d-8)/1.65)**2)
        h += .115*cos(d*2+a*3)*exp(-((d-36)/3)**2)
        return ((x+h)*sin(a), yc-(y+h)*cos(a), -d)

    sheet('High neck / compression jersey', jersey,
          lambda u,v: inner(u*2*pi, 2.8+40.2*v), 84, 106, closed=True, thick=.19)
    for d, r in ((2.83,.085), (3.55,.038), (8.4,.052)):
        line('Lockstitch / neckline', black, lambda u: inner(u*2*pi,d,.022), r, 100)
    line('Base layer / placket', black, lambda u: inner(0,2.85+40*u,.04), .07, 130)
    box('Throat tab', rubber, (0,-3.98,-3.58), (.36,.18,.98), .06)
    box('Throat tab / notch', alloy, (0,-4.08,-3.64), (.17,.05,.18), .02)

    # d, half-width, depth radius, centre y, half opening. Continuous front
    # edge from the flared storm collar into the open waist-length shell.
    body = [(.35,11.4,11.5,.75,8.12), (1.2,11.25,11.33,.75,7.71),
            (4.4,10.1,10.3,1.,6.38), (6.85,9.53,9.8,1.05,5.49),
            (8.,9.94,9.53,1.05,4.97), (8.7,11.75,9.05,1.,4.75),
            (9.55,14.7,9.,1.05,4.6), (10.72,17.35,9.06,1.15,4.4),
            (13.7,18.3,9.37,.96,4.24), (17.,17.65,9.93,.74,4.1),
            (21.,16.8,10.67,.04,4.36), (25.8,16.3,11.38,-.55,4.65),
            (29.,15.93,11.12,-.57,4.8), (34.,15.35,10.1,-.28,5.02),
            (37.25,15.46,9.74,.22,5.68)]

    def edge(d):
        x, _, _, gap = _sample(body, d)
        return asin(gap/x)

    def shell(a, d, h=0):
        x, y, yc, gap = _sample(body, d)
        b = abs(a)
        # The collar breaks into a diagonal fold at the nape, the lower shell
        # has longer vertical tension folds running away from the seam.
        high = exp(-((d-5.8)/3.2)**2)
        h += (.37*sin(d*1.25 - 4.6*b + .18*sin(a)) + .13*cos(8*a + d*.86))*high
        side = min(1.,max(0.,(d-10)*.22))*min(1.,max(0.,(b-.35)*1.6))
        h += side*(.21*sin(a*12+d*.44)+.25*sin(a*8-d*.18)+.115*cos(15*a-d*.53))
        h += side*.28*sin(1.47*d+3.1*a)*exp(-((d-32)/3.8)**2)
        z = -d-3.37*exp(-((d-.35)/4.)**2)*max(0.,cos(a))**2
        z += 1.15*max(0.,(d-31)/6.25)**2*cos(a)
        return ((x+h)*sin(a), yc-(y+h)*cos(a), z)

    def pattern(u,d,h=0):
        t = edge(d)
        a = t+u*2*(pi-t)
        return shell(a if a < pi else a-2*pi, d, h)

    # Assign lining to the reverse of the same cloth, rather than a second
    # shell which could peek through at the tight creases beside the zip.
    coat = sheet('Field shell / open front', chalk, lambda u,v: pattern(u,.35+36.9*v),
                 126, 128, thick=.257)
    coat.data.materials.append(lining)
    coat.data.materials.append(chalk)
    for face in coat.data.polygons:
        if face.center.z < -10.52:
            face.material_index = 2
    coat.modifiers['Backing'].material_offset = 1
    line('Collar / welt', tape, lambda u: pattern(u,.375,-.113), .159, 174)
    line('Collar / inner lip', orange, lambda u: pattern(u,.45,-.27), .071, 174)
    for d, r in ((.9,.027), (7.95,.055), (8.25,.04), (33.95,.042), (37.2,.083)):
        line('Felled seam / horizontal', seam, lambda u: pattern(u,d,.014), r, 164)
    for d in (.87, 7.84):
        line('Liner / lockstitch', orange, lambda u: pattern(u,d,-.30), .032, 164)

    for s in (-1, 1):
        def zipline(d, t=0., h=0.):
            x, y, _, _ = _sample(body,d)
            return Vector(shell(s*(edge(d)+t/((x+y)*.5)),d,h))

        line('Front / edge binding', tape,lambda u: zipline(.37+36.85*u,0,-.06), .148, 146)
        sheet('Reverse coil / zipper tape', rubber,
              lambda u,v: zipline(.47+36.63*v,.18+.66*u,.072),6,156,flip=s<0,thick=.09)
        line('Placket / topstitch', seam,lambda u: zipline(.55+36.58*u,1.15,.048), .035, 154)
        teeth = []
        for i in range(123):
            d = .66+i*.294
            z = (zipline(d-.07,.44)-zipline(d+.07,.44)).normalized()
            x = (zipline(d,.54)-zipline(d,.34)).normalized()*s
            y = z.cross(x).normalized()
            teeth.append((zipline(d,.436,.154),x*.338,y*.14,z*.157))
        blocks('Reverse coil / teeth', alloy, teeth, .026)
        line('Collar / side seam', seam, lambda u:shell(s*1.97,.45+7.5*u,.02),.032)
        line('Princess seam', seam, lambda u:shell(s*(.636+.176*sin(u*pi)),
                                                     10.77+26.38*u,.022), .034)
        line('Back / saddle seam', seam, lambda u:shell(s*(2.15+.52*u),
                                                        11.+9.2*u,.025), .037)
        line('Back / yoke', seam, lambda u:shell(s*(1.94+1.12*u),
                                                20.2-.89*u,.025), .042)
        # Carbon shoulder panels are inset at the high point of each shoulder.
        def guard(u,v,h=.07):
            return shell(s*(1.09+u*.88), 8.29+5.25*v+.56*sin(u*pi)*v, h)
        sheet('Shoulder / abrasion panel',charcoal,guard,24,28,flip=s<0,thick=.102)
        for i in (.055,.945):
            line('Shoulder / saddle stitch', black,lambda u:guard(i,u,.09),.043)
        def inset(u,v,h=.058):
            a = .45+u*.93
            return shell(s*a,14.+7.*u**1.9+(1.12+u*2.)*v,h)
        sheet('Underarm / contrast inset',charcoal,inset,52,10,flip=s<0,thick=.072)
        for i in (0.,1.):
            line('Inset / edge', black,lambda u:inset(u,i,.062),.041)

    # Raglan sleeves: crown flows into gathered elbow. Lettering is geometry,
    # not a font or decal, so the two sides can read in their own direction.
    arm = [(10.45,15.1,1.,.51,1.85),(11.42,16.3,1.,3.16,4.74),
           (13.7,17.5,1.1,4.45,6.44),(16.,18.,1.22,5.06,7.01),
           (22.,19.21,1.3,5.57,7.25),(28.,20.5,1.55,5.84,7.35),
           (32.,21.55,2.,6.15,7.48),(35.2,22.,2.3,6.37,7.52),
           (37.,22.3,2.45,5.77,7.02),(39.,22.48,2.3,6.14,7.03),
           (41.,22.4,1.86,5.48,6.73),(43,22.58,1.34,6.02,6.98)]
    for s in (-1,1):
        def sleeve(a,d,h=0.):
            xc,yc,x,y = _sample(arm,d)
            h += min(1.,(d-10.45)*.13)*(.152*sin(5*a+.28*d)+.112*cos(8*a-.34*d+.43*s))
            h += exp(-((d-37)/5.7)**2)*(.61*sin(d*1.73+3.*a+s)+.23*sin(d*2.7-a))
            return (s*(xc+(x+h)*sin(a)),yc-(y+h)*cos(a),-d)

        sheet('Wind shell / sleeve',chalk,lambda u,v:sleeve(2*pi*u,10.45+32.55*v),
              68,102,flip=s<0,closed=True,thick=.17)
        for a in (.06,2.19):
            line('Sleeve / piping',seam,lambda u:sleeve(a,11.03+31.8*u,.014),.034,122)
        for d in (15.83,28.27):
            line('Transfer / bound border',seam,lambda u:sleeve(.06+2.13*u,d+.6*cos(3*u),.025),.029)
        sheet('Sleeve / racing stripe',charcoal,
              lambda u,v:sleeve(-1.22+1.29*u,19.5+8.8*u+3.3*v,.064),48,12,flip=s<0,thick=.073)

        def badge(u,v):
            return sleeve(.89+s*((u-3.1)*.172+.073-.028*v),17.86+v,.047)

        def ink(coords,mat=black):
            p,q,r,t=coords
            sheet('Squad / heat transfer',mat,
                  lambda u,v:badge(*[(p[j]*(1-u)+q[j]*u)*(1-v)+(t[j]*(1-u)+r[j]*u)*v
                                     for j in range(2)]), 9,10,flip=s<0)
        # Square-cut stencil with chamfered corners.
        outer=[(.46,0),(2.34,0),(2.8,.46),(2.8,4.52),(2.34,4.98),(.46,4.98),(0,4.52),(0,.46)]
        hole=[(1.09,1),(1.71,1),(1.82,1.11),(1.82,3.87),(1.71,3.98),(1.09,3.98),(.98,3.87),(.98,1.11)]
        for j in range(8):
            ink((outer[j-1],outer[j],hole[j],hole[j-1]))
        ink(((3.32,0),(6.21,0),(6.21,1.03),(3.32,1.03)))
        ink(((5.07,1.03),(6.21,1.03),(4.85,4.98),(3.65,4.98)))
        for x in (.47,2.63):
            ink(((x,6.04),(x+1.13,6.04),(x+1.13,9.61),(x,9.61)),orange)

    def pocket(d, t=0., h=0.):
        x, y, _, _ = _sample(body,d)
        return Vector(shell(edge(d)+(1.87+t)/((x+y)*.5),d,h))

    sheet('Cargo / seam tape',charcoal,lambda u,v:pocket(12.1+19.7*v,.64*(u-.5),.05),
          4,68,thick=.065)
    line('Cargo / pocket zipper',rubber,lambda v:pocket(12.12+19.62*v,0,.094),.115)
    line('Cargo / stitching',seam,lambda v:pocket(12.13+19.6*v,.55,.031),.038)
    center = pocket(13.,0.,.26)
    x = (pocket(13.,.32)-pocket(13.,-.32)).normalized()
    z = (pocket(12.7)-pocket(13.3)).normalized()
    y = z.cross(x)
    blocks('Cargo / slider', alloy, [(center,x*.65,y*.37,z*1.17)],.108)
    blocks('Cargo / pull', rubber, [(center-z*.88-y*.23,x*.37,y*.22,z*1.79)],.079)
    blocks('Cargo / pull insert', orange, [(center-z*1.25-y*.34,x*.19,y*.04,z*.63)],.016)

    # One uninterrupted length of webbing, from the rear radio over the
    # right clavicle to the left hip. Last 3 values are the transverse grain.
    path = [(0,-4.71,11.3,-17.8,.78,.26,.59),
            (1,-7.2,10.38,-14.,.83,.24,.49),
            (2,-10.07,8.52,-10.95,.89,.34,.31),
            (3,-11.85,5.63,-9.12,.91,.27,.25),
            (4,-12.47,1.1,-8.46,.97,0.,.26),
            (5,-12.39,-2.76,-8.73,.94,-.21,.23),
            (6,-10.57,-6.81,-11.79,.88,-.33,.33),
            (7,-7.46,-8.83,-16.37,.82,-.37,.44),
            (8,-4.1,-10.68,-20.56,.80,-.4,.48),
            (9,-.74,-11.72,-24.83,.81,-.085,.6),
            (10,2.61,-11.93,-29.22,.81,-.02,.58),
            (11,5.77,-11.33,-33.5,.82,.03,.57),
            (12,9.38,-9.02,-38.1,.76,.35,.52),
            (13,13.7,-5.43,-41.42,.66,.5,.56),
            (14,14.18,.06,-41.65,.17,.13,.98)]

    def ribbon(t,u=0,h=0):
        row = _sample(path,t)
        p = Vector(row[:3])+Vector(row[3:]).normalized()*u
        # Conform to the padded shell; bridge the open placket instead of
        # dropping into it. Raised relief is in local fabric-normal space.
        d = -p.z
        if 9.0 < d < 37.25:
            x,y,yc,_ = _sample(body,d)
            a = asin(max(-.999,min(.999,p.x/x)))
            if t < 4:
                contact = shell(-pi-a,d,.38)
                p.y = max(p.y, contact[1])
            elif t > 5:
                contact = shell(a,d,.42)
                p.y = min(p.y, contact[1])
        if h:
            tangent = Vector(_sample(path,t+.01)[:3])-Vector(_sample(path,t-.01)[:3])
            p += tangent.cross(Vector(row[3:])).normalized()*h
        return p

    sheet('S07 / woven sling',web,lambda u,v:ribbon(14*v,3.05*(u-.5)),
          14,196,thick=.21,bevel=.047)
    for i in (-1,1):
        line('Sling / edge cord',rubber,lambda v:ribbon(14*v,1.42*i,.026),.043,214)
        line('Sling / thread',charcoal,lambda v:ribbon(14*v,1.28*i,.026),.022,214)

    def adjuster(t):
        # In-plane axes follow the strap, including foreshortening at the shoulder.
        axis = (ribbon(t,1.5)-ribbon(t,-1.5)).normalized()
        up = (ribbon(t-.15)-ribbon(t+.15)).normalized()
        depth = up.cross(axis).normalized()
        up = axis.cross(depth)
        center = ribbon(t)-depth*.29
        specs = []
        for s in (-1,1):
            specs.append((center+axis*1.733*s,axis*.35,depth*.53,up*3.23))
            specs.append((center+up*1.45*s,axis*3.37,depth*.53,up*.34))
        specs.append((center,axis*3.4,depth*.43,up*.36))
        blocks('S07 / ladder lock',alloy,specs,.115)
        blocks('S07 / return web',web,[(center-depth*.142-up*.45,axis*2.88,
                                         depth*.38,up*1.08)],.124)
        blocks('S07 / index ticks',orange,[(center+up*1.457-depth*.275+axis*(.72+j*.23),
                                               axis*.11,depth*.023,up*.17) for j in range(3)])
    adjuster(7.23)
    adjuster(11.36)

    for t in (6.28, 8.84, 11.99):
        sheet('Sling / stitched stay',charcoal,lambda u,v:ribbon(t+.56*(v-.5),
                                                              3.16*(u-.5),.115),
              12,12,thick=.14,bevel=.032)
        for s in (-1,1):
            line('Stay / bartack',web,lambda u:ribbon(t+.465*(u-.5),
                                                     s*2.72*(u-.5),.14),.029,17)

    # Rear power-and-comms module. No dependency on the separate S07 prop.
    box('Link / rubber cradle', rubber,(0,11.03,-19.47),(11.82,3.35,12.55),.81)
    box('Link / outer bumper',charcoal,(0,12.43,-19.43),(11.23,2.23,12.01),.68)
    box('Link / service seam',rubber,(0,13.55,-19.43),(9.42,.22,10.57),.11)
    box('Link / access panel',web,(0,13.71,-19.43),(8.96,.28,10.15),.13)
    box('Link / battery recess',rubber,(0,13.94,-16.32),(5.5,.34,1.14),.156)
    box('Link / battery gauge',orange,(0,14.126,-16.32),(3.45,.078,.405),.037)
    for s in (-1,1):
        for d in (15.24,23.54):
            box('Link / captive bolt',alloy,(3.7*s,13.95,-d),(.55,.21,.56),.097)
            box('Link / drive',rubber,(3.7*s,14.06,-d),(.271,.035,.086),.012)
        for j in range(5):
            box('Link / exhaust',rubber,(5.62*s,12.4,-18.04-.62*j),(.14,1.52,.31),.057)
    for j in range(5):
        box('Link / grille',rubber,(0,13.895,-21.54-.37*j),(5.43,.13,.169),.056)

    def tail(u,v):
        d = 23.4+19.6*v
        x = 2.8+10.48*v+(u-.5)*3.42
        if d<37.25:
            r = _sample(body,d)[0]
            return shell(pi-asin(x/r),d,.38)
        r = _sample(body,37.25)[0]
        pt = shell(pi-asin((10.21+(u-.5)*3.42)/r),37.25,.38)
        t = (d-37.25)/5.75
        end = ribbon(14.,(u-.5)*3.05)
        return Vector(pt).lerp(end,t)+Vector((1.37,.74,-.69))*sin(pi*t)
    sheet('Link / diagonal anchor',web,tail,12,64,flip=True,thick=.22,bevel=.054)
    for u in (.06,.94):
        line('Link / edge cord',rubber,lambda v:tail(u,v),.048)

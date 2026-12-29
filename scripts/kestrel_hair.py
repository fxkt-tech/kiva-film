"""Asymmetric swept bob. Each primary lock is its own editable fluted mesh."""

import math
import random
from math import cos, sin, sqrt, pi, radians

from mathutils import Vector


def build(head, hair, kit, mesh, material, stroke, grid, spline, rgb, mix):
    rng = random.Random(211)
    silver = material('K07 | moon silver, comb lines', 'a49fa0', .43, .06, painted=True, fill=.028)
    shadow = material('K07 | steel roots', '514c55', .57)
    wisps = [material('K07 | silk '+name, shade, .47) for name, shade in (
        ('lit', 'ded3c7'), ('half', 'bcb4af'), ('shade', '857e80'), ('dark', '474451'))]
    clip = material('Enamel | rescue orange', 'ff6906', .32, .25, fill=.19)
    base = material('Pin | clip', '453a3d', .34, .68)

    # Foundation, trimmed high on the forehead and tucked behind the ear.
    n = 112
    pts = []
    for j in range(34):
        for i in range(n):
            a = i*2*pi/n
            bottom = 9+9.3*max(0,cos(a))**1.25-5.3*max(0,-cos(a))**.45
            v = (1-j/33)*math.acos((bottom-12.4)/10.36)+.0001
            x = 8.16*sin(v)*sin(a)
            y = .97-(9.97 if cos(a)>0 else 10.77)*sin(v)*cos(a)
            pts.append((x,y,12.4+10.36*cos(v)))
    mesh('Root | cropped cap', pts, grid(n,34,True), shadow, hair)

    def lock(name, points, width, tint=.81, thick=.33, lean=0, fine=2, base_width=.22):
        path = [Vector(q) for q in points]
        phase = rng.random()*pi*2
        hue = mix(rgb('303040'),rgb('c5c0bf'),tint)
        m = 38 if width>1 else 28
        n = 32 if width>1 else 20
        vs, cs, track = [], [], []
        last = None
        for j in range(m+1):
            t = j/m
            p = spline(path,t)
            tangent = (spline(path,t+.001)-spline(path,t-.001)).normalized()
            normal = Vector((p.x*1.14,(p.y-1)*.84,max(-1,p.z-12.1)))
            normal = (normal-tangent.dot(normal)*tangent).normalized()
            if last is not None and normal.dot(last)<0:
                normal.negate()
            last = normal.copy()
            side = tangent.cross(normal).normalized()
            roll = lean*sin(pi*t)+.12*sin(2*pi*t+phase)
            side, normal = side*cos(roll)-normal*sin(roll), normal*cos(roll)+side*sin(roll)
            w = width*max(.003, (base_width+(1-base_width)*sin(pi*t)**.66)*(1-t**3.6))
            h = w*thick
            track.append((p,side,normal,w,h))
            for i in range(n):
                a = 2*pi*i/n
                u = sin(a)
                comb = .5+.5*sin(u*15+phase+.7*t)
                v = cos(a)*(1-.18*comb**3)
                vs.append(tuple(p+side*(w*u)+normal*(h*v)))
                factor = (.78+.22*sin(t*pi)**.7)*(.68+.32*max(0,v))
                factor *= 1-.38*comb**5+.09*sin(u*27-phase)
                factor *= .34+.66*min(1,t*3.1)
                factor *= 1-(.34 if name.startswith('Crown') else .13)*t**3
                cs.append(tuple(max(.004,q*factor) for q in hue)+(1,))
        caps = [tuple(range(n)), tuple(reversed(range(m*n,(m+1)*n)))]
        mesh(name, vs, grid(n,m+1,True)+caps, silver, hair, tint=cs)
        for _ in range(fine):
            u = rng.uniform(-.91,.91)
            strand, scale = [], []
            for j in range(1, m, 2):
                p,side,normal,w,h = track[j]
                a = u+.067*sin(phase+j/m*pi)
                strand.append(p+side*w*a+normal*(h*sqrt(max(.001,1-a*a))+.009))
                scale.append(sin(j*pi/m)**.59)
            stroke('Filament', strand, rng.uniform(.009,.021),
                   rng.choice(wisps[:3] if tint>.5 else wisps[2:]), hair, scale, head)

    # Short velvet undercut: follows the nape rather than a horizontal bob edge.
    for i in range(26):
        a = radians(86+i*188/25)
        k = abs(cos(a))
        z = 7.5-k*5.6+rng.uniform(-.74,.66)
        path = []
        for j,(r,h) in enumerate(((.86,17.4),(1,12.4),(.966,8.9),(.9,z+1.9),(.78,z))):
            b = a+.06*sin(a)*j
            path.append((8.46*r*sin(b),1-10.93*r*cos(b),h))
        if a<1.78:
            continue
        lock('Nape • soft taper', path, rng.uniform(1.0,1.52), .056+.083*rng.random(),.28, fine=1)

    # The crown is combed back in several separate tiers. Individual overhangs
    # and skew rather than a mirrored helmet silhouette.
    for row in range(2):
        for i in range(19):
            a = radians(77+i*210/18+row*4)
            q = rng.uniform(-.5,.5)
            fan = sin(a)
            drift = rng.uniform(-1,1)
            tip = 6.87+1.25*fan+row*2.32+drift*1.75+1.35*sin(4*a+row)
            if i<4:
                tip += 2.3
            path = [(1.4-.32*row,-3+row*1.9,21.5),
                    (1.22+3.18*fan,1-4.9*cos(a),22.2+row*.58+q*.5),
                    ((7.43+.58*row)*fan,1-(9.1+.71*row)*cos(a),18.6+q+row*.68),
                    ((8.83+.47*row)*fan,1.63-(11.25+row*.26)*cos(a),13.1+q+row*1.6),
                    ((8.51+.7*row)*sin(a+.17*fan),2.3-(11.4+row*.38)*cos(a+.17*fan),tip+1.95),
                    ((8.98+.9*row+drift)*sin(a+.33*fan+.14*drift+.08),3.7-(10.71+row*.57)*cos(a+.33*fan),tip)]
            lock('Crown | swept', path, rng.uniform(1.32,2.1),
                 .20+.26*row+rng.uniform(-.085,.12),.34,fan*.27,2)

    # Break up the rows over the occiput with clumps flowing across the crown.
    for i in range(13):
        a = radians(111+10.9*i)
        skew = .29*sin(a-.54)-.11
        z = 7.7+2.35*sin(4*a)+rng.uniform(-1.3,1.4)
        path = [(-.54, 2.92, 22.06),
                (5.8*sin(a),1.2-7.5*cos(a),21.25),
                (9.17*sin(a+skew*.25),1.8-11.42*cos(a+skew*.25),17.68),
                (9.91*sin(a+skew*.67),2.16-12.14*cos(a+skew*.67),13.3+sin(a*4.6)),
                (9.19*sin(a+skew*1.4),2.57-11.02*cos(a+skew*1.4),z)]
        lock('Crown | crossing',path,rng.uniform(.71,1.55),rng.uniform(.39,.66),.34,.27,2)

    # Tucked temple. +X is the radio side. Leave the round pad and keys exposed.
    paths = [
        [(1.5,-5.7,18.3),(4,-7.2,17.5),(6.1,-6.7,15.2),(7.22,-5.1,12.3),(7.65,-4.4,8.8),(7.33,-5,6.65)],
        [(1.62,-6.3,18.4),(4.33,-7.1,18.32),(6.72,-6.4,16.23),(8.2,-4.15,14.01),(8.45,-1.69,12.63),(8.29,.64,11.38)],
        [(1.95,-5.1,19.36),(4.83,-7.14,19.31),(7.24,-5.4,17.21),(8.88,-2.61,14.95),(9.05,.63,13.07),(9.26,4.76,11.29)],
        [(1.96,-4.8,20.05),(4.46,-6.14,20.41),(7.19,-4.74,18.8),(8.97,-1,16.6),(9.96,2.6,14.3),(10.32,7.83,13.59)],
        [(1.86,-2.75,21.5),(4.83,-4.62,21.52),(7.82,-2.92,19.33),(9.19,.66,16.92),(9.85,5.75,15),(10.27,8.83,14.89)],
        [(1.47,-1.43,21.2),(4.07,-2.22,22.07),(7.18,-.34,20.57),(9.2,3.54,17.6),(9.37,7.39,15.41),(9.63,10.64,15.49)],
    ]
    for i,path in enumerate(paths):
        lock('Temple | brushed back',path, [.91,1.32,1.47,1.58,1.55,1.5][i],
             [.42,.59,.78,.85,.77,.71][i], .33, .05, 4)
    # Face framing filaments beside the radio.
    lock('Temple | loose comma',[(2.29,-6.63,18.49),(4.56,-8.21,17.18),(5.98,-7.48,14.47),
         (6.38,-6.92,11.39),(6.54,-6.57,9.21),(6.15,-7,7.91)],.295,.87,.42,.18,2)
    # Front fall: directional asymmetry, folded arc over the forehead, longer on -X.
    fringe = [
        [(2.64,-5.63,18.22),(.19,-8.13,18.27),(-2.51,-9.41,16.5),(-4.52,-9,13.61),(-6.47,-7.54,9.58),(-6.95,-7.43,5.51),(-5.89,-8.47,1.8)],
        [(2.45,-5.11,18.51),(-.39,-8.06,19.46),(-4.23,-9.18,17.24),(-6.44,-8.51,13.38),(-8.42,-7.02,8.62),(-8.33,-6.87,3.33),(-6.52,-8.04,-.43)],
        [(2.55,-4.93,19.15),(-.37,-7.42,20.61),(-4.1,-8.89,18.85),(-7.59,-8.63,14.12),(-9.57,-7.12,9.14),(-9.69,-6.25,4.52),(-8.74,-6.53,1.55)],
        [(2.32,-4.23,19.9),(-.89,-6.89,21.27),(-5.09,-8.39,19.32),(-8.7,-7.39,14.66),(-10.49,-5.68,10.11),(-11.47,-3.91,7.62),(-11.06,-2.44,4.48)],
        [(2.42,-3.06,20.6),(-1.28,-5.55,22.26),(-5.86,-6.9,20.07),(-9.82,-5.18,15.41),(-10.73,-3.12,10.22),(-10.22,-1.74,7.59),(-9.55,-1.44,4.64)],
        [(2.16,-2.12,21.24),(-1.12,-4.02,22.89),(-6.31,-4.61,20.94),(-9.69,-3.46,16.07),(-10.06,-2.12,11.67),(-10.74,.86,8.11),(-10.31,2.47,6.56)],
        [(1.86,-1.69,21.35),(-2.87,-1.16,22.66),(-7.6,-2.13,19.7),(-9.61,-.77,15.31),(-10.44,2.66,11.81),(-11.31,5.92,9.06)],
        [(1.65,-1.53,21.85),(-2.57,.79,22.78),(-6.96,.29,20.91),(-9.22,1.94,16.93),(-10.55,5.63,13.76),(-10.31,9.55,11.07)],
    ]
    for i,path in enumerate(fringe):
        lock('Parting | long fall',path,[1.09,1.57,1.76,1.84,1.86,1.89,1.74,1.69][i],
             [.65,.89,.82,.96,.78,.9,.72,.74][i],.37,-.13,4)
    # Low, fine locks break up the hairline, and bridge the central part into
    # the main fall. Their roots are inside the cranium, not on the surface.
    for i in range(7):
        k = i/6
        path = [(1.98,-6.84+3.1*k,16.9+2.6*k),
                (1.66+.52*k,-8.17+2.6*k,17.26+3.61*k),
                (-.41+1.3*k,-9.27+2.07*k,16.56+5.23*k),
                (-3.35+.37*k,-9.67+.88*k,13.8+6.84*k),
                (-5.85-1.6*k,-8.83+.25*k,10.05+5.89*k),
                (-6.77-k*3,-7.76-.95*k,7.63+4.67*k)]
        lock('Parting | left bridge',path,.57+.2*k,.46+.32*k,.4,-.14,2,.48)
    for i in range(6):
        k = i/5
        path = [(1.91,-6.79+3.16*k,16.88+2.67*k),
                (2.03+.41*k,-8.12+2.6*k,17.19+3.6*k),
                (3.17+.77*k,-8.46+2.17*k,16.34+4.55*k),
                (4.39+2.02*k,-8.09+2.58*k,14.4+4.75*k),
                (5.51+2.97*k,-7.19+3.1*k,12.7+3.7*k)]
        lock('Parting | right bridge',path,.53+.11*k,.4+.4*k,.36,.19,2,.29)
    for path in [
        [(1.93,-6.79,18.52),(1.4,-7.76,20.11),(-1.03,-8.89,20.64),(-4.94,-9.74,17.88),(-7.09,-9.4,13.76),(-8.04,-8.87,8.35),(-7.41,-9.43,5.25)],
        [(2.17,-5.7,19.41),(1.79,-7.14,21.58),(-1.04,-7.82,22.07),(-4.91,-8.87,19.63),(-7.57,-9.16,15.71),(-9.24,-9.47,12.84),(-11.34,-8.86,10.67)],
        [(2.25,-3.92,20.46),(1.7,-5.55,22.51),(-1.79,-6.3,22.96),(-5.4,-7.8,20.28),(-8.67,-7.45,16.92),(-11.23,-6.76,13.31)],
        [(2.34,-2.14,21.39),(1.62,-3.82,23.18),(-1.52,-4.73,23.54),(-5.19,-5.39,21.57),(-7.84,-5.91,18.82),(-9.49,-5.42,14.44)],
    ]:
        lock('Parting | lift',path,.92,rng.uniform(.6,.81),.4,-.4,4)
    for path in [
        [(2.34,-5.92,18.42),(.18,-8.85,18.2),(-2.54,-9.82,15.54),(-4.39,-9.38,12.89),(-6.06,-8.39,11.06)],
        [(2.52,-4.64,19.44),(-1.64,-7.8,20.37),(-5.42,-9.83,17.08),(-8.64,-9.86,13.06),(-11.7,-8.1,10.2),(-12.29,-6.14,8.29)],
        [(1.76,-4.45,20.68),(-1.62,-6.94,21.51),(-5.66,-8.98,18.8),(-9.29,-8.91,14.22),(-12.35,-7.62,12.37),(-13.19,-5.9,12.57)],
        [(-5.92,-8.81,15.72),(-7.31,-9.18,12.43),(-8.02,-8.56,8.52),(-7.18,-8.43,3.69),(-5.94,-8.97,.07),(-4.42,-9.52,-1.39)],
        [(2.72,-5.29,19.1),(6.21,-6.37,18.9),(8.67,-4.44,16.71),(10.2,-.89,14.47),(11.13,3.39,13.91)],
        [(2.39,-3.24,21.18),(5.17,-4.19,21.53),(8.7,-2.64,18.99),(10.55,1.36,16.78),(11.49,4.1,16.83)],
        [(-1.7,-4.19,22.36),(-5.24,-5.47,21.95),(-8.61,-4.88,18.37),(-10.73,-3.32,14.74),(-12.26,-1.74,13.31)],
    ]:
        lock('Separation | feather',path,rng.uniform(.25,.58),rng.uniform(.72,1),.38,.26,2)
    # Fine flyaways are curves rather than separate high-density grooms.
    for i in range(39):
        q = rng.choice(fringe[1:]+paths[2:])
        h = rng.uniform(.36, 1.21)
        strand = []
        for j,p in enumerate(q):
            u = j/(len(q)-1)
            v = Vector(p)
            v += (v-Vector((0,.6,11.2))).normalized()*h*(sin(pi*u)+u*.8)
            v.z += u*rng.uniform(-.46,.5)
            strand.append(v)
        stroke('Loose silk',strand,rng.uniform(.009,.029),rng.choice(wisps[:3]),
               hair,[.75]* (len(q)-2)+[.49,.015],head)

    # Paired orange clips; face their broad side toward the temple normal.
    normal = Vector((.74,-.64,.24)).normalized()
    up = Vector((.28,.6,.75)).normalized()
    side = up.cross(normal).normalized()
    up = normal.cross(side)
    # Follow the slope of the temple: the lower jaw of each clip sits under
    # the brushed-back layer while the enamel face remains clear of the hair.
    inward = normal.copy()
    up = (up+.187*normal).normalized()
    normal = side.cross(up).normalized()
    for sign in (-1,1):
        center = Vector((7.83,-6.09,15.79))+side*(sign*.465)-inward*(.3+.038*sign)
        for mat,off,w,h,d in [(base,.0,.35,1.74,.11),(clip,.17,.248,1.58,.116)]:
            verts = [center+normal*(off+c*d)+side*(a*w)+up*(b*h) for c in (-1,1)
                     for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            faces = [(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]
            ob = mesh('K07 | twin slash', verts, faces, mat, kit, smooth=False)
            mod = ob.modifiers.new('Rolled rim','BEVEL')
            mod.width, mod.segments = .075, 3

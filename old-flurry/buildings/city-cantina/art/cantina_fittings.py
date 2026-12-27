"""Interior fittings in Blender metres. Furniture stays within the existing counter footprint."""
from math import cos, pi, radians, sin


def rear_standard(geometry, back_wall):
    """Hang one folded, correctly proportioned cloth standard on the solid rear bay."""
    g = geometry()
    width, height, top = 1.70, 3.40, 5.67
    rod_y = back_wall - .29
    g.beam((-1.02, rod_y, top+.05), (1.02, rod_y, top+.05), .075, .075, "brass")
    for sign in (-1, 1):
        g.box((sign*.99, back_wall-.14, top+.05), (.12,.28,.11), "metal")
        g.box((sign*1.04, rod_y, top+.05), (.085,.11,.11), "brass")

    def cloth(u, t):
        # V matches the actual swallowtail cut; the embroidered border follows it.
        cut = .14 * (1 - abs(2*u-1))
        v = cut + t*(1-cut)
        fold = (.025 + .042*(1-t)) * cos(6*pi*u + .35*t)
        return ((u-.5)*width, rod_y-.035 + fold, top-height*(1-v)), (u, v)

    for i in range(12):
        for j in range(3):
            points = [cloth(u,t) for u,t in [(i/12,j/3),((i+1)/12,j/3),
                                               ((i+1)/12,(j+1)/3),(i/12,(j+1)/3)]]
            g.face([p for p,_ in points], "pennant", [uv for _,uv in points])
    g.output("Hall | rear standard with folded cloth and hanger", "Interior")


def horseshoe_counter(geometry, start, end, segments):
    g = geometry()
    # Continuous closed profile from the inside toe kick over the counter and down
    # the outside. Each bevel and inset has its own surface without coplanar bands.
    section = [
        (3.09,.08,"metal"), (3.09,.20,"metal"), (3.04,.23,"panel"),
        (3.04,1.04,"metal"), (2.95,1.07,"basalt"), (2.95,1.19,"basalt"),
        (3.00,1.23,"basalt"), (3.89,1.23,"brass"), (3.92,1.23,"basalt"),
        (3.97,1.23,"basalt"), (4.0,1.19,"metal"), (4.0,1.09,"brass"),
        (3.94,1.06,"metal"), (3.85,1.04,"metal"), (3.85,.97,"brass"),
        (3.86,.94,"scarlet"), (3.83,.88,"scarlet"), (3.83,.35,"scarlet"),
        (3.86,.31,"brass"), (3.87,.27,"metal"), (3.87,.20,"metal"),
        (3.80,.17,"metal"), (3.80,.08,"metal")]

    def point(angle, radius, h):
        return (cos(angle)*radius, 1+sin(angle)*radius, h)

    for i in range(segments):
        a = start+(end-start)*i/segments
        b = start+(end-start)*(i+1)/segments
        for j,(radius,z,mat) in enumerate(section):
            outer,up,_ = section[(j+1)%len(section)]
            # Angular direction first makes tops face downward when progressing
            # outward along the section; start radially before traversing the arc.
            g.face([point(a,radius,z),point(a,outer,up),point(b,outer,up),point(b,radius,z)],mat)
        if i==0:
            g.face([point(a,r,z) for r,z,_ in reversed(section)], "panel")
        if i==segments-1:
            g.face([point(b,r,z) for r,z,_ in section], "panel")
        # On each chord the raised champagne trim flanks an eight-sided garnet panel.
        from_xy, to_xy = point(a,3.83,0), point(b,3.83,0)
        direction = (cos((a+b)/2),sin((a+b)/2))
        def inset(u,z,d):
            return (from_xy[0]+u*(to_xy[0]-from_xy[0])+d*direction[0],
                    from_xy[1]+u*(to_xy[1]-from_xy[1])+d*direction[1], z)
        octagon = [(.14,.39),(.86,.39),(.93,.46),(.93,.77),
                   (.86,.84),(.14,.84),(.07,.77),(.07,.46)]
        trim = [inset(u,z,.014) for u,z in octagon]
        panel = [inset(.5+.94*(u-.5),.615+.87*(z-.615),.022) for u,z in octagon]
        for j in range(8):
            k = (j+1)%8
            g.face([trim[j],trim[k],panel[k],panel[j]], "brass" if j in (0,4) else "metal")
        g.face(panel, "panel", [(u,z) for u,z in octagon])
    return g.output("Bar | independent horseshoe counter with bartender entrance", "Interior")


def tap_stations(geometry, counter_middle):
    g = geometry()
    for offset in (-58,58):
        a = counter_middle+radians(offset)
        radial = (cos(a),sin(a))
        tangent = (-sin(a),cos(a))
        def point(t,r,z):
            return ((3.45+r)*radial[0]+t*tangent[0],
                    1+(3.45+r)*radial[1]+t*tangent[1], z)
        for t in (-.26,.26):
            p = point(t,-.18,0)
            g.post(*p[:2],.083,1.23,1.28,"brass",8)
            g.post(*p[:2],.051,1.28,1.62,"metal",8)
        g.beam(point(-.31,-.18,1.61),point(.31,-.18,1.61),.13,.12,"brass")
        for t in (-.16,0,.16):
            g.beam(point(t,-.15,1.60),point(t,.002,1.53),.043,.043,"metal")
            g.beam(point(t,.002,1.53),point(t,.002,1.46),.043,.043,"brass")
            p = point(t,-.13,0)
            g.post(*p[:2],.026,1.64,1.76,"scarlet",6,.032)
        rim = [point(t,r,1.245) for t,r in [(-.37,-.04),(.37,-.04),(.37,.16),(-.37,.16)]]
        # Tangent then radial is clockwise; face the reflective tray up.
        g.face(rim[::-1],"metal")
        for i in range(7):
            t = -.30+i*.10
            g.beam(point(t,-.025,1.253),point(t,.145,1.253),.018,.015,"brass")
    return g.output("Bar | tap stations and inset drip trays", "Interior")

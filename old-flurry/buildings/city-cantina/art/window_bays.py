"""Wall bays from the placement footprint, with matched glass openings in both cells."""
from math import cos, pi, sin

from mathutils import Vector


ORIGIN = Vector((0, .70))
OUTER_SCALE = 1.035
SOLID_BAYS = {0, 1, 5, 12, 19, 23, 24, 25}


class Bay:
    def __init__(self, a, b):
        self.a = Vector(a)
        edge = Vector(b) - self.a
        self.length = edge.length
        self.axis = edge.normalized()
        self.outward = Vector((self.axis.y, -self.axis.x))

    def point(self, u, z, layer, relief=0):
        # Homothetic rings share their mitres at every corner. Each bay stays planar.
        base = self.a + self.axis * u
        v = ORIGIN + (base - ORIGIN) * (1 + layer * (OUTER_SCALE-1))
        return (*(v + self.outward * relief), z)

    def panel(self, shape, material, points, layer, relief=0, inward=False):
        p = points[::-1] if inward else points
        if material=="cladding":
            uv=[(u * max(1,round(self.length/2.0)) / self.length,z/2.0) for u,z in p]
        else:
            uv=[(u/3.2,z/4) for u,z in p]
        shape.face([self.point(u, z, layer, relief) for u,z in p],
                   material, uv)


def rect(x0, z0, x1, z1):
    return [(x0,z0), (x1,z0), (x1,z1), (x0,z1)]


def arch(center, half, sill, spring, rise):
    # A planar segmental arch. The same vertices describe the reveals, glass and portal.
    crown = [(center + half*cos(i*pi/6), spring + rise*sin(i*pi/6)) for i in range(7)]
    return [(center-half,sill),(center+half,sill), *crown]


def link_rings(shape, first, second, material):
    for i, p in enumerate(first):
        j = (i+1) % len(first)
        shape.face([p,first[j],second[j],second[i]],material)


def layer_with_opening(geo, bay, polygon, z0, z1, layer, material, inward):
    left, sill = polygon[0]
    right = polygon[1][0]
    bay.panel(geo, material, rect(0, z0, bay.length, sill), layer, inward=inward)
    bay.panel(geo, material, rect(0, sill, left, z1), layer, inward=inward)
    bay.panel(geo, material, rect(right, sill, bay.length, z1), layer, inward=inward)
    for a,b in zip(polygon[2:],polygon[3:]):
        bay.panel(geo, material, [b,a,(a[0],z1),(b[0],z1)], layer, inward=inward)


def parted_drapes(geo, bay, mid, half, sill, spring, crown, strips):
    # Fit the authored Gothic Manor red arch curtains (Furniture/build_furniture.py,
    # curtains()) to this particular light. Preserve their three folded velvet rows,
    # pinched waist and bronze ties. Both sides of the fabric are visible through glass.
    wy = half/1.35
    height = spring-sill
    # SWG culls the back face. Opposite faces on the same vertices collapse into
    # a single face in the Blender export path. Give the fabric a real back.
    offset=Vector((*bay.outward,0))*.018
    def fabric_face(points, mat):
        room_points=[Vector(p) for p in points]
        normal=(room_points[1]-room_points[0]).cross(room_points[2]-room_points[0])
        if normal.dot(offset)>0:
            room_points.reverse()
        geo.face(room_points,mat)
        geo.face([p+offset for p in reversed(room_points)],mat)

    for sign in (-1,1):
        rows=[]
        for z,inner,outer in ((sill+.07,.92,1.47),(sill+height*.47,1.10,1.38),
                              (spring+.055,.96,1.49)):
            row=[]
            for n in range(strips+1):
                t=n/strips
                u=mid+sign*wy*(inner+(outer-inner)*t)
                depth=-.115+(.044*cos(n*pi) if strips>1 else 0)
                row.append(bay.point(u,z,0,depth))
            rows.append(row)
        for lo,hi in zip(rows,rows[1:]):
            for n in range(strips):
                points=[lo[n],lo[n+1],hi[n+1],hi[n]]
                fabric_face(points,"scarlet")
        if strips == 1:
            continue
        tie=sill+height*.47
        tie_face=[bay.point(mid+sign*wy*u,tie+h,0,-.169) for u,h in
                  [(1.09,.035),(1.38,.005),(1.38,-.035),(1.09,-.005)]]
        fabric_face(tie_face,"brass")
    # Follow the arch with a fine rod, set inside the jamb to carry the hanging folds.
    for i in range(6 if strips>=4 else 0):
        a,b=i*pi/6,(i+1)*pi/6
        rail=[bay.point(mid+half*1.09*cos(t),spring+.065+(crown-spring)*sin(t)+h,0,-.106)
              for t,h in [(a,0),(b,0),(b,.033),(a,.033)]]
        if len(set(rail))==4:
            fabric_face(rail,"metal")


def add_window(bay, shell, lining, reveals, rims, trim, outside_glass, inside_glass,
               cloth, proxy, sills, name):
    sill, spring, crown, panel_low, panel_high = sills
    half = min(bay.length*.5-.29, 1.58)
    mid = bay.length*.5
    aperture = arch(mid,half,sill,spring,crown-spring)
    layer_with_opening(shell,bay,aperture,panel_low,panel_high,1,"cladding",False)
    layer_with_opening(lining,bay,aperture,panel_low,panel_high,0,"panel",True)

    # Light can travel through the full depth. Glass stays recessed behind the outer coping.
    inside = [bay.point(u,z,0) for u,z in aperture]
    outside = [bay.point(u,z,1) for u,z in aperture]
    link_rings(reveals,outside,inside,"metal")
    points = [bay.point(u,z,.5) for u,z in aperture]
    outside_glass.face(points,"Glass")
    inside_glass.face(points[::-1],"Glass")
    portal = proxy()
    portal.face(points, "Glass")
    obj = portal.output(name,"GlassPortals")
    obj["portal_role"] = "wall_glass"
    # Probe off-centre, away from mullions and transom, at a normal player sight line.
    obj["visibility_sample"] = bay.point(mid+half*.45, sill+.41, .5)
    obj["outward"] = (*bay.outward,0)

    # Continuous bevel rather than repeated full-sized stone texture pasted across the arch.
    broad = arch(mid,half+.125,sill-.12,spring,crown-spring+.15)
    edge = arch(mid,half+.036,sill-.035,spring,crown-spring+.041)
    for layer, relief, direction in [(1,.055,1),(0,-.045,-1)]:
        ring = [[bay.point(u,z,layer,offset*direction) for u,z in outline]
                for outline,offset in ((broad,.005),(edge,abs(relief)),(aperture,.012))]
        if direction < 0:
            ring = [list(reversed(r)) for r in ring]
        link_rings(rims[layer], ring[0],ring[1],"metal")
        link_rings(rims[layer], ring[1],ring[2],"brass")
    # Narrow muntins have thickness. Both directions can see them.
    trim.beam(bay.point(mid,sill,.5),bay.point(mid,crown,.5),.047,.064,"metal")
    transom = spring-.09
    trim.beam(bay.point(mid-half,transom,.5),bay.point(mid+half,transom,.5),.055,.065,"metal")
    for drapes,strips in zip(cloth,(4,2,1)):
        parted_drapes(drapes,bay,mid,half,sill,spring,crown,strips)


def belt(bay, shape, z0,z1, relief, mat):
    side = [bay.point(u,z,1,d) for u,z,d in
            [(0,z0,0),(bay.length,z0,0),(bay.length,z0,relief),(0,z0,relief)]]
    top = [(*p[:2],z1) for p in side]
    shape.face([side[3],side[2],top[2],top[3]],mat)
    shape.face(top[::-1],mat)
    shape.face(side,mat)


def pier(bay, shape):
    """Stepped buttress with a sloping foot and inset scarlet conduit."""
    levels = [(0,.27,.27),(.26,.27,.27),(.80,.18,.17),(3.65,.14,.115),
              (3.86,.19,.18),(4.16,.19,.18),(4.34,.135,.11),
              (7.43,.135,.11),(7.61,.235,.20),(7.87,.235,.20)]
    prev=None
    for z, half, relief in levels:
        row=[bay.point(d,z,1,k) for d,k in
             [(-half,-.045),(-half,relief),(half,relief),(half,-.045)]]
        if prev is not None:
            link_rings(shape,prev,row,"metal")
        prev=row
    shape.face(row,"basalt")
    for z0,z1,material,d in [(.19,.25,"brass",.275),(3.96,4.02,"brass",.183),
                              (6.18,7.23,"red_glow",.121)]:
        w=.045 if material=="red_glow" else .16
        bay.panel(shape,material,rect(-w,z0,w,z1),1,d)


def standard(bay, cloth):
    mid=bay.length*.5
    # The exterior standards are framed separately from the sign above the open portal.
    width=min(2.02,bay.length-.12)
    height=2*width
    top=7.30
    bottom=top-height
    uv=[(0,0),(.5,.14),(1,0),(1,1),(0,1)]
    cloth.face([bay.point(mid+(u-.5)*width,bottom+v*height,1,.19) for u,v in uv],
               "pennant",uv)
    cloth.beam(bay.point(mid-width*.57,top+.035,1,.18),
               bay.point(mid+width*.57,top+.035,1,.18),.08,.08,"brass")
    for u in (mid-width*.46,mid+width*.46):
        cloth.beam(bay.point(u,top+.035,1,.18),bay.point(u,top+.035,0,-.64),.075,.075,"metal")


def entry_marquee(shape):
    # A true flat plaque carries the lettering at precisely its painted 8:1 aspect.
    half=2.76
    z=4.94
    shape.box((0,-10.93,z),(half*2+.16,.44,.84),"basalt")
    shape.box((0,-11.175,z),(half*2+.10,.08,.78),"brass")
    bottom,top=z-half/8,z+half/8
    shape.face([(-half,-11.226,bottom),(half,-11.226,bottom),
                (half,-11.226,top),(-half,-11.226,top)],
               "marquee",[(0,0),(1,0),(1,1),(0,1)])
    for i in range(12):
        t0,t1=i*pi/12,(i+1)*pi/12
        coords = [(r*cos(t),-10.865,5.36+rise*sin(t)) for r,rise,t in
                  [(2.88,1.50,t1),(2.88,1.50,t0),(3.03,1.73,t0),(3.03,1.73,t1)]]
        shape.face(coords,"metal")
        shape.beam(coords[2],coords[3],.065,.075,"brass")
    # Riveted medallion suspended in the arched pediment.
    medallion=[(.33*cos(i*pi/8),-10.85,6.35+.33*sin(i*pi/8)) for i in range(16)]
    shape.face(medallion,"brass")
    star=[((.26 if i%2==0 else .12)*cos(i*pi/6),-10.865,
           6.35+(.26 if i%2==0 else .12)*sin(i*pi/6)) for i in range(12)]
    shape.face(star,"basalt")
    for side in (-1,1):
        # Layered entrance piers carry the projecting sign and frame the level approach.
        x=side*2.28
        shape.box((x,-10.85,2.23),(.36,.56,4.46),"metal")
        shape.box((x,-10.90,.26),(.47,.64,.50),"basalt")
        shape.box((x,-10.90,4.39),(.48,.64,.28),"metal")
        shape.box((x,-11.169,4.35),(.44,.04,.05),"brass")
        shape.box((x,-11.142,2.33),(.095,.035,3.58),"basalt")
        for dz in (.86,3.65):
            shape.box((x,-11.174,dz),(.10,.038,.29),"amber")


def build_shell(loops, top, geometry, entry_rise):
    shell,lining,profiles,trim,reveals = [geometry() for _ in range(5)]
    outside_glass,inside_glass,standards = [geometry() for _ in range(3)]
    curtains=[geometry() for _ in range(3)]
    rims=[geometry(),geometry()]
    for i,a in enumerate(loops):
        bay=Bay(a,loops[(i+1)%len(loops)])
        at_door=i==len(loops)-1
        bottom=4.12+entry_rise if at_door else -.02
        if i in SOLID_BAYS:
            slab=rect(0,bottom,bay.length,top)
            bay.panel(shell,"cladding",slab,1)
            bay.panel(lining,"panel",slab,0,inward=True)
        else:
            for label,sills in [
                    ("Lower",(1.17,2.99,3.72,bottom,4.16)),
                    ("Upper",(4.80,6.27,7.03,4.16,top))]:
                add_window(bay,shell,lining,reveals,rims,trim,outside_glass,inside_glass,
                           curtains,geometry,sills,f"Side window {i:02} {label}")
        # A cap covers the endgrain wherever a facade bay sits beyond the retained dome eave.
        shell.face([bay.point(0,top,1),bay.point(bay.length,top,1),
                    bay.point(bay.length,top,0),bay.point(0,top,0)],"metal")
        for z0,z1,d,mat in [(.19,.43,.105,"metal"),(.43,.49,.096,"brass"),
                            (3.92,4.16,.09,"metal"),(4.14,4.19,.10,"brass"),
                            (7.43,7.76,.13,"metal"),(7.72,7.78,.14,"brass")]:
            if z0>bottom:
                belt(bay,profiles,z0,z1,d,mat)
        if i not in (0,len(loops)-1):
            pier(bay,profiles)
    # Shallow angled brackets stand proud of the corner. Both crests face the approach.
    standard(Bay((2.91,-10.81),(4.94,-9.95)),standards)
    standard(Bay((-4.94,-9.95),(-2.91,-10.81)),standards)
    entry_marquee(standards)
    shell.output("Facade | structural arched bays","Exterior")
    lining.output("Hall | continuous window jambs and rear","Interior")
    profiles.output("Facade | iron buttresses and entablature","Exterior")
    for rim,cell in zip(rims,("Interior","Exterior")):
        rim.output("Windows | beveled arch trim "+cell,cell)
    trim.output("Windows | narrow metal muntins","Exterior/Interior")
    reveals.output("Windows | cut-through reveals","Exterior/Interior")
    outside_glass.output("Windows | exterior glass","Exterior")
    inside_glass.output("Windows | interior glass","Interior")
    near=curtains[0].output("Windows | parted red arch curtains","Interior")
    medium=curtains[1].output("Window curtains medium","CurtainLODs")
    far=curtains[2].output("Window curtains far","CurtainLODs")
    for tier,variant in enumerate((medium,far,far),1):
        near[f"curtain_lod_{tier}"]=variant.data.name
    standards.output("Facade | cantina marquee and standards","Exterior")

import math
from mathutils import Vector
from kit import rounded_box, mesh, material, ring, loft, bronze, light, stone, screen, case


walnut = material('walnut', (.19, .082, .038), .62)
ivory = material('ivory', (.82, .72, .57), .25)
linen = material('linen', (.60, .47, .34), .81)
glass = material('glass', (.31, .49, .48), .16, .19)

if hasattr(glass, 'surface_render_method'):
    glass.surface_render_method = 'DITHERED'
else:
    glass.blend_method = 'BLEND'
glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value = .19
mirror = material('mirror', (.39, .43, .43), .13, .82)


def box(col, detail, name, at, size, mat=case, bevel=.025, tilt=0):
    return rounded_box(name, at, size, bevel, mat, col, detail, tilt)


def profile(col, detail, name, sections, mat, x=0, y=0, closed=False):
    rings = [ring(*section, 6 if detail else 2) for section in sections]
    vertices = [(px+x, py+y, pz) for outline in rings for px, py, pz in outline]
    count = len(rings[0])
    faces = [(row*count+i, row*count+(i+1)%count,
              (row+1)*count+(i+1)%count, (row+1)*count+i)
             for row in range(len(rings)-1) for i in range(count)]
    if closed:
        faces.extend((tuple(reversed(range(count))),
                      tuple(range(len(vertices)-count,len(vertices)))))
    return mesh(name, vertices, faces, mat, col)


def tube(col, detail, name, points, radius, mat=bronze):
    vertices = []
    sides = 12 if detail else 6
    for i, point in enumerate(points):
        point = Vector(point)
        tangent = (Vector(points[min(i+1,len(points)-1)]) -
                   Vector(points[max(0,i-1)])).normalized()
        ref = Vector((1,0,0)) if abs(tangent.x)<.9 else Vector((0,1,0))
        across = tangent.cross(ref).normalized()
        up = tangent.cross(across)
        vertices.extend(point + radius*(math.cos(a)*across+math.sin(a)*up)
                        for a in (j*math.tau/sides for j in range(sides)))
    faces = [tuple(reversed(range(sides))), tuple(range(len(vertices)-sides,len(vertices)))]
    faces.extend((row*sides+i,row*sides+(i+1)%sides,
                  (row+1)*sides+(i+1)%sides,(row+1)*sides+i)
                 for row in range(len(points)-1) for i in range(sides))
    return mesh(name,vertices,faces,mat,col)


def tap(col, detail, x, y, z, height):
    box(col,detail,'Tap plinth',(x,y,z+.012),(.12,.10,.024),bronze,.012)
    points = [(x,y,z+.02),(x,y,z+height-.08)]
    points += [(x,y-.08+.08*math.cos(a),z+height-.08+.08*math.sin(a))
               for a in (math.pi*i/(8 if detail else 4) for i in range(1,9 if detail else 5))]
    points.append((x,y-.16,z+height-.13))
    tube(col,detail,'Curved tap',points,.017)


def tub(col, detail):
    profile(col,detail,'Shaped graphite skirt',[(1.63,.67,.052,.30),(1.74,.73,.12,.34),
            (1.96,.85,.48,.40),(2.00,.89,.60,.43),(1.99,.88,.63,.425)],case)
    profile(col,detail,'Bronze plinth',[(1.62,.67,.018,.30),(1.69,.70,.045,.33),
            (1.70,.71,.075,.34)],bronze,closed=True)
    profile(col,detail,'Recessed enamel bowl',[(2.00,.89,.626,.435),(1.99,.88,.657,.432),
            (1.82,.72,.657,.35),(1.76,.66,.622,.32),(1.56,.52,.28,.25),
            (1.44,.43,.23,.21)],ivory,closed=False)
    profile(col,detail,'Enamel basin floor',[(1.45,.435,.227,.214),(1.45,.435,.232,.214)],
            ivory,closed=True)
    box(col,detail,'Curved walnut inset',(0,-.383,.33),(1.14,.031,.21),walnut,.014)
    tap(col,detail,.81,.37,.55,.39)


def shower(col, detail):
    loft('Beveled shower tray',[(1.21,1.07,.018,.12),(1.26,1.12,.045,.13),
         (1.25,1.11,.105,.13)],stone,col,detail)
    box(col,detail,'Textured shower floor',(0,0,.108),(1.12,.98,.022),ivory,.011)
    box(col,detail,'Stone wet wall',(0,.53,1.11),(1.25,.08,2.03),stone)
    box(col,detail,'Glass side panel',(-.601,0,1.11),(.015,1.02,1.99),glass,.003)
    box(col,detail,'Fixed front glass',(-.37,-.52,1.11),(.45,.015,1.99),glass,.003)
    for x,y in ((-.61,-.52),(-.61,.48),(-.15,-.52)):
        box(col,detail,'Slim glazing post',(x,y,1.11),(.028,.028,2.02),bronze,.009)
    box(col,detail,'Glass return top rail',(-.61,-.02,2.12),(.031,1.03,.036),bronze,.01)
    tube(col,detail,'Rain head arm',[(0,.48,1.82),(0,.38,1.90),(0,.15,1.90)],.018)
    profile(col,detail,'Rain head',[(.25,.25,1.875,.119),(.26,.26,1.899,.125)],bronze,y=.15,closed=True)
    box(col,detail,'Mixer plate',(0,.472,1.16),(.14,.031,.23),bronze,.012)
    box(col,detail,'Floor drain',(.32,.20,.122),(.10,.10,.009),case,.004)


def cabinets(col, detail, w, depth, h, bottom=0, drawers=False, body=walnut, open_top=False):
    profile(col,detail,'Sculpted graphite cabinet',[(w-.08,depth-.065,bottom+.015,.07),
         (w,depth,bottom+.065,.09),(w,depth,bottom+h-.035,.09),
         (w-.055,depth-.055,bottom+h,.065)],case,closed=not open_top)
    box(col,detail,'Recessed champagne base',(0,0,bottom+.043),(w-.049,depth-.036,.044),bronze,.017)
    for i in (-1,1):
        if drawers:
            for j in range(3):
                z=bottom+.13+(j+.5)*(h-.21)/3
                box(col,detail,'Walnut drawer',(i*w*.24,-depth/2-.005,z),(w*.43,.045,(h-.25)/3),body,.018)
                box(col,detail,'Drawer pull',(i*w*.24,-depth/2-.042,z+.044),(.23,.04,.024),bronze,.009)
        else:
            x=i*w*.235
            box(col,detail,'Inset door',(x,-depth/2-.005,bottom+h*.52),(w*.44,.043,h-.16),body,.024)
            box(col,detail,'Recessed vertical pull',(i*.063,-depth/2-.043,bottom+h*.56),
                (.025,.038,min(.31,h*.43)),bronze,.009)


def basin(col, detail, width, depth, z):
    # One continuous counter profile from the outside edge into the actual basin.
    profile(col,detail,'Solid-surface counter and bowl',[
        (width-.04,depth-.04,z-.062,.091),(width,depth,z-.033,.107),
        (width-.027,depth-.027,z,.094),(.52,.32,z,.13),
        (.47,.27,z-.038,.113),(.38,.19,z-.138,.083)],ivory)
    profile(col,detail,'Bowl floor',[(.386,.195,z-.143,.085),
            (.386,.195,z-.136,.085)],ivory,closed=True)
    tap(col,detail,0,depth*.35,z,.28)


def vanity(col,detail):
    cabinets(col,detail,1.26,.53,.44,.38,open_top=True)
    basin(col,detail,1.34,.61,.89)
    box(col,detail,'Concealed under-vanity strip',(0,-.21,.391),(1.10,.022,.016),light,.005)


def wall_mirror(col,detail):
    for name,w,d,mat,offset in (('Graphite pill housing',1.13,.59,case,0),
                                ('Amber light channel',1.06,.53,light,-.027),
                                ('Tinted mirror face',1.00,.47,mirror,-.045)):
        obj=loft(name,[(w,d,0,min(w,d)*.49),(w,d,.022,min(w,d)*.49)],mat,col,detail)
        obj.rotation_euler.x=math.pi/2
        obj.location=(0,offset,.298)


def toilet(col,detail):
    loft('Tapered graphite pedestal',[(.35,.49,.014,.16),(.38,.52,.06,.17),
         (.41,.62,.32,.19),(.42,.62,.42,.20)],case,col,detail)
    loft('Champagne foot',[(.356,.496,.018,.168),(.356,.496,.043,.168)],bronze,col,detail)
    box(col,detail,'Enamel lid',(0,-.035,.438),(.423,.54,.055),ivory,.025)
    box(col,detail,'Integrated cistern',(0,.235,.55),(.40,.21,.43),case,.06)
    box(col,detail,'Flush control',(0,.23,.773),(.084,.049,.015),bronze,.006)


def towel_rail(col,detail):
    tube(col,detail,'Rail',[(x,y,z) for x,y,z in
         [(-.34,.032,.50),(-.34,-.082,.50),(.34,-.082,.50),(.34,.032,.50)]],.017)
    for x,w,h in ((-.13,.27,.43),(.17,.18,.30)):
        box(col,detail,'Folded linen',(x,-.092,.50-h/2),(w,.050,h),linen,.024)
        box(col,detail,'Folded linen return',(x,-.059,.45-h*.42),(w,.026,h*.84),linen,.013)


def counter(col,detail,sink=False):
    cabinets(col,detail,1.20,.63,.84,drawers=not sink,open_top=sink)
    if sink:
        basin(col,detail,1.26,.70,.92)
    else:
        box(col,detail,'Mineral worktop',(0,0,.87),(1.25,.69,.079),ivory,.035)


def wall_cabinet(col,detail):
    cabinets(col,detail,1.20,.38,.70)
    box(col,detail,'Under cabinet task light',(0,-.125,.026),(1.05,.032,.017),light,.007)


def refrigerator(col,detail):
    cabinets(col,detail,.98,.73,1.99,body=case)
    box(col,detail,'Louver panel',(0,-.379,.129),(.80,.028,.14),stone,.011)
    for i in range(4 if detail else 2):
        box(col,detail,'Vent slat',(0,-.398,.085+i*.025),(.70,.016,.008),case,.003)


def range_unit(col,detail):
    box(col,detail,'Oven carcass',(0,0,.43),(.90,.64,.86),case,.039)
    box(col,detail,'Inset oven door',(0,-.33,.379),(.76,.057,.53),bronze,.029)
    box(col,detail,'Black oven window',(0,-.365,.375),(.665,.02,.432),screen,.009)
    box(col,detail,'Oven pull',(0,-.403,.597),(.63,.046,.029),bronze,.013)
    box(col,detail,'Induction surface',(0,-.005,.868),(.87,.62,.035),stone,.015)
    for x in (-.22,.22):
        for y in (-.15,.15):
            profile(col,detail,'Induction marker',[(.19,.19,.886,.092),(.19,.19,.892,.092),
                    (.168,.168,.892,.082),(.168,.168,.887,.082)],bronze,x,y)
    for x in (-.31,-.155,0,.155,.31):
        box(col,detail,'Oven knob',(x,-.344,.762),(.067,.063,.067),bronze,.028)


def hood(col,detail):
    loft('Swept hood canopy',[(.95,.54,.018,.07),(.95,.54,.11,.07),
         (.58,.36,.33,.06),(.52,.30,.39,.055),(.52,.30,.69,.055)],case,col,detail)
    box(col,detail,'Champagne canopy lip',(0,-.246,.071),(.91,.058,.061),bronze,.019)
    box(col,detail,'Cooktop task light',(0,-.15,.017),(.73,.097,.022),light,.009)


def island(col,detail):
    loft('Continuous tapered island shell',[(1.76,.66,.027,.15),(1.92,.76,.085,.17),
         (1.98,.78,.79,.17),(2.04,.85,.90,.20)],case,col,detail)
    box(col,detail,'Inset island walnut panel',(0,-.389,.47),(1.56,.037,.62),walnut,.017)
    loft('Champagne toe kick',[(1.86,.69,.029,.15),(1.90,.73,.05,.155),
         (1.91,.74,.09,.157)],bronze,col,detail)
    loft('Overhanging mineral counter',[(2.13,1.00,.87,.20),(2.21,1.08,.922,.23),
         (2.17,1.05,.955,.22)],ivory,col,detail)


def stool(col,detail):
    profile(col,detail,'Swept pedestal',[(.46,.46,.014,.228),(.46,.46,.049,.228),
        (.31,.31,.093,.15),(.14,.14,.19,.067),(.117,.117,.65,.056),
        (.28,.28,.70,.136)],bronze,closed=True)
    loft('Upholstered seat',[(.43,.40,.67,.16),(.49,.45,.70,.19),
         (.49,.45,.77,.19),(.45,.42,.795,.17)],linen,col,detail)
    box(col,detail,'Contoured lumbar pad',(0,.183,.90),(.45,.10,.25),linen,.046,.12)
    box(col,detail,'Foot rest',(0,-.115,.267),(.28,.18,.032),bronze,.015)


items = [
    ('tub','Soaking Tub',tub,(-2.18,-.35,0)),
    ('shower','Walk-In Shower',shower,(-.50,1.10,0)),
    ('vanity','Floating Vanity',vanity,(.96,1.06,0)),
    ('mirror','Backlit Mirror',wall_mirror,(.96,1.28,1.11)),
    ('toilet','Graphite Toilet',toilet,(2.04,.79,0)),
    ('linen_cabinet','Linen Cabinet',lambda c,d:cabinets(c,d,.60,.48,1.91),(2.63,1.11,0)),
    ('towel_rail','Towel Rail',towel_rail,(-2.16,.98,.94)),
    ('drawer_counter','Drawer Counter',counter,(-2.41,1.07,0)),
    ('sink_counter','Sink Counter',lambda c,d:counter(c,d,True),(.94,1.07,0)),
    ('wall_cabinet','Upper Cabinet',wall_cabinet,(-2.41,1.22,1.39)),
    ('refrigerator','Refrigerator',refrigerator,(2.18,1.08,0)),
    ('range','Induction Range',range_unit,(-1.33,1.07,0)),
    ('hood','Range Hood',hood,(-1.33,1.15,1.47)),
    ('island','Kitchen Island',island,(.05,-.62,0)),
    ('stool','Island Stool',stool,(-.49,-1.31,0)),
]

catalog = {"imperial_bath_kitchen_" + key: make for key, title, make, at in items}

import math
import bpy
from mathutils import Vector
from kit import rounded_box, mesh, group, ring, loft, rug, case


def material(name,color,roughness,metal=0,glow=0):
    mat=bpy.data.materials.new("goth_furniture/"+name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    surface=nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value=(*color,1)
    surface.inputs["Roughness"].default_value=roughness
    surface.inputs["Metallic"].default_value=metal
    (surface.inputs.get("Emission Color") or surface.inputs["Emission"]).default_value=(*color,1)
    surface.inputs["Emission Strength"].default_value=glow
    return mat


oak=material("black_oak",(.051,.031,.024),.47)
iron=material("dark_iron",(.047,.043,.041),.38,.64)
bronze=material("aged_bronze",(.32,.15,.056),.36,.68)
velvet=material("oxblood_velvet",(.22,.014,.028),.86)
textile=material("burgundy_tapestry",(.30,.023,.042),.88)
stone=material("charcoal_stone",(.15,.13,.11),.75)
green=material("fern_green",(.17,.31,.063),.76)
wax=material("ivory_wax",(.83,.63,.30),.50)
flame=material("candle_glow",(1,.64,.21),.32,glow=3.5)


def block(c,d,name,pos,size,mat=oak,edge=.018):
    return rounded_box(name,pos,size,edge,mat,c,d)


def strut(c,d,name,a,b,width,mat=bronze):
    a,b=Vector(a),Vector(b)
    v=b-a
    bpy.ops.mesh.primitive_cube_add(size=1,location=(a+b)/2)
    ob=bpy.context.object
    ob.name=name
    for owner in list(ob.users_collection):
        owner.objects.unlink(ob)
    c.objects.link(ob)
    ob.dimensions=(width,width,v.length+width*.32)
    ob.data.materials.append(mat)
    ob.rotation_euler=v.to_track_quat("Z","Y").to_euler()


def pointed(c,d,x,y,z,width,height,mat=bronze,depth=.017):
    steps=6 if d else 2
    pts=[(x-width/2,y,z),(x-width/2,y,z+height*.47)]
    for i in range(1,steps+1):
        t=i/steps
        pts.append((x-width/2*(1-t*t),y,z+height*(.47+.53*t)))
    pts += [(2*x-a,b,e) for a,b,e in reversed(pts[:-1])]
    for a,b in zip(pts,pts[1:]):
        strut(c,d,"Pointed arch inlay",a,b,depth,mat)


def posts(c,d,width,depth,height,base=.085):
    for x in (-width/2,width/2):
        for y in (-depth/2,depth/2):
            block(c,d,"Square carved post",(x,y,height/2),(base,base,height))
            for z in (.06,height-.045):
                block(c,d,"Bronze post collar",(x,y,z),(base*1.15,base*1.15,.028),bronze,.004)


def seat(c,d,count):
    width=2.82 if count==3 else 1.12
    back=1.19 if count==3 else 1.56
    posts(c,d,width-.22,.82,.48,.102)
    block(c,d,"Carved seat apron",(0,0,.30),(width,.98,.22))
    block(c,d,"Velvet tufted back",(0,.367,(back+.42)/2),(width-.18,.26,back-.42),velvet,.085)
    for side in (-1,1):
        block(c,d,"Oak arm",(side*(width/2-.075),-.01,.58),(.15,.90,.30),oak,.045)
        block(c,d,"Velvet roll",(side*(width/2-.075),-.02,.735),(.19,.85,.13),velvet,.055)
    for i in range(count):
        x=(i-(count-1)/2)*(width-.36)/count
        block(c,d,"Separate seat cushion",(x,-.09,.479),((width-.39)/count,.73,.16),velvet,.058)
        pointed(c,d,x,-.503,.225,(width-.43)/count,.145)
        if d:
            for p in (-1,0,1):
                for k in range(3):
                    block(c,False,"Upholstery button",(x+p*.12,.228,.65+.15*k),(.026,.017,.026),bronze,.006)
    pointed(c,d,0,.222,back-.22,width-.15,.38,bronze,.041)


def table(c,d):
    posts(c,d,1.38,.68,.45,.09)
    block(c,d,"Oak tabletop",(0,0,.47),(1.58,.84,.105),oak,.021)
    block(c,d,"Dark wood apron",(0,0,.38),(1.42,.72,.11))
    for x in (-.44,0,.44):
        pointed(c,d,x,-.368,.30,.40,.125)
    strut(c,d,"Lower stretcher",(-.69,0,.13),(.69,0,.13),.067,oak)


def cabinet(c,d,w,h,drawers,depth=.53):
    posts(c,d,w-.10,depth-.10,.16,.08)
    block(c,d,"Black oak cabinet body",(0,0,(h+.11)/2),(w,depth,h-.11))
    block(c,d,"Moulded top",(0,0,h),(w+.08,depth+.08,.062),oak,.024)
    step=(h-.20)/drawers
    for i in range(drawers):
        z=.15+(i+.5)*step
        block(c,d,"Drawer front",(0,-depth/2-.014,z),(w-.085,.052,step-.025))
        block(c,d,"Aged bronze pull",(0,-depth/2-.061,z),(.125,.055,.031),bronze,.012)
        for x in (-w*.31,w*.31):
            pointed(c,d,x,-depth/2-.047,z-step*.36,w*.22,step*.72)


def bed(c,d):
    posts(c,d,1.74,2.10,2.30,.105)
    block(c,d,"Bed frame",(0,0,.29),(1.85,2.20,.24))
    block(c,d,"Dark linen mattress",(0,0,.465),(1.71,2.02,.21),velvet,.063)
    block(c,d,"Burgundy quilt",(0,-.32,.595),(1.69,1.30,.10),textile,.033)
    for x in (-.42,.42):
        block(c,d,"Oxblood pillow",(x,.68,.62),(.69,.42,.15),velvet,.062)
    block(c,d,"Arched headboard",(0,1.03,.74),(1.75,.11,.73))
    block(c,d,"Canopy crown",(0,0,2.28),(1.89,2.20,.11))
    for x in (-.78,.78):
        for y in (-.93,.93):
            block(c,d,"Gathered curtain",(x,y,1.35),(.27,.20,1.53),velvet,.068)
            block(c,d,"Curtain tie",(x,y,1.21),(.29,.21,.035),bronze,.005)
    pointed(c,d,0,-1.118,1.93,1.7,.32,bronze,.024)


def chest(c,d):
    posts(c,d,1.05,.52,.12,.075)
    block(c,d,"Storage body",(0,0,.27),(1.14,.61,.42))
    loft("Curved chest lid",[(1.14,.62,.48,.10),(1.1,.61,.58,.12),(1.04,.44,.68,.12),
                             (.98,.20,.72,.08)],oak,c,d)
    for x in (-.40,.40):
        block(c,d,"Forged iron band",(x,-.322,.34),(.072,.025,.64),iron,.006)
        block(c,d,"Lid band",(x,0,.714),(.07,.24,.025),iron,.006)
    block(c,d,"Bronze lock plate",(0,-.330,.49),(.16,.046,.165),bronze,.020)
    for x in (-.18,.18):
        pointed(c,d,x,-.332,.10,.28,.29)


def desk(c,d):
    for x in (-.58,.58):
        bay=group("Desk pedestal scratch")
        cabinet(bay,d,.40,.76,3,.57)
        for obj in list(bay.objects):
            obj.location.x+=x
            c.objects.link(obj)
            bay.objects.unlink(obj)
        bpy.data.collections.remove(bay)
    block(c,d,"Writing surface",(0,0,.80),(1.66,.68,.095))
    block(c,d,"Oxblood writing blotter",(0,-.04,.852),(.88,.46,.014),textile,.005)
    block(c,d,"Desk back gallery",(0,.29,1.04),(1.56,.065,.43))
    for x in (-.49,0,.49):
        pointed(c,d,x,.251,.87,.40,.34)


def bar(c,d):
    posts(c,d,2.02,.65,.16,.10)
    block(c,d,"Counter base",(0,0,.57),(2.16,.70,.97))
    block(c,d,"Bevelled bar top",(0,0,1.07),(2.29,.80,.105))
    for x in (-.76,-.26,.26,.76):
        pointed(c,d,x,-.363,.18,.39,.73)
    strut(c,d,"Bronze foot rail",(-1.0,-.46,.19),(1,-.46,.19),.048)


def backbar(c,d):
    block(c,d,"Bar back cabinet",(0,.16,1.06),(2.11,.16,2.05))
    for x in (-1.03,1.03):
        block(c,d,"Bar pilaster",(x,.02,1.06),(.12,.44,2.11))
    for z in (.55,1.02,1.46,1.89):
        block(c,d,"Display shelf",(0,0,z),(2.09,.38,.055))
        if z<1.89:
            for i in range(5 if d else 3):
                x=-.69+i*(.32 if d else .65)
                loft("Decorative bottle",[(.13,.13,z+.027,.04),(.13,.13,z+.184,.04),
                      (.07,.07,z+.245,.028),(.063,.063,z+.275,.022)],velvet if i%2 else green,c,False)
    pointed(c,d,0,-.10,1.88,1.85,.43,bronze,.033)


def chandelier(c,d):
    for h,r,count in [(.16,.67,8),( .69,.39,6 if d else 4)]:
        ring_points=[(r*math.cos(i*math.tau/count),r*math.sin(i*math.tau/count),h) for i in range(count)]
        for a,b in zip(ring_points,ring_points[1:]+ring_points[:1]):
            strut(c,d,"Wrought iron ring",a,b,.043,iron)
        for i,(x,y,z) in enumerate(ring_points):
            if i%2==0:
                strut(c,d,"Suspension chain",(x,y,z),(0,0,1.13),.022,iron)
            block(c,d,"Candle cup",(x,y,z+.035),(.14,.14,.071),bronze,.024)
            block(c,d,"Beeswax candle",(x,y,z+.123),(.061,.061,.144),wax,.022)
            block(c,d,"Luminous wick",(x,y,z+.221),(.043,.043,.07),flame,.018)
    strut(c,d,"Ceiling chain",(0,0,1.08),(0,0,1.37),.028,iron)


def fern(c,d,stem=green):
    loft("Gothic carved urn",[(.53,.53,0,.14),(.54,.54,.10,.14),(.41,.41,.24,.14),
                            (.69,.69,.61,.21),(.71,.71,.68,.22)],stone,c,d)
    for i in range(12 if d else 8):
        t=i*math.tau/(12 if d else 8)
        u,v=math.cos(t),math.sin(t)
        pts=[(0,0,.63),(.29*u,.29*v,1.23),(.61*u,.61*v,1.07),(.85*u,.85*v,.91)]
        for a,b in zip(pts,pts[1:]):
            strut(c,False,"Fern stem",a,b,.011,stem)
        for j in range(1,8 if d else 5):
            a=j/(8 if d else 5)
            x,y,z=.80*a*u,.80*a*v,.69+.51*math.sin(a*math.pi*.85)
            for sign in (-1,1):
                width=.17*math.sin(math.pi*a)**.55
                points=[(x,y,z),(x-.065*u,y-.065*v,z+.013),
                        (x-sign*v*width,y+sign*u*width,z+.024),(x+.09*u,y+.09*v,z)]
                mesh("Fern leaflet",points,[(0,1,2,3),(3,2,1,0)],green,c)

def skull(c,d,x,y,z,size,facing=-1):
    block(c,d,"Carved skull",(x,y,z),(size,size*.66,size),wax,size*.23)
    block(c,d,"Jaw",(x,y,z-size*.46),(size*.64,size*.54,size*.30),wax,size*.10)
    for sign in (-1,1):
        block(c,False,"Eye socket",(x+sign*size*.22,y+facing*size*.34,z),(.24*size,.03,.23*size),iron)
    block(c,False,"Nose socket",(x,y+facing*size*.35,z-size*.24),(.13*size,.03,.16*size),iron)


def dining_table(c,d):
    block(c,d,"Walnut tabletop",(0,0,.86),(3.8,1.24,.12),oak,.028)
    block(c,d,"Carved apron",(0,0,.74),(3.57,1.12,.17))
    for x in (-1.65,1.65):
        for y in (-.48,.48):
            strut(c,d,"Tapered leg",(x,y,.09),(x,y,.68),.14,oak)
            for dx in (-.075,0,.075):
                strut(c,False,"Claw foot",(x,y,.16),(x+dx,y-.12,.037),.065,wax)
            outward=-1 if y<0 else 1
            skull(c,d,x,y+outward*.106,.67,.23,facing=outward)
    for x in (-1.2,0,1.2):
        pointed(c,d,x,-.572,.635,1.08,.16,bronze,.021)


def dining_chair(c,d):
    posts(c,d,.44,.43,.48,.058)
    block(c,d,"Padded chair seat",(0,0,.49),(.53,.53,.13),iron,.04)
    block(c,d,"Tall upholstered back",(0,.232,.94),(.44,.10,.82),iron,.043)
    for x in (-.245,.245):
        strut(c,d,"Carved upright",(x,.24,.44),(x,.24,1.40),.058,oak)
    pointed(c,d,0,.16,1.02,.49,.43,bronze,.027)
    skull(c,d,0,.135,1.42,.15)


def goth_couch(c,d):
    seat(c,d,3)
    skull(c,d,0,.23,1.54,.26)
    for side in (-1,1):
        points=[(side*.65,.35,1.10),(side*1.39,.35,1.88),
                (side*1.49,.35,1.27),(side*1.13,.35,1.32)]
        mesh("Carved bat wing",points,[(0,1,2,3),(3,2,1,0)],iron,c)
        for endpoint in points[1:]:
            strut(c,False,"Wing rib",points[0],endpoint,.022,bronze)


def organ(c,d):
    block(c,d,"Organ console",(0,.15,.60),(1.75,.78,1.20))
    block(c,d,"Pipe case",(0,.32,1.90),(1.76,.43,1.86))
    pointed(c,d,0,-.01,1.08,1.72,1.86,bronze,.038)
    for i in range(-6,7):
        height=1.55-.13*abs(i)
        strut(c,d,"Metal organ pipe",(i*.119,-.03,1.29),(i*.119,-.03,1.29+height),.082,iron)
        block(c,False,"Pipe mouth",(i*.119,-.077,1.39),(.063,.022,.101),bronze)
    for z,y in ((.88,-.48),(1.00,-.38)):
        block(c,d,"Keyboard rail",(0,y,z),(1.36,.32,.05))
        for key in range(20):
            block(c,False,"Ivory key",((key-9.5)*.063,y-.03,z+.035),(.057,.24,.024),wax)
            if key%7 not in (2,6):
                block(c,False,"Accidental key",((key-9)*.063,y+.014,z+.053),(.031,.12,.026),iron)
    for i in range(13):
        block(c,False,"Foot pedal",((i-6)*.095,-.47,.078),(.069,.53,.054),oak)


def candles(c,d):
    for x,y,height in ((-.36,.05,.76),(-.11,.21,1.08),(.27,.12,.91),(.09,-.23,.55)):
        for i in range(3):
            t=i*math.tau/3
            strut(c,d,"Iron foot",(x,y,.17),(x+.15*math.cos(t),y+.15*math.sin(t),.025),.036,iron)
        strut(c,d,"Iron candlestick",(x,y,.10),(x,y,height),.05,iron)
        block(c,d,"Candle cup",(x,y,height),(.14,.14,.07),iron)
        block(c,d,"Red wax",(x,y,height+.119),(.086,.086,.17),velvet,.023)
        block(c,d,"Glowing flame",(x,y,height+.23),(.037,.037,.07),flame,.016)


def curtains(c,d):
    # The 1.9 m opening matches the front Gothic Manor window.
    strips=18 if d else 8
    for sign in (-1,1):
        vertices=[]
        for z,inside,outside in ((0,.92,1.47),(1.30,1.10,1.38),(2.87,.96,1.49)):
            for i in range(strips+1):
                t=i/strips
                vertices.append((sign*(inside+(outside-inside)*t),-.14+.071*math.cos(t*6*math.pi),z))
        faces=[]
        for row in range(2):
            for i in range(strips):
                a=row*(strips+1)+i
                face=(a,a+1,a+strips+2,a+strips+1)
                faces.extend((face,face[::-1]))
        mesh("Folded red velvet panel",vertices,faces,velvet,c)
        strut(c,d,"Braided tie",(sign*1.09,-.23,1.32),(sign*1.38,-.23,1.29),.026,bronze)
    for i in range(16):
        a,b=i*math.pi/16,(i+1)*math.pi/16
        strut(c,d,"Curved drapery rail",(1.49*math.cos(a),-.12,2.76+.51*math.sin(a)),
              (1.49*math.cos(b),-.12,2.76+.51*math.sin(b)),.048,iron)


def elephant_ear(c,d):
    loft("Fluted ceramic pot",[(.47,.47,0,.08),(.56,.56,.09,.11),(.63,.63,.35,.14),
                               (.57,.57,.46,.13)],stone,c,d)
    for i in range(9 if d else 5):
        t=i*2.39996
        u,v=math.cos(t),math.sin(t)
        x,y,z=.41*u,.41*v,.96+.12*math.sin(i*2)
        strut(c,d,"Burgundy stem",(0,0,.40),(x,y,z),.024,velvet)
        points=[(x,y,z),(x+.12*u-.19*v,y+.12*v+.19*u,z+.04),
                (x+.43*u,y+.43*v,z-.03),(x+.12*u+.19*v,y+.12*v-.19*u,z+.04)]
        mesh("Broad burgundy leaf",points,[(0,1,2,3),(3,2,1,0)],velvet,c)


models=[
    ("sofa","Goth Castle Sofa",lambda c,d:seat(c,d,3)),
    ("wingback","Goth Castle Wingback Chair",lambda c,d:seat(c,d,1)),
    ("coffee_table","Goth Castle Coffee Table",table),
    ("rug","Goth Castle Burgundy Rug",lambda c,d:block(c,d,"Patterned rug",(0,0,.014),(2.77,3.34,.028),textile,.010)),
    ("bed","Goth Castle Canopy Bed",bed),
    ("nightstand","Goth Castle Nightstand",lambda c,d:cabinet(c,d,.56,.67,2)),
    ("dresser","Goth Castle Dresser",lambda c,d:cabinet(c,d,1.42,.89,3)),
    ("chest","Goth Castle Storage Chest",chest),
    ("desk","Goth Castle Writing Desk",desk),
    ("bar","Goth Castle Bar Counter",bar),
    ("backbar","Goth Castle Stocked Backbar",backbar),
    ("chandelier","Goth Castle Candle Chandelier",chandelier),
    ("fern","Goth Castle Fern Planter",fern),
    ("dining_table","Goth Castle Skull Dining Table",dining_table),
    ("dining_chair","Goth Castle Skull Dining Chair",dining_chair),
    ("bat_couch","Goth Castle Bat-Wing Couch",goth_couch),
    ("pipe_organ","Goth Castle Pipe Organ",organ),
    ("candlesticks","Goth Castle Red Candlesticks",candles),
    ("curtains","Goth Castle Red Arch Curtains",curtains),
    ("elephant_ear","Goth Castle Burgundy Elephant Ear",elephant_ear),
    ("redstem_fern","Goth Castle Redstem Fern",lambda c,d:fern(c,d,velvet)),
]

catalog = {"goth_furniture_" + key: make for key, title, make in models}

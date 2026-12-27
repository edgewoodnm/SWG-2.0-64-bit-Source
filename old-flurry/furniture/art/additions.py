import math
import bpy
from kit import rounded_box, mesh, material, ring, loft, cloth, bronze, light, screen, case


walnut = material('walnut', (.19,.075,.029), .55)
opal = light
jukebox_display = material('jukebox_screen', (.025,.11,.11), .35)

def box(c,d,name,at,size,mat=case,r=.025,tilt=0):
    return rounded_box(name,at,size,r,mat,c,d,tilt)

def lathe(c,d,name,sections,mat):
    n=24 if d else 10
    points=[(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z)
            for z,r in sections for i in range(n)]
    faces=[tuple(reversed(range(n))),tuple(range(len(points)-n,len(points)))]
    faces.extend((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
                 for j in range(len(sections)-1) for i in range(n))
    return mesh(name,points,faces,mat,c)

def arch(c,d,name,w,depth,spring,top,y,bottom,mat):
    n=20 if d else 8
    outline=[(-w/2,bottom),(w/2,bottom)]
    outline.extend((w/2*math.cos(math.pi*i/n),spring+(top-spring)*math.sin(math.pi*i/n))
                   for i in range(n+1))
    count=len(outline)
    vertices=[(x,y+offset,z) for offset in (-depth/2,depth/2) for x,z in outline]
    faces=[tuple(range(count)),tuple(reversed(range(count,2*count)))]
    faces.extend((i,i+count,(i+1)%count+count,(i+1)%count) for i in range(count))
    ob=mesh(name,vertices,faces,mat,c)
    bpy.context.view_layer.objects.active=ob
    bevel=ob.modifiers.new('Machined edges','BEVEL')
    bevel.width=min(.014,depth*.28)
    bevel.segments=1
    bpy.ops.object.modifier_apply(modifier=bevel.name)

def jukebox(c,d):
    loft('Tapered plinth',[(.91,.61,.01,.12),(.97,.66,.045,.14),(.93,.62,.10,.12)],case,c,d)
    loft('Champagne foot band',[(.938,.63,.082,.126),(.938,.63,.105,.126)],bronze,c,d)
    arch(c,d,'Continuous cabinet',.90,.56,1.08,1.64,0,.10,case)
    arch(c,d,'Champagne face surround',.83,.048,1.08,1.58,-.27,.13,bronze)
    arch(c,d,'Amber crown',.79,.041,1.08,1.55,-.287,.17,opal)
    arch(c,d,'Walnut front fascia',.74,.044,1.08,1.51,-.306,.15,walnut)
    box(c,d,'Champagne screen rim',(0,-.35,1.065),(.68,.085,.28),bronze,.030,-.20)
    box(c,d,'Dark selector glass',(0,-.397,1.068),(.613,.022,.221),jukebox_display,.010,-.20)
    for j in range(4 if d else 2):
        box(c,d,'Recessed selector line',(-.066,-.410+j*.008,1.015+j*.041),(.33-j*.032,.006,.008),opal,.002,-.20)
    box(c,d,'Playback toggle',(0,-.365,.835),(.13,.072,.13),bronze,.030)
    for x in (-.20,.20):
        box(c,d,'Track key',(x,-.357,.834),(.115,.058,.054),bronze,.017)
    arch(c,d,'Speaker rim',.66,.037,.59,.74,-.337,.23,bronze)
    arch(c,d,'Speaker grille',.62,.038,.58,.714,-.352,.25,cloth)
    for i in range(-4,5):
        x=i*.062
        height=.34+.10*math.sqrt(1-(x/.31)**2)
        box(c,d,'Speaker grille rib',(x,-.376,.266+height/2),(.012,.019,height),bronze,.004)
    for x in (-.447,.447):
        box(c,d,'Inset walnut side',(x,.025,.62),(.012,.41,.91),walnut,.005)

def sconce(c,d):
    box(c,d,'Wall backplate',(0,.028,.33),(.27,.060,.65),case,.026)
    box(c,d,'Champagne frame',(0,-.029,.33),(.21,.071,.58),bronze,.025)
    box(c,d,'Frosted amber lens',(0,-.071,.33),(.146,.062,.475),opal,.028)
    for z in (.102,.558):
        box(c,d,'Cast lens cap',(0,-.076,z),(.197,.081,.064),case,.018)

def floor_lamp(c,d):
    lathe(c,d,'Weighted floor base',[(.008,.24),(.045,.24),(.086,.19),(.094,.13)],case)
    lathe(c,d,'Champagne foot ring',[(.046,.242),(.067,.23)],bronze)
    lathe(c,d,'Tapered walnut stem',[(.08,.090),(.22,.055),(1.26,.041),(1.36,.063)],walnut)
    lathe(c,d,'Tall opal lantern',[(1.29,.068),(1.36,.116),(1.68,.108),(1.74,.067)],opal)
    lathe(c,d,'Lower shade collar',[(1.28,.075),(1.33,.095),(1.36,.117)],bronze)
    lathe(c,d,'Graphite lantern crown',[(1.68,.109),(1.73,.108),(1.77,.062)],case)
    for i in range(4):
        a=i*math.pi/2
        x,y=.112*math.cos(a),.112*math.sin(a)
        box(c,d,'Lantern rib',(x,y,1.515),(.018,.018,.34),bronze,.005)

def table_lamp(c,d):
    lathe(c,d,'Walnut pedestal',[(.008,.14),(.037,.145),(.074,.11),(.14,.063),(.28,.048),(.32,.063)],walnut)
    lathe(c,d,'Champagne base trim',[(.018,.146),(.034,.146)],bronze)
    lathe(c,d,'Opal diffuser',[(.31,.057),(.333,.181),(.385,.19),(.432,.157)],opal)
    lathe(c,d,'Graphite dome',[(.383,.191),(.410,.183),(.467,.144),(.501,.086),(.512,.028)],case)
    lathe(c,d,'Shade trim',[(.383,.192),(.393,.190)],bronze)


def painting(c,d,art):
    box(c,d,'Graphite frame',(0,0,.45),(1.45,.065,.90),case,.026)
    box(c,d,'Champagne liner',(0,-.034,.45),(1.38,.024,.832),bronze,.012)
    box(c,d,'Recessed canvas',(0,-.050,.45),(1.34,.017,.796),art,.006)

def textile(c,d,mat,w,l,r):
    loft('Low pile bound edge',[(w-.014,l-.014,.002,r),(w,l,.010,r),(w-.013,l-.013,.024,r)],mat,c,d)

art_specs=[
    ('binary_sunset','Binary Sunset'),
    ('cloud_city','Approach to Cloud City'),
    ('morning_endor','Morning on Endor'),
]
rug_specs=[
    ('graphite_border','Graphite Border Rug',2.65,1.61,.045),
    ('burgundy_runner','Burgundy Runner',.97,2.48,.065),
    ('star_map','Midnight Star Map Rug',2.10,2.10,1.038),
    ('ivory_bath_mat','Ivory Bath Mat',1.14,.72,.35),
    ('desert_diamond','Desert Diamond Rug',2.32,1.64,.042),
    ('olive_octagon','Olive Octagon Rug',1.87,1.87,.025),
]
models=[
    ('jukebox','Imperial Jukebox','lighting',jukebox,(-.45,.15,0)),
    ('wall_sconce','Imperial Wall Sconce','lighting',sconce,(-1.42,.43,.93)),
    ('floor_lantern','Imperial Floor Lantern','lighting',floor_lamp,(.64,.28,0)),
    ('table_dome','Imperial Dome Table Lamp','lighting',table_lamp,(1.37,-.15,0)),

]
for i,(key,title) in enumerate(art_specs):
    art=material(key,(.30,.23,.15),.85)
    art['canvas_width']=1.34
    models.append((key,title,'paintings',lambda c,d,m=art:painting(c,d,m),((i-1)*1.62,0,.43)))
for i,(key,title,w,l,r) in enumerate(rug_specs):
    mat=material(key,(.22,.16,.12),.85)
    mat['rug_width']=w
    mat['rug_length']=l
    models.append((key,title,'rugs',lambda c,d,m=mat,w=w,l=l,r=r:textile(c,d,m,w,l,r),
                   ((i%3-1)*2.95,(i//3-.5)*2.95,0)))

catalog = {"imperial_additions_" + key: make for key, title, kind, make, at in models}

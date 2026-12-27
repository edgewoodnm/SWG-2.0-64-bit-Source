import math
import bpy
from kit import rounded_box, mesh, material, loft, cloth, bronze, light, stone, rug, case


wood=material('walnut',(.23,.095,.037),.58)
linen=material('linen',(.72,.62,.46),.86)
leaf=material('leaf',(.10,.25,.049),.74)
fern=material('fern',(.19,.34,.075),.79)
red=material('red_leaf',(.39,.045,.065),.72)
glass=material('glass',(.068,.18,.19),.29,.35)
display=material('display',(.04,.14,.19),.5,0,.85)

def box(n,p,s,m,c,d,r=.026,tilt=0):
    return rounded_box(n,p,s,r,m,c,d,tilt)

def lathe(n,p,profile,m,c,d):
    count=16 if d else 8
    x,y,z=p
    points=[(x+r*math.cos(i*math.tau/count),y+r*math.sin(i*math.tau/count),z+h)
            for h,r in profile for i in range(count)]
    faces=[tuple(reversed(range(count))),tuple(range(len(points)-count,len(points)))]
    faces.extend((j*count+i,j*count+(i+1)%count,(j+1)*count+(i+1)%count,(j+1)*count+i)
                 for j in range(len(profile)-1) for i in range(count))
    return mesh(n,points,faces,m,c)

def bottle(x,y,z,scale,c,d):
    lathe('Decanter',(x,y,z),[(h*scale,r*scale) for h,r in
          [(0,.064),(.026,.075),(.18,.07),(.225,.032),(.31,.027),(.322,.031)]],glass,c,d)
    lathe('Stopper',(x,y,z+.322*scale),[(0,.026*scale),(.035*scale,.026*scale)],bronze,c,d)

def bar(c,d):
    loft('Continuous curved walnut case',[(2.92,.83,.035,.31),(3.12,.89,.11,.34),(3.12,.89,1.02,.34)],wood,c,d)
    loft('Bronze toe kick',[(3.14,.91,.052,.34),(3.14,.91,.12,.34)],bronze,c,d)
    loft('Counter',[(3.24,1.03,1.01,.37),(3.30,1.10,1.06,.39),(3.24,1.03,1.12,.37)],stone,c,d)
    for i,x in enumerate((-.95,-.67,.57,.92,1.19)):
        bottle(x,.18,1.12,.74+(i%3)*.13,c,d)
    for x in (-.22,.02,.24):
        lathe('Tumbler',(x,-.14,1.12),[(0,.045),(.11,.053),(.11,.043),(.012,.035)],glass,c,d)
    box('Serving tray',(-.80,-.16,1.14),(.45,.23,.04),bronze,c,d)

def backbar(c,d):
    box('Panel',(0,.13,1.15),(2.62,.23,2.26),wood,c,d)
    for z in (.55,1.10,1.67,2.23):
        box('Shelf',(0,-.14,z),(2.61,.48,.075),wood,c,d)
        box('Shelf light',(0,-.34,z-.043),(2.34,.022,.017),light,c,d,.005)
        if z<2:
            for i in range(3):
                bottle(-.82+i*.82,-.15,z+.04,.64+(.13*(i%3)),c,d)
    for x in (-1.27,1.27):
        box('Frame stile',(x,-.13,1.16),(.09,.47,2.31),bronze,c,d)

def stool(c,d):
    lathe('Bronze pedestal',(0,0,0),[(0,.25),(.04,.25),(.075,.15),(.09,.07),(.72,.05)],bronze,c,d)
    loft('Seat cushion',[(.47,.44,.67,.16),(.50,.47,.71,.17),(.48,.45,.79,.17)],cloth,c,d)
    box('Curved back',(0,.19,.93),(.48,.10,.30),cloth,c,d,.047)

def bed(c,d):
    loft('Wrapped bed base',[(1.71,2.24,.035,.17),(1.88,2.38,.10,.23),(1.88,2.38,.38,.23)],cloth,c,d)
    box('Padded headboard',(0,1.05,.77),(1.89,.25,1.25),cloth,c,d,.12)
    box('Mattress',(0,-.08,.47),(1.68,2.10,.26),linen,c,d,.115)
    box('Duvet',(0,-.40,.61),(1.70,1.51,.14),cloth,c,d,.069)
    box('Folded blanket',(0,-.81,.685),(1.61,.52,.035),rug,c,d,.017)
    for x in (-.43,.43):
        box('Pillow',(x,.67,.65),(.68,.43,.16),linen,c,d,.074,.09)

def cabinet_build(c,d,w,h,rows):
    loft('Case',[(w-.10,.48,.03,.06),(w,.55,.09,.10),(w,.55,h-.05,.10)],wood,c,d)
    box('Stone cap',(0,0,h-.02),(w+.06,.61,.067),stone,c,d)
    for i in range(rows):
        z=.13+(i+.5)*(h-.20)/rows
        box('Drawer',(0,-.285,z),(w-.11,.060,(h-.20)/rows-.018),wood,c,d)
        box('Bronze pull',(0,-.328,z+.028),(min(w*.55,.28),.043,.019),bronze,c,d,.008)

def chest(c,d):
    loft('Storage shell',[(1.26,.57,.03,.08),(1.35,.64,.085,.11),(1.35,.64,.54,.11)],case,c,d)
    box('Padded lid',(0,0,.55),(1.37,.66,.11),cloth,c,d,.049)
    for x in (-.47,.47):
        box('Lid band',(x,0,.608),(.042,.63,.012),bronze,c,d,.005)
        box('Front band',(x,-.324,.32),(.042,.02,.50),bronze,c,d,.005)
    box('Lock housing',(0,-.345,.47),(.105,.04,.105),bronze,c,d,.014)

def desk(c,d):
    loft('Rounded walnut worktop',[(2.15,.79,.73,.14),(2.24,.86,.78,.17),(2.19,.82,.82,.15)],wood,c,d)
    box('Desk pedestal',(-.77,.02,.37),(.52,.67,.69),wood,c,d,.07)
    box('Return leg',(.89,.17,.38),(.11,.49,.72),bronze,c,d)
    for x in (-.53,.12):
        box('Display frame',(x,.20,1.22),(.63,.055,.40),case,c,d)
        box('Galactic display',(x,.168,1.22),(.58,.009,.35),display,c,d,.004)
        for j in range(4 if d else 2):
            box('Status readout',(x-.15,.161,1.13+j*.052),(.15+j*.031,.005,.009),light,c,d,.002)
        box('Monitor riser',(x,.22,.96),(.055,.07,.21),bronze,c,d)
    box('PC tower',(.77,.10,1.12),(.34,.49,.60),case,c,d)
    box('Tinted side window',(.77,-.148,1.13),(.29,.012,.48),glass,c,d)
    for i in range(3):
        lathe('Amber fan',(.75+i*.043,-.162,1.02+i*.095),[(0,.034),(.012,.034)],light,c,d)
    box('Keyboard',(-.18,-.26,.838),(.51,.155,.033),case,c,d,.015)
    box('Mouse',(.25,-.28,.841),(.083,.12,.035),bronze,c,d,.017)

def shelves(c,d):
    for z in (.59,1.04,1.51):
        box('Floating walnut shelf',(0,0,z),(1.58,.36,.058),wood,c,d)
        for i in range(5):
            h=.19+(i%3)*.037
            box('Bound volume',(-.65+i*.071,.025,z+.028+h/2),(.06,.21,h),[linen,case,red][i%3],c,d,.009)
        bottle(.53,.025,z+.028,.68,c,d)
        box('Amber strip',(0,-.16,z-.03),(1.40,.018,.014),light,c,d,.004)

def painting(c,d,m):
    box('Gilt outer frame',(0,0,.43),(1.43,.075,.85),bronze,c,d,.025)
    box('Recessed artwork',(0,-.041,.43),(1.31,.014,.73),m,c,d,.006)

def planter(c,d,kind):
    if kind in ('palm','fern'):
        loft('Tapered stone planter',[(.54,.54,0,.08),(.65,.65,.49,.10),(.68,.68,.55,.10)],stone,c,d)
    else:
        lathe('Fluted ceramic planter',(0,0,0),[(0,.25),(.055,.31),(.23,.36),(.47,.32),(.53,.30)],bronze,c,d)
    lathe('Soil',(0,0,.51),[(0,.278),(.03,.28)],case,c,d)
    tall={'palm':1.15,'fern':.39,'scarlet':.73,'vine':.31,'bonsai':.64}[kind]
    lathe('Central stems',(0,0,.54),[(0,.046),(tall,.02)],wood,c,d)
    count=(17 if d else 9)
    for i in range(count):
        a=i*2.39996
        length=(.35+.11*(i%4))*(1.3 if kind=='palm' else .8)
        z=.54+tall*(.38+.58*(i%5)/4)
        drop=.34 if kind=='vine' else .10
        span=.12 if kind in ('scarlet','palm') else .065
        dx,dy=math.cos(a),math.sin(a)
        p=[(0,0,z),(dx*length*.42-dy*span,dy*length*.42+dx*span,z+.12),
           (dx*length,dy*length,z-drop),(dx*length*.42+dy*span,dy*length*.42-dx*span,z+.12),
           (dx*length*.43,dy*length*.43,z+.15)]
        faces=[(0,1,4),(1,2,4),(2,3,4),(3,0,4)]
        mesh('Veined foliage',p,faces+[tuple(reversed(f)) for f in faces],red if kind=='scarlet' else (leaf if i%3 else fern),c)

def lamp(c,d,tall=False):
    h=1.56 if tall else .53
    lathe('Weighted base',(0,0,0),[(0,.18),(.035,.18),(.057,.12),(.07,.04),(h,.032)],bronze,c,d)
    lathe('Diffuser',(0,0,h),[(0,.185),(.025,.185),(.14,.105),(.155,.055)],light,c,d)
    lathe('Shade',(0,0,h+.015),[(0,.20),(.04,.20),(.16,.105),(.17,.07)],case,c,d)

def fan_unit(c,d):
    lathe('Ceiling mount',(0,0,0),[(0,.105),(.055,.105),(.14,.037),(.24,.037),(.26,.16),(.34,.16)],bronze,c,d)
    for i in range(5):
        a=i*math.tau/5
        obj=box('Swept blade',(.36*math.cos(a),.36*math.sin(a),.29),(.56,.145,.027),wood,c,d,.012)
        obj.rotation_euler.z=a+.16
    lathe('Frosted fan light',(0,0,.34),[(0,.13),(.03,.14),(.075,.092),(.085,.05)],light,c,d)
    # Preserve the floor-placement origin while putting the mount at the top.
    from mathutils import Matrix
    flip=Matrix.Translation((0,0,.425)) @ Matrix.Rotation(math.pi,4,'X')
    bpy.context.view_layer.update()
    for part in c.objects:
        part.matrix_world=flip @ part.matrix_world

tatooine=material('tatooine_canvas',(.55,.29,.11),.8)
fleet=material('fleet_canvas',(.15,.23,.35),.8)
models=[
 ('bar','Stocked Imperial Bar',bar),('backbar','Stocked Imperial Backbar',backbar),
 ('stool','Imperial Bar Stool',stool),('bed','Imperial Upholstered Bed',bed),
 ('dresser','Imperial Walnut Dresser',lambda c,d:cabinet_build(c,d,1.59,.89,3)),
 ('nightstand','Imperial Nightstand',lambda c,d:cabinet_build(c,d,.56,.61,2)),
 ('chest','Imperial Storage Chest',chest),('desk','Imperial Gaming Desk',desk),
 ('shelves','Stocked Imperial Display Shelves',shelves),
 ('bedroom_rug','Imperial Bedroom Rug',lambda c,d:loft('Bordered carpet',[(2.67,3.12,0,.13),(2.68,3.13,.024,.13),(2.64,3.09,.027,.13)],rug,c,d)),
 ('spaceport_art','Tatooine Spaceport Painting',lambda c,d:painting(c,d,tatooine)),
 ('fleet_art','Imperial Fleet Painting',lambda c,d:painting(c,d,fleet)),
 ('table_lamp','Imperial Table Lamp',lamp),('floor_lamp','Imperial Floor Lamp',lambda c,d:lamp(c,d,True)),
 ('ceiling_fan','Imperial Ceiling Fan',fan_unit),
]+[(kind,f'Imperial {kind.title()} Planter',lambda c,d,k=kind:planter(c,d,k)) for kind in ('palm','fern','scarlet','vine','bonsai')]

catalog = {"imperial_mansion_decor_" + key: make for key, title, make in models}

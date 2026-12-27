import math
from kit import rounded_box, mesh, loft, cloth, seam, bronze, light, stone, rug, screen, case


def upholstery(col,seats,detail):
    width=2.76 if seats==3 else 1.14
    step=.78 if seats==3 else 0
    count=range(-1,2) if seats==3 else [0]
    loft('Recessed bronze plinth',[(width-.19,.82,.017,.11),(width-.10,.91,.043,.11),
        (width-.10,.91,.079,.11),(width-.19,.82,.097,.11)],bronze,col,detail)
    loft('Amber toe-kick',[(width-.095,.914,.039,.11),(width-.095,.914,.051,.11)],light,col,detail)
    loft('Continuous upholstered base',[(width-.09,.92,.084,.16),(width,1.00,.13,.17),
        (width,1.00,.285,.17),(width-.10,.91,.34,.15)],cloth,col,detail)
    rounded_box('Tapered continuous back',(0,.387,.64),(width-.18,.22,.67),.105,cloth,col,detail,.14)
    for side in (-1,1):
        # Swept arms rise into the backrest instead of reading as block ends.
        centers=[(-.474,.43,.46),(-.452,.445,.84),(-.408,.46,1),(-.31,.48,1),(-.10,.51,1),(.13,.59,1),(.32,.72,1),(.42,.76,.86)]
        vertices=[]
        edges=12 if detail else 6
        for y,z,scale in centers:
            for j in range(edges):
                angle=j*math.tau/edges
                vertices.append((side*(width/2-.10)+.105*scale*math.cos(angle),y,z+.162*scale*math.sin(angle)))
        faces=[tuple(reversed(range(edges))),tuple(range((len(centers)-1)*edges,len(centers)*edges))]
        for i in range(len(centers)-1):
            faces.extend((i*edges+j,i*edges+(j+1)%edges,(i+1)*edges+(j+1)%edges,(i+1)*edges+j) for j in range(edges))
        mesh('Swept upholstered arm',vertices,faces,cloth,col)
    for i in count:
        cushion_width=.755 if seats==3 else .74
        rounded_box('Seat cushion',(i*step,-.115,.38),(cushion_width,.70,.235),.103,cloth,col,detail)
        rounded_box('Lumbar back cushion',(i*step,.265,.704),(cushion_width,.245,.56),.111,cloth,col,detail,.19)
        if detail:
            rounded_box('Seat front piping',(i*step,-.452,.403),(cushion_width-.09,.028,.018),.008,seam,col,detail)
            rounded_box('Back cushion lower piping',(i*step,.153,.497),(cushion_width-.14,.016,.018),.008,seam,col,detail)

def table(col,detail):
    loft('Floating beveled stone top',[(1.50,.75,.384,.07),(1.80,.91,.435,.085),
        (1.80,.91,.481,.085),(1.76,.88,.494,.08)],stone,col,detail)
    loft('Tapered stone pedestal',[(1.29,.59,.061,.07),(1.28,.59,.095,.07),
        (1.50,.72,.386,.08)],stone,col,detail)
    loft('Bronze table plinth',[(1.28,.59,.018,.07),(1.34,.63,.040,.07),(1.34,.63,.082,.07)],bronze,col,detail)
    loft('Recessed table light',[(1.344,.634,.040,.07),(1.344,.634,.053,.07)],light,col,detail)

def cabinet(col,detail):
    loft('Slab sideboard casing',[(1.90,.46,.074,.055),(1.98,.50,.107,.06),
        (1.98,.50,.78,.06),(1.95,.48,.812,.055)],stone,col,detail)
    loft('Cabinet bronze plinth',[(1.81,.40,.015,.05),(1.86,.43,.042,.05),(1.86,.43,.085,.05)],bronze,col,detail)
    loft('Cabinet toe-kick',[(1.864,.434,.042,.05),(1.864,.434,.053,.05)],light,col,detail)
    for i in range(4):
        x=(i-1.5)*.478
        rounded_box('Flush cabinet front',(x,-.255,.444),(.456,.027,.634),.013,stone,col,detail)
        rounded_box('Recessed pull',(x,-.272,.714),(.108,.018,.014),.004,bronze,col,detail)

def carpet(col,detail):
    loft('Dense woven rug',[(3.56,2.33,.004,.102),(3.60,2.37,.012,.108),
        (3.58,2.35,.020,.106)],rug,col,detail)

def roster(col,detail):
    rounded_box('Wall mount',(0,.048,.52),(1.26,.12,.73),.068,case,col,detail)
    rounded_box('Beveled monitor housing',(0,-.039,.52),(1.47,.15,.88),.071,case,col,detail)
    rounded_box('Screen frame',(0,-.120,.555),(1.34,.04,.73),.048,bronze,col,detail)
    rounded_box('Roster display glass',(0,-.147,.557),(1.28,.022,.665),.033,screen,col,detail)
    rounded_box('Amber status strip',(0,-.121,.135),(.68,.032,.031),.012,light,col,detail)

models=[
 ('imperial_lounge_couch',lambda col,d:upholstery(col,3,d),(-.62,.84,0)),
 ('imperial_lounge_chair',lambda col,d:upholstery(col,1,d),(1.65,.64,0)),
 ('imperial_lounge_table',table,(-.45,-.52,0)),
 ('imperial_lounge_sideboard',cabinet,(.87,1.83,0)),
 ('imperial_lounge_rug',carpet,(0,-.15,0)),
 ('old_flurry_roster_display',roster,(0,3.3,0)),

]
catalog = {key: make for key, make, at in models}

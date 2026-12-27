"""Crafting Warehouse. Returns the artwork and smooth walking surface separately."""
from commons import normal, strip


START, RUN, END, REAR = -3.2, 3.64, .44, 3.44
DECK, TURN, OFFICE = .52, 2.62, 4.72
DY, DZ = 2.10/11, RUN/11
DARK, BLUE, DECK_TILE, GOLD, STEEL = 1, 2, 3, 7, 8
# The original 3x3 atlas contains individual rectangular panels. Inset each
# sample to avoid drawing frames from adjoining panels at lower mip levels.

def artwork():
    faces = []

    def quad(vertices, slot, desired, tag, span=(1,1), level=3):
        face = normal(*vertices[:3])
        if sum(a*b for a,b in zip(face, desired)) < 0:
            origin = vertices[0]
            vertices = list(reversed(vertices[1:]))
            # Keep the leading corner when changing the winding.
            vertices = [origin] + vertices
        uv = [((slot%3*680+340+u*326*span[0])/2048,
               (slot//3*680+340+v*326*span[1])/2048)
              for u,v in ((-1,1),(-1,-1),(1,-1),(1,1))]
        n = normal(*vertices[:3])
        points = [(*p,*n,*tex) for p,tex in zip(vertices,uv)]
        faces.append((slot,tag,level,points))

    def box(_,lo,hi,slot,level,tag):
        x,y,z = lo
        X,Y,Z = hi
        beam((x+X)/2,z,y,Z,y,X-x,Y-y,slot,level)
    def top(x,X,z,Z,y,slot=DECK_TILE):
        quad([(x,y,z),(x,y,Z),(X,y,Z),(X,y,z)],slot,(0,1,0),'tread',
             (min(1,(X-x)/3),min(1,abs(Z-z)/3)))

    def end(x,X,z,y,Y,slot,side):
        quad([(x,y,z),(x,Y,z),(X,Y,z),(X,y,z)],slot,(0,0,side),'face',
             (min(1,(X-x)/3),min(1,(Y-y)/3)))

    def side(x,z,Z,y,Y,direction,slot=DARK):
        if Y-y<1e-6:return
        quad([(x,y,z),(x,Y,z),(x,Y,Z),(x,y,Z)],slot,(direction,0,0),'side',
             (min(1,(Z-z)/3),min(1,(Y-y)/3)))

    def beam(x,z,y,Z,Y,width,height,slot,detail=3):
        """Shear a box so that corners meet at vertical cross-sections."""
        assert Z>z
        a,b=x-width/2,x+width/2
        corners=([(a,y,z),(b,y,z),(b,y+height,z),(a,y+height,z),
                          (a,Y,Z),(b,Y,Z),(b,Y+height,Z),(a,Y+height,Z)])
        for ids,n in [([0,3,2,1],(0,0,-1)),([4,5,6,7],(0,0,1)),([4,7,3,0],(-1,0,0)),
                      ([1,2,6,5],(1,0,0)),([3,7,6,2],(0,1,0)),([4,0,1,5],(0,-1,0))]:
            # Rail ends are concealed by posts except for the capped foot.
            if n[2] and z==END:continue
            quad([corners[i] for i in ids],slot,n,'rail',(.86,.47),detail)

    def upright(x,z,y):
        box('I',(x-.038,y-.132,z-.038),(x+.038,y+1.05,z+.038),STEEL,3,'rail upright')

    def guard(x,z,y,Z,Y,n,omit_first=False):
        # Thin gunmetal stringer conceals the sawtooth ends and seats every post.
        beam(x,z,y-.19,Z,Y-.19,.099,.31,BLUE)
        beam(x,z,y+1.034,Z,Y+1.034,.084,.067,GOLD)
        beam(x,z,y+.52,Z,Y+.52,.049,.054,STEEL,2)
        for i in range(int(omit_first),n+1):
            f=i/n
            upright(x,z+f*(Z-z),y+f*(Y-y))

    # Each riser straddles the physical plane by half a rise. Ground already
    # has its half-tread in Base_Deck. Leave the original office deck intact.
    for i in range(12):
        a=START+max(0,(i-.5)*DZ)
        b=START+min(RUN,(i+.5)*DZ)
        low=DECK+i*DY
        high=OFFICE-i*DY
        if i:
            top(10.4,13.4,a,a+.038,low,GOLD)
            top(10.4,13.4,a+.038,b,low)
            end(10.4,13.4,a,low-DY,low-.032,DARK,-1)
            end(10.4,13.4,a,low-.032,low,GOLD,-1)
            side(10.4,a,b,DECK,low,-1)
        # Closed divider and west face of the upper flight. Keep the edges
        # of the lower and upper rails separate all the way to the landing.
        if i:top(13.4,13.53,a,b,low,BLUE)
        side(13.53,a,b,low,high,-1,BLUE)
        top(13.53,14,a,b,high,BLUE)
        if i:
            end(13.4,13.53,a,low-DY,low,BLUE,-1)
            end(13.53,14,a,high,high+DY,BLUE,1)
        if i<11:
            top(14,17,a,b-.038,high)
            top(14,17,b-.038,b,high,GOLD)
            end(14,17,b,high-DY,high-.032,DARK,1)
            end(14,17,b,high-.032,high,GOLD,1)
        else:
            top(14,17,a,b,high)
    # Flush connection to the office slab. No skin behind or on the slab.
    for a,b in [(13.53,14),(14,17)]:
        end(a,b,START,DECK,4.42,BLUE if a<14 else DARK,-1)
    for a,b in [(10.4,13.4),(13.4,14),(14,17)]:
        top(a,b,END,REAR,TURN)
        end(a,b,REAR,DECK,TURN-.17,DARK,1)
        end(a,b,REAR,TURN-.17,TURN,BLUE,1)
    side(10.4,END,REAR,DECK,TURN,-1)
    for x in (10.35,13.45):
        guard(x,START,DECK,END,TURN,4)
    guard(13.95,START,OFFICE,END,TURN,4)
    guard(10.35,END,TURN,REAR+.05,TURN,3,True)
    # Existing east wall forms the fourth guard. Return rail sits outside
    # the flat turn. Its end terminates inside that wall.
    for h,H,slot,lod in [(-.19,.12,BLUE,3),(.52,.574,STEEL,2),(1.034,1.101,GOLD,3)]:
        half=.06 if h<0 else .028 if h<1 else .04
        box('I',(10.389,TURN+h,3.49-half),(17.01,TURN+H,3.49+half),slot,lod,'return')
    for i in range(1,6):
        upright(10.35+6.65*i/6,3.49,TURN)

    return faces


START, JOIN, BACK = -3.20, 0.44, 3.44
RUN, RISE, STEPS = 3.64, 2.10, 11
INSET = .38  # above 0.60 * (2.10 / 3.64) for the conservative horizontal clearance test


def collision():
    parts = []
    def box(left, right, near, far, high):
        parts.append(((left, -.15, near), (right, high, far)))

    # Each primitive stops below the lower of its two end heights. The FLR
    # supplies smooth contact in both directions. Never collide with a riser.
    for i in range(STEPS):
        a = START + RUN * i / STEPS
        b = START + RUN * (i + 1) / STEPS
        h0, h1 = RISE * i / STEPS, RISE * (i + 1) / STEPS
        box(10.4, 13.4, a, b, DECK + h0 - INSET)
        box(14, 17, a, b, OFFICE - h1 - INSET)
        box(10.305, 10.395, a, b, DECK + h1 + 1.10)
        # The space between the two rails is filled and inaccessible.
        box(13.405, 13.995, a, b, OFFICE - h0 + 1.10)
    box(10.4, 17, JOIN, BACK, TURN - INSET)
    box(10.305, 10.395, JOIN, BACK + .095, TURN + 1.10)
    box(10.395, 17, BACK + .005, BACK + .095, TURN + 1.10)
    # Existing east wall is at X 17. The full 3 m landing is clear inside.

    lip = START - .60
    # Replace the old office slab with all three pieces.
    return parts + [
        ((8, 4.42, -9.2), (14, 4.64, START)),
        ((14, 4.42, -9.2), (17, 4.64, lip)),
        ((14, 4.24, lip), (17, OFFICE - INSET, START)),
    ]


def floor():
    yield from strip([10.4, 13.4], START, JOIN, DECK, TURN)
    yield from strip([10.4, 13.4, 14, 17], JOIN, BACK, TURN, TURN)
    yield from strip([14, 17], START, JOIN, OFFICE, TURN)
    # Preserve the .15 m doorway sill and all office faces.
    yield from strip([14, 17], -3.35, START, OFFICE, OFFICE)
    yield from strip([8.17, 14, 17], -9.17, -3.35, OFFICE, OFFICE)
    yield from strip([10.4, 17], BACK, 17.3, DECK, DECK)


def build():
    return dict(quads=artwork(), boxes=collision(), floor=list(floor()),
                route=[(11.9,DECK,START), (11.9,TURN,JOIN),
                       (11.9,TURN,JOIN+1.5), (15.5,TURN,JOIN+1.5),
                       (15.5,TURN,JOIN), (15.5,OFFICE,START)],
                terminal=dict(cell="warehouse", xyz=[9.65,.52,-8.6], heading_degrees=0))

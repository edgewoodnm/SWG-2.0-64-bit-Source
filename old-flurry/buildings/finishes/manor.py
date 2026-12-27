"""Gothic Manor. Keep the upper gallery and the surrounding room intact."""
import math
from commons import normal, strip


N=11
START=-10
RUN=math.sqrt(12)
END=START+RUN
REAR=END+2.8
DZ=RUN/N
DY=2/N
STONE,WALL,GLASS,IRON,OAK,RUG=range(6)
JOIN, BACK = END, REAR
INSET = .38


def artwork():
    geo = [([],[]) for _ in range(6)]
    def face(slot,pts,desired,uv=None):
        v,t=geo[slot]
        n=normal(*pts[:3])
        dot=sum(a*c for a,c in zip(n,desired))
        assert abs(dot)>.15
        if dot<0:
            pts=list(reversed(pts))
            if uv is not None:uv=list(reversed(uv))
            n=tuple(-i for i in n)
        if uv is None:
            axis=max(range(3),key=lambda i:abs(n[i]))
            uv=[((x if axis else z)/4,1-(z if axis==1 else y)/4) for x,y,z in pts]
        j=len(v)
        v.extend((*p,*n,*tex) for p,tex in zip(pts,uv))
        t.extend([(j,j+k,j+k+1) for k in range(1,len(pts)-1)])
    def top(x,X,z,Z,y,slot=STONE,uv=None):
        face(slot,[(x,y,z),(X,y,z),(X,y,Z),(x,y,Z)],(0,1,0),uv)
    def side(x,z,Z,y,Y,d,slot=WALL):
        if Y-y>1e-6:face(slot,[(x,y,z),(x,y,Z),(x,Y,Z),(x,Y,z)],(d,0,0))
    def end(x,X,z,y,Y,d,slot=WALL,uv=None):
        if Y-y>1e-6:face(slot,[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z)],(0,0,d),uv)
    def beam(slot,x,X,z,Z,y,Y,h):
        # A rail has vertical cut ends, so handrails match the newels exactly.
        assert X>x and Z>z and h>0
        a,b0,c,d=(x,y,z),(X,y,z),(X,Y,Z),(x,Y,Z)
        A,B,C,D=[(u,v+h,w) for u,v,w in (a,b0,c,d)]
        face(slot,[a,b0,c,d],(0,-1,0))
        face(slot,[A,B,C,D],(0,1,0))
        face(slot,[a,A,D,d],(-1,0,0))
        face(slot,[b0,c,C,B],(1,0,0))
        end(x,X,z,y,y+h,-1,slot)
        end(x,X,Z,Y,Y+h,1,slot)
    def post(x,z,y,large=False):
        width=.073 if large else .034
        endY=y+(1.125 if large else .99)
        beam(OAK if large else IRON,x-width,x+width,z-width,z+width,max(.995,y-.109),max(.995,y-.109),endY-max(.995,y-.109))
        if large:
            for height in (.125, .84,1.10):
                beam(IRON,x-.087,x+.087,z-.087,z+.087,y+height,y+height,.048)
            apex=(x,y+1.272,z)
            square=[(x+a*.085,y+1.148,z+c*.085) for a,c in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            for i,n in enumerate([(0,0,-1),(1,0,0),(0,0,1),(-1,0,0)]):
                face(OAK,[square[i],square[(i+1)%4],apex],n)
        else:
            for height in [.27,.74]:beam(IRON,x-.049,x+.049,z-.049,z+.049,y+height,y+height,.055)
    # Flagstone stair cheeks with lighter limestone noses and an inset
    # burgundy runner. No overlapping overlay on the walk surface.
    for i in range(N+1):
        z=START+max(0,i-.5)*DZ
        Z=START+min(N,i+.5)*DZ
        lo=1+i*DY
        hi=5-i*DY
        side(-4.6,z,Z,1,lo,-1)
        side(-.5,z,Z,lo,hi,-1)
        side(4.6,z,Z,1,hi,1)
        top(-.5,.5,z,Z,hi,WALL)
        if i:end(-.5,.5,z,hi,hi+DY,1)
        for x,X,y,sgn in [(-4.6,-.5,lo,-1),(.5,4.6,hi,1)]:
            if sgn==-1 and i==0:continue # retained ground
            mid=(x+X)/2
            l,r=mid-.97,mid+.97
            edge=z if sgn==-1 else Z
            has_riser=sgn==-1 or i<N
            for left,right in [(x,l),(r,X)]:
                if has_riser:
                    if sgn==-1:
                        top(left,right,z,z+.043,y,WALL)
                        top(left,right,z+.043,Z,y)
                    else:
                        top(left,right,z,Z-.043,y)
                        top(left,right,Z-.043,Z,y,WALL)
                    end(left,right,edge,y-DY,y-.038,sgn,STONE)
                    end(left,right,edge,y-.038,y,sgn,WALL)
                else:top(left,right,z,Z,y)
            top(l,r,z,Z,y,RUG,[(0,.32),(1,.32),(1,.51),(0,.51)])
            if has_riser:end(l,r,edge,y-DY,y,sgn,RUG,[(0,.51),(1,.51),(1,.64),(0,.64)])
    # Upper flight tucks into the original gallery slab whose underside is 4.7.
    end(-.5,4.6,START,1,4.7,-1)
    for x,X in [(-5,-4.6),(4.6,5)]:end(x,X,END,1,3,-1)
    for x,d in [(-5,-1),(5,1)]:side(x,END,REAR,1,3,d)
    end(-5,5,REAR,1,3,1)
    for x,X in [(-5,-3.52),(3.52,5)]:top(x,X,END,REAR,3)
    top(-3.52,3.52,END,REAR-.59,3,RUG,[(0,1),(1,1),(1,0),(0,0)])
    top(-3.52,3.52,REAR-.59,REAR,3)
    # A stone plinth and panelled oak apron finish the side facing the fireplace.
    for y,h,slot in [(1,.16,STONE),(2.77,.14,OAK),(2.91,.074,STONE)]:
        beam(slot,-5.025,5.025,REAR-.01,REAR+.057,y,y,h)
    for x in (-4.83,-2.43,0,2.43,4.83):
        beam(WALL,x-.105,x+.105,REAR-.01,REAR+.052,1.16,1.16,1.61)
        for y in (1.17,2.61):beam(STONE,x-.14,x+.14,REAR-.016,REAR+.075,y,y,.141)
    for x in (-4.6,-.5,.5,4.6):
        # Leave the decorated entry clear. The upper gallery posts survive from the old mesh.
        lower=x<0
        a=START+.5 if lower else START
        lo=1+1/math.sqrt(12) if lower else 5
        beam(OAK,x-.065,x+.065,a,END,lo+.94,3.94,.12)
        beam(IRON,x-.048,x+.048,a,END,lo-.084,2.916,.186)
        for j in range(0 if lower else 1,9):
            t=j/8
            post(x,a+(END-a)*t,lo+(3-lo)*t,j in (0,8))
    # Match the original six collision rails without coincident corner faces.
    for x in (-4.96,4.96):
        beam(OAK,x-.065,x+.065,END+.04,REAR-.04,3.94,3.94,.12)
        for j in range(8):post(x,END+.04+2.72*j/7,3,j in (0,7))
    for l,r,z in [(-4.96,4.96,REAR-.04),(-4.96,-4.6,END+.04),(-.5,.5,END+.04),(4.6,4.96,END+.04)]:
        beam(OAK,l+.069,r-.069,z-.065,z+.065,3.94,3.94,.12)
        n=math.ceil((r-l)/.43)
        for j in range(1,n):post(l+(r-l)*j/n,z,3)

    return dict(zip(("stone","wall","glass","iron","oak","rug"), geo))


def collision():
    parts=[]
    def wall(x, X, z, Z, h):
        parts.append(((x, .10, z), (X, h, Z)))

    # Solid landing, with the old visible guard positions above it.
    wall(-5., 5., JOIN, BACK, 3.-INSET)
    # A single high block at the lower foot could clip a passer-by. Stop
    # the side barriers at the actual newels and keep the two risers inset.
    slices = 11
    for i in range(slices):
        a, b = START + RUN*i/slices, START + RUN*(i+1)/slices
        lo, hi = 2*i/slices, 2*(i+1)/slices
        wall(-4.6, -.5, a, b, 1. + lo - INSET)
        wall(.5, 4.6, a, b, 5. - hi - INSET)
        foot = max(a, START + .50)
        if b > foot:
            wall(-4.665, -4.535, foot, b, 1. + hi + 1.06)
        wall(4.535, 4.665, a, b, 5. - lo + 1.06)
        # Close the gap between flights. The lower inside rail starts 50 cm
        # behind the newel line, the upper rail is flush with the gallery.
        wall(-.5, .565, a, b, 5. - lo + 1.06)
        if b > foot:
            wall(-.565, -.5, foot, b, 1. + hi + 1.06)

    return parts


def replacement():
    low = [-4.6, -1.7, -.5]
    high = [.5, 1.7, 3.925, 4.6]
    yield from strip(low, START, JOIN, 1, 3)
    yield from strip(high, START, JOIN, 5, 3)
    yield from strip([-5] + low + high + [5], JOIN, BACK, 3, 3)
    # Restore the missing ground beneath the former lower ramp. Preserve
    # edge splits at all old wing intersections. No deck under the new base.
    rows = [BACK, 4.87, 5.13, 7., 11.]
    for a, b in zip(rows, rows[1:]):
        yield from strip(low + high, a, b, 1, 1)
    for sign, outside in ((-1, -6), (1, 5.275)):
        for edge, turn in ((-8.5, JOIN), (4.87, BACK)):
            ring = [(4.6*sign, 1, edge), (4.6*sign, 1, turn), (5*sign, 1, turn),
                    (5*sign, 1, -5.8), (outside, 1, -5.8)]
            for p, q in zip(ring, ring[1:]):
                yield (outside, 1, edge), p, q


def build():
    return dict(indexed_mesh=artwork(), boxes=collision(), floor=list(replacement()),
                route=[(-2.55,1,START), (-2.55,3,JOIN),
                       (-2.55,3,JOIN+1.4), (2.55,3,JOIN+1.4),
                       (2.55,3,JOIN), (2.55,5,START)],
                landing_guard_translation=[0,-.65,JOIN-11])

"""Republic City Hall architectural mesh builder. Native metres +Y up, +Z entry.
Blender 3.6, io_scene_swg. Run palette.py separately with licensed local shaders.
"""
from pathlib import Path
import sys, json, shutil
from math import cos, sin, pi, sqrt
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT.parent/'geometry'),*bpy.utils.script_paths(subdir='addons')]
from io_scene_swg import swg_types as swg, extents, vertex_buffer_format as vf
from palette import *
import cells as c


UP=(0,1,0)
DOWN=(0,-1,0)
F=[]
NAMES={}
def face(m,pts,aim):
    n=(Vector(pts[1])-Vector(pts[0])).cross(Vector(pts[2])-Vector(pts[0]))
    assert n.length>1e-7 and abs(n.dot(Vector(aim)))>1e-8,(pts,aim)
    if n.dot(Vector(aim))<0:
        pts=list(reversed(pts))
        n=-n
    n.normalize()
    F.append((m,tuple(pts),tuple(n)))

def deck(m,a,b,z,Z,y,Y=None,aim=UP):
    if Y is None:Y=y
    face(m,[(a,y,z),(a,Y,Z),(b,Y,Z),(b,y,z)],aim)

def block(m,a,b,z,Z,y,Y,drop=0,base=True):
    deck(m,a,b,z,Z,Y,Y+drop)
    if base:deck(m,a,b,z,Z,y,y+drop,DOWN)
    for x,d in ((a,-1),(b,1)):
        face(m,[(x,y,z),(x,Y,z),(x,Y+drop,Z),(x,y+drop,Z)],(d,0,0))
    for w,d,h in ((z,-1,0),(Z,1,drop)):
        face(m,[(a,y+h,w),(b,y+h,w),(b,Y+h,w),(a,Y+h,w)],(0,0,d))

class Plane:
    def __init__(self,axis,v,s):
        self.ax=axis
        self.v=v
        self.s=s
        self.n=(0,0,s) if axis=='X' else (s,0,0)
    def p(self,x,y,t=0):
        v=self.v+self.s*t
        return (x,y,v) if self.ax=='X' else (v,y,x)
    def plate(self,m,a,b,y,Y,t=0):
        if a+.0001<b and y+.0001<Y:
            face(m,[self.p(a,y,t),self.p(b,y,t),self.p(b,Y,t),self.p(a,Y,t)],self.n)
    def trim(self,m,a,b,y,Y,t,w):
        if b<=a:return
        self.plate(m,a,b,y,Y,w)
        self.reveal(m,a,b,y,Y,t,w,False)
    def reveal(self,m,a,b,y,Y,t,w,inward=True,door=False):
        for x,d in ((a,1),(b,-1)):
            d=d if inward else -d
            face(m,[self.p(x,y,t),self.p(x,Y,t),self.p(x,Y,w),self.p(x,y,w)],(d,0,0) if self.ax=='X' else (0,0,d))
        for h,d in ((y,1),(Y,-1)):
            if door and d==1:continue
            face(m,[self.p(a,h,t),self.p(b,h,t),self.p(b,h,w),self.p(a,h,w)],(0,d if inward else -d,0))
    def ring(self,m,x,y,r,R,t,n=32):
        def pt(i,h):
            a=i*2*pi/n
            return self.p(x+cos(a)*h,y+sin(a)*h,t)
        for i in range(n):
            face(m,[pt(i,r),pt(i+1,r),pt(i+1,R),pt(i,R)],self.n)
    def insignia(self,x,y,r,t,m=IV,n=32):
        self.ring(m,x,y,r*.895,r,t,n)
        for i in range(8):
            a=pi*i/4
            def p(u,v):
                return self.p(x+r*(u*cos(a)-v*sin(a)),y+r*(u*sin(a)+v*cos(a)),t+.008)
            face(m,[p(.10,-.107),p(.72,-.052),p(.72,.052),p(.10,.107)],self.n)
            face(m,[p(.71,-.052),p(.85,-.155),p(.85,.155),p(.71,.052)],self.n)
        self.ring(m,x,y,r*.03,r*.21,t+.016,16)
    def edge(self,m,a,b,y,Y,w,t,bottom=True):
        self.plate(m,a-w,b+w,Y,Y+w,t)
        self.plate(m,a-w,a,y,Y,t)
        self.plate(m,b,b+w,y,Y,t)
        if bottom:self.plate(m,a-w,b+w,y-w,y,t)
    def cut(self,m,a,b,y,Y,openings):
        # Local strips avoid coincident sheets behind glazing or crossing a sill.
        cuts=sorted(set([a,b]+[x for op in openings for x in op[:2]]))
        for x,X in zip(cuts,cuts[1:]):
            h=y
            for L,R,B,T,*_ in sorted(openings,key=lambda op:op[2]):
                if L<=x and X<=R:
                    assert h<=B+.001 and T<=Y+.001,(x,X,h,B,T,Y)
                    self.plate(m,x,X,h,B)
                    h=T
            self.plate(m,x,X,h,Y)
    def frame(self,a,b,y,Y,kind,k,inside):
        glass=kind=='glass'
        door=kind in ('access','entry')
        # Transparent surface sits inside the wall. Each cell sees one side only.
        if glass:
            self.plate(GLASS,a,b,y,Y,-.23 if inside else -.27)
        if kind=='entry':
            self.reveal(SLATE,a,b,y,Y,-.25,0,True,True)
            self.plate(BLUE,a-.62,b+.62,Y,Y+.64,.05)
            self.trim(SLATE,a-.82,b+.82,Y+.62,Y+.91,0,.39)
            self.plate(CYAN,a-.36,b+.36,Y+.70,Y+.79,.401)
            for u in (a-.38,b+.38):
                self.trim(BLUE,u-.36,u+.36,y,Y+.6,0,.22)
                self.trim(STEEL,u-.18,u+.18,y+.22,Y+.27,.22,.255)
                self.plate(GOLD,u-.078,u+.078,y+.47,Y+.06,.266)
            return
        if k<3 or inside:
            self.reveal(SLATE,a,b,y,Y,(-.23 if inside else -.27) if glass else -.10,.045,True,door)
        self.edge(DEEP,a,b,y,Y,.17,.048,not door)
        if glass and k<3:
            count=3 if b-a>=9 else 2
            for i in range(1,count):
                u=a+(b-a)*i/count
                self.plate(SLATE,u-.05,u+.05,y,Y,-.17)
        if k>=2:
            self.plate(CYAN,a,b,Y+.18,Y+.28,.054)
            return
        if k==0:
            self.edge(STEEL,a-.17,b+.17,y-(.17 if not door else 0),Y+.17,.06,.038,not door)
            for u,d in ((a,1),(b,-1)):
                for h,e in ((Y,-1),(y,1)):
                    if door and e==1:continue
                    face(DEEP,[self.p(u,h,.046),self.p(u+d*.32,h,.046),self.p(u,h+e*.32,.046)],self.n)
                self.plate(GOLD,min(u-d*.105,u-d*.065),max(u-d*.105,u-d*.065),y+.37,Y-.37,.058)
        if k==0:self.trim(BLUE,a-.26,b+.26,Y+.24,Y+.47,0,.20)
        else:self.plate(BLUE,a-.26,b+.26,Y+.24,Y+.47,.14)
        self.plate(CYAN if glass or kind=='overlook' else GOLD,a+.13,b-.13,Y+.322,Y+.394,.221)
        if glass and k==0:self.trim(STEEL,a-.21,b+.21,y-.32,y-.24,0,.15)

def circle(m,x,z,r,R,y,Y,n,sign=1,start=0,arc=2*pi):
    def pos(i,r,h):
        a=start+i*arc/n
        return (x+r*sin(a),h,z+r*cos(a))
    for i in range(n):
        a=start+(i+.5)*arc/n
        aim=(sin(a)*sign,0,cos(a)*sign) if y!=Y else (0,sign,0)
        pts=[pos(i,r,y),pos(i+1,r,y),pos(i+1,R,Y),pos(i,R,Y)]
        face(m,pts[:3] if R==0 else pts,aim)

def wing(m,a,b,z,Z,y,Y):
    block(m,a,b,z,Z,y,Y,base=False)

def approach(k):
    deck(STONE,-12,12,18,20,2)
    deck(STEEL,-1.8,1.8,17.75,18,2)
    deck(STONE,-6,6,24.8,32,.024)
    for x in (-12,12):
        Plane('D',x,1 if x>0 else -1).plate(SLATE,18,20,-1,2)
    for s in (-1,1):
        a,b=sorted((s*6,s*12))
        Plane('X',20,1).plate(SLATE,a,b,-1,1.997)
        if k<3:
            Plane('X',18,1).plate(SLATE,*sorted((s*7,s*12)),-1,2)
            block(STEEL,*sorted((s*7,s*12)),16.04,17.938,1.84,2.58)
            deck(BLUE,*sorted((s*7.17,s*11.84)),16.19,17.77,2.602)
            Plane('D',12*s,s).plate(SLATE,16,18,-1,2)
        x=9*s
        deck(STONE,x-2,x+2,20,32,2,0)
        for u in (s*6.875,s*11.125):
            block(BLUE,u-.125,u+.125,20,32,-.45,2.46,-2,False)
            if k<2:block(IV,u-.15,u+.15,20,32,2.46,2.54,-2,False)
        u=s*6.39
        block(STEEL,u-.31,u+.31,20,24.8,-.48,2.5,-2,False)
        if k<2:deck(CYAN,u-.067,u+.067,20,24.8,2.51,.51)
        for u,z in ((s*5.8,27),(s*11.5,32)):
            if k>1:continue
            block(BLUE,u-.26,u+.26,z-.26,z+.26,-.33,1.44)
            block(GOLD,u-.17,u+.17,z-.29,z+.29,.47,1.32)
    if k>1:
        deck(IV,-6,6,20,24.8,2,0)
    else:
        for i in range(12):
            h=2-i/6
            z=20+(i+1)*.4
            deck(STONE,-6,6,z-.4,z,h)
            p=Plane('X',z,1)
            p.plate(STEEL,-6,6,h-1/6,h)
            for x in (-4.4,4.4):
                p.plate(GOLD,x-.32,x+.32,h-.108,h-.044,.012)
    if k==0:
        for x in (-4.4,4.4):deck(BLUE,x-.16,x+.16,24.8,32,.041)
        circle(BLUE,0,28.35,2.45,0,.034,.034,36)
        circle(IV,0,28.35,1.94,2.14,.045,.045,32)
        for i in range(8):
            a=i*pi/4
            face(IV,[(u*cos(a)+v*sin(a),.053,28.35-u*sin(a)+v*cos(a)) for u,v in ((.1,-.17),(1.76,-.11),(1.76,.11),(.1,.17))],UP)

def crown(k):
    # Graduated drum. The ribs follow the dome between the two lantern rings.
    n=(48,32,16,12)[k]
    def stack(x,z,profile,count=n):
        r,y=profile[0]
        for R,Y,m in profile[1:]:
            circle(m,x,z,r,R,y,Y,count)
            r,y=R,Y
    if k<2:
        profile=[(12.5,13.8),(12.5,14.95,IV),(12.68,15.07,BLUE),(12.68,15.25,SLATE),
                 (12.08,15.5,STONE),(12.08,17.4,DEEP),(12.35,17.65,STEEL),
                 (12.35,17.80,CYAN),(12.5,18.05,BLUE),(12.5,18.43,IV),
                 (11.8,18.64,STONE),(11.6,18.8,BLUE)]
    else:profile=[(12.5,13.8),(12.5,17.8,IV),(12.5,18.04,CYAN),(11.6,18.8,BLUE)]
    rings=[(11.6,18.8),(10.95,20.2),(9.18,21.72),(7.05,22.74),(4.9,23.31),(2.65,23.6)]
    if k>=2:rings=rings[::2]+[rings[-1]]
    stack(0,-5,profile+[(r,y,BLUE) for r,y in rings[1:]]+
          [(2.65,24.03,IV),(2.4,24.28,SLATE),(1.96,24.51,CYAN),(0,24.54,BLUE)])
    if k<3:
        for i in range(12):
            a=i*pi/6
            if k<2:
                for r,R,y,Y,m in ((12.10,12.10,15.63,17.22,ICE),(12.13,12.13,17.10,17.2,GOLD)):
                    circle(m,0,-5,r,R,y,Y,4,1,a+.025,pi/6-.05)
                circle(IV,0,-5,12.24,12.24,15.48,17.53,2,1,a-.03,.06)
            for (r,y),(R,Y) in zip(rings,rings[1:]):
                circle(IV,0,-5,r+.074,R+.074,y+.083,Y+.083,1,1,a-.026,.052)
    stack(0,-5,[(1.6,24.36),(1.28,25.36,IV),(.8,25.7,STEEL),(.56,28.19,BLUE),(.42,28.34,CYAN),(0,30,IV)],8)
    for x in (-22,22):
        for z in ((-17,11) if k<3 else (11,)):
            stack(x,z,[(1.8,13.87),(1.72,15,IV),(1.5,15.3,SLATE),(1.3,15.5,CYAN),
                       (1,15.8,BLUE),(.65,17.45,IV),(0,19.84,STEEL)],8 if k<2 else 5)

def relief(p,u,w,h,H,k):
    # Recessed grille with a narrow overhead wash. All panels stand proud
    # of the wall and avoid the roofline / intermediate belt.
    p.trim(STONE,u-w,u+w,h,H,0,.21)
    p.plate(SLATE,u-w+.13,u+w-.13,h+.20,H-.20,.235)
    p.plate(DEEP,u-w+.21,u+w-.21,h+.29,H-.29,.255)
    for j in range(8 if k==0 else 4):
        y=h+.49+j*(H-h-.98)/(7 if k==0 else 3)
        p.plate(STEEL,u-w+.31,u+w-.31,y-.029,y+.029,.27)
    p.plate(CYAN,u-w+.31,u+w-.31,H-.41,H-.34,.28)

def facade(p,a,b,ops,k):
    if k>1 or b-a<4:return
    # Exterior corner fins, broad blank elevations, and secondary spandrels.
    if not ops:
        count=max(1,round((b-a)/5))
        for j in range(count):
            u=a+(j+.5)*(b-a)/count
            for y in (3.07,9.07):
                if k==0 and (count==1 or j==count//2):
                    relief(p,u,.86,y,y+3.16,k)
                else:
                    p.plate(STONE,u-1.01,u+1.01,y-.18,y+3.36,.057)
                    p.plate(STEEL,u-.54,u+.54,y,y+3.18,.074)
                    p.plate(SLATE,u-.46,u+.46,y+.08,y+3.1,.095)
                    p.plate(GOLD,u-.042,u+.042,y+.27,y+2.9,.116)
    elif p.ax=='D':
        for y in (3.12,9.12):
            if k==0:relief(p,-6.05,.83,y,y+3.14,k)
            else:p.plate(BLUE,-6.72,-5.38,y,y+3.14,.26)
    if p.ax=='X' and p.v==18:
        for u in (-4.49,4.49):
            p.trim(STONE,u-.65,u+.65,8.1,13.08,.08,.31)
            p.plate(BLUE,u-.44,u+.44,8.38,12.83,.332)
            p.plate(GOLD,u-.103,u+.103,8.67,12.52,.352)

def inside(p,i,name,u,V,y,Y):
    # Split up the long central walls with inset-shaped pilasters and a gallery band.
    if name=='grandhall':
        if i!=3:
            p.trim(SLATE,u+.23,V-.23,7.33,7.94,.015,.285)
            p.plate(BRASS,u+.34,V-.34,7.4,7.49,.304)
            p.plate(CYAN,u+.34,V-.34,7.79,7.864,.306)
        else:
            p.trim(SLATE,-9.13,9.13,8.16,8.79,.026,.34)
            p.plate(CYAN,-8.85,8.85,8.56,8.639,.365)
        if i in (0,2):
            for at in (-15.8,-11.4,-7.0,-2.6,1.8):
                p.trim(STONE,at-.55,at+.55,2.06,13.12,.015,.33)
                p.trim(IV,at-.41,at+.41,2.64,12.37,.33,.46)
                for h in (3.04,8.56):
                    p.plate(SLATE,at-.17,at+.17,h,h+3.51,.48)
                    p.plate(GOLD,at-.059,at+.059,h+.21,h+3.30,.497)
                p.trim(BLUE,at-.48,at+.48,7.34,7.96,.33,.53)
            for at in (-13.6,-9.2,-4.8,-.4):
                p.plate(SAND,at-1.54,at+1.54,2.98,6.98,.05)
                p.plate(STONE,at-1.46,at+1.46,3.07,6.89,.074)
                p.plate(SLATE,at-1.16,at+1.16,9,12.33,.06)
                for dx in (-.72,-.24,.24,.72):
                    p.plate(ROYAL,at+dx-.2,at+dx+.2,9.08,12.25,.076)
                p.plate(GOLD,at-1.09,at+1.09,12.4,12.46,.082)
        if i==1:
            for s in (-1,1):
                at=s*5.84
                p.trim(STONE,at-1.35,at+1.35,2.83,7.06,0,.12)
                p.plate(BLUE,at-1.08,at+1.08,3.11,6.91,.14)
                p.insignia(at,5,.77,.159,IV,24)
            p.plate(BLUE,-2.2,2.2,8.3,12.74,.13)
            p.insignia(0,10.5,1.69,.15,IV,32)
    elif name in c.STAIRS and i in (0,2):
        for z,Z,start,drop in ((-13,-6,8,-3),(-6,-4,5,0),(-4,3,5,-3)):
            for color,h,d in ((STONE,1.2,1.94),(BLUE,1.32,1.32),(CYAN,1.98,.069)):
                a=start+h
                face(color,[p.p(z,a,.025+h*.027),p.p(Z,a+drop,.025+h*.027),
                            p.p(Z,a+d+drop,.025+h*.027),p.p(z,a+d,.025+h*.027)],p.n)
        for z in (-11.5,-8.5,-5,-1.5,1.5):
            p.plate(STEEL,z-.087,z+.087,10.81,12.72,.022)
            p.plate(GOLD,z-.042,z+.042,10.97,12.58,.047)
    elif name in ('library','mayoroffice','admin','diplomatic','meeting','briefing') and i==(2 if name in ('library','diplomatic','meeting') else 0):
        for j in range(1,int((V-u-2.5)/3.8)):
            z=u+j*3.8
            if z<-16.86 or z>1.22:continue
            p.plate(STONE,z-1.6,z+1.6,y+.85,Y-.83,.055)
            p.plate(SLATE,z-1.47,z+1.47,y+1.14,Y-1.02,.072)
            p.plate(ROYAL,z-1.4,z+1.4,y+1.23,Y-1.11,.082)
            p.plate(GOLD,z-.74,z+.74,Y-1.29,Y-1.22,.10)



def exterior(k):
    outline=[(-7,18),(7,18),(7,16),(26,16),(26,7),(31,7),(31,-22),(12,-22),
             (12,-28),(-12,-28),(-12,-22),(-31,-22),(-31,7),(-26,7),(-26,16),(-7,16)]
    for (x,z),(X,Z) in zip(outline,outline[1:]+outline[:1]):
        horizontal=z==Z
        p=Plane('X',z,1 if X>x else -1) if horizontal else Plane('D',x,1 if z>Z else -1)
        a,b=sorted((x,X) if horizontal else (z,Z))
        holes=[]
        front=horizontal and z==18
        if front:holes=[(-1.8,1.8,2.,5.3,'entry')]
        for _,_,xx,zz,ax,w,h,y in c.windows():
            u,v=(xx,zz) if horizontal else (zz,xx)
            if p.ax==ax and p.v==v and a<=u<=b:
                holes.append((u-w/2,u+w/2,y,y+h,'glass'))
        p.cut(IV,a,b,-4.15,13.8,holes)
        facade(p,a,b,holes,k)
        for op in holes:p.frame(*op,k,False)
        # Leave the door sill level. All plinths lie below the floor.
        p.plate(BLUE,a,b,-4.17,1.77,.046)
        if k<2:
            p.trim(STEEL,a,b,1.77,1.965,.015,.165)
            p.trim(BLUE,a,b,2.13,2.46,0,.134) if not front else None
            p.trim(BLUE,a,b,7.35,7.84,0,.27)
            p.plate(STEEL,a,b,7.07,7.29,.108)
            p.trim(DEEP,a,b,13.2,13.48,0,.29)
            p.trim(IV,a,b,13.48,13.85,0,.45)
            p.trim(BLUE,a,b,13.85,14.22,0,.29)
            if k==0:
                p.plate(CYAN,a+.31,b-.31,13.34,13.394,.301)
                p.plate(SILVER,a+.09,b-.09,7.47,7.58,.284)
                p.plate(STONE,a,b,8.03,8.18,.054)
        else:
            p.plate(BLUE,a,b,7.35,7.84,.06)
            p.plate(BLUE,a,b,13.2,14.22,.07)
        if b-a>3 and k<2:
            for u in (a+.66,b-.66):
                p.trim(STONE,u-.61,u+.61,1.97,13.91,0,.46)
                p.trim(IV,u-.42,u+.42,2.64,13.25,.46,.58)
                p.plate(SLATE,u-.19,u+.19,3,12.82,.592)
                if k==0:
                    p.plate(GOLD,u-.033,u+.033,3.63,12.18,.604)
                    for h in (3.27,3.41,3.55,12.32,12.46,12.60):
                        p.plate(STEEL,u-.13,u+.13,h,h+.062,.612)
                    p.trim(BLUE,u-.56,u+.56,7.29,7.87,.58,.67)
    for a,b,z,Z in ((-31,31,-22,7),(-26,26,7,16),(-12,12,-28,-22),(-7,7,16,18)):
        deck(BLUE,a,b,z,Z,14.22)
    if k==0:
        for x in (-28,-19,19,28):
            for z in (-19,-16,-13):
                block(SLATE,x-1.16,x+1.16,z,z+1.5,14.2,14.48)
                for j in range(4):deck(DEEP,x-.9,x+.9,z+.2+j*.3,z+.34+j*.3,14.51)
    for x,v,w,y,Y in ((0,18,2.46,7.56,15.76),(-9,16,1.41,5.76,13.75),(9,16,1.41,5.76,13.75)):
        p=Plane('X',v,1)
        # Recessed enamel standards with a double silver edge.
        if k<2:p.trim(SLATE,x-w-.18,x+w+.18,Y-.09,Y+.19,.03,.90)
        for W,h,m,t in ((w,y,STEEL,.78),(w-.097,y+.132,BLUE,.81)):
            p.plate(m,x-W,x+W,h+.88,Y-.1,t)
            face(m,[p.p(x-W,h+.88,t),p.p(x,h,t),p.p(x+W,h+.88,t)],p.n)
        if k<3:p.insignia(x,(y+Y)/2+.28,w*.68,.854,IV,32 if k==0 else 16)
        if k==0:
            for s in (-1,1):
                u=x+s*(w-.21)
                p.plate(BRASS,u-.025,u+.025,y+1.04,Y-.32,.84)
    p=Plane('X',18,1)
    if k<3:
        p.trim(BLUE,-4,4,6.28,6.65,0,1.75)
        p.plate(CYAN,-3.68,3.68,6.42,6.51,1.77)
        for x in (-3.55,3.55):
            p.trim(STONE,x-.36,x+.36,2.03,6.27,0,1.)
            p.plate(SLATE,x-.21,x+.21,2.38,5.98,1.02)
            p.plate(GOLD,x-.068,x+.068,2.67,5.72,1.031)
        block(BLUE,7.87,8.13,16,18.25,4.55,4.72)
        block(STEEL,7.93,8.07,18.12,18.3,4.17,4.55)
    approach(k)
    crown(k)



def staircase(x):
    a,b=x-2,x+2
    for z,Z,h in ((-21.5,-13,8),(-6,-4,5),(3,6.9,2)):
        deck(STONE,x-2.4,x+2.4,z,Z,h)
        deck(BLUE,x-1.38,x+1.38,z,Z,h+.016)
    for start,level in ((3,2),(-6,5)):
        for i in range(20):
            z=start-.35*i
            y=level+.15*i
            deck(IV,a,b,z-.35,z,y+.15)
            p=Plane('X',z,1)
            p.plate(STEEL,a,b,y,y+.15)
            for s in (-1,1):
                u=x+s*1.55
                p.plate(GOLD,u-.18,u+.18,y+.05,y+.103,.01)
        for s in (-1,1):
            u=x+s*2.105
            block(BLUE,u-.103,u+.103,start-7,start,level+2.23,level+4.01,-3)
            block(IV,u-.127,u+.127,start-7,start,level+4.01,level+4.13,-3)
            deck(CYAN,u-.052,u+.052,start-7,start,level+4.14,level+1.14)
            # Fill the narrow margin between balustrade and wall.
            deck(SLATE,*sorted((x+2.20*s,x+2.4*s)),start-7,start,level+3.35,level+.35)
    for s in (-1,1):
        u=x+s*2.105
        block(BLUE,u-.103,u+.103,-6,-4,4.86,6.01)
        block(IV,u-.127,u+.127,-6,-4,6.01,6.13)
        deck(CYAN,u-.052,u+.052,-6,-4,6.14)

def rotunda():
    for m,r,R,y,Y in [(BLUE,2.39,2.39,2,2.37),(CYAN,2.4,2.4,2.37,2.45),(STEEL,2.39,1.97,2.45,2.62),
                         (BLUE,1.97,1.97,2.62,3),(IV,1.97,1.83,3,3.1),(DEEP,1.83,0,3.1,3.1),
                         (CYAN,1.59,1.43,3.14,3.14),(ROYAL,1.32,0,3.125,3.125)]:
        circle(m,0,-5,r,R,y,Y,40)
    for m,r,R in [(BLUE,3.2,4.24),(BRASS,4.24,4.34),(SLATE,4.5,4.76),(BLUE,9.9,10.2)]:
        circle(m,0,-5,r,R,2.023,2.023,48)
    for s in (-1,1):
        p=Plane('X',-5,s)
        p.insignia(0,6.2,2.28,.04,CYAN)
        p.ring(WHITE,0,6.2,2.44,2.47,.061,48)
    for i in range(16):
        a=i*pi/8
        circle(CYAN,0,-5,1.05,1.05,3.18,3.48+(.28 if i%2 else 0),1,1,a,.025)
    for m,r,R,y in [(SLATE,10,0,13.45),(GOLD,9.52,9.37,13.41),(CYAN,8.32,8.16,13.41),
                    (BLUE,7.8,0,13.39),(IV,6.65,6.28,13.35),(CYAN,2.33,2.19,13.34)]:
        circle(m,0,-5,r,R,y,y,48,-1)

def room(name):
    l,r,h,f,y,Y=c.PLAN[name]
    L,R,H,T=c.inset(name)
    x=(l+h)/2
    stair=name in c.STAIRS
    if stair:staircase(x)
    else:
        deck(STONE,L,H,R,T,y)
        # Narrow inlaid brass floor seams. Never overlap the center plaza.
        if name!='grandhall':
            for q in (L+.53,H-.53):
                deck(BRASS,q-.032,q+.032,R+.56,T-.56,y+.018)
            for q in (R+.53,T-.53):
                deck(BRASS,L+.50,H-.50,q-.032,q+.032,y+.018)
        if name in ('hall1','senate','gallery','overlook'):
            deck(BLUE,-1.83,1.83,R,T,y+.022)
            for q in (-1.74,1.74):deck(BRASS,q-.04,q+.04,R,T,y+.033)
        if name=='grandhall':rotunda()
    deck(IV,L,H,R,T,Y,aim=DOWN)
    for q in (L+.69,H-.69):
        deck(SLATE,q-.21,q+.21,R+.48,T-.48,Y-.032,aim=DOWN)
        deck(GOLD,q-.068,q+.068,R+.55,T-.55,Y-.056,aim=DOWN)
    for q in (R+.69,T-.69):
        deck(SLATE,L+.9,H-.9,q-.21,q+.21,Y-.032,aim=DOWN)
        deck(GOLD,L+.76,H-.76,q-.068,q+.068,Y-.056,aim=DOWN)
    for i,v in enumerate((L,R,H,T)):
        u,V=(L,H) if i%2 else (R,T)
        p=Plane('X' if i%2 else 'D',v,1 if i<2 else -1)
        ops=[]
        for row in [*c.PASSAGES,c.LOOKOUT,*c.windows()]:
            if name not in row[:2] or c.wall(name,row)!=i:continue
            _,_,cx,cz,ax,w,height,sill=row
            at=cx if ax=='X' else cz
            a,b=at-w/2,at+w/2
            kind='entry' if row==c.PASSAGES[0] else 'overlook' if row==c.LOOKOUT else 'access' if row in c.PASSAGES else 'glass'
            ops.append((a,b,sill,sill+height,kind))
            if kind in ('entry','access'):
                deck(STEEL,a,b,*sorted((v,cz)),sill) if ax=='X' else deck(STEEL,*sorted((v,cx)),a,b,sill)
        p.cut(IV,u,V,y,Y,ops)
        inside(p,i,name,u,V,y,Y)
        for a,b,m,M,t in ops:
            if t=='overlook':
                p.trim(BLUE,a,b,m-.35,m-.11,0,.105)
                p.plate(CYAN,a,b,m-.24,m-.176,.123)
                p.reveal(STEEL,a,b,m,M,-.1,0)
                p.plate(GLASS,a,b,m,M,-.08)
            else:p.frame(a,b,m,M,t,0,True)
        if name=='hall1' and i in (0,2):
            side=-1 if i==0 else 1
            p=Plane('D',6.5*side,-side)
            p.plate(IV,16,T,y,Y)
            Plane('X',16,-1).plate(STONE,*sorted((6.5*side,6.9*side)),y,Y)
        if not stair:
            pos=u
            for a,b,*_ in sorted([o for o in ops if o[2]==y])+[(V,V)]:
                if a-pos>.5:
                    p.plate(BLUE,pos+.12,a-.12,y+.06,y+.45,.062)
                    p.plate(STEEL,pos+.12,a-.12,y+.49,y+.56,.036)
                pos=b
        if not any(m<Y-.3 and M>Y-.44 for a,b,m,M,t in ops):
            p.plate(BLUE,u,V,Y-.43,Y-.05,.03)
            p.plate(GOLD,u+.23,V-.23,Y-.316,Y-.254,.048)
        for a in (u+.32,V-.32):
            if any(m-.48<a<M+.48 for m,M,*_ in ops):continue
            p.trim(STONE,a-.18,a+.18,y+.02,Y-.44,0,.124)
            p.plate(SLATE,a-.11,a+.11,y+.65,Y-.84,.14)
            p.plate(GOLD,a-.035,a+.035,y+1,Y-1.27,.151)
        if name in ('grandhall','gallery','senate','hall1') and V-u>10 and (name!='grandhall' or i in (1,3)):
            for a in (u+2.35,V-2.35):
                if any(m-1.24<a<M+1.24 and high_check>Y-5.29 for m,M,sill_check,high_check,_ in ops):continue
                high=Y-1.0
                p.plate(BLUE,a-.94,a+.94,high-3.8,high,.13)
                face(BLUE,[p.p(a-.94,high-3.8,.13),p.p(a,high-4.28,.13),p.p(a+.94,high-3.8,.13)],p.n)
                p.trim(BRASS,a-1.09,a+1.09,high,high+.10,0,.145)
                p.insignia(a,high-1.8,.67,.15,IV,24)

CLIENT=ROOT/'client'

def export(key):
    rel='mesh/'+BASE+'_'+key+'.msh'
    path=CLIENT/'appearance'/rel
    path.parent.mkdir(exist_ok=True,parents=True)
    sw=swg.SWGMesh(str(path),str(CLIENT))
    flags=vf.setNormal(vf.setPosition(0,True),True)
    flags=vf.setTextureCoordinateSetDimension(vf.setNumberOfTextureCoordinateSets(flags,1),0,2)
    points=[]
    counts=[]
    for j,shader in enumerate(PATHS):
        part=swg.SPS(len(sw.spss),shader,flags,[],[])
        indices={}
        for m,pts,n in F:
            if slot(m)!=j:continue
            ids=[]
            for pos,uv in zip(pts,[(0,0),(1,0),(1,1),(0,1)]):
                if m!=GLASS:uv=tile(m)
                sig=(pos,n,uv)
                if sig not in indices:
                    pv=swg.SWGVertex()
                    pv.pos=Vector(pos)
                    pv.normal=Vector(n)
                    pv.texs=[list(uv)]
                    indices[sig]=len(part.verts)
                    part.verts.append(pv)
                    points.append(pos)
                ids.append(indices[sig])
            for i in range(1,len(ids)-1):part.tris.append(swg.Triangle(ids[0],ids[i],ids[i+1]))
        if part.tris:
            assert len(part.verts)<65536
            sw.spss.append(part)
            counts.append(len(part.tris))
    lo,hi=([fn(axis) for axis in zip(*points)] for fn in (min,max))
    sw.extents=extents.BoxExtents(lo,hi)
    sw.write(str(path))
    read=swg.SWGMesh(str(path),str(CLIENT))
    assert read.load() is not False
    assert [len(s.tris) for s in read.spss]==counts
    print('CHECK',key,sum(counts),counts)
    NAMES[key]=sum(counts)
    if not key.startswith('entry_l') or key=='entry_l0':
        vs=[]
        polys=[]
        for m,pts,n in F:
            polys.append(tuple(range(len(vs),len(vs)+len(pts))))
            vs.extend([(x,-z,y) for x,y,z in pts])
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(vs,[],polys)
        mesh.update()
        ob=bpy.data.objects.new(key,mesh)
        bpy.context.collection.objects.link(ob)
        for mat in MATS:mesh.materials.append(mat)
        for poly,(m,_,_) in zip(mesh.polygons,F):poly.material_index=m
    F.clear()
    return rel,lo,hi

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    for i,code in enumerate(SWATCHES):
        mat=bpy.data.materials.new('Panel '+str(i))
        mat.use_nodes=True
        tree=mat.node_tree
        bs=tree.nodes.get('Principled BSDF')
        rgb=tuple((v/255)**2.2 for v in bytes.fromhex(code))+(1,)
        mat.diffuse_color=rgb
        bs.inputs['Base Color'].default_value=rgb
        bs.inputs['Roughness'].default_value=.48
        if slot(i)==1:
            bs.inputs['Emission'].default_value=rgb
            bs.inputs['Emission Strength'].default_value=3.
        if i==GLASS:
            bs.inputs['Alpha'].default_value=.15
            mat.blend_method='BLEND'
        mat.use_backface_culling=True
        MATS.append(mat)
    records=[]
    for k in range(4):
        exterior(k)
        records.append(export('entry_l'+str(k)))
    lo=[min(vals) for vals in zip(*(s[1] for s in records))]
    hi=[max(vals) for vals in zip(*(s[2] for s in records))]
    dest=CLIENT/'appearance/lod'/(BASE+'_entry.lod')
    dest.parent.mkdir(exist_ok=True,parents=True)
    lod=swg.LodFile(str(dest))
    lod.extents=extents.BoxExtents(lo,hi)
    lod.collision=c.collision(0)
    for k,(a,b) in enumerate(((0,100),(100,175),(175,250),(250,10000))):
        lod.lods[k]=[a,b,records[k][0]]
    lod.write(str(dest))
    check=swg.LodFile(str(dest))
    assert check.load(str(dest)) and check.lods==lod.lods and check.collision
    for name in c.PLAN:
        room(name)
        export(name)
    counts=list(NAMES.values())
    print('COMBINED',counts[:4],sum(counts[4:]),lo,hi)
    (ROOT/'counts.json').write_text(json.dumps(NAMES,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Building.blend'),compress=True)
    assert all(n<=cap for n,cap in zip(counts,(11600,5800,2600,1100)))
    assert sum(counts[4:])<=20000
    if '--server' in sys.argv:
        shutil.copytree(CLIENT,ROOT/'server/data/sku.0/sys.shared/compiled/game',dirs_exist_ok=True)
    print('ART OK')

MATS=[]
if __name__=='__main__':build()

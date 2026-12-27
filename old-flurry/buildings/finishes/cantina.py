"""Generate a common roof across all exterior levels and a matched entry plane."""
from collections import defaultdict
from itertools import pairwise
from pathlib import Path
import json
import math
import struct

from commons import strip


METAL, LIGHT, GLASS, GOLD = "metal", "red_glow", "glass", "brass"
F = struct.Struct("<3f")
VERTEX = struct.Struct("<8f")
TOE, JOIN, LOW, HIGH = -18.70, -13.0, -1.80, 0.52
GRADE = (HIGH - LOW) / (JOIN - TOE)
NY = 1 / math.hypot(1, GRADE)
NZ = -GRADE * NY


def levels_from_outline():
    path = Path(__file__).resolve().parents[1] / "city-cantina" / "art" / "layout.json"
    outline = json.loads(path.read_text(encoding="utf-8"))["walkable_outline"]
    rows = [[] for _ in range(5)]
    for i in range(24):
        angle = math.tau*i/24
        dx, dz = math.cos(angle), math.sin(angle)
        distances = []
        for p, q in zip(outline, outline[1:]+outline[:1]):
            x, z = p[0], p[1]-.70
            vx, vz = q[0]-p[0], q[1]-p[1]
            det = dx*vz-dz*vx
            if abs(det) < 1e-8:
                continue
            t, u = (x*vz-z*vx)/det, (x*dz-z*dx)/det
            if t > 0 and -.00001 <= u <= 1.00001:
                distances.append(t)
        radius = min(distances)*1.035
        for row,(scale,y) in zip(rows, ((1,7.9),(.95,10.3),(.80,12.15),(.58,13.4),(.30,14.02))):
            row.append((radius*scale*dx,y,.70+radius*scale*dz))
    return rows


def mix(a,b,f):
    if f==0:return a
    if f==1:return b
    return tuple(x+(y-x)*f for x,y in zip(a,b))
def normal(tri):
    a,b,c=tri
    x,y,z=(b[i]-a[i] for i in range(3))
    u,v,w=(c[i]-a[i] for i in range(3))
    q=(y*w-z*v,z*u-x*w,x*v-y*u)
    length=math.hypot(*q)
    assert length>0.00001 and q[1]>0
    return tuple(t/length for t in q)


def shell(levels):
    if len(levels)!=5 or any(len(row)!=24 for row in levels):
        raise ValueError("Expected five ordered rings of 24 points")
    out=defaultdict(list)
    def face(material,a,b,c):
        points=[F.unpack(F.pack(*p)) for p in (a,b,c)]
        n=normal(points)
        # Match the exporter's box projection on each dominant face axis.
        axis=max(range(3),key=lambda i:abs(n[i]))
        tri=[]
        for x,y,z in points:
            u,v=((z,y),(x,z),(x,y))[axis]
            tri.append(VERTEX.unpack(VERTEX.pack(x,y,z,*n,u/2.1,1-v/2.1)))
        out[material].append(tuple(tri))
    for i in range(24):
        j=(i+1)%24
        def partition(r,k):
            a,b=r[i],r[j]
            scale=(1,.98,.90,.79,.62)[k]/math.dist(a,b)
            cuts=(0,.058*scale,.185*scale,1-.088*scale,1)
            if i%2:cuts=tuple(1-x for x in reversed(cuts))
            assert all(a<b for a,b in pairwise(cuts))
            return [mix(a,b,u) for u in cuts]
        rows=[partition(r,k) for k,r in enumerate(levels)]
        rails=[LIGHT,METAL,GLASS,METAL]
        if i%2:rails.reverse()
        for k,(bottom,top) in enumerate(pairwise(rows)):
            # Each hoop is a narrow band cut into the surface, with common
            # vertices all the way around. The last gold hoop meets the cap.
            cut=[mix(a,b,(.943,.935,.93,.925)[k]) for a,b in zip(bottom,top)]
            for row,nextrow,paints in [(bottom,cut,rails),(cut,top,[GOLD if k in (1,3) else METAL]*4)]:
                for h,paint in enumerate(paints):
                    a,b,c,d=row[h],nextrow[h],nextrow[h+1],row[h+1]
                    face(paint,a,b,c)
                    face(paint,a,c,d)
        for a,b in pairwise(rows[-1]):
            face(METAL,a,(0,14.25,.7),b)
    return out


def build():
    roof = shell(levels_from_outline())
    return dict(roof=dict(roof), floor=list(strip([-3.35,3.35],TOE,JOIN,LOW,HIGH)),
                floor_normal=(0,-NY,-NZ), surface_normal=(0,NY,NZ),
                strip_lift=.005, skirt_bottom=-1.90,
                approach_node=(.007,HIGH+GRADE*(-16.997-JOIN),-16.997))

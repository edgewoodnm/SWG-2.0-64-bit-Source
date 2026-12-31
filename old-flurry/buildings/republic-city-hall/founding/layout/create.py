"""Original Republic City Hall client dressing. References stock assets by name.
Positions are metres in each cell. Positive heading turns +Z toward +X. No live objects.
"""
import hashlib
import math
from pathlib import Path
from struct import pack

HERE=Path(__file__).resolve().parent
CLIENT=HERE/'client'
SERVER=HERE/'server/data/sku.0/sys.shared/compiled/game'
TARGET='interiorlayout/of_republic_cityhall.ilf'
# Template stem, conservative local half-width and half-depth, pivot Z displacement.
PARTS={
    'seat':('modern/shared_sofa_chair_modern_style_01',.6,.57,0),
    'desk':('modern/shared_bar_counter_s1',1.30,.43,0),
    'lamp':('all/shared_frn_all_lamp_desk_s02',.10,.10,0),
    'lampstand':('all/shared_frn_all_lamp_free_s03',.21,.15,0),
    'fiddle':('all/shared_frn_all_plant_potted_lg_s3',.52,.49,0),
    'map':('all/shared_frn_all_desk_map_table',1.65,1.65,0),
    'shelf':('modern/shared_bookcase_modern_style_01',.75,.24,.22),
    'bench':('all/shared_frn_bench_generic',1.01,.4,0),
    'settee':('modern/shared_couch_modern_style_02',1.96,.53,0),
    'coffee':('modern/shared_coffee_table_modern_style_01',1.78,.57,0),
    'board':('modern/shared_dining_table_modern_style_01',3.31,.88,0),
    'cabinet':('technical/shared_cabinet_s01',.61,.31,0)
}
PATHS={k:'object/tangible/furniture/'+v[0]+'.iff' for k,v in PARTS.items()}
UPPER={'senate','diplomatic','admin','meeting','briefing','overlook'}


def plan():
    result=[]
    def place(room,part,x,z,angle=0,rise=0):
        y=8. if room in UPPER else 2.
        a=math.radians(angle)
        s,c=math.sin(a),math.cos(a)
        # 3x4 affine transform, translation in fields 3, 7 and 11.
        result.append((room,part,(c,0,s,x,0,1,0,y+rise,-s,0,c,z)))
    def council(room,center_z,bearings,desk,seat,spacing):
        for heading in bearings:
            def radial(part,angle,dist,rise=0):
                a=math.radians(angle)
                place(room,part,dist*math.sin(a),center_z+dist*math.cos(a),angle+180,rise)
            radial('desk',heading,desk)
            radial('lamp',heading,desk,1.151)
            for delta in (-spacing,spacing):
                radial('seat',heading+delta,seat)
    # Four broad aisles cut through the assembly circle. Open out the center
    # for the built-in projector. The smaller senate arc faces a map console.
    council('grandhall',-5,[31,59,121,149,211,239,301,329],5.9,7.25,5.9)
    council('senate',-19.5,[130,163,197,230],5.45,6.89,6.5)
    place('senate','map',0,-21.2)
    for s in (-1,1):
        inward=-90*s
        place('grandhall','fiddle',10.75*s,-15.2)
        place('grandhall','fiddle',7.85*s,5.95)
        for z in (-12.5,2.5):
            place('grandhall','lampstand',11*s,z)
        place('senate','fiddle',10*s,-26.2)
        place('senate','lampstand',8.6*s,-26.3)
        place('senate','bench',10.3*s,-23,inward)
        place('hall1','fiddle',5.5*s,16.15)
        place('hall1','lampstand',4.35*s,16.3)
        place('hall1','bench',5.75*s,8.8,inward)
        for x in (6,13.5,20):
            place('overlook','settee',x*s,13.85,180)
            place('overlook','coffee',x*s,12.25,180)
        for x in (2.9,9.7,16.85,23.5):
            place('overlook','fiddle',x*s,14)
        for x in (4,8.5):
            place('gallery','settee',x*s,-26)
            place('gallery','coffee',x*s,-24.25)
        place('gallery','fiddle',10*s,-19)
        place('gallery','lampstand',6*s,-19)
        work='library' if s<0 else 'mayoroffice'
        for x in (20,22,24,26,28):
            place(work,'shelf',s*x,-21.1)
        for z in (-17.2,-12.2):
            place(work,'coffee',24*s,z)
            place(work,'seat',24*s,z-1.55)
            for dx in (-.85,.85):
                place(work,'seat',24*s+dx,z+1.55,180)
            place(work,'lamp',24*s+1.4,z,.0,.791)
        for z in (-18,-9,4.65):
            place(work,'fiddle',29*s,z)
        for z in (-3.5,1):
            place(work,'settee',28*s,z,inward)
        for z in (-15,-11,-7):
            place(work,'cabinet',18*s,z,90*s)
        upper='diplomatic' if s<0 else 'admin'
        place(upper,'board',27.35*s,-12,90)
        for z in (-14,-12,-10):
            place(upper,'seat',25.55*s,z,90*s)
            place(upper,'seat',29.15*s,z,inward)
        for z in (-17,-8):
            place(upper,'fiddle',29*s,z)
            place(upper,'lampstand',18.3*s,z)
        for x in (20,22,24,26):
            place(upper,'shelf',x*s,-21)
        place(upper,'settee',19*s,-11,90*s)
        place(upper,'coffee',20.6*s,-11,90*s)
    for x in (-15.85,-13,-10.15):
        place('services','desk',x,9.55)
        place('services','seat',x,8.15)
        place('services','lamp',x+.75,9.55,0,1.151)
    for x in (-10,-16,-23):
        place('services','bench',x,14.2,180)
    place('services','fiddle',-24.8,9.1)
    place('services','fiddle',-8.1,14.5)
    for x in (10.15,13,15.85):
        place('tribunal','desk',x,9.55)
        place('tribunal','seat',x,8.15)
        place('tribunal','lamp',x,9.55,0,1.151)
    for x in (11,14,17,20):
        for z in (12.8,14.35):
            place('tribunal','bench',x,z,180)
    place('tribunal','fiddle',23.9,9)
    place('tribunal','fiddle',23.9,14.35)
    place('meeting','board',-26.75,1,90)
    for z in (-1,1,3):
        place('meeting','seat',-24.95,z,-90)
        place('meeting','seat',-28.55,z,90)
    place('briefing','map',27.5,1)
    for z in (-2.2,-.7,.7,2.2):
        place('briefing','seat',20,z,90)
    for room,s in [('meeting',-1),('briefing',1)]:
        for z in (-3,5):
            place(room,'fiddle',s*29,z)
            place(room,'lampstand',s*18.6,z)
    return result


def chunk(tag,data):
    return tag+pack('>I',len(data))+data


def encode(rows):
    records=[]
    for name,part,m in rows:
        payload=PATHS[part].encode('ascii')+b'\0'+name.encode('ascii')+b'\0'+pack('<12f',*m)
        records.append(chunk(b'NODE',payload))
    return chunk(b'FORM',b'INLY'+chunk(b'FORM',b'0000'+b''.join(records)))


if __name__=='__main__':
    assert __debug__
    records=plan()
    data=encode(records)
    for root in (CLIENT,SERVER):
        path=root/TARGET
        assert path.resolve()==path
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
        assert path.read_bytes()==data
    print(TARGET,len(records),'placements,',len(PATHS),'stock names',hashlib.sha256(data).hexdigest())

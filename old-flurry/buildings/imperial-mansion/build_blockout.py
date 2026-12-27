"""Generate the Imperial mansion layout blockout and native placement anchors."""
import json
import math
from pathlib import Path

import argparse
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path, help="New folder for OBJ, materials and layout anchors")
out = parser.parse_args().output
out.mkdir(parents=True, exist_ok=False)
vertices = []
faces = []
anchors = []

def prism(name, polygon, lower, upper, material):
    offset = len(vertices) + 1
    vertices.extend((x, y, lower(x, y)) for x, y in polygon)
    vertices.extend((x, y, upper(x, y)) for x, y in polygon)
    count = len(polygon)
    faces.append((name, material, [
        tuple(reversed(range(offset, offset + count))),
        tuple(range(offset + count, offset + 2 * count)),
        *((offset+i, offset+(i+1)%count, offset+count+(i+1)%count, offset+count+i)
          for i in range(count)),
    ]))

def box(name, x1, y1, x2, y2, low, high, material="gunmetal"):
    prism(name, [(x1,y1),(x2,y1),(x2,y2),(x1,y2)],
          lambda x,y: low, lambda x,y: high, material)

def ramp(name, x1, y1, x2, y2, axis, start, end):
    base = x1 if axis == 0 else y1
    run = (x2-x1) if axis == 0 else (y2-y1)
    def top(x,y):
        return start + ((x,y)[axis]-base) * (end-start) / run
    prism(name, [(x1,y1),(x2,y1),(x2,y2),(x1,y2)],
          lambda x,y: top(x,y)-0.22, top, "floor")
    anchors.append({"name":name,"type":"walkable_ramp","run_m":run,"rise_m":abs(end-start),
                    "grade":abs(end-start)/run})

# South entrance, west rooms, east double-height glazed room, north switchback.
footprint = [(-14,-10),(10,-10),(14,-6),(14,6),(10,10),(-14,10)]
prism("ground_floor",footprint,lambda x,y:0.8,lambda x,y:1.0,"floor")
prism("exterior_foundation_skirt",footprint,lambda x,y:-1.35,lambda x,y:.81,"gunmetal")
box("upper_west_rooms",-13.8,-9.8,-5,4.7,4.48,4.7,"floor")
box("upper_gallery",-5,-9.8,1.8,4.7,4.48,4.7,"floor")
box("upper_ramp_arrival",-13.8,7.15,-11,9.8,4.48,4.7,"floor")
box("upper_connector",-13.8,4.7,-11,7.15,4.48,4.7,"floor")
ramp("exterior_approach",-2,-25,2,-11.2,1,-1.15,1)
box("entry_landing",-2,-11.2,2,-10,-0.18,1,"floor")
entry_ramp_outline = [(-2,-25),(2,-25),(2,-11.2),(-2,-11.2)]
def entry_ramp_height(x, y):
    return -1.15 + (y + 25) * 2.15 / 13.8

prism("exterior_approach_foundation", entry_ramp_outline,
      lambda x,y:-1.55, lambda x,y:entry_ramp_height(x,y)-.15, "gunmetal")
box("entry_landing_foundation",-2,-11.2,2,-10,-1.55,-.15)
ramp("interior_lower_run",-11,4.8,8,7.05,0,1,2.85)
ramp("interior_upper_run",-11,7.45,8,9.7,0,4.7,2.85)
box("turn_landing",8,4.8,10,9.7,2.63,2.85,"floor")
box("ground_ramp_entry",-13.8,4.8,-11,7.05,0.8,1,"floor")
def upper_ramp_height(x, y):
    return 4.7 - (x + 11) * 1.85 / 19

def lower_ramp_height(x, y):
    return 1 + (x + 11) * 1.85 / 19

prism("ramp_lower_guard", [(-11,4.64),(8,4.64),(8,4.8),(-11,4.8)],
      lambda x,y:.98,
      lambda x,y:lower_ramp_height(x,y)+1.02, "gunmetal")
box("ramp_turn_guard",10,4.64,10.16,9.7,.98,3.87)
box("ramp_turn_guard_south",8,4.64,10,4.8,.98,3.87)
box("ramp_under_upper_closure",-11.18,7.45,-11,9.7,.98,4.48)
box("upper_hall_wall_ramp_edge",-10.99,4.7,-10.83,7.45,4.48,5.72)
prism("ramp_center_guard", [(-11,7.06),(8,7.06),(8,7.37),(-11,7.37)],
      lambda x,y: 0.99 + (x + 11) * 1.85 / 19,
      lambda x,y: upper_ramp_height(x,y) + 0.95, "gunmetal")
box("gallery_guard",1.67,-9.8,1.8,4.7,4.7,5.72)
box("gallery_brass_handrail",1.64,-9.8,1.83,4.7,5.72,5.78,"amber")
box("gallery_guard_north",-10.83,4.54,1.8,4.7,4.7,5.72)
box("gallery_brass_north",-10.83,4.52,1.83,4.72,5.72,5.78,"amber")
prism("switchback_handrail",[(-11,7.05),(8,7.05),(8,7.38),(-11,7.38)],
      lambda x,y:upper_ramp_height(x,y)+.95,
      lambda x,y:upper_ramp_height(x,y)+1.01,"amber")
for x in (-8.5,-4.2,.1,4.4,8.7):
    box(f"interior_north_wall_panel_{x}",x-.8,9.70,x+.8,9.79,1.15,8.32)
box("west_wall",-14,-10,-13.75,10,1,8.5)
box("north_wall",-14,9.8,10,10,1,8.5)
box("entry_wall_west",-14,-10,-1.65,-9.8,1,8.5)
box("entry_wall_east",1.65,-10,10,-9.8,1,8.5)
box("entry_door_header",-1.65,-10,1.65,-9.8,3.45,8.5)
box("entry_canopy",-3.8,-13.4,3.8,-9.8,3.62,3.95)
for x in (-3.75, 3.25):
    box(f"entry_canopy_pier_{x}",x,-12.85,x+.5,-12.28,-1.55,3.65)
for x in (-12.9,-10.3,-7.7,-5.1,5.1,7.7):
    prism(f"entry_facade_rib_{x}", [(x,-9.96),(x+.42,-9.96),(x+.33,-10.48),(x+.09,-10.48)][::-1],
          lambda x,y:1.02, lambda x,y:8.48, "gunmetal")
box("entry_facade_belt",-14,-10.16,10,-9.96,4.63,4.86)
# Build a projecting gabled portico with deep Imperial buttresses.
for sign in (-1,1):
    x1,x2 = sorted((sign*3.8,sign*5.05))
    box(f"entry_buttress_footing_{sign}",x1-.12,-13.67,x2+.12,-9.98,-1.55,.04)
    prism(f"entry_buttress_{sign}",[(x1,-13.55),(x2,-13.55),(x2,-9.98),(x1,-9.98)],
          lambda x,y:0,lambda x,y:5.25+(y+13.55)*.68,"gunmetal")
    for rib in range(3):
        x = x1+.19+rib*.34
        box(f"entry_buttress_rib_{sign}_{rib}",x,-13.73,x+.13,-13.42,.18,5.12)
for side,x1,x2 in [("west",-5.25,0),("east",0,5.25)]:
    def portico(x,y):
        return 5.6+(5.25-abs(x))*.64
    prism(f"entry_{side}_gable_roof",[(x1,-14),(x2,-14),(x2,-9.86),(x1,-9.86)],
          portico,lambda x,y:portico(x,y)+.29,"gunmetal")
    for index in range(5):
        y=-13.9+index*.86
        prism(f"entry_{side}_standing_seam_{index}",[(x1,y),(x2,y),(x2,y+.09),(x1,y+.09)],
              lambda x,y:portico(x,y)+.29,lambda x,y:portico(x,y)+.38,"gunmetal")
box("entry_portico_shadow_band",-4.0,-13.42,4.0,-12.95,3.96,4.32)
for x in (-3.4,3.4):
    box(f"entry_amber_lens_{x}",x-.085,-13.45,x+.085,-13.40,1.34,3.57,"amber")

# Follow the clipped corners of the glazed wing on both slopes.
def roof_height(x, y):
    return 8.5 + (10 - abs(y)) * 0.55

south_roof = [(-14,-10),(10,-10),(14,-6),(14,0),(-14,0)]
north_roof = [(-14,0),(14,0),(14,6),(10,10),(-14,10)]
for side, outline in [("south", south_roof), ("north", north_roof)]:
    prism(f"{side}_gable_roof", outline, roof_height,
          lambda x,y: roof_height(x,y) + 0.22, "gunmetal")
    for index, x in enumerate(range(-13, 14, 2)):
        eave = min(10, 20 - x)
        y1, y2 = (-eave, 0) if side == "south" else (0, eave)
        prism(f"{side}_standing_seam_{index}", [(x,y1),(x+.07,y1),(x+.07,y2),(x,y2)],
              lambda x,y: roof_height(x,y) + 0.22,
              lambda x,y: roof_height(x,y) + 0.29, "gunmetal")
for side, x1, x2 in [("west", -14, -13.75), ("east", 13.75, 14)]:
    eave = 10 if side == "west" else 6
    for index, (y1, y2) in enumerate([(-eave, 0), (0, eave)]):
        prism(f"{side}_gable_closure_{index}", [(x1,y1),(x2,y1),(x2,y2),(x1,y2)],
              lambda x,y: 8.49, roof_height, "gunmetal")

for level,z in [("ground",1.0),("upper",4.7)]:
    def wall_top(x, y):
        return roof_height(x,y) if level == "upper" else 4.48

    for y in [-4.9,0.15,4.55]:
        # The back west bay is the approach to the lower ramp. Leave
        # a wide opening aligned with its landing, including wall clearance.
        if y == 4.55:
            continue
        start = -13.75
        prism(f"{level}_west_room_divider_{y}",[(start,y),(-5,y),(-5,y+.14),(start,y+.14)],
              lambda x,y:z,wall_top,"gunmetal")
    for y1,y2 in [(-9.8,-8.3),(-6.6,-3.4),(-1.8,.65),(3.45,4.25)]:
        for low,high in ([(y1,0),(0,y2)] if y1 < 0 < y2 else [(y1,y2)]):
            prism(f"{level}_hall_wall_{low}",[(-5.15,low),(-5,low),(-5,high),(-5.15,high)],
                  lambda x,y:z,wall_top,"gunmetal")
    if level == "upper":
        for low,high in [(-8.3,-6.6),(-3.4,-1.8),(.65,3.45)]:
            prism(f"upper_hall_wall_header_{low}",[(-5.15,low),(-5,low),(-5,high),(-5.15,high)],
                  lambda x,y:z+2.55,wall_top,"gunmetal")
for i,(x1,y1,x2,y2) in enumerate([(10,-10,14,-6),(14,-6,14,6),(14,6,10,10)]):
    length=((x2-x1)**2+(y2-y1)**2)**0.5
    nx,ny=-(y2-y1)/length*0.08,(x2-x1)/length*0.08
    polygon=[(x1,y1),(x2,y2),(x2+nx,y2+ny),(x1+nx,y1+ny)]
    prism(f"window_{i}",polygon,lambda x,y:1.25,lambda x,y:8.2,"glass")
    prism(f"window_{i}_sill", polygon, lambda x,y:1, lambda x,y:1.25, "gunmetal")
    prism(f"window_{i}_lintel", polygon, lambda x,y:8.2, roof_height, "gunmetal")
    anchors.append({"name":f"window_{i}","type":"non_passable_portal","rooms":["exterior","great_room"],
                    "edge":[[x1,y1],[x2,y2]],"vertical_m":[1.25,8.2]})
    for j in range(4):
        t=j/3
        x,y=x1+(x2-x1)*t,y1+(y2-y1)*t
        box(f"mullion_{i}_{j}",x-.09,y-.09,x+.09,y+.09,1,8.5)
for i,(x,y,z) in enumerate([(12,3,1),(7.8,3.35,1),(4.4,3.35,1),(-2.2,2.8,4.7),
                            (-5,-12,0),(-6.6,-11.2,0),(5,-12,0),(6.6,-11.2,0),
                            (13.4,-8.8,0),(15.1,-4.3,0),(15.1,4.3,0)]):
    prefix = "exterior_" if z == 0 else ""
    ring = [(x+.43*math.cos(j*math.tau/16),y+.43*math.sin(j*math.tau/16)) for j in range(16)]
    if prefix:
        prism(f"exterior_planter_footing_{i}",ring,lambda x,y:-1.55,lambda x,y:z,"floor")
    prism(f"{prefix}planter_{i}", ring, lambda x,y:z, lambda x,y:z+.42, "gunmetal")
    for j in range(12):
        angle = j*math.tau/12 + i*.3
        dx, dy = math.cos(angle), math.sin(angle)
        reach = .36 + .12*(j%3)
        height = .59 + .16*(j%4)
        offset = len(vertices)+1
        for k in range(7):
            t = k/6
            width = .018 + .15*math.sin(math.pi*t)
            cx,cy = x+dx*reach*t,y+dy*reach*t
            cz = z+.42+height*(t-.34*t*t)
            vertices.extend([(cx+dy*width,cy-dx*width,cz-.08*width),
                             (cx,cy,cz+.18*width),
                             (cx-dy*width,cy+dx*width,cz-.08*width)])
        leaf = []
        for k in range(6):
            for column in range(2):
                start = offset+k*3+column
                face = (start,start+1,start+4,start+3)
                leaf.extend([face,tuple(reversed(face))])
        faces.append((f"{prefix}plant_{i}_{j}", "leaves", leaf))
box("foyer_terminal_backplate",3.20,-9.81,4.10,-9.54,1.72,2.72)
anchors.append({"name":"foyer_structure_terminal","type":"native_structure_management",
                "cell":"main_hall","position_xyz":[3.65,1,-9.42],
                "script":"terminal.terminal_structure"})
for a in anchors:
    if a["type"]=="walkable_ramp":
        assert 0<a["grade"]<0.16
assert len([a for a in anchors if a["type"]=="seat"])==0
assert len([a for a in anchors if a["type"]=="container"])==0
mtl={"gunmetal":(.055,.064,.076),"floor":(.22,.19,.16),"glass":(.2,.38,.45),
     "fabric":(.13,.12,.11),"leaves":(.12,.28,.1),"amber":(1,.48,.14)}
with (out/"Imperial_Mansion_Blockout.mtl").open("w") as f:
    for name,color in mtl.items():
        f.write(f"newmtl {name}\nKd {' '.join(map(str,color))}\n")
        if name=="glass":
            f.write("d 0.28\n")
with (out/"Imperial_Mansion_Blockout.obj").open("w") as f:
    f.write("mtllib Imperial_Mansion_Blockout.mtl\n")
    for x,y,z in vertices:
        f.write(f"v {x:.4f} {z:.4f} {-y:.4f}\n")
    for name,material,polygons in faces:
        f.write(f"o {name}\nusemtl {material}\n")
        for polygon in polygons:
            f.write("f "+" ".join(map(str,polygon))+"\n")
(out/"Native_Integration_Anchors.json").write_text(json.dumps({
    "status":"authoring blockout, native assets pending","requested_lots":5,
    "requested_structure_item_limit":5000,
    "housing_donor":"object/building/player/player_house_generic_large_window_s01.iff",
    "anchors":anchors,
},indent=2))
print(f"Built {len(faces)} blockout objects and {len(anchors)} placement anchors.")

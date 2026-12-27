"""Player-scale stone plinth and continuous entry grade, in building-local metres."""

def approach_height(layout, y):
    porch = layout["porch"]
    # The tiles, portal sill and landing share the top of the foundation.
    fraction = (y - porch["toe_y"]) / (porch["landing_y"] - porch["toe_y"])
    return porch["toe_height"] + (porch["rise"] - porch["toe_height"]) * min(1., max(0., fraction))


def porch_outline(layout):
    p = layout["porch"]
    foot, head = p["toe_half_width"], p["half_width"]
    toe, landing, sill = p["toe_y"], p["landing_y"], layout["threshold_y"]
    door = layout["door_half_width"]
    return [(-foot,toe),(foot,toe),(head,landing),(head,sill),(door,sill),
            (-door,sill),(-head,sill),(-head,landing)]


def build_floor_and_foundation(geometry, layout, hall):
    p = layout["porch"]
    floor = geometry()
    center = tuple(layout["bar_center_xy"])
    for a,b in zip(hall,hall[1:]+hall[:1]):
        triangle = (center,a,b)
        floor.face([(x,y,p["rise"]) for x,y in triangle], "floor",
                   [(x/2.1,y/2.1) for x,y in triangle])
    floor.output("Hall | seamless tiled floor", "Interior")

    deck = geometry()
    outline = porch_outline(layout)
    left, right = outline[0], outline[1]
    for section in ([left,right,outline[2],outline[-1]], outline[2:]):
        deck.face([(x,y,approach_height(layout,y)) for x,y in section], "basalt",
                  [(x/2.1,y/2.1) for x,y in section])
    for a,b in zip(outline,outline[1:]+outline[:1]):
        if a[1]==b[1]==layout["threshold_y"]:
            continue
        deck.face([(*a,-1.9),(*b,-1.9),(*b,approach_height(layout,b[1])),(*a,approach_height(layout,a[1]))],"cladding")
    for side in (-1,1):
        for offset,width,mat in ((.22,.055,"brass"),(.42,.026,"metal")):
            def edging(width_at_y,y,s):
                return (side*(width_at_y-offset+s), y, approach_height(layout,y)+.005)
            for w,y,v,z in ((p["toe_half_width"],p["toe_y"],p["half_width"],p["landing_y"]),
                            (p["half_width"],p["landing_y"],p["half_width"],layout["threshold_y"])):
                strip = [edging(w,y,-width/2),edging(w,y,width/2),edging(v,z,width/2),edging(v,z,-width/2)]
                deck.face(strip if side>0 else strip[::-1],mat)
    deck.output("Porch | tapered arrival ramp and landing","Exterior")

    # An open perimeter skirt intersects the terrain even on a sloping lot.
    # Leave the entry bay open through every course (including the top lip).
    skirt = geometry()
    def profile(v,scale,z):
        x,y=v
        return (x*scale,.7+(y-.7)*scale,z)
    courses = [(1.064,-2.25),(1.064,.08),(1.076,.13),(1.076,.25),
               (1.069,.30),(1.069,.43),(1.073,.46),(1.073,.52),(1.028,.52)]
    finishes = ["basalt","metal","basalt","metal","cladding","brass","metal","basalt"]
    for a,b in zip(hall[:-1],hall[1:]):
        for (s,z),(t,h),mat in zip(courses,courses[1:],finishes):
            skirt.face([profile(a,s,z),profile(b,s,z),profile(b,t,h),profile(a,t,h)],mat)
    skirt.output("Foundation | coursed basalt perimeter and coping","Exterior")

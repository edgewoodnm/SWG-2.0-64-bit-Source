"""Build the editable Gothic Manor scene with Blender 4.2."""
from pathlib import Path
import math
import random

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene


def collection(name):
    result = bpy.data.collections.new(name)
    scene.collection.children.link(result)
    return result


shell = collection("Exterior")
rooms = collection("Interior")
fixtures = collection("Fixture anchors")
preview = collection("Preview")
furniture = collection("Future furniture")
furniture.hide_render = True
furniture.hide_viewport = True
door_parts = collection("Front sliding door")
apertures = collection("Window portal outlines")
apertures.hide_render = True


def place(obj, target):
    for previous in list(obj.users_collection):
        previous.objects.unlink(obj)
    target.objects.link(obj)


def material(name, color, pattern, metal=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    surface = nodes.get("Principled BSDF")
    surface.inputs["Metallic"].default_value = metal
    surface.inputs["Roughness"].default_value = .67 if not metal else .36
    if pattern == "glass":
        surface.inputs["Base Color"].default_value = (*color, 1)
        surface.inputs["Emission Color"].default_value = (*color, 1)
        surface.inputs["Emission Strength"].default_value = 1.6
        return mat
    image = bpy.data.images.new(name + " original albedo", 256, 256)
    rng = random.Random(name)
    pixels = []
    for y in range(256):
        for x in range(256):
            if pattern in {"stone", "slate"}:
                height = 32 if pattern == "stone" else 16
                width = height * 2
                row = y // height
                column = (x + (row % 2) * height) % width
                grout = y % height < 2 or column < 2
                variation = .58 if grout else .91 + .12 * math.cos(row * 2.2 + (x - column) * .08)
            elif pattern == "wood":
                variation = .9 + .12 * math.sin(x * .58 + math.sin(y * .045)) + .07 * math.sin(x * 1.5)
            elif pattern == "rug":
                edge = min(x, y, 255 - x, 255 - y)
                motif = (math.cos((x+y)*math.tau/42)+math.cos((x-y)*math.tau/42))*.5
                variation = (.65 + .24*motif if edge > 17 else
                             1.24 if edge in range(5,9) or edge in range(12,16) else .42)
            else:
                variation = .91 + .07 * math.cos(x * .2 + y * .03)
            variation += rng.uniform(-.055, .055)
            pixels.extend([min(1, max(0, channel * variation)) for channel in color] + [1])
    image.pixels.foreach_set(pixels)
    image.pack()
    texture = nodes.new("ShaderNodeTexImage")
    texture.image = image
    mat.node_tree.links.new(texture.outputs["Color"], surface.inputs["Base Color"])
    return mat


ashlar = material("Manor charcoal ashlar", (.28, .31, .34), "stone")
slate = material("Manor blue slate", (.11, .17, .23), "slate")
limestone = material("Manor interior limestone", (.35, .30, .26), "stone")
floor = material("Manor flagstone", (.27, .25, .24), "stone")
oak = material("Manor smoked oak", (.22, .105, .052), "wood")
iron = material("Manor blackened iron", (.12, .14, .16), "iron", .65)
leaves = material("Manor deep green foliage", (.12, .29, .16), "wood")
amber = material("Manor amber light glass", (1, .48, .14), "glass")
moon = material("Manor cool glazing", (.34, .52, .75), "glass")
wax = material("Manor ivory beeswax", (.82,.66,.42), "iron")
flame = material("Manor candle flame", (1,.79,.35), "glass")
rug = material("Manor burgundy carpet", (.56,.10,.14), "rug")
lacquer = material("Manor crimson lacquer", (.48,.065,.09), "wood")


def box(name, xyzh, size, mat, target=rooms):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyzh)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    place(obj, target)
    return obj


def mesh(name, points, faces, mat, target):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    target.objects.link(obj)
    data.materials.append(mat)
    uv = data.uv_layers.new()
    for poly in data.polygons:
        for index in poly.loop_indices:
            x, y, z = data.vertices[data.loops[index].vertex_index].co
            uv.data[index].uv = ((x + .1 * y) / 3, (y + z) / 3)
    return obj


def ramp(name, left, right, start, end, low, high, target):
    points = [(left, start, low), (right, start, low), (right, end, high), (left, end, high)]
    points += [(x, y, z - .24) for x, y, z in points]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    if end < start:
        faces = [tuple(reversed(face)) for face in faces]
    return mesh(name, points, faces, floor, target)


def rail(name, x, y1, y2, z1, z2):
    for index in range(11):
        t = index / 10
        box(f"{name} baluster {index + 1}", (x, y1 + (y2 - y1) * t, z1 + (z2 - z1) * t + .5),
            (.075, .075, 1), iron)
    beam = box(name + " handrail", (x, (y1 + y2) / 2, (z1 + z2) / 2 + 1),
               (.13, math.hypot(y2-y1, z2-z1), .12), oak)
    beam.rotation_euler.x = math.atan2(z2-z1, y2-y1)


def roof(name, x, y, width, depth, bottom, ridge, front_gable=False):
    a, b = width / 2, depth / 2
    points = [(x-a,y-b,bottom), (x+a,y-b,bottom), (x+a,y+b,bottom), (x-a,y+b,bottom)]
    if front_gable:
        points += [(x, y-b, ridge), (x,y+b,ridge)]
        faces = [(0,1,4),(1,2,5,4),(2,3,5),(3,0,4,5),(3,2,1,0)]
    else:
        points += [(x-a*.69,y,ridge),(x+a*.69,y,ridge)]
        faces = [(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4),(3,2,1,0)]
    return mesh(name, points, faces, slate, shell)


def anchor(name, position, template):
    obj = bpy.data.objects.new(name, None)
    obj.location = position
    obj.empty_display_type = "CUBE"
    obj.empty_display_size = .45
    obj["fixture"] = template
    fixtures.objects.link(obj)
    return obj


def rod(name, start, end, radius, mat):
    start, end = Vector(start), Vector(end)
    span = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=radius, depth=span.length,
                                      location=(start + end) / 2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = span.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    place(obj, furniture)


def ornament(name, center, radial_profile, mat):
    sides = 10
    x,y,z = center
    vertices = [(x+r*math.cos(i*math.tau/sides), y+r*math.sin(i*math.tau/sides), z+height)
                for height,r in radial_profile for i in range(sides)]
    faces = [(j*sides+i,j*sides+(i+1)%sides,(j+1)*sides+(i+1)%sides,(j+1)*sides+i)
             for j in range(len(radial_profile)-1) for i in range(sides)]
    faces.extend([tuple(reversed(range(sides))),
                  tuple((len(radial_profile)-1)*sides+i for i in range(sides))])
    mesh(name, vertices, faces, mat, furniture)


def chandelier(x, y):
    ornament("Iron ceiling rose", (x,y,8.67), [(0,.15),(.12,.31),(.17,.31)], iron)
    rod("Chandelier central stem",(x,y,5.99),(x,y,7.95),.047,iron)
    for index in range(8):
        h=8.62-index*.106
        if index % 2:
            points=[(x,y+.052*math.cos(i*math.tau/8),h+.074*math.sin(i*math.tau/8)) for i in range(8)]
        else:
            points=[(x+.052*math.cos(i*math.tau/8),y,h+.074*math.sin(i*math.tau/8)) for i in range(8)]
        for a,b in zip(points, points[1:]+points[:1]):
            rod("Wrought chain link",a,b,.014,iron)
    for height,radius,count in [(7.15,.72,6),(6.10,1.42,10)]:
        points=[(x+radius*math.cos(i*math.tau/count),y+radius*math.sin(i*math.tau/count),height)
                for i in range(count)]
        for i,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
            for offset in (-.12,.10):
                rod("Iron chandelier rim",(a[0],a[1],height+offset),(b[0],b[1],height+offset),.046,iron)
            t=(i+.5)*math.tau/count
            p=(x+(radius+.24)*math.cos(t),y+(radius+.24)*math.sin(t),height+.18)
            mid=((a[0]+b[0])/2,(a[1]+b[1])/2,height-.1)
            rod("Candle bracket",mid,p,.038,iron)
            for direction in (-1,1):
                curl=[]
                for j in range(8):
                    angle=j*.49
                    distance=.115*(1-j/9)
                    offset=direction*(.115+distance*math.cos(angle))
                    curl.append((mid[0]-math.sin(t)*offset,mid[1]+math.cos(t)*offset,
                                 height+distance*math.sin(angle)))
                for v,w in zip(curl,curl[1:]):
                    rod("Scrolled ironwork",v,w,.015,iron)
            if i%2==0:
                rod("Tier suspension",a,(x,y,height+.80),.028,iron)
            ornament("Petal candle cup",p,[(-.06,.045),(0,.12),(.065,.16)],iron)
            ornament("Beeswax candle",(p[0],p[1],p[2]+.065),[(0,.064),(.24,.057),(.27,.054)],wax)
            ornament("Luminous candle flame",(p[0],p[1],p[2]+.33),
                     [(0,.020),(.042,.048),(.092,.032),(.156,.001)],flame)
    ornament("Iron pendant finial",(x,y,5.70),[(0,.015),(.16,.12),(.32,.07),(.51,.02)],iron)


def arch(x,y,z,width,height):
    return [(x-width/2,y,z),(x+width/2,y,z)] + [
        (x+width/2*math.cos(t*math.pi/12),y,z+height*(.69+.31*math.sin(t*math.pi/12)))
        for t in range(13)]


def beam(name,a,b,thickness,mat,target):
    start,end = Vector(a),Vector(b)
    direction = end-start
    obj = box(name,(start+end)/2,(thickness,thickness,direction.length+thickness*.45),mat,target)
    obj.rotation_euler = direction.to_track_quat("Z","Y").to_euler()
    return obj


def window(name, x, y, z, width, height, mat, target, inward=False):
    outline=arch(x,y,z,width,height)
    winding = tuple(reversed(range(15))) if inward else tuple(range(15))
    pane=mesh(name,outline,[winding],mat,target)
    pane["native_window_glass"]=True
    surface=mat.node_tree.nodes.get("Principled BSDF")
    surface.inputs["Alpha"].default_value=.26
    surface.inputs["Emission Strength"].default_value=0
    frame_y=y+(.055 if inward else -.055)
    frame=arch(x,frame_y,z,width,height)
    for a,b in zip(frame,frame[1:]+frame[:1]):
        beam(name+" perimeter",a,b,.075,iron,target)
    beam(name+" mullion",(x,frame_y,z),(x,frame_y,z+height),.065,iron,target)
    beam(name+" transom",(x-width/2,frame_y,z+height*.69),
         (x+width/2,frame_y,z+height*.69),.055,iron,target)
    if target == rooms:
        wall_y = -17.85 if y<0 else 17.85
        marker=mesh("Window aperture",arch(x,wall_y,z,width,height),[winding],mat,apertures)
        marker.hide_render=True
        marker.hide_set(True)
        front=arch(x,wall_y-1,z,width,height)
        back=arch(x,wall_y+1,z,width,height)
        shell_faces=[tuple(range(15)),tuple(reversed(range(15,30)))]
        shell_faces += [(i,i+15,(i+1)%15+15,(i+1)%15) for i in range(15)]
        cutter=mesh("Window cutting solid",front+back,shell_faces,mat,apertures)
        for wall in [obj for obj in [*shell.objects,*rooms.objects]
                     if obj.name.startswith(("Front wall beside entry","Rear wall","Ground-floor interior rear lining","Upper rear lining"))
                     and abs(obj.location.y-wall_y)<.5
                     and abs(obj.location.x-x)<obj.dimensions.x/2
                     and obj.location.z-obj.dimensions.z/2<z+height
                     and obj.location.z+obj.dimensions.z/2>z]:
            bpy.context.view_layer.objects.active=wall
            modifier=wall.modifiers.new("Arched window opening","BOOLEAN")
            modifier.object=cutter
            modifier.operation="DIFFERENCE"
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        bpy.data.objects.remove(cutter,do_unlink=True)


WIDTH, DEPTH = 40, 36
box("Ground floor", (0,0,.85), (WIDTH,DEPTH,.30), floor)
for sign in (-1, 1):
    box("Outer long wall", (sign*19.85,0,5), (.30,DEPTH,8), ashlar, shell)
    box("Front wall beside entry", (sign*10.85,-17.85,5), (18.3,.30,8), ashlar, shell)
box("Entry lintel wall", (0,-17.85,6.25), (3.4,.30,5.5), ashlar, shell)
box("Rear wall", (0,17.85,5), (WIDTH,.30,8), ashlar, shell)
box("Ground-floor interior rear lining", (0,17.62,3), (39.4,.13,4), limestone)
box("Upper rear lining", (0,17.62,7), (39.4,.13,4), limestone)
roof("Hipped slate roof", 0,0,41,37,9,15)
for x, width in [(-12,5),(0,10),(12,5)]:
    roof("Front gable",x,-14,width,9,8.6,13 if x else 15.5,True)
for x in (-15,15):
    box("Stone chimney", (x,6,14), (1.35,1.35,5), ashlar, shell)
    box("Chimney cap", (x,6,16.6), (1.65,1.65,.25), ashlar, shell)
for x in (-16,-11,-6,6,11,16):
    for z in (2.2,5.7):
        window("Front arched window",x,-18.03,z,1.9,2.35,amber,shell)
        window("Interior front window",x,-17.52,z,1.9,2.35,moon,rooms, inward=True)
for x in (-3.2,0,3.2):
    window("High hall window",x,17.53,5.7,2.15,2.9,moon,rooms)
    window("Exterior high hall window",x,18.03,5.7,2.15,2.9,amber,shell,inward=True)
for x in (-16,-12,12,16):
    for z in (2.2,5.7):
        window("Interior rear wing window",x,17.50,z,1.9,2.35,moon,rooms)
        window("Exterior rear wing window",x,18.03,z,1.9,2.35,amber,shell,inward=True)
box("Raised stone foundation", (0,0,-.15), (40,36,2.30), ashlar, shell)
box("Extended front foundation", (0,-21,-.15), (15,6,2.30), ashlar, shell)
box("Level front porch", (0,-21,.85), (15,6,.30), floor, shell)
box("Porch canopy", (0,-20,5.3), (13,4,.45), ashlar, shell)
for x in (-5.8,-2.15,2.15,5.8):
    box("Porch stone pier", (x,-21.55,3.1), (.62,.62,4.2), ashlar, shell)
ramp("Exterior approach ramp", -2.9,2.9,-46,-24,-1,1,shell)
door_y=-17.93
box("Crimson sliding front door",(0,door_y,2.25),(3.38,.17,2.48),lacquer,door_parts)
for x in (-1.60,0,1.60):
    box("Iron door stile",(x,door_y,2.25),(.13,.23,2.48),iron,door_parts)
for z in (1.08,2.12,3.42):
    box("Iron door crosspiece",(0,door_y,z),(3.38,.23,.13),iron,door_parts)
for side in (-1,1):
    for x in (-.87,.87):
        panel=arch(x,door_y+side*.107,2.20,1.12,1.07)
        for a,b in zip(panel,panel[1:]+panel[:1]):
            beam("Gothic door tracery",a,b,.055,iron,door_parts)
        for direction in (-1,1):
            beam("Door panel ironwork",(x-.37,door_y+side*.113,2.72+direction*.30),
                 (x+.37,door_y+side*.113,2.72-direction*.30),.033,iron,door_parts)
    for x in (-.19,.19):
        box("Iron pull handle",(x,door_y+side*.15,2.13),(.075,.09,.31),iron,door_parts)

# The hall, rear landing and upper gallery use a single continuous route.
ramp("Lower hall ramp", -4.6,-.5,-10,11,1,3.65,rooms)
box("Half-landing", (0,12.4,3.50), (10,2.8,.30), floor)
ramp("Upper return ramp", .5,4.6,11,-10,3.65,5,rooms)
box("Upper gallery crosswalk", (0,-14,4.85), (39.8,8,.30), floor)
for label,y,z,sections in [
    ("Upper gallery guard",-10,5,[(-6,.5),(4.6,6)]),
    ("Landing outer guard",13.76,3.65,[(-4.96,4.96)]),
    ("Landing inner guard",11.04,3.65,[(-4.96,-4.6),(-.5,.5),(4.6,4.96)]),
]:
    for left,right in sections:
        width=right-left
        box(label+" rail",((left+right)/2,y,z+1),(width,.13,.12),oak)
        for i in range(max(1,math.ceil(width/.48))+1):
            count=max(1,math.ceil(width/.48))
            box(label+" post",(left+width*i/count,y,z+.5),(.075,.075,1),iron)
for x in (-4.96,4.96):
    rail("Landing side guard",x,11.04,13.76,3.65,3.65)
for name,x,start,end,lo,hi in [
    ("Lower outer", -4.6,-10,11,1,3.65), ("Lower inner", -.5,-10,11,1,3.65),
    ("Upper inner", .5,11,-10,3.65,5), ("Upper outer", 4.6,11,-10,3.65,5),
]:
    rail(name,x,start,end,lo,hi)
for sign in (-1,1):
    box("Wing upper floor", (sign*14.45,4,4.85), (10.9,28,.30), floor)
    box("Upper door walkway", (sign*7.5,4,4.85), (3,28,.30), floor)
    rail("Upper door walkway",sign*6,-10,17.6,5,5)
    for z in (1,5):
        for y,length in [(-13,9),(.6,12.8),(14.8,5.4)]:
            box("Wing passage wall", (sign*9,y,z+1.85), (.26,length,3.7), limestone)
        for x in (10.9,17.9):
            box("Wing room divider", (sign*x,5,z+1.85), (3.7,.26,3.7), limestone)
        box("Wing divider lintel", (sign*14.4,5,z+3.25), (3.3,.26,.90), oak)
        for lo,hi in ((-17.55,4.86),(5.14,17.52)):
            box("Continuous oak side panel", (sign*19.57,(lo+hi)/2,z+.55), (.12,hi-lo,1.1), oak)
        for y in (-17.48,17.48):
            box("Oak wing end panel", (sign*14.4,y,z+.55), (10.55,.10,1.1), oak)
        for y,length in [(-13,9),(.6,12.8),(14.8,5.4)]:
            box("Oak wing passage panel",(sign*9.18,y,z+.55),(.10,length,1.1),oak)

box("Fireplace hearth", (0,17,1.12), (3.9,1.6,.24), limestone)
for x in (-1.65,1.65):
    box("Fireplace jamb", (x,17.25,2.1), (.45,.72,2.2), limestone)
box("Fireplace mantel", (0,17.25,3.34), (4.1,.85,.28), limestone)
for x,y,z,w,d in [(0,15.05,1,4.2,2.15), (0,-14.3,1,3.0,3.1)]+[
        (x,y,5,6.0,7.8) for x in (-14.45,14.45) for y in (-8.6,11.1)]:
    box("Burgundy patterned carpet",(x,y,z+.012),(w,d,.024),rug)
box("Interior ceiling", (0,0,8.9), (39.6,35.8,.30), oak)
for y in (-14,-7,0,7,14):
    box("Ceiling crossbeam", (0,y,8.63), (39.4,.32,.35), oak)
for x,y in ((-6.7,-23),(6.7,-23),(-4.8,-20),(4.8,-20)):
    z = 1
    box("Carved stone planter", (x,y,z+.29), (.92,.92,.58), limestone, shell)
    for index in range(7):
        theta=index*math.tau/7
        u,v=math.cos(theta),math.sin(theta)
        mesh("Planter leaf", [(x,y,z+.5),(x+.26*u-.12*v,y+.26*v+.12*u,z+1.16),
              (x+.70*u,y+.70*v,z+1.35),(x+.26*u+.12*v,y+.26*v-.12*u,z+1.09)],
             [(0,1,2,3),(3,2,1,0)], leaves, shell)
box("Terminal stone backing", (4.6,-17.53,1.87), (1.35,.44,1.74), limestone)
anchor("Hearth fire effect", (0,16.85,1.27), "object/static/particle/pt_campfire_nosmoke.iff")
anchor("Foyer housing terminal", (4.6,-17.24,1), "object/tangible/terminal/terminal_player_structure_nosnap.iff")
anchor("Exterior ejection point", (0,-48,0), "structure ejection")
anchor("House sign", (-5.8,-21.93,1.85), "stock player structure sign")
chandelier(0, -3.5)


def light(name, pos, power, color, size):
    data = bpy.data.lights.new(name, "POINT")
    data.energy = power
    data.color = color
    data.shadow_soft_size = size
    obj = bpy.data.objects.new(name, data)
    obj.location = pos
    preview.objects.link(obj)


light("Moonlit hall", (0,14,7), 5400, (.47,.64,1), 3)
light("Hearth preview", (0,16.6,1.6), 220, (1,.31,.09), .5)
light("Front moonlight", (6,-28,21), 30000, (.54,.67,1), 9)
light("Porch lanterns", (0,-21,4), 1500, (1,.52,.23), 2)
box("Render ground", (0,0,-.28), (110,110,.28), ashlar, preview)


def camera(name, pos, target, lens):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    obj.location = pos
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    data.lens = lens
    preview.objects.link(obj)
    return obj


exterior_camera = camera("Exterior approach", (35,-57,22), (0,-6,6), 34)
interior_camera = camera("Foyer looking toward gallery", (1.6,-16.5,2.75), (0,10,4.2), 24)
if scene.world is None:
    scene.world = bpy.data.worlds.new("Scene world")
scene.world.color = (.22,.22,.22)
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 1200
scene.render.resolution_y = 800
scene.render.resolution_percentage = 100
scene["housing_lots"] = 1
scene["housing_item_capacity_target"] = 5000
scene["housing_status"] = "Blender blockout; native export and fixture verification pending"
scene.camera = exterior_camera
target = ROOT / "Gothic Manor.blend"
if target.exists():
    raise FileExistsError(target)
bpy.ops.wm.save_as_mainfile(filepath=str(target))

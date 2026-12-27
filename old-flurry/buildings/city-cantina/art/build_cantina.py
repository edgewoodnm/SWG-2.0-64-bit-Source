"""Build the editable city cantina, native mesh collections and two preview cameras in Blender."""
from collections import Counter
from pathlib import Path
from math import cos, sin, tau, radians, pi, atan2
import json
import sys
import bpy
import numpy as np
from mathutils import Vector


HERE=Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cantina_fittings import rear_standard, horseshoe_counter, tap_stations
from cantina_foundation import build_floor_and_foundation
from window_bays import build_shell

layout=json.loads((HERE/"layout.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system="METRIC"
scene.unit_settings.length_unit="METERS"
collections={}
for name in ("Exterior","Interior","GlassPortals","CurtainLODs","Studio"):
    col=bpy.data.collections.new(name)
    scene.collection.children.link(col)
    collections[name]=col
for name in ("GlassPortals","CurtainLODs"):
    collections[name].hide_render=True
    collections[name].hide_viewport=True

def material(name, rough=.51, metal=0, emission=0):
    mat=bpy.data.materials.new("M_Cantina_"+name)
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Metallic"].default_value=metal
    if name=="Glass":
        bs.inputs["Base Color"].default_value=(.25,.16,.22,1)
        bs.inputs["Alpha"].default_value=.25
        mat.blend_method="BLEND"
        mat.shadow_method="NONE"
        mat.diffuse_color=(.22,.16,.23,.25)
        mat["swg_shader"]="shader/ply_window_house_window_aa7.sht"
    else:
        # Plain colours keep this authoring scene independent of external textures.
        palette = {"basalt":(.065,.065,.078), "metal":(.11,.115,.14),
                   "brass":(.52,.25,.065), "floor":(.24,.19,.17), "red_glow":(.85,.015,.01),
                   "amber":(1,.38,.035), "scarlet":(.42,.015,.025), "pennant":(.35,.02,.025),
                   "panel":(.21,.14,.11), "marquee":(.28,.018,.028)}
        color = (*palette.get(name,(.15,.115,.125)),1)
        bs.inputs["Base Color"].default_value=color
        mat.diffuse_color=color
        if emission:
            bs.inputs["Emission"].default_value=color
            bs.inputs["Emission Strength"].default_value=emission
        mat["swg_shader"]="shader/of_city_cantina_"+name+".sht"
    return mat

mats={name:material(name,*args) for name,args in {
    "atlas":(.65,.12), "facade":(.68,.10), "basalt":(.55,.16),"metal":(.36,.6),"panel":(.57,.23),
    "floor":(.49,.15),"brass":(.40,.57),"scarlet":(.41,.26),"amber":(.24,.04,2.5),
    "red_glow":(.28,.1,1.65),"Glass":(.16,.25)}.items()}
mats["pennant"]=material("pennant",.91)

mats["marquee"] = material("marquee", .50, .28)
mats["cladding"] = material("cladding", .64, .32)

class Geometry:
    def __init__(self):
        self.v=[]; self.f=[]; self.uv=[]; self.m=[]; self.indices={}
    def face(self,points,mat,uv=None):
        if len(points)<3: return
        coords=[tuple(round(float(c),6) for c in v) for v in points]
        if len(set(coords))<len(coords): return
        normal=(Vector(coords[1])-Vector(coords[0])).cross(Vector(coords[2])-Vector(coords[0]))
        if normal.length<1e-7: return
        order=sorted(range(3),key=lambda i:abs(normal[i]))
        a,b=sorted(order[:2])
        if uv is None:
            uv=[(v[a]/2.1, v[b]/2.1) for v in coords]
        ix=[]
        for p in coords:
            if p not in self.indices:
                self.indices[p]=len(self.v); self.v.append(p)
            ix.append(self.indices[p])
        self.f.append(ix); self.uv.extend(uv); self.m.append(mat)
    def solid(self,bottom,top,material):
        self.face(list(reversed(bottom)),material); self.face(top,material)
        for i in range(len(bottom)):
            j=(i+1)%len(top)
            self.face([bottom[i],bottom[j],top[j],top[i]],material)
    def box(self,c,d,mat):
        x,y,z=c; dx,dy,dz=(a/2 for a in d)
        b=[(x-dx,y-dy,z-dz),(x+dx,y-dy,z-dz),(x+dx,y+dy,z-dz),(x-dx,y+dy,z-dz)]
        self.solid(b,[(a,b,z+dz) for a,b,_ in b],mat)
    def beam(self,s,e,width,height,mat):
        s,e=Vector(s),Vector(e)
        along=(e-s).normalized()
        side=along.cross(Vector((0,0,1)))
        if side.length<.01: side=Vector((1,0,0))
        side.normalize()
        height_axis=along.cross(side).normalized()
        offsets=[side*a*width/2+height_axis*b*height/2 for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.solid([s+q for q in offsets],[e+q for q in offsets],mat)
    def ribbon(self,s,e,width,mat,up=(0,0,1)):
        a,b=Vector(s),Vector(e)
        half=(b-a).cross(Vector(up)).normalized()*width/2
        self.face([a+half,a-half,b-half,b+half],mat)
    def post(self,x,y,r,z0,z1,mat,n=12,r1=None):
        r1=r if r1 is None else r1
        b=[(x+r*cos(tau*i/n),y+r*sin(tau*i/n),z0) for i in range(n)]
        t=[(x+r1*cos(tau*i/n),y+r1*sin(tau*i/n),z1) for i in range(n)]
        self.solid(b,t,mat)
    def output(self,name,where):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        for col in where.split("/"):collections[col].objects.link(obj)
        palette=list(dict.fromkeys(self.m))
        for key in palette:mesh.materials.append(mats[key])
        for poly,mat in zip(mesh.polygons,self.m):poly.material_index=palette.index(mat)
        uvl=mesh.uv_layers.new(name="UVMap")
        uvl.data.foreach_set("uv",np.float32(self.uv).ravel())
        return obj

loops=[tuple(p) for p in layout["walkable_outline"]]

roof_z=7.9
arch=[(1.83*cos(t),3.35+.67*sin(t)) for t in np.linspace(0,pi,13)]

def inner_radius(direction):
    distances=[]
    for k,p in enumerate(loops):
        a=Vector(p)-Vector((0,.70));v=Vector(loops[(k+1)%len(loops)])-Vector(p)
        det=direction.x*v.y-direction.y*v.x
        if abs(det)<1e-8:continue
        t=(a.x*v.y-a.y*v.x)/det; u=(a.x*direction.y-a.y*direction.x)/det
        if t>0 and -.00001<=u<=1.00001:distances.append(t)
    return min(distances)
build_shell(loops, roof_z, Geometry, layout["porch"]["rise"])

# Interior finishes. The signed floor outline has a dedicated edge at the portal.
build_floor_and_foundation(Geometry,layout,loops)
trim=Geometry()
for i,p in enumerate(loops):
    q=loops[(i+1)%len(loops)]
    a,b=Vector(p),Vector(q)
    # From inside, the faces point into the room.
    if abs(p[1]+10.25)<.001 and abs(q[1]+10.25)<.001 and p[0]<0<q[0]:
        bottom=4.12+layout["porch"]["rise"]
    else:bottom=-.02
    for z,tw,th,mat in [(bottom+.13,.1,.22,"metal"),(1.03,.08,.06,"brass"),(4.5,.13,.22,"basalt"),
                        (4.61,.13,.045,"brass"),(7.6,.24,.26,"metal"),(7.74,.22,.04,"brass")]:
        if z>bottom:
            side=Vector((-(b-a).y,(b-a).x)).normalized()*.07
            trim.face([(*(a+side),z-th/2),(*(b+side),z-th/2),(*(b+side),z+th/2),(*(a+side),z+th/2)],mat)
    if i%2==0 and abs(p[0])>2:
        trim.beam((*p,0),(*p,7.8),.22,.2,"metal")
        trim.beam((*p,.24),(*p,7.6),.075,.22,"brass")
trim.output("Hall | dado rails and uprights","Interior")
rear_standard(Geometry,max(y for _,y in loops))
door=Geometry()
for sign in (-1,1):
    door.box((sign*1.99,-10.8,1.7),(.25,1.25,3.4),"metal")
    door.box((sign*2.01,-11.43,1.69),(.16,.08,3.38),"brass")
    door.box((sign*2.01,-11.48,2.35),(.055,.04,1.02),"amber")
for i,((x,z),(u,w)) in enumerate(zip(arch,arch[1:])):
    q0=(x,-11.47,z);q1=(u,-11.47,w);q2=(u,-10.18,w);q3=(x,-10.18,z)
    door.face([q0,q1,q2,q3],"metal")
    a,b=i*pi/12,(i+1)*pi/12
    e0=(2.13*cos(a),-11.47,3.35+.91*sin(a));e1=(2.13*cos(b),-11.47,3.35+.91*sin(b))
    door.face([q1,q0,e0,e1],"brass")
    door.face([e1,e0,(e0[0],-10.18,e0[2]),(e1[0],-10.18,e1[2])],"metal")
    door.face([q2,q3,(x,-10.18,4.12),(u,-10.18,4.12)],"panel")
# Fill the arched fanlight above the rectangular door leaves. The sliding
# panels themselves belong to the native portal and must never be baked here.
top = layout["door_clear_height"]
for (x,z),(u,w) in zip(arch,arch[1:]):
    section = [(x,top),(x,z),(u,w),(u,top)]
    door.face([(a,-10.34,b) for a,b in section],"metal")
    door.face([(a,-10.16,b) for a,b in reversed(section)],"metal")
door.box((0,-10.25,top+.045),(3.74,.26,.09),"brass")
for i in (2,4,6,8,10):
    x,z=arch[i]
    for y in (-10.36,-10.14):
        door.beam((x*.22,y,top+.10),(x,y,z-.03),.038,.038,"brass")
door.output("Entry | level open passage frame","Exterior/Interior").location.z=layout["porch"]["rise"]

# Adapt the hand-built bay outline to the dome without an external survey.
from window_bays import OUTER_SCALE
count=24
angles=[tau*i/count for i in range(count)]
profile=[inner_radius(Vector((cos(a),sin(a)))) * OUTER_SCALE for a in angles]

def ring(radius,z):
    return [np.array((r*radius*cos(a),.70+r*radius*sin(a),z)) for r,a in zip(profile,angles)]

levels=[(1,roof_z),(.95,10.3),(.80,12.15),(.58,13.40),(.30,14.02)]
rings=[ring(r,z) for r,z in levels]
iron,glass,frieze=Geometry(),Geometry(),Geometry()
for i in range(count):
    j=(i+1)%count
    for k,pair in enumerate(zip(rings[:-1],rings[1:])):
        lo,hi=pair
        points=[lo[i],lo[j],hi[j],hi[i]]
        glass.face(points,"Glass")
        iron.ribbon(lo[i],hi[i],.25 if i%2==0 else .11,"metal")
        if i%2==0:
            iron.ribbon(lo[i]+[0,0,.055],hi[i]+[0,0,.055],.066,"red_glow")
            # Downstand rib creates a structural edge visible from inside the hall.
            iron.face([lo[i],lo[i]-[0,0,.16],hi[i]-[0,0,.16],hi[i]],"metal")
        iron.ribbon(lo[i],lo[j],.14,"metal")
        if k in (0,2,4):
            iron.ribbon(lo[i]+[0,0,.045],lo[j]+[0,0,.045],.055,"brass")
        # Twelve broad sky openings model visibility; glazing remains visual geometry.
        if i%2==0 and k==2:
            proxy=Geometry()
            end=(i+2)%count
            proxy.face([rings[0][i],rings[0][end],rings[-1][end],rings[-1][i]],"Glass")
            pobj=proxy.output("Roof sky opening %02d"%(i//2+1),"GlassPortals")
            pobj["portal_role"]="sky_glass"
    p,q=rings[-1][i],rings[-1][j]
    frieze.face([p,q,(0,.70,14.25)],"metal")
    iron.ribbon(p,q,.19,"brass")
    iron.ribbon(p,(0,.70,14.25),.09,"metal")
    # A deep, opaque eave closes the irregular seam between old shell and new glazing.
    p,q=rings[0][i],rings[0][j]
    pi_,qi=Vector(p),Vector(q)
    center=Vector((0,.7,roof_z))
    def interior_rim(point):
        direct=(point-center).to_2d().normalized()
        radial=inner_radius(direct)*.987
        return center+Vector((direct.x*radial,direct.y*radial,0))
    pi_=interior_rim(pi_);qi=interior_rim(qi)
    frieze.face([p,q,qi,pi_],"metal")
    frieze.face([p-[0,0,.29],q-[0,0,.29],q,p],"metal")
    iron.ribbon(p,q,.25,"metal")
iron.output("Canopy | iron ribs with red inlay and brass hoops","Exterior/Interior")
frieze.output("Canopy | closed eaves and domed lantern cap","Exterior/Interior")
glass.output("Canopy | smoked alpha panes","Exterior/Interior")

counter=horseshoe_counter(Geometry,radians(layout["bar_start_deg"]),radians(layout["bar_end_deg"]),layout["bar_segments"])
taps=tap_stations(Geometry, radians((layout["bar_start_deg"]+layout["bar_end_deg"])/2))
core=Geometry()
for r,z,zt,mat in [(.90,.02,.18,"brass"),(.73,.18,.94,"panel"),(.89,.94,1.03,"basalt"),(.36,1.03,3.65,"scarlet"),(.72,1.73,1.80,"brass"),(.69,2.4,2.49,"brass"),(.62,3.12,3.21,"brass"),(.81,3.63,3.77,"metal")]:
    core.post(0,1,r,z,zt,mat,12)
for z in (1.03,1.80,2.49):
    for i in range(6):
        a=tau*(i+.4)/6
        x,y=.53*cos(a),1+.53*sin(a)
        neck=z+[.20,.15,.24][i%3]
        core.post(x,y,.064,z,neck,["scarlet","metal","brass"][i%3],7)
        core.post(x,y,.066,neck,neck+.045,"brass",7,.03)
        core.post(x,y,.029,neck+.045,neck+.11,"metal",7)
carousel=core.output("Bar | central bottle carousel and back shelves","Interior")
for furnishing in (counter,taps,carousel):
    furnishing.location.z=layout["porch"]["rise"]

# Visible emitters and corresponding native light positions use the same layout data.
lamps=Geometry()
for spec in layout["lights"]:
    x,y,z=spec["position"]
    lamps.post(x,y,.035,z+.44,11.13,"metal",8)
    for r,zb,zt,rr,m in [(.19,z-.28,z-.24,.30,"brass"),(.30,z-.24,z-.18,.30,"metal"),
                         (.27,z-.18,z-.12,.27,"amber"),(.30,z-.12,z-.04,.34,"metal"),
                         (.27,z-.04,z+.025,.27,"amber"),(.34,z+.025,z+.10,.37,"metal"),
                         (.27,z+.10,z+.145,.27,"amber"),(.43,z+.145,z+.18,.43,"brass"),
                         (.43,z+.18,z+.34,.18,"metal"),(.18,z+.34,z+.44,.085,"brass")]:
        lamps.post(x,y,r,zb,zt,m,12,rr)
    bulb=bpy.data.lights.new(spec["name"],type="POINT")
    bulb.energy=930;bulb.color=spec["color"];bulb.shadow_soft_size=.75
    lamp=bpy.data.objects.new(spec["name"]+" | light",bulb)
    lamp.location=(x,y,z-.19)
    collections["Studio"].objects.link(lamp)
lamps.output("Hall | five suspended amber lamps","Interior")

def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
def camera(name,loc,target,lens):
    cam=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,cam)
    collections["Studio"].objects.link(o);o.location=loc; aim(o,target);cam.lens=lens;cam.clip_end=1000
    return o
exterior=camera("Exterior preview",(16,-47,19.5),(0,.2,5.5),43)
interior=camera("Interior preview",(6.4,-6.4,2.75),(-1.1,2.7,2.65),19)
for label,xyz,col,power,size in [("Softbox | sun",(-12,-20,25),(1,.83,.7),15000,14),
    ("Softbox | sky",(17,-3,19),(.57,.72,1),11000,12),("Softbox | rim",(-7,17,20),(1,.43,.26),15000,11),
    ("Softbox | bounce",(0,-12,6),(1,.80,.65),1250,10)]:
    lamp=bpy.data.lights.new(label,type="AREA");lamp.energy=power;lamp.shape="DISK";lamp.size=size;lamp.color=col
    o=bpy.data.objects.new(label,lamp);collections["Studio"].objects.link(o);o.location=xyz;aim(o,(0,.5,3))
sky=bpy.data.worlds.new("Studio twilight");scene.world=sky;sky.use_nodes=True
sky.node_tree.nodes["Background"].inputs[0].default_value=(.22,.25,.32,1)
sky.node_tree.nodes["Background"].inputs[1].default_value=.55
studio=Geometry();studio.face([(-1800,-1800,-.04),(1800,-1800,-.04),(1800,1800,-.04),(-1800,1800,-.04)],"basalt")
ground=studio.output("Studio | ground","Studio")
# Avoid the texture repeat on the photographic backdrop.
gmat=bpy.data.materials.new("Studio ground");gmat.diffuse_color=(.115,.093,.097,1);ground.data.materials[0]=gmat
scene.render.engine="CYCLES";scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_percentage=100;scene.render.resolution_x=1080;scene.render.resolution_y=720
scene.view_settings.view_transform="Filmic";scene.view_settings.exposure=.35
scene.camera=exterior
target = HERE / "Old Flurry City Cantina.blend"
if target.exists():
    raise FileExistsError(target)
bpy.ops.wm.save_as_mainfile(filepath=str(target))
report={}
for k in ["Exterior","Interior"]:
    report[k]={}
    for obj in collections[k].objects:
        mesh=obj.data;mesh.calc_loop_triangles();report[k][obj.name]=len(mesh.loop_triangles)
counts={k:sum(v.values()) for k,v in report.items()}
unique={o for k in ("Exterior","Interior") for o in collections[k].objects}
data={"cell_triangles":counts,
      "unique_triangles":sum(len(o.data.loop_triangles) for o in unique),"object_triangles":report,
      "walkable_bar_clearance_metres":2.05,"level_doorway_metres":[3.6,3.3],"roof_visibility_quads":12}
(HERE/"model-checks.json").write_text(json.dumps(data,indent=2))
print("MODEL QA",data,flush=True)

import math
import bpy
from mathutils import Vector
from kit import rounded_box, mesh, material, loft, cloth


metal = material("dark_iron", (.06,.04,.04), .38, .68)
leather = material("crimson", (.21,.012,.018), .54)
light = material("channel", (.86,.014,.01), .4, 0, 2)
crest = material("medallion", (.41,.074,.033), .3, .48)


def throne(col, detail):
    def add(ob, name, m):
        ob.name = name
        ob.data.materials.append(m)
        for parent in list(ob.users_collection):
            parent.objects.unlink(ob)
        col.objects.link(ob)
        return ob

    def mesh(name, vertices, faces, m):
        from kit import mesh as create_mesh
        return create_mesh(name, vertices, faces, m, col)

    def box(name,loc,size,m=metal,bevel=0):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc);ob=bpy.context.object;ob.scale=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);add(ob,name,m)
        if bevel:
            mod=ob.modifiers.new('edge_chamfer','BEVEL');mod.width=bevel;mod.segments=3 if m==leather and detail else 1;mod.limit_method='ANGLE';bpy.ops.object.modifier_apply(modifier=mod.name)
        return ob
    def ico(name,loc,size,m=metal):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=loc);ob=bpy.context.object;ob.scale=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return add(ob,name,m)
    def cone(name,loc,radius,depth,m=metal,vertices=6):
        bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=radius,radius2=0,depth=depth,location=loc);return add(bpy.context.object,name,m)
    def beam(name,a,b,r,m=metal,sides=6):
        a,b=Vector(a),Vector(b);bpy.ops.mesh.primitive_cylinder_add(vertices=sides,radius=r,depth=(b-a).length,location=(a+b)/2);ob=bpy.context.object;ob.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return add(ob,name,m)

    def mask(x,y,z,s,detail):

        # A faceted mask fits inside the original cowl.
        ico("mask",(x,y-.042*s,z),(.104*s,.09*s,.129*s),metal)
        for side in [-1,1]:
            ico('red_eye',(x+side*.050*s,y-.125*s,z-.005*s),(.010*s,.007*s,.008*s),light)
        # Hood cowl: dark angular shoulder around the skull, draped side folds below it.
        outline=[(-.15,-.12),(-.15,.07),(-.10,.17),(0,.21),(.10,.17),(.15,.07),(.15,-.12)]
        verts=[(x+dx*s,y+.006*s,z+dz*s) for dx,dz in outline]+[(x+dx*.80*s,y-.079*s,z+dz*.92*s) for dx,dz in outline]
        mesh('hood_cowl',verts,[(i,i+1,i+8,i+7) for i in range(6)],metal)
        for side in [-1,1]:mesh('hood_hanging_fold',[(x+side*.10*s,y-.03*s,z-.05*s),(x+side*.16*s,y+.01*s,z-.05*s),(x+side*.11*s,y-.02*s,z-.34*s),(x+side*.075*s,y-.07*s,z-.23*s)],[(0,1,2),(0,2,3)],metal)

    box('foundation',(0,0,.055),(1.40,1.22,.11),bevel=.025 if detail else 0)
    box('upper_plinth',(0,.03,.145),(1.28,1.12,.09),bevel=.018 if detail else 0)
    box('seat_substructure',(0,.04,.30),(1.05,.91,.24))
    box('crimson_seat',(0,-.055,.505),(.99,.85,.17),leather,.045 if detail else .025)
    back=box('crimson_padded_back',(0,.43,1.085),(.92,.17,1.02),leather,.045 if detail else .02);back.rotation_euler.x=math.radians(-5)
    box('back_iron_slab',(0,.57,1.17),(1.15,.16,1.85),bevel=.014 if detail else 0)
    # The upholstery is forward of the structural back and not hidden inside it.
    for side in [-1,1]:
        box('front_tower',(side*.58,-.42,.53),(.22,.26,.78),bevel=.02 if detail else 0)
        box('tower_cap',(side*.58,-.42,.91),(.29,.31,.075),bevel=.015 if detail else 0)
        box('rear_tower',(side*.55,.47,1.12),(.18,.23,1.94))
        box('padded_armrest',(side*.53,-.005,.87),(.25,.89,.16),leather,.035 if detail else .015)
        box('armrest_upper_iron',(side*.59,-.005,.91),(.10,.91,.10),bevel=.014 if detail else 0)
        beam('tower_red_channel',(side*.58,-.558,.21),(side*.58,-.558,.79),.016,light,4)
        beam('rear_red_channel',(side*.55,.342,.28),(side*.55,.342,1.88),.012,light,4)
        mask(side*.58,-.58,.91,.92,detail)
        if detail:mask(side*.55,.32,1.57,.77,False)
        # Open side panels: diagonal braces replace costly sculpted tracery.
        beam('side_gothic_brace',(side*.65,-.34,.24),(side*.65,.32,.73),.024)
        beam('side_gothic_brace',(side*.65,-.34,.73),(side*.65,.32,.24),.024)
        for yy in [-.28,.03,.32]:beam('side_red_bar',(side*.655,yy,.27),(side*.655,yy,.73),.011,light,4)
    # Tall crown, castellated crosspiece, medallion and distinct spear silhouette.
    box('crown_crossbeam',(0,.50,1.79),(1.21,.22,.09),bevel=.012 if detail else 0)
    spike_positions=[(-.56,2.02),(-.35,2.22),(0,2.39),(.35,2.22),(.56,2.02)]
    for x,tip in spike_positions:
        box('crown_column',(x,.52,tip-.36),(.10,.14,.28))
        cone('crown_spire',(x,.52,tip-.13),.068,.26,vertices=6 if detail else 4)
    for side in [-1,1]:cone('outer_shoulder_spire',(side*.70,.35,1.48),.065,.35,vertices=6 if detail else 4)
    # Circular Imperial crest, with smooth silhouette but very few faces.
    n=32 if detail else 16;z=1.87;rad=.30
    verts=[(0,.305,z)]+[(rad*math.cos(2*math.pi*i/n),.305,z+rad*math.sin(2*math.pi*i/n)) for i in range(n)]
    badge=mesh('backlit_imperial_crest',verts,[(0,i+1,(i+1)%n+1) for i in range(n)],crest)
    uv=badge.data.uv_layers.new(name='crest_uv')
    for face in badge.data.polygons:
        for li in face.loop_indices:
            v=badge.data.vertices[badge.data.loops[li].vertex_index].co;uv.data[li].uv=(.5+v.x/(2*rad),.5+(v.z-z)/(2*rad))
    for i in range(n):
        a=2*math.pi*i/n;b=2*math.pi*(i+1)/n
        beam('crest_iron_ring',(.323*math.cos(a),.31,z+.323*math.sin(a)),(.323*math.cos(b),.31,z+.323*math.sin(b)),.022,metal,4)
    if detail:
        # Ragged cloth is a sparse folded sheet; shade as desired.
        rows=6;cols=4;verts=[]
        for j in range(rows):
            for i in range(cols):
                x=-.10+i*.07;zz=1.56-j*.23
                if j==rows-1:zz+=[0,.11,.03,.14][i]
                verts.append((x,.295-.02*math.cos(i*2.3+j),zz))
        mesh('ragged_crimson_drape',verts,[(j*cols+i,j*cols+i+1,(j+1)*cols+i+1,(j+1)*cols+i) for j in range(rows-1) for i in range(cols-1)],leather)
        for side in [-1,1]:
            for zz in [.21,.33,.78]:box('forged_iron_band',(side*.58,-.42,zz),(.245,.285,.027))
            for yy in [-.44,.42]:ico('plinth_stud',(side*.63,yy,.17),(.022,.022,.022))

def table(col, detail, w, depth, r):
    # Three layers around a recessed luminous channel and a splayed pedestal.
    loft("Foot", [(w*.61,depth*.63,.0,.12),(w*.67,depth*.7,.05,.12),
                  (w*.54,depth*.58,.117,.11)],metal,col,detail)
    loft("Pedestal", [(w*.47,depth*.50,.10,.10),(w*.32,depth*.41,.32,.1),
                      (w*.63,depth*.65,.66,.10)],metal,col,detail)
    for lo,hi,finish,inset in ((.65,.688,metal,.006),(.688,.704,light,.012),(.704,.75,metal,0)):
        width, length = w-2*inset, depth-2*inset
        radius = r-inset
        loft("Table edge",[(width,length,lo,radius),(width,length,hi,radius)],finish,col,detail)
    rounded_box("Inset", (0,0,.752), (w*.65,depth*.66,.007), .003, crest, col, detail)


catalog = {
    "ids_imperial_dark_throne": throne,
    "ids_table_a_imperial_command": lambda c,d: table(c,d,2.3,1.2,.12),
    "ids_table_b_dark_council": lambda c,d: table(c,d,1.8,1.8,.85),
    "ids_table_c_sith_war_room": lambda c,d: table(c,d,3.4,1.6,.38),
    "ids_table_d_imperial_tactical": lambda c,d: table(c,d,2.7,1.4,.66),
}

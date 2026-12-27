"""Blender primitives and default material palette. All design units are metres."""
import math

import bpy

scene = bpy.context.scene

def material(key,color,rough,metal=0,emission=0):
    m=bpy.data.materials.new('furniture/'+key)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Roughness'].default_value=rough
    shader.inputs['Metallic'].default_value=metal

    if emission:
        (shader.inputs.get('Emission Color') or shader.inputs['Emission']).default_value=(*color,1)
        shader.inputs['Emission Strength'].default_value=emission
    return m

cloth=material('charcoal',(.055,.045,.038),.83)
seam=material('seam',(.09,.076,.066),.82)
bronze=material('bronze',(.28,.15,.062),.32,.65)
light=material('amber',(.85,.27,.025),.42,0,1.6)
stone=material('stone',(.075,.057,.051),.35)
rug=material('rug',(.15,.119,.095),.91)
screen=material('screen',(.009,.067,.061),.49,0,.35)
case=material('case',(.042,.035,.030),.49,.46)

def group(name):
    col=bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col

def mesh(name,vertices,faces,mat,col):
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.update()
    obj=bpy.data.objects.new(name,data)
    col.objects.link(obj)
    data.materials.append(mat)
    return obj

def rounded_box(name,pos,size,radius,mat,col,detail,tilt=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
    ob=bpy.context.object
    ob.name=name
    for owner in list(ob.users_collection):
        owner.objects.unlink(ob)
    col.objects.link(ob)
    ob.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(mat)
    bevel=ob.modifiers.new('Rounded profile','BEVEL')
    bevel.width=radius
    bevel.segments=2 if detail else 1
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    ob.rotation_euler.x=tilt
    return ob

def ring(w,d,z,r,steps):
    pts=[]
    for cx,cy,start in ((w/2-r,d/2-r,0),(-w/2+r,d/2-r,90),(-w/2+r,-d/2+r,180),(w/2-r,-d/2+r,270)):
        for j in range(steps+1):
            a=math.radians(start+90*j/steps)
            pts.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
    return pts

def loft(name,sections,mat,col,detail):
    rings=[ring(*s,4 if detail else 1) for s in sections]
    n=len(rings[0])
    faces=[tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]
    for i in range(len(rings)-1):
        faces.extend((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for j in range(n))
    return mesh(name,[p for r in rings for p in r],faces,mat,col)

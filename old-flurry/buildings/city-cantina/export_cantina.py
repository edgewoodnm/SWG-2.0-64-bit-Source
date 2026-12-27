"""Export the optimized Blender cells into native meshes, LODs, floors and a portal building."""
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import intersect_ray_tri


HERE = Path(__file__).resolve().parent
OUT = HERE / "client"
sys.path.insert(0, str(HERE))
from io_scene_swg import export_msh, extents, swg_types
from cantina_cells import create_cells, hall_outline, DOOR_Y, HALF_DOOR, LAYOUT, PFX, RISE
from qa.curtain_mesh import check_curtain_mesh


# Triangle budgets are per authored part at the four visibility distances.
# The doorway, wall boundaries and tile floor retain their silhouettes on every tier.
BUDGETS = {
    "Facade | iron buttresses": (3500,1300,600,250),
    "Windows | beveled": (4800,2200,1000,0),
    "Meshy | original entrance": (2000,145,80,0),
    "Meshy | UV-baked": (3000,660,330,160),
    "Entry | level": (200,200,200,0),
    "Canopy | iron": (1200,410,145,0),
    "Canopy | closed": (120,100,64,32),
    "Canopy | smoked": (240,144,90,58),
    "Hall | dado": (780,300,90,0),
    "Bar | independent": (910,410,175,90),
    "Bar | central": (1250,500,160,60),
    "Bar | tap stations": (800,260,70,0),
    "Hall | rear standard": (260,160,60,0),
    "Hall | five": (540,180,75,0)
}


def export_copy(source, tier, cell):
    cap=next((limits[tier] for stem,limits in BUDGETS.items() if source.name.startswith(stem)),None)
    if cap==0:
        return None
    deps=bpy.context.evaluated_depsgraph_get()
    authored=source.get(f"curtain_lod_{tier}")
    mesh=(bpy.data.meshes[authored].copy() if authored else
          bpy.data.meshes.new_from_object(source.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps))
    obj=bpy.data.objects.new(source.name+"_export",mesh)
    bpy.context.scene.collection.objects.link(obj)
    geo=obj.data
    geo.transform(source.matrix_world)
    if source.matrix_world.determinant()<0:
        geo.flip_normals()
    # Single-sided coverings need to face the observer in each visibility cell.
    # Keep the upright beams' closed sections and the vertical rib webs intact.
    if source.name.startswith(("Canopy |", "Hall | dado", "Hall | Old Flurry")):
        for face in geo.polygons:
            z=face.normal.z
            if source.name.startswith("Canopy |"):
                if abs(z)>.001 and ((z>0) != (cell=="exterior")):
                    face.flip()
                elif abs(z)<=.001 and cell=="interior" and source.name.startswith("Canopy | closed"):
                    face.flip()
            else:
                heights=[geo.vertices[k].co.z for k in face.vertices]
                solid=source.name.startswith("Hall | dado") and max(heights)-min(heights)>.3
                decorated=(source.name.startswith("Hall | Old Flurry") and
                           geo.materials[face.material_index]["swg_shader"].endswith(("_atlas.sht","_facade.sht")))
                if (decorated or (source.name.startswith("Hall | dado") and not solid)) and abs(z)<.001:
                    inward=Vector((-face.center.x,.7-face.center.y,0))
                    if face.normal.dot(inward)<0:
                        face.flip()
    geo.calc_loop_triangles()
    triangles=len(geo.loop_triangles)
    if cap and triangles>cap:
        if tier and source.name.startswith("Meshy |"):
            # UV seams stay on loops. Weld remesher island borders before reducing the silhouette.
            weld=bmesh.new()
            weld.from_mesh(geo)
            bmesh.ops.remove_doubles(weld,verts=list(weld.verts),dist=(.01,.04,.09)[tier-1])
            weld.to_mesh(geo)
            weld.free()
        mod=obj.modifiers.new("Distance reduction","DECIMATE")
        mod.ratio=cap/triangles
        mod.use_collapse_triangulate=True
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    # Native SPSs require a valid UV stream, including simple solid-colour fittings.
    geo=obj.data
    uv=geo.uv_layers.active or geo.uv_layers.new()
    for other in list(geo.uv_layers):
        if other!=uv:
            geo.uv_layers.remove(other)
    uv.name="UVMap"
    editable=bmesh.new()
    editable.from_mesh(geo)
    bmesh.ops.triangulate(editable,faces=list(editable.faces))
    bad=[f for f in editable.faces if f.calc_area()<1e-9]
    bmesh.ops.delete(editable,geom=bad,context="FACES")
    editable.to_mesh(geo)
    editable.free()
    geo.update()
    return obj


def combine(collection,tier,cell):
    objects=[obj for x in collection.all_objects if x.type=="MESH" if (obj:=export_copy(x,tier,cell))]
    assert objects,collection.name
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.object.join()
    return bpy.context.object


def verify_entry(obj):
    # Shoot through the actual visual shell at knee, head and overhead heights.
    for x in (-1.25,0,1.25):
        for z in (.5,1.8,2.65):
            hit,position,*_=obj.ray_cast(Vector((x,DOOR_Y-2.7,z+RISE)),Vector((0,1,0)),distance=4.7)
            if hit:
                raise ValueError(f"Entry blocked by {obj.name} at {tuple(position)}")


def verify_tile_deck(native):
    outline=hall_outline()
    center=tuple(LAYOUT["bar_center_xy"])
    # Cover every wall-to-center triangle exactly once at every distance.
    expected={frozenset((a,b,center)) for a,b in zip(outline,outline[1:]+outline[:1])}
    triangles=[]
    for sps in native.spss:
        if not sps.shader.endswith("_floor.sht"):
            continue
        for tri in sps.tris:
            vertices=[sps.verts[k] for k in (tri.p1,tri.p2,tri.p3)]
            assert all(abs(v.pos[1]-RISE)<1e-5 and v.normal[1]>.999 for v in vertices), "Tile height or normal differs"
            triangles.append(frozenset((-round(v.pos[0],4),round(v.pos[2],4)) for v in vertices))
    assert len(triangles)==len(expected) and set(triangles)==expected, "Incomplete or overlapping tile deck"
    return len(triangles)


def glass_outlines():
    panes=next(x for x in bpy.data.collections["Exterior"].all_objects if x.name.startswith("Canopy | smoked"))
    verts=[panes.matrix_world@v.co for v in panes.data.vertices]
    ring=[]
    for height in (min(v.z for v in verts),max(v.z for v in verts)):
        points=[v for v in verts if abs(v.z-height)<.001]
        ring.append(sorted(points,key=lambda v: math.atan2(v.y-.70,v.x)%math.tau))
    lower,upper=ring
    assert len(lower)==len(upper)>=8 and bpy.data.collections["GlassPortals"].objects
    polygons=[]
    for i in range(len(lower)):
        j=(i+1)%len(lower)
        quad=[lower[i],lower[j],upper[j],upper[i]]
        normal=(quad[1]-quad[0]).cross(quad[2]-quad[0]).normalized()
        assert abs(normal.dot(quad[3]-quad[0])) < .002,"Roof aperture must be planar"
        if normal.z<0: quad.reverse()
        polygons.append(quad)
    # The conservative wedge subdivisions sit just below the curved pane surfaces.
    # Test each pane's line of sight in the actual model, including eave and cap bands.
    eye=Vector((0,.70,1.65))
    for face in panes.data.polygons:
        center=sum((verts[i] for i in face.vertices),Vector())/len(face.vertices)
        direction=(center-eye).normalized()
        hits=[pt for a,b,c,d in polygons for t in ((a,b,c),(a,c,d))
              if (pt:=intersect_ray_tri(*t,direction,eye,True)) is not None]
        assert hits and min((p-eye).length for p in hits) <= (center-eye).length+.005, "Missing sky aperture"
    return polygons,len(panes.data.polygons)


def wall_apertures():
    apertures, probes = [], []
    for proxy in sorted(bpy.data.collections["GlassPortals"].objects,key=lambda o:o.name):
        if proxy.get("portal_role") != "wall_glass":
            continue
        face, = proxy.data.polygons
        points=[proxy.matrix_world@proxy.data.vertices[k].co for k in face.vertices]
        normal=Vector(proxy["outward"]).normalized()
        assert face.normal.dot(normal)>.999 and all(abs((p-points[0]).dot(normal))<.001 for p in points)
        apertures.append(points)
        probes.append((proxy.name,Vector(proxy["visibility_sample"]),normal))
    assert len(apertures)==36, "Two glazed levels on each of eighteen bays"
    return apertures, probes


def verify_wall_sightlines(mesh, probes, inside):
    # At every LOD a ray crossing each physical opening must see its glass and
    # must leave the shell without meeting an opaque wall or a pasted picture.
    for name,point,outward in probes:
        direction=outward if inside else -outward
        origin=point-direction*.75
        end=point+direction*.75
        seen=False
        for _ in range(12):
            reach=(end-origin).dot(direction)
            if reach<=0:
                break
            hit,pos,_,index=mesh.ray_cast(origin,direction,distance=reach)
            if not hit:
                break
            material=mesh.data.materials[mesh.data.polygons[index].material_index]
            assert material["swg_shader"]=="shader/ply_window_house_window_aa7.sht", (name,mesh.name,material.name)
            seen=True
            origin=pos+direction*.003
        assert seen, (name,mesh.name,"missing clear glazing")


def verify_exterior_pennants(mesh):
    front=next(obj for obj in bpy.data.collections["Exterior"].objects if obj.name.startswith("Facade | cantina marquee"))
    count=0
    for face in front.data.polygons:
        if not front.data.materials[face.material_index]["swg_shader"].endswith("_pennant.sht"):
            continue
        p=[front.matrix_world@front.data.vertices[k].co for k in face.vertices]
        lower_left,lower_right,upper_left=p[0],p[2],p[-1]
        # Sample the badge and both outside edges from in front of the building.
        # A pier crossing a flag or a hidden side of the print fails this check.
        for u in (.06,.23,.41,.53,.72,.90,.97):
            for v in (.19,.40,.66,.92):
                target=lower_left+(lower_right-lower_left)*u+(upper_left-lower_left)*v
                hit,pos,_,index=mesh.ray_cast(target+face.normal*1.2,-face.normal,distance=1.24)
                assert hit and (pos-target).length<.004, ("Occluded facade pennant",u,v)
                mat=mesh.data.materials[mesh.data.polygons[index].material_index]
                assert mat["swg_shader"].endswith("_pennant.sht"),mat.name
                count+=1
    assert count==56, "Two full front standards required"
    return count


def build():
    blend=HERE/"art/Old Flurry City Cantina.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    collections=[bpy.data.collections[k] for k in ("Exterior","Interior")]
    shader_refs = set()
    for col in collections:
        for obj in col.all_objects:
            if obj.type!="MESH":
                continue
            assert obj.material_slots, obj.name
            for s in obj.material_slots:
                mat=s.material
                ref=mat["swg_shader"]
                assert ref.startswith("shader/") and ref.endswith(".sht"),ref
                shader_refs.add(ref)
                mat.name=ref[len("shader/"):-len(".sht")]
                assert mat.name == ref[7:-4], "Duplicate material for "+ref
    portals,panes=glass_outlines()
    windows,probes=wall_apertures()
    solids,report=create_cells(OUT,portals+windows)
    report["roof_panes_with_tested_sightline"]=panes
    report["wall_windows_with_glass_portals"]=len(windows)
    report["wall_window_visual_sightline_tests"]=len(probes)*2*4
    report["lods"]={}
    for label,collection,collision in zip(("exterior","interior"),collections,solids):
        lodpath="appearance/lod/"+PFX+"_"+label+".lod"
        lod=swg_types.LodFile(str(OUT/lodpath))
        lod.collision=collision
        counts=[]
        for i,(near,far) in enumerate([(0,36),(36,80),(80,155),(155,10000)]):
            obj=combine(collection,i,label)
            verify_entry(obj)
            verify_wall_sightlines(obj,probes,label=="interior")
            if label=="exterior":
                report["exterior_pennant_sightline_tests"]=report.get("exterior_pennant_sightline_tests",0)+verify_exterior_pennants(obj)
            ref=f"mesh/{PFX}_{label}_l{i}.msh"
            path=OUT/"appearance"/ref
            path.parent.mkdir(parents=True,exist_ok=True)
            for mat in obj.data.materials:
                assert mat and mat.get("swg_shader"), obj.name
            if i==0:
                lod.extents=export_msh.get_extents(obj)
            assert "FINISHED" in export_msh.export_one(str(path),str(OUT),obj,True)
            native=swg_types.SWGMesh(str(path),str(OUT))
            assert native.load() is not False
            if label=="interior":
                report.setdefault("native_floor_triangles_per_lod",[]).append(verify_tile_deck(native))
                count=check_curtain_mesh(native,windows)
                report["native_curtain_facing_tests"]=report.get("native_curtain_facing_tests",0)+count
            num=0
            for sps in native.spss:
                assert sps.shader in shader_refs and len(sps.verts)<65536
                for tri in sps.tris:
                    ids=(tri.p1,tri.p2,tri.p3)
                    if len(set(ids))!=3 or min(ids)<0 or max(ids)>=len(sps.verts):
                        raise ValueError("Invalid triangle in "+ref)
                    a,b,c=(Vector(sps.verts[k].pos) for k in ids)
                    if (b-a).cross(c-a).length<1e-9 or not all(math.isfinite(v) for p in (a,b,c) for v in p):
                        raise ValueError("Degenerate or nonfinite exported triangle in "+ref)
                num+=len(sps.tris)
            lod.lods[i]=[near,far,ref]
            counts.append(num)
            meshdata=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            if meshdata.users==0:
                bpy.data.meshes.remove(meshdata)
        assert all(a>b for a,b in zip(counts,counts[1:])),counts
        report["lods"][label]=counts
        (OUT/lodpath).parent.mkdir(parents=True,exist_ok=True)
        lod.write(str(OUT/lodpath))
        check=swg_types.LodFile(str(OUT/lodpath))
        assert check.load(str(OUT/lodpath)) and check.lods==lod.lods and check.collision
    apt=OUT/f"appearance/{PFX}_exterior.apt"
    swg_types.AptFile(str(apt),f"appearance/lod/{PFX}_exterior.lod").write()
    report["shaders"]=sorted(shader_refs)
    report["entry_ray_checks"]=2*4*9
    report["main_entrance"]=f"appearance/{PFX}.pob"
    report["source_blend_sha256"]=sha256(blend.read_bytes()).hexdigest()
    report["layout_sha256"]=sha256((HERE/"art/layout.json").read_bytes()).hexdigest()
    report["lod_transition_metres"]=[0,36,80,155]
    (HERE/"client-validation.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2), flush=True)


if __name__ == "__main__":
    build()

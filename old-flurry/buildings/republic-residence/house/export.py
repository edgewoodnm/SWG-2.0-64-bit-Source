"""Blender 3.6 headless exporter. Read the four fitted GLBs directly as metric data."""
from collections import defaultdict
from pathlib import Path
import json
import os
import struct
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
CLIENT = HERE/'client'
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(Path(os.environ['APPDATA'])/'Blender Foundation/Blender/3.6/scripts/addons')]
from io_scene_swg import swg_types as swg, extents, vertex_buffer_format as vf
import cells as c

CAPS = (20000,10000,5000,2000)
GLASS = 'shader/ply_window_house_window_aa7.sht'
MIRROR = [1,1,-1,1,1,-1,1,1]
RANGES = ((0,36),(36,80),(80,155),(155,10000))


def parts(source):
    buf=source.read_bytes()
    size=struct.unpack_from('<I',buf,12)[0]
    doc=json.loads(buf[20:20+size])
    def read(index):
        a=doc['accessors'][index]
        v=doc['bufferViews'][a['bufferView']]
        assert not v.get('byteStride')
        offset=28+size+v.get('byteOffset',0)+a.get('byteOffset',0)
        width={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
        return np.frombuffer(buf,dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],
                             count=a['count']*width,offset=offset).reshape(-1,width)
    count=0
    for node in doc['nodes']:
        name=node['name']
        if 'mesh' not in node:
            assert set(node)=={'name','children'}
            continue
        assert not set(node).intersection(('scale','rotation','matrix'))
        if name in ('21_Door_W','21_Door_E','25_House_terminal'):
            # Authored previews give way to the operating door and the actual fixture.
            continue
        assert 'translation' not in node
        for p in doc['meshes'][node['mesh']]['primitives']:
            v=np.hstack([read(p['attributes'][key]) for key in ('POSITION','NORMAL','TEXCOORD_0')])
            idx=read(p['indices']).reshape(-1,3)[:,::-1]
            count+=len(idx)
            yield name,p['material'],(v[idx]*MIRROR).round(6)
    assert 1000<count<=doc['extras']['triangleTotal']


def cut(poly, axis, distance, direction):
    # Clip only where a room boundary actually crosses a source triangle.
    # Interpolate UVs and normals on both sides of each seam.
    signed=(poly[:,axis]-distance)*direction
    if min(signed)>=-1.e-6:
        return poly
    if max(signed)<=1.e-6:
        return None
    result=[]
    for j,x in enumerate(signed):
        prev=signed[j-1]
        if prev*x < -1.e-12:
            result.append(poly[j-1]+(poly[j]-poly[j-1])*(prev/(prev-x)))
        if x >= -1.e-6:
            result.append(poly[j])
    return np.asarray(result) if len(result)>2 else None


def route(tri):
    x=tri[:,0]
    if x.min()>=-8 and x.max()<=8:
        yield 1,tri
        return
    center=cut(tri,0,-8,1)
    if center is not None:
        center=cut(center,0,8,-1)
        if center is not None:
            yield 1,center
    for s,r in ((-1,2),(1,4)):
        if np.max(s*x)<=8:
            continue
        strip=cut(tri,0,8*s,s)
        for sign,room in ((1,r),(-1,r+1)):
            wing=cut(strip,2,0.,sign)
            if wing is not None:
                yield room,wing


def face(pts,uv):
    p=np.array(pts,dtype=float)
    n=np.cross(p[1]-p[0],p[2]-p[0])
    return np.column_stack([p,np.tile(n/np.linalg.norm(n),(len(p),1)),np.tile(uv,(len(p),1))])


def foundation(uv):
    # Continue the level plinth and apron as retaining walls when soil slopes away.
    # Keep the level-model silhouette at grade and the opening to the approach clear.
    def skirt(ring,top):
        for a,b in zip(ring,ring[1:]+ring[:1]):
            x,z=a; X,Z=b
            yield face([(x,top,z),(X,top,Z),(X,c.BASEMENT,Z),(x,c.BASEMENT,z)],uv)
    yield from skirt([(-12.6,-6),(12.6,-6),(14,-4.6),(14,4.6),(12.6,6),
                      (-12.6,6),(-14,4.6),(-14,-4.6)],0.)
    yield from skirt([(-6,-12),(6,-12),(7,-11),(7,-6),(-7,-6),(-7,-11)],-.12)
    for s in [-1,1]:
        a=s*2.40
        points=[(a,0.,-12),(a,c.LOW,c.TOE),(a,c.BASEMENT,c.TOE),(a,c.BASEMENT,-12)]
        yield face(points[::-1] if s>0 else points,uv)
    yield face([(-2.4,c.LOW,c.TOE),(-2.4,0.,-12),(2.4,0.,-12),(2.4,c.LOW,c.TOE)],uv)
    yield face([(-2.4,c.LOW,c.TOE),(2.4,c.LOW,c.TOE),(2.4,c.BASEMENT,c.TOE),(-2.4,c.BASEMENT,c.TOE)],uv)


def lift_window_trim(tag, mat, faces):
    """Clear the interior wall by 25 mm, including the ends of the reveals."""
    wall = {'31_Front_trim': (2, -5.6), '31_Rear_trim': (2, 5.6),
            '31_West_trim': (0, -13.6), '31_East_trim': (0, 13.6)}.get(tag)
    if wall is None or mat != 0:
        return
    axis, plane = wall
    coord = faces[:, :, axis]
    # The bevel backing 1 mm deeper is distinct. Move matching corners
    # together before assigning triangles to the exterior and room cells.
    coord[np.isclose(coord, plane, atol=1e-6, rtol=0)] = plane - np.copysign(0.025, plane)


def collect(source,lod):
    groups=[defaultdict(list) for _ in c.ROOMS]
    def add(room,mat,poly):
        if poly is None:
            return
        for k in range(1,len(poly)-1):
            groups[room][mat].append(poly[[0,k,k+1]])
    def interior(mat,poly):
        if poly is not None:
            for room,chunk in route(poly):
                add(room,mat,chunk)
    for tag,mat,faces in parts(source):
        lift_window_trim(tag, mat, faces)
        if tag=='01_Plinth':
            for poly in foundation(faces[0,0,6:]):
                add(0,0,poly)
        if tag=='43_Roof_ribbons' and lod==3:
            # At >155 m fold the fine seam and side bevels into the two main faces.
            faces=faces[np.ptp(faces[:,:,0],axis=1)>.37]
            q=faces[:,:,0]
            delta=abs(q)-4.05
            outer=abs(delta)>.2
            q[:]=np.sign(q)*(4.05+np.where(outer,np.sign(delta)*.464,0.))
            faces[:,:,1][outer]-=.082
        if tag=='22_Door_pockets':
            # The native Naboo leaf is 0.30 m deep and travels 1.70 m.
            # Move buried faces only, leaving 15+ mm clearance on each side.
            p=faces[:,:,2]
            p[(p< -5.92)&(p> -5.99)]=-5.987
            p[np.isclose(p,-5.715)]=-5.653
            u=faces[:,:,0]
            u[np.isclose(abs(u),3.055)]*=3.92/3.055
        if tag.startswith(('40_','41_','42_','43_','36_','37_','34_','33_','03_','04_','20_Recessed')):
            groups[0][mat].extend(faces)
            continue
        if tag=='44_Salon_oculus':
            groups[1][mat].extend(faces)
            continue
        for tri in faces:
            x,y,z=tri[:,:3].mean(0)
            nx,ny,nz=tri[:,3:6].mean(0)
            if tag=='01_Plinth':
                if ny>.99 and y>.51:
                    interior(mat,cut(tri,2,c.SILL,1))
                    add(0,mat,cut(tri,2,c.SILL,-1))
                elif abs(ny)<.95:
                    add(0,mat,tri)
            elif tag.startswith(('02_','10_','11_','12_','45_')):
                # Remove top faces hidden by ceiling and coplanar floor undersides.
                if tag.startswith('10_') and (y>4.319 or y<.521):
                    continue
                interior(mat,tri)
            elif tag.startswith('32_'):
                # Each pane has its own inward and outward winding. The material
                # comes from the same transparent shader as the warehouse.
                if nx*x+nz*z<0:
                    tri=tri[::-1].copy()
                    tri[:,3:6]*=-1
                add(0,mat,tri)
                back=tri[::-1].copy()
                back[:,3:6]*=-1
                interior(mat,back)
            elif tag.startswith(('20_Front','22_','30_','31_','35_')):
                if tag.startswith('30_') and (y>4.319 or y<.521):
                    continue
                # Keep the exposed returns on the same side of the glazing as
                # their viewer, and send all inner wall surfaces to the room.
                if tag=='35_Corners':
                    inside=abs(x)+abs(z)<18.2
                elif tag.startswith(('20_','22_')) or 'Front' in tag or 'Rear' in tag:
                    inside=abs(z)<5.82
                else:
                    inside=abs(x)<13.82
                if inside:
                    interior(mat,tri)
                else:
                    add(0,mat,tri)
            else:
                raise AssertionError(tag)
    return groups


def mesh(idx,lod,group):
    rel=f'mesh/{c.STEMS[idx]}_l{lod}.msh'
    path=CLIENT/'appearance'/rel
    path.parent.mkdir(exist_ok=True,parents=True)
    target=swg.SWGMesh(str(path),str(CLIENT))
    vf0=vf.setNormal(vf.setPosition(0,True),True)
    flags=vf.setTextureCoordinateSetDimension(vf.setNumberOfTextureCoordinateSets(vf0,1),0,2)
    shaders=[f'shader/{c.BASE}_surface_l{lod}.sht',GLASS,f'shader/{c.BASE}_light_l{lod}.sht']
    for mat,items in sorted(group.items()):
        arr=np.asarray(items).round(6)
        area=np.linalg.norm(np.cross(arr[:,1,:3]-arr[:,0,:3],arr[:,2,:3]-arr[:,0,:3]),axis=1)
        arr=arr[area>1.e-8]
        points=arr.reshape(-1,8)
        points[:,3:6]/=np.linalg.norm(points[:,3:6],axis=1)[:,None]
        assert np.isfinite(points).all()
        vertices,lookup=np.unique(points.round(6),axis=0,return_inverse=True)
        assert 0<len(vertices)<65536
        part=swg.SPS(len(target.spss),shaders[mat],flags,[],[])
        for point in vertices.tolist():
            v=swg.SWGVertex()
            v.pos=Vector(point[:3]); v.normal=Vector(point[3:6]); v.texs=[point[6:]]
            part.verts.append(v)
        for ids in lookup.reshape(-1,3).tolist():
            assert len(set(ids))==3
            part.tris.append(swg.Triangle(*ids))
        target.spss.append(part)
    points=np.asarray([tuple(v.pos) for s in target.spss for v in s.verts])
    lo,hi=points.min(0),points.max(0)
    target.extents=extents.BoxExtents(lo.tolist(),hi.tolist())
    target.write(str(path))
    obj=swg.SWGMesh(str(path),str(CLIENT))
    assert obj.load() is not False and len(obj.spss)==len(target.spss)
    verts,polys,materials=[],[],[]
    for a,b in zip(target.spss,obj.spss):
        assert a.shader==b.shader and len(a.tris)==len(b.tris) and len(a.verts)==len(b.verts)
        off=len(verts)
        for v,w in zip(a.verts,b.verts):
            assert (v.pos-Vector(w.pos)).length<1.e-4 and abs(Vector(w.normal).length-1)<.001
            verts.append(w.pos)
        for t in b.tris:
            ids=(t.p1,t.p2,t.p3)
            assert min(ids)>=0 and max(ids)<len(b.verts)
            polys.append(tuple(i+off for i in ids))
            materials.append(b.shader)
    return rel,lo,hi,len(polys),BVHTree.FromPolygons(verts,polys,all_triangles=True),materials


def main():
    source=Path(sys.argv[sys.argv.index('--')+1])
    pob,check=c.build(CLIENT)
    built=[]
    for lod in range(4):
        groups=collect(source/f'Republic-Residence-LOD{lod}.glb',lod)
        built.append([mesh(i,lod,g) for i,g in enumerate(groups)])
    counts=[[m[3] for m in level] for level in built]
    totals=list(map(sum,counts))
    print('Native triangle counts',counts,'totals',totals)
    for i,room in enumerate(pob.cells):
        path=CLIENT/room.appearance_file
        path.parent.mkdir(exist_ok=True,parents=True)
        obj=swg.LodFile(str(path))
        obj.collision=room.collision
        lo=np.min([level[i][1] for level in built],axis=0)
        hi=np.max([level[i][2] for level in built],axis=0)
        obj.extents=extents.BoxExtents(lo.tolist(),hi.tolist())
        for k,(near,far) in enumerate(RANGES):
            obj.lods[k]=[near,far,built[k][i][0]]
        obj.write(str(path))
        read=swg.LodFile(str(path))
        assert read.load(str(path)) and read.lods==obj.lods and read.collision
    apt=CLIENT/f'appearance/{c.STEMS[0]}.apt'
    swg.AptFile(str(apt),pob.cells[0].appearance_file).write()
    assert all(n<=cap for n,cap in zip(totals,CAPS))
    from verify import test
    report=test(CLIENT,check,built,GLASS)
    report.update(triangles=counts,totals=totals,caps=CAPS,crc=check.crc)
    (HERE/'integrity.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS',report)


if __name__=='__main__':
    main()

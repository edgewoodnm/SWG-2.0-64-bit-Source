"""Read the returned metric GLB as data. Export .msh, .apt, LOD chains and optional native cells in Blender 3.6."""
import bpy
from pathlib import Path
from hashlib import sha256
import sys,os,struct,json,math
from collections import defaultdict
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parent
REPORT = ROOT / "build"
OUT = REPORT / "native"
REPORT.mkdir(exist_ok=False)
sys.path.insert(0, str(ROOT))
from io_scene_swg import swg_types as swg, extents, vertex_buffer_format as vf
from mathutils.bvhtree import BVHTree
import warehouse_approach as apron
PRE='of_warehouse'
RAW=(ROOT/'source/OF-WH-Fitted-Assembly.glb').read_bytes()
assert sha256(RAW).hexdigest()=='fbc5bc6dbf75f6f2aa869038c618bfe1b51ad8d85b4f3688de89fb2220e3e06d'
n=struct.unpack_from('<I',RAW,12)[0]
g=json.loads(RAW[20:20+n])
def read(idx):
    a=g['accessors'][idx]
    b=g['bufferViews'][a['bufferView']]
    offset=28+n+b.get('byteOffset',0)+a.get('byteOffset',0)
    return np.frombuffer(RAW,dtype={5125:'<u4',5123:'<u2',5126:'<f4'}[a['componentType']],count=a['count']*{'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']],offset=offset).reshape(a['count'],-1)
def solid_groups(pos):
    # Fitted model packs contiguous independent solids. Only remove whole trim pieces.
    unmatched=set();start=0
    for i,t in enumerate(pos):
        a,b,c=map(tuple,t)
        for k in [(a,b),(b,c),(c,a)]:
            rev=k[::-1]
            if rev in unmatched: unmatched.remove(rev)
            else: unmatched.add(k)
        if not unmatched:
            yield slice(start,i+1)
            start=i+1
    assert start==len(pos),(start,len(pos))
shaders={'alloy':'shader/of_warehouse_alloy.sht','plaque':'shader/of_warehouse_plaque.sht','amber':'shader/of_warehouse_amber.sht','glass':'shader/ply_window_house_window_aa7.sht'}
geo=defaultdict(list)
def add(cells,mat,p,uv,tier=3,tag=''):
    p=np.array(p,dtype=float);uv=np.array(uv,dtype=float)
    assert p.shape[1:]==(3,3) and uv.shape==(len(p),3,2)
    for key in cells:geo[key].append((tier,mat,p,uv,tag))
def box(cells,lo,hi,slot,tier=3,name='extra'):
    # Native coordinates X,H,D. Match the original atlas cell and five pixel inset.
    x,y,z=np.array(lo);X,Y,Z=np.array(hi)
    corners=np.array([(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)])
    indices=[(0,3,2,1),(4,5,6,7),(4,7,3,0),(1,2,6,5),(3,7,6,2),(4,0,1,5)]
    for ids in indices:
        f=corners[list(ids)]
        ix=[[0,1,2],[2,3,0]]
        tex=(np.array([slot%3,slot//3])*680+5+np.array([[0,1],[0,0],[1,0],[1,1]])*670)/2048
        add(cells,'alloy',f[ix],tex[ix],tier,name)
def collect():
    assert not any(set(z)&{'translation','matrix','rotation','scale'} for z in g['nodes'])
    total=0
    for node in g['nodes']:
        if 'mesh' not in node:continue
        key=node['name']
        prim,=g['meshes'][node['mesh']]['primitives']
        ids=read(prim['indices']).ravel().reshape(-1,3)[:,::-1]
        total+=len(ids)
        if 'Proxy' in key or key.startswith('Freight_Right'): continue
        attrs=prim['attributes']
        pos=read(attrs['POSITION'])[ids]*[1,1,-1]
        uv=read(attrs['TEXCOORD_0'])[ids]
        material=g['materials'][prim['material']]['name']
        mat={'Glass':'glass','Skylight':'amber','Amber':'amber'}.get(material,'alloy')
        if key.startswith('Freight_Left'):
            pos-=[-3.75,.52,-9.6]
            add('F',mat,pos,uv,tag=key)
            if material=='Blue':add('F',mat,pos[:,::-1]*[1,1,-1],uv[:,::-1],tag='reverse trim')
            continue
        for part in solid_groups(pos):
            v=pos[part].copy();tex=uv[part]
            lo=v.min(axis=(0,1));hi=v.max(axis=(0,1))
            x,h,d=lo; X,H,D=hi; w,r,length=hi-lo
            level=3
            cells='I'
            if key.startswith('Exterior_'):
                cells='E'
                if h>11.60 and d>-.10 and D<8.11:
                    cells='EI' # the light well needs its own cap in the hall
                    if material=='Graphite' and r>.65 and w<15:level=2
                # Keep the silos visible on the courtyard side of the boxed-in
                # track. Clear the edge of the freight apron by more than 1.7 m.
                if X<-11.5 and d<-7 and D>-7.1 and w<4 and length<5:
                    v[:,:,2]-=3.72
                    if material=='Blue' and h<2:level=0
                # The long west wall used to move with the silos. Close the
                # rear bay and interlock both sides behind the front fascia.
                if material=='Sand' and h<.01 and length>26 and w<1:
                    v[:,:,2]=np.where(v[:,:,2]<-9,-9.90,v[:,:,2])
                    v[:,:,0]=np.clip(v[:,:,0],-17.94,17.94)
                if material=='Sand' and h<.01 and w>30 and d>17:
                    v[:,:,2]=np.minimum(v[:,:,2],17.92)
                # Outer faces used to share X=±18 with the sheet metal.
                # Raise only the rib caps, retaining the embedded root.
                if material=='Graphite' and h<.01 and H>8 and w<.26:
                    v[:,:,0]=np.where(abs(v[:,:,0])>17.99,np.sign(v[:,:,0])*apron.RIB,v[:,:,0])
                    if d < -9.9: v[:,:,2]-=.09
                    if D > 17.99: v[:,:,2]+=.09
                if material=='Steel' and X<-11.5:
                    v[:,:,2]-=3.72;level=0
                if material=='Graphite' and w>30 and length<.45:level=2
                if material=='Blue':level=min(level,1)
                if material=='Graphite' and w<3 and h>9.35:level=1
                if d>17.4 and h>8.45 and material=='Sand':v[:,:,2]-=.04
            elif key.startswith('Facade_'):
                cells='EI'
                # Preserve the full stroke of the right-hand leaf by carrying the
                # solid wall past x=8.50. Transform both skins, reveals and glass.
                xx=v[:,:,0]
                m=(xx>=7.999)&(xx<9.4)&(v[:,:,1]>4.30)&(v[:,:,1]<7.87)
                xx[m]=8.63+(xx[m]-8)*.55
                # Recess the upper end cap below the barrel and stand off
                # the rounded office brow to avoid two skins on the same plane.
                if h>8.48 and material=='Sand':v[:,:,2]+=.055
                if x>7.95 and h>4.3 and H<7.9 and d<-9.4 and material!='Glass':
                    v[:,:,2]-=.065
                if x>7.95 and h>4.3 and material=='Glass':
                    cells='EI'
                if w>25 and H<8.60 and h<0.1:
                    cells='E' if d<-9.6 else 'I'
                if H<3.1 and h>2.0:level=1
                if X<-11.30 and w<.25 and D>-9:
                    # End the old wall at the inboard side of the left pocket.
                    v[:,:,2]=np.maximum(v[:,:,2],-9.32)
                if material=='Graphite' and d<-9.9 and h<4.0:
                    v[:,:,2]-=.018
                if material in ('Amber','Steel'):v[:,:,2]-=.025
                if material=='Blue':v[:,:,2]-=.024
            elif key.startswith('Blank_Blue_Sign'):
                cells='E';v[:,:,2]-=.042
            elif key.startswith('Base_'):
                # Two flush thresholds share the same texture coordinates.
                # Avoid overlapping the whole hall when the portal is visible.
                for side in 'EI':
                    split=v.copy()
                    split[:,:,2]=np.clip(split[:,:,2],apron.BACK,-9.60) if side=='E' else np.maximum(split[:,:,2],-9.60)
                    top=np.all(np.isclose(v[:,:,1],.52),axis=1)
                    coord=tex.copy()
                    for i in np.where(top)[0]:
                        st=np.column_stack([v[i,:,0],v[i,:,2],np.ones(3)])
                        coord[i]=np.column_stack([split[i,:,0],split[i,:,2],np.ones(3)])@np.linalg.solve(st,tex[i])
                    add(side,mat,split,coord,level,key)
                continue
            elif key.startswith('Aprons_'):
                continue  # replace suspended plates with the solid approach
            elif key.startswith('Interior_Bays_'):
                if x>=16.98 and w<.12:v[:,:,0]-=.104
                if material=='Blue':level=1
                if material=='Graphite':
                    if w>30:level=2
                    elif 'Vault' in key:level=1
                    elif r>5:level=1
                    else:level=0
                if material=='Amber':level=2
            elif key.startswith('Office_Guards_'):
                if material=='Steel' and r>1:level=2
                elif h<1.2 and r<.1:level=1
            elif key.startswith('Office_Graphite'):level=1
            add(cells,mat,v,tex,level,key)
    assert total==10164
    apron.add_art(add, box)
    # The GLB has a recessed tank bay on the left. Close the inside and conceal
    # both sides of the moving panel. Never put a solid across the track.
    box('EI',(-17.86,.04,-9.32),(-11.30,8.50,-9.21),4,name='tank pocket back')
    box('E',(-16.42,.02,-10.05),(-11.29,6.76,-9.78),2,name='tank pocket cover')
    box('E',(-16.42,6.72,-10.04),(-11.29,6.84,-9.22),1,name='tank pocket cap')
    box('E',(-16.42,.02,-9.8),(-16.20,6.74,-9.22),1,name='tank pocket end')
    # Recessed printed plaque on its own material, facing out of the building.
    ix=[[0,1,2],[2,3,0]]
    q=np.array([(-8.77,6.865,-10.054),(-8.77,8.065,-10.054),(.83,8.065,-10.054),(.83,6.865,-10.054)])
    add('E','plaque',q[ix],np.array([(0,1),(0,0),(1,0),(1,1)])[ix],3,'sign')
    if '--foundation' not in sys.argv:
        from warehouse_trim import fit
        fit(geo)
    return total
def export_mesh(key,tier,rel,*,interior_check=None):
    file=OUT/'appearance'/rel
    file.parent.mkdir(exist_ok=True,parents=True)
    msh=swg.SWGMesh(str(file),str(OUT))
    groups=defaultdict(list)
    for level,mat,p,uv,_ in geo[key]:
        if tier<=level:groups[mat].append((p,uv))
    flags=vf.setTextureCoordinateSetDimension(vf.setNumberOfTextureCoordinateSets(vf.setNormal(vf.setPosition(0,True),True),1),0,2)
    for mat,items in groups.items():
        sps=swg.SPS(len(msh.spss),shaders[mat],flags,[],[])
        lut={}
        p=np.concatenate([x[0] for x in items]);uv=np.concatenate([x[1] for x in items])
        normals=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        lengths=np.linalg.norm(normals,axis=1)
        assert lengths.min()>1e-8,(key,tier,mat,lengths.min())
        normals=normals/lengths[:,None]
        for triangle,coords,normal in zip(p.tolist(),uv.tolist(),normals.tolist()):
            ids=[]
            for pt,tex in zip(triangle,coords):
                item=tuple(pt+normal+tex)
                if item not in lut:
                    v=swg.SWGVertex()
                    v.pos=Vector(pt);v.normal=Vector(normal);v.texs=[tex]
                    lut[item]=len(sps.verts)
                    sps.verts.append(v)
                ids.append(lut[item])
            sps.tris.append(swg.Triangle(*ids))
        assert len(sps.verts)<65536
        msh.spss.append(sps)
    allpts=np.array([tuple(v.pos) for sp in msh.spss for v in sp.verts])
    msh.extents=extents.BoxExtents(allpts.min(axis=0).tolist(),allpts.max(axis=0).tolist())
    msh.write(str(file))
    check=swg.SWGMesh(str(file),str(OUT))
    assert check.load() is not False and len(check.spss)==len(msh.spss)
    points=[];polys=[];labels=[]
    for sps,orig in zip(check.spss,msh.spss):
        assert sps.shader==orig.shader and len(sps.verts)==len(orig.verts) and len(sps.tris)==len(orig.tris)
        off=len(points)
        for v,w in zip(sps.verts,orig.verts):
            assert (Vector(v.pos)-w.pos).length<1e-4 and abs(Vector(v.normal).length-1)<.001
            points.append(v.pos)
        for tri in sps.tris:
            inds=[tri.p1,tri.p2,tri.p3]
            assert min(inds)>=0 and max(inds)<len(sps.verts)
            polys.append(tuple(i+off for i in inds));labels.append(sps.shader)
    bvh=BVHTree.FromPolygons(points,polys,all_triangles=True)
    if key=='F':
        assert np.allclose(allpts.min(axis=0),[-6.1,-.03,-.075],atol=2e-5)
        assert np.allclose(allpts.max(axis=0),[0,6.03,.075],atol=2e-5)
    else:
        # Prove the static MSH cannot obstruct either opening, including above the player.
        for center,width,height in [(-3.75,12,6),(13,3.6,3.30)]:
            for x in np.linspace(center-width/2+.03,center+width/2-.03,9):
                for y in [.56,1.50,2.5,height+.47]:
                    hit=bvh.ray_cast((x,y,-11),(0,0,1),2.7)[0]
                    assert hit is None,('aperture',key,tier,x,y,hit)
        for x in (9.1,11.3,13.3,15.5):
            hit=bvh.ray_cast((x,5.95,-8.7),(0,0,-1),2.)
            assert hit[0] is not None and labels[hit[2]]==shaders['glass'],('office glass',x,hit)
        for y in (.6,2.24,4.10,6.45):
            for d in (-9.674,-9.6,-9.526):
                hit=bvh.ray_cast((-16.01,y,d),(1,0,0),24.53)[0]
                assert hit is None,('freight pocket',key,tier,d,y,hit)
        for y in (.6,2.25,3.70):
            for d in (-9.749,-9.6,-9.451):
                hit=bvh.ray_cast((9.26,y,d),(1,0,0),7.48)[0]
                assert hit is None,('personnel pocket',key,tier,d,y,hit)
        if key=='I' and interior_check is not None:
            interior_check(tier,bvh,labels)
        elif key=='I':
            for ramp in (0,1):
                for x in ([10.55,11.9,13.25] if not ramp else [14.15,15.5,16.85]):
                    for d in np.linspace(-3.19,14.29,25):
                        y=.52+.12*(d+3.2) if not ramp else 4.72-.12*(d+3.2)
                        hit=bvh.ray_cast((x,y+.06,d),(0,-1,0),.09)
                        assert hit[0] and abs(hit[0][1]-y)<.0002 and hit[1][1]>.99,('ramp',tier,x,d,hit)
                        assert bvh.ray_cast((x,y+.02,d),(0,1,0),2.98)[0] is None
    return len(polys),msh.extents

def main():
    count=collect()
    report={'triangles_in':count,'sha256':sha256(RAW).hexdigest(),'lods':{}}
    for key in ['F','E','I']:
        if key=='F':
            rel='mesh/of_warehouse_freight.msh'
            report['freight_triangles']=export_mesh(key,0,rel)[0]
            swg.AptFile(str(OUT/'appearance/of_warehouse_freight.apt'),'appearance/'+rel).write()
        else:
            label='exterior' if key=='E' else 'interior'
            names=[f'mesh/of_warehouse_{label}_l{i}.msh' for i in range(4)]
            built=[export_mesh(key,i,ref) for i,ref in enumerate(names)]
            nums=report['lods'][label]=[v[0] for v in built]
            assert all(a>b for a,b in zip(nums,nums[1:])),nums
            print(label,nums)
            if key=='E':limits=[built[0][1]]
            else:limits.append(built[0][1])
    report['checks']={'door_rays':576,'window_rays':32,'sweep_rays':168,'ramp_samples':600}
    (REPORT/'mesh-check.json').write_text(json.dumps(report,indent=2)+'\n')
    if '--mesh-only' in sys.argv:return
    from warehouse_cells import build
    solids,report['cells']=build(OUT)
    (OUT/'appearance/lod').mkdir(exist_ok=True,parents=True)
    for j,label in enumerate(('exterior','interior')):
        target=OUT/f'appearance/lod/of_warehouse_{label}.lod'
        lod=swg.LodFile(str(target))
        lod.collision=solids[j];lod.extents=limits[j]
        for i,(near,far) in enumerate([(0,36),(36,80),(80,155),(155,10000)]):
            lod.lods[i]=[near,far,f'mesh/of_warehouse_{label}_l{i}.msh']
        lod.write(str(target))
        test=swg.LodFile(str(target))
        assert test.load(str(target)) and test.lods==lod.lods and test.collision
    swg.AptFile(str(OUT/'appearance/of_warehouse_exterior.apt'),'appearance/lod/of_warehouse_exterior.lod').write()
    (REPORT/'native-check.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS warehouse native export',report['lods'])
if __name__=='__main__':main()

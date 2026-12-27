"""Inlay the fitted warehouse frame in the front skin. Native X, height, depth."""
import numpy as np

# Outside post span, clear portal span, soffit and cap. No movement of the
# sill, clear span, lamp positions, moving leaves or door hardpoints.
FRAMES = ((-10.06, -9.75, 2.25, 2.56, 6.52, 6.76),
          (10.89, 11.20, 14.80, 15.11, 3.82, 4.06))
WALL, TRIM, LIGHT, SIGN = -10., -10.08, -10.074, -10.115
PLAQUE = (-8.77, .83, 6.865, 8.065)


def split(poly, axis, offset, sense):
    """Return inside and outside polygons. Interpolate UVs on each new edge."""
    inside, outside = [], []
    for a,b in zip(poly,poly[1:]+poly[:1]):
        da,db = sense*(a[axis]-offset), sense*(b[axis]-offset)
        if da >= 0:
            inside.append(a)
        if da <= 0:
            outside.append(a)
        if da*db < 0:
            hit = a + (b-a)*(da/(da-db))
            hit[axis] = offset
            outside.append(hit)
            inside.append(hit)
    return inside,outside


def cut(poly, rect):
    left,right,base,top = rect
    if (max(v[0] for v in poly)<=left or min(v[0] for v in poly)>=right or
            max(v[1] for v in poly)<=base or min(v[1] for v in poly)>=top):
        return [poly]
    pieces=[]
    for axis,offset,sense in ((0,left,1),(0,right,-1),(1,base,1),(1,top,-1)):
        poly,rest = split(poly,axis,offset,sense)
        if len(rest)>=3:
            pieces.append(rest)
        if len(poly)<3:
            break
    return pieces


def inlay(p,uv,openings):
    """Remove the opaque backing behind each insert on the forward face."""
    z=p[:,:,2].min()
    triangles=[]
    for source in np.concatenate((p,uv),axis=2):
        if not np.all(source[:,2]==z):
            triangles.append(source)
            continue
        pieces=[list(source)]
        for rect in openings:
            pieces=[q for poly in pieces for q in cut(poly,rect)]
        for face in pieces:
            for i in range(1,len(face)-1):
                tri=np.array([face[0],face[i],face[i+1]])
                a,b,c=tri[:,:3]
                area=np.cross(b-a,c-a)[2]
                if abs(area)<1.e-8:
                    continue
                assert area<0, 'Reversed front face'
                triangles.append(tri)
    out=np.array(triangles)
    return out[:,:,:3], out[:,:,3:]


def reshape(item):
    tier,mat,p,uv,key=item
    if not key.startswith(('Facade_', 'Blank_Blue_Sign')) and key!='sign':
        return item
    points=p.round(5)
    x,y,z=points.min(axis=(0,1))
    X,Y,Z=points.max(axis=(0,1))
    if key=='Facade_Sand' and z==WALL and len(p)==64:
        # Snap only the exterior face, retaining every reveal and its UV.
        wall=p.copy()
        m=points[:,:,2]==WALL
        wall[m]=points[m]
        p,uv=inlay(wall,uv,[(a,b,.52,h) for a,_,_,b,_,h in FRAMES])
    elif key=='Facade_Graphite' and z<=WALL and y<7 and Y<7 and (y==.52 or X-x>=3):
        # Three touching solids form a U. Omit common end faces. Trim the
        # inside of the posts to the lower edge of the crosspiece, so that
        # the only metal along the inner edge runs between wall and frame.
        frame,=[r for r in FRAMES if r[0]<=x and X<=r[3]]
        a,l,r,b,h,H=frame
        assert (x,X) in ((a,l),(l,r),(r,b))
        p=points.copy()
        p[:,:,2]=np.where(p[:,:,2]==z,TRIM,WALL)
        if (x,X)==(l,r):
            assert (y,Y)==(h,H)
            keep=np.ptp(p[:,:,0],axis=1)>0
        else:
            assert y==.52 and abs(Y-H-.05)<.00001
            p[:,:,1]=np.minimum(p[:,:,1],H)
            inner=l if x==a else r
            inside=np.all(p[:,:,0]==inner,axis=1)
            p[inside,:,1]=np.minimum(p[inside,:,1],h)
            keep=~np.all(p[:,:,1]==.52,axis=1)
        p,uv=p[keep],uv[keep]
    elif key=='Facade_Steel':
        # At close range the luminous pane was just 1 mm in front of the
        # bracket. Cut the bracket around it instead of stacking two skins.
        p=points.copy()
        p[:,:,2]=np.where(p[:,:,2]==z,LIGHT,Z)
        p,uv=inlay(p,uv,[(round(x+.085,5),round(X-.085,5),2.36,2.85)])
    elif key=='Facade_Amber':
        mask=np.all(points[:,:,2]==z,axis=1)
        p,uv=points[mask].copy(),uv[mask]
        assert len(p)==2
        p[:,:,2]=LIGHT
    elif key.startswith('Blank_Blue_Sign'):
        p=points.copy()
        p[:,:,2]=np.where(p[:,:,2]==z,SIGN,Z)
        p,uv=inlay(p,uv,[PLAQUE])
    elif key=='sign':
        p=points.copy()
        p[:,:,2]=SIGN
    else:
        return item
    return tier,mat,p,uv,key


def fit(geo):
    # Preserve shared geometry identity for the reviewer's cutaway.
    converted={}
    for cell in ('E','I'):
        for i,item in enumerate(geo[cell]):
            ref=id(item[2])
            if ref not in converted:
                converted[ref]=reshape(item)
            geo[cell][i]=converted[ref]

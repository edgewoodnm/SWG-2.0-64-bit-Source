"""Independent geometry and dependency checks against a local native preview."""
from pathlib import Path
import struct
import sys
import numpy as np

STEM = "of_republic_cityhall"
if not __debug__:
    raise RuntimeError("Run with assertions enabled")


def tree(raw):
    nodes = {}
    while raw:
        tag, size = struct.unpack_from(">4sI", raw)
        body, raw = raw[8:size+8], raw[size+8:]
        assert len(body) == size
        if tag == b"FORM":
            tag, body = body[:4], tree(body[4:])
        nodes.setdefault(tag.decode("ascii"), []).append(body)
    return nodes


def get(nodes, path):
    for key in path.split("/"):
        nodes, = nodes[key]
    return nodes


def limits(doc):
    appearance = get(doc, "APPR/0003")
    assert get(appearance,"NULL") == {} and get(appearance,"FLOR/DATA") == b"\0"
    return np.array(struct.unpack("<6f",get(appearance,"EXBX/0001/BOX "))).reshape(2,3)


def in_prism(triangles, low, high):
    """Clip all candidate triangles to an open box, including those with all corners outside."""
    low, high = np.array(low)+1e-5, np.array(high)-1e-5
    candidates = (triangles.max(1)>low).all(1) & (triangles.min(1)<high).all(1)
    for tri in triangles[candidates]:
        poly = list(tri)
        for i in range(3):
            for edge, sign in [(low[i],1), (high[i],-1)]:
                next_poly = []
                for a,b in zip(poly[-1:]+poly[:-1],poly):
                    u, v = sign*(a[i]-edge), sign*(b[i]-edge)
                    if (u>=0) != (v>=0):
                        next_poly.append(a + (b-a)*u/(u-v))
                    if v>=0:
                        next_poly.append(b)
                poly = next_poly
        if len(poly)>=3:
            return True
    return False


def inspect_mesh(blob, shader, cap):
    doc = get(tree(blob), "MESH/0005")
    header = get(doc, "SPS /0001")
    assert get(header,"CNT ") == struct.pack("<I",1)
    assert get(header, "0001/NAME") == shader.encode()+b"\0"
    data = get(header, "0001/0001")
    fmt = get(data, "VTXA/0003")
    flags, count = struct.unpack("<II",get(fmt,"INFO"))
    assert flags==4357 and 0<count<65536
    verts = np.frombuffer(get(fmt,"DATA"),"<f4").reshape(count,8).astype(float)
    assert np.isfinite(verts).all()
    assert np.max(np.abs(np.linalg.norm(verts[:,3:6], axis=1)-1))<.002
    idx = get(data, "INDX")
    ids = np.frombuffer(idx,"<u2",offset=4).reshape(-1,3)
    assert 0<len(ids)<=cap and ids.max()<count and ids.size==struct.unpack_from("<I",idx)[0]
    tris = verts[ids,:3]
    a,b,c = tris.transpose(1,0,2)
    vectors = np.cross(b-a,c-a)
    assert (np.linalg.norm(vectors,axis=1)>1e-8).all()
    assert np.einsum("ij,ij->", a, vectors)/6 > 27000
    hi,lo = limits(doc)
    assert np.allclose(lo, verts[:,:3].min(0)) and np.allclose(hi, verts[:,:3].max(0))
    assert -31.6<lo[0]<=-31 and 31<=hi[0]<31.6 and -28.6<lo[2]<=-28 and 18<=hi[2]<=18.51
    assert -.9<lo[1]<0 and abs(hi[1]-30)<.01
    peak = verts[verts[:,1].argmax(),:3]
    assert np.linalg.norm(peak-[0,30,-5])<.1
    assert not in_prism(tris,[-3,2,7],[3,6,32]), "Blocked entrance"
    assert not in_prism(tris,[-12,2,-17],[12,13,7]), "Blocked rotunda"
    for axis,plane,other,t in [(0,-3,1,4),(0,3,1,4),(1,2,0,0),(1,6,0,0)]:
        sel = tris[np.all(np.abs(tris[:,:,axis]-plane)<1e-5, axis=1)]
        assert len(sel)>0 and np.any((sel[:,:,2].min(1)<=18) & (sel[:,:,2].max(1)>=18)
                                  & (sel[:,:,other].min(1)<=t) & (sel[:,:,other].max(1)>=t))
    return len(ids), hi, lo


def check(root):
    def asset(path):
        assert path.startswith(("appearance/", "texture/", "shader/")) and ".." not in path
        return (root/path).read_bytes()
    redirect = f"appearance/lod/{STEM}_exterior.lod"
    apt = tree(asset(f"appearance/{STEM}_exterior.apt"))
    assert get(apt, "APT /0000/NAME")==redirect.encode()+b"\0"
    lod = get(tree(asset(redirect)), "DTLA/0008")
    hi,lo = limits(lod)
    ranges = list(struct.iter_unpack("<iff", get(lod,"INFO")))
    assert ranges==[(0,0,100),(1,100,175),(2,175,250),(3,250,10000)]
    children = get(lod,"DATA")["CHLD"]
    assert len(children)==4
    for k, cap in enumerate((10000,5000,2200,900)):
        name = f"mesh/{STEM}_exterior_l{k}.msh"
        shader = f"shader/{STEM}_surface_l{k}.sht"
        tex = f"texture/{STEM}_l{k}.dds"
        assert children[k]==struct.pack("<I",k)+name.encode()+b"\0"
        count, top, bottom = inspect_mesh(asset("appearance/"+name), shader, cap)
        assert (top<=hi).all() and (bottom>=lo).all()
        assert asset(shader).count(tex.encode()+b"\0")==1
        dds = asset(tex)
        size = 2048>>k
        assert dds[:4]==b"DDS " and dds[84:88]==b"DXT1"
        assert struct.unpack_from("<II",dds,12)==(size,size)
        assert struct.unpack_from("<I",dds,28)[0]==size.bit_length()
        assert len(dds)==128+sum(8*max(1,size>>(j+2))**2 for j in range(size.bit_length()))
        print(f"LOD{k} passed. {count}/{cap} triangles. Entrance and central volume clear.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))

"""Native colour swatches and normal / luminous surfaces. Local donor shaders only."""
from pathlib import Path
import sys
import struct
from io import BytesIO

SWATCHES = ('e1d8c8','c8bbad','8c867b','18243f','212429','29384a','63696b','b58e5a',
            '47e9ff','ffe1a0','f1f7ff','43607e','0d1729','234265','9babae','a9dcef')
IV,STONE,SAND,BLUE,BLACK,SLATE,STEEL,BRASS,CYAN,GOLD,WHITE,ICE,DEEP,ROYAL,SILVER,GLASS=range(16)
BASE='of_republic_cityhall'
PATHS=['shader/'+BASE+'_'+n+'.sht' for n in ('interior','glow')]+['shader/ply_window_house_window_aa7.sht']
TEXTURE='texture/'+BASE+'_interior.dds'

def slot(i):
    return 2 if i==GLASS else int(i in (CYAN,GOLD,WHITE))

def tile(i):
    return ((i%4+.5)/4,(i//4+.5)/4)

def create(donor,output):
    from PIL import Image
    im=Image.new('RGB',(1024,1024))
    for i,color in enumerate(SWATCHES):
        u,v=tile(i)
        x,y=int(1024*u),int(1024*v)
        im.paste(tuple(bytes.fromhex(color)),(x-128,y-128,x+128,y+128))
    files={TEXTURE:mipmaps(im)}
    for rel,name in zip(PATHS,('surface','light')):
        source=donor/('of_republic_residence_'+name+'_l0.sht')
        files[rel]=retarget(source.read_bytes(),TEXTURE)
    for rel,data in files.items():
        path=output/rel
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(data)
    assert len(files)==3

def mipmaps(image):
    from PIL import Image
    chunks = []
    while True:
        dst = BytesIO()
        image.save(dst, format="DDS", pixel_format="DXT1")
        raw = dst.getvalue()
        assert raw[84:88] == b"DXT1"
        if not chunks:
            header = bytearray(raw[:128])
        assert len(raw) == 128 + max(1, image.width // 4) ** 2 * 8
        chunks.append(raw[128:])
        if image.width == 1:
            break
        image = image.resize((image.width // 2,) * 2, Image.Resampling.LANCZOS)
    struct.pack_into("<I", header, 8, struct.unpack_from("<I", header, 8)[0] | 0x20000)
    struct.pack_into("<I", header, 20, len(chunks[0]))
    struct.pack_into("<I", header, 28, len(chunks))
    struct.pack_into("<I", header, 108, 0x401008)
    return bytes(header) + b"".join(chunks)


def retarget(data, texture):
    """Repack enclosing IFF sizes and replace only the one diffuse reference."""
    hits = []
    def visit(blob):
        result = bytearray()
        while blob:
            tag, size = struct.unpack_from(">4sI", blob)
            payload = blob[8:8 + size]
            assert len(payload) == size
            blob = blob[8 + size:]
            if tag == b"FORM":
                payload = payload[:4] + visit(payload[4:])
            elif tag == b"NAME" and payload.startswith(b"texture/") and payload.endswith(b".dds\0"):
                hits.append(payload)
                payload = texture.encode("ascii") + b"\0"
            result.extend(struct.pack(">4sI", tag, len(payload)) + payload)
        return bytes(result)
    out = visit(data)
    assert len(hits) == 1 and hits[0] not in out
    return out




if __name__=='__main__':
    create(*[Path(n) for n in sys.argv[1:]])

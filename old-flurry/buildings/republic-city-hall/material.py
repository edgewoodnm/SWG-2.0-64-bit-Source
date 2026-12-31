"""Build a private texture atlas and native material dependencies from local inputs."""
from pathlib import Path
from io import BytesIO
from hashlib import sha256
import json
import struct
import sys
from PIL import Image

STEM = "of_republic_cityhall"
SOURCE = "ac0f630fcec1d2cda0a23736e325b643e6a0469240748f0a750e0e035b005615"
PALETTE = [(42, 50, 76), (195, 188, 174), (111, 113, 123), (255, 218, 122),
           (60, 72, 108), (147, 140, 128), (31, 34, 51), (232, 225, 207)]


def mipmaps(image):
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


def build(source, shader, out):
    data = source.read_bytes()
    assert sha256(data).hexdigest() == SOURCE
    length = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + length])
    idx = doc["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    view = doc["bufferViews"][doc["images"][doc["textures"][idx]["source"]]["bufferView"]]
    pos = 28 + length + view.get("byteOffset", 0)
    art = Image.open(BytesIO(data[pos:pos + view["byteLength"]])).convert("RGB")
    assert art.size == (2048, 2048)
    # Reserve a padded palette row for the rebuilt threshold, surround and foundation.
    atlas = Image.new("RGB", art.size)
    atlas.paste(art.resize((2048, 1984), Image.Resampling.LANCZOS), (0, 64))
    for k, rgb in enumerate(PALETTE):
        atlas.paste(rgb, (k * 256, 0, k * 256 + 256, 64))
    material = shader.read_bytes()
    assert sha256(material).hexdigest() == "43163ac58f27a15dc86475300ebe3cad0b8e64bc200a7a6afa13966a929cb2c2"
    client = out / "client"
    for folder in ("texture", "shader"):
        (client / folder).mkdir(parents=True, exist_ok=True)
    for k in range(4):
        tex = f"texture/{STEM}_l{k}.dds"
        level = atlas.resize((2048 >> k,) * 2, Image.Resampling.LANCZOS)
        level.save(out / f"atlas{k}.png")
        (client / tex).write_bytes(mipmaps(level))
        (client / f"shader/{STEM}_surface_l{k}.sht").write_bytes(retarget(material, tex))
        print(k, tex, (client / tex).stat().st_size)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))

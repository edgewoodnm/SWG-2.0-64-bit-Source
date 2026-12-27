"""Inspect or round-trip the limited static furniture mesh format in this folder."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parent
SHADER = re.compile(r"shader/(goth_furniture|imperial_lounge|imperial_bath_kitchen)/[a-z0-9_]+\.sht")


def require(valid, reason):
    if not valid:
        raise ValueError(reason)


def chunks(raw):
    pos = 0
    while pos < len(raw):
        tag, n = struct.unpack_from(">4sI", raw, pos)
        pos += 8
        data = raw[pos:pos+n]
        require(n == len(data), "truncated chunk")
        pos += n
        if tag == b"FORM":
            require(n >= 4, "empty form")
            yield from chunks(data[4:])
        else:
            yield tag, data


def decode(raw):
    stream = iter(chunks(raw))

    def take(expected):
        key, data = next(stream)
        require(key == expected, f"expected {expected!r}")
        return data

    model = {"sphere": struct.unpack("<4f", take(b"SPHR")),
             "box": struct.unpack("<6f", take(b"BOX ")), "parts": []}
    require(take(b"DATA") == b"\0", "unexpected floor")
    count, = struct.unpack("<I", take(b"CNT "))
    for _ in range(count):
        name = take(b"NAME")[:-1].decode("ascii")
        take(b"INFO")
        take(b"INFO")
        fmt, size = struct.unpack("<II", take(b"INFO"))
        data = take(b"DATA")
        require(fmt == 0x1105 and len(data) == size*32, "vertex layout")
        vertices = list(struct.iter_unpack("<8f", data))
        indices = take(b"INDX")
        n, = struct.unpack_from("<I", indices)
        require(len(indices) == 4+2*n, "index count")
        faces = list(struct.iter_unpack("<3H", indices[4:]))
        model["parts"].append(dict(shader=name, vertices=vertices, triangles=faces))
    require(encode(model) == raw, "mesh outside the supported subset")
    return model


def chunk(tag, data):
    return struct.pack(">4sI", tag, len(data)) + data


def form(tag, data=b""):
    return chunk(b"FORM", tag + data)


def encode(model):
    box, sphere, parts = model["box"], model["sphere"], model["parts"]
    require(parts and all(map(math.isfinite, list(box)+list(sphere))), "invalid bounds")
    ext = form(b"EXSP", form(b"0001", chunk(b"SPHR", struct.pack("<4f", *sphere))))
    ext = form(b"EXBX", form(b"0001", ext + chunk(b"BOX ", struct.pack("<6f", *box))))
    ext += form(b"NULL") + form(b"HPTS") + form(b"FLOR", chunk(b"DATA", b"\0"))
    appearance = form(b"APPR", form(b"0003", ext))
    sections = [chunk(b"CNT ", struct.pack("<I", len(parts)))]
    for i, p in enumerate(parts, 1):
        vertices, faces, shader = p["vertices"], p["triangles"], p["shader"]
        require(SHADER.fullmatch(shader), "unexpected shader")
        require(0 < len(vertices) <= 65536 and faces, "empty or oversized section")
        require(all(math.isfinite(x) for v in vertices for x in v), "invalid vertex")
        require(all(0 <= j < len(vertices) for t in faces for j in t), "index out of bounds")
        vtx = chunk(b"INFO", struct.pack("<II", 0x1105, len(vertices)))
        vtx += chunk(b"DATA", b"".join(struct.pack("<8f", *v) for v in vertices))
        tris = struct.pack("<I", 3*len(faces)) + b"".join(struct.pack("<3H", *t) for t in faces)
        body = chunk(b"INFO", struct.pack("<IH", 9, 1))
        body += form(b"VTXA", form(b"0003", vtx)) + chunk(b"INDX", tris)
        name = chunk(b"NAME", shader.encode("ascii")+b"\0")
        sections.append(form(f"{i:04}".encode(), name + chunk(b"INFO", struct.pack("<I", 1)) + form(b"0001", body)))
    return form(b"MESH", form(b"0005", appearance + form(b"SPS ", form(b"0001", b"".join(sections)))))


def inspect(raw):
    model = decode(raw)
    require(encode(json.loads(json.dumps(model, allow_nan=False))) == raw, "JSON round trip")
    require(all(.99 < math.hypot(*v[3:6]) < 1.01
                for p in model["parts"] for v in p["vertices"]), "non-unit normal")
    return {"sha256": hashlib.sha256(raw).hexdigest(),
            "triangles": sum(len(p["triangles"]) for p in model["parts"]),
            "shaders": sorted(set(p["shader"] for p in model["parts"]))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "dump", "build"))
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("output", type=Path, nargs="?")
    args = parser.parse_args()
    if args.mode == "verify":
        expected = json.loads((ROOT/"catalog.json").read_text(encoding="utf-8"))
        actual = {p.relative_to(ROOT).as_posix(): inspect(p.read_bytes())
                  for p in (ROOT/"appearance"/"mesh").glob("*.msh")}
        require(len(actual) == 150 and expected == actual, "catalog mismatch")
        print("Verified 150 meshes and exact text round trips.")
        return
    if not args.source or not args.output:
        parser.error("provide source and new output paths")
    if args.mode == "dump":
        data = json.dumps(decode(args.source.read_bytes()), allow_nan=False).encode()
    else:
        data = encode(json.loads(args.source.read_text(encoding="utf-8")))
        decode(data)
    with args.output.open("xb") as target:
        target.write(data)


if __name__ == "__main__":
    main()

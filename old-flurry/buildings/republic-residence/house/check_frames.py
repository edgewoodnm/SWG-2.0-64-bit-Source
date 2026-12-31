"""Read-only regression test for the Republic Officer Residence interior frames (Python 3.10+)."""
from pathlib import Path
import argparse
import struct

# Panel edges in SWG metres, before the window trim is applied.
# Wall axis, outward sign, depth, room, horizontal low/high, vertical low/high.
PANELS = [(2, 1, 5.6, "salon", -6.60, 6.60, 1.25, 3.69)]
for s, rear, front in ((-1, "holonet", "workshop"), (1, "bedroom", "bath")):
    PANELS.extend([
        (2, -1, 5.6, "salon", *sorted((4.20*s, 7.44*s)), 1.27, 3.36),
        (2, -1, 5.6, front, *sorted((8.65*s, 12.05*s)), 1.27, 3.36),
        (2, 1, 5.6, rear, *sorted((8.90*s, 11.90*s)), 1.30, 3.40),
        (0, s, 13.6, rear, 0.8, 3.92, 1.31, 3.41),
        (0, s, 13.6, front, -3.92, -0.8, 1.75 if s < 0 else 2.61, 3.41),
    ])

def chunks(buf, wanted):
    offset = 0
    while offset < len(buf):
        name, size = struct.unpack_from(">4sI", buf, offset)
        offset += 8
        part = buf[offset:offset+size]
        if len(part) != size:
            raise ValueError("Invalid IFF size")
        if name == b"FORM":
            yield from chunks(part[4:], wanted)
        elif name == wanted:
            yield part
        offset += size

def triangles(path, lod):
    data = path.read_bytes()
    names = list(chunks(data, b"NAME"))
    vertices = list(chunks(data, b"DATA"))
    indices = list(chunks(data, b"INDX"))
    if vertices.pop(0) != b"\0" or len(names) != len(vertices) or len(names) != len(indices):
        raise ValueError(f"Unexpected mesh layout in {path}")
    k = names.index(f"shader/of_republic_residence_surface_l{lod}.sht\0".encode())
    verts = list(struct.iter_unpack("<8f", vertices[k]))
    n, = struct.unpack_from("<I", indices[k])
    if len(indices[k]) != 4 + n * 2:
        raise ValueError(f"Invalid index count in {path}")
    return [tuple(verts[ix] for ix in triple) for triple in struct.iter_unpack("<3H", indices[k][4:])]

def contains(pts, x, y):
    cross = [(b[0]-a[0])*(y-a[1]) - (b[1]-a[1])*(x-a[0]) for a,b in zip(pts, pts[1:]+pts[:1])]
    return max(cross) < -1e-7 or min(cross) > 1e-7

def measure(root, expected):
    tested = 0
    bad = []
    for lod in (0, 1, 2):
        rooms = {}
        for axis, sign, depth, room, left, right, low, high in PANELS:
            if room not in rooms:
                path = root / f"of_republic_residence_{room}_l{lod}.msh"
                rooms[room] = triangles(path, lod)
            # Only inward facing flat triangles within 5 cm of the wall face.
            # This excludes the separate door pocket backing 53 mm behind the wall.
            projected = [(sign*t[0][axis], [(v[2-axis],v[1]) for v in t])
                         for t in rooms[room] if abs(sign*t[0][axis]-depth)<.05
                         and all(sign*v[axis+3]<-.999 and abs(v[axis]-t[0][axis])<1e-6 for v in t)]
            for ratio in (.238, .529, .763):
                u = left + ratio*(right-left)
                h = low + ratio*(high-low)
                for x,y in ((u,low-.038),(u,high+.038),(left-.038,h),(right+.038,h)):
                    # At 38 mm outside the aperture, the 75 mm lip should cover solid wall.
                    hits = sorted(z for z, pts in projected if contains(pts,x,y))
                    tested += 1
                    if len(hits)!=2 or abs(hits[1]-depth)>1e-5 or abs(hits[0]-depth+expected) > 1e-5:
                        bad.append((lod,room,axis,sign,x,y,hits))
    if bad:
        raise ValueError(f"{len(bad)} of {tested} failed. First 3 misses {bad[:3]}")
    print(f"PASS {tested} depth samples, four sides of all 11 frames across LOD0-2, trim offset {expected*1000:g} mm")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("meshes", type=Path, help="Path to appearance/mesh in the client tree")
    parser.add_argument("--offset-mm", type=float, default=25, help="Expected roomward lip offset. Set 0 to verify legacy overlap.")
    args = parser.parse_args()
    measure(args.meshes, args.offset_mm / 1000)

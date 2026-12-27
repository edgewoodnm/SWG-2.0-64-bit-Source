"""Old Flurry switchback stairs. All coordinates are in metres, with Y up.

The walk mesh and the visible mesh are separate by design. Neither is a
compiled game asset. See README.md for integration and validation notes.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, replace
import json
import math
from pathlib import Path
from typing import Iterator


@dataclass(frozen=True)
class Design:
    height: float = 4.20       # entire floor-to-floor rise
    run: float = 3.64          # horizontal distance of one flight
    width: float = 3.00        # one flight
    gap: float = 0.60          # space for a central divider
    landing: float = 3.00      # turning depth beyond both slopes
    overhang: float = 0.00     # landing extension at each outer edge
    risers: int = 11           # per flight
    radius: float = 0.60       # horizontal clearance test
    inset: float = 0.38        # drop below the walk surface for support solids

    @property
    def rise(self) -> float:
        return self.height / 2

    @property
    def pitch(self) -> float:
        return math.degrees(math.atan2(self.rise, self.run))

    @property
    def span(self) -> float:
        return 2 * self.width + self.gap

    def validate(self) -> None:
        if type(self.risers) is not int or not 1 <= self.risers <= 1024:
            raise ValueError("risers must be an integer from 1 to 1024 per flight")
        for name, value in asdict(self).items():
            if name == "risers":
                continue
            if name == "overhang" and value == 0:
                continue
            if not math.isfinite(value) or not 0.001 <= value <= 1000:
                raise ValueError(f"{name} must be finite and between 0.001 and 1000 m")
        if min(self.width, self.landing) <= 2 * self.radius:
            raise ValueError("width and landing must each exceed the body diameter")
        # A horizontal radius can reach up the slope by radius * gradient.
        # Keep the support boxes below that height, including at the turn.
        if self.inset <= self.radius * self.rise / self.run:
            raise ValueError("inset must exceed radius times the flight gradient")


PRESETS = {
    "warehouse": Design(),
    "manor": Design(height=4.0, run=math.sqrt(12), width=4.1, gap=1.0,
                    landing=2.8, overhang=0.4),
}


def design(preset: str = "warehouse", *, angle: float | None = None,
           run: float | None = None, **changes) -> Design:
    """Derive a design. Changing height alone preserves the selected pitch."""
    if angle is not None and run is not None:
        raise ValueError("choose either an angle or a run")
    base = PRESETS[preset]
    chosen = replace(base, **changes)
    if angle is not None:
        if not math.isfinite(angle) or not 0 < angle < 90:
            raise ValueError("angle must be between 0 and 90 degrees, exclusive")
        run = chosen.rise / math.tan(math.radians(angle))
    elif run is None:
        run = base.run * (chosen.height / base.height)
    chosen = replace(chosen, run=run)
    if "inset" not in changes and math.isfinite(run) and run > 0:
        chosen = replace(chosen, inset=max(base.inset, chosen.radius * chosen.rise / run + 0.03))
    chosen.validate()
    return chosen


class Mesh:
    """An indexed triangle mesh. Identical landing endpoints share one vertex."""
    def __init__(self):
        self.indices = {}
        self.faces = []

    def quad(self, part, a, b, c, d):
        i, j, k, m = (self.indices.setdefault(v, len(self.indices)) for v in (a, b, c, d))
        self.faces.append((part, i, j, k))
        self.faces.append((part, i, k, m))

    def strip(self, part, left, right, z0, z1, y0, y1):
        # Increasing Z gives upward normals on either slope. At a riser the
        # two Z coordinates coincide and the normal faces the lower tread.
        self.quad(part, (left, y0, z0), (left, y1, z1),
                  (right, y1, z1), (right, y0, z0))

    def data(self):
        return {"vertices": list(self.indices), "triangles": self.faces}


def _flight(d, walk, visible, supports, name, left, right, start, end):
    walk.strip(name, left, right, 0, d.run, start, end)
    n = d.risers

    def height(i):
        if i == n:
            return end
        return start + (end - start) * (i / n)

    # Riser centres fall halfway between the two neighbouring contact heights.
    # This halves the worst visual offset and gives each end a half tread.
    edges = [0] + [d.run * ((i + 0.5) / n) for i in range(n)] + [d.run]
    for i in range(n + 1):
        y = height(i)
        visible.strip(name + "_tread", left, right, edges[i], edges[i + 1], y, y)
        if i == n:
            break
        y_next = height(i + 1)
        visible.strip(name + "_riser", left, right, edges[i + 1], edges[i + 1], y, y_next)
        # Support slices use the smooth floor subdivision, not tread edges.
        supports.append({
            "part": name,
            "min": [left, -d.inset - 0.05, d.run * (i / n)],
            "max": [right, min(y, y_next) - d.inset, d.run * ((i + 1) / n)],
        })


def build(d: Design) -> dict:
    """Create two meshes, support bounds and a centreline test route."""
    d.validate()
    walk, visible, supports = Mesh(), Mesh(), []
    right_lane = d.width + d.gap
    _flight(d, walk, visible, supports, "lower", 0, d.width, 0, d.rise)
    _flight(d, walk, visible, supports, "upper", right_lane, d.span, d.height, d.rise)

    # Match the end edges of both flights. A single wide quad would leave
    # vertices along an unsplit edge, creating a T-junction at each flight.
    xs = [0, d.width, right_lane, d.span]
    if d.overhang:
        xs = [-d.overhang, *xs, d.span + d.overhang]
    rear = d.run + d.landing
    for x0, x1 in zip(xs, xs[1:]):
        for mesh in (walk, visible):
            mesh.strip("landing", x0, x1, d.run, rear, d.rise, d.rise)
    supports.append({
        "part": "landing",
        "min": [xs[0], -d.inset - 0.05, d.run],
        "max": [xs[-1], d.rise - d.inset, rear],
    })

    x0, x1, turn = d.width / 2, right_lane + d.width / 2, d.run + d.landing / 2
    route = [[x0, 0, 0], [x0, d.rise, d.run], [x0, d.rise, turn],
             [x1, d.rise, turn], [x1, d.rise, d.run], [x1, d.height, 0]]
    return {
        "format": "old-flurry-stairs-v1",
        "units": "m",
        "up": "Y",
        "design": asdict(d),
        "measurements": {
            "pitch_degrees": d.pitch,
            "step_rise": d.rise / d.risers,
            "tread_depth": d.run / d.risers,
            "max_vertical_offset": d.rise / (2 * d.risers),
            "overall_width": xs[-1] - xs[0],
            "overall_depth": rear,
            "support_clearance_margin": d.inset - d.radius * d.rise / d.run,
        },
        "route": route,
        "walk": walk.data(),
        "visible": visible.data(),
        "support_boxes": supports,
    }


def obj_lines(mesh: dict) -> Iterator[str]:
    """Wavefront OBJ uses one-based indices, unlike the JSON mesh."""
    yield "# Old Flurry stairs | metres | Y up"
    for x, y, z in mesh["vertices"]:
        yield f"v {x} {y} {z}"
    group = None
    for part, i, j, k in mesh["triangles"]:
        if part != group:
            group = part
            yield f"g {group}"
        yield f"f {i + 1} {j + 1} {k + 1}"


def export(model: dict, folder: Path) -> None:
    """Write a new folder only. Refuse to replace an earlier export."""
    data = json.dumps(model, indent=2, allow_nan=False) + "\n"
    folder.mkdir(parents=True, exist_ok=False)
    for name in ("walk", "visible"):
        with (folder / (name + ".obj")).open("x", encoding="utf-8", newline="\n") as out:
            for line in obj_lines(model[name]):
                out.write(line + "\n")
    with (folder / "stairs.json").open("x", encoding="utf-8", newline="\n") as out:
        out.write(data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export a switchback staircase in metres, Y up.")
    parser.add_argument("output", type=Path, help="new directory for two OBJ files and stairs.json")
    parser.add_argument("--preset", choices=PRESETS, default="warehouse")
    slope = parser.add_mutually_exclusive_group()
    slope.add_argument("--angle", type=float, help="pitch in degrees")
    slope.add_argument("--run", type=float, help="one flight's horizontal length")
    for key, text in {
        "height": "total floor-to-floor height",
        "width": "clear width of one flight",
        "gap": "divider space between flights",
        "landing": "depth of the level turn",
        "overhang": "extra landing width on each side",
        "radius": "horizontal radius for the clearance test",
        "inset": "minimum support drop, automatic when omitted",
        "risers": "number of risers per flight",
    }.items():
        parser.add_argument("--" + key, type=int if key == "risers" else float, help=text)
    args = vars(parser.parse_args())
    folder = args.pop("output")
    try:
        model = build(design(**{key: value for key, value in args.items() if value is not None}))
        export(model, folder)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    m = model["measurements"]
    print(f"{m['pitch_degrees']:.3f} degrees, {m['overall_width']:.3f} m wide, "
          f"{m['overall_depth']:.3f} m deep, {1000 * m['max_vertical_offset']:.1f} mm maximum tread offset")
    print(f"Wrote visible.obj, walk.obj and stairs.json under {folder}")


if __name__ == "__main__":
    main()

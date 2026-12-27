# Old Flurry switchback stairs

Build a compact two-flight staircase with a level turn. The visible surface has treads and risers. A separate, continuous floor lets a character climb, stop midway and descend without hitting a series of vertical faces.

This is a portable adaptation of the Old Flurry Crafting Warehouse and Gothic Manor stair designs. It retains the measured flight proportions, half-tread alignment, landing seams and recessed support calculation. The meshes use original procedural geometry in a local coordinate system. No game files, renderer, Blender add-on or server connection are required.

## Quick start

Run these commands from the folder containing [stairs.py](stairs.py) with Python 3.10 or newer. The standard library is sufficient.

```sh
python -I -B test_stairs.py
python -I -B stairs.py warehouse-example
python -I -B stairs.py manor-example --preset manor
python -I -B stairs.py custom-example --height 4.8 --angle 30 --risers 13 --width 2.6
```

Use a **new output directory** for each export. The program refuses to overwrite a previous export. Run `python stairs.py --help` for the full option list.

| File | Purpose |
| --- | --- |
| `visible.obj` | Open surface with steps and landing. Assign materials by group. Disable collision on this mesh. |
| `walk.obj` | Two upward-facing slopes welded to the landing. Use as the source for walkable triangles. Hide it in the rendered scene. |
| `stairs.json` | Dimensions, measured slope, both indexed meshes, support box bounds and six route points for testing. |

## Dimensions and orientation

All distances are metres. The origin is the outer front corner of the lower flight. Y points up. Ascend the left flight along positive Z, turn right across the landing, then climb the other flight toward negative Z. Both front edges share Z = 0 at different heights.

```text
              +Z
               ^
    +---------------------+
    |   level landing     |
    |   +------------>+   |
    +--------+---+--------+  Z = run
    |   ^    |   |    v   |
    |  lower |gap|  upper |
    |   ^    |   |    v   |
    +--------+   +--------+  Z = 0
  start Y = 0     finish Y = height    -> +X
```

| Dimension | Warehouse | Manor |
| --- | ---: | ---: |
| Floor-to-floor height | 4.20 | 4.00 |
| Horizontal run per flight | 3.64 | √12 ≈ 3.464 |
| Pitch | 29.982° | 30° |
| Risers per flight | 11 | 11 |
| Flight width | 3.00 | 4.10 |
| Central gap | 0.60 | 1.00 |
| Landing depth | 3.00 | 2.80 |
| Landing extension on each side | 0.00 | 0.40 |
| Overall width × depth | 6.60 × 6.64 | 10.00 × 6.264 |

The warehouse retains its measured run. Use `--angle 30` for an exact 30° run. Changing only `--height` keeps the selected pitch. Specify either `--angle` or `--run` to override it. Choose `--risers` per flight. Smaller risers reduce visual foot offset and increase triangle count. Adjust `--gap`, `--landing` and `--overhang` for the enclosure. The two clear widths and the turning depth must each exceed the test body's diameter.

## How the surfaces fit

- Each flight rises half the total height. Its run is that rise divided by the tangent of the pitch.
- A visible riser sits halfway between two adjacent tread centres. The first and last treads are half-depth. The greatest difference between a tread and the walk plane equals half one riser height, about 95 mm in the warehouse and 91 mm in the manor.
- The landing is split at each flight edge so both ends use the same vertex indices as the connecting surface. Every walk triangle faces up. A face spanning the full width at the turn would leave unsupported edge junctions.
- Each support box ends below the **lower** of the two walk heights in its slice. The default drop is at least 0.38 m. For a steeper slope or larger body it increases to at least `radius × rise / run + 0.03 m`. A manually supplied `--inset` must exceed `radius × rise / run`. The default `--radius` is 0.60 m. This tests horizontal clearance against the incline only.
- JSON mesh vertices are `[x, y, z]`. Each triangle is `[group, i, j, k]` with zero-based indices. OBJ faces use one-based indices. Each support box supplies `min` and `max` corners. Its bottom sits 5 cm below the lowest support top in this normalized model. Adjust bottoms to suit your foundation and any space underneath.

## Integration and QA

These exports are intermediate surfaces. For SWG Source, convert the walk mesh into your floor workflow and use the visible mesh for art. Supply your own shaders, closed sides, rails, divider, portals, floor connections, navigation graph and collision extents. The gap is open. Block it before gameplay. Connect the lower and upper front edges to the respective floors, remove overlapping faces and check the clearance under any upper doorway lip. Apply the same scale and transform to both meshes and the bounds. Recompute box extents if you rotate the staircase.

The script does not emit FLR, POB, MSH or IFF files, install a building or change an existing game. Use the client and server exporters appropriate to your project.

The [tests](test_stairs.py) check mesh connectivity and winding, paired landing seams, centreline heights, visual offset, support clearance, invalid inputs, OBJ indexing and deterministic file output. The additional angles from 30° through 65° are mathematical test cases. They establish no universal climbing limit.

Before release, walk the JSON route in both directions in a test build. Stop and resume on both slopes, cross the turn diagonally and try the outer edges with short and tall characters. Check rails, camera clearance, headroom, foot clipping, companion routing and server position corrections. Repeat after reconnecting with a clean client.

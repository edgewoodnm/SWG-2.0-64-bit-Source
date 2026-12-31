# Republic City Hall

See the [founding experiment](founding/) for the civic deed, 15 rooms, two levels, access geometry and furniture layout. The original standalone preview below remains available as a separate starting point.

## Original exterior study

Experimental work for a full-scale Dev preview. Concept by C1 Jerome SII [SWGR]. Original Old Flurry contributions are covered by the repository's noncommercial credit terms. Source artwork, donor materials and third-party tools retain their own terms.

## What this builds

A standalone visual appearance of a two-storey hall. The measured body is 62 × 46 m on a 72 m square site. In metres, Y points up, Z points toward the entrance and the origin is at grade. Wall references are X ±31 and Z −28 to +18. Trim and the buried foundation project slightly beyond them. Floor references are +2 and +8. Reserve the front approach through Z +32 for a separate build.

The fitter moves the dome to (0, −5) in plan, reshapes the wings around measured landmarks, protects the central pennant and spires during simplification and cuts the opening after simplification at every level. The new surround frames a 6 × 4 m aperture at Z +18 with its sill at +2. The painted windows share the source surface. Only the entrance trim uses additional raised geometry.

| Detail | Range in metres | Triangles | Budget | Texture edge |
|---|---|---|---|---|
| 0 | 0–100 | 9,991 | 10,000 | 2,048 |
| 1 | 100–175 | 4,992 | 5,000 | 1,024 |
| 2 | 175–250 | 2,192 | 2,200 | 512 |
| 3 | 250–10,000 | 892 | 900 | 256 |

The ranges are switch settings. The client's view distance can limit visibility earlier.

## Local inputs and build

Use a separate output directory. This repository contains code only. Supply your own authorized copy of the exact 10,000-triangle return and the single-diffuse shader donor. Input digests in the scripts identify the required revisions. A different model needs its own landmarks and a fresh review. Keep the high-resolution art and open interior study separate.

1. Use CPython with Pillow supporting BC1/DXT1 encoding to run `python -I -B material.py SOURCE.glb DONOR.sht OUTPUT`.
2. Use Blender 3.6.23 with the SWG addon installed under its addons path. Run `blender --background --factory-startup --python-exit-code 1 --python fit.py -- SOURCE.glb OUTPUT`.
3. With CPython and NumPy run `python -I -B verify.py OUTPUT/client`. The independent parser checks links, extents, winding by signed volume, index validity, texture mip chains, absent collision and floors, and triangle overlap with the clear entrance and 24 × 24 m central volume through height +13.
4. Inspect the saved Blender model and four GLBs. Verify the native appearance from all directions and across distance transitions in game. Check at grazing angles for shimmering, holes, stretching and seams.

The client dependency chain is one APT, one LOD, four meshes, four material templates and four DDS files, plus the existing shader effect and its stock dependencies. There are no new server dependencies for the art. No game files, archived assets, operator commands, accounts or server records are distributed. Interior cells, portals, doors, paths, collision, stairs, furniture, terminals and municipal gameplay remain separate work.

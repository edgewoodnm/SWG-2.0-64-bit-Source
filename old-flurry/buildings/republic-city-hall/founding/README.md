# Republic City Hall founding experiment

Concept by **C1 Jerome SII [SWGR]**. Old Flurry's original code and additions carry the repository's noncommercial credit terms. External models, game data and third-party tools retain their own terms.

This Dev experiment adds a civic hall for founding a new player city. The [standalone exterior study](../) remains available separately. In-game acceptance is pending.

## Source and dependencies

- [templates.json](templates.json) describes the new building, deed, shared template fields, names, civic rules, nine-by-nine footprint, sign and three terminal positions. Use these fields as a change list for compatible local donor templates.
- [geometry/cells.py](geometry/cells.py) defines the room plan, elevations, portal geometry, walk surfaces, collision and lighting. [windows.py](windows.py) supplies 16 openings. [geometry/check.py](geometry/check.py) reads the emitted native geometry independently.
- [art/visual.py](art/visual.py) builds the exterior, entrance and room surfaces. [art/palette.py](art/palette.py) provides common materials. The glass uses the existing `shader/ply_window_house_window_aa7.sht`. The earlier standalone exterior keeps its own shaders and textures.
- [layout/create.py](layout/create.py) lays out stock decor by reference. [layout/check.py](layout/check.py) verifies the resulting interior layout. Supply the referenced shared templates and their assets from your own installation.

The building uses metres with Y up and Z toward the front. The wall body spans 62 × 46 m inside a 72 × 72 m site. The approach ends at Z +32. The floors are at +2 and +8. The assembly hall spans both levels. The 6 × 4 m architectural opening contains a 3.6 × 3.3 m native doorway. Its paired leaves use the existing `door_nboo_emp_s02_x2` door style and allow about 2.4 m of clear passage when open. Keep the two matching stock leaf appearances, opening and closing effects, and door style table available.

## Offline review

Use Python 3.11 or later with assertions enabled. Run `python -I -B test_founding.py` from this directory to check the template relationships, founding worlds, room connectivity, footprint, material choices and terminal anchors. The test requires no game files.

For asset work use a separate working copy, Blender 3.6 with the SWG add-on, and Python with Pillow capable of DXT1 encoding. Supply licensed art, shaders and stock assets locally. Keep the original geometry sources, build outputs and test client separate.

1. Generate the native POB and FLRs with `blender --background --factory-startup --python-exit-code 1 --python geometry/cells.py`. Run `python -I -B geometry/check.py geometry/client`. Confirm that shared server and client geometry match byte for byte.
2. Use `python -I -B art/palette.py DONOR_DIRECTORY art/client` with the authorized local `of_republic_residence_surface_l0.sht` and `of_republic_residence_light_l0.sht` donors. Run `blender --background --factory-startup --python-exit-code 1 --python art/visual.py`. Check all four entrance levels against budgets of 11,600, 5,800, 2,600 and 1,100 triangles. Allow 20,000 triangles total for the room meshes. Referenced furniture needs a separate runtime performance check.
3. Build the layout with `python -I -B layout/create.py` and run `python -I -B layout/check.py layout/client`. Confirm every referenced object is present in the effective client registry. The layout supplies the decor and seats. The three working terminals come from the structure records.

The experimental build has 8,186, 5,278, 1,792 and 970 entrance triangles across the four detail levels, plus 11,576 triangles across all 15 room meshes. The entry switches at 100, 175 and 250 metres. Verify transitions from street level and from an angle. Test each seating style in game for reach, facing and seat height.

## Integration boundaries

Use the Tatooine city hall and its deed as local donors. Keep the native city and deed scripts and their authority checks. Point the entry APT at `appearance/lod/of_republic_cityhall_entry.lod`. Apply the new portal layout, footprint, interior layout and localized names to the shared templates. The shared building clears the donor client data file. Use the existing construction appearance and municipal sign. Add four object registrations to the server and the two shared entries to the client, preserving all prior mappings.

Merge one structure header and three terminal records, one sign record and the 15 interior height records into the corresponding local structure tables. Derive the minimum and maximum heights from the room plan. The stair cells span both floors. Preserve all unrelated rows. Registration, hosting and deployment tooling, shared tables, compiled game data, artwork and proprietary dependencies are excluded.

## Dev acceptance

Use a disposable test city. Verify the deed name and description, placement preview, site rotation, skill checks, city limits and refusal of invalid locations. The test deed uses a 10-second build time and cannot be reclaimed. Try the entrance from both sides and check threshold alignment, door closure and access permissions. Visit each room, both stairs, the overlook and all terminal approaches. Test voting in the assembly hall, city management in the library and structure controls in the mayor's office. Check window edges from both sides, decor placement, distance changes and re-entry after a restart. Record observed behavior separately from offline validation.

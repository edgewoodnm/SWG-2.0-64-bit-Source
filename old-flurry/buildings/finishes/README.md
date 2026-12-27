# Final building details

The base authoring scenes retain earlier layouts. These generators reproduce the later stair profiles, UV layouts, movement geometry, management panel anchor and cantina entry dimensions. The roof uses the final seam algorithm with a replacement perimeter from the included cantina wall outline. All coordinates are in building-local metres, ordered X, height Y, Z. These are partial, editable layers. Applying them requires a floor and mesh exporter for your target game.

Use Python 3.10 or newer from this folder. No third-party module is required. Keep the neighbouring city-cantina art directory in place.

```sh
python test_finishes.py
python export.py geometry
```

The output directory must be new. Three JSON files describe the geometry. The generated layers contain no deployment code or native binaries.

## Reading the files

- Each `floor` triangle contains three XYZ points. Recompute winding, downward floor normals, adjacency, boundaries and spatial indexes in the destination exporter. Weld the shared edges with the retained floor. Join the `route` waypoints in order in both directions and connect each end to the existing room graph.
- Each collision box contains minimum and maximum XYZ corners. Use these as movement blockers below the smooth floor or along the rails. The 38 cm clearance accounts for a 60 cm horizontal radius on the incline. Using tread faces for movement would create a succession of vertical obstacles.
- Artwork vertices contain X, Y, Z, normal X, normal Y, normal Z, U, V. In a Z-up editor convert coordinates consistently with your importer. Transform normals and fix winding if the transformation changes handedness.

## Crafting Warehouse

Delete the old two office ramps, guards, landing slab and their stair blockers. Keep the office itself, entrance, columns and exterior. Both flights climb 2.10 m over 3.64 m with 11 risers and meet on a 3 m landing. Art in `quads` uses tuples of atlas slot, part tag, last detail level and four vertices. Triangulate as 0-1-2 and 2-3-0. Slots 1, 2, 3, 7 and 8 correspond to dark cladding, blue trim, deck, gold and steel.

Replace the shelf beneath the upper threshold with the final three boxes. Keep the office doorway sill. The floor includes the office and the recovered rear strip. Split the old hall boundary at X 10.4, Z 3.44. Close the former under-ramp entrance and route around the rear bay. Keep the east wall as the guard at X 17.

Use the `terminal` anchor in the warehouse cell by the small door. Position it at (9.65, 0.52, −8.60) with heading 0°. Replace the former rear-wall anchor. Do not spawn a second panel. Keep the approach, door sweep and interaction range clear.

## Gothic Manor

Remove the former ramps and landing. Keep the gallery, surrounding guards and the flat entry at the foot of the lower flight. The replacement climbs 2 m per flight over √12 m with 11 risers. Each `indexed_mesh` material group contains a vertex list and zero-based triangle indices local to that group. The runner and limestone noses occupy separate faces.

The floor includes infill formerly occupied by the long runs. Replace the overlapping old floor triangles, including wing intersections, before welding. Apply `landing_guard_translation` once to the six original landing rail boxes. This translation is relative to the former landing at Y 3.65, Z 11. Add the new blocker list and retain all unrelated walls.

## City Cantina

The common roof has 1,632 triangles split between four materials. Each material holds explicit triangles. Replace only the exterior canopy in every distance mesh with this same geometry and recompute bounds to include the 14.25 m crown. Keep windows, lower wall bays and their eaves. The lights, ribs and hoops share edges with the panes, which avoids overlapping glass. For a custom footprint, pass five rings of 24 vertices each to `shell`, ordered from eave to cap with increasing azimuth starting along +X.

Use the entry plane from X −3.35 to +3.35, rising from −1.80 m at Z −18.70 to +0.52 m at Z −13.00. The floor contains only those two sloping triangles. Retain the flat landing, portal and doorway. Apply the supplied normals to the appropriate visual and movement surfaces. Lift the trim 5 mm and extend the front skirt to −1.90 m. Connect the approach node to the existing graph.

Before packaging, test both stair directions, midway stops, headroom, rail edges, the panel and both sides of the doors. Check roof transitions and entry contact on flat and sloping ground. The Python tests cover generated data, not in-game movement or rendering.

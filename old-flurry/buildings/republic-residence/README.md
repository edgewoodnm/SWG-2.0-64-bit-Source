# Republic Officer’s Residence

Experimental building and 16 standalone decorations for SWG Source. Concept by C1 Jerome SII [SWGR]. Old Flurry contributed the native fitting, integration and checks. The parent project's noncommercial credit terms cover Old Flurry contributions only. Supply your own authorized art, game data, exporter and engine.

## Build inputs

Use Blender 3.6 with NumPy and a compatible io_scene_swg installation. Run the geometry export in an empty working copy with `blender -b --factory-startup --python-exit-code 1 --python house/export.py -- /path/to/House`. The four metric Republic-Residence-LOD0.glb through LOD3 inputs must use the fitted segmentation, names and UV sets. The exporter mirrors GLB Z, reverses winding, omits the preview leaves and dummy control panel, creates the per-room meshes and runs the portal, floor and clearance checks. The artwork, matching surface and light shaders, mipmaps and material conversion are separate inputs. Supply them locally. Never stack a sealed exterior or the furnished reference over this building.

**Installing on stock SWG Source?** Start with the [vanilla integration kit](vanilla/). It includes the native art, footprint, material generator, paired templates, housing table integration, fixed storage guards and a client builder. The GLB export instructions above and separate seat and frame passes below are only for rebuilding the artwork. The kit already includes the six seat positions, lower stool and corrected windows.

The shell spans 28 by 12 metres with a 0.52 m floor and 3 m ramp. Keep the forecourt and terrain skirts inside the 40 by 40 m placement footprint. Coordinates in the binding manifest are SWG local X, height, depth. The exterior connects to the salon through a native double slider. The salon connects to four private rooms. Eleven solid windows support visibility. The player structure terminal is just inside on the right. Merge the terminal, exterior sign, interior height rows, structure footprint, names, CRC registry and paired building and deed templates with the destination's own data. Use the native door style and access system. Test authorization with a regular player.

## Object and storage dependencies

Use `bindings.json` as an additive integration specification. It lists the 18 template pairs, appearances and parent types. Each decoration uses its own floor-centered appearance. Link the table's noncolliding projection as a client child, once, at 0.54 m above the parent origin. Cull it at tier 2 and the rug at tier 3. Keep all other furnishings independent. These are decorations with no gameplay services.

Compile the capacity script against your server API. Permanent storage requires **both** the template script and a guard equivalent to the supplied example. ExtendStorage.java is an incremental Java 11 ASM build step for the matching pre-existing warehouse guard only. It rejects other method shapes. Keep enhancements and removals disabled for the new fixed-capacity building across both mutation functions and all three terminal checks. Do not deploy the helper as a game script. Confirm the stock transfer rule on any building with increased storage.

## Seating

The optional seating pass uses the engine's ordinary **Sit** action. It adds one local `foot` hardpoint on each parent detail appearance for the crescent sofa, foot of the bed, dining chair, lounge chair, bar stool and sanitary unit. Each object offers one seat. Approach the intended piece in the same room, stand within two meters of its center and open the radial menu. Step closer to the intended seat than to neighboring chairs. Test standing, rotating the furniture and sitting again.

After exporting the original unseated decorations, run `python -B furniture/seating.py /path/to/furniture/client /path/to/empty-delta`. Apply the resulting six LOD files and four stool meshes at identical relative paths to copies of the client and shared server resources. Keep the original output as the input for later builds. The stool changes from 76 cm to 45 cm. It keeps its width, seat thickness, existing textures and triangle counts. The collision cylinder and bounds follow the new height. The other five models keep their existing geometry.

The six bindings already inherit the furniture object type. The seating pass changes no template names, object IDs, acquisition flow or CRC entries. It targets these fitted meshes only. The seat locations are experimental until checked on player characters of different heights.

## Tests and exclusions

Every `.apt` must point to a non-APT target through `APT /0000/NAME`. The skyline and rug use a final invisible detail level. Generate its redirect with `off_appearance()` in `furniture/native_forms.py` and check that the base resources include `appearance/no_render.iff`. A bare `NRND` form in an `.apt` caused a fatal error while a client loaded furniture. The regression test rejects this case, nested redirects and truncated data.

The native reader expects compound collision in `CMPT/0000/CPST/0000`. A bare `CPST` can produce an error at the following `FLOR` record even when the floor record exists. The offline binding test checks both failure cases using synthetic IFF data.

With your own matching exports, run `python -B furniture/native_forms.py` against the 17 detail files and 65 meshes under `furniture/client`. Run `python -B house/audit_native.py` with your local `house/manifest.json` asset hashes and matching house client and server trees. These checks target this export layout. They do not exercise a live scene.

Run `python -B test_bindings.py` here and the repository verifier from the parent module. Check five lots deducted and restored, the 8,000-item target, sign, terminal, public and private doors, all passages, windows, sloped terrain, visible detail transitions and packed building persistence in a separate test environment. These values are test targets. Asset checks alone do not confirm gameplay.

The original GLBs and study art, compiled resources, full tables, display and door donors, private test map, distribution, shop integration, database operations, overrides and server tools are omitted. This standalone module does not change the default content pack.

## Interior window clearance

The inset border shared a plane with the interior wall. The fitted exporter now brings its lip 25 mm into the room on all eleven openings, before it divides the triangles between rooms. The adjustment includes the matching ends of the side faces. It leaves glass, outer detailing and the independent distant silhouette in place.

- Regenerate all four levels from the fitted source. The expected differences are the five interior meshes at levels 0 through 2 and the exterior meshes at levels 0 and 1. The latter include faces that join the frame across the wall thickness.
- Run `python -I -B house/check_frames.py house/client/appearance/mesh` with Python 3.10 or newer. The readback checks all four edges of every frame at three levels, for 396 measurements. Use `--offset-mm 0` only on a previous export to reproduce the overlap.
- The triangle counts, glass shader, floor, collision, door and portal data should stay identical. No gameplay or registry change is needed. Retain matching geometry for both shared trees when packaging.
- Confirm the finish in game by looking along all four edges from the side, slowly walking backward and changing the viewing angle. Verify both the salon and side rooms. The offline checks do not exercise the game renderer.

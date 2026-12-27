# Local client and server dependency collector

Use this tool to find the files a feature references in **your own extracted game data or TRE archives**. It makes a new local review directory and a checksum report. It does not download content, modify your installations, compile resources, edit a registry or publish a patch. Keep the resulting files outside public source trees and distribution packages.

## Run

Use Python 3.10+ with the standard library. From the directory containing `pack` and `contents`, adapt this one-line example to your folders. On Windows you can use `py -3` in place of `python3`.

```sh
python3 -B pack/collect.py --manifest contents/robes.json --server data/server --server data/shared --client data/client --client data/custom.tre --client data/shared --out review/robes
```

Use the actual game root containing `object/` and its peers. If your assets are in multiple archives, list each archive individually. A directory root is searched for loose files only. No archive within a directory is automatically opened.

* Repeat `--server` and `--client` in highest to lowest search priority. **The first match wins.** Each side resolves independently. A shared archive or loose directory usually belongs on both lists.
* Repeat `--manifest` to combine features. Duplicate identical paths coalesce. Conflicting filename case across entries fails validation.
* Pick an unused output directory outside every input root. Its parent must already exist. Choose direct local paths with no `..` components. Avoid synced, linked, network or mounted remote folders. The tool rejects explicit UNC paths. It cannot determine whether your OS has mapped a disk to a remote share.
* The tool writes loose files under `server/` and `client/` as needed. Treat the whole output as local game data. Never mount it as a startup override without reviewing the contents.

Run `python3 -B pack/test.py` for synthetic tests. They exercise both archive encodings, lookup order, side isolation, merge exclusions, cycle detection, bounds, case collisions, link guards and exit codes. Real link creation tests can skip on systems that restrict it.

## Manifests

Use UTF-8 JSON and game-relative filenames. Here is the shape of a tiny manifest.

```json
{
  "server": ["object/tangible/example.iff"],
  "client": ["appearance/example.sat"],
  "shared": ["object/tangible/shared_example.iff"]
}
```

`shared` requests each exact filename **from both sides**. If your server and client have different shared resources, compare the hashes before using either. Missing files never fall back to a different side. No directories, globs, URL schemes, parent traversal or filesystem paths are accepted inside a manifest. Write forward slashes. Names are canonicalized to lowercase ASCII. The allowlists are at the top of [collect.py](collect.py).

[Robes](../contents/robes.json) includes nine server templates, nine matching shared templates, a trade helper and three original string tables for merge review. Remove the Elder pairs and their string table in a local copy if needed. See [robe integration](../robes/README.md) for the tables, strings, binding logic and appearance work.

[Rannik](../contents/rannik.json) requests the custom server NPC and existing shared human appearance template. Supply your own compiled NPC. Review [the trial requirements](../rannik/INTEGRATION.md) and build the opt-in Java source separately. The manifest supplies no native hook, site marker, staff tool or game settings.

## Read the result

The last file written is `report.json`. A staging directory without this file is incomplete. Each record stores a side, normalized path and the first source that requested it (`via`).

| Field | Meaning |
| --- | --- |
| `copied` | Byte size, SHA-256, winning root number starting at 1 and lower priority matches in `shadowed` |
| `missing` | Requested files absent from all roots on that side |
| `omitted` | Merge-only entries, non-explicit scripts and unsupported types. Review every entry. |
| `bytes` | Total local asset bytes, excluding the report |
| `resolved` | Every recognized dependency was found or explicitly designated for merging. This is a collection check only. |

Exit 0 means collection finished with no unresolved entries. A merge list may still require work. Exit 2 with a report means a file was missing or an unsupported dependency needs review. Correct the root order or manifest and choose a new output path for another run. Invalid CLI syntax also uses exit 2, without a report. Exit 1 means a path, archive or safety check failed. Discard any partial output.

## What still needs integration

The scanner follows visible game paths in binary chunks and null-terminated strings recursively. It deduplicates cycles. It skips scanning textures and class files. It never executes the data. Game paths embedded as hashes, generated names, relative basenames, scripts, compressed blocks or unknown resource families can escape detection. A recognized path can also be an optional dependency. Add missing concrete paths to your own manifest after checking the project's integration notes.

Global tables, strings, customization, registry and configuration resources are **merge-only**. The report records these when requested or detected. They are never copied into the output. Merge your own rows, bindings, strings and template registrations into current source data with your normal tools. Only explicit `script/*.class` server paths can select compiled classes. Prefer rebuilding reviewed code from source.

Support covers loose files and little-endian TRE v5 with stored or zlib-encoded tables, names and payloads. Unsupported compression fails closed. Archive names outside the allowlist are ignored. There is no automatic TOC resolution, encrypted archive support or raw extraction of entire archives. Bounds include 128 MiB per resource or index block, 20,000 requested paths per side and 4 GiB of staged assets.

Use stable input trees and an output parent you control. Existing links, junctions, multiply linked input files, ambiguous case and existing output targets are rejected. Do not run against directories other processes can modify during collection. Test in an isolated environment before considering any deployment.

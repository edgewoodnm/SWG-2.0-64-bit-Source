"""Stage selected Old Flurry materials for offline integration into a fresh folder."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
MODULES = ("items", "travel", "furniture", "vehicles", "weapons", "buildings", "robes")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def safe_path(root, name):
    require(re.fullmatch(r"[A-Za-z0-9_./-]+", name) and
            all(x not in ("", ".", "..") for x in name.split("/")), "Invalid path " + name)
    target = root / name
    require(target.resolve().is_relative_to(root), "Path escaped root")
    return target


def table_text(rows):
    require(rows, "Empty fragment")
    handle = io.StringIO()
    writer = csv.DictWriter(handle, fieldnames=list(rows[0]), dialect="excel-tab", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        require(row.keys() == rows[0].keys(), "Table fields differ")
        writer.writerow(row)
    return handle.getvalue().encode()


def assemble(selected):
    files, missing, additions, strings = {}, {}, {}, {}
    def add(name, data):
        require(re.fullmatch(r"[A-Za-z0-9_./-]+", name) and
                all(x not in ("", ".", "..") for x in name.split("/")), "Invalid output name")
        require(files.setdefault(name, data) == data, "Conflicting destination " + name)

    for project in selected:
        folder = ROOT / project
        manifest = read_json(ROOT / "contents" / (project + ".json"))
        missing[project] = {}
        art = folder / "geometry"
        bindings = read_json(art / "bindings.json") if project == "furniture" else {}
        meshes = read_json(art / "catalog.json") if project == "furniture" else {}
        for side, paths in manifest.items():
            for name in paths:
                if side == "client" and (name in bindings or name in meshes):
                    continue
                if name.startswith("script/") and name.endswith(".class"):
                    continue
                native = safe_path(ROOT / "native" / side, name)
                if native.is_file():
                    data = native.read_bytes()
                    require(data[:4] == b"FORM" and int.from_bytes(data[4:8], "big") == len(data)-8,
                            "Invalid native template " + name)
                    for dest in (("server", "client") if side == "shared" else (side,)):
                        add(dest + "/" + name, data)
                else:
                    missing[project].setdefault(side, []).append(name)
        if project == "furniture":
            for name, digest in bindings.items():
                entry = safe_path(art, name).read_bytes()
                require(hashlib.sha256(entry).hexdigest() == digest, "Bad binding " + name)
                add("client/" + name, entry)
            for name, spec in meshes.items():
                mesh = safe_path(art, name).read_bytes()
                require(hashlib.sha256(mesh).hexdigest() == spec["sha256"], "Bad mesh " + name)
                add("client/" + name, mesh)
        for path in folder.rglob("*.java"):
            if "script" not in path.parts or "tests" in path.parts:
                continue
            package = re.search(r"^package (script(?:\.[A-Za-z0-9_]+)*);", path.read_text(encoding="utf-8"), re.M)
            require(package, "Missing package in " + path.name)
            add("source/" + package[1].replace(".", "/") + "/" + path.name, path.read_bytes())
        if project in ("items", "travel", "furniture"):
            for entry in read_json(folder / "templates.json"):
                for side, key in (("server", "object"), ("shared", "shared")):
                    if side + "_source" in entry:
                        content = safe_path(folder, entry[side + "_source"]).read_bytes()
                        target = entry[key].removesuffix(".iff")
                        add(f"dsrc/sku.0/sys.{side}/compiled/game/{target}.tpf", content)
        if project in ("items", "travel", "furniture", "weapons"):
            for table, labels in read_json(folder / "strings.json").items():
                merged = strings.setdefault(table, {})
                for key, value in labels.items():
                    require(merged.setdefault(key, value) == value, "String collision " + key)
        if project in ("items", "travel", "furniture", "weapons"):
            rows = read_json((folder / "rows" if project == "weapons" else folder) / "master_item.json")
            for row in rows:
                require(row["name"] not in additions, "Duplicate item " + row["name"])
                additions[row["name"]] = row
        if project == "travel":
            add("merge/command-changes.json", (folder / "commands.json").read_bytes())
    if additions:
        add("merge/master_item.tsv", table_text(list(additions.values())))
    if strings:
        add("merge/strings.json", (json.dumps(strings, indent=2, ensure_ascii=False) + "\n").encode())
    for side in ("server", "client"):
        registered = sorted(name[len(side)+1:] for name in files if name.startswith(side + "/object/"))
        add("merge/" + side + "-templates.txt", "".join(x + "\n" for x in registered).encode())
    add("external-roots.json", (json.dumps(missing, indent=2) + "\n").encode())
    return files


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--only", choices=MODULES, action="append", help="Repeat for more modules")
    cli.add_argument("--out", type=Path, help="New directory. Without this option only validate.")
    cli.add_argument("--classpath", help="Optional local script API classpath to compile with JDK 11+")
    args = cli.parse_args()
    files = assemble(args.only or MODULES)
    print("Staged in memory", len(files), "files including", sum(n.endswith(".java") for n in files),
          "Java sources. External roots and manual merges still require review.")
    if args.out is None:
        require(not args.classpath, "Compilation requires --out")
        return
    out = args.out.resolve()
    require(not ROOT.is_relative_to(out) and not out.is_relative_to(ROOT),
            "Select an output outside this source directory")
    out.mkdir(exist_ok=False)
    for name, data in files.items():
        path = safe_path(out, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as dest:
            dest.write(data)
    if args.classpath:
        sources = sorted((out / "source").rglob("*.java"))
        if sources:
            subprocess.run(["javac", "--release", "11", "-proc:none", "-implicit:none", "-encoding", "UTF-8",
                            "-classpath", args.classpath, "-d", str(out / "server"), *map(str, sources)], check=True)
    print("Review external-roots.json, merge/ and each module guide before integration.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))

"""Verify package integrity and cross-check the published material without a server."""
from pathlib import Path
import hashlib
import json
import re
import sys
import importlib.util

root = Path(__file__).resolve().parent


def load_module(key, path):
    spec = importlib.util.spec_from_file_location(key, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[key] = module
    spec.loader.exec_module(module)
    return module


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def main():
    hashes = (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    seen = set()
    for line in hashes:
        digest, name = line.split("  ", 1)
        f = (root / name).resolve()
        check(f.is_relative_to(root) and f.is_file(), "Missing or unsafe path " + name)
        check(name.casefold() not in seen, "Duplicate entry " + name)
        seen.add(name.casefold())
        check(hashlib.sha256(f.read_bytes()).hexdigest() == digest, "Changed file " + name)
    stage = load_module("old_flurry_stage", root / "stage.py")
    collector = load_module("old_flurry_collect", root / "pack/collect.py")
    collector.seeds(sorted((root / "contents").glob("*.json")))
    output = stage.assemble(stage.MODULES)
    for f in (root / "native").rglob("*.iff"):
        n = f.relative_to(root / "native" / f.relative_to(root / "native").parts[0]).as_posix()
        check(output["server/" + n] == f.read_bytes(), "Server mismatch " + n)
        if f.is_relative_to(root / "native/shared"):
            check(output["client/" + n] == f.read_bytes(), "Client mismatch " + n)
    for folder in ("travel", "items", "furniture"):
        base = root / folder
        for row in json.loads((base / "templates.json").read_text()):
            if "server_source" in row:
                src = (base / row["server_source"]).read_text()
                check(re.search(r'sharedTemplate\s*=\s*"' + re.escape(row["shared"]) + '"', src),
                      "Incorrect shared binding " + row["object"])
    print(f"Verified {len(hashes)} files, source mappings and native templates.")
    print("Check external roots, source integration and game behavior separately.")


if __name__ == "__main__":
    main()

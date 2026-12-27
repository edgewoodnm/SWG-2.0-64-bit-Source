"""Collect a small, local-only game overlay from exact filenames and visible references."""
import argparse
from collections import deque
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import zlib

SIDES = ("server", "client")
MAX_RESOURCE = 128 * 1024 * 1024
MAX_FILES = 20000
MAX_TOTAL = 4 * 1024**3
FOLDERS = set("""
object appearance shader texture palette clientdata client_effect abstract footprint
effect particle collision terrain sound animation customization datatables string
misc script environment ui sky portal slot config
""".split())
EXTENSIONS = set("""
iff sat msh mgn lod lmg cmp flr pob apt skt ans ash ltn sht eft dds pal cdf prt
sfx snd cef clst trt trn sgn pfx aat lat lpm lodm sck mpt pto mls
""".split())
MERGE = {"misc", "datatables", "string", "customization", "config", "slot", "ui"}
PROTECTED = {"cfg", "ini", "tab", "csv", "stf", "tre", "toc", "xml", "json", "txt"}
RESERVED = re.compile(r"(con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\.|$)", re.I)
PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,199}")
# Restrict matching to named game roots. Never resolve arbitrary filesystem text.
REFERENCE = re.compile(
    rb"(?<![./\\:])(?:" + b"|".join(name.encode() for name in sorted(FOLDERS)) +
    rb")[/\\][a-z0-9_.+\\/-]{1,500}\.[a-z0-9]{2,8}(?=[\x00\"'\s]|$)", re.I)


def game_path(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 512:
        raise ValueError("Expected a short asset name")
    parts = value.split("/")
    if len(parts) < 2 or parts[0].lower() not in FOLDERS or "." not in parts[-1]:
        raise ValueError("Expected an exact game-relative filename under a supported folder")
    for part in parts:
        if not PART.fullmatch(part) or part.endswith(".") or RESERVED.match(part):
            raise ValueError("Unsafe or ambiguous game path")
    return value.lower()


def restriction(name, side, explicit):
    folder = name.partition("/")[0]
    extension = name.rsplit(".", 1)[1]
    leaf = name.rpartition("/")[2]
    if folder in MERGE or extension in PROTECTED or "registry" in leaf or "crc_string_table" in leaf:
        return "merge"
    if folder == "script":
        return None if side == "server" and explicit and extension == "class" else "script-review"
    if extension not in EXTENSIONS:
        return "unknown-type"
    return None


def plain(path, missing=False):
    """Reject links and Windows reparse points before opening any existing component."""
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        if missing:
            return False
        raise
    if stat.S_ISLNK(metadata.st_mode) or getattr(metadata, "st_file_attributes", 0) & 0x400:
        raise ValueError("Symlink or junction in path")
    if not (stat.S_ISDIR(metadata.st_mode) or stat.S_ISREG(metadata.st_mode)):
        raise ValueError("Expected a directory or regular file")
    if stat.S_ISREG(metadata.st_mode) and metadata.st_nlink > 1:
        raise ValueError("Multiple hard links to input")
    return True


def host_path(path, new=False):
    if str(path).startswith(("//", "\\\\")) or ".." in path.parts:
        raise ValueError("Use a direct local path with no parent traversal")
    path = path.absolute()
    if path.drive.startswith("\\\\"):
        raise ValueError("Network paths are unsupported")
    for directory in reversed(path.parents):
        plain(directory)
    if plain(path, missing=new) and new:
        raise FileExistsError("Output must be a new directory")
    return path


def bounded(stream, size, codec=0, packed_size=0):
    if max(size, packed_size) > MAX_RESOURCE or codec not in (0, 2):
        raise ValueError("Resource exceeds size limit or uses an unsupported codec")
    stored = packed_size if codec else size
    data = stream.read(stored)
    if len(data) != stored:
        raise ValueError("Short archive read")
    if codec:
        inflater = zlib.decompressobj()
        data = inflater.decompress(data, size + 1)
        if not inflater.eof or inflater.unused_data or len(data) != size:
            raise ValueError("Invalid compressed resource")
    return data


def tre_index(path):
    """Little-endian TRE v5. Only index safe paths and never extract the whole tree."""
    index = {}
    with path.open("rb") as stream:
        header = stream.read(36)
        if header[:8] != b"EERT5000" or len(header) != 36:
            raise ValueError("Only TRE v5 is supported")
        count, offset, tc, tl, nc, nl, names_size = struct.unpack_from("<7I", header, 8)
        if offset < 36 or count > 1000000:
            raise ValueError("Invalid TRE header")
        stream.seek(offset)
        table = bounded(stream, 24 * count, tc, tl)
        names = bounded(stream, names_size, nc, nl)
        for _, size, pos, codec, packed, start in struct.iter_unpack("<6I", table):
            end = names.find(b"\0", start, start + 513)
            if end < 0:
                continue
            try:
                name = game_path(names[start:end].decode("ascii").replace("\\", "/"))
            except ValueError:
                continue
            if name in index:
                raise ValueError("Duplicate TRE member " + name)
            if pos < 36 or pos + (packed if codec else size) > offset:
                raise ValueError("Invalid TRE member bounds")
            index[name] = (pos, size, codec, packed)
    return index


class Root:
    def __init__(self, path):
        self.path = host_path(path)
        self.index = None
        self.listings = {}
        if self.path.is_file():
            if self.path.suffix.lower() != ".tre":
                raise ValueError("Expected an extracted directory or TRE")
            self.index = tre_index(self.path)

    def locate(self, name):
        if self.index is not None:
            return self.index.get(name)
        path = self.path
        for component in name.split("/"):
            plain(path)
            if not path.is_dir():
                raise ValueError("A parent component is a file")
            if path not in self.listings:
                names = {}
                for filename in os.listdir(path):
                    folded = filename.casefold()
                    names[folded] = None if folded in names else filename
                self.listings[path] = names
            names = self.listings[path]
            if component not in names:
                return None
            if names[component] is None:
                raise ValueError("Ambiguous case in " + name)
            path /= names[component]
        plain(path)
        if not path.is_file():
            raise ValueError("Manifest or dependency named a directory")
        return path

    def read(self, entry):
        if self.index is not None:
            plain(self.path)
            with self.path.open("rb") as archive:
                offset, length, codec, stored = entry
                archive.seek(offset)
                return bounded(archive, length, codec, stored)
        plain(entry)
        with entry.open("rb") as stream:
            return bounded(stream, os.fstat(stream.fileno()).st_size)


def unique_keys(entries):
    result = {}
    for key, value in entries:
        if key in result:
            raise ValueError("Duplicate manifest key")
        result[key] = value
    return result


def seeds(manifests):
    result = {side: {} for side in SIDES}
    for source in manifests:
        path = host_path(source)
        if not path.is_file() or path.stat().st_size > 1024**2:
            raise ValueError("Expected a manifest file of at most one MiB")
        obj = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        if not isinstance(obj, dict) or set(obj).difference((*SIDES, "shared")):
            raise ValueError("Only server, client and shared manifest fields are accepted")
        for section, names in obj.items():
            if not isinstance(names, list):
                raise ValueError("Manifest sections must contain arrays")
            for name in names:
                checked = game_path(name)
                for side in SIDES if section == "shared" else [section]:
                    if result[side].setdefault(checked, name) != name:
                        raise ValueError("Conflicting filename case across manifest entries")
                    if len(result[side]) > MAX_FILES:
                        raise ValueError("Too many manifest entries")
    if not any(result.values()):
        raise ValueError("Empty manifest")
    return {side: set(names) for side, names in result.items()}


def references(data):
    found = set()
    for match in REFERENCE.finditer(data):
        found.add(game_path(match.group().decode("ascii").replace("\\", "/")))
        if len(found) > MAX_FILES:
            raise ValueError("Too many dependencies")
    return sorted(found)


def write_file(out, relative, content):
    if relative != "report.json":
        side, _, name = relative.partition("/")
        if side not in SIDES or game_path(name) != name:
            raise ValueError("Invalid output name")
    here = out
    plain(here)
    for name in relative.split("/")[:-1]:
        here /= name
        if not plain(here, missing=True):
            here.mkdir()
        if not here.is_dir():
            raise ValueError("Output path collision")
    target = out / relative
    if plain(target, missing=True):
        raise FileExistsError("Refusing overwrite")
    with target.open("xb") as stream:
        stream.write(content)


def collect(manifests, server, client, out):
    files = seeds(manifests)
    out = host_path(out, new=True)
    roots = {"server": [Root(p) for p in server], "client": [Root(p) for p in client]}
    for side in SIDES:
        if files[side] and not roots[side]:
            raise ValueError("No input root for " + side)
        if any(out.is_relative_to(root.path) for root in roots[side]):
            raise ValueError("Choose an output outside your game roots")
    out.mkdir()
    report = {"copied": [], "missing": [], "omitted": [], "bytes": 0}
    for side in SIDES:
        pending = deque(sorted(files[side]))
        origin = dict.fromkeys(pending, "manifest")
        while pending:
            if len(origin) > MAX_FILES:
                raise ValueError("Dependency limit exceeded")
            name = pending.popleft()
            record = {"side": side, "path": name, "via": origin[name]}
            reason = restriction(name, side, name in files[side])
            if reason:
                report["omitted"].append(dict(record, reason=reason))
                continue
            hits = []
            for number, root in enumerate(roots[side], 1):
                match = root.locate(name)
                if match is not None:
                    hits.append((number, match))
            if not hits:
                report["missing"].append(record)
                continue
            number, entry = hits[0]
            data = roots[side][number - 1].read(entry)
            if not data:
                raise ValueError("Empty resource or archive deletion marker at " + name)
            report["bytes"] += len(data)
            if report["bytes"] > MAX_TOTAL:
                raise ValueError("Total staging size limit exceeded")
            links = [] if name.endswith((".dds", ".class")) else references(data)
            for link in links:
                if link not in origin:
                    origin[link] = name
                    pending.append(link)
            write_file(out, side + "/" + name, data)
            report["copied"].append(dict(record, root=number, shadowed=[n for n, _ in hits[1:]],
                                         size=len(data), sha256=hashlib.sha256(data).hexdigest()))
    report["resolved"] = not report["missing"] and all(
        entry["reason"] == "merge" for entry in report["omitted"])
    write_file(out, "report.json", (json.dumps(report, indent=2) + "\n").encode())
    return report


def main():
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--manifest", action="append", required=True, type=Path)
    for side in SIDES:
        options.add_argument("--" + side, action="append", default=[], type=Path)
    options.add_argument("--out", required=True, type=Path)
    args = options.parse_args()
    try:
        report = collect(args.manifest, args.server, args.client, args.out)
    except (OSError, ValueError, zlib.error, struct.error) as problem:
        print(f"Stopped. Discard any partial staging directory. {problem}", file=sys.stderr)
        return 1
    print(f"Copied {len(report['copied'])}, missing {len(report['missing'])}, "
          f"omitted for review {len(report['omitted'])}. Check report.json.")
    return 0 if report["resolved"] else 2


if __name__ == "__main__":
    sys.exit(main())

"""Build two Java source deltas for the residence. Never write to the source tree."""
from hashlib import sha256
from pathlib import Path
import re


HOUSE = b"object/building/player/player_house_of_republic_residence.iff"
LIBRARY = "script/library/player_structure.java"
TERMINAL = "script/terminal/terminal_structure.java"
_FIXED = b'"' + HOUSE + b'".equals(getTemplateName(structure))'
_EXTRA = b"hasObjVar(structure, player_structure.OBJVAR_STRUCTURE_STORAGE_INCREASE)"

# Hash just the five reviewed methods in SWG-Source/dsrc f3f61875ba44, LF-normalized.
# A changed method requires review, even if its old 'if' line still exists.
_METHODS = {
    LIBRARY: (
        ("incrementStorageAmount", b"isIdValid(structure) && increaseAmount > 0",
         "44e0e892d57262016e841653666aef4f7e2f0569448d3d36f922c16a9629c1cb"),
        ("decrementStorageAmount", b"isIdValid(structure) && isIdValid(terminal)",
         "53bcfc42ae4e1af376b43e7246c9157170128678bfc94c180a73e99651ea7fb2"),
    ),
    TERMINAL: (
        ("OnObjectMenuRequest", _EXTRA,
         "bf9bbd85b5b86ee477eec6c59bef08ad2eb8cdea83339bffee8e57c3e346a7d2"),
        ("OnObjectMenuSelect", b"!" + _EXTRA,
         "93ed71a5c4db7b9d4b0b4753399ab32ca607831066461789ca612ba9cd27dbab"),
        ("handleStorageRedeedChoice", _EXTRA,
         "3323e11a2a8d9a1d47da5adb8c7520c8f14cbbc23b38e4d3faf221afaa497510"),
    ),
}


def _guard(source: bytes, name: str, condition: bytes, digest: str) -> bytes:
    pattern = (rb"^    public (?:static boolean |int )" + name.encode("ascii") +
               rb"\([^\n]+\n    \{\r?\n.*?^    \}(?=\r?$)")
    matches = list(re.finditer(pattern, source, re.MULTILINE | re.DOTALL))
    if len(matches) != 1:
        raise ValueError(f"Expected one stock method named {name}")
    method = matches[0].group()
    old = b"if (" + condition + b")"
    # The menu selection branch returns early on failure. The other branches
    # allow the action on success. Preserve stock validity checks on the left.
    op = b" || " if name == "OnObjectMenuSelect" else b" && !"
    new = b"if (" + condition + op + _FIXED + b")"
    original = method.replace(new, old)
    if original.count(old) != 1 or sha256(original.replace(b"\r\n", b"\n")).hexdigest() != digest:
        raise ValueError(f"Unrecognized {name} implementation. Review the storage checks.")
    start, end = matches[0].span()
    return source[:start] + original.replace(old, new) + source[end:]


def patch_storage(server: Path) -> dict[str, bytes]:
    """Read sys.server/compiled/game. Return complete, guarded sources by relative path."""
    sources = {name: (server / name).read_bytes() for name in _METHODS}
    if sources[LIBRARY].count(b'OBJVAR_STRUCTURE_STORAGE_INCREASE = "structureChange.storageIncrease"') != 1:
        raise ValueError("Stock storage increase key is missing or ambiguous")
    if sources[TERMINAL].count(_EXTRA) != 3:
        raise ValueError("Unexpected number of terminal storage checks")
    for path, methods in _METHODS.items():
        for method in methods:
            sources[path] = _guard(sources[path], *method)
        if sources[path].count(HOUSE) != len(methods):
            raise ValueError(f"Conflicting residence storage edits in {path}")
    return sources

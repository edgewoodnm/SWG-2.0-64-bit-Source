"""Merge the seven AI browser commands into a supplied set of effective client files.

Requires ai_icon, the sibling rows/ai_rows module and Pillow. No archive, client
installation, player profile or network is accessed here.
"""
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rows"))
import ai_rows
import ai_icon

TABLE = "datatables/command/command_table.iff"
SKILL = "ui/ui_skill.inc"
STYLES = "ui/ui_styles.inc"
TAB = "string/en/ui_command.stf"
NAMES = "string/en/cmd_n.stf"
HELP = "string/en/cmd_d.stf"
INPUTS = frozenset((TABLE, SKILL, STYLES, TAB, NAMES, HELP))
LABELS = {
    "aiInvite": ("Invite Rannik", "Invite Rannik to your group. No target is needed."),
    "aiFollow": ("Follow", "Have Rannik follow the group leader at 4 meters."),
    "aiGuard": ("Guard", "Keep Rannik close to the group leader at 2.5 meters. This does not start an attack."),
    "aiHoldFire": ("Hold Fire", "Stop Rannik's attacks while he keeps following the group leader."),
    "aiStatus": ("Status", "Check Rannik's current status."),
    "aiDismiss": ("Dismiss", "Release Rannik from your group."),
    "aiRecall": ("Warp to Me", "Recall Rannik to a clear spot beside you outdoors on Tatooine. You must lead his group and he must be on foot. You may be in a parked vehicle. Both must be out of combat. Cooldown is 15 seconds."),
}
SOURCES = {key: "ui_of_" + key.lower() for key in LABELS}
TEXTURES = frozenset("texture/" + source + ".dds" for source in SOURCES.values())
STRINGS = {
    TAB: {"command_tab_ai": "AI"},
    NAMES: {name.lower(): label for name, (label, _) in LABELS.items()},
    HELP: {name.lower(): help_text for name, (_, help_text) in LABELS.items()},
}


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def append_strings(raw, additions):
    """Preserve existing localized string bytes, IDs, CRCs and key order."""
    magic, version, next_id, count = struct.unpack_from("<IBII", raw)
    _require((magic, version) == (0xabcd, 1), "Unrecognized STF header")
    pos = 13
    ids, key_ids, keys = set(), set(), set()
    for _ in range(count):
        i, _, length = struct.unpack_from("<III", raw, pos)
        pos += 12 + length * 2
        _require(pos <= len(raw) and i not in ids, "Invalid STF string record")
        ids.add(i)
    boundary = pos
    for _ in range(count):
        i, length = struct.unpack_from("<II", raw, pos)
        key = raw[pos+8:pos+8+length].decode("latin1").lower()
        pos += 8 + length
        _require(i not in key_ids and key not in keys, "Duplicate STF key or ID")
        key_ids.add(i)
        keys.add(key)
    _require(ids == key_ids and pos == len(raw), "Inconsistent STF keys")
    next_id = max(next_id, max(ids, default=0) + 1)
    values, names = bytearray(), bytearray()
    for name, value in additions.items():
        _require(name.lower() not in keys, "Existing localization for " + name)
        keys.add(name.lower())
        key, data = name.encode("ascii"), value.encode("utf-16le")
        values.extend(struct.pack("<III", next_id, 0xffffffff, len(data)//2) + data)
        names.extend(struct.pack("<II", next_id, len(key)) + key)
        next_id += 1
    header = struct.pack("<IBII", magic, version, next_id, count + len(additions))
    return header + raw[13:boundary] + values + raw[boundary:] + names


def add_tab(raw):
    """Duplicate the Other data record next to its original, reusing its page."""
    _require(b"command_tab_ai" not in raw.lower(), "AI tab already exists")
    tabs = [m for m in re.finditer(rb"<DataSource\b[^>]*>.*?</DataSource>", raw, re.S)
            if b"Name='TabData'" in m[0] and b"command_tab_other" in m[0]]
    _require(len(tabs) == 1, "Need a unique command browser TabData")
    tab = tabs[0]
    other = [m for m in re.finditer(rb"(?m)^[ \t]*<Data\b[^>]*?/>", tab[0])
             if b"Name='@ui_command:command_tab_other'" in m[0]]
    _require(len(other) == 1, "Need a unique Other tab")
    block = other[0][0]
    _require(block.count(b"@ui_command:command_tab_other") == 2 and
             b"Target='comp.target.page'" in block, "Review the Other tab layout")
    pos = tab.start() + other[0].end()
    newline = b"\r\n" if raw[pos:].startswith(b"\r\n") else b"\n"
    added = block.replace(b"command_tab_other", b"command_tab_ai")
    return raw[:pos] + newline + added + raw[pos:]


def add_styles(raw):
    """Insert into the ground command namespace only. Space has its own namespace."""
    stack, matches = [], []
    for tag in re.finditer(rb"</?Namespace\b[^>]*>", raw, re.I):
        if tag[0].startswith(b"</"):
            _require(stack, "Unbalanced UI namespaces")
            stack.pop()
        elif not tag[0].endswith(b"/>"):
            key = re.search(rb"\bName='([^']+)'", tag[0], re.I)
            stack.append(key[1].lower() if key else None)
            if stack == [b"styles", b"icon", b"command"]:
                matches.append(tag.end())
    _require(not stack and len(matches) == 1, "Need a unique ground command namespace")
    pos = matches[0]
    low = raw.lower()
    newline = b"\r\n" if raw[pos:].startswith(b"\r\n") else b"\n"
    added = bytearray()
    for name, source in SOURCES.items():
        key = name.lower()
        _require(key.encode("ascii") not in low, "Conflicting UI icon for " + name)
        style = f"<ImageStyle Name='{key}' Source='{source}' SourceRect='0,0,64,64'/>"
        added.extend(newline + b"\t\t\t\t" + style.encode("ascii"))
    return raw[:pos] + added + raw[pos:]


def patch(original):
    """Return just the six modified client files and seven new textures."""
    _require(tuple(LABELS) == tuple(ai_icon.ACCENTS) == tuple(ai_rows.COMMANDS),
             "Command set, icons and labels must agree")
    _require(INPUTS <= original.keys() and not TEXTURES.intersection(original),
             "Missing effective inputs or icon path collision")
    result = {TABLE: ai_rows.patch(original[TABLE]), SKILL: add_tab(original[SKILL]),
              STYLES: add_styles(original[STYLES])}
    for path, additions in STRINGS.items():
        result[path] = append_strings(original[path], additions)
    for name, source in SOURCES.items():
        result["texture/" + source + ".dds"] = ai_icon.encode(ai_icon.draw(name))
    return result

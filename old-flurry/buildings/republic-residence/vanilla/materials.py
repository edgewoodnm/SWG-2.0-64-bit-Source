"""Generate original one-texture SSHT bindings. Effects come from the local client."""
import re
from struct import pack


def _chunk(tag: bytes, body: bytes) -> bytes:
    return tag + pack(">I", len(body)) + body


def _form(tag: bytes, *children: bytes) -> bytes:
    return _chunk(b"FORM", tag + b"".join(children))


def shader(texture: str, glow: bool) -> bytes:
    """Bind a residence DDS to MAIN on UV set zero, with optional soft emission."""
    if len(texture) > 255 or not re.fullmatch(r"texture/of_republic_[a-z0-9_]+\.dds", texture):
        raise ValueError("Expected one local Republic DDS path")
    if not isinstance(glow, bool):
        raise TypeError("glow must be a boolean")

    # StaticShaderTemplate reads binding tags as little-endian uint32 values.
    main = b"MAIN"[::-1]
    # Material reads four ARGB vectors followed by specular power.
    emission = 0.08 if glow else 0.0
    colors = pack("<17f", 1, .92, .92, .92, 1, 1, 1, 1,
                  1, emission, emission, emission, 1, .09, .09, .09, 14)
    material = _form(b"MATS", _form(b"0000", _chunk(b"TAG ", main), _chunk(b"MATL", colors)))

    # TXM version 1: real texture, wrap U/V/W, linear mip/min/mag filters.
    data = _chunk(b"DATA", main + bytes((0, 0, 0, 0, 2, 2, 2)))
    name = _chunk(b"NAME", texture.encode("ascii") + b"\0")
    maps = _form(b"TXMS", _form(b"TXM ", _form(b"0001", data, name)))
    uv = _form(b"TCSS", _chunk(b"0000", main + b"\0"))
    effect = b"effect/a_simple.eft"
    factors = b""
    if glow:
        effect = b"effect/a_alpha_emis_full_bloom_soft.eft"
        bloom = b"BLUM"[::-1] + pack("<I", 0xFF787878)
        soft = b"SOFT"[::-1] + pack("<I", 0xFF404040)
        factors = _form(b"TFNS", _chunk(b"0000", bloom + soft))
    return _form(b"SSHT", _form(b"0000", material, maps, uv, factors, _chunk(b"NAME", effect + b"\0")))

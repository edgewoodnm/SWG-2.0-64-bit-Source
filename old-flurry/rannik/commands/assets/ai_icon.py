"""Original companion command glyphs. Render with Pillow at 8x for the toolbar."""
import io
import struct

from PIL import Image, ImageDraw


ACCENTS = {
    "aiInvite": "#67f2b5", "aiFollow": "#65d9ff", "aiGuard": "#8baaff",
    "aiHoldFire": "#ff605a", "aiStatus": "#ffd879", "aiDismiss": "#ff9257",
    "aiRecall": "#ce91ff", "aiAttack": "#ff5740",
}


def draw(command):
    scale = 8
    image = Image.new("RGBA", (64 * scale, 64 * scale))
    p = ImageDraw.Draw(image)
    color, light, dark = ACCENTS[command], "#f2fbff", "#07101d"

    def coords(points):
        return tuple(round(n * scale) for n in points)

    def polygon(points, fill):
        p.polygon(coords(points), fill=fill)

    def line(points, fill, width=4):
        p.line(coords(points), fill=fill, width=round(width * scale), joint="curve")

    def circle(x, y, r, fill):
        p.ellipse(coords((x-r, y-r, x+r, y+r)), fill=fill)

    # Shared brushed frame and paired signal lamps, readable even at 32 px.
    p.rounded_rectangle(coords((1, 1, 63, 63)), radius=9*scale, fill=dark)
    p.rounded_rectangle(coords((3, 3, 61, 61)), radius=7*scale, fill="#122234",
                        outline=color, width=scale)
    polygon((6, 13, 13, 6, 55, 6, 59, 10, 59, 22, 6, 43), "#1c3349")
    line((11, 6, 22, 6), color, 2)
    line((42, 58, 53, 58), color, 2)
    if command == "aiInvite":
        circle(24, 23, 9, light)
        polygon((9, 46, 11, 38, 18, 34, 30, 34, 37, 38, 39, 46), light)
        circle(44, 38, 14, dark)
        line((34, 38, 54, 38), color, 6)
        line((44, 28, 44, 48), color, 6)
    elif command == "aiFollow":
        for start, tint in ((11, light), (30, color)):
            polygon((start, 13, start+10, 13, start+24, 32, start+10, 51,
                     start, 51, start+14, 32), tint)
    elif command == "aiGuard":
        polygon((32, 9, 52, 16, 50, 35, 44, 45, 32, 54, 20, 45, 14, 35, 12, 16), light)
        polygon((32, 14, 47, 19, 45, 34, 40, 42, 32, 48, 24, 42, 19, 34, 17, 19), dark)
        polygon((32, 17, 44, 21, 42, 33, 38, 40, 32, 44), color)
        line((22, 23, 28, 21), color, 3)
    elif command == "aiHoldFire":
        circle(32, 32, 22, color)
        circle(32, 32, 16.5, dark)
        for x, y, u, v in ((21, 32, 27, 32), (37, 32, 43, 32),
                            (32, 21, 32, 27), (32, 37, 32, 43)):
            line((x, y, u, v), light, 4)
        line((18, 18, 46, 46), color, 6)
    elif command == "aiStatus":
        # Rounded readout with a pulse that extends to each edge.
        p.rounded_rectangle(coords((13, 14, 51, 49)), radius=5*scale,
                            fill=dark, outline=light, width=3*scale)
        line((9, 32, 55, 32), dark, 13)
        line((9, 33, 23, 33, 28, 22, 36, 42, 41, 31, 55, 31), color, 4.5)
    elif command == "aiDismiss":
        line((36, 47, 36, 51, 14, 51, 14, 13, 36, 13, 36, 17), light, 5)
        polygon((23, 29, 40, 29, 40, 19, 55, 32, 40, 45, 40, 35, 23, 35), color)
    elif command == "aiRecall":
        p.ellipse(coords((10, 36, 54, 54)), fill=dark, outline=color, width=4*scale)
        for x in (16, 48):
            line((x, 14, x, 31), color, 3)
        circle(32, 17, 6, light)
        polygon((22, 35, 23, 28, 27, 25, 37, 25, 41, 28, 42, 35,
                 37, 35, 36, 45, 28, 45, 27, 35), dark)
        polygon((23, 34, 24, 28, 27, 25, 37, 25, 40, 28, 41, 34,
                 36, 34, 35, 44, 29, 44, 28, 34), light)
    elif command == "aiAttack":
        # A clean, open firing reticle distinguishes this from the slashed Hold Fire.
        circle(32, 32, 20, light)
        circle(32, 32, 16, dark)
        for axis in ((8, 32, 21, 32), (43, 32, 56, 32),
                     (32, 8, 32, 21), (32, 43, 32, 56)):
            line(axis, dark, 9)
            line(axis, color, 5)
        polygon((32, 23, 41, 32, 32, 41, 23, 32), color)
        circle(32, 32, 3, light)
    return image.resize((64, 64), Image.Resampling.LANCZOS)


def encode(image):
    """Single-surface BGRA8 DDS, no mipmaps. Match a 64px command style exactly."""
    if image.size != (64, 64) or image.mode != "RGBA":
        raise ValueError("Expected a 64 x 64 RGBA icon")
    header = struct.pack("<4s31I", b"DDS ", 124, 0x100f, 64, 64, 256, 0, 0,
                         *([0] * 11), 32, 0x41, 0, 32, 0xff0000, 0xff00, 0xff,
                         0xff000000, 0x1000, 0, 0, 0, 0)
    data = header + image.tobytes("raw", "BGRA")
    with Image.open(io.BytesIO(data)) as decoded:
        if decoded.size != image.size or decoded.convert("RGBA").tobytes() != image.tobytes():
            raise ValueError("DDS round-trip mismatch")
    return data


def preview():
    """Show the same artwork at command browser and typical toolbar sizes."""
    frame = Image.new("RGB", (len(ACCENTS) * 80, 128), "#080f1b")
    for n, name in enumerate(ACCENTS):
        tile = draw(name)
        mini = tile.resize((32, 32), Image.Resampling.LANCZOS)
        frame.paste(tile, (8+n*80, 8), tile)
        frame.paste(mini, (24+n*80, 84), mini)
    return frame

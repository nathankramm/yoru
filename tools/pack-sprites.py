#!/usr/bin/env python3
"""Pack the drawings in art/ into yoru.py.

    python3 tools/pack-sprites.py            # rewrite the SHEETS block
    python3 tools/pack-sprites.py --check    # exit 1 if yoru.py is out of date

yoru.py is one file and stays one file, so the frames travel inside it. This
is the only thing that writes them: change a PNG or a fix below and run it.
Needs Pillow; yoru.py itself does not.

What it does to a frame, in order: cut it out of its sheet, lay the locked
rows over it, apply the hand fixes, and mark the eye, which is drawn live.
"""
import base64
import os
import re
import sys
import textwrap
import zlib

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ART, YORU = os.path.join(ROOT, "art"), os.path.join(ROOT, "yoru.py")
CLEAR = "-"


def load(name):
    im = Image.open(os.path.join(ART, name)).convert("RGBA")
    px = im.load()
    return im.width, im.height, {(x, y): "%02x%02x%02x" % px[x, y][:3]
                                 for x in range(im.width) for y in range(im.height)
                                 if px[x, y][3] > 127}


def sheet(name, w, h):
    """Every frame of a sheet, left to right and top to bottom, as maps."""
    tw, th, pts = load(name)
    return [{(x - cx, y - cy): c for (x, y), c in pts.items()
             if cx <= x < cx + w and cy <= y < cy + h}
            for cy in range(0, th, h) for cx in range(0, tw, w)]


# ------------------------------------------------------------------ stag ----
# The sheets are 64x80 with the hooves on row 67. The canvas he is drawn on is
# the box from (7, 22), which puts the standing frame at its corner and the
# hooves on the last row, with room in front of the muzzle for his breath.
STAG_BOX, STAG = (7, 22), (52, 46)
COAT, SHADE, TAIL = "a55b2d", "7f4222", "7f4222"
LIGHT = ("cda076", "ac7a53")
DARK = ("170402", "050101", "38150a", "000000")
# The eye, two dark pixels with a light lid over them, found by eye in every
# frame: the front one carries the glint. Canvas coordinates. Level in all of
# them but the low head of the graze, where it is a diagonal.
STAG_EYE = {name: ((x, y), (x + 1, y)) for name, x, y in (
    ("stand", 34, 16), ("walk1", 34, 16), ("walk2", 34, 16), ("walk3", 34, 17), ("walk4", 34, 17),
    ("walk5", 34, 17), ("walk6", 34, 16), ("walk7", 34, 16), ("walk8", 34, 17),
    ("trot1", 35, 17), ("trot2", 36, 18), ("trot3", 36, 18), ("trot4", 36, 18),
    ("trot5", 36, 18), ("trot6", 36, 17), ("trot7", 35, 16), ("trot8", 36, 16),
    ("graze1", 37, 21), ("graze2", 37, 28),
    ("lie1", 36, 20), ("lie2", 37, 27), ("lie3", 36, 31), ("lie4", 35, 29), ("lie5", 34, 28),
    ("roar1", 35, 15), ("roar2", 36, 14), ("roar3", 35, 13))}
STAG_EYE.update(graze3=((36, 35), (37, 36)), graze4=((35, 38), (36, 39)), graze5=((35, 39), (36, 40)))
# A bright speck no leg should have. Sheet coordinates.
TROT_SPECKS = {2: [(15, 59), (19, 61)], 3: [(26, 60), (11, 63)], 4: [(38, 60)], 6: [(36, 59)]}


def stag():
    _, _, stand = load("stag/stand.png")

    def cut(frame):
        bx, by = STAG_BOX
        out = {(x - bx, y - by): c for (x, y), c in frame.items()}
        assert all(0 <= x < STAG[0] and 0 <= y < STAG[1] for x, y in out), "outside the canvas"
        return out

    def dull(frame, x_max, y0, y1):
        """A light point at the rump reads as a raised white flag, and a red
        deer has none. Keep the tail, take the light off it."""
        for (x, y), c in list(frame.items()):
            if x <= x_max and y0 <= y <= y1 and c in LIGHT:
                frame[x, y] = TAIL

    out = {"stand": stand}
    for name, src, count in (("walk", "walk", 8), ("trot", "trot", 8), ("graze", "graze", 5),
                             ("lie", "liedown", 5), ("roar", "roar", 8)):
        for i, f in enumerate(sheet("stag/%s.png" % src, 64, 80)[:count], 1):
            if name == "trot":
                if i >= 4:
                    dull(f, 15, 44, 49)
                for x, y in TROT_SPECKS.get(i, ()):
                    f[x, y] = "38150a"
            if name == "lie" and i in (3, 4):
                dull(f, 15, 52, 62)
            if name == "roar":
                if i not in (1, 2, 6):
                    continue
                i = {1: 1, 2: 2, 6: 3}[i]
            out["%s%d" % (name, i)] = cut(f)
    for name, f in out.items():
        for spot, role in zip(STAG_EYE[name], ("eye", "glint")):
            assert f[spot] in DARK, (name, spot, f[spot])
            f[spot] = role
    return out



# ------------------------------------------------------------------ dane ----
# Front view at the desk. Each clip was drawn separately and redrew things that
# never move, so two layers are locked to the working frame: the desk, his legs
# and the stool (rows 31 down) in every frame, and his head (rows 0-19) while
# the lid closes, where it flickered.
SHEET, DANE = (56, 48), (56, 47)           # the last row of the sheet is empty
DESK_ROW, HEAD_ROWS = 31, 20
IRIS, WHITE, LID_SKIN, LASH = "00257d", "e0e3e3", "c18b71", "9c6852"
# The lid clip's fourth frame repeats its third, and the first is the still.
LID_FRAMES = (2, 3, 5, 6, 7, 8)


def dane():
    _, _, work = load("dane/work.png")
    _, _, closed = load("dane/closed.png")

    def desk(f):
        f = {k: c for k, c in f.items() if k[1] < DESK_ROW}
        f.update({k: c for k, c in work.items() if k[1] >= DESK_ROW})
        return f

    def head(f):
        f = {k: c for k, c in f.items() if k[1] >= HEAD_ROWS}
        f.update({k: c for k, c in work.items() if k[1] < HEAD_ROWS})
        return f

    clip = {n: sheet("dane/%s.png" % n, *SHEET) for n in ("coffee", "lidclose", "beard", "snooze")}
    # Working, and while the lid comes down, he looks at the screen: the lids
    # drop over the eyes and the irises show a row lower. Shut and speaking he
    # looks up at you. Every frame with open eyes gets its eye marked.
    out = {"work": look_down(desk(work)), "closed": look_down(desk(head(closed))),
           "speak": desk(head(closed))}
    for i, n in enumerate(LID_FRAMES, 1):
        out["lid%d" % i] = look_down(desk(head(clip["lidclose"][n - 1])))
    for i in range(2, 9):
        out["coffee%d" % (i - 1)] = desk(clip["coffee"][i - 1])
    del out["coffee2"][46, 27]                 # a speck beside the mug
    for i in range(1, 6):
        out["beard%d" % i] = desk(clip["beard"][i - 1])
    for i in range(1, 7):
        out["snooze%d" % i] = desk(clip["snooze"][i - 1])
    for f in out.values():
        for (x, y), c in list(f.items()):
            if c == IRIS:
                f[x, y] = "iris"
                for side in (x - 1, x + 1):
                    if f.get((side, y)) == WHITE:
                        f[side, y] = "white"
    return out


def look_down(f):
    for (x, y), c in list(f.items()):
        if c == IRIS:
            side = x - 1 if f.get((x - 1, y)) == WHITE else x + 1
            f[x, y], f[side, y] = LASH, LID_SKIN
            f[x, y + 1] = IRIS
    return f


# ------------------------------------------------------------------ pack ----
def pack(size, frames):
    """Palette-indexed frames, one byte a pixel, run together and deflated."""
    w, h = size
    colours = sorted({c for f in frames.values() for c in f.values()})
    index = {c: i + 1 for i, c in enumerate(colours)}            # 0 is clear
    raw = b"".join(bytes(index.get(f.get((x, y)), 0) for y in range(h) for x in range(w))
                   for f in frames.values())
    return colours, list(frames), base64.b64encode(zlib.compress(raw, 9)).decode()


def block():
    out = ["SHEETS = {"]
    for name, size, frames in (("yoru", STAG, stag()), ("dane", DANE, dane())):
        colours, names, data = pack(size, frames)
        out += ['    "%s": dict(' % name, "        size=(%d, %d)," % size]
        for key, words in (("colours", colours), ("frames", names)):
            lines = textwrap.wrap(" ".join(words), 76)
            out += ["        %s=(" % key] + ['            "%s "' % l for l in lines] + ["        ).split(),"]
        out += ['        data=('] + ['            "%s"' % l for l in textwrap.wrap(data, 84)] + ["        )),"]
    return "\n".join(out + ["}"]) + "\n"


def pixels_of(src):
    """What a SHEETS block holds, unpacked: two zlibs may deflate the same
    frames to different bytes, so the bytes are not what to compare."""
    found = re.search(r"^SHEETS = \{\n.*?^\}\n", src, re.S | re.M)
    scope = {}
    exec(found.group(0), scope)
    return {k: (v["size"], v["colours"], v["frames"], zlib.decompress(base64.b64decode(v["data"])))
            for k, v in scope["SHEETS"].items()}


def main():
    src = open(YORU).read()
    new = re.sub(r"^SHEETS = \{\n.*?^\}\n", lambda _: block(), src, count=1, flags=re.S | re.M)
    if "SHEETS = {" not in src:
        sys.exit("pack-sprites: no SHEETS block in yoru.py")
    if "--check" in sys.argv:
        sys.exit(0 if pixels_of(new) == pixels_of(src) else "pack-sprites: yoru.py does not match art/; run tools/pack-sprites.py")
    open(YORU, "w").write(new)
    print("yoru.py: %d bytes of drawings" % len(block()))


if __name__ == "__main__":
    main()

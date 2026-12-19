#!/usr/bin/env python3
"""Sinewz skin: the pedal as a 3D object on a butcher-block desk, the deck beside it.

0.3.0 (handbook references/pedal-3d-process.md and desk-and-margins.md): tools/chassis/pedal.png is a path-traced plate
of our own model (tools/render_pedal.py, Blender; the print is tools/face_paint.py, the wood tools/desk_wood.py): a
black hammertone box, a brushed silver plate, four glossy red knobs, a red lamp, the blue chickenhead, two chrome
footswitches, signal jacks. The plates and anchors.json are checked in, so this script needs only Pillow and numpy.
Live on the pedal: the four knob pointers (film strips in the plate's perspective), the chickenhead (four rendered
positions), the lamp, the two footswitches (rendered up and down). Our spin: the heavy wordmark reads SINEWZ, and the
Greasy.wtf mark sits where the maker's name and the little colour window sat. No other maker's name or logo.

The deck (ours, labelled so) is four Q-Link columns, top to bottom:
  SWEEP  Freq, Depth, Bias, Level
  PATH   Wave, Mode, Mix, Reso
  GRIT   Drive, Dirt, Shape, Register
  ROOM   Width, Sync, Smooth, Bypass
The face knobs and stomps are the same parameters, touch only, so a Q-Link frame never cuts the wordmark.

BENT: tools/bent_board.py, flint mask, a sinew, REV GC-75.
"""
import argparse
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
import bent_board  # noqa: E402
import bent_spec  # noqa: E402
import face_geom as G  # noqa: E402
from gen_ui import (Obj, obj, dump_json, entry, component_definition, action, knob_filmstrip_data,  # noqa: E402
                    button_data, knob_overlay_data, menu_overlay_data, overlay_component)

FONT_SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
FONT_MED = os.path.join(HERE, "fonts", "BarlowSemiCondensed-Medium.ttf")
FONT_MONT = os.path.join(HERE, "fonts", "Montserrat-VF.ttf")

PARAMS = ["Level", "Bias", "Freq", "Depth", "Wave", "Mode", "Bypass", "Mix", "Reso", "Drive", "Dirt", "Width",
          "Shape", "Register", "Sync", "Smooth", "Leak", "Starve", "Scream", "Fold", "Spit", "Bleed", "Chip", "Bend"]
P = {n: i for i, n in enumerate(PARAMS)}
CHOICES = {"Wave": ["Ramp Up", "Ramp Down", "Triangle", "Square"], "Register": ["Low", "Wide", "High"],
           "Chip": ["Stock", "Wide", "Chaos"]}
BOOLS = ["Mode", "Bypass", "Sync", "Bend"]

# Init, so the preview is the patch you load.
DEMO = {"Level": 64, "Bias": 70, "Freq": 34, "Depth": 82, "Wave": 2, "Mode": 1, "Bypass": 0,
        "Mix": 127, "Reso": 46, "Drive": 64, "Dirt": 24, "Width": 0, "Shape": 64, "Register": 1,
        "Sync": 0, "Smooth": 16, "Leak": 0, "Starve": 0, "Scream": 0, "Fold": 0, "Spit": 0, "Bleed": 0,
        "Chip": 0, "Bend": 0}
DEMO_TEXT = {"Level": "+0.0 dB", "Bias": "780 Hz", "Freq": "1.60 Hz", "Depth": "65 %", "Wave": "Triangle",
             "Mix": "100 %", "Reso": "Q 2.1", "Drive": "+0.0 dB", "Dirt": "19 %", "Width": "0 %",
             "Shape": "As drawn", "Register": "Wide", "Smooth": "13 %"}

W, HT = 1280, 628
SS = 4
SWEEP = 300

CHASSIS = os.path.join(HERE, "chassis")


def chassis_json(name):
    with open(os.path.join(CHASSIS, name), encoding="utf-8") as f:
        return json.load(f)


def chassis_png(name):
    return Image.open(os.path.join(CHASSIS, name)).convert("RGBA")


ANCH = chassis_json("anchors.json")
PARTS = chassis_json("deck.json")

MARGIN = 26                      # wood round the deck (about the same round the pedal)
GAP = 22                         # wood between the pedal and the deck


def _pedal_right():
    """The pedal's right-most solid pixel on the screen (its side jacks), read off the plate."""
    a = np.asarray(chassis_png("pedal.png"))[..., 3]
    return int(np.where((a > 200).any(axis=0))[0].max())


DX0, DY0 = _pedal_right() + GAP, MARGIN
DX1, DY1 = W - MARGIN, HT - MARGIN
COL_PITCH = min(196, (DX1 - DX0 - 20) // 4)
COL_CX = tuple(int(round((DX0 + DX1) / 2 + (i - 1.5) * COL_PITCH)) for i in range(4))
CELL_W = 150
KIMG = 76                        # the deck knob's picture
CELL_H = 114
ROW_TOP = (110, 229, 348, 467)
NAME_Y, VAL_Y = 77, 86           # from the cell's top
VAL_W, VAL_H = 134, 28
FACE_S = 88                      # a face knob's film strip cell (pointer only)

DECK_COLS = [
    ("SWEEP", ["Freq", "Depth", "Bias", "Level"]),
    ("PATH", ["Wave", "Mode", "Mix", "Reso"]),
    ("GRIT", ["Drive", "Dirt", "Shape", "Register"]),
    ("ROOM", ["Width", "Sync", "Smooth", "Bypass"]),
]
DECK_NAMES = {"Freq": "FREQ", "Depth": "DEPTH", "Bias": "BIAS", "Level": "LEVEL", "Wave": "WAVE",
              "Mix": "MIX", "Reso": "RESO", "Drive": "DRIVE", "Dirt": "DIRT", "Shape": "SHAPE",
              "Register": "RANGE", "Width": "WIDTH", "Smooth": "SMOOTH"}
PILLS = {"Mode", "Sync", "Bypass"}

INK = (14, 14, 16)
RED_HI = (255, 82, 68)
BLUE = (72, 178, 244)
CREAM = (238, 234, 222)
VAL_COL = (240, 236, 228)
DECK_RED = (255, 112, 98)


SEG_PAD = 4                      # BENT's Chip keys are 40 px tall: clear margins make their touch area 48 px
_bent_widgets = bent_board.widgets


def _bent_touch_widgets(spec):
    out = _bent_widgets(spec)
    for wd in out:
        if wd["kind"] == "bseg":
            wd["y"] -= SEG_PAD
            wd["h"] += 2 * SEG_PAD
    return out


bent_board.widgets = _bent_touch_widgets


def H(name):
    return "Parameter %d" % P[name]


def font(path, size):
    return ImageFont.truetype(path, int(round(size)))


def mont(size, weight=800):
    f = ImageFont.truetype(FONT_MONT, int(round(size)))
    f.set_variation_by_axes([weight])
    return f


def rgba(rgb, a=255):
    return tuple(rgb) + (a,)


def argb(rgb, a=255):
    return "%02x%02x%02x%02x" % (a, rgb[0], rgb[1], rgb[2])


def tracked(d, xy, text, fnt, fill, track=1.2, anchor="mm"):
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * max(0, len(text) - 1)
    x = xy[0] - total / 2 if anchor[0] == "m" else (xy[0] - total if anchor[0] == "r" else xy[0])
    for ch, w_ in zip(text, widths):
        d.text((x, xy[1]), ch, font=fnt, fill=fill, anchor="lm")
        x += w_ + track
    return total


def downsample(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


# ------------------------------------------------------------------------------------------------------------------
# The live parts: pointers in the plate's perspective, rendered patches
# ------------------------------------------------------------------------------------------------------------------
def pointer_strip(anch, size, origin, scale, positions, colour, side_colour, width, r0=0.14, r1=0.93, drop=0.50):
    """A line on a rendered knob: along its top, then down the side where that side faces the camera. The knob's plane
    comes from projected points (anch: c, ex, ey, ez), so the line turns in the picture's own perspective."""
    c = np.array(anch["c"]) * scale
    ex, ey, ez = (np.array(anch[k]) * scale - c for k in ("ex", "ey", "ez"))
    ox, oy = origin
    strip = Image.new("RGBA", (size, size * len(positions)), (0, 0, 0, 0))

    def px(rho, ang, down=0.0):
        v = c + ex * (rho * math.sin(ang)) + ey * (rho * math.cos(ang)) + ez * down
        return ((v[0] - ox) * SS, (v[1] - oy) * SS)

    wd = width * SS
    for fi, f in enumerate(positions):
        ang = math.radians(-SWEEP / 2 + SWEEP * f)
        im = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
        facing = -math.cos(ang)
        if facing > 0.02:
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(lay).line([px(1.0, ang, 0.05), px(1.02, ang, drop)],
                                     fill=rgba(side_colour, int(255 * min(1.0, facing / 0.30))), width=int(wd * 0.85))
            im.alpha_composite(lay)
        d = ImageDraw.Draw(im)
        top = [px(r0, ang), px(r1, ang)]
        shade = [(x + 0.8 * SS, y + 1.1 * SS) for x, y in top]
        d.line(shade, fill=(40, 0, 0, 110), width=int(wd))
        d.line(top, fill=rgba(colour), width=int(wd))
        for q in top:
            d.ellipse([q[0] - wd / 2, q[1] - wd / 2, q[0] + wd / 2, q[1] + wd / 2], fill=rgba(colour))
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip


def face_origin(name):
    c = ANCH["knobs"][name]["c"]
    return int(round(c[0] - FACE_S / 2.0)), int(round(c[1] - FACE_S / 2.0 + 3))


def face_pointer_strip(name, frames=127):
    return pointer_strip(ANCH["knobs"][name], FACE_S, face_origin(name), 1.0, [i / (frames - 1) for i in range(frames)],
                         (250, 249, 245), (214, 210, 206), 3.4)


def feather(im, edge=6.0):
    """A border render laid back into the plate: faded at its edges so no square shows."""
    w, h = im.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(xx + 0.5, w - xx - 0.5), np.minimum(yy + 0.5, h - yy - 0.5))
    a = np.asarray(im, np.float32).copy()
    a[..., 3] *= np.clip((d - 1.0) / edge, 0, 1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def patch(name, box):
    im = chassis_png(name)
    if im.size != (box[2], box[3]):
        sys.exit("make_skin: tools/chassis/%s is %s, anchors.json says %s: render again" % (name, im.size, box[2:]))
    return feather(im)


def wave_strip():
    """The blue chickenhead parked on each of its four waves."""
    box = ANCH["wave"]["patch"]
    strip = Image.new("RGBA", (box[2], box[3] * len(G.ICON_OFF)), (0, 0, 0, 0))
    for i in range(len(G.ICON_OFF)):
        strip.paste(patch("wave_%d.png" % i, box), (0, i * box[3]))
    return strip


def lamp_box():
    c, r = ANCH["led"]["c"], ANCH["led"]["r"]
    s = int(round(r * 2)) + 6
    return int(round(c[0] - s / 2.0)), int(round(c[1] - s / 2.0)), s


def lamp_strip():
    """Frame 0: the red dome lit (effect on). Frame 1: nothing, the plate's own dark dome shows."""
    x0, y0, s = lamp_box()
    c, r = ANCH["led"]["c"], ANCH["led"]["r"]
    cx, cy, R = (c[0] - x0) * SS, (c[1] - y0) * SS, r * 1.02 * SS
    yy, xx = np.mgrid[0:s * SS, 0:s * SS].astype(np.float32)
    t = np.clip(np.hypot(xx - (cx - R * 0.2), yy - (cy - R * 0.25)) / (R * 1.15), 0, 1)[..., None]
    rgb = np.array((255, 190, 170), np.float32) * (1 - t) + np.array((226, 10, 14), np.float32) * t
    a = np.clip(R - np.hypot(xx - cx, yy - cy) + 0.5, 0, 1) * 255
    lit = Image.fromarray(np.dstack([rgb, a]).astype(np.uint8), "RGBA")
    ImageDraw.Draw(lit).ellipse([cx - R * 0.48, cy - R * 0.58, cx - R * 0.10, cy - R * 0.26], fill=(255, 255, 255, 210))
    strip = Image.new("RGBA", (s, s * 2), (0, 0, 0, 0))
    strip.paste(downsample(lit, s, s), (0, 0))
    return strip


# ------------------------------------------------------------------------------------------------------------------
# The deck's parts: the knob and key from Blender (render_pedal.py --parts)
# ------------------------------------------------------------------------------------------------------------------
def clean_part(name):
    """A Blender part on a transparent film: its soft shadow fades out before the frame's edge, so no square shows."""
    im = np.asarray(chassis_png(name), dtype=np.float32)
    al = im[..., 3:4]
    h, w = al.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    win = np.clip(xx / (w * 0.08), 0, 1) * np.clip(yy / (h * 0.08), 0, 1) * np.clip((w - 1 - xx) / (w * 0.11), 0, 1) \
        * np.clip((h - 1 - yy) / (h * 0.11), 0, 1)
    win = (win * win * (3 - 2 * win))[..., None]
    al = np.maximum(al - 5.0, 0.0) * win
    out = Image.fromarray(np.clip(np.concatenate([im[..., :3], al], axis=2), 0, 255).astype(np.uint8), "RGBA")
    return downsample(out, KIMG, KIMG)


def deck_strip(frames):
    base = clean_part("deck_knob.png")
    k = KIMG / PARTS["res"]
    pos = [i / (frames - 1) for i in range(frames)]
    lines = pointer_strip(PARTS["knob"], KIMG, (0, 0), k, pos, RED_HI, (200, 56, 46), 2.9, r0=0.10, r1=0.92, drop=0.46)
    strip = Image.new("RGBA", (KIMG, KIMG * frames), (0, 0, 0, 0))
    for fi in range(frames):
        strip.paste(base, (0, fi * KIMG))
    strip.alpha_composite(lines)
    return strip


def pill(title, on, lamp, state):
    """A deck switch cell the same size as a knob cell: a rendered push key in a lamp ring, its name, its state."""
    cell = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    info = PARTS["key_1" if on else "key_0"]
    k = KIMG / PARTS["res"]
    x0 = (CELL_W - KIMG) // 2
    mid = (x0 + info["mid"][0] * k, info["mid"][1] * k)
    rim = (info["rim"][0] - info["mid"][0]) * k
    top = (x0 + info["c"][0] * k, info["c"][1] * k)
    tilt = math.cos(math.radians(12))

    def ring(r, width, col, blur=0.0):
        lay = Image.new("RGBA", (CELL_W * SS, CELL_H * SS), (0, 0, 0, 0))
        cx, cy = mid[0] * SS, mid[1] * SS
        ImageDraw.Draw(lay).ellipse([cx - r * SS, cy - r * tilt * SS, cx + r * SS, cy + r * tilt * SS], outline=col,
                                    width=max(1, int(width * SS)))
        if blur:
            lay = lay.filter(ImageFilter.GaussianBlur(blur * SS))
        cell.alpha_composite(downsample(lay, CELL_W, CELL_H))

    if on:
        ring(rim + 6.5, 6.0, rgba(lamp, 190), 2.6)
    ring(rim + 3.6, 2.6, rgba(lamp) if on else (48, 46, 48, 255))
    cell.alpha_composite(clean_part("deck_key_%d.png" % (1 if on else 0)), (x0, 0))
    big = Image.new("RGBA", (CELL_W * SS, CELL_H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    dot = 3.6 * SS
    d.ellipse([top[0] * SS - dot, top[1] * SS - dot, top[0] * SS + dot, top[1] * SS + dot],
              fill=rgba(lamp) if on else (92, 86, 86, 255))
    cell.alpha_composite(downsample(big, CELL_W, CELL_H))
    cell.alpha_composite(value_slot(VAL_W, VAL_H), ((CELL_W - VAL_W) // 2, VAL_Y))
    txt = Image.new("RGBA", (CELL_W * SS, CELL_H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)
    tracked(d, (CELL_W * SS / 2, NAME_Y * SS), title, mont(14.5 * SS, 800), rgba(CREAM), track=1.3 * SS)
    tracked(d, (CELL_W * SS / 2, (VAL_Y + VAL_H / 2) * SS), state, font(FONT_SEMI, 18.5 * SS),
            rgba(lamp if on else VAL_COL), track=0.4 * SS)
    cell.alpha_composite(downsample(txt, CELL_W, CELL_H))
    return cell


def value_slot(w, h):
    """The window a live value sits in: a recessed black slot with a silver lower lip."""
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=6 * SS, fill=(150, 152, 158, 150))
    d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1 - SS * 1.3], radius=6 * SS, fill=(7, 7, 9, 255))
    d.line([(6 * SS, 2 * SS), (w * SS - 6 * SS, 2 * SS)], fill=(0, 0, 0, 255), width=SS * 2)
    return downsample(big, w, h)


# ------------------------------------------------------------------------------------------------------------------
# The page: the desk, the deck, the pedal's plate
# ------------------------------------------------------------------------------------------------------------------
def deck_panel(w, h, seed=9):
    """The deck: the pedal's own black hammertone, calmer so the print reads, with a soft lit edge and a shaded lip."""
    rng = np.random.default_rng(seed)

    def cells(cell):
        small = rng.random((h // cell + 2, w // cell + 2)).astype(np.float32)
        im = Image.fromarray((small * 255).astype(np.uint8), "L").resize((w, h), Image.BICUBIC)
        return np.asarray(im, np.float32) / 255.0

    n = cells(3)
    gy, gx = np.gradient(n)
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    lum = 29.0 - 8.0 * v + 46.0 * np.clip(-(gx + gy), -0.12, 0.16) + 30.0 * np.clip(cells(2) - 0.68, 0, 1) \
        + 5.0 * (cells(90) - 0.5)
    col = np.dstack([lum, lum * 1.005, lum * 1.07])
    m = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=20 * SS, fill=255)
    m = downsample(m, w, h)
    im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=20, outline=(255, 255, 255, 80), width=2)
    lip = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(lip).rounded_rectangle([0, 0, w - 1, h - 1], radius=20, outline=(2, 2, 3, 255), width=4)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    side = np.clip(np.maximum((xx - (w - 60)) / 60.0, (yy - (h - 60)) / 60.0), 0.0, 1.0)
    la = np.asarray(lip, np.float32).copy()
    la[..., 3] *= side * 0.85
    im.alpha_composite(Image.fromarray(la.astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(0.8)))
    im.putalpha(m)
    return im


def silver_strip(w, h, seed=31):
    """The pedal's brushed plate again, as the deck's name strip, with its black printed border."""
    rng = np.random.default_rng(seed)
    big = Image.new("L", (w, h))
    streak = np.repeat(rng.random((1, w)).astype(np.float32), h, 0)
    fine = rng.random((h, w)).astype(np.float32)
    v = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    lum = 204 - 26 * v + 18 * (streak - 0.5) + 8 * (fine - 0.5)
    lum = lum + 14 * np.exp(-((np.linspace(0, 1, w) - 0.30) / 0.16) ** 2)[None, :]
    big = Image.fromarray(np.clip(np.dstack([lum, lum * 1.006, lum * 1.02]), 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    m = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=8 * SS, fill=255)
    big.putalpha(downsample(m, w, h))
    ImageDraw.Draw(big).rounded_rectangle([4, 4, w - 5, h - 5], radius=5, outline=rgba(INK), width=2)
    return big


def lay(im, pan, x, y, shadows=((2, 3, 2.5, 160), (7, 10, 13, 130))):
    """Lay a flat sheet on the desk: a tight contact shadow and a wider soft one, thrown right and down like the
    pedal's (the key light is up and to the left)."""
    a = pan.getchannel("A")
    for dx, dy, blur, alpha in shadows:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sh.paste((18, 10, 4, alpha), (x + dx, y + dy), a)
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    im.alpha_composite(pan, (x, y))


def draw_page():
    """Desk, the deck with its print, then the pedal's plate last: its shadow lies on the desk and the deck's edge."""
    im = chassis_png("desk.png")
    plate = chassis_png("pedal.png")
    if im.size != (W, HT) or plate.size != (W, HT):
        sys.exit("make_skin: tools/chassis/desk.png and pedal.png must be %dx%d" % (W, HT))
    pw, ph = DX1 - DX0, DY1 - DY0
    lay(im, deck_panel(pw, ph), DX0, DY0)
    lay(im, silver_strip(pw - 24, 40), DX0 + 12, DY0 + 10, ((1, 2, 1.5, 150),))
    over = Image.new("RGBA", (W * 3, HT * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)

    def text(xy, s, fnt, fill, track, anchor="mm"):
        tracked(d, (xy[0] * 3, xy[1] * 3), s, fnt, fill, track * 3, anchor)

    text((DX0 + 30, DY0 + 30), "SINEW DECK", mont(19 * 3, 900), rgba(INK), 2.6, "lm")
    text((DX1 - 30, DY0 + 30), "OURS  ·  NOT ON THE PEDAL", font(FONT_SEMI, 17 * 3), rgba((142, 12, 18)), 1.4, "rm")
    half = min(COL_PITCH - 8, 184) // 2
    for (title, params), cx in zip(DECK_COLS, COL_CX):
        d.rounded_rectangle([(cx - half) * 3, (DY0 + 52) * 3, (cx + half) * 3, (DY1 - 9) * 3], radius=12 * 3,
                            outline=(170, 172, 178, 70), width=4)
        text((cx, DY0 + 63), title, font(FONT_SEMI, 17 * 3), rgba(DECK_RED), 2.6)
        for r, p in enumerate(params):
            if p in DECK_NAMES:
                text((cx, ROW_TOP[r] + NAME_Y), DECK_NAMES[p], mont(14.5 * 3, 800), rgba(CREAM), 1.3)
    im.alpha_composite(downsample(over, W, HT))
    for wd in deck_widgets():
        if wd["kind"] == "knob":
            im.alpha_composite(value_slot(VAL_W, VAL_H), (wd["x"] + (CELL_W - VAL_W) // 2, wd["y"] + VAL_Y))
    im.alpha_composite(plate)
    return im


# ------------------------------------------------------------------------------------------------------------------
# TUI
# ------------------------------------------------------------------------------------------------------------------
def label(kind, colour, height, just="horizontallyCentred verticallyCentred"):
    return Obj([("version", 1),
                ("textStyle", obj(("version", 1),
                                  ("font", obj(("version", 1), ("name", "Titillium Web"), ("style", "SemiBold"), ("height", float(height)))),
                                  ("colour", colour), ("justification", just), ("case", "Original"))),
                ("type", kind), ("handleName", "Data")])


def focus_child(w, h):
    return entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "18ffffff"), ("outlineColour", "ffffffff"),
                                       ("backgroundInset", 2.0), ("outlineThickness", 1.0)),
                 "0 0 %d %d" % (w, h), "No", "Show", "WhenFocussed")


def acts(overlay="knob overlay"):
    return [action("Mouse Down", "Q-Link", "Data", ""),
            action("Double Click", "Show Overlay", "Data", overlay),
            action("Enter Pressed", "Show Overlay", "Data", overlay)]


def knob_cell_def(strip, frames):
    w, h = CELL_W, CELL_H
    children = [focus_child(w, h),
                entry("knob", "Knob", knob_filmstrip_data(strip, frames), "%d 0 %d %d" % ((w - KIMG) // 2, KIMG, KIMG),
                      "No", "Show", "Always"),
                entry("value", "Label", label("Value", argb(VAL_COL), 26.0),
                      "%d %d %d %d" % ((w - VAL_W) // 2, VAL_Y - 1, VAL_W, VAL_H), "No", "Show", "Always")]
    return component_definition(acts(), children, "00000000")


def face_knob_def(strip, w, h, frames):
    children = [focus_child(w, h),
                entry("knob", "Knob", knob_filmstrip_data(strip, frames), "0 0 %d %d" % (w, h), "No", "Show", "Always")]
    return component_definition(acts(), children, "00000000")


def frames_of(p):
    return len(CHOICES[p]) if p in CHOICES else 127


def face_widgets():
    wg = []
    x, y, w, h = ANCH["wave"]["patch"]                   # first: its patch sits under the knobs' pointers
    wg.append(dict(kind="face", param="Wave", x=x, y=y, w=w, h=h, strip="chicken.png", frames=len(G.ICON_OFF)))
    for p in ("Level", "Bias", "Freq", "Depth"):
        x, y = face_origin(p)
        wg.append(dict(kind="face", param=p, x=x, y=y, w=FACE_S, h=FACE_S, strip="face_%s.png" % p.lower(), frames=127))
    x, y, s = lamp_box()
    wg.append(dict(kind="led", param="Bypass", x=x, y=y, size=s, strip="led_run.png", frames=2))
    for p in ("Mode", "Bypass"):
        x, y, w, h = ANCH["stomps"][p]["patch"]
        wg.append(dict(kind="button", param=p, x=x, y=y, w=w, h=h, on="fs_%s_down.png" % p.lower(),
                       off="fs_%s_up.png" % p.lower()))
    return wg


def deck_widgets():
    wg = []
    for c, ((title, params), cx) in enumerate(zip(DECK_COLS, COL_CX)):
        for r, p in enumerate(params):
            x, y = cx - CELL_W // 2, ROW_TOP[r]
            if p in PILLS:
                text = {"Mode": "VCA", "Sync": "Free", "Bypass": "Effect on"}[p]
                wg.append(dict(kind="pill", param=p, x=x, y=y, w=CELL_W, h=CELL_H, img="pill_" + p.lower(), text=text, col=c))
            else:
                fr = frames_of(p)
                wg.append(dict(kind="knob", param=p, x=x, y=y, w=CELL_W, h=CELL_H, frames=fr, strip="deck_%d.png" % fr, col=c))
    return wg


def widget_box(wd):
    if wd["kind"] == "led":
        return wd["x"], wd["y"], wd["size"], wd["size"]
    return wd["x"], wd["y"], wd["w"], wd["h"]


def column_qrect(col, gap=8):
    boxes = [widget_box(wd) for wd in deck_widgets() if wd.get("col") == col]
    every = [widget_box(wd) for wd in deck_widgets() if wd.get("col") is not None]
    l = min(b[0] for b in boxes) - gap
    t = min(b[1] for b in every) - gap
    r = max(b[0] + b[2] for b in boxes) + gap
    btm = max(b[1] + b[3] for b in every) + gap
    return "%d %d %d %d" % (l, t, r - l, btm - t)


def pedal_qrects():
    return [column_qrect(c) for c in range(4)]


def build_tui(widgets, defs_extra):
    defs = list(defs_extra.items())
    bgc = "ff101214"
    defs.append(("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), bgc)))
    defs.append(("menu overlay", overlay_component("MenuOverlay", menu_overlay_data(), bgc)))
    ch = []
    for wd in widgets:
        p = wd["param"]
        remap = [("Data", H(p))]
        k = wd["kind"]
        if k == "knob":
            x, y, w, h = widget_box(wd)
            ch.append(entry(p, "deck_%d" % wd["frames"], obj(("version", 1), ("handleName", "Data")),
                            "%d %d %d %d" % (x, y, w, h), "Yes", "Hide", "Always", remap=remap))
        elif k == "face":
            name = wd["strip"].split(".")[0]
            name = name if name.startswith("face_") else "face_" + name
            ch.append(entry(p + " face", name, obj(("version", 1), ("handleName", "Data")),
                            "%d %d %d %d" % (wd["x"], wd["y"], wd["w"], wd["h"]), "Yes", "Hide", "Always", remap=remap))
        elif k == "pill":
            ch.append(entry(p, "Button", button_data(wd["img"] + "_on.png", wd["img"] + "_off.png", 1, 1),
                            "%d %d %d %d" % (wd["x"], wd["y"], wd["w"], wd["h"]), "No", "Hide", "Always", remap=remap))
        elif k == "button":
            ch.append(entry(p + " stomp", "Button", button_data(wd["on"], wd["off"], 1, 1),
                            "%d %d %d %d" % (wd["x"], wd["y"], wd["w"], wd["h"]), "No", "Hide", "Always", remap=remap))
        elif k == "led":
            s = wd["size"]
            strip = obj(("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", wd["strip"]),
                        ("numFrames", wd["frames"]), ("handleName", "Data"))
            ch.append(entry(p + " led", "Image", strip, "%d %d %d %d" % (wd["x"], wd["y"], s, s), "No", "Hide", "Always", remap=remap))
    bdefs, bchildren, brects = bent_board.tui_page(bent_spec.SPEC, H)
    defs.extend(bdefs.items())
    tabs = [obj(("version", 1), ("tabName", "PEDAL"), ("fnKeyIndex", 0), ("fnKeySubIndex", 0),
                ("componentDefinition", component_definition([], ch, "ff5e4330", bg_image="bg_pedal.png")),
                ("qlinkBoundsData", pedal_qrects())),
            obj(("version", 1), ("tabName", "BENT"), ("fnKeyIndex", 1), ("fnKeySubIndex", 0),
                ("componentDefinition", component_definition([], bchildren, "ff101214", bg_image="bg_bent.png")),
                ("qlinkBoundsData", brects))]
    replacements = [obj(("key", H(n)), ("value", list(c))) for n, c in CHOICES.items()]
    for n in BOOLS:
        replacements.append(obj(("key", H(n)), ("value", ["Off", "On"])))
    page = obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                            ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs]))),
               ("replacementStrings", replacements),
               ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("tabs", tabs))
    return obj(("pageData", page))


def build_qlinks():
    def qmap(groups):
        m = {}
        for c, params in enumerate(groups):
            for r, p in enumerate(params):
                if p:
                    m[13 + c - 4 * r] = P[p]
        return Obj(("Q-Link %d" % q, m.get(q, -1)) for q in range(1, 17))

    face = [list(DECK_COLS[0][1]), list(DECK_COLS[1][1]), list(DECK_COLS[2][1]), list(DECK_COLS[3][1])]
    entries = [obj(("Tab", 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap(face))),
               obj(("Tab", 2), ("SubTab", 1), ("Bank Direction", "Column"),
                   ("Q-Links", qmap(bent_spec.qlink_columns(bent_spec.SPEC))))]
    return obj(("version", 4), ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("Screen Mode Q-Links", obj(("version", 4), ("map", entries))),
               ("Program Mode Q-Links", qmap(face)))


def norm_of(p):
    v = DEMO.get(p, 0)
    if p in CHOICES:
        return v / max(1, len(CHOICES[p]) - 1)
    if p in BOOLS:
        return float(v)
    return v / 127.0


def frame_of(img, k, frames):
    hh = img.height // frames
    return img.crop((0, k * hh, img.width, (k + 1) * hh))


def render_preview(bg, widgets, assets, qrects=None):
    im = bg.copy()
    d = ImageDraw.Draw(im, "RGBA")
    vf = font(FONT_SEMI, 19)
    for wd in widgets:
        p, k = wd["param"], wd["kind"]
        if k == "knob":
            fi = int(round(norm_of(p) * (wd["frames"] - 1)))
            im.alpha_composite(frame_of(assets[wd["strip"]], fi, wd["frames"]), (wd["x"] + (CELL_W - KIMG) // 2, wd["y"]))
            tracked(d, (wd["x"] + CELL_W / 2, wd["y"] + VAL_Y + VAL_H / 2), DEMO_TEXT.get(p, ""), vf, rgba(VAL_COL), track=0.4)
        elif k == "face":
            fi = int(round(norm_of(p) * (wd["frames"] - 1)))
            im.alpha_composite(frame_of(assets[wd["strip"]], fi, wd["frames"]), (wd["x"], wd["y"]))
        elif k == "pill":
            im.alpha_composite(assets[wd["img"] + ("_on.png" if norm_of(p) >= 0.5 else "_off.png")], (wd["x"], wd["y"]))
        elif k == "button":
            im.alpha_composite(assets[wd["on"] if norm_of(p) >= 0.5 else wd["off"]], (wd["x"], wd["y"]))
        elif k == "led":
            im.alpha_composite(frame_of(assets[wd["strip"]], int(DEMO.get(p, 0)), wd["frames"]), (wd["x"], wd["y"]))
    for q in (qrects or []):
        x, y, w, h = map(int, q.split())
        d.rounded_rectangle([x, y, x + w, y + h], radius=10, outline=(255, 162, 26, 255), width=3)
    return im


def check_params(params_json):
    with open(params_json, encoding="utf-8") as f:
        params = json.load(f)["params"]
    names = [p["name"] for p in params]
    if names != PARAMS:
        for i, (a, b) in enumerate(zip(names, PARAMS)):
            if a != b:
                sys.exit('make_skin: parameter %d is "%s", the skin expects "%s"' % (i, a, b))
        sys.exit("make_skin: the plugin has %d parameters, the skin expects %d" % (len(names), len(PARAMS)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    ap.add_argument("--marker-font", default="sedgwick")
    a = ap.parse_args()
    if a.marker_font != "sedgwick":
        bent_board.set_marker_font("slopdogz", a.marker_font)
    check_params(a.params)
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    for p in ("Level", "Bias", "Freq", "Depth"):
        save("face_%s.png" % p.lower(), face_pointer_strip(p))
    save("chicken.png", wave_strip())
    # Bypass 0 = effect on = lamp lit. Frame 0 lit, frame 1 dark.
    save("led_run.png", lamp_strip())
    for p in ("Mode", "Bypass"):
        box = ANCH["stomps"][p]["patch"]
        for pos in ("up", "down"):
            save("fs_%s_%s.png" % (p.lower(), pos), patch("stomp_%s_%s.png" % (p.lower(), pos), box))
    for fr in sorted({wd["frames"] for wd in deck_widgets() if wd["kind"] == "knob"}):
        save("deck_%d.png" % fr, deck_strip(fr))
    for wd in deck_widgets():
        if wd["kind"] == "pill":
            q = wd["param"]
            name = {"Mode": "MODE", "Sync": "SYNC", "Bypass": "BYPASS"}[q]
            on_text = {"Mode": "VCF", "Sync": "MPC grid", "Bypass": "Bypassed"}[q]
            lamp = {"Mode": BLUE, "Sync": (240, 182, 72), "Bypass": RED_HI}[q]
            save(wd["img"] + "_off.png", pill(name, False, lamp, wd["text"]))
            save(wd["img"] + "_on.png", pill(name, True, lamp, on_text))

    bg = draw_page()
    bg.convert("RGB").save(os.path.join(a.out, "bg_pedal.png"), optimize=True)
    assets["bg_pedal.png"] = bg

    bg_bent = bent_board.render_page(bent_spec.SPEC)
    bg_bent.save(os.path.join(a.out, "bg_bent.png"), optimize=True)
    for n, im in bent_board.make_assets(bent_spec.SPEC).items():
        if n.startswith("bend_seg_"):
            pad = Image.new("RGBA", (im.width, im.height + 2 * SEG_PAD), (0, 0, 0, 0))
            pad.paste(im.convert("RGBA"), (0, SEG_PAD))
            im = pad
        save(n, im)

    defs = {}
    for fr in sorted({wd["frames"] for wd in deck_widgets() if wd["kind"] == "knob"}):
        defs["deck_%d" % fr] = knob_cell_def("deck_%d.png" % fr, fr)
    for wd in face_widgets():
        if wd["kind"] == "face":
            nm = wd["strip"].split(".")[0]
            nm = nm if nm.startswith("face_") else "face_" + nm
            defs[nm] = face_knob_def(wd["strip"], wd["w"], wd["h"], wd["frames"])
    tui = build_tui(face_widgets() + deck_widgets(), defs)
    with open(os.path.join(a.out, "TUI.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(tui) + "\n")
    with open(os.path.join(a.out, "Q-Links.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_qlinks()) + "\n")

    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        page = face_widgets() + deck_widgets()
        render_preview(bg, page, assets, pedal_qrects()).convert("RGB").save(os.path.join(a.preview, "Sinewz - PEDAL.png"))
        render_preview(bg, page, assets, None).convert("RGB").save(os.path.join(a.preview, "Sinewz - PEDAL (clean).png"))
        bent_board.page_with_widgets(bg_bent, bent_spec.SPEC, assets, bent_spec.DEMO).convert("RGB").save(
            os.path.join(a.preview, "Sinewz - BENT.png"))
        bent_board.page_with_widgets(bg_bent, bent_spec.SPEC, assets, bent_spec.DEMO).convert("RGB").save(
            os.path.join(a.preview, "Sinewz - BENT (clean).png"))
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()

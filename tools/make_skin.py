#!/usr/bin/env python3
"""Sinewz skin. The pedal upright on the left, drawn from the reference photo; the deck on the right.

The face: hammertone box, brushed silver plate, four red fluted knobs, a red lamp, a blue wave knob with four marks,
two chrome stomps. Our spin: the heavy wordmark reads SINEWZ, and the Greasy.wtf mark sits where the
maker's name and the little colour window sat. No other maker's name, logo or product name.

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
import gc_mark  # noqa: E402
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
SS = 3
SWEEP = 300

# the box, measured off the photo (469 x 695)
PX, PY, PW, PH = 16, 12, 408, 604


def fx(f):
    return PX + f * PW


def fy(f):
    return PY + f * PH


# plate and hardware, as fractions of the box
PLATE = (0.048, 0.050, 0.952, 0.745)
KNOB = 90
LEVEL_C = (fx(0.300), fy(0.132))
BIAS_C = (fx(0.700), fy(0.132))
FREQ_C = (fx(0.205), fy(0.468))
DEPTH_C = (fx(0.795), fy(0.468))
LED_C = (fx(0.500), fy(0.470))
WAVE_C = (fx(0.500), fy(0.665))
# ramp up, ramp down, triangle, square: four black badges on an arc above the knob, as on the plate in the photo
ICON_OFF = ((-66, -36), (-25, -64), (25, -64), (66, -36))
STOMP_L = (fx(0.236), fy(0.872))
STOMP_R = (fx(0.764), fy(0.872))
NUT = 64

DX0, DX1 = 444, 1266
COL_CX = (548, 748, 948, 1148)
ROW_CY = (126, 250, 374, 498)
DKNOB = 62
CELL_W = 150
PILL_DY = 30
VAL_H = 22
NAME_DY = 14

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

INK = (18, 18, 20)
SILVER = (186, 188, 192)
RED = (196, 28, 32)
RED_HI = (230, 64, 58)
BLUE = (32, 148, 214)
BLUE_HI = (120, 210, 245)
CREAM = (236, 232, 220)
VAL_COL = (232, 228, 220)
DECK = (16, 17, 19)
DECK_LINE = (176, 64, 62)


def H(name):
    return "Parameter %d" % P[name]


def font(path, size):
    return ImageFont.truetype(path, size)


def mont(size, weight=800):
    f = ImageFont.truetype(FONT_MONT, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def rgba(rgb, a=255):
    return tuple(rgb) + (a,)


def argb(rgb, a=255):
    return "%02x%02x%02x%02x" % (a, rgb[0], rgb[1], rgb[2])


def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def tracked(d, xy, text, fnt, fill, track=1.2, anchor="mm"):
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * max(0, len(text) - 1)
    x = xy[0] - total / 2 if anchor[0] == "m" else (xy[0] - total if anchor[0] == "r" else xy[0])
    y = xy[1]
    for ch, w_ in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill, anchor="lm")
        x += w_ + track
    return total


def downsample(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def blur_arr(a, r):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im, np.float32)


def lit(height, albedo, light=(-0.45, -0.62, 0.64), amb=0.38, diff=0.85, spec=0.42, shin=22.0):
    gy, gx = np.gradient(height)
    n = np.dstack([-gx, -gy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array(light, np.float32)
    L /= np.linalg.norm(L)
    dif = np.clip((n * L).sum(2), 0, 1)
    Hv = L + np.array([0, 0, 1], np.float32)
    Hv /= np.linalg.norm(Hv)
    sp = np.clip((n * Hv).sum(2), 0, 1) ** shin
    return albedo * (amb + diff * dif)[..., None] + 255.0 * spec * sp[..., None]


def frac_to_angle(f, sweep=SWEEP):
    return math.radians(-90 - sweep / 2 + sweep * f)


def noise(w, h, seed, blur=1.0, amp=1.0):
    rng = np.random.RandomState(seed)
    a = rng.randn(h, w).astype(np.float32)
    im = Image.fromarray(np.clip(a * 40 + 128, 0, 255).astype(np.uint8), "L")
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return (np.asarray(im, np.float32) - 128.0) / 128.0 * amp


# ------------------------------------------------------------------------------------------------------------------
# Hardware
# ------------------------------------------------------------------------------------------------------------------
_red_cache = {}


def red_knob_base(size):
    """The photo's knob: a glossy red cap, a tall skirt of fine flutes, a flat top, lit from the top left."""
    if size in _red_cache:
        return _red_cache[size]
    big = size * SS
    c = big / 2.0
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    dx, dy = xx + 0.5 - c, yy + 0.5 - c
    r = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    R0 = big * 0.46
    groove = (0.5 - 0.5 * np.cos(40 * th)) ** 2
    Rs = R0 * (1 - 0.030 * groove)
    inside = np.clip((Rs - r) / 1.6 + 0.5, 0, 1)
    Rt = R0 * 0.80
    skirt = np.clip((Rs - r) / np.maximum(Rs - Rt, 1), 0, 1)
    h = 0.22 * big * (1 - (1 - skirt) ** 1.5)
    h = h - 0.030 * big * groove * (r > Rt * 0.96)
    h = h + 0.012 * big * np.exp(-((r - Rt) / (0.030 * big)) ** 2)
    h = h + 0.010 * big * np.sqrt(np.clip(1 - (r / Rt) ** 2, 0, 1))
    k = np.array((0.25, 0.5, 0.25), np.float32)
    for ax in (0, 1):
        h = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), ax, h)
    alb = np.zeros((big, big, 3), np.float32) + np.array(RED, np.float32)
    top = r < Rt
    alb[top] = np.array((226, 44, 44), np.float32)
    rgb = lit(h, alb, amb=0.50, diff=0.80, spec=0.30, shin=14.0)
    sheen = np.exp(-(((dx + 0.12 * big) / (0.16 * big)) ** 2 + ((dy + 0.16 * big) / (0.10 * big)) ** 2))
    rgb += 14 * sheen[..., None] * top[..., None]
    rim = np.clip(1 - np.abs(r - Rs * 0.98) / (0.014 * big), 0, 1) * (1 - groove) * np.clip(-(dx + dy) / (r + 1), 0, 1)
    rgb += 30 * rim[..., None]
    im = np.dstack([np.clip(rgb, 0, 255), inside * 255]).astype(np.uint8)
    knob = Image.fromarray(im, "RGBA")
    sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([c - R0 + 2, c - R0 + big * 0.04, c + R0 + big * 0.04, c + R0 + big * 0.07], fill=(0, 0, 0, 105))
    sh = sh.filter(ImageFilter.GaussianBlur(big * 0.035))
    out = Image.alpha_composite(sh, knob)
    _red_cache[size] = out
    return out


def _pointer(d, c, ang, r0, r1, pw, col=(248, 246, 240, 255)):
    ux, uy = math.cos(ang), math.sin(ang)
    p0 = (c + ux * r0, c + uy * r0)
    p1 = (c + ux * r1, c + uy * r1)
    d.line([(p0[0] + 1.2, p0[1] + 1.6), (p1[0] + 1.2, p1[1] + 1.6)], fill=(0, 0, 0, 90), width=int(pw))
    d.line([p0, p1], fill=col, width=int(pw))


def red_strip(size, frames, positions=None):
    base = red_knob_base(size)
    big = size * SS
    c = big / 2.0
    R0 = big * 0.46
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    pw = max(2.4 * SS, big * 0.034)
    for fi in range(frames):
        f = positions[fi] if positions is not None else (fi / (frames - 1) if frames > 1 else 0)
        im = base.copy()
        _pointer(ImageDraw.Draw(im), c, frac_to_angle(f), R0 * 0.30, R0 * 0.76, pw)
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip


def deck_knob_base(size):
    """Calmer than the face: charcoal, the same flutes, a red pointer so it still belongs to this pedal."""
    big = size * SS
    c = big / 2.0
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    dx, dy = xx + 0.5 - c, yy + 0.5 - c
    r = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    R0 = big * 0.455
    groove = (0.5 - 0.5 * np.cos(18 * th)) ** 2
    Rs = R0 * (1 - 0.028 * groove)
    inside = np.clip((Rs - r) / 1.5 + 0.5, 0, 1)
    Rt = R0 * 0.72
    skirt = np.clip((Rs - r) / np.maximum(Rs - Rt, 1), 0, 1)
    h = 0.18 * big * (1 - (1 - skirt) ** 1.6)
    h = h - 0.018 * big * groove * (r > Rt)
    h = h + 0.010 * big * np.sqrt(np.clip(1 - (r / max(Rt, 1)) ** 2, 0, 1))
    alb = np.zeros((big, big, 3), np.float32) + np.array((32, 32, 36), np.float32)
    rgb = lit(h, alb, amb=0.42, diff=0.9, spec=0.28, shin=16.0)
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), inside * 255]).astype(np.uint8), "RGBA")
    return im


def deck_strip(size, frames, positions=None):
    base = deck_knob_base(size)
    big = size * SS
    c = big / 2.0
    R0 = big * 0.455
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    pw = max(2.2 * SS, big * 0.04)
    for fi in range(frames):
        f = positions[fi] if positions is not None else (fi / (frames - 1) if frames > 1 else 0.5)
        im = base.copy()
        _pointer(ImageDraw.Draw(im), c, frac_to_angle(f), R0 * 0.18, R0 * 0.86, pw, rgba(RED_HI))
        strip.paste(downsample(im, size, size), (0, fi * size))
    return strip


def chicken_strip(size):
    """A blue chickenhead, shaded like the red knobs: a knurled round skirt, a raised glossy beak that tapers to a
    blunt tip, a white line inlaid along its top. Lit from the top left in every frame (the light does not turn
    with the knob). The beak parks on each of the four wave marks above it: ramp up, ramp down, triangle, square."""
    angs = [math.atan2(dy, dx) for dx, dy in ICON_OFF]
    big = size * SS
    c = big / 2.0
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    dx, dy = xx + 0.5 - c, yy + 0.5 - c
    r = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    out = Image.new("RGBA", (size, size * len(angs)), (0, 0, 0, 0))

    def smooth(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0, 1)
        return t * t * (3 - 2 * t)

    # the skirt: a round base, fine knurls on its rim, a soft bevel up to a low flat shoulder
    Rs = big * 0.30
    knurl = (0.5 - 0.5 * np.cos(44 * th)) ** 2
    Rk = Rs * (1 - 0.022 * knurl)
    skirt_in = np.clip((Rk - r) / 1.4 + 0.5, 0, 1)
    h_skirt = 0.075 * big * smooth(0, 0.055 * big, Rk - r) + 0.012 * big * smooth(0, 0.14 * big, Rs * 0.80 - r) \
        - 0.008 * big * knurl * (r > Rs * 0.86)

    for fi, ang in enumerate(angs):
        ux, uy = math.cos(ang), math.sin(ang)
        u = dx * ux + dy * uy            # along the beak
        v = -dx * uy + dy * ux           # across it
        # the body: an uneven capsule, fat round tail behind the shaft, narrow blunt nose at the tip
        ub, ut = -big * 0.17, big * 0.355
        rb, rt = big * 0.165, big * 0.068
        t = np.clip((u - ub) / (ut - ub), 0, 1)
        w = rb + (rt - rb) * t
        d_mid = np.abs(v) - w
        d_tail = np.hypot(u - ub, v) - rb
        d_nose = np.hypot(u - ut, v) - rt
        d = np.where(u < ub, d_tail, np.where(u > ut, d_nose, d_mid))
        body_in = np.clip(-d / 1.4 + 0.5, 0, 1)
        inside = -d
        # a rounded top that rises from the skirt, highest over the shaft and sloping down toward the nose
        crown = 0.20 * big - 0.07 * big * np.clip(u / ut, 0, 1)
        h_body = 0.05 * big + (crown - 0.05 * big) * np.sqrt(smooth(0, 0.085 * big, inside))
        h_body = np.where(inside > -1, h_body, 0)
        h = np.maximum(h_skirt * skirt_in, h_body * body_in)
        for ax in (0, 1):
            h = np.apply_along_axis(lambda q: np.convolve(q, np.array((0.25, 0.5, 0.25), np.float32), mode="same"), ax, h)

        alb = np.zeros((big, big, 3), np.float32) + np.array((26, 120, 186), np.float32)
        on_body = body_in > 0.5
        alb[on_body] = np.array((30, 136, 204), np.float32)
        # the inlaid line: white, along the top of the beak, short of the nose
        line = (np.abs(v) < big * 0.011) & (u > big * 0.02) & (u < ut - big * 0.01)
        alb[line] = np.array((236, 238, 240), np.float32)
        rgb = lit(h, alb, amb=0.46, diff=0.78, spec=0.55, shin=38.0)
        # a crease where the beak meets the shoulder, a hard glint on the top-left of the beak, a rim catch on the skirt
        crease = np.exp(-((d + 0.006 * big) / (0.012 * big)) ** 2) * (r < Rs)
        rgb *= (1 - 0.35 * crease)[..., None]
        glint = np.exp(-(((dx + 0.07 * big) / (0.07 * big)) ** 2 + ((dy + 0.08 * big) / (0.045 * big)) ** 2)) * on_body
        rgb += 70 * glint[..., None]
        rim = np.clip(1 - np.abs(r - Rs * 0.97) / (0.012 * big), 0, 1) * (1 - knurl) * np.clip(-(dx + dy) / (r + 1), 0, 1)
        rgb += 40 * rim[..., None] * (1 - on_body)[..., None]
        alpha = np.maximum(skirt_in, body_in)
        knob = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8), "RGBA")

        # the shadow: the knob's own outline, dropped down and right onto the plate
        sh_mask = Image.fromarray((alpha * 120).astype(np.uint8), "L")
        sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        sh.putalpha(sh_mask)
        off = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        off.paste(sh, (int(big * 0.035), int(big * 0.055)))
        off = off.filter(ImageFilter.GaussianBlur(big * 0.03))
        im = Image.alpha_composite(off, knob)
        out.paste(downsample(im, size, size), (0, fi * size))
    return out


def led_strip(size, colour, lit_flags):
    out = Image.new("RGBA", (size, size * len(lit_flags)), (0, 0, 0, 0))
    big = size * SS
    c = big / 2.0
    for fi, on in enumerate(lit_flags):
        im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([c - big * 0.42, c - big * 0.42, c + big * 0.42, c + big * 0.42], fill=(28, 26, 24, 255))
        d.ellipse([c - big * 0.42, c - big * 0.42, c + big * 0.42, c + big * 0.42], outline=(90, 86, 78, 255), width=max(1, SS))
        yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
        rr = np.hypot(xx + 0.5 - c, yy + 0.5 - c) / (big * 0.28)
        lo = np.array(colour if on else mix(colour, (20, 16, 16), 0.75), np.float32)
        hi = np.array(mix(colour, (255, 236, 220), 0.55) if on else mix(colour, (40, 30, 30), 0.65), np.float32)
        t = np.clip(np.hypot(xx + 0.5 - c * 0.82, yy + 0.5 - c * 0.78) / (big * 0.28), 0, 1)[..., None]
        lens = hi * (1 - t) + lo * t
        a = np.clip((1 - rr) * 8 + 0.5, 0, 1) * 255
        im = Image.alpha_composite(im, Image.fromarray(np.dstack([lens, a]).astype(np.uint8), "RGBA"))
        if on:
            hl = Image.new("RGBA", (big, big), (0, 0, 0, 0))
            ImageDraw.Draw(hl).ellipse([c - big * 0.12, c - big * 0.16, c - big * 0.02, c - big * 0.06], fill=(255, 255, 255, 180))
            im = Image.alpha_composite(im, hl.filter(ImageFilter.GaussianBlur(SS * 0.5)))
        out.paste(downsample(im, size, size), (0, fi * size))
    return out


def chrome_dome(size, pressed):
    """Hex nut, washer, a domed metal button. Pressed sits a little lower and duller."""
    big = size * SS
    c = big / 2.0
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32)
    dx, dy = xx + 0.5 - c, yy + 0.5 - c
    if pressed:
        dy = dy - big * 0.015
    r = np.hypot(dx, dy)
    th = np.arctan2(dy, dx)
    a = big * 0.46
    hexd = r
    nut = np.clip((a - hexd) / 1.6 + 0.5, 0, 1)
    btn_r = big * 0.24
    h = np.clip((a - hexd) / (0.12 * a), 0, 1) ** 0.65 * (0.10 * a)
    dome = np.sqrt(np.clip(1 - (r / btn_r) ** 2, 0, 1))
    h = np.where(r < a * 0.62, 0.16 * a, h)
    h = np.where(r < btn_r, 0.22 * a + (0.16 * a if not pressed else 0.08 * a) * dome, h)
    gy, gx = np.gradient(h)
    n = np.dstack([-gx, -gy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    ny, nx = n[..., 1], n[..., 0]
    env = 0.55 + 0.45 * np.tanh(-ny * 3.5)
    env = env - 0.42 * np.exp(-((ny - 0.15) / 0.11) ** 2)
    env = env + 0.18 * np.exp(-((nx + 0.4) / 0.3) ** 2)
    v = np.clip(env, 0.08, 1) * (188 if not pressed else 150)
    col = np.dstack([v + 28, v + 26, v + 22])
    # the washer: a turned ring, bright at top left, a dark band at the bottom right
    lum = 0.50 + 0.36 * np.cos(th - math.radians(225)) + 0.06 * np.sin(r / big * 160)
    ring = (r >= a * 0.62) & (nut > 0.2)
    col = np.where(ring[..., None], np.dstack([46 + 176 * lum, 46 + 174 * lum, 44 + 168 * lum]), col)
    btn = r < btn_r
    bcol = lit(h, np.zeros_like(col) + np.array((210, 212, 214), np.float32), amb=0.5, diff=0.7, spec=0.65, shin=28)
    if pressed:
        bcol *= 0.82
    col = np.where(btn[..., None], bcol, col)
    im = Image.fromarray(np.dstack([np.clip(col, 0, 255), nut * 255]).astype(np.uint8), "RGBA")
    sh = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([c - a + 4, c - a + 8, c + a + 6, c + a + 14], fill=(0, 0, 0, 140))
    return Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(big * 0.025)), im)


def pill(w, h, title, on, lamp, name, state):
    """A deck switch cell the same size as a knob cell: a round push key with a lamp ring, its name, its state."""
    big = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    c = w * SS / 2
    ky = DKNOB * SS / 2
    R = DKNOB * SS * 0.40
    # lamp ring
    ring = lamp if on else (44, 40, 40)
    d.ellipse([c - R - SS * 4, ky - R - SS * 4, c + R + SS * 4, ky + R + SS * 4], fill=(6, 6, 8, 255))
    d.ellipse([c - R - SS * 3, ky - R - SS * 3, c + R + SS * 3, ky + R + SS * 3], outline=rgba(ring), width=SS * 2)
    if on:
        gl = Image.new("RGBA", big.size, (0, 0, 0, 0))
        ImageDraw.Draw(gl).ellipse([c - R - SS * 6, ky - R - SS * 6, c + R + SS * 6, ky + R + SS * 6],
                                   outline=rgba(lamp, 150), width=SS * 4)
        big = Image.alpha_composite(big, gl.filter(ImageFilter.GaussianBlur(SS * 3)))
        d = ImageDraw.Draw(big)
    # the key: the deck knob's charcoal, domed
    yy, xx = np.mgrid[0:int(R * 2) + 2, 0:int(R * 2) + 2].astype(np.float32)
    rr = np.hypot(xx - R, yy - R) / R
    hgt = np.sqrt(np.clip(1 - rr ** 2, 0, 1)) * R * (0.35 if not on else 0.22)
    rgb = lit(hgt, np.zeros(hgt.shape + (3,), np.float32) + np.array((36, 36, 40), np.float32), amb=0.5, diff=0.8, spec=0.25)
    if on:
        rgb *= 0.85
    a = np.clip((1 - rr) * R / 1.5, 0, 1) * 255
    key = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")
    big.alpha_composite(key, (int(c - R) - 1, int(ky - R) - 1 + (SS if on else 0)))
    d = ImageDraw.Draw(big)
    dot = SS * 4
    d.ellipse([c - dot, ky - dot, c + dot, ky + dot], fill=rgba(lamp if on else (64, 58, 56)))
    # name, as the knob names are drawn, and the state in a value window
    tracked(d, (c, (DKNOB + NAME_DY) * SS), name, font(FONT_SEMI, 15 * SS), rgba(CREAM), track=1.1 * SS)
    vy = (DKNOB + PILL_DY) * SS
    d.rounded_rectangle([c - 56 * SS, vy, c + 56 * SS, vy + VAL_H * SS], radius=4 * SS, fill=(6, 6, 8, 255),
                        outline=(70, 66, 62, 255), width=SS)
    tracked(d, (c, vy + VAL_H * SS / 2), state, font(FONT_SEMI, 15 * SS), rgba(lamp if on else VAL_COL), track=0.6 * SS)
    return downsample(big, w, h)


# ------------------------------------------------------------------------------------------------------------------
# The box
# ------------------------------------------------------------------------------------------------------------------
def hammertone(w, h):
    rng = np.random.RandomState(11)
    n = rng.rand(h // 2, w // 2).astype(np.float32)
    im = Image.fromarray(np.clip(n * 255, 0, 255).astype(np.uint8), "L").resize((w, h), Image.BILINEAR)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(im, np.float32) / 255.0
    speckle = np.clip((a - 0.42) * 3.2, 0, 1)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    light = 0.72 + 0.38 * (1 - xx / w) * (1 - yy / h)
    base = (18 + speckle * 46) * light
    # a few brighter flakes
    flake = (rng.rand(h, w) > 0.985).astype(np.float32) * 28
    base = base + flake
    rgb = np.dstack([base, base * 1.002, base * 1.01])
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def brushed(w, h):
    rng = np.random.RandomState(4)
    row = rng.randn(1, w).astype(np.float32)
    grain = np.repeat(row, h, 0)
    fine = rng.randn(h, w).astype(np.float32) * 0.35
    yy = np.linspace(0, 1, h)[:, None]
    shade = 196 + grain * 4 + fine * 2 + (1 - yy) * 10 - yy * 12
    # a soft reflection across the upper third, like the photo
    band = np.exp(-((yy - 0.22) / 0.12) ** 2) * 8
    shade = shade + band
    rgb = np.dstack([shade, shade * 1.004, shade * 1.012])
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def wave_icon(im, cx, cy, kind, r=14):
    """A black round badge with the wave in white, as printed on the plate. Drawn at 4x for clean edges."""
    S = 4
    n = int(r * 2 + 6) * S
    t = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    c = n / 2
    R = r * S
    d.ellipse([c - R, c - R, c + R, c + R], fill=rgba(INK))
    wcol = (246, 244, 238, 255)
    lw = int(2.4 * S)
    s = R * 0.56
    if kind == "up":
        # a rising ramp: a slope up, then the drop
        d.line([(c - s * 0.80, c + s * 0.60), (c + s * 0.45, c - s * 0.60), (c + s * 0.45, c + s * 0.60)],
               fill=wcol, width=lw, joint="curve")
    elif kind == "down":
        # a falling ramp: the jump up, then the slope down
        d.line([(c - s * 0.45, c + s * 0.60), (c - s * 0.45, c - s * 0.60), (c + s * 0.80, c + s * 0.60)],
               fill=wcol, width=lw, joint="curve")
    elif kind == "tri":
        d.line([(c - s * 0.85, c + s * 0.60), (c, c - s * 0.60), (c + s * 0.85, c + s * 0.60)],
               fill=wcol, width=lw, joint="curve")
    else:
        d.line([(c - s, c + s * 0.45), (c - s * 0.35, c + s * 0.45), (c - s * 0.35, c - s * 0.5),
                (c + s * 0.35, c - s * 0.5), (c + s * 0.35, c + s * 0.45), (c + s, c + s * 0.45)], fill=wcol, width=lw)
    t = t.resize((n // S, n // S), Image.LANCZOS)
    im.alpha_composite(t, (int(round(cx - t.width / 2)), int(round(cy - t.height / 2))))


def draw_pedal(im):
    # contact shadow
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([PX + 8, PY + 10, PX + PW + 10, PY + PH + 12], radius=28, fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    body = hammertone(PW, PH).convert("RGBA")
    mask = Image.new("L", (PW, PH), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, PW - 1, PH - 1], radius=26, fill=255)
    im.paste(body, (PX, PY), mask)
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([PX, PY, PX + PW - 1, PY + PH - 1], radius=26, outline=(70, 70, 72, 180), width=2)

    # the plate
    x0, y0, x1, y1 = fx(PLATE[0]), fy(PLATE[1]), fx(PLATE[2]), fy(PLATE[3])
    pw, ph = int(x1 - x0), int(y1 - y0)
    plate = brushed(pw, ph).convert("RGBA")
    pm = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(pm).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=6, fill=255)
    im.paste(plate, (int(x0), int(y0)), pm)
    d = ImageDraw.Draw(im, "RGBA")
    # the plate's own edge, then the black printed border inset from it, as in the photo
    d.rounded_rectangle([x0, y0, x1, y1], radius=6, outline=(120, 122, 126, 255), width=1)
    d.rounded_rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], radius=8, outline=rgba(INK), width=3)

    # wordmark, then the hand-lettered Greasy where the maker's line sat
    # the hero lettering, as wide as the photo's: about two thirds of the plate
    tracked(d, ((x0 + x1) / 2, fy(0.318)), "SINEWZ", mont(50, 900), rgba(INK), track=4.0)
    g = gc_mark.greasy(54)
    ink = Image.new("RGBA", g.size, rgba(INK))
    ink.putalpha(g)
    im.alpha_composite(ink, (int((x0 + x1) / 2 - g.width / 2), int(fy(0.352))))

    # labels under the knobs, and the two stomp names along the bottom of the plate
    lab = mont(18, 800)
    for (cx, cy), text in ((LEVEL_C, "LEVEL"), (BIAS_C, "BIAS"), (FREQ_C, "FREQ"), (DEPTH_C, "DEPTH")):
        tracked(d, (cx, cy + KNOB / 2 + 15), text, lab, rgba(INK), track=1.4)
    tracked(d, (fx(0.235), fy(0.712)), "VCA / VCF", lab, rgba(INK), track=0.6)
    tracked(d, (fx(0.765), fy(0.712)), "BYPASS", lab, rgba(INK), track=1.2)

    # the four wave marks, above the knob and outside its picture
    for (dx, dy), kind in zip(ICON_OFF, ("up", "down", "tri", "square")):
        wave_icon(im, WAVE_C[0] + dx, WAVE_C[1] + dy, kind, 15)

    # the .wtf crate alone in white, straight on the hammertone between the stomps (user, 2026-12-13: no Greasy here)
    m = gc_mark.crate(58)
    sh = Image.new("RGBA", m.size, (0, 0, 0, 150))
    sh.putalpha(m.point(lambda v: v * 150 // 255))
    sh = sh.filter(ImageFilter.GaussianBlur(1.5))
    logo = Image.new("RGBA", m.size, (244, 242, 236, 255))
    logo.putalpha(m)
    lx, ly = int(fx(0.50) - m.width / 2), int(fy(0.872) - m.height / 2)
    im.alpha_composite(sh, (lx + 1, ly + 2))
    im.alpha_composite(logo, (lx, ly))
    return im


def draw_deck(im):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([DX0 + 4, 16, DX1 + 6, 618], radius=16, fill=(0, 0, 0, 140))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([DX0, 10, DX1, 614], radius=16, fill=rgba(DECK), outline=(58, 60, 64, 255), width=2)
    # a silver hairline, the plate's metal carried over
    d.rounded_rectangle([DX0 + 8, 18, DX1 - 8, 606], radius=12, outline=(150, 152, 156, 90), width=1)
    tracked(d, (DX0 + 22, 40), "SINEW DECK", font(FONT_SEMI, 16), rgba(CREAM), track=2.4, anchor="lm")
    tracked(d, (DX1 - 22, 40), "OURS  ·  NOT ON THE PEDAL", font(FONT_MED, 15), rgba(DECK_LINE), track=1.2, anchor="rm")
    for (title, params), cx in zip(DECK_COLS, COL_CX):
        tracked(d, (cx, 68), title, font(FONT_SEMI, 15), rgba(DECK_LINE), track=2.2)
        for r, p in enumerate(params):
            if p in DECK_NAMES:
                tracked(d, (cx, ROW_CY[r] + DKNOB // 2 + NAME_DY), DECK_NAMES[p], font(FONT_SEMI, 15), rgba(CREAM), track=1.1)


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


def knob_cell_def(strip, size, frames):
    w, h = CELL_W, size + PILL_DY + VAL_H
    kx = (w - size) // 2
    children = [focus_child(w, h),
                entry("knob", "Knob", knob_filmstrip_data(strip, frames), "%d 0 %d %d" % (kx, size, size), "No", "Show", "Always"),
                entry("value", "Label", label("Value", argb(VAL_COL), 16.0),
                      "%d %d %d %d" % ((w - 118) // 2, size + PILL_DY, 118, VAL_H), "No", "Show", "Always")]
    return component_definition(acts(), children, "00000000")


def face_knob_def(strip, size, frames):
    children = [focus_child(size, size),
                entry("knob", "Knob", knob_filmstrip_data(strip, frames), "0 0 %d %d" % (size, size), "No", "Show", "Always")]
    return component_definition(acts(), children, "00000000")


def frames_of(p):
    return len(CHOICES[p]) if p in CHOICES else 127


def face_widgets():
    wg = []
    s = KNOB
    for p, c in (("Level", LEVEL_C), ("Bias", BIAS_C), ("Freq", FREQ_C), ("Depth", DEPTH_C)):
        wg.append(dict(kind="face", param=p, x=int(c[0] - s / 2), y=int(c[1] - s / 2), size=s, strip="red.png", frames=127))
    ws = 80
    wg.append(dict(kind="face", param="Wave", x=int(WAVE_C[0] - ws / 2), y=int(WAVE_C[1] - ws / 2), size=ws,
                   strip="chicken.png", frames=len(ICON_OFF)))
    ls = 26
    wg.append(dict(kind="led", param="Bypass", x=int(LED_C[0] - ls / 2), y=int(LED_C[1] - ls / 2), size=ls,
                   strip="led_run.png", frames=2))
    for p, c in (("Mode", STOMP_L), ("Bypass", STOMP_R)):
        wg.append(dict(kind="button", param=p, x=int(c[0] - NUT / 2), y=int(c[1] - NUT / 2), w=NUT, h=NUT,
                       on="fs_down.png", off="fs_up.png"))
    return wg


def deck_widgets():
    wg = []
    for c, ((title, params), cx) in enumerate(zip(DECK_COLS, COL_CX)):
        for r, p in enumerate(params):
            cy = ROW_CY[r]
            if p in PILLS:
                pw, ph = CELL_W, DKNOB + PILL_DY + VAL_H
                text = {"Mode": "VCA", "Sync": "Free", "Bypass": "Effect on"}[p]
                wg.append(dict(kind="pill", param=p, x=cx - pw // 2, y=cy - DKNOB // 2, w=pw, h=ph,
                               img="pill_" + p.lower(), text=text, col=c))
            else:
                fr = frames_of(p)
                wg.append(dict(kind="knob", param=p, cx=cx, cy=cy, size=DKNOB, frames=fr,
                               strip="deck_%d.png" % fr, col=c))
    return wg


def widget_box(wd):
    k = wd["kind"]
    if k == "knob":
        return wd["cx"] - CELL_W // 2, wd["cy"] - wd["size"] // 2, CELL_W, wd["size"] + PILL_DY + VAL_H
    if k in ("face", "led"):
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
            name = "face_" + wd["strip"].split(".")[0]
            ch.append(entry(p + " face", name, obj(("version", 1), ("handleName", "Data")),
                            "%d %d %d %d" % (wd["x"], wd["y"], wd["size"], wd["size"]), "Yes", "Hide", "Always", remap=remap))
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
                ("componentDefinition", component_definition([], ch, "ff101214", bg_image="bg_pedal.png")),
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
    vf = font(FONT_SEMI, 15)
    for wd in widgets:
        p, k = wd["param"], wd["kind"]
        if k == "knob":
            s = wd["size"]
            fi = int(round(norm_of(p) * (wd["frames"] - 1)))
            im.alpha_composite(frame_of(assets[wd["strip"]], fi, wd["frames"]), (wd["cx"] - s // 2, wd["cy"] - s // 2))
            tracked(d, (wd["cx"], wd["cy"] - s // 2 + s + PILL_DY + VAL_H / 2), DEMO_TEXT.get(p, ""), vf, rgba(VAL_COL), track=0.4)
        elif k == "face":
            fi = int(round(norm_of(p) * (wd["frames"] - 1)))
            im.alpha_composite(frame_of(assets[wd["strip"]], fi, wd["frames"]), (wd["x"], wd["y"]))
        elif k == "pill":
            on = norm_of(p) >= 0.5
            im.alpha_composite(assets[wd["img"] + ("_on.png" if on else "_off.png")], (wd["x"], wd["y"]))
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

    save("red.png", red_strip(KNOB, 127))
    save("chicken.png", chicken_strip(80))
    # Bypass 0 = effect on = lamp lit. Frame 0 lit, frame 1 dark.
    save("led_run.png", led_strip(26, (255, 32, 36), [True, False]))
    save("fs_up.png", downsample(chrome_dome(NUT, False), NUT, NUT))
    save("fs_down.png", downsample(chrome_dome(NUT, True), NUT, NUT))
    for fr in sorted({wd["frames"] for wd in deck_widgets() if wd["kind"] == "knob"}):
        pos = None if fr > 3 else [i / (fr - 1) for i in range(fr)]
        save("deck_%d.png" % fr, deck_strip(DKNOB, fr, pos))
    for wd in deck_widgets():
        if wd["kind"] == "pill":
            q = wd["param"]
            name = {"Mode": "MODE", "Sync": "SYNC", "Bypass": "BYPASS"}[q]
            on_text = {"Mode": "VCF", "Sync": "MPC grid", "Bypass": "Bypassed"}[q]
            lamp = {"Mode": BLUE, "Sync": (236, 176, 64), "Bypass": RED_HI}[q]
            save(wd["img"] + "_off.png", pill(wd["w"], wd["h"], wd["text"], False, lamp, name, wd["text"]))
            save(wd["img"] + "_on.png", pill(wd["w"], wd["h"], on_text, True, lamp, name, on_text))

    bg = Image.new("RGBA", (W, HT), (22, 24, 26, 255))
    draw_pedal(bg)
    draw_deck(bg)
    dd = ImageDraw.Draw(bg, "RGBA")
    for wd in deck_widgets():
        if wd["kind"] == "knob":
            x0 = wd["cx"] - 56
            y0 = wd["cy"] - wd["size"] // 2 + wd["size"] + PILL_DY
            dd.rounded_rectangle([x0, y0, x0 + 112, y0 + VAL_H], radius=4, fill=(6, 6, 8, 255), outline=(70, 66, 62, 255))
    bg.convert("RGB").save(os.path.join(a.out, "bg_pedal.png"), optimize=True)
    assets["bg_pedal.png"] = bg

    bg_bent = bent_board.render_page(bent_spec.SPEC)
    bg_bent.save(os.path.join(a.out, "bg_bent.png"), optimize=True)
    for n, im in bent_board.make_assets(bent_spec.SPEC).items():
        save(n, im)

    defs = {}
    for fr in sorted({wd["frames"] for wd in deck_widgets() if wd["kind"] == "knob"}):
        defs["deck_%d" % fr] = knob_cell_def("deck_%d.png" % fr, DKNOB, fr)
    for wd in face_widgets():
        if wd["kind"] == "face":
            nm = "face_" + wd["strip"].split(".")[0]
            if nm not in defs:
                defs[nm] = face_knob_def(wd["strip"], wd["size"], wd["frames"])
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

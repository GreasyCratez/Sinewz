"""The Sinewz face print: the flat artwork that is laid on the 3D box by tools/render_pedal.py.

    python tools/face_paint.py            writes tools/chassis/face.png (the brushed plate and its black print) and
                                          tools/chassis/face_box.png (the white print on the hammertone paint)

After the silver-plate stompbox in briefs/Sinewz-ref (never shipped): brushed silver with a black printed border
(opened at the top for OUT and IN), the knob names, the four wave badges, VCA / VCF and BYPASS. Ours: the heavy SINEWZ
wordmark, the hand-lettered Greasy where the maker's line sat, and the .wtf record crate alone in white between the
stomps. No maker name, logo or product name. Everything is drawn from code with fixed seeds; nothing is traced.
MIT, (c) 2026 GreasyCratez.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face_geom as G  # noqa: E402
import gc_mark  # noqa: E402

K = 5                                                # texture pixels per face unit
FONT_MONT = os.path.join(HERE, "fonts", "Montserrat-VF.ttf")
INK = (14, 14, 16)
SILVER = (188, 190, 194)
OUT = os.path.join(HERE, "chassis")


def mont(size, weight=800):
    f = ImageFont.truetype(FONT_MONT, int(round(size * K)))
    f.set_variation_by_axes([weight])
    return f


def B(box):
    return [v * K for v in box]


def tracked(d, xy, text, fnt, track=1.2):
    """Text centred on xy (face units), letter spaced."""
    widths = [d.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * K * (len(text) - 1)
    x = xy[0] * K - total / 2
    for ch, w_ in zip(text, widths):
        d.text((x, xy[1] * K), ch, font=fnt, fill=INK, anchor="lm")
        x += w_ + track * K


def brushed(w, h):
    """The plate's metal: fine vertical brushing, barely there (Blender adds the light)."""
    rng = np.random.RandomState(4)

    def streaks(cell_x, cell_y):
        a = rng.rand(h // cell_y + 2, w // cell_x + 2).astype(np.float32)
        im = Image.fromarray((a * 255).astype(np.uint8), "L").resize((w, h), Image.BICUBIC)
        return np.asarray(im, np.float32) / 255.0 - 0.5

    v = streaks(3, 420) * 17 + streaks(11, 900) * 9 + streaks(2, 60) * 7 + streaks(2, 2) * 4
    base = np.array(SILVER, np.float32)[None, None, :] + v[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def wave_badge(im, cx, cy, kind, r):
    """A black round badge with the wave in white, as printed on the plate."""
    d = ImageDraw.Draw(im)
    c, cc, R = cx * K, cy * K, r * K
    d.ellipse([c - R, cc - R, c + R, cc + R], fill=INK)
    white = (246, 244, 238)
    s = R * 0.57
    lw = int(2.7 * K)
    pts = {"up": [(-0.80, 0.60), (0.45, -0.62), (0.45, 0.60)],
           "down": [(-0.45, 0.60), (-0.45, -0.62), (0.80, 0.60)],
           "tri": [(-0.86, 0.58), (0.0, -0.66), (0.86, 0.58)],
           "square": [(-1.0, 0.45), (-0.36, 0.45), (-0.36, -0.52), (0.36, -0.52), (0.36, 0.45), (1.0, 0.45)]}[kind]
    d.line([(c + s * x, cc + s * y) for x, y in pts], fill=white, width=lw, joint="curve")


def plate_print():
    im = brushed(G.FW * K, G.FH * K)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = G.PLATE
    # the black printed border, inset from the plate's edge
    d.rounded_rectangle(B((x0 + 9, y0 + 9, x1 - 9, y1 - 9)), radius=9 * K, outline=INK, width=int(3.2 * K))
    # OUT and IN break the top line, as on the photo
    lab = mont(15.5, 800)
    for cx, word in ((x0 + 40, "OUT"), (x1 - 40, "IN")):
        w = d.textlength(word, font=lab) / K + 10
        d.rectangle(B((cx - w / 2, y0 + 3, cx + w / 2, y0 + 17)), fill=SILVER)
        tracked(d, (cx, y0 + 11.5), word, lab, track=0.6)

    cx = (x0 + x1) / 2
    tracked(d, (cx, 0.318 * G.FH), "SINEWZ", mont(52, 900), track=4.0)
    g = gc_mark.greasy(int(54 * K))
    im.paste(Image.new("RGB", g.size, INK), (int(cx * K - g.width / 2), int(0.352 * G.FH * K)), g)

    name = mont(21, 800)
    for key, (kx, ky) in G.KNOBS.items():
        tracked(d, (kx, ky + G.KNOB_R + 19), key.upper(), name, track=1.5)
    low = mont(19.5, 800)
    tracked(d, (0.235 * G.FW, 0.703 * G.FH), "VCA / VCF", low, track=0.6)
    tracked(d, (0.765 * G.FW, 0.703 * G.FH), "BYPASS", low, track=1.2)

    for (dx, dy), kind in zip(G.ICON_OFF, ("up", "down", "tri", "square")):
        wave_badge(im, G.WAVE[0] + dx, G.WAVE[1] + dy, kind, G.ICON_R)
    return im


def box_print():
    """White ink on the hammertone paint (an L mask over the whole face): the .wtf crate between the stomps."""
    mask = Image.new("L", (G.FW * K, G.FH * K), 0)
    m = gc_mark.crate(int(G.MARK_H * K))
    mask.paste(m, (int(G.MARK[0] * K - m.width / 2), int(G.MARK[1] * K - m.height / 2)), m)
    return mask


def main():
    os.makedirs(OUT, exist_ok=True)
    plate_print().resize((G.FW * 5, G.FH * 5), Image.LANCZOS).save(os.path.join(OUT, "face.png"), optimize=True)
    box_print().save(os.path.join(OUT, "face_box.png"), optimize=True)
    print("face_paint: face.png, face_box.png (%d x %d)" % (G.FW * K, G.FH * K))


if __name__ == "__main__":
    main()

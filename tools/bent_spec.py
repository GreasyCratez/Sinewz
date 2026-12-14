"""bent_spec.py - Sinewz's BENT page. The family's shared board (bent_board.py); this file only says what is on it.

The board is the effect's own: a timing cap for the LFO, the LFO, a VCA, a band-pass, the bias trimpot, the rate LED.
The bends are things you would actually do to that board. Flint solder mask, a pulled sinew in the copper, REV GC-75.

Q-Links in columns: Leak, Fold, Scream, Spit | Starve, Bleed, Chip, BEND.
"""

import bent_board as bb

bb.MASKS.setdefault("flint", dict(
    sub=(36, 38, 44), pour=(78, 82, 92), hi=(118, 124, 136), hi2=(150, 156, 168),
    hatch=(132, 138, 150), panel=(22, 24, 28), line=(236, 236, 232),
    dim=(196, 198, 202), edge=(18, 20, 24), bevel=(96, 102, 112)))

_mascot_mask = bb.mascot_mask


def _sinew_mask(kind, x, y, s=1.0):
    """A tendon pulled taut, a record at the thick end: the sinew the LFO drags through the sound."""
    if kind != "sinew":
        return _mascot_mask(kind, x, y, s)
    from PIL import Image, ImageDraw
    m = Image.new("L", (bb.W * bb.K, bb.H * bb.K), 0)
    d = ImageDraw.Draw(m)
    extras, dots = [], []

    def T(px, py):
        return (x + px * s, y + py * s)

    def poly(points, fill=255):
        d.polygon(bb.pts([T(*q) for q in points]), fill=fill)

    def ell(cx, cy, rx, ry, fill=255):
        a, b = T(cx - rx, cy - ry), T(cx + rx, cy + ry)
        d.ellipse([bb.P(a[0]), bb.P(a[1]), bb.P(b[0]), bb.P(b[1])], fill=fill)

    # the cord, thicker through the middle, pinned at both ends
    poly([(8, 118), (40, 96), (120, 70), (210, 48), (228, 62), (130, 92), (48, 118), (10, 136)])
    ell(16, 128, 14, 10)
    ell(222, 54, 12, 9)
    # the record on the right
    ell(268, 78, 46, 46)
    ell(268, 78, 14, 14, 0)
    ell(268, 78, 6, 6)
    # a groove
    ell(268, 78, 30, 30, 0)
    ell(268, 78, 27, 27)
    extras.append((bb.bezier(T(-10, 150), T(70, 40), T(160, 20), T(240, 8), 28), 2.2))
    dots.append((T(40, 150)[0], T(40, 150)[1], 3.5 * s))
    dots.append((T(90, 158)[0], T(90, 158)[1], 2.5 * s))
    return m, extras, dots


bb.mascot_mask = _sinew_mask

COL_X = (40, 962)
ROW_Y = (44, 186, 328, 470)


def _slot_box(row, col):
    return COL_X[row], ROW_Y[col], bb.SLOT_W, bb.SLOT_H


def _qlink_rects():
    return ["%d %d %d %d" % (x - 6, ROW_Y[0] - 6, bb.SLOT_W + 12, ROW_Y[3] + bb.SLOT_H - ROW_Y[0] + 12) for x in COL_X]


bb.slot_box = _slot_box
bb.qlink_rects = _qlink_rects
bb.SLOT_X = list(COL_X)


def qlink_columns(spec):
    return [[c["param"] for c in spec["top"]], [c["param"] for c in spec["bottom"]]]


LPAD = bb.SLOT_W + 14
RPAD = -14


def lpad(k):
    return (COL_X[0] + LPAD, ROW_Y[k] + bb.SLOT_H + 14)


def rpad(k):
    return (COL_X[1] + RPAD, ROW_Y[k] - 14)


C1 = (470, 130)          # LFO timing cap (LEAK)
U1 = (640, 120)          # LFO
U2 = (820, 250)          # VCA
U3 = (560, 300)          # band-pass
VR1 = (760, 150)         # bias trimpot
D1 = (470, 400)          # rate LED
JP = (800, 420)          # rate-range jumpers (CHIP)


def parts(d, lyr):
    _ = lyr
    bb.electrolytic(d, C1[0], C1[1], 16, "C1 4u7")
    bb.dip(d, U1[0], U1[1], 8, 120, 48, ["LFO", "OP"], print_size=14)
    bb.silk_text(d, (U1[0] - 62, U1[1] - 42), "U1", 14)
    bb.trimpot(d, VR1[0], VR1[1], 26, 20)
    bb.silk_text(d, (VR1[0] - 16, VR1[1] + 22), "VR1 BIAS", 12)
    bb.dip(d, U2[0], U2[1], 8, 110, 46, ["VCA"], print_size=14)
    bb.silk_text(d, (U2[0] - 58, U2[1] - 40), "U2", 14)
    bb.dip(d, U3[0], U3[1], 14, 150, 52, ["BPF", "MFB"], print_size=14)
    bb.silk_text(d, (U3[0] - 76, U3[1] - 44), "U3", 14)
    bb.led(d, D1[0], D1[1], 9, (210, 32, 36))
    bb.silk_text(d, (D1[0] - 22, D1[1] + 16), "D1", 12)
    for k in range(3):
        bb.silk_rect(d, (JP[0] - 34 + k * 34 - 12, JP[1] - 10, JP[0] - 34 + k * 34 + 12, JP[1] + 10), r=3)
    bb.silk_text(d, (JP[0] - 48, JP[1] + 16), "JP1  RATE", 12)
    bb.resistor(d, 700, 400, 860)
    bb.silk_text(d, (740, 418), "R9 BLEED", 12)
    bb.film_box(d, 700, 210, 34, 16, "100n")
    bb.silk_text(d, (684, 228), "C4", 12)


SPEC = dict(
    mask="flint",
    title="SINEWZ",
    rev="REV GC-75",
    mascot=("sinew", 500, 200, 0.85),
    seed=75,
    top=[
        dict(kind="knob", param="Leak", name="Leak", pad_dx=LPAD, to=(C1[0] - 8, C1[1] + 8),
             path=bb.route_hv(lpad(0), (C1[0] - 8, C1[1] + 8))),
        dict(kind="knob", param="Fold", name="Fold", pad_dx=LPAD, to=(U1[0] - 50, U1[1] + 16),
             path=bb.route_hv(lpad(1), (U1[0] - 50, U1[1] + 16))),
        dict(kind="knob", param="Scream", name="Scream", pad_dx=LPAD, to=(U3[0] - 60, U3[1] - 10),
             path=bb.route_hv(lpad(2), (U3[0] - 60, U3[1] - 10))),
        dict(kind="knob", param="Spit", name="Spit", pad_dx=LPAD, to=(U2[0] - 40, U2[1] + 18),
             path=bb.route_hv(lpad(3), (U2[0] - 40, U2[1] + 18))),
    ],
    bottom=[
        dict(kind="knob", param="Starve", name="Starve", pad_dx=RPAD, to=(U2[0] + 50, U2[1] - 16),
             path=bb.route_hv(rpad(0), (U2[0] + 50, U2[1] - 16))),
        dict(kind="knob", param="Bleed", name="Bleed", pad_dx=RPAD, to=(780, 400),
             path=bb.route_hv(rpad(1), (780, 400))),
        dict(kind="seg", param="Chip", name="Chip", options=["Stock", "Wide", "Chaos"]),
        dict(kind="toggle", param="Bend", name="BEND"),
    ],
    traces=[
        [(C1[0] + 16, C1[1]), (U1[0] - 60, U1[1])],
        [(U1[0] + 60, U1[1] + 10), (U2[0] - 55, U2[1] - 10)],
        [(U1[0] + 20, U1[1] + 24), (U3[0] - 20, U3[1] - 26)],
        [(VR1[0] - 14, VR1[1] + 8), (U3[0] + 40, U3[1] - 26)],
        [(U3[0] + 70, U3[1]), (U2[0] - 20, U2[1] + 20)],
        [(U2[0], U2[1] + 24), (D1[0] + 8, D1[1] - 8)],
    ],
    parts=parts,
    tape=[(430, 460, 64, 18, -6, 75)],
    wires=[
        ((C1[0] + 10, C1[1] - 8), (430, 70), (600, 70), (U1[0] - 20, U1[1] - 20), (210, 40, 40)),
        ((U3[0] + 40, U3[1] + 24), (640, 380), (800, 380), (U2[0] - 10, U2[1] + 20), (40, 160, 220)),
        ((U2[0] + 40, U2[1] + 16), (900, 320), (900, 200), (U2[0] + 40, U2[1] - 16), (200, 60, 40)),
    ],
    leads=[((U2[0] - 30, U2[1] + 8), (U2[0] + 30, U2[1] + 22), 16, 140, (220, 48, 40), 40)],
    glue=[(C1[0], C1[1], 28, 20)],
    kapton=[(U3[0] + 20, U3[1] + 30, 70, 14, -4, 21)],
    sticker=(860, 340),
    notes=[
        (400, 168, "leaky timing cap", 18, -4),
        (500, 200, "diode fold on the LFO", 17, 2),
        (430, 340, "Q pushed to the whistle", 17, -2),
        (620, 250, "cold joint, it spits", 17, 3),
        (620, 168, "starve the rail", 16, -2),
        (700, 450, "resistor across the VCA", 16, 2),
        (820, 470, "swap the timing R", 16, -2),
    ],
    arrows=[[(900, 540), (930, 528), (960, 510)]],
    skulls=[(1140, 130, 10)],
    stars=[(360, 250)],
    tag=(840, 500),
    legend=(360, 570),
)

PRODUCT = "Sinewz"
TABS = ["PEDAL", "BENT"]
ACTIVE = 1
DEMO = {"Leak": (0.25, "25 %"), "Fold": (0.4, "40 %"), "Scream": (0.55, "55 %"), "Spit": (0.0, "Off"),
        "Starve": (0.2, "20 %"), "Bleed": (0.3, "30 %"), "Chip": (0, ""), "Bend": (1, "")}

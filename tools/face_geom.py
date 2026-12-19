"""Sinewz face geometry, shared by the painter (face_paint.py), the 3D bake (render_pedal.py) and the skin
(make_skin.py). No dependencies.

Face units: 408 wide x 604 tall, origin top left, the same units the 0.2.0 flat face was drawn in (measured off the
reference photo, briefs/Sinewz-ref, never shipped): the portrait stompbox seen straight down.
Model space (Blender): inches, x to the right, y to the back (top of the pedal), z up, origin under the box's centre.
"""
FW, FH = 408, 604
PED_W = 3.15                         # inches across
PED_L = PED_W * FH / FW              # 4.66 long
H = 1.25                             # box height
UNIT = PED_W / FW                    # inches per face unit
CORNER = 30                          # the box's rounded corners, face units

PLATE = (0.048 * FW, 0.050 * FH, 0.952 * FW, 0.745 * FH)     # the brushed silver plate
PLATE_R = 9
PLATE_T = 0.016                      # inches: the plate stands this much proud of the paint

KNOB_R = 44                          # the red knobs' skirt, face units
LEVEL = (0.300 * FW, 0.132 * FH)
BIAS = (0.700 * FW, 0.132 * FH)
FREQ = (0.205 * FW, 0.468 * FH)
DEPTH = (0.795 * FW, 0.468 * FH)
KNOBS = {"Level": LEVEL, "Bias": BIAS, "Freq": FREQ, "Depth": DEPTH}
LED = (0.500 * FW, 0.470 * FH)
LED_R = 9.0
WAVE = (0.500 * FW, 0.665 * FH)
# ramp up, ramp down, triangle, square: four black badges on an arc above the knob (offsets from WAVE, face units)
ICON_OFF = ((-66, -36), (-25, -64), (25, -64), (66, -36))
ICON_R = 15
STOMPS = {"Mode": (0.236 * FW, 0.872 * FH), "Bypass": (0.764 * FW, 0.872 * FH)}
MARK = (0.500 * FW, 0.872 * FH)      # the .wtf crate, between the stomps
MARK_H = 86
JACK_V = 0.165 * FH                  # the signal jacks, both sides
DC_V = 0.400 * FH                    # the power socket, left side


def model_xy(u, v):
    """Face units -> model x, y."""
    return (u - FW / 2.0) * UNIT, (FH / 2.0 - v) * UNIT

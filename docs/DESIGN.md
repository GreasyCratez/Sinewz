# Sinewz

A scanning band-pass and a chop on one LFO, for an MPC. The face follows the silver-plate stompbox in
`briefs/Sinewz-ref/photo_front.jpg`. The circuit it is modelled on was published as a guitar-effects processor in
Practical Electronics (Roy Gwinn, July 1975) and later built as a stompbox with the same four knobs, a four-way wave knob,
and two stomps. Name, wordmark and mark are ours.

Tone3000, 2026-12-13: nothing useful to capture. The effect is an LFO, so a NAM or an IR would freeze one moment of
a sweep. Not downloaded.

## 3D face, 2026-12-18 (0.3.0)

Skin only. The same face made 3D (handbook `pedal-3d-process.md` and `desk-and-margins.md`): no parameter, order, uid,
Knob FX or Q-Link change.

| Part | How it is made |
|---|---|
| Plates | `tools/render_pedal.py` (Blender 5, path traced), checked in under `tools/chassis/`, so the build needs no Blender |
| Positions | `tools/face_geom.py`, in the 0.2.0 face's own units (408 x 604), so everything stayed where it was |
| Print | `tools/face_paint.py`: brushed silver plate, black border now opened for OUT and IN as on the photo, names, four wave badges, SINEWZ, lettered Greasy; the white .wtf crate on the paint |
| Box | Black hammertone (cell bump and grey flecks), rounded corners, the plate standing proud; two signal jacks and a power socket in the side walls |
| Knobs | Red: knurled skirt, shoulder, rimmed top. Blue: knurled skirt, cupped hub, short beak with its white line, long flat tail (closer to the photo than 0.2.0) |
| Live on the pedal | Red pointers as film strips in the plate's perspective; the chickenhead and both footswitches as rendered patches; the lamp as a 2D lens in its 3D bezel |
| Desk | `tools/desk_wood.py` (byte copy of the house `desk_wood.py`), mapped at three quarters size under this pedal |
| Deck | A black hammertone sheet with the brushed plate as its name strip; the pedal's knob moulded in charcoal with a red pointer; rendered push keys in lamp rings. Live values are height 26 |

Bake order: `face_paint.py`, `desk_wood.py --out tools/chassis`, then `blender -b -P tools/render_pedal.py` with
`-- --desk`, `-- --parts`, and with no argument (`--cpu` when the GPU is busy).

Still different from the photo: the lamp does not blink with the LFO; the stomps are round (no hex nut), as since 0.1.1;
the jacks are our own placing. Built and tested offline; not installed, not seen on the MPC screen.

## What the photo shows, and what we drew

| | The pedal | Ours |
|---|---|---|
| Box | Portrait hammertone, rounded corners, black | Same finish, lit from the top left, a contact shadow |
| Plate | Brushed silver, black border, inset | Brushed grain, a soft reflection, black border |
| Knobs | Four glossy red caps, fine vertical flutes, white line on the flat top | The same cap, 40 flutes, satin, white line, 300° from 7 o'clock |
| Wave knob | Blue chickenhead, four wave marks printed as black round badges: ramp up, ramp down, triangle, square | The same knob, four parks on four black badges in the same order (0.2.0; 0.1.x had three: arch, peak, square) |
| Lamp | Red dome between the lower knobs. On the pedal it blinks with the LFO | Lit while the effect is on, dark in bypass. The screen cannot follow an LFO without a thread, so the lamp shows the right stomp |
| Stomps | Two round chrome stomps. Left is VCA/VCF, right is bypass | Round chrome on a turned washer (0.1.1; 0.1.0 drew hex nuts). The left stomp is the mode (down is VCF). The red lamp follows the right stomp |
| Lettering | Heavy condensed wordmark, a small-caps maker line, knob names in the same black | SINEWZ in Montserrat, the hand-lettered Greasy under it, knob names in the same black |
| Window | A small four-colour mark between the stomps | The .wtf crate alone in white, 58 px, straight on the hammertone, no window, no lettered Greasy (user, 2026-12-13) |
| Deck | Not on the pedal | Four columns, marked OURS. Charcoal knobs, a red pointer |

Still different, and why: the lamp does not pulse (no live meter without a screen thread). The stomps are on the
screen, so they read as pressed or not; the real ones are only hardware. Knob angles in the preview are the Init
patch, not the angle in the photo.

## Reskin 2026-12-13 (0.1.1)

The user called 0.1.0 ugly. Fixed against the photo: the wordmark was crammed between the knobs at 30 px (now the
hero lettering, two thirds of the plate, with the lettered Greasy 54 px under it); knobs bigger and placed as in the
photo; plate lighter and matte with the printed black border inset; hex stomps became round chrome; the badge
went (the user asked for the logo in white and no square: the full mark now sits on the box between the stomps); the wave marks became black badges; a stray white line on the box top was removed.
Deck: Mode / Sync / Bypass were big boxes of different weight; now keys the size of a knob, with name and state
like the knobs. The footer that ran into the border is gone. BENT: the overlapping C1 silk text was removed.
Q-Links.json is byte-identical to 0.1.0.

## The sound (our reading; the article gives the topology, not these numbers)

- **Freq** free-runs from 0.18 Hz to about 640 Hz. The top third is audio-rate, which is where the chop grows
  sidebands and the band-pass grows a second tone. Sync, on the deck, quantises that knob to note divisions while
  the MPC is playing, and falls back to the free rate when it is not.
- **Bias** in VCF is the filter centre. Register picks the range: Low 42 Hz–780 Hz (the old bass-locked sweep),
  Wide 90 Hz–4.6 kHz (the one the later stompbox made musical; this is Init), High 180 Hz–7.8 kHz.
- **Depth** swings that centre by up to ±2.55 octaves, or opens and shuts the VCA.
- **VCF** is a Chamberlin band-pass, coefficients every sample (the rate is audio, so a per-block update would miss
  it). Peak gain stays near unity as Q rises; Dirt shifts the cutoff with the signal, the stand-in for a JFET used
  as a resistor. Reso runs Q from 0.9 to about 10. The pedal's resonance was fixed; the knob is ours.
- **VCA** sits as open as Bias, then the LFO multiplies. A square wave is a gate. The ramps and the triangle can dip
  past zero and flip phase at full depth; that is ours, not claimed for the pedal. Bias also pushes the drive, which is the "bias is the distortion" of the VCA mode.
- **Level** is the effect's output, ±12 dB, and it does nothing in bypass. At 64 the Init patch is about as loud
  as bypass. **Mix** at 127 is the pedal (all effect).
- **Smooth** rounds the LFO. Zero is the hard edge.
- **Shape** curves the ramps and skews the triangle toward a ramp. Noon is the shape drawn on the plate. On the square it sets the pulse width.
- **Width** delays the right channel's LFO. Zero keeps a mono source mono.

Bypass, once the short ramp has settled, is the input sample for sample. Bend Off never reads the bend knobs and
is bit-identical to the stock path.

## BENT (REV GC-75, flint, a sinew)

| Bend | On the board | What you hear |
|---|---|---|
| Leak | a resistor across the LFO timing cap | the rate wanders and the wave sags |
| Fold | two diodes on the LFO output | the wave folds back on itself |
| Scream | the band-pass feedback cranked | Q climbs toward a whistle |
| Spit | a cold joint on the VCA | short dropouts |
| Starve | the rail sagging with the signal | it ducks and browns out when you play hard |
| Bleed | a resistor across the VCA | the chop never quite closes |
| Chip | the timing resistor | Stock / Wide (rate ×4) / Chaos (the phase jumps) |
| Bend | the master | down = the stock pedal |

## Pages and Q-Links

PEDAL is the face (touch) plus the deck (the sixteen Q-Links, four columns). BENT is two columns. The face is not
inside a Q-Link frame, so the frame never cuts the wordmark.

Knob FX, permanent with this version: Freq, Depth, Mix; SHIFT Bias, Mode, Reso. Init is engaged, VCF, free-running,
so those six knobs are a working pedal.

## Not on the pedal, and not claimed

The exact capacitor values, the diode drops and the measured frequency ends are not in front of us. Every number
above is our reading, checked by the tests in `tests/dsp_test.cpp` (a band-pass rejects a note an octave below its
centre by about 30 dB; a square VCA spends time open and time shut; an audio-rate VCA throws sidebands; bypass and
Bend Off are bit-identical). Not heard on an MPC yet.

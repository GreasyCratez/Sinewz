# Sinewz

![Sinewz](docs/screenshots/sinewz.png)

A scanning band-pass and a chop for Akai MPC standalones, by GreasyCratez. One LFO. In VCF it sweeps a
dirty band-pass (the vowel, the wah, the second tone when the rate climbs). In VCA it throbs, gates, and at audio
rates throws sidebands. Modelled on the 1975 guitar-effects processor and the later silver-plate stompbox: Level,
Bias, Freq, Depth, a four-way wave knob (ramp up, ramp down, triangle, square), and two stomps.

Status: 0.3.0 (2026-12-18): skin only, the pedal as a 3D object on a butcher-block desk with the deck beside it.
Built and tested offline; tested on the MPC Key 61 (MPC OS 3.11.0.12), 2026-12-19.

Needs MPC OS 3.10.1 or later, with External plugins enabled (Preferences → Enhancements (Beta) → Enable Enhancements
and External Plugin Support). It also runs on the MPC Sample as Knob FX (firmware v1.4.0 or later; MIDI Config →
Dev Enhancements (Beta) → Custom Plug-In Support). Copy the `GreasyCratez - VST - Sinewz` folder into `VST2 Plugins`
on a drive. It does not run as an instrument.

## Pages

- **PEDAL**: the box on the left (touch the red knobs, the blue wave knob, the two stomps), rendered in 3D on a
  wooden desk. The red lamp is lit while the effect is on. On the right, the deck, marked OURS, four Q-Link columns.
  Mode, Sync and Bypass on the deck are round keys with a lamp ring and their state in the value window.
- **BENT**: the same circuit after a bender got to it. Down = the stock pedal, bit for bit.

## Controls

| Q-Link column | Top to bottom |
|---|---|
| A SWEEP | Freq, Depth, Bias, Level |
| B PATH | Wave, Mode, Mix, Reso |
| C GRIT | Drive, Dirt, Shape, Range |
| D ROOM | Width, Sync, Smooth, Bypass |
| BENT left | Leak, Fold, Scream, Spit |
| BENT right | Starve, Bleed, Chip, BEND |

- **Freq**: 0.18 Hz up to about 640 Hz. The top of the knob is audio-rate. **Sync** locks it to the MPC's grid while the transport plays (8 bars down to 1/32, with triplets) and falls back to the free rate when it does not.
- **Depth**: how far the sweep or the chop goes. **Bias**: in VCF, the centre of the sweep; in VCA, how open it sits, and how dirty.
- **Wave**: Ramp Up, Ramp Down, Triangle, Square, the four marks around the blue knob, left to right as on the pedal. **Shape** (noon = as drawn) curves the ramps, skews the triangle, or sets the square's width.
- **Mode**: the left stomp. VCF scans. VCA chops. Ours, not the pedal's: with the ramps and the triangle at full depth, the chop dips past zero and flips phase.
- **Bypass**: the right stomp. Once it has settled, the output is the input, sample for sample. The lamp follows this, not the LFO (the screen has no live meter).
- **Level**: the effect's volume, ±12 dB. Noon on Init is about as loud as bypass. It does nothing while bypassed.
- **Mix**: 100 % is the pedal. **Reso**: the band-pass bite (the pedal's was fixed). **Drive** / **Dirt**: into the grit. **Range**: Low is the old bass-locked sweep, Wide is Init, High sits up top. **Width**: the right side's LFO, late. **Smooth**: rounds the wave.

## Programs

Init (a slow vowel sweep, engaged), Slow Throb, Vowel Scan, Bass Lock, Hard Scan, Gate Chop, Soft Trem, Bias Slam,
Audio Ring, Phase Ring, Saw Pull, Wide Throb, On The Grid, Almost Still, and four Bent programs.

## MPC Sample (Knob FX)

Short name SINEWZ. Program 0 is engaged and audible with only these six knobs.

| Knob | Normal | SHIFT |
|---|---|---|
| 1 | Freq | Bias |
| 2 | Depth | Mode (VCA / VCF, flips at half a turn) |
| 3 | Mix | Reso |

Init: VCF, Freq about 1.6 Hz, Depth 65 %, Bias near 780 Hz, Mix 100 %, Reso Q about 2, bypass off.

## Measured (this PC, offline)

- A fixed band-pass at 1 kHz rejects a 120 Hz sine by about 31 dB.
- A full-depth square VCA spends roughly 60 % of the time shut and 30 % open.
- A triangle VCA at audio rate throws sidebands around the note.
- Bypass, after a few dozen milliseconds, matches the input sample for sample. Bend Off matches the stock path bit for bit, whatever the bend knobs say.
- K-weighted against bypass (the house check): Init is −1.0 dB on a plucked saw and +1.9 dB on a pad. Every program sits between −3.7 and +3.4 dB. Peaks stay under 0.9.
- The heavy path (audio-rate, resonance up, bends on) is about 0.5 % of one core here. On the MPC's ARM, expect the low single digits. Nothing is allocated in the audio callback.

## Not implemented

The article's exact part values were not measured on a unit. The ranges above are our reading (`docs/DESIGN.md`).
The lamp shows bypass, not the LFO. No MIDI CC chart of our own: the knobs are 0–127, noon at 64.

## Build

`python tools/build_all.py` from this folder. The install folder is `build/GreasyCratez - VST - Sinewz`.
The 3D plates are checked in under `tools/chassis/`, so the build needs no Blender. To bake them again (Blender 5.x):
`python tools/face_paint.py`, `python tools/desk_wood.py --out tools/chassis`, then `blender -b -P
tools/render_pedal.py` three times: `-- --desk`, `-- --parts`, and with no argument for the pedal.

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez).

## Licence

MIT licence. Copyright (c) 2026 GreasyCratez. No third-party DSP code; Barlow Semi Condensed, Barlow Black Italic,
Montserrat and Sedgwick Ave (OFL, licences in `tools/fonts/`) are used for the skin art.

## Changes

* **0.3.0** (2026-12-18): Skin only: a 3D pedal skin. A rendered black hammertone box with a brushed silver plate, real 3D knobs, chickenhead and footswitches, on a butcher-block desk with the deck beside it. No parameter, Q-Link or sound change.
* **0.2.0** (2026-12-14): Wave has the pedal's four positions: Ramp Up, Ramp Down, Triangle, Square (was Arch, Peak, Square). Init is Triangle (was Peak, the same shape). Programs that used Arch now use Triangle with Smooth up; Saw Pull uses Ramp Up; Bent: Leak uses Ramp Down. A project saved with 0.1.x may open on a different wave.
* **0.1.1** (2026-12-13): Skin only: the face re-laid from the photo, the deck switches drawn as keys. No parameter or sound change.
* **0.1.0** (2026-12-13): First build.

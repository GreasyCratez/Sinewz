// sinew_params.h - Sinewz parameter list.
//
// SPDX-License-Identifier: MIT
//
// PARAMETER ORDER IS FROZEN once released (saved projects, the skin, the Q-Links and the MPC Sample Knob FX map
// depend on it). Only ever append, after BENT.
//
// The pedal has no MIDI, so the knobs use the family's 0..127 scale (noon = 64).

#pragma once

namespace snw {

enum P
{
    kLevel,                                         // output level of the effect. Parameter 0 is nudged on load: harmless.
    // --- the face, left strip then right strip, top to bottom -------------------------------------------------------
    kBias,                                          // VCF: filter centre. VCA: how open, and how dirty.
    kFreq,                                          // LFO rate, or a note division when Sync is on
    kDepth,                                         // how far the LFO swings the filter or the level
    kWave,                                          // Ramp Up / Ramp Down / Triangle / Square, the four marks around the blue knob
    kMode,                                          // 0 = VCA (chop), 1 = VCF (scan). The left stomp.
    kBypass,                                        // 1 = true bypass. The right stomp. Default is the effect.
    // --- ours, on the deck (not on the pedal) -------------------------------------------------------------------------
    kMix,                                           // dry/wet. 127 = the pedal, which is all effect.
    kReso,                                          // band-pass bite. The pedal's resonance is fixed; this opens it.
    kDrive,                                         // input gain into the grit. Noon is unity.
    kDirt,                                          // the uneven cutoff / the VCA's bend. 0 is cleaner.
    kWidth,                                         // the right channel's LFO, late on the left one's. 0 = mono.
    kShape,                                         // noon = the drawn wave. Left bends toward a falling ramp, right a rising one.
    kRegister,                                      // Low = the old bass-locked sweep. Wide = musical. High = bright.
    kSync,                                          // follow the MPC's tempo while it plays
    kSmooth,                                        // rounds the LFO. 0 is the hard edge.
    // --- BENT: bends on this circuit, inert while Bend is down --------------------------------------------------------
    kBLeak, kBStarve, kBScream, kBFold, kBSpit, kBBleed, kBChip, kBend,
    kNumParams
};

}  // namespace snw

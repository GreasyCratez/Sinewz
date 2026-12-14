// sinew_map.h - defaults and factory programs. Shared with the tests.
//
// SPDX-License-Identifier: MIT

#pragma once

#include "sinew_engine.h"

#include <vector>

namespace snw {

struct KV { int p; float v; };
struct ProgDef { const char* name; std::vector<KV> kv; };

// Constructor defaults. Program 0 (Init) leaves these alone, so a Sample user with six knobs gets this patch:
// VCF, engaged, free-running, full wet.
inline const float kDef[kNumParams] = {
    64,                 // Level
    70, 34, 82,         // Bias, Freq, Depth
    2, 1, 0,            // Wave Triangle, Mode VCF, Bypass off
    127, 46, 64, 24,    // Mix, Reso, Drive, Dirt
    0, 64, 1, 0, 16,    // Width, Shape, Register Wide, Sync off, Smooth
    0, 0, 0, 0, 0, 0, 0, 0   // bends, Bend off
};

inline Settings toSettings(const float* v)
{
    Settings s;
    s.level = v[kLevel];
    s.bias = v[kBias];
    s.freq = v[kFreq];
    s.depth = v[kDepth];
    s.wave = (int)v[kWave];
    s.mode = (int)v[kMode];
    s.bypass = (int)v[kBypass];
    s.mix = v[kMix];
    s.reso = v[kReso];
    s.drive = v[kDrive];
    s.dirt = v[kDirt];
    s.width = v[kWidth];
    s.shape = v[kShape];
    s.register_ = (int)v[kRegister];
    s.sync = (int)v[kSync];
    s.smooth = v[kSmooth];
    s.bLeak = v[kBLeak];
    s.bStarve = v[kBStarve];
    s.bScream = v[kBScream];
    s.bFold = v[kBFold];
    s.bSpit = v[kBSpit];
    s.bBleed = v[kBBleed];
    s.bChip = (int)v[kBChip];
    s.bend = (int)v[kBend];
    return s;
}

inline const std::vector<ProgDef>& programs()
{
    static const std::vector<ProgDef> p = {
        { "Init", {} },
        { "Slow Throb", { { kFreq, 18 }, { kDepth, 96 }, { kBias, 66 }, { kReso, 58 }, { kWave, 2 } } },
        { "Vowel Scan", { { kFreq, 28 }, { kDepth, 74 }, { kBias, 84 }, { kReso, 86 }, { kDirt, 18 }, { kLevel, 78 } } },
        { "Bass Lock", { { kRegister, 0 }, { kBias, 48 }, { kFreq, 22 }, { kDepth, 100 }, { kReso, 64 }, { kLevel, 58 } } },
        { "Hard Scan", { { kWave, 3 }, { kFreq, 42 }, { kDepth, 108 }, { kReso, 40 }, { kSmooth, 4 }, { kBias, 62 }, { kLevel, 52 } } },
        { "Gate Chop", { { kMode, 0 }, { kWave, 3 }, { kFreq, 36 }, { kDepth, 120 }, { kBias, 58 }, { kDirt, 10 }, { kSmooth, 2 }, { kLevel, 86 } } },
        { "Soft Trem", { { kMode, 0 }, { kWave, 2 }, { kSmooth, 70 }, { kFreq, 30 }, { kDepth, 64 }, { kBias, 96 }, { kDirt, 8 }, { kLevel, 46 } } },
        { "Bias Slam", { { kMode, 0 }, { kBias, 118 }, { kDepth, 36 }, { kDirt, 70 }, { kDrive, 64 }, { kWave, 2 }, { kLevel, 36 } } },
        { "Audio Ring", { { kMode, 0 }, { kFreq, 108 }, { kDepth, 120 }, { kBias, 46 }, { kWave, 2 }, { kDirt, 30 }, { kLevel, 86 } } },
        { "Phase Ring", { { kMode, 1 }, { kFreq, 112 }, { kDepth, 110 }, { kReso, 78 }, { kBias, 76 }, { kDirt, 36 }, { kLevel, 84 } } },
        { "Saw Pull", { { kWave, 0 }, { kFreq, 26 }, { kDepth, 92 }, { kBias, 64 }, { kReso, 52 } } },
        { "Wide Throb", { { kWidth, 96 }, { kFreq, 32 }, { kDepth, 88 }, { kWave, 2 }, { kSmooth, 60 }, { kBias, 72 } } },
        { "On The Grid", { { kSync, 1 }, { kFreq, 64 }, { kDepth, 100 }, { kWave, 3 }, { kSmooth, 6 }, { kBias, 68 } } },
        { "Almost Still", { { kDepth, 8 }, { kBias, 80 }, { kReso, 36 }, { kFreq, 20 }, { kDirt, 12 } } },
        { "Bent: Leak", { { kBend, 1 }, { kBLeak, 90 }, { kFreq, 28 }, { kDepth, 96 }, { kWave, 1 }, { kSmooth, 10 } } },
        { "Bent: Scream", { { kBend, 1 }, { kBScream, 100 }, { kReso, 70 }, { kDepth, 80 }, { kBias, 74 }, { kLevel, 96 } } },
        { "Bent: Starve", { { kBend, 1 }, { kBStarve, 110 }, { kDrive, 72 }, { kMode, 0 }, { kDepth, 70 }, { kBias, 80 }, { kLevel, 40 } } },
        { "Bent: Fold", { { kBend, 1 }, { kBFold, 110 }, { kWave, 2 }, { kFreq, 40 }, { kDepth, 100 }, { kMode, 0 }, { kLevel, 84 } } },
    };
    return p;
}

}  // namespace snw

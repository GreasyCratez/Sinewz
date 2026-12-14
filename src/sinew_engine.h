// sinew_engine.h - Sinewz DSP.
//
// SPDX-License-Identifier: MIT
//
// One LFO, two places it can land. Modelled on the 1975 guitar-effects processor (a biased LFO into either a
// band-pass or a VCA) and on the later stompbox that widened the sweep and let the rate climb into audio.
//
// Signal flow, per sample, per channel:
//   in -> colour (drive, then an uneven bend from Dirt: the stand-in for a JFET's lopsided resistance)
//      -> VCF: a band-pass whose centre is Bias, swung by Depth in octaves. The cutoff also breathes with the
//              signal, which is where the grit comes from. Resonance is mild unless Reso (or Scream) is up.
//      -> VCA: level = how open Bias sits, times the LFO. A square wave is a hard gate. The ramps and the triangle
//              can pass through zero and flip phase, which is the ring-like chop at audio rates.
//      -> crossfade VCA <-> VCF (Mode)
//      -> Mix with the dry, then Level
//      -> [BENT, only while Bend is on]
//      -> footswitch: once the ramp has settled on bypass, the output is the input, sample for sample
//
// The right channel uses the same LFO a little later when Width is up. Width 0 and equal inputs stay identical.
// Realtime: no allocation, no locks, no per-sample sin/exp/pow. The exponent is a polynomial. Smooth knobs glide
// so a turn does not zipper. Bend Off never reads the bend knobs and never touches the bend random generator, so
// it is bit-identical to the stock path.

#pragma once

#include "sinew_params.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace snw {

constexpr float kPi = 3.14159265f;

inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline float clamp127(float v) { return clampf(v, 0.0f, 127.0f); }

inline float flush(float x) { return (std::fabs(x) < 1.0e-15f) ? 0.0f : x; }

// 2^x for a modest x. Polynomial on the fraction, then a shift of the exponent. No libm.
inline float fastExp2(float x)
{
    x = clampf(x, -16.0f, 16.0f);
    const int i = (int)std::floor(x);
    const float f = x - (float)i;
    const float p = 1.0f + f * (0.6931472f + f * (0.2402265f + f * (0.0555041f + f * 0.0096181f)));
    uint32_t u;
    std::memcpy(&u, &p, 4);
    u += (uint32_t)i << 23;
    float y;
    std::memcpy(&y, &u, 4);
    return y;
}

inline float softKnee(float x)
{
    const float ax = std::fabs(x);
    if (ax <= 0.72f) return x;
    const float s = 0.72f + 0.26f * (ax - 0.72f) / (0.28f + (ax - 0.72f));
    return std::copysign(s, x);
}

// sin(x) for x in 0..pi/2, used for the equal-power mix. About 1 at the top; callers clamp.
inline float sineQuarter(float x)
{
    const float x2 = x * x;
    return x * (1.0f - x2 * (0.16666667f - x2 * 0.008333331f));
}

inline float levelDb(float v) { return (clamp127(v) - 64.0f) * (12.0f / 64.0f); }
inline float levelGain(float v) { return fastExp2(levelDb(v) / 6.0206f); }
inline float driveGain(float v) { return fastExp2((clamp127(v) - 64.0f) / 64.0f * 2.0f); }

// Free-running rate: 0.18 Hz at the bottom, about 640 Hz at the top (the last third is audio-rate).
inline float freqHz(float v) { return 0.18f * fastExp2(clamp127(v) / 127.0f * 11.8f); }

// Bias as a filter centre. Low is the old bass-locked sweep; Wide is the musical one; High sits up top.
inline void registerRange(int reg, float& lo, float& oct)
{
    if (reg <= 0) { lo = 42.0f; oct = 4.215f; }
    else if (reg >= 2) { lo = 180.0f; oct = 5.437f; }
    else { lo = 90.0f; oct = 5.676f; }
}
inline float centerHz(float bias, int reg)
{
    float lo, oct;
    registerRange(reg, lo, oct);
    return lo * fastExp2(clamp127(bias) / 127.0f * oct);
}

struct Div { float beats; const char* name; };
inline const Div* divisions()
{
    static const Div d[13] = {
        { 32.0f, "8 bars" }, { 16.0f, "4 bars" }, { 8.0f, "2 bars" }, { 4.0f, "1 bar" },
        { 2.0f, "1/2" }, { 4.0f / 3.0f, "1/2T" }, { 1.0f, "1/4" }, { 2.0f / 3.0f, "1/4T" },
        { 0.5f, "1/8" }, { 1.0f / 3.0f, "1/8T" }, { 0.25f, "1/16" }, { 1.0f / 6.0f, "1/16T" },
        { 0.125f, "1/32" },
    };
    return d;
}
inline int kNumDiv = 13;
inline int divIndex(float v)
{
    const int i = (int)std::lround(clamp127(v) / 127.0f * (float)(kNumDiv - 1));
    return std::clamp(i, 0, kNumDiv - 1);
}
inline const char* divName(float v) { return divisions()[divIndex(v)].name; }

inline float rateHz(float freq, int sync, double bpm, bool playing)
{
    if (sync && playing && bpm > 1.0)
        return (float)(bpm / 60.0 / (double)divisions()[divIndex(freq)].beats);
    return freqHz(freq);
}

inline float triWave(float p)
{
    const float x = p - std::floor(p);
    return (x < 0.5f) ? (4.0f * x - 1.0f) : (3.0f - 4.0f * x);
}
inline float warpPhase(float p, float tilt)
{
    const float x = p - std::floor(p);
    const float k = clampf(1.0f - 0.84f * clampf(tilt, -1.0f, 1.0f), 0.16f, 1.84f);
    const float d = x + (1.0f - x) * k;
    return d > 1.0e-8f ? clampf(x / d, 0.0f, 0.9999f) : 0.0f;
}
inline float foldWave(float w, float amt)
{
    float x = w * (1.0f + amt * 3.2f);
    for (int n = 0; n < 4; ++n)
    {
        if (x > 1.0f) x = 2.0f - x;
        else if (x < -1.0f) x = -2.0f - x;
        else break;
    }
    return x;
}

struct Settings
{
    float level = 64, bias = 70, freq = 34, depth = 82;
    int wave = 2;                 // Triangle
    int mode = 1;                 // VCF
    int bypass = 0;
    float mix = 127, reso = 46, drive = 64, dirt = 24, width = 0, shape = 64;
    int register_ = 1;            // Wide
    int sync = 0;
    float smooth = 16;
    float bLeak = 0, bStarve = 0, bScream = 0, bFold = 0, bSpit = 0, bBleed = 0;
    int bChip = 0;
    int bend = 0;
    double bpm = 0.0;
    bool playing = false;
};

class Engine
{
public:
    Engine() { prepare(48000.0f); }

    void prepare(float sampleRate)
    {
        sr_ = sampleRate < 8000.0f ? 48000.0f : sampleRate;
        kSm_ = 1.0f - std::exp(-1.0f / (0.008f * sr_));
        kSag_ = 1.0f - std::exp(-1.0f / (0.030f * sr_));
        reset();
    }

    void set(const Settings& s) { s_ = s; }

    void reset()
    {
        lpL_ = bpL_ = lpR_ = bpR_ = 0.0f;
        phase_ = 0.0;
        lfoL_ = lfoR_ = 0.0f;
        leakN_ = 0.0f;
        sagEnv_ = 0.0f;
        spitLeft_ = 0;
        rng_ = 0xA341316Cu;
        snap();
    }

    void process(const float* inL, const float* inR, float* outL, float* outR, int n)
    {
        const bool bend = s_.bend != 0;
        const float leakK = bend ? clampf(s_.bLeak / 127.0f, 0.0f, 1.0f) : 0.0f;
        const float starveK = bend ? clampf(s_.bStarve / 127.0f, 0.0f, 1.0f) : 0.0f;
        const float screamK = bend ? clampf(s_.bScream / 127.0f, 0.0f, 1.0f) : 0.0f;
        const float foldK = bend ? clampf(s_.bFold / 127.0f, 0.0f, 1.0f) : 0.0f;
        const float spitK = bend ? clampf(s_.bSpit / 127.0f, 0.0f, 1.0f) : 0.0f;
        const float bleedK = bend ? clampf(s_.bBleed / 127.0f, 0.0f, 1.0f) : 0.0f;
        const bool wide = bend && s_.bChip == 1;
        const bool chaos = bend && s_.bChip == 2;
        const int wave = std::clamp(s_.wave, 0, 3);
        const int reg = std::clamp(s_.register_, 0, 2);
        const float bT = s_.bypass ? 1.0f : 0.0f;
        const float modeT = s_.mode ? 1.0f : 0.0f;

        for (int i = 0; i < n; ++i)
        {
            biasS_ += (s_.bias - biasS_) * kSm_;
            freqS_ += (s_.freq - freqS_) * kSm_;
            depthS_ += (s_.depth - depthS_) * kSm_;
            mixS_ += (s_.mix - mixS_) * kSm_;
            resoS_ += (s_.reso - resoS_) * kSm_;
            driveS_ += (s_.drive - driveS_) * kSm_;
            dirtS_ += (s_.dirt - dirtS_) * kSm_;
            widthS_ += (s_.width - widthS_) * kSm_;
            shapeS_ += (s_.shape - shapeS_) * kSm_;
            smoothS_ += (s_.smooth - smoothS_) * kSm_;
            levelS_ += (s_.level - levelS_) * kSm_;
            modeS_ += (modeT - modeS_) * kSm_;

            float hz = rateHz(freqS_, s_.sync, s_.bpm, s_.playing);
            if (wide) hz *= 4.0f;
            hz = clampf(hz, 0.05f, 4000.0f);
            if ((i & 63) == 0 && leakK > 0.0f)
                leakN_ = ((float)(rng() & 1023) / 1023.0f) * 2.0f - 1.0f;
            const double wob = (1.0 + (double)leakN_ * (double)leakK * 0.8) * (1.0 - (double)leakK * 0.2);
            phase_ += (double)hz / (double)sr_ * wob;
            if (phase_ >= 1.0) phase_ -= 1.0;
            if (chaos && (rng() & 4095u) == 0u) phase_ += 0.37;
            if (phase_ >= 1.0) phase_ -= std::floor(phase_);

            const float tilt = clampf((shapeS_ - 64.0f) / 63.0f, -1.0f, 1.0f);
            const float pL = (float)phase_;
            float pR = (float)(phase_ + (double)clampf(widthS_, 0.0f, 127.0f) / 127.0 * 0.45);
            pR -= std::floor(pR);
            float wL = lfoAt(pL, wave, tilt, foldK);
            float wR = lfoAt(pR, wave, tilt, foldK);
            const float aS = 0.006f + (1.0f - clampf(smoothS_ / 127.0f, 0.0f, 1.0f)) * 0.72f;
            lfoL_ += (wL - lfoL_) * aS;
            lfoR_ += (wR - lfoR_) * aS;
            if (leakK > 0.0f)
            {
                const float droop = 1.0f - leakK * 0.40f;
                lfoL_ *= droop;
                lfoR_ *= droop;
            }

            const float xL = inL[i];
            const float xR = inR ? inR[i] : xL;
            const float fcT = centerHz(biasS_, reg);
            fcS_ += (fcT - fcS_) * kSm_;
            const float oct = clampf(depthS_ / 127.0f, 0.0f, 1.0f) * 2.55f;
            float q = 0.90f * fastExp2(clampf(resoS_ / 127.0f, 0.0f, 1.0f) * 3.40f);
            if (screamK > 0.0f) q *= (1.0f + screamK * 4.0f);
            q = clampf(q, 0.70f, 16.0f);
            const float drv = driveGain(driveS_);
            const float dirt = clampf(dirtS_ / 127.0f, 0.0f, 1.0f);
            const float bias01 = clampf(biasS_ / 127.0f, 0.0f, 1.0f);
            const float depth01 = clampf(depthS_ / 127.0f, 0.0f, 1.0f);

            const float vcfL = tickVcf(xL, lfoL_, lpL_, bpL_, fcS_, oct, q, drv, dirt);
            const float vcfR = tickVcf(xR, lfoR_, lpR_, bpR_, fcS_, oct, q, drv, dirt);
            const float vcaL = tickVca(xL, lfoL_, bias01, depth01, drv, dirt, wave);
            const float vcaR = tickVca(xR, lfoR_, bias01, depth01, drv, dirt, wave);
            float yL = vcaL * (1.0f - modeS_) + vcfL * modeS_;
            float yR = vcaR * (1.0f - modeS_) + vcfR * modeS_;

            const float m = clampf(mixS_ / 127.0f, 0.0f, 1.0f);
            const float wG = clampf(sineQuarter(m * 1.5707963f), 0.0f, 1.0f);
            const float dG = clampf(sineQuarter((1.0f - m) * 1.5707963f), 0.0f, 1.0f);
            yL = dG * xL + wG * yL;
            yR = dG * xR + wG * yR;
            const float lg = levelGain(levelS_);
            yL *= lg;
            yR *= lg;

            if (bleedK > 0.0f)
            {
                const float k = bleedK * 0.85f;
                yL = yL * (1.0f - k) + xL * k;
                yR = yR * (1.0f - k) + xR * k;
            }
            if (starveK > 0.0f)
            {
                const float envIn = 0.5f * (std::fabs(xL) + std::fabs(xR));
                sagEnv_ += (envIn - sagEnv_) * kSag_;
                const float g = 1.0f - starveK * clampf(sagEnv_ * 3.2f, 0.0f, 0.82f);
                yL = softKnee(yL * g * (1.0f + starveK * 0.65f));
                yR = softKnee(yR * g * (1.0f + starveK * 0.65f));
            }
            if (spitLeft_ > 0)
            {
                yL = 0.0f;
                yR = 0.0f;
                --spitLeft_;
            }
            else if (spitK > 0.0f && (int)(rng() % 24000u) < (int)(spitK * 36.0f))
                spitLeft_ = 5 + (int)(rng() % 28u);

            if (yL > 0.72f || yL < -0.72f) yL = softKnee(yL);
            if (yR > 0.72f || yR < -0.72f) yR = softKnee(yR);
            if (!std::isfinite(yL) || !std::isfinite(yR))
            {
                yL = yR = 0.0f;
                lpL_ = bpL_ = lpR_ = bpR_ = 0.0f;
            }

            if (bT > 0.5f && bypassEnv_ > 0.9995f) bypassEnv_ = 1.0f;
            if (bT < 0.5f && bypassEnv_ < 0.0005f) bypassEnv_ = 0.0f;
            if (bypassEnv_ >= 1.0f && bT > 0.5f)
            {
                outL[i] = xL;
                outR[i] = xR;
            }
            else
            {
                outL[i] = xL * bypassEnv_ + yL * (1.0f - bypassEnv_);
                outR[i] = xR * bypassEnv_ + yR * (1.0f - bypassEnv_);
            }
            bypassEnv_ += (bT - bypassEnv_) * kSm_;
        }
    }

private:
    uint32_t rng()
    {
        rng_ ^= rng_ << 13;
        rng_ ^= rng_ >> 17;
        rng_ ^= rng_ << 5;
        return rng_;
    }

    void snap()
    {
        biasS_ = s_.bias; freqS_ = s_.freq; depthS_ = s_.depth; mixS_ = s_.mix;
        resoS_ = s_.reso; driveS_ = s_.drive; dirtS_ = s_.dirt; widthS_ = s_.width;
        shapeS_ = s_.shape; smoothS_ = s_.smooth; levelS_ = s_.level;
        modeS_ = s_.mode ? 1.0f : 0.0f;
        fcS_ = centerHz(s_.bias, s_.register_);
        bypassEnv_ = s_.bypass ? 1.0f : 0.0f;
    }

    static float lfoAt(float p, int wave, float tilt, float foldK)
    {
        float w;
        // The pedal's four marks. Shape bends the ramps (noon = straight) and skews the triangle.
        if (wave <= 0) w = 2.0f * warpPhase(p, tilt) - 1.0f;          // ramp up
        else if (wave == 1) w = 1.0f - 2.0f * warpPhase(p, tilt);     // ramp down
        else if (wave == 2) w = triWave(warpPhase(p, tilt));          // triangle
        else
        {
            const float x = p - std::floor(p);
            const float pw = clampf(0.5f + tilt * 0.38f, 0.08f, 0.92f);
            w = (x < pw) ? 1.0f : -1.0f;
        }
        if (foldK > 0.0f) w = foldWave(w, foldK);
        return w;
    }

    float tickVcf(float in, float lfo, float& lp, float& bp, float fc, float oct, float q, float drv, float dirt) const
    {
        float x = in * drv;
        x += dirt * 0.45f * x * std::fabs(x);
        float fcN = fc * fastExp2(lfo * oct);
        fcN *= (1.0f + dirt * 0.28f * clampf(x, -1.2f, 1.2f));
        fcN = clampf(fcN, 28.0f, 0.20f * sr_);
        float f = 6.2831853f * fcN / sr_;
        const float damp = 1.0f / q;
        if (f > damp * 1.55f) f = damp * 1.55f;
        if (f > 1.10f) f = 1.10f;
        if (f < 0.0008f) f = 0.0008f;
        const float hp = x - lp - damp * bp;
        bp += f * hp;
        lp += f * bp;
        bp = flush(clampf(bp, -8.0f, 8.0f));
        lp = flush(clampf(lp, -8.0f, 8.0f));
        return bp * damp * 2.85f;
    }

    static float tickVca(float in, float lfo, float bias01, float depth01, float drv, float dirt, int wave)
    {
        const float rest = 0.06f + 0.94f * bias01;
        const float uni = 0.5f + 0.5f * lfo;
        float g = rest * ((1.0f - depth01) + depth01 * uni);
        if (wave != 3)
        {
            const float flip = clampf(-lfo, 0.0f, 1.0f) * clampf((depth01 - 0.22f) * 1.3f, 0.0f, 1.0f) * (1.0f - 0.50f * bias01);
            g -= flip * rest;
        }
        const float pre = drv * (0.75f + 1.45f * bias01);
        float x = in * pre;
        x += dirt * (0.25f + bias01) * 0.50f * x * std::fabs(x);
        return softKnee(x) * g * 1.45f;
    }

    Settings s_{};
    float sr_ = 48000.0f, kSm_ = 0.01f, kSag_ = 0.001f;
    float biasS_ = 70, freqS_ = 34, depthS_ = 82, mixS_ = 127, resoS_ = 46, driveS_ = 64, dirtS_ = 24;
    float widthS_ = 0, shapeS_ = 64, smoothS_ = 16, levelS_ = 64, modeS_ = 1, fcS_ = 800, bypassEnv_ = 0;
    float lpL_ = 0, bpL_ = 0, lpR_ = 0, bpR_ = 0, lfoL_ = 0, lfoR_ = 0, leakN_ = 0, sagEnv_ = 0;
    double phase_ = 0;
    int spitLeft_ = 0;
    uint32_t rng_ = 0xA341316Cu;
};

}  // namespace snw

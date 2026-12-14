// dsp_test.cpp - Sinewz engine tests. Exit code = number of failures.
//
// SPDX-License-Identifier: MIT

#include "sinew_engine.h"
#include "sinew_map.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <memory>
#include <random>
#include <vector>

using namespace snw;

static int gFail = 0;
static void check(bool ok, const char* what)
{
    std::printf("%s  %s\n", ok ? "PASS" : "FAIL", what);
    if (!ok) ++gFail;
}

constexpr float FS = 48000.0f;

static std::vector<float> defaults()
{
    std::vector<float> v(kNumParams);
    for (int i = 0; i < kNumParams; ++i) v[(size_t)i] = kDef[i];
    return v;
}

static void apply(std::vector<float>& v, const std::vector<KV>& kv)
{
    for (const KV& x : kv) v[(size_t)x.p] = x.v;
}

static void render(const std::vector<float>& v, const std::vector<float>& inL, const std::vector<float>& inR,
                   std::vector<float>& oL, std::vector<float>& oR, double bpm = 0.0, bool playing = false)
{
    auto e = std::make_unique<Engine>();
    e->prepare(FS);
    const int n = (int)inL.size();
    oL.assign((size_t)n, 0.0f);
    oR.assign((size_t)n, 0.0f);
    Settings s = toSettings(v.data());
    s.bpm = bpm;
    s.playing = playing;
    e->set(s);
    e->reset();
    const int block = 128;
    for (int i = 0; i < n; i += block)
    {
        const int m = std::min(block, n - i);
        e->set(s);
        e->process(inL.data() + i, inR.data() + i, oL.data() + i, oR.data() + i, m);
    }
}

static void sawIn(std::vector<float>& L, std::vector<float>& R, int n, float amp = 0.25f)
{
    L.resize((size_t)n);
    R.resize((size_t)n);
    for (int i = 0; i < n; ++i)
    {
        const double t = i / (double)FS;
        double s = 0.0;
        for (double f : { 110.0, 138.6, 164.8 }) s += 2.0 * std::fmod(t * f, 1.0) - 1.0;
        L[(size_t)i] = (float)(amp * s / 3.0);
        R[(size_t)i] = L[(size_t)i];
    }
}

static void sineIn(std::vector<float>& L, std::vector<float>& R, int n, float f, float amp = 0.4f)
{
    L.resize((size_t)n);
    R.resize((size_t)n);
    for (int i = 0; i < n; ++i)
    {
        const float s = amp * std::sin(2.0f * kPi * f * (float)i / FS);
        L[(size_t)i] = R[(size_t)i] = s;
    }
}

static double rms(const std::vector<float>& x, size_t a, size_t b)
{
    double s = 0.0;
    size_t n = 0;
    for (size_t i = a; i < b && i < x.size(); ++i) { s += (double)x[i] * x[i]; ++n; }
    return std::sqrt(s / std::max<size_t>(1, n));
}

static double peak(const std::vector<float>& x)
{
    double p = 0.0;
    for (float s : x) p = std::max(p, (double)std::fabs(s));
    return p;
}

static bool finite(const std::vector<float>& x)
{
    for (float s : x) if (!std::isfinite(s)) return false;
    return true;
}

static bool identical(const std::vector<float>& a, const std::vector<float>& b)
{
    if (a.size() != b.size()) return false;
    for (size_t i = 0; i < a.size(); ++i) if (a[i] != b[i]) return false;
    return true;
}

static double goertzel(const std::vector<float>& x, size_t a, size_t b, float f)
{
    const double w = 2.0 * 3.14159265358979323846 * (double)f / (double)FS;
    const double coeff = 2.0 * std::cos(w);
    double s0 = 0, s1 = 0, s2 = 0;
    for (size_t i = a; i < b && i < x.size(); ++i)
    {
        s0 = (double)x[i] + coeff * s1 - s2;
        s2 = s1;
        s1 = s0;
    }
    return s1 * s1 + s2 * s2 - coeff * s1 * s2;
}

static void testBypass()
{
    std::vector<float> L, R, oL, oR;
    sawIn(L, R, (int)(0.6f * FS));
    auto v = defaults();
    v[kBypass] = 1;
    v[kBLeak] = 100; v[kBScream] = 100; v[kBend] = 1;
    render(v, L, R, oL, oR);
    const size_t from = (size_t)(0.08f * FS);
    bool same = true;
    for (size_t i = from; i < oL.size(); ++i) if (oL[i] != L[i] || oR[i] != R[i]) { same = false; break; }
    check(same, "bypass settles to the input, sample for sample");
}

static void testBendOff()
{
    std::vector<float> L, R, aL, aR, bL, bR;
    sawIn(L, R, (int)(0.5f * FS));
    auto stock = defaults();
    auto wild = stock;
    wild[kBLeak] = 127; wild[kBStarve] = 127; wild[kBScream] = 127; wild[kBFold] = 127;
    wild[kBSpit] = 127; wild[kBBleed] = 127; wild[kBChip] = 2; wild[kBend] = 0;
    render(stock, L, R, aL, aR);
    render(wild, L, R, bL, bR);
    check(identical(aL, bL) && identical(aR, bR), "Bend Off ignores the bend knobs (bit-identical)");
}

static void testBandpass()
{
    const float fc = 1000.0f;
    float lo, oct;
    registerRange(1, lo, oct);
    const float bias = 127.0f * std::log2(fc / lo) / oct;
    auto v = defaults();
    v[kMode] = 1; v[kDepth] = 0; v[kBias] = bias; v[kReso] = 90; v[kDirt] = 0; v[kDrive] = 64; v[kMix] = 127;
    std::vector<float> L, R, oL, oR, L2, R2, pL, pR;
    sineIn(L, R, (int)(0.8f * FS), 1000.0f, 0.35f);
    sineIn(L2, R2, (int)(0.8f * FS), 120.0f, 0.35f);
    render(v, L, R, oL, oR);
    render(v, L2, R2, pL, pR);
    const size_t a = (size_t)(0.3f * FS);
    const double near = rms(oL, a, oL.size());
    const double far = rms(pL, a, pL.size());
    std::printf("    bandpass 1 kHz rms %.4f, 120 Hz rms %.4f (%.1f dB)\n", near, far, 20.0 * std::log10(near / std::max(1e-9, far)));
    check(near > far * 4.0, "VCF at a fixed bias passes its centre and rejects the bass");
}

static void testGate()
{
    auto v = defaults();
    v[kMode] = 0; v[kWave] = 3; v[kFreq] = 40; v[kDepth] = 127; v[kBias] = 64; v[kSmooth] = 0;
    v[kDirt] = 0; v[kMix] = 127; v[kShape] = 64;
    std::vector<float> L, R, oL, oR;
    sineIn(L, R, (int)(1.2f * FS), 220.0f, 0.4f);
    render(v, L, R, oL, oR);
    const size_t a = (size_t)(0.2f * FS);
    double pk = 0;
    for (size_t i = a; i < oL.size(); ++i) pk = std::max(pk, (double)std::fabs(oL[i]));
    int low = 0, high = 0, n = 0;
    for (size_t i = a; i < oL.size(); ++i)
    {
        const double ax = std::fabs(oL[i]);
        if (ax < pk * 0.08) ++low;
        if (ax > pk * 0.45) ++high;
        ++n;
    }
    std::printf("    gate low %.0f %%  high %.0f %%  peak %.3f\n", 100.0 * low / n, 100.0 * high / n, pk);
    check(low > n / 5 && high > n / 5, "VCA square wave spends time open and time shut");
}

static void testSidebands()
{
    auto v = defaults();
    v[kMode] = 0; v[kWave] = 2; v[kDepth] = 127; v[kBias] = 40; v[kDirt] = 0; v[kSmooth] = 0; v[kMix] = 127;
    v[kShape] = 64; v[kDrive] = 64; v[kFreq] = 105;
    const float lfo = freqHz(v[kFreq]);
    const float f0 = 880.0f;
    std::vector<float> L, R, oL, oR;
    sineIn(L, R, (int)(1.0f * FS), f0, 0.35f);
    render(v, L, R, oL, oR);
    const size_t a = (size_t)(0.25f * FS);
    const double c = goertzel(oL, a, oL.size(), f0);
    const double up = goertzel(oL, a, oL.size(), f0 + lfo);
    const double dn = goertzel(oL, a, oL.size(), f0 - lfo);
    std::printf("    ring carrier %.3g  +%.0f Hz %.3g  -%.0f Hz %.3g\n", c, lfo, up, lfo, dn);
    check(up + dn > c * 0.15, "fast VCA throws sidebands around the note");
}

static void testMono()
{
    std::vector<float> L, R, oL, oR;
    sawIn(L, R, (int)(0.4f * FS));
    auto v = defaults();
    v[kWidth] = 0;
    render(v, L, R, oL, oR);
    check(identical(oL, oR), "Width 0 keeps equal inputs equal");
}

static void testPrograms()
{
    std::vector<float> inL, inR;
    sawIn(inL, inR, (int)(1.5f * FS), 0.22f);
    const double inRms = rms(inL, (size_t)(0.3f * FS), inL.size());
    bool ok = true;
    for (const ProgDef& pd : programs())
    {
        auto v = defaults();
        apply(v, pd.kv);
        std::vector<float> oL, oR;
        render(v, inL, inR, oL, oR, 120.0, pd.kv.end() != std::find_if(pd.kv.begin(), pd.kv.end(), [](const KV& k) { return k.p == kSync && k.v > 0.5f; }));
        const double o = rms(oL, (size_t)(0.3f * FS), oL.size());
        const double db = 20.0 * std::log10(o / std::max(1e-12, inRms));
        const double pk = std::max(peak(oL), peak(oR));
        std::printf("    %-14s  %+.1f dB   peak %.2f\n", pd.name, db, pk);
        if (!finite(oL) || !finite(oR) || o < 1e-4 || pk > 1.05) ok = false;
    }
    check(ok, "every program is finite, audible, and under full scale");
}

static void testFuzz()
{
    std::mt19937 rng(7);
    std::uniform_real_distribution<float> u(0.0f, 127.0f);
    std::vector<float> L, R;
    sawIn(L, R, (int)(3.0f * FS), 0.3f);
    auto e = std::make_unique<Engine>();
    e->prepare(FS);
    Settings s = toSettings(defaults().data());
    e->set(s);
    e->reset();
    bool ok = true;
    double pk = 0;
    const int block = 64;
    for (int i = 0; i < (int)L.size(); i += block)
    {
        auto v = defaults();
        for (int p = 0; p < kNumParams; ++p) v[(size_t)p] = u(rng);
        v[kWave] = (float)((int)u(rng) % 4);
        v[kRegister] = (float)((int)u(rng) % 3);
        v[kBChip] = (float)((int)u(rng) % 3);
        v[kMode] = (float)((int)u(rng) & 1);
        v[kBypass] = (float)((int)u(rng) & 1);
        v[kSync] = 0;
        v[kBend] = (float)((int)u(rng) & 1);
        s = toSettings(v.data());
        e->set(s);
        const int m = std::min(block, (int)L.size() - i);
        std::vector<float> oL((size_t)m), oR((size_t)m);
        e->process(L.data() + i, R.data() + i, oL.data(), oR.data(), m);
        for (float x : oL) { if (!std::isfinite(x)) ok = false; pk = std::max(pk, (double)std::fabs(x)); }
        for (float x : oR) { if (!std::isfinite(x)) ok = false; pk = std::max(pk, (double)std::fabs(x)); }
    }
    std::printf("    fuzz peak %.3f\n", pk);
    check(ok && pk < 1.05, "random parameters stay finite and under full scale");
}

static void testCpu()
{
    std::vector<float> L, R, oL, oR;
    sawIn(L, R, (int)(8.0f * FS));
    auto v = defaults();
    v[kBend] = 1; v[kBScream] = 80; v[kBFold] = 40; v[kReso] = 100; v[kFreq] = 100;
    const auto t0 = std::chrono::steady_clock::now();
    render(v, L, R, oL, oR);
    const double sec = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    const double audio = L.size() / (double)FS;
    std::printf("    CPU %.2f s of audio in %.3f s (%.2f %% of one core)\n", audio, sec, 100.0 * sec / audio);
    check(sec < audio, "the heavy path is faster than realtime on this PC");
}

int main()
{
    testBypass();
    testBendOff();
    testBandpass();
    testGate();
    testSidebands();
    testMono();
    testPrograms();
    testFuzz();
    testCpu();
    std::printf(gFail ? "%d FAILED\n" : "all passed\n", gFail);
    return gFail;
}

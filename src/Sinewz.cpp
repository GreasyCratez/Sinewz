// Sinewz.cpp - a scanning band-pass / chop for standalone MPCs.
//
// SPDX-License-Identifier: MIT
//
// The DSP is in src/sinew_engine.h (signal flow at its top). The parameter list is src/sinew_params.h. Defaults and
// factory programs are src/sinew_map.h, shared with the tests.
//
// Face, as on the pedal: LEVEL, BIAS, FREQ, DEPTH, the blue wave knob (Ramp Up / Ramp Down / Triangle / Square), the left stomp
// (VCA / VCF) and the right stomp (bypass). Ours, on the deck: Mix, Reso, Drive, Dirt, Width, Shape, Register,
// Sync, Smooth. Then BENT.
//
// Threads: none. prepare() / reset() only raise a flag; the engine resets at the start of the next block. No host
// calls from process() except the short preset report in gc_preset_report.h.

#include "mpc_plugin.h"
#include "gc_preset_report.h"
#include "sinew_engine.h"
#include "sinew_map.h"
#include "sinew_params.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

using namespace snw;

class Sinewz : public mpc::Plugin
{
public:
    Sinewz() : mpc::Plugin(makeInfo())
    {
        using namespace mpc;
        auto knob = [&](const char* id, const char* name, int idx) { addParam(floatParam(id, name, 0.0f, 127.0f, kDef[idx], "", 0)); };
        auto choice = [&](const char* id, const char* name, std::vector<std::string> c, int idx) { addParam(choiceParam(id, name, std::move(c), (int)kDef[idx])); };
        auto sw = [&](const char* id, const char* name, int idx) { addParam(boolParam(id, name, kDef[idx] >= 0.5f)); };
        knob("level", "Level", kLevel);
        knob("bias", "Bias", kBias);
        knob("freq", "Freq", kFreq);
        knob("depth", "Depth", kDepth);
        choice("wave", "Wave", { "Ramp Up", "Ramp Down", "Triangle", "Square" }, kWave);
        sw("mode", "Mode", kMode);
        sw("bypass", "Bypass", kBypass);
        knob("mix", "Mix", kMix);
        knob("reso", "Reso", kReso);
        knob("drive", "Drive", kDrive);
        knob("dirt", "Dirt", kDirt);
        knob("width", "Width", kWidth);
        knob("shape", "Shape", kShape);
        choice("register", "Register", { "Low", "Wide", "High" }, kRegister);
        sw("sync", "Sync", kSync);
        knob("smooth", "Smooth", kSmooth);
        knob("b_leak", "Leak", kBLeak);
        knob("b_starve", "Starve", kBStarve);
        knob("b_scream", "Scream", kBScream);
        knob("b_fold", "Fold", kBFold);
        knob("b_spit", "Spit", kBSpit);
        knob("b_bleed", "Bleed", kBBleed);
        choice("b_chip", "Chip", { "Stock", "Wide", "Chaos" }, kBChip);
        addParam(boolParam("b_bend", "Bend", false));
        if (numParams() != kNumParams) mpc::log("Sinewz: parameter count mismatch");
        for (const ProgDef& pd : programs())
        {
            std::vector<float> v((size_t)numParams());
            for (int i = 0; i < numParams(); ++i) v[(size_t)i] = param(i).def;
            for (const KV& x : pd.kv) v[(size_t)x.p] = x.v;
            addProgram(pd.name, v);
        }
    }

    void prepare(double sampleRate, int) override
    {
        pendingFs_.store(sampleRate > 1000.0 ? sampleRate : 48000.0, std::memory_order_release);
        resetPending_.store(true, std::memory_order_release);
    }

    void reset() override { resetPending_.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override
    {
        const double newFs = pendingFs_.exchange(0.0, std::memory_order_acq_rel);
        if (newFs > 0.0) { fs_ = newFs; engine_.prepare((float)fs_); resetPending_.store(true); }
        const bool doReset = resetPending_.exchange(false, std::memory_order_acq_rel);

        float v[kNumParams];
        for (int i = 0; i < kNumParams; ++i) v[i] = param(i).toPlain(getNormalised(i));
        Settings s = toSettings(v);
        if (ctx.transport.playing && ctx.transport.tempoValid)
            s.bpm = std::clamp(ctx.transport.bpm, 20.0, 400.0);
        s.playing = ctx.transport.playing && s.bpm > 0.0;
        lastBpm_.store((float)(s.playing ? s.bpm : 0.0), std::memory_order_relaxed);
        if (doReset) { engine_.set(s); engine_.reset(); }
        engine_.set(s);

        const float* inL = ctx.inputs[0];
        const float* inR = ctx.numInputs > 1 ? ctx.inputs[1] : ctx.inputs[0];
        float* outL = ctx.outputs[0];
        float* outR = ctx.numOutputs > 1 ? ctx.outputs[1] : ctx.outputs[0];
        engine_.process(inL, inR, outL, outR, ctx.numFrames);
    }

    bool formatValue(int index, float v, std::string& out) override
    {
        char buf[48];
        auto pct = [&](float x) {
            std::snprintf(buf, sizeof buf, "%d %%", (int)std::lround(clamp127(x) / 127.0f * 100.0f));
            return std::string(buf);
        };
        auto hzText = [&](float hz) {
            if (hz < 10.0f) std::snprintf(buf, sizeof buf, "%.2f Hz", (double)hz);
            else if (hz < 1000.0f) std::snprintf(buf, sizeof buf, "%.0f Hz", (double)hz);
            else std::snprintf(buf, sizeof buf, "%.2f kHz", (double)hz * 0.001);
            return std::string(buf);
        };
        switch (index)
        {
            case kLevel: case kDrive:
                std::snprintf(buf, sizeof buf, "%+.1f dB", (double)(index == kLevel ? levelDb(v) : (clamp127(v) - 64.0f) * (12.0f / 64.0f)));
                out = buf; return true;
            case kBias:
                if (getBool(kMode)) out = hzText(centerHz(v, (int)param(kRegister).toPlain(getNormalised(kRegister))));
                else out = pct(v);
                return true;
            case kFreq:
            {
                const bool synced = getBool(kSync) && lastBpm_.load(std::memory_order_relaxed) > 0.0f;
                if (synced) { out = divName(v); return true; }
                out = hzText(freqHz(v)); return true;
            }
            case kDepth: case kMix: case kDirt: case kWidth: case kSmooth:
            case kBLeak: case kBStarve: case kBScream: case kBFold: case kBSpit: case kBBleed:
                out = pct(v); return true;
            case kReso:
            {
                const float q = 0.90f * fastExp2(clamp127(v) / 127.0f * 3.40f);
                std::snprintf(buf, sizeof buf, "Q %.1f", (double)q);
                out = buf; return true;
            }
            case kShape:
            {
                const int d = (int)std::lround((clamp127(v) - 64.0f) / 63.0f * 100.0f);
                if (d == 0) { out = "As drawn"; return true; }
                std::snprintf(buf, sizeof buf, "%s %d", d > 0 ? "Rise" : "Fall", std::abs(d));
                out = buf; return true;
            }
            case kMode: out = v >= 0.5f ? "VCF" : "VCA"; return true;
            case kBypass: out = v >= 0.5f ? "Bypassed" : "Effect"; return true;
            case kSync: out = v >= 0.5f ? "MPC" : "Free"; return true;
            default: return false;
        }
    }

private:
    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo i;
        i.name = "Sinewz";
        i.vendor = "GreasyCratez";
        i.uniqueId = MPC_FOURCC('S', 'n', 'w', 'z');
        i.version = 100;
        i.isInstrument = false;
        i.numInputs = 2;
        i.numOutputs = 2;
        i.sendsMidi = false;
        i.wantsMidi = false;
        i.tailSamples = 4800;
        return i;
    }

    Engine engine_;
    double fs_ = 48000.0;
    std::atomic<double> pendingFs_{ 0.0 };
    std::atomic<bool> resetPending_{ true };
    std::atomic<float> lastBpm_{ 0.0f };
};

GC_PLUGIN_ENTRY(Sinewz)

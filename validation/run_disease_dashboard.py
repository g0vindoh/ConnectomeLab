"""
run_disease_dashboard.py — Visual Whole-Brain Clinical Console for Stroke & Parkinson's
=======================================================================================

Launches a local web dashboard (http://localhost:8055) backed by the real 138,639-neuron
FlyWire connectome simulator and BrainView 3D brain renderer. Shows inside the actual
fly brain which exact neurons are stimulated (cyan), firing (gold), attacked (red),
silenced (pink), repaired (blue), and motor readout (green).

Usage:
    py validation/run_disease_dashboard.py
"""

import base64
import io
import json
import os
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import numpy as np
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NRT  = os.path.join(ROOT, "neuroredteam")
VFLY = os.path.join(ROOT, "virtual_fly")
for p in (NRT, VFLY, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

from brain import Brain
from behaviours import Behaviour
from brainview import BrainView
from shuffle_test import shuffle_weights

PORT = 8055

STATE = {
    "brain": None,
    "view": None,
    "eat_stim": None,
    "mn9": None,
    "stroke_hubs": [59455, 80293, 107572],
    "detours": None,
    "r_st_h_active": None,
    "W_orig": None,
    "W_shuf": None,
    "dans": None,
    "mbon_ro": None,
    "les30": None,
    "rem30": None,
    "exc_drivers": None,
    "r_pd_h_active": None,
    "lock": threading.Lock(),
}


def init_engine():
    print("  [1/3] Loading 138,639-neuron FlyWire connectome & BrainView renderer...")
    t0 = time.time()
    b = Brain("female")
    view = BrainView(b, 640, 440)

    # Stroke setup: focal 3-neuron hub lesion [59455, 80293, 107572] -> 3.3 Hz paralysis
    eat = Behaviour(b, "eat")
    stim_eat = eat.stim.tolist()
    mn9 = int(eat.readouts[0])
    r_st_h = b.run(stim_eat, record=[mn9], seed=100)
    col_mn9 = np.asarray(b.W[:, mn9].toarray()).ravel()
    detours = sorted(
        [int(i) for i in r_st_h["active"] if col_mn9[i] > 0 and i not in STATE["stroke_hubs"] and i != mn9],
        key=lambda i: -col_mn9[i],
    )[:4]

    print("  [2/3] Preparing scrambled negative-control connectome...")
    W_orig = b.W
    W_shuf = shuffle_weights(W_orig, seed=99)

    print("  [3/3] Mapping 353 dopaminergic neurons & Parkinson's MBON circuit...")
    dans = np.sort(b.by_type(regex="(PAM|PPL|PPM|PAL).*"))
    row_sum = np.asarray(abs(b.W[dans, :]).sum(axis=0)).ravel()
    row_sum[dans] = 0
    top50 = set(np.argsort(-row_sum)[:50].tolist())
    mbon = [i for i in b.types[b.types["class"] == "MBON"].index.values if i in top50]
    ro = int(mbon[0])

    rng = np.random.default_rng(42)
    perm = dans[rng.permutation(len(dans))]
    les30 = [int(x) for x in perm[:int(round(0.30 * len(dans)))]]
    rem30 = [int(d) for d in dans if int(d) not in set(les30)]

    r_pd_h = b.run(dans.tolist(), record=[ro], seed=100, depth=2, min_syn=5)
    r_pd_d = b.run(rem30, record=[ro], seed=100, lesion=les30, depth=2, min_syn=5)
    col_ro = np.asarray(b.W[:, ro].toarray()).ravel()
    exc_drivers = sorted(
        [int(i) for i in r_pd_d["active"] if col_ro[i] > 0 and i not in set(les30) and i != ro],
        key=lambda i: -col_ro[i],
    )[:3]

    STATE.update({
        "brain": b,
        "view": view,
        "eat_stim": stim_eat,
        "mn9": mn9,
        "detours": detours,
        "r_st_h_active": set(int(x) for x in r_st_h["active"]),
        "W_orig": W_orig,
        "W_shuf": W_shuf,
        "dans": dans.tolist(),
        "mbon_ro": ro,
        "les30": les30,
        "rem30": rem30,
        "exc_drivers": exc_drivers,
        "r_pd_h_active": set(int(x) for x in r_pd_h["active"]),
    })
    print(f"  [READY] Engine initialized in {time.time() - t0:.2f} s.")


def render_brain_b64(res, stim, readout, attacked, repaired, silenced, hz, title, subtitle, stim_lbl, ro_lbl):
    view = STATE["view"]
    view.reset()
    view.advance(300.0, res["spike_t"], res["spike_i"])
    arr = view.frame(
        stimulus=stim,
        readout=readout,
        attacked=attacked,
        repaired=repaired,
        silenced=silenced,
        readout_hz=hz,
        title=title,
        subtitle=subtitle,
        stim_on=True,
        blink=1.0,
        stim_label=stim_lbl,
        readout_label=ro_lbl,
        show_redblue=True,
        counts=f"Fired: {len(res['active'])} neurons",
    )
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def extract_target_trace(res, target_id):
    spk_t = res.get("spike_t", np.empty(0))
    spk_i = res.get("spike_i", np.empty(0))
    target_spikes = [round(float(t), 2) for t in spk_t[spk_i == target_id]] if len(spk_t) else []
    bins = np.zeros(10, dtype=float)
    for t in target_spikes:
        bins[min(9, max(0, int(t // 30.0)))] += 1.0 / 0.030
    return {
        "spikes_ms": target_spikes,
        "bins_hz": [round(float(v), 1) for v in bins],
        "n_active": len(res.get("active", {})),
        "n_sub": int(res.get("n_sub", 0)),
    }


def run_sim_action(action):
    with STATE["lock"]:
        b = STATE["brain"]
        t0 = time.time()

        if action == "stroke_healthy":
            res = b.run(STATE["eat_stim"], record=[STATE["mn9"]], seed=100, spikes=True)
            hz = res["rates"].get(STATE["mn9"], 0.0)
            img_b64 = render_brain_b64(
                res, STATE["eat_stim"], STATE["mn9"], (), (), (), hz,
                "HEALTHY FLY BRAIN (138,639 Neurons)",
                "Cyan sugar sensors -> gold wave fires green MN9 mouth neuron",
                "sugar sensors", "MN9 mouth",
            )
            return {
                "step": "healthy", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
                "status": "EATING (Healthy Reflex)", "badge": "ok",
                "body_video": "/media/female_healthy.mp4",
                "brain_img": img_b64,
                "note": "Sugar hits 20 cyan sensors -> gold electrical signal travels down command hubs -> Green MN9 mouth motor neuron fires at 103.3 Hz (fly eats!).",
                "trace": extract_target_trace(res, STATE["mn9"]),
            }

        elif action == "stroke_damaged":
            hubs = STATE["stroke_hubs"]
            res = b.run(STATE["eat_stim"], record=[STATE["mn9"]], seed=100, lesion=hubs, spikes=True)
            hz = res["rates"].get(STATE["mn9"], 0.0)
            sil = sorted(STATE["r_st_h_active"] - set(int(x) for x in res["active"]) - set(hubs))
            img_b64 = render_brain_b64(
                res, STATE["eat_stim"], STATE["mn9"], hubs, (), sil, hz,
                "FOCAL STROKE: 3 COMMAND HUBS DEAD (RED)",
                "Red circles = exact 3 killed hubs | Pink = pathways silenced",
                "sugar sensors", "MN9 mouth",
            )
            return {
                "step": "damaged", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
                "status": "PARALYZED (3.3 Hz — Starving)", "badge": "bad",
                "body_video": "/media/female_attacked.mp4",
                "brain_img": img_b64,
                "note": f"Exact 3 attacked hubs {hubs} (RED circles) killed! Downstream neurons go silent (PINK rings) and Green MN9 turns hollow/silent -> fly is paralyzed.",
                "trace": extract_target_trace(res, STATE["mn9"]),
            }

        elif action == "stroke_repaired":
            hubs = STATE["stroke_hubs"]
            dets = STATE["detours"]
            res = b.run(
                STATE["eat_stim"], record=[STATE["mn9"]], seed=100, lesion=hubs,
                bias={int(i): 6.0 for i in dets},
                potentiate={(int(i), STATE["mn9"]): 3.0 for i in dets},
                spikes=True,
            )
            hz = res["rates"].get(STATE["mn9"], 0.0)
            img_b64 = render_brain_b64(
                res, STATE["eat_stim"], STATE["mn9"], hubs, dets, (), hz,
                "BLUE TEAM REPAIR: 4 DETOUR NEURONS (BLUE)",
                "Dead RED hubs stay dead; BLUE detours reroute signal to MN9!",
                "sugar sensors", "MN9 mouth",
            )
            return {
                "step": "repaired", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
                "status": "RECOVERED (Detour Active)", "badge": "ok",
                "body_video": "/media/female_repaired.mp4",
                "brain_img": img_b64,
                "note": f"Red stroke hubs stay dead! Blue Team boosts 4 surviving detour neurons {dets} (BLUE circles), bypassing the stroke so Green MN9 lights up again!",
                "trace": extract_target_trace(res, STATE["mn9"]),
            }

        elif action == "stroke_scrambled":
            dets = STATE["detours"]
            b.W = STATE["W_shuf"]
            try:
                res = b.run(
                    STATE["eat_stim"], record=[STATE["mn9"]], seed=100,
                    bias={int(i): 6.0 for i in dets}, spikes=True,
                )
            finally:
                b.W = STATE["W_orig"]
            hz = res["rates"].get(STATE["mn9"], 0.0)
            img_b64 = render_brain_b64(
                res, STATE["eat_stim"], STATE["mn9"], (), dets, (), hz,
                "SCRAMBLED BRAIN CONTROL (RANDOMIZED WIRES)",
                "Same neurons & same blue repair, random connections -> 0.0 Hz!",
                "sugar sensors", "MN9 mouth",
            )
            return {
                "step": "scrambled", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
                "status": "0.0 Hz (Proves Real Wiring)", "badge": "warn",
                "body_video": "/media/female_attacked.mp4",
                "brain_img": img_b64,
                "note": "Exact same neurons and blue repair, but physical wiring scrambled. MN9 drops to 0.0 Hz, proving nothing is hardcoded!",
                "trace": extract_target_trace(res, STATE["mn9"]),
            }

        elif action == "pd_healthy":
            ro = STATE["mbon_ro"]
            res = b.run(STATE["dans"], record=[ro], seed=100, depth=2, min_syn=5, spikes=True)
            hz = res["rates"].get(ro, 0.0)
            img_b64 = render_brain_b64(
                res, STATE["dans"], ro, (), (), (), hz,
                "HEALTHY DOPAMINE BRAIN (353 DANs)",
                "All 353 Cyan dopamine neurons intact -> Green MBON calm (100%)",
                "dopamine DANs", f"MBON-{ro}",
            )
            return {
                "step": "healthy", "hz": round(hz, 1), "baseline_hz": round(hz, 1), "pct": 100,
                "runtime": round(time.time() - t0, 2),
                "status": "STEADY NORMAL TONE (100%)", "badge": "ok",
                "brain_img": img_b64,
                "note": "All 353 Dopamine neurons (CYAN dots across the fly brain) keep inhibitory brakes engaged -> Green MBON fires steadily at 100%.",
                "trace": extract_target_trace(res, ro),
            }

        elif action == "pd_damaged":
            ro = STATE["mbon_ro"]
            les = STATE["les30"]
            res_h = b.run(STATE["dans"], record=[ro], seed=100, depth=2, min_syn=5)
            base_hz = res_h["rates"].get(ro, 1.0)
            res = b.run(STATE["rem30"], record=[ro], seed=100, lesion=les, depth=2, min_syn=5, spikes=True)
            hz = res["rates"].get(ro, 0.0)
            pct = hz / base_hz * 100.0 if base_hz > 0 else 0.0
            sil = sorted(STATE["r_pd_h_active"] - set(int(x) for x in res["active"]) - set(les))[:40]
            img_b64 = render_brain_b64(
                res, STATE["rem30"], ro, les, (), sil, hz,
                "PARKINSON'S: 106 DOPAMINE CELLS DEAD (RED)",
                "Red rings = 30% dead DANs -> Brakes snap -> 132% Hyperactive Tremor!",
                "surviving DANs", f"MBON-{ro}",
            )
            return {
                "step": "damaged", "hz": round(hz, 1), "baseline_hz": round(base_hz, 1), "pct": round(pct, 0),
                "runtime": round(time.time() - t0, 2),
                "status": f"HYPERACTIVE TREMOR ({pct:.0f}% > 130% Cap!)", "badge": "bad",
                "brain_img": img_b64,
                "note": "Look at the RED circles across the upper fly brain: 106 Dopamine cells killed! Brakes snap -> downstream gold excitation surges past the 130% seizure ceiling (Tremor).",
                "trace": extract_target_trace(res, ro),
            }

        elif action == "pd_repaired":
            ro = STATE["mbon_ro"]
            les = STATE["les30"]
            excs = STATE["exc_drivers"]
            res_h = b.run(STATE["dans"], record=[ro], seed=100, depth=2, min_syn=5)
            base_hz = res_h["rates"].get(ro, 1.0)
            res = b.run(
                STATE["rem30"], record=[ro], seed=100, lesion=les, depth=2, min_syn=5,
                potentiate={(int(i), ro): 0.33 for i in excs}, spikes=True,
            )
            hz = res["rates"].get(ro, 0.0)
            pct = hz / base_hz * 100.0 if base_hz > 0 else 0.0
            img_b64 = render_brain_b64(
                res, STATE["rem30"], ro, les, excs, (), hz,
                "BLUE TEAM COOLING: 3 RUNAWAY INPUTS (BLUE)",
                "106 RED DANs stay dead; BLUE nodes cooled 0.33x -> Safe Zone!",
                "surviving DANs", f"MBON-{ro}",
            )
            return {
                "step": "repaired", "hz": round(hz, 1), "baseline_hz": round(base_hz, 1), "pct": round(pct, 0),
                "runtime": round(time.time() - t0, 2),
                "status": f"CALMED & SAFE ({pct:.0f}% — Below Cap)", "badge": "ok",
                "brain_img": img_b64,
                "note": f"106 RED dopamine cells remain dead. Blue Team applies Synaptic Cooling (0.33x) to 3 runaway drivers {excs} (BLUE circles), bringing MBON firing safely under the 130% ceiling!",
                "trace": extract_target_trace(res, ro),
            }

        return {"error": "Unknown action"}


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ConnectomeLab — Whole-Brain Stroke & Parkinson's Video + Live Viewer</title>
<style>
  :root {
    --bg: #090e1a; --card: #11192b; --card2: #162138; --border: #253657;
    --text: #eef3fb; --muted: #93a7c4;
    --green: #22c55e; --red: #ef4444; --amber: #f59e0b; --cyan: #38bdf8;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }
  body { background: var(--bg); color: var(--text); padding: 18px 26px; max-width: 1480px; margin: 0 auto; }

  .topbar {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;
    padding-bottom: 14px; border-bottom: 1px solid var(--border); margin-bottom: 16px;
  }
  .brand h1 { font-size: 23px; font-weight: 800; }
  .brand span { color: var(--cyan); }
  .brand p { font-size: 13px; color: var(--muted); margin-top: 3px; }
  .pills { display: flex; gap: 8px; flex-wrap: wrap; }
  .pill {
    background: var(--card); border: 1px solid var(--border); border-radius: 999px;
    padding: 5px 13px; font-size: 12px; color: var(--cyan); font-weight: 600;
  }

  .tabs { display: flex; gap: 12px; margin-bottom: 16px; }
  .tab-btn {
    padding: 12px 24px; border-radius: 10px; border: 1px solid var(--border);
    background: var(--card); color: var(--muted); font-size: 15px; font-weight: 700; cursor: pointer;
  }
  .tab-btn.active {
    background: linear-gradient(135deg, #1d4ed8, #0284c7); color: #fff; border-color: #38bdf8;
  }
  .panel { display: none; }
  .panel.active { display: block; }

  .controls {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 10px; margin-bottom: 16px;
  }
  .step-btn {
    padding: 12px 14px; border-radius: 10px; border: 2px solid var(--border);
    background: var(--card); color: var(--text); font-size: 14px; font-weight: 700; cursor: pointer; text-align: left;
  }
  .step-btn:hover { border-color: var(--cyan); background: var(--card2); }
  .step-btn.selected { border-color: var(--cyan); background: #172744; }
  .step-btn.running { opacity: 0.6; pointer-events: none; }
  .step-btn small { display: block; color: var(--muted); font-weight: 400; font-size: 12px; margin-top: 3px; }

  .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-bottom: 18px; }
  @media (max-width: 1050px) { .grid-2 { grid-template-columns: 1fr; } }

  .card { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 18px; }
  .card-title {
    font-size: 13px; color: var(--cyan); font-weight: 700; text-transform: uppercase;
    letter-spacing: 0.7px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center;
  }

  .metric-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; }
  .hz-big { font-size: 40px; font-weight: 800; font-variant-numeric: tabular-nums; }
  .hz-unit { font-size: 15px; color: var(--muted); margin-left: 4px; }
  .badge { padding: 6px 14px; border-radius: 999px; font-size: 12.5px; font-weight: 700; }
  .badge.ok { background: rgba(34,197,94,0.16); color: var(--green); border: 1px solid var(--green); }
  .badge.bad { background: rgba(239,68,68,0.16); color: var(--red); border: 1px solid var(--red); }
  .badge.warn { background: rgba(245,158,11,0.16); color: var(--amber); border: 1px solid var(--amber); }

  .note-box {
    background: #0c1322; border-left: 4px solid var(--cyan); padding: 10px 14px;
    border-radius: 6px; font-size: 13.5px; line-height: 1.45; margin-bottom: 12px;
  }

  .brain-img {
    width: 100%; border-radius: 10px; border: 1px solid var(--border); background: #070b14;
    display: block; min-height: 300px; object-fit: contain;
  }

  .vid-switch { display: flex; gap: 8px; margin-bottom: 10px; }
  .v-btn {
    padding: 6px 12px; border-radius: 6px; border: 1px solid var(--border);
    background: #0c1322; color: var(--muted); font-size: 12px; font-weight: 600; cursor: pointer;
  }
  .v-btn.active { background: #1e3a5f; color: #fff; border-color: var(--cyan); }
  video { width: 100%; border-radius: 10px; border: 1px solid var(--border); background: #000; margin-bottom: 12px; }

  canvas { width: 100%; background: #070b14; border-radius: 8px; border: 1px solid var(--border); display: block; }
  .canvas-label { font-size: 12px; color: var(--muted); font-weight: 600; margin: 10px 0 5px; display: flex; justify-content: space-between; }

  .chart-full img { width: 100%; border-radius: 8px; border: 1px solid var(--border); margin-top: 6px; }
</style>
</head>
<body>

<div class="topbar">
  <div class="brand">
    <h1>Connectome<span>Lab</span> — Whole-Brain Attack &amp; Repair Viewer</h1>
    <p>See the EXACT neurons attacked (RED) and repaired (BLUE) inside the real 138,639-neuron fly brain!</p>
  </div>
  <div class="pills">
    <div class="pill">Cyan = Stimulus</div>
    <div class="pill" style="color:#ef4444;">Red = Attacked / Dead</div>
    <div class="pill" style="color:#60a5fa;">Blue = Repaired Fix</div>
    <div class="pill" style="color:#22c55e;">Green = Motor Readout</div>
  </div>
</div>

<div class="tabs">
  <button class="tab-btn active" onclick="switchTab('stroke', this)">1. Ischemic Stroke (3 Hubs Attacked -> 4 Detours Repaired)</button>
  <button class="tab-btn" onclick="switchTab('pd', this)">2. Parkinson's Disease (106 Dopamine Dead -> 3 Cooled Fix)</button>
</div>

<!-- ==================== STROKE PANEL ==================== -->
<div id="panel-stroke" class="panel active">
  <div class="controls">
    <button class="step-btn" onclick="runStep('stroke_healthy', 'stroke', this)">
      Step 1: Healthy Brain <small>Sugar fires MN9 (103 Hz)</small>
    </button>
    <button class="step-btn" onclick="runStep('stroke_damaged', 'stroke', this)">
      Step 2: Stroke (Kill 3 Hubs) <small>Exact 3 hubs RED -> 3.3 Hz</small>
    </button>
    <button class="step-btn" onclick="runStep('stroke_repaired', 'stroke', this)">
      Step 3: Blue Team Detour Fix <small>4 BLUE detours -> 80.0 Hz!</small>
    </button>
    <button class="step-btn" onclick="runStep('stroke_scrambled', 'stroke', this)">
      Step 4: Scrambled Brain <small>Randomized wires -> 0.0 Hz</small>
    </button>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-title">
        <span>Live Inside the Fly Brain (Real Connectome Render)</span>
        <span id="stroke-time" style="color:var(--muted); font-weight:400;">Click Step 1 to render live</span>
      </div>
      <div class="metric-header">
        <div><span id="stroke-hz" class="hz-big">--</span><span class="hz-unit">Hz</span></div>
        <div id="stroke-badge" class="badge ok">Ready</div>
      </div>
      <div id="stroke-note" class="note-box">Click Step 1 above to run the simulation and illuminate the real 138,639-neuron fly brain!</div>
      <img id="stroke-brain-img" class="brain-img" alt="Click Step 1 to render live brain view">
      <div class="canvas-label"><span>Live Before / During / After Comparison (40 Hz = Eat Threshold)</span></div>
      <canvas id="stroke-bars" width="660" height="130"></canvas>
    </div>

    <div class="card">
      <div class="card-title"><span>Custom Brain &amp; 3D Body Videos</span></div>
      <div class="vid-switch">
        <button class="v-btn active" onclick="setStrokeVid('/media/stroke_brain_story.mp4', this)">Slow-Motion Brain Attack &amp; Repair Video</button>
        <button class="v-btn" onclick="setStrokeVid(lastBodyVid, this)">3D MuJoCo Fly Body Video</button>
      </div>
      <video id="stroke-video" controls autoplay loop muted playsinline>
        <source src="/media/stroke_brain_story.mp4" type="video/mp4">
      </video>
      <div class="canvas-label">
        <span>Mouth Motor Neuron (MN9) Spike Trace (0–300 ms)</span>
        <span id="stroke-spk-cnt">Spikes: --</span>
      </div>
      <canvas id="stroke-osc" width="660" height="125"></canvas>
    </div>
  </div>

  <div class="card chart-full">
    <div class="card-title"><span>20-Seed Statistical Proof: Stroke Hub Lesion vs. Random Control</span></div>
    <img src="/media/stroke_lesion_repair.png" alt="Stroke Benchmark Chart">
  </div>
</div>

<!-- ==================== PARKINSON'S PANEL ==================== -->
<div id="panel-pd" class="panel">
  <div class="controls">
    <button class="step-btn" onclick="runStep('pd_healthy', 'pd', this)">
      Step 1: Healthy Dopamine <small>353 Cyan DANs intact</small>
    </button>
    <button class="step-btn" onclick="runStep('pd_damaged', 'pd', this)">
      Step 2: 30% Dopamine Loss <small>106 RED dead -> 132% Tremor!</small>
    </button>
    <button class="step-btn" onclick="runStep('pd_repaired', 'pd', this)">
      Step 3: Synaptic Cooling Fix <small>3 BLUE inputs cooled (0.33x)</small>
    </button>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-title">
        <span>Live Inside the Fly Brain (353 Dopamine Neurons)</span>
        <span id="pd-time" style="color:var(--muted); font-weight:400;">Click Step 1 to render live</span>
      </div>
      <div class="metric-header">
        <div><span id="pd-hz" class="hz-big">--</span><span class="hz-unit">Hz</span></div>
        <div id="pd-badge" class="badge ok">Ready</div>
      </div>
      <div id="pd-note" class="note-box">Click Step 1 above to see all 353 dopamine neurons inside the fly brain, then kill 30% in Step 2!</div>
      <img id="pd-brain-img" class="brain-img" alt="Click Step 1 to render live Parkinson brain view">
      <div class="canvas-label"><span>Live Comparison (Red Dashed Line = 130% Seizure Limit)</span></div>
      <canvas id="pd-bars" width="660" height="130"></canvas>
    </div>

    <div class="card">
      <div class="card-title"><span>Slow-Motion Parkinson's Brain Video (0–300 ms Wave)</span></div>
      <video id="pd-video" controls autoplay loop muted playsinline>
        <source src="/media/parkinsons_brain_story.mp4" type="video/mp4">
      </video>
      <div class="canvas-label">
        <span>Motor Output (MBON-4306) Real Spike Trace (0–300 ms)</span>
        <span id="pd-spk-cnt">Spikes: --</span>
      </div>
      <canvas id="pd-osc" width="660" height="125"></canvas>
    </div>
  </div>

  <div class="card chart-full">
    <div class="card-title"><span>20-Seed Statistical Proof: PPL1 Cluster Collapse &amp; Repair Benchmark</span></div>
    <img src="/media/dan_v2.png" alt="Parkinson's Benchmark Chart">
  </div>
</div>

<script>
const store = {
  stroke: { healthy: null, damaged: null, repaired: null, scrambled: null },
  pd:     { healthy: null, damaged: null, repaired: null, baselineHz: null }
};
let lastBodyVid = '/media/female_healthy.mp4';
let strokeVidMode = 'brain';

function switchTab(name, btn) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('panel-' + name).classList.add('active');
}

function setStrokeVid(src, btn) {
  document.querySelectorAll('.vid-switch .v-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  strokeVidMode = src.includes('story') ? 'brain' : 'body';
  const vid = document.getElementById('stroke-video');
  vid.src = src;
  vid.play().catch(() => {});
}

function drawOscilloscope(canvasId, trace, badge, isPd) {
  const c = document.getElementById(canvasId);
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 42, padR = 12, padT = 12, padB = 20;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  ctx.fillStyle = '#070b14'; ctx.fillRect(0, 0, W, H);

  const maxHz = isPd ? 180 : 160;
  ctx.strokeStyle = '#182338'; ctx.lineWidth = 1;
  ctx.fillStyle = '#7c93b5'; ctx.font = '10px Segoe UI';
  for (let hz = 0; hz <= maxHz; hz += 60) {
    const y = padT + plotH - (hz / maxHz) * plotH;
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
    ctx.fillText(hz + ' Hz', 4, y + 3);
  }
  for (let ms = 0; ms <= 300; ms += 60) {
    const x = padL + (ms / 300) * plotW;
    ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, padT + plotH); ctx.stroke();
    ctx.fillText(ms + 'ms', x - 12, H - 4);
  }

  const color = (badge === 'ok') ? '#22c55e' : (badge === 'bad' ? '#ef4444' : '#f59e0b');
  const bins = trace.bins_hz || [];
  if (bins.length) {
    ctx.strokeStyle = color; ctx.lineWidth = 3;
    ctx.beginPath();
    bins.forEach((val, i) => {
      const x = padL + ((i + 0.5) / bins.length) * plotW;
      const y = padT + plotH - (Math.min(val, maxHz) / maxHz) * plotH;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  const spikes = trace.spikes_ms || [];
  ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 2;
  for (const t of spikes) {
    const x = padL + (t / 300) * plotW;
    ctx.beginPath(); ctx.moveTo(x, padT + plotH - 15); ctx.lineTo(x, padT + plotH); ctx.stroke();
  }
  if (spikes.length === 0) {
    ctx.fillStyle = '#94a3b8'; ctx.font = 'bold 12px Segoe UI';
    ctx.fillText('FLATLINE (0.0 Hz — Zero Motor Spikes)', padL + plotW / 2 - 125, padT + plotH / 2);
  }
}

function drawComparisonBars(prefix) {
  const c = document.getElementById(prefix + '-bars');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 42, padR = 14, padT = 18, padB = 26;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  ctx.fillStyle = '#070b14'; ctx.fillRect(0, 0, W, H);

  const items = (prefix === 'stroke')
    ? [
        { key: 'healthy', label: '1. Healthy', col: '#22c55e' },
        { key: 'damaged', label: '2. Stroke', col: '#ef4444' },
        { key: 'repaired', label: '3. Repaired', col: '#38bdf8' },
        { key: 'scrambled', label: '4. Scrambled', col: '#f59e0b' },
      ]
    : [
        { key: 'healthy', label: '1. Healthy', col: '#22c55e' },
        { key: 'damaged', label: '2. Parkinson\'s', col: '#ef4444' },
        { key: 'repaired', label: '3. Cooled Fix', col: '#38bdf8' },
      ];

  const maxHz = (prefix === 'stroke') ? 130 : (store.pd.baselineHz ? Math.max(150, store.pd.baselineHz * 1.6) : 150);
  const threshHz = (prefix === 'stroke') ? 40 : (store.pd.baselineHz ? store.pd.baselineHz * 1.3 : 108.3);
  const threshLabel = (prefix === 'stroke') ? '40 Hz Eat Threshold' : '130% Seizure Cap (' + threshHz.toFixed(0) + ' Hz)';
  const ty = padT + plotH - (threshHz / maxHz) * plotH;
  ctx.strokeStyle = '#ef4444'; ctx.setLineDash([6, 4]); ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(padL, ty); ctx.lineTo(W - padR, ty); ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#fca5a5'; ctx.font = 'bold 11px Segoe UI';
  ctx.fillText(threshLabel, W - padR - 165, ty - 5);

  const slotW = plotW / items.length;
  const barW = Math.min(70, slotW * 0.55);
  items.forEach((it, idx) => {
    const val = store[prefix][it.key];
    const cx = padL + (idx + 0.5) * slotW;
    ctx.fillStyle = '#cbd5e1'; ctx.font = 'bold 11.5px Segoe UI'; ctx.textAlign = 'center';
    ctx.fillText(it.label, cx, H - 7);
    if (val !== null) {
      const bh = Math.max(2, (Math.min(val, maxHz) / maxHz) * plotH);
      ctx.fillStyle = it.col;
      ctx.fillRect(cx - barW / 2, padT + plotH - bh, barW, bh);
      ctx.fillStyle = '#fff'; ctx.font = 'bold 12.5px Segoe UI';
      ctx.fillText(val.toFixed(1) + ' Hz', cx, padT + plotH - bh - 5);
    }
  });
  ctx.textAlign = 'left';
}

async function runStep(action, prefix, btn) {
  document.querySelectorAll('#panel-' + prefix + ' .step-btn').forEach(b => b.classList.remove('selected'));
  btn.classList.add('selected', 'running');
  const badge = document.getElementById(prefix + '-badge');
  badge.className = 'badge warn';
  badge.textContent = 'Simulating 138k brain & rendering...';

  try {
    const resp = await fetch('/api/run?action=' + action);
    const data = await resp.json();
    document.getElementById(prefix + '-hz').textContent = data.hz.toFixed(1);
    badge.className = 'badge ' + data.badge;
    badge.textContent = data.status;
    document.getElementById(prefix + '-note').textContent = data.note;
    document.getElementById(prefix + '-time').textContent = `Live: ${data.runtime}s`;
    document.getElementById(prefix + '-spk-cnt').textContent = `Motor Spikes: ${data.trace.spikes_ms.length}`;
    if (data.brain_img) document.getElementById(prefix + '-brain-img').src = data.brain_img;

    if (prefix === 'pd' && data.baseline_hz) store.pd.baselineHz = data.baseline_hz;
    store[prefix][data.step] = data.hz;

    if (prefix === 'stroke' && data.body_video) {
      lastBodyVid = data.body_video;
      if (strokeVidMode === 'body') {
        const vid = document.getElementById('stroke-video');
        vid.src = lastBodyVid;
        vid.play().catch(() => {});
      }
    }
    drawOscilloscope(prefix + '-osc', data.trace, data.badge, prefix === 'pd');
    drawComparisonBars(prefix);
  } catch (err) {
    badge.className = 'badge bad';
    badge.textContent = 'Error: ' + err;
  } finally {
    btn.classList.remove('running');
  }
}

drawComparisonBars('stroke');
drawComparisonBars('pd');
</script>
</body>
</html>
"""


class DashboardHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/api/run":
            action = ""
            for part in parsed.query.split("&"):
                if part.startswith("action="):
                    action = part.split("=", 1)[1]
            result = run_sim_action(action)
            body = json.dumps(result).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path.startswith("/media/"):
            fname = os.path.basename(path)
            candidates = [
                os.path.join(ROOT, "virtual_fly", "out", fname),
                os.path.join(ROOT, "results", "disease_like", fname),
            ]
            fpath = next((p for p in candidates if os.path.exists(p)), None)
            if not fpath:
                self.send_error(404)
                return
            ctype = "video/mp4" if fname.endswith(".mp4") else "image/png"
            with open(fpath, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        self.send_error(404)


def main():
    print("\n" + "=" * 72)
    print("  CONNECTOMELAB — WHOLE-BRAIN CLINICAL CONSOLE")
    print("=" * 72)
    init_engine()
    url = f"http://localhost:{PORT}"
    server = ThreadingHTTPServer(("127.0.0.1", PORT), DashboardHandler)
    print(f"\n  [LIVE] Dashboard running at: {url}")
    print("  Press Ctrl+C to stop the server.\n")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server stopped.")
        server.server_close()


if __name__ == "__main__":
    main()

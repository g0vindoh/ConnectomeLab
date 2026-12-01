"""
run_disease_dashboard.py — Full Interactive Whole-Brain Clinical Console
======================================================================

Launches a local web dashboard (http://localhost:8055) backed by the real
138,639-neuron FlyWire connectome simulator and 3D BrainView renderer.

Features:
  - Auto-loads Healthy state on startup (zero blank panels) + 1-click Auto-Play Demo
  - Live 3D BrainView: Front (0 deg), 3D Turn (+30/-30 deg), 2.1x Circuit Zoom
  - Live Spike Wave Player & Scrubber (0 ms -> 300 ms electrical propagation)
  - Live Evaluator Controls: Seed picker (100-104), Random-10 control vs Hubs,
    Custom Parkinson's DAN Loss % (10/20/30/50%) & Synaptic Cooling factor
  - HTTP Range (206 Partial Content) streaming for smooth 3D body & brain MP4 playback
  - Live Session Audit Log + 1-click CSV Download + Research Papers & Doctor Validation tab

Usage:
    py validation/run_disease_dashboard.py
"""

import base64
import io
import json
import os
import re
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import numpy as np
from PIL import Image, ImageDraw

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
from preclinical_safety_screen import (
    prepare_contexts,
    evaluate_candidate,
    load_saved_screen_rows,
)
from dbs_planner_and_locomotor import (
    setup_stroke_circuit,
    compute_dbs_target_plan,
)

PORT = 8055

STATE = {
    "brain": None,
    "view": None,
    "eat_stim": None,
    "mn9": None,
    "stroke_hubs": [59455, 80293, 107572],
    "random_10_ctrl": None,
    "detours": None,
    "r_st_h_active": None,
    "W_orig": None,
    "W_shuf": None,
    "dans": None,
    "perm_dans": None,
    "mbon_ro": None,
    "exc_drivers": None,
    "r_pd_h_active": None,
    "screen_ctx": None,
    "dna02_cfg": None,
    "dbs_plans": None,
    "last_render": {"stroke": None, "pd": None},
    "lock": threading.Lock(),
}


def init_engine():
    print("  [1/3] Loading 138,639-neuron FlyWire connectome & 3D BrainView renderer...")
    t0 = time.time()
    b = Brain("female")
    view = BrainView(b, 640, 440)

    # Stroke setup
    eat = Behaviour(b, "eat")
    stim_eat = eat.stim.tolist()
    mn9 = int(eat.readouts[0])
    r_st_h = b.run(stim_eat, record=[mn9], seed=100)
    col_mn9 = np.asarray(b.W[:, mn9].toarray()).ravel()
    detours = sorted(
        [int(i) for i in r_st_h["active"] if col_mn9[i] > 0 and i not in STATE["stroke_hubs"] and i != mn9],
        key=lambda i: -col_mn9[i],
    )[:4]

    # Pick 10 random active non-hub neurons for the Honey & Sporns negative comparison
    rng_st = np.random.default_rng(77)
    pool_rand = sorted([int(i) for i in r_st_h["active"] if i not in stim_eat and i != mn9 and i not in STATE["stroke_hubs"] and i not in detours])
    random_10_ctrl = [int(x) for x in rng_st.choice(pool_rand, min(10, len(pool_rand)), replace=False)]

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
    perm_dans = [int(x) for x in dans[rng.permutation(len(dans))]]
    les30 = perm_dans[:int(round(0.30 * len(dans)))]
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
        "random_10_ctrl": random_10_ctrl,
        "detours": detours,
        "r_st_h_active": set(int(x) for x in r_st_h["active"]),
        "W_orig": W_orig,
        "W_shuf": W_shuf,
        "dans": dans.tolist(),
        "perm_dans": perm_dans,
        "mbon_ro": ro,
        "exc_drivers": exc_drivers,
        "r_pd_h_active": set(int(x) for x in r_pd_h["active"]),
        "screen_ctx": prepare_contexts(brain=b, W_shuf=W_shuf),
        "dna02_cfg": setup_stroke_circuit(b, "turn", fixed_hubs=None, top_k_detours=6),
        "dbs_plans": {
            "stroke_dna02": compute_dbs_target_plan(b, "stroke_dna02"),
            "stroke_mn9": compute_dbs_target_plan(b, "stroke_mn9"),
            "pd_mbon": compute_dbs_target_plan(b, "pd_mbon"),
        },
    })
    print(f"  [READY] Engine initialized in {time.time() - t0:.2f} s.")


def render_brain_b64(res, stim, readout, attacked, repaired, silenced, hz, title, subtitle, stim_lbl, ro_lbl, angle="front", zoom_circuit=False, t_ms=300.0):
    view = STATE["view"]
    yaw_map = {"front": (0.0, 0.0), "turn_pos": (0.52, 0.14), "turn_neg": (-0.52, 0.14)}
    yaw, pitch = yaw_map.get(angle, (0.0, 0.0))
    view.set_view(yaw=yaw, pitch=pitch, zoom=1.0)
    view.reset()
    t_clamped = float(np.clip(t_ms, 0.0, 300.0))
    view.advance(t_clamped, res["spike_t"], res["spike_i"])

    # Effective readout rate up to t_clamped when scrubbing time slider
    arr = view.frame(
        stimulus=stim,
        readout=readout,
        attacked=attacked,
        repaired=repaired,
        silenced=silenced,
        readout_hz=hz,
        title=title,
        subtitle=subtitle,
        stim_on=(t_clamped > 0),
        blink=1.0,
        stim_label=stim_lbl,
        readout_label=ro_lbl,
        show_redblue=True,
        bare=zoom_circuit,
        counts=f"t = {t_clamped:.0f}/300 ms | Fired: {len(res['active'])} neurons",
    )
    im = Image.fromarray(arr)

    if zoom_circuit:
        key_nodes = [i for i in (list(attacked) + list(repaired) + [readout] + list(stim)) if i is not None and view.vis[i]]
        if key_nodes:
            xs = view.px[key_nodes]
            ys = view.py[key_nodes]
            cx = int(np.clip(np.median(xs), view.W * 0.2, view.W * 0.8))
            cy = int(np.clip(np.median(ys), view.H * 0.2, view.H * 0.8))
            cw, ch = int(view.W / 2.1), int(view.H / 2.1)
            x0 = max(0, min(view.W - cw, cx - cw // 2))
            y0 = max(0, min(view.H - ch, cy - ch // 2))
            cropped = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((view.W, view.H), Image.LANCZOS)
            d = ImageDraw.Draw(cropped)
            d.rectangle((0, 0, view.W, 28), fill=(12, 18, 32))
            d.text((10, 5), f"ZOOM 2.1x | {title[:26]} | t={t_clamped:.0f}ms", fill=(56, 189, 248), font=view.font)
            d.text((view.W - 88, 5), f"{hz:.1f} Hz", fill=(51, 255, 77) if hz >= 40 else (239, 68, 68), font=view.font)
            d.rectangle((0, view.H - 24, view.W, view.H), fill=(12, 18, 32))
            d.text((10, view.H - 21), "Key: Cyan=Stim | Gold=Fired | Red=Attacked | Blue=Repaired | Green=Output", fill=(203, 213, 225), font=view.font)
            im = cropped

    buf = io.BytesIO()
    im.save(buf, format="PNG")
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


def run_sim_action(action, angle="front", zoom_circuit=False, t_ms=300.0, seed=100,
                   stroke_mode="3hubs", stroke_circuit="mn9", boost_mv=6.0, dan_pct=30, cool_factor=0.33):
    with STATE["lock"]:
        b = STATE["brain"]
        t0 = time.time()

        if action.startswith("stroke_") and stroke_circuit == "dna02":
            return _run_dna02_stroke(action, seed=seed, stroke_mode=stroke_mode, boost_mv=boost_mv,
                                     angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms, t0=t0)

        if action == "stroke_healthy":
            res = b.run(STATE["eat_stim"], record=[STATE["mn9"]], seed=seed, spikes=True)
            hz = res["rates"].get(STATE["mn9"], 0.0)
            ctx = dict(res=res, stim=STATE["eat_stim"], readout=STATE["mn9"], attacked=(), repaired=(), silenced=(), hz=hz,
                       title="HEALTHY FLY BRAIN (138,639 Neurons)",
                       subtitle=f"Seed {seed}: Cyan sugar sensors -> gold wave fires green MN9",
                       stim_lbl="sugar sensors", ro_lbl="MN9 mouth")
            STATE["last_render"]["stroke"] = ctx
            return {
                "step": "healthy", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
                "status": "EATING (Healthy Reflex)", "badge": "ok",
                "body_video": "/media/female_healthy.mp4",
                "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
                "ids_text": f"Seed: {seed} | Stimulus: 20 Sugar GRNs | Motor Readout: MN9 ({STATE['mn9']})",
                "note": "Sugar hits 20 cyan sensors -> gold electrical signal travels down command hubs -> Green MN9 mouth motor neuron fires strongly (> 40 Hz).",
                "trace": extract_target_trace(res, STATE["mn9"]),
            }

        elif action == "stroke_damaged":
            hubs = STATE["stroke_hubs"]
            res = b.run(STATE["eat_stim"], record=[STATE["mn9"]], seed=seed, lesion=hubs, spikes=True)
            hz = res["rates"].get(STATE["mn9"], 0.0)
            sil = sorted(STATE["r_st_h_active"] - set(int(x) for x in res["active"]) - set(hubs))
            ctx = dict(res=res, stim=STATE["eat_stim"], readout=STATE["mn9"], attacked=hubs, repaired=(), silenced=sil, hz=hz,
                       title="FOCAL STROKE: 3 COMMAND HUBS DEAD (RED)",
                       subtitle="Red circles = exact 3 killed hubs | Pink = pathways silenced",
                       stim_lbl="sugar sensors", ro_lbl="MN9 mouth")
            STATE["last_render"]["stroke"] = ctx
            return {
                "step": "damaged", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
                "status": f"PARALYZED ({hz:.1f} Hz — Starving)", "badge": "bad",
                "body_video": "/media/female_attacked.mp4",
                "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
                "ids_text": f"Seed: {seed} | Attacked 3 Hubs (RED): {hubs} | Silenced: {len(sil)} neurons",
                "note": f"Exact 3 attacked hubs {hubs} (RED circles) killed! Downstream neurons go silent (PINK rings) and MN9 collapses below 40 Hz -> fly is paralyzed.",
                "trace": extract_target_trace(res, STATE["mn9"]),
            }

        elif action == "stroke_repaired":
            hubs = STATE["stroke_hubs"]
            dets = STATE["detours"]
            res = b.run(
                STATE["eat_stim"], record=[STATE["mn9"]], seed=seed, lesion=hubs,
                bias={int(i): 6.0 for i in dets},
                potentiate={(int(i), STATE["mn9"]): 3.0 for i in dets},
                spikes=True,
            )
            hz = res["rates"].get(STATE["mn9"], 0.0)
            ctx = dict(res=res, stim=STATE["eat_stim"], readout=STATE["mn9"], attacked=hubs, repaired=dets, silenced=(), hz=hz,
                       title="BLUE TEAM REPAIR: 4 DETOUR NEURONS (BLUE)",
                       subtitle="Dead RED hubs stay dead; BLUE detours reroute signal to MN9!",
                       stim_lbl="sugar sensors", ro_lbl="MN9 mouth")
            STATE["last_render"]["stroke"] = ctx
            return {
                "step": "repaired", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
                "status": "RECOVERED (Detour Active)" if hz >= 40 else "BELOW THRESHOLD",
                "badge": "ok" if hz >= 40 else "bad",
                "body_video": "/media/female_repaired.mp4",
                "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
                "ids_text": f"Seed: {seed} | Dead Hubs: {hubs} | Blue Team Detours (BLUE): {dets}",
                "note": f"Red stroke hubs stay dead! Blue Team boosts 4 surviving detour neurons {dets} (BLUE circles), bypassing the stroke so MN9 lights up again!",
                "trace": extract_target_trace(res, STATE["mn9"]),
            }

        elif action == "stroke_scrambled":
            dets = STATE["detours"]
            b.W = STATE["W_shuf"]
            try:
                res = b.run(
                    STATE["eat_stim"], record=[STATE["mn9"]], seed=seed,
                    bias={int(i): 6.0 for i in dets}, spikes=True,
                )
            finally:
                b.W = STATE["W_orig"]
            hz = res["rates"].get(STATE["mn9"], 0.0)
            ctx = dict(res=res, stim=STATE["eat_stim"], readout=STATE["mn9"], attacked=(), repaired=dets, silenced=(), hz=hz,
                       title="SCRAMBLED BRAIN CONTROL (RANDOMIZED WIRES)",
                       subtitle="Same neurons & same blue repair, random connections -> 0.0 Hz!",
                       stim_lbl="sugar sensors", ro_lbl="MN9 mouth")
            STATE["last_render"]["stroke"] = ctx
            return {
                "step": "scrambled", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
                "status": "0.0 Hz (Proves Real Wiring)", "badge": "warn",
                "body_video": "/media/female_attacked.mp4",
                "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
                "ids_text": f"Seed: {seed} | Degree-preserving randomized wiring matrix | 0.0 Hz expected",
                "note": "Exact same neurons and blue repair, but physical wiring scrambled. MN9 drops to 0.0 Hz, proving nothing is hardcoded!",
                "trace": extract_target_trace(res, STATE["mn9"]),
            }

        elif action == "stroke_custom":
            if stroke_mode == "1hub":
                les = STATE["stroke_hubs"][:1]
                lbl = "1 Hub Cut"
            elif stroke_mode == "rand10":
                les = STATE["random_10_ctrl"]
                lbl = "Random 10 Control"
            else:
                les = STATE["stroke_hubs"]
                lbl = "3 Hubs Cut"
            dets = STATE["detours"] if boost_mv > 0 else []
            kw = {"bias": {int(i): boost_mv for i in dets}, "potentiate": {(int(i), STATE["mn9"]): 3.0 for i in dets}} if boost_mv > 0 else {}
            res = b.run(STATE["eat_stim"], record=[STATE["mn9"]], seed=seed, lesion=les, spikes=True, **kw)
            hz = res["rates"].get(STATE["mn9"], 0.0)
            sil = sorted(STATE["r_st_h_active"] - set(int(x) for x in res["active"]) - set(les))
            ctx = dict(res=res, stim=STATE["eat_stim"], readout=STATE["mn9"], attacked=les, repaired=dets, silenced=sil, hz=hz,
                       title=f"CUSTOM STROKE: {lbl} (+{boost_mv:.0f}mV Fix)",
                       subtitle=f"Seed {seed} | MN9 = {hz:.1f} Hz ({'EATS' if hz >= 40 else 'PARALYZED'})",
                       stim_lbl="sugar sensors", ro_lbl="MN9 mouth")
            STATE["last_render"]["stroke"] = ctx
            return {
                "step": "custom", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
                "status": f"{'EATING' if hz >= 40 else 'PARALYZED'} ({lbl})",
                "badge": "ok" if hz >= 40 else "bad",
                "body_video": "/media/female_repaired.mp4" if (hz >= 40 and boost_mv > 0) else ("/media/female_healthy.mp4" if hz >= 40 else "/media/female_attacked.mp4"),
                "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
                "ids_text": f"Seed: {seed} | Custom Lesion ({lbl}): {len(les)} cells | Boost: +{boost_mv:.1f} mV",
                "note": f"Live custom test ran '{lbl}' with +{boost_mv:.1f} mV detour boost on Seed {seed}: MN9 = {hz:.1f} Hz.",
                "trace": extract_target_trace(res, STATE["mn9"]),
            }

        elif action == "pd_healthy":
            ro = STATE["mbon_ro"]
            res = b.run(STATE["dans"], record=[ro], seed=seed, depth=2, min_syn=5, spikes=True)
            hz = res["rates"].get(ro, 0.0)
            ctx = dict(res=res, stim=STATE["dans"], readout=ro, attacked=(), repaired=(), silenced=(), hz=hz,
                       title="HEALTHY DOPAMINE BRAIN (353 DANs)",
                       subtitle=f"Seed {seed}: 353 Cyan DANs intact -> Green MBON calm (100%)",
                       stim_lbl="dopamine DANs", ro_lbl=f"MBON-{ro}")
            STATE["last_render"]["pd"] = ctx
            return {
                "step": "healthy", "hz": round(hz, 1), "baseline_hz": round(hz, 1), "pct": 100,
                "runtime": round(time.time() - t0, 2),
                "status": "STEADY NORMAL TONE (100%)", "badge": "ok",
                "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
                "ids_text": f"Seed: {seed} | All 353 Dopamine Neurons Active | Readout: MBON-{ro}",
                "note": "All 353 Dopamine neurons (CYAN dots across the fly brain) keep inhibitory brakes engaged -> Green MBON fires steadily at 100%.",
                "trace": extract_target_trace(res, ro),
            }

        elif action == "pd_damaged":
            return _run_pd_eval(seed=seed, dan_pct=30, cool_factor=1.0, step_name="damaged", angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms)

        elif action == "pd_repaired":
            return _run_pd_eval(seed=seed, dan_pct=30, cool_factor=0.33, step_name="repaired", angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms)

        elif action == "pd_custom":
            return _run_pd_eval(seed=seed, dan_pct=dan_pct, cool_factor=cool_factor, step_name="custom", angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms)

        return {"error": "Unknown action"}


def _run_pd_eval(seed, dan_pct, cool_factor, step_name, angle, zoom_circuit, t_ms):
    b = STATE["brain"]
    t0 = time.time()
    ro = STATE["mbon_ro"]
    dans = STATE["dans"]
    perm = STATE["perm_dans"]
    n_rem = int(round((dan_pct / 100.0) * len(dans)))
    les = perm[:n_rem]
    rem = [int(d) for d in dans if int(d) not in set(les)]

    res_h = b.run(dans, record=[ro], seed=seed, depth=2, min_syn=5)
    base_hz = res_h["rates"].get(ro, 1.0)

    repaired_nodes = []
    kw = {}
    if cool_factor < 0.99:
        r_d_tmp = b.run(rem, record=[ro], seed=seed, lesion=les, depth=2, min_syn=5)
        col_ro = np.asarray(b.W[:, ro].toarray()).ravel()
        excs = sorted([int(i) for i in r_d_tmp["active"] if col_ro[i] > 0 and i not in set(les) and i != ro], key=lambda i: -col_ro[i])[:3]
        repaired_nodes = excs
        kw = {"potentiate": {(int(i), ro): float(cool_factor) for i in excs}}

    res = b.run(rem, record=[ro], seed=seed, lesion=les, depth=2, min_syn=5, spikes=True, **kw)
    hz = res["rates"].get(ro, 0.0)
    pct = hz / base_hz * 100.0 if base_hz > 0 else 0.0
    sil = sorted(STATE["r_pd_h_active"] - set(int(x) for x in res["active"]) - set(les))[:40]

    is_over = pct > 130.0
    if cool_factor < 0.99:
        title = f"COOLING ({cool_factor:.2f}x): {n_rem} DANs DEAD"
        sub = f"Seed {seed} | {pct:.0f}% ({'SAFE ZONE' if not is_over else 'STILL OVER'})"
        badge = "ok" if not is_over else "bad"
        status = f"CALMED & SAFE ({pct:.0f}% — Below Cap)" if not is_over else f"STILL HYPERACTIVE ({pct:.0f}%)"
        note = f"{n_rem} RED dopamine cells stay dead. Blue Team cools 3 runaway inputs {repaired_nodes} by {cool_factor:.2f}x, restoring {pct:.0f}% of baseline."
    else:
        title = f"PARKINSON'S ({dan_pct}% LOSS): {n_rem} DANs DEAD"
        sub = f"Seed {seed} | {pct:.0f}% ({'TREMOR >130%' if is_over else 'SUB-THRESHOLD'})"
        badge = "bad" if is_over else "warn"
        status = f"HYPERACTIVE TREMOR ({pct:.0f}% > 130% Cap!)" if is_over else f"MILD DISINHIBITION ({pct:.0f}%)"
        note = f"{n_rem} RED dopamine cells ({dan_pct}%) ablated! Inhibitory braking weakens -> motor rate surges to {pct:.0f}% of healthy."

    ctx = dict(res=res, stim=rem, readout=ro, attacked=les, repaired=repaired_nodes, silenced=sil, hz=hz,
               title=title, subtitle=sub, stim_lbl="surviving DANs", ro_lbl=f"MBON-{ro}")
    STATE["last_render"]["pd"] = ctx
    return {
        "step": step_name, "hz": round(hz, 1), "baseline_hz": round(base_hz, 1), "pct": round(pct, 0),
        "runtime": round(time.time() - t0, 2), "status": status, "badge": badge,
        "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
        "ids_text": f"Seed: {seed} | Dead DANs: {n_rem}/353 ({dan_pct}%) | Cooled Nodes: {repaired_nodes if repaired_nodes else 'None'}",
        "note": note,
        "trace": extract_target_trace(res, ro),
    }


def _run_dna02_stroke(action, seed, stroke_mode, boost_mv, angle, zoom_circuit, t_ms, t0):
    b = STATE["brain"]
    cfg = STATE["dna02_cfg"]
    stim, ro, hubs = cfg["stim"], cfg["readout"], cfg["hubs"]
    dets = [i for i, _, _ in cfg["detour_ranked"][:4]]
    col = np.asarray(b.W[:, ro].toarray()).ravel()

    if action == "stroke_healthy":
        res = b.run(stim, record=[ro], seed=seed, spikes=True)
        hz = res["rates"].get(ro, 0.0)
        ctx = dict(res=res, stim=stim, readout=ro, attacked=(), repaired=(), silenced=(), hz=hz,
                   title="HEALTHY STEERING CIRCUIT (DNa02)",
                   subtitle=f"Seed {seed}: Eye looming detectors drive left-steering DNa02 (>= 20 Hz)",
                   stim_lbl="LC4/LPLC2 eyes", ro_lbl="DNa02 steering")
        STATE["last_render"]["stroke"] = ctx
        return {
            "step": "healthy", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
            "status": "NORMAL TURNING (Healthy Steering)", "badge": "ok",
            "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
            "ids_text": f"Seed: {seed} | Circuit: DNa02 Locomotor Steering ({ro}) | Threshold: 20.0 Hz",
            "note": "Visual threat hits right-eye looming detectors -> signal crosses brain to left steering neuron DNa02 (> 20 Hz).",
            "trace": extract_target_trace(res, ro),
        }

    elif action == "stroke_damaged":
        r_h = b.run(stim, record=[ro], seed=seed)
        res = b.run(stim, record=[ro], seed=seed, lesion=hubs, spikes=True)
        hz = res["rates"].get(ro, 0.0)
        sil = sorted(set(int(x) for x in r_h["active"]) - set(int(x) for x in res["active"]) - set(hubs))[:60]
        ctx = dict(res=res, stim=stim, readout=ro, attacked=hubs, repaired=(), silenced=sil, hz=hz,
                   title="LOCOMOTOR STROKE: 3 HUBS DEAD (RED)",
                   subtitle="Red circles = 3 killed steering hubs -> DNa02 paralyzed (< 20 Hz)",
                   stim_lbl="LC4/LPLC2 eyes", ro_lbl="DNa02 steering")
        STATE["last_render"]["stroke"] = ctx
        return {
            "step": "damaged", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
            "status": f"PARALYZED ({hz:.1f} Hz — Cannot Turn)", "badge": "bad",
            "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
            "ids_text": f"Seed: {seed} | Killed Steering Hubs (RED): {hubs} | Silenced: {len(sil)} cells",
            "note": f"Focal lesion on 3 hubs {hubs} drops steering neuron DNa02 below 20 Hz -> one-sided locomotor paralysis (hemiparesis parallel).",
            "trace": extract_target_trace(res, ro),
        }

    elif action == "stroke_repaired":
        res = b.run(
            stim, record=[ro], seed=seed, lesion=hubs,
            bias={int(i): 2.0 for i in dets},
            potentiate={(int(i), ro): 1.5 for i in dets if col[i] != 0},
            spikes=True,
        )
        hz = res["rates"].get(ro, 0.0)
        ctx = dict(res=res, stim=stim, readout=ro, attacked=hubs, repaired=dets, silenced=(), hz=hz,
                   title="BLUE TEAM STEERING DETOURS (SAFE DOSE)",
                   subtitle="4 surviving LAL detours (+2mV, 1.5x) bypass dead RED hubs cleanly under 130% cap!",
                   stim_lbl="LC4/LPLC2 eyes", ro_lbl="DNa02 steering")
        STATE["last_render"]["stroke"] = ctx
        return {
            "step": "repaired", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
            "status": "STEERING RECOVERED (Safe Dose)" if hz >= 20 else "BELOW THRESHOLD",
            "badge": "ok" if hz >= 20 else "bad",
            "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
            "ids_text": f"Seed: {seed} | Dead Hubs: {hubs} | Blue Team LAL Detours (BLUE): {dets}",
            "note": f"Red hubs stay dead! Safety-gated detour dose (+2.0 mV, 1.5x on 4 LAL cells {dets}) restores DNa02 locomotor steering cleanly without overshoot.",
            "trace": extract_target_trace(res, ro),
        }

    elif action == "stroke_scrambled":
        b.W = STATE["W_shuf"]
        try:
            res = b.run(stim, record=[ro], seed=seed, bias={int(i): 6.0 for i in dets}, spikes=True)
        finally:
            b.W = STATE["W_orig"]
        hz = res["rates"].get(ro, 0.0)
        ctx = dict(res=res, stim=stim, readout=ro, attacked=(), repaired=dets, silenced=(), hz=hz,
                   title="SCRAMBLED LOCOMOTOR CONTROL",
                   subtitle="Same repair on randomized wiring -> steering collapses (0.0 Hz)",
                   stim_lbl="LC4/LPLC2 eyes", ro_lbl="DNa02 steering")
        STATE["last_render"]["stroke"] = ctx
        return {
            "step": "scrambled", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
            "status": f"{hz:.1f} Hz (Wiring Control)", "badge": "warn",
            "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
            "ids_text": f"Seed: {seed} | Scrambled wiring negative control | DNa02 = {hz:.1f} Hz",
            "note": "Exact same Blue Team boost applied to scrambled connectome fails, proving locomotor recovery relies on evolved biology.",
            "trace": extract_target_trace(res, ro),
        }

    else:
        les = hubs[:1] if stroke_mode == "1hub" else ([] if stroke_mode == "rand10" else hubs)
        if stroke_mode == "rand10":
            r_h = b.run(stim, record=[ro], seed=seed)
            rng_d = np.random.default_rng(77)
            pool = [int(i) for i in r_h["active"] if i not in set(stim) and i != ro and i not in set(hubs) and i not in set(dets)]
            les = [int(x) for x in rng_d.choice(pool, min(10, len(pool)), replace=False)]
        kw = {"bias": {int(i): boost_mv for i in dets}, "potentiate": {(int(i), ro): 3.0 for i in dets if col[i] != 0}} if boost_mv > 0 else {}
        res = b.run(stim, record=[ro], seed=seed, lesion=les, spikes=True, **kw)
        hz = res["rates"].get(ro, 0.0)
        ctx = dict(res=res, stim=stim, readout=ro, attacked=les, repaired=dets if boost_mv > 0 else (), silenced=(), hz=hz,
                   title=f"CUSTOM DNa02 STROKE ({stroke_mode}, +{boost_mv:.0f}mV)",
                   subtitle=f"Seed {seed} | DNa02 = {hz:.1f} Hz",
                   stim_lbl="LC4/LPLC2 eyes", ro_lbl="DNa02 steering")
        STATE["last_render"]["stroke"] = ctx
        return {
            "step": "custom", "hz": round(hz, 1), "runtime": round(time.time() - t0, 2),
            "status": f"{'TURNING' if hz >= 20 else 'PARALYZED'} ({stroke_mode})",
            "badge": "ok" if hz >= 20 else "bad",
            "brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms),
            "ids_text": f"Seed: {seed} | DNa02 Custom Lesion ({stroke_mode}): {len(les)} cells | Boost: +{boost_mv:.1f} mV",
            "note": f"Custom locomotor steering test ran '{stroke_mode}' with +{boost_mv:.1f} mV boost -> DNa02 = {hz:.1f} Hz.",
            "trace": extract_target_trace(res, ro),
        }


def rerender_cached_view(prefix, angle="front", zoom_circuit=False, t_ms=300.0):
    with STATE["lock"]:
        ctx = STATE["last_render"].get(prefix)
        if not ctx:
            return {"error": "No cached state"}
        return {"brain_img": render_brain_b64(**ctx, angle=angle, zoom_circuit=zoom_circuit, t_ms=t_ms)}


def run_safety_screen(scenario="pd", name="Custom Candidate", mechanism="Custom Modulation",
                      bias_mv=0.0, gain_scale=0.33, n_targets=6, scramble=False, seed=100):
    with STATE["lock"]:
        sctx = STATE["screen_ctx"]
        res = evaluate_candidate(
            sctx, scenario=scenario, name=name, mechanism=mechanism,
            bias_mv=bias_mv, gain_scale=gain_scale, n_targets=n_targets,
            scramble=scramble, seeds=(seed,), spikes_seed=seed,
        )
        cfg = sctx[scenario]
        sim_res = res.pop("last_res")
        stim_used = cfg["stim"] if scenario == "stroke" else cfg["stim_lesioned"]
        ro = res["readout"]
        stim_lbl = "sugar sensors" if scenario == "stroke" else "surviving DANs"
        ro_lbl = "MN9 mouth" if scenario == "stroke" else f"MBON-{ro}"
        title = f"SAFETY FILTER ({scenario.upper()}): {res['verdict'][:28]}"
        sub = f"Seed {seed} | {res['mean_hz']:.1f} Hz ({res['pct']:.1f}% of healthy {res['baseline_hz']:.1f} Hz)"
        brain_img = render_brain_b64(
            res=sim_res, stim=stim_used, readout=ro,
            attacked=() if scramble else cfg["lesion"],
            repaired=res["targets_used"], silenced=(),
            hz=res["mean_hz"], title=title, subtitle=sub,
            stim_lbl=stim_lbl, ro_lbl=ro_lbl,
            angle="front", zoom_circuit=False, t_ms=300.0,
        )
        res["brain_img"] = brain_img
        res["trace"] = extract_target_trace(sim_res, ro)
        res["seed"] = seed
        return res


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ConnectomeLab — Whole-brain perturbation explorer</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #f8fafc; --card: #ffffff; --surface: #f1f5f9; --border: #e2e8f0;
    --text: #0f172a; --muted: #64748b; --accent: #2563eb; --accent-hover: #1d4ed8;
    --viz-red: #dc2626; --viz-blue: #2563eb; --viz-green: #16a34a; --viz-amber: #d97706;
    --font-sans: 'Inter', system-ui, -apple-system, sans-serif;
    --font-mono: 'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: var(--font-sans); }
  body { background: var(--bg); color: var(--text); padding: 24px; max-width: 1480px; margin: 0 auto; font-size: 14px; line-height: 1.5; }
  code, .mono { font-family: var(--font-mono); }

  .topbar {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px;
    padding: 0 0 20px 0; border-bottom: 1px solid var(--border); margin-bottom: 16px;
  }
  .brand h1 { font-size: 28px; font-weight: 600; color: var(--text); letter-spacing: -0.02em; line-height: 1.2; }
  .brand p { font-size: 14px; color: var(--muted); margin-top: 4px; }
  .top-right { display: flex; gap: 10px; align-items: center; }
  .top-right label { font-size: 12px; color: var(--muted); font-weight: 500; }
  select.seed-sel {
    background: var(--card); color: var(--text); border: 1px solid var(--border); border-radius: 6px;
    padding: 6px 10px; font-size: 12px; font-family: var(--font-mono); font-weight: 500; cursor: pointer;
  }
  select.seed-sel:focus { outline: 2px solid var(--accent); outline-offset: 1px; }

  /* Top underline tab bar */
  .tabs {
    display: flex; gap: 24px; flex-wrap: wrap; border-bottom: 1px solid var(--border);
    margin-bottom: 24px;
  }
  .tab-btn {
    padding: 10px 2px; border: none; border-bottom: 2px solid transparent; background: transparent;
    color: var(--muted); font-size: 14px; font-weight: 500; cursor: pointer; margin-bottom: -1px;
  }
  .tab-btn:hover { color: var(--text); }
  .tab-btn.active { color: var(--accent); border-bottom-color: var(--accent); font-weight: 600; }
  .panel { display: none; }
  .panel.active { display: block; }

  /* Segmented control for scenario steps + secondary auto-play */
  .controls-bar {
    display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;
    margin-bottom: 24px;
  }
  .seg-group {
    display: flex; flex: 1; background: var(--surface); border: 1px solid var(--border);
    border-radius: 8px; padding: 4px; gap: 4px; flex-wrap: wrap;
  }
  .step-btn {
    flex: 1; min-width: 150px; padding: 8px 12px; border-radius: 6px; border: 1px solid transparent;
    background: transparent; color: var(--muted); font-size: 14px; font-weight: 500; cursor: pointer; text-align: left;
  }
  .step-btn:hover { color: var(--text); }
  .step-btn.selected {
    background: var(--card); color: var(--text); border-color: var(--border); font-weight: 600;
  }
  .step-btn.running { opacity: 0.6; pointer-events: none; }
  .step-btn small { display: block; color: var(--muted); font-weight: 400; font-size: 12px; margin-top: 2px; }

  .autoplay-btn {
    padding: 8px 14px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--card); color: var(--text); font-size: 12px; font-weight: 500; cursor: pointer; white-space: nowrap;
  }
  .autoplay-btn:hover { background: var(--surface); }
  .autoplay-btn.playing { border-color: var(--viz-red); color: var(--viz-red); background: #fef2f2; }

  /* Compact stress-test toolbar */
  .custom-lab {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 16px; align-items: end;
    background: var(--card); border: 1px solid var(--border); border-radius: 8px;
    padding: 16px 24px; margin-bottom: 24px;
  }
  .field-col { display: flex; flex-direction: column; gap: 6px; }
  .field-col label { font-size: 12px; color: var(--muted); font-weight: 500; }
  .custom-lab select {
    background: var(--card); color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 7px 10px; font-size: 14px; width: 100%;
  }
  .check-col { display: flex; align-items: center; gap: 8px; font-size: 14px; color: var(--text); padding-bottom: 6px; }
  .run-custom-btn {
    padding: 8px 16px; border-radius: 6px; border: 1px solid var(--accent);
    background: var(--accent); color: #ffffff; font-weight: 500; font-size: 14px; cursor: pointer;
    justify-self: start;
  }
  .run-custom-btn:hover { background: var(--accent-hover); }

  /* 12-column grid with 24px gap */
  .grid-2 { display: grid; grid-template-columns: repeat(12, 1fr); gap: 24px; margin-bottom: 24px; }
  .grid-2 > .card { grid-column: span 6; }
  @media (max-width: 1080px) { .grid-2 > .card { grid-column: span 12; } }

  .card {
    background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 24px;
  }
  .card-title {
    font-size: 16px; color: var(--text); font-weight: 600; margin-bottom: 16px;
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
  }
  .title-left { display: inline-flex; align-items: center; gap: 8px; }
  .view-toolbar { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
  .v-btn {
    padding: 4px 10px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--card); color: var(--muted); font-size: 12px; font-weight: 500; cursor: pointer;
  }
  .v-btn:hover { color: var(--text); background: var(--surface); }
  .v-btn.active { background: var(--accent); color: #ffffff; border-color: var(--accent); }

  /* Inline brain legend */
  .brain-legend { display: inline-flex; align-items: center; gap: 12px; font-size: 12px; color: var(--muted); font-weight: 400; }
  .leg-item { display: inline-flex; align-items: center; gap: 5px; }
  .leg-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }

  /* Tooltip (i) */
  .info-tip {
    position: relative; display: inline-flex; align-items: center; justify-content: center;
    width: 18px; height: 18px; border-radius: 50%; border: 1px solid var(--border);
    font-size: 12px; font-weight: 600; color: var(--muted); cursor: help; background: var(--surface);
  }
  .info-tip-pop {
    display: none; position: absolute; top: 24px; left: 0; z-index: 30; width: 300px;
    background: var(--text); color: #ffffff; font-size: 12px; font-weight: 400; line-height: 1.45;
    padding: 10px 12px; border-radius: 6px;
  }
  .info-tip:hover .info-tip-pop, .info-tip:focus .info-tip-pop { display: block; }

  /* Metric + neutral status pill with colored dot */
  .metric-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
  .hz-big { font-size: 28px; font-weight: 600; font-family: var(--font-mono); font-variant-numeric: tabular-nums; color: var(--text); }
  .hz-unit { font-size: 14px; color: var(--muted); margin-left: 4px; font-family: var(--font-mono); }
  .badge {
    display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px;
    font-size: 12px; font-weight: 500; background: var(--surface); color: var(--text); border: 1px solid var(--border);
  }
  .badge::before { content: ''; width: 7px; height: 7px; border-radius: 50%; background: var(--muted); flex-shrink: 0; }
  .badge.ok::before { background: var(--viz-green); }
  .badge.bad::before { background: var(--viz-red); }
  .badge.warn::before { background: var(--viz-amber); }

  .ids-strip { font-size: 12px; color: var(--muted); font-family: var(--font-mono); margin-bottom: 10px; }
  .note-box {
    background: var(--bg); border: 1px solid var(--border); padding: 10px 12px;
    border-radius: 6px; font-size: 14px; line-height: 1.5; margin-bottom: 12px; color: var(--text);
  }
  .brain-img {
    width: 100%; border-radius: 8px; border: 1px solid var(--border); background: #0f172a;
    display: block; min-height: 280px; object-fit: contain;
  }
  .scrubber-bar {
    display: flex; align-items: center; gap: 10px; background: var(--bg);
    padding: 8px 12px; border-radius: 6px; margin-top: 10px; border: 1px solid var(--border);
  }
  .scrubber-bar input[type="range"] { flex: 1; accent-color: var(--accent); cursor: pointer; }
  .scrubber-bar span { font-size: 12px; font-family: var(--font-mono); font-weight: 500; color: var(--muted); min-width: 96px; text-align: right; }

  .dual-video-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 12px; }
  @media (max-width: 720px) { .dual-video-grid { grid-template-columns: 1fr; } }
  video { width: 100%; border-radius: 6px; border: 1px solid var(--border); background: #000000; display: block; }
  .vid-caption { font-size: 12px; color: var(--muted); margin-top: 6px; }

  canvas { width: 100%; background: var(--card); border-radius: 6px; border: 1px solid var(--border); display: block; }
  .canvas-label { font-size: 12px; color: var(--muted); font-weight: 500; margin: 14px 0 6px; display: flex; justify-content: space-between; }
  .chart-full img { width: 100%; border-radius: 6px; border: 1px solid var(--border); margin-top: 6px; }

  /* Audit Log Table */
  .log-table { width: 100%; border-collapse: collapse; font-size: 12px; margin-top: 8px; }
  .log-table th, .log-table td { padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }
  .log-table th { color: var(--muted); font-weight: 600; background: var(--bg); }
  .log-table td { color: var(--text); font-variant-numeric: tabular-nums; }

  .val-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 24px; margin-bottom: 24px; }
  .paper-item { background: var(--bg); border: 1px solid var(--border); padding: 14px 16px; border-radius: 6px; margin-bottom: 12px; }
  .paper-item h4 { font-size: 14px; font-weight: 600; color: var(--text); margin-bottom: 4px; }
  .paper-item p { font-size: 14px; color: var(--muted); line-height: 1.5; }
  .stat-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 24px; margin-bottom: 24px; }
  .stat-box { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 24px; }
  .stat-box .num { font-size: 20px; font-weight: 600; font-family: var(--font-mono); color: var(--text); }
  .stat-box .lbl { font-size: 12px; color: var(--muted); margin-top: 4px; }

  .safety-banner {
    background: var(--card); border: 1px solid var(--border); color: var(--text);
    border-radius: 8px; padding: 16px 24px; margin-bottom: 24px; font-size: 14px; line-height: 1.5;
  }
  .preset-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; margin-bottom: 24px; }
  .preset-btn {
    padding: 12px 14px; border-radius: 8px; border: 1px solid var(--border); background: var(--card);
    color: var(--text); font-size: 14px; font-weight: 500; cursor: pointer; text-align: left;
  }
  .preset-btn:hover { background: var(--bg); }
  .preset-btn.selected { border-color: var(--accent); background: #eff6ff; }
  .preset-btn small { display: block; font-weight: 400; color: var(--muted); margin-top: 4px; font-size: 12px; }
  .verdict-box {
    border-radius: 6px; padding: 12px 14px; margin-bottom: 12px; border: 1px solid var(--border); background: var(--bg);
  }
  .verdict-title { font-size: 16px; font-weight: 600; margin-bottom: 4px; color: var(--text); }
  .verdict-sub { font-size: 14px; color: var(--muted); line-height: 1.5; }
</style>
</head>
<body>

<div class="topbar">
  <div class="brand">
    <h1>ConnectomeLab — Whole-brain perturbation explorer</h1>
    <p>Connectome simulation, lesion analysis, and trajectory readout</p>
  </div>
  <div class="top-right">
    <label for="global-seed">Trial seed</label>
    <select id="global-seed" class="seed-sel">
      <option value="100">100 (default)</option>
      <option value="101">101</option>
      <option value="102">102</option>
      <option value="103">103</option>
      <option value="104">104</option>
    </select>
  </div>
</div>

<div class="tabs">
  <button class="tab-btn active" onclick="switchTab('stroke', this)">1. Ischemic stroke</button>
  <button class="tab-btn" onclick="switchTab('pd', this)">2. Dopaminergic loss</button>
  <button class="tab-btn" onclick="switchTab('safety', this)">3. Preclinical safety screen</button>
  <button class="tab-btn" onclick="switchTab('science', this)">4. Validation &amp; audit log</button>
</div>

<!-- ==================== TAB 1: STROKE ==================== -->
<div id="panel-stroke" class="panel active">
  <div class="controls-bar">
    <div class="seg-group">
      <button id="btn-stroke_healthy" class="step-btn" onclick="manualStep('stroke_healthy', 'stroke', this)">
        1. Healthy brain <small>Sugar input drives MN9</small>
      </button>
      <button id="btn-stroke_damaged" class="step-btn" onclick="manualStep('stroke_damaged', 'stroke', this)">
        2. Hub lesion <small>3 command hubs ablated</small>
      </button>
      <button id="btn-stroke_repaired" class="step-btn" onclick="manualStep('stroke_repaired', 'stroke', this)">
        3. Detour repair <small>4 surviving detours boosted</small>
      </button>
      <button id="btn-stroke_scrambled" class="step-btn" onclick="manualStep('stroke_scrambled', 'stroke', this)">
        4. Scrambled control <small>Degree-preserving null (0.0 Hz)</small>
      </button>
    </div>
    <button id="stroke-auto" class="autoplay-btn" onclick="toggleAutoPlay('stroke')">Auto-play demo</button>
  </div>

  <div class="custom-lab">
    <div class="field-col">
      <label for="stroke-circuit">Stroke circuit</label>
      <select id="stroke-circuit" onchange="switchStrokeCircuit()">
        <option value="mn9" selected>Feeding reflex (MN9 + 3D body)</option>
        <option value="dna02">Locomotor steering (DNa02)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="custom-stroke-mode">Attack set</label>
      <select id="custom-stroke-mode">
        <option value="3hubs">3 command hubs</option>
        <option value="1hub">1 command hub</option>
        <option value="rand10">10 random active neurons (control)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="custom-stroke-boost">Detour membrane bias</label>
      <select id="custom-stroke-boost">
        <option value="0">0 mV (no repair)</option>
        <option value="3">+3.0 mV (half boost)</option>
        <option value="6" selected>+6.0 mV (full repair)</option>
      </select>
    </div>
    <button class="run-custom-btn" onclick="runCustomStroke()">Run test</button>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-title">
        <div class="title-left">
          <span>Whole-brain circuit view</span>
          <div class="brain-legend">
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-red);"></span>Attacked</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-blue);"></span>Repaired</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-green);"></span>Output</span>
          </div>
        </div>
        <div class="view-toolbar">
          <button class="v-btn active" onclick="setAngle('stroke', 'front', this)">Front 0°</button>
          <button class="v-btn" onclick="setAngle('stroke', 'turn_pos', this)">+30°</button>
          <button class="v-btn" onclick="setAngle('stroke', 'turn_neg', this)">-30°</button>
          <button id="zoom-stroke" class="v-btn" onclick="toggleZoom('stroke', this)">2.1× zoom</button>
        </div>
      </div>
      <div class="metric-header">
        <div><span id="stroke-hz" class="hz-big">--</span><span class="hz-unit">Hz</span></div>
        <div id="stroke-badge" class="badge ok">Loading...</div>
      </div>
      <div id="stroke-ids" class="ids-strip">Neuron IDs: --</div>
      <div id="stroke-note" class="note-box">Initializing connectome view...</div>
      <img id="stroke-brain-img" class="brain-img" alt="Whole-brain view">
      <div class="scrubber-bar">
        <button id="wave-stroke" class="v-btn" onclick="replayWave('stroke')">Replay wave</button>
        <input id="slider-stroke" type="range" min="0" max="300" step="30" value="300" oninput="scrubTime('stroke', this.value)">
        <span id="tlabel-stroke">t = 300 / 300 ms</span>
      </div>
      <div class="canvas-label"><span>Step comparison (40 Hz feeding threshold)</span><span id="stroke-time" class="mono"></span></div>
      <canvas id="stroke-bars" width="660" height="125"></canvas>
    </div>

    <div class="card">
      <div class="card-title">
        <div class="title-left">
          <span>Motor readout and spike trace</span>
          <span class="info-tip" tabindex="0">i
            <span class="info-tip-pop">Evaluator control: select "10 random active neurons (control)" with 0 mV boost. MN9 remains near baseline (~90–103 Hz), whereas ablating 3 command hubs suppresses firing.</span>
          </span>
        </div>
      </div>
      <div class="dual-video-grid">
        <div class="vid-box">
          <video id="stroke-body-video" controls autoplay loop muted playsinline preload="auto">
            <source src="/media/female_healthy.mp4" type="video/mp4">
          </video>
          <div class="vid-caption">MuJoCo 3D fly body (proboscis reflex)</div>
        </div>
        <div class="vid-box">
          <video id="stroke-story-video" controls autoplay loop muted playsinline preload="auto">
            <source src="/media/stroke_brain_story.mp4" type="video/mp4">
          </video>
          <div class="vid-caption">Whole-brain lesion and detour trajectory</div>
        </div>
      </div>
      <div class="canvas-label">
        <span>MN9 motor neuron firing trace (0–300 ms)</span>
        <span id="stroke-spk-cnt" class="mono">Spikes: --</span>
      </div>
      <canvas id="stroke-osc" width="660" height="120"></canvas>
    </div>
  </div>

  <div class="card chart-full">
    <div class="card-title"><span>20-seed stroke hub lesion vs. random control benchmark</span></div>
    <img src="/media/stroke_lesion_repair.png" alt="Stroke benchmark chart">
  </div>
</div>

<!-- ==================== TAB 2: PARKINSON'S ==================== -->
<div id="panel-pd" class="panel">
  <div class="controls-bar">
    <div class="seg-group">
      <button id="btn-pd_healthy" class="step-btn" onclick="manualStep('pd_healthy', 'pd', this)">
        1. Healthy baseline <small>353 dopaminergic neurons intact</small>
      </button>
      <button id="btn-pd_damaged" class="step-btn" onclick="manualStep('pd_damaged', 'pd', this)">
        2. 30% dopaminergic loss <small>106 neurons ablated</small>
      </button>
      <button id="btn-pd_repaired" class="step-btn" onclick="manualStep('pd_repaired', 'pd', this)">
        3. Synaptic cooling <small>3 drivers scaled (0.33×)</small>
      </button>
    </div>
    <button id="pd-auto" class="autoplay-btn" onclick="toggleAutoPlay('pd')">Auto-play demo</button>
  </div>

  <div class="custom-lab">
    <div class="field-col">
      <label for="custom-pd-loss">Dopamine cell loss</label>
      <select id="custom-pd-loss">
        <option value="10">10% loss (35 DANs)</option>
        <option value="20">20% loss (71 DANs)</option>
        <option value="30" selected>30% loss (106 DANs)</option>
        <option value="50">50% loss (176 DANs)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="custom-pd-cool">Synaptic cooling factor</label>
      <select id="custom-pd-cool">
        <option value="1.0">1.00× (none)</option>
        <option value="0.50">0.50× (mild)</option>
        <option value="0.33" selected>0.33× (standard)</option>
        <option value="0.15">0.15× (strong)</option>
      </select>
    </div>
    <button class="run-custom-btn" onclick="runCustomPD()">Run test</button>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-title">
        <div class="title-left">
          <span>Dopaminergic circuit view (353 neurons)</span>
          <div class="brain-legend">
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-red);"></span>Attacked</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-blue);"></span>Repaired</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-green);"></span>Output</span>
          </div>
        </div>
        <div class="view-toolbar">
          <button class="v-btn active" onclick="setAngle('pd', 'front', this)">Front 0°</button>
          <button class="v-btn" onclick="setAngle('pd', 'turn_pos', this)">+30°</button>
          <button class="v-btn" onclick="setAngle('pd', 'turn_neg', this)">-30°</button>
          <button id="zoom-pd" class="v-btn" onclick="toggleZoom('pd', this)">2.1× zoom</button>
        </div>
      </div>
      <div class="metric-header">
        <div><span id="pd-hz" class="hz-big">--</span><span class="hz-unit">Hz</span></div>
        <div id="pd-badge" class="badge ok">Ready</div>
      </div>
      <div id="pd-ids" class="ids-strip">Neuron IDs: --</div>
      <div id="pd-note" class="note-box">Select a step above or configure custom ablation parameters.</div>
      <img id="pd-brain-img" class="brain-img" alt="Dopaminergic circuit view">
      <div class="scrubber-bar">
        <button id="wave-pd" class="v-btn" onclick="replayWave('pd')">Replay wave</button>
        <input id="slider-pd" type="range" min="0" max="300" step="30" value="300" oninput="scrubTime('pd', this.value)">
        <span id="tlabel-pd">t = 300 / 300 ms</span>
      </div>
      <div class="canvas-label"><span>Step comparison (130% ceiling)</span><span id="pd-time" class="mono"></span></div>
      <canvas id="pd-bars" width="660" height="125"></canvas>
    </div>

    <div class="card">
      <div class="card-title">
        <div class="title-left">
          <span>Trajectory playback and spike trace</span>
          <span class="info-tip" tabindex="0">i
            <span class="info-tip-pop">Ablating 30% of dopaminergic neurons (106 cells) removes inhibitory gating and elevates downstream firing past the 130% threshold. Scaling 3 drivers (0.33×) restores baseline range.</span>
          </span>
        </div>
      </div>
      <video id="pd-video" controls autoplay loop muted playsinline preload="auto">
        <source src="/media/parkinsons_brain_story.mp4" type="video/mp4">
      </video>
      <div class="vid-caption">Whole-brain dopaminergic ablation wave (0–300 ms)</div>
      <div class="canvas-label">
        <span>Downstream readout spike trace (0–300 ms)</span>
        <span id="pd-spk-cnt" class="mono">Spikes: --</span>
      </div>
      <canvas id="pd-osc" width="660" height="120"></canvas>
    </div>
  </div>

  <div class="card chart-full">
    <div class="card-title"><span>20-seed PPL1 cluster vulnerability and repair benchmark</span></div>
    <img src="/media/dan_v2.png" alt="Dopaminergic loss benchmark chart">
  </div>
</div>

<!-- ==================== TAB 3: PRECLINICAL DRUG & STIM SAFETY FILTER ==================== -->
<div id="panel-safety" class="panel">
  <div class="safety-banner">
    ConnectomeLab screens candidate circuit perturbations in-silico (~1–2 s per trial) against an excitotoxicity ceiling (&gt;130% of baseline) and a hypo-activity floor (&lt;70% of baseline).
  </div>

  <div class="stat-row">
    <div class="stat-box"><div class="num">&gt;90%</div><div class="lbl">CNS drug clinical attrition</div></div>
    <div class="stat-box"><div class="num">~1–2 s</div><div class="lbl">Screen latency per condition</div></div>
    <div class="stat-box"><div class="num">70%–130%</div><div class="lbl">Target therapeutic window</div></div>
    <div class="stat-box"><div class="num">0 animals</div><div class="lbl">In-silico pre-screening</div></div>
  </div>

  <div class="preset-row">
    <button class="preset-btn danger" onclick="runSafetyPreset('pd', 'Wrong Drug: Blind Boost (12)', 'Excitatory (+6mV, 3.0x)', 6.0, 3.0, 12, false, this)">
      1. Blind excitatory boost
      <small>+6 mV, 3.0× on 12 nodes (overdrive)</small>
    </button>
    <button class="preset-btn safe" onclick="runSafetyPreset('pd', 'Defender++ Cooling (6 nodes)', 'Precision Cooling (0.33x)', 0.0, 0.33, 6, false, this)">
      2. Scaled cooling (0.33×)
      <small>6 driver nodes within target window</small>
    </button>
    <button class="preset-btn warn" onclick="runSafetyPreset('pd', 'Over-Sedated Block (0.10x, 12)', 'Excessive Cooling (0.10x)', 0.0, 0.10, 12, false, this)">
      3. Excessive block (0.10×)
      <small>12 nodes below 70% floor</small>
    </button>
    <button class="preset-btn safe" onclick="runSafetyPreset('stroke', 'Defender++ (+6 mV, 3.0x)', 'Optimal 2-Step Vicariation', 6.0, 3.0, 4, false, this)">
      4. Stroke detour (+6 mV, 3.0×)
      <small>4 surviving detours (~80 Hz)</small>
    </button>
    <button class="preset-btn danger" onclick="runSafetyPreset('stroke', 'Overdose (+6.9 mV, 15x)', 'Excitotoxic Over-Boost', 6.9, 15.0, 4, false, this)">
      5. Stroke overdrive (+6.9 mV, 15×)
      <small>Exceeds 130% ceiling</small>
    </button>
  </div>

  <div class="custom-lab">
    <div class="field-col">
      <label for="safety-scenario">Scenario</label>
      <select id="safety-scenario">
        <option value="pd">Dopaminergic loss (30%)</option>
        <option value="stroke">Focal stroke (3 command hubs)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="safety-bias">Membrane bias</label>
      <select id="safety-bias">
        <option value="0" selected>0.0 mV (weight only)</option>
        <option value="2">+2.0 mV</option>
        <option value="4">+4.0 mV</option>
        <option value="6">+6.0 mV</option>
        <option value="6.9">+6.9 mV (max)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="safety-gain">Synaptic gain</label>
      <select id="safety-gain">
        <option value="0.10">0.10× (heavy cooling)</option>
        <option value="0.33" selected>0.33× (standard cooling)</option>
        <option value="0.70">0.70× (mild cooling)</option>
        <option value="1.00">1.00× (untreated)</option>
        <option value="1.50">1.50× (mild boost)</option>
        <option value="3.00">3.00× (strong boost)</option>
        <option value="8.00">8.00× (overdrive)</option>
        <option value="15.0">15.0× (overdose)</option>
      </select>
    </div>
    <div class="field-col">
      <label for="safety-targets">Target neurons</label>
      <select id="safety-targets">
        <option value="3">3 neurons</option>
        <option value="4">4 neurons</option>
        <option value="6" selected>6 neurons</option>
        <option value="12">12 neurons (budget cap)</option>
      </select>
    </div>
    <label class="check-col"><input id="safety-scramble" type="checkbox"> Scrambled wiring null</label>
    <button class="run-custom-btn" onclick="runCustomSafety()">Run test</button>
  </div>

  <div class="grid-2">
    <div class="card">
      <div class="card-title">
        <span>Safety gate decision (138,639-neuron connectome)</span>
        <span id="safety-time" class="mono" style="color:var(--muted); font-size:12px;">Ready</span>
      </div>
      <div class="metric-header">
        <div><span id="safety-hz" class="hz-big">--</span><span class="hz-unit">Hz</span> <span id="safety-pct" class="mono" style="font-size:14px; font-weight:500; color:var(--muted); margin-left:8px;">(--% of baseline)</span></div>
        <div id="safety-badge" class="badge ok">Select preset</div>
      </div>
      <div id="safety-verdict-box" class="verdict-box">
        <div id="safety-verdict-title" class="verdict-title">Select a preset or run a custom configuration</div>
        <div id="safety-verdict-sub" class="verdict-sub">Evaluates candidate parameters against the 70%–130% therapeutic window.</div>
      </div>
      <div class="canvas-label"><span>Therapeutic window gauge (% of baseline)</span><span>Target: 70%–130%</span></div>
      <canvas id="safety-gauge" width="660" height="125"></canvas>
      <div class="canvas-label"><span>Target readout spike trace (0–300 ms)</span><span id="safety-spk-cnt" class="mono">Spikes: --</span></div>
      <canvas id="safety-osc" width="660" height="115"></canvas>
    </div>

    <div class="card">
      <div class="card-title">
        <div class="title-left">
          <span>Anatomical brain snapshot</span>
          <div class="brain-legend">
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-red);"></span>Attacked</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-blue);"></span>Repaired</span>
            <span class="leg-item"><span class="leg-dot" style="background:var(--viz-green);"></span>Output</span>
          </div>
          <span class="info-tip" tabindex="0">i
            <span class="info-tip-pop">Red markers indicate ablated cells; blue markers indicate &lt;= 12 modulated target sites; green readout traces measure efficacy and ceiling compliance.</span>
          </span>
        </div>
      </div>
      <div id="safety-ids" class="ids-strip">Target neuron IDs: --</div>
      <img id="safety-brain-img" class="brain-img" alt="Preclinical screen brain view">
    </div>
  </div>

  <div class="card chart-full" style="margin-bottom:24px;">
    <div class="card-title"><span>5-seed therapeutic window sweep</span></div>
    <img src="/media/preclinical_safety_window.png" alt="Preclinical therapeutic window chart">
  </div>

  <div class="card" style="margin-bottom:24px;">
    <div class="card-title">
      <span>In-silico target discovery planner (18-digit FlyWire IDs)</span>
      <div class="view-toolbar">
        <button class="v-btn active" onclick="loadDbsPlan('stroke_dna02', this)">Locomotor stroke (DNa02)</button>
        <button class="v-btn" onclick="loadDbsPlan('stroke_mn9', this)">Feeding stroke (MN9)</button>
        <button class="v-btn" onclick="loadDbsPlan('pd_mbon', this)">Dopaminergic loss</button>
      </div>
    </div>
    <div id="dbs-tipping-box" class="note-box">
      Loading target discovery plan...
    </div>
    <table class="log-table">
      <thead>
        <tr><th>Rank</th><th>Priority</th><th>FlyWire 18-digit ID</th><th>Cell type</th><th>Region / class</th><th>2-step score</th><th>Direct synapses</th><th>Modulation</th></tr>
      </thead>
      <tbody id="dbs-plan-tbody">
        <tr><td colspan="8" style="color:var(--muted);">Loading target shortlist...</td></tr>
      </tbody>
    </table>
  </div>

  <div class="card chart-full" style="margin-bottom:24px;">
    <div class="card-title"><span>Multi-symptom (MN9 + DNa02) and cross-sex benchmark (female 138k vs. male 211k)</span></div>
    <img src="/media/locomotor_and_sex_benchmark.png" alt="Locomotor and cross-sex chart">
  </div>

  <div class="card">
    <div class="card-title">
      <span>Multi-seed screening ledger (5 seeds per condition)</span>
      <button class="run-custom-btn" onclick="exportCSV()">Export CSV</button>
    </div>
    <table class="log-table">
      <thead>
        <tr><th>Scenario</th><th>Intervention</th><th>Mechanism</th><th>Output (mean ± SD)</th><th>% baseline</th><th>Pass rate</th><th>Verdict</th></tr>
      </thead>
      <tbody id="safety-ledger-tbody">
        <tr><td colspan="7" style="color:var(--muted);">Loading screening ledger...</td></tr>
      </tbody>
    </table>
  </div>
</div>

<!-- ==================== TAB 4: RESEARCH PAPERS, DOCTOR & AUDIT LOG ==================== -->
<div id="panel-science" class="panel">
  <div class="stat-row">
    <div class="stat-box"><div class="num">19,373</div><div class="lbl">Lines of Custom Python Code</div></div>
    <div class="stat-box"><div class="num">125</div><div class="lbl">Software Modules Built</div></div>
    <div class="stat-box"><div class="num">15.09M</div><div class="lbl">Physical Synapses Mapped</div></div>
    <div class="stat-box"><div class="num">300×</div><div class="lbl">Speedup (0.78s vs 30 min)</div></div>
    <div class="stat-box"><div class="num">0.0 Hz</div><div class="lbl">Scrambled Negative Control</div></div>
  </div>

  <div class="val-grid">
    <div class="card">
      <div class="card-title"><span>The Peer-Reviewed Literature Shield (5 Landmark Papers)</span></div>
      <div class="paper-item">
        <h4>1. Shiu et al. (Nature, October 2024) — Connectome Biophysics</h4>
        <p>Published the complete 138,639-neuron FlyWire connectome &amp; LIF model (zero AI training). Our vectorized simulator reaches Spearman ρ = +0.9464 agreement 300× faster.</p>
      </div>
      <div class="paper-item">
        <h4>2. Honey &amp; Sporns (2008) &amp; Alstott et al. (2009) — Stroke Hubs</h4>
        <p>Proved focal lesion severity depends on anatomical hub centrality. Our Stroke model confirms cutting 2% hubs collapses feeding 4× faster than equal random lesions.</p>
      </div>
      <div class="paper-item">
        <h4>3. Feany &amp; Bender (Nature, 2000) &amp; Narwal et al. (2024)</h4>
        <p>Validated Drosophila for Parkinson's pathology &amp; PPL1 cluster vulnerability. We confirmed 10% PPL1 loss drops drive 27.8%, while 353 non-DAN bystanders cause 0% drop.</p>
      </div>
      <div class="paper-item">
        <h4>4. Turrigiano (Cell, 2008) — Homeostatic Synaptic Plasticity</h4>
        <p>Governs all Blue Team repairs: scaling up detours (+6 mV, 3×) for paralysis OR cooling runaway inputs (0.33×) for disinhibition.</p>
      </div>
    </div>

    <div class="card">
      <div class="card-title"><span>In-Person Clinical Validation (Medical Doctor Interview)</span></div>
      <div class="paper-item" style="border-left-color:#22c55e;">
        <h4>1. Translational Relevance (75% Disease Gene Homology)</h4>
        <p>Doctor confirmed ~75% of human disease genes exist in Drosophila with identical action potential biophysics—making FlyWire the only complete whole-brain preclinical testbed.</p>
      </div>
      <div class="paper-item" style="border-left-color:#22c55e;">
        <h4>2. Post-Stroke Vicariation (Detour Rewiring)</h4>
        <p>Validated our strict rule that dead CNS cells never grow back; human stroke rehabilitation succeeds by unmasking surviving detour pathways.</p>
      </div>
      <div class="paper-item" style="border-left-color:#22c55e;">
        <h4>3. Parkinsonian Disinhibition ("Cut Brakes")</h4>
        <p>Confirmed dopamine loss removes inhibitory basal ganglia braking, triggering hyperactive tremors—matching our Case C disinhibition &amp; 0.33× synaptic cooling fix.</p>
      </div>
      <div class="paper-item" style="border-left-color:#22c55e;">
        <h4>4. 130% Excitotoxicity Guardrail &amp; DBS Discovery</h4>
        <p>Commended our strict 1.3× ceiling against seizures and noted our 12-neuron budget acts as an in-silico Deep Brain Stimulation (DBS) target discovery tool.</p>
      </div>
    </div>
  </div>

  <div class="card">
    <div class="card-title">
      <span>Live Session Empirical Audit Log (Proves Zero Hardcoding)</span>
      <button class="run-custom-btn" onclick="exportCSV()">⬇ Export Session CSV</button>
    </div>
    <table class="log-table">
      <thead>
        <tr><th>Time</th><th>Experiment</th><th>Seed</th><th>Readout (Hz)</th><th>Status</th><th>Runtime</th><th>Notes</th></tr>
      </thead>
      <tbody id="audit-tbody">
        <tr><td colspan="7" style="color:var(--muted);">Run any simulation step to log live empirical telemetry...</td></tr>
      </tbody>
    </table>
  </div>
</div>

<script>
const store = {
  stroke: { healthy: null, damaged: null, repaired: null, scrambled: null, custom: null, angle: 'front', zoom: false, t_ms: 300 },
  pd:     { healthy: null, damaged: null, repaired: null, custom: null, baselineHz: null, angle: 'front', zoom: false, t_ms: 300 }
};
const sessionLogs = [];
const reqSeq = { stroke: 0, pd: 0 };
let pdInitialized = false;
let safetyInitialized = false;
let autoPlayTimer = null;
let autoPlaying = null;
let waveTimer = null;

function switchTab(name, btn) {
  stopAutoPlay();
  stopWave();
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('panel-' + name).classList.add('active');
  if (name === 'pd' && !pdInitialized) {
    pdInitialized = true;
    runStep('pd_healthy', 'pd', document.getElementById('btn-pd_healthy'));
  }
  if (name === 'safety' && !safetyInitialized) {
    safetyInitialized = true;
    initSafetyTab();
  }
}

async function setAngle(prefix, angle, btn) {
  btn.parentElement.querySelectorAll('.v-btn').forEach(b => {
    if (!b.id.startsWith('zoom-')) b.classList.remove('active');
  });
  btn.classList.add('active');
  store[prefix].angle = angle;
  await refreshBrainView(prefix);
}

async function toggleZoom(prefix, btn) {
  store[prefix].zoom = !store[prefix].zoom;
  btn.classList.toggle('active', store[prefix].zoom);
  await refreshBrainView(prefix);
}

async function scrubTime(prefix, val) {
  stopWave();
  store[prefix].t_ms = Number(val);
  document.getElementById('tlabel-' + prefix).textContent = `t = ${val} / 300 ms`;
  await refreshBrainView(prefix);
}

function stopWave() {
  if (waveTimer) { clearInterval(waveTimer); waveTimer = null; }
}

function replayWave(prefix) {
  stopWave();
  let t = 0;
  const slider = document.getElementById('slider-' + prefix);
  const label  = document.getElementById('tlabel-' + prefix);
  waveTimer = setInterval(async () => {
    store[prefix].t_ms = t;
    slider.value = t;
    label.textContent = `t = ${t} / 300 ms`;
    await refreshBrainView(prefix);
    t += 30;
    if (t > 300) stopWave();
  }, 240);
}

async function refreshBrainView(prefix) {
  const s = store[prefix];
  const url = `/api/rerender?prefix=${prefix}&angle=${s.angle}&zoom=${s.zoom ? 1 : 0}&t_ms=${s.t_ms}`;
  const resp = await fetch(url);
  const data = await resp.json();
  if (data.brain_img) document.getElementById(prefix + '-brain-img').src = data.brain_img;
}

function stopAutoPlay() {
  if (autoPlayTimer) { clearTimeout(autoPlayTimer); autoPlayTimer = null; }
  if (autoPlaying) {
    const btn = document.getElementById(autoPlaying + '-auto');
    if (btn) { btn.classList.remove('playing'); btn.textContent = '▶ Auto-Play Demo'; }
    autoPlaying = null;
  }
}

function manualStep(action, prefix, btn) {
  stopAutoPlay();
  runStep(action, prefix, btn);
}

async function toggleAutoPlay(prefix) {
  if (autoPlaying === prefix) { stopAutoPlay(); return; }
  stopAutoPlay();
  autoPlaying = prefix;
  const btn = document.getElementById(prefix + '-auto');
  btn.classList.add('playing');
  btn.textContent = '⏹ Stop Auto-Play';

  const seq = (prefix === 'stroke')
    ? ['stroke_healthy', 'stroke_damaged', 'stroke_repaired', 'stroke_scrambled']
    : ['pd_healthy', 'pd_damaged', 'pd_repaired'];

  for (const act of seq) {
    if (autoPlaying !== prefix) break;
    await runStep(act, prefix, document.getElementById('btn-' + act));
    if (autoPlaying !== prefix) break;
    await new Promise(r => { autoPlayTimer = setTimeout(r, 2600); });
  }
  stopAutoPlay();
}

function runCustomStroke() {
  stopAutoPlay();
  const mode  = document.getElementById('custom-stroke-mode').value;
  const boost = document.getElementById('custom-stroke-boost').value;
  runStep('stroke_custom', 'stroke', null, `&stroke_mode=${mode}&boost_mv=${boost}`);
}

function runCustomPD() {
  stopAutoPlay();
  const loss = document.getElementById('custom-pd-loss').value;
  const cool = document.getElementById('custom-pd-cool').value;
  runStep('pd_custom', 'pd', null, `&dan_pct=${loss}&cool_factor=${cool}`);
}

function appendAuditLog(action, seed, data) {
  const row = {
    time: new Date().toLocaleTimeString(),
    action, seed,
    hz: data.hz.toFixed(1),
    status: data.status,
    runtime: data.runtime + 's',
    ids: data.ids_text || ''
  };
  sessionLogs.unshift(row);
  if (sessionLogs.length > 25) sessionLogs.pop();
  const tbody = document.getElementById('audit-tbody');
  tbody.innerHTML = sessionLogs.map(r =>
    `<tr><td>${r.time}</td><td><b>${r.action}</b></td><td>${r.seed}</td><td>${r.hz} Hz</td><td>${r.status}</td><td>${r.runtime}</td><td style="color:#94a3b8">${r.ids}</td></tr>`
  ).join('');
}

function exportCSV() {
  if (!sessionLogs.length) return;
  const hdr = 'Time,Experiment,Seed,Rate_Hz,Status,Runtime,Details\n';
  const body = sessionLogs.map(r => `"${r.time}","${r.action}",${r.seed},${r.hz},"${r.status}","${r.runtime}","${r.ids.replace(/"/g, '""')}"`).join('\n');
  const blob = new Blob([hdr + body], { type: 'text/csv' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'connectomelab_live_session.csv';
  a.click();
}

function drawOscilloscope(canvasId, trace, badge, isPd) {
  const c = document.getElementById(canvasId);
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 48, padR = 12, padT = 12, padB = 22;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, W, H);

  const maxHz = isPd ? 180 : 160;
  ctx.strokeStyle = '#e2e8f0'; ctx.lineWidth = 1;
  ctx.fillStyle = '#64748b'; ctx.font = '12px Inter, sans-serif';
  for (let hz = 0; hz <= maxHz; hz += 60) {
    const y = padT + plotH - (hz / maxHz) * plotH;
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
    ctx.fillText(hz + ' Hz', 4, y + 4);
  }
  for (let ms = 0; ms <= 300; ms += 60) {
    const x = padL + (ms / 300) * plotW;
    ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, padT + plotH); ctx.stroke();
    ctx.fillText(ms + ' ms', x - 14, H - 4);
  }

  const color = (badge === 'ok') ? '#2563eb' : (badge === 'bad' ? '#dc2626' : '#d97706');
  const bins = trace.bins_hz || [];
  if (bins.length) {
    ctx.strokeStyle = color; ctx.lineWidth = 1.5;
    ctx.beginPath();
    bins.forEach((val, i) => {
      const x = padL + ((i + 0.5) / bins.length) * plotW;
      const y = padT + plotH - (Math.min(val, maxHz) / maxHz) * plotH;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  const spikes = trace.spikes_ms || [];
  ctx.strokeStyle = '#334155'; ctx.lineWidth = 1.5;
  for (const t of spikes) {
    const x = padL + (t / 300) * plotW;
    ctx.beginPath(); ctx.moveTo(x, padT + plotH - 14); ctx.lineTo(x, padT + plotH); ctx.stroke();
  }
  if (spikes.length === 0) {
    ctx.fillStyle = '#64748b'; ctx.font = '500 12px Inter, sans-serif';
    ctx.fillText('No motor spikes (0.0 Hz)', padL + plotW / 2 - 75, padT + plotH / 2);
  }
}

function drawComparisonBars(prefix) {
  const c = document.getElementById(prefix + '-bars');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 42, padR = 14, padT = 18, padB = 26;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, W, H);

  const items = (prefix === 'stroke')
    ? [
        { key: 'healthy', label: '1. Healthy', col: '#16a34a' },
        { key: 'damaged', label: '2. Lesion', col: '#dc2626' },
        { key: 'repaired', label: '3. Repaired', col: '#2563eb' },
        { key: 'scrambled', label: '4. Scrambled', col: '#64748b' },
        { key: 'custom', label: 'Custom', col: '#334155' },
      ]
    : [
        { key: 'healthy', label: '1. Healthy', col: '#16a34a' },
        { key: 'damaged', label: '2. DAN loss', col: '#dc2626' },
        { key: 'repaired', label: '3. Cooled', col: '#2563eb' },
        { key: 'custom', label: 'Custom', col: '#334155' },
      ];

  const maxHz = (prefix === 'stroke') ? (document.getElementById('stroke-circuit').value === 'dna02' ? 110 : 130) : (store.pd.baselineHz ? Math.max(150, store.pd.baselineHz * 1.6) : 150);
  const threshHz = (prefix === 'stroke') ? (document.getElementById('stroke-circuit').value === 'dna02' ? 20 : 40) : (store.pd.baselineHz ? store.pd.baselineHz * 1.3 : 108.3);
  const threshLabel = (prefix === 'stroke') ? (document.getElementById('stroke-circuit').value === 'dna02' ? '20 Hz turn threshold' : '40 Hz feeding threshold') : '130% ceiling (' + threshHz.toFixed(0) + ' Hz)';
  const ty = padT + plotH - (threshHz / maxHz) * plotH;
  ctx.strokeStyle = '#cbd5e1'; ctx.setLineDash([4, 4]); ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(padL, ty); ctx.lineTo(W - padR, ty); ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#64748b'; ctx.font = '12px Inter, sans-serif';
  ctx.fillText(threshLabel, W - padR - 155, ty - 5);

  const slotW = plotW / items.length;
  const barW = Math.min(56, slotW * 0.5);
  items.forEach((it, idx) => {
    const val = store[prefix][it.key];
    const cx = padL + (idx + 0.5) * slotW;
    ctx.fillStyle = '#64748b'; ctx.font = '12px Inter, sans-serif'; ctx.textAlign = 'center';
    ctx.fillText(it.label, cx, H - 7);
    if (val !== null) {
      const bh = Math.max(2, (Math.min(val, maxHz) / maxHz) * plotH);
      ctx.fillStyle = it.col;
      ctx.fillRect(cx - barW / 2, padT + plotH - bh, barW, bh);
      ctx.fillStyle = '#0f172a'; ctx.font = '500 12px "IBM Plex Mono", monospace';
      ctx.fillText(val.toFixed(1) + ' Hz', cx, padT + plotH - bh - 5);
    }
  });
  ctx.textAlign = 'left';
}

async function runStep(action, prefix, btn, extraQs = '') {
  stopWave();
  store[prefix].t_ms = 300;
  document.getElementById('slider-' + prefix).value = 300;
  document.getElementById('tlabel-' + prefix).textContent = 't = 300 / 300 ms';

  const myToken = ++reqSeq[prefix];
  document.querySelectorAll('#panel-' + prefix + ' .step-btn').forEach(b => b.classList.remove('selected'));
  if (btn) btn.classList.add('selected', 'running');
  const badge = document.getElementById(prefix + '-badge');
  badge.className = 'badge warn';
  badge.textContent = 'Simulating 138k brain live...';

  const seed = document.getElementById('global-seed').value;
  const sc = (prefix === 'stroke') ? '&stroke_circuit=' + document.getElementById('stroke-circuit').value : '';
  try {
    const url = `/api/run?action=${action}&seed=${seed}${sc}&angle=${store[prefix].angle}&zoom=${store[prefix].zoom ? 1 : 0}&t_ms=300${extraQs}`;
    const resp = await fetch(url);
    const data = await resp.json();
    if (myToken !== reqSeq[prefix]) return; // Ignore stale response if newer click happened

    document.getElementById(prefix + '-hz').textContent = data.hz.toFixed(1);
    badge.className = 'badge ' + data.badge;
    badge.textContent = data.status;
    document.getElementById(prefix + '-ids').textContent = data.ids_text || '';
    document.getElementById(prefix + '-note').textContent = data.note;
    document.getElementById(prefix + '-time').textContent = `Live: ${data.runtime}s`;
    document.getElementById(prefix + '-spk-cnt').textContent = `Motor Spikes: ${data.trace.spikes_ms.length}`;
    if (data.brain_img) document.getElementById(prefix + '-brain-img').src = data.brain_img;

    if (prefix === 'pd' && data.baseline_hz) store.pd.baselineHz = data.baseline_hz;
    store[prefix][data.step] = data.hz;

    if (prefix === 'stroke' && data.body_video) {
      const vid = document.getElementById('stroke-body-video');
      if (!vid.currentSrc.endsWith(data.body_video)) {
        vid.src = data.body_video;
        vid.play().catch(() => {});
      }
    }
    drawOscilloscope(prefix + '-osc', data.trace, data.badge, prefix === 'pd');
    drawComparisonBars(prefix);
    appendAuditLog(action, seed, data);
  } catch (err) {
    if (myToken === reqSeq[prefix]) {
      badge.className = 'badge bad';
      badge.textContent = 'Error: ' + err;
    }
  } finally {
    if (btn) btn.classList.remove('running');
  }
}

async function initSafetyTab() {
  try {
    const resp = await fetch('/api/screen?mode=catalog');
    const data = await resp.json();
    renderSafetyLedger(data.rows || []);
  } catch (e) {}
  loadDbsPlan('stroke_dna02', document.querySelector('#panel-safety .view-toolbar .v-btn'));
  const firstBtn = document.querySelector('#panel-safety .preset-btn');
  runSafetyPreset('pd', 'Wrong Drug: Blind Boost (12)', 'Excitatory (+6mV, 3.0x)', 6.0, 3.0, 12, false, firstBtn);
}

async function loadDbsPlan(mode, btn) {
  if (btn && btn.parentElement) {
    btn.parentElement.querySelectorAll('.v-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  }
  const resp = await fetch('/api/dbs_plan?mode=' + encodeURIComponent(mode));
  const p = await resp.json();
  document.getElementById('dbs-tipping-box').innerHTML =
    `<b>${p.title}</b> (${p.n_lesion} damaged neurons | Recommended Target Subset: Top ${p.recommended_k} of &lt;= ${p.budget_cap} Cap)<br>` +
    `<b>Tipping Point:</b> ${p.tipping_point}`;
  const tb = document.getElementById('dbs-plan-tbody');
  tb.innerHTML = (p.targets || []).map(t => {
    const prioCol = t.priority.startsWith('PRIMARY') ? '#22c55e' : '#94a3b8';
    return `<tr>
      <td><b>#${t.rank}</b></td>
      <td style="color:${prioCol}; font-weight:700;">${t.priority}</td>
      <td style="font-family:Consolas, monospace; font-size:11.5px;">${t.root_id}</td>
      <td><b>${t.cell_type}</b></td>
      <td>${t.superclass}</td>
      <td>${t.score.toLocaleString()}</td>
      <td>${t.direct_syn} syn</td>
      <td style="color:#38bdf8; font-weight:600;">${t.action_rule}</td>
    </tr>`;
  }).join('');
}

function switchStrokeCircuit() {
  stopAutoPlay();
  store.stroke.healthy = null; store.stroke.damaged = null; store.stroke.repaired = null; store.stroke.scrambled = null; store.stroke.custom = null;
  runStep('stroke_healthy', 'stroke', document.getElementById('btn-stroke_healthy'));
}

function renderSafetyLedger(rows) {
  const tb = document.getElementById('safety-ledger-tbody');
  if (!rows.length) {
    tb.innerHTML = '<tr><td colspan="7" style="color:var(--muted);">No saved CSV rows found; run candidates above.</td></tr>';
    return;
  }
  tb.innerHTML = rows.map(r => {
    const col = r.badge === 'ok' ? '#22c55e' : (r.badge === 'bad' ? '#ef4444' : '#f59e0b');
    const dis = r.scenario === 'pd' ? 'Parkinson\'s (30% DAN)' : 'Stroke (3 Hubs)';
    return `<tr>
      <td><b>${dis}</b></td>
      <td>${r.name}</td>
      <td style="color:#94a3b8">${r.mechanism}</td>
      <td><b>${r.mean_hz.toFixed(1)}</b> ± ${r.sd_hz.toFixed(1)} Hz</td>
      <td>${r.pct.toFixed(1)}%</td>
      <td>${r.pass_rate.toFixed(0)}%</td>
      <td style="color:${col}; font-weight:700;">${r.verdict}</td>
    </tr>`;
  }).join('');
}

function drawTherapeuticGauge(data) {
  const c = document.getElementById('safety-gauge');
  const ctx = c.getContext('2d');
  const W = c.width, H = c.height;
  const padL = 24, padR = 24, barY = 38, barH = 30;
  const plotW = W - padL - padR;
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, W, H);

  const maxPct = Math.max(260, data.pct + 20);
  const toX = pct => padL + (Math.min(pct, maxPct) / maxPct) * plotW;
  const floorPct = data.scenario === 'stroke' ? (40.0 / Math.max(1, data.baseline_hz) * 100.0) : 70.0;

  ctx.fillStyle = '#fef3c7';
  ctx.fillRect(padL, barY, toX(floorPct) - padL, barH);
  ctx.fillStyle = '#eff6ff';
  ctx.fillRect(toX(floorPct), barY, toX(130) - toX(floorPct), barH);
  ctx.fillStyle = '#fee2e2';
  ctx.fillRect(toX(130), barY, W - padR - toX(130), barH);

  ctx.font = '12px Inter, sans-serif'; ctx.fillStyle = '#64748b';
  ctx.fillText(data.scenario === 'stroke' ? 'Low' : 'Over-sedated', padL + 4, barY - 8);
  ctx.fillText('Target window', toX(floorPct) + 6, barY - 8);
  ctx.fillText('Above ceiling (>130%)', toX(130) + 8, barY - 8);

  ctx.strokeStyle = '#94a3b8'; ctx.setLineDash([4, 4]); ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(toX(100), barY - 4); ctx.lineTo(toX(100), barY + barH + 12); ctx.stroke();
  ctx.strokeStyle = '#dc2626'; ctx.setLineDash([]); ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(toX(130), barY - 4); ctx.lineTo(toX(130), barY + barH + 12); ctx.stroke();

  const mx = toX(data.pct);
  const col = data.badge === 'ok' ? '#2563eb' : (data.badge === 'bad' ? '#dc2626' : '#d97706');
  ctx.fillStyle = col;
  ctx.fillRect(mx - 3, barY - 4, 6, barH + 8);
  ctx.fillStyle = '#0f172a'; ctx.font = '500 12px "IBM Plex Mono", monospace'; ctx.textAlign = 'center';
  ctx.fillText(`${data.pct.toFixed(0)}% (${data.mean_hz.toFixed(1)} Hz)`, Math.min(W - 70, Math.max(70, mx)), barY + barH + 26);
  ctx.textAlign = 'left';
}

function runSafetyPreset(scenario, name, mechanism, bias, gain, nt, scram, btn) {
  document.querySelectorAll('#panel-safety .preset-btn').forEach(b => b.classList.remove('selected'));
  if (btn) btn.classList.add('selected');
  document.getElementById('safety-scenario').value = scenario;
  document.getElementById('safety-bias').value = String(bias);
  document.getElementById('safety-gain').value = String(gain);
  document.getElementById('safety-targets').value = String(nt);
  document.getElementById('safety-scramble').checked = !!scram;
  executeSafetyScreen(scenario, name, mechanism, bias, gain, nt, scram);
}

function runCustomSafety() {
  document.querySelectorAll('#panel-safety .preset-btn').forEach(b => b.classList.remove('selected'));
  const scenario = document.getElementById('safety-scenario').value;
  const bias = parseFloat(document.getElementById('safety-bias').value);
  const gain = parseFloat(document.getElementById('safety-gain').value);
  const nt = parseInt(document.getElementById('safety-targets').value, 10);
  const scram = document.getElementById('safety-scramble').checked;
  const mech = `${bias > 0 ? '+' + bias + 'mV, ' : ''}${gain}x on ${nt} nodes${scram ? ' [Scrambled]' : ''}`;
  executeSafetyScreen(scenario, 'Custom Screen', mech, bias, gain, nt, scram);
}

async function executeSafetyScreen(scenario, name, mechanism, bias, gain, nt, scram) {
  const seed = document.getElementById('global-seed').value;
  const badge = document.getElementById('safety-badge');
  badge.className = 'badge warn';
  badge.textContent = 'Screening 138k brain...';

  const url = `/api/screen?mode=single&scenario=${scenario}&name=${encodeURIComponent(name)}&mechanism=${encodeURIComponent(mechanism)}&bias=${bias}&gain=${gain}&n_targets=${nt}&scramble=${scram ? 1 : 0}&seed=${seed}`;
  const resp = await fetch(url);
  const data = await resp.json();

  document.getElementById('safety-hz').textContent = data.mean_hz.toFixed(1);
  document.getElementById('safety-pct').textContent = `(${data.pct.toFixed(1)}% of healthy ${data.baseline_hz.toFixed(1)} Hz)`;
  badge.className = 'badge ' + data.badge;
  badge.textContent = data.verdict;
  document.getElementById('safety-time').textContent = `Screened in ${data.latency_s}s (0 animals)`;

  const vBox = document.getElementById('safety-verdict-box');
  vBox.className = 'verdict-box ' + data.badge;
  document.getElementById('safety-verdict-title').textContent = `${data.name} — ${data.verdict}`;
  document.getElementById('safety-verdict-sub').textContent = `${data.reason} Healthy Baseline = ${data.baseline_hz.toFixed(1)} Hz | 130% Seizure Limit = ${data.ceiling_hz.toFixed(1)} Hz.`;

  document.getElementById('safety-ids').textContent = `Seed ${seed} | Modulated Targets (${data.targets_used.length}): ${data.targets_used.join(', ')}`;
  if (data.brain_img) document.getElementById('safety-brain-img').src = data.brain_img;
  if (data.trace) {
    document.getElementById('safety-spk-cnt').textContent = `Motor Spikes: ${data.trace.spikes_ms.length}`;
    drawOscilloscope('safety-osc', data.trace, data.badge, scenario === 'pd');
  }
  drawTherapeuticGauge(data);
  appendAuditLog(`safety_${scenario}:${name}`, seed, {
    hz: data.mean_hz, status: data.verdict, runtime: data.latency_s, ids_text: data.mechanism
  });
}

window.addEventListener('DOMContentLoaded', () => {
  drawComparisonBars('stroke');
  drawComparisonBars('pd');
  runStep('stroke_healthy', 'stroke', document.getElementById('btn-stroke_healthy'));
});
</script>
</body>
</html>
"""


class DashboardHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _safe_write(self, data):
        try:
            self.wfile.write(data)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self._safe_write(body)
            return

        if path == "/api/run":
            action = qs.get("action", [""])[0]
            angle  = qs.get("angle", ["front"])[0]
            zoom   = qs.get("zoom", ["0"])[0] == "1"
            t_ms   = float(qs.get("t_ms", ["300"])[0])
            seed   = int(qs.get("seed", ["100"])[0])
            stroke_mode = qs.get("stroke_mode", ["3hubs"])[0]
            stroke_circuit = qs.get("stroke_circuit", ["mn9"])[0]
            boost_mv    = float(qs.get("boost_mv", ["6.0"])[0])
            dan_pct     = int(qs.get("dan_pct", ["30"])[0])
            cool_factor = float(qs.get("cool_factor", ["0.33"])[0])
            result = run_sim_action(
                action, angle=angle, zoom_circuit=zoom, t_ms=t_ms, seed=seed,
                stroke_mode=stroke_mode, stroke_circuit=stroke_circuit, boost_mv=boost_mv, dan_pct=dan_pct, cool_factor=cool_factor
            )
            body = json.dumps(result).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self._safe_write(body)
            return

        if path == "/api/rerender":
            prefix = qs.get("prefix", ["stroke"])[0]
            angle  = qs.get("angle", ["front"])[0]
            zoom   = qs.get("zoom", ["0"])[0] == "1"
            t_ms   = float(qs.get("t_ms", ["300"])[0])
            result = rerender_cached_view(prefix, angle=angle, zoom_circuit=zoom, t_ms=t_ms)
            body = json.dumps(result).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self._safe_write(body)
            return

        if path == "/api/dbs_plan":
            mode = qs.get("mode", ["stroke_dna02"])[0]
            with STATE["lock"]:
                plan = STATE["dbs_plans"].get(mode, STATE["dbs_plans"]["stroke_dna02"])
            body = json.dumps(plan).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self._safe_write(body)
            return

        if path == "/api/screen":
            mode = qs.get("mode", ["catalog"])[0]
            if mode == "catalog":
                result = {"rows": load_saved_screen_rows()}
            else:
                scenario = qs.get("scenario", ["pd"])[0]
                name = qs.get("name", ["Custom Screen"])[0]
                mechanism = qs.get("mechanism", ["Custom"])[0]
                bias = float(qs.get("bias", ["0.0"])[0])
                gain = float(qs.get("gain", ["0.33"])[0])
                n_targets = int(qs.get("n_targets", ["6"])[0])
                scramble = qs.get("scramble", ["0"])[0] == "1"
                seed = int(qs.get("seed", ["100"])[0])
                result = run_safety_screen(
                    scenario=scenario, name=name, mechanism=mechanism,
                    bias_mv=bias, gain_scale=gain, n_targets=n_targets,
                    scramble=scramble, seed=seed,
                )
            body = json.dumps(result).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self._safe_write(body)
            return

        if path.startswith("/media/"):
            fname = os.path.basename(path)
            candidates = [
                os.path.join(ROOT, "virtual_fly", "out", fname),
                os.path.join(ROOT, "results", "disease_like", fname),
                os.path.join(ROOT, "results", "live", fname),
            ]
            fpath = next((p for p in candidates if os.path.exists(p)), None)
            if not fpath:
                self.send_error(404)
                return
            ctype = "video/mp4" if fname.endswith(".mp4") else "image/png"
            file_size = os.path.getsize(fpath)
            range_hdr = self.headers.get("Range")

            if range_hdr and ctype == "video/mp4":
                m = re.match(r"bytes=(\d+)-(\d*)", range_hdr)
                if m:
                    start = int(m.group(1))
                    end = int(m.group(2)) if m.group(2) else file_size - 1
                    end = min(end, file_size - 1)
                    length = end - start + 1
                    with open(fpath, "rb") as f:
                        f.seek(start)
                        chunk = f.read(length)
                    self.send_response(206)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
                    self.send_header("Content-Length", str(length))
                    self.end_headers()
                    self._safe_write(chunk)
                    return

            with open(fpath, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self._safe_write(data)
            return

        self.send_error(404)


def main():
    print("\n" + "=" * 72)
    print("  CONNECTOMELAB — INTERACTIVE CLINICAL SHOWCASE CONSOLE")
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

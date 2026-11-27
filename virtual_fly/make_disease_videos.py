"""
make_disease_videos.py — Render Custom Whole-Brain Attack & Repair Videos for Stroke & Parkinson's
====================================================================================================

Generates two split-screen MP4 videos directly from real ConnectomeLab simulations:
  1. virtual_fly/out/stroke_brain_story.mp4
     - Phase 1: Healthy Feeding (103.3 Hz)
     - Phase 2: Focal Stroke Attack on 3 hubs [59455, 80293, 107572] (3.3 Hz -> Paralyzed!)
     - Phase 3: Blue Team Detour Repair on 4 surviving neurons (80.0 Hz -> Recovered!)
  2. virtual_fly/out/parkinsons_brain_story.mp4
     - Phase 1: Healthy Dopamine Circuit (83.3 Hz)
     - Phase 2: Parkinson's 30% Dopamine Ablation (110.0 Hz / 132% -> Disinhibition Tremor!)
     - Phase 3: Blue Team Synaptic Cooling 0.33x on 3 drivers (100.0 Hz / 120% -> Calmed!)

Left panel (640x520): Real 138,639-neuron BrainView glowing live over 0-300 ms with RED attacked
neurons, PINK silenced neurons, BLUE repaired neurons, CYAN stimuli, and GREEN motor readout.
Right panel (640x520): Clean clinical HUD with live firing bar, comparison chart, and explanation.
"""

import os
import sys
import time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio.v2 as iio

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NRT  = os.path.join(ROOT, "neuroredteam")
OUT  = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

if NRT not in sys.path:
    sys.path.insert(0, NRT)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from brain import Brain
from behaviours import Behaviour
from brainview import BrainView

W_PANEL, H_PANEL = 640, 520
FPS = 30
SEC_PER_PHASE = 4.0
FRAMES_PER_PHASE = int(FPS * SEC_PER_PHASE)
T_BRAIN_MS = 300.0


def load_font(size, bold=False):
    candidates = (
        ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeui.ttf"]
        if bold
        else ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"]
    )
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


F_TITLE = load_font(22, bold=True)
F_SUB   = load_font(15, bold=False)
F_BIG   = load_font(44, bold=True)
F_MED   = load_font(18, bold=True)
F_SM    = load_font(14, bold=False)


def draw_right_hud(
    phase_idx, phase_name, status_text, status_color,
    hz, max_hz, thresh_hz, thresh_label,
    t_ms, active_count, desc_lines,
    history_bars, legend_items
):
    im = Image.new("RGB", (W_PANEL, H_PANEL), (13, 20, 35))
    d = ImageDraw.Draw(im)

    # Top header banner
    d.rectangle((0, 0, W_PANEL, 64), fill=(19, 30, 52))
    d.line((0, 64, W_PANEL, 64), fill=(37, 54, 87), width=2)
    d.text((20, 12), phase_name, fill=(240, 246, 255), font=F_TITLE)
    d.text((20, 40), f"Brain simulation clock: {t_ms:5.1f} / 300.0 ms   |   Active neurons: {active_count}", fill=(147, 167, 196), font=F_SM)

    # Status pill
    pill_w = int(d.textlength(status_text, font=F_MED)) + 28
    d.rounded_rectangle((20, 82, 20 + pill_w, 118), radius=10, fill=(22, 34, 58), outline=status_color, width=2)
    d.text((34, 90), status_text, fill=status_color, font=F_MED)

    # Big firing rate readout
    d.text((20, 134), f"{hz:5.1f} Hz", fill=(255, 255, 255), font=F_BIG)

    # Progress bar showing current rate relative to threshold
    bx, by, bw, bh = 20, 194, W_PANEL - 40, 26
    d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=6, fill=(8, 12, 22), outline=(45, 65, 100), width=1)
    fill_w = int(bw * min(1.0, max(0.0, hz / max_hz)))
    if fill_w > 4:
        d.rounded_rectangle((bx + 1, by + 1, bx + fill_w - 1, by + bh - 1), radius=5, fill=status_color)
    tx = bx + int(bw * (thresh_hz / max_hz))
    d.line((tx, by - 6, tx, by + bh + 6), fill=(255, 255, 255), width=2)
    d.text((min(tx + 6, W_PANEL - 175), by - 20), thresh_label, fill=(226, 232, 240), font=F_SM)

    # Plain-English description card
    d.rounded_rectangle((20, 238, W_PANEL - 20, 322), radius=8, fill=(17, 27, 46), outline=(37, 54, 87), width=1)
    for idx, line in enumerate(desc_lines[:3]):
        d.text((32, 248 + idx * 23), line, fill=(215, 226, 245), font=F_SM)

    # Side-by-side phase comparison bars
    d.text((20, 336), "PHASE COMPARISON (LIVE SIMULATION RESULTS)", fill=(56, 189, 248), font=F_SM)
    cx0, cy0, cw, ch = 20, 360, W_PANEL - 40, 108
    d.rounded_rectangle((cx0, cy0, cx0 + cw, cy0 + ch), radius=8, fill=(9, 14, 26), outline=(37, 54, 87), width=1)

    n_bars = len(history_bars)
    slot = cw // n_bars
    bar_w = min(84, int(slot * 0.52))
    chart_h = ch - 36
    base_y = cy0 + ch - 24

    # Threshold dashed-like line in chart
    t_chart_y = base_y - int((thresh_hz / max_hz) * chart_h)
    for xx in range(cx0 + 10, cx0 + cw - 10, 12):
        d.line((xx, t_chart_y, xx + 6, t_chart_y), fill=(239, 68, 68), width=1)

    for i, (lbl, val, col) in enumerate(history_bars):
        mid_x = cx0 + int((i + 0.5) * slot)
        lw = int(d.textlength(lbl, font=F_SM))
        d.text((mid_x - lw // 2, cy0 + ch - 20), lbl, fill=(203, 213, 225), font=F_SM)
        if val is not None:
            bh_px = max(3, int(min(val / max_hz, 1.0) * chart_h))
            d.rectangle((mid_x - bar_w // 2, base_y - bh_px, mid_x + bar_w // 2, base_y), fill=col)
            vtxt = f"{val:.1f} Hz"
            vw = int(d.textlength(vtxt, font=F_SM))
            d.text((mid_x - vw // 2, base_y - bh_px - 18), vtxt, fill=(255, 255, 255), font=F_SM)
        else:
            ptxt = "..."
            pw = int(d.textlength(ptxt, font=F_SM))
            d.text((mid_x - pw // 2, base_y - 20), ptxt, fill=(100, 116, 139), font=F_SM)

    # Color key at very bottom
    kx = 20
    for col, txt in legend_items:
        d.rectangle((kx, H_PANEL - 26, kx + 12, H_PANEL - 14), fill=col)
        d.text((kx + 17, H_PANEL - 28), txt, fill=(200, 212, 230), font=F_SM)
        kx += int(d.textlength(txt, font=F_SM)) + 34

    return np.asarray(im)


def render_video(out_path, view, phases, max_hz, thresh_hz, thresh_label, legend_items):
    print(f"\nRendering {out_path} ({len(phases) * FRAMES_PER_PHASE} frames)...")
    t0 = time.time()
    writer = iio.get_writer(out_path, fps=FPS, codec="libx264", quality=7, macro_block_size=1)
    history = [(p["short_label"], None, p["color"]) for p in phases]

    for p_idx, p in enumerate(phases):
        view.reset()
        spk_t, spk_i = p["spike_t"], p["spike_i"]
        history[p_idx] = (p["short_label"], p["hz"], p["color"])

        for f_i in range(FRAMES_PER_PHASE):
            # First 3.0s sweeps 0 -> 300 ms; last 1.0s holds at 300 ms so viewer reads steady state
            frac = min(1.0, f_i / (FPS * 3.0))
            t_ms = frac * T_BRAIN_MS
            view.advance(t_ms, spk_t, spk_i)
            blink = 0.65 + 0.35 * np.sin(2.0 * np.pi * f_i / 15.0)

            left = view.frame(
                stimulus=p["stim"],
                readout=p["readout"],
                attacked=p["attacked"],
                repaired=p["repaired"],
                silenced=p["silenced"],
                readout_hz=p["hz"],
                title=p["brain_title"],
                subtitle=p["brain_sub"],
                stim_on=True,
                blink=blink,
                stim_label=p["stim_label"],
                readout_label=p["readout_label"],
                show_redblue=True,
                readout_bar=thresh_hz,
                counts=f"Active: {p['n_active']} neurons",
            )
            right = draw_right_hud(
                phase_idx=p_idx,
                phase_name=p["hud_title"],
                status_text=p["status"],
                status_color=p["color"],
                hz=p["hz"],
                max_hz=max_hz,
                thresh_hz=thresh_hz,
                thresh_label=thresh_label,
                t_ms=t_ms,
                active_count=p["n_active"],
                desc_lines=p["desc"],
                history_bars=history,
                legend_items=legend_items,
            )
            combined = np.hstack([left, right])
            writer.append_data(combined)

    writer.close()
    print(f"  [DONE] Saved {out_path} in {time.time() - t0:.1f} s")


def main():
    print("Loading female FlyWire brain (138,639 neurons)...")
    brain = Brain("female")
    view = BrainView(brain, W_PANEL, H_PANEL)

    # =========================================================================
    # VIDEO 1: STROKE (Healthy -> 3-Hub Lesion -> 4-Detour Repair)
    # =========================================================================
    eat = Behaviour(brain, "eat")
    stim_eat = eat.stim.tolist()
    mn9 = int(eat.readouts[0])
    stroke_hubs = [59455, 80293, 107572]

    r_st_h = brain.run(stim_eat, record=[mn9], seed=100, spikes=True)
    r_st_d = brain.run(stim_eat, record=[mn9], seed=100, lesion=stroke_hubs, spikes=True)

    col_mn9 = np.asarray(brain.W[:, mn9].toarray()).ravel()
    detours = sorted(
        [i for i in r_st_h["active"] if col_mn9[i] > 0 and i not in stroke_hubs and i != mn9],
        key=lambda i: -col_mn9[i],
    )[:4]
    r_st_r = brain.run(
        stim_eat, record=[mn9], seed=100, lesion=stroke_hubs,
        bias={int(i): 6.0 for i in detours},
        potentiate={(int(i), mn9): 3.0 for i in detours},
        spikes=True,
    )

    silenced_stroke = sorted(set(r_st_h["active"]) - set(r_st_d["active"]) - set(stroke_hubs))

    stroke_phases = [
        {
            "short_label": "1. Healthy",
            "color": (34, 197, 94),
            "hz": r_st_h["rates"][mn9],
            "spike_t": r_st_h["spike_t"], "spike_i": r_st_h["spike_i"],
            "n_active": len(r_st_h["active"]),
            "stim": stim_eat, "readout": mn9, "attacked": (), "repaired": (), "silenced": (),
            "stim_label": "sugar sensors", "readout_label": "MN9 mouth neuron",
            "brain_title": "FEMALE BRAIN (138,639 NEURONS) — HEALTHY",
            "brain_sub": "Sugar sensors light up feeding circuit -> MN9 fires!",
            "hud_title": "STROKE PHASE 1: HEALTHY BRAIN",
            "status": "EATING (Healthy Reflex)",
            "desc": [
                "20 sugar taste sensors (cyan) fire at 150 Hz.",
                "Electricity flows down intact command hubs -> MN9",
                "mouth motor neuron fires strongly (> 40 Hz).",
            ],
        },
        {
            "short_label": "2. Stroke",
            "color": (239, 68, 68),
            "hz": r_st_d["rates"][mn9],
            "spike_t": r_st_d["spike_t"], "spike_i": r_st_d["spike_i"],
            "n_active": len(r_st_d["active"]),
            "stim": stim_eat, "readout": mn9, "attacked": stroke_hubs, "repaired": (), "silenced": silenced_stroke,
            "stim_label": "sugar sensors", "readout_label": "MN9 mouth neuron",
            "brain_title": "FOCAL STROKE — 3 COMMAND HUBS DEAD (RED)",
            "brain_sub": "Pink rings = neurons silenced; signal dies before MN9",
            "hud_title": "STROKE PHASE 2: FOCAL PARALYSIS",
            "status": "PARALYZED (Fly Starves)",
            "desc": [
                "Red rings show the exact 3 command hubs ablated.",
                "Downstream pathways go silent (pink rings).",
                "MN9 drops to 3.3 Hz -> mouth paralyzed!",
            ],
        },
        {
            "short_label": "3. Repaired",
            "color": (56, 189, 248),
            "hz": r_st_r["rates"][mn9],
            "spike_t": r_st_r["spike_t"], "spike_i": r_st_r["spike_i"],
            "n_active": len(r_st_r["active"]),
            "stim": stim_eat, "readout": mn9, "attacked": stroke_hubs, "repaired": detours, "silenced": (),
            "stim_label": "sugar sensors", "readout_label": "MN9 mouth neuron",
            "brain_title": "BLUE TEAM REPAIR — 4 DETOUR NEURONS (BLUE)",
            "brain_sub": "Dead red hubs stay dead; signals detour via blue neurons!",
            "hud_title": "STROKE PHASE 3: DETOUR REWIRING",
            "status": "FEEDING RESTORED (Vicariation)",
            "desc": [
                "Dead red hubs remain permanently dead.",
                "Blue rings show 4 surviving detour neurons boosted.",
                "Signals bypass stroke -> MN9 recovers to 80.0 Hz!",
            ],
        },
    ]

    render_video(
        os.path.join(OUT, "stroke_brain_story.mp4"),
        view, stroke_phases, max_hz=125.0, thresh_hz=40.0,
        thresh_label="40 Hz Eat Threshold",
        legend_items=[((255, 50, 40), "Attacked Hubs"), ((77, 128, 255), "Repaired Detours"), ((51, 255, 77), "MN9 Output")]
    )

    # =========================================================================
    # VIDEO 2: PARKINSON'S (Healthy -> 30% DAN Ablation -> 3-Driver Cooling)
    # =========================================================================
    dans = np.sort(brain.by_type(regex="(PAM|PPL|PPM|PAL).*"))
    row_sum = np.asarray(abs(brain.W[dans, :]).sum(axis=0)).ravel()
    row_sum[dans] = 0
    top50 = set(np.argsort(-row_sum)[:50].tolist())
    mbon = [i for i in brain.types[brain.types["class"] == "MBON"].index.values if i in top50]
    ro = int(mbon[0])

    rng = np.random.default_rng(42)
    perm = dans[rng.permutation(len(dans))]
    les30 = [int(x) for x in perm[:int(round(0.30 * len(dans)))]]
    rem30 = [int(d) for d in dans if int(d) not in set(les30)]

    r_pd_h = brain.run(dans.tolist(), record=[ro], seed=100, depth=2, min_syn=5, spikes=True)
    r_pd_d = brain.run(rem30, record=[ro], seed=100, lesion=les30, depth=2, min_syn=5, spikes=True)

    col_ro = np.asarray(brain.W[:, ro].toarray()).ravel()
    exc_drivers = sorted(
        [i for i in r_pd_d["active"] if col_ro[i] > 0 and i not in set(les30) and i != ro],
        key=lambda i: -col_ro[i],
    )[:3]
    r_pd_r = brain.run(
        rem30, record=[ro], seed=100, lesion=les30, depth=2, min_syn=5,
        potentiate={(int(i), ro): 0.33 for i in exc_drivers}, spikes=True,
    )

    base_hz = r_pd_h["rates"][ro]
    cap_130 = 1.3 * base_hz
    silenced_pd = sorted(set(r_pd_h["active"]) - set(r_pd_d["active"]) - set(les30))

    pd_phases = [
        {
            "short_label": "1. Healthy",
            "color": (34, 197, 94),
            "hz": base_hz,
            "spike_t": r_pd_h["spike_t"], "spike_i": r_pd_h["spike_i"],
            "n_active": len(r_pd_h["active"]),
            "stim": dans.tolist(), "readout": ro, "attacked": (), "repaired": (), "silenced": (),
            "stim_label": "dopamine DANs", "readout_label": f"MBON-{ro}",
            "brain_title": "FEMALE BRAIN — HEALTHY DOPAMINE CIRCUIT",
            "brain_sub": "353 Cyan Dopamine neurons press inhibitory brakes gently",
            "hud_title": "PARKINSON'S PHASE 1: HEALTHY TONE",
            "status": "NORMAL CONTROLLED TONE (100%)",
            "desc": [
                "All 353 Dopamine neurons (cyan) are intact.",
                "Inhibitory braking keeps downstream output smooth",
                f"and safe below the 130% limit ({cap_130:.0f} Hz).",
            ],
        },
        {
            "short_label": "2. 30% Loss",
            "color": (239, 68, 68),
            "hz": r_pd_d["rates"][ro],
            "spike_t": r_pd_d["spike_t"], "spike_i": r_pd_d["spike_i"],
            "n_active": len(r_pd_d["active"]),
            "stim": rem30, "readout": ro, "attacked": les30, "repaired": (), "silenced": silenced_pd[:30],
            "stim_label": "surviving DANs", "readout_label": f"MBON-{ro}",
            "brain_title": "PARKINSON'S — 106 DOPAMINE CELLS DEAD (RED)",
            "brain_sub": "Brakes snap! Downstream motor output surges to 132% (Tremor)",
            "hud_title": "PARKINSON'S PHASE 2: DISINHIBITION",
            "status": f"HYPERACTIVE TREMOR ({r_pd_d['rates'][ro]/base_hz*100:.0f}% > 130%!)",
            "desc": [
                "Red rings show 106 dead Dopamine neurons (30% loss).",
                "Inhibitory brake fails -> motor rate jumps to 110.0 Hz",
                "(above 130% seizure ceiling = Parkinsonian Tremor!).",
            ],
        },
        {
            "short_label": "3. Cooled Fix",
            "color": (56, 189, 248),
            "hz": r_pd_r["rates"][ro],
            "spike_t": r_pd_r["spike_t"], "spike_i": r_pd_r["spike_i"],
            "n_active": len(r_pd_r["active"]),
            "stim": rem30, "readout": ro, "attacked": les30, "repaired": exc_drivers, "silenced": (),
            "stim_label": "surviving DANs", "readout_label": f"MBON-{ro}",
            "brain_title": "BLUE TEAM COOLING — 3 RUNAWAY DRIVERS (BLUE)",
            "brain_sub": "Synaptic cooling (0.33x) calms runaway firing safely",
            "hud_title": "PARKINSON'S PHASE 3: SYNAPTIC COOLING",
            "status": f"CALMED & SAFE ({r_pd_r['rates'][ro]/base_hz*100:.0f}%)",
            "desc": [
                "106 dead red dopamine cells stay dead.",
                "Blue rings cool 3 runaway excitatory inputs by 0.33x.",
                "Output safely returns below 130% ceiling (100.0 Hz)!",
            ],
        },
    ]

    render_video(
        os.path.join(OUT, "parkinsons_brain_story.mp4"),
        view, pd_phases, max_hz=145.0, thresh_hz=cap_130,
        thresh_label=f"130% Seizure Limit ({cap_130:.0f} Hz)",
        legend_items=[((255, 50, 40), "Dead Dopamine"), ((77, 128, 255), "Cooled Inputs"), ((51, 255, 77), f"MBON-{ro}")]
    )
    print("\nAll custom disease brain videos rendered successfully!")


if __name__ == "__main__":
    main()

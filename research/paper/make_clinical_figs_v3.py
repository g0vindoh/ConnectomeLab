"""
make_clinical_figs_v3.py — Generate v3 Publication-Grade Figures for Clinical IEEE Paper
=========================================================================================

Creates in research/paper/clinical_figs/:
  1. fig_architecture_v3.png: Box 2 updated to rho=0.996 (slice_parity.csv).
  2. fig_brain_lesion_repair_v3.png: 1x2 BrainView render formatted from
     results/audit_rerun/three_hub_case.csv, asserting live b.run == CSV within 0.01 Hz.
  3. dan_v2_v3.png: Regenerated from results/disease_like/dan_v2_curves.csv + dan_v2_repair.csv
     showing firing rates (Hz) only, without (N%) repair success labels.
"""

import os
import sys
import numpy as np
import pandas as pd
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FIG_DIR = os.path.join(HERE, "clinical_figs")
os.makedirs(FIG_DIR, exist_ok=True)

for p in (os.path.join(ROOT, "neuroredteam"), os.path.join(ROOT, "virtual_fly")):
    if p not in sys.path:
        sys.path.insert(0, p)

from brain import Brain
from behaviours import Behaviour
from brainview import BrainView


def build_architecture_diagram():
    fig, ax = plt.subplots(figsize=(11.2, 4.3), dpi=300)
    ax.set_xlim(0, 11.2)
    ax.set_ylim(0, 4.3)
    ax.axis("off")

    def draw_box(x, y, w, h, title, body, fc="#1e3a8a", ec="#172554", tc="white"):
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.14",
                                      facecolor=fc, edgecolor=ec, linewidth=1.6, zorder=2)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h * 0.72, title, ha="center", va="center",
                fontsize=8.3, fontweight="bold", color=tc, family="DejaVu Sans", zorder=3)
        ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center",
                fontsize=7.3, color=tc, family="DejaVu Sans", zorder=3)

    def draw_arrow(x1, y1, x2, y2, lbl="", col="#334155"):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.20,head_length=0.32", lw=1.8, color=col), zorder=4)
        if lbl:
            ax.text((x1 + x2) / 2, max(y1, y2) + 0.14, lbl, ha="center", va="bottom",
                    fontsize=7.2, fontweight="bold", color=col, zorder=5)

    draw_box(0.20, 2.65, 2.25, 1.18, "1. Sensory & Body", "3D MuJoCo Sugar Contact\n20 Gr64f / 353 DANs\n(100-150 Hz Poisson)", fc="#0f766e", ec="#115e59")
    draw_box(2.90, 2.65, 2.35, 1.18, "2. Causal Subnetwork", "Depth-3 Slice Extraction\n13,131 of 138,639 Neurons\n(Matches Full Brain rho=0.996)", fc="#1d4ed8", ec="#1e3a8a")
    draw_box(5.70, 2.65, 2.35, 1.18, "3. Sparse LIF Solver", "Vectorized Physics Engine\n0.674 s / trial (100 Hz)\nDale's Sign Constraints", fc="#1e3a8a", ec="#0f172a")
    draw_box(8.50, 2.65, 2.45, 1.18, "4. Motor Readout", "MN9 (Proboscis) / DAN Targets\nClosed-Loop Torque Actuation\n+ 0.0 Hz Scrambled Control", fc="#334155", ec="#0f172a")

    draw_arrow(2.50, 3.24, 2.85, 3.24)
    draw_arrow(5.30, 3.24, 5.65, 3.24)
    draw_arrow(8.10, 3.24, 8.45, 3.24)

    draw_box(0.35, 0.40, 2.95, 1.28, "5. Red Team Disease Attack", "Stroke: Ablate Hubs / Attack Score\nParkinson's: 10-50% DAN Loss\n(No Direct Motor Neuron Edits)", fc="#b91c1c", ec="#7f1d1d")
    draw_box(4.05, 0.40, 3.10, 1.28, "6. Blue Team (Defender++)", "2-Step Detour Reach Rank\nParalysis: +6 mV Bias, 3x Boost\nConstrained Plasticity (<= 12 Nodes)", fc="#1d4ed8", ec="#1e3a8a")
    draw_box(7.90, 0.40, 2.95, 1.28, "7. Clinical Safety Gate", "Excitotoxicity Ceiling Check\nReject if Rate > 1.30x Healthy\n(Zero-Seizure Verification)", fc="#15803d", ec="#14532d")

    draw_arrow(9.72, 2.60, 9.72, 2.12)
    ax.plot([1.82, 9.72], [2.12, 2.12], color="#334155", lw=1.6)
    draw_arrow(1.82, 2.12, 1.82, 1.73)

    draw_arrow(3.35, 1.04, 4.00, 1.04, "Deficit", col="#b91c1c")
    draw_arrow(7.20, 1.04, 7.85, 1.04, "Repair", col="#1d4ed8")

    out_path = os.path.join(FIG_DIR, "fig_architecture_v3.png")
    fig.savefig(out_path, bbox_inches="tight", dpi=300)
    plt.close(fig)
    print("Saved", out_path)


def build_brain_renders():
    print("Loading FlyWire female brain for 1x2 neuroanatomical composite...")
    csv_3h = os.path.join(ROOT, "results", "audit_rerun", "three_hub_case.csv")
    df_3h = pd.read_csv(csv_3h).set_index("condition")
    csv_h = float(df_3h.loc["healthy", "mn9_hz"])
    csv_d = float(df_3h.loc["hub_lesioned", "mn9_hz"])
    csv_r = float(df_3h.loc["repaired_detour", "mn9_hz"])

    b = Brain("female")
    view = BrainView(b, 640, 440)

    eat = Behaviour(b, "eat")
    stim_eat = eat.stim.tolist()
    mn9 = int(eat.readouts[0])
    hubs = [59455, 80293, 107572]
    r_st_h = b.run(stim_eat, record=[mn9], seed=100, spikes=True)
    r_st_d = b.run(stim_eat, record=[mn9], seed=100, lesion=hubs, spikes=True)
    col_mn9 = np.asarray(b.W[:, mn9].toarray()).ravel()
    detours = sorted([int(i) for i in r_st_h["active"] if col_mn9[i] > 0 and i not in hubs and i != mn9], key=lambda i: -col_mn9[i])[:4]
    r_st_r = b.run(stim_eat, record=[mn9], seed=100, lesion=hubs, bias={i: 6.0 for i in detours}, potentiate={(i, mn9): 3.0 for i in detours}, spikes=True)
    sil_st = sorted(set(r_st_h["active"]) - set(r_st_d["active"]) - set(hubs))

    assert abs(float(r_st_h["rates"][mn9]) - csv_h) <= 0.01, f"Healthy mismatch: {r_st_h['rates'][mn9]} vs {csv_h}"
    assert abs(float(r_st_d["rates"][mn9]) - csv_d) <= 0.01, f"Lesioned mismatch: {r_st_d['rates'][mn9]} vs {csv_d}"
    assert abs(float(r_st_r["rates"][mn9]) - csv_r) <= 0.01, f"Repaired mismatch: {r_st_r['rates'][mn9]} vs {csv_r}"

    panels = [
        (r_st_d, stim_eat, mn9, hubs, (), sil_st, "(a) Stroke Attack: 3 Hubs Ablated (Red)", f"Silenced downstream cells in pink; MN9 at {csv_d:.1f} Hz", "sugar sensors", "MN9 mouth"),
        (r_st_r, stim_eat, mn9, hubs, detours, (), "(b) Stroke Repair: 4 Detour Neurons (Blue)", f"Red hubs stay dead; blue detours restore MN9 to {csv_r:.1f} Hz", "sugar sensors", "MN9 mouth"),
    ]

    imgs = []
    for res, stim, ro_id, att, rep, sil, t, sub, slbl, rlbl in panels:
        view.reset()
        view.advance(300.0, res["spike_t"], res["spike_i"])
        arr = view.frame(
            stimulus=stim, readout=ro_id, attacked=att, repaired=rep, silenced=sil,
            readout_hz=res["rates"][ro_id], title=t, subtitle=sub, stim_on=True,
            stim_label=slbl, readout_label=rlbl, show_redblue=True,
            counts=f"Active: {len(res['active'])} neurons",
        )
        imgs.append(arr)

    grid = np.hstack([imgs[0], imgs[1]])
    out_path = os.path.join(FIG_DIR, "fig_brain_lesion_repair_v3.png")
    Image.fromarray(grid).save(out_path, dpi=(300, 300))
    print("Saved", out_path)


def build_dan_v2_figure():
    curves_csv = os.path.join(ROOT, "results", "disease_like", "dan_v2_curves.csv")
    repair_csv = os.path.join(ROOT, "results", "disease_like", "dan_v2_repair.csv")
    df_c = pd.read_csv(curves_csv)
    df_r = pd.read_csv(repair_csv)

    healthy_dan_hz = float(df_c[(df_c["cluster"] == "all_dan") & (df_c["fraction_removed"] == 0.0)]["rate_mean"].iloc[0])
    target_80_hz = 0.80 * healthy_dan_hz

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=300)

    ax_a = axes[0]
    cluster_styles = [
        ("all_dan", "All DAN (N=353)", "#1f77b4", "-o"),
        ("PAM", "PAM (N=307)", "#ff7f0e", "-s"),
        ("PPL1", "PPL1 (N=16)", "#d62728", "-^"),
        ("active_random_control", "Active Non-DAN Control (N=353)", "#7f7f7f", "--d"),
    ]
    for c_key, c_lbl, col, fmt in cluster_styles:
        sub = df_c[df_c["cluster"] == c_key].sort_values("fraction_removed")
        if sub.empty:
            continue
        ax_a.errorbar(
            sub["fraction_removed"] * 100, sub["rate_mean"], yerr=sub["rate_std"],
            fmt=fmt, color=col, label=c_lbl, lw=1.8, capsize=3, markersize=4.5
        )
    ax_a.axhline(healthy_dan_hz, color="#2ca02c", linestyle=":", lw=1.5, label=f"Healthy Baseline ({healthy_dan_hz:.1f} Hz)")
    ax_a.axhline(target_80_hz, color="#d62728", linestyle="--", lw=1.5, label=f"80% Pass Bar ({target_80_hz:.1f} Hz)")
    ax_a.set_title("Panel A: Cluster-Specific Vulnerability vs Random Control", fontsize=11, fontweight="bold")
    ax_a.set_xlabel("% Neurons Removed from Cluster", fontsize=10)
    ax_a.set_ylabel("Mean Top-50 Readout Firing Rate (Hz)", fontsize=10)
    ax_a.set_xticks(range(0, 101, 10))
    ax_a.grid(True, alpha=0.3)
    ax_a.legend(loc="upper right", fontsize=8.0, framealpha=0.9)

    ax_b = axes[1]
    level_keys = ["20.0%_removal", "30.0%_removal", "50.0%_removal"]
    level_labels = ["20% Removal\n(N=71)", "30% Removal\n(N=106)", "50% Removal\n(N=176)"]
    x = np.arange(len(level_keys))
    width = 0.16

    cond_order = ["damaged_baseline", "defender_repair_b40", "random_search_b40", "random_single_neuron", "shuffled_brain"]
    cond_labels = ["Damaged Baseline", "Defender (b=40)", "Random Search (b=40)", "Random Single Active", "Shuffled Connectome"]
    cond_colors = ["#d62728", "#2ca02c", "#ff7f0e", "#1f77b4", "#7f7f7f"]

    for i, (c_key, c_lbl, c_col) in enumerate(zip(cond_order, cond_labels, cond_colors)):
        means, stds = [], []
        for lv in level_keys:
            row = df_r[(df_r["removal_level"] == lv) & (df_r["condition"] == c_key)]
            means.append(float(row["rate_mean"].iloc[0]))
            stds.append(float(row["rate_std"].iloc[0]))
        pos_x = x + (i - 2.0) * width
        plot_means = [90.0 if m > 92.0 else m for m in means]
        is_clipped = [m if m > 92.0 else None for m in means]
        rects = ax_b.bar(
            pos_x, plot_means, width, yerr=[0 if c else s for c, s in zip(is_clipped, stds)],
            label=c_lbl, color=c_col, alpha=0.88, capsize=2.5,
            hatch="//" if c_key == "shuffled_brain" else None
        )
        for rect, m_val, clip_val in zip(rects, means, is_clipped):
            h = rect.get_height()
            if clip_val is not None:
                ax_b.text(rect.get_x() + rect.get_width() / 2.0, h + 1.5, f"{clip_val:.1f} Hz*",
                          ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#8b0000")
            elif m_val > 0.5:
                ax_b.text(rect.get_x() + rect.get_width() / 2.0, h + 1.2, f"{m_val:.1f} Hz",
                          ha="center", va="bottom", fontsize=6.5, fontweight="bold", rotation=30)
            else:
                ax_b.text(rect.get_x() + rect.get_width() / 2.0, 1.2, "0.0 Hz",
                          ha="center", va="bottom", fontsize=6.5, fontweight="bold", color="#555555")

    ax_b.axhline(healthy_dan_hz, color="#2ca02c", linestyle=":", lw=1.5, label=f"Healthy ({healthy_dan_hz:.1f} Hz)")
    ax_b.axhline(target_80_hz, color="#d62728", linestyle="--", lw=1.5, label=f"80% Pass Bar ({target_80_hz:.1f} Hz)")
    ax_b.set_ylim(0, 108)
    ax_b.set_title("Panel B: Dopaminergic Loss Readout vs Controls (Hz)", fontsize=11, fontweight="bold")
    ax_b.set_xticks(x)
    ax_b.set_xticklabels(level_labels, fontsize=9)
    ax_b.set_ylabel("Mean Top-50 Readout Firing Rate (Hz)", fontsize=10)
    ax_b.grid(True, axis="y", alpha=0.3)
    ax_b.legend(loc="upper right", fontsize=7.5, framealpha=0.9)

    fig.tight_layout()
    out_path = os.path.join(FIG_DIR, "dan_v2_v3.png")
    fig.savefig(out_path, bbox_inches="tight", dpi=300)
    plt.close(fig)
    print("Saved", out_path)


if __name__ == "__main__":
    build_architecture_diagram()
    build_brain_renders()
    build_dan_v2_figure()

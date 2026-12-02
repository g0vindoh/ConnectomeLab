"""
make_clinical_figs_final.py — Generate FINAL Publication-Grade Figures
======================================================================
Outputs all *_final.png figures directly into FINAL RESEARCH PAPER/:
  1. fig_architecture_final.png
  2. shiu_vs_my_simulator_final.png
  3. fig_brain_lesion_repair_final.png
  4. stroke_lesion_repair_final.png
  5. dan_v2_final.png
"""

import json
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
FIG_DIR = os.path.join(ROOT, "FINAL RESEARCH PAPER")
os.makedirs(FIG_DIR, exist_ok=True)

for p in (os.path.join(ROOT, "neuroredteam"), os.path.join(ROOT, "virtual_fly")):
    if p not in sys.path:
        sys.path.insert(0, p)

from brain import Brain
from behaviours import Behaviour, SUGAR_IDS, MN9_ID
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
    draw_box(2.90, 2.65, 2.35, 1.18, "2. Causal Subnetwork", "Depth-3 Slice Extraction\n13,131 of 138,639 Neurons\n(Slice vs full network rho=0.996)", fc="#1d4ed8", ec="#1e3a8a")
    draw_box(5.70, 2.65, 2.35, 1.18, "3. Sparse LIF Solver", "Vectorized Physics Engine\n0.674 s / trial (100 Hz)\nDale's Sign Constraints", fc="#1e3a8a", ec="#0f172a")
    draw_box(8.50, 2.65, 2.45, 1.18, "4. Motor Readout", "MN9 (Proboscis) / DAN Targets\nClosed-Loop Torque Actuation\n+ 0.0 Hz Scrambled Control", fc="#334155", ec="#0f172a")

    draw_arrow(2.50, 3.24, 2.85, 3.24)
    draw_arrow(5.30, 3.24, 5.65, 3.24)
    draw_arrow(8.10, 3.24, 8.45, 3.24)

    draw_box(0.35, 0.40, 2.95, 1.28, "5. Red Team Disease Attack", "Stroke: Ablate Hubs / Attack Score\nParkinson's: 10-50% DAN Loss\n(No Direct Motor Neuron Edits)", fc="#b91c1c", ec="#7f1d1d")
    draw_box(4.05, 0.40, 3.10, 1.28, "6. Blue Team (Defender)", "1-Hop Rate x Weight Rank\n+6 mV Bias, 2x-3x Boost\nConstrained Edits (<= 12 Nodes/Syns)", fc="#1d4ed8", ec="#1e3a8a")
    draw_box(7.90, 0.40, 2.95, 1.28, "7. Normality Check", "Accept if ON >= 40 Hz\nand OFF <= 10 Hz\n(80% Eval Pass Bar)", fc="#15803d", ec="#14532d")

    draw_arrow(9.72, 2.60, 9.72, 2.12)
    ax.plot([1.82, 9.72], [2.12, 2.12], color="#334155", lw=1.6)
    draw_arrow(1.82, 2.12, 1.82, 1.73)

    draw_arrow(3.35, 1.04, 4.00, 1.04, "Deficit", col="#b91c1c")
    draw_arrow(7.20, 1.04, 7.85, 1.04, "Repair", col="#1d4ed8")

    out_path = os.path.join(FIG_DIR, "fig_architecture_final.png")
    fig.savefig(out_path, bbox_inches="tight", dpi=300)
    plt.close(fig)
    print("Saved", out_path)


def build_shiu_scatter():
    df_shiu = pd.read_csv(os.path.join(ROOT, "results", "validation", "shiu_rates.csv"))
    df_my = pd.read_csv(os.path.join(ROOT, "results", "validation", "my_rates.csv"))
    with open(os.path.join(ROOT, "results", "validation", "comparison_summary.json"), encoding="utf-8") as f:
        summ = json.load(f)

    merged = pd.merge(
        df_shiu[["flywire_id", "mean_rate"]].rename(columns={"mean_rate": "rate_shiu"}),
        df_my[["flywire_id", "mean_rate"]].rename(columns={"mean_rate": "rate_my"}),
        on="flywire_id",
        how="outer",
    ).fillna(0.0)
    merged_down = merged[~merged["flywire_id"].isin(SUGAR_IDS)]

    mn9_shiu = float(summ["mn9_rate_shiu"])
    mn9_my = float(summ["mn9_rate_my"])
    spearman_u = float(summ["spearman_rank_rho_union"])
    pearson_u = float(summ["pearson_log_r_union"])
    spearman_d = float(summ["spearman_rank_rho_downstream_union"])
    pearson_d = float(summ["pearson_log_r_downstream_union"])
    n_down_u = int(summ["n_downstream_union"])

    fig, ax = plt.subplots(figsize=(8.2, 7.2), dpi=300)
    ax.scatter(merged["rate_shiu"], merged["rate_my"], alpha=0.50, color="#2b5c8f", edgecolors="none", s=36,
               label=f"All Neurons (N = {len(merged)})", zorder=3)

    sugar_rows = merged[merged["flywire_id"].isin(SUGAR_IDS)]
    ax.scatter(sugar_rows["rate_shiu"], sugar_rows["rate_my"], color="#f39c12", edgecolors="#b7791f", s=60, marker="^",
               label=f"Sugar Stimulus GRNs (N={len(sugar_rows)})", zorder=4)

    ax.scatter([mn9_shiu], [mn9_my], color="#d9381e", edgecolors="black", s=140, linewidths=1.8,
               label=f"MN9 Readout ({mn9_shiu:.1f} vs {mn9_my:.1f} Hz)", zorder=5)
    ax.annotate(
        "MN9 (Proboscis)",
        xy=(mn9_shiu, mn9_my),
        xytext=(mn9_shiu - 44, mn9_my + 20),
        fontweight="bold", fontsize=9.5, color="#900c3f",
        arrowprops=dict(arrowstyle="->", color="#900c3f", lw=1.3),
        zorder=6,
    )

    max_val = max(merged["rate_shiu"].max(), merged["rate_my"].max()) * 1.08
    ax.plot([0, max_val], [0, max_val], linestyle="--", color="#7f8c8d", lw=1.5, label="y = x", zorder=2)
    ax.set_xlim(-2, max_val)
    ax.set_ylim(-2, max_val)
    ax.set_xlabel("Shiu et al. (Nature 2024) Brian2 Rate (Hz)", fontsize=11, fontweight="medium")
    ax.set_ylabel("ConnectomeLab Rate (Hz)", fontsize=11, fontweight="medium")
    ax.set_title(
        f"Feeding Circuit Response (100 Hz Sugar Drive)\n"
        f"Full Circuit: Spearman rho = {spearman_u:.3f}, log-Pearson r = {pearson_u:.3f}\n"
        f"Downstream Only: Spearman rho = {spearman_d:.3f}, log-Pearson r = {pearson_d:.3f}",
        fontsize=11.0, fontweight="bold", pad=12,
    )
    ax.grid(True, linestyle=":", alpha=0.6, color="#bdc3c7")
    ax.legend(loc="upper left", frameon=True, framealpha=0.92, facecolor="#fdfefe", edgecolor="#d5dbdb", fontsize=8.5)

    # Place inset cleanly in the lower-right without touching MN9 (60, 76) or its label
    ax_inset = ax.inset_axes([0.55, 0.08, 0.42, 0.39])
    ax_inset.scatter(merged_down["rate_shiu"], merged_down["rate_my"], alpha=0.55, color="#1b7837", edgecolors="none", s=22, zorder=3)
    ax_inset.scatter([mn9_shiu], [mn9_my], color="#d9381e", edgecolors="black", s=65, linewidths=1.2, zorder=5)
    max_d = max(merged_down["rate_shiu"].max(), merged_down["rate_my"].max()) * 1.08
    ax_inset.plot([0, max_d], [0, max_d], linestyle="--", color="#7f8c8d", lw=1.1, zorder=2)
    ax_inset.set_xlim(-2, max_d)
    ax_inset.set_ylim(-2, max_d)
    ax_inset.set_title(f"Downstream Only (Excl. Stimuli)\nN={n_down_u} | rho={spearman_d:.3f} | r_log={pearson_d:.3f}",
                       fontsize=8.2, fontweight="bold", color="#1b4d2e", pad=4)
    ax_inset.tick_params(axis="both", which="major", labelsize=7.5)
    ax_inset.grid(True, linestyle=":", alpha=0.5, color="#c2c7c7")
    ax_inset.set_facecolor("#f9fbf9")
    for spine in ax_inset.spines.values():
        spine.set_edgecolor("#276749")
        spine.set_linewidth(1.0)

    fig.tight_layout()
    out_path = os.path.join(FIG_DIR, "shiu_vs_my_simulator_final.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print("Saved", out_path)


def build_brain_renders():
    print("Loading FlyWire female brain for 2x1 single-column neuroanatomical composite...")
    csv_3h = os.path.join(ROOT, "results", "audit_rerun", "three_hub_case.csv")
    df_3h = pd.read_csv(csv_3h).set_index("condition")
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

    assert abs(float(r_st_d["rates"][mn9]) - csv_d) <= 0.01
    assert abs(float(r_st_r["rates"][mn9]) - csv_r) <= 0.01

    panels = [
        (r_st_d, stim_eat, mn9, hubs, (), sil_st, "(a) Stroke Attack: 3 Hubs Ablated (Red)", f"Silenced downstream cells in pink; MN9 at {csv_d:.1f} Hz", "sugar sensors", "MN9 mouth"),
        (r_st_r, stim_eat, mn9, hubs, detours, (), "(b) Stroke Repair: 4 Direct Inputs (Blue)", f"Red hubs stay dead; top-4 inputs restore MN9 to {csv_r:.1f} Hz", "sugar sensors", "MN9 mouth"),
    ]
    imgs = []
    for res, stim, ro_id, att, rep, sil, t, sub, slbl, rlbl in panels:
        view.reset()
        view.advance(300.0, res["spike_t"], res["spike_i"])
        imgs.append(view.frame(
            stimulus=stim, readout=ro_id, attacked=att, repaired=rep, silenced=sil,
            readout_hz=res["rates"][ro_id], title=t, subtitle=sub, stim_on=True,
            stim_label=slbl, readout_label=rlbl, show_redblue=True,
            counts=f"Active: {len(res['active'])} neurons",
        ))

    grid = np.vstack([imgs[0], imgs[1]])
    out_path = os.path.join(FIG_DIR, "fig_brain_lesion_repair_final.png")
    Image.fromarray(grid).save(out_path, dpi=(300, 300))
    print("Saved", out_path)


def build_stroke_figure():
    df_sw = pd.read_csv(os.path.join(ROOT, "results", "disease_like", "stroke_lesion_sweep.csv"))
    df_sr = pd.read_csv(os.path.join(ROOT, "results", "disease_like", "stroke_lesion_repair.csv"))
    sweep_eat = df_sw[df_sw["behaviour"] == "eat"]
    h_row = sweep_eat[sweep_eat["lesion_type"] == "healthy_baseline"].iloc[0]
    healthy_hz, healthy_sd = float(h_row["rate_mean"]), float(h_row["rate_std"])
    target_80 = 0.8 * healthy_hz

    fig, axes = plt.subplots(1, 2, figsize=(15, 6), dpi=300)
    fig.suptitle(
        "Stroke-Inspired Focal Lesion (Circuit Level) & Algorithmic Repair Benchmark\n"
        "(Circuit perturbation analysis; no blood flow, no ischemia, no chemistry, no recovery over time)",
        fontsize=12, fontweight="bold", y=0.98,
    )

    ax_a = axes[0]
    fracs = [0.01, 0.02, 0.05, 0.10]
    for ltype, lbl, col, fmt in [
        ("hub_targeted", "Hub-Targeted Lesion", "#d62728", "o-"),
        ("random", "Random Lesions (Equal Size)", "#1f77b4", "s--"),
    ]:
        pts = [(0.0, healthy_hz, healthy_sd)]
        for fr in fracs:
            r = sweep_eat[(sweep_eat["lesion_type"] == ltype) & (np.abs(sweep_eat["lesion_fraction"] - fr) < 1e-4)].iloc[0]
            pts.append((fr * 100.0, float(r["rate_mean"]), float(r["rate_std"])))
        xs, ys, ss = zip(*pts)
        ax_a.errorbar(xs, ys, yerr=ss, fmt=fmt, color=col, lw=2.2, capsize=4, label=lbl)

    ax_a.axhline(healthy_hz, color="#2ca02c", linestyle=":", lw=1.8, label=f"Healthy Baseline ({healthy_hz:.1f} Hz)")
    ax_a.axhline(target_80, color="#ff7f0e", linestyle="--", lw=1.6, label=f"Pass Bar (80% = {target_80:.1f} Hz)")
    ax_a.axhline(40.0, color="#7f7f7f", linestyle="-.", lw=1.2, label="Behavioural ON Threshold (40 Hz)")
    ax_a.set_title("Panel A: Hub vs Random Lesion Vulnerability\nReadout Rate vs Lesion Size (Feeding Circuit)", fontsize=11, fontweight="bold")
    ax_a.set_xlabel("Lesion Size (% of simulated network)", fontsize=10)
    ax_a.set_ylabel("MN9 Motor Readout Rate (Hz)", fontsize=10)
    ax_a.set_ylim(-5, 120)
    ax_a.set_xticks([0, 1, 2, 5, 10])
    ax_a.grid(True, alpha=0.3)
    ax_a.legend(loc="upper right", fontsize=8.5, framealpha=0.9)

    ax_b = axes[1]
    lvl_keys = ["1.0%_hub", "2.0%_hub", "5.0%_hub"]
    levels = ["1.0% Hub\n(N=131)", "2.0% Hub\n(N=263)", "5.0% Hub\n(N=657)"]
    x = np.arange(len(levels))
    width = 0.20
    for i, (cond, lbl, col) in enumerate([
        ("damaged_baseline", "Damaged Baseline", "#d62728"),
        ("defender_repair", "Defender Repair", "#2ca02c"),
        ("random_repair", "Random Repair (Equal Size)", "#9467bd"),
        ("shuffled_brain", "Shuffled Brain (Topology Null)", "#8c564b"),
    ]):
        means, stds, succs = [], [], []
        for lk in lvl_keys:
            r = df_sr[(df_sr["lesion_level"] == lk) & (df_sr["condition"] == cond)].iloc[0]
            means.append(float(r["rate_mean"]))
            stds.append(float(r["rate_std"]))
            succs.append(float(r["success_rate"]) * 100.0)
        pos_x = x + (i - 1.5) * width
        rects = ax_b.bar(pos_x, means, width, yerr=stds, label=lbl, color=col, alpha=0.85, capsize=3)
        for rect, hv, sv in zip(rects, means, succs):
            h = rect.get_height()
            txt = f"{hv:.1f}Hz\n({sv:.0f}%)" if hv > 0 else f"0Hz\n({sv:.0f}%)"
            ax_b.text(rect.get_x() + rect.get_width() / 2.0, h + 2.5, txt, ha="center", va="bottom", fontsize=7.2, fontweight="bold")

    ax_b.axhline(target_80, color="#ff7f0e", linestyle="--", lw=1.6, label=f"Pass Bar (80% = {target_80:.1f} Hz)")
    ax_b.set_title("Panel B: Algorithmic Repair Evaluation (20 Fresh Seeds)\nReadout Firing Rate & Success Rate by Condition", fontsize=11, fontweight="bold")
    ax_b.set_xlabel("Focal Lesion Severity", fontsize=10)
    ax_b.set_ylabel("MN9 Motor Readout Rate (mean +/- std Hz)", fontsize=10)
    ax_b.set_xticks(x)
    ax_b.set_xticklabels(levels, fontsize=9.5)
    ax_b.set_ylim(0, 125)
    ax_b.grid(True, alpha=0.3)
    ax_b.legend(loc="upper right", fontsize=8.2, framealpha=0.9)

    fig.tight_layout(rect=[0, 0.03, 1, 0.95])
    out_path = os.path.join(FIG_DIR, "stroke_lesion_repair_final.png")
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    print("Saved", out_path)


def build_dan_v2_figure():
    df_c = pd.read_csv(os.path.join(ROOT, "results", "disease_like", "dan_v2_curves.csv"))
    df_r = pd.read_csv(os.path.join(ROOT, "results", "disease_like", "dan_v2_repair.csv"))
    healthy_dan_hz = float(df_c[(df_c["cluster"] == "all_dan") & (df_c["fraction_removed"] == 0.0)]["rate_mean"].iloc[0])
    target_80_hz = 0.80 * healthy_dan_hz

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=300)
    ax_a = axes[0]
    for c_key, c_lbl, col, fmt in [
        ("all_dan", "All DAN (N=353)", "#1f77b4", "-o"),
        ("PAM", "PAM (N=307)", "#ff7f0e", "-s"),
        ("PPL1", "PPL1 (N=16)", "#d62728", "-^"),
        ("active_random_control", "Active Non-DAN Control (N=353)", "#7f7f7f", "--d"),
    ]:
        sub = df_c[df_c["cluster"] == c_key].sort_values("fraction_removed")
        ax_a.errorbar(sub["fraction_removed"] * 100, sub["rate_mean"], yerr=sub["rate_std"],
                      fmt=fmt, color=col, label=c_lbl, lw=1.8, capsize=3, markersize=4.5)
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
    for i, (c_key, c_lbl, c_col) in enumerate([
        ("damaged_baseline", "Damaged Baseline", "#d62728"),
        ("defender_repair_b40", "Defender (b=40)", "#2ca02c"),
        ("random_search_b40", "Random Search (b=40)", "#ff7f0e"),
        ("random_single_neuron", "Random Single Active", "#1f77b4"),
        ("shuffled_brain", "Shuffled Connectome", "#7f7f7f"),
    ]):
        means, stds = [], []
        for lv in level_keys:
            row = df_r[(df_r["removal_level"] == lv) & (df_r["condition"] == c_key)].iloc[0]
            means.append(float(row["rate_mean"]))
            stds.append(float(row["rate_std"]))
        pos_x = x + (i - 2.0) * width
        plot_means = [90.0 if m > 92.0 else m for m in means]
        is_clipped = [m if m > 92.0 else None for m in means]
        rects = ax_b.bar(pos_x, plot_means, width, yerr=[0 if c else s for c, s in zip(is_clipped, stds)],
                         label=c_lbl, color=c_col, alpha=0.88, capsize=2.5,
                         hatch="//" if c_key == "shuffled_brain" else None)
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
    out_path = os.path.join(FIG_DIR, "dan_v2_final.png")
    fig.savefig(out_path, bbox_inches="tight", dpi=300)
    plt.close(fig)
    print("Saved", out_path)


if __name__ == "__main__":
    build_architecture_diagram()
    build_shiu_scatter()
    build_brain_renders()
    build_stroke_figure()
    build_dan_v2_figure()

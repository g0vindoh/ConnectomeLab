"""
scratch/fix_dan_v2_plot.py — Clean, Publication-Quality Regeneration of dan_v2.png
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "results", "disease_like")
csv_curves_path = os.path.join(OUT_DIR, "dan_v2_curves.csv")
csv_repair_path = os.path.join(OUT_DIR, "dan_v2_repair.csv")
plot_path = os.path.join(OUT_DIR, "dan_v2.png")

df_curves = pd.read_csv(csv_curves_path)
df_repair = pd.read_csv(csv_repair_path)

healthy_dan_hz = 63.67
target_80_hz   = 50.93

fig, axes = plt.subplots(1, 2, figsize=(15, 6.8))
fig.suptitle(
    "Parkinson's-Inspired Dopaminergic-Type Neuron Loss (Circuit Level) & Repair Benchmark\n"
    "(Circuit perturbation analysis; no dopamine chemistry, no receptors, no doses, no recovery over time)",
    fontsize=12, fontweight="bold", y=0.97
)

# -------------------------------------------------------------
# Panel A: Graded removal curves per cluster
# -------------------------------------------------------------
ax_a = axes[0]
cluster_styles = {
    "all_dan":               {"color": "#d62728", "fmt": "o-",  "lw": 2.2, "label": "All Dopaminergic Combined (353)"},
    "PAM":                   {"color": "#ff7f0e", "fmt": "s--", "lw": 1.8, "label": "PAM Cluster Only (307)"},
    "PPL1":                  {"color": "#9467bd", "fmt": "^-.", "lw": 2.0, "label": "PPL1 Cluster (16, Feany & Bender 2000)"},
    "PPM":                   {"color": "#8c564b", "fmt": "d:",  "lw": 1.6, "label": "PPM Cluster (16, PPM1/2)"},
    "active_random_control": {"color": "#1f77b4", "fmt": "x-",  "lw": 2.0, "label": "Active Bystander Control (Matched N)"}
}

for c_name, style in cluster_styles.items():
    sub = df_curves[df_curves["cluster"] == c_name].sort_values("fraction_removed")
    if sub.empty:
        continue
    xs = sub["fraction_removed"] * 100
    ys = sub["rate_mean"]
    yerrs = sub["rate_std"]
    ax_a.errorbar(xs, ys, yerr=yerrs, fmt=style["fmt"], color=style["color"],
                  lw=style["lw"], capsize=3.5, label=style["label"])

ax_a.axhline(healthy_dan_hz, color="#2ca02c", linestyle=":", lw=1.6, label=f"Healthy Baseline ({healthy_dan_hz:.1f} Hz)")
ax_a.axhline(target_80_hz, color="#d62728", linestyle="--", lw=1.6, label=f"Pass Bar (80% = {target_80_hz:.1f} Hz)")

ax_a.set_title("Panel A: Cluster-Specific Vulnerability vs Random Control\nReadout Rate vs % Neurons Removed", fontsize=11, fontweight="bold", pad=12)
ax_a.set_xlabel("% Neurons Removed from Cluster", fontsize=10.5)
ax_a.set_ylabel("Mean Top-50 Readout Firing Rate (Hz)", fontsize=10.5)
ax_a.set_xticks(range(0, 101, 10))
ax_a.set_ylim(-3, 145)
ax_a.grid(True, alpha=0.3)
ax_a.legend(loc="upper right", fontsize=8.0, framealpha=0.92)

# -------------------------------------------------------------
# Panel B: Repair Benchmark Success Comparison
# -------------------------------------------------------------
ax_b = axes[1]
levels = ["20% Removal\n(N=71)", "30% Removal\n(N=106)", "50% Removal\n(N=176)"]
level_keys = ["20.0%_removal", "30.0%_removal", "50.0%_removal"]
x = np.arange(len(levels))
width = 0.16

cond_order  = ["damaged_baseline", "defender_repair_b40", "random_search_b40", "random_single_neuron", "shuffled_brain"]
cond_labels = ["Damaged Baseline", "Defender (b=40)", "Random Search (b=40)", "Random Single Active", "Shuffled Connectome"]
cond_colors = ["#d62728", "#2ca02c", "#ff7f0e", "#1f77b4", "#7f7f7f"]

for i, (c_key, c_lbl, c_col) in enumerate(zip(cond_order, cond_labels, cond_colors)):
    means = []
    stds  = []
    succs = []
    for lk in level_keys:
        row = df_repair[(df_repair["removal_level"] == lk) & (df_repair["condition"] == c_key)]
        if not row.empty:
            means.append(row["rate_mean"].values[0])
            stds.append(row["rate_std"].values[0])
            succs.append(row["success_rate"].values[0] * 100)
        else:
            means.append(0.0)
            stds.append(0.0)
            succs.append(0.0)

    pos_x = x + (i - 2.0) * width

    plot_means = []
    is_clipped = []
    for m in means:
        if m > 92.0:
            plot_means.append(90.0)
            is_clipped.append(m)
        else:
            plot_means.append(m)
            is_clipped.append(None)

    rects = ax_b.bar(pos_x, plot_means, width, yerr=[0 if c else s for c, s in zip(is_clipped, stds)],
                     label=c_lbl, color=c_col, alpha=0.88, capsize=2.5,
                     hatch="//" if c_key == "shuffled_brain" else None)

    for rect, m_val, clip_val, succ_val in zip(rects, means, is_clipped, succs):
        h = rect.get_height()
        if clip_val is not None:
            ax_b.text(
                rect.get_x() + rect.get_width() / 2.0, h + 2.0,
                f"{clip_val:.1f}Hz*\n({succ_val:.0f}%)", ha="center", va="bottom",
                fontsize=6.8, fontweight="bold", color="#8b0000"
            )
        elif m_val > 0.5:
            # Clear text label: rate and success rate with slight angle to prevent collision
            ax_b.text(
                rect.get_x() + rect.get_width() / 2.0, h + 1.2,
                f"{m_val:.1f}Hz\n({succ_val:.0f}%)", ha="center", va="bottom",
                fontsize=6.5, fontweight="bold", rotation=30
            )
        else:
            ax_b.text(
                rect.get_x() + rect.get_width() / 2.0, 1.2,
                "0Hz\n(0%)", ha="center", va="bottom",
                fontsize=6.2, fontweight="bold", color="#555555"
            )

ax_b.axhline(target_80_hz, color="#d62728", linestyle="--", lw=1.6, label=f"Pass Bar (80% = {target_80_hz:.1f} Hz)")
ax_b.set_title("Panel B: Algorithmic Repair Benchmark (20 Fresh Seeds)\nReadout Rate (Hz) & Success Rate (%)", fontsize=11, fontweight="bold", pad=12)
ax_b.set_xlabel("DAN Loss Severity Level", fontsize=10.5)
ax_b.set_ylabel("Readout Rate (mean +/- std Hz)", fontsize=10.5)
ax_b.set_xticks(x)
ax_b.set_xticklabels(levels, fontsize=9.5)
ax_b.set_ylim(0, 115)
ax_b.grid(True, alpha=0.3)
ax_b.legend(loc="upper right", fontsize=8.0, framealpha=0.92)

# Footnote for runaway null
ax_b.text(0.98, 0.62, "*Shuffled brain yields uncalibrated\nrunaway firing (145.5 Hz, 10% pass)",
          transform=ax_b.transAxes, fontsize=7.2, ha="right", va="top",
          bbox=dict(boxstyle="round,pad=0.3", facecolor="#f8f8f8", edgecolor="#cccccc", alpha=0.85))

plt.subplots_adjust(top=0.81, bottom=0.12, left=0.07, right=0.96, wspace=0.22)
fig.savefig(plot_path, dpi=200)
plt.close(fig)
print(f"Clean plot successfully regenerated and saved -> {plot_path}")

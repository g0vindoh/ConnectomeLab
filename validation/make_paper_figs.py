r"""
make_figs_v2_copy.py — Fixed fig2.png, fig4.png, and fig5.png saved into
C:\Users\hp\Desktop\ConnectomeLab_figs_v2\ at the exact same resolutions.
Does not modify any original file.
"""

import os
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = r"C:\Users\hp\Desktop\ConnectomeLab_figs_v2"
os.makedirs(OUT_DIR, exist_ok=True)

MN9_ID = 720575940660219265
SUGAR_IDS = [
    720575940605481744, 720575940608552684, 720575940613242023, 720575940614486518,
    720575940617302450, 720575940620900446, 720575940623267598, 720575940623910606,
    720575940625078519, 720575940625686034, 720575940627764027, 720575940629737965,
    720575940632296172, 720575940634621021, 720575940635449272, 720575940637841571,
    720575940638129668, 720575940638580172, 720575940639198653, 720575940639332736,
    720575940640649691,
]


def make_fig2():
    df_shiu = pd.read_csv(os.path.join(ROOT, "results", "validation", "shiu_rates.csv"))
    df_my = pd.read_csv(os.path.join(ROOT, "results", "validation", "my_rates.csv"))
    merged = pd.merge(
        df_shiu[["flywire_id", "mean_rate"]].rename(columns={"mean_rate": "rate_shiu"}),
        df_my[["flywire_id", "mean_rate"]].rename(columns={"mean_rate": "rate_my"}),
        on="flywire_id", how="outer"
    ).fillna(0.0)
    merged = merged[(merged["rate_shiu"] > 0) | (merged["rate_my"] > 0)].copy()

    # Use behaviours.py SUGAR_IDS if available for exact N=20 match
    try:
        import sys
        sys.path.insert(0, os.path.join(ROOT, "neuroredteam"))
        from behaviours import SUGAR_IDS as BEH_SUGAR
        sugar_set = set(BEH_SUGAR)
    except Exception:
        sugar_set = set(SUGAR_IDS)

    merged_down = merged[~merged["flywire_id"].isin(sugar_set)].copy()
    rho_u, _ = spearmanr(merged["rate_shiu"], merged["rate_my"])
    r_log_u, _ = pearsonr(np.log10(merged["rate_shiu"] + 1), np.log10(merged["rate_my"] + 1))
    rho_d, _ = spearmanr(merged_down["rate_shiu"], merged_down["rate_my"])
    r_log_d, _ = pearsonr(np.log10(merged_down["rate_shiu"] + 1), np.log10(merged_down["rate_my"] + 1))

    mn9_shiu = float(merged.loc[merged["flywire_id"] == MN9_ID, "rate_shiu"].iloc[0])
    mn9_my = float(merged.loc[merged["flywire_id"] == MN9_ID, "rate_my"].iloc[0])

    fig, ax = plt.subplots(figsize=(8.5, 7.5), dpi=300)
    ax.scatter(merged["rate_shiu"], merged["rate_my"], alpha=0.50, color="#2b5c8f", edgecolors="none", s=36, label=f"All Neurons (N = {len(merged)})", zorder=3)
    sugar_rows = merged[merged["flywire_id"].isin(sugar_set)]
    ax.scatter(sugar_rows["rate_shiu"], sugar_rows["rate_my"], color="#f39c12", edgecolors="#b7791f", s=60, marker="^", label=f"Sugar Stimulus GRNs (N={len(sugar_rows)})", zorder=4)
    ax.scatter([mn9_shiu], [mn9_my], color="#d9381e", edgecolors="black", s=140, linewidths=1.8, label=f"MN9 Readout ({mn9_shiu:.1f} vs {mn9_my:.1f} Hz)", zorder=5)

    # Move MN9 annotation up-left so it is never clipped by the inset
    ax.annotate(
        "MN9 (Proboscis Motor)",
        xy=(mn9_shiu, mn9_my),
        xytext=(mn9_shiu - 44, mn9_my + 16),
        fontweight="bold", fontsize=9.5, color="#900c3f",
        arrowprops=dict(arrowstyle="->", color="#900c3f", lw=1.2)
    )

    max_val = max(merged["rate_shiu"].max(), merged["rate_my"].max()) * 1.08
    ax.plot([0, max_val], [0, max_val], linestyle="--", color="#7f8c8d", lw=1.5, label="y = x (Perfect Match)", zorder=2)
    ax.set_xlim(-2, max_val); ax.set_ylim(-2, max_val)
    ax.set_xlabel("Shiu et al. (Nature 2024) Brian2 Rate (Hz)", fontsize=11, fontweight="medium")
    ax.set_ylabel("ConnectomeLab Simulator Rate (Hz)", fontsize=11, fontweight="medium")
    ax.set_title(
        f"Feeding Circuit Response (100 Hz Sugar Drive)\n"
        f"Full Circuit: Spearman $\\rho = {rho_u:.3f}$, log-Pearson $r = {r_log_u:.3f}$\n"
        f"Downstream Only: Spearman $\\rho = {rho_d:.3f}$, log-Pearson $r = {r_log_d:.3f}$",
        fontsize=11.5, fontweight="bold", pad=12
    )
    ax.grid(True, linestyle=":", alpha=0.6, color="#bdc3c7")
    ax.legend(loc="upper left", frameon=True, framealpha=0.92, facecolor="#fdfefe", edgecolor="#d5dbdb", fontsize=8.5)

    # Inset shifted lower-right so its title clears sugar-GRN markers, with non-overlapping ticks
    ax_inset = ax.inset_axes([0.56, 0.08, 0.40, 0.36])
    ax_inset.scatter(merged_down["rate_shiu"], merged_down["rate_my"], alpha=0.55, color="#1b7837", edgecolors="none", s=22, zorder=3)
    ax_inset.scatter([mn9_shiu], [mn9_my], color="#d9381e", edgecolors="black", s=65, linewidths=1.2, zorder=5)
    max_d = max(merged_down["rate_shiu"].max(), merged_down["rate_my"].max()) * 1.08
    ax_inset.plot([0, max_d], [0, max_d], linestyle="--", color="#7f8c8d", lw=1.1, zorder=2)
    ax_inset.set_xlim(-2, max_d); ax_inset.set_ylim(-2, max_d)
    ax_inset.set_xticks([0, 40, 80, 120, 160])
    ax_inset.set_yticks([0, 40, 80, 120, 160])
    ax_inset.tick_params(labelsize=7.5)
    ax_inset.grid(True, linestyle=":", alpha=0.5)
    ax_inset.set_title(
        f"Downstream Only (Excl. Stimuli)\nN={len(merged_down)} | $\\rho={rho_d:.3f}$ | $r_{{log}}={r_log_d:.3f}$",
        fontsize=8.0, fontweight="bold", pad=4
    )

    plt.savefig(os.path.join(OUT_DIR, "fig2.png"), dpi=300)
    plt.close()


def make_fig4():
    df2 = pd.read_csv(os.path.join(ROOT, "results", "final_v4", "tier2_diffuse_dan_stats_v4.csv"))
    df2_b = df2[(df2["stage"] == "setB") & (df2["family"].str.contains("_vs_none_"))]
    arms_order = ["none", "random_pool", "Active-Ctrl", "global_g_star", "cluster_g_c", "router", "Target_bias", "Surv_inject", "scrambled_wiring"]
    short_lbl = ["None", "Rand", "Act-C", "g*", "g_c", "FB", "TBias", "Inj", "Scram"]

    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.7), dpi=300, sharey=True)
    for ax, dmg, ttl in zip(axes, ["all_dan_30", "all_dan_50"], ["Diffuse DAN 30% (Set B, n=20)", "Diffuse DAN 50% (Set B, n=20)"]):
        sub = df2_b[df2_b["damage"] == dmg]
        none_row = sub.iloc[0]
        means, sds, passes = [], [], []
        for a in arms_order:
            if a == "none":
                means.append(none_row["b_mean_hz"]); sds.append(none_row["b_sd_hz"]); passes.append(int(none_row["b_pass_k"]))
            else:
                r = sub[sub["arm_a"] == a].iloc[0]
                means.append(r["a_mean_hz"]); sds.append(r["a_sd_hz"]); passes.append(int(r["a_pass_k"]))
        x = np.arange(len(arms_order))
        bar_clrs = ["#7f7f7f", "#8c8c8c", "#8c8c8c", "#4c72b0", "#4c72b0", "#2ca02c", "#e6ab02", "#e6ab02", "#d62728"]
        ax.axhspan(0.8 * 63.58, 1.3 * 63.58, color="#2ca02c", alpha=0.14)
        ax.axhline(63.58, ls=":", color="k", lw=0.9)
        ax.bar(x, means, yerr=sds, capsize=2, color=bar_clrs, edgecolor="k", lw=0.5, error_kw={"lw": 0.8})
        for xi, m, sd, p in zip(x, means, sds, passes):
            ax.text(xi, m + sd + 5, f"{p}/20", ha="center", va="bottom", fontsize=6.2, rotation=90)
        ax.set_xticks(x); ax.set_xticklabels(short_lbl, fontsize=7, rotation=35, ha="right")
        ax.set_title(ttl, fontsize=8.5)
        ax.set_ylim(0, 275)
    axes[0].set_ylabel("Top-50 target rate (Hz)", fontsize=8.5)
    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "fig4.png"), dpi=300)
    plt.close()


def make_fig5():
    df3 = pd.read_csv(os.path.join(ROOT, "results", "final_v4", "tier2_ppl1_v3_headline_stats_v4.csv"))
    df3_b = df3[df3["stage"] == "setB"]
    st = pd.read_csv(os.path.join(ROOT, "results", "defender_pp", "strata_pct_v3b.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 2.7), dpi=300)
    dmgs = ["PPL1_50", "PPL1_75", "PPL1_100"]
    x = np.arange(3); w = 0.34
    none_pct = [100.0 * df3_b[df3_b["damage"] == d].iloc[0]["b_mean_hz"] / 36.04 for d in dmgs]
    rout_pct = [100.0 * df3_b[df3_b["damage"] == d].iloc[0]["a_mean_hz"] / 36.04 for d in dmgs]
    ax1.bar(x - w / 2, none_pct, w, label="No repair", color="#7f7f7f", edgecolor="k", lw=0.5)
    ax1.bar(x + w / 2, rout_pct, w, label="Router", color="#2ca02c", edgecolor="k", lw=0.5)
    ax1.axhline(80, ls="--", color="k", lw=0.9, label="80% pass")
    ax1.axhline(130, ls=":", color="r", lw=0.9, label="130% cap")
    ax1.set_xticks(x); ax1.set_xticklabels(["50%", "75%", "100%"], fontsize=8)
    ax1.set_xlabel("PPL1 loss (Set B, n=20)", fontsize=8)
    ax1.set_ylabel("% of healthy readout", fontsize=8)
    ax1.set_ylim(0, 158)
    ax1.legend(fontsize=6.5, loc="upper center", ncol=2, frameon=True)

    # Right: plot actual ROUTER at every loss level (50%: feedback_gain; 75%/100%: feedback_gain+Target_bias)
    w2 = 0.13
    s_clrs = {"A": "#d62728", "B": "#1f77b4", "C": "#ff7f0e"}
    expected_A_none = [0.0, 0.0, 0.0]
    expected_A_rout = [0.0, 56.4, 82.6]
    expected_B_rout = [69.8, 75.2, 86.4]
    expected_C_rout = [128.8, 119.0, 107.7]

    asserted_rows = []
    for di, d in enumerate(dmgs):
        r_arm = "feedback_gain" if d == "PPL1_50" else "feedback_gain+Target_bias"
        rn = st[(st["damage"] == d) & (st["arm"] == "none")].iloc[0]
        rr = st[(st["damage"] == d) & (st["arm"] == r_arm)].iloc[0]
        assert abs(rn["pct_A"] - expected_A_none[di]) < 0.15, f"Mismatch A none at {d}: {rn['pct_A']}"
        assert abs(rr["pct_A"] - expected_A_rout[di]) < 0.15, f"Mismatch A rout at {d}: {rr['pct_A']}"
        assert abs(rr["pct_B"] - expected_B_rout[di]) < 0.15, f"Mismatch B rout at {d}: {rr['pct_B']}"
        assert abs(rr["pct_C"] - expected_C_rout[di]) < 0.15, f"Mismatch C rout at {d}: {rr['pct_C']}"
        asserted_rows.append(f"{d} ({r_arm}): A_none={rn['pct_A']:.1f}%, A_rout={rr['pct_A']:.1f}%, B_rout={rr['pct_B']:.1f}%, C_rout={rr['pct_C']:.1f}%")
        for si, s in enumerate(["A", "B", "C"]):
            xp = di + (si - 1) * 0.28
            ax2.bar(xp - w2 / 2, rn[f"pct_{s}"], w2, color=s_clrs[s], alpha=0.45, hatch="///", edgecolor="k", lw=0.4)
            ax2.bar(xp + w2 / 2, rr[f"pct_{s}"], w2, color=s_clrs[s], edgecolor="k", lw=0.4, label=f"Stratum {s}" if di == 0 else None)
            if d == "PPL1_50" and s == "A":
                ax2.text(xp + w2 / 2, 3.0, "0%", ha="center", va="bottom", fontsize=6.5, fontweight="bold", color="#d62728")
    ax2.axhline(100, ls=":", color="gray", lw=0.8)
    ax2.set_xticks(x); ax2.set_xticklabels(["50%", "75%", "100%"], fontsize=8)
    ax2.set_xlabel("PPL1 loss (hatched = no repair, solid = router)", fontsize=7.2)
    ax2.set_ylabel("% of stratum healthy", fontsize=8)
    ax2.set_ylim(0, 162)
    ax2.legend(fontsize=6.5, loc="upper center", ncol=3, frameon=True)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "fig5.png"), dpi=300)
    plt.close()
    for line in asserted_rows:
        print("ASSERTED:", line)


if __name__ == "__main__":
    make_fig2()
    make_fig4()
    make_fig5()
    from PIL import Image
    for fn in ["fig2.png", "fig4.png", "fig5.png"]:
        with Image.open(os.path.join(OUT_DIR, fn)) as im:
            print(f"{fn}: {im.size[0]}x{im.size[1]} px")

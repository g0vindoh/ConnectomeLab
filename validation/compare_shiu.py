"""
Compare NeuroRedTeam simulator against original Shiu et al. (Nature 2024) Brian2 model.

Loads:
  - results/validation/shiu_rates.csv
  - results/validation/my_rates.csv

Computes:
  - Full circuit metrics (Spearman rho, log-Pearson r, Top-50 overlap)
  - Downstream circuit metrics (excluding the 20 stimulated SUGAR_IDS neurons)
  - MN9 comparison
  - Largest disagreements (rate & rank)

Generates:
  - results/validation/shiu_vs_my_simulator.png (with second smaller downstream scatter inset)
  - results/validation/comparison_summary.json
"""
import os
import sys
import json
import argparse
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "neuroredteam"))

try:
    from behaviours import MN9_ID, SUGAR_IDS
except ImportError:
    MN9_ID = 720575940660219265
    SUGAR_IDS = [
        720575940605481744, 720575940608552684, 720575940613242023, 720575940614486518,
        720575940617302450, 720575940620900446, 720575940623267598, 720575940623910606,
        720575940625078519, 720575940625686034, 720575940627764027, 720575940629737965,
        720575940632296172, 720575940634621021, 720575940635449272, 720575940637841571,
        720575940639912752, 720575940643750519, 720575940646294711, 720575940647185012
    ]


def compare_models(shiu_csv=None, my_csv=None, out_plot=None, out_json=None):
    shiu_csv = shiu_csv or os.path.join(ROOT, "results", "validation", "shiu_rates.csv")
    my_csv = my_csv or os.path.join(ROOT, "results", "validation", "my_rates.csv")
    out_plot = out_plot or os.path.join(ROOT, "results", "validation", "shiu_vs_my_simulator.png")
    out_json = out_json or os.path.join(ROOT, "results", "validation", "comparison_summary.json")

    os.makedirs(os.path.dirname(out_plot), exist_ok=True)

    if not os.path.exists(shiu_csv):
        raise FileNotFoundError(f"Shiu rates CSV not found: {shiu_csv}")
    if not os.path.exists(my_csv):
        raise FileNotFoundError(f"My rates CSV not found: {my_csv}")

    df_shiu = pd.read_csv(shiu_csv)
    df_my = pd.read_csv(my_csv)

    print("=" * 80)
    print("NEUROREDTEAM vs. SHIU ET AL. (NATURE 2024) VALIDATION COMPARISON")
    print("=" * 80)
    print(f"Shiu model active neurons: {len(df_shiu):,}")
    print(f"My simulator active neurons: {len(df_my):,}")

    # Merge on flywire_id
    # Outer join to capture all neurons active in either model
    merged_outer = pd.merge(
        df_shiu[["flywire_id", "mean_rate", "std"]].rename(
            columns={"mean_rate": "rate_shiu", "std": "std_shiu"}
        ),
        df_my[["flywire_id", "mean_rate", "std"]].rename(
            columns={"mean_rate": "rate_my", "std": "std_my"}
        ),
        on="flywire_id",
        how="outer"
    ).fillna(0.0)

    # Inner join for co-active neurons
    merged_inner = pd.merge(
        df_shiu[["flywire_id", "mean_rate", "std"]].rename(
            columns={"mean_rate": "rate_shiu", "std": "std_shiu"}
        ),
        df_my[["flywire_id", "mean_rate", "std"]].rename(
            columns={"mean_rate": "rate_my", "std": "std_my"}
        ),
        on="flywire_id",
        how="inner"
    )

    total_union = len(merged_outer)
    total_coactive = len(merged_inner)
    print(f"Total union of active neurons: {total_union:,}")
    print(f"Co-active neurons (fired in both): {total_coactive:,}")

    # =========================================================================
    # 1. FULL CIRCUIT METRICS (INCLUDING STIMULATED SUGAR NEURONS)
    # =========================================================================
    rates_shiu_u = merged_outer["rate_shiu"].values
    rates_my_u = merged_outer["rate_my"].values
    spearman_u, sp_p_u = stats.spearmanr(rates_shiu_u, rates_my_u)
    pearson_log_u, pl_p_u = stats.pearsonr(np.log1p(rates_shiu_u), np.log1p(rates_my_u))

    rates_shiu_i = merged_inner["rate_shiu"].values
    rates_my_i = merged_inner["rate_my"].values
    spearman_i, sp_p_i = stats.spearmanr(rates_shiu_i, rates_my_i)
    pearson_log_i, pl_p_i = stats.pearsonr(np.log1p(rates_shiu_i), np.log1p(rates_my_i))

    top50_shiu = set(df_shiu.sort_values("mean_rate", ascending=False).head(50)["flywire_id"])
    top50_my = set(df_my.sort_values("mean_rate", ascending=False).head(50)["flywire_id"])
    overlap_top50 = top50_shiu.intersection(top50_my)
    jaccard_top50 = len(overlap_top50) / len(top50_shiu.union(top50_my))
    overlap_fraction = len(overlap_top50) / 50.0

    print(f"\n--- [A] FULL CIRCUIT METRICS (N = {total_union}) ---")
    print(f"Union:")
    print(f"  Spearman rank correlation:  rho = {spearman_u:.4f} (p = {sp_p_u:.2e})")
    print(f"  Pearson on log(1 + rate):   r   = {pearson_log_u:.4f} (p = {pl_p_u:.2e})")
    print(f"Co-active (N = {total_coactive}):")
    print(f"  Spearman rank correlation:  rho = {spearman_i:.4f} (p = {sp_p_i:.2e})")
    print(f"  Pearson on log(1 + rate):   r   = {pearson_log_i:.4f} (p = {pl_p_i:.2e})")
    print(f"Top-50 overlap:               {len(overlap_top50)} / 50 ({overlap_fraction*100:.1f}%), Jaccard = {jaccard_top50:.4f}")

    # =========================================================================
    # 2. DOWNSTREAM CIRCUIT ONLY (EXCLUDING 20 STIMULATED SUGAR NEURONS)
    # =========================================================================
    merged_outer_down = merged_outer[~merged_outer["flywire_id"].isin(SUGAR_IDS)].copy()
    merged_inner_down = merged_inner[~merged_inner["flywire_id"].isin(SUGAR_IDS)].copy()

    n_down_u = len(merged_outer_down)
    n_down_i = len(merged_inner_down)

    rates_shiu_down_u = merged_outer_down["rate_shiu"].values
    rates_my_down_u = merged_outer_down["rate_my"].values
    spearman_down_u, sp_p_down_u = stats.spearmanr(rates_shiu_down_u, rates_my_down_u)
    pearson_log_down_u, pl_p_down_u = stats.pearsonr(np.log1p(rates_shiu_down_u), np.log1p(rates_my_down_u))

    rates_shiu_down_i = merged_inner_down["rate_shiu"].values
    rates_my_down_i = merged_inner_down["rate_my"].values
    spearman_down_i, sp_p_down_i = stats.spearmanr(rates_shiu_down_i, rates_my_down_i)
    pearson_log_down_i, pl_p_down_i = stats.pearsonr(np.log1p(rates_shiu_down_i), np.log1p(rates_my_down_i))

    # Top-50 downstream only
    df_shiu_down = df_shiu[~df_shiu["flywire_id"].isin(SUGAR_IDS)].sort_values("mean_rate", ascending=False)
    df_my_down = df_my[~df_my["flywire_id"].isin(SUGAR_IDS)].sort_values("mean_rate", ascending=False)
    top50_shiu_down = set(df_shiu_down.head(50)["flywire_id"])
    top50_my_down = set(df_my_down.head(50)["flywire_id"])
    overlap_top50_down = top50_shiu_down.intersection(top50_my_down)
    jaccard_top50_down = len(overlap_top50_down) / len(top50_shiu_down.union(top50_my_down))
    overlap_fraction_down = len(overlap_top50_down) / 50.0

    print(f"\n--- [B] DOWNSTREAM CIRCUIT ONLY (EXCLUDING {len(SUGAR_IDS)} SUGAR INPUTS) ---")
    print(f"Union (N = {n_down_u}):")
    print(f"  Spearman rank correlation:  rho = {spearman_down_u:.4f} (p = {sp_p_down_u:.2e})")
    print(f"  Pearson on log(1 + rate):   r   = {pearson_log_down_u:.4f} (p = {pl_p_down_u:.2e})")
    print(f"Co-active (N = {n_down_i}):")
    print(f"  Spearman rank correlation:  rho = {spearman_down_i:.4f} (p = {sp_p_down_i:.2e})")
    print(f"  Pearson on log(1 + rate):   r   = {pearson_log_down_i:.4f} (p = {pl_p_down_i:.2e})")
    print(f"Top-50 Downstream Overlap:    {len(overlap_top50_down)} / 50 ({overlap_fraction_down*100:.1f}%), Jaccard = {jaccard_top50_down:.4f}")

    # =========================================================================
    # 3. COMMAND READOUT (MN9)
    # =========================================================================
    mn9_shiu_row = df_shiu[df_shiu["flywire_id"] == MN9_ID]
    mn9_my_row = df_my[df_my["flywire_id"] == MN9_ID]

    mn9_shiu_rate = mn9_shiu_row.iloc[0]["mean_rate"] if not mn9_shiu_row.empty else 0.0
    mn9_shiu_std = mn9_shiu_row.iloc[0]["std"] if not mn9_shiu_row.empty else 0.0
    mn9_my_rate = mn9_my_row.iloc[0]["mean_rate"] if not mn9_my_row.empty else 0.0
    mn9_my_std = mn9_my_row.iloc[0]["std"] if not mn9_my_row.empty else 0.0

    df_shiu_sorted = df_shiu.sort_values("mean_rate", ascending=False).reset_index(drop=True)
    df_my_sorted = df_my.sort_values("mean_rate", ascending=False).reset_index(drop=True)
    mn9_shiu_rank = (df_shiu_sorted["flywire_id"] == MN9_ID).idxmax() + 1 if (df_shiu_sorted["flywire_id"] == MN9_ID).any() else None
    mn9_my_rank = (df_my_sorted["flywire_id"] == MN9_ID).idxmax() + 1 if (df_my_sorted["flywire_id"] == MN9_ID).any() else None

    # Downstream ranks
    df_shiu_down_sorted = df_shiu_down.reset_index(drop=True)
    df_my_down_sorted = df_my_down.reset_index(drop=True)
    mn9_shiu_rank_down = (df_shiu_down_sorted["flywire_id"] == MN9_ID).idxmax() + 1 if (df_shiu_down_sorted["flywire_id"] == MN9_ID).any() else None
    mn9_my_rank_down = (df_my_down_sorted["flywire_id"] == MN9_ID).idxmax() + 1 if (df_my_down_sorted["flywire_id"] == MN9_ID).any() else None

    print(f"\n--- COMMAND READOUT (MN9: {MN9_ID}) ---")
    print(f"  Shiu et al. (Nature 2024):  {mn9_shiu_rate:.1f} +/- {mn9_shiu_std:.1f} Hz (Full Rank #{mn9_shiu_rank}, Downstream Rank #{mn9_shiu_rank_down})")
    print(f"  NeuroRedTeam Simulator:     {mn9_my_rate:.1f} +/- {mn9_my_std:.1f} Hz (Full Rank #{mn9_my_rank}, Downstream Rank #{mn9_my_rank_down})")

    # =========================================================================
    # 4. LARGEST DISAGREEMENTS
    # =========================================================================
    merged_outer["rate_diff"] = merged_outer["rate_my"] - merged_outer["rate_shiu"]
    merged_outer["abs_diff"] = np.abs(merged_outer["rate_diff"])

    top_higher_shiu = merged_outer.sort_values("rate_diff", ascending=True).head(10)
    top_higher_my = merged_outer.sort_values("rate_diff", ascending=False).head(10)

    print(f"\n--- TOP 10 LARGEST DISAGREEMENTS: HIGHER IN SHIU ---")
    for idx, r in top_higher_shiu.iterrows():
        is_stim = " [SUGAR GRN]" if r["flywire_id"] in SUGAR_IDS else ""
        print(f"  Neuron {int(r['flywire_id'])}{is_stim}: Shiu = {r['rate_shiu']:.1f} Hz, My = {r['rate_my']:.1f} Hz (Diff = {r['rate_diff']:.1f} Hz)")

    print(f"\n--- TOP 10 LARGEST DISAGREEMENTS: HIGHER IN MY SIMULATOR ---")
    for idx, r in top_higher_my.iterrows():
        is_stim = " [SUGAR GRN]" if r["flywire_id"] in SUGAR_IDS else ""
        print(f"  Neuron {int(r['flywire_id'])}{is_stim}: Shiu = {r['rate_shiu']:.1f} Hz, My = {r['rate_my']:.1f} Hz (Diff = {r['rate_diff']:+.1f} Hz)")

    # =========================================================================
    # 5. DUAL SCATTER PLOT (MAIN: ALL NEURONS; INSET: DOWNSTREAM ONLY)
    # =========================================================================
    fig, ax = plt.subplots(figsize=(8.5, 7.5), dpi=300)

    # Main plot: All neurons
    ax.scatter(
        merged_outer["rate_shiu"],
        merged_outer["rate_my"],
        alpha=0.50,
        color="#2b5c8f",
        edgecolors="none",
        s=36,
        label=f"All Neurons (N = {len(merged_outer)})",
        zorder=3
    )

    # Highlight Sugar Stimulus neurons
    sugar_rows = merged_outer[merged_outer["flywire_id"].isin(SUGAR_IDS)]
    if not sugar_rows.empty:
        ax.scatter(
            sugar_rows["rate_shiu"],
            sugar_rows["rate_my"],
            color="#f39c12",
            edgecolors="#b7791f",
            s=60,
            marker="^",
            label=f"Sugar Stimulus GRNs (N={len(sugar_rows)})",
            zorder=4
        )

    # Highlight MN9
    ax.scatter(
        [mn9_shiu_rate],
        [mn9_my_rate],
        color="#d9381e",
        edgecolors="black",
        s=140,
        linewidths=1.8,
        label=f"MN9 Readout ({mn9_shiu_rate:.1f} vs {mn9_my_rate:.1f} Hz)",
        zorder=5
    )
    ax.annotate(
        "MN9 (Proboscis Motor)",
        xy=(mn9_shiu_rate, mn9_my_rate),
        xytext=(mn9_shiu_rate + 4, mn9_my_rate - 6),
        fontweight="bold",
        fontsize=9.5,
        color="#900c3f",
        arrowprops=dict(arrowstyle="->", color="#900c3f", lw=1.2)
    )

    # Diagonal y = x line
    max_val = max(merged_outer["rate_shiu"].max(), merged_outer["rate_my"].max()) * 1.08
    ax.plot([0, max_val], [0, max_val], linestyle="--", color="#7f8c8d", lw=1.5, label="y = x (Perfect Match)", zorder=2)

    ax.set_xlim(-2, max_val)
    ax.set_ylim(-2, max_val)
    ax.set_xlabel("Shiu et al. (Nature 2024) Brian2 Rate (Hz)", fontsize=11, fontweight="medium")
    ax.set_ylabel("NeuroRedTeam Simulator Rate (Hz)", fontsize=11, fontweight="medium")

    title_str = (
        f"Feeding Circuit Response (100 Hz Sugar Drive)\n"
        f"Full Circuit: Spearman $\\rho = {spearman_u:.3f}$, log-Pearson $r = {pearson_log_u:.3f}$\n"
        f"Downstream Only: Spearman $\\rho = {spearman_down_u:.3f}$, log-Pearson $r = {pearson_log_down_u:.3f}$"
    )
    ax.set_title(title_str, fontsize=11.5, fontweight="bold", pad=12)
    ax.grid(True, linestyle=":", alpha=0.6, color="#bdc3c7")
    ax.legend(loc="upper left", frameon=True, framealpha=0.92, facecolor="#fdfefe", edgecolor="#d5dbdb", fontsize=8.5)

    # -------------------------------------------------------------------------
    # SECOND, SMALLER SCATTER PLOT (INSET: DOWNSTREAM NEURONS ONLY)
    # Placed in the lower-right area where space is available
    # -------------------------------------------------------------------------
    ax_inset = ax.inset_axes([0.52, 0.08, 0.44, 0.42])
    ax_inset.scatter(
        merged_outer_down["rate_shiu"],
        merged_outer_down["rate_my"],
        alpha=0.55,
        color="#1b7837",
        edgecolors="none",
        s=22,
        zorder=3
    )
    ax_inset.scatter(
        [mn9_shiu_rate],
        [mn9_my_rate],
        color="#d9381e",
        edgecolors="black",
        s=65,
        linewidths=1.2,
        zorder=5
    )
    max_val_down = max(merged_outer_down["rate_shiu"].max(), merged_outer_down["rate_my"].max()) * 1.08
    ax_inset.plot([0, max_val_down], [0, max_val_down], linestyle="--", color="#7f8c8d", lw=1.1, zorder=2)
    ax_inset.set_xlim(-2, max_val_down)
    ax_inset.set_ylim(-2, max_val_down)
    ax_inset.set_title(
        f"Downstream Only (Excl. Stimuli)\nN={n_down_u} | $\\rho={spearman_down_u:.3f}$ | $r_{{log}}={pearson_log_down_u:.3f}$",
        fontsize=8.5,
        fontweight="bold",
        color="#1b4d2e",
        pad=4
    )
    ax_inset.tick_params(axis="both", which="major", labelsize=7.5)
    ax_inset.grid(True, linestyle=":", alpha=0.5, color="#c2c7c7")
    ax_inset.set_facecolor("#f9fbf9")
    for spine in ax_inset.spines.values():
        spine.set_edgecolor("#276749")
        spine.set_linewidth(1.0)

    plt.tight_layout()
    plt.savefig(out_plot, dpi=300)
    plt.close()
    print(f"\nSaved dual scatter plot (with downstream inset) to: {out_plot}")

    # =========================================================================
    # 6. SAVE JSON SUMMARY (INCLUDING DOWNSTREAM METRICS)
    # =========================================================================
    summary_data = {
        # Full circuit (Union)
        "spearman_rank_rho_union": round(float(spearman_u), 4),
        "spearman_p_union": float(sp_p_u),
        "pearson_log_r_union": round(float(pearson_log_u), 4),
        "pearson_log_p_union": float(pl_p_u),
        # Full circuit (Co-active)
        "spearman_rank_rho_coactive": round(float(spearman_i), 4),
        "pearson_log_r_coactive": round(float(pearson_log_i), 4),
        "top50_overlap_count": len(overlap_top50),
        "top50_overlap_fraction": round(float(overlap_fraction), 4),
        "top50_jaccard": round(float(jaccard_top50), 4),

        # Downstream circuit only (excluding 20 stimulated SUGAR_IDS)
        "spearman_rank_rho_downstream_union": round(float(spearman_down_u), 4),
        "spearman_p_downstream_union": float(sp_p_down_u),
        "pearson_log_r_downstream_union": round(float(pearson_log_down_u), 4),
        "pearson_log_p_downstream_union": float(pl_p_down_u),
        "spearman_rank_rho_downstream_coactive": round(float(spearman_down_i), 4),
        "pearson_log_r_downstream_coactive": round(float(pearson_log_down_i), 4),
        "top50_downstream_overlap_count": len(overlap_top50_down),
        "top50_downstream_overlap_fraction": round(float(overlap_fraction_down), 4),
        "top50_downstream_jaccard": round(float(jaccard_top50_down), 4),

        # Motor Readout MN9
        "mn9_rate_shiu": round(float(mn9_shiu_rate), 2),
        "mn9_std_shiu": round(float(mn9_shiu_std), 2),
        "mn9_rank_shiu": int(mn9_shiu_rank) if mn9_shiu_rank is not None else None,
        "mn9_rank_shiu_downstream": int(mn9_shiu_rank_down) if mn9_shiu_rank_down is not None else None,
        "mn9_rate_my": round(float(mn9_my_rate), 2),
        "mn9_std_my": round(float(mn9_my_std), 2),
        "mn9_rank_my": int(mn9_my_rank) if mn9_my_rank is not None else None,
        "mn9_rank_my_downstream": int(mn9_my_rank_down) if mn9_my_rank_down is not None else None,

        # Counts
        "n_active_shiu": len(df_shiu),
        "n_active_my": len(df_my),
        "n_union": total_union,
        "n_coactive": total_coactive,
        "n_downstream_union": n_down_u,
        "n_downstream_coactive": n_down_i,
        "n_stimulus_excluded": len(SUGAR_IDS)
    }

    with open(out_json, "w") as f:
        json.dump(summary_data, f, indent=2)
    print(f"Saved summary metrics to: {out_json}")
    return summary_data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare NeuroRedTeam against Shiu Brian2 model")
    parser.add_argument("--shiu", default=None, help="Shiu rates CSV")
    parser.add_argument("--my", default=None, help="My rates CSV")
    parser.add_argument("--plot", default=None, help="Output plot PNG")
    parser.add_argument("--json", default=None, help="Output JSON path")
    args = parser.parse_args()
    compare_models(shiu_csv=args.shiu, my_csv=args.my, out_plot=args.plot, out_json=args.json)

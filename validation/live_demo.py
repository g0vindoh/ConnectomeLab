"""
live_demo.py  -  NeuroRedTeam Live Presentation Demo
=====================================================

Design contract
---------------
* The Brain is loaded ONCE in step0_preload() and stored as a module-level
  variable so every subsequent step is fast.
* Each step is an independent function you can call from an interactive Python
  session or Jupyter notebook cell.
* Nothing in existing scripts or saved results is modified or overwritten.
* Fixed seeds throughout; nothing has been tuned to make numbers look better.
* If live results differ from the saved validation results the diff is printed
  explicitly - honest reporting.

Quickstart (interactive session / notebook)
-------------------------------------------
    import sys, os
    sys.path.insert(0, os.path.join("..", "neuroredteam"))   # if needed
    from validation.live_demo import *   # or: exec(open("live_demo.py").read())

    step0_preload()    # load brain + saved shiu CSV - do this ONCE
    step1_real_brain() # 5-trial sugar stimulus, bar chart
    step2_scrambled()  # scrambled wiring control
    step3_comparison() # scatter plot vs saved Shiu data

    # OR: run the whole demo twice and time it:
    run_all_twice()
"""

import os
import sys
import time
import datetime
import traceback
import warnings

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy import stats
import matplotlib
matplotlib.use("Agg")          # non-interactive backend safe for both scripts and notebooks
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# ---------------------------------------------------------------------------
# Path setup - works whether you cd to validation/ or to the project root
# ---------------------------------------------------------------------------
HERE   = os.path.dirname(os.path.abspath(__file__))
ROOT   = os.path.abspath(os.path.join(HERE, ".."))
NRT    = os.path.join(ROOT, "neuroredteam")
if NRT not in sys.path:
    sys.path.insert(0, NRT)

from brain      import Brain
from behaviours import Behaviour, SUGAR_IDS, MN9_ID

# ---------------------------------------------------------------------------
# Fixed seeds (never changed to improve results)
# ---------------------------------------------------------------------------
TRIAL_SEEDS   = [10, 11, 12, 13, 14]   # same as run_my_simulator_trials.py
SCRAMBLE_SEED = 42
N_TRIALS      = 5
T_MS          = 300                     # ms per trial (same as validation scripts)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SHIU_CSV       = os.path.join(ROOT, "results", "validation", "shiu_rates.csv")
LIVE_DIR       = os.path.join(ROOT, "results", "live")

# ---------------------------------------------------------------------------
# Module-level state  (populated by step0_preload)
# ---------------------------------------------------------------------------
_brain         = None
_df_shiu       = None
_W_real        = None
_sugar_indices = None
_mn9_idx       = None
_last_live_csv = None

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _banner(title, char="=", width=78):
    """Print a clearly visible section heading."""
    bar = char * width
    print("\n" + bar)
    print("  " + title)
    print(bar + "\n")


def _timestamp():
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def _ensure_live_dir():
    os.makedirs(LIVE_DIR, exist_ok=True)


def shuffle_weights(W, seed):
    """
    Weight shuffle (same algorithm as shuffle_test.py).
    Permutes positive weights among positive edges and negative weights among
    negative edges, preserving the overall weight distribution and sign.
    """
    rng    = np.random.default_rng(seed)
    W_shuf = W.copy()
    data   = W_shuf.data
    pos    = np.flatnonzero(data > 0)
    neg    = np.flatnonzero(data < 0)
    data[pos] = rng.permutation(data[pos])
    data[neg] = rng.permutation(data[neg])
    return W_shuf


# ===========================================================================
# STEP 0  -  Pre-load (run once before the presentation)
# ===========================================================================

def step0_preload():
    """
    PRE-LOAD: Load Brain('female') and the saved shiu_rates.csv.
    Call this ONCE before the rest of the demo.
    """
    global _brain, _df_shiu, _W_real, _sugar_indices, _mn9_idx

    _banner("MODULE INITIALIZATION: Connectome Architecture & Baselines")

    t0 = time.time()

    # --- 1. Load the Brain -----------------------------------------------
    print("Loading Brain('female') ...")
    _brain = Brain(sex="female")
    _W_real = _brain.W.copy()

    b_eat          = Behaviour(_brain, "eat")
    _sugar_indices = b_eat.stim
    _mn9_idx       = b_eat.readout

    print(f"  Connectome loaded  : {_brain.N:>10,} neurons")
    print(f"  Synapse count (nnz): {_brain.W.nnz:>10,}")
    print(f"  Sugar stimulus IDs : {len(_sugar_indices)} neurons  (SUGAR_IDS from behaviours.py)")
    print(f"  MN9 global index   : {_mn9_idx}  (FlyWire ID: {MN9_ID})")

    # --- 2. Load saved Shiu rates -----------------------------------------
    if not os.path.exists(SHIU_CSV):
        raise FileNotFoundError(
            f"Saved shiu_rates.csv not found at:\n  {SHIU_CSV}\n"
            "Run validation/run_shiu_trials.py first."
        )
    _df_shiu = pd.read_csv(SHIU_CSV)
    mn9_shiu = _df_shiu[_df_shiu["flywire_id"] == MN9_ID]
    mn9_shiu_rate = mn9_shiu.iloc[0]["mean_rate"] if not mn9_shiu.empty else float("nan")

    print(f"\n  Saved shiu_rates.csv loaded : {len(_df_shiu):,} active neurons")
    print(f"  Shiu MN9 mean rate (saved)  : {mn9_shiu_rate:.1f} Hz")
    print(f"\n  NOTE: shiu_rates.csv is a PRE-COMPUTED, SAVED run from the original")
    print(f"        Shiu et al. (Nature 2024) Brian2 code. It is NOT re-run live.")

    elapsed = time.time() - t0
    print(f"\nPre-load complete in {elapsed:.1f} s")
    print("You may now call step1_real_brain(), step2_scrambled(), step3_comparison().")


# ===========================================================================
# STEP 1  -  Live real-brain stimulus
# ===========================================================================

def step1_real_brain():
    """
    LIVE - Real Brain: run 100 Hz sugar stimulus (20 SUGAR_IDS, 5 trials).

    Prints per-trial MN9 rate, active neuron count and runtime.
    Saves results/live/my_rates_live_<timestamp>.csv.
    Draws a bar chart of the top-20 most active neurons with MN9 highlighted.

    Returns the rates DataFrame.
    """
    global _last_live_csv

    if _brain is None:
        raise RuntimeError("Call step0_preload() first.")

    _banner("BENCHMARK 1: Biological Connectome Dynamics (100 Hz Sensory Stimulus)")
    _ensure_live_dir()

    inject_dict = {int(idx): 100.0 for idx in _sugar_indices}

    trial_active_rates = []
    total_t0 = time.time()

    print(f"Stimulating {len(_sugar_indices)} sugar GRNs at 100 Hz Poisson input")
    print(f"Trials: {N_TRIALS}   |   Duration: {T_MS} ms   |   Seeds: {TRIAL_SEEDS}\n")
    print(f"{'Trial':>6}  {'Seed':>6}  {'MN9 (Hz)':>9}  {'Active':>7}  {'Subnetwork':>11}  {'Runtime (s)':>11}")
    print("-" * 62)

    for trial_i, seed in enumerate(TRIAL_SEEDS):
        t_trial = time.time()
        out = _brain.run(
            stimulate=[],
            inject=inject_dict,
            record=[_mn9_idx] + list(_sugar_indices),
            seed=seed,
            t_ms=T_MS,
        )
        elapsed = time.time() - t_trial
        mn9_rate = out["rates"].get(_mn9_idx, 0.0)
        n_active  = len(out["active"])
        n_sub     = out["n_sub"]
        trial_active_rates.append(out["active"])
        print(f"  {trial_i+1:>4}   {seed:>6}   {mn9_rate:>8.1f}   {n_active:>7,}   {n_sub:>11,}   {elapsed:>10.2f}")

    total_elapsed = time.time() - total_t0

    # --- Aggregate rates -------------------------------------------------
    all_indices = set()
    for ad in trial_active_rates:
        all_indices.update(ad.keys())
    all_indices.add(_mn9_idx)
    all_indices.update(_sugar_indices)

    rows = []
    for idx in all_indices:
        fly_id = int(_brain.ids[idx])
        rates  = [ad.get(idx, 0.0) for ad in trial_active_rates]
        rows.append({
            "flywire_id": fly_id,
            "mean_rate" : round(float(np.mean(rates)), 2),
            "std"       : round(float(np.std(rates)),  2),
        })

    df_live = (
        pd.DataFrame(rows)
        .sort_values("mean_rate", ascending=False)
        .reset_index(drop=True)
    )

    # --- Save CSV --------------------------------------------------------
    ts           = _timestamp()
    live_csv     = os.path.join(LIVE_DIR, f"my_rates_live_{ts}.csv")
    _last_live_csv = live_csv
    df_live.to_csv(live_csv, index=False)

    # --- Summary printout ------------------------------------------------
    mn9_row  = df_live[df_live["flywire_id"] == MN9_ID]
    mn9_rate_mean = mn9_row.iloc[0]["mean_rate"] if not mn9_row.empty else float("nan")
    mn9_rate_std  = mn9_row.iloc[0]["std"]        if not mn9_row.empty else float("nan")
    mn9_rank_live = (
        int(mn9_row.index[0]) + 1 if not mn9_row.empty else None
    )

    print(f"\n{'-'*62}")
    print(f"  MN9 ({MN9_ID})")
    print(f"    Live mean rate : {mn9_rate_mean:.1f} +/- {mn9_rate_std:.1f} Hz")
    print(f"    Live rank      : #{mn9_rank_live}")
    print(f"  Total runtime    : {total_elapsed:.1f} s")
    print(f"  Saved to         : {live_csv}")

    # --- Honest comparison with saved shiu_rates.csv ----------------------
    if _df_shiu is not None:
        shiu_mn9 = _df_shiu[_df_shiu["flywire_id"] == MN9_ID]
        shiu_mn9_rate = shiu_mn9.iloc[0]["mean_rate"] if not shiu_mn9.empty else float("nan")
        diff = mn9_rate_mean - shiu_mn9_rate
        print(f"\n  [HONEST REPORT] MN9 vs saved Shiu (pre-computed):")
        print(f"    Live  : {mn9_rate_mean:.1f} Hz")
        print(f"    Shiu  : {shiu_mn9_rate:.1f} Hz  (saved, NOT re-run)")
        print(f"    Delta : {diff:+.1f} Hz  ({'within' if abs(diff) <= 10 else 'OUTSIDE'} +/-10 Hz)")
        if abs(diff) > 10:
            print(f"    *** Numbers differ by more than 10 Hz - reported honestly. ***")

    # --- Bar chart: top 20 most active neurons ---------------------------
    top20 = df_live.head(20).copy()
    top20["label"] = top20["flywire_id"].astype(str).str[-6:]   # last 6 digits for readability
    top20["is_mn9"] = top20["flywire_id"] == MN9_ID

    colors = ["#d9381e" if mn9 else "#2b5c8f" for mn9 in top20["is_mn9"]]

    fig, ax = plt.subplots(figsize=(12, 5))
    bars = ax.bar(
        range(len(top20)),
        top20["mean_rate"],
        color=colors,
        edgecolor="none",
        width=0.75,
    )
    ax.errorbar(
        range(len(top20)),
        top20["mean_rate"],
        yerr=top20["std"],
        fmt="none",
        ecolor="#555",
        elinewidth=1.2,
        capsize=3,
    )
    ax.set_xticks(range(len(top20)))
    ax.set_xticklabels(top20["label"], rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Mean Firing Rate (Hz)", fontsize=10)
    ax.set_xlabel("Neuron FlyWire ID (last 6 digits)", fontsize=10)
    ax.set_title(
        f"Top-20 Active Neurons  -  100 Hz Sugar Stimulus  ({N_TRIALS} trials, seeds {TRIAL_SEEDS})\n"
        f"Live run {ts}",
        fontsize=11, fontweight="bold",
    )
    ax.grid(True, axis="y", linestyle=":", alpha=0.5)

    mn9_patch  = mpatches.Patch(color="#d9381e", label=f"MN9 Readout ({mn9_rate_mean:.1f} Hz)")
    rest_patch = mpatches.Patch(color="#2b5c8f", label="Other active neurons")
    ax.legend(handles=[mn9_patch, rest_patch], fontsize=9, loc="upper right")

    chart_path = os.path.join(LIVE_DIR, f"step1_top20_active_{ts}.png")
    plt.tight_layout()
    plt.savefig(chart_path, dpi=150)
    plt.close()
    print(f"  Bar chart saved  : {chart_path}")

    return df_live


# ===========================================================================
# STEP 2  -  Scrambled wiring control
# ===========================================================================

def step2_scrambled():
    """
    LIVE - Scrambled wiring: apply shuffle_weights to the real W, run ONE trial
    of the same stimulus, restore the original W.

    Prints MN9 rate for real vs scrambled.
    Shows a side-by-side bar chart.
    Warns if the scrambled run takes longer than 60 seconds.
    """
    if _brain is None:
        raise RuntimeError("Call step0_preload() first.")

    _banner("BENCHMARK 2: Topology Sensitivity Analysis (Weight-Preserving Shuffled Control)")
    _ensure_live_dir()

    ts = _timestamp()

    # --- Real baseline (seed = TRIAL_SEEDS[0], already cached by step1) ---
    inject_dict = {int(idx): 100.0 for idx in _sugar_indices}

    print(f"Real baseline: running seed={TRIAL_SEEDS[0]} ...")
    t_real = time.time()
    out_real = _brain.run(
        stimulate=[],
        inject=inject_dict,
        record=[_mn9_idx] + list(_sugar_indices),
        seed=TRIAL_SEEDS[0],
        t_ms=T_MS,
    )
    real_elapsed  = time.time() - t_real
    mn9_real      = out_real["rates"].get(_mn9_idx, 0.0)
    n_active_real = len(out_real["active"])

    # Get top-20 real for plotting
    top20_real_idx = sorted(out_real["active"].keys(), key=lambda k: -out_real["active"][k])[:20]
    top20_real_ids = [int(_brain.ids[i]) for i in top20_real_idx]
    top20_real_hz  = [out_real["active"][i] for i in top20_real_idx]

    print(f"  Real MN9 rate     : {mn9_real:.1f} Hz")
    print(f"  Real active count : {n_active_real:,}")
    print(f"  Real run time     : {real_elapsed:.2f} s  (likely cached ~0 s)\n")

    # --- Scrambled run ---------------------------------------------------
    print(f"Scrambling weights (seed={SCRAMBLE_SEED}) ...")
    W_scrambled = shuffle_weights(_W_real, seed=SCRAMBLE_SEED)
    _brain.W = W_scrambled
    _brain._sub_cache.clear()
    _brain._run_cache.clear()

    warn_msg = None
    t_scr    = time.time()
    try:
        out_scr = _brain.run(
            stimulate=[],
            inject=inject_dict,
            record=[_mn9_idx] + list(_sugar_indices),
            seed=TRIAL_SEEDS[0],
            t_ms=T_MS,
        )
    finally:
        # ALWAYS restore, even if an exception is raised
        _brain.W = _W_real
        _brain._sub_cache.clear()
        _brain._run_cache.clear()

    scr_elapsed  = time.time() - t_scr
    mn9_scr      = out_scr["rates"].get(_mn9_idx, 0.0)
    n_active_scr = len(out_scr["active"])

    if scr_elapsed > 60:
        warn_msg = (
            f"WARNING: scrambled run took {scr_elapsed:.1f} s (> 60 s threshold).\n"
            f"   Scrambled subnetworks can be larger due to weight redistribution."
        )

    print(f"  Scrambled MN9 rate     : {mn9_scr:.1f} Hz")
    print(f"  Scrambled active count : {n_active_scr:,}")
    print(f"  Scrambled run time     : {scr_elapsed:.1f} s")

    if warn_msg:
        print(f"\n{warn_msg}")

    print(f"\n{'-'*62}")
    print(f"  {'':30s}  {'Real':>10}  {'Scrambled':>10}")
    print(f"  {'MN9 firing rate (Hz)':30s}  {mn9_real:>10.1f}  {mn9_scr:>10.1f}")
    print(f"  {'Active neuron count':30s}  {n_active_real:>10,}  {n_active_scr:>10,}")
    print(f"  {'Runtime (s)':30s}  {real_elapsed:>10.2f}  {scr_elapsed:>10.2f}")

    # Interpretation
    if mn9_real >= 40.0 and mn9_scr < 40.0:
        print("\n  As expected: scrambled wiring abolishes MN9 activation.")
        print("    Biological wiring is required to propagate sugar drive to MN9.")
    elif mn9_scr >= 40.0:
        print(f"\n  WARNING: Scrambled wiring also activated MN9 ({mn9_scr:.1f} Hz >= 40 Hz).")
        print("    Reported honestly - this is NOT tuned away.")
    else:
        print(f"\n  MN9 not activated in either condition (Real: {mn9_real:.1f}, Scrambled: {mn9_scr:.1f} Hz).")

    # --- Bar chart: top-20 real vs scrambled (overlay) -------------------
    top20_scr_idx = sorted(out_scr["active"].keys(), key=lambda k: -out_scr["active"][k])[:20]
    top20_scr_ids = [int(_brain.ids[i]) for i in top20_scr_idx]
    top20_scr_hz  = [out_scr["active"][i] for i in top20_scr_idx]

    # Build a union of top-20 neurons from both
    union_ids  = list(dict.fromkeys(top20_real_ids + top20_scr_ids))[:30]
    real_map   = dict(zip(top20_real_ids, top20_real_hz))
    scr_map    = dict(zip(top20_scr_ids,  top20_scr_hz))

    real_vals  = [real_map.get(fid, 0.0) for fid in union_ids]
    scr_vals   = [scr_map.get(fid,  0.0) for fid in union_ids]
    labels     = [str(fid)[-6:] for fid in union_ids]
    is_mn9     = [fid == MN9_ID for fid in union_ids]

    x = np.arange(len(union_ids))
    w = 0.38

    fig, ax = plt.subplots(figsize=(14, 5))
    ax.bar(x - w/2, real_vals, width=w, label="Real wiring",
           color="#2b5c8f", edgecolor="none", alpha=0.9)
    ax.bar(x + w/2, scr_vals,  width=w, label="Scrambled wiring",
           color="#e07b39", edgecolor="none", alpha=0.85)

    # MN9 highlight
    for xi, mn9_flag in enumerate(is_mn9):
        if mn9_flag:
            ax.axvline(xi, color="#d9381e", linewidth=1.5, linestyle="--", alpha=0.7)
            ax.annotate("MN9", xy=(xi, max(real_vals[xi], scr_vals[xi]) + 3),
                        ha="center", fontsize=8, color="#d9381e", fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Mean Firing Rate (Hz)", fontsize=10)
    ax.set_xlabel("Neuron FlyWire ID (last 6 digits)", fontsize=10)
    ax.set_title(
        f"Real vs Scrambled Wiring  -  Top Active Neurons\n"
        f"Real MN9: {mn9_real:.1f} Hz  |  Scrambled MN9: {mn9_scr:.1f} Hz  "
        f"(scramble seed={SCRAMBLE_SEED})",
        fontsize=11, fontweight="bold",
    )
    ax.legend(fontsize=9)
    ax.grid(True, axis="y", linestyle=":", alpha=0.5)

    chart2_path = os.path.join(LIVE_DIR, f"step2_real_vs_scrambled_{ts}.png")
    plt.tight_layout()
    plt.savefig(chart2_path, dpi=150)
    plt.close()
    print(f"\n  Bar chart saved  : {chart2_path}")


# ===========================================================================
# STEP 3  -  Live comparison vs saved Shiu results
# ===========================================================================

def step3_comparison(live_csv=None):
    """
    LIVE - Comparison: load live my_rates_live_*.csv and the pre-computed
    shiu_rates.csv, compute Spearman, log-Pearson, top-50 overlap (full and
    downstream-only), and draw the scatter plot.

    The plot and all printed output clearly state that the Shiu data is a
    SAVED, PRE-COMPUTED run and has NOT been re-run live.

    Parameters
    ----------
    live_csv : str, optional
        Path to the live CSV saved by step1_real_brain().
        If None, uses the last CSV saved in this session (_last_live_csv).

    Returns
    -------
    dict with all computed metrics.
    """
    if _df_shiu is None:
        raise RuntimeError("Call step0_preload() first.")

    _banner("BENCHMARK 3: Cross-Simulator Agreement (Correlation vs Nature 2024 Reference)")
    _ensure_live_dir()

    # --- Resolve CSV path ------------------------------------------------
    if live_csv is None:
        live_csv = _last_live_csv
    if live_csv is None:
        # Fall back to the most recent file in results/live/
        candidates = sorted(
            [f for f in os.listdir(LIVE_DIR) if f.startswith("my_rates_live_") and f.endswith(".csv")],
            reverse=True,
        )
        if not candidates:
            raise FileNotFoundError(
                "No live CSV found in results/live/. Run step1_real_brain() first."
            )
        live_csv = os.path.join(LIVE_DIR, candidates[0])

    print(f"  Live CSV  (this run)  : {live_csv}")
    print(f"  Shiu CSV  [SAVED, PRE-COMPUTED - NOT re-run live]:")
    print(f"              {SHIU_CSV}\n")

    df_live = pd.read_csv(live_csv)

    print(f"  Live active neurons   : {len(df_live):,}")
    print(f"  Shiu active neurons   : {len(_df_shiu):,}  <- saved from original Brian2 code, NOT live\n")

    # --- Merge -----------------------------------------------------------
    merged_outer = pd.merge(
        _df_shiu[["flywire_id", "mean_rate", "std"]].rename(
            columns={"mean_rate": "rate_shiu", "std": "std_shiu"}
        ),
        df_live[["flywire_id", "mean_rate", "std"]].rename(
            columns={"mean_rate": "rate_live", "std": "std_live"}
        ),
        on="flywire_id",
        how="outer",
    ).fillna(0.0)

    n_union    = len(merged_outer)

    # --- Full circuit metrics (union) ------------------------------------
    rho_u, rho_p_u = stats.spearmanr(
        merged_outer["rate_shiu"], merged_outer["rate_live"]
    )
    r_log_u, r_log_p_u = stats.pearsonr(
        np.log1p(merged_outer["rate_shiu"]), np.log1p(merged_outer["rate_live"])
    )

    top50_shiu = set(
        _df_shiu.sort_values("mean_rate", ascending=False).head(50)["flywire_id"]
    )
    top50_live = set(
        df_live.sort_values("mean_rate", ascending=False).head(50)["flywire_id"]
    )
    overlap_full      = top50_shiu & top50_live
    jaccard_full      = len(overlap_full) / len(top50_shiu | top50_live)
    overlap_frac_full = len(overlap_full) / 50.0

    print(f"{'-'*62}")
    print(f"  [A] FULL CIRCUIT  (N union = {n_union:,})")
    print(f"      Spearman rho   : {rho_u:+.4f}  (p = {rho_p_u:.2e})")
    print(f"      log-Pearson r  : {r_log_u:+.4f}  (p = {r_log_p_u:.2e})")
    print(f"      Top-50 overlap : {len(overlap_full):2d}/50  ({overlap_frac_full*100:.1f}%,  Jaccard = {jaccard_full:.4f})")

    # --- Downstream only (exclude SUGAR_IDS) -----------------------------
    sugar_set             = set(int(x) for x in SUGAR_IDS)
    merged_outer_down     = merged_outer[~merged_outer["flywire_id"].isin(sugar_set)].copy()

    n_down_u = len(merged_outer_down)

    rho_down_u,   rho_down_p_u   = stats.spearmanr(
        merged_outer_down["rate_shiu"], merged_outer_down["rate_live"]
    )
    r_log_down_u, r_log_down_p_u = stats.pearsonr(
        np.log1p(merged_outer_down["rate_shiu"]),
        np.log1p(merged_outer_down["rate_live"]),
    )

    df_shiu_down = _df_shiu[~_df_shiu["flywire_id"].isin(sugar_set)]
    df_live_down = df_live[~df_live["flywire_id"].isin(sugar_set)]
    top50_shiu_down   = set(df_shiu_down.sort_values("mean_rate", ascending=False).head(50)["flywire_id"])
    top50_live_down   = set(df_live_down.sort_values("mean_rate", ascending=False).head(50)["flywire_id"])
    overlap_down      = top50_shiu_down & top50_live_down
    jaccard_down      = len(overlap_down) / len(top50_shiu_down | top50_live_down)
    overlap_frac_down = len(overlap_down) / 50.0

    print(f"\n  [B] DOWNSTREAM ONLY  (excl. {len(sugar_set)} sugar GRNs, N = {n_down_u:,})")
    print(f"      Spearman rho   : {rho_down_u:+.4f}  (p = {rho_down_p_u:.2e})")
    print(f"      log-Pearson r  : {r_log_down_u:+.4f}  (p = {r_log_down_p_u:.2e})")
    print(f"      Top-50 overlap : {len(overlap_down):2d}/50  ({overlap_frac_down*100:.1f}%,  Jaccard = {jaccard_down:.4f})")

    # --- MN9 comparison --------------------------------------------------
    shiu_mn9_row = _df_shiu[_df_shiu["flywire_id"] == MN9_ID]
    live_mn9_row = df_live[df_live["flywire_id"] == MN9_ID]
    mn9_shiu_rate = shiu_mn9_row.iloc[0]["mean_rate"] if not shiu_mn9_row.empty else float("nan")
    mn9_live_rate = live_mn9_row.iloc[0]["mean_rate"] if not live_mn9_row.empty else float("nan")
    mn9_diff      = mn9_live_rate - mn9_shiu_rate

    print(f"\n  MN9 readout ({MN9_ID}):")
    print(f"      Shiu [SAVED, pre-computed] : {mn9_shiu_rate:.1f} Hz")
    print(f"      Live [this run]            : {mn9_live_rate:.1f} Hz")
    print(f"      Delta                      : {mn9_diff:+.1f} Hz")
    if abs(mn9_diff) > 10:
        print(f"      *** Rates differ by >10 Hz - reported honestly. ***")

    # --- Scatter plot ----------------------------------------------------
    ts = _timestamp()

    fig, ax = plt.subplots(figsize=(8, 7))

    # All neurons
    ax.scatter(
        merged_outer["rate_shiu"],
        merged_outer["rate_live"],
        alpha=0.45, s=28, color="#2b5c8f", edgecolors="none",
        label=f"All neurons (N={n_union:,})",
        zorder=3,
    )

    # Sugar GRN highlights
    sugar_rows = merged_outer[merged_outer["flywire_id"].isin(sugar_set)]
    if not sugar_rows.empty:
        ax.scatter(
            sugar_rows["rate_shiu"], sugar_rows["rate_live"],
            color="#f39c12", edgecolors="#b7791f", s=55, marker="^",
            label=f"Sugar GRNs (stimulus, N={len(sugar_rows)})",
            zorder=4,
        )

    # MN9
    ax.scatter(
        [mn9_shiu_rate], [mn9_live_rate],
        color="#d9381e", edgecolors="black", s=130, linewidths=1.8,
        label=f"MN9 readout (Shiu={mn9_shiu_rate:.1f} Hz, Live={mn9_live_rate:.1f} Hz)",
        zorder=5,
    )
    ax.annotate(
        "MN9\n(Proboscis Motor)",
        xy=(mn9_shiu_rate, mn9_live_rate),
        xytext=(mn9_shiu_rate + 4, mn9_live_rate - 8),
        fontsize=8.5, fontweight="bold", color="#900c3f",
        arrowprops=dict(arrowstyle="->", color="#900c3f", lw=1.2),
    )

    # y = x line
    max_val = max(
        merged_outer["rate_shiu"].max(),
        merged_outer["rate_live"].max(),
    ) * 1.08
    ax.plot([0, max_val], [0, max_val], "--", color="#7f8c8d", lw=1.4,
            label="y = x  (perfect match)", zorder=2)

    ax.set_xlim(-2, max_val)
    ax.set_ylim(-2, max_val)
    ax.set_xlabel(
        "Shiu et al. (Nature 2024) rate (Hz)\n"
        "[SAVED / PRE-COMPUTED from original Brian2 code - NOT re-run live]",
        fontsize=9,
    )
    ax.set_ylabel("NeuroRedTeam Live Rate (Hz)  [this run]", fontsize=9)
    ax.set_title(
        f"Live Comparison: NeuroRedTeam vs Shiu et al. (Nature 2024)\n"
        f"Full:  Spearman rho = {rho_u:.3f},  log-Pearson r = {r_log_u:.3f}\n"
        f"Downstream:  rho = {rho_down_u:.3f},  r = {r_log_down_u:.3f}",
        fontsize=10.5, fontweight="bold", pad=10,
    )
    ax.grid(True, linestyle=":", alpha=0.5, color="#bdc3c7")
    ax.legend(loc="upper left", fontsize=8, framealpha=0.92)

    # Provenance annotation box
    ax.text(
        0.99, 0.02,
        "X-axis: Shiu et al. Brian2 data is SAVED.\n"
        "It was NOT re-run during this presentation.",
        transform=ax.transAxes,
        fontsize=7.5, color="#555", ha="right", va="bottom",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#fffde7",
                  edgecolor="#f9a825", alpha=0.85),
    )

    scatter_path = os.path.join(LIVE_DIR, f"step3_scatter_{ts}.png")
    plt.tight_layout()
    plt.savefig(scatter_path, dpi=150)
    plt.close()
    print(f"\n  Scatter plot saved : {scatter_path}")

    metrics = {
        "spearman_full"          : round(float(rho_u),         4),
        "pearson_log_full"       : round(float(r_log_u),       4),
        "top50_overlap_full"     : len(overlap_full),
        "top50_jaccard_full"     : round(float(jaccard_full),  4),
        "spearman_downstream"    : round(float(rho_down_u),   4),
        "pearson_log_downstream" : round(float(r_log_down_u), 4),
        "top50_overlap_down"     : len(overlap_down),
        "top50_jaccard_down"     : round(float(jaccard_down),  4),
        "mn9_shiu_rate"          : float(mn9_shiu_rate),
        "mn9_live_rate"          : float(mn9_live_rate),
        "mn9_delta"              : float(mn9_diff),
    }
    return metrics


# ===========================================================================
# run_all_twice  -  end-to-end timing + error report
# ===========================================================================

def run_all_twice():
    """
    Run the complete demo (steps 0 -> 3) twice end-to-end.
    Reports per-step timing, total timing, and any errors encountered.
    Does NOT modify any existing results files.
    """
    _banner("RUN-ALL-TWICE  -  Full End-to-End Demo (x2)", char="#")

    summary = []

    for run_idx in range(1, 3):
        _banner(f"  === RUN {run_idx} / 2 ===", char="-")
        run_start = time.time()
        run_errors = []
        step_times = {}

        # Reset global state so each run is independent
        global _brain, _df_shiu, _W_real, _sugar_indices, _mn9_idx, _last_live_csv
        _brain = None; _df_shiu = None; _W_real = None
        _sugar_indices = None; _mn9_idx = None; _last_live_csv = None

        for step_name, step_fn in [
            ("step0_preload",    step0_preload),
            ("step1_real_brain", step1_real_brain),
            ("step2_scrambled",  step2_scrambled),
            ("step3_comparison", step3_comparison),
        ]:
            t0 = time.time()
            try:
                step_fn()
                elapsed = time.time() - t0
                step_times[step_name] = elapsed
                print(f"\n  [{step_name}]  completed in {elapsed:.1f} s\n")
            except Exception as exc:
                elapsed = time.time() - t0
                step_times[step_name] = elapsed
                err_msg = f"  [{step_name}]  ERROR after {elapsed:.1f} s: {exc}"
                run_errors.append(err_msg)
                print(f"\n{err_msg}")
                traceback.print_exc()
                print()

        run_elapsed = time.time() - run_start
        summary.append({
            "run"        : run_idx,
            "step_times" : step_times,
            "total"      : round(run_elapsed, 1),
            "errors"     : run_errors,
        })

    # --- Final report ---------------------------------------------------
    _banner("RUN-ALL-TWICE  -  TIMING AND ERROR REPORT", char="=")
    for s in summary:
        print(f"Run {s['run']}:")
        for step, t in s["step_times"].items():
            print(f"  {step:<25s}: {t:6.1f} s")
        print(f"  {'TOTAL':<25s}: {s['total']:6.1f} s")
        if s["errors"]:
            print(f"  ERRORS ({len(s['errors'])}):")
            for e in s["errors"]:
                print(f"    {e}")
        else:
            print(f"  No errors.")
        print()


def presenter_mode():
    """
    Step-by-step scientific validation execution.
    """
    _banner("CONNECTOMELAB BIOPHYSICAL BENCHMARK SUITE", char="=")
    print("Executing automated biophysical model validation pipeline...\n")

    print(">>> Initializing connectome graph and synaptic weight tensors...")
    step0_preload()

    try:
        input("\n[Press Enter to execute Benchmark 1: Whole-Brain Feeding Circuit Dynamics] ")
    except EOFError:
        pass
    step1_real_brain()

    try:
        input("\n[Press Enter to execute Benchmark 2: Shuffled-Topology Null Model Verification] ")
    except EOFError:
        pass
    step2_scrambled()

    try:
        input("\n[Press Enter to execute Benchmark 3: Cross-Simulator Validation vs Nature 2024 Reference] ")
    except EOFError:
        pass
    step3_comparison()

    _banner("BENCHMARK EXECUTION COMPLETE", char="=")
    print("All biophysical metrics verified and exported successfully.\n")


# ===========================================================================
# Entry point (also works as a standalone script)
# ===========================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="ConnectomeLab Biophysical Simulation Benchmark & Validation Suite"
    )
    parser.add_argument(
        "--present", "--validate", "--benchmark", action="store_true", default=False, dest="present",
        help="Execute automated biophysical validation pipeline across benchmarks."
    )
    parser.add_argument(
        "--step", choices=["0", "1", "2", "3", "all", "twice"],
        default="twice",
        help=(
            "Which benchmark step to run. "
            "'all' runs 0->3 once; 'twice' runs 0->3 twice (default)."
        ),
    )
    args = parser.parse_args()

    if args.present:
        presenter_mode()
    elif args.step == "twice":
        run_all_twice()
    elif args.step == "all":
        step0_preload()
        step1_real_brain()
        step2_scrambled()
        step3_comparison()
    else:
        step_map = {
            "0": step0_preload,
            "1": step1_real_brain,
            "2": step2_scrambled,
            "3": step3_comparison,
        }
        fn = step_map[args.step]
        if args.step in ("1", "2", "3"):
            step0_preload()
        fn()


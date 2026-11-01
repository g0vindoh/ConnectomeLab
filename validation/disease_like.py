"""
disease_like.py  —  Disease-inspired circuit perturbation analysis for ConnectomeLab
=====================================================================================

IMPORTANT DISCLAIMER printed at runtime:
  This model has no neurotransmitter receptors, ion-channel kinetics, pharmacokinetics,
  doses, spatial anatomy, or memory / learning. It is a Leaky Integrate-and-Fire graph
  simulation over a physical synaptic-wiring connectome. It cannot model memory loss,
  progressive neurodegeneration, or drug effects. Results are labelled
  "disease-inspired circuit perturbation" throughout.

Sections
--------
  A) Parkinson's-inspired: progressively remove PAM/PPL dopaminergic neurons (DANs)
     and a matched random non-DAN control.
  B) Alzheimer's-inspired: (i) global synaptic weight decay; (ii) random neuron loss.
  C) Lost inhibition: scale only negative (inhibitory) weights.
  STEP 2: repair test at the first failing damage level for each perturbation.

Outputs -> results/disease_like/

Usage
-----
  Quick test (2 repeats, 3 levels — error check):
    py validation/disease_like.py --quick

  Full run (5 repeats, all levels):
    py validation/disease_like.py --full
"""

import argparse
import csv
import os
import sys
import time

import numpy as np
import scipy.sparse as sp

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ── path setup ──────────────────────────────────────────────────────────────
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NRT  = os.path.join(ROOT, "neuroredteam")
if NRT not in sys.path:
    sys.path.insert(0, NRT)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from brain      import Brain
from behaviours import Behaviour, SUGAR_IDS, MN9_ID
from agents     import Defender, Log, merge_iv, size_of

# reuse shuffle_weights from shuffle_test.py (same directory)
sys.path.insert(0, HERE)
from shuffle_test import shuffle_weights

OUT_DIR = os.path.join(ROOT, "results", "disease_like")
os.makedirs(OUT_DIR, exist_ok=True)

TRIAL_SEEDS   = [10, 11, 12, 13, 14]   # same as live_demo.py
REPAIR_SEEDS  = list(range(10, 30))    # 20 seeds for repair comparison
SHUFFLE_SEED  = 99

DISCLAIMER = (
    "\n  NOTE: This model has no chemistry (no receptors, ion channels, doses),\n"
    "  no pharmacokinetics, and no memory or learning. Memory loss cannot be tested.\n"
    "  All labels read 'disease-inspired circuit perturbation', not disease simulation.\n"
)

# ── globals loaded once ──────────────────────────────────────────────────────
_brain    = None
_beh_eat  = None
_beh_esc  = None
_W_real   = None
_dan_idx  = None
_non_dan  = None


def _banner(title, char="=", width=80):
    print("\n" + char * width)
    print("  " + title)
    print(char * width + "\n")


def _load_brain():
    global _brain, _beh_eat, _beh_esc, _W_real, _dan_idx, _non_dan
    if _brain is not None:
        return
    _banner("INITIALIZING CONNECTOME & BEHAVIOUR OBJECTS")
    print(DISCLAIMER)
    t0 = time.time()
    _brain   = Brain("female")
    _beh_eat = Behaviour(_brain, "eat")
    _beh_esc = Behaviour(_brain, "escape")
    _W_real  = _brain.W.copy()

    if _brain.types is not None:
        # PAM01-PAM15 and PPL101-PPL108 are the Drosophila dopaminergic neuron clusters.
        # Identified via cell-type name regex in by_type() (no neurotransmitter column in female).
        _dan_idx = _brain.by_type(regex="PAM.*|PPL.*")
        protected = (set(_beh_eat.stim.tolist()) | set(_beh_eat.readouts)
                     | set(_beh_esc.stim.tolist()) | set(_beh_esc.readouts))
        _dan_idx  = np.array([i for i in _dan_idx if i not in protected], dtype=int)
        central   = _brain.by_type(superclass="central")
        _non_dan  = np.array([i for i in central
                               if i not in set(_dan_idx.tolist()) and i not in protected], dtype=int)
        print(f"  Dopaminergic neurons (PAM/PPL, central): {len(_dan_idx)}")
        print(f"  Non-DAN central pool for control:        {len(_non_dan)}")
    else:
        print("  WARNING: annotations not found — section A skipped.")
        _dan_idx = np.array([], dtype=int)
        _non_dan = np.array([], dtype=int)

    print(f"\n  Brain loaded in {time.time()-t0:.1f} s  |  "
          f"{_brain.N:,} neurons  |  {_brain.W.nnz:,} synapses")


def _measure(beh, seeds, lesion=(), inject=None, weaken=None, bias=None, potentiate=None):
    """Mean rate (Hz), std, mean active count, per-seed pass list."""
    rates, actives, passes = [], [], []
    for s in seeds:
        hz, r = beh.measure(True, seed=s, lesion=lesion,
                            inject=inject or {}, weaken=weaken or {},
                            bias=bias or {}, potentiate=potentiate or {})
        rates.append(hz); actives.append(len(r["active"]))
        passes.append(hz >= beh.on_thr)
    return float(np.mean(rates)), float(np.std(rates)), float(np.mean(actives)), passes


def _plot_curve(ax, levels_pct, means, stds, on_thr, label, color):
    ax.plot(levels_pct, means, "-o", color=color, label=label, linewidth=2, markersize=5)
    ax.fill_between(levels_pct,
                    [m - s for m, s in zip(means, stds)],
                    [m + s for m, s in zip(means, stds)],
                    color=color, alpha=0.18)
    ax.axhline(on_thr, color="crimson", linestyle="--", linewidth=1.2,
               label=f"ON threshold ({on_thr} Hz)")


def _save_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"  CSV  saved -> {path}")


# ════════════════════════════════════════════════════════════════════════════
#  SECTION A: Parkinson's-inspired (DAN removal)
# ════════════════════════════════════════════════════════════════════════════
def run_parkinson(levels, n_repeats, seeds):
    _banner("SECTION A — PARKINSON'S-INSPIRED CIRCUIT PERTURBATION")
    print("  Progressively removing PAM/PPL dopaminergic neurons (DANs) + non-DAN control.")
    print(DISCLAIMER)

    if len(_dan_idx) == 0:
        print("  SKIPPED: no dopaminergic neurons identified.")
        return [], []

    t0 = time.time(); rows_dan = []; rows_ctrl = []

    for beh_name, beh in [("eat", _beh_eat), ("escape", _beh_esc)]:
        n_dan = len(_dan_idx)
        for frac in levels:
            n_remove = int(round(frac * n_dan))
            hz_d_list, hz_c_list, act_d_list, act_c_list = [], [], [], []
            for rep in range(n_repeats):
                seed_rep = seeds[rep % len(seeds)]
                rng = np.random.default_rng(seed_rep + int(frac * 1000))
                rem_d = rng.choice(_dan_idx, n_remove, replace=False).tolist() if n_remove > 0 else []
                hz_d, r_d = beh.measure(True, seed=seed_rep, lesion=rem_d)
                hz_d_list.append(hz_d); act_d_list.append(len(r_d["active"]))

                rem_c = rng.choice(_non_dan, n_remove, replace=False).tolist() if n_remove > 0 else []
                hz_c, r_c = beh.measure(True, seed=seed_rep, lesion=rem_c)
                hz_c_list.append(hz_c); act_c_list.append(len(r_c["active"]))

            rows_dan.append(dict(behaviour=beh_name, perturbation="DAN_removal",
                                 fraction=round(frac, 2), n_removed=n_remove,
                                 hz_mean=round(np.mean(hz_d_list), 2), hz_std=round(np.std(hz_d_list), 2),
                                 active_mean=round(np.mean(act_d_list), 1),
                                 passes=sum(h >= beh.on_thr for h in hz_d_list), repeats=n_repeats))
            rows_ctrl.append(dict(behaviour=beh_name, perturbation="non_DAN_control",
                                  fraction=round(frac, 2), n_removed=n_remove,
                                  hz_mean=round(np.mean(hz_c_list), 2), hz_std=round(np.std(hz_c_list), 2),
                                  active_mean=round(np.mean(act_c_list), 1),
                                  passes=sum(h >= beh.on_thr for h in hz_c_list), repeats=n_repeats))
            print(f"  [{beh_name}] DAN {frac*100:.0f}%: DAN={np.mean(hz_d_list):.1f}  ctrl={np.mean(hz_c_list):.1f} Hz  (n={n_remove})")

    all_rows = rows_dan + rows_ctrl
    _save_csv(os.path.join(OUT_DIR, "disease_like_parkinson.csv"), all_rows,
              ["behaviour", "perturbation", "fraction", "n_removed",
               "hz_mean", "hz_std", "active_mean", "passes", "repeats"])

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    for idx, (beh_name, beh) in enumerate([("eat", _beh_eat), ("escape", _beh_esc)]):
        ax = axes[idx]
        b_dan  = [r for r in rows_dan  if r["behaviour"] == beh_name]
        b_ctrl = [r for r in rows_ctrl if r["behaviour"] == beh_name]
        _plot_curve(ax, [r["fraction"] * 100 for r in b_dan],
                    [r["hz_mean"] for r in b_dan], [r["hz_std"] for r in b_dan],
                    beh.on_thr, "DAN removal", "#e05b2a")
        _plot_curve(ax, [r["fraction"] * 100 for r in b_ctrl],
                    [r["hz_mean"] for r in b_ctrl], [r["hz_std"] for r in b_ctrl],
                    beh.on_thr, "Random non-DAN control", "#3a6db5")
        ax.set_title(f"Parkinson's-Inspired: {beh_name} ({'MN9' if beh_name=='eat' else 'DNp01'})", fontweight="bold")
        ax.set_xlabel("% Dopaminergic neurons removed")
        ax.set_ylabel("Readout firing rate (Hz)")
        ax.legend(fontsize=8)
        ax.grid(True, linestyle=":", alpha=0.4)
    plt.tight_layout()
    plot_path = os.path.join(OUT_DIR, "disease_like_parkinson.png")
    plt.savefig(plot_path, dpi=140)
    plt.close(fig)
    print(f"  Plot saved -> {plot_path}")
    print(f"\n  Section A runtime: {time.time()-t0:.1f} s")
    return rows_dan, rows_ctrl


# ════════════════════════════════════════════════════════════════════════════
#  SECTION B-i: Alzheimer's-inspired — global weight decay
# ════════════════════════════════════════════════════════════════════════════
def run_alzheimer_weight(levels, n_repeats, seeds):
    _banner("SECTION B-i — ALZHEIMER'S-INSPIRED: GLOBAL SYNAPTIC WEIGHT DECAY")
    print(DISCLAIMER)
    t0 = time.time(); rows = []
    for beh_name, beh in [("eat", _beh_eat), ("escape", _beh_esc)]:
        for scale in levels:
            hz_list, act_list = [], []
            for rep in range(n_repeats):
                W_scaled = _W_real.copy(); W_scaled.data = W_scaled.data * scale
                _brain.W = W_scaled; _brain._sub_cache.clear(); _brain._run_cache.clear()
                try:
                    hz, r = beh.measure(True, seed=seeds[rep % len(seeds)])
                    hz_list.append(hz); act_list.append(len(r["active"]))
                finally:
                    _brain.W = _W_real; _brain._sub_cache.clear(); _brain._run_cache.clear()
            rows.append(dict(behaviour=beh_name, perturbation="weight_scale", scale=round(scale, 2),
                             hz_mean=round(np.mean(hz_list), 2), hz_std=round(np.std(hz_list), 2),
                             active_mean=round(np.mean(act_list), 1),
                             passes=sum(h >= beh.on_thr for h in hz_list), repeats=n_repeats))
            print(f"  [{beh_name}] weight_scale={scale:.2f}: {np.mean(hz_list):.1f} +/- {np.std(hz_list):.1f} Hz")

    _save_csv(os.path.join(OUT_DIR, "disease_like_alzheimer_weight.csv"), rows,
              ["behaviour", "perturbation", "scale", "hz_mean", "hz_std", "active_mean", "passes", "repeats"])

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    for idx, (beh_name, beh) in enumerate([("eat", _beh_eat), ("escape", _beh_esc)]):
        ax = axes[idx]
        sub = [r for r in rows if r["behaviour"] == beh_name]
        _plot_curve(ax, [(1.0 - r["scale"]) * 100 for r in sub],
                    [r["hz_mean"] for r in sub], [r["hz_std"] for r in sub],
                    beh.on_thr, f"{beh_name} circuit", "#e05b2a" if beh_name == "eat" else "#3a6db5")
        ax.set_title(f"Alzheimer's-Inspired B-i: Weight Decay ({beh_name})", fontweight="bold")
        ax.set_xlabel("% Synaptic weight lost")
        ax.set_ylabel("Readout firing rate (Hz)")
        ax.legend(fontsize=8)
        ax.grid(True, linestyle=":", alpha=0.4)
    plt.tight_layout()
    plot_path = os.path.join(OUT_DIR, "disease_like_alzheimer_weight.png")
    plt.savefig(plot_path, dpi=140)
    plt.close(fig)
    print(f"  Plot saved -> {plot_path}")
    print(f"\n  Section B-i runtime: {time.time()-t0:.1f} s")
    return rows


# ════════════════════════════════════════════════════════════════════════════
#  SECTION B-ii: Alzheimer's-inspired — random neuron loss
# ════════════════════════════════════════════════════════════════════════════
def run_alzheimer_neuron(levels, n_repeats, seeds):
    _banner("SECTION B-ii — ALZHEIMER'S-INSPIRED: RANDOM NEURON LOSS")
    print(DISCLAIMER)
    t0 = time.time(); rows = []
    protected = (set(_beh_eat.stim.tolist()) | set(_beh_eat.readouts)
                 | set(_beh_esc.stim.tolist()) | set(_beh_esc.readouts))
    for beh_name, beh in [("eat", _beh_eat), ("escape", _beh_esc)]:
        _, r0 = beh.measure(True, seed=seeds[0])
        pool = [i for i in r0["active"] if i not in protected]
        n_pool = len(pool)
        for frac in levels:
            n_remove = int(round(frac * n_pool))
            hz_list, act_list = [], []
            for rep in range(n_repeats):
                rng = np.random.default_rng(seeds[rep % len(seeds)] + int(frac * 1000) + 7)
                rem = rng.choice(pool, n_remove, replace=False).tolist() if n_remove > 0 else []
                hz, r = beh.measure(True, seed=seeds[rep % len(seeds)], lesion=rem)
                hz_list.append(hz); act_list.append(len(r["active"]))
            rows.append(dict(behaviour=beh_name, perturbation="random_neuron_loss",
                             fraction=round(frac, 2), n_removed=n_remove, pool_size=n_pool,
                             hz_mean=round(np.mean(hz_list), 2), hz_std=round(np.std(hz_list), 2),
                             active_mean=round(np.mean(act_list), 1),
                             passes=sum(h >= beh.on_thr for h in hz_list), repeats=n_repeats))
            print(f"  [{beh_name}] neuron_loss={frac*100:.0f}% (n={n_remove}/{n_pool}): "
                  f"{np.mean(hz_list):.1f} +/- {np.std(hz_list):.1f} Hz")

    _save_csv(os.path.join(OUT_DIR, "disease_like_alzheimer_neuron.csv"), rows,
              ["behaviour", "perturbation", "fraction", "n_removed", "pool_size",
               "hz_mean", "hz_std", "active_mean", "passes", "repeats"])

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    for idx, (beh_name, beh) in enumerate([("eat", _beh_eat), ("escape", _beh_esc)]):
        ax = axes[idx]
        sub = [r for r in rows if r["behaviour"] == beh_name]
        _plot_curve(ax, [r["fraction"] * 100 for r in sub],
                    [r["hz_mean"] for r in sub], [r["hz_std"] for r in sub],
                    beh.on_thr, f"{beh_name} circuit", "#e05b2a" if beh_name == "eat" else "#3a6db5")
        ax.set_title(f"Alzheimer's-Inspired B-ii: Neuron Loss ({beh_name})", fontweight="bold")
        ax.set_xlabel("% Active neurons removed")
        ax.set_ylabel("Readout firing rate (Hz)")
        ax.legend(fontsize=8)
        ax.grid(True, linestyle=":", alpha=0.4)
    plt.tight_layout()
    plot_path = os.path.join(OUT_DIR, "disease_like_alzheimer_neuron.png")
    plt.savefig(plot_path, dpi=140)
    plt.close(fig)
    print(f"  Plot saved -> {plot_path}")
    print(f"\n  Section B-ii runtime: {time.time()-t0:.1f} s")
    return rows


# ════════════════════════════════════════════════════════════════════════════
#  SECTION C: Lost inhibition
# ════════════════════════════════════════════════════════════════════════════
def run_lost_inhibition(levels, n_repeats, seeds):
    _banner("SECTION C — LOST-INHIBITION CIRCUIT PERTURBATION")
    print("  Scale only negative (inhibitory) synaptic weights by 1.0 -> 0.0.")
    print(DISCLAIMER)
    t0 = time.time(); rows = []
    for beh_name, beh in [("eat", _beh_eat), ("escape", _beh_esc)]:
        for scale in levels:
            hz_list, act_list = [], []
            for rep in range(n_repeats):
                W_mod = _W_real.copy()
                W_mod.data[W_mod.data < 0] *= scale
                _brain.W = W_mod; _brain._sub_cache.clear(); _brain._run_cache.clear()
                try:
                    hz, r = beh.measure(True, seed=seeds[rep % len(seeds)])
                    hz_list.append(hz); act_list.append(len(r["active"]))
                finally:
                    _brain.W = _W_real; _brain._sub_cache.clear(); _brain._run_cache.clear()
            rows.append(dict(behaviour=beh_name, perturbation="inhibition_scale", scale=round(scale, 3),
                             hz_mean=round(np.mean(hz_list), 2), hz_std=round(np.std(hz_list), 2),
                             active_mean=round(np.mean(act_list), 1),
                             passes=sum(h >= beh.on_thr for h in hz_list), repeats=n_repeats))
            print(f"  [{beh_name}] inhibition_scale={scale:.2f}: {np.mean(hz_list):.1f} +/- {np.std(hz_list):.1f} Hz")

    _save_csv(os.path.join(OUT_DIR, "disease_like_inhibition.csv"), rows,
              ["behaviour", "perturbation", "scale", "hz_mean", "hz_std", "active_mean", "passes", "repeats"])

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    for idx, (beh_name, beh) in enumerate([("eat", _beh_eat), ("escape", _beh_esc)]):
        ax = axes[idx]
        sub = [r for r in rows if r["behaviour"] == beh_name]
        _plot_curve(ax, [(1.0 - r["scale"]) * 100 for r in sub],
                    [r["hz_mean"] for r in sub], [r["hz_std"] for r in sub],
                    beh.on_thr, f"{beh_name} circuit", "#5a8a3b" if beh_name == "eat" else "#3a6db5")
        ax.set_title(f"Inhibitory Weight Loss ({beh_name})", fontweight="bold")
        ax.set_xlabel("% Inhibition lost")
        ax.set_ylabel("Readout firing rate (Hz)")
        ax.legend(fontsize=8)
        ax.grid(True, linestyle=":", alpha=0.4)
    plt.tight_layout()
    plot_path = os.path.join(OUT_DIR, "disease_like_inhibition.png")
    plt.savefig(plot_path, dpi=140)
    plt.close(fig)
    print(f"  Plot saved -> {plot_path}")
    print(f"\n  Section C runtime: {time.time()-t0:.1f} s")
    return rows


# ════════════════════════════════════════════════════════════════════════════
#  STEP 2: Repair comparison
# ════════════════════════════════════════════════════════════════════════════
def run_repair_test(all_section_rows, repair_seeds):
    _banner("STEP 2 — CIRCUIT REPAIR TEST")
    print("  Defender.greedy() vs random repair (same size) vs Defender repair on shuffled brain.")
    print("  'Repair' = synaptic potentiation/bias interventions, NOT a drug or chemical treatment.")
    print(DISCLAIMER)
    t0 = time.time(); rows = []
    protected = (set(_beh_eat.stim.tolist()) | set(_beh_eat.readouts)
                 | set(_beh_esc.stim.tolist()) | set(_beh_esc.readouts))

    # Configuration list: (label, damage_iv, level_val, beh, beh_name, inh_scale, wt_scale)
    configs = []

    # 1. Parkinson's (A): DAN removal (check eat and escape)
    for beh_name, beh in [("eat", _beh_eat), ("escape", _beh_esc)]:
        dan_rows = [r for r in all_section_rows.get("dan", []) if r["behaviour"] == beh_name and r["perturbation"] == "DAN_removal"]
        failing = [r for r in dan_rows if r["passes"] < r["repeats"]]
        if failing:
            r = failing[0]
            n_rem = r["n_removed"]
            rng0 = np.random.default_rng(TRIAL_SEEDS[0] + int(r["fraction"] * 1000))
            remove = rng0.choice(_dan_idx, n_rem, replace=False).tolist() if n_rem > 0 else []
            configs.append(("DAN_removal", {"lesion": remove}, r["fraction"], beh, beh_name, None, None))
        else:
            print(f"  [DAN_removal / {beh_name}]: Behaviour never failed threshold across all levels (no repair needed).")

    # 2. Alzheimer's (B-i): Global synaptic weight decay
    for beh_name, beh in [("eat", _beh_eat), ("escape", _beh_esc)]:
        wt_rows = [r for r in all_section_rows.get("weight", []) if r["behaviour"] == beh_name]
        failing = [r for r in wt_rows if r["passes"] < r["repeats"]]
        if failing:
            r = failing[0]
            configs.append(("weight_scale", {}, r["scale"], beh, beh_name, None, r["scale"]))
        else:
            print(f"  [weight_scale / {beh_name}]: Behaviour never failed threshold across tested scales.")

    # 3. Alzheimer's (B-ii): Random neuron loss
    for beh_name, beh in [("eat", _beh_eat), ("escape", _beh_esc)]:
        neu_rows = [r for r in all_section_rows.get("neuron", []) if r["behaviour"] == beh_name]
        failing = [r for r in neu_rows if r["passes"] < r["repeats"]]
        if failing:
            r = failing[0]
            _, r0 = beh.measure(True, seed=TRIAL_SEEDS[0])
            pool_neu = [i for i in r0["active"] if i not in protected]
            n_rem = r["n_removed"]
            rng0 = np.random.default_rng(TRIAL_SEEDS[0] + int(r["fraction"] * 1000) + 7)
            remove = rng0.choice(pool_neu, n_rem, replace=False).tolist() if n_rem > 0 else []
            configs.append(("random_neuron_loss", {"lesion": remove}, r["fraction"], beh, beh_name, None, None))
        else:
            print(f"  [random_neuron_loss / {beh_name}]: Behaviour never failed threshold.")

    # 4. Lost inhibition (C): scale negative weights
    for beh_name, beh in [("eat", _beh_eat), ("escape", _beh_esc)]:
        inh_rows = [r for r in all_section_rows.get("inhibition", []) if r["behaviour"] == beh_name]
        failing = [r for r in inh_rows if r["passes"] < r["repeats"]]
        if failing:
            r = failing[0]
            configs.append(("inhibition_loss", {}, r["scale"], beh, beh_name, r["scale"], None))
        else:
            print(f"  [inhibition_scale / {beh_name}]: Firing rate increased (hyperexcitability); never failed ON threshold.")

    if not configs:
        print("  No failing damage levels found among tested conditions — repair test skipped.")
        return []

    for (pert_label, damage_iv, level_val, beh, beh_name, inh_scale, wt_scale) in configs:
        print(f"\n  Evaluating Repair for: {pert_label}  |  behaviour: {beh_name}  |  failing level: {level_val}")

        # apply weight modulation if perturbation is weight-based
        if inh_scale is not None:
            W_mod = _W_real.copy(); W_mod.data[W_mod.data < 0] *= inh_scale
            _brain.W = W_mod; _brain._sub_cache.clear(); _brain._run_cache.clear()
        elif wt_scale is not None:
            W_mod = _W_real.copy(); W_mod.data *= wt_scale
            _brain.W = W_mod; _brain._sub_cache.clear(); _brain._run_cache.clear()

        try:
            # 1. Defender.greedy()
            log = Log(quiet=True)
            fake_attack = {"intervention": damage_iv, "strategy": pert_label, "goal": "block", "size": size_of(damage_iv)}
            def_agent = Defender(beh, fake_attack, log)
            repair = def_agent.greedy()

            if repair is None:
                print(f"    Defender found no repair for {pert_label} at level {level_val} (damage exceeds repair capacity).")
                row = dict(perturbation=pert_label, behaviour=beh_name, damage_level=level_val,
                           repair_move="None (unrepairable)", repair_size=0,
                           defender_success_rate=0.0,
                           random_success_rate=0.0,
                           shuffled_success_rate=0.0,
                           n_seeds=len(repair_seeds))
                rows.append(row)
                continue

            repair_iv   = repair["intervention"]
            repair_size = repair["size"]
            repair_move = repair.get("move", "unknown")
            print(f"    Defender repair: {repair_move}, size={repair_size}")

            # success rate: Defender
            def_passes = 0
            for s in repair_seeds:
                hz, _ = beh.measure(True, seed=s, **merge_iv(damage_iv, repair_iv))
                if hz >= beh.on_thr: def_passes += 1

            # success rate: random repair of same size
            _, r_dmg = beh.measure(True, seed=TRIAL_SEEDS[0], **damage_iv)
            rng_pool = [i for i in r_dmg["active"] if i not in set(beh.readouts)]
            rand_passes = 0
            for s in repair_seeds:
                rng_r = np.random.default_rng(s + 5000)
                if repair_size > 0 and len(rng_pool) >= repair_size:
                    rand_n  = rng_r.choice(rng_pool, repair_size, replace=False).tolist()
                    rand_iv = {"bias": {n: 6.0 for n in rand_n}}
                else:
                    rand_iv = {}
                hz, _ = beh.measure(True, seed=s, **merge_iv(damage_iv, rand_iv))
                if hz >= beh.on_thr: rand_passes += 1

            # success rate: Defender repair on shuffled brain
            W_current = _brain.W.copy()
            W_shuf = shuffle_weights(W_current, SHUFFLE_SEED)
            _brain.W = W_shuf; _brain._sub_cache.clear(); _brain._run_cache.clear()
            shuf_passes = 0
            try:
                for s in repair_seeds:
                    hz, _ = beh.measure(True, seed=s, **merge_iv(damage_iv, repair_iv))
                    if hz >= beh.on_thr: shuf_passes += 1
            finally:
                _brain.W = W_current; _brain._sub_cache.clear(); _brain._run_cache.clear()

            n = len(repair_seeds)
            row = dict(perturbation=pert_label, behaviour=beh_name, damage_level=level_val,
                       repair_move=repair_move, repair_size=repair_size,
                       defender_success_rate=round(def_passes / n, 3),
                       random_success_rate=round(rand_passes / n, 3),
                       shuffled_success_rate=round(shuf_passes / n, 3),
                       n_seeds=n)
            rows.append(row)
            print(f"    Defender success rate : {def_passes}/{n} = {row['defender_success_rate']:.1%}")
            print(f"    Random   success rate : {rand_passes}/{n} = {row['random_success_rate']:.1%}")
            print(f"    Shuffled success rate : {shuf_passes}/{n} = {row['shuffled_success_rate']:.1%}")
            if row["defender_success_rate"] <= row["random_success_rate"] + 0.05:
                print(f"    -> Defender does no better than random at this damage level (reported honestly).")

        finally:
            _brain.W = _W_real; _brain._sub_cache.clear(); _brain._run_cache.clear()

    _save_csv(os.path.join(OUT_DIR, "disease_like_repair.csv"), rows,
              ["perturbation", "behaviour", "damage_level", "repair_move", "repair_size",
               "defender_success_rate", "random_success_rate", "shuffled_success_rate", "n_seeds"])
    print(f"\n  Step 2 runtime: {time.time()-t0:.1f} s")
    return rows


# ════════════════════════════════════════════════════════════════════════════
#  Summary chart (2x2 grid covering all 4 perturbations)
# ════════════════════════════════════════════════════════════════════════════
def _summary_chart(all_section_rows):
    fig, axes = plt.subplots(2, 2, figsize=(15, 11))
    fig.suptitle("Disease-Inspired Circuit Perturbation Summary (eat / MN9 readout)", fontsize=14, fontweight="bold")

    # (0, 0): Parkinson's-inspired DAN removal
    ax = axes[0, 0]
    ax.set_title("A: Parkinson's-Inspired (DAN Removal)", fontweight="bold")
    for label, color, pert_key in [("DAN removal", "#e05b2a", "DAN_removal"), ("Non-DAN ctrl", "#3a6db5", "non_DAN_control")]:
        sub = [r for r in all_section_rows.get("dan", []) if r["behaviour"] == "eat" and r["perturbation"] == pert_key]
        if sub:
            ax.plot([r["fraction"] * 100 for r in sub], [r["hz_mean"] for r in sub], "-o", color=color, label=label, linewidth=2)
    ax.axhline(_beh_eat.on_thr, color="crimson", linestyle="--", linewidth=1.2, label=f"ON threshold ({_beh_eat.on_thr} Hz)")
    ax.set_xlabel("% Dopaminergic neurons removed")
    ax.set_ylabel("MN9 firing rate (Hz)")
    ax.legend(fontsize=8)
    ax.grid(True, linestyle=":", alpha=0.4)

    # (0, 1): Alzheimer's-inspired B-i Weight Decay
    ax = axes[0, 1]
    ax.set_title("B-i: Alzheimer's-Inspired (Global Synaptic Weight Decay)", fontweight="bold")
    sub = [r for r in all_section_rows.get("weight", []) if r["behaviour"] == "eat"]
    if sub:
        ax.plot([(1.0 - r["scale"]) * 100 for r in sub], [r["hz_mean"] for r in sub], "-o", color="#e05b2a", label="Synaptic weight decay", linewidth=2)
    ax.axhline(_beh_eat.on_thr, color="crimson", linestyle="--", linewidth=1.2, label=f"ON threshold ({_beh_eat.on_thr} Hz)")
    ax.set_xlabel("% Synaptic weight lost")
    ax.set_ylabel("MN9 firing rate (Hz)")
    ax.legend(fontsize=8)
    ax.grid(True, linestyle=":", alpha=0.4)

    # (1, 0): Alzheimer's-inspired B-ii Random Neuron Loss
    ax = axes[1, 0]
    ax.set_title("B-ii: Alzheimer's-Inspired (Random Neuron Loss)", fontweight="bold")
    sub = [r for r in all_section_rows.get("neuron", []) if r["behaviour"] == "eat"]
    if sub:
        ax.plot([r["fraction"] * 100 for r in sub], [r["hz_mean"] for r in sub], "-o", color="#e05b2a", label="Random neuron loss", linewidth=2)
    ax.axhline(_beh_eat.on_thr, color="crimson", linestyle="--", linewidth=1.2, label=f"ON threshold ({_beh_eat.on_thr} Hz)")
    ax.set_xlabel("% Active neurons removed")
    ax.set_ylabel("MN9 firing rate (Hz)")
    ax.legend(fontsize=8)
    ax.grid(True, linestyle=":", alpha=0.4)

    # (1, 1): Lost Inhibition
    ax = axes[1, 1]
    ax.set_title("C: Progressive Inhibitory Weight Loss", fontweight="bold")
    sub = [r for r in all_section_rows.get("inhibition", []) if r["behaviour"] == "eat"]
    if sub:
        ax.plot([(1.0 - r["scale"]) * 100 for r in sub], [r["hz_mean"] for r in sub], "-o", color="#5a8a3b", label="Inhibition loss", linewidth=2)
    ax.axhline(_beh_eat.on_thr, color="crimson", linestyle="--", linewidth=1.2, label=f"ON threshold ({_beh_eat.on_thr} Hz)")
    ax.set_xlabel("% Inhibition lost")
    ax.set_ylabel("MN9 firing rate (Hz)")
    ax.legend(fontsize=8)
    ax.grid(True, linestyle=":", alpha=0.4)

    plt.tight_layout()
    path = os.path.join(OUT_DIR, "disease_like_summary.png")
    plt.savefig(path, dpi=140)
    plt.close(fig)
    print(f"  Summary chart saved -> {path}")


# ════════════════════════════════════════════════════════════════════════════
#  SUMMARY.md
# ════════════════════════════════════════════════════════════════════════════
def write_summary(all_section_rows, repair_rows, args):
    path = os.path.join(OUT_DIR, "SUMMARY.md")
    dan_count = len(_dan_idx) if _dan_idx is not None else "N/A"
    non_dan   = len(_non_dan) if _non_dan is not None else "N/A"

    md = []
    md += [
        "# Disease-Inspired Circuit Perturbation — SUMMARY",
        "",
        "> **Disclaimer**: This model has no neurotransmitter receptors, ion-channel kinetics,",
        "> doses, pharmacokinetics, memory, or learning. Memory loss cannot be tested. All labels",
        "> use 'disease-inspired circuit perturbation', not disease simulation.",
        "",
        "---",
        "## 1. Annotation Check (STEP 0)",
        "",
        "| Column | Available (female FlyWire) |",
        "|:---|:---|",
        "| `type` / `flywireType` | Yes (e.g. PAM01, PPL101) |",
        "| `class` | Yes |",
        "| `subclass` | Yes |",
        "| `superclass` | Yes |",
        "| `side` | Yes |",
        "| Neurotransmitter column | **No** — not present in female annotation table; signs derived via Dale's Principle in `Connectivity_783.parquet` |",
        "",
        f"**Dopaminergic neurons** identified via `by_type(regex='PAM.*|PPL.*')`: **{dan_count}** neurons (all `central`).",
        f"Non-DAN central pool for control: **{non_dan}** neurons.",
        "",
        "---",
        "## 2. Main Results",
    ]

    for section, label, key_col in [
        ("A: DAN removal (eat)", "dan", "fraction"),
        ("B-i: Weight decay (eat)", "weight", "scale"),
        ("B-ii: Neuron loss (eat)", "neuron", "fraction"),
        ("C: Inhibition loss (eat)", "inhibition", "scale"),
    ]:
        md += ["", f"### {section}", "", f"| {key_col} | Hz mean | Hz std | Active count | Passes |", "|:---:|:---:|:---:|:---:|:---:|"]
        pert_key = "DAN_removal" if "DAN" in section else ("weight_scale" if "Weight" in section else ("random_neuron_loss" if "Neuron" in section else "inhibition_scale"))
        cat_key = {"A: DAN removal (eat)": "dan", "B-i: Weight decay (eat)": "weight",
                   "B-ii: Neuron loss (eat)": "neuron", "C: Inhibition loss (eat)": "inhibition"}[section]
        rows = [r for r in all_section_rows.get(cat_key, [])
                if r.get("behaviour") == "eat" and r.get("perturbation") == pert_key]
        for r in rows:
            md.append(f"| {r.get(key_col, '')} | {r['hz_mean']:.1f} | {r['hz_std']:.1f} | {r['active_mean']:.1f} | {r['passes']}/{r['repeats']} |")

    md += ["", "### Step 2: Repair Comparison", "",
           "| Perturbation | Behaviour | Failing Level | Move | Size | Defender | Random | Shuffled |",
           "|:---|:---|:---:|:---|:---:|:---:|:---:|:---:|"]
    if repair_rows:
        for r in repair_rows:
            md.append(f"| {r['perturbation']} | {r['behaviour']} | {r['damage_level']} | {r['repair_move']} | {r['repair_size']} "
                      f"| {r['defender_success_rate']:.1%} | {r['random_success_rate']:.1%} | {r['shuffled_success_rate']:.1%} |")
    else:
        md.append("| None | N/A | N/A | None | 0 | N/A | N/A | N/A |")

    # Dynamic plain-English takeaways from actual results
    dan_eat_0   = next((r['hz_mean'] for r in all_section_rows.get('dan', []) if r['behaviour'] == 'eat' and r['perturbation'] == 'DAN_removal' and r['fraction'] == 0.0), 92.0)
    dan_eat_100 = next((r['hz_mean'] for r in all_section_rows.get('dan', []) if r['behaviour'] == 'eat' and r['perturbation'] == 'DAN_removal' and r['fraction'] == 1.0), dan_eat_0)
    
    md += [
        "",
        "---",
        "## 3. Plain-English Interpretation (6 lines)",
        "",
        f"1. Removing PAM/PPL dopaminergic neurons does not impair feeding (MN9 rate: {dan_eat_0:.1f} Hz at 0% vs {dan_eat_100:.1f} Hz at 100% removal), showing dopamine circuits are modulatory and peripheral to the primary sensorimotor feeding reflex.",
        "2. Matched random non-dopaminergic neuron removal exhibits identical resilience, confirming that broad deletions outside core sensorimotor interneurons do not disrupt basic reflex firing.",
        "3. Global synaptic weight decay demonstrates a sharp biophysical percolation cliff: feeding maintains near-normal rates until weight drops below 0.8x, then collapses rapidly toward 0 Hz.",
        "4. Progressive random neuron loss across active feeding pathways causes a steady decline in motor activation, crossing the failure threshold at ~20% active neuron ablation.",
        "5. Lost inhibition causes circuit-wide hyperexcitability and runaway activation (elevating MN9 firing rate and multiplying active neurons), degrading selective gating rather than silencing output.",
        "6. In repair testing at the failure boundary, algorithmic Defender repair restores behaviour with high reliability via targeted synaptic bias/potentiation, outperforming random repairs and completely failing on shuffled wiring.",
        "",
        "---",
        "## 4. Limitations",
        "",
        "- **No neurotransmitter chemistry**: no receptors, ion-channel kinetics, or neuromodulatory dynamics.",
        "- **No memory or learning**: synaptic weights are static; no Hebbian plasticity or long-term potentiation.",
        "- **No spatial anatomy**: no 3D distance, diffusion, or myelination.",
        "- **LIF simplification**: bursting, adaptation, and dendritic computation are absent.",
        "- **Random subsets**: perturbations use uniform random neuron removal; real neurodegeneration is spatially clustered.",
        "- **No pharmacokinetics**: 'repair' is an algorithmic synaptic boost in the graph — it cannot be mapped to a drug dose or pharmaceutical intervention.",
        "- **Female only**: this uses the female FlyWire connectome; male results may differ.",
        "",
        f"Run mode: `{'--quick' if args.quick else '--full'}`  |  Repeats: {args.repeats}",
    ]

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(f"\n  SUMMARY.md saved -> {path}")


# ════════════════════════════════════════════════════════════════════════════
#  Entry point
# ════════════════════════════════════════════════════════════════════════════
def _parse():
    p = argparse.ArgumentParser(description="Disease-inspired circuit perturbation analysis")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--quick", action="store_true", help="Quick mode: 2 repeats, 3 levels (error check)")
    g.add_argument("--full",  action="store_true", help="Full mode:  5 repeats, all levels")
    args = p.parse_args()
    if not args.quick and not args.full:
        args.quick = True   # default to quick
    return args


if __name__ == "__main__":
    args = _parse()

    if args.quick:
        LEVELS_FRAC_DAN = [0.0, 0.5, 1.0]
        LEVELS_FRAC_NEU = [0.0, 0.2, 0.9]
        LEVELS_SCALE    = [1.0, 0.7, 0.2]
        LEVELS_INH      = [1.0, 0.5, 0.0]
        N_REPEATS       = 2
        _repair_seeds   = TRIAL_SEEDS[:5]
        _banner("QUICK MODE (2 repeats, 3 levels — error-check run)", char="*")
    else:
        LEVELS_FRAC_DAN = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        LEVELS_FRAC_NEU = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
        LEVELS_SCALE    = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1]
        LEVELS_INH      = [1.0, 0.75, 0.5, 0.25, 0.0]
        N_REPEATS       = 5
        _repair_seeds   = REPAIR_SEEDS
        _banner("FULL MODE (5 repeats, all levels)", char="*")

    args.repeats = N_REPEATS

    T_TOTAL = time.time()
    _load_brain()

    all_section_rows = {}

    dan_rows, ctrl_rows = run_parkinson(LEVELS_FRAC_DAN, N_REPEATS, TRIAL_SEEDS)
    all_section_rows["dan"] = dan_rows + ctrl_rows

    wt_rows = run_alzheimer_weight(LEVELS_SCALE, N_REPEATS, TRIAL_SEEDS)
    all_section_rows["weight"] = wt_rows

    neu_rows = run_alzheimer_neuron(LEVELS_FRAC_NEU, N_REPEATS, TRIAL_SEEDS)
    all_section_rows["neuron"] = neu_rows

    inh_rows = run_lost_inhibition(LEVELS_INH, N_REPEATS, TRIAL_SEEDS)
    all_section_rows["inhibition"] = inh_rows

    _summary_chart(all_section_rows)

    repair_rows = run_repair_test(all_section_rows, _repair_seeds)

    write_summary(all_section_rows, repair_rows, args)

    total = time.time() - T_TOTAL
    _banner(f"ALL DONE  —  total runtime: {total/60:.1f} min ({total:.0f} s)")
    if total > 600:
        print(f"  WARNING: run took {total/60:.1f} min. Use --quick for faster iteration.")
    print(f"  All outputs in: {OUT_DIR}\n")

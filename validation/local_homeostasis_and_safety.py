"""
local_homeostasis_and_safety.py
===============================
Principled local cell-autonomous homeostatic plasticity + population/temporal &
multi-behavior safety evaluation across focal hub silencing and DAN/PPL1 loss.

Addresses key methodological and validation gaps:
  1. Replaces greedy/global discrete heuristics with iterative cell-autonomous
     Turrigiano-inspired local homeostatic synaptic scaling (Local-Scale) and
     dual synaptic + intrinsic excitability homeostasis (Local-Homeo), tuned
     strictly on training seeds (10-14 for hubs; Set A 200-209 for DANs) and
     evaluated frozen on disjoint held-out seeds (100-119 / Set B 300-319).
  2. Evaluates recovery beyond scalar MN9/top-50 Hz:
       - Full downstream active-population cosine similarity, Spearman rho, RMSE
       - MN9 temporal dynamics: first-spike latency (ms) and ISI CV
       - Per-stratum recovery (Stratum A, B, C) for PPL1 loss
  3. Collateral multi-behavior safety audit on the compensated connectome:
       - Focal hub repairs tested on refuse_bitter, escape, retreat, turn
       - DAN/PPL1 repairs tested on eat, refuse_bitter, escape

Outputs exclusively to results/homeostasis_v6/ without touching any existing
scripts or baseline results.
"""

import csv
import hashlib
import json
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NRT = os.path.join(ROOT, "neuroredteam")
if NRT not in sys.path:
    sys.path.insert(0, NRT)

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.stats import spearmanr, wilcoxon, binomtest

from brain import Brain, DT
from behaviours import Behaviour, MN9_ID, SUGAR_IDS
from defender_pp import DefenderPP, FEEDBACK_GAIN_STEPS

OUT_DIR = os.path.join(ROOT, "results", "homeostasis_v6")
STRATA_CSV = os.path.join(ROOT, "results", "final_v4", "ppl1_strata_original.csv")

HUB_TUNE_SEEDS = [10, 11, 12, 13, 14]
HUB_EVAL_SEEDS = list(range(100, 120))
HUB_COLL_SEEDS = [100, 101, 102, 103, 104]

DAN_TUNE_SEEDS = [200, 201, 202, 203, 204]
DAN_EVAL_SEEDS = list(range(300, 320))
DAN_COLL_SEEDS = [300, 301, 302, 303, 304]

COLLATERAL_FOR_HUB = ["refuse_bitter", "escape", "retreat", "turn"]
COLLATERAL_FOR_DAN = ["eat", "refuse_bitter", "escape"]


def holm_adjust(pvals):
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m, dtype=float)
    prev = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * p[idx])
        prev = max(prev, val)
        adj[idx] = prev
    return adj.tolist()


def exact_mcnemar(a_pass, b_pass):
    a = np.asarray(a_pass, dtype=bool)
    b = np.asarray(b_pass, dtype=bool)
    both_pass = int(np.sum(a & b))
    only_a = int(np.sum(a & ~b))
    only_b = int(np.sum(~a & b))
    both_fail = int(np.sum(~a & ~b))
    n_disc = only_a + only_b
    p_mcn = 1.0 if n_disc == 0 else float(binomtest(min(only_a, only_b), n_disc, 0.5).pvalue)
    return both_pass, only_a, only_b, both_fail, p_mcn


def paired_wilcoxon(a_vals, b_vals):
    diff = np.asarray(a_vals, dtype=float) - np.asarray(b_vals, dtype=float)
    if np.all(diff == 0):
        return 1.0
    return float(wilcoxon(diff, alternative="two-sided", zero_method="wilcox").pvalue)


def spike_metrics(res, neuron_idx):
    """Extract first-spike latency (ms) and ISI CV for a neuron from spikes=True run."""
    st = res["spike_t"][res["spike_i"] == neuron_idx]
    if st.size == 0:
        return np.nan, np.nan
    st = np.sort(st)
    lat = float(st[0])
    if st.size < 3:
        return lat, np.nan
    isis = np.diff(st)
    mean_isi = float(np.mean(isis))
    cv = float(np.std(isis, ddof=0) / mean_isi) if mean_isi > 0 else np.nan
    return lat, cv


def population_metrics(r_cur, r_ref, universe_idx, excl_set):
    """Compare active rate vectors on universe_idx minus excl_set."""
    nodes = [i for i in universe_idx if i not in excl_set]
    v_cur = np.array([r_cur["active"].get(i, 0.0) for i in nodes], dtype=float)
    v_ref = np.array([r_ref["active"].get(i, 0.0) for i in nodes], dtype=float)
    active_mask = (v_cur > 0) | (v_ref > 0)
    vc, vr = v_cur[active_mask], v_ref[active_mask]
    if vc.size < 3:
        return np.nan, np.nan, np.nan
    nc, nr = float(np.linalg.norm(vc)), float(np.linalg.norm(vr))
    cos = float(np.dot(vc, vr) / (nc * nr)) if (nc > 0 and nr > 0) else 0.0
    rmse = float(np.sqrt(np.mean((vc - vr) ** 2)))
    if np.std(vc) == 0 or np.std(vr) == 0:
        rho = 0.0
    else:
        rho = float(spearmanr(vc, vr).statistic)
    return cos, rho, rmse


def set_brain_weights(b, W_new):
    b.W = W_new
    b._sub_cache.clear()
    b._run_cache.clear()


def tune_local_homeostasis(b, W_real, stim, must_include, lesion, tune_seeds,
                           use_intrinsic=False, n_iters=10, eta_s=0.35, eta_v=1.0,
                           s_min=0.5, s_max=3.5, v_max=6.0):
    """
    Turrigiano-inspired local postsynaptic synaptic scaling (+ optional intrinsic bias).
    Column-wise scaling W[:, j] *= s_vec[j] preserves local E/I balance onto neuron j.
    Adapted strictly on tune_seeds without touching held-out seeds or using global oracle knowledge.
    """
    set_brain_weights(b, W_real)
    stim_set = {int(x) for x in stim}
    r_star = {}
    for s in tune_seeds:
        res = b.run(stim, record=must_include, seed=s)
        for k, v in res["active"].items():
            r_star[k] = r_star.get(k, 0.0) + v / len(tune_seeds)

    active_idx = sorted([k for k, v in r_star.items() if v >= 5.0 and k not in stim_set])
    s_vec = np.ones(b.N, dtype=np.float32)
    dv_dict = {}

    for _ in range(n_iters):
        if np.any(s_vec != 1.0):
            W_tmp = (W_real @ sp.diags(s_vec, format="csr")).tocsr()
        else:
            W_tmp = W_real
        set_brain_weights(b, W_tmp)

        r_cur = {}
        for s in tune_seeds:
            res = b.run(stim, lesion=lesion, bias=dv_dict if dv_dict else None,
                        record=must_include, seed=s)
            for k, v in res["active"].items():
                r_cur[k] = r_cur.get(k, 0.0) + v / len(tune_seeds)

        for j in active_idx:
            rs = r_star[j]
            rj = r_cur.get(j, 0.0)
            rel_err = (rs - rj) / max(rs, 15.0)
            if abs(rs - rj) <= 0.05 * rs:
                continue
            s_vec[j] = float(np.clip(s_vec[j] * np.exp(eta_s * rel_err), s_min, s_max))
            if use_intrinsic:
                if rj < 0.85 * rs:
                    dv_dict[j] = float(np.clip(dv_dict.get(j, 0.0) + eta_v * rel_err, 0.0, v_max))
                elif j in dv_dict and rj > 1.05 * rs:
                    new_v = dv_dict[j] + 0.5 * eta_v * rel_err
                    if new_v <= 0.05:
                        del dv_dict[j]
                    else:
                        dv_dict[j] = float(np.clip(new_v, 0.0, v_max))

    W_final = (W_real @ sp.diags(s_vec, format="csr")).tocsr() if np.any(s_vec != 1.0) else W_real
    set_brain_weights(b, W_real)
    n_scaled = int(np.sum(np.abs(s_vec - 1.0) > 1e-3))
    return W_final, dv_dict, n_scaled, len(dv_dict)


def check_behavior(beh, lesion=(), bias=None, seed=0):
    hz, r = beh.measure(True, lesion=lesion, bias=bias, seed=seed)
    passed = (hz <= beh.off_thr) if beh.expected == "off" else (hz >= beh.on_thr)
    return hz, int(passed)


def run_collateral_suite(b, W_state, lesion, bias, names, seeds, base_row):
    rows = []
    set_brain_weights(b, W_state)
    for bname in names:
        beh = Behaviour(b, bname)
        for s in seeds:
            hz, ok = check_behavior(beh, lesion=lesion, bias=bias, seed=s)
            rows.append({
                **base_row,
                "collateral_behaviour": bname,
                "expected": beh.expected,
                "threshold_hz": beh.off_thr if beh.expected == "off" else beh.on_thr,
                "seed": s,
                "rate_hz": round(hz, 4),
                "pass_flag": ok,
            })
    return rows


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    print("Initializing Brain('female')...")
    b = Brain("female")
    W_real = b.W.copy()
    beh_eat = Behaviour(b, "eat")
    mn9 = int(b.id2idx[MN9_ID])
    sub_eat = b.subnetwork(beh_eat.stim, depth=3, min_syn=5, must_include=beh_eat.readouts)
    eat_excl = {int(x) for x in beh_eat.stim}

    # Build hub lesion sets identically to validation/stroke_lesion_repair.py
    W_sub = W_real[sub_eat][:, sub_eat]
    deg_sub = np.asarray(abs(W_sub).sum(axis=0)).ravel() + np.asarray(abs(W_sub).sum(axis=1)).ravel()
    hub_order = [int(i) for i in sub_eat[np.argsort(-deg_sub)] if i not in beh_eat.protected]
    hub_sets = {
        "hub_1pct": hub_order[:int(round(0.01 * len(sub_eat)))],
        "hub_2pct": hub_order[:int(round(0.02 * len(sub_eat)))],
        "hub_5pct": hub_order[:int(round(0.05 * len(sub_eat)))],
    }

    # Precompute healthy eat baselines (held-out 100-119)
    print("Evaluating healthy eat baselines (100-119)...")
    set_brain_weights(b, W_real)
    healthy_eat = {}
    for s in HUB_EVAL_SEEDS:
        r = b.run(beh_eat.stim, record=beh_eat.readouts, seed=s, spikes=True)
        hz = float(r["rates"][mn9])
        lat, cv = spike_metrics(r, mn9)
        healthy_eat[s] = (hz, lat, cv, r)
    H_eat = float(np.mean([healthy_eat[s][0] for s in HUB_EVAL_SEEDS]))
    print(f"Healthy eat held-out mean H_eat = {H_eat:.2f} Hz; band = [{0.8*H_eat:.2f}, {1.3*H_eat:.2f}] Hz")

    primary_rows = []
    coll_rows = []
    stats_rows = []

    # Collateral baseline on Healthy brain
    coll_rows.extend(run_collateral_suite(
        b, W_real, (), None, COLLATERAL_FOR_HUB, HUB_COLL_SEEDS,
        {"regime": "hub", "damage": "healthy", "arm": "healthy"}
    ))

    # =========================================================================
    # PART 1: FOCAL HUB SILENCING (1%, 2%, 5%)
    # =========================================================================
    for lvl, les_ids in hub_sets.items():
        print(f"\n=== Hub Regime: {lvl} (N={len(les_ids)}) ===")
        W_sc, dv_sc, n_sc1, _ = tune_local_homeostasis(
            b, W_real, beh_eat.stim, [mn9], les_ids, HUB_TUNE_SEEDS, use_intrinsic=False
        )
        print(f"  Tuned Local-Scale: scaled_neurons={n_sc1}")
        W_hm, dv_hm, n_sc2, n_dv2 = tune_local_homeostasis(
            b, W_real, beh_eat.stim, [mn9], les_ids, HUB_TUNE_SEEDS, use_intrinsic=True
        )
        print(f"  Tuned Local-Homeo: scaled_neurons={n_sc2}, intrinsic_bias_neurons={n_dv2}")

        arm_configs = [
            ("none", W_real, None),
            ("local_scale", W_sc, dv_sc if dv_sc else None),
            ("local_homeo", W_hm, dv_hm if dv_hm else None),
        ]
        arm_cache = {}
        for arm_name, W_arm, dv_arm in arm_configs:
            set_brain_weights(b, W_arm)
            arm_cache[arm_name] = []
            for s in HUB_EVAL_SEEDS:
                r = b.run(beh_eat.stim, lesion=les_ids, bias=dv_arm,
                          record=beh_eat.readouts, seed=s, spikes=True)
                hz = float(r["rates"][mn9])
                lat, cv = spike_metrics(r, mn9)
                cos, rho, rmse = population_metrics(r, healthy_eat[s][3], sub_eat, eat_excl)
                in_band = int((0.8 * H_eat <= hz) and (hz <= 1.30 * H_eat))
                over = int(hz > 1.30 * H_eat)
                rec = {
                    "regime": "hub", "damage": lvl, "arm": arm_name, "seed": s,
                    "healthy_ref_hz": round(H_eat, 4), "readout_hz": round(hz, 4),
                    "pct_healthy": round(100.0 * hz / H_eat, 2),
                    "in_band": in_band, "overshoot": over,
                    "latency_ms": round(lat, 2) if not np.isnan(lat) else "",
                    "isi_cv": round(cv, 4) if not np.isnan(cv) else "",
                    "pop_cos": round(cos, 4) if not np.isnan(cos) else "",
                    "pop_rho": round(rho, 4) if not np.isnan(rho) else "",
                    "pop_rmse_hz": round(rmse, 4) if not np.isnan(rmse) else "",
                    "stratum_A_pct": "", "stratum_B_pct": "", "stratum_C_pct": "",
                }
                primary_rows.append(rec)
                arm_cache[arm_name].append(rec)

            m_hz = np.mean([x["readout_hz"] for x in arm_cache[arm_name]])
            k_pass = sum(x["in_band"] for x in arm_cache[arm_name])
            m_cos = np.nanmean([x["pop_cos"] for x in arm_cache[arm_name] if x["pop_cos"] != ""])
            print(f"  {arm_name:12s}: MN9={m_hz:5.1f} Hz ({k_pass}/20 in-band), pop_cos={m_cos:.3f}")

            coll_rows.extend(run_collateral_suite(
                b, W_arm, les_ids, dv_arm, COLLATERAL_FOR_HUB, HUB_COLL_SEEDS,
                {"regime": "hub", "damage": lvl, "arm": arm_name}
            ))

        # Paired tests vs none
        none_recs = arm_cache["none"]
        fam = []
        for arm_name in ("local_scale", "local_homeo"):
            a_recs = arm_cache[arm_name]
            assert [x["seed"] for x in a_recs] == [x["seed"] for x in none_recs]
            p_w = paired_wilcoxon([x["readout_hz"] for x in a_recs], [x["readout_hz"] for x in none_recs])
            bp, oa, ob, bf, p_m = exact_mcnemar([x["in_band"] for x in a_recs], [x["in_band"] for x in none_recs])
            fam.append((arm_name, p_w, p_m, f"{bp}/{oa}/{ob}/{bf}",
                        np.mean([x["readout_hz"] for x in a_recs]), sum(x["in_band"] for x in a_recs),
                        np.mean([x["readout_hz"] for x in none_recs]), sum(x["in_band"] for x in none_recs)))
        pwh = holm_adjust([x[1] for x in fam])
        pmh = holm_adjust([x[2] for x in fam])
        for i, row in enumerate(fam):
            stats_rows.append({
                "regime": "hub", "damage": lvl, "comparison": f"{row[0]} vs none", "n": len(HUB_EVAL_SEEDS),
                "a_mean_hz": round(row[4], 3), "a_pass_k": row[5],
                "b_mean_hz": round(row[6], 3), "b_pass_k": row[7],
                "counts_bp_oa_ob_bf": row[3], "p_wilcoxon": row[1], "p_wilcoxon_holm": pwh[i],
                "p_mcnemar": row[2], "p_mcnemar_holm": pmh[i],
            })

    set_brain_weights(b, W_real)

    # =========================================================================
    # PART 2: CELL-CLASS LOSS (PPL1 100% AND DIFFUSE DAN 50%, SET B 300-319)
    # =========================================================================
    all_dan = [int(x) for x in b.by_type(regex="PAM.*|PPL.*|PPM.*|PAL.*")]
    ppl1 = [int(x) for x in b.by_type(regex="PPL1.*")]
    clusters = {
        "PPL1": ppl1,
        "PPL2": [int(x) for x in b.by_type(regex="PPL2.*")],
        "PPM": [int(x) for x in b.by_type(regex="PPM.*")],
        "PAM": [int(x) for x in b.by_type(regex="PAM.*")],
        "PAL": [int(x) for x in b.by_type(regex="PAL.*")],
    }
    sdf_strata = pd.read_csv(STRATA_CSV)
    ppl1_top50 = [int(x) for x in sdf_strata["target_idx"].tolist()]
    stratum_A = [int(x) for x in sdf_strata[sdf_strata["stratum"] == "A"]["target_idx"].tolist()]
    stratum_B = [int(x) for x in sdf_strata[sdf_strata["stratum"] == "B"]["target_idx"].tolist()]
    stratum_C = [int(x) for x in sdf_strata[sdf_strata["stratum"] == "C"]["target_idx"].tolist()]

    # Diffuse DAN top-50 targets (matching neuroredteam/defender_pp.py)
    w_dan_out = np.asarray(abs(W_real[all_dan]).sum(axis=0)).ravel()
    dan_set = set(all_dan)
    cand_t = [int(i) for i in np.argsort(-w_dan_out) if int(i) not in dan_set]
    diff_top50 = cand_t[:50]
    dan_50_lesion = [int(x) for idx, x in enumerate(all_dan) if idx % 2 == 0]
    # PPL1 50% (first 8) and 100% (all 16) matching validation/defender_pp_ppl1_v3.py
    ppl1_50_lesion = ppl1[:len(ppl1) // 2]
    ppl1_100_lesion = ppl1

    sub_dan = b.subnetwork(all_dan, depth=3, min_syn=5, must_include=list(set(ppl1_top50 + diff_top50)))

    print("\nEvaluating healthy DAN baselines (Set B 300-319)...")
    healthy_dan = {}
    for s in DAN_EVAL_SEEDS:
        r = b.run(all_dan, record=list(set(ppl1_top50 + diff_top50)), seed=s, spikes=True)
        healthy_dan[s] = r
    H_diff = float(np.mean([np.mean([healthy_dan[s]["rates"][t] for t in diff_top50]) for s in DAN_EVAL_SEEDS]))
    H_ppl1 = float(np.mean([np.mean([healthy_dan[s]["rates"][t] for t in ppl1_top50]) for s in DAN_EVAL_SEEDS]))
    h_A = float(np.mean([np.mean([healthy_dan[s]["rates"][t] for t in stratum_A]) for s in DAN_EVAL_SEEDS]))
    h_B = float(np.mean([np.mean([healthy_dan[s]["rates"][t] for t in stratum_B]) for s in DAN_EVAL_SEEDS]))
    h_C = float(np.mean([np.mean([healthy_dan[s]["rates"][t] for t in stratum_C]) for s in DAN_EVAL_SEEDS]))
    print(f"Healthy DAN held-out Set B: H_diff={H_diff:.2f} Hz, H_ppl1={H_ppl1:.2f} Hz (A={h_A:.2f}, B={h_B:.2f}, C={h_C:.2f})")

    coll_rows.extend(run_collateral_suite(
        b, W_real, (), None, COLLATERAL_FOR_DAN, DAN_COLL_SEEDS,
        {"regime": "dan", "damage": "healthy", "arm": "healthy"}
    ))

    dan_scenarios = [
        ("all_dan_50", dan_50_lesion, diff_top50, H_diff, False),
        ("PPL1_100", ppl1_100_lesion, ppl1_top50, H_ppl1, True),
    ]

    for dmg_name, les_dan, targets, H_ref, use_tbias_router in dan_scenarios:
        print(f"\n=== DAN Regime: {dmg_name} (lesioned={len(les_dan)}) ===")
        W_sc, dv_sc, n_sc1, _ = tune_local_homeostasis(
            b, W_real, all_dan, targets, les_dan, DAN_TUNE_SEEDS, use_intrinsic=False
        )
        print(f"  Tuned Local-Scale: scaled_neurons={n_sc1}")
        W_hm, dv_hm, n_sc2, n_dv2 = tune_local_homeostasis(
            b, W_real, all_dan, targets, les_dan, DAN_TUNE_SEEDS, use_intrinsic=True
        )
        print(f"  Tuned Local-Homeo: scaled_neurons={n_sc2}, intrinsic_bias_neurons={n_dv2}")

        les_set = set(les_dan)
        surv_dan = [int(i) for i in all_dan if i not in les_set]
        dpp = DefenderPP(b, all_dan=all_dan, clusters=clusters, top50=targets)

        # Tune per-seed router gain (matching paper: feedback_gain for all_dan_50, feedback_gain+Target_bias for PPL1_100)
        def eval_global_router(s):
            extra_bias = {int(t): 6.0 for t in targets} if use_tbias_router else None
            lo, hi = 0.95 * H_ref, 1.30 * H_ref
            best_g, best_r = 1.0, None
            for g in FEEDBACK_GAIN_STEPS:
                wk = {int(i): float(g) for i in surv_dan} if g != 1.0 else None
                r = b.run(all_dan, lesion=les_dan, weaken=wk, bias=extra_bias, record=targets, seed=s)
                hz = float(np.mean([r["rates"][t] for t in targets]))
                if hz > hi:
                    if best_r is None:
                        best_g, best_r = float(g), r
                    break
                best_g, best_r = float(g), r
                if hz >= lo:
                    break
            wk = {int(i): best_g for i in surv_dan} if best_g != 1.0 else None
            return best_g, wk, extra_bias, best_r

        arm_cache = {"none": [], "global_router": [], "local_scale": [], "local_homeo": []}
        # Evaluate none, local_scale, local_homeo
        for arm_name, W_arm, dv_arm in [
            ("none", W_real, None),
            ("local_scale", W_sc, None),
            ("local_homeo", W_hm, dv_hm if dv_hm else None),
        ]:
            set_brain_weights(b, W_arm)
            for s in DAN_EVAL_SEEDS:
                r = b.run(all_dan, lesion=les_dan, bias=dv_arm, record=targets, seed=s, spikes=True)
                hz = float(np.mean([r["rates"][t] for t in targets]))
                cos, rho, rmse = population_metrics(r, healthy_dan[s], sub_dan, dan_set)
                in_band = int((0.8 * H_ref <= hz) and (hz <= 1.30 * H_ref))
                over = int(hz > 1.30 * H_ref)
                sA = 100.0 * np.mean([r["rates"][t] for t in stratum_A]) / h_A if dmg_name == "PPL1_100" else np.nan
                sB = 100.0 * np.mean([r["rates"][t] for t in stratum_B]) / h_B if dmg_name == "PPL1_100" else np.nan
                sC = 100.0 * np.mean([r["rates"][t] for t in stratum_C]) / h_C if dmg_name == "PPL1_100" else np.nan
                rec = {
                    "regime": "dan", "damage": dmg_name, "arm": arm_name, "seed": s,
                    "healthy_ref_hz": round(H_ref, 4), "readout_hz": round(hz, 4),
                    "pct_healthy": round(100.0 * hz / H_ref, 2),
                    "in_band": in_band, "overshoot": over,
                    "latency_ms": "", "isi_cv": "",
                    "pop_cos": round(cos, 4) if not np.isnan(cos) else "",
                    "pop_rho": round(rho, 4) if not np.isnan(rho) else "",
                    "pop_rmse_hz": round(rmse, 4) if not np.isnan(rmse) else "",
                    "stratum_A_pct": round(sA, 2) if not np.isnan(sA) else "",
                    "stratum_B_pct": round(sB, 2) if not np.isnan(sB) else "",
                    "stratum_C_pct": round(sC, 2) if not np.isnan(sC) else "",
                }
                primary_rows.append(rec)
                arm_cache[arm_name].append(rec)

            coll_rows.extend(run_collateral_suite(
                b, W_arm, les_dan, dv_arm, COLLATERAL_FOR_DAN, DAN_COLL_SEEDS,
                {"regime": "dan", "damage": dmg_name, "arm": arm_name}
            ))

        # Global Router
        set_brain_weights(b, W_real)
        router_g_rep = None
        for s in DAN_EVAL_SEEDS:
            g_chosen, wk_r, ex_bias, r = eval_global_router(s)
            if s == DAN_EVAL_SEEDS[0]:
                router_g_rep = (wk_r, ex_bias)
            hz = float(np.mean([r["rates"][t] for t in targets]))
            cos, rho, rmse = population_metrics(r, healthy_dan[s], sub_dan, dan_set)
            in_band = int((0.8 * H_ref <= hz) and (hz <= 1.30 * H_ref))
            over = int(hz > 1.30 * H_ref)
            sA = 100.0 * np.mean([r["rates"][t] for t in stratum_A]) / h_A if dmg_name == "PPL1_100" else np.nan
            sB = 100.0 * np.mean([r["rates"][t] for t in stratum_B]) / h_B if dmg_name == "PPL1_100" else np.nan
            sC = 100.0 * np.mean([r["rates"][t] for t in stratum_C]) / h_C if dmg_name == "PPL1_100" else np.nan
            rec = {
                "regime": "dan", "damage": dmg_name, "arm": "global_router", "seed": s,
                "healthy_ref_hz": round(H_ref, 4), "readout_hz": round(hz, 4),
                "pct_healthy": round(100.0 * hz / H_ref, 2),
                "in_band": in_band, "overshoot": over,
                "latency_ms": "", "isi_cv": "",
                "pop_cos": round(cos, 4) if not np.isnan(cos) else "",
                "pop_rho": round(rho, 4) if not np.isnan(rho) else "",
                "pop_rmse_hz": round(rmse, 4) if not np.isnan(rmse) else "",
                "stratum_A_pct": round(sA, 2) if not np.isnan(sA) else "",
                "stratum_B_pct": round(sB, 2) if not np.isnan(sB) else "",
                "stratum_C_pct": round(sC, 2) if not np.isnan(sC) else "",
            }
            primary_rows.append(rec)
            arm_cache["global_router"].append(rec)

        # Collateral check for Global Router using row-scaled matrix representative gain
        wk_r0, ex_bias0 = router_g_rep
        if wk_r0:
            row_sc = np.ones(b.N, dtype=np.float32)
            for idx_k, gv in wk_r0.items():
                row_sc[idx_k] = float(gv)
            W_router_rep = (sp.diags(row_sc, format="csr") @ W_real).tocsr()
        else:
            W_router_rep = W_real
        coll_rows.extend(run_collateral_suite(
            b, W_router_rep, les_dan, ex_bias0, COLLATERAL_FOR_DAN, DAN_COLL_SEEDS,
            {"regime": "dan", "damage": dmg_name, "arm": "global_router"}
        ))
        set_brain_weights(b, W_real)

        for arm_name in ("none", "global_router", "local_scale", "local_homeo"):
            recs = arm_cache[arm_name]
            m_hz = np.mean([x["readout_hz"] for x in recs])
            k_p = sum(x["in_band"] for x in recs)
            m_cos = np.nanmean([x["pop_cos"] for x in recs if x["pop_cos"] != ""])
            extra = ""
            if dmg_name == "PPL1_100":
                mA = np.mean([x["stratum_A_pct"] for x in recs])
                mB = np.mean([x["stratum_B_pct"] for x in recs])
                mC = np.mean([x["stratum_C_pct"] for x in recs])
                extra = f" | Strata A={mA:.1f}%, B={mB:.1f}%, C={mC:.1f}%"
            print(f"  {arm_name:14s}: rate={m_hz:5.1f} Hz ({k_p}/20), pop_cos={m_cos:.3f}{extra}")

        # Paired tests: local_homeo vs none and local_homeo vs global_router, local_scale vs none
        fam = []
        pairs = [("local_scale", "none"), ("local_homeo", "none"), ("local_homeo", "global_router")]
        for a_name, b_name in pairs:
            ar, br = arm_cache[a_name], arm_cache[b_name]
            p_w = paired_wilcoxon([x["readout_hz"] for x in ar], [x["readout_hz"] for x in br])
            bp, oa, ob, bf, p_m = exact_mcnemar([x["in_band"] for x in ar], [x["in_band"] for x in br])
            fam.append((f"{a_name} vs {b_name}", p_w, p_m, f"{bp}/{oa}/{ob}/{bf}",
                        np.mean([x["readout_hz"] for x in ar]), sum(x["in_band"] for x in ar),
                        np.mean([x["readout_hz"] for x in br]), sum(x["in_band"] for x in br)))
        pwh = holm_adjust([x[1] for x in fam])
        pmh = holm_adjust([x[2] for x in fam])
        for i, row in enumerate(fam):
            stats_rows.append({
                "regime": "dan", "damage": dmg_name, "comparison": row[0], "n": len(DAN_EVAL_SEEDS),
                "a_mean_hz": round(row[4], 3), "a_pass_k": row[5],
                "b_mean_hz": round(row[6], 3), "b_pass_k": row[7],
                "counts_bp_oa_ob_bf": row[3], "p_wilcoxon": row[1], "p_wilcoxon_holm": pwh[i],
                "p_mcnemar": row[2], "p_mcnemar_holm": pmh[i],
            })

    # Write CSV outputs
    p_csv = os.path.join(OUT_DIR, "primary_per_seed_v6.csv")
    c_csv = os.path.join(OUT_DIR, "collateral_safety_v6.csv")
    s_csv = os.path.join(OUT_DIR, "paired_stats_v6.csv")
    pd.DataFrame(primary_rows).to_csv(p_csv, index=False)
    pd.DataFrame(coll_rows).to_csv(c_csv, index=False)
    pd.DataFrame(stats_rows).to_csv(s_csv, index=False)

    print("\n=== SUMMARY: PRIMARY + POPULATION METRICS ===")
    dfp = pd.DataFrame(primary_rows)
    for (reg, dmg, arm), grp in dfp.groupby(["regime", "damage", "arm"], sort=False):
        cos_v = pd.to_numeric(grp["pop_cos"], errors="coerce")
        rmse_v = pd.to_numeric(grp["pop_rmse_hz"], errors="coerce")
        lat_v = pd.to_numeric(grp["latency_ms"], errors="coerce")
        line = (f"{reg:4s} {dmg:10s} {arm:14s} | n={len(grp)} rate={grp['readout_hz'].mean():5.1f}+/-{grp['readout_hz'].std(ddof=0):4.1f} Hz "
                f"pass={int(grp['in_band'].sum()):2d}/20 over={int(grp['overshoot'].sum()):2d} | cos={cos_v.mean():.3f} rmse={rmse_v.mean():.1f}")
        if not np.isnan(lat_v.mean()):
            line += f" lat={lat_v.mean():.1f}ms"
        if dmg == "PPL1_100":
            line += f" | A={pd.to_numeric(grp['stratum_A_pct']).mean():.1f}% B={pd.to_numeric(grp['stratum_B_pct']).mean():.1f}% C={pd.to_numeric(grp['stratum_C_pct']).mean():.1f}%"
        print(line)

    print("\n=== SUMMARY: COLLATERAL MULTI-BEHAVIOR SAFETY ===")
    dfc = pd.DataFrame(coll_rows)
    piv = dfc.groupby(["regime", "damage", "arm", "collateral_behaviour"], sort=False).agg(
        mean_hz=("rate_hz", "mean"), pass_k=("pass_flag", "sum"), n=("pass_flag", "count")
    ).reset_index()
    print(piv.to_string(index=False))

    print("\n=== PAIRED STATS ===")
    print(pd.DataFrame(stats_rows).to_string(index=False))

    manifest = {
        "runtime_seconds": round(time.time() - t0, 1),
        "outputs": {os.path.basename(p): hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (p_csv, c_csv, s_csv)},
    }
    open(os.path.join(OUT_DIR, "MANIFEST.json"), "w", encoding="utf-8").write(json.dumps(manifest, indent=2))
    print(f"\nCompleted cleanly in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()

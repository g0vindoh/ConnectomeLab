"""
scientific_upgrades_v7.py
=========================
Phase-7 scientific strengthening suite across Female FlyWire v783 & MaleCNS v1.0:

  Exp 1 — Safety-Constrained & Dual-Context Local Homeostasis (Female hub_2pct):
    Tests whether protecting the motor output (protected_motor_homeo) or
    co-adapting across BOTH sugar-ON (eat) and sugar+bitter (refuse_bitter)
    contexts (dual_context_homeo) preserves bitter gating without sacrificing
    feeding rescue (held-out seeds 100-119 eat n=20; 100-109 refuse_bitter n=10).

  Exp 2 — Continuous Graded Synaptic Attenuation (Female 2% vs. Male 2% & 4%):
    Replaces binary silencing with continuous partial output weakening
    loss_frac in {0.00, 0.25, 0.50, 0.75, 1.00}, tracing female monotonic
    collapse vs. male disinhibition surge across partial damage.

  Exp 3 — Cross-Sex Generalization of Local Homeostasis (MaleCNS 4% hub collapse):
    Evaluates none, local_scale, and protected_motor_homeo tuned on seeds 10-12
    and tested on held-out seeds 100-109 (n=10) at MaleCNS 4% hub collapse.

  Exp 4 — Sign-Aware Causal Bottleneck Ranking (signed_1hop & signed_2hop_norm):
    Contrasts sign-aware causal drive against unsigned active_2hop (from v6)
    on Female eat (n=10) and Male eat (n=5), plus documents the structural upper
    bound (ratio 0.148 < 0.20) for Active-Ctrl non-DAN matching.

Outputs exclusively to results/validation_v7/.
"""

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
from scipy.stats import wilcoxon, binomtest

from brain import Brain
from behaviours import Behaviour, MN9_ID

OUT_DIR = os.path.join(ROOT, "results", "validation_v7")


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


def paired_wilcoxon(a_vals, b_vals):
    diff = np.asarray(a_vals, dtype=float) - np.asarray(b_vals, dtype=float)
    if np.all(diff == 0):
        return 1.0
    return float(wilcoxon(diff, alternative="two-sided", zero_method="wilcox").pvalue)


def exact_mcnemar(a_pass, b_pass):
    a = np.asarray(a_pass, dtype=bool)
    b = np.asarray(b_pass, dtype=bool)
    bp = int(np.sum(a & b))
    oa = int(np.sum(a & ~b))
    ob = int(np.sum(~a & b))
    bf = int(np.sum(~a & ~b))
    n_disc = oa + ob
    p_mcn = 1.0 if n_disc == 0 else float(binomtest(min(oa, ob), n_disc, 0.5).pvalue)
    return bp, oa, ob, bf, p_mcn


def set_brain_weights(b, W_new):
    b.W = W_new
    b._sub_cache.clear()
    b._run_cache.clear()


def pop_cosine(r_cur, r_ref, universe, excl_set):
    nodes = [i for i in universe if i not in excl_set]
    vc = np.array([r_cur["active"].get(i, 0.0) for i in nodes], dtype=float)
    vr = np.array([r_ref["active"].get(i, 0.0) for i in nodes], dtype=float)
    m = (vc > 0) | (vr > 0)
    vc, vr = vc[m], vr[m]
    if vc.size < 3:
        return np.nan, np.nan
    nc, nr = float(np.linalg.norm(vc)), float(np.linalg.norm(vr))
    cos = float(np.dot(vc, vr) / (nc * nr)) if (nc > 0 and nr > 0) else 0.0
    rmse = float(np.sqrt(np.mean((vc - vr) ** 2)))
    return cos, rmse


def tune_homeostasis_variant(
    b, W_real, beh_eat, beh_bitter, lesion, tune_seeds, mode,
    n_iters=10, eta_s=0.35, eta_v=1.0, s_min=0.5, s_max=3.5, v_max=6.0
):
    """
    Tune local postsynaptic homeostasis under one of three regimes:
      - 'local_homeo': unconstrained scaling + intrinsic bias on active neurons
      - 'protected_motor_homeo': forbids postsynaptic scaling & intrinsic bias on readout (MN9)
      - 'dual_context_homeo': protects MN9 AND jointly matches sugar-ON & sugar+bitter setpoints
      - 'local_scale': pure postsynaptic scaling (no intrinsic bias)
    """
    set_brain_weights(b, W_real)
    ro_set = set(int(x) for x in beh_eat.readouts)
    stim_eat_set = set(int(x) for x in beh_eat.stim)
    stim_all_set = stim_eat_set | (set(int(x) for x in beh_bitter.stim) if beh_bitter else set())

    r_star_eat = {}
    for s in tune_seeds:
        res = b.run(beh_eat.stim, record=beh_eat.readouts, seed=s)
        for k, v in res["active"].items():
            r_star_eat[k] = r_star_eat.get(k, 0.0) + v / len(tune_seeds)

    r_star_bit = {}
    if mode == "dual_context_homeo" and beh_bitter is not None:
        for s in tune_seeds:
            res = b.run(beh_bitter.stim, record=beh_bitter.readouts, seed=s)
            for k, v in res["active"].items():
                r_star_bit[k] = r_star_bit.get(k, 0.0) + v / len(tune_seeds)

    active_idx = sorted([
        k for k in set(r_star_eat.keys()) | set(r_star_bit.keys())
        if max(r_star_eat.get(k, 0.0), r_star_bit.get(k, 0.0)) >= 5.0 and k not in stim_all_set
    ])

    protect_motor = mode in ("protected_motor_homeo", "dual_context_homeo")
    use_intrinsic = mode in ("local_homeo", "protected_motor_homeo", "dual_context_homeo")
    s_vec = np.ones(b.N, dtype=np.float32)
    dv_dict = {}

    for _ in range(n_iters):
        W_tmp = (W_real @ sp.diags(s_vec, format="csr")).tocsr() if np.any(s_vec != 1.0) else W_real
        set_brain_weights(b, W_tmp)

        r_cur_eat = {}
        for s in tune_seeds:
            res = b.run(beh_eat.stim, lesion=lesion, bias=dv_dict if dv_dict else None,
                        record=beh_eat.readouts, seed=s)
            for k, v in res["active"].items():
                r_cur_eat[k] = r_cur_eat.get(k, 0.0) + v / len(tune_seeds)

        r_cur_bit = {}
        if mode == "dual_context_homeo" and beh_bitter is not None:
            for s in tune_seeds:
                res = b.run(beh_bitter.stim, lesion=lesion, bias=dv_dict if dv_dict else None,
                            record=beh_bitter.readouts, seed=s)
                for k, v in res["active"].items():
                    r_cur_bit[k] = r_cur_bit.get(k, 0.0) + v / len(tune_seeds)

        for j in active_idx:
            if protect_motor and j in ro_set:
                continue
            rs_e = r_star_eat.get(j, 0.0)
            rj_e = r_cur_eat.get(j, 0.0)
            err_e = (rs_e - rj_e) / max(rs_e, 15.0)

            if mode == "dual_context_homeo":
                rs_b = r_star_bit.get(j, 0.0)
                rj_b = r_cur_bit.get(j, 0.0)
                # Penalize upward drift in bitter context (e.g., spurious MN9 / pre-motor drive)
                err_b = (rs_b - rj_b) / max(rs_b, 15.0)
                err = err_e + 1.5 * err_b
            else:
                if abs(rs_e - rj_e) <= 0.05 * max(rs_e, 1.0):
                    continue
                err = err_e

            s_vec[j] = float(np.clip(s_vec[j] * np.exp(eta_s * err), s_min, s_max))
            if use_intrinsic:
                if err > 0.05:
                    dv_dict[j] = float(np.clip(dv_dict.get(j, 0.0) + eta_v * err, 0.0, v_max))
                elif j in dv_dict and err < -0.05:
                    new_v = dv_dict[j] + eta_v * err
                    if new_v <= 0.05:
                        del dv_dict[j]
                    else:
                        dv_dict[j] = float(np.clip(new_v, 0.0, v_max))

    W_final = (W_real @ sp.diags(s_vec, format="csr")).tocsr() if np.any(s_vec != 1.0) else W_real
    set_brain_weights(b, W_real)
    return W_final, dv_dict


def hub_list(brain, W_real, beh, frac):
    sub = brain.subnetwork(beh.stim, depth=beh.sim.get("depth", 3), min_syn=beh.sim.get("min_syn", 5), must_include=beh.readouts)
    W_sub = W_real[sub][:, sub]
    deg = np.asarray(abs(W_sub).sum(axis=0)).ravel() + np.asarray(abs(W_sub).sum(axis=1)).ravel()
    prot = set(int(x) for x in beh.protected)
    order = [int(i) for i in sub[np.argsort(-deg)] if i not in prot]
    return sub, order[:int(round(frac * len(sub)))]


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)

    # =========================================================================
    # FEMALE EXPERIMENTS
    # =========================================================================
    print("=== Loading Female Brain (FlyWire v783) ===")
    bf = Brain("female")
    Wf_real = bf.W.copy()
    f_eat = Behaviour(bf, "eat")
    f_bit = Behaviour(bf, "refuse_bitter")
    sub_f_eat, f_hub2 = hub_list(bf, Wf_real, f_eat, 0.02)
    f_excl = set(int(x) for x in f_eat.stim)

    f_eval_20 = list(range(100, 120))
    f_eval_10 = list(range(100, 110))
    f_tune = [10, 11, 12, 13, 14]

    healthy_f = {s: bf.run(f_eat.stim, record=f_eat.readouts, seed=s) for s in f_eval_20}
    H_f = float(np.mean([healthy_f[s]["rates"][f_eat.readouts[0]] for s in f_eval_20]))
    print(f"Female healthy eat H={H_f:.2f} Hz, 2% hubs N={len(f_hub2)}")

    # --- EXP 1: Safety-Constrained & Dual-Context Homeostasis (Female hub_2pct) ---
    print("\n--- EXP 1: Homeostasis-vs-Gating on Female hub_2pct ---")
    exp1_rows = []
    exp1_stats = []
    arms_spec = [
        ("none", Wf_real, None),
    ]
    for mode in ("local_homeo", "protected_motor_homeo", "dual_context_homeo"):
        W_m, dv_m = tune_homeostasis_variant(bf, Wf_real, f_eat, f_bit, f_hub2, f_tune, mode)
        arms_spec.append((mode, W_m, dv_m if dv_m else None))

    arm_eat_res, arm_bit_res = {}, {}
    for aname, W_arm, dv_arm in arms_spec:
        set_brain_weights(bf, W_arm)
        e_rates, e_pass, b_rates, b_pass, cos_l = [], [], [], [], []
        for s in f_eval_20:
            r = bf.run(f_eat.stim, lesion=f_hub2, bias=dv_arm, record=f_eat.readouts, seed=s)
            hz = float(r["rates"][f_eat.readouts[0]])
            ok = int((0.8 * H_f <= hz) and (hz <= 1.30 * H_f))
            cos, rmse = pop_cosine(r, healthy_f[s], sub_f_eat, f_excl)
            e_rates.append(hz); e_pass.append(ok); cos_l.append(cos)
            rb_hz, rb_ok = np.nan, ""
            if s in f_eval_10:
                rb_r = bf.run(f_bit.stim, lesion=f_hub2, bias=dv_arm, record=f_bit.readouts, seed=s)
                rb_hz = float(rb_r["rates"][f_bit.readouts[0]])
                rb_ok = int(rb_hz <= f_bit.off_thr)
                b_rates.append(rb_hz); b_pass.append(rb_ok)
            exp1_rows.append({
                "sex": "female", "damage": "hub_2pct", "arm": aname, "seed": s,
                "eat_hz": round(hz, 3), "eat_in_band": ok,
                "pop_cos": round(cos, 4), "pop_rmse_hz": round(rmse, 3),
                "bitter_hz": round(rb_hz, 3) if not np.isnan(rb_hz) else "",
                "bitter_pass_le10": rb_ok,
            })
        arm_eat_res[aname] = (e_rates, e_pass)
        arm_bit_res[aname] = (b_rates, b_pass)
        both_safe = sum(int(e_pass[i] == 1 and b_pass[i] == 1) for i in range(len(f_eval_10)))
        print(f"  {aname:22s}: eat={np.mean(e_rates):5.1f}+/-{np.std(e_rates,ddof=0):4.1f} Hz ({sum(e_pass):2d}/20), "
              f"bitter={np.mean(b_rates):5.1f} Hz ({sum(b_pass):2d}/10), cos={np.mean(cos_l):.3f}, safe_joint={both_safe}/10")

    set_brain_weights(bf, Wf_real)
    # Stats vs none & local_homeo
    fam_e = []
    for a, b_cmp in [("protected_motor_homeo", "none"), ("dual_context_homeo", "none"), ("dual_context_homeo", "local_homeo")]:
        pw_e = paired_wilcoxon(arm_eat_res[a][0], arm_eat_res[b_cmp][0])
        bp, oa, ob, bf_c, pm_e = exact_mcnemar(arm_eat_res[a][1], arm_eat_res[b_cmp][1])
        pw_b = paired_wilcoxon(arm_bit_res[a][0], arm_bit_res[b_cmp][0])
        bpb, oab, obb, bfb, pm_b = exact_mcnemar(arm_bit_res[a][1], arm_bit_res[b_cmp][1])
        fam_e.append((f"{a} vs {b_cmp}", pw_e, pm_e, f"{bp}/{oa}/{ob}/{bf_c}", pw_b, pm_b, f"{bpb}/{oab}/{obb}/{bfb}"))
    pwh_e = holm_adjust([x[1] for x in fam_e])
    pmh_e = holm_adjust([x[2] for x in fam_e])
    pmh_b = holm_adjust([x[5] for x in fam_e])
    for i, row in enumerate(fam_e):
        exp1_stats.append({
            "comparison": row[0],
            "eat_pW": row[1], "eat_pW_holm": pwh_e[i], "eat_counts": row[3], "eat_pMcN_holm": pmh_e[i],
            "bitter_pW": row[4], "bitter_counts": row[6], "bitter_pMcN_holm": pmh_b[i],
        })

    # --- EXP 2A: Graded Attenuation Female 2% Hubs (n=10) ---
    print("\n--- EXP 2A: Graded Attenuation Female 2% Hubs (seeds 100-109, n=10) ---")
    graded_rows = []
    for loss_f in (0.0, 0.25, 0.50, 0.75, 1.00):
        wk = {idx_h: 1.0 - loss_f for idx_h in f_hub2} if loss_f > 0 else None
        vals = []
        for s in f_eval_10:
            r = bf.run(f_eat.stim, weaken=wk, record=f_eat.readouts, seed=s)
            hz = float(r["rates"][f_eat.readouts[0]])
            vals.append(hz)
            graded_rows.append({"sex": "female", "hub_pct": "2pct", "n_hubs": len(f_hub2), "loss_frac": loss_f, "seed": s, "mn9_hz": round(hz, 3)})
        print(f"  female 2% loss={loss_f:4.2f}: MN9={np.mean(vals):6.1f}+/-{np.std(vals,ddof=0):4.1f} Hz")

    # --- EXP 4A: Sign-Aware Causal Ranking Female (n=10) ---
    print("\n--- EXP 4A: Sign-Aware vs Unsigned Ranking Female eat (seeds 100-109, n=10) ---")
    cent_rows = []
    loc_f = {int(g): i for i, g in enumerate(sub_f_eat)}
    ro_f = [loc_f[int(f_eat.readouts[0])]]
    W_sub_f = Wf_real[sub_f_eat][:, sub_f_eat].astype(float)
    r10_f = bf.run(f_eat.stim, record=f_eat.readouts, seed=10)
    rates_f = np.array([r10_f["active"].get(int(g), 0.0) for g in sub_f_eat])
    c1_s = np.asarray(W_sub_f[:, ro_f].sum(axis=1)).ravel()
    c2_s = np.asarray(W_sub_f @ c1_s).ravel()
    norm_ratio = float(np.max(np.abs(c1_s)) / max(np.max(np.abs(c2_s)), 1e-9))
    s1_f = np.maximum(0.0, rates_f * c1_s)
    s2n_f = np.maximum(0.0, rates_f * (c1_s + 0.5 * norm_ratio * c2_s))
    prot_f = set(int(x) for x in f_eat.protected)
    valid_f = [i for i, g in enumerate(sub_f_eat) if int(g) not in prot_f]
    for mname, score in [("signed_1hop", s1_f), ("signed_2hop_norm", s2n_f)]:
        ord_ids = [int(sub_f_eat[i]) for i in sorted(valid_f, key=lambda i: -score[i])]
        for N in (1, 3, 10, 50):
            vals = []
            for s in f_eval_10:
                hz = float(bf.run(f_eat.stim, lesion=ord_ids[:N], record=f_eat.readouts, seed=s)["rates"][f_eat.readouts[0]])
                vals.append(hz)
                cent_rows.append({"circuit": "female_eat", "method": mname, "n_lesioned": N, "seed": s, "readout_hz": round(hz, 3), "collapsed": int(hz <= 10.0)})
            print(f"  female {mname:18s} N={N:2d}: {np.mean(vals):5.1f}+/-{np.std(vals,ddof=0):4.1f} Hz | collapse={sum(v<=10 for v in vals)}/10")

    # Active-Ctrl structural ceiling documentation
    all_dan = [int(x) for x in bf.by_type(regex="PAM.*|PPL.*|PPM.*|PAL.*")]
    dan_set = set(all_dan)
    r_dan = bf.run(all_dan, record=all_dan[:5], seed=200)
    non_dan = sorted([v for k, v in r_dan["active"].items() if k not in dan_set], reverse=True)
    dan_m = float(np.mean([r_dan["active"].get(d, 0.0) for d in all_dan]))
    top345_m = float(np.mean(non_dan[:345]))
    print(f"\n[Active-Ctrl Structural Bound] Seed 200 DAN mean={dan_m:.2f} Hz; top-345 non-DAN mean={top345_m:.2f} Hz; max_ratio={top345_m/dan_m:.4f}")

    del bf

    # =========================================================================
    # MALE EXPERIMENTS (MaleCNS v1.0)
    # =========================================================================
    print("\n=== Loading Male Brain (MaleCNS v1.0) ===")
    bm = Brain("male")
    Wm_real = bm.W.copy()
    m_eat = Behaviour(bm, "eat")
    sub_m_eat, m_hub2 = hub_list(bm, Wm_real, m_eat, 0.02)
    _, m_hub4 = hub_list(bm, Wm_real, m_eat, 0.04)
    m_excl = set(int(x) for x in m_eat.stim)

    m_eval_10 = list(range(100, 110))
    m_eval_5 = list(range(100, 105))
    m_tune = [10, 11, 12]

    healthy_m = {s: bm.run(m_eat.stim, record=m_eat.readouts, seed=s) for s in m_eval_10}
    H_m = float(np.mean([healthy_m[s]["rates"][m_eat.readouts[0]] for s in m_eval_10]))
    print(f"Male healthy eat (100-109) H_m={H_m:.2f} Hz, 2% hubs N={len(m_hub2)}, 4% hubs N={len(m_hub4)}")

    # --- EXP 2B: Graded Attenuation Male 2% & 4% Hubs (n=5) ---
    print("\n--- EXP 2B: Graded Attenuation Male 2% & 4% Hubs (seeds 100-104, n=5) ---")
    for lbl, hub_ids in [("2pct", m_hub2), ("4pct", m_hub4)]:
        for loss_f in (0.0, 0.25, 0.50, 0.75, 1.00):
            wk = {idx_h: 1.0 - loss_f for idx_h in hub_ids} if loss_f > 0 else None
            vals = []
            for s in m_eval_5:
                hz = float(bm.run(m_eat.stim, weaken=wk, record=m_eat.readouts, seed=s)["rates"][m_eat.readouts[0]])
                vals.append(hz)
                graded_rows.append({"sex": "male", "hub_pct": lbl, "n_hubs": len(hub_ids), "loss_frac": loss_f, "seed": s, "mn9_hz": round(hz, 3)})
            print(f"  male {lbl} loss={loss_f:4.2f}: MN9={np.mean(vals):6.1f}+/-{np.std(vals,ddof=0):4.1f} Hz")

    # --- EXP 3: Cross-Sex Homeostasis on MaleCNS 4% Collapse (n=10) ---
    print("\n--- EXP 3: Cross-Sex Local Homeostasis on MaleCNS hub_4pct (seeds 100-109, n=10) ---")
    Wm_sc, dvm_sc = tune_homeostasis_variant(bm, Wm_real, m_eat, None, m_hub4, m_tune, "local_scale", n_iters=8)
    Wm_pm, dvm_pm = tune_homeostasis_variant(bm, Wm_real, m_eat, None, m_hub4, m_tune, "protected_motor_homeo", n_iters=8)

    male_res = {}
    for aname, W_arm, dv_arm in [
        ("none", Wm_real, None),
        ("local_scale", Wm_sc, dvm_sc if dvm_sc else None),
        ("protected_motor_homeo", Wm_pm, dvm_pm if dvm_pm else None),
    ]:
        set_brain_weights(bm, W_arm)
        m_rates, m_pass, m_cos = [], [], []
        for s in m_eval_10:
            r = bm.run(m_eat.stim, lesion=m_hub4, bias=dv_arm, record=m_eat.readouts, seed=s)
            hz = float(r["rates"][m_eat.readouts[0]])
            ok = int((0.8 * H_m <= hz) and (hz <= 1.30 * H_m))
            cos, rmse = pop_cosine(r, healthy_m[s], sub_m_eat, m_excl)
            m_rates.append(hz); m_pass.append(ok); m_cos.append(cos)
            exp1_rows.append({
                "sex": "male", "damage": "hub_4pct", "arm": aname, "seed": s,
                "eat_hz": round(hz, 3), "eat_in_band": ok,
                "pop_cos": round(cos, 4), "pop_rmse_hz": round(rmse, 3),
                "bitter_hz": "", "bitter_pass_le10": "",
            })
        male_res[aname] = (m_rates, m_pass)
        print(f"  male {aname:22s}: eat={np.mean(m_rates):5.1f}+/-{np.std(m_rates,ddof=0):4.1f} Hz ({sum(m_pass):2d}/10), cos={np.mean(m_cos):.3f}")
    set_brain_weights(bm, Wm_real)

    # --- EXP 4B: Sign-Aware Causal Ranking Male (n=5) ---
    print("\n--- EXP 4B: Sign-Aware Ranking Male eat (seeds 100-104, n=5) ---")
    loc_m = {int(g): i for i, g in enumerate(sub_m_eat)}
    ro_m = [loc_m[int(m_eat.readouts[0])]]
    W_sub_m = Wm_real[sub_m_eat][:, sub_m_eat].astype(float)
    r10_m = bm.run(m_eat.stim, record=m_eat.readouts, seed=10)
    rates_m = np.array([r10_m["active"].get(int(g), 0.0) for g in sub_m_eat])
    c1_sm = np.asarray(W_sub_m[:, ro_m].sum(axis=1)).ravel()
    c2_sm = np.asarray(W_sub_m @ c1_sm).ravel()
    norm_ratio_m = float(np.max(np.abs(c1_sm)) / max(np.max(np.abs(c2_sm)), 1e-9))
    s1_m = np.maximum(0.0, rates_m * c1_sm)
    s2n_m = np.maximum(0.0, rates_m * (c1_sm + 0.5 * norm_ratio_m * c2_sm))
    prot_m = set(int(x) for x in m_eat.protected)
    valid_m = [i for i, g in enumerate(sub_m_eat) if int(g) not in prot_m]
    for mname, score in [("signed_1hop", s1_m), ("signed_2hop_norm", s2n_m)]:
        ord_ids = [int(sub_m_eat[i]) for i in sorted(valid_m, key=lambda i: -score[i])]
        for N in (1, 3, 10, 50):
            vals = []
            for s in m_eval_5:
                hz = float(bm.run(m_eat.stim, lesion=ord_ids[:N], record=m_eat.readouts, seed=s)["rates"][m_eat.readouts[0]])
                vals.append(hz)
                cent_rows.append({"circuit": "male_eat", "method": mname, "n_lesioned": N, "seed": s, "readout_hz": round(hz, 3), "collapsed": int(hz <= 10.0)})
            print(f"  male {mname:18s} N={N:2d}: {np.mean(vals):5.1f}+/-{np.std(vals,ddof=0):4.1f} Hz | collapse={sum(v<=10 for v in vals)}/5")

    # Save CSVs
    p1 = os.path.join(OUT_DIR, "homeostasis_cross_sex_v7.csv")
    p2 = os.path.join(OUT_DIR, "homeostasis_stats_v7.csv")
    p3 = os.path.join(OUT_DIR, "graded_attenuation_v7.csv")
    p4 = os.path.join(OUT_DIR, "signed_centrality_v7.csv")
    pd.DataFrame(exp1_rows).to_csv(p1, index=False)
    pd.DataFrame(exp1_stats).to_csv(p2, index=False)
    pd.DataFrame(graded_rows).to_csv(p3, index=False)
    pd.DataFrame(cent_rows).to_csv(p4, index=False)

    manifest = {
        "runtime_seconds": round(time.time() - t0, 1),
        "active_ctrl_ceiling": {"dan_mean_hz": round(dan_m, 2), "top345_non_dan_hz": round(top345_m, 2), "max_ratio": round(top345_m / dan_m, 4)},
        "outputs": {os.path.basename(p): hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (p1, p2, p3, p4)},
    }
    open(os.path.join(OUT_DIR, "MANIFEST.json"), "w", encoding="utf-8").write(json.dumps(manifest, indent=2))
    print("\n=== EXP 1 PAIRED STATS ===")
    print(pd.DataFrame(exp1_stats).to_string(index=False))
    print(f"\nCompleted cleanly in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()

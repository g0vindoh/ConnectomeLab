"""
finalize_v8_analyses.py
=======================
Completes the remaining statistical and mechanistic loose ends before manuscript writing:

  Part A — Complete Signed Causal Centrality Stats (all 3 circuits symmetric):
    - Evaluates signed_1hop and signed_2hop_norm on female_escape (n=5, seeds 100-104)
      to match female_eat and male_eat in validation_v7.
    - Computes paired two-sided Wilcoxon, exact McNemar, and Holm-adjusted p-values
      comparing signed_1hop and signed_2hop_norm against total_degree, pagerank, and
      random from validation_v6/centrality_vulnerability_v6.csv (asserting identical
      ordered seeds and exact n).

  Part B — Cellular & Circuit Dissection of the hub_2pct Eating-vs-Bitter Conflict:
    - Inspects how many of the 263 female 2% degree hubs are excitatory vs inhibitory,
      and how many project directly onto MN9.
    - Compares pre-motor neuron firing rates & net synaptic drive onto MN9 under
      refuse_bitter (sugar+bitter) across healthy, hub_2pct none, and hub_2pct
      protected_motor_homeo (tuning on 10-14, probing held-out seed 100).

Outputs exclusively to results/validation_v8/.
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
from scipy.stats import wilcoxon, binomtest

from brain import Brain
from behaviours import Behaviour, MN9_ID
from scientific_upgrades_v7 import (
    holm_adjust, paired_wilcoxon, exact_mcnemar,
    tune_homeostasis_variant, hub_list, set_brain_weights,
)

V6_CENT = os.path.join(ROOT, "results", "validation_v6", "centrality_vulnerability_v6.csv")
V7_CENT = os.path.join(ROOT, "results", "validation_v7", "signed_centrality_v7.csv")
OUT_DIR = os.path.join(ROOT, "results", "validation_v8")


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)

    print("=== Loading Female Brain (FlyWire v783) ===")
    bf = Brain("female")
    Wf_real = bf.W.copy()
    f_eat = Behaviour(bf, "eat")
    f_bit = Behaviour(bf, "refuse_bitter")
    f_esc = Behaviour(bf, "escape")
    mn9 = int(bf.id2idx[MN9_ID])

    # -------------------------------------------------------------------------
    # PART A1: Evaluate signed_1hop & signed_2hop_norm on female_escape (n=5)
    # -------------------------------------------------------------------------
    print("\n--- Part A1: Signed Causal Ranking on female_escape (seeds 100-104, n=5) ---")
    sub_esc = bf.subnetwork(f_esc.stim, depth=3, min_syn=5, must_include=f_esc.readouts)
    loc_e = {int(g): i for i, g in enumerate(sub_esc)}
    ro_e = [loc_e[int(r)] for r in f_esc.readouts if int(r) in loc_e]
    W_sub_e = Wf_real[sub_esc][:, sub_esc].astype(float)
    r10_e = bf.run(f_esc.stim, record=f_esc.readouts, seed=10)
    rates_e = np.array([r10_e["active"].get(int(g), 0.0) for g in sub_esc])

    c1_e = np.asarray(W_sub_e[:, ro_e].sum(axis=1)).ravel()
    c2_e = np.asarray(W_sub_e @ c1_e).ravel()
    nr_e = float(np.max(np.abs(c1_e)) / max(np.max(np.abs(c2_e)), 1e-9))
    s1_e = np.maximum(0.0, rates_e * c1_e)
    s2n_e = np.maximum(0.0, rates_e * (c1_e + 0.5 * nr_e * c2_e))
    prot_e = set(int(x) for x in f_esc.protected)
    valid_e = [i for i, g in enumerate(sub_esc) if int(g) not in prot_e]

    esc_signed_rows = []
    esc_seeds = list(range(100, 105))
    n_1pct_e = int(round(0.01 * len(sub_esc)))
    for mname, score in [("signed_1hop", s1_e), ("signed_2hop_norm", s2n_e)]:
        ord_ids = [int(sub_esc[i]) for i in sorted(valid_e, key=lambda i: -score[i])]
        for N in (1, 3, 10, 50, n_1pct_e):
            vals = []
            for s in esc_seeds:
                r = bf.run(f_esc.stim, lesion=ord_ids[:N], record=f_esc.readouts, seed=s)
                hz = float(np.mean([r["rates"][ro] for ro in f_esc.readouts]))
                vals.append(hz)
                esc_signed_rows.append({
                    "circuit": "female_escape", "method": mname, "n_lesioned": N,
                    "seed": s, "readout_hz": round(hz, 3), "collapsed": int(hz <= f_esc.off_thr),
                })
            print(f"  female_escape {mname:18s} N={N:3d}: {np.mean(vals):5.1f}+/-{np.std(vals,ddof=0):4.1f} Hz | collapse={sum(v<=f_esc.off_thr for v in vals)}/5")

    esc_df = pd.DataFrame(esc_signed_rows)
    esc_csv = os.path.join(OUT_DIR, "female_escape_signed_v8.csv")
    esc_df.to_csv(esc_csv, index=False)

    # -------------------------------------------------------------------------
    # PART A2: Unified Signed vs Topological Paired Statistics (all 3 circuits)
    # -------------------------------------------------------------------------
    print("\n--- Part A2: Paired Statistics for signed_1hop & signed_2hop_norm vs Baselines ---")
    v6_df = pd.read_csv(V6_CENT)
    v7_df = pd.read_csv(V7_CENT)

    # Standardize collapsed column across v6 & v7 & esc_df
    v6_std = v6_df.rename(columns={"collapsed_le_thr": "collapsed"})[["circuit", "method", "n_lesioned", "seed", "readout_hz", "collapsed"]]
    signed_all = pd.concat([v7_df, esc_df], ignore_index=True)

    stats_rows = []
    for circuit in ("female_eat", "female_escape", "male_eat"):
        sub_s = signed_all[signed_all["circuit"] == circuit]
        sub_v6 = v6_std[v6_std["circuit"] == circuit]
        common_N = sorted(set(sub_s["n_lesioned"].unique()) & set(sub_v6["n_lesioned"].unique()))
        for N in common_N:
            fam = []
            for s_method in ("signed_1hop", "signed_2hop_norm"):
                a = sub_s[(sub_s["method"] == s_method) & (sub_s["n_lesioned"] == N)].sort_values("seed")
                for b_method in ("total_degree", "pagerank", "random"):
                    b = sub_v6[(sub_v6["method"] == b_method) & (sub_v6["n_lesioned"] == N)].sort_values("seed")
                    assert list(a["seed"]) == list(b["seed"]), f"Seed mismatch {circuit} {N} {s_method} vs {b_method}"
                    assert len(a) in (5, 10)
                    pw = paired_wilcoxon(a["readout_hz"].values, b["readout_hz"].values)
                    bp, oa, ob, bf_cnt, pm = exact_mcnemar(a["collapsed"].values, b["collapsed"].values)
                    fam.append((
                        f"{s_method} vs {b_method}", len(a),
                        float(a["readout_hz"].mean()), int(a["collapsed"].sum()),
                        float(b["readout_hz"].mean()), int(b["collapsed"].sum()),
                        f"{bp}/{oa}/{ob}/{bf_cnt}", pw, pm,
                    ))
            pwh = holm_adjust([x[7] for x in fam])
            pmh = holm_adjust([x[8] for x in fam])
            for idx_f, row in enumerate(fam):
                stats_rows.append({
                    "circuit": circuit, "n_lesioned": N, "n": row[1], "comparison": row[0],
                    "a_mean_hz": round(row[2], 2), "a_collapse_k": row[3],
                    "b_mean_hz": round(row[4], 2), "b_collapse_k": row[5],
                    "counts_bp_oa_ob_bf": row[6],
                    "p_wilcoxon": row[7], "p_wilcoxon_holm": pwh[idx_f],
                    "p_mcnemar": row[8], "p_mcnemar_holm": pmh[idx_f],
                })

    stats_df = pd.DataFrame(stats_rows)
    stats_csv = os.path.join(OUT_DIR, "signed_centrality_stats_v8.csv")
    stats_df.to_csv(stats_csv, index=False)
    print(stats_df[stats_df["comparison"].str.startswith("signed_1hop")].to_string(index=False))

    # -------------------------------------------------------------------------
    # PART B: Cellular Dissection of hub_2pct Feeding-vs-Bitter Conflict
    # -------------------------------------------------------------------------
    print("\n--- Part B: Cellular Dissection of hub_2pct Conflict ---")
    sub_eat, f_hub2 = hub_list(bf, Wf_real, f_eat, 0.02)
    hub_out_sum = np.array([float(Wf_real[h, :].sum()) for h in f_hub2])
    hub_mn9_w = np.array([float(Wf_real[h, mn9]) for h in f_hub2])
    n_exc_hubs = int(np.sum(hub_out_sum > 0))
    n_inh_hubs = int(np.sum(hub_out_sum < 0))
    n_dir_exc_mn9 = int(np.sum(hub_mn9_w > 0))
    n_dir_inh_mn9 = int(np.sum(hub_mn9_w < 0))
    print(f"Female hub_2pct (N={len(f_hub2)}): exc_hubs={n_exc_hubs}, inh_hubs={n_inh_hubs}, "
          f"direct_exc_to_MN9={n_dir_exc_mn9} (sum={hub_mn9_w[hub_mn9_w>0].sum():.0f}), "
          f"direct_inh_to_MN9={n_dir_inh_mn9} (sum={hub_mn9_w[hub_mn9_w<0].sum():.0f})")

    # Compare protected_motor_homeo pre-motor inputs onto MN9 under refuse_bitter (seed 100)
    set_brain_weights(bf, Wf_real)
    r_bit_healthy = bf.run(f_bit.stim, record=[mn9], seed=100)
    r_bit_dam = bf.run(f_bit.stim, lesion=f_hub2, record=[mn9], seed=100)

    W_pm, dv_pm = tune_homeostasis_variant(bf, Wf_real, f_eat, f_bit, f_hub2, [10, 11, 12, 13, 14], "protected_motor_homeo")
    set_brain_weights(bf, W_pm)
    r_bit_pm = bf.run(f_bit.stim, lesion=f_hub2, bias=dv_pm, record=[mn9], seed=100)
    set_brain_weights(bf, Wf_real)

    mn9_col_orig = np.asarray(Wf_real[:, mn9].toarray()).ravel()
    mn9_col_pm = np.asarray(W_pm[:, mn9].toarray()).ravel()
    pre_all = np.flatnonzero(mn9_col_orig != 0)
    hub2_set = set(f_hub2)

    pre_rows = []
    for i in pre_all:
        if i in hub2_set:
            continue
        rh = float(r_bit_healthy["active"].get(int(i), 0.0))
        rd = float(r_bit_dam["active"].get(int(i), 0.0))
        rp = float(r_bit_pm["active"].get(int(i), 0.0))
        w0 = float(mn9_col_orig[i])
        wp = float(mn9_col_pm[i])
        if max(rh, rd, rp) > 0:
            pre_rows.append({
                "neuron_idx": int(i),
                "cell_type": bf.type_of(i),
                "w_to_mn9_orig": w0,
                "w_to_mn9_pm": wp,
                "bias_mv": round(float(dv_pm.get(int(i), 0.0)), 3),
                "bit_healthy_hz": round(rh, 1),
                "bit_dam_hz": round(rd, 1),
                "bit_pm_hz": round(rp, 1),
                "drive_dam": round(rd * w0, 1),
                "drive_pm": round(rp * wp, 1),
                "delta_drive_pm": round(rp * wp - rd * w0, 1),
            })

    pre_df = pd.DataFrame(pre_rows).sort_values("delta_drive_pm", ascending=False)
    pre_csv = os.path.join(OUT_DIR, "bitter_escape_drivers_v8.csv")
    pre_df.to_csv(pre_csv, index=False)

    tot_dam_exc = float(pre_df[pre_df["w_to_mn9_orig"] > 0]["drive_dam"].sum())
    tot_dam_inh = float(pre_df[pre_df["w_to_mn9_orig"] < 0]["drive_dam"].sum())
    tot_pm_exc = float(pre_df[pre_df["w_to_mn9_orig"] > 0]["drive_pm"].sum())
    tot_pm_inh = float(pre_df[pre_df["w_to_mn9_orig"] < 0]["drive_pm"].sum())
    print(f"Seed 100 refuse_bitter MN9={r_bit_pm['rates'][mn9]:.1f} Hz (damaged={r_bit_dam['rates'][mn9]:.1f}, healthy={r_bit_healthy['rates'][mn9]:.1f})")
    print(f"Total pre-motor drive onto MN9 during sugar+bitter:")
    print(f"  Damaged : exc=+{tot_dam_exc:.1f}, inh={tot_dam_inh:.1f}, net={tot_dam_exc+tot_dam_inh:+.1f}")
    print(f"  PM-Homeo: exc=+{tot_pm_exc:.1f}, inh={tot_pm_inh:.1f}, net={tot_pm_exc+tot_pm_inh:+.1f}")
    print("\nTop 10 excitatory / disinhibitory contributors to bitter breakthrough (protected_motor_homeo):")
    print(pre_df.head(10).to_string(index=False))

    summary_json = {
        "runtime_seconds": round(time.time() - t0, 1),
        "hub_2pct_composition": {
            "total": len(f_hub2), "exc_hubs": n_exc_hubs, "inh_hubs": n_inh_hubs,
            "direct_exc_to_mn9": n_dir_exc_mn9, "direct_inh_to_mn9": n_dir_inh_mn9,
        },
        "bitter_premotor_drive_seed100": {
            "dam_exc": round(tot_dam_exc, 1), "dam_inh": round(tot_dam_inh, 1), "dam_net": round(tot_dam_exc + tot_dam_inh, 1),
            "pm_exc": round(tot_pm_exc, 1), "pm_inh": round(tot_pm_inh, 1), "pm_net": round(tot_pm_exc + tot_pm_inh, 1),
        },
        "outputs": {
            os.path.basename(p): hashlib.sha256(open(p, "rb").read()).hexdigest()
            for p in (esc_csv, stats_csv, pre_csv)
        },
    }
    open(os.path.join(OUT_DIR, "MANIFEST.json"), "w", encoding="utf-8").write(json.dumps(summary_json, indent=2))
    print(f"\nCompleted cleanly in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()

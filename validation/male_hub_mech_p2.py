"""
male_hub_mech_p2.py — PART 2 (Single-Neuron & Subset Tests) & PART 3b (MN9-Only Random)
========================================================================================
Saves per-seed CSVs to results/male_cns/mechanism/.
"""

import os
import subprocess
import sys
import time
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from neuroredteam.brain import Brain
from neuroredteam.behaviours import Behaviour

OUT_DIR = os.path.join(ROOT, "results", "male_cns", "mechanism")
os.makedirs(OUT_DIR, exist_ok=True)


def main():
    t0 = time.time()
    git_commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT).decode().strip()

    b_m = Brain(sex="male")
    beh_m = Behaviour(b_m, "eat")
    sub_m = b_m.subnetwork(beh_m.stim, depth=3, min_syn=5, must_include=beh_m.readouts)
    W_sub_m = b_m.W[sub_m][:, sub_m]
    deg_m = np.asarray(abs(W_sub_m).sum(axis=0)).ravel() + np.asarray(abs(W_sub_m).sum(axis=1)).ravel()
    hub_m = [int(i) for i in sub_m[np.argsort(-deg_m)] if i not in beh_m.protected]
    stim_set = set(int(x) for x in beh_m.stim)
    elig_no_grn = [int(i) for i in sub_m if i not in beh_m.protected and i not in stim_set]
    elig_mn9_only = [int(i) for i in sub_m if i not in beh_m.protected]

    n1 = int(round(0.01 * len(sub_m)))
    n2 = int(round(0.02 * len(sub_m)))
    hub1 = hub_m[:n1]
    hub2 = hub_m[:n2]
    dn_idx = b_m.id2idx[10135]

    df_1b = pd.read_csv(os.path.join(OUT_DIR, "part1b_top20_marginal.csv"))
    df_1c = pd.read_csv(os.path.join(OUT_DIR, "part1c_inh_2pct_direct_mn9.csv"))
    top10_marg = [int(x) for x in df_1b["idx"].head(10).tolist()]
    top20_marg = [int(x) for x in df_1b["idx"].tolist()]
    if dn_idx not in top20_marg:
        top20_marg.append(dn_idx)
    inh_direct = [int(x) for x in df_1c["idx"].tolist()]

    # 2a. Sanity check: reproduce hub 2% = 211.00 +/- 7.39 Hz per seed
    saved_hub = pd.read_csv(os.path.join(ROOT, "results", "male_cns", "male_hub_lesions_100_119.csv"))
    old2 = saved_hub[saved_hub["lesion_pct"] == "2%"].sort_values("seed")["mn9_hz"].values
    r_2a = [float(b_m.run(stimulate=beh_m.stim, lesion=hub2, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 120)]
    max_diff = float(np.max(np.abs(np.array(r_2a) - old2)))
    assert max_diff < 1e-3, f"2a sanity check failed: max_diff={max_diff}"
    print(f"2a SANITY CHECK PASS: hub 2% = {np.mean(r_2a):.2f} +/- {np.std(r_2a, ddof=0):.2f} Hz (max_diff={max_diff:.6f})")

    # 2b-2g. Subset tests (20 seeds 100-119)
    arms = [
        ("2a_full_2pct", hub2, r_2a),
        ("2b_dnge031_only", [dn_idx], None),
        ("2c_2pct_minus_dng", [i for i in hub2 if i != dn_idx], None),
        ("2d_1pct_plus_dng", hub1 + ([dn_idx] if dn_idx not in hub1 else []), None),
        ("2e_2pct_minus_top10marg", [i for i in hub2 if i not in set(top10_marg)], None),
        ("2f_only_top10marg", top10_marg, None),
        ("2g_only_inh_direct_mn9", inh_direct, None),
    ]

    p2_rows = []
    unique_sizes = set()
    for name, les, pre_r in arms:
        rlist = pre_r if pre_r is not None else [
            float(b_m.run(stimulate=beh_m.stim, lesion=les, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0))
            for s in range(100, 120)
        ]
        unique_sizes.add(len(les))
        print(f"  {name:24s} (N={len(les):3d}): {np.mean(rlist):6.2f} +/- {np.std(rlist, ddof=0):5.2f} Hz")
        for s, hz in zip(range(100, 120), rlist):
            p2_rows.append({"seed": s, "arm": name, "n_lesioned": len(les), "mn9_hz": hz, "lesion_rng_seed": -1, "sim_seed": s, "git_commit": git_commit})

    # 2i. Random controls for each unique subset size (excluding MN9 + 17 GRNs)
    print("\n=== 2i. RANDOM CONTROLS FOR SUBSET SIZES ===")
    for N in sorted(unique_sizes):
        rlist = []
        for s in range(100, 120):
            lseed = s * 10000 + N
            rng = np.random.default_rng(lseed)
            rles = rng.choice(elig_no_grn, size=N, replace=False).tolist()
            hz = float(b_m.run(stimulate=beh_m.stim, lesion=rles, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0))
            rlist.append(hz)
            p2_rows.append({"seed": s, "arm": f"2i_rand_N{N}", "n_lesioned": N, "mn9_hz": hz, "lesion_rng_seed": lseed, "sim_seed": s, "git_commit": git_commit})
        print(f"  2i_rand_N{N:<4d}            (N={N:3d}): {np.mean(rlist):6.2f} +/- {np.std(rlist, ddof=0):5.2f} Hz")

    pd.DataFrame(p2_rows).to_csv(os.path.join(OUT_DIR, "part2_subset_tests_per_seed.csv"), index=False)

    # 2h. Leave-one-out sweep over top20_marg (10 seeds 100-109, then top-3 on all 20)
    print("\n=== 2h. LEAVE-ONE-OUT SWEEP (2% MINUS 1 NEURON, SEEDS 100-109) ===")
    base_10 = float(np.mean(r_2a[:10]))
    loo_rows = []
    for idx in top20_marg:
        les = [i for i in hub2 if i != idx]
        r10 = [float(b_m.run(stimulate=beh_m.stim, lesion=les, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 110)]
        m10 = float(np.mean(r10))
        bid = int(b_m.ids[idx])
        tp = df_1b.loc[df_1b["idx"] == idx, "type"].iloc[0] if idx in df_1b["idx"].values else "DNge031"
        loo_rows.append({"idx": idx, "bodyId": bid, "type": tp, "mean_10seeds": m10, "delta_vs_2pct": m10 - base_10, "abs_delta": abs(m10 - base_10), "r10": r10})
    loo_rows.sort(key=lambda x: -x["abs_delta"])
    for r in loo_rows[:10]:
        print(f"  LOO bodyId={r['bodyId']:6d} ({r['type']:10s}): mean10={r['mean_10seeds']:6.2f} | delta={r['delta_vs_2pct']:+6.2f} Hz")

    # Top-3 LOO on all 20 seeds
    for r in loo_rows[:3]:
        les = [i for i in hub2 if i != r["idx"]]
        r_tail = [float(b_m.run(stimulate=beh_m.stim, lesion=les, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(110, 120)]
        r20 = r["r10"] + r_tail
        r["mean_20seeds"] = float(np.mean(r20))
        r["sd_20seeds"] = float(np.std(r20, ddof=0))
        r["delta_20seeds"] = r["mean_20seeds"] - float(np.mean(r_2a))
        print(f"  TOP-3 LOO 20-seed bodyId={r['bodyId']} ({r['type']}): {r['mean_20seeds']:.2f} +/- {r['sd_20seeds']:.2f} Hz (delta={r['delta_20seeds']:+.2f})")

    df_loo = pd.DataFrame([{k: v for k, v in r.items() if k != "r10"} for r in loo_rows])
    df_loo.to_csv(os.path.join(OUT_DIR, "part2h_loo_sweep.csv"), index=False)

    # 3b. Male random 1-5% with female MN9-only exclusion
    print("\n=== 3b. MALE RANDOM 1-5% WITH MN9-ONLY EXCLUSION (SEEDS 100-119) ===")
    p3b_rows = []
    for pct in [1, 2, 3, 4, 5]:
        N = int(round((pct / 100.0) * len(sub_m)))
        rlist = []
        grn_hits = 0
        for s in range(100, 120):
            lseed = s * 1000 + pct
            rng = np.random.default_rng(lseed)
            rles = rng.choice(elig_mn9_only, size=N, replace=False).tolist()
            grn_hits += sum(1 for x in rles if x in stim_set)
            hz = float(b_m.run(stimulate=beh_m.stim, lesion=rles, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0))
            rlist.append(hz)
            p3b_rows.append({"pct": f"{pct}%", "n_lesioned": N, "seed": s, "mn9_hz": hz, "lesion_rng_seed": lseed, "sim_seed": s, "git_commit": git_commit})
        print(f"  Male rand (MN9-only) {pct}% (N={N}, GRN_hits={grn_hits}): {np.mean(rlist):.2f} +/- {np.std(rlist, ddof=0):.2f} Hz")
    pd.DataFrame(p3b_rows).to_csv(os.path.join(OUT_DIR, "part3b_male_rand_mn9only_per_seed.csv"), index=False)
    print(f"\nTotal Part 2 + 3b runtime: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()

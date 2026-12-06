"""
male_hub_diag_cd.py — PART C (Mechanism Tests) & PART D (Female/Male Gaps)
===========================================================================
Saves all per-seed and statistical CSVs under results/male_cns/diagnosis/.
"""

import os
import sys
import time
import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from neuroredteam.brain import Brain
from neuroredteam.behaviours import Behaviour

OUT_DIR = os.path.join(ROOT, "results", "male_cns", "diagnosis")
os.makedirs(OUT_DIR, exist_ok=True)


def holm_adjust(pvals):
    m = len(pvals)
    pvals = np.asarray(pvals, dtype=float)
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    rmax = 0.0
    for rk, idx in enumerate(order):
        val = min(1.0, pvals[idx] * (m - rk))
        rmax = max(rmax, val)
        adj[idx] = rmax
    return adj.tolist()


def paired_wilcoxon(a, b):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    nz = diff[np.abs(diff) >= 1e-12]
    if len(nz) == 0:
        return 1.0, "all_zero"
    method = "approx" if len(np.unique(np.abs(nz))) < len(nz) else "exact"
    _, p = wilcoxon(diff, alternative="two-sided", zero_method="wilcox", method=method)
    return float(p), method


def exact_mcnemar(pa, pb):
    pa, pb = np.asarray(pa, dtype=bool), np.asarray(pb, dtype=bool)
    bp = int(np.sum(pa & pb))
    oa = int(np.sum(pa & ~pb))
    ob = int(np.sum(~pa & pb))
    bf = int(np.sum(~pa & ~pb))
    nd = oa + ob
    p = 1.0 if nd == 0 else float(binomtest(oa, nd, 0.5, alternative="two-sided").pvalue)
    return p, bp, oa, ob, bf


def main():
    t0 = time.time()
    b_m = Brain(sex="male")
    beh_m = Behaviour(b_m, "eat")
    sub_m = b_m.subnetwork(beh_m.stim, depth=3, min_syn=5, must_include=beh_m.readouts)
    W_sub_m = b_m.W[sub_m][:, sub_m]
    deg_m = np.asarray(abs(W_sub_m).sum(axis=0)).ravel() + np.asarray(abs(W_sub_m).sum(axis=1)).ravel()
    hub_m = [int(i) for i in sub_m[np.argsort(-deg_m)] if i not in beh_m.protected]
    stim_set = set(int(x) for x in beh_m.stim)
    elig_rand = [int(i) for i in sub_m if i not in beh_m.protected and i not in stim_set]
    row_signs = np.asarray(b_m.W.sum(axis=1)).ravel()

    # =========================================================================
    # C1. Reproduce male hub 1%, 2%, 3% per seed (100-119)
    # =========================================================================
    print("\n=== C1. REPRODUCE MALE HUB 1%, 2%, 3% ===")
    saved_hub = pd.read_csv(os.path.join(ROOT, "results", "male_cns", "male_hub_lesions_100_119.csv"))
    c1_cache = {}
    for pct in [1, 2, 3]:
        N = int(round((pct / 100.0) * len(sub_m)))
        les = hub_m[:N]
        rates = [float(b_m.run(stimulate=beh_m.stim, lesion=les, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 120)]
        c1_cache[pct] = rates
        if pct in (1, 2):
            old = saved_hub[saved_hub["lesion_pct"] == f"{pct}%"].sort_values("seed")["mn9_hz"].values
            max_diff = float(np.max(np.abs(np.array(rates) - old)))
            assert max_diff < 1e-3, f"C1 mismatch at {pct}%: max_diff={max_diff}"
            print(f"  Hub {pct}% (N={N}): mean={np.mean(rates):.2f} +/- {np.std(rates, ddof=0):.2f} Hz | max_diff={max_diff:.6f} (PASS)")
        else:
            print(f"  Hub {pct}% (N={N}): mean={np.mean(rates):.2f} +/- {np.std(rates, ddof=0):.2f} Hz")

    # =========================================================================
    # C2. Dissection of 2% set (seeds 100-119)
    # =========================================================================
    print("\n=== C2. DISSECTION OF 2% HUB SET (SEEDS 100-119) ===")
    n1 = int(round(0.01 * len(sub_m)))
    n2 = int(round(0.02 * len(sub_m)))
    hub2 = hub_m[:n2]
    hub2_no_inh = [i for i in hub2 if row_signs[i] >= 0]
    hub2_only_inh = [i for i in hub2 if row_signs[i] < 0]
    marg_1to2 = hub_m[n1:n2]
    hub1 = hub_m[:n1]
    elig_after_1 = [i for i in elig_rand if i not in set(hub1)]

    c2_rows = []
    for lbl, rlist in [
        ("a_full_2pct", c1_cache[2]),
        ("b_2pct_minus_inh", [float(b_m.run(stimulate=beh_m.stim, lesion=hub2_no_inh, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 120)]),
        ("c_only_inh_of_2pct", [float(b_m.run(stimulate=beh_m.stim, lesion=hub2_only_inh, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 120)]),
        ("d_only_marginal_1to2", [float(b_m.run(stimulate=beh_m.stim, lesion=marg_1to2, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 120)]),
        ("e_1pct_plus_rand464", [float(b_m.run(stimulate=beh_m.stim, lesion=hub1 + np.random.default_rng(s * 1000 + 2).choice(elig_after_1, size=len(marg_1to2), replace=False).tolist(), record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 120)]),
    ]:
        print(f"  {lbl:22s}: {np.mean(rlist):.2f} +/- {np.std(rlist, ddof=0):.2f} Hz")
        for s, hz in zip(range(100, 120), rlist):
            c2_rows.append({"condition": lbl, "seed": s, "mn9_hz": hz})
    pd.DataFrame(c2_rows).to_csv(os.path.join(OUT_DIR, "partC2_dissection_per_seed.csv"), index=False)

    # C4. Rate-ceiling / saturation check on 2% hub
    r2 = np.array(c1_cache[2])
    print("\n=== C4. 2% HUB PER-SEED DISTRIBUTION ===")
    print(f"  min={r2.min():.2f}, median={np.median(r2):.2f}, max={r2.max():.2f}, frac_zero={np.mean(r2 == 0.0):.2f}")
    print("  per-seed (100..119):", [round(x, 1) for x in r2.tolist()])

    # =========================================================================
    # C3. Finer dose-response: 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0%
    # =========================================================================
    print("\n=== C3. FINER DOSE-RESPONSE (0.5% to 5.0%, SEEDS 100-119) ===")
    c3_rows = []
    for pct in [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]:
        N = int(round((pct / 100.0) * len(sub_m)))
        hles = hub_m[:N]
        if pct in (1.0, 2.0, 3.0):
            hr = c1_cache[int(pct)]
        else:
            hr = [float(b_m.run(stimulate=beh_m.stim, lesion=hles, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 120)]
        rr = []
        for s in range(100, 120):
            rng = np.random.default_rng(s * 1000 + int(round(pct * 10)))
            rles = rng.choice(elig_rand, size=N, replace=False).tolist()
            rr.append(float(b_m.run(stimulate=beh_m.stim, lesion=rles, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)))
        print(f"  {pct:4.1f}% (N={N:4d}): Hub={np.mean(hr):6.2f}+/-{np.std(hr, ddof=0):5.2f} | Rand={np.mean(rr):6.2f}+/-{np.std(rr, ddof=0):5.2f}")
        for s, hv, rv in zip(range(100, 120), hr, rr):
            c3_rows.append({"pct": pct, "n_lesioned": N, "seed": s, "arm": "hub", "mn9_hz": hv})
            c3_rows.append({"pct": pct, "n_lesioned": N, "seed": s, "arm": "random", "mn9_hz": rv})
    pd.DataFrame(c3_rows).to_csv(os.path.join(OUT_DIR, "partC_dose_response_per_seed.csv"), index=False)

    # =========================================================================
    # C5. GRN mapping sensitivity (20 seeds 100-119)
    # =========================================================================
    print("\n=== C5. GRN MAPPING SENSITIVITY (SEEDS 100-119) ===")
    ba = pd.read_feather(os.path.join(ROOT, "data", "male_malecns", "body-annotations-male-cns-v1.0-minconf-0.5.feather"))
    gr_hits = ba[ba.apply(lambda col: col.astype(str).str.contains("Gr5a|Gr64f", case=False, na=False)).any(axis=1)]
    print(f"  Annotations mentioning Gr5a/Gr64f: {len(gr_hits)} rows")

    def left_idx_of(tp):
        sub_ba = ba[(ba["type"] == tp) & (ba["instance"].fillna("").astype(str).str.endswith("_L"))]
        return [b_m.id2idx[int(x)] for x in sub_ba["bodyId"].tolist() if int(x) in b_m.id2idx]

    c5_rows = []
    for lbl, s_idx in [
        ("i_LB3b_L", left_idx_of("LB3b")),
        ("ii_LB3c_L", left_idx_of("LB3c")),
        ("iii_LB3b_LB3c_L", list(beh_m.stim)),
        ("iv_LB3a_L", left_idx_of("LB3a")),
        ("v_LB3d_L", left_idx_of("LB3d")),
        ("vi_sugar_OFF", []),
    ]:
        if s_idx:
            rlist = [float(b_m.run(stimulate=s_idx, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 120)]
        else:
            rlist = [0.0] * 20
        print(f"  {lbl:18s} (n={len(s_idx):2d}): MN9 = {np.mean(rlist):6.2f} +/- {np.std(rlist, ddof=0):5.2f} Hz")
        for s, hz in zip(range(100, 120), rlist):
            c5_rows.append({"grn_set": lbl, "n_stim": len(s_idx), "seed": s, "mn9_hz": hz})
    pd.DataFrame(c5_rows).to_csv(os.path.join(OUT_DIR, "partC5_grn_sensitivity.csv"), index=False)

    # =========================================================================
    # D1. Female hub 3% and 4% (seeds 100-119)
    # =========================================================================
    print("\n=== D1. FEMALE HUB 3% AND 4% (SEEDS 100-119) ===")
    b_f = Brain(sex="female")
    beh_f = Behaviour(b_f, "eat")
    sub_f = b_f.subnetwork(beh_f.stim, depth=3, min_syn=5, must_include=beh_f.readouts)
    W_sub_f = b_f.W[sub_f][:, sub_f]
    deg_f = np.asarray(abs(W_sub_f).sum(axis=0)).ravel() + np.asarray(abs(W_sub_f).sum(axis=1)).ravel()
    hub_f = [int(i) for i in sub_f[np.argsort(-deg_f)] if i not in beh_f.protected]
    d1_rows = []
    for pct in [3, 4]:
        N = int(round((pct / 100.0) * len(sub_f)))
        les = hub_f[:N]
        rlist = [float(b_f.run(stimulate=beh_f.stim, lesion=les, record=beh_f.readouts, seed=s, t_ms=300)["rates"].get(beh_f.readout, 0.0)) for s in range(100, 120)]
        print(f"  Female Hub {pct}% (N={N}): {np.mean(rlist):.2f} +/- {np.std(rlist, ddof=0):.2f} Hz")
        for s, hz in zip(range(100, 120), rlist):
            d1_rows.append({"pct": f"{pct}%", "n_lesioned": N, "seed": s, "mn9_hz": hz})
    pd.DataFrame(d1_rows).to_csv(os.path.join(OUT_DIR, "partD1_female_hub_3_4_per_seed.csv"), index=False)

    # =========================================================================
    # D2. Male hub vs random stats (1-5%, bar = 0.8 * 151.00 = 120.80 Hz)
    # =========================================================================
    print("\n=== D2. MALE HUB VS RANDOM STATS (BAR=120.80 HZ) ===")
    mh_df = pd.read_csv(os.path.join(ROOT, "results", "male_cns", "male_healthy_100_119.csv"))
    bar_m = 0.8 * float(mh_df["mn9_hz"].mean())
    df_c3 = pd.DataFrame(c3_rows)
    d2_rows = []
    for pct in [1.0, 2.0, 3.0, 4.0, 5.0]:
        hdf = df_c3[(df_c3["pct"] == pct) & (df_c3["arm"] == "hub")].sort_values("seed")
        rdf = df_c3[(df_c3["pct"] == pct) & (df_c3["arm"] == "random")].sort_values("seed")
        assert hdf["seed"].tolist() == list(range(100, 120)) and rdf["seed"].tolist() == list(range(100, 120))
        hv, rv = hdf["mn9_hz"].values, rdf["mn9_hz"].values
        pw, wm = paired_wilcoxon(hv, rv)
        pm, bp, oh, ornd, bf = exact_mcnemar(hv >= bar_m, rv >= bar_m)
        d2_rows.append({
            "family": "male_hub_vs_random_5levels", "pct": f"{pct:.0f}%", "bar_hz": bar_m, "n": 20,
            "hub_mean": float(np.mean(hv)), "hub_sd": float(np.std(hv, ddof=0)), "hub_pass": int(np.sum(hv >= bar_m)),
            "rand_mean": float(np.mean(rv)), "rand_sd": float(np.std(rv, ddof=0)), "rand_pass": int(np.sum(rv >= bar_m)),
            "both_pass": bp, "only_hub_pass": oh, "only_random_pass": ornd, "both_fail": bf,
            "p_wilcoxon": pw, "wilcoxon_method": wm, "p_mcnemar": pm,
        })
    pwh = holm_adjust([r["p_wilcoxon"] for r in d2_rows])
    pmh = holm_adjust([r["p_mcnemar"] for r in d2_rows])
    for i, r in enumerate(d2_rows):
        r["p_wilcoxon_holm"] = pwh[i]
        r["p_mcnemar_holm"] = pmh[i]
    df_d2 = pd.DataFrame(d2_rows)
    df_d2.to_csv(os.path.join(OUT_DIR, "partD2_male_hub_vs_random_stats.csv"), index=False)
    print(df_d2.to_string(index=False))

    # =========================================================================
    # D3. Male diffuse DAN stats (Set B 300-319, H_A=326.19 Hz)
    # =========================================================================
    print("\n=== D3. MALE DIFFUSE DAN STATS (H_A=326.19 HZ) ===")
    H_A = 326.19
    df_dan = pd.read_csv(os.path.join(ROOT, "results", "male_cns", "male_diffuse_dan_300_319.csv"))
    d3_rows = []
    for dmg in ["all_dan_30", "all_dan_50"]:
        ndf = df_dan[(df_dan["damage"] == dmg) & (df_dan["arm"] == "none")].sort_values("seed")
        nv = ndf["target_mean_hz"].values
        np_arr = (nv >= 0.8 * H_A) & (nv <= 1.3 * H_A)
        fam = []
        for arm in ["random_pool", "global_g_star", "feedback_gain"]:
            adf = df_dan[(df_dan["damage"] == dmg) & (df_dan["arm"] == arm)].sort_values("seed")
            assert adf["seed"].tolist() == list(range(300, 320))
            av = adf["target_mean_hz"].values
            ap_arr = (av >= 0.8 * H_A) & (av <= 1.3 * H_A)
            pw, wm = paired_wilcoxon(av, nv)
            pm, bp, oa, ob, bf = exact_mcnemar(ap_arr, np_arr)
            fam.append({
                "family": f"male_diffuse_dan_{dmg}_vs_none_3arms", "damage": dmg, "arm": arm, "n": 20,
                "arm_mean": float(np.mean(av)), "arm_sd": float(np.std(av, ddof=0)), "arm_pass": int(np.sum(ap_arr)),
                "none_mean": float(np.mean(nv)), "none_sd": float(np.std(nv, ddof=0)), "none_pass": int(np.sum(np_arr)),
                "both_pass": bp, "only_arm_pass": oa, "only_none_pass": ob, "both_fail": bf,
                "p_wilcoxon": pw, "wilcoxon_method": wm, "p_mcnemar": pm,
            })
        pwh3 = holm_adjust([r["p_wilcoxon"] for r in fam])
        pmh3 = holm_adjust([r["p_mcnemar"] for r in fam])
        for i, r in enumerate(fam):
            r["p_wilcoxon_holm"] = pwh3[i]
            r["p_mcnemar_holm"] = pmh3[i]
            d3_rows.append(r)
    df_d3 = pd.DataFrame(d3_rows)
    df_d3.to_csv(os.path.join(OUT_DIR, "partD3_male_diffuse_dan_stats.csv"), index=False)
    print(df_d3.to_string(index=False))
    print(f"\nTotal runtime: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()

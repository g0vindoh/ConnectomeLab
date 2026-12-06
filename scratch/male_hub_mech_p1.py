"""
male_hub_mech_p1.py — PART 1 (Candidates) & PART 3a / 3c (Band Re-gate & H Check)
================================================================================
No simulation. Saves tables to results/male_cns/mechanism/.
"""

import os
import sys
import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from neuroredteam.brain import Brain
from neuroredteam.behaviours import Behaviour

OUT_DIR = os.path.join(ROOT, "results", "male_cns", "mechanism")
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
    b_m = Brain(sex="male")
    beh_m = Behaviour(b_m, "eat")
    ba = pd.read_feather(os.path.join(ROOT, "data", "male_malecns", "body-annotations-male-cns-v1.0-minconf-0.5.feather"))
    bn = pd.read_feather(os.path.join(ROOT, "data", "male_malecns", "body-neurotransmitters-male-cns-v1.0.feather"))
    ba_map = ba.set_index("bodyId").to_dict("index")
    bn_map = bn.set_index("body").to_dict("index")

    sub_m = b_m.subnetwork(beh_m.stim, depth=3, min_syn=5, must_include=beh_m.readouts)
    W_sub_m = b_m.W[sub_m][:, sub_m]
    deg_m = np.asarray(abs(W_sub_m).sum(axis=0)).ravel() + np.asarray(abs(W_sub_m).sum(axis=1)).ravel()
    hub_m = [int(i) for i in sub_m[np.argsort(-deg_m)] if i not in beh_m.protected]
    rank_map = {idx: rk + 1 for rk, idx in enumerate(hub_m)}

    mn9_idx = beh_m.readout
    W_to_mn9 = b_m.W[:, mn9_idx].toarray().ravel()
    # 2-hop weight onto MN9: (W @ W[:, mn9_idx])
    W_2hop_mn9 = b_m.W.dot(W_to_mn9)
    row_signs = np.asarray(b_m.W.sum(axis=1)).ravel()

    # Downstream partners of 17 LB3b_L/LB3c_L (>=5 syn)
    grn_ds = set()
    for g in beh_m.stim:
        s0, e0 = b_m.W.indptr[g], b_m.W.indptr[g + 1]
        for v, w in zip(b_m.W.indices[s0:e0], np.abs(b_m.W.data[s0:e0])):
            if w >= 5:
                grn_ds.add(int(v))
    grn_ds_list = sorted(grn_ds)

    # 1a. DNge031 (bodyId 10135)
    print("=== 1a. DNge031 DETAILS ===")
    dn_idx = b_m.id2idx[10135]
    dn_rk = rank_map.get(dn_idx, -1)
    dn_sets = [p for p in [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0] if dn_rk <= int(round((p / 100.0) * len(sub_m)))]
    dn_nt = bn_map.get(10135, {}).get("consensus_nt", "")
    dn_w_mn9 = float(W_to_mn9[dn_idx])
    dn_w_grn_ds = float(b_m.W[dn_idx, grn_ds_list].sum())
    print(f"  bodyId=10135, idx={dn_idx}, rank={dn_rk}, hub_sets={dn_sets}, nt={dn_nt}, w_mn9={dn_w_mn9}, sum_w_grn_ds={dn_w_grn_ds}")

    # 1b. Top 20 in marginal 1%->2% ranked by |w_mn9| + |w_2hop_mn9|
    n1 = int(round(0.01 * len(sub_m)))
    n2 = int(round(0.02 * len(sub_m)))
    marg = hub_m[n1:n2]
    marg_rows = []
    for i in marg:
        bid = int(b_m.ids[i])
        w1 = float(W_to_mn9[i])
        w2 = float(W_2hop_mn9[i])
        marg_rows.append({
            "idx": i, "bodyId": bid, "type": ba_map.get(bid, {}).get("type", ""),
            "nt": bn_map.get(bid, {}).get("consensus_nt", ""), "rank": rank_map[i],
            "w_mn9": w1, "w_2hop_mn9": w2, "score": abs(w1) + abs(w2),
        })
    df_1b = pd.DataFrame(marg_rows).sort_values("score", ascending=False).head(20)
    df_1b.to_csv(os.path.join(OUT_DIR, "part1b_top20_marginal.csv"), index=False)
    print("\n=== 1b. TOP 20 MARGINAL (1%->2%) BY |w_mn9| + |w_2hop_mn9| ===")
    print(df_1b[["bodyId", "type", "nt", "rank", "w_mn9", "w_2hop_mn9", "score"]].to_string(index=False))

    # 1c. Other inhibitory hubs in 2% set with direct synapse onto MN9
    hub2 = hub_m[:n2]
    inh_mn9 = []
    for i in hub2:
        if row_signs[i] < 0 and W_to_mn9[i] != 0:
            bid = int(b_m.ids[i])
            inh_mn9.append({"idx": i, "bodyId": bid, "type": ba_map.get(bid, {}).get("type", ""), "nt": bn_map.get(bid, {}).get("consensus_nt", ""), "rank": rank_map[i], "w_mn9": float(W_to_mn9[i])})
    df_1c = pd.DataFrame(inh_mn9).sort_values("w_mn9")
    df_1c.to_csv(os.path.join(OUT_DIR, "part1c_inh_2pct_direct_mn9.csv"), index=False)
    print(f"\n=== 1c. INHIBITORY 2% HUBS WITH DIRECT SYNAPSE ONTO MN9 ({len(df_1c)}) ===")
    print(df_1c[["bodyId", "type", "nt", "rank", "w_mn9"]].to_string(index=False))

    # 3a. Re-gate D2 with band [0.8*H, 1.30*H] where H = 151.00 Hz
    print("\n=== 3a. RE-GATE MALE HUB VS RANDOM (BAND [120.80, 196.30] HZ) ===")
    H_m_hub = 151.00
    lo, hi = 0.8 * H_m_hub, 1.30 * H_m_hub
    df_c3 = pd.read_csv(os.path.join(ROOT, "results", "male_cns", "diagnosis", "partC_dose_response_per_seed.csv"))
    d2_rows = []
    for pct in [1.0, 2.0, 3.0, 4.0, 5.0]:
        hdf = df_c3[(df_c3["pct"] == pct) & (df_c3["arm"] == "hub")].sort_values("seed")
        rdf = df_c3[(df_c3["pct"] == pct) & (df_c3["arm"] == "random")].sort_values("seed")
        hv, rv = hdf["mn9_hz"].values, rdf["mn9_hz"].values
        hin = (hv >= lo) & (hv <= hi)
        rin = (rv >= lo) & (rv <= hi)
        pw, wm = paired_wilcoxon(hv, rv)
        pm, bp, oh, ornd, bf = exact_mcnemar(hin, rin)
        d2_rows.append({
            "pct": f"{pct:.0f}%", "lo_hz": lo, "hi_hz": hi,
            "hub_mean": float(np.mean(hv)), "hub_in": int(np.sum(hin)), "hub_over": int(np.sum(hv > hi)),
            "rand_mean": float(np.mean(rv)), "rand_in": int(np.sum(rin)), "rand_over": int(np.sum(rv > hi)),
            "both_in": bp, "only_hub_in": oh, "only_rand_in": ornd, "both_out": bf,
            "p_wilcoxon": pw, "p_mcnemar": pm,
        })
    pwh = holm_adjust([r["p_wilcoxon"] for r in d2_rows])
    pmh = holm_adjust([r["p_mcnemar"] for r in d2_rows])
    for i, r in enumerate(d2_rows):
        r["p_wilcoxon_holm"] = pwh[i]
        r["p_mcnemar_holm"] = pmh[i]
    df_3a = pd.DataFrame(d2_rows)
    df_3a.to_csv(os.path.join(OUT_DIR, "part3a_regate_band_stats.csv"), index=False)
    print(df_3a.to_string(index=False))

    # 3c. Check H_A = 326.19 Hz vs Set B H_B = 330.61 Hz
    print("\n=== 3c. H_A (326.19) VS SET B H_B (330.61) CHECK ===")
    df_dan = pd.read_csv(os.path.join(ROOT, "results", "male_cns", "male_diffuse_dan_300_319.csv"))
    H_B = float(df_dan["H_ref"].iloc[0])
    print(f"  partD3 used H_A = 326.19 Hz (Set A seeds 200-209, scratch/male_cns_verify2.py line 84).")
    print(f"  Set B healthy mean (seeds 300-319, results/male_cns/male_diffuse_dan_300_319.csv H_ref) = {H_B:.2f} Hz.")
    d3_b_rows = []
    for dmg in ["all_dan_30", "all_dan_50"]:
        ndf = df_dan[(df_dan["damage"] == dmg) & (df_dan["arm"] == "none")].sort_values("seed")
        nv = ndf["target_mean_hz"].values
        np_arr = (nv >= 0.8 * H_B) & (nv <= 1.3 * H_B)
        fam = []
        for arm in ["random_pool", "global_g_star", "feedback_gain"]:
            adf = df_dan[(df_dan["damage"] == dmg) & (df_dan["arm"] == arm)].sort_values("seed")
            av = adf["target_mean_hz"].values
            ap_arr = (av >= 0.8 * H_B) & (av <= 1.3 * H_B)
            pw, wm = paired_wilcoxon(av, nv)
            pm, bp, oa, ob, bf = exact_mcnemar(ap_arr, np_arr)
            fam.append({
                "damage": dmg, "arm": arm, "H_B": H_B,
                "arm_pass": int(np.sum(ap_arr)), "none_pass": int(np.sum(np_arr)),
                "both_pass": bp, "only_arm_pass": oa, "only_none_pass": ob, "both_fail": bf,
                "p_wilcoxon": pw, "p_mcnemar": pm,
            })
        pwh3 = holm_adjust([r["p_wilcoxon"] for r in fam])
        pmh3 = holm_adjust([r["p_mcnemar"] for r in fam])
        for i, r in enumerate(fam):
            r["p_wilcoxon_holm"] = pwh3[i]
            r["p_mcnemar_holm"] = pmh3[i]
            d3_b_rows.append(r)
    df_3c = pd.DataFrame(d3_b_rows)
    df_3c.to_csv(os.path.join(OUT_DIR, "part3c_dan_stats_setB_H.csv"), index=False)
    print(df_3c.to_string(index=False))


if __name__ == "__main__":
    main()

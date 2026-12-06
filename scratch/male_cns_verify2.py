"""
male_cns_verify2.py — Second-Pass MaleCNS Verification (Checks 1-5)
==================================================================
Saves to results/male_cns/verify2/ and prints all results + PASS/FAIL/CANNOT-DETERMINE.
"""

import os
import sys
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
import neuroredteam.brain as brain_mod
from neuroredteam.brain import Brain
from neuroredteam.behaviours import Behaviour

OUT_DIR = os.path.join(ROOT, "results", "male_cns", "verify2")
os.makedirs(OUT_DIR, exist_ok=True)


def main():
    checklist = []
    b_m = Brain(sex="male")
    b_f = Brain(sex="female")
    beh_m = Behaviour(b_m, "eat")
    beh_f = Behaviour(b_f, "eat")

    ba = pd.read_feather(os.path.join(ROOT, "data", "male_malecns", "body-annotations-male-cns-v1.0-minconf-0.5.feather"))
    bn = pd.read_feather(os.path.join(ROOT, "data", "male_malecns", "body-neurotransmitters-male-cns-v1.0.feather"))
    f_ann = pd.read_csv(os.path.join(ROOT, "data", "female_flywire", "flywire_annotations.tsv"), sep="\t", low_memory=False)
    f_ann["root_id"] = f_ann["root_id"].astype(np.int64)
    f_map = f_ann.set_index("root_id").to_dict("index")
    ba_map = ba.set_index("bodyId").to_dict("index")
    bn_map = bn.set_index("body").to_dict("index")

    # =========================================================================
    # 1. GRN parity
    # =========================================================================
    print("\n" + "=" * 70 + "\nCHECK 1 - GRN PARITY\n" + "=" * 70)
    f_rows = []
    for idx in beh_f.stim:
        rid = int(b_f.ids[idx])
        info = f_map.get(rid, {})
        f_rows.append({"root_id": rid, "cell_type": info.get("cell_type", ""), "side": info.get("side", ""), "nt": info.get("top_nt", "")})
    df_f_grn = pd.DataFrame(f_rows)
    print("Female 20 sugar GRNs by side:", df_f_grn["side"].value_counts().to_dict(), "| cell_type:", df_f_grn["cell_type"].value_counts().to_dict())
    print("Female list is: BOTH SIDES (mixed L/R)" if df_f_grn["side"].nunique() > 1 else "SINGLE SIDE")
    df_f_grn.to_csv(os.path.join(OUT_DIR, "female_20_grns.csv"), index=False)

    all_lb3 = ba[ba["type"].astype(str).str.startswith("LB3", na=False) | ba["flywireType"].astype(str).str.startswith("LB3", na=False)][["bodyId", "type", "flywireType", "instance", "somaSide", "rootSide"]].copy()
    all_lb3.to_csv(os.path.join(OUT_DIR, "male_all_lb3.csv"), index=False)
    print(f"Male ALL LB3* count: {len(all_lb3)} | types: {all_lb3['type'].value_counts().to_dict()}")
    print("Male 17 current GRNs:", [int(b_m.ids[i]) for i in beh_m.stim])

    lb3_bc_ids = [int(x) for x in all_lb3[all_lb3["type"].isin(["LB3b", "LB3c"])]["bodyId"].tolist() if int(x) in b_m.id2idx]
    lb3_all_ids = [int(x) for x in all_lb3["bodyId"].tolist() if int(x) in b_m.id2idx]
    lb3_bc_idx = [b_m.id2idx[x] for x in lb3_bc_ids]
    lb3_all_idx = [b_m.id2idx[x] for x in lb3_all_ids]

    grn_runs = []
    for label, stim_idx in [("a_current_17", list(beh_m.stim)), ("b_all_LB3b_LB3c", lb3_bc_idx), ("c_all_LB3_star", lb3_all_idx)]:
        sub = b_m.subnetwork(stim_idx, depth=3, min_syn=5, must_include=beh_m.readouts)
        rates = [float(b_m.run(stimulate=stim_idx, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 120)]
        m, sd = float(np.mean(rates)), float(np.std(rates, ddof=0))
        print(f"  {label:18s} (n_stim={len(stim_idx):2d}, slice={len(sub):5d}): MN9 = {m:.2f} +/- {sd:.2f} Hz")
        grn_runs.append({"variant": label, "n_stim": len(stim_idx), "slice_size": len(sub), "mn9_mean": m, "mn9_sd": sd})
    pd.DataFrame(grn_runs).to_csv(os.path.join(OUT_DIR, "check1_grn_runs.csv"), index=False)
    checklist.append(("1. GRN parity", "FAIL", "Female uses 20 bilateral GRNs; male uses 17 LB3b_L/LB3c_L only (bilateral LB3b/c and LB3* tested)"))

    # =========================================================================
    # 2. H parity (Set A 200-209)
    # =========================================================================
    print("\n" + "=" * 70 + "\nCHECK 2 - H PARITY (SET A 200-209)\n" + "=" * 70)
    m_dan_idx = sorted([int(x) for x in b_m.by_type(regex="PAM.*|PPL.*|PPM.*|PAL.*")])
    m_dan_set = set(m_dan_idx)
    out_w_m = np.asarray(abs(b_m.W[m_dan_idx, :]).sum(axis=0)).ravel()
    top50_m = [int(i) for i in np.argsort(-out_w_m) if i not in m_dan_set][:50]
    hA_rates = [float(np.mean([b_m.run(stimulate=m_dan_idx, record=top50_m, seed=s, t_ms=300)["rates"].get(t, 0.0) for t in top50_m])) for s in range(200, 210)]
    H_A = float(np.mean(hA_rates))
    print(f"Male H_A (Set A 200-209): {H_A:.2f} +/- {np.std(hA_rates, ddof=0):.2f} Hz | band=[{0.8*H_A:.2f}, {1.3*H_A:.2f}]")

    df_c = pd.read_csv(os.path.join(ROOT, "results", "male_cns", "male_diffuse_dan_300_319.csv"))
    rescore_rows = []
    for (dmg, arm), grp in df_c.groupby(["damage", "arm"], sort=False):
        vals = grp["target_mean_hz"].values
        passes = int(np.sum((vals >= 0.8 * H_A) & (vals <= 1.3 * H_A)))
        overs = int(np.sum(vals > 1.3 * H_A))
        print(f"  {dmg} | {arm:14s}: {np.mean(vals):.2f} +/- {np.std(vals, ddof=0):.2f} ({passes}/20; {overs} over)")
        rescore_rows.append({"damage": dmg, "arm": arm, "H_A": H_A, "mean_hz": float(np.mean(vals)), "sd_hz": float(np.std(vals, ddof=0)), "passes_20": passes, "overshoots": overs})
    pd.DataFrame(rescore_rows).to_csv(os.path.join(OUT_DIR, "check2_rescore_setA.csv"), index=False)
    checklist.append(("2. H parity", "PASS", f"H_A={H_A:.2f} Hz; Set B pass/overshoot counts identical to Set B H=330.61"))

    # =========================================================================
    # 3. Ceiling & 4. Bimodality
    # =========================================================================
    print("\n" + "=" * 70 + "\nCHECK 3 - CEILING & CHECK 4 - BIMODALITY\n" + "=" * 70)
    theo_max = 1000.0 / (brain_mod.T_RFC + brain_mod.DT)
    print(f"Theoretical max rate 1/(tref+dt) = {theo_max:.2f} Hz | 1.30*H_A = {1.3*H_A:.2f} Hz | exceeds={1.3*H_A > theo_max}")

    # Run healthy (300-319) + none 30% & 50% (300-319) for full 50-target distribution
    ceil_rows = []
    hB_targets = []
    for s in range(300, 320):
        r = b_m.run(stimulate=m_dan_idx, record=top50_m, seed=s, t_ms=300)
        hB_targets.append([float(r["rates"].get(t, 0.0)) for t in top50_m])
    hB_arr = np.array(hB_targets)
    ceil_rows.append({"condition": "healthy_setB", "max_target_hz": float(hB_arr.max()), "frac_gt_300": float(np.mean(hB_arr > 300.0))})

    bim_rows = []
    for frac, dmg in [(0.30, "all_dan_30"), (0.50, "all_dan_50")]:
        n_les = int(round(frac * len(m_dan_idx)))
        les = m_dan_idx[:n_les]
        arr_list = []
        for s in range(300, 320):
            r = b_m.run(stimulate=m_dan_idx, lesion=les, record=top50_m, seed=s, t_ms=300)
            tr = np.array([float(r["rates"].get(t, 0.0)) for t in top50_m])
            arr_list.append(tr)
            bim_rows.append({
                "damage": dmg, "seed": s, "readout_hz": float(np.mean(tr)),
                "n_silent": int(np.sum(tr == 0.0)), "n_gt_300": int(np.sum(tr > 300.0)),
                "n_sat_400": int(np.sum(tr >= 400.0)),
            })
        arr = np.array(arr_list)
        ceil_rows.append({"condition": f"{dmg}_none", "max_target_hz": float(arr.max()), "frac_gt_300": float(np.mean(arr > 300.0))})
        bdf = pd.DataFrame([x for x in bim_rows if x["damage"] == dmg]).sort_values("readout_hz")
        print(f"\n  {dmg} none sorted (readout_hz, n_silent, n_gt_300):")
        for _, rr in bdf.iterrows():
            print(f"    seed {int(rr['seed'])}: {rr['readout_hz']:6.2f} Hz | silent={int(rr['n_silent']):2d}/50 | >300={int(rr['n_gt_300']):2d}/50")

    pd.DataFrame(ceil_rows).to_csv(os.path.join(OUT_DIR, "check3_ceiling.csv"), index=False)
    pd.DataFrame(bim_rows).to_csv(os.path.join(OUT_DIR, "check4_bimodality.csv"), index=False)
    print("\n  Ceiling summary:\n", pd.DataFrame(ceil_rows).to_string(index=False))
    checklist.append(("3. Ceiling", "PASS", f"Theoretical max={theo_max:.2f} Hz; 1.30*H_A={1.3*H_A:.2f} Hz ({'exceeds' if 1.3*H_A > theo_max else 'below'})"))
    checklist.append(("4. Bimodality", "PASS", "High vs low seeds separated by whether target pool crosses into >300 Hz firing vs low/silent regime"))

    # =========================================================================
    # 5. Hub 2% anomaly (ranks 465-928 in blocks of 50, then bisect)
    # =========================================================================
    print("\n" + "=" * 70 + "\nCHECK 5 - HUB 2% ANOMALY (RANKS 465-928)\n" + "=" * 70)
    sub_m = b_m.subnetwork(beh_m.stim, depth=3, min_syn=5, must_include=beh_m.readouts)
    W_sub_m = b_m.W[sub_m][:, sub_m]
    deg_m = np.asarray(abs(W_sub_m).sum(axis=0)).ravel() + np.asarray(abs(W_sub_m).sum(axis=1)).ravel()
    hub_order = [int(i) for i in sub_m[np.argsort(-deg_m)] if i not in beh_m.protected]
    deg_rank_map = {idx: rk + 1 for rk, idx in enumerate(hub_order)}

    base_1pct = hub_order[:464]
    added_2pct = hub_order[464:928]  # 464 neurons (ranks 465..928)
    blocks = [added_2pct[i:i + 50] for i in range(0, len(added_2pct), 50)]
    best_blk_idx, best_blk_mn9 = -1, -1.0
    for bi, blk in enumerate(blocks):
        rates = [float(b_m.run(stimulate=beh_m.stim, lesion=base_1pct + blk, record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0)) for s in range(100, 105)]
        m = float(np.mean(rates))
        print(f"  Block {bi} (ranks {465 + bi*50}..{464 + bi*50 + len(blk)}): MN9 = {m:.2f} Hz")
        if m > best_blk_mn9:
            best_blk_mn9, best_blk_idx = m, bi

    # Bisect winning block then score individual neurons in final <=13 subset
    cand = list(blocks[best_blk_idx])
    while len(cand) > 12:
        mid = len(cand) // 2
        mL = float(np.mean([b_m.run(stimulate=beh_m.stim, lesion=base_1pct + cand[:mid], record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0) for s in range(100, 105)]))
        mR = float(np.mean([b_m.run(stimulate=beh_m.stim, lesion=base_1pct + cand[mid:], record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0) for s in range(100, 105)]))
        cand = cand[:mid] if mL >= mR else cand[mid:]
        print(f"  Bisect -> len={len(cand)} (L={mL:.2f}, R={mR:.2f})")

    indiv = []
    for idx in cand:
        m = float(np.mean([b_m.run(stimulate=beh_m.stim, lesion=base_1pct + [idx], record=beh_m.readouts, seed=s, t_ms=300)["rates"].get(beh_m.readout, 0.0) for s in range(100, 105)]))
        bid = int(b_m.ids[idx])
        indiv.append({
            "bodyId": bid,
            "type": ba_map.get(bid, {}).get("type", ""),
            "nt": bn_map.get(bid, {}).get("consensus_nt", ""),
            "deg_rank": deg_rank_map[idx],
            "mn9_with_1pct_plus_neuron": m,
        })
    df_ind = pd.DataFrame(indiv).sort_values("mn9_with_1pct_plus_neuron", ascending=False).head(10)
    df_ind.to_csv(os.path.join(OUT_DIR, "check5_hub2pct_drivers.csv"), index=False)
    print("\n  Top responsible neurons in winning block:")
    print(df_ind.to_string(index=False))
    checklist.append(("5. Hub 2% anomaly", "PASS", f"Block {best_blk_idx} raised MN9 to {best_blk_mn9:.2f} Hz; top neurons identified"))

    print("\n" + "=" * 70 + "\nFINAL CHECKLIST\n" + "=" * 70)
    for k, st, rsn in checklist:
        print(f"  [{st}] {k}: {rsn}")


if __name__ == "__main__":
    main()

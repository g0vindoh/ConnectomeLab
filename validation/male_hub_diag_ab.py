"""
male_hub_diag_ab.py — PART A (Provenance) & PART B (Hub Set Composition)
========================================================================
Read-only / no simulation. Prints raw outputs for A1-A4 and B1-B2 and saves
composition tables to results/male_cns/diagnosis/.
"""

import os
import sys
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from neuroredteam.brain import Brain
from neuroredteam.behaviours import Behaviour

OUT_DIR = os.path.join(ROOT, "results", "male_cns", "diagnosis")
os.makedirs(OUT_DIR, exist_ok=True)


def main():
    b_m = Brain(sex="male")
    b_f = Brain(sex="female")
    beh_m = Behaviour(b_m, "eat")
    beh_f = Behaviour(b_f, "eat")

    ba = pd.read_feather(os.path.join(ROOT, "data", "male_malecns", "body-annotations-male-cns-v1.0-minconf-0.5.feather"))
    bn = pd.read_feather(os.path.join(ROOT, "data", "male_malecns", "body-neurotransmitters-male-cns-v1.0.feather"))
    ba_map = ba.set_index("bodyId").to_dict("index")
    bn_map = bn.set_index("body").to_dict("index")

    sub_m = b_m.subnetwork(beh_m.stim, depth=3, min_syn=5, must_include=beh_m.readouts)
    sub_f = b_f.subnetwork(beh_f.stim, depth=3, min_syn=5, must_include=beh_f.readouts)

    W_sub_m = b_m.W[sub_m][:, sub_m]
    deg_m = np.asarray(abs(W_sub_m).sum(axis=0)).ravel() + np.asarray(abs(W_sub_m).sum(axis=1)).ravel()
    hub_m = [int(i) for i in sub_m[np.argsort(-deg_m)] if i not in beh_m.protected]

    W_sub_f = b_f.W[sub_f][:, sub_f]
    deg_f = np.asarray(abs(W_sub_f).sum(axis=0)).ravel() + np.asarray(abs(W_sub_f).sum(axis=1)).ravel()
    hub_f = [int(i) for i in sub_f[np.argsort(-deg_f)] if i not in beh_f.protected]

    print("=== A1. PROVENANCE & LINE-BY-LINE COMPARISON ===")
    print("Male hub ranking: sub_m = b_m.subnetwork(beh_m.stim, depth=3, min_syn=5, must_include=beh_m.readouts)")
    print("  deg_m = abs(W[sub_m][:, sub_m]).sum(axis=0) + abs(W[sub_m][:, sub_m]).sum(axis=1)")
    print("  hub_m = [i for i in sub_m[argsort(-deg_m)] if i not in beh_m.protected] (excludes MN9 idx 310 only)")
    print("Male matched random (verify check7): elig_rand = [i for i in sub_m if i not in beh_m.protected and i not in stim_set], rng = default_rng(s*100 + pct)")
    print("Female stroke_lesion_repair.py: same subnetwork/degree formula, excludes beh_f.protected (MN9 only); 10-14 random excludes beh_f.protected only (not GRNs), fixed seed int(frac*1000)+42.")
    print("Differences: (1) Male slice=46,419 vs Female=13,131; (2) Male stim=17 LB3b_L/LB3c_L vs Female=20 LB3_L; (3) Male random in verify excludes GRNs & draws per-seed s*100+pct.")

    print("\n=== A2. SLICE, GRNs, OVERLAP ===")
    stim_m_set = set(int(x) for x in beh_m.stim)
    lb3b_c = [ba_map.get(int(b_m.ids[i]), {}).get("type", "") for i in beh_m.stim]
    print(f"Male slice={len(sub_m)}, stim={len(beh_m.stim)} ({pd.Series(lb3b_c).value_counts().to_dict()})")
    for p in [1, 2, 3, 4, 5]:
        N = int(round((p / 100.0) * len(sub_m)))
        ov = [int(b_m.ids[i]) for i in hub_m[:N] if i in stim_m_set]
        print(f"  Male hub {p}% (N={N}): GRN overlap = {len(ov)} {ov}")

    print("\n=== A3. NESTING ===")
    sets_m = {p: set(hub_m[:int(round((p / 100.0) * len(sub_m)))]) for p in [1, 2, 3, 4, 5]}
    for p in [1, 2, 3, 4]:
        is_sub = sets_m[p].issubset(sets_m[p + 1])
        print(f"  {p}% (N={len(sets_m[p])}) subset of {p+1}% (N={len(sets_m[p+1])}): {is_sub} | overlap={len(sets_m[p] & sets_m[p+1])}")

    print("\n=== A4. BASELINE 151 Hz vs H_M = 326.19 Hz ===")
    print("151.00 Hz: MN9 (bodyId 10331) rate under 150 Hz stimulate on 17 LB3b_L/LB3c_L GRNs, 300 ms, seeds 100-119.")
    print("326.19 Hz: Mean rate of top-50 non-DAN targets (ranked by sum abs(W[all_dan,:])) under 150 Hz stimulate on all 358 DANs, 300 ms, Set A seeds 200-209.")
    print("Verdict: Different readouts (MN9 vs 50 DAN targets) AND different stimuli (17 sugar GRNs vs 358 DANs) AND different seeds (100-119 vs 200-209).")

    # PART B: Composition
    print("\n=== B1. HUB SET COMPOSITION (1% to 5%) ===")
    mn9_idx = beh_m.readout
    W_col_mn9 = b_m.W[:, mn9_idx].toarray().ravel()
    row_signs = np.asarray(b_m.W.sum(axis=1)).ravel()

    # Downstream partners of LB3b/LB3c (outgoing >=5 syn)
    grn_ds = set()
    for g in beh_m.stim:
        s0, e0 = b_m.W.indptr[g], b_m.W.indptr[g + 1]
        for v, w in zip(b_m.W.indices[s0:e0], np.abs(b_m.W.data[s0:e0])):
            if w >= 5:
                grn_ds.add(int(v))
    grn_ds_list = sorted(grn_ds)

    def summarize_set(name, idxs):
        nt_c = {"exc": 0, "inh": 0, "other": 0}
        cls_c = {}
        dir_exc, dir_inh = 0, 0
        w_mn9 = 0.0
        w_grn_ds = 0.0
        for i in idxs:
            bid = int(b_m.ids[i])
            nt = str(bn_map.get(bid, {}).get("consensus_nt", "other"))
            if row_signs[i] > 0: nt_c["exc"] += 1
            elif row_signs[i] < 0: nt_c["inh"] += 1
            else: nt_c["other"] += 1
            c = str(ba_map.get(bid, {}).get("superclass", ba_map.get(bid, {}).get("class", "unknown")))
            cls_c[c] = cls_c.get(c, 0) + 1
            wm = float(W_col_mn9[i])
            if wm > 0: dir_exc += 1
            elif wm < 0: dir_inh += 1
            w_mn9 += wm
        if grn_ds_list:
            w_grn_ds = float(b_m.W[idxs][:, grn_ds_list].sum())
        return {
            "set": name, "n": len(idxs),
            "exc": nt_c["exc"], "inh": nt_c["inh"], "other": nt_c["other"],
            "dir_mn9_exc": dir_exc, "dir_mn9_inh": dir_inh, "sum_w_mn9": w_mn9,
            "sum_w_grn_downstream": w_grn_ds, "top_classes": dict(sorted(cls_c.items(), key=lambda x: -x[1])[:4]),
        }

    b_rows = []
    for p in [1, 2, 3, 4, 5]:
        N = int(round((p / 100.0) * len(sub_m)))
        b_rows.append(summarize_set(f"hub_{p}%", hub_m[:N]))
    # Marginal sets
    n1 = int(round(0.01 * len(sub_m)))
    n2 = int(round(0.02 * len(sub_m)))
    n3 = int(round(0.03 * len(sub_m)))
    b_rows.append(summarize_set("marginal_1to2%", hub_m[n1:n2]))
    b_rows.append(summarize_set("marginal_2to3%", hub_m[n2:n3]))

    df_b = pd.DataFrame(b_rows)
    df_b.to_csv(os.path.join(OUT_DIR, "partB_hub_composition.csv"), index=False)
    print(df_b.to_string(index=False))


if __name__ == "__main__":
    main()

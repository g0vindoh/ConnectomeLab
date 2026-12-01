import csv
import os
import sys
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for p in (os.path.join(ROOT, "neuroredteam"), os.path.join(ROOT, "validation")):
    if p not in sys.path:
        sys.path.insert(0, p)

from brain import Brain
from behaviours import Behaviour
from agents import Defender, Log
from stroke_lesion_repair import rewire_sign_degree_preserving

OUT_DIR = os.path.join(ROOT, "results", "audit_rerun")
b = Brain("female")
beh_eat = Behaviour(b, "eat")
eval_seeds = list(range(100, 120))

# ---------------- TASK 2: Healthy 100..119 ----------------
healthy_per_seed = []
for s in eval_seeds:
    hz, _ = beh_eat.measure(True, seed=s)
    healthy_per_seed.append(float(hz))

h_mean = float(np.mean(healthy_per_seed))
h_sd0 = float(np.std(healthy_per_seed, ddof=0))
h_sd1 = float(np.std(healthy_per_seed, ddof=1))
print(f"TASK 2 | Healthy 100..119: mean={h_mean:.4f} Hz, ddof0={h_sd0:.4f}, ddof1={h_sd1:.4f}")

with open(os.path.join(OUT_DIR, "healthy_seeds_100_119.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["seed", "mn9_hz"])
    for s, hz in zip(eval_seeds, healthy_per_seed):
        w.writerow([s, round(hz, 4)])

# ---------------- TASK 3: Per-seed repair 1% & 2% hub ----------------
sub_eat = b.subnetwork(beh_eat.stim, depth=3, min_syn=5, must_include=beh_eat.readouts)
W_sub_eat = b.W[sub_eat][:, sub_eat]
deg_sub_eat = np.asarray(abs(W_sub_eat).sum(axis=0)).ravel() + np.asarray(abs(W_sub_eat).sum(axis=1)).ravel()
hub_order_eat = [i for i in sub_eat[np.argsort(-deg_sub_eat)] if i not in beh_eat.protected]

saved_sr = pd.read_csv(os.path.join(ROOT, "results", "disease_like", "stroke_lesion_repair.csv"))
per_seed_rows = []
per_seed_data = {}

for frac, lbl in [(0.01, "1.0%_hub"), (0.02, "2.0%_hub")]:
    N = int(round(frac * len(sub_eat)))
    les = hub_order_eat[:N]
    log = Log(quiet=True)
    rep = Defender(beh_eat, {"intervention": {"lesion": les}}, log).greedy()
    rep_iv = rep["intervention"] if rep else {}
    rep_size = rep["size"] if rep else 0
    rep_syn_count = len(rep_iv.get("potentiate", {}))

    surv_pool = [i for i in sub_eat if i not in les and i not in beh_eat.protected]
    surv_syns = []
    if rep_syn_count > 0:
        for u in surv_pool:
            for ro in beh_eat.readouts:
                if b.W[u, ro] > 0:
                    surv_syns.append((u, ro))

    dam_list, def_list, rnd_list, shf_list = [], [], [], []
    rng_rand = np.random.default_rng(int(frac * 5000) + 123)

    for s in eval_seeds:
        hz_dam, _ = beh_eat.measure(True, lesion=les, seed=s)
        hz_def, _ = beh_eat.measure(True, lesion=les, seed=s, **rep_iv) if rep_iv else (hz_dam, None)
        if rep_iv and rep_size > 0:
            rand_iv = {}
            if "bias" in rep_iv:
                n_b = len(rep_iv["bias"])
                r_b = rng_rand.choice(surv_pool, min(n_b, len(surv_pool)), replace=False)
                rand_iv["bias"] = {int(i): 6.0 for i in r_b}
            if "potentiate" in rep_iv:
                n_p = len(rep_iv["potentiate"])
                if surv_syns:
                    p_idx = rng_rand.choice(len(surv_syns), min(n_p, len(surv_syns)), replace=False)
                    rand_iv["potentiate"] = {surv_syns[idx]: 2.0 for idx in p_idx}
            hz_rnd, _ = beh_eat.measure(True, lesion=les, seed=s, **rand_iv)
        else:
            hz_rnd = hz_dam
        dam_list.append(float(hz_dam))
        def_list.append(float(hz_def))
        rnd_list.append(float(hz_rnd))

    if rep_iv:
        W_real = b.W.copy()
        for s in eval_seeds:
            b.W = rewire_sign_degree_preserving(W_real, seed=s, n_swaps_factor=0.5)
            b._sub_cache.clear()
            b._run_cache.clear()
            try:
                hz_shf, _ = beh_eat.measure(True, lesion=les, seed=s, **rep_iv)
                shf_list.append(float(hz_shf))
            finally:
                b.W = W_real
                b._sub_cache.clear()
                b._run_cache.clear()
    else:
        shf_list = [0.0] * len(eval_seeds)

    for idx_s, s in enumerate(eval_seeds):
        per_seed_rows.append([
            lbl, N, s, round(healthy_per_seed[idx_s], 4),
            round(dam_list[idx_s], 4), round(def_list[idx_s], 4),
            round(rnd_list[idx_s], 4), round(shf_list[idx_s], 4)
        ])

    per_seed_data[lbl] = {"dam": dam_list, "def": def_list, "rnd": rnd_list, "shf": shf_list}

    # Verify against saved summary within 0.01
    for cond_key, vals in [("damaged_baseline", dam_list), ("defender_repair", def_list),
                           ("random_repair", rnd_list), ("shuffled_brain", shf_list)]:
        saved_m = float(saved_sr[(saved_sr["lesion_level"] == lbl) & (saved_sr["condition"] == cond_key)]["rate_mean"].iloc[0])
        rep_m = float(np.mean(vals))
        diff = abs(rep_m - saved_m)
        print(f"CHECK | {lbl} {cond_key:16s} | saved={saved_m:.2f} | rerun={rep_m:.4f} | diff={diff:.4f} | match<=0.01={diff <= 0.01}")

with open(os.path.join(OUT_DIR, "stroke_repair_per_seed.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["lesion_level", "n_lesioned", "seed", "healthy_mn9_hz", "damaged_mn9_hz", "defender_mn9_hz", "random_mn9_hz", "shuffled_mn9_hz"])
    w.writerows(per_seed_rows)

# ---------------- TASK 4: Pass-bar sensitivity & paired Wilcoxon ----------------
bar_i = 73.6
bar_ii = 0.8 * h_mean
print(f"\nTASK 4 | bar(i)=73.60 Hz | bar(ii)=0.8*{h_mean:.2f}={bar_ii:.2f} Hz | bar(iii)=0.8*same-seed healthy")
for lbl in ["1.0%_hub", "2.0%_hub"]:
    d = per_seed_data[lbl]
    for cname, key in [("Defender++", "def"), ("Random repair", "rnd")]:
        arr = d[key]
        c_i = sum(x >= bar_i for x in arr)
        c_ii = sum(x >= bar_ii for x in arr)
        c_iii = sum(x >= 0.8 * h for x, h in zip(arr, healthy_per_seed))
        print(f"  {lbl} {cname:14s}: (i) {c_i}/20 ({100*c_i/20:.0f}%) | (ii) {c_ii}/20 ({100*c_ii/20:.0f}%) | (iii) {c_iii}/20 ({100*c_iii/20:.0f}%)")
    stat_w, p_w = wilcoxon(d["def"], d["rnd"], alternative="two-sided")
    print(f"  {lbl} Paired Wilcoxon (Defender++ vs Random): W={stat_w:.4f}, p={p_w:.4e}")

"""
hub_vs_random_silencing_v5.py — Held-Out (100-119) Hub vs. Random Silencing
===========================================================================
Simulates healthy, hub silencing (1%, 2%, 5%), and matched random silencing
(1%, 2%, 5%) on held-out seeds 100-119 under the exact stroke_lesion_repair.py
protocol, verifies exact reproduction of damaged_mn9_hz at 1% and 2%, and runs
a 5-seed (10-14) consistency check.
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

OUT_DIR = os.path.join(ROOT, "results", "final_v5")
os.makedirs(OUT_DIR, exist_ok=True)


def main():
    t0 = time.time()
    git_commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT).decode().strip()

    b = Brain(sex="female")
    beh_eat = Behaviour(b, "eat")
    sub_eat = b.subnetwork(beh_eat.stim, depth=3, min_syn=5, must_include=beh_eat.readouts)
    W_sub_eat = b.W[sub_eat][:, sub_eat]
    deg_sub_eat = np.asarray(abs(W_sub_eat).sum(axis=0)).ravel() + np.asarray(abs(W_sub_eat).sum(axis=1)).ravel()
    hub_order_eat = [int(i) for i in sub_eat[np.argsort(-deg_sub_eat)] if i not in beh_eat.protected]
    sub_avail = [int(i) for i in sub_eat if i not in beh_eat.protected]
    stim_set = set(int(x) for x in beh_eat.stim)

    rows = []
    # Healthy (seeds 100-119)
    for s in range(100, 120):
        r = b.run(stimulate=beh_eat.stim, record=beh_eat.readouts, seed=s, t_ms=300)
        rows.append({
            "seed": s, "lesion_level": "0%", "n_lesioned": 0, "arm": "healthy",
            "mn9_hz": float(r["rates"].get(beh_eat.readout, 0.0)),
            "lesion_rng_seed": -1, "sim_seed": s, "git_commit": git_commit,
        })

    # Hub & Random silencing at 1%, 2%, 5%
    grn_hits_random = {}
    for frac, lvl in [(0.01, "1%"), (0.02, "2%"), (0.05, "5%")]:
        N = int(round(frac * len(sub_eat)))
        hub_les = hub_order_eat[:N]
        grn_hits_random[lvl] = 0
        for s in range(100, 120):
            rh = b.run(stimulate=beh_eat.stim, lesion=hub_les, record=beh_eat.readouts, seed=s, t_ms=300)
            rows.append({
                "seed": s, "lesion_level": lvl, "n_lesioned": N, "arm": "hub",
                "mn9_hz": float(rh["rates"].get(beh_eat.readout, 0.0)),
                "lesion_rng_seed": -1, "sim_seed": s, "git_commit": git_commit,
            })

            les_seed = s * 1000 + int(round(frac * 100))
            rng_les = np.random.default_rng(les_seed)
            rand_les = [int(x) for x in rng_les.choice(sub_avail, N, replace=False)]
            grn_hits_random[lvl] += sum(1 for x in rand_les if x in stim_set)
            rr = b.run(stimulate=beh_eat.stim, lesion=rand_les, record=beh_eat.readouts, seed=s, t_ms=300)
            rows.append({
                "seed": s, "lesion_level": lvl, "n_lesioned": N, "arm": "random",
                "mn9_hz": float(rr["rates"].get(beh_eat.readout, 0.0)),
                "lesion_rng_seed": les_seed, "sim_seed": s, "git_commit": git_commit,
            })

    df = pd.DataFrame(rows)
    out_csv = os.path.join(OUT_DIR, "hub_vs_random_silencing_per_seed.csv")
    df.to_csv(out_csv, index=False)
    print(f"Saved {out_csv} ({len(df)} rows) in {time.time() - t0:.1f}s")
    print("Random draws touching any of the 20 sugar GRNs (sum across 20 seeds):", grn_hits_random)

    # Step 2: Sanity check against stroke_repair_per_seed.csv
    sr = pd.read_csv(os.path.join(ROOT, "results", "audit_rerun", "stroke_repair_per_seed.csv"))
    mismatches = 0
    for lvl_new, lvl_old in [("1%", "1.0%_hub"), ("2%", "2.0%_hub")]:
        new_sub = df[(df["lesion_level"] == lvl_new) & (df["arm"] == "hub")].sort_values("seed")
        old_sub = sr[sr["lesion_level"] == lvl_old].sort_values("seed")
        for (_, rn), (_, ro) in zip(new_sub.iterrows(), old_sub.iterrows()):
            if abs(float(rn["mn9_hz"]) - float(ro["damaged_mn9_hz"])) > 1e-3:
                print(f"MISMATCH at {lvl_new} seed {int(rn['seed'])}: new={rn['mn9_hz']} vs old={ro['damaged_mn9_hz']}")
                mismatches += 1
    assert mismatches == 0, f"Sanity check failed with {mismatches} mismatches!"
    print("STEP 2 SANITY CHECK: PASS (0 mismatches vs damaged_mn9_hz at 1% and 2%)")

    # Step 3: Per-arm summary (seeds 100-119)
    print("\n=== STEP 3 SUMMARY (SEEDS 100-119, 73.6 Hz BAR) ===")
    for (lvl, arm), grp in df.groupby(["lesion_level", "arm"], sort=False):
        v = grp["mn9_hz"].values
        p73 = int(np.sum(v >= 73.6))
        print(f"  {lvl:3s} | {arm:7s}: {np.mean(v):.2f} +/- {np.std(v, ddof=0):.2f} Hz | pass_73.6={p73}/20")

    # Step 5: 5-seed (10-14) consistency check
    print("\n=== STEP 5 CONSISTENCY CHECK (SEEDS 10-14) ===")
    N2 = int(round(0.02 * len(sub_eat)))
    hub2 = hub_order_eat[:N2]
    rng_old = np.random.default_rng(int(0.02 * 1000) + 42)
    rand2 = [int(x) for x in rng_old.choice(sub_avail, N2, replace=False)]
    h10 = [float(b.run(stimulate=beh_eat.stim, record=beh_eat.readouts, seed=s, t_ms=300)["rates"].get(beh_eat.readout, 0.0)) for s in range(10, 15)]
    hub10 = [float(b.run(stimulate=beh_eat.stim, lesion=hub2, record=beh_eat.readouts, seed=s, t_ms=300)["rates"].get(beh_eat.readout, 0.0)) for s in range(10, 15)]
    rnd10 = [float(b.run(stimulate=beh_eat.stim, lesion=rand2, record=beh_eat.readouts, seed=s, t_ms=300)["rates"].get(beh_eat.readout, 0.0)) for s in range(10, 15)]
    print(f"  Healthy (10-14): {np.mean(h10):.2f} +/- {np.std(h10, ddof=0):.2f} Hz (old: 92.00 +/- 8.06)")
    print(f"  Hub 2%  (10-14): {np.mean(hub10):.2f} +/- {np.std(hub10, ddof=0):.2f} Hz (old: 27.33 +/- 6.80)")
    print(f"  Rand 2% (10-14): {np.mean(rnd10):.2f} +/- {np.std(rnd10, ddof=0):.2f} Hz (old: 100.00 +/- 9.43)")


if __name__ == "__main__":
    main()

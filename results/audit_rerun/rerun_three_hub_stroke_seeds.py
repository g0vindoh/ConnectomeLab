"""
Proposed rerun script (DO NOT EXECUTE IN TRACE-ONLY RUN):
Computes healthy, 3-hub lesioned, and 4-detour repaired MN9 firing rates
across the same sweep_seeds (10..14) and eval_seeds (100..119) used by
validation/stroke_lesion_repair.py (150 Hz Poisson drive on SUGAR_IDS),
and saves per-seed values to results/audit_rerun/three_hub_stroke_seeds.csv.
"""

import csv
import os
import sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for p in (os.path.join(ROOT, "neuroredteam"), os.path.join(ROOT, "validation")):
    if p not in sys.path:
        sys.path.insert(0, p)

from brain import Brain
from behaviours import Behaviour
from agents import Attacker, Log

OUT_CSV = os.path.join(ROOT, "results", "audit_rerun", "three_hub_stroke_seeds.csv")


def main():
    b = Brain("female")
    beh = Behaviour(b, "eat")
    stim = beh.stim.tolist()
    mn9 = int(beh.readouts[0])

    # Derive the 3-hub block set dynamically using Attacker (matches [59455, 80293, 107572] in eat.json)
    atk = Attacker(beh, Log(quiet=True), "block", seeds=(1, 2, 3)).greedy()
    hubs = list(atk["intervention"]["lesion"])

    sweep_seeds = [10, 11, 12, 13, 14]
    eval_seeds = list(range(100, 120))
    all_seeds = [(s, "sweep_10_14") for s in sweep_seeds] + [(s, "eval_100_119") for s in eval_seeds]

    # Pre-compute top-4 surviving excitatory detours on healthy subnetwork (seed 100 or first seed)
    r_ref = b.run(stim, record=[mn9], seed=100, spikes=False)
    col_mn9 = np.asarray(b.W[:, mn9].toarray()).ravel()
    detours = sorted(
        [int(i) for i in r_ref["active"] if col_mn9[i] > 0 and i not in hubs and i != mn9],
        key=lambda i: -col_mn9[i],
    )[:4]

    rows = []
    for s, split in all_seeds:
        hz_healthy, _ = beh.measure(True, seed=s)
        hz_lesioned, _ = beh.measure(True, lesion=hubs, seed=s)
        hz_repaired, _ = beh.measure(
            True,
            lesion=hubs,
            seed=s,
            bias={i: 6.0 for i in detours},
            potentiate={(i, mn9): 3.0 for i in detours},
        )
        rows.append([split, s, round(hz_healthy, 4), round(hz_lesioned, 4), round(hz_repaired, 4), str(hubs), str(detours)])

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["split", "seed", "healthy_mn9_hz", "lesioned_3hub_mn9_hz", "repaired_4detour_mn9_hz", "hubs", "detours"])
        w.writerows(rows)

    for split_name in ("sweep_10_14", "eval_100_119"):
        sub = [r for r in rows if r[0] == split_name]
        print(
            f"{split_name} (n={len(sub)}): "
            f"healthy={np.mean([r[2] for r in sub]):.2f} +/- {np.std([r[2] for r in sub]):.2f} | "
            f"lesioned={np.mean([r[3] for r in sub]):.2f} +/- {np.std([r[3] for r in sub]):.2f} | "
            f"repaired={np.mean([r[4] for r in sub]):.2f} +/- {np.std([r[4] for r in sub]):.2f}"
        )


if __name__ == "__main__":
    main()

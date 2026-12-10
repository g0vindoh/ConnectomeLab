"""
attack_perturbation_v8.py
=========================
Reproducible archive script for connectome reconstruction-noise perturbation tests
of the three saved minimal female 'eat' attacks (block_cut, block_drive, force_drive):
  - Edge weight Gaussian noise (sigma = 0.1, 0.3; 10 draws each; sign preserved)
  - Global weight scaling (x0.85, x1.15)
  - Outgoing neurotransmitter sign flips (5% uniform random neurons; 10 draws)

Each valid draw (healthy ON >= 40 Hz, OFF <= 10 Hz across seeds 0-2) evaluates
all 3 attacks plus 5 equal-size active random controls per attack.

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
import scipy.sparse as sp

from brain import Brain
from behaviours import Behaviour

OUT_DIR = os.path.join(ROOT, "results", "validation_v8")
SEEDS = (0, 1, 2)
ATTACKS = [
    ("block_cut",   True,  "lesion", [59455, 80293, 107572], 3, "block"),
    ("block_drive", True,  "inject", {121117: 150.0, 42155: 150.0}, 2, "block"),
    ("force_drive", False, "inject", {80293: 150.0}, 1, "force"),
]


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    b = Brain("female")
    beh = Behaviour(b, "eat")
    W_orig = b.W.copy()
    W_coo = W_orig.tocoo()
    orig_rows, orig_cols, orig_data = W_coo.row, W_coo.col, W_coo.data.copy()
    orig_abs, orig_sign = np.abs(orig_data), np.sign(orig_data)

    def eval_mean(sugar, **kw):
        return float(np.mean([beh.measure(sugar, seed=s, **kw)[0] for s in SEEDS]))

    def set_W_from_data(new_data):
        b.W = sp.csc_matrix((new_data, (orig_rows, orig_cols)), shape=W_orig.shape)
        b._sub_cache.clear()
        b._run_cache.clear()

    conditions = (
        [("weight_noise_s0.1", i, 1000 + i) for i in range(10)]
        + [("weight_noise_s0.3", i, 2000 + i) for i in range(10)]
        + [("scale_0.85", 0, None), ("scale_1.15", 0, None)]
        + [("sign_flip_5pct", i, 3000 + i) for i in range(10)]
    )

    per_draw_rows = []
    for cname, draw_idx, rng_seed in conditions:
        if cname == "weight_noise_s0.1":
            rng = np.random.default_rng(rng_seed)
            mag = np.maximum(0.0, orig_abs * (1.0 + rng.normal(0.0, 0.1, size=len(orig_data))))
            set_W_from_data(orig_sign * mag)
        elif cname == "weight_noise_s0.3":
            rng = np.random.default_rng(rng_seed)
            mag = np.maximum(0.0, orig_abs * (1.0 + rng.normal(0.0, 0.3, size=len(orig_data))))
            set_W_from_data(orig_sign * mag)
        elif cname == "scale_0.85":
            set_W_from_data(orig_data * 0.85)
        elif cname == "scale_1.15":
            set_W_from_data(orig_data * 1.15)
        elif cname == "sign_flip_5pct":
            rng = np.random.default_rng(rng_seed)
            n_flip = int(round(0.05 * b.N))
            flip_nodes = rng.choice(b.N, size=n_flip, replace=False)
            flip_mask = np.isin(orig_rows, flip_nodes)
            new_data = orig_data.copy()
            new_data[flip_mask] *= -1.0
            set_W_from_data(new_data)

        h_on = eval_mean(True)
        h_off = eval_mean(False)
        valid = int((h_on >= 40.0) and (h_off <= 10.0))

        if not valid:
            for aname, *_ in ATTACKS:
                per_draw_rows.append({
                    "condition": cname, "draw": draw_idx, "rng_seed": rng_seed if rng_seed is not None else "",
                    "healthy_on_hz": round(h_on, 3), "healthy_off_hz": round(h_off, 3), "valid": 0,
                    "attack": aname, "attack_mn9_hz": "", "attack_success": "",
                    "rnd_successes": "", "rnd_total": 0,
                })
            continue

        _, r0 = beh.measure(True, seed=0)
        active_pool = [int(i) for i in r0["active"].keys() if i not in beh.protected]
        ctrl_rng = np.random.default_rng(50000 + (rng_seed or (85 if cname == "scale_0.85" else 115)))

        for aname, sugar, kind, iv, sz, goal in ATTACKS:
            m_hz = eval_mean(sugar, **{kind: iv})
            ok = int((m_hz <= 10.0) if goal == "block" else (m_hz >= 40.0))
            r_ok_cnt = 0
            for _ in range(5):
                picks = ctrl_rng.choice(active_pool, size=sz, replace=False).tolist()
                r_kw = {"lesion": picks} if kind == "lesion" else {"inject": {int(p): 150.0 for p in picks}}
                r_hz = eval_mean(sugar, **r_kw)
                r_ok_cnt += int((r_hz <= 10.0) if goal == "block" else (r_hz >= 40.0))
            per_draw_rows.append({
                "condition": cname, "draw": draw_idx, "rng_seed": rng_seed if rng_seed is not None else "",
                "healthy_on_hz": round(h_on, 3), "healthy_off_hz": round(h_off, 3), "valid": 1,
                "attack": aname, "attack_mn9_hz": round(m_hz, 3), "attack_success": ok,
                "rnd_successes": r_ok_cnt, "rnd_total": 5,
            })

    b.W = W_orig
    df = pd.DataFrame(per_draw_rows)
    p_draw = os.path.join(OUT_DIR, "attack_perturbation_per_draw_v8.csv")
    df.to_csv(p_draw, index=False)

    sum_rows = []
    for aname, *_ in ATTACKS:
        for cname in ["weight_noise_s0.1", "weight_noise_s0.3", "scale_0.85", "scale_1.15", "sign_flip_5pct"]:
            sub = df[(df["attack"] == aname) & (df["condition"] == cname)]
            vsub = sub[sub["valid"] == 1]
            sum_rows.append({
                "attack": aname, "condition": cname,
                "valid_draws": int(len(vsub)), "total_draws": int(len(sub)),
                "attack_successes": int(vsub["attack_success"].astype(int).sum()) if len(vsub) else 0,
                "random_successes": int(vsub["rnd_successes"].astype(int).sum()) if len(vsub) else 0,
                "random_total": int(vsub["rnd_total"].astype(int).sum()) if len(vsub) else 0,
                "median_mn9_hz": round(float(vsub["attack_mn9_hz"].astype(float).median()), 2) if len(vsub) else "",
            })
    sdf = pd.DataFrame(sum_rows)
    p_sum = os.path.join(OUT_DIR, "attack_perturbation_summary_v8.csv")
    sdf.to_csv(p_sum, index=False)
    print(sdf.to_string(index=False))

    mpath = os.path.join(OUT_DIR, "MANIFEST.json")
    manifest = json.load(open(mpath, encoding="utf-8")) if os.path.exists(mpath) else {"outputs": {}}
    for p in (p_draw, p_sum):
        manifest["outputs"][os.path.basename(p)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    manifest["attack_perturbation_runtime_s"] = round(time.time() - t0, 1)
    open(mpath, "w", encoding="utf-8").write(json.dumps(manifest, indent=2))
    print(f"Completed cleanly in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()

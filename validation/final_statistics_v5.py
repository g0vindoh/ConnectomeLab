"""
final_statistics_v5.py — Paired Wilcoxon, Exact McNemar, and Holm Stats
for Held-Out Hub vs. Random Silencing (1%, 2%, 5%, seeds 100-119).
"""

import os
import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IN_CSV = os.path.join(ROOT, "results", "final_v5", "hub_vs_random_silencing_per_seed.csv")
OUT_CSV = os.path.join(ROOT, "results", "final_v5", "hub_vs_random_stats_v5.csv")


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


def main():
    df = pd.read_csv(IN_CSV)
    rows = []
    for lvl in ["1%", "2%", "5%"]:
        h_df = df[(df["lesion_level"] == lvl) & (df["arm"] == "hub")].sort_values("seed")
        r_df = df[(df["lesion_level"] == lvl) & (df["arm"] == "random")].sort_values("seed")
        assert len(h_df) == 20 and len(r_df) == 20
        assert h_df["seed"].tolist() == list(range(100, 120))
        assert r_df["seed"].tolist() == list(range(100, 120))

        hv = h_df["mn9_hz"].values
        rv = r_df["mn9_hz"].values
        diff = hv - rv
        nz = diff[np.abs(diff) >= 1e-12]
        method = "approx" if len(np.unique(np.abs(nz))) < len(nz) else "exact"
        _, pw = wilcoxon(diff, alternative="two-sided", zero_method="wilcox", method=method)

        hp = hv >= 73.6
        rp = rv >= 73.6
        both_pass = int(np.sum(hp & rp))
        only_hub = int(np.sum(hp & ~rp))
        only_random = int(np.sum(~hp & rp))
        both_fail = int(np.sum(~hp & ~rp))
        nd = only_hub + only_random
        pm = 1.0 if nd == 0 else float(binomtest(only_hub, nd, 0.5, alternative="two-sided").pvalue)

        rows.append({
            "family": "hub_vs_random_silencing_3levels",
            "lesion_level": lvl,
            "n": 20,
            "hub_mean_hz": float(np.mean(hv)),
            "hub_sd_hz": float(np.std(hv, ddof=0)),
            "hub_pass_73_6": int(np.sum(hp)),
            "random_mean_hz": float(np.mean(rv)),
            "random_sd_hz": float(np.std(rv, ddof=0)),
            "random_pass_73_6": int(np.sum(rp)),
            "both_pass": both_pass,
            "only_hub_pass": only_hub,
            "only_random_pass": only_random,
            "both_fail": both_fail,
            "p_wilcoxon": float(pw),
            "wilcoxon_method": method,
            "p_mcnemar": pm,
        })

    pw_h = holm_adjust([r["p_wilcoxon"] for r in rows])
    pm_h = holm_adjust([r["p_mcnemar"] for r in rows])
    for i, r in enumerate(rows):
        r["p_wilcoxon_holm"] = pw_h[i]
        r["p_mcnemar_holm"] = pm_h[i]

    out = pd.DataFrame(rows)
    out.to_csv(OUT_CSV, index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()

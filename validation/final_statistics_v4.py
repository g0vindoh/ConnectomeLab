"""
final_statistics_v4.py — Reproducible Statistical Pipeline for ConnectomeLab
===========================================================================
Regenerates all paired Wilcoxon signed-rank tests, exact two-sided McNemar
tests, and Holm-adjusted p-values directly from the saved per-seed CSVs:
  - results/audit_rerun/stroke_repair_per_seed.csv
  - results/defender_pp/per_seed_v2.csv
  - results/defender_pp/per_seed_v3.csv
  - results/final_v4/ppl1_strata_original.csv (+ flywire_annotations.tsv)

Outputs machine-readable CSVs, README.md, and MANIFEST.json in results/final_v4/.
"""

import json
import os
import numpy as np
import pandas as pd
from scipy.stats import binomtest, wilcoxon

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "results", "final_v4")
os.makedirs(OUT_DIR, exist_ok=True)


def holm_adjust(pvals):
    """Holm-Bonferroni step-down adjustment."""
    m = len(pvals)
    if m == 0:
        return []
    pvals = np.asarray(pvals, dtype=float)
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, pvals[idx] * (m - rank))
        running_max = max(running_max, val)
        adj[idx] = running_max
    return adj.tolist()


def paired_wilcoxon(a, b):
    """Two-sided paired Wilcoxon signed-rank test with zero-diff & tie reporting."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    diff = a - b
    n_zero = int(np.sum(np.abs(diff) < 1e-12))
    nz = diff[np.abs(diff) >= 1e-12]
    if len(nz) == 0:
        return 1.0, "all_zero", n_zero
    has_ties = len(np.unique(np.abs(nz))) < len(nz)
    method = "approx" if (has_ties or len(nz) > 25) else "exact"
    try:
        _, p = wilcoxon(diff, alternative="two-sided", zero_method="wilcox", method=method)
        return float(p), method, n_zero
    except Exception:
        _, p = wilcoxon(diff, alternative="two-sided", zero_method="wilcox")
        return float(p), "fallback", n_zero


def exact_mcnemar(pass_a, pass_b):
    """Exact two-sided McNemar test on paired binary pass/fail arrays."""
    pa = np.asarray(pass_a, dtype=bool)
    pb = np.asarray(pass_b, dtype=bool)
    both_pass = int(np.sum(pa & pb))
    only_a = int(np.sum(pa & ~pb))
    only_b = int(np.sum(~pa & pb))
    both_fail = int(np.sum(~pa & ~pb))
    n_disc = only_a + only_b
    p = 1.0 if n_disc == 0 else float(binomtest(only_a, n_disc, 0.5, alternative="two-sided").pvalue)
    return p, both_pass, only_a, only_b, both_fail


def assert_paired_seeds(df_a, df_b, expected_n=20):
    sa = df_a["seed"].tolist()
    sb = df_b["seed"].tolist()
    assert len(sa) == expected_n, f"Expected n={expected_n}, got {len(sa)}"
    assert sa == sb, f"Seed mismatch: {sa} != {sb}"


def run_tier1_stroke():
    sr = pd.read_csv(os.path.join(ROOT, "results", "audit_rerun", "stroke_repair_per_seed.csv"))
    rows = []
    for thr_label, thr_val in [("primary_73.6Hz", 73.6), ("sensitivity_72.8Hz", 72.8)]:
        tmp = []
        for lvl in ["1.0%_hub", "2.0%_hub"]:
            sub = sr[sr["lesion_level"] == lvl].sort_values("seed")
            assert len(sub) == 20 and sub["seed"].tolist() == list(range(100, 120))
            def_hz = sub["defender_mn9_hz"].values
            for comp_name, comp_col in [("none", "damaged_mn9_hz"), ("random_edits", "random_mn9_hz")]:
                comp_hz = sub[comp_col].values
                pw, w_method, n_zero = paired_wilcoxon(def_hz, comp_hz)
                pm, bp, oa, ob, bf = exact_mcnemar(def_hz >= thr_val, comp_hz >= thr_val)
                tmp.append({
                    "threshold_regime": thr_label,
                    "threshold_hz": thr_val,
                    "family": f"tier1_stroke_{thr_label}_4tests",
                    "lesion_level": lvl,
                    "comparison": f"Defender vs {comp_name}",
                    "n": 20,
                    "def_mean_hz": float(np.mean(def_hz)),
                    "def_sd_hz": float(np.std(def_hz, ddof=0)),
                    "comp_mean_hz": float(np.mean(comp_hz)),
                    "comp_sd_hz": float(np.std(comp_hz, ddof=0)),
                    "def_pass_k": int(np.sum(def_hz >= thr_val)),
                    "comp_pass_k": int(np.sum(comp_hz >= thr_val)),
                    "both_pass": bp,
                    "only_defender": oa,
                    "only_comparator": ob,
                    "both_fail": bf,
                    "p_wilcoxon": pw,
                    "wilcoxon_method": w_method,
                    "wilcoxon_zero_diffs": n_zero,
                    "p_mcnemar": pm,
                })
        pw_adj = holm_adjust([r["p_wilcoxon"] for r in tmp])
        pm_adj = holm_adjust([r["p_mcnemar"] for r in tmp])
        for i, r in enumerate(tmp):
            r["p_wilcoxon_holm"] = pw_adj[i]
            r["p_mcnemar_holm"] = pm_adj[i]
            rows.append(r)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(OUT_DIR, "tier1_stroke_stats_v4.csv"), index=False)
    return out


def run_tier2_paired_csv(csv_path, damages, out_name, headline_name=None):
    df = pd.read_csv(csv_path)
    rows = []
    headline_tmp = []

    for stage in ["setB", "armR"]:
        expected_seeds = list(range(300, 320)) if stage == "setB" else list(range(400, 420))
        for dmg in damages:
            grp = df[(df["stage"] == stage) & (df["damage"] == dmg)]
            none_df = grp[grp["arm"] == "none"].sort_values("seed")
            assert none_df["seed"].tolist() == expected_seeds

            # Family 1: all 9 non-none arms vs none
            non_none_arms = [a for a in grp["arm"].unique() if a != "none"]
            fam1 = []
            for arm in non_none_arms:
                sub = grp[grp["arm"] == arm].sort_values("seed")
                assert_paired_seeds(sub, none_df)
                pw, w_method, n_zero = paired_wilcoxon(sub["target_mean_hz"].values, none_df["target_mean_hz"].values)
                pm, bp, oa, ob, bf = exact_mcnemar(sub["capped_pass"].values, none_df["capped_pass"].values)
                rec = {
                    "family": f"{out_name}_{stage}_{dmg}_vs_none_9arms",
                    "stage": stage,
                    "damage": dmg,
                    "arm_a": arm,
                    "arm_b": "none",
                    "n": 20,
                    "a_mean_hz": float(sub["target_mean_hz"].mean()),
                    "a_sd_hz": float(sub["target_mean_hz"].std(ddof=0)),
                    "a_pass_k": int(sub["capped_pass"].sum()),
                    "a_overshoot": int(sub["overshoot_flag"].sum()),
                    "b_mean_hz": float(none_df["target_mean_hz"].mean()),
                    "b_sd_hz": float(none_df["target_mean_hz"].std(ddof=0)),
                    "b_pass_k": int(none_df["capped_pass"].sum()),
                    "both_pass": bp,
                    "only_a": oa,
                    "only_b": ob,
                    "both_fail": bf,
                    "p_wilcoxon": pw,
                    "wilcoxon_method": w_method,
                    "wilcoxon_zero_diffs": n_zero,
                    "p_mcnemar": pm,
                }
                fam1.append(rec)
                if headline_name and arm == "router":
                    h_rec = dict(rec)
                    h_rec["family"] = headline_name
                    headline_tmp.append(h_rec)

            pw_adj = holm_adjust([r["p_wilcoxon"] for r in fam1])
            pm_adj = holm_adjust([r["p_mcnemar"] for r in fam1])
            for i, r in enumerate(fam1):
                r["p_wilcoxon_holm"] = pw_adj[i]
                r["p_mcnemar_holm"] = pm_adj[i]
                rows.append(r)

            # Family 2: router vs controls (3 tests)
            r_df = grp[grp["arm"] == "router"].sort_values("seed")
            fam2 = []
            for ctrl in ["random_pool", "Active-Ctrl", "scrambled_wiring"]:
                c_df = grp[grp["arm"] == ctrl].sort_values("seed")
                assert_paired_seeds(r_df, c_df)
                pw, w_method, n_zero = paired_wilcoxon(r_df["target_mean_hz"].values, c_df["target_mean_hz"].values)
                pm, bp, oa, ob, bf = exact_mcnemar(r_df["capped_pass"].values, c_df["capped_pass"].values)
                fam2.append({
                    "family": f"{out_name}_{stage}_{dmg}_router_vs_controls_3tests",
                    "stage": stage,
                    "damage": dmg,
                    "arm_a": "router",
                    "arm_b": ctrl,
                    "n": 20,
                    "a_mean_hz": float(r_df["target_mean_hz"].mean()),
                    "a_sd_hz": float(r_df["target_mean_hz"].std(ddof=0)),
                    "a_pass_k": int(r_df["capped_pass"].sum()),
                    "a_overshoot": int(r_df["overshoot_flag"].sum()),
                    "b_mean_hz": float(c_df["target_mean_hz"].mean()),
                    "b_sd_hz": float(c_df["target_mean_hz"].std(ddof=0)),
                    "b_pass_k": int(c_df["capped_pass"].sum()),
                    "both_pass": bp,
                    "only_a": oa,
                    "only_b": ob,
                    "both_fail": bf,
                    "p_wilcoxon": pw,
                    "wilcoxon_method": w_method,
                    "wilcoxon_zero_diffs": n_zero,
                    "p_mcnemar": pm,
                })
            pw_adj2 = holm_adjust([r["p_wilcoxon"] for r in fam2])
            pm_adj2 = holm_adjust([r["p_mcnemar"] for r in fam2])
            for i, r in enumerate(fam2):
                r["p_wilcoxon_holm"] = pw_adj2[i]
                r["p_mcnemar_holm"] = pm_adj2[i]
                rows.append(r)

            # Family 3: router vs oracles (where present)
            oracles = [o for o in ["global_g_star", "cluster_g_c"] if o in grp["arm"].values]
            if oracles:
                fam3 = []
                for orc in oracles:
                    o_df = grp[grp["arm"] == orc].sort_values("seed")
                    assert_paired_seeds(r_df, o_df)
                    pw, w_method, n_zero = paired_wilcoxon(r_df["target_mean_hz"].values, o_df["target_mean_hz"].values)
                    pm, bp, oa, ob, bf = exact_mcnemar(r_df["capped_pass"].values, o_df["capped_pass"].values)
                    fam3.append({
                        "family": f"{out_name}_{stage}_{dmg}_router_vs_oracles_{len(oracles)}tests",
                        "stage": stage,
                        "damage": dmg,
                        "arm_a": "router",
                        "arm_b": orc,
                        "n": 20,
                        "a_mean_hz": float(r_df["target_mean_hz"].mean()),
                        "a_sd_hz": float(r_df["target_mean_hz"].std(ddof=0)),
                        "a_pass_k": int(r_df["capped_pass"].sum()),
                        "a_overshoot": int(r_df["overshoot_flag"].sum()),
                        "b_mean_hz": float(o_df["target_mean_hz"].mean()),
                        "b_sd_hz": float(o_df["target_mean_hz"].std(ddof=0)),
                        "b_pass_k": int(o_df["capped_pass"].sum()),
                        "both_pass": bp,
                        "only_a": oa,
                        "only_b": ob,
                        "both_fail": bf,
                        "p_wilcoxon": pw,
                        "wilcoxon_method": w_method,
                        "wilcoxon_zero_diffs": n_zero,
                        "p_mcnemar": pm,
                    })
                pw_adj3 = holm_adjust([r["p_wilcoxon"] for r in fam3])
                pm_adj3 = holm_adjust([r["p_mcnemar"] for r in fam3])
                for i, r in enumerate(fam3):
                    r["p_wilcoxon_holm"] = pw_adj3[i]
                    r["p_mcnemar_holm"] = pm_adj3[i]
                    rows.append(r)

    out_df = pd.DataFrame(rows)
    out_df.to_csv(os.path.join(OUT_DIR, f"{out_name}_stats_v4.csv"), index=False)

    if headline_tmp:
        pw_h = holm_adjust([r["p_wilcoxon"] for r in headline_tmp])
        pm_h = holm_adjust([r["p_mcnemar"] for r in headline_tmp])
        for i, r in enumerate(headline_tmp):
            r["p_wilcoxon_holm"] = pw_h[i]
            r["p_mcnemar_holm"] = pm_h[i]
        pd.DataFrame(headline_tmp).to_csv(os.path.join(OUT_DIR, f"{out_name}_headline_stats_v4.csv"), index=False)

    return out_df


def annotate_ppl1_strata():
    strata_path = os.path.join(OUT_DIR, "ppl1_strata_original.csv")
    ann_path = os.path.join(ROOT, "data", "female_flywire", "flywire_annotations.tsv")
    sdf = pd.read_csv(strata_path)
    ann = pd.read_csv(ann_path, sep="\t", low_memory=False)
    ann["root_id"] = ann["root_id"].astype(np.int64)
    merged = sdf.merge(
        ann[["root_id", "cell_type", "hemibrain_type", "side", "super_class", "cell_class"]],
        left_on="flywire_id",
        right_on="root_id",
        how="left",
    ).drop(columns=["root_id"])
    merged.to_csv(os.path.join(OUT_DIR, "ppl1_strata_annotated_v4.csv"), index=False)
    return merged


def main():
    t1 = run_tier1_stroke()
    t2_diff = run_tier2_paired_csv(
        os.path.join(ROOT, "results", "defender_pp", "per_seed_v2.csv"),
        ["all_dan_30", "all_dan_50"],
        "tier2_diffuse_dan",
    )
    t2_ppl1 = run_tier2_paired_csv(
        os.path.join(ROOT, "results", "defender_pp", "per_seed_v3.csv"),
        ["PPL1_50", "PPL1_75", "PPL1_100"],
        "tier2_ppl1_v3",
        headline_name="tier2_ppl1_v3_headline_router_vs_none_6tests",
    )
    strata = annotate_ppl1_strata()

    print("Tier 1 stroke rows:", len(t1))
    print(t1[t1["threshold_regime"] == "primary_73.6Hz"][["lesion_level", "comparison", "def_pass_k", "comp_pass_k", "only_defender", "only_comparator", "p_wilcoxon", "p_wilcoxon_holm", "p_mcnemar", "p_mcnemar_holm"]].to_string(index=False))
    print("\nTier 2 PPL1 v3 headline (6 conditions):")
    h = pd.read_csv(os.path.join(OUT_DIR, "tier2_ppl1_v3_headline_stats_v4.csv"))
    print(h[["stage", "damage", "a_pass_k", "b_pass_k", "only_a", "only_b", "p_mcnemar", "p_mcnemar_holm", "p_wilcoxon", "p_wilcoxon_holm"]].to_string(index=False))
    print("\nPPL1 strata counts:", strata["stratum"].value_counts().to_dict())

    manifest = {
        "script": "validation/final_statistics_v4.py",
        "inputs": [
            "results/audit_rerun/stroke_repair_per_seed.csv",
            "results/defender_pp/per_seed_v2.csv",
            "results/defender_pp/per_seed_v3.csv",
            "results/final_v4/ppl1_strata_original.csv",
            "data/female_flywire/flywire_annotations.tsv",
        ],
        "outputs": [
            "results/final_v4/tier1_stroke_stats_v4.csv",
            "results/final_v4/tier2_diffuse_dan_stats_v4.csv",
            "results/final_v4/tier2_ppl1_v3_stats_v4.csv",
            "results/final_v4/tier2_ppl1_v3_headline_stats_v4.csv",
            "results/final_v4/ppl1_strata_annotated_v4.csv",
        ],
        "strata_counts": {str(k): int(v) for k, v in strata["stratum"].value_counts().items()},
    }
    with open(os.path.join(OUT_DIR, "MANIFEST.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)


if __name__ == "__main__":
    main()

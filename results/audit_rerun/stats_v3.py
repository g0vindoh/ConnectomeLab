import csv
import math
import pathlib
import pandas as pd
from scipy.stats import t as t_dist, fisher_exact, wilcoxon

ROOT = pathlib.Path(__file__).resolve().parents[2]
sw = pd.read_csv(ROOT / "results" / "disease_like" / "stroke_lesion_sweep.csv")
sr = pd.read_csv(ROOT / "results" / "disease_like" / "stroke_lesion_repair.csv")
dr = pd.read_csv(ROOT / "results" / "disease_like" / "dan_v2_repair.csv")


def get_row(df, cond):
    q = df
    for k, v in cond.items():
        q = q[q[k] == v]
    r = q.iloc[0]
    m = float(r["rate_mean"])
    sd_pop = float(r["rate_std"])
    n = int(r["sample_size"])
    sd_samp = sd_pop * math.sqrt(n / (n - 1)) if n > 1 else sd_pop  # CSVs use np.std (ddof=0)
    succ = float(r["success_rate"]) if "success_rate" in r else float(r["pass_rate"])
    return m, sd_pop, sd_samp, n, succ


def welch_from_samp(m1, s1, n1, m2, s2, n2):
    se = math.sqrt((s1 ** 2) / n1 + (s2 ** 2) / n2)
    diff = m1 - m2
    t_stat = diff / se
    df = ((s1 ** 2 / n1 + s2 ** 2 / n2) ** 2) / (
        ((s1 ** 2 / n1) ** 2) / (n1 - 1) + ((s2 ** 2 / n2) ** 2) / (n2 - 1)
    )
    p_two = 2.0 * float(t_dist.sf(abs(t_stat), df))
    t_crit = float(t_dist.ppf(0.975, df))
    ci_lo, ci_hi = diff - t_crit * se, diff + t_crit * se
    return diff, se, df, t_stat, p_two, ci_lo, ci_hi


def tost_from_samp(m1, s1, n1, m2, s2, n2, delta):
    diff, se, df, _, _, _, _ = welch_from_samp(m1, s1, n1, m2, s2, n2)
    # H01: diff <= -delta  (reject if diff is > -delta)
    t1 = (diff + delta) / se
    p1 = float(t_dist.sf(t1, df))
    # H02: diff >= +delta  (reject if diff is < +delta)
    t2 = (diff - delta) / se
    p2 = float(t_dist.cdf(t2, df))
    return max(p1, p2), t1, p1, t2, p2


def holm(pvals):
    m = len(pvals)
    idx_sorted = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    prev_max = 0.0
    for rank, idx in enumerate(idx_sorted):
        val = min(1.0, (m - rank) * pvals[idx])
        prev_max = max(prev_max, val)
        adj[idx] = prev_max
    return adj


rows = []

# ---------------- Family 1: Stroke superiority ----------------
fam1_specs = [
    ("Stroke 2% hub vs 2% random (MN9)", *get_row(sw, {"behaviour": "eat", "lesion_type": "hub_targeted", "lesion_fraction": 0.02}),
     *get_row(sw, {"behaviour": "eat", "lesion_type": "random", "lesion_fraction": 0.02})),
    ("Stroke 1% hub: Defender++ vs random repair", *get_row(sr, {"lesion_level": "1.0%_hub", "condition": "defender_repair"}),
     *get_row(sr, {"lesion_level": "1.0%_hub", "condition": "random_repair"})),
    ("Stroke 2% hub: Defender++ vs random repair", *get_row(sr, {"lesion_level": "2.0%_hub", "condition": "defender_repair"}),
     *get_row(sr, {"lesion_level": "2.0%_hub", "condition": "random_repair"})),
]

fam1_raw_p = []
fam1_calc = []
for name, m1, sp1, ss1, n1, _, m2, sp2, ss2, n2, _ in fam1_specs:
    diff, se, df, t_stat, p_two, ci_lo, ci_hi = welch_from_samp(m1, ss1, n1, m2, ss2, n2)
    fam1_raw_p.append(p_two)
    fam1_calc.append((name, m1, sp1, n1, m2, sp2, n2, diff, df, t_stat, p_two, ci_lo, ci_hi))

fam1_holm = holm(fam1_raw_p)
for (name, m1, sp1, n1, m2, sp2, n2, diff, df, t_stat, p_two, ci_lo, ci_hi), p_h in zip(fam1_calc, fam1_holm):
    rows.append([
        "Family 1 (Stroke superiority)", name, "Welch t-test (from summary mean/SD, ddof=0->1)",
        n1, n2, round(m1, 2), round(sp1, 2), round(m2, 2), round(sp2, 2),
        round(diff, 3), round(ci_lo, 3), round(ci_hi, 3), round(t_stat, 4), round(df, 2),
        f"{p_two:.3e}", f"{p_h:.3e}", ""
    ])

# ---------------- Pass rates: Fisher's exact test ----------------
for lvl, label in [("1.0%_hub", "Stroke 1% pass rate: Defender++ vs random"), ("2.0%_hub", "Stroke 2% pass rate: Defender++ vs random")]:
    m1, sp1, _, n1, su1 = get_row(sr, {"lesion_level": lvl, "condition": "defender_repair"})
    m2, sp2, _, n2, su2 = get_row(sr, {"lesion_level": lvl, "condition": "random_repair"})
    k1, k2 = int(round(su1 * n1)), int(round(su2 * n2))
    odds, p_fish = fisher_exact([[k1, n1 - k1], [k2, n2 - k2]], alternative="two-sided")
    rows.append([
        "Stroke pass rate", label, "Fisher exact test (two-sided)",
        n1, n2, k1, n1 - k1, k2, n2 - k2,
        k1 - k2, "", "", f"OR={odds:.3g}", "",
        f"{p_fish:.3e}", "", f"{k1}/{n1} vs {k2}/{n2}"
    ])

# ---------------- Family 2: DAN (20/30/50%) + TOST ----------------
H_dan = 63.67
margins = [("5%", 0.05 * H_dan), ("2.5%", 0.025 * H_dan), ("10%", 0.10 * H_dan)]
dan_levels = [("20.0%_removal", "DAN 20% loss: Defender vs Random Search"),
              ("30.0%_removal", "DAN 30% loss: Defender vs Random Search"),
              ("50.0%_removal", "DAN 50% loss: Defender vs Random Search")]

tost_by_margin = {lbl: [] for lbl, _ in margins}
dan_calcs = []
for lv, name in dan_levels:
    m1, sp1, ss1, n1, _ = get_row(dr, {"removal_level": lv, "condition": "defender_repair_b40"})
    m2, sp2, ss2, n2, _ = get_row(dr, {"removal_level": lv, "condition": "random_search_b40"})
    diff, se, df, t_stat, p_two, ci_lo, ci_hi = welch_from_samp(m1, ss1, n1, m2, ss2, n2)
    dan_calcs.append((lv, name, m1, sp1, ss1, n1, m2, sp2, ss2, n2, diff, df, t_stat, p_two, ci_lo, ci_hi))
    for mlbl, delta in margins:
        p_tost, _, _, _, _ = tost_from_samp(m1, ss1, n1, m2, ss2, n2, delta)
        tost_by_margin[mlbl].append(p_tost)

tost_holm = {mlbl: holm(pvals) for mlbl, pvals in tost_by_margin.items()}

for idx, (lv, name, m1, sp1, ss1, n1, m2, sp2, ss2, n2, diff, df, t_stat, p_two, ci_lo, ci_hi) in enumerate(dan_calcs):
    tost_notes = []
    for mlbl, delta in margins:
        p_raw = tost_by_margin[mlbl][idx]
        p_adj = tost_holm[mlbl][idx]
        tost_notes.append(f"TOST@{mlbl}(+/-{delta:.2f}Hz): p={p_raw:.3e}, p_holm={p_adj:.3e}")
    rows.append([
        "Family 2 (DAN superiority + TOST)", name, "Welch t-test (unadjusted) + TOST",
        n1, n2, round(m1, 2), round(sp1, 2), round(m2, 2), round(sp2, 2),
        round(diff, 3), round(ci_lo, 3), round(ci_hi, 3), round(t_stat, 4), round(df, 2),
        f"{p_two:.3e}", f"{tost_holm['5%'][idx]:.3e} (TOST 5% Holm)", " | ".join(tost_notes)
    ])

# ---------------- Descriptive Welch test: healthy seeds 1-8 vs 10-14 ----------------
diff_h, se_h, df_h, t_h, p_h, lo_h, hi_h = welch_from_samp(
    103.33, 6.24 * math.sqrt(8 / 7), 8,
    92.0, 8.06 * math.sqrt(5 / 4), 5
)
rows.append([
    "Descriptive healthy protocol check", "Healthy MN9 seeds 1-8 vs seeds 10-14", "Welch t-test (descriptive)",
    8, 5, 103.33, 6.24, 92.0, 8.06, round(diff_h, 3), round(lo_h, 3), round(hi_h, 3),
    round(t_h, 4), round(df_h, 2), f"{p_h:.3e}", "", ""
])

# ---------------- Paired Wilcoxon robustness from stroke_repair_per_seed.csv ----------------
ps_df = pd.read_csv(ROOT / "results" / "audit_rerun" / "stroke_repair_per_seed.csv")
for lvl, label in [("1.0%_hub", "Stroke 1% hub: Defender++ vs random (paired)"),
                   ("2.0%_hub", "Stroke 2% hub: Defender++ vs random (paired)")]:
    sub = ps_df[ps_df["lesion_level"] == lvl]
    d_arr = sub["defender_mn9_hz"].values
    r_arr = sub["random_mn9_hz"].values
    w_stat, p_wil = wilcoxon(d_arr, r_arr, alternative="two-sided")
    rows.append([
        "Stroke paired robustness", label, "Wilcoxon signed-rank (per-seed CSV, n=20)",
        len(d_arr), len(r_arr), round(float(d_arr.mean()), 2), round(float(d_arr.std(ddof=0)), 2),
        round(float(r_arr.mean()), 2), round(float(r_arr.std(ddof=0)), 2),
        round(float((d_arr - r_arr).mean()), 3), "", "", f"W={float(w_stat):.4f}", "",
        f"{float(p_wil):.3e}", "", "stroke_repair_per_seed.csv"
    ])

out_p = ROOT / "results" / "audit_rerun" / "stats.csv"
header = ["family", "comparison", "test", "n1", "n2", "m1_or_pass1", "sd1_or_fail1",
          "m2_or_pass2", "sd2_or_fail2", "diff", "ci95_lo", "ci95_hi", "stat", "df",
          "p_raw", "p_holm", "notes"]
with out_p.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(header)
    w.writerows(rows)

print(out_p.read_text(encoding="utf-8"))

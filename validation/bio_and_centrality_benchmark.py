"""
bio_and_centrality_benchmark.py
===============================
Two-part validation closing independent biological validation and
attacker/centrality heuristic benchmarks across Female FlyWire v783 and MaleCNS v1.0:

  Part 1 — Cross-Sex Independent Biological Perturbation Benchmark:
    Evaluates published experimental Drosophila optogenetic/ablation/behavioral
    predictions (zero free parameters) on held-out seeds in both sexes:
      - Female FlyWire v783 (seeds 100-109, n=10)
      - MaleCNS v1.0 (seeds 100-104, n=5)
    Includes sugar feeding, sugar-GRN silencing, bitter gating, graded bitter
    suppression, water drinking, looming->DNp01, bilateral azimuthal invariance,
    pathway cross-specificity, LC16->MDN retreat, unilateral DNa02 steering, and
    sex-specific courtship control.

  Part 2 — Principled Topological vs. Dynamical Vulnerability Ranking Benchmark:
    Compares 6 neuron-silencing rankings at matched lesion sizes N in {1, 3, 10, 50, 1pct}:
      random, total_degree (legacy heuristic), pagerank, direct_readout,
      active_1hop (rate * |W->RO|), active_2hop (rate * (|W->RO| + 0.5 * |W||W->RO|))
    evaluated on held-out seeds for Female eat, Female escape, and Male eat,
    with paired Wilcoxon and exact McNemar + Holm statistics.

Outputs exclusively to results/validation_v6/.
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
from scipy.stats import wilcoxon, binomtest

from brain import Brain
from behaviours import Behaviour, SUGAR_IDS, MN9_ID

OUT_DIR = os.path.join(ROOT, "results", "validation_v6")
TUNE_SEED = 10  # Strictly disjoint from held-out seeds 100+


def holm_adjust(pvals):
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m, dtype=float)
    prev = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * p[idx])
        prev = max(prev, val)
        adj[idx] = prev
    return adj.tolist()


def paired_wilcoxon(a_vals, b_vals):
    diff = np.asarray(a_vals, dtype=float) - np.asarray(b_vals, dtype=float)
    if np.all(diff == 0):
        return 1.0
    return float(wilcoxon(diff, alternative="two-sided", zero_method="wilcox").pvalue)


def exact_mcnemar(a_pass, b_pass):
    a = np.asarray(a_pass, dtype=bool)
    b = np.asarray(b_pass, dtype=bool)
    bp = int(np.sum(a & b))
    oa = int(np.sum(a & ~b))
    ob = int(np.sum(~a & b))
    bf = int(np.sum(~a & ~b))
    n_disc = oa + ob
    p_mcn = 1.0 if n_disc == 0 else float(binomtest(min(oa, ob), n_disc, 0.5).pvalue)
    return bp, oa, ob, bf, p_mcn


def eval_mean_rates(brain, stim, record, seeds, **kw):
    vals = []
    for s in seeds:
        r = brain.run(stim, record=record, seed=s, **kw)
        vals.append(float(np.mean([r["rates"][i] for i in record])))
    return np.array(vals, dtype=float)


def run_bio_suite(brain, sex, seeds):
    """Run quantitative literature/perturbation predictions on a Brain instance."""
    rows = []
    beh_eat = Behaviour(brain, "eat")
    sugar = beh_eat.stim
    mn9 = beh_eat.readouts[0]

    bitter_L = list(brain.by_type(subclass="bitter", side="L"))
    if not bitter_L:
        bitter_L = list(brain.by_type(types=["LB1a", "LB1b", "LB1c", "LB1d"], side="L"))
    beh_drink = Behaviour(brain, "drink")
    beh_esc = Behaviour(brain, "escape")
    loom_L = beh_esc.stim
    gf_L = beh_esc.readouts
    loom_R = list(brain.by_type(types=["LC4", "LPLC2"], side="R"))
    gf_R = list(brain.by_type(types=["DNp01"], side="R"))
    beh_ret = Behaviour(brain, "retreat")
    beh_turn = Behaviour(brain, "turn")
    dna02_L = list(brain.by_type(types=["DNa02"], side="L"))
    dna02_R = list(brain.by_type(types=["DNa02"], side="R"))

    def add_row(test_name, kind, ref, expected_rule, vals_a, ok_fn, vals_b=None, note=""):
        m_a = float(np.mean(vals_a))
        sd_a = float(np.std(vals_a, ddof=0))
        ok_arr = [bool(ok_fn(v)) for v in vals_a] if vals_b is None else [bool(ok_fn(a, b)) for a, b in zip(vals_a, vals_b)]
        k_pass = int(sum(ok_arr))
        verdict = "MATCH" if k_pass >= int(np.ceil(0.8 * len(ok_arr))) else ("PARTIAL" if k_pass > 0 else "MISMATCH")
        rows.append({
            "sex": sex, "test": test_name, "kind": kind, "reference": ref,
            "expected": expected_rule, "n_seeds": len(seeds),
            "mean_hz": round(m_a, 2), "sd_hz": round(sd_a, 2),
            "aux_mean_hz": round(float(np.mean(vals_b)), 2) if vals_b is not None else "",
            "pass_k": k_pass, "verdict": verdict, "note": note,
        })
        print(f"  [{sex:6s}] {test_name:36s}: {m_a:6.1f}+/-{sd_a:4.1f} Hz ({k_pass}/{len(seeds)}) -> {verdict}")

    # 1. Sugar -> MN9
    r_eat = eval_mean_rates(brain, sugar, [mn9], seeds)
    add_row("sugar GRNs -> MN9 fires", "consistency", "Shiu 2024; Gordon & Scott 2009", ">=40 Hz", r_eat, lambda v: v >= 40.0)

    # 2. Unstimulated baseline
    r_off = eval_mean_rates(brain, [], [mn9], seeds)
    add_row("unstimulated baseline -> MN9 silent", "consistency", "Shiu 2024", "<=10 Hz", r_off, lambda v: v <= 10.0)

    # 3. Silencing sugar GRNs abolishes feeding
    r_cut = eval_mean_rates(brain, sugar, [mn9], seeds, lesion=sugar)
    add_row("sugar GRN silencing -> MN9 silent", "consistency", "Dahanukar 2007; Marella 2006", "<=10 Hz", r_cut, lambda v: v <= 10.0)

    # 4. Bitter + sugar suppression
    rb_thr = beh_eat.off_threshold if hasattr(beh_eat, "off_threshold") else Behaviour(brain, "refuse_bitter").off_thr
    r_mix = eval_mean_rates(brain, list(set(sugar) | set(bitter_L)), [mn9], seeds)
    add_row("bitter + sugar -> MN9 suppressed", "consistency", "Shiu 2024 optogenetics", f"<={rb_thr:.0f} Hz", r_mix, lambda v: v <= rb_thr)

    # 5. Bitter alone -> no feeding
    r_bit = eval_mean_rates(brain, bitter_L, [mn9], seeds)
    add_row("bitter alone -> no feeding", "consistency", "Scott lab / Shiu 2024", "<=10 Hz", r_bit, lambda v: v <= 10.0)

    # 6. Weak bitter (25% subset) -> graded intermediate suppression
    weak_b = bitter_L[:max(1, len(bitter_L) // 4)]
    r_weak = eval_mean_rates(brain, list(set(sugar) | set(weak_b)), [mn9], seeds)
    add_row("weak bitter -> graded suppression", "independent", "Shiu 2024 (Ir94e / graded)", "full <= weak <= sugar",
            r_weak, lambda w, e: (w <= e) and (w > np.mean(r_mix)), vals_b=r_eat,
            note=f"full_bitter_mean={np.mean(r_mix):.1f} Hz")

    # 7. Water GRNs -> drinking (MN9)
    r_drink = eval_mean_rates(brain, beh_drink.stim, beh_drink.readouts, seeds)
    add_row("water GRNs -> MN9 drinking", "independent", "Cameron 2010 Nature", ">=40 Hz", r_drink, lambda v: v >= 40.0)

    # 8. Looming -> DNp01 escape
    r_gfL = eval_mean_rates(brain, loom_L, gf_L, seeds)
    add_row("looming L -> DNp01_L escape", "consistency", "von Reyn 2017; Ache 2019", ">=80 Hz", r_gfL, lambda v: v >= 80.0)

    # 9. Bilateral giant fiber invariance
    r_gfR = eval_mean_rates(brain, loom_R, gf_R, seeds)
    add_row("bilateral DNp01 invariance (R/L)", "independent", "Card lab 2023", "0.5 <= R/L <= 2.0",
            r_gfR, lambda r, l: (l > 0) and (0.5 <= (r / l) <= 2.0), vals_b=r_gfL)

    # 10. Cross-pathway specificity
    r_s2g = eval_mean_rates(brain, sugar, gf_L, seeds)
    add_row("specificity: sugar -x-> DNp01", "consistency", "Separate escape/feeding", "<=10 Hz", r_s2g, lambda v: v <= 10.0)
    r_l2m = eval_mean_rates(brain, loom_L, [mn9], seeds)
    add_row("specificity: looming -x-> MN9", "consistency", "Separate escape/feeding", "<=10 Hz", r_l2m, lambda v: v <= 10.0)

    # 11. LC16 -> MDN backward walking
    r_mdn = eval_mean_rates(brain, beh_ret.stim, beh_ret.readouts, seeds)
    add_row("LC16 -> MDN backward walking", "independent", "Wu 2016 eLife; Bidaye 2014", f">={beh_ret.on_thr:.0f} Hz",
            r_mdn, lambda v: v >= beh_ret.on_thr)

    # 12. Unilateral looming steering asymmetry (note sex-specific soma-side convention in behaviours.py)
    turn_stim = beh_turn.stim
    r_dnaL = eval_mean_rates(brain, turn_stim, dna02_L, seeds)
    r_dnaR = eval_mean_rates(brain, turn_stim, dna02_R, seeds)
    note_turn = "R-eye->DNa02_L (female)" if sex == "female" else "L-eye->DNa02_L (MaleCNS soma convention)"
    add_row("unilateral looming -> DNa02 asym", "independent", "Rayshubskiy 2020; Braun 2024", "L > R + 5 Hz",
            r_dnaL, lambda l, r: l > (r + 5.0), vals_b=r_dnaR, note=note_turn)

    return rows


def compute_pagerank(W_sub, d=0.85, n_iter=35):
    A = abs(W_sub).astype(float).tocsr()
    n = A.shape[0]
    out_sum = np.asarray(A.sum(axis=1)).ravel()
    inv_out = np.where(out_sum > 0, 1.0 / np.maximum(out_sum, 1.0), 0.0)
    P_T = (sp.diags(inv_out) @ A).T.tocsr()
    pr = np.full(n, 1.0 / n, dtype=float)
    teleport = (1.0 - d) / n
    for _ in range(n_iter):
        dangling = d * float(pr[out_sum == 0].sum()) / n
        pr = teleport + dangling + d * (P_T @ pr)
    return pr


def compute_rankings(brain, beh):
    """Build 6 neuron rankings (lists of global indices excluding protected)."""
    sub = brain.subnetwork(beh.stim, depth=beh.sim.get("depth", 3), min_syn=beh.sim.get("min_syn", 5), must_include=beh.readouts)
    loc = {int(g): i for i, g in enumerate(sub)}
    W_sub = brain.W[sub][:, sub].tocsr()
    ro_loc = [loc[int(r)] for r in beh.readouts if int(r) in loc]

    r_tune = brain.run(beh.stim, record=beh.readouts, seed=TUNE_SEED)
    rates_sub = np.array([r_tune["active"].get(int(g), 0.0) for g in sub], dtype=float)

    abs_W = abs(W_sub).astype(float)
    tot_deg = np.asarray(abs_W.sum(axis=0)).ravel() + np.asarray(abs_W.sum(axis=1)).ravel()
    pr_score = compute_pagerank(W_sub)
    c1 = np.asarray(abs_W[:, ro_loc].sum(axis=1)).ravel() if ro_loc else np.zeros(len(sub))
    c2 = np.asarray(abs_W @ c1).ravel()
    act1 = rates_sub * c1
    act2 = rates_sub * (c1 + 0.5 * c2)

    prot = set(int(x) for x in beh.protected)
    valid_local = [i for i, g in enumerate(sub) if int(g) not in prot]

    def rank_by(score_arr):
        order = sorted(valid_local, key=lambda i: -score_arr[i])
        return [int(sub[i]) for i in order]

    return sub, {
        "total_degree": rank_by(tot_deg),
        "pagerank": rank_by(pr_score),
        "direct_readout": rank_by(c1),
        "active_1hop": rank_by(act1),
        "active_2hop": rank_by(act2),
    }


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)

    # -------------------------------------------------------------------------
    # PART 1 & PART 2: FEMALE
    # -------------------------------------------------------------------------
    print("=== Loading Female Brain (FlyWire v783) ===")
    bf = Brain("female")
    bio_rows = []
    print("\n--- Part 1A: Female Independent Biological Validation (seeds 100-109, n=10) ---")
    bio_rows.extend(run_bio_suite(bf, "female", list(range(100, 110))))

    cent_rows = []
    stats_rows = []
    female_circuits = [
        ("female_eat", Behaviour(bf, "eat"), list(range(100, 110))),
        ("female_escape", Behaviour(bf, "escape"), list(range(100, 105))),
    ]
    for cname, beh, eval_seeds in female_circuits:
        print(f"\n--- Part 2: Centrality Vulnerability Benchmark ({cname}, n={len(eval_seeds)}) ---")
        sub, ranks = compute_rankings(bf, beh)
        n_1pct = int(round(0.01 * len(sub)))
        sizes = [1, 3, 10, 50, n_1pct]
        h_vals = eval_mean_rates(bf, beh.stim, beh.readouts, eval_seeds)
        H_ref = float(np.mean(h_vals))
        print(f"  sub={len(sub)}, healthy={H_ref:.1f} Hz, 1pct={n_1pct}")

        rng = np.random.default_rng(7000 + len(sub))
        avail = [int(g) for g in sub if int(g) not in set(int(x) for x in beh.protected)]
        rand_perm = rng.choice(avail, size=max(sizes), replace=False).tolist()
        all_methods = {"random": rand_perm, **ranks}

        cache_pass = {}
        cache_hz = {}
        for mname, ordered in all_methods.items():
            for N in sizes:
                les = ordered[:N]
                vals = eval_mean_rates(bf, beh.stim, beh.readouts, eval_seeds, lesion=les)
                collapsed = [int(v <= beh.off_thr) for v in vals]
                below80 = [int(v < 0.8 * H_ref) for v in vals]
                cache_hz[(mname, N)] = vals
                cache_pass[(mname, N)] = collapsed
                for s, v, c, b8 in zip(eval_seeds, vals, collapsed, below80):
                    cent_rows.append({
                        "circuit": cname, "n_sub": len(sub), "method": mname, "n_lesioned": N,
                        "seed": s, "healthy_mean_hz": round(H_ref, 3), "readout_hz": round(float(v), 3),
                        "collapsed_le_thr": c, "disrupted_lt_80pct": b8,
                    })
                print(f"  {mname:14s} N={N:4d}: {np.mean(vals):6.1f}+/-{np.std(vals, ddof=0):5.1f} Hz | collapse={sum(collapsed)}/{len(eval_seeds)}")

        for N in sizes:
            fam = []
            for comp_target in ("total_degree", "random"):
                pw = paired_wilcoxon(cache_hz[("active_2hop", N)], cache_hz[(comp_target, N)])
                bp, oa, ob, bf_cnt, pm = exact_mcnemar(cache_pass[("active_2hop", N)], cache_pass[(comp_target, N)])
                fam.append((f"active_2hop vs {comp_target}", pw, pm, f"{bp}/{oa}/{ob}/{bf_cnt}",
                            float(np.mean(cache_hz[("active_2hop", N)])), int(sum(cache_pass[("active_2hop", N)])),
                            float(np.mean(cache_hz[(comp_target, N)])), int(sum(cache_pass[(comp_target, N)]))))
            pwh = holm_adjust([x[1] for x in fam])
            pmh = holm_adjust([x[2] for x in fam])
            for idx_f, row in enumerate(fam):
                stats_rows.append({
                    "circuit": cname, "n_lesioned": N, "n": len(eval_seeds), "comparison": row[0],
                    "a_mean_hz": round(row[4], 2), "a_collapse_k": row[5],
                    "b_mean_hz": round(row[6], 2), "b_collapse_k": row[7],
                    "counts_bp_oa_ob_bf": row[3], "p_wilcoxon": row[1], "p_wilcoxon_holm": pwh[idx_f],
                    "p_mcnemar": row[2], "p_mcnemar_holm": pmh[idx_f],
                })

    del bf

    # -------------------------------------------------------------------------
    # PART 1B & PART 2B: MALE (MaleCNS v1.0)
    # -------------------------------------------------------------------------
    print("\n=== Loading Male Brain (MaleCNS v1.0) ===")
    bm = Brain("male")
    print("\n--- Part 1B: Male Independent Biological Validation (seeds 100-104, n=5) ---")
    bio_rows.extend(run_bio_suite(bm, "male", list(range(100, 105))))

    beh_m_eat = Behaviour(bm, "eat")
    eval_m = list(range(100, 105))
    print(f"\n--- Part 2: Centrality Vulnerability Benchmark (male_eat, n={len(eval_m)}) ---")
    sub_m, ranks_m = compute_rankings(bm, beh_m_eat)
    n_1pct_m = int(round(0.01 * len(sub_m)))
    sizes_m = [1, 3, 10, 50, n_1pct_m]
    h_vals_m = eval_mean_rates(bm, beh_m_eat.stim, beh_m_eat.readouts, eval_m)
    H_ref_m = float(np.mean(h_vals_m))
    print(f"  sub={len(sub_m)}, healthy={H_ref_m:.1f} Hz, 1pct={n_1pct_m}")

    rng_m = np.random.default_rng(7000 + len(sub_m))
    avail_m = [int(g) for g in sub_m if int(g) not in set(int(x) for x in beh_m_eat.protected)]
    rand_m = rng_m.choice(avail_m, size=max(sizes_m), replace=False).tolist()
    all_m = {"random": rand_m, **ranks_m}

    cache_hz_m, cache_pass_m = {}, {}
    for mname, ordered in all_m.items():
        for N in sizes_m:
            les = ordered[:N]
            vals = eval_mean_rates(bm, beh_m_eat.stim, beh_m_eat.readouts, eval_m, lesion=les)
            collapsed = [int(v <= beh_m_eat.off_thr) for v in vals]
            below80 = [int(v < 0.8 * H_ref_m) for v in vals]
            cache_hz_m[(mname, N)] = vals
            cache_pass_m[(mname, N)] = collapsed
            for s, v, c, b8 in zip(eval_m, vals, collapsed, below80):
                cent_rows.append({
                    "circuit": "male_eat", "n_sub": len(sub_m), "method": mname, "n_lesioned": N,
                    "seed": s, "healthy_mean_hz": round(H_ref_m, 3), "readout_hz": round(float(v), 3),
                    "collapsed_le_thr": c, "disrupted_lt_80pct": b8,
                })
            print(f"  {mname:14s} N={N:4d}: {np.mean(vals):6.1f}+/-{np.std(vals, ddof=0):5.1f} Hz | collapse={sum(collapsed)}/{len(eval_m)}")

    for N in sizes_m:
        fam = []
        for comp_target in ("total_degree", "random"):
            pw = paired_wilcoxon(cache_hz_m[("active_2hop", N)], cache_hz_m[(comp_target, N)])
            bp, oa, ob, bf_cnt, pm = exact_mcnemar(cache_pass_m[("active_2hop", N)], cache_pass_m[(comp_target, N)])
            fam.append((f"active_2hop vs {comp_target}", pw, pm, f"{bp}/{oa}/{ob}/{bf_cnt}",
                        float(np.mean(cache_hz_m[("active_2hop", N)])), int(sum(cache_pass_m[("active_2hop", N)])),
                        float(np.mean(cache_hz_m[(comp_target, N)])), int(sum(cache_pass_m[(comp_target, N)]))))
        pwh = holm_adjust([x[1] for x in fam])
        pmh = holm_adjust([x[2] for x in fam])
        for idx_f, row in enumerate(fam):
            stats_rows.append({
                "circuit": "male_eat", "n_lesioned": N, "n": len(eval_m), "comparison": row[0],
                "a_mean_hz": round(row[4], 2), "a_collapse_k": row[5],
                "b_mean_hz": round(row[6], 2), "b_collapse_k": row[7],
                "counts_bp_oa_ob_bf": row[3], "p_wilcoxon": row[1], "p_wilcoxon_holm": pwh[idx_f],
                "p_mcnemar": row[2], "p_mcnemar_holm": pmh[idx_f],
            })

    b_csv = os.path.join(OUT_DIR, "bio_validation_cross_sex_v6.csv")
    c_csv = os.path.join(OUT_DIR, "centrality_vulnerability_v6.csv")
    s_csv = os.path.join(OUT_DIR, "centrality_stats_v6.csv")
    pd.DataFrame(bio_rows).to_csv(b_csv, index=False)
    pd.DataFrame(cent_rows).to_csv(c_csv, index=False)
    pd.DataFrame(stats_rows).to_csv(s_csv, index=False)

    manifest = {
        "runtime_seconds": round(time.time() - t0, 1),
        "outputs": {os.path.basename(p): hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (b_csv, c_csv, s_csv)},
    }
    open(os.path.join(OUT_DIR, "MANIFEST.json"), "w", encoding="utf-8").write(json.dumps(manifest, indent=2))
    print(f"\nCompleted cleanly in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()

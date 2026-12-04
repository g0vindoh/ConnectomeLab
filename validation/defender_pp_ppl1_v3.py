"""
defender_pp_ppl1_v3.py — Stress-Test of Defender++ on PPL1_50, PPL1_75, PPL1_100
==================================================================================
- Readouts: PPL1-specific top-50 overall AND Stratum A, B, C separately.
- Arms: none, feedback_gain (goal 0.95*H), cluster_g_c, Target_bias (+6 mV),
        Surv_inject (150 Hz), feedback_gain+Target_bias, router (Set A tuned, 0 overshoots).
- Controls: random_pool, Active-Ctrl (verified >= 0.20), scrambled_wiring.
- Saves to results/defender_pp/*_v3.* with per-row checkpointing.
"""

import csv
import os
import sys
import time
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NRT = os.path.join(ROOT, "neuroredteam")
for p in (NRT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

from brain import Brain
from behaviours import SUGAR_IDS, MN9_ID
from defender_pp import DefenderPP, FEEDBACK_GAIN_STEPS
from dan_loss_repair_v2 import rewire_sign_degree_preserving
from defender_pp_eval import (
    active_rate,
    draw_random_active_pool_safe,
    draw_active_matched_verified,
    holm_adjust,
    paired_wilcoxon_p,
)

OUT_DIR = os.path.join(ROOT, "results", "defender_pp")
SET_A_CSV = os.path.join(OUT_DIR, "set_a_tuning_v3.csv")
PER_SEED_CSV = os.path.join(OUT_DIR, "per_seed_v3.csv")
STATS_CSV = os.path.join(OUT_DIR, "stats_defender_pp_v3.csv")
LOG_PATH = os.path.join(OUT_DIR, "run_v3.log")
STRATA_CSV = os.path.join(ROOT, "results", "ppl1_repair", "strata.csv")

SET_A_SEEDS = list(range(200, 210))
SET_B_SEEDS = list(range(300, 320))
ARM_R_SEEDS = list(range(400, 420))

PER_SEED_COLS = [
    "stage", "damage", "arm", "tier", "knob_count", "param_desc", "seed",
    "healthy_ref_hz", "target_mean_hz", "pct_healthy", "capped_pass", "overshoot_flag",
    "mean_A", "mean_B", "mean_C", "control_rate_ratio",
]


def log_msg(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def feedback_gain_goal(dpp, lesion, seed, H_ref, targets, goal_mult=0.95, extra_bias=None):
    """Step g until measured target readout >= goal_mult*H_ref and <= 1.30*H_ref (oracle-free)."""
    lo, hi = goal_mult * H_ref, 1.30 * H_ref
    lesion_set = {int(x) for x in lesion}
    last_g, last_hz, last_r = 1.0, None, None
    for g in FEEDBACK_GAIN_STEPS:
        iv = {}
        if g != 1.0:
            iv["weaken"] = {int(i): float(g) for i in dpp.all_dan if i not in lesion_set}
        if extra_bias:
            iv["bias"] = extra_bias
        hz, r = dpp.eval_target_hz(lesion, iv, seed, targets=targets)
        if hz > hi:
            if last_hz is None:
                return float(g), hz, r
            return float(last_g), last_hz, last_r
        last_g, last_hz, last_r = float(g), hz, r
        if hz >= lo:
            return float(g), hz, r
    return float(last_g), last_hz, last_r


def main():
    t_start = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    log_msg("Initializing Brain('female') for PPL1 v3 stress-test (50%, 75%, 100%)...")

    b = Brain("female")
    W_real = b.W.copy()
    all_dan = [int(x) for x in b.by_type(regex="PAM.*|PPL.*|PPM.*|PAL.*")]
    all_dan_set = set(all_dan)
    ppl1 = [int(x) for x in b.by_type(regex="PPL1.*")]
    clusters = {
        "PPL1": ppl1,
        "PPL2": [int(x) for x in b.by_type(regex="PPL2.*")],
        "PPM": [int(x) for x in b.by_type(regex="PPM.*")],
        "PAM": [int(x) for x in b.by_type(regex="PAM.*")],
        "PAL": [int(x) for x in b.by_type(regex="PAL.*")],
    }
    mn9_idx = int(b.id2idx[MN9_ID])
    prot_set = {int(b.id2idx[s]) for s in SUGAR_IDS if s in b.id2idx} | {mn9_idx}

    sdf_strata = pd.read_csv(STRATA_CSV)
    ppl1_top50 = [int(x) for x in sdf_strata["target_idx"].tolist()]
    t_set = set(ppl1_top50)
    stratum_A = [int(x) for x in sdf_strata[sdf_strata["stratum"] == "A"]["target_idx"].tolist()]
    stratum_B = [int(x) for x in sdf_strata[sdf_strata["stratum"] == "B"]["target_idx"].tolist()]
    stratum_C = [int(x) for x in sdf_strata[sdf_strata["stratum"] == "C"]["target_idx"].tolist()]

    dpp = DefenderPP(b, all_dan=all_dan, clusters=clusters, top50=ppl1_top50)

    healthy_cache = {}

    def get_healthy(seed):
        if seed not in healthy_cache:
            r = b.run(stimulate=all_dan, record=ppl1_top50, seed=int(seed))
            hz = float(np.mean([r["rates"].get(t, 0.0) for t in ppl1_top50]))
            healthy_cache[seed] = (hz, r)
        return healthy_cache[seed]

    damages = {
        "PPL1_50": ppl1[:int(round(0.50 * len(ppl1)))],   # 8/16
        "PPL1_75": ppl1[:int(round(0.75 * len(ppl1)))],   # 12/16
        "PPL1_100": list(ppl1),                           # 16/16 (0 survivors)
    }

    # ── 1. Set A (200-209) Healthy Baseline & Router Tuning
    if os.path.exists(SET_A_CSV):
        tdf = pd.read_csv(SET_A_CSV)
        H_A = float(tdf["H_A"].iloc[0])
        router_choice = {}
        for dname in damages:
            sub = tdf[(tdf["damage"] == dname) & (~tdf["rejected_cap"])].sort_values(["abs_err", "knob_count"])
            row = sub.iloc[0]
            router_choice[dname] = (str(row["candidate"]), int(row["knob_count"]))
        log_msg(f"Loaded Set A v3 tuning from {SET_A_CSV} (H_A = {H_A:.2f} Hz): {router_choice}")
    else:
        H_A = float(np.mean([get_healthy(s)[0] for s in SET_A_SEEDS]))
        log_msg(f"Set A healthy baseline H_A (PPL1 top50) = {H_A:.2f} Hz (0.95*H={0.95*H_A:.2f}, 1.30*H={1.30*H_A:.2f})")
        tuning_rows = []
        router_choice = {}
        bias_6 = {int(t): 6.0 for t in ppl1_top50}

        for dname, les in damages.items():
            info = dpp.inspect_dan_damage(W_real, les)
            has_surv = len(info["clusters"]["PPL1"]["surv"]) > 0
            cand_list = []
            # 1) feedback_gain (0.95*H)
            cand_list.append(("feedback_gain", 1))
            # 2) cluster_g_c
            if has_surv:
                cand_list.append(("cluster_g_c", 1))
            # 3) Target_bias (+6 mV)
            cand_list.append(("Target_bias", 1))
            # 4) Surv_inject (150 Hz)
            if has_surv:
                cand_list.append(("Surv_inject", 1))
            # 5) feedback_gain+Target_bias (2 knobs)
            cand_list.append(("feedback_gain+Target_bias", 2))

            valid = []
            for cname, k_cnt in cand_list:
                rates = []
                for s in SET_A_SEEDS:
                    if cname == "feedback_gain":
                        _, hz, _ = feedback_gain_goal(dpp, les, s, H_A, ppl1_top50, goal_mult=0.95)
                    elif cname == "feedback_gain+Target_bias":
                        _, hz, _ = feedback_gain_goal(dpp, les, s, H_A, ppl1_top50, goal_mult=0.95, extra_bias=bias_6)
                    elif cname == "cluster_g_c":
                        iv, _ = dpp.build_intervention(W_real, les, per_cluster_gains={"PPL1": info["clusters"]["PPL1"]["g"]}, target_subset=ppl1_top50)
                        hz, _ = dpp.eval_target_hz(les, iv, s, targets=ppl1_top50)
                    elif cname == "Target_bias":
                        iv, _ = dpp.build_intervention(W_real, les, target_bias=6.0, target_subset=ppl1_top50)
                        hz, _ = dpp.eval_target_hz(les, iv, s, targets=ppl1_top50)
                    elif cname == "Surv_inject":
                        iv, _ = dpp.build_intervention(W_real, les, surv_inject=150.0, target_subset=ppl1_top50)
                        hz, _ = dpp.eval_target_hz(les, iv, s, targets=ppl1_top50)
                    rates.append(hz)

                over = sum(1 for r in rates if r > 1.30 * H_A)
                mean_hz, sd_hz = float(np.mean(rates)), float(np.std(rates))
                err = abs(mean_hz - H_A)
                tuning_rows.append({
                    "damage": dname, "candidate": cname, "knob_count": k_cnt,
                    "mean_hz": mean_hz, "sd_hz": sd_hz, "H_A": H_A,
                    "overshoots_setA": over, "rejected_cap": over > 0, "abs_err": err,
                })
                if over == 0:
                    valid.append((err, k_cnt, cname))

            valid.sort(key=lambda x: (round(x[0], 4), x[1]))
            best_c = valid[0][2] if valid else "none"
            best_k = valid[0][1] if valid else 0
            router_choice[dname] = (best_c, best_k)
            log_msg(f"Set A tuned [{dname}] -> router={best_c} (knobs={best_k})")

        pd.DataFrame(tuning_rows).to_csv(SET_A_CSV, index=False)
        log_msg(f"Saved Set A v3 tuning -> {SET_A_CSV}")

    # ── 2. Set B (300-319) & Arm R (400-419) Evaluation
    done_keys = set()
    if os.path.exists(PER_SEED_CSV):
        old_df = pd.read_csv(PER_SEED_CSV)
        for _, r in old_df.iterrows():
            done_keys.add((str(r["stage"]), str(r["damage"]), str(r["arm"]), int(r["seed"])))
        log_msg(f"Resuming from {PER_SEED_CSV} ({len(done_keys)} rows done)")

    def append_row(row):
        exists = os.path.exists(PER_SEED_CSV)
        with open(PER_SEED_CSV, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=PER_SEED_COLS)
            if not exists:
                w.writeheader()
            w.writerow(row)
            f.flush()
        done_keys.add((str(row["stage"]), str(row["damage"]), str(row["arm"]), int(row["seed"])))

    def strata_means(r):
        mA = float(np.mean([r["rates"].get(t, 0.0) for t in stratum_A]))
        mB = float(np.mean([r["rates"].get(t, 0.0) for t in stratum_B]))
        mC = float(np.mean([r["rates"].get(t, 0.0) for t in stratum_C]))
        return mA, mB, mC

    bias_6 = {int(t): 6.0 for t in ppl1_top50}

    def make_lesion(dname, seed, is_arm_r):
        if not is_arm_r:
            return list(damages[dname])
        if dname == "PPL1_100":
            return list(ppl1)
        rng = np.random.default_rng(int(seed) + (3000 if dname == "PPL1_50" else 4000))
        frac = 0.50 if dname == "PPL1_50" else 0.75
        return [int(x) for x in rng.choice(ppl1, size=int(round(frac * len(ppl1))), replace=False)]

    arms_all = (
        "none", "feedback_gain", "cluster_g_c", "Target_bias", "Surv_inject",
        "feedback_gain+Target_bias", "router", "random_pool", "Active-Ctrl", "scrambled_wiring",
    )

    for stage, seeds, is_arm_r in [("setB", SET_B_SEEDS, False), ("armR", ARM_R_SEEDS, True)]:
        for dname in ("PPL1_50", "PPL1_75", "PPL1_100"):
            log_msg(f"Evaluating {stage} | {dname} (n={len(seeds)}, H_A={H_A:.2f})...")
            r_name, r_knobs = router_choice[dname]
            for s in seeds:
                if all((stage, dname, a, s) in done_keys for a in arms_all):
                    continue
                b.W = W_real
                les = make_lesion(dname, s, is_arm_r)
                les_set = set(les)
                info = dpp.inspect_dan_damage(W_real, les)
                has_surv = len(info["clusters"]["PPL1"]["surv"]) > 0
                _, r_h = get_healthy(s)
                local_cache = {}

                def record_arm(arm_name, hz, r, k_cnt, p_desc, ctrl_ratio=np.nan):
                    if (stage, dname, arm_name, s) in done_keys:
                        return
                    mA, mB, mC = strata_means(r)
                    over = int(hz > 1.30 * H_A)
                    cpass = int((hz >= 0.80 * H_A) and (not over))
                    append_row({
                        "stage": stage, "damage": dname, "arm": arm_name,
                        "tier": "Tier 2 (<=3 knobs)", "knob_count": k_cnt,
                        "param_desc": p_desc, "seed": s,
                        "healthy_ref_hz": H_A, "target_mean_hz": hz,
                        "pct_healthy": 100.0 * hz / H_A,
                        "capped_pass": cpass, "overshoot_flag": over,
                        "mean_A": mA, "mean_B": mB, "mean_C": mC,
                        "control_rate_ratio": ctrl_ratio,
                    })

                def run_iv(arm_name, iv, k_cnt, p_desc, ctrl_ratio=np.nan):
                    key = repr(sorted((k, sorted(v.items()) if isinstance(v, dict) else v) for k, v in iv.items()))
                    if key in local_cache:
                        hz, r = local_cache[key]
                    else:
                        hz, r = dpp.eval_target_hz(les, iv, s, targets=ppl1_top50)
                        local_cache[key] = (hz, r)
                    record_arm(arm_name, hz, r, k_cnt, p_desc, ctrl_ratio)
                    return hz, r

                # 1) none
                hz_none, r_none = run_iv("none", {}, 0, "none")

                # 2) feedback_gain (0.95*H)
                fb_g, fb_hz, fb_r = feedback_gain_goal(dpp, les, s, H_A, ppl1_top50, goal_mult=0.95)
                record_arm("feedback_gain", fb_hz, fb_r, 1, f"fb_g={fb_g:.2f}")

                # 3) cluster_g_c (0 survivors at PPL1_100 -> none)
                if has_surv:
                    iv_c, k_c = dpp.build_intervention(
                        W_real, les, per_cluster_gains={"PPL1": info["clusters"]["PPL1"]["g"]}, target_subset=ppl1_top50
                    )
                    run_iv("cluster_g_c", iv_c, k_c, f"gc={info['clusters']['PPL1']['g']:.2f}")
                else:
                    run_iv("cluster_g_c", {}, 0, "no_survivors")

                # 4) Target_bias (+6 mV)
                iv_b, k_b = dpp.build_intervention(W_real, les, target_bias=6.0, target_subset=ppl1_top50)
                run_iv("Target_bias", iv_b, k_b, "bias=+6.0mV")

                # 5) Surv_inject (150 Hz; 0 survivors at PPL1_100 -> none)
                if has_surv:
                    iv_i, k_i = dpp.build_intervention(W_real, les, surv_inject=150.0, target_subset=ppl1_top50)
                    run_iv("Surv_inject", iv_i, k_i, "inject=150Hz")
                else:
                    run_iv("Surv_inject", {}, 0, "no_survivors")

                # 6) feedback_gain+Target_bias (2 knobs)
                fbt_g, fbt_hz, fbt_r = feedback_gain_goal(dpp, les, s, H_A, ppl1_top50, goal_mult=0.95, extra_bias=bias_6)
                record_arm("feedback_gain+Target_bias", fbt_hz, fbt_r, 2, f"fb_g={fbt_g:.2f}+bias6")

                # 7) router (chosen on Set A)
                if r_name == "feedback_gain":
                    iv_r = {"weaken": {int(i): fb_g for i in all_dan if i not in les_set}} if fb_g != 1.0 else {}
                    record_arm("router", fb_hz, fb_r, r_knobs, f"router({r_name})")
                elif r_name == "feedback_gain+Target_bias":
                    iv_r = {"bias": bias_6}
                    if fbt_g != 1.0:
                        iv_r["weaken"] = {int(i): fbt_g for i in all_dan if i not in les_set}
                    record_arm("router", fbt_hz, fbt_r, r_knobs, f"router({r_name})")
                elif r_name == "cluster_g_c":
                    iv_r = iv_c if has_surv else {}
                    run_iv("router", iv_r, r_knobs, f"router({r_name})")
                elif r_name == "Target_bias":
                    iv_r = iv_b
                    run_iv("router", iv_r, r_knobs, f"router({r_name})")
                elif r_name == "Surv_inject":
                    iv_r = iv_i if has_surv else {}
                    run_iv("router", iv_r, r_knobs, f"router({r_name})")
                else:
                    iv_r = {}
                    run_iv("router", iv_r, 0, "router(none)")

                # --- Controls matching router ---
                if "inject" in iv_r:
                    src_ids = sorted(iv_r["inject"].keys())
                elif "weaken" in iv_r:
                    src_ids = sorted(iv_r["weaken"].keys())
                else:
                    src_ids = info["surv_all"]
                n_ctrl = max(1, len(src_ids))
                src_mean = float(np.mean([active_rate(r_h, i) for i in src_ids])) if src_ids else 1.0

                # random_pool
                rand_ids = draw_random_active_pool_safe(r_h, les_set, all_dan_set, t_set, prot_set, s, n_ctrl)
                iv_rp = {}
                if "weaken" in iv_r:
                    gm = float(np.mean(list(iv_r["weaken"].values())))
                    iv_rp["weaken"] = {int(i): gm for i in rand_ids}
                if "inject" in iv_r:
                    hm = float(np.mean(list(iv_r["inject"].values())))
                    iv_rp["inject"] = {int(i): hm for i in rand_ids}
                if "bias" in iv_r:
                    rng_t = np.random.default_rng(s + 5555)
                    elig_t = sorted([int(i) for i in r_h["active"] if i not in all_dan_set and i not in t_set and i not in prot_set])
                    t_pick = rng_t.choice(elig_t, size=min(len(iv_r["bias"]), len(elig_t)), replace=False)
                    iv_rp["bias"] = {int(i): 6.0 for i in t_pick}
                rp_rate = float(np.mean([active_rate(r_h, i) for i in rand_ids])) if rand_ids else 0.0
                run_iv("random_pool", iv_rp, r_knobs, f"rand({r_name})", ctrl_ratio=rp_rate / max(src_mean, 1e-6))

                # Active-Ctrl (verified >= 0.20)
                act_ids, act_ratio = draw_active_matched_verified(
                    W_real, ppl1_top50, src_ids, r_h, les_set, all_dan_set, prot_set, s, n_ctrl
                )
                iv_ac = {}
                if "weaken" in iv_r:
                    gm = float(np.mean(list(iv_r["weaken"].values())))
                    iv_ac["weaken"] = {int(i): gm for i in act_ids}
                if "inject" in iv_r:
                    hm = float(np.mean(list(iv_r["inject"].values())))
                    iv_ac["inject"] = {int(i): hm for i in act_ids}
                if "bias" in iv_r:
                    iv_ac["bias"] = {int(i): 6.0 for i in act_ids[:len(iv_r["bias"])]}
                run_iv("Active-Ctrl", iv_ac, r_knobs, f"active({r_name})", ctrl_ratio=act_ratio)

                # scrambled_wiring
                if (stage, dname, "scrambled_wiring", s) not in done_keys:
                    b.W = rewire_sign_degree_preserving(W_real, seed=s, n_swaps_factor=0.5)
                    b._sub_cache.clear()
                    b._run_cache.clear()
                    hz_scr, r_scr = dpp.eval_target_hz(les, iv_r, s, targets=ppl1_top50)
                    record_arm("scrambled_wiring", hz_scr, r_scr, r_knobs, f"scr({r_name})")
                    b.W = W_real
                    b._sub_cache.clear()
                    b._run_cache.clear()

    # ── 3. Summary Table + Holm-Adjusted Paired Wilcoxon
    df = pd.read_csv(PER_SEED_CSV)
    stat_rows = []
    for (stage, dname), grp in df.groupby(["stage", "damage"], sort=False):
        none_vals = grp[grp["arm"] == "none"].sort_values("seed")["target_mean_hz"].values
        rp_vals = grp[grp["arm"] == "random_pool"].sort_values("seed")["target_mean_hz"].values
        ac_vals = grp[grp["arm"] == "Active-Ctrl"].sort_values("seed")["target_mean_hz"].values
        sc_vals = grp[grp["arm"] == "scrambled_wiring"].sort_values("seed")["target_mean_hz"].values

        arms_order = list(grp["arm"].unique())
        raw_pn, raw_pr, raw_pa, raw_ps, tmp = [], [], [], [], []
        for arm in arms_order:
            sub = grp[grp["arm"] == arm].sort_values("seed")
            vals = sub["target_mean_hz"].values
            raw_pn.append(paired_wilcoxon_p(vals, none_vals))
            raw_pr.append(paired_wilcoxon_p(vals, rp_vals))
            raw_pa.append(paired_wilcoxon_p(vals, ac_vals))
            raw_ps.append(paired_wilcoxon_p(vals, sc_vals))
            tmp.append({
                "stage": stage, "damage": dname, "arm": arm,
                "tier": sub["tier"].iloc[0],
                "knob_count": int(round(sub["knob_count"].mean())),
                "n": len(vals),
                "mean_hz": float(np.mean(vals)),
                "sd_hz": float(np.std(vals)),
                "pct_healthy": float(np.mean(sub["pct_healthy"])),
                "mean_A": float(np.mean(sub["mean_A"])),
                "mean_B": float(np.mean(sub["mean_B"])),
                "mean_C": float(np.mean(sub["mean_C"])),
                "capped_pass_k": int(sub["capped_pass"].sum()),
                "overshoot_count": int(sub["overshoot_flag"].sum()),
                "ctrl_rate_ratio": float(sub["control_rate_ratio"].mean()) if not sub["control_rate_ratio"].isna().all() else np.nan,
            })

        hn, hr, ha, hs = holm_adjust(raw_pn), holm_adjust(raw_pr), holm_adjust(raw_pa), holm_adjust(raw_ps)
        for i, row in enumerate(tmp):
            row["p_holm_vs_none"] = hn[i]
            row["p_holm_vs_rand_pool"] = hr[i]
            row["p_holm_vs_active_ctrl"] = ha[i]
            row["p_holm_vs_scrambled"] = hs[i]
            stat_rows.append(row)

    pd.DataFrame(stat_rows).to_csv(STATS_CSV, index=False)
    log_msg(f"Saved v3 summary stats -> {STATS_CSV} (elapsed {time.time() - t_start:.1f}s)")


if __name__ == "__main__":
    main()

"""
ppl1_repair.py — Pre-registered PPL1 repair study (PAM-gain, Target-bias, Surv-inject).
========================================================================================
Implements Steps 0-6 with strict leakage isolation, active-control gate (>= 0.20),
strata A/B/C tracking, and resumable CSV logging under results/ppl1_repair/.
"""

import argparse
import csv
import hashlib
import os
import sys
import time
import numpy as np
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NRT = os.path.join(ROOT, "neuroredteam")
for p in (NRT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

from brain import Brain
from behaviours import SUGAR_IDS, MN9_ID, RULES
from dan_loss_repair_v2 import rewire_sign_degree_preserving
from _scratch_fix_cases_b_c_d import DefenderPP

OUT_DIR = os.path.join(ROOT, "results", "ppl1_repair")
STRATA_CSV = os.path.join(OUT_DIR, "strata.csv")
PER_SEED_CSV = os.path.join(OUT_DIR, "per_seed.csv")
TUNING_CSV = os.path.join(OUT_DIR, "set_a_tuning.csv")
BEST_CSV = os.path.join(OUT_DIR, "set_a_best.csv")
RUN_LOG = os.path.join(OUT_DIR, "run.log")

SET_A_SEEDS = list(range(200, 210))
SET_B_SEEDS = list(range(300, 320))
ARM_R_SEEDS = list(range(400, 420))
PILOT_SEEDS = list(range(200, 205))

PAM_GRID = [1.25, 1.5, 2.0, 3.0, 4.0]
BIAS_GRID = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
INJECT_RAW_GRID = [50.0, 100.0, 150.0, 200.0, 250.0]
INJECT_MAX_HZ = float(RULES["moves"]["inject"]["max_hz"])
INJECT_GRID = [f for f in INJECT_RAW_GRID if f <= INJECT_MAX_HZ]
DROPPED_INJECT = [f for f in INJECT_RAW_GRID if f > INJECT_MAX_HZ]

SEED_COLS = [
    "stage", "damage", "candidate", "arm", "param", "seed",
    "healthy_mean_hz", "target_mean_hz", "delta_hz", "ratio",
    "non_overshoot", "cap_flag", "collateral_mean_hz", "collateral_ratio",
    "control_rate_ratio", "mean_A", "mean_B", "mean_C",
    "delta_A", "delta_B", "delta_C",
    "frac_target_overshoot", "frac_target_silent", "slice_size",
]


class Logger:
    def __init__(self, path):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)

    def log(self, msg):
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] {msg}"
        print(line, flush=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def load_done(path):
    done = set()
    if os.path.exists(path):
        df = pd.read_csv(path)
        for _, r in df.iterrows():
            done.add((str(r["stage"]), str(r["damage"]), str(r["candidate"]), str(r["arm"]), f"{float(r['param']):.4f}", int(r["seed"])))
    return done


def append_csv(path, cols, row, done_keys=None):
    exists = os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if not exists:
            w.writeheader()
        w.writerow(row)
        f.flush()
    if done_keys is not None:
        done_keys.add((str(row["stage"]), str(row["damage"]), str(row["candidate"]), str(row["arm"]), f"{float(row['param']):.4f}", int(row["seed"])))


def draw_active_matched_ctrl(W, top50, surv_ppl1, r_healthy, rem_set, all_dan_set, prot_set, seed, n_draw):
    rng = np.random.default_rng(seed)
    t50_set = set(int(x) for x in top50)
    W_to_t50 = W[:, top50].toarray()
    s_abs = np.sum(np.abs(W_to_t50), axis=1)

    act_rates = r_healthy["active"]
    elig = np.array([
        int(i) for i, hz in act_rates.items()
        if hz >= 5.0 and int(i) not in all_dan_set and int(i) not in t50_set
        and int(i) not in prot_set and int(i) not in rem_set
    ], dtype=int)
    if len(elig) < n_draw:
        return [], len(elig), 0

    surv_rates = np.array([float(r_healthy["rates"].get(int(d), 0.0)) for d in surv_ppl1])
    surv_s = s_abs[surv_ppl1]
    q_r = np.quantile(surv_rates, np.linspace(0, 1, 11))
    q_s = np.quantile(surv_s, np.linspace(0, 1, 11))

    elig_r = np.array([float(act_rates[int(i)]) for i in elig])
    elig_s = s_abs[elig]

    def bin_idx(val, qs):
        for k in range(9):
            if val < qs[k + 1]:
                return k
        return 9

    elig_bins = np.array([(bin_idx(er, q_r), bin_idx(es, q_s)) for er, es in zip(elig_r, elig_s)])
    chosen, chosen_set, exact_hits = [], set(), 0
    src_indices = ((list(range(len(surv_ppl1))) * ((n_draw + len(surv_ppl1) - 1) // len(surv_ppl1)))[:n_draw])

    for idx_s in src_indices:
        tr, ts = bin_idx(surv_rates[idx_s], q_r), bin_idx(surv_s[idx_s], q_s)
        exact_cands = [int(elig[j]) for j in range(len(elig))
                       if elig_bins[j][0] == tr and elig_bins[j][1] == ts and int(elig[j]) not in chosen_set]
        if exact_cands:
            pick = int(rng.choice(exact_cands))
            exact_hits += 1
        else:
            avail = [(abs(int(elig_bins[j][0]) - tr) + abs(int(elig_bins[j][1]) - ts), j)
                     for j in range(len(elig)) if int(elig[j]) not in chosen_set]
            min_d = min(a[0] for a in avail)
            near_cands = [int(elig[j]) for d, j in avail if d == min_d]
            pick = int(rng.choice(near_cands))
        chosen.append(pick)
        chosen_set.add(pick)
    return chosen, len(elig), exact_hits


def draw_random_active_pool(r_healthy, rem_set, all_dan_set, t50_set, prot_set, seed, n_draw):
    rng = np.random.default_rng(seed + 9000)
    elig = sorted([
        int(i) for i, hz in r_healthy["active"].items()
        if hz >= 5.0 and int(i) not in all_dan_set and int(i) not in t50_set
        and int(i) not in prot_set and int(i) not in rem_set
    ])
    return [int(x) for x in rng.choice(elig, size=n_draw, replace=False)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max_step", type=int, default=6)
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    log = Logger(RUN_LOG)

    # Step 0 & Step 5 rule checks
    log.log("STEP 0 LEAKAGE AUDIT: Set A tuning uses Set A healthy runs (200-209) only; Set B / Arm R are never read during tuning.")
    log.log(f"STEP 5 RULE CHECK: RULES['moves']['inject']['max_hz'] = {INJECT_MAX_HZ} Hz -> dropped {DROPPED_INJECT}, retained {INJECT_GRID}.")
    log.log("PRE-REGISTERED PREDICTIONS (VERBATIM):")
    log.log("  - PAM-gain: no effect on A (PAM has 0 input to the 100%-PPL1 targets); partial on B for shared targets; overshoot risk on C.")
    log.log("  - Target-bias: rescues A directly; rescues B with latching risk; overshoot risk on C.")
    log.log("  - Surv-inject: no effect on A; partial on B, limited where surviving input is ~1 (idx 127676); overshoot risk on C.")

    strata_sha = hashlib.sha256(open(STRATA_CSV, "rb").read()).hexdigest()
    log.log(f"STRATA {STRATA_CSV} sha256={strata_sha}")
    sdf = pd.read_csv(STRATA_CSV)
    top50 = [int(x) for x in sdf["target_idx"].tolist()]
    t50_set = set(top50)
    stratum_A = [int(x) for x in sdf[sdf["stratum"] == "A"]["target_idx"].tolist()]
    stratum_B = [int(x) for x in sdf[sdf["stratum"] == "B"]["target_idx"].tolist()]
    stratum_C = [int(x) for x in sdf[sdf["stratum"] == "C"]["target_idx"].tolist()]
    bias_targets_12 = stratum_A + [int(x) for x in sdf[sdf["stratum"] == "B"].sort_values("lost_surv_ratio", ascending=False)["target_idx"].head(6).tolist()]

    b = Brain("female")
    W_real = b.W.copy()
    ppl1 = b.by_type(regex="PPL1.*")
    pam = [int(x) for x in b.by_type(regex="PAM.*")]
    all_dan = b.by_type(regex="PAM.*|PPL.*|PPM.*|PAL.*")
    all_dan_set = set(int(x) for x in all_dan)
    mn9_idx = int(b.id2idx[MN9_ID])
    prot_set = {int(b.id2idx[s]) for s in SUGAR_IDS if s in b.id2idx} | {mn9_idx}

    r_coll0 = b.run(stimulate=all_dan, record=top50 + [mn9_idx], seed=10)
    excl_coll = all_dan_set | t50_set | prot_set
    coll_pool = sorted([int(i) for i, hz in r_coll0["active"].items() if hz >= 1.0 and int(i) not in excl_coll])
    collateral_200 = [int(x) for x in np.random.default_rng(4242).choice(coll_pool, size=200, replace=False)]

    done_keys = load_done(PER_SEED_CSV)
    healthy_cache = {}
    run_cnt = [0]

    def get_healthy(seed):
        if seed in healthy_cache:
            return healthy_cache[seed]
        rec = list(dict.fromkeys(top50 + list(ppl1.tolist()) + collateral_200))
        r = b.run(stimulate=ppl1, record=rec, seed=seed)
        h_rates = {t: float(r["rates"][t]) for t in top50}
        h_coll = float(np.mean([r["rates"][c] for c in collateral_200]))
        healthy_cache[seed] = (r, h_rates, h_coll)
        return healthy_cache[seed]

    def run_and_record(stage, damage, candidate, arm, param, seed, lesion, weaken, bias, inject,
                       H_ref, surv_ppl1, ctrl_set, u_keys):
        key = (stage, damage, candidate, arm, f"{float(param):.4f}", int(seed))
        if key in done_keys:
            return None
        r_h, h_rates, h_coll = get_healthy(seed)
        h_mean = float(np.mean(list(h_rates.values())))
        w_arg = {int(k): 1.0 for k in u_keys} if u_keys else {}
        if weaken:
            for k, v in weaken.items():
                w_arg[int(k)] = float(v)
        rec = list(dict.fromkeys(top50 + collateral_200 + list(surv_ppl1) + (list(ctrl_set) if ctrl_set else [])))
        r = b.run(stimulate=ppl1, lesion=lesion, weaken=w_arg if w_arg else None,
                  bias=bias, inject=inject, record=rec, seed=seed)
        run_cnt[0] += 1
        if run_cnt[0] % 25 == 0:
            log.log(f"Progress: {run_cnt[0]} new simulations executed.")

        rates = {t: float(r["rates"][t]) for t in top50}
        t_mean = float(np.mean(list(rates.values())))
        delta = t_mean - h_mean
        ratio = (t_mean / h_mean) if h_mean > 0 else np.nan
        cap_f = int(t_mean > 1.30 * H_ref)
        non_ov = int(ratio <= 1.30) if not np.isnan(ratio) else 0
        c_mean = float(np.mean([r["rates"][c] for c in collateral_200]))
        c_ratio = (c_mean / h_coll) if h_coll > 0 else np.nan

        ctrl_ratio = np.nan
        if ctrl_set:
            md = float(np.mean([r["rates"][d] for d in surv_ppl1]))
            mc = float(np.mean([r["rates"][c] for c in ctrl_set]))
            ctrl_ratio = (mc / md) if md > 0 else np.nan

        mA = float(np.mean([rates[t] for t in stratum_A]))
        mB = float(np.mean([rates[t] for t in stratum_B]))
        mC = float(np.mean([rates[t] for t in stratum_C]))
        dA = mA - float(np.mean([h_rates[t] for t in stratum_A]))
        dB = mB - float(np.mean([h_rates[t] for t in stratum_B]))
        dC = mC - float(np.mean([h_rates[t] for t in stratum_C]))

        f_ov = float(np.mean([1.0 if (h_rates[t] > 0 and rates[t] > 1.30 * h_rates[t]) else 0.0 for t in top50]))
        f_sil = float(np.mean([1.0 if rates[t] < 5.0 else 0.0 for t in top50]))

        row = {
            "stage": stage, "damage": damage, "candidate": candidate, "arm": arm, "param": str(param), "seed": int(seed),
            "healthy_mean_hz": round(h_mean, 4), "target_mean_hz": round(t_mean, 4),
            "delta_hz": round(delta, 4), "ratio": round(ratio, 4) if not np.isnan(ratio) else "",
            "non_overshoot": non_ov, "cap_flag": cap_f,
            "collateral_mean_hz": round(c_mean, 4), "collateral_ratio": round(c_ratio, 4) if not np.isnan(c_ratio) else "",
            "control_rate_ratio": round(ctrl_ratio, 4) if not np.isnan(ctrl_ratio) else "",
            "mean_A": round(mA, 4), "mean_B": round(mB, 4), "mean_C": round(mC, 4),
            "delta_A": round(dA, 4), "delta_B": round(dB, 4), "delta_C": round(dC, 4),
            "frac_target_overshoot": round(f_ov, 4), "frac_target_silent": round(f_sil, 4),
            "slice_size": r["n_sub"],
        }
        append_csv(PER_SEED_CSV, SEED_COLS, row, done_keys)
        return row

    # =========================================================================
    # STEP 3 — Active-Control Pilot Gate (200-204)
    # =========================================================================
    rem_50 = ppl1[:8].tolist()
    surv_50 = [int(x) for x in ppl1[8:]]
    rem_50_set = set(rem_50)
    pilot_ratios, pilot_deltas = [], []
    for s in PILOT_SEEDS:
        r_h, h_rates, _ = get_healthy(s)
        h_m = float(np.mean(list(h_rates.values())))
        ctrl, n_elig, n_ex = draw_active_matched_ctrl(W_real, top50, surv_50, r_h, rem_50_set, all_dan_set, prot_set, s, len(surv_50))
        u_w = {int(k): 1.0 for k in surv_50 + ctrl}
        r_d = b.run(stimulate=ppl1, lesion=rem_50, weaken=u_w, record=top50 + surv_50 + ctrl, seed=s)
        d_m = float(np.mean([r_d["rates"][t] for t in top50]))
        ratio = float(np.mean([r_d["rates"][c] for c in ctrl])) / float(np.mean([r_d["rates"][d] for d in surv_50]))
        pilot_ratios.append(ratio)
        pilot_deltas.append(d_m - h_m)
    mean_pilot_ratio = float(np.mean(pilot_ratios))
    paired_sd = float(np.std(pilot_deltas, ddof=1))
    log.log(f"STEP 3 PILOT GATE | mean control_rate_ratio={mean_pilot_ratio:.4f} (>=0.20 PASS) | paired_SD={paired_sd:.2f} Hz | n_needed={int(np.ceil((1.96*paired_sd/5.0)**2))}")
    if mean_pilot_ratio < 0.20:
        sys.exit(1)

    if args.max_step < 5:
        return

    # =========================================================================
    # STEP 5 — Set A Tuning (seeds 200-209, PPL1_50) — H_setA from Set A ONLY
    # =========================================================================
    H_setA = float(np.mean([np.mean(list(get_healthy(s)[1].values())) for s in SET_A_SEEDS]))
    log.log(f"STEP 5 | H_setA (seeds 200-209 only) = {H_setA:.4f} Hz | 1.30*H_setA = {1.30*H_setA:.4f} Hz")
    dpp_A = DefenderPP(None, [], 0, H_setA, [])

    tuning_rows = []
    # Baseline none on Set A (unified with pam + ctrl_50)
    for s in SET_A_SEEDS:
        r_h, _, _ = get_healthy(s)
        ctrl, _, _ = draw_active_matched_ctrl(W_real, top50, surv_50, r_h, rem_50_set, all_dan_set, prot_set, s, len(surv_50))
        u_keys = surv_50 + pam + ctrl
        run_and_record("setA", "PPL1_50", "baseline", "none", "1.0", s, rem_50, None, None, None, H_setA, surv_50, ctrl, u_keys)

    cand_grids = [
        ("PAM-gain", PAM_GRID),
        ("Target-bias", BIAS_GRID),
        ("Surv-inject", INJECT_GRID),
    ]
    best_params = {}
    for cand_name, grid in cand_grids:
        best_p, best_err = None, 1e9
        for p_val in grid:
            for s in SET_A_SEEDS:
                r_h, _, _ = get_healthy(s)
                ctrl, _, _ = draw_active_matched_ctrl(W_real, top50, surv_50, r_h, rem_50_set, all_dan_set, prot_set, s, len(surv_50))
                u_keys = surv_50 + pam + ctrl
                if cand_name == "PAM-gain":
                    run_and_record("setA", "PPL1_50", cand_name, "Candidate", p_val, s, rem_50, {p: p_val for p in pam}, None, None, H_setA, surv_50, ctrl, u_keys)
                elif cand_name == "Target-bias":
                    run_and_record("setA", "PPL1_50", cand_name, "Candidate", p_val, s, rem_50, None, {t: p_val for t in bias_targets_12}, None, H_setA, surv_50, ctrl, u_keys)
                elif cand_name == "Surv-inject":
                    run_and_record("setA", "PPL1_50", cand_name, "Candidate", p_val, s, rem_50, None, None, {d: p_val for d in surv_50}, H_setA, surv_50, ctrl, u_keys)

            df_cur = pd.read_csv(PER_SEED_CSV)
            sub = df_cur[(df_cur["stage"] == "setA") & (df_cur["candidate"] == cand_name) & (df_cur["param"].astype(float) == float(p_val))]
            m_delta = float(sub["delta_hz"].mean())
            m_hz = float(sub["target_mean_hz"].mean())
            cap_rate = float(sub["cap_flag"].mean())
            coll_ov = float((sub["collateral_ratio"] > 1.30).mean())
            # Verify DefenderPP._score cap alignment
            assert cap_rate == float(np.mean([dpp_A._score(x) < -1e8 for x in sub["target_mean_hz"]]))
            tuning_rows.append({
                "candidate": cand_name, "param": p_val, "mean_hz": round(m_hz, 4),
                "mean_delta_hz": round(m_delta, 4), "sd_delta_hz": round(float(sub["delta_hz"].std(ddof=1)), 4),
                "cap_rate": round(cap_rate, 4), "coll_overshoot_rate": round(coll_ov, 4),
            })
            if cap_rate == 0.0 and abs(m_delta) < best_err:
                best_err = abs(m_delta)
                best_p = p_val
        if best_p is None:
            # Fallback to lowest cap_rate then smallest |m_delta|
            sub_c = [r for r in tuning_rows if r["candidate"] == cand_name]
            sub_c.sort(key=lambda r: (r["cap_rate"], abs(r["mean_delta_hz"])))
            best_p = sub_c[0]["param"]
            log.log(f"WARNING STEP 5 | {cand_name} had no param with cap_rate==0 on Set A; fallback param={best_p} (cap_rate={sub_c[0]['cap_rate']})")
        best_params[cand_name] = best_p
        log.log(f"STEP 5 BEST | {cand_name:12s} | tuned_param={best_p} | |mean_delta|={best_err:.4f}")

    pd.DataFrame(tuning_rows).to_csv(TUNING_CSV, index=False)
    pd.DataFrame([{"candidate": k, "tuned_param": v} for k, v in best_params.items()]).to_csv(BEST_CSV, index=False)

    if args.max_step < 6:
        log.log("Stopped after Step 5 (--max_step 5).")
        return

    # =========================================================================
    # STEP 6 — Set B (300-319), PPL1_10 null-control (300-319), Arm R (400-419)
    # =========================================================================
    def eval_cohort(stage_lbl, dmg_lbl, seeds_list, random_lesion=False):
        n_rem = 2 if dmg_lbl == "PPL1_10" else 8
        H_ref = float(np.mean([np.mean(list(get_healthy(s)[1].values())) for s in seeds_list]))
        for s in seeds_list:
            r_h, _, _ = get_healthy(s)
            if random_lesion:
                rem = [int(x) for x in np.random.default_rng(s).choice(ppl1, size=n_rem, replace=False)]
            else:
                rem = ppl1[:n_rem].tolist()
            rem_s = set(rem)
            surv = [int(x) for x in ppl1 if int(x) not in rem_s]
            ctrl_8, _, _ = draw_active_matched_ctrl(W_real, top50, surv, r_h, rem_s, all_dan_set, prot_set, s, len(surv))
            ctrl_pam, _, _ = draw_active_matched_ctrl(W_real, top50, surv, r_h, rem_s, all_dan_set, prot_set, s + 500, len(pam))
            rnd_8 = draw_random_active_pool(r_h, rem_s, all_dan_set, t50_set, prot_set, s, len(surv))
            rnd_12 = draw_random_active_pool(r_h, rem_s, all_dan_set, t50_set, prot_set, s + 100, len(bias_targets_12))
            rnd_pam = draw_random_active_pool(r_h, rem_s, all_dan_set, t50_set, prot_set, s + 200, len(pam))
            u_keys = list(dict.fromkeys(surv + pam + ctrl_8 + ctrl_pam + rnd_8 + rnd_pam))

            # Shared none
            run_and_record(stage_lbl, dmg_lbl, "shared", "none", "1.0", s, rem, None, None, None, H_ref, surv, ctrl_8, u_keys)

            # Candidate 1: PAM-gain
            gp = best_params["PAM-gain"]
            run_and_record(stage_lbl, dmg_lbl, "PAM-gain", "Candidate", gp, s, rem, {p: gp for p in pam}, None, None, H_ref, surv, ctrl_pam, u_keys)
            run_and_record(stage_lbl, dmg_lbl, "PAM-gain", "Active-Ctrl", gp, s, rem, {c: gp for c in ctrl_pam}, None, None, H_ref, surv, ctrl_pam, u_keys)
            run_and_record(stage_lbl, dmg_lbl, "PAM-gain", "Random-pool", gp, s, rem, {c: gp for c in rnd_pam}, None, None, H_ref, surv, rnd_pam, u_keys)

            # Candidate 2: Target-bias
            dv = best_params["Target-bias"]
            run_and_record(stage_lbl, dmg_lbl, "Target-bias", "Candidate", dv, s, rem, None, {t: dv for t in bias_targets_12}, None, H_ref, surv, ctrl_8, u_keys)
            run_and_record(stage_lbl, dmg_lbl, "Target-bias", "Active-Ctrl", dv, s, rem, None, {c: dv for c in ctrl_8[:len(bias_targets_12)] if c in ctrl_8} if len(ctrl_8)>=len(bias_targets_12) else {c: dv for c in rnd_12}, None, H_ref, surv, ctrl_8, u_keys)
            run_and_record(stage_lbl, dmg_lbl, "Target-bias", "Random-pool", dv, s, rem, None, {c: dv for c in rnd_12}, None, H_ref, surv, rnd_12, u_keys)

            # Candidate 3: Surv-inject
            fi = best_params["Surv-inject"]
            run_and_record(stage_lbl, dmg_lbl, "Surv-inject", "Candidate", fi, s, rem, None, None, {d: fi for d in surv}, H_ref, surv, ctrl_8, u_keys)
            run_and_record(stage_lbl, dmg_lbl, "Surv-inject", "Active-Ctrl", fi, s, rem, None, None, {c: fi for c in ctrl_8}, H_ref, surv, ctrl_8, u_keys)
            run_and_record(stage_lbl, dmg_lbl, "Surv-inject", "Random-pool", fi, s, rem, None, None, {c: fi for c in rnd_8}, H_ref, surv, rnd_8, u_keys)

            # Scrambled-wiring on Set B PPL1_50
            if stage_lbl == "setB" and dmg_lbl == "PPL1_50":
                W_shuf = rewire_sign_degree_preserving(W_real, seed=s, n_swaps_factor=0.5)
                b.W = W_shuf
                b._sub_cache.clear()
                b._run_cache.clear()
                try:
                    run_and_record(stage_lbl, dmg_lbl, "PAM-gain", "Scrambled-wiring", gp, s, rem, {p: gp for p in pam}, None, None, H_ref, surv, ctrl_pam, u_keys)
                    run_and_record(stage_lbl, dmg_lbl, "Target-bias", "Scrambled-wiring", dv, s, rem, None, {t: dv for t in bias_targets_12}, None, H_ref, surv, ctrl_8, u_keys)
                    run_and_record(stage_lbl, dmg_lbl, "Surv-inject", "Scrambled-wiring", fi, s, rem, None, None, {d: fi for d in surv}, H_ref, surv, ctrl_8, u_keys)
                finally:
                    b.W = W_real
                    b._sub_cache.clear()
                    b._run_cache.clear()
            b._run_cache.clear()

    eval_cohort("setB", "PPL1_50", SET_B_SEEDS, random_lesion=False)
    eval_cohort("setB_null", "PPL1_10", SET_B_SEEDS, random_lesion=False)
    eval_cohort("armR", "PPL1_50", ARM_R_SEEDS, random_lesion=True)
    log.log(f"COMPLETED ALL STEPS (0..6). New simulations executed: {run_cnt[0]}")


if __name__ == "__main__":
    main()

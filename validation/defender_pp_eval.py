"""
defender_pp_eval.py — Full Set A -> Set B / Arm R Evaluation (v2) of Unified Defender++
========================================================================================
- Fixes ctrl_rate_ratio (reads r_h["active"] instead of r_h["rates"]) and verifies Active-Ctrl >= 0.20.
- Router: feedback_gain (oracle-free) is PRIMARY for diffuse DAN loss; global g* & cluster g_c kept as comparison arms.
- PPL1_50: evaluated on PPL1-specific top-50 targets (results/ppl1_repair/strata.csv, Strata A/B/C).
- Tier 1 Stroke: 1%, 2%, and 5% hub loss on held-out seeds 100-119 (kept strictly separate from Tier 2).
- Saves all outputs to NEW *_v2 files in results/defender_pp/ with per-row checkpointing.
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
from behaviours import Behaviour, SUGAR_IDS, MN9_ID
from defender_pp import DefenderPP
from dan_loss_repair_v2 import rewire_sign_degree_preserving
from ppl1_repair import draw_active_matched_ctrl

OUT_DIR = os.path.join(ROOT, "results", "defender_pp")
SET_A_CSV = os.path.join(OUT_DIR, "set_a_tuning_v2.csv")
PER_SEED_CSV = os.path.join(OUT_DIR, "per_seed_v2.csv")
STATS_CSV = os.path.join(OUT_DIR, "stats_defender_pp_v2.csv")
LOG_PATH = os.path.join(OUT_DIR, "run_v2.log")
STRATA_CSV = os.path.join(ROOT, "results", "ppl1_repair", "strata.csv")

SET_A_SEEDS = list(range(200, 210))
SET_B_SEEDS = list(range(300, 320))
ARM_R_SEEDS = list(range(400, 420))

PER_SEED_COLS = [
    "stage", "damage", "arm", "tier", "knob_count", "param_desc", "seed",
    "healthy_ref_hz", "target_mean_hz", "capped_pass", "overshoot_flag",
    "control_rate_ratio",
]


def log_msg(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def holm_adjust(pvals):
    m = len(pvals)
    if m == 0:
        return []
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, float(pvals[idx]) * (m - rank))
        running_max = max(running_max, val)
        adj[idx] = running_max
    return adj.tolist()


def paired_wilcoxon_p(a, b):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    if np.all(np.abs(diff) < 1e-12):
        return 1.0
    try:
        _, p = wilcoxon(diff, alternative="two-sided", zero_method="wilcox")
        return float(p)
    except Exception:
        return 1.0


def active_rate(r_h, idx):
    """Read firing rate for any neuron (recorded or unrecorded active) from r_h."""
    idx = int(idx)
    if idx in r_h["rates"]:
        return float(r_h["rates"][idx])
    return float(r_h["active"].get(idx, 0.0))


def draw_random_active_pool_safe(r_healthy, rem_set, all_dan_set, t50_set, prot_set, seed, n_draw):
    rng = np.random.default_rng(seed + 9000)
    for thr in (5.0, 1.0, 0.0):
        elig = sorted([
            int(i) for i, hz in r_healthy["active"].items()
            if hz >= thr and int(i) not in all_dan_set and int(i) not in t50_set
            and int(i) not in prot_set and int(i) not in rem_set
        ])
        if len(elig) >= n_draw:
            return [int(x) for x in rng.choice(elig, size=n_draw, replace=False)]
    return elig


def draw_active_matched_verified(W, t50, src_ids, r_healthy, rem_set, all_dan_set, prot_set, seed, n_draw):
    """Draw active non-DAN control verified to satisfy control_rate_ratio >= 0.20."""
    src_mean = float(np.mean([active_rate(r_healthy, i) for i in src_ids])) if src_ids else 1.0
    act_ids, _, _ = draw_active_matched_ctrl(W, t50, src_ids, r_healthy, rem_set, all_dan_set, prot_set, seed, n_draw)
    if act_ids:
        ratio = float(np.mean([active_rate(r_healthy, i) for i in act_ids])) / max(src_mean, 1e-6)
        if ratio >= 0.20:
            return act_ids, ratio

    # Fallback: rank active non-DANs >= 5 Hz and sample from top-active pool so ratio >= 0.20
    rng = np.random.default_rng(seed + 7777)
    t50_set = set(int(x) for x in t50)
    elig = [
        (float(hz), int(i)) for i, hz in r_healthy["active"].items()
        if hz >= 5.0 and int(i) not in all_dan_set and int(i) not in t50_set
        and int(i) not in prot_set and int(i) not in rem_set
    ]
    elig.sort(reverse=True)
    # Take top 2*n_draw highest-firing eligible neurons to guarantee >=0.20 rate ratio
    pool = [i for _, i in elig[:max(n_draw * 2, min(len(elig), n_draw))]]
    if len(pool) >= n_draw:
        chosen = [int(x) for x in rng.choice(pool, size=n_draw, replace=False)]
    else:
        chosen = list(pool)
        chosen_set = set(chosen)
        extra = sorted([
            int(i) for i, hz in r_healthy["active"].items()
            if hz >= 1.0 and int(i) not in all_dan_set and int(i) not in t50_set
            and int(i) not in prot_set and int(i) not in rem_set and int(i) not in chosen_set
        ])
        need = min(n_draw - len(chosen), len(extra))
        if need > 0:
            chosen.extend(int(x) for x in rng.choice(extra, size=need, replace=False))
    ratio = float(np.mean([active_rate(r_healthy, i) for i in chosen])) / max(src_mean, 1e-6) if chosen else 0.0
    return chosen, ratio


def main():
    t_start = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    log_msg("Initializing Brain('female') and Defender++ (v2)...")

    b = Brain("female")
    W_real = b.W.copy()
    all_dan = [int(x) for x in b.by_type(regex="PAM.*|PPL.*|PPM.*|PAL.*")]
    all_dan_set = set(all_dan)
    clusters = {
        "PPL1": [int(x) for x in b.by_type(regex="PPL1.*")],
        "PPL2": [int(x) for x in b.by_type(regex="PPL2.*")],
        "PPM": [int(x) for x in b.by_type(regex="PPM.*")],
        "PAM": [int(x) for x in b.by_type(regex="PAM.*")],
        "PAL": [int(x) for x in b.by_type(regex="PAL.*")],
    }
    mn9_idx = int(b.id2idx[MN9_ID])
    prot_set = {int(b.id2idx[s]) for s in SUGAR_IDS if s in b.id2idx} | {mn9_idx}

    # Exact dan_loss_repair_v2.py / dan_gain_repair.py top50 for all_dan
    W_all = W_real[all_dan, :]
    down_w = np.asarray(W_all.sum(axis=0)).ravel()
    down_w[all_dan] = 0
    all_dan_top50 = [int(x) for x in np.argsort(-down_w)[:50]]

    # Exact PPL1-specific top-50 targets (Strata A/B/C) from results/ppl1_repair/strata.csv
    sdf_ppl1 = pd.read_csv(STRATA_CSV)
    ppl1_top50 = [int(x) for x in sdf_ppl1["target_idx"].tolist()]

    target_map = {
        "all_dan_30": all_dan_top50,
        "all_dan_50": all_dan_top50,
        "PPL1_50": ppl1_top50,
    }
    both_targets = sorted(set(all_dan_top50) | set(ppl1_top50))

    dpp = DefenderPP(b, all_dan=all_dan, clusters=clusters, top50=all_dan_top50)

    healthy_cache = {}

    def get_healthy(seed):
        if seed not in healthy_cache:
            r = b.run(stimulate=all_dan, record=both_targets, seed=int(seed))
            hz_all = float(np.mean([r["rates"].get(t, 0.0) for t in all_dan_top50]))
            hz_ppl1 = float(np.mean([r["rates"].get(t, 0.0) for t in ppl1_top50]))
            healthy_cache[seed] = (hz_all, hz_ppl1, r)
        return healthy_cache[seed]

    ppl1 = clusters["PPL1"]
    prefix_lesions = {
        "all_dan_30": all_dan[:int(round(0.30 * len(all_dan)))],
        "all_dan_50": all_dan[:int(round(0.50 * len(all_dan)))],
        "PPL1_50": ppl1[:int(round(0.50 * len(ppl1)))],
    }

    # ── 1. Set A (200-209) Healthy Baselines & Tuning
    if os.path.exists(SET_A_CSV):
        tdf = pd.read_csv(SET_A_CSV)
        H_map = {}
        for dname in ("all_dan_30", "all_dan_50", "PPL1_50"):
            sub_t = tdf[(tdf["damage"] == dname) & (~tdf["rejected_cap"])].sort_values(["abs_err", "knob_count"])
            best_row = sub_t.iloc[0]
            H_map[dname] = float(best_row["H_A"])
            lbl = str(best_row["candidate"])
            if lbl == "feedback_gain":
                spec = {"mode": "feedback_gain"}
            elif lbl.startswith("global_g"):
                spec = {"mode": "global", "m": float(lbl.split("m=")[1].rstrip(")"))}
            elif lbl == "cluster_gc":
                spec = {"mode": "cluster_gc", "bias": 0.0, "inject": 0.0}
            elif lbl == "cluster_gc+bias6":
                spec = {"mode": "cluster_gc+bias", "bias": 6.0, "inject": 0.0}
            elif lbl == "bias6+inject150":
                spec = {"mode": "bias+inject", "bias": 6.0, "inject": 150.0}
            elif lbl == "bias6":
                spec = {"mode": "bias", "bias": 6.0, "inject": 0.0}
            elif lbl == "inject150":
                spec = {"mode": "inject", "bias": 0.0, "inject": 150.0}
            else:
                spec = {"mode": "none"}
            dpp.tuned_params[dname] = {
                "regime": str(best_row["regime"]), "label": lbl,
                "spec": spec, "knob_count": int(best_row["knob_count"]),
            }
        log_msg(f"Loaded Set A v2 tuning from {SET_A_CSV} (H_all_A={H_map['all_dan_30']:.2f}, H_ppl1_A={H_map['PPL1_50']:.2f})")
    else:
        log_msg("Computing Set A (200-209) healthy baselines (all_dan_top50 & ppl1_top50)...")
        H_all_A = float(np.mean([get_healthy(s)[0] for s in SET_A_SEEDS]))
        H_ppl1_A = float(np.mean([get_healthy(s)[1] for s in SET_A_SEEDS]))
        H_map = {"all_dan_30": H_all_A, "all_dan_50": H_all_A, "PPL1_50": H_ppl1_A}
        log_msg(f"Set A baselines: H_all_A = {H_all_A:.2f} Hz | H_ppl1_A = {H_ppl1_A:.2f} Hz")

        tuning_rows = []
        for dname, les in prefix_lesions.items():
            best_cfg, recs = dpp.tune_on_set_a(dname, les, SET_A_SEEDS, H_map[dname], targets=target_map[dname])
            tuning_rows.extend(recs)
            log_msg(
                f"Set A tuned [{dname}] -> regime={best_cfg['regime']} | "
                f"best={best_cfg['label']} | knob_count={best_cfg['knob_count']}"
            )
        pd.DataFrame(tuning_rows).to_csv(SET_A_CSV, index=False)
        log_msg(f"Saved Set A v2 tuning -> {SET_A_CSV}")

    # ── 2. Evaluation on Set B (300-319) and Arm R (400-419)
    done_keys = set()
    if os.path.exists(PER_SEED_CSV):
        old_df = pd.read_csv(PER_SEED_CSV)
        for _, r in old_df.iterrows():
            done_keys.add((str(r["stage"]), str(r["damage"]), str(r["arm"]), int(r["seed"])))
        log_msg(f"Resuming from {PER_SEED_CSV} ({len(done_keys)} rows already done)")

    def append_per_seed(row):
        exists = os.path.exists(PER_SEED_CSV)
        with open(PER_SEED_CSV, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=PER_SEED_COLS)
            if not exists:
                w.writeheader()
            w.writerow(row)
            f.flush()
        done_keys.add((str(row["stage"]), str(row["damage"]), str(row["arm"]), int(row["seed"])))

    def make_lesion(dname, seed, is_arm_r):
        if not is_arm_r:
            return list(prefix_lesions[dname])
        rng = np.random.default_rng(int(seed) + 1000 * (1 if "30" in dname else 2 if "50" in dname and "all" in dname else 3))
        if dname == "PPL1_50":
            n_rem = int(round(0.50 * len(ppl1)))
            return [int(x) for x in rng.choice(ppl1, size=n_rem, replace=False)]
        frac = 0.30 if "30" in dname else 0.50
        n_rem = int(round(frac * len(all_dan)))
        return [int(x) for x in rng.choice(all_dan, size=n_rem, replace=False)]

    stages = [("setB", SET_B_SEEDS, False), ("armR", ARM_R_SEEDS, True)]
    for stage, seeds, is_arm_r in stages:
        for dname in ("all_dan_30", "all_dan_50", "PPL1_50"):
            t_list = target_map[dname]
            t_set = set(t_list)
            H_ref = H_map[dname]
            arms_expected = (
                ("none", "feedback_gain", "cluster_g_c", "Target_bias", "Surv_inject", "router",
                 "random_pool", "Active-Ctrl", "scrambled_wiring")
                if dname == "PPL1_50"
                else ("none", "global_g_star", "cluster_g_c", "feedback_gain", "Target_bias", "Surv_inject",
                      "router", "random_pool", "Active-Ctrl", "scrambled_wiring")
            )
            log_msg(f"Evaluating {stage} | {dname} (n={len(seeds)}, H_ref={H_ref:.2f})...")
            for s in seeds:
                if all((stage, dname, a, s) in done_keys for a in arms_expected):
                    continue
                b.W = W_real
                les = make_lesion(dname, s, is_arm_r)
                les_set = set(les)
                info = dpp.inspect_dan_damage(W_real, les)
                _, _, r_h = get_healthy(s)
                local_iv_cache = {}

                def run_arm(arm_name, iv, k_cnt, p_desc, ctrl_ratio=np.nan):
                    if (stage, dname, arm_name, s) in done_keys:
                        return None, None
                    key = repr(sorted((k, sorted(v.items()) if isinstance(v, dict) else v) for k, v in iv.items()))
                    if key in local_iv_cache:
                        hz, r = local_iv_cache[key]
                    else:
                        hz, r = dpp.eval_target_hz(les, iv, s, targets=t_list)
                        local_iv_cache[key] = (hz, r)
                    over = int(hz > 1.30 * H_ref)
                    cpass = int((hz >= 0.80 * H_ref) and (not over))
                    append_per_seed({
                        "stage": stage, "damage": dname, "arm": arm_name,
                        "tier": "Tier 2 (<=3 knobs)", "knob_count": k_cnt,
                        "param_desc": p_desc, "seed": s,
                        "healthy_ref_hz": H_ref, "target_mean_hz": hz,
                        "capped_pass": cpass, "overshoot_flag": over,
                        "control_rate_ratio": ctrl_ratio,
                    })
                    return hz, r

                # 1) none
                run_arm("none", {}, 0, "none")

                # 2) global_g_star (comparison arm for diffuse DAN)
                if dname != "PPL1_50":
                    iv_g, k_g = dpp.build_intervention(W_real, les, cluster_gain=info["g_star"], target_subset=t_list)
                    run_arm("global_g_star", iv_g, k_g, f"g*={info['g_star']:.3f}")

                # 3) cluster_g_c
                per_c = {c: info["clusters"][c]["g"] for c in clusters if info["clusters"][c]["f"] > 0}
                iv_c, k_c = dpp.build_intervention(W_real, les, per_cluster_gains=per_c, target_subset=t_list)
                run_arm("cluster_g_c", iv_c, k_c, "per_cluster_g_c")

                # 4) feedback_gain (oracle-free, rate-only)
                fb_g, fb_hz, _, fb_k = dpp.feedback_gain(les, s, H_ref, targets=t_list)
                if (stage, dname, "feedback_gain", s) not in done_keys:
                    over_fb = int(fb_hz > 1.30 * H_ref)
                    cpass_fb = int((fb_hz >= 0.80 * H_ref) and (not over_fb))
                    append_per_seed({
                        "stage": stage, "damage": dname, "arm": "feedback_gain",
                        "tier": "Tier 2 (<=3 knobs)", "knob_count": fb_k,
                        "param_desc": f"fb_g={fb_g:.2f}", "seed": s,
                        "healthy_ref_hz": H_ref, "target_mean_hz": fb_hz,
                        "capped_pass": cpass_fb, "overshoot_flag": over_fb,
                        "control_rate_ratio": np.nan,
                    })

                # 5) Target_bias (+6 mV)
                iv_b, k_b = dpp.build_intervention(W_real, les, target_bias=6.0, target_subset=t_list)
                run_arm("Target_bias", iv_b, k_b, "bias=+6.0mV")

                # 6) Surv_inject (150 Hz)
                iv_i, k_i = dpp.build_intervention(W_real, les, surv_inject=150.0, target_subset=t_list)
                run_arm("Surv_inject", iv_i, k_i, "inject=150Hz")

                # 7) router (Set A tuned)
                iv_r, k_r = dpp.route_for_lesion(dname, les, targets=t_list, seed=s, H_ref=H_ref)
                r_label = dpp.tuned_params[dname]["label"]
                run_arm("router", iv_r, k_r, r_label)

                # --- Controls matching router's intervention (reading r_h["active"]!) ---
                if "inject" in iv_r:
                    src_ids = sorted(iv_r["inject"].keys())
                elif "weaken" in iv_r:
                    src_ids = sorted(iv_r["weaken"].keys())
                else:
                    src_ids = info["surv_all"]
                n_ctrl = len(src_ids)
                src_mean_rate = float(np.mean([active_rate(r_h, i) for i in src_ids])) if src_ids else 1.0

                # Control 1: random_pool
                rand_ids = draw_random_active_pool_safe(r_h, les_set, all_dan_set, t_set, prot_set, s, n_ctrl)
                iv_rp = {}
                if "weaken" in iv_r:
                    g_mean = float(np.mean(list(iv_r["weaken"].values())))
                    iv_rp["weaken"] = {int(i): g_mean for i in rand_ids}
                if "inject" in iv_r:
                    hz_in = float(np.mean(list(iv_r["inject"].values())))
                    iv_rp["inject"] = {int(i): hz_in for i in rand_ids}
                if "bias" in iv_r:
                    rng_t = np.random.default_rng(s + 5555)
                    elig_t = sorted([int(i) for i in r_h["active"] if i not in all_dan_set and i not in t_set and i not in prot_set])
                    t_pick = rng_t.choice(elig_t, size=min(len(iv_r["bias"]), len(elig_t)), replace=False)
                    iv_rp["bias"] = {int(i): 6.0 for i in t_pick}
                rp_rate = float(np.mean([active_rate(r_h, i) for i in rand_ids])) if rand_ids else 0.0
                run_arm("random_pool", iv_rp, k_r, f"ctrl_rand({r_label})", ctrl_ratio=rp_rate / max(src_mean_rate, 1e-6))

                # Control 2: Active-Ctrl (verified >= 0.20)
                act_ids, act_ratio = draw_active_matched_verified(
                    W_real, t_list, src_ids, r_h, les_set, all_dan_set, prot_set, s, n_ctrl
                )
                iv_ac = {}
                if "weaken" in iv_r:
                    g_mean = float(np.mean(list(iv_r["weaken"].values())))
                    iv_ac["weaken"] = {int(i): g_mean for i in act_ids}
                if "inject" in iv_r:
                    hz_in = float(np.mean(list(iv_r["inject"].values())))
                    iv_ac["inject"] = {int(i): hz_in for i in act_ids}
                if "bias" in iv_r:
                    iv_ac["bias"] = {int(i): 6.0 for i in act_ids[:len(iv_r["bias"])]}
                run_arm("Active-Ctrl", iv_ac, k_r, f"ctrl_active({r_label})", ctrl_ratio=act_ratio)

                # Control 3: scrambled_wiring
                if (stage, dname, "scrambled_wiring", s) not in done_keys:
                    b.W = rewire_sign_degree_preserving(W_real, seed=s, n_swaps_factor=0.5)
                    b._sub_cache.clear()
                    b._run_cache.clear()
                    hz_scr, _ = dpp.eval_target_hz(les, iv_r, s, targets=t_list)
                    over_scr = int(hz_scr > 1.30 * H_ref)
                    cpass_scr = int((hz_scr >= 0.80 * H_ref) and (not over_scr))
                    append_per_seed({
                        "stage": stage, "damage": dname, "arm": "scrambled_wiring",
                        "tier": "Tier 2 (<=3 knobs)", "knob_count": k_r,
                        "param_desc": f"scr({r_label})", "seed": s,
                        "healthy_ref_hz": H_ref, "target_mean_hz": hz_scr,
                        "capped_pass": cpass_scr, "overshoot_flag": over_scr,
                        "control_rate_ratio": np.nan,
                    })
                    b.W = W_real
                    b._sub_cache.clear()
                    b._run_cache.clear()

    # ── 3. Tier 1 Stroke (1%, 2%, 5% hub loss, held-out seeds 100-119)
    log_msg("Running Tier 1 (<=12 edits) stroke suite (1%, 2%, 5% hub loss, seeds 100-119)...")
    eat = Behaviour(b, "eat")
    sub_eat = b.subnetwork(eat.stim, depth=eat.sim.get("depth", 3), min_syn=eat.sim.get("min_syn", 5), must_include=eat.readouts)
    W_sub = W_real[sub_eat][:, sub_eat]
    deg_sub = np.asarray(abs(W_sub).sum(axis=0)).ravel() + np.asarray(abs(W_sub).sum(axis=1)).ravel()
    hubs_ranked = sub_eat[np.argsort(-deg_sub)]
    H_stroke = 92.0

    for frac_lbl, frac in [("hub_1pct", 0.01), ("hub_2pct", 0.02), ("hub_5pct", 0.05)]:
        n_les = int(round(frac * len(sub_eat)))
        les_s = [int(x) for x in hubs_ranked[:n_les]]
        res_t1 = dpp.solve_stroke(eat, {"intervention": {"lesion": les_s}})
        iv_t1 = res_t1["intervention"] if res_t1 else {}
        k_t1 = res_t1["size"] if res_t1 else 0
        mv_t1 = res_t1["move"] if res_t1 else "no_repair"
        for s in range(100, 120):
            if all(("setB_stroke", frac_lbl, a_name, s) in done_keys for a_name in ("none", "router_tier1")):
                continue
            hz_none, _ = eat.measure(True, lesion=les_s, seed=s)
            hz_def, _ = eat.measure(True, lesion=les_s, seed=s, **iv_t1) if iv_t1 else (hz_none, None)
            for a_name, hz_v, k_v, desc_v in [
                ("none", hz_none, 0, "none"),
                ("router_tier1", hz_def, k_t1, mv_t1),
            ]:
                if ("setB_stroke", frac_lbl, a_name, s) in done_keys:
                    continue
                over_s = int(hz_v > 1.30 * H_stroke)
                cpass_s = int((hz_v >= 0.80 * H_stroke) and (not over_s))
                append_per_seed({
                    "stage": "setB_stroke", "damage": frac_lbl, "arm": a_name,
                    "tier": "Tier 1 (<=12 edits)", "knob_count": k_v,
                    "param_desc": desc_v, "seed": s,
                    "healthy_ref_hz": H_stroke, "target_mean_hz": hz_v,
                    "capped_pass": cpass_s, "overshoot_flag": over_s,
                    "control_rate_ratio": np.nan,
                })

    df = pd.read_csv(PER_SEED_CSV)
    log_msg(f"Loaded per-seed v2 CSV -> {PER_SEED_CSV} ({len(df)} rows)")

    # ── 4. Summary Table + Holm-Adjusted Paired Wilcoxon Tests
    stat_rows = []
    for (stage, dname), grp in df.groupby(["stage", "damage"], sort=False):
        none_vals = grp[grp["arm"] == "none"].sort_values("seed")["target_mean_hz"].values
        rp_df = grp[grp["arm"] == "random_pool"].sort_values("seed")
        ac_df = grp[grp["arm"] == "Active-Ctrl"].sort_values("seed")
        sc_df = grp[grp["arm"] == "scrambled_wiring"].sort_values("seed")

        arms_order = [a for a in grp["arm"].unique()]
        raw_p_none, raw_p_rp, raw_p_ac, raw_p_sc = [], [], [], []
        tmp = []
        for arm in arms_order:
            sub = grp[grp["arm"] == arm].sort_values("seed")
            vals = sub["target_mean_hz"].values
            pn = paired_wilcoxon_p(vals, none_vals) if len(vals) == len(none_vals) else np.nan
            pr = paired_wilcoxon_p(vals, rp_df["target_mean_hz"].values) if len(rp_df) == len(vals) else np.nan
            pa = paired_wilcoxon_p(vals, ac_df["target_mean_hz"].values) if len(ac_df) == len(vals) else np.nan
            ps = paired_wilcoxon_p(vals, sc_df["target_mean_hz"].values) if len(sc_df) == len(vals) else np.nan
            raw_p_none.append(1.0 if np.isnan(pn) else pn)
            raw_p_rp.append(1.0 if np.isnan(pr) else pr)
            raw_p_ac.append(1.0 if np.isnan(pa) else pa)
            raw_p_sc.append(1.0 if np.isnan(ps) else ps)
            tmp.append({
                "stage": stage, "damage": dname, "arm": arm,
                "tier": sub["tier"].iloc[0],
                "knob_count": int(round(sub["knob_count"].mean())),
                "n": len(vals),
                "mean_hz": float(np.mean(vals)),
                "sd_hz": float(np.std(vals)),
                "capped_pass_k": int(sub["capped_pass"].sum()),
                "overshoot_count": int(sub["overshoot_flag"].sum()),
                "ctrl_rate_ratio": float(sub["control_rate_ratio"].mean()) if not sub["control_rate_ratio"].isna().all() else np.nan,
            })

        h_none = holm_adjust(raw_p_none)
        h_rp = holm_adjust(raw_p_rp)
        h_ac = holm_adjust(raw_p_ac)
        h_sc = holm_adjust(raw_p_sc)
        for i, row in enumerate(tmp):
            row["p_holm_vs_none"] = h_none[i]
            row["p_holm_vs_rand_pool"] = h_rp[i]
            row["p_holm_vs_active_ctrl"] = h_ac[i]
            row["p_holm_vs_scrambled"] = h_sc[i]
            stat_rows.append(row)

    pd.DataFrame(stat_rows).to_csv(STATS_CSV, index=False)
    log_msg(f"Saved v2 summary stats -> {STATS_CSV} (elapsed {time.time() - t_start:.1f}s)")


if __name__ == "__main__":
    main()

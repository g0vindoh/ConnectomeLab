"""
male_cns_eval.py — Male CNS Connectome Replication of A (Healthy), B (Hub Lesions),
and C (Diffuse DAN Loss 30% & 50%). Saves per-seed CSVs to results/male_cns/.
"""

import os
import sys
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from neuroredteam.brain import Brain
from neuroredteam.behaviours import Behaviour

OUT_DIR = os.path.join(ROOT, "results", "male_cns")
os.makedirs(OUT_DIR, exist_ok=True)


def main():
    b = Brain(sex="male")
    beh_eat = Behaviour(b, "eat")
    sub_eat = b.subnetwork(beh_eat.stim, depth=3, min_syn=5, must_include=beh_eat.readouts)
    slice_size = len(sub_eat)
    stim_ids_str = [int(b.ids[i]) for i in beh_eat.stim]
    print(f"Male eat stim ({len(beh_eat.stim)} IDs): {stim_ids_str}")
    print(f"Male MN9 idx={beh_eat.readout}, bodyId={int(b.ids[beh_eat.readout])}, slice_size={slice_size}")

    # A. Healthy baseline: seeds 100-119
    a_rows = []
    for s in range(100, 120):
        r = b.run(stimulate=beh_eat.stim, record=beh_eat.readouts, seed=s, t_ms=300)
        a_rows.append({"seed": s, "mn9_hz": float(r["rates"].get(beh_eat.readout, 0.0)), "slice_size": slice_size})
    df_a = pd.DataFrame(a_rows)
    df_a.to_csv(os.path.join(OUT_DIR, "male_healthy_100_119.csv"), index=False)
    h_mn9_mean = float(df_a["mn9_hz"].mean())
    h_mn9_sd = float(df_a["mn9_hz"].std(ddof=0))
    print(f"A. Male Healthy (100-119): {h_mn9_mean:.2f} +/- {h_mn9_sd:.2f} Hz | slice={slice_size}")

    # B. Hub lesions 1%, 2%, 5%, no repair, seeds 100-119
    W_sub = b.W[sub_eat][:, sub_eat]
    deg_sub = np.asarray(abs(W_sub).sum(axis=0)).ravel() + np.asarray(abs(W_sub).sum(axis=1)).ravel()
    hub_order = [int(i) for i in sub_eat[np.argsort(-deg_sub)] if i not in beh_eat.protected]
    stim_set = set(int(x) for x in beh_eat.stim)

    b_rows = []
    b_summary = {}
    for frac in [0.01, 0.02, 0.05]:
        N = int(round(frac * slice_size))
        les = hub_order[:N]
        grn_ov = [int(b.ids[i]) for i in les if i in stim_set]
        rates = []
        for s in range(100, 120):
            r = b.run(stimulate=beh_eat.stim, lesion=les, record=beh_eat.readouts, seed=s, t_ms=300)
            hz = float(r["rates"].get(beh_eat.readout, 0.0))
            rates.append(hz)
            b_rows.append({
                "lesion_pct": f"{frac*100:.0f}%", "n_lesioned": N, "seed": s,
                "mn9_hz": hz, "grn_in_hub_count": len(grn_ov)
            })
        m, sd = float(np.mean(rates)), float(np.std(rates, ddof=0))
        b_summary[f"{frac*100:.0f}%"] = (m, sd, 100.0 * m / h_mn9_mean if h_mn9_mean > 0 else 0.0, len(grn_ov))
        print(f"B. Male Hub {frac*100:.0f}% (N={N}, GRNs={len(grn_ov)} {grn_ov}): {m:.2f} +/- {sd:.2f} Hz ({100*m/h_mn9_mean:.1f}%)")
    pd.DataFrame(b_rows).to_csv(os.path.join(OUT_DIR, "male_hub_lesions_100_119.csv"), index=False)

    # C. Diffuse DAN loss 30% and 50%, Set B seeds 300-319
    all_dan = sorted([int(x) for x in b.by_type(regex="PAM.*|PPL.*|PPM.*|PAL.*")])
    all_dan_set = set(all_dan)
    # Rank top-50 non-DAN targets by total outgoing DAN weight
    W_abs = abs(b.W[all_dan, :])
    out_w = np.asarray(W_abs.sum(axis=0)).ravel()
    cand_t = [i for i in np.argsort(-out_w) if i not in all_dan_set]
    top50 = [int(i) for i in cand_t[:50]]

    # Male healthy DAN reference H (Set B 300-319)
    h_dan_rates = []
    h_cache = {}
    for s in range(300, 320):
        r = b.run(stimulate=all_dan, record=top50, seed=s, t_ms=300)
        h_cache[s] = r
        h_dan_rates.append(float(np.mean([r["rates"].get(t, 0.0) for t in top50])))
    H_male = float(np.mean(h_dan_rates))
    print(f"C. Male DAN healthy H (300-319, n_dan={len(all_dan)}): {H_male:.2f} +/- {np.std(h_dan_rates, ddof=0):.2f} Hz")

    gain_steps = [1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 3.0, 4.0, 5.0]
    dan_out_w = np.asarray(abs(b.W).sum(axis=1)).ravel()
    total_dan_w = float(np.sum(dan_out_w[all_dan]))

    c_rows = []
    for frac, dmg in [(0.30, "all_dan_30"), (0.50, "all_dan_50")]:
        n_les = int(round(frac * len(all_dan)))
        les = all_dan[:n_les]
        les_set = set(les)
        surv = [i for i in all_dan if i not in les_set]
        f_lost = float(np.sum(dan_out_w[les])) / total_dan_w
        g_star = 1.0 / max(1e-6, 1.0 - f_lost)

        for s in range(300, 320):
            # 1. none
            r0 = b.run(stimulate=all_dan, lesion=les, record=top50, seed=s, t_ms=300)
            hz0 = float(np.mean([r0["rates"].get(t, 0.0) for t in top50]))
            c_rows.append({"damage": dmg, "arm": "none", "seed": s, "H_ref": H_male, "target_mean_hz": hz0,
                           "capped_pass": int(0.8 * H_male <= hz0 <= 1.3 * H_male), "overshoot": int(hz0 > 1.3 * H_male), "g": 1.0})

            # 2. global_g_star
            rg = b.run(stimulate=all_dan, lesion=les, weaken={i: g_star for i in surv}, record=top50, seed=s, t_ms=300)
            hzg = float(np.mean([rg["rates"].get(t, 0.0) for t in top50]))
            c_rows.append({"damage": dmg, "arm": "global_g_star", "seed": s, "H_ref": H_male, "target_mean_hz": hzg,
                           "capped_pass": int(0.8 * H_male <= hzg <= 1.3 * H_male), "overshoot": int(hzg > 1.3 * H_male), "g": g_star})

            # 3. feedback_gain (router)
            best_g, best_hz = 1.0, hz0
            for g in gain_steps:
                rf = b.run(stimulate=all_dan, lesion=les, weaken={i: g for i in surv}, record=top50, seed=s, t_ms=300)
                hzf = float(np.mean([rf["rates"].get(t, 0.0) for t in top50]))
                if hzf > 1.3 * H_male:
                    break
                best_g, best_hz = g, hzf
                if hzf >= 0.8 * H_male:
                    break
            c_rows.append({"damage": dmg, "arm": "feedback_gain", "seed": s, "H_ref": H_male, "target_mean_hz": best_hz,
                           "capped_pass": int(0.8 * H_male <= best_hz <= 1.3 * H_male), "overshoot": int(best_hz > 1.3 * H_male), "g": best_g})

            # 4. random_pool (size-matched non-DAN active pool with g = best_g)
            rng = np.random.default_rng(s + 9000)
            elig = [int(i) for i in h_cache[s]["active"] if i not in all_dan_set and i not in set(top50)]
            rpool = rng.choice(elig, size=min(len(surv), len(elig)), replace=False).tolist() if elig else []
            rr = b.run(stimulate=all_dan, lesion=les, weaken={i: best_g for i in rpool}, record=top50, seed=s, t_ms=300)
            hzr = float(np.mean([rr["rates"].get(t, 0.0) for t in top50]))
            c_rows.append({"damage": dmg, "arm": "random_pool", "seed": s, "H_ref": H_male, "target_mean_hz": hzr,
                           "capped_pass": int(0.8 * H_male <= hzr <= 1.3 * H_male), "overshoot": int(hzr > 1.3 * H_male), "g": best_g})

    df_c = pd.DataFrame(c_rows)
    df_c.to_csv(os.path.join(OUT_DIR, "male_diffuse_dan_300_319.csv"), index=False)

    print("\n=== MALE DIFFUSE DAN SUMMARY ===")
    for (dmg, arm), grp in df_c.groupby(["damage", "arm"], sort=False):
        print(f"{dmg} | {arm:14s}: {grp['target_mean_hz'].mean():.2f} +/- {grp['target_mean_hz'].std(ddof=0):.2f} ({int(grp['capped_pass'].sum())}/20; {int(grp['overshoot'].sum())} over)")


if __name__ == "__main__":
    main()

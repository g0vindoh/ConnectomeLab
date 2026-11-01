"""
Run original Shiu et al. (Nature 2024) Brian2 model on FlyWire v783.

Stimulus: 20 sugar-sensing gustatory receptor neurons at 100 Hz Poisson input.
Duration: 1.0 second (1000 ms) per trial, across several trials.
Outputs: results/validation/shiu_rates.csv (flywire_id, mean_rate, std).
"""
import os
import sys
import time
import argparse
import numpy as np
import pandas as pd

# Set Brian2 codegen to numpy for Windows / Python 3.14 compatibility
import brian2 as b2
b2.prefs.codegen.target = "numpy"
from brian2 import Hz, ms

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
DM_DIR = os.path.join(ROOT, "Drosophila_brain_model")
sys.path.insert(0, DM_DIR)

from model import default_params as params, run_trial
import utils as utl

# Import sugar IDs from neuroredteam behaviours
sys.path.insert(0, os.path.join(ROOT, "neuroredteam"))
from behaviours import SUGAR_IDS, MN9_ID


def run_shiu_trials(n_trials=3, out_csv=None):
    t0 = time.time()
    out_csv = out_csv or os.path.join(ROOT, "results", "validation", "shiu_rates.csv")
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)

    path_comp = os.path.join(DM_DIR, "Completeness_783.csv")
    path_con = os.path.join(DM_DIR, "Connectivity_783.parquet")

    if not os.path.exists(path_comp) or not os.path.exists(path_con):
        raise FileNotFoundError(f"FlyWire v783 files missing in {DM_DIR}")

    print("=" * 80)
    print("RUNNING ORIGINAL SHIU ET AL. (NATURE 2024) BRIAN2 MODEL")
    print("=" * 80)
    print(f"Loading FlyWire v783 completeness and connectivity...")
    df_comp = pd.read_csv(path_comp, index_col=0)
    flyid2i = {j: i for i, j in enumerate(df_comp.index)}
    i2flyid = {i: j for i, j in enumerate(df_comp.index)}
    print(f"Connectome loaded: {len(df_comp):,} neurons")

    # Filter to sugar neurons present in v783
    neu_sugar = [flyid2i[sid] for sid in SUGAR_IDS if sid in flyid2i]
    print(f"Stimulating {len(neu_sugar)} sugar GRNs at 100 Hz Poisson input...")

    params_shiu = dict(params)
    params_shiu["r_poi"] = 100 * Hz
    params_shiu["t_run"] = 1000 * ms

    trial_spk_trains = []
    for t in range(n_trials):
        print(f"  Running trial {t+1}/{n_trials} (1.0 s duration)...", flush=True)
        t_start = time.time()
        spk_trn = run_trial(neu_sugar, [], [], path_comp, path_con, params_shiu)
        t_elapsed = time.time() - t_start
        trial_spk_trains.append(spk_trn)
        print(f"    Trial {t+1} completed in {t_elapsed:.1f}s ({len(spk_trn)} active neurons)", flush=True)

    # Compute firing rates across trials
    all_active_brian_ids = set()
    for spk_trn in trial_spk_trains:
        all_active_brian_ids.update(spk_trn.keys())

    # Ensure MN9 and stimulus neurons are tracked even if silent
    if MN9_ID in flyid2i:
        all_active_brian_ids.add(flyid2i[MN9_ID])
    for sid in SUGAR_IDS:
        if sid in flyid2i:
            all_active_brian_ids.add(flyid2i[sid])

    rows = []
    t_sec = float(params_shiu["t_run"] / ms) / 1000.0  # 1.0 s

    for bid in all_active_brian_ids:
        fly_id = int(i2flyid[bid])
        trial_rates = [len(spk_trn.get(bid, [])) / t_sec for spk_trn in trial_spk_trains]
        rows.append({
            "flywire_id": fly_id,
            "mean_rate": round(float(np.mean(trial_rates)), 2),
            "std": round(float(np.std(trial_rates)), 2),
        })

    df_rates = pd.DataFrame(rows).sort_values("mean_rate", ascending=False)
    df_rates.to_csv(out_csv, index=False)
    print(f"\nSaved {len(df_rates):,} neuron rates to: {out_csv}")

    mn9_row = df_rates[df_rates["flywire_id"] == MN9_ID]
    if not mn9_row.empty:
        rate = mn9_row.iloc[0]["mean_rate"]
        sd = mn9_row.iloc[0]["std"]
        print(f"Shiu MN9 ({MN9_ID}) firing rate: {rate:.1f} +/- {sd:.1f} Hz")
    else:
        print(f"Shiu MN9 ({MN9_ID}) did not fire (0.0 Hz)")

    total_time = round(time.time() - t0, 1)
    print(f"Total Shiu model execution time: {total_time:.1f}s")
    return df_rates


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Shiu Brian2 model on 100 Hz sugar")
    parser.add_argument("--trials", type=int, default=3, help="Number of 1s trials")
    parser.add_argument("--out", default=None, help="Output CSV path")
    args = parser.parse_args()
    run_shiu_trials(n_trials=args.trials, out_csv=args.out)

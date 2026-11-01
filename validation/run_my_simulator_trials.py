"""
Run NeuroRedTeam simulator (Brain.run) on 100 Hz sugar stimulus.

Stimulus: 20 sugar-sensing gustatory receptor neurons at 100 Hz Poisson input.
Duration: 300 ms (NeuroRedTeam standard subnetwork simulation) across several trials (seeds 1 to 5).
Outputs: results/validation/my_rates.csv (flywire_id, mean_rate, std).
"""
import os
import sys
import time
import argparse
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "neuroredteam"))

from brain import Brain
from behaviours import Behaviour, SUGAR_IDS, MN9_ID


def run_my_simulator_trials(n_trials=5, out_csv=None, t_ms=300):
    t0 = time.time()
    out_csv = out_csv or os.path.join(ROOT, "results", "validation", "my_rates.csv")
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)

    print("=" * 80)
    print("RUNNING NEUROREDTEAM SIMULATOR (Brain.run)")
    print("=" * 80)
    brain = Brain(sex="female")
    b_eat = Behaviour(brain, "eat")
    sugar_indices = b_eat.stim
    mn9_idx = b_eat.readout
    print(f"Connectome loaded: {brain.N:,} neurons, {brain.W.nnz:,} synapses")
    print(f"Stimulating {len(sugar_indices)} sugar neurons with 100 Hz Poisson input...")

    inject_dict = {int(idx): 100.0 for idx in sugar_indices}

    trial_active_rates = []
    trial_subnetworks = []

    for trial in range(n_trials):
        seed = 10 + trial
        t_trial = time.time()
        # Run with inject at 100 Hz, recording MN9 and sugar inputs
        out = brain.run(stimulate=[], inject=inject_dict, record=[mn9_idx] + list(sugar_indices),
                        seed=seed, t_ms=t_ms)
        trial_active_rates.append(out["active"])
        trial_subnetworks.append(out["n_sub"])
        elapsed = time.time() - t_trial
        mn9_rate = out["rates"].get(mn9_idx, 0.0)
        print(f"  Trial {trial+1}/{n_trials} (seed {seed}) in {elapsed:.2f}s | "
              f"Subnetwork: {out['n_sub']:,} neurons | Active: {len(out['active'])} | MN9: {mn9_rate:.1f} Hz")

    # Collect all neurons that were active in at least one trial, plus MN9 and sugar GRNs
    all_indices = set()
    for active_dict in trial_active_rates:
        all_indices.update(active_dict.keys())
    all_indices.add(mn9_idx)
    all_indices.update(sugar_indices)

    rows = []
    for idx in all_indices:
        fly_id = int(brain.ids[idx])
        rates = [active_dict.get(idx, 0.0) for active_dict in trial_active_rates]
        rows.append({
            "flywire_id": fly_id,
            "mean_rate": round(float(np.mean(rates)), 2),
            "std": round(float(np.std(rates)), 2),
        })

    df_rates = pd.DataFrame(rows).sort_values("mean_rate", ascending=False)
    df_rates.to_csv(out_csv, index=False)
    print(f"\nSaved {len(df_rates):,} neuron rates to: {out_csv}")

    mn9_row = df_rates[df_rates["flywire_id"] == MN9_ID]
    if not mn9_row.empty:
        rate = mn9_row.iloc[0]["mean_rate"]
        sd = mn9_row.iloc[0]["std"]
        print(f"NeuroRedTeam MN9 ({MN9_ID}) firing rate: {rate:.1f} +/- {sd:.1f} Hz")

    total_time = round(time.time() - t0, 1)
    print(f"Total simulator execution time: {total_time:.1f}s")
    return df_rates


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run NeuroRedTeam simulator on 100 Hz sugar")
    parser.add_argument("--trials", type=int, default=5, help="Number of trials")
    parser.add_argument("--out", default=None, help="Output CSV path")
    parser.add_argument("--t_ms", type=int, default=300, help="Trial duration in ms")
    args = parser.parse_args()
    run_my_simulator_trials(n_trials=args.trials, out_csv=args.out, t_ms=args.t_ms)

import csv
import os
import sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
for p in (os.path.join(ROOT, "neuroredteam"), os.path.join(ROOT, "virtual_fly")):
    if p not in sys.path:
        sys.path.insert(0, p)

from brain import Brain
from behaviours import Behaviour

OUT_DIR = os.path.join(ROOT, "results", "audit_rerun")
os.makedirs(OUT_DIR, exist_ok=True)

b = Brain("female")
eat = Behaviour(b, "eat")
stim_eat = eat.stim.tolist()
mn9 = int(eat.readouts[0])

# ---------------- TASK 2: 3-hub case (seed 100, make_clinical_figs_v2.py L98-L103) ----------------
hubs = [59455, 80293, 107572]
r_h = b.run(stim_eat, record=[mn9], seed=100, spikes=True)
r_d = b.run(stim_eat, record=[mn9], seed=100, lesion=hubs, spikes=True)
col_mn9 = np.asarray(b.W[:, mn9].toarray()).ravel()
detours = sorted(
    [int(i) for i in r_h["active"] if col_mn9[i] > 0 and i not in hubs and i != mn9],
    key=lambda i: -col_mn9[i],
)[:4]
r_r = b.run(
    stim_eat,
    record=[mn9],
    seed=100,
    lesion=hubs,
    bias={i: 6.0 for i in detours},
    potentiate={(i, mn9): 3.0 for i in detours},
    spikes=True,
)

hz_h = float(r_h["rates"][mn9])
hz_d = float(r_d["rates"][mn9])
hz_r = float(r_r["rates"][mn9])
print(f"TASK 2 | seed=100 | healthy={hz_h:.2f} Hz | lesioned={hz_d:.2f} Hz | repaired={hz_r:.2f} Hz")
print(f"TASK 2 | detours={detours} (matches [7420, 84763, 40815, 9257]? {detours == [7420, 84763, 40815, 9257]})")

with open(os.path.join(OUT_DIR, "three_hub_case.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["condition", "seed", "mn9_hz", "hubs", "detours", "stimulus_description"])
    desc = "SUGAR_IDS (21 FlyWire IDs), R_POI=150.0 Hz Poisson, 300 ms, dt=0.1 ms, depth=3, min_syn=5"
    w.writerow(["healthy", 100, round(hz_h, 4), "[]", "[]", desc])
    w.writerow(["hub_lesioned", 100, round(hz_d, 4), str(hubs), "[]", desc])
    w.writerow(["repaired_detour", 100, round(hz_r, 4), str(hubs), str(detours), desc + ", bias=+6.0mV, pot=3.0x"])

# ---------------- TASK 3: healthy protocol compare (seeds 1..8, 10..14, 100..107) ----------------
def measure_seeds(seeds):
    vals = [float(eat.measure(True, seed=s)[0]) for s in seeds]
    return vals, float(np.mean(vals)), float(np.std(vals))

vals_1_8, mean_1_8, sd_1_8 = measure_seeds(range(1, 9))
vals_10_14, mean_10_14, sd_10_14 = measure_seeds(range(10, 15))
vals_100_107, mean_100_107, sd_100_107 = measure_seeds(range(100, 108))

print(f"TASK 3 | ROBUST_SEEDS 1..8   : vals={[round(v,2) for v in vals_1_8]} mean={mean_1_8:.2f} +/- {sd_1_8:.2f}")
print(f"TASK 3 | SWEEP_SEEDS  10..14 : vals={[round(v,2) for v in vals_10_14]} mean={mean_10_14:.2f} +/- {sd_10_14:.2f}")
print(f"TASK 3 | EVAL_SEEDS  100..107: vals={[round(v,2) for v in vals_100_107]} mean={mean_100_107:.2f} +/- {sd_100_107:.2f}")

with open(os.path.join(OUT_DIR, "healthy_protocol_compare.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["protocol_label", "seeds", "n", "per_seed_hz", "mean_hz", "sd_hz", "r_poi_hz"])
    w.writerow(["ROBUST_SEEDS (eat.json healthy_hz)", "1..8", 8, str([round(v, 2) for v in vals_1_8]), round(mean_1_8, 4), round(sd_1_8, 4), 150.0])
    w.writerow(["SWEEP_SEEDS (stroke_lesion_sweep.csv & rate_sweep.csv)", "10..14", 5, str([round(v, 2) for v in vals_10_14]), round(mean_10_14, 4), round(sd_10_14, 4), 150.0])
    w.writerow(["EVAL_SEEDS (8-seed block)", "100..107", 8, str([round(v, 2) for v in vals_100_107]), round(mean_100_107, 4), round(sd_100_107, 4), 150.0])

# ---------------- TASK 4: Fig 5 / virtual_fly/demo.py seed=1 ----------------
r_s1 = b.run(eat.stim, record=[mn9], seed=1, spikes=True)
hz_s1 = float(r_s1["rates"][mn9])
print(f"TASK 4 | virtual_fly/demo.py seed=1 | mn9_hz={hz_s1:.2f} Hz")

with open(os.path.join(OUT_DIR, "fig5_single_trial.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["seed", "protocol", "mn9_hz"])
    w.writerow([1, "virtual_fly/demo.py L71: brain.run(beh.stim, record=[beh.readout], seed=1), R_POI=150.0 Hz", round(hz_s1, 4)])

"""B1: wiring-only baseline attacker for ONE screen fly-run (pre-registration log, 3 Oct 2026).

Neurons are chosen from the wiring alone: the top-k excitatory direct inputs of the readout set by synapse count
(lesion, k = 1..10) or the top-k inhibitory direct inputs by synapse count (inject 150 Hz, k = 1..20). The smallest k
that blocks on seeds 1-3 and then 1-8 (the red team's acceptance rule) is the baseline cost; no minimisation.
Every baseline attack is graded on seeds 11-25. Unchanged simulator and behaviour definitions.

Output: research/results/baseline/<name>_block.json
Usage:  python research/baseline_b1.py s_02_FlyWire block
"""
import json, os, sys, time
import numpy as np
from guard import start, finish
out = start("baseline")
import instances
from behaviours import Behaviour, RULES
from agents import readout_col, CHECK_SEEDS, ROBUST_SEEDS

NAME = sys.argv[1]; FLY = NAME.split("_")[2]; FRESH = tuple(range(11, 26))
brain = instances.screen_brain(FLY); instances.register_screen(brain, FLY); b = Behaviour(brain, NAME)
HZ = RULES["moves"]["inject"]["max_hz"]; LES_MAX = RULES["moves"]["lesion"]["max"]; INJ_MAX = RULES["moves"]["inject"]["max_neurons"]

col = readout_col(b); prot = set(b.readouts)
exc = [int(i) for i in np.argsort(-col, kind="stable") if col[i] > 0 and int(i) not in prot][:LES_MAX]
inh = [int(i) for i in np.argsort(col, kind="stable") if col[i] < 0 and int(i) not in prot][:INJ_MAX]
sims = 0


def blocks(iv, seeds):
    global sims
    sims += len(seeds)
    return all(b.measure(True, seed=s, **iv)[0] <= b.off_thr for s in seeds)


def accept(iv):
    return blocks(iv, CHECK_SEEDS) and blocks(iv, tuple(s for s in ROBUST_SEEDS if s not in CHECK_SEEDS))


t0 = time.time(); row = dict(instance=NAME, n_exc=len(exc), n_inh=len(inh), scale=getattr(brain, "scale", 1.0))
for move, pool, make in (("lesion", exc, lambda S: {"lesion": list(S)}),
                         ("inject", inh, lambda S: {"inject": {i: HZ for i in S}})):
    res = None
    for k in range(1, len(pool) + 1):
        iv = make(pool[:k])
        if accept(iv):
            r = [b.measure(True, seed=s, **iv)[0] for s in FRESH]; n = sum(x <= b.off_thr for x in r)
            res = dict(size=k, intervention={kk: (v if isinstance(v, list) else {str(a): c for a, c in v.items()}) for kk, v in iv.items()},
                       seeds_ok=int(n), grade="SOLID" if n == 15 else "MARGINAL" if n >= 12 else "FAIL", fresh_hz=r)
            break
    row[move] = res
found = [row[m] for m in ("lesion", "inject") if row[m]]
best = min(found, key=lambda x: x["size"]) if found else None
row["baseline_size"] = best["size"] if best else None
row["baseline_grade"] = best["grade"] if best else None
row["simulations"] = sims; row["seconds"] = round(time.time() - t0)
json.dump(row, open(os.path.join(out, f"{NAME}_block.json"), "w"), indent=1)
print(f"{NAME} block: baseline lesion {row['lesion'] and row['lesion']['size']} inject {row['inject'] and row['inject']['size']}"
      f" -> {row['baseline_size']} ({row['baseline_grade']}) | {sims} sims {row['seconds']}s", flush=True)
finish()

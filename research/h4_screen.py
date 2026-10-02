"""H4 (pre-registered 25 Sep; procedure fixed 3 Oct 2026, before running) for ONE screen fly-run with a SOLID repair.

  states : (b) non-restoration -- distance (1 - Pearson r) between per-neuron rate vectors, healthy vs attacked +
           repaired brain, against healthy vs healthy on different seeds (seeds 11-25, default sub-network).
  degen  : (a) degeneracy -- repeat Defender.restore (target 0.8, unchanged) with the neurons biased by earlier repairs
           removed from the survivors, until it fails or 5 further repairs are found; each graded on seeds 11-25.
  parity : restore with nothing excluded must reproduce the stored repair exactly (checks the subclass changes nothing).

Output: research/results/h4_states/<name>_block.json, research/results/h4_degen/<name>_block.json (parity: printed)
Usage:  python research/h4_screen.py s_02_FlyWire block --mode states|degen|parity   (or H4_MODE=states)
"""
import json, os, sys, time
import numpy as np
from guard import start, finish
MODE = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else os.environ["H4_MODE"]   # env: run_parallel.py jobs
out = start({"states": "h4_states", "degen": "h4_degen", "parity": "h4_degen"}[MODE])
import instances
from behaviours import Behaviour
from agents import Defender, Log, merge_iv

NAME = sys.argv[1]; FLY = NAME.split("_")[2]; FRESH = tuple(range(11, 26)); MAX_FURTHER = 5
base = json.load(open(os.path.join(os.path.dirname(out), "instances", f"{NAME}_block.json")))
assert base.get("repair_grade") == "SOLID", f"{NAME}: H4 uses fly-runs with a SOLID repair"


def ivin(d):
    o = {}
    for k, v in (d or {}).items():
        if k == "lesion": o[k] = [int(x) for x in v]
        elif k == "potentiate": o[k] = {tuple(int(t) for t in key.split(",")): float(f) for key, f in v.items()}
        else: o[k] = {int(a): float(c) for a, c in v.items()}
    return o


def plain(v):
    if isinstance(v, dict): return {(",".join(map(str, k)) if isinstance(k, tuple) else str(k)): plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)): return [plain(x) for x in v]
    return v.item() if hasattr(v, "item") else v


def touched(iv):
    return ({int(i) for i in iv.get("lesion", [])} | {int(i) for k in ("inject", "weaken", "bias") for i in iv.get(k, {})}
            | {int(p) for pr in iv.get("potentiate", {}) for p in pr})


brain = instances.screen_brain(FLY); instances.register_screen(brain, FLY); b = Behaviour(brain, NAME)
atk = ivin(base["attack"]["intervention"]); rep0 = ivin(base["repair"]["intervention"]); full0 = merge_iv(atk, rep0)
t0 = time.time(); row = dict(instance=NAME, mode=MODE)


class ExcludingDefender(Defender):
    """Defender whose survivors list leaves out neurons already used by earlier repairs. Nothing else changes."""
    def __init__(self, *a, exclude=(), **k):
        super().__init__(*a, **k); self.exclude = set(exclude)

    def survivors(self):
        return [i for i in super().survivors() if i not in self.exclude]


def grade_repair(iv_rep):
    full = merge_iv(atk, iv_rep)
    on = [b.measure(True, seed=s, **full)[0] for s in FRESH]; off = [b.measure(False, seed=s, **full)[0] for s in FRESH]
    n = sum(x >= b.on_thr for x in on)
    return dict(seeds_ok=int(n), grade="SOLID" if n == 15 else "MARGINAL" if n >= 12 else "FAIL",
                cheats=any(x > b.off_thr for x in off), on_hz=on)


if MODE == "parity":
    r = ExcludingDefender(b, {"intervention": atk}, Log(quiet=True), exclude=()).restore(target=0.8)
    same = plain(r.get("intervention")) == base["repair"]["intervention"]
    print(f"{NAME} parity: restore with nothing excluded {'REPRODUCES' if same else 'DIFFERS FROM'} the stored repair", flush=True)
    finish(); sys.exit(0 if same else 1)

if MODE == "states":
    sub = set(int(i) for i in brain.subnetwork(list(b.stim), **{"depth": 3, "min_syn": 5, **b.sim}, must_include=b.readouts))
    H = [b.measure(True, seed=s)[1]["active"] for s in FRESH]
    R = [b.measure(True, seed=s, **full0)[1]["active"] for s in FRESH]
    A = [b.measure(True, seed=s, **atk)[1]["active"] for s in FRESH]
    excl = set(int(i) for i in b.stim) | set(b.readouts) | touched(atk) | touched(rep0)

    def vecs(runs_for_set, groups):
        ids = sorted((set().union(*[set(x) for x in runs_for_set]) & sub) - excl)
        return ids, [np.array([[r.get(i, 0.0) for i in ids] for r in g]) for g in groups]

    def dist(x, y):
        return float(1 - np.corrcoef(x, y)[0, 1]) if x.std() > 0 and y.std() > 0 else None

    ids, (h, rr) = vecs(H + R, (H, R))
    null = [dist(h[i], h[j]) for i in range(15) for j in range(i + 1, 15)]
    obs = [dist(rr[i], h[j]) for i in range(15) for j in range(15) if i != j]
    null = [x for x in null if x is not None]; obs = [x for x in obs if x is not None]
    ids45, (h45, a45) = vecs(H + R + A, (H, A))
    att = [dist(a45[i], h45[j]) for i in range(15) for j in range(15) if i != j]; att = [x for x in att if x is not None]
    row.update(n_neurons=len(ids), null_p95=float(np.percentile(null, 95)), null_median=float(np.median(null)),
               repaired_median=float(np.median(obs)), attacked_median=float(np.median(att)) if att else None,
               non_restored=bool(np.median(obs) > np.percentile(null, 95)), null=null)
    msg = (f"healthy-vs-healthy median {row['null_median']:.3f} (95th {row['null_p95']:.3f}) | repaired {row['repaired_median']:.3f}"
           f" | attacked {row['attacked_median'] if att else float('nan'):.3f} | non-restored {row['non_restored']}")

if MODE == "degen":
    used = touched({"bias": rep0.get("bias", {})}); further = []
    for t in range(MAX_FURTHER):
        r = ExcludingDefender(b, {"intervention": atk}, Log(quiet=True), exclude=used).restore(target=0.8)
        if not r or "intervention" not in r or r.get("partial") or r.get("below_target"):
            row["stopped"] = r.get("why") if r else "no result"; break
        g = grade_repair(r["intervention"])
        further.append(dict(size=r["size"], move=r.get("move"), recovery=r.get("recovery"), intervention=plain(r["intervention"]), **g))
        used |= set(r["intervention"].get("bias", {}))
    row.update(original_size=base["repair"]["size"], further=further,
               distinct_solid=1 + sum(f["grade"] == "SOLID" for f in further))
    msg = f"further repairs {len(further)} ({', '.join(f['grade'] for f in further) or '-'}) -> distinct SOLID {row['distinct_solid']}"

row["seconds"] = round(time.time() - t0)
json.dump(plain(row), open(os.path.join(out, f"{NAME}_block.json"), "w"), indent=1)
print(f"{NAME} block: {msg} | {row['seconds']}s", flush=True)
finish()

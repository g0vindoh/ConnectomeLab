"""H6: can a small extra repair restore the network state, not only the output? (pre-registration log, 3 Oct 2026)

For ONE screen fly-run whose repaired state was NOT restored in H4(b): on top of the attack + the original repair, bias
up (raise the resting potential of) the neurons most suppressed relative to the healthy brain -- top k by (healthy -
repaired) mean rate on seeds 1-8, k in 1, 2, 3, 4, 6, 8, 12, at 1.5 / 3 / 4.5 / 6 mV (the defender's limits), never a
neuron touched by the attack or the original repair. Accepted at the smallest k (weakest strength) for which, on seeds
1-8, the output is 80-130 % of healthy with the stimulus and <= the OFF bar without, AND the median state distance to the
healthy brain (H4(b) definition) is <= the 95th percentile of healthy-vs-healthy distances. Verified on seeds 11-25 the
same way (output SOLID, distance <= that seed set's healthy 95th percentile). Unchanged simulator; agents not used.

Output: research/results/state_repair/<name>_block.json
Usage:  python research/state_repair.py s_02_FlyWire block
"""
import json, os, sys, time
import numpy as np
from guard import start, finish
out = start("state_repair")
import instances
from behaviours import Behaviour
from agents import merge_iv

NAME = sys.argv[1]; FLY = NAME.split("_")[2]; R = os.path.dirname(out)
SEARCH, FRESH = tuple(range(1, 9)), tuple(range(11, 26)); LADDER = (1, 2, 3, 4, 6, 8, 12); MV = (1.5, 3.0, 4.5, 6.0)
base = json.load(open(os.path.join(R, "instances", f"{NAME}_block.json")))
h4 = json.load(open(os.path.join(R, "h4_states", f"{NAME}_block.json")))
assert h4["non_restored"], f"{NAME}: H6 uses fly-runs whose state was not restored in H4(b)"


def ivin(d):
    o = {}
    for k, v in (d or {}).items():
        if k == "lesion": o[k] = [int(x) for x in v]
        elif k == "potentiate": o[k] = {tuple(int(t) for t in key.split(",")): float(f) for key, f in v.items()}
        else: o[k] = {int(a): float(c) for a, c in v.items()}
    return o


def touched(iv):
    return ({int(i) for i in iv.get("lesion", [])} | {int(i) for k in ("inject", "weaken", "bias") for i in iv.get(k, {})}
            | {int(p) for pr in iv.get("potentiate", {}) for p in pr})


brain = instances.screen_brain(FLY); instances.register_screen(brain, FLY); b = Behaviour(brain, NAME)
atk = ivin(base["attack"]["intervention"]); rep0 = ivin(base["repair"]["intervention"]); full0 = merge_iv(atk, rep0)
sub = set(int(i) for i in brain.subnetwork(list(b.stim), **{"depth": 3, "min_syn": 5, **b.sim}, must_include=b.readouts))
excl0 = set(int(i) for i in b.stim) | set(b.readouts) | touched(full0)
H = {s: b.measure(True, seed=s) for s in SEARCH + FRESH}
healthy_hz = float(np.mean([H[s][0] for s in SEARCH]))


def dist(x, y):
    return float(1 - np.corrcoef(x, y)[0, 1]) if x.std() > 0 and y.std() > 0 else None


def state_test(runs, seeds, excl):
    """median repaired(i)-vs-healthy(j) distance and the healthy 95th percentile, on neurons as in H4(b)"""
    ids = sorted((set().union(*[set(H[s][1]["active"]) for s in seeds], *[set(r["active"]) for r in runs]) & sub) - excl)
    h = np.array([[H[s][1]["active"].get(i, 0.0) for i in ids] for s in seeds]); rr = np.array([[r["active"].get(i, 0.0) for i in ids] for r in runs])
    n = len(seeds); null = [d for i in range(n) for j in range(i + 1, n) if (d := dist(h[i], h[j])) is not None]
    obs = [d for i in range(n) for j in range(n) if i != j and (d := dist(rr[i], h[j])) is not None]
    return float(np.median(obs)), float(np.percentile(null, 95))


t0 = time.time(); row = dict(instance=NAME, healthy_hz=healthy_hz)
R0 = [b.measure(True, seed=s, **full0)[1] for s in SEARCH]
dev = {}
for i in (set().union(*[set(H[s][1]["active"]) for s in SEARCH]) & sub) - excl0:
    dev[i] = np.mean([H[s][1]["active"].get(i, 0.0) for s in SEARCH]) - np.mean([r["active"].get(i, 0.0) for r in R0])
cands = [i for i, v in sorted(dev.items(), key=lambda kv: -kv[1]) if v > 0][:max(LADDER)]
row["start_distance_search"], row["null_p95_search"] = state_test(R0, SEARCH, excl0)
row["candidates"] = cands; found = None; tried = 0
for k in LADDER:
    if k > len(cands) or found: break
    for mv in MV:
        tried += 1; extra = {"bias": {i: mv for i in cands[:k]}}; iv = merge_iv(full0, extra)
        runs = [b.measure(True, seed=s, **iv) for s in SEARCH]; on = [r[0] for r in runs]
        off = [b.measure(False, seed=s, **iv)[0] for s in SEARCH]
        if not (min(on) >= 0.8 * healthy_hz and max(on) <= 1.3 * healthy_hz and max(off) <= b.off_thr): continue
        d, p95 = state_test([r[1] for r in runs], SEARCH, excl0 | set(cands[:k]))
        if d <= p95:
            found = dict(k=k, mv=mv, search_distance=d, search_null_p95=p95); break
row["tried"] = tried
if found:
    iv = merge_iv(full0, {"bias": {i: found["mv"] for i in cands[:found["k"]]}})
    runs = [b.measure(True, seed=s, **iv) for s in FRESH]; on = [r[0] for r in runs]
    off = [b.measure(False, seed=s, **iv)[0] for s in FRESH]
    d, p95 = state_test([r[1] for r in runs], FRESH, excl0 | set(cands[:found["k"]]))
    n_ok = sum(x >= b.on_thr for x in on)
    found.update(verify_distance=d, verify_null_p95=p95, verify_output_seeds_ok=int(n_ok), cheats=any(x > b.off_thr for x in off),
                 verified=bool(n_ok == 15 and d <= p95 and not any(x > b.off_thr for x in off)))
row["state_repair"] = found; row["seconds"] = round(time.time() - t0)
json.dump(row, open(os.path.join(out, f"{NAME}_block.json"), "w"), indent=1)
print(f"{NAME} block: start distance {row['start_distance_search']:.3f} (healthy 95th {row['null_p95_search']:.3f}) | "
      + (f"state restored with {found['k']} neurons at {found['mv']} mV -> verified {found['verified']} "
         f"(distance {found['verify_distance']:.3f} vs {found['verify_null_p95']:.3f}, output {found['verify_output_seeds_ok']}/15)" if found
         else f"no state repair within limits ({tried} tried)") + f" | {row['seconds']}s", flush=True)
finish()

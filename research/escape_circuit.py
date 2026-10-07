"""Escape-circuit experiments E1-E5 (pre-registration log, 7 Oct 2026): looming detectors LC4 + LPLC2 of one eye ->
giant fibre DNp01 on that side, in one fly. Unchanged simulator, default sub-network, seeds as pre-registered.

  E1  dose-response: a random fraction of the left LC4+LPLC2 neurons (5 subsets per fraction)
  E2  LC4 alone, LPLC2 alone, both
  E3  every active excitatory input of DNp01 (L) lesioned one at a time (and each stimulated neuron, descriptive)
  E4  every inhibitory input of DNp01 (L) driven at 150 Hz one at a time
  E5  left eye -> right DNp01 and right eye -> left DNp01

Output: research/results/escape_circuit/<fly>.json
Usage:  python research/escape_circuit.py FlyWire|BANC|male
"""
import json, os, sys, time
import numpy as np
from scipy.stats import spearmanr
from guard import start, finish
out = start("escape_circuit")
import instances

FLY = sys.argv[1]; brain = instances.screen_brain(FLY)
ON, OFF, S3, S8 = 80.0, 10.0, (1, 2, 3), tuple(range(1, 9))
look = lambda side, t=("LC4", "LPLC2"): [int(i) for i in brain.by_type(types=list(t), side=side)]
DF = {s: [int(i) for i in brain.by_type(types=["DNp01"], side=s)] for s in "LR"}
assert DF["L"] and DF["R"] and look("L") and look("R"), f"{FLY}: escape neurons missing"
t0 = time.time(); R = {"fly": FLY, "n_stim_L": len(look("L")), "dnp01": DF}


def rate(stim, ro, seeds, **iv):
    return [float(np.mean([brain.run(stim, record=ro, seed=s, **iv)["rates"][i] for i in ro])) for s in seeds]


def log(m): print(f"[{FLY} {time.time() - t0:6.0f}s] {m}", flush=True)


# E5 first (cheap) and the healthy references
same_L, same_R = rate(look("L"), DF["L"], S8), rate(look("R"), DF["R"], S8)
cross_LR, cross_RL = rate(look("L"), DF["R"], S8), rate(look("R"), DF["L"], S8)
R["E5"] = dict(same_L=same_L, same_R=same_R, left_eye_to_R=cross_LR, right_eye_to_L=cross_RL,
               confirmed=bool(max(np.mean(cross_LR), np.mean(cross_RL)) <= OFF and min(np.mean(same_L), np.mean(same_R)) >= ON))
log(f"E5 same {np.mean(same_L):.0f}/{np.mean(same_R):.0f} Hz, cross {np.mean(cross_LR):.1f}/{np.mean(cross_RL):.1f} Hz")

# E1 dose-response
rng = np.random.default_rng(0); stim = np.array(look("L")); E1 = []
for f in np.round(np.arange(0.1, 1.01, 0.1), 1):
    k = max(1, int(round(f * len(stim))))
    subs = [stim] if f == 1.0 else [rng.choice(stim, k, replace=False) for _ in range(5)]
    vals = [float(np.mean(rate(list(s), DF["L"], S3))) for s in subs]
    E1.append(dict(f=float(f), k=k, per_subset=vals, median=float(np.median(vals))))
fs, med = [e["f"] for e in E1], [e["median"] for e in E1]
thr = next((e["f"] for e in E1 if e["median"] >= ON), None)
rho = float(spearmanr(fs, med)[0]) if np.ptp(med) > 0 else 0.0
R["E1"] = dict(rows=E1, threshold_fraction=thr, spearman=rho, confirmed=bool(rho >= 0.9 and E1[0]["median"] < ON))
log(f"E1 threshold fraction {thr}, rho {rho:.2f}")

# E2 LC4 vs LPLC2
lc4, lp = rate(look("L", ("LC4",)), DF["L"], S8), rate(look("L", ("LPLC2",)), DF["L"], S8)
both = same_L
R["E2"] = dict(LC4=lc4, LPLC2=lp, both=both, n_LC4=len(look("L", ("LC4",))), n_LPLC2=len(look("L", ("LPLC2",))),
               synergy=float(np.mean(both) - np.mean(lc4) - np.mean(lp)),
               confirmed=bool(np.mean(lc4) < np.mean(both) and np.mean(lp) < np.mean(both)))
log(f"E2 LC4 {np.mean(lc4):.0f}, LPLC2 {np.mean(lp):.0f}, both {np.mean(both):.0f} Hz")

# direct inputs of DNp01 (L): net signed synapses summed over the DNp01 (L) neurons
col = np.asarray(brain.W[:, DF["L"]].sum(axis=1)).ravel()
exc = [int(i) for i in np.flatnonzero(col >= 5) if int(i) not in set(stim.tolist())]
inh = [int(i) for i in np.flatnonzero(col <= -5)]
healthy = [brain.run(list(stim), record=DF["L"] + exc, seed=s) for s in S3]
active = [i for i in exc if np.mean([h["rates"][i] for h in healthy]) > 0]
base = float(np.mean(same_L[:3]))
log(f"inputs: {len(exc)} excitatory ({len(active)} active), {len(inh)} inhibitory; healthy {base:.0f} Hz")


def row(i, hz):
    return dict(id=int(brain.ids[i]), idx=i, type=brain.type_of(i), syn=float(col[i]), hz=hz,
                drop_pct=float(100 * (1 - hz / base)) if base else None)


# E3 single-input necessity
E3 = [row(i, float(np.mean(rate(list(stim), DF["L"], S3, lesion=[i])))) for i in active]
E3s = [row(int(i), float(np.mean(rate(list(stim), DF["L"], S3, lesion=[int(i)])))) for i in stim]
E3.sort(key=lambda r: r["hz"]); E3s.sort(key=lambda r: r["hz"])
R["E3"] = dict(baseline=base, inputs=E3, stimulated=E3s, below_bar=sum(r["hz"] < ON for r in E3),
               confirmed=bool(all(r["hz"] >= ON for r in E3)))
log(f"E3 {R['E3']['below_bar']}/{len(E3)} single input lesions drop below the bar; strongest {E3[0]['type'] if E3 else '-'}")

# E4 single inhibitory brakes
E4 = [row(i, float(np.mean(rate(list(stim), DF["L"], S3, inject={i: 150.0})))) for i in inh]
E4.sort(key=lambda r: r["hz"])
R["E4"] = dict(rows=E4, veto=sum(r["hz"] <= OFF for r in E4), partial=sum(OFF < r["hz"] < ON for r in E4), n=len(E4))
log(f"E4 {R['E4']['veto']} veto, {R['E4']['partial']} partial of {len(E4)}")

R["seconds"] = round(time.time() - t0)
json.dump(R, open(os.path.join(out, f"{FLY}.json"), "w"), indent=1)
finish()

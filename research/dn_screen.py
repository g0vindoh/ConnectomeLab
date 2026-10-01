"""In-silico activation screen of descending neurons (pre-registration log, 1 Oct 2026, 'DN screen').
For one animal and weight scale: stimulate every neuron of one DN type at 150 Hz (300 ms, seeds 1-3, whole network)
and record every motor neuron; save the 8-pool motor profile per DN type. Unchanged simulator (Brain.run).

Usage: python research/dn_screen.py male 0.556287170773152          (full screen, resumable)
       python research/dn_screen.py BANC 1.0 --check                 (pipeline checks + random-neuron control only)
"""
import json, os, sys, time
import numpy as np
from guard import start, finish
out = start("dn_screen")
import instances

FLY, SCALE = sys.argv[1], float(sys.argv[2]); CHECK = "--check" in sys.argv
SEEDS = (1, 2, 3); KW = dict(depth=99, min_syn=1)
POOLS = ("FrontLeg", "MidLeg", "HindLeg", "Wing", "Neck", "Abdomen", "Haltere", "Proboscis")
brain = instances.screen_brain(FLY, SCALE); T = brain.types
sup = np.array([str(x) for x in T["superclass"]]); sub = np.array([str(x) for x in T["subclass"]])
cls = np.array([str(x) for x in T["class"]]); typ = np.array([str(x) for x in T["type"]])
if FLY == "male":
    is_dn = sup == "descending_neuron"; is_mn = np.isin(sup, ["vnc_motor", "cb_motor"])
    code = {"fl": "FrontLeg", "ml": "MidLeg", "hl": "HindLeg", "wm": "Wing", "nm": "Neck", "ad": "Abdomen", "hm": "Haltere", "pm": "Proboscis"}
    pool_of = np.array([code.get(s, "") for s in sub])
else:
    is_dn = sup == "descending"; is_mn = sup == "motor"
    def bp(s, c):
        if s == "front_leg_motor_neuron": return "FrontLeg"
        if s == "middle_leg_motor_neuron": return "MidLeg"
        if s == "hind_leg_motor_neuron": return "HindLeg"
        if s in ("wing_power_motor_neuron", "wing_steering_motor_neuron", "wing_tension_motor_neuron"): return "Wing"
        if s.startswith("neck_"): return "Neck"
        if c == "abdomen_motor_neuron": return "Abdomen"
        if s in ("haltere_power_neuron", "haltere_steering_neuron"): return "Haltere"
        if c == "proboscis_motor_neuron": return "Proboscis"
        return ""
    pool_of = np.array([bp(s, c) for s, c in zip(sub, cls)])
pool_of = np.where(is_mn, pool_of, "")
mn = np.flatnonzero(pool_of != ""); pools = {p: np.flatnonzero(pool_of == p) for p in POOLS}
print(f"{FLY} x{SCALE}: {len(mn)} motor neurons in pools " + ", ".join(f"{p} {len(v)}" for p, v in pools.items()), flush=True)


def profile(stim):
    """mean rate per pool (averaged over seeds) + mean rate per motor neuron"""
    acc = np.zeros(len(mn))
    for s in SEEDS:
        r = brain.run(list(map(int, stim)), record=list(map(int, mn)), seed=s, **KW)["rates"]
        acc += np.array([r[int(i)] for i in mn]); brain._run_cache.clear()
    acc /= len(SEEDS); loc = {int(i): k for k, i in enumerate(mn)}
    prof = {p: float(np.mean([acc[loc[int(i)]] for i in idx])) if len(idx) else 0.0 for p, idx in pools.items()}
    return prof, acc


def dn_neurons(name):
    if name.endswith("_*"): return np.flatnonzero(is_dn & np.char.startswith(typ.astype(str), name[:-1]))
    return np.flatnonzero(is_dn & (typ == name))


tag = f"{FLY}_x{SCALE:g}"
if CHECK:
    res = {}
    for name in ("DNp01", "MDN"):
        idx = dn_neurons(name); t0 = time.time(); prof, _ = profile(idx)
        res[name] = dict(n=len(idx), profile=prof, seconds=round(time.time() - t0))
        print(f"  {name} ({len(idx)} neurons): " + "  ".join(f"{p} {v:.1f}" for p, v in prof.items()) + f"   [{res[name]['seconds']}s]", flush=True)
    rng = np.random.default_rng(0); central = np.flatnonzero(np.isin(sup, ["cb_intrinsic", "central_brain_intrinsic"]))
    tot = []
    for d in range(20):
        prof, _ = profile(rng.choice(central, 2, replace=False)); tot.append(sum(prof.values()))
    res["random_central_pairs_total_motor_rate"] = tot
    ok = all(res[n]["profile"]["MidLeg"] > 0 and res[n]["profile"]["Wing"] > 0 for n in ("DNp01",)) and \
         sum(res["MDN"]["profile"][p] > 0 for p in ("FrontLeg", "MidLeg", "HindLeg")) >= 2
    res["pipeline_check_pass"] = bool(ok)
    print(f"  random central pairs: median total motor rate {np.median(tot):.2f}  | pipeline check {'PASS' if ok else 'FAIL'}", flush=True)
    json.dump(res, open(os.path.join(out, f"check_{tag}.json"), "w"), indent=1)
    finish(); sys.exit(0)

# full screen (resumable)
fn = os.path.join(out, f"screen_{tag}.json")
done = json.load(open(fn)) if os.path.exists(fn) else {}
names = sorted(set(typ[is_dn]) - {"nan", "None", ""}); t0 = time.time()
print(f"{len(names)} DN types; {len(done)} already done", flush=True)
for k, name in enumerate(names):
    if name in done: continue
    idx = dn_neurons(name); prof, acc = profile(idx)
    done[name] = dict(n=len(idx), profile=prof, active_mn=int((acc > 0).sum()),
                      top_mn={str(int(mn[i])): round(float(acc[i]), 2) for i in np.argsort(-acc)[:15] if acc[i] > 0})
    if k % 20 == 0 or k == len(names) - 1:
        json.dump(done, open(fn, "w")); print(f"  {k + 1}/{len(names)}  {time.time() - t0:.0f}s", flush=True)
json.dump(done, open(fn, "w")); print("screen done", flush=True)
finish()

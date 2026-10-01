"""Wiring-based DN screen (pre-registration log, 1 Oct 2026 amendment). For every descending-neuron type in MaleCNS and
BANC: influence on each motor pool through the connectome. A[i, j] = signed synapses i->j / total synapses onto j.
E = a + a.A (1 + 2 steps; primary), a only (direct; secondary), a + a.A + a.A.A (1-3 steps; secondary).
Pool score = mean E over the pool's motor neurons; profile = positive part. Output: results/dn_wiring/profiles_<fly>.json"""
import json, os
import numpy as np, scipy.sparse as sp
from guard import start, finish
out = start("dn_wiring")
import instances

POOLS = ("FrontLeg", "MidLeg", "HindLeg", "Wing", "Neck", "Abdomen", "Haltere", "Proboscis")


def pools_of(fly, T):
    sup = np.array([str(x) for x in T["superclass"]]); sub = np.array([str(x) for x in T["subclass"]]); cls = np.array([str(x) for x in T["class"]])
    if fly == "male":
        is_dn = sup == "descending_neuron"; is_mn = np.isin(sup, ["vnc_motor", "cb_motor"])
        code = {"fl": "FrontLeg", "ml": "MidLeg", "hl": "HindLeg", "wm": "Wing", "nm": "Neck", "ad": "Abdomen", "hm": "Haltere", "pm": "Proboscis"}
        pool = np.array([code.get(s, "") for s in sub])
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
        pool = np.array([bp(s, c) for s, c in zip(sub, cls)])
    return is_dn, np.where(is_mn, pool, "")


for fly in ("male", "BANC"):
    b = instances.screen_brain(fly, 1.0); T = b.types                      # raw synapse counts (scale 1)
    is_dn, pool = pools_of(fly, T); typ = np.array([str(x) for x in T["type"]])
    W = b.W.tocsc().astype(np.float64)
    tot = np.asarray(abs(W).sum(0)).ravel(); tot[tot == 0] = 1.0
    A = (W @ sp.diags(1.0 / tot)).tocsr()                                  # column-normalised input fractions
    pidx = {p: np.flatnonzero(pool == p) for p in POOLS}
    names = sorted(set(typ[is_dn]) - {"nan", "None", ""})
    res = {}
    for name in names:
        idx = np.flatnonzero(is_dn & (typ == name))
        a = np.asarray(A[idx].sum(0)).ravel(); a2 = A.T.dot(a); a3 = A.T.dot(a2)  # a.A as A^T a (row vector times matrix)
        prof = {}
        for label, E in (("e12", a + a2), ("e1", a), ("e123", a + a2 + a3)):
            prof[label] = {p: float(E[i].mean()) if len(i) else 0.0 for p, i in pidx.items()}
        res[name] = dict(n=len(idx), **prof)
    json.dump(dict(pools={p: len(i) for p, i in pidx.items()}, types=res), open(os.path.join(out, f"profiles_{fly}.json"), "w"))
    print(f"{fly}: {len(names)} DN types, motor pools " + ", ".join(f"{p} {len(i)}" for p, i in pidx.items()), flush=True)
    del b, W, A
finish()

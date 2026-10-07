"""Escape side check (pre-registration log, 7 Oct 2026): net synapses from each eye's LC4+LPLC2 onto each DNp01, and
DNp01 <-> DNp01, in FlyWire, BANC and MaleCNS (unscaled counts, read-only). Output: results/escape_circuit/sides.json"""
import json, os
import numpy as np
from guard import start, finish
out = start("escape_circuit")
import instances
R = {}
for fly in ("FlyWire", "BANC", "male"):
    b = instances.screen_brain(fly, scale=1.0 if fly != "FlyWire" else None)
    df = {s: [int(i) for i in b.by_type(types=["DNp01"], side=s)] for s in "LR"}
    eye = {s: [int(i) for i in b.by_type(types=["LC4", "LPLC2"], side=s)] for s in "LR"}
    W = b.W; syn = lambda a, c: float(W[a][:, c].sum())
    R[fly] = {f"{e}eye->DNp01_{d}": syn(eye[e], df[d]) for e in "LR" for d in "LR"}
    R[fly].update({"DNp01_L->DNp01_R": syn(df["L"], df["R"]), "DNp01_R->DNp01_L": syn(df["R"], df["L"])})
    top = {}
    for d in "LR":                                         # strongest shared inputs: neurons onto BOTH giant fibres
        a, c = np.asarray(W[:, df["L"]].sum(1)).ravel(), np.asarray(W[:, df["R"]].sum(1)).ravel()
        both = np.flatnonzero((a >= 5) & (c >= 5))
    R[fly]["shared_inputs_n"] = int(len(both))
    R[fly]["shared_inputs_top"] = [(b.type_of(i), float(a[i]), float(c[i])) for i in both[np.argsort(-(a[both] + c[both]))][:8]]
    print(fly, json.dumps(R[fly]), flush=True); del b
json.dump(R, open(os.path.join(out, "sides.json"), "w"), indent=1)
finish()

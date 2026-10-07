"""Figure for the escape experiments: E1 dose-response, E2 LC4 vs LPLC2, E3 single-input lesions (FlyWire and male).
Output: research/results/figures/escape_circuit.png"""
import json, os
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
R = {f: json.load(open(os.path.join(D, "escape_circuit", f"{f}.json"))) for f in ("FlyWire", "male")}
C = {"FlyWire": "#1f77b4", "male": "#d62728"}
fig, ax = plt.subplots(1, 3, figsize=(12, 3.6))
for f, r in R.items():
    e = r["E1"]["rows"]; ax[0].plot([x["f"] * 100 for x in e], [x["median"] for x in e], "o-", c=C[f], label=f)
ax[0].axhline(80, ls="--", c="grey", lw=1); ax[0].set(xlabel="looming detectors driven (%)", ylabel="giant fibre DNp01 (Hz)", title="A  Dose-response"); ax[0].legend(frameon=False)
w = 0.38
for k, (f, r) in enumerate(R.items()):
    v = [np.mean(r["E2"][x]) for x in ("LC4", "LPLC2", "both")]
    ax[1].bar(np.arange(3) + (k - .5) * w, v, w, color=C[f], label=f)
ax[1].axhline(80, ls="--", c="grey", lw=1); ax[1].set_xticks(range(3), ["LC4 only", "LPLC2 only", "both"]); ax[1].set(ylabel="DNp01 (Hz)", title="B  Both detector types contribute")
for f, r in R.items():
    d = sorted([x["drop_pct"] for x in r["E3"]["inputs"]], reverse=True); ax[2].plot(range(1, len(d) + 1), d, "o-", c=C[f], ms=3, label=f)
ax[2].set(xlabel="input neuron (ranked)", ylabel="drop when silenced (%)", title="C  No single input is essential")
for a in ax: a.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); os.makedirs(os.path.join(D, "figures"), exist_ok=True)
fig.savefig(os.path.join(D, "figures", "escape_circuit.png"), dpi=200); print("saved")

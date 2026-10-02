"""Holm correction over the confirmatory tests that have a p-value (pre-registration log, 3 Oct 2026).
Reads every p from the committed result files; B1 is included once results/baseline/summary.json exists.
Output: research/results/audit/holm.json
"""
import json, os
from guard import start, finish
out = start("audit"); R = os.path.dirname(out)
L = lambda *p: json.load(open(os.path.join(R, *p)))
h1 = L("h1", "h1_screen.json")["report"]["primary"]; dv = L("dn_wiring", "dn_validation.json")
tests = {
    "H1 R1 vs attack cost": h1["R1 vs cost"]["p_one_sided"],
    "H1 R2 vs lesion cost": h1["R2 vs lesion"]["p_one_sided"],
    "H3 repair > attack": L("h3", "h3_screen.json")["primary"]["p_one_sided"],
    "H5 overlap": L("h5", "h5_screen.json")["primary"]["p_one_sided"],
    "Scaling: BANC x1 vs FlyWire": L("sweep", "sweep_summary.json")["fisher_BANC1.0_vs_FlyWire"]["p"],
    "DN V1 male": dv["V1_e12_male"]["p"],
    "DN V1 BANC": dv["V1_e12_BANC"]["p"],
    "DN V2 (10,000 permutations)": L("dn_wiring", "dn_v2_10k.json")["p"],
}
if os.path.exists(os.path.join(R, "baseline", "summary.json")):
    tests["B1 red team smaller than wiring baseline"] = L("baseline", "summary.json")["p_one_sided"]
order = sorted(tests, key=tests.get); m = len(order); adj, run = {}, 0.0
for k, t in enumerate(order):
    run = max(run, min(1.0, (m - k) * tests[t])); adj[t] = run
rep = {t: dict(p=tests[t], p_holm=adj[t], significant_holm=adj[t] < 0.05) for t in order}
json.dump(dict(family_size=m, tests=rep), open(os.path.join(out, "holm.json"), "w"), indent=1)
for t in order: print(f"{t:42s} p = {tests[t]:.2g}   Holm p = {adj[t]:.2g}   {'significant' if adj[t] < 0.05 else 'n.s.'}")
finish()

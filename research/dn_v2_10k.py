"""V2 (male vs BANC motor-profile agreement) re-run with the pre-registered 10,000 permutations (pre-registration log,
3 Oct 2026; the first run used 2,000). Same profiles, same pairs and statistic as dn_validate.py, vectorised:
Spearman rho = Pearson correlation of average ranks. Parity: the observed statistic must equal dn_validation.json's.

Output: research/results/dn_wiring/dn_v2_10k.json
"""
import json, os
import numpy as np
from scipy.stats import rankdata
from guard import start, finish
out = start("dn_wiring")
POOLS = ("FrontLeg", "MidLeg", "HindLeg", "Wing", "Neck", "Abdomen", "Haltere", "Proboscis")
P = {f: json.load(open(os.path.join(out, f"profiles_{f}.json")))["types"] for f in ("male", "BANC")}
common = sorted(set(P["male"]) & set(P["BANC"]))
pairs = [(np.clip([P["male"][n]["e12"][p] for p in POOLS], 0, None), np.clip([P["BANC"][n]["e12"][p] for p in POOLS], 0, None)) for n in common]
pairs = [(a, b) for a, b in pairs if a.sum() > 0 and b.sum() > 0 and np.ptp(a) > 0 and np.ptp(b) > 0]


def z(m):
    r = np.apply_along_axis(rankdata, 1, m); r = r - r.mean(1, keepdims=True)
    return r / np.sqrt((r ** 2).sum(1, keepdims=True))


Ma, Mb = z(np.array([a for a, _ in pairs])), z(np.array([b for _, b in pairs]))
obs = float(np.mean((Ma * Mb).sum(1)))
old = json.load(open(os.path.join(out, "dn_validation.json")))["V2"]
assert abs(obs - old["mean_rho"]) < 1e-9, (obs, old["mean_rho"])
N = 10000; rng = np.random.default_rng(0)
nul = np.array([np.mean((Ma * Mb[rng.permutation(len(Mb))]).sum(1)) for _ in range(N)])
p = float((np.sum(nul >= obs) + 1) / (N + 1))
rep = dict(types=len(pairs), mean_rho=obs, null_mean=float(nul.mean()), null_max=float(nul.max()), p=p, permutations=N,
           confirmed=bool(p < 0.05), parity_with_2000_run=True)
json.dump(rep, open(os.path.join(out, "dn_v2_10k.json"), "w"), indent=1)
print(f"[V2, 10,000 permutations] {len(pairs)} types: mean rho {obs:.4f} vs {nul.mean():.4f} (max of null {nul.max():.4f}), p = {p:.5f}", flush=True)
finish()

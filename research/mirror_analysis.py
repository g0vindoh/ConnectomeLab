"""Mirror replication (pre-registration log, 3 Oct 2026): the screen's attack set on the other side of the brain
("x_" fly-runs, results/mirror/). Tests, each with the same rule as the original:
  RH3  repair larger than attack in >= 75 % of non-tied runs, one-sided sign test p < 0.05;
  RH1  R1 vs attack cost: mean of per-fly Spearman rho >= 0.6 and within-fly permutation p < 0.05 (10,000); R2 reported;
  RH5  same fly, left vs right attack of the same pathway: mean Jaccard of attack cell types vs types drawn from within
       two steps upstream of each side's readout (10,000 draws), one-sided p < 0.05.
Descriptive: inclusion and break rates and median attack size per fly, left vs right (Fisher's exact test, two-sided).
Output: research/results/mirror/summary.json
"""
import json, os, glob
import numpy as np
from scipy.stats import spearmanr, binomtest, fisher_exact
from guard import start, finish
out = start("mirror"); R = os.path.dirname(out)
import instances
FLIES = ("FlyWire", "BANC", "male"); NONE = 10 ** 3; J = lambda p: json.load(open(p))
X = {n: J(os.path.join(out, f"{n}_block.json")) for n, *_ in instances.mirror_jobs() if os.path.exists(os.path.join(out, f"{n}_block.json"))}
S = {n: J(os.path.join(R, "instances", f"{n}_block.json")) for n, *_ in instances.screen_jobs()}
inc = {n: r for n, r in X.items() if r.get("included", True)}
rep = dict(fly_runs=len(X), included=len(inc))

# ---- descriptive, left vs right
desc = {}
for f in FLIES:
    xs = [r for n, r in inc.items() if n.endswith("_" + f)]; ss = [r for n, r in S.items() if n.endswith("_" + f)]
    bx, bs = sum(bool(r.get("attack")) for r in xs), sum(bool(r.get("attack")) for r in ss)
    desc[f] = dict(right_included=len(xs), right_broken=bx, left_runs=len(ss), left_broken=bs,
                   fisher_p=float(fisher_exact([[bx, len(xs) - bx], [bs, len(ss) - bs]])[1]) if xs else None,
                   right_median_size=float(np.median([r["attack"]["size"] for r in xs if r.get("attack")])) if bx else None,
                   left_median_size=float(np.median([r["attack"]["size"] for r in ss if r.get("attack")])) if bs else None)
rep["per_fly"] = desc

# ---- RH3
d = [r["repair"]["size"] - r["attack"]["size"] for r in inc.values() if r.get("attack") and isinstance(r.get("repair"), dict)]
up, dn = sum(x > 0 for x in d), sum(x < 0 for x in d)
p3 = binomtest(up, up + dn, 0.5, alternative="greater").pvalue if up + dn else 1.0
rep["RH3"] = dict(n=len(d), repair_larger=up, smaller=dn, ties=len(d) - up - dn, share=up / (up + dn) if up + dn else None,
                  p_one_sided=float(p3), replicated=bool(up + dn and up / (up + dn) >= 0.75 and p3 < 0.05))

# ---- RH1 (R1/R2 from results/h1/wiring_screen_<fly>.json, computed by h1_wiring.py --mirror)
rows = []
for f in FLIES:
    W = J(os.path.join(R, "h1", f"wiring_screen_{f}.json"))
    for n, r in inc.items():
        if not n.endswith("_" + f) or n not in W: continue
        a = r.get("attack"); les = [x["size"] for x in r.get("attacks_found", []) if x["strategy"] == "attacker-greedy"]
        rows.append(dict(fly=f, name=n, R1=W[n]["R1_strong_drivers"], R2=W[n]["R2_vertex_cut"], cost=a["size"] if a else NONE,
                         lesion=min(les) if les else NONE))


def rho(rs, x, y): return spearmanr([r[x] for r in rs], [r[y] for r in rs])[0] if len(rs) > 2 else float("nan")


def pooled(x, y, n_perm=10000, rng=np.random.default_rng(0)):
    groups = [[r for r in rows if r["fly"] == f] for f in FLIES]
    obs = np.nanmean([rho(g, x, y) for g in groups]); hit = 0
    for _ in range(n_perm):
        sh = [[dict(r, **{y: v}) for r, v in zip(g, rng.permutation([r[y] for r in g]))] for g in groups]
        hit += np.nanmean([rho(g, x, y) for g in sh]) >= obs
    return float(obs), (hit + 1) / (n_perm + 1)


if rows:
    r1, p1 = pooled("R1", "cost"); r2, p2 = pooled("R2", "lesion")
    rep["RH1"] = dict(n=len(rows), R1_per_fly={f: float(rho([r for r in rows if r["fly"] == f], "R1", "cost")) for f in FLIES},
                      R1_pooled=r1, R1_p=float(p1), R1_replicated=bool(r1 >= 0.6 and p1 < 0.05),
                      R2_per_fly={f: float(rho([r for r in rows if r["fly"] == f], "R2", "lesion")) for f in FLIES}, R2_pooled=r2, R2_p=float(p2))

# ---- RH5 left vs right in the same fly (same procedure as h5_screen.py, pairs = sides instead of flies)
from behaviours import Behaviour
BAD = {"nan", "None", ""}; rng = np.random.default_rng(0); N = 10000; pairs = []
for f in FLIES:
    b = instances.screen_brain(f); instances.register_screen(b, f); instances.register_mirror(b, f); names = instances.screen_names(b, f)
    A = (abs(b.W / getattr(b, "scale", 1.0)) >= 5).astype(np.int8).tocsc()

    def types(iv):
        idx = {int(i) for i in iv.get("lesion", [])}
        for k in ("inject", "weaken", "bias"): idx |= {int(i) for i in iv.get(k, {})}
        return {names[i] for i in idx} - BAD

    def pool(name):
        bb = Behaviour(b, name); one = set(np.unique(A[:, bb.readouts].indices).tolist())
        two = set(np.unique(A[:, sorted(one)].indices).tolist()) if one else set()
        return sorted({names[i] for i in (one | two) - set(bb.readouts)} - BAD)

    for k in range(35):
        sn, xn = f"s_{k:02d}_{f}", f"x_{k:02d}_{f}"
        if sn not in S or xn not in inc or not S[sn].get("attack") or not inc[xn].get("attack"): continue
        tl, tr = types(S[sn]["attack"]["intervention"]), types(inc[xn]["attack"]["intervention"])
        if not tl or not tr: continue
        pairs.append(dict(fly=f, group=k, left=sorted(tl), right=sorted(tr), shared=sorted(tl & tr), jaccard=len(tl & tr) / len(tl | tr),
                          pools=(pool(sn), pool(xn)), size_left=S[sn]["attack"]["size"], size_right=inc[xn]["attack"]["size"]))
if pairs:
    null = np.zeros(N)
    for p in pairs:
        P1, P2 = p["pools"]; n1, n2 = len(p["left"]), len(p["right"])
        for t in range(N):
            a = set(rng.choice(P1, min(n1, len(P1)), replace=False)); c = set(rng.choice(P2, min(n2, len(P2)), replace=False))
            null[t] += len(a & c) / len(a | c)
    null /= len(pairs); obs = float(np.mean([p["jaccard"] for p in pairs])); pv = float((np.sum(null >= obs) + 1) / (N + 1))
    sl, sr = [p["size_left"] for p in pairs], [p["size_right"] for p in pairs]
    rep["RH5"] = dict(pairs=len(pairs), mean_jaccard=obs, null_mean=float(null.mean()), p_one_sided=pv, replicated=bool(pv < 0.05),
                      pairs_with_any_shared=sum(bool(p["shared"]) for p in pairs),
                      size_left_right_spearman_exploratory=float(spearmanr(sl, sr)[0]) if len(pairs) > 2 else None,
                      rows=[{k: v for k, v in p.items() if k != "pools"} for p in pairs])
json.dump(rep, open(os.path.join(out, "summary.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in rep.items() if k != "RH5"}, indent=1))
if "RH5" in rep: print("RH5", {k: v for k, v in rep["RH5"].items() if k != "rows"})
finish()

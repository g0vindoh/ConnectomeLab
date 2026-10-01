"""DN screen tests (pre-registration log, 1 Oct 2026 + amendment). V1: published phenotypes vs wiring profiles (mean share
in expected pools vs 10,000 label shuffles; top-1 accuracy). V2: male vs BANC profile agreement vs random re-pairing.
V3: predictions for DN types without a published phenotype. Primary profile 'e12'; secondary 'e1', 'e123'."""
import json, os
import numpy as np
from scipy.stats import spearmanr
from guard import start, finish
out = start("dn_wiring")
POOLS = ("FrontLeg", "MidLeg", "HindLeg", "Wing", "Neck", "Abdomen", "Haltere", "Proboscis")
EXP = {"anterior": {"FrontLeg"}, "locomotion": {"FrontLeg", "MidLeg", "HindLeg"}, "wing": {"Wing"}, "takeoff": {"MidLeg", "Wing"},
       "abdomen": {"Abdomen"}, "abdomen_grooming": {"HindLeg", "Abdomen"}}
GT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dn_ground_truth.json")))["entries"]
P = {f: json.load(open(os.path.join(out, f"profiles_{f}.json")))["types"] for f in ("male", "BANC")}
N = 10000; rng = np.random.default_rng(0)


def prof(fly, matches, key):
    tot = np.zeros(len(POOLS)); found = False
    for m in matches:
        names = [n for n in P[fly] if (n.startswith(m[:-1]) if m.endswith("_*") else n == m)]
        for n in names: tot += np.array([P[fly][n][key][p] for p in POOLS]); found = True
    return np.clip(tot, 0, None) if found else None


def share(v, cats):
    exp = set().union(*[EXP[c] for c in cats]); s = v.sum()
    return float(sum(v[POOLS.index(p)] for p in exp) / s) if s > 0 else 0.0


def top1(v, cats):
    if v.sum() <= 0: return False
    m = v.mean(); score = {c: np.mean([v[POOLS.index(p)] for p in EXP[c]]) / m for c in EXP}
    return max(score, key=score.get) in cats


rep = {}
for key in ("e12", "e1", "e123"):
    for fly in ("male", "BANC"):
        rows = [(g["dn"], prof(fly, g["match"], key), g["category"]) for g in GT if g.get("only", fly) == fly]
        rows = [r for r in rows if r[1] is not None]
        vs = [r[1] for r in rows]; cs = [r[2] for r in rows]
        obs = float(np.mean([share(v, c) for v, c in zip(vs, cs)])); acc = float(np.mean([top1(v, c) for v, c in zip(vs, cs)]))
        nul_s, nul_a = np.zeros(N), np.zeros(N)
        for t in range(N):
            perm = rng.permutation(len(cs))
            nul_s[t] = np.mean([share(v, cs[j]) for v, j in zip(vs, perm)]); nul_a[t] = np.mean([top1(v, cs[j]) for v, j in zip(vs, perm)])
        p_s = float((np.sum(nul_s >= obs) + 1) / (N + 1)); p_a = float((np.sum(nul_a >= acc) + 1) / (N + 1))
        rep[f"V1_{key}_{fly}"] = dict(n=len(rows), mean_share=obs, null_mean=float(nul_s.mean()), p=p_s, top1=acc, top1_null=float(nul_a.mean()), p_top1=p_a,
                                      confirmed=bool(p_s < 0.05),
                                      per_dn={d: dict(share=round(share(v, c), 3), top1=bool(top1(v, c)), category=c, profile=dict(zip(POOLS, np.round(v, 5).tolist())))
                                              for d, v, c in rows})
        print(f"[V1 {key} {fly}] n={len(rows)}  mean share {obs:.3f} vs shuffled {nul_s.mean():.3f}, p = {p_s:.4f}  | top-1 {acc:.2f} vs {nul_a.mean():.2f}, p = {p_a:.4f}"
              + ("  CONFIRMED" if key == "e12" and p_s < 0.05 else ""), flush=True)

# V2 replication across animals (primary profile)
common = sorted(set(P["male"]) & set(P["BANC"]))
pairs = [(np.clip([P["male"][n]["e12"][p] for p in POOLS], 0, None), np.clip([P["BANC"][n]["e12"][p] for p in POOLS], 0, None)) for n in common]
pairs = [(a, b) for a, b in pairs if a.sum() > 0 and b.sum() > 0 and np.ptp(a) > 0 and np.ptp(b) > 0]
obs = float(np.mean([spearmanr(a, b)[0] for a, b in pairs])); B = [b for _, b in pairs]
nul = np.array([np.mean([spearmanr(a, B[j])[0] for (a, _), j in zip(pairs, rng.permutation(len(B)))]) for _ in range(2000)])
p2 = float((np.sum(nul >= obs) + 1) / (len(nul) + 1))
rep["V2"] = dict(types=len(pairs), mean_rho=obs, null_mean=float(nul.mean()), p=p2, confirmed=bool(p2 < 0.05), permutations=len(nul))
print(f"[V2] {len(pairs)} DN types in both animals: mean Spearman {obs:.3f} vs random pairing {nul.mean():.3f}, p = {p2:.4f}", flush=True)


# V3 predictions
def label(v):
    s = v.sum()
    if s <= 0: return None
    f = v / s; legs = f[0] + f[1] + f[2]
    if legs >= 0.6 and min(f[0], f[1], f[2]) >= 0.15: return "locomotion-like (all legs)"
    i = int(np.argmax(f)); return POOLS[i] if f[i] >= 0.6 else None


gt_names = {m for g in GT for m in g["match"]}
pred = []
for n in common:
    if n in gt_names or any(m.endswith("_*") and n.startswith(m[:-1]) for m in gt_names): continue
    lm = label(np.clip([P["male"][n]["e12"][p] for p in POOLS], 0, None)); lb = label(np.clip([P["BANC"][n]["e12"][p] for p in POOLS], 0, None))
    if lm and lm == lb: pred.append(dict(dn=n, predicted=lm))
rep["V3"] = pred
print(f"[V3] {len(pred)} predictions (same specific profile in both animals): " + ", ".join(f"{p['dn']}->{p['predicted']}" for p in pred[:40]), flush=True)
json.dump(rep, open(os.path.join(out, "dn_validation.json"), "w"), indent=1)
finish()

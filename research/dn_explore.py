"""Exploratory follow-ups to the DN screen (pre-registration log, 1 Oct 2026): E1 identification, E2 unsigned influence,
E3 anterior -> FrontLeg + Neck. Output: results/dn_wiring/dn_explore.json"""
import json, os
import numpy as np, scipy.sparse as sp
from scipy.stats import spearmanr, rankdata
from guard import start, finish
out = start("dn_wiring")
import instances
OUT = out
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


EXP = {"anterior": {"FrontLeg"}, "locomotion": {"FrontLeg", "MidLeg", "HindLeg"}, "wing": {"Wing"}, "takeoff": {"MidLeg", "Wing"},
       "abdomen": {"Abdomen"}, "abdomen_grooming": {"HindLeg", "Abdomen"}}
GT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dn_ground_truth.json")))["entries"]
P = {f: json.load(open(os.path.join(OUT, f"profiles_{f}.json")))["types"] for f in ("male", "BANC")}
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



class _V: pass
V = _V(); V.P, V.GT, V.EXP, V.prof, V.share = P, GT, EXP, prof, share
rng = np.random.default_rng(0); rep = {}

# E1: identification across animals
P = V.P; common = sorted(set(P["male"]) & set(P["BANC"]))
prof = lambda f, n: np.clip([P[f][n]["e12"][p] for p in POOLS], 0, None)
bn = [n for n in sorted(P["BANC"]) if prof("BANC", n).sum() > 0 and np.ptp(prof("BANC", n)) > 0]
BM = np.array([rankdata(prof("BANC", n)) for n in bn])
ranks = []
for n in common:
    m = prof("male", n)
    if m.sum() <= 0 or np.ptp(m) == 0 or n not in bn: continue
    r = rankdata(m); sims = np.array([np.corrcoef(r, b)[0, 1] for b in BM])
    ranks.append(int(1 + np.sum(sims > sims[bn.index(n)])))
ranks = np.array(ranks)
rep["E1"] = dict(types=len(ranks), candidates=len(bn), top1=float(np.mean(ranks == 1)), top5=float(np.mean(ranks <= 5)), top10=float(np.mean(ranks <= 10)),
                 median_rank=float(np.median(ranks)), chance_top1=1 / len(bn), chance_top5=5 / len(bn))
print(f"[E1] {len(ranks)} types, {len(bn)} candidates: top-1 {rep['E1']['top1']:.3f} (chance {1/len(bn):.4f}), top-5 {rep['E1']['top5']:.3f} (chance {5/len(bn):.3f}), median rank {np.median(ranks):.0f}", flush=True)

# E3: anterior -> FrontLeg + Neck, same V1 machinery
V.EXP["anterior"] = {"FrontLeg", "Neck"}
for fly in ("male", "BANC"):
    rows = [(g["dn"], V.prof(fly, g["match"], "e12"), g["category"]) for g in V.GT if g.get("only", fly) == fly]
    rows = [r for r in rows if r[1] is not None]; vs = [r[1] for r in rows]; cs = [r[2] for r in rows]
    obs = np.mean([V.share(v, c) for v, c in zip(vs, cs)])
    nul = np.array([np.mean([V.share(v, cs[j]) for v, j in zip(vs, rng.permutation(len(cs)))]) for _ in range(10000)])
    rep[f"E3_{fly}"] = dict(mean_share=float(obs), null=float(nul.mean()), p=float((np.sum(nul >= obs) + 1) / 10001))
    print(f"[E3 {fly}] anterior->FrontLeg+Neck: share {obs:.3f} vs {nul.mean():.3f}, p = {rep[f'E3_{fly}']['p']:.4f}", flush=True)
V.EXP["anterior"] = {"FrontLeg"}

# E2: unsigned influence
for fly in ("male", "BANC"):
    b = instances.screen_brain(fly, 1.0); T = b.types; is_dn, pool = pools_of(fly, T); typ = np.array([str(x) for x in T["type"]])
    W = abs(b.W.tocsc().astype(np.float64)); tot = np.asarray(W.sum(0)).ravel(); tot[tot == 0] = 1; A = (W @ sp.diags(1 / tot)).tocsr()
    pidx = {p: np.flatnonzero(pool == p) for p in POOLS}; rows = []
    for g in V.GT:
        if g.get("only", fly) != fly: continue
        idx = np.flatnonzero(is_dn & np.array([any((t.startswith(m[:-1]) if m.endswith("_*") else t == m) for m in g["match"]) for t in typ]))
        if not len(idx): continue
        a = np.asarray(A[idx].sum(0)).ravel(); E = a + A.T.dot(a)
        rows.append((g["dn"], np.array([E[pidx[p]].mean() for p in POOLS]), g["category"]))
    vs = [r[1] for r in rows]; cs = [r[2] for r in rows]; obs = np.mean([V.share(v, c) for v, c in zip(vs, cs)])
    nul = np.array([np.mean([V.share(v, cs[j]) for v, j in zip(vs, rng.permutation(len(cs)))]) for _ in range(10000)])
    rep[f"E2_{fly}"] = dict(mean_share=float(obs), null=float(nul.mean()), p=float((np.sum(nul >= obs) + 1) / 10001))
    print(f"[E2 {fly}] unsigned: share {obs:.3f} vs {nul.mean():.3f}, p = {rep[f'E2_{fly}']['p']:.4f}", flush=True)
    del b, W, A
json.dump(rep, open(os.path.join(out, "dn_explore.json"), "w"), indent=1)
finish()

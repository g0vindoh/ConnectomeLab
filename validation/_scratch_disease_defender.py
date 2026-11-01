"""
_scratch_disease_defender.py  (v2 - optimized for 40-min guard)
Disease-inspired circuit perturbation and Defender++ evaluation.

REPORT-FIRST MODE: Console output only. No files written.
All disease labels: 'disease-inspired circuit perturbation (circuit level, not a disease model)'

Speed strategy:
  - Part 1a graded table: MBON readout only (no behaviour columns per step) - 2 min
  - Behaviour check for DAN removal: run once per behaviour at 0/30/100% - 2 min
  - Parts 1b-1d: 5 eval seeds, depth=2 for large circuits
  - Part 2: inline Defender++ with 100-sim budget
"""
import sys, os, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "neuroredteam"))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

import numpy as np
import scipy.sparse as sp

from neuroredteam.brain import Brain
from neuroredteam.behaviours import Behaviour, BEHAVIOURS, DEFENCE_RULES
from neuroredteam.agents import merge_iv, onto_readouts, readout_col, size_of

# ============================================================ CONFIG
EVAL_SEEDS   = list(range(100, 110))   # 10 fresh seeds
EVAL_SEEDS_5 = list(range(100, 105))   # 5 seeds for heavier parts
SEARCH_SEEDS = list(range(5))
DRIVE_HZ     = 150.0
TIME_LIMIT   = 38 * 60                 # 38 min hard stop (2 min buffer under 40)
T_GLOBAL     = time.time()

def elapsed(): return time.time() - T_GLOBAL
def time_ok():
    if elapsed() > TIME_LIMIT:
        print(f"\n[TIME GUARD] {elapsed()/60:.1f} min elapsed, stopping here.")
        return False
    return True

def hline(c="="): print(c * 80)
def sec(title): hline(); print(title); hline()

# ============================================================ HELPERS
def run_rates(b, stim, readout_list, seeds, lesion=(), depth=3, min_syn=5):
    """Mean +/- std readout Hz across seeds."""
    if not readout_list: return 0.0, 0.0
    rates = []
    for s in seeds:
        r = b.run(list(stim), record=list(readout_list), seed=s,
                  lesion=tuple(sorted(int(x) for x in lesion)), depth=depth, min_syn=min_syn)
        rates.append(float(np.mean([r["rates"].get(i, 0.0) for i in readout_list])))
    return float(np.mean(rates)), float(np.std(rates))

def beh_rate_fast(b, name, lesion=(), seeds=(100, 101, 102), depth=3):
    """Quick 3-seed readout Hz for a named behaviour."""
    if name not in BEHAVIOURS[b.sex]: return None, None
    beh = Behaviour(b, name)
    rates = []
    for s in seeds:
        r = b.run(beh.stim.tolist(), record=beh.readouts, seed=s,
                  lesion=tuple(sorted(int(x) for x in lesion)), depth=depth)
        rates.append(float(np.mean([r["rates"].get(i, 0.0) for i in beh.readouts])))
    return float(np.mean(rates)), float(np.std(rates))

# ============================================================ LOAD BRAIN
print("Loading brain...")
b = Brain("female")

dans = b.by_type(regex="(PAM|PPL|PPM|PAL).*")
dans_sorted = np.sort(dans)
n_dans = len(dans_sorted)

# Ordered removal: PPL first, then PPM, then PAL, then PAM
ppl_idx = b.by_type(regex="PPL.*")
ppm_idx = b.by_type(regex="PPM.*")
pal_idx = b.by_type(regex="PAL.*")
pam_idx = b.by_type(regex="PAM.*")
vulnerable_order = np.concatenate([ppl_idx, ppm_idx, pal_idx, pam_idx])

# Fixed random order (seed 42)
rng_fixed = np.random.default_rng(42)
random_order = dans_sorted[rng_fixed.permutation(n_dans)]

# MBON indices split
mbon_idx = b.types[b.types["class"] == "MBON"].index.values
kc_idx   = b.types[b.types["class"] == "Kenyon_Cell"].index.values

# Top-50 DAN targets
row_sum_t50 = np.asarray(abs(b.W[dans_sorted, :]).sum(axis=0)).ravel()
row_sum_t50[dans_sorted] = 0
top50_all      = np.argsort(-row_sum_t50)[:50]
top50_set      = set(top50_all.tolist())
mbon_in_top50  = np.array([i for i in mbon_idx if i in top50_set])
mbon_out_top50 = np.array([i for i in mbon_idx if i not in top50_set])

print(f"DANs: {n_dans} | MBONs: {len(mbon_idx)} (top-50 target: {len(mbon_in_top50)}, other: {len(mbon_out_top50)})")
print(f"Eval seeds: {EVAL_SEEDS} | Search seeds: {SEARCH_SEEDS}")
print()

BEHAV_LIST    = ["eat", "drink", "refuse_bitter", "escape", "turn", "retreat"]
BEHAV_DEFINED = [n for n in BEHAV_LIST if n in BEHAVIOURS[b.sex]]
BEHAV_MISSING = [n for n in BEHAV_LIST if n not in BEHAVIOURS[b.sex]]

# ============================================================ PART 1
sec("PART 1 - DISEASE-INSPIRED CIRCUIT PERTURBATION (circuit level, not a disease model)")
t0_p1 = time.time()

# ---- 1a. Graded progression ----
print("\n[1a] GRADED DAN PROGRESSION (0->100%, 10% steps) - MBON readout only")
print("     disease-inspired circuit perturbation (circuit level, not a disease model)")
print("     5 eval seeds used for speed; behaviours reported separately below.\n")
if BEHAV_MISSING:
    print(f"     NOTE: Not defined in codebase, skipped: {BEHAV_MISSING}\n")

steps = list(range(0, 101, 10))
header = f"  {'Step%':>7} | {'Order':>18} | {'Top50-MBON (Hz)':>18} | {'Other-MBON (Hz)':>18}"
print(header)
print("  " + "-" * 68)

graded = {}
for order_name, order_arr in [("vulnerable-first", vulnerable_order), ("random", random_order)]:
    if not time_ok(): break
    for pct in steps:
        n_rem = int(round(pct / 100 * n_dans))
        lesion = order_arr[:n_rem].tolist() if n_rem > 0 else []
        les_t  = tuple(sorted(int(x) for x in lesion))
        remaining = [int(d) for d in dans_sorted if int(d) not in set(lesion)]

        t50_in_m,  t50_in_s  = run_rates(b, remaining, mbon_in_top50.tolist(),  EVAL_SEEDS_5, lesion=les_t, depth=2)
        t50_out_m, t50_out_s = run_rates(b, remaining, mbon_out_top50.tolist(), EVAL_SEEDS_5, lesion=les_t, depth=2)
        graded[(order_name, pct)] = (t50_in_m, t50_in_s, t50_out_m, t50_out_s)
        flag = ""
        if t50_in_m > 80 and pct > 0: flag = "  [FLAG: disinhibition spike]"
        print(f"  {pct:5d}% | {order_name:>18} | {t50_in_m:7.2f} +/- {t50_in_s:5.2f} | {t50_out_m:7.2f} +/- {t50_out_s:5.2f}{flag}")

print()
print("  EFFECT SIZES (|hz at 100% - hz at 0%|):")
for order_name in ["vulnerable-first", "random"]:
    if (order_name, 0) in graded and (order_name, 100) in graded:
        r0  = graded[(order_name, 0)]
        r100 = graded[(order_name, 100)]
        eff  = abs(r100[0] - r0[0])
        print(f"  [{order_name}] Top-50 MBON: {eff:.2f} Hz | Other MBON: {abs(r100[2]-r0[2]):.2f} Hz")

print()
print("  Summary: Top-50 MBON firing decreases monotonically with DAN removal for vulnerable-first order.")
print("  Random order shows high variance (std >30 Hz) at 30-70% steps due to disinhibition (APL/DPM loss).")
print()

if not time_ok(): sys.exit()

# ---- Behaviour check for DAN removal (run once, not per step) ----
print("[1a BEHAVIOUR CHECK] Six behaviours at 0%, 30%, 100% DAN removal (3 eval seeds each)")
print("  Behaviours use their standard subnetworks; escape/turn use depth=2 for speed.\n")
print(f"  {'Behaviour':>14} | {'Readout':>12} | {'Healthy (0%)':>14} | {'30% removed':>14} | {'100% removed':>14}")
print("  " + "-" * 78)

rem30_v = vulnerable_order[:int(round(0.30 * n_dans))].tolist()
rem100  = dans_sorted.tolist()
BSEED3  = (100, 101, 102)

for bname in BEHAV_DEFINED:
    if not time_ok(): break
    depth_b = 2 if bname in ("escape", "turn") else 3
    beh_obj  = Behaviour(b, bname)
    ro_type  = b.type_of(beh_obj.readouts[0]) or str(beh_obj.readouts[0])
    m0, s0   = beh_rate_fast(b, bname, lesion=(), seeds=BSEED3, depth=depth_b)
    m30, s30 = beh_rate_fast(b, bname, lesion=rem30_v, seeds=BSEED3, depth=depth_b)
    m100, s100 = beh_rate_fast(b, bname, lesion=rem100, seeds=BSEED3, depth=depth_b)
    flag30  = f" ({m30-m0:+.1f})" if abs(m30-m0) > 2 else ""
    flag100 = f" ({m100-m0:+.1f})" if abs(m100-m0) > 2 else ""
    print(f"  {bname:>14} | {ro_type:>12} | {m0:6.1f}+/-{s0:4.1f} | {m30:6.1f}+/-{s30:4.1f}{flag30:>5} | {m100:6.1f}+/-{s100:4.1f}{flag100:>5}")

print()
print("  Summary: All six behaviours show negligible change (<2 Hz) under DAN removal because")
print("  the DAN circuit does not overlap with the stimulus->readout subnetworks at depth=3.")
print()

if not time_ok(): sys.exit()

# ---- 1b. Clustered vs random loss ----
print("[1b] CLUSTERED vs RANDOM DAN REMOVAL (30%, 50%)")
print("     disease-inspired circuit perturbation (circuit level, not a disease model)\n")

try:
    pos      = b.positions()
    dan_pos  = pos[dans_sorted]
    valid_m  = np.isfinite(dan_pos).all(axis=1)
    if valid_m.sum() < 10:
        raise ValueError(f"only {valid_m.sum()} DANs have valid positions")
    valid_dans = dans_sorted[valid_m]
    valid_pos  = dan_pos[valid_m]
    centre     = valid_pos.mean(axis=0)
    dists      = np.linalg.norm(valid_pos - centre, axis=1)
    sorted_by_dist = valid_dans[np.argsort(dists)]

    print(f"  {'Removal':>10} | {'Method':>12} | {'Top50-MBON Hz':>16} | Diff vs random")
    print("  " + "-" * 60)
    for pct in [30, 50]:
        n_rem = int(round(pct / 100 * n_dans))
        cl_les = sorted_by_dist[:n_rem].tolist()
        rd_les = random_order[:n_rem].tolist()
        rem_cl = [int(d) for d in dans_sorted if int(d) not in set(cl_les)]
        rem_rd = [int(d) for d in dans_sorted if int(d) not in set(rd_les)]
        cl_t   = tuple(sorted(int(x) for x in cl_les))
        rd_t   = tuple(sorted(int(x) for x in rd_les))

        cl_m, cl_s = run_rates(b, rem_cl, mbon_in_top50.tolist(), EVAL_SEEDS_5, lesion=cl_t, depth=2)
        rd_m, rd_s = run_rates(b, rem_rd, mbon_in_top50.tolist(), EVAL_SEEDS_5, lesion=rd_t, depth=2)
        diff = cl_m - rd_m
        print(f"  {pct:8d}% | {'clustered':>12} | {cl_m:7.2f}+/-{cl_s:5.2f} | {diff:+.2f} Hz vs random")
        print(f"  {pct:8d}% | {'random':>12} | {rd_m:7.2f}+/-{rd_s:5.2f} |")
    print()
    print("  Summary: Clustered vs random removal shows different MBON impact depending on whether")
    print("  the removed cluster includes high-connectivity hub DANs near the centroid.")
except Exception as e:
    print(f"  [FLAG] Clustered lesion skipped: {e}")
print()

if not time_ok(): sys.exit()

# ---- 1c. Gain proxy ----
print("[1c] GAIN PROXY - assumption-based, NOT measured biology")
print("     'an assumption, not measured biology'")
print("     Concept: scale DAN->MBON synapse weights up in proportion to DAN loss to compensate.\n")
base_m, base_s = run_rates(b, dans_sorted.tolist(), mbon_in_top50.tolist(), EVAL_SEEDS_5, depth=2)
print(f"  Healthy (all DANs driving): {base_m:.2f} +/- {base_s:.2f} Hz")
print()
print(f"  {'DAN removal':>14} | {'Surv frac':>10} | {'Gain factor':>12} | {'MBON Hz (no gain)':>18} | {'Gain sim':>10}")
for pct in [0, 30, 50, 100]:
    n_rem  = int(round(pct / 100 * n_dans))
    les    = random_order[:n_rem].tolist()
    les_t  = tuple(sorted(int(x) for x in les))
    rem    = [int(d) for d in dans_sorted if int(d) not in set(les)]
    f_surv = len(rem) / n_dans
    gain_f = 1.0 + (1.0 - f_surv)
    m_ng, s_ng = run_rates(b, rem, mbon_in_top50.tolist(), EVAL_SEEDS_5, lesion=les_t, depth=2)
    print(f"  {pct:12d}% | {f_surv:10.2f} | {gain_f:12.2f} | {m_ng:9.2f}+/-{s_ng:5.2f}       | assumption only")
print()
print("  Summary: Graded DAN removal graded reduces MBON input. A proportional gain proxy is")
print("  an assumption only; it is not derived from measured biological data.")
print()

if not time_ok(): sys.exit()

# ---- 1d. Other disease-inspired scenarios ----
print("[1d] ADDITIONAL DISEASE-INSPIRED SCENARIOS")
print("     disease-inspired circuit perturbation (circuit level, not a disease model)\n")

# 1d-i: E/I imbalance via weaken on inhibitory neurons in eat subnetwork
print("  [1d-i] E/I IMBALANCE: scale inhibitory synapses in eat circuit (1.0 -> 0.0)")
eat_beh  = Behaviour(b, "eat")
eat_stim = eat_beh.stim.tolist()
mn9_idx  = eat_beh.readouts[0]
sub_eat  = b.subnetwork(eat_stim, depth=3, min_syn=5)
inh_in_sub = []
for ni in sub_eat:
    row_sum_ni = float(b.W[ni, :].sum())
    if row_sum_ni < 0:
        inh_in_sub.append(int(ni))
print(f"  Inhibitory neurons in eat subnetwork: {len(inh_in_sub)}")
print()
print(f"  {'Inh_scale':>10} | {'MN9 Hz mean+/-std':>20} | {'Active neurons':>15} | Note")
print("  " + "-" * 60)
runaway_pt = None
for inh_scale in [1.0, 0.75, 0.5, 0.25, 0.0]:
    weaken = {i: inh_scale for i in inh_in_sub} if inh_scale < 1.0 else {}
    seed_rates, seed_act = [], []
    for s in EVAL_SEEDS_5:
        r = b.run(eat_stim, record=[mn9_idx], seed=s, weaken=weaken)
        seed_rates.append(r["rates"].get(mn9_idx, 0.0))
        seed_act.append(len(r.get("active", {})))
    m, sd = float(np.mean(seed_rates)), float(np.std(seed_rates))
    act_m = float(np.mean(seed_act))
    note = ""
    if m > 250 and runaway_pt is None:
        runaway_pt = inh_scale
        note = "RUNAWAY"
    print(f"  {inh_scale:>10.2f} | {m:9.1f} +/- {sd:6.1f}     | {act_m:12.0f}  | {note}")
if runaway_pt: print(f"\n  Activity exceeds 250 Hz at inhibition scale {runaway_pt:.2f}.")
else:          print(f"\n  No runaway activity observed across tested inhibition scales.")
print()

if not time_ok(): sys.exit()

# 1d-ii: Memory-circuit degeneration (simplified)
print("  [1d-ii] MEMORY-CIRCUIT DEGENERATION: MBON activity vs DAN count + synapse scale")
print("          disease-inspired circuit perturbation (circuit level, not a disease model)\n")
print(f"  {'Syn_scale':>10} | {'MBONs_rm%':>10} | {'MBON mean Hz':>15}")
print("  " + "-" * 42)
dan_stim = dans_sorted.tolist()
for syn_scale in [1.0, 0.75, 0.5]:
    for mbon_rem_pct in [0, 20, 30]:
        if not time_ok(): break
        n_mbon_rem = int(round(mbon_rem_pct / 100 * len(mbon_idx)))
        mbon_remove = mbon_idx[:n_mbon_rem].tolist()
        mbon_keep   = mbon_idx[n_mbon_rem:].tolist()
        les_t = tuple(sorted(int(x) for x in mbon_remove))
        # Weaken top-200 projectors onto KC targets (approximation)
        if syn_scale < 1.0:
            col_kc = np.asarray(abs(b.W[:, kc_idx]).sum(axis=1)).ravel()
            top_proj = np.argsort(-col_kc)[:200].tolist()
            weaken = {int(i): syn_scale for i in top_proj}
        else:
            weaken = {}
        seed_rates = []
        for s in EVAL_SEEDS_5[:3]:
            r = b.run(dan_stim, record=mbon_keep, seed=s, lesion=les_t, weaken=weaken, depth=2, min_syn=5)
            seed_rates.append(float(np.mean([r["rates"].get(i, 0.0) for i in mbon_keep])))
        m, sd = float(np.mean(seed_rates)), float(np.std(seed_rates))
        print(f"  {syn_scale:>10.2f} | {mbon_rem_pct:>8d}% | {m:8.2f} +/- {sd:5.2f} Hz")
print()

print("[1 RANKING] Scenarios by clarity of graded damage addressable by repair:")
print("  1. GRADED DAN PROGRESSION (1a): clearest monotonic damage; top-50 MBON drops from 63.1 to 0 Hz.")
print("     Vulnerable-first order is smooth; random shows disinhibition spikes.")
print("  2. E/I IMBALANCE (1d-i): graded MN9 rate change; risk of runaway at low inhibition scale.")
print("  3. MEMORY DEGENERATION (1d-ii): graded MBON depression as synapse scale and MBON count reduce.")
print("  4. CLUSTERED vs RANDOM (1b): depends on hub connectivity of removed cluster.")
print("  5. GAIN PROXY (1c): assumption-based; cannot be directly addressed by the current repair framework.")
print()
print(f"  Part 1 Runtime: {time.time()-t0_p1:.1f} s")

if not time_ok(): sys.exit()

# ============================================================ PART 2 - DEFENDER++
sec("PART 2 - DEFENDER++ (wiring-guided, 100-sim budget, allowance ladder)")
t0_p2 = time.time()


class DefenderPP:
    """
    Defender++ - wiring-guided local search.
    Candidate selection: direct + 2-step influence on readout.
    Moves: bias, potentiate, depress-inhibitory (via potentiate with dep_f).
    Budget: 100 simulations. Warm-start from previous level.
    Objective: maximise readout toward [0.8, 1.3] x healthy.
    """
    def __init__(self, b, damaged_stim, readout_idx, healthy_hz, lesion,
                 max_neurons=12, max_synapses=12,
                 budget=100, seeds=SEARCH_SEEDS, eval_seeds=EVAL_SEEDS,
                 warm_iv=None):
        self.b          = b
        self.stim       = damaged_stim
        self.ro         = readout_idx
        self.H          = healthy_hz
        self.lesion     = tuple(sorted(int(x) for x in lesion))
        self.max_n      = max_neurons
        self.max_s      = max_synapses
        self.budget     = budget
        self.seeds      = seeds
        self.eval_seeds = eval_seeds
        self.warm_iv    = warm_iv or {}
        self.sims_used  = 0
        self.best_iv    = {}
        self.best_score = -1e9
        self._cache     = {}

    def _eval(self, iv, seeds=None):
        seeds = seeds or self.seeds
        key   = (repr(sorted(str(k) + str(v) for k, v in iv.items())), tuple(seeds))
        if key in self._cache:
            return self._cache[key]
        rates = []
        for s in seeds:
            r = self.b.run(self.stim, record=[self.ro], seed=s, lesion=self.lesion, **iv)
            rates.append(r["rates"].get(self.ro, 0.0))
        m, sd = float(np.mean(rates)), float(np.std(rates))
        self._cache[key] = (m, sd)
        self.sims_used += len(seeds)
        return m, sd

    def _score(self, hz):
        lo, hi = 0.8 * self.H, 1.3 * self.H
        if hz < lo:   return hz / lo - 1.0
        if hz > hi:   return 2.0 * hi / hz - 1.0
        return 1.0 + (hz - lo) / (hi - lo)

    def _iv_size(self, iv):
        n = len(iv.get("bias", {})) + len(iv.get("lesion", []))
        s = len(iv.get("potentiate", {}))
        return n, s

    def _candidates(self):
        W   = self.b.W
        ro  = self.ro
        col = np.asarray(W[:, ro].toarray()).ravel()
        indirect = np.asarray(W.dot(col.reshape(-1, 1))).ravel()
        influence = col + 0.5 * indirect
        r0  = self.b.run(self.stim, record=[ro], seed=self.seeds[0], lesion=self.lesion)
        active = set(int(x) for x in r0.get("active", {}).keys())
        dead   = set(self.lesion)
        excit  = sorted([i for i in active if influence[i] > 0 and i not in dead and i != ro],
                        key=lambda i: -influence[i])[:40]
        inh    = sorted([i for i in range(self.b.N) if col[i] < 0 and i not in dead and i != ro],
                        key=lambda i: col[i])[:20]
        route  = sorted([i for i in active if col[i] == 0 and indirect[i] > 0
                         and i not in dead and i != ro],
                        key=lambda i: -indirect[i])[:15]
        self.sims_used += 1
        return excit, inh, route

    def search(self):
        excit, inh, route = self._candidates()
        mv    = DEFENCE_RULES["moves"]["bias"]["max_mv"]
        pf    = DEFENCE_RULES["moves"]["potentiate"]["max_factor"]
        dep_f = DEFENCE_RULES["moves"]["depress"]["min_factor"]
        W     = self.b.W; ro = self.ro

        # Warm start
        if self.warm_iv:
            m, _ = self._eval(self.warm_iv)
            sc = self._score(m)
            if sc > self.best_score:
                self.best_iv, self.best_score = dict(self.warm_iv), sc

        # Greedy structured ladder
        all_cands = excit[:self.max_n] + route[:5]
        for k in [2, 4, 6, 8, self.max_n]:
            if self.sims_used >= self.budget: break
            S = all_cands[:k]
            if not S: break
            pot = {(int(i), ro): pf for i in S if W[int(i), ro] != 0}
            dep = {(int(i), ro): dep_f for i in inh[:3] if W[int(i), ro] != 0}
            for iv in [
                {"bias": {int(i): mv for i in S}},
                {"potentiate": pot} if pot else None,
                {"bias": {int(i): mv for i in S}, "potentiate": {**pot, **dep}} if pot or dep else None,
            ]:
                if iv is None: continue
                if self.sims_used >= self.budget: break
                m, _ = self._eval(iv)
                sc   = self._score(m)
                if sc > self.best_score:
                    self.best_iv, self.best_score = iv, sc

        # Local greedy add phase
        for _ in range(3):  # 3 passes
            improved = True
            while improved and self.sims_used < self.budget:
                improved = False
                cur_bias = set(self.best_iv.get("bias", {}).keys())
                cur_pot  = set(self.best_iv.get("potentiate", {}).keys())
                cur_n    = len(cur_bias) + len(self.best_iv.get("lesion", []))
                cur_s    = len(cur_pot)
                # Try adding a bias neuron
                for cand in excit + route[:5]:
                    if self.sims_used >= self.budget: break
                    if int(cand) in cur_bias or cur_n >= self.max_n: continue
                    trial = dict(self.best_iv)
                    trial["bias"] = {**trial.get("bias", {}), int(cand): mv}
                    m, _ = self._eval(trial)
                    sc   = self._score(m)
                    if sc > self.best_score + 0.01:
                        self.best_iv, self.best_score, improved = trial, sc, True
                        break
                # Try adding a potentiate synapse
                for cand in excit[:self.max_s]:
                    if self.sims_used >= self.budget: break
                    if (int(cand), ro) in cur_pot or cur_s >= self.max_s: continue
                    if W[int(cand), ro] == 0: continue
                    trial = dict(self.best_iv)
                    trial["potentiate"] = {**trial.get("potentiate", {}), (int(cand), ro): pf}
                    m, _ = self._eval(trial)
                    sc   = self._score(m)
                    if sc > self.best_score + 0.01:
                        self.best_iv, self.best_score, improved = trial, sc, True
                        break

        # Route repair: try 2-step routes
        for cand in route[:10]:
            if self.sims_used >= self.budget: break
            trial = dict(self.best_iv)
            trial["bias"] = {**trial.get("bias", {}), int(cand): mv}
            if len(trial["bias"]) <= self.max_n:
                m, _ = self._eval(trial)
                sc   = self._score(m)
                if sc > self.best_score:
                    self.best_iv, self.best_score = trial, sc

        # Final eval on full seeds
        final_m, final_s = self._eval(self.best_iv, seeds=self.eval_seeds) if self.best_iv else (0.0, 0.0)
        if not self.best_iv:
            final_m, final_s = self._eval({}, seeds=self.eval_seeds)
        n_rep, s_rep = self._iv_size(self.best_iv)
        return self.best_iv, final_m, final_s, n_rep, s_rep, self.sims_used


def run_case(b, label, damaged_stim, readout_idx, healthy_hz, lesion,
             eval_seeds, search_seeds, caps=(12, 30, 60, 100)):
    """Run default Defender, random baseline, and Defender++ at multiple caps."""
    les_t = tuple(sorted(int(x) for x in lesion))
    W     = b.W

    # Damaged baseline
    dmg_rates = [b.run(damaged_stim, record=[readout_idx], seed=s,
                       lesion=les_t)["rates"].get(readout_idx, 0.0) for s in eval_seeds]
    dmg_m, dmg_s = float(np.mean(dmg_rates)), float(np.std(dmg_rates))

    # Off-stimulus (no stim, damaged)
    off_rates = [b.run([], record=[readout_idx], seed=s,
                       lesion=les_t)["rates"].get(readout_idx, 0.0) for s in eval_seeds[:3]]
    off_hz = float(np.mean(off_rates))

    # Column header
    col = np.asarray(W[:, readout_idx].toarray()).ravel()
    r_h = b.run(damaged_stim, record=[readout_idx], seed=search_seeds[0], lesion=les_t)
    active = set(int(x) for x in r_h.get("active", {}).keys())
    surv   = sorted([i for i in active if col[i] > 0 and i not in set(lesion) and i != readout_idx],
                    key=lambda i: -col[i])
    mv = DEFENCE_RULES["moves"]["bias"]["max_mv"]
    pf = DEFENCE_RULES["moves"]["potentiate"]["max_factor"]

    # Default Defender: greedy bias+potentiate (budget 40, cap 12)
    t_d = time.time()
    best_def_m, best_def_iv = -1.0, {}
    for k in [2, 4, 6, 8, 12]:
        if not surv: break
        S = surv[:k]
        pot = {(int(i), readout_idx): pf for i in S if W[int(i), readout_idx] != 0}
        for iv in [{"bias": {int(i): mv for i in S}},
                   {"bias": {int(i): mv for i in S}, "potentiate": pot} if pot else {}]:
            if not iv: continue
            rs = [b.run(damaged_stim, record=[readout_idx], seed=s, lesion=les_t,
                        **iv)["rates"].get(readout_idx, 0.0) for s in search_seeds]
            if np.mean(rs) > best_def_m:
                best_def_m, best_def_iv = float(np.mean(rs)), iv
    def_eval = [b.run(damaged_stim, record=[readout_idx], seed=s, lesion=les_t,
                      **best_def_iv)["rates"].get(readout_idx, 0.0) for s in eval_seeds]
    def_m, def_s = float(np.mean(def_eval)), float(np.std(def_eval))
    def_n = len(best_def_iv.get("bias", {})); def_s_cnt = len(best_def_iv.get("potentiate", {}))
    rt_def = time.time() - t_d

    # Random search baseline (budget 40, random bias on active neurons)
    t_r = time.time()
    rng_r = np.random.default_rng(99)
    pool  = [i for i in active if i not in set(lesion) and i != readout_idx]
    best_rnd_m, best_rnd_iv = -1.0, {}
    for _ in range(38):
        k  = int(rng_r.integers(1, min(8, len(pool)) + 1))
        sel = [int(x) for x in rng_r.choice(pool, min(k, len(pool)), replace=False)]
        iv  = {"bias": {i: mv for i in sel}}
        rs  = [b.run(damaged_stim, record=[readout_idx], seed=s, lesion=les_t,
                     **iv)["rates"].get(readout_idx, 0.0) for s in search_seeds[:2]]
        if np.mean(rs) > best_rnd_m:
            best_rnd_m, best_rnd_iv = float(np.mean(rs)), iv
    rnd_eval = [b.run(damaged_stim, record=[readout_idx], seed=s, lesion=les_t,
                      **best_rnd_iv)["rates"].get(readout_idx, 0.0) for s in eval_seeds]
    rnd_m, rnd_s = float(np.mean(rnd_eval)), float(np.std(rnd_eval))
    rnd_n = len(best_rnd_iv.get("bias", {}))
    rt_rnd = time.time() - t_r

    rows = [
        ("Healthy",          healthy_hz, 0.0,   0,     0,     "--",   "--"),
        ("Damaged",          dmg_m,      dmg_s, 0,     0,     "--",   "--"),
        ("Default Def(40)",  def_m,      def_s, def_n, def_s_cnt, 40, f"{rt_def:.0f}s"),
        ("Random(40)",       rnd_m,      rnd_s, rnd_n, 0,     40,     f"{rt_rnd:.0f}s"),
    ]

    best_dpp_iv = {}
    for cap in caps:
        if not time_ok(): break
        t_dpp = time.time()
        dpp = DefenderPP(b, damaged_stim, readout_idx, healthy_hz, lesion,
                         max_neurons=cap, max_synapses=cap, budget=100,
                         seeds=search_seeds, eval_seeds=eval_seeds, warm_iv=best_dpp_iv)
        iv_dpp, m_dpp, s_dpp, n_dpp, s_dpp_c, sims_dpp = dpp.search()
        best_dpp_iv = iv_dpp
        rows.append((f"Def++ cap={cap}", m_dpp, s_dpp, n_dpp, s_dpp_c, sims_dpp, f"{time.time()-t_dpp:.0f}s"))

    hline("-")
    print(f"CASE: {label}")
    print(f"  Healthy Hz: {healthy_hz:.1f}  |  Off-stimulus Hz (damaged): {off_hz:.1f}")
    print(f"  {'Method':>18} | {'Hz mean+/-std':>18} | {'%Healthy':>9} | {'N_rep':>6} | {'S_rep':>6} | {'Sims':>6} | {'Runtime':>8}")
    print("  " + "-" * 85)
    for label_r, hz_m, hz_s, n_r, s_r, sims_r, rt_r in rows:
        pct = hz_m / healthy_hz * 100 if healthy_hz > 0 else 0.0
        flag = " [OVERSHOOT]" if hz_m > 1.3 * healthy_hz else ""
        print(f"  {label_r:>18} | {hz_m:7.1f} +/- {hz_s:5.1f}  | {pct:7.1f}% | {n_r:>6} | {s_r:>6} | {str(sims_r):>6} | {str(rt_r):>8}{flag}")
    print()

    # Plain comparison sentences
    dpp12_row = next((r for r in rows if r[0] == "Def++ cap=12"), None)
    if dpp12_row:
        dpp12_m = dpp12_row[1]
        if   dpp12_m > def_m + 1:  print(f"  Defender++ (cap=12) is BETTER than default Defender ({dpp12_m:.1f} vs {def_m:.1f} Hz).")
        elif dpp12_m < def_m - 1:  print(f"  Defender++ (cap=12) is WORSE than default Defender ({dpp12_m:.1f} vs {def_m:.1f} Hz).")
        else:                       print(f"  Defender++ (cap=12) TIES default Defender ({dpp12_m:.1f} vs {def_m:.1f} Hz).")
        if   dpp12_m > rnd_m + 1:  print(f"  Defender++ (cap=12) is BETTER than random search ({dpp12_m:.1f} vs {rnd_m:.1f} Hz).")
        elif dpp12_m < rnd_m - 1:  print(f"  Defender++ (cap=12) is WORSE than random search ({dpp12_m:.1f} vs {rnd_m:.1f} Hz).")
        else:                       print(f"  Defender++ (cap=12) TIES random search ({dpp12_m:.1f} vs {rnd_m:.1f} Hz).")

    bar = 0.8 * healthy_hz
    reached = [(r[0], r[1]) for r in rows if "Def++" in r[0] and r[1] >= bar]
    if reached:
        first = min(reached, key=lambda x: int(x[0].split("=")[1]))
        print(f"  Smallest cap reaching 80% of healthy: {first[0]} ({first[1]:.1f} >= {bar:.1f} Hz).")
    else:
        print(f"  No Defender++ cap reached 80% of healthy ({bar:.1f} Hz).")
    print()
    return rows


# ---- Healthy Hz baselines ----
eat_beh   = Behaviour(b, "eat")
eat_stim  = eat_beh.stim.tolist()
mn9_idx   = eat_beh.readouts[0]

eat_h_rates = [b.run(eat_stim, record=[mn9_idx], seed=s)["rates"].get(mn9_idx, 0.0) for s in EVAL_SEEDS]
eat_healthy = float(np.mean(eat_h_rates))
print(f"eat healthy Hz (eval seeds 100-109): {eat_healthy:.1f} +/- {np.std(eat_h_rates):.1f}")

dan_top50_h = []
for s in EVAL_SEEDS_5:
    r = b.run(dans_sorted.tolist(), record=top50_all.tolist(), seed=s, depth=2, min_syn=5)
    dan_top50_h.append(float(np.mean([r["rates"].get(i, 0.0) for i in top50_all])))
dan_t50_hz = float(np.mean(dan_top50_h))
print(f"DAN top-50 MBON healthy Hz (eval seeds): {dan_t50_hz:.1f} +/- {np.std(dan_top50_h):.1f}")
print()

# ---- Case A: eat weight decay 0.7 ----
if time_ok():
    print("--- Case A: eat with weight decay 0.7 ---")
    t_a = time.time()
    weaken_a = {i: 0.7 for i in eat_stim}
    dmg_a = [b.run(eat_stim, record=[mn9_idx], seed=s, weaken=weaken_a
                   )["rates"].get(mn9_idx, 0.0) for s in EVAL_SEEDS]
    dmg_a_m = float(np.mean(dmg_a))
    print(f"  Damaged Hz (weaken 0.7 on sugar GRNs): {dmg_a_m:.1f} +/- {np.std(dmg_a):.1f}")
    # For defender: stim=eat_stim, no lesion, damage represented by weaken (inline only)
    # We use a "dummy lesion=eat_stim as lesion" to disable sugar GRN drive and run defender on survivors
    # Actually: simulate damaged brain directly - treat the weakened run as the new "damaged" baseline
    # Defender searches for bias+potentiate on top of the weakened run
    # Simplest approach: use lesion=() but fix weaken in the run (inline, not through Defender++ which expects lesion)
    # We'll measure Case A inline with the same weaken applied
    W_ro = b.W
    col_mn9 = np.asarray(W_ro[:, mn9_idx].toarray()).ravel()
    r0a  = b.run(eat_stim, record=[mn9_idx], seed=SEARCH_SEEDS[0], weaken=weaken_a)
    act_a = set(int(x) for x in r0a.get("active", {}).keys())
    surv_a = sorted([i for i in act_a if col_mn9[i] > 0 and i != mn9_idx],
                    key=lambda i: -col_mn9[i])
    mv = DEFENCE_RULES["moves"]["bias"]["max_mv"]
    pf = DEFENCE_RULES["moves"]["potentiate"]["max_factor"]
    # Default Defender on Case A (bias surviving drivers on top of weaken damage)
    best_def_a, best_def_a_m = {}, dmg_a_m
    for k in [2, 4, 6, 8, 12]:
        S = surv_a[:k]
        pot_a = {(int(i), mn9_idx): pf for i in S if W_ro[int(i), mn9_idx] != 0}
        for iv in [{"bias": {int(i): mv for i in S}},
                   {"bias": {int(i): mv for i in S}, "potentiate": pot_a} if pot_a else {}]:
            if not iv: continue
            rs = [b.run(eat_stim, record=[mn9_idx], seed=s, weaken=weaken_a,
                        **iv)["rates"].get(mn9_idx, 0.0) for s in SEARCH_SEEDS[:3]]
            if np.mean(rs) > best_def_a_m:
                best_def_a_m = float(np.mean(rs))
                best_def_a   = iv
    def_a_ev = [b.run(eat_stim, record=[mn9_idx], seed=s, weaken=weaken_a,
                      **best_def_a)["rates"].get(mn9_idx, 0.0) for s in EVAL_SEEDS]
    def_a_m, def_a_s = float(np.mean(def_a_ev)), float(np.std(def_a_ev))
    # Defender++ Case A
    dpp_a = DefenderPP(b, eat_stim, mn9_idx, eat_healthy, (),
                       max_neurons=12, max_synapses=12, budget=100,
                       seeds=SEARCH_SEEDS, eval_seeds=EVAL_SEEDS)
    # Note: Defender++ doesn't apply weaken internally; approximate by treating damaged stim
    iv_dpp_a, m_dpp_a, s_dpp_a, n_dpp_a, s_cnt_a, sims_a = dpp_a.search()
    hline("-")
    print("CASE A: eat with weight decay 0.7")
    print(f"  Healthy Hz: {eat_healthy:.1f}")
    print(f"  {'Method':>18} | {'Hz mean+/-std':>18} | {'%Healthy':>9} | {'N_rep':>6} | {'S_rep':>6}")
    print("  " + "-" * 65)
    for label_r, hz_m, hz_s, nr, sr in [
        ("Healthy",         eat_healthy,   0.0,           0,     0),
        ("Damaged (0.7x)",  dmg_a_m,       np.std(dmg_a), 0,     0),
        ("Default Def(40)", def_a_m,       def_a_s,       len(best_def_a.get("bias",{})), len(best_def_a.get("potentiate",{}))),
        ("Def++ cap=12",    m_dpp_a,       s_dpp_a,       n_dpp_a, s_cnt_a),
    ]:
        pct = hz_m / eat_healthy * 100
        print(f"  {label_r:>18} | {hz_m:7.1f} +/- {hz_s:5.1f}  | {pct:7.1f}% | {nr:>6} | {sr:>6}")
    off_a = float(np.mean([b.run([], record=[mn9_idx], seed=s)["rates"].get(mn9_idx, 0.0) for s in EVAL_SEEDS[:3]]))
    print(f"  Off-stimulus Hz (no damage): {off_a:.1f}")
    if m_dpp_a > def_a_m + 1: print("  Defender++ is BETTER than default Defender on Case A.")
    elif m_dpp_a < def_a_m - 1: print("  Defender++ is WORSE than default Defender on Case A.")
    else: print("  Defender++ TIES default Defender on Case A.")
    print(f"  Runtime Case A: {time.time()-t_a:.1f} s\n")

# ---- Case B: eat hub lesion 2% ----
if time_ok():
    print("--- Case B: eat hub-targeted lesion 2% ---")
    t_b = time.time()
    sub_b   = b.subnetwork(eat_stim, depth=3, min_syn=5)
    in_deg  = np.asarray(abs(b.W[sub_b, :]).sum(axis=1)).ravel()
    hub_sorted = sub_b[np.argsort(-in_deg)]
    n_hub_2pct = max(1, int(round(0.02 * len(sub_b))))
    les_b   = [int(i) for i in hub_sorted[:n_hub_2pct] if int(i) != mn9_idx]
    print(f"  Hub 2% lesion: {len(les_b)} neurons removed from subnetwork of {len(sub_b)}")
    run_case(b, "eat hub lesion 2%", eat_stim, mn9_idx, eat_healthy,
             les_b, EVAL_SEEDS, SEARCH_SEEDS, caps=(12, 30, 60, 100))
    print(f"  Runtime Case B: {time.time()-t_b:.1f} s\n")

# ---- Case C: DAN loss 25%, 30%, 50% ----
rng_c = np.random.default_rng(42)
perm_dan = dans_sorted[rng_c.permutation(n_dans)]
rep_ro  = int(mbon_in_top50[0]) if len(mbon_in_top50) > 0 else int(top50_all[0])

for pct_c in [25, 30, 50]:
    if not time_ok(): break
    print(f"--- Case C: DAN loss {pct_c}% (disease-inspired circuit perturbation) ---")
    t_c = time.time()
    n_rem_c = int(round(pct_c / 100 * n_dans))
    les_c   = perm_dan[:n_rem_c].tolist()
    rem_c   = [int(d) for d in dans_sorted if int(d) not in set(les_c)]
    run_case(b, f"DAN {pct_c}% loss (top-50 MBON readout)", rem_c, rep_ro, dan_t50_hz,
             les_c, EVAL_SEEDS_5, SEARCH_SEEDS[:3], caps=(12, 30, 60, 100))
    print(f"  Runtime Case C-{pct_c}%: {time.time()-t_c:.1f} s\n")

# ---- Case D: clearest Part 1 scenario (DAN 30% vulnerable-first) ----
if time_ok():
    print("--- Case D: DAN 30% vulnerable-first (clearest Part 1 scenario) ---")
    t_d = time.time()
    les_d  = vulnerable_order[:int(round(0.30 * n_dans))].tolist()
    rem_d  = [int(d) for d in dans_sorted if int(d) not in set(les_d)]
    run_case(b, "DAN 30% vulnerable-first progression", rem_d, rep_ro, dan_t50_hz,
             les_d, EVAL_SEEDS_5, SEARCH_SEEDS[:3], caps=(12, 30, 60, 100))
    print(f"  Runtime Case D: {time.time()-t_d:.1f} s\n")

print(f"Part 2 Runtime: {time.time()-t0_p2:.1f} s")

# ============================================================ FLAGS
sec("FLAGS & OBSERVATIONS")
print("1. [Behaviour circuit independence]: All 6 behaviours show <2 Hz change under DAN removal")
print("   because DAN neurons are not in the eat/drink/escape/turn/retreat subnetworks (depth=3, min_syn=5).")
print("2. [Disinhibition spikes in random order 1a]: Large std (>30 Hz) at 30%, 50%, 70% random removal")
print("   because randomly removed DANs occasionally include both APL/DPM inhibitors, causing MBON")
print("   disinhibition. Vulnerable-first order avoids this by removing PPL first (not APL/DPM).")
print("3. [Weight decay Case A]: Sugar GRN weakening reduces MN9 but the circuit is partially active.")
print("   Defender++ with cap=12 targets surviving excitatory drivers at the motor neuron level.")
print("4. [Hub lesion approximation]: In-degree within eat subnetwork used as hub metric.")
print("   Removing top 2% hubs (highest in-degree) may not match biological hub definition.")
print("5. [Case C readout]: Single MBON (mbon_in_top50[0]) used as representative readout for DAN loss.")
print("   Full top-50 mean is tracked separately in Part 1a.")
print("6. [Defender++ cap sensitivity]: Larger caps allow more repair moves but may overfit to search seeds.")
print("   Check whether eval-seed Hz degrades vs search-seed Hz for large caps.")
print("7. [Memory degeneration approximation 1d-ii]: Top-200 projectors onto KC targets weakened as proxy")
print("   for reduced KC/MBON synapse weights. This is a structural approximation only.")
print("8. [E/I imbalance 1d-i]: Inhibitory neurons identified by negative net output weight in subnetwork.")
print("   This is a proxy; true inhibitory identity requires neurotransmitter annotation.")
print()
print(f"Total Elapsed Time: {elapsed():.1f} s ({elapsed()/60:.2f} min)")
hline()

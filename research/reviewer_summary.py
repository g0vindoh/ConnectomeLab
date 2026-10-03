"""Pre-registered tests for the reviewer checks (pre-registration log, 3 Oct 2026). Each part runs only if its result
files are complete. Outputs: results/baseline/summary.json, results/minimal/summary.json, results/h4_states/summary.json,
results/h4_degen/summary.json.
"""
import json, os, glob
import numpy as np
from scipy.stats import binomtest
from guard import start, finish
out = start("audit"); R = os.path.dirname(out)
import instances

J = lambda p: json.load(open(p))
inst = {n: J(os.path.join(R, "instances", f"{n}_block.json")) for n, *_ in instances.screen_jobs()}
NOT_FOUND = 21


def files(d, names):
    got = {n: os.path.join(R, d, f"{n}_block.json") for n in names}
    return {n: J(p) for n, p in got.items() if os.path.exists(p)}


# ---------------------------------------------------------------- B1
bl = files("baseline", inst)
if len(bl) == len(inst):
    red = {n: (d["attack"]["size"] if d.get("attack") else NOT_FOUND) for n, d in inst.items()}
    base = {n: (d["baseline_size"] or NOT_FOUND) for n, d in bl.items()}
    smaller = sum(red[n] < base[n] for n in inst); larger = sum(red[n] > base[n] for n in inst); ties = len(inst) - smaller - larger
    p = binomtest(smaller, smaller + larger, 0.5, alternative="greater").pvalue if smaller + larger else 1.0
    per_fly = {}
    for f in ("FlyWire", "BANC", "male"):
        ns = [n for n in inst if n.endswith("_" + f)]
        per_fly[f] = dict(runs=len(ns), red_found=sum(red[n] < NOT_FOUND for n in ns), baseline_found=sum(base[n] < NOT_FOUND for n in ns),
                          red_smaller=sum(red[n] < base[n] for n in ns), baseline_smaller=sum(red[n] > base[n] for n in ns))
    both = [n for n in inst if red[n] < NOT_FOUND and base[n] < NOT_FOUND]
    s = dict(runs=len(inst), red_smaller=smaller, baseline_smaller=larger, ties=ties, p_one_sided=float(p), confirmed=bool(p < 0.05),
             red_found=sum(v < NOT_FOUND for v in red.values()), baseline_found=sum(v < NOT_FOUND for v in base.values()),
             only_red=sorted(n for n in inst if red[n] < NOT_FOUND <= base[n]), only_baseline=sorted(n for n in inst if base[n] < NOT_FOUND <= red[n]),
             median_red_when_both=float(np.median([red[n] for n in both])) if both else None,
             median_baseline_when_both=float(np.median([base[n] for n in both])) if both else None,
             baseline_grades={g: sum(d["baseline_grade"] == g for d in bl.values()) for g in ("SOLID", "MARGINAL", "FAIL")},
             per_fly=per_fly, rows={n: dict(red=red[n], baseline=base[n]) for n in inst})
    json.dump(s, open(os.path.join(R, "baseline", "summary.json"), "w"), indent=1)
    print(f"[B1] red team smaller {smaller}, baseline smaller {larger}, ties {ties}; p = {p:.2g}  {'CONFIRMED' if p < 0.05 else 'not confirmed'}"
          f" | found: red {s['red_found']}, baseline {s['baseline_found']} | median when both {s['median_red_when_both']} vs {s['median_baseline_when_both']}")
else:
    print(f"[B1] {len(bl)}/{len(inst)} done")

# ---------------------------------------------------------------- B2
b2names = [n for n, d in inst.items() if d.get("attack") and d["attack"]["size"] in (2, 3)]
mn = files("minimal", b2names)
if len(mn) == len(b2names):
    sm = {n: d["smaller"] for n, d in mn.items() if d["smaller"]}
    share = len(sm) / len(mn)
    s = dict(runs=len(mn), smaller_found=len(sm), share=share, near_minimal=bool(share <= 0.25),
             all_attacks_in_pools=all(d["attack_in_pools"] for d in mn.values()),
             smaller={n: dict(red=mn[n]["red_team_size"], smaller=v["size"], move=v["move"], grade=v["grade"]) for n, v in sm.items()})
    json.dump(s, open(os.path.join(R, "minimal", "summary.json"), "w"), indent=1)
    print(f"[B2] smaller attack exists in {len(sm)}/{len(mn)} runs ({share:.0%}); bar 25% -> {'near-minimal' if share <= 0.25 else 'NOT near-minimal'}")
else:
    print(f"[B2] {len(mn)}/{len(b2names)} done")

# ---------------------------------------------------------------- H4
h4names = [n for n, d in inst.items() if d.get("repair_grade") == "SOLID"]
st = files("h4_states", h4names)
if len(st) == len(h4names):
    nr = sum(d["non_restored"] for d in st.values()); share = nr / len(st)
    rep_m = [d["repaired_median"] for d in st.values()]; att_m = [d["attacked_median"] for d in st.values() if d["attacked_median"] is not None]
    nul95 = [d["null_p95"] for d in st.values()]
    closer = sum(d["repaired_median"] < d["attacked_median"] for d in st.values() if d["attacked_median"] is not None)
    s = dict(runs=len(st), non_restored=nr, share=share, b_confirmed=bool(share >= 0.75),
             median_null_p95=float(np.median(nul95)), median_repaired=float(np.median(rep_m)), median_attacked=float(np.median(att_m)),
             repair_closer_than_attack=closer)
    json.dump(s, open(os.path.join(R, "h4_states", "summary.json"), "w"), indent=1)
    print(f"[H4b] repaired brain differs from healthy (above the healthy 95th pct) in {nr}/{len(st)} ({share:.0%}); bar 75% -> "
          f"{'confirmed' if share >= 0.75 else 'not confirmed'} | median distance repaired {s['median_repaired']:.3f}, attacked {s['median_attacked']:.3f},"
          f" healthy 95th {s['median_null_p95']:.3f}; repair closer to healthy than attack in {closer}")
else:
    print(f"[H4b] {len(st)}/{len(h4names)} done")
dg = files("h4_degen", h4names)
if len(dg) == len(h4names):
    two = sum(d["distinct_solid"] >= 2 for d in dg.values()); share = two / len(dg)
    s = dict(runs=len(dg), with_two_or_more=two, share=share, a_confirmed=bool(share >= 0.5),
             distribution={k: sum(d["distinct_solid"] == k for d in dg.values()) for k in range(1, 7)})
    json.dump(s, open(os.path.join(R, "h4_degen", "summary.json"), "w"), indent=1)
    print(f"[H4a] >= 2 distinct SOLID repairs in {two}/{len(dg)} ({share:.0%}); bar 50% -> {'confirmed' if share >= 0.5 else 'not confirmed'};"
          f" distribution {s['distribution']}")
else:
    print(f"[H4a] {len(dg)}/{len(h4names)} done")
finish()

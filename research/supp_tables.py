"""Supplementary table S1: one row per screen fly-run with every reported per-run quantity (pre-registration log,
3 Oct 2026). Columns for B1, B2 and H4 are filled when those result files exist.
Output: research/results/supp/S1_runs.csv
"""
import csv, json, os
from guard import start, finish
out = start("supp"); R = os.path.dirname(out)
import instances


def J(*p):
    f = os.path.join(R, *p)
    return json.load(open(f)) if os.path.exists(f) else None


h1 = {r["name"]: r for r in J("h1", "h1_screen.json")["rows"]}
h2 = {r["name"]: r for r in J("h2", "h2_h5_screen_summary.json")["primary"]["rows"]}
NF = lambda v: "" if v is None else ("none" if v >= 1000 else v)          # 1000 = no attack within the limits
rows = []
for name, fly, inp, outp in instances.screen_jobs():
    d = J("instances", f"{name}_block.json") or {}; a = d.get("attack") or {}; rp = d.get("repair") if isinstance(d.get("repair"), dict) else {}
    rb = J("robust", f"{name}_block.json") or {}; bl = J("baseline", f"{name}_block.json") or {}
    mn = J("minimal", f"{name}_block.json"); hs = J("h4_states", f"{name}_block.json"); hd = J("h4_degen", f"{name}_block.json")
    r1 = h1.get(name, {}); r2 = h2.get(name, {})
    rows.append({
        "fly_run": name, "connectome": {"male": "MaleCNS"}.get(fly, fly), "input (left)": inp, "output": outp,
        "healthy_on_hz": d.get("healthy_on"),
        "attack_strategy": a.get("strategy", "none found"), "attack_size": a.get("size", ""),
        "attack_grade": d.get("attack_grade", ""), "attack_seeds_ok_of_15": d.get("attack_seeds_ok", ""),
        "repair_size": rp.get("size", ""), "repair_grade": d.get("repair_grade", ""),
        "repair_recovery_worst": d.get("recovery_worst", ""),
        "R1_strong_drivers": r1.get("R1", ""), "R2_min_vertex_cut": r1.get("R2", ""),
        "H2_cost_direct_inputs_forbidden": ("" if name not in h2 else ("none" if r2.get("forbidden") is None else r2["forbidden"])),
        "A_whole_brain_attack_ok_of_15": (rb.get("A") or {}).get("attack_ok", ""),
        "A_whole_brain_repair_ok_of_15": (rb.get("A") or {}).get("repair_ok", ""),
        "C_random_attack_break_share": (rb.get("C") or {}).get("share_break", ""),
        "B1_wiring_baseline_size": ("" if not bl else (bl["baseline_size"] if bl["baseline_size"] else "none")),
        "B1_baseline_grade": bl.get("baseline_grade") or "",
        "B2_smaller_attack": ("" if mn is None else (mn["smaller"]["size"] if mn["smaller"] else "none")),
        "H4_repaired_vs_healthy_distance": "" if hs is None else round(hs["repaired_median"], 4),
        "H4_healthy_null_p95": "" if hs is None else round(hs["null_p95"], 4),
        "H4_distinct_solid_repairs": "" if hd is None else hd["distinct_solid"],
    })
with open(os.path.join(out, "S1_runs.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f"S1: {len(rows)} fly-runs x {len(rows[0])} columns -> results/supp/S1_runs.csv", flush=True)
finish()

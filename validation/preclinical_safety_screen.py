"""
preclinical_safety_screen.py — In-Silico Preclinical Safety Filter & Therapeutic Window
======================================================================================

Uses the real 138,639-neuron FlyWire connectome to screen candidate drug /
neuromodulation interventions across multiple random seeds BEFORE animal testing.

Outputs (written only to results/live/, never modifying baseline files):
  - results/live/preclinical_safety_screen.csv
  - results/live/preclinical_safety_window.png

Usage:
  py validation/preclinical_safety_screen.py
"""

import csv
import os
import sys
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NRT = os.path.join(ROOT, "neuroredteam")
for p in (NRT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

from brain import Brain
from behaviours import Behaviour
from shuffle_test import shuffle_weights

STROKE_HUBS = [59455, 80293, 107572]


def prepare_contexts(brain=None, W_shuf=None):
    """Build reproducible stroke and Parkinson's screening contexts on the real FlyWire graph."""
    b = brain if brain is not None else Brain("female")

    # 1. Focal Ischemic Stroke context (MN9 feeding readout, 3 command hubs lesioned)
    eat = Behaviour(b, "eat")
    stim_eat = eat.stim.tolist()
    mn9 = int(eat.readouts[0])
    r_st_h = b.run(stim_eat, record=[mn9], seed=100)
    col_mn9 = np.asarray(b.W[:, mn9].toarray()).ravel()
    detours = sorted(
        [int(i) for i in r_st_h["active"] if col_mn9[i] > 0 and i not in STROKE_HUBS and i != mn9],
        key=lambda i: -col_mn9[i],
    )[:4]

    # 2. Parkinsonian 30% DAN loss context (MBON-4306 readout, disinhibition tremor)
    dans = np.sort(b.by_type(regex="(PAM|PPL|PPM|PAL).*"))
    row_sum = np.asarray(abs(b.W[dans, :]).sum(axis=0)).ravel()
    row_sum[dans] = 0
    top50 = set(np.argsort(-row_sum)[:50].tolist())
    mbon = [i for i in b.types[b.types["class"] == "MBON"].index.values if i in top50]
    ro = int(mbon[0])

    rng = np.random.default_rng(42)
    perm_dans = [int(x) for x in dans[rng.permutation(len(dans))]]
    les30 = perm_dans[:int(round(0.30 * len(dans)))]
    rem30 = [int(d) for d in dans if int(d) not in set(les30)]

    r_pd_d = b.run(rem30, record=[ro], seed=100, lesion=les30, depth=2, min_syn=5)
    col_ro = np.asarray(b.W[:, ro].toarray()).ravel()
    exc_drivers = sorted(
        [int(i) for i in r_pd_d["active"] if col_ro[i] > 0 and i not in set(les30) and i != ro],
        key=lambda i: -col_ro[i],
    )[:12]

    W_orig = b.W
    if W_shuf is None:
        W_shuf = shuffle_weights(W_orig, seed=99)

    return {
        "brain": b,
        "W_orig": W_orig,
        "W_shuf": W_shuf,
        "stroke": {
            "stim": stim_eat,
            "readout": mn9,
            "lesion": STROKE_HUBS,
            "targets": detours,
            "depth": 3,
        },
        "pd": {
            "stim_healthy": dans.tolist(),
            "stim_lesioned": rem30,
            "readout": ro,
            "lesion": les30,
            "targets": exc_drivers,
            "depth": 2,
        },
    }


def classify_verdict(scenario, pct, mean_hz):
    """Apply uniform clinical safety & efficacy gating rules."""
    if pct > 130.0:
        return "REJECT: EXCITOTOXIC SEIZURE (>130%)", "bad", "Over-excitation risks NMDA calcium injury / seizure."
    if scenario == "stroke":
        if mean_hz < 40.0:
            return "REJECT: PARALYZED (<40 Hz Floor)", "warn" if mean_hz > 10.0 else "bad", "Signal fails to reach minimum functional motor drive."
        return "PASS: SAFE MOTOR RECOVERY", "ok", "Restores feeding >= 40 Hz while staying under 130% cap."
    else:
        if pct < 70.0:
            return "REJECT: OVER-SEDATED (<70% Floor)", "warn", "Excessive synaptic suppression causes hypoactive bradykinesia."
        return "PASS: SAFE THERAPEUTIC WINDOW", "ok", "Normalizes disinhibition tremor safely inside 70%-130% window."


def evaluate_candidate(ctx, scenario, name, mechanism, bias_mv=0.0, gain_scale=1.0,
                       n_targets=None, scramble=False, seeds=(100, 101, 102, 103, 104), spikes_seed=None):
    """Run real LIF simulations for one drug/stimulation candidate across seeds."""
    b = ctx["brain"]
    cfg = ctx[scenario]
    ro = cfg["readout"]
    targets = list(cfg["targets"][:n_targets]) if n_targets is not None else list(cfg["targets"])
    depth = cfg["depth"]

    kw = {}
    if abs(gain_scale - 1.0) > 1e-6:
        kw["potentiate"] = {(int(t), ro): float(gain_scale) for t in targets}
    if abs(bias_mv) > 1e-6:
        kw["bias"] = {int(t): float(bias_mv) for t in targets}

    base_rates = []
    cand_rates = []
    t_start = time.time()
    last_res = None

    for s in seeds:
        stim_h = cfg["stim"] if scenario == "stroke" else cfg["stim_healthy"]
        r_h = b.run(stim_h, record=[ro], seed=s, depth=depth, min_syn=5)
        base_rates.append(r_h["rates"].get(ro, 0.0))

        stim_d = cfg["stim"] if scenario == "stroke" else cfg["stim_lesioned"]
        want_spk = (spikes_seed is not None and s == spikes_seed)
        if scramble:
            b.W = ctx["W_shuf"]
        try:
            r_c = b.run(stim_d, record=[ro], seed=s, lesion=() if scramble else cfg["lesion"],
                        depth=depth, min_syn=5, spikes=want_spk, **kw)
        finally:
            if scramble:
                b.W = ctx["W_orig"]
        cand_rates.append(r_c["rates"].get(ro, 0.0))
        if want_spk or last_res is None:
            last_res = r_c

    elapsed = time.time() - t_start
    base_mean = float(np.mean(base_rates))
    mean_hz = float(np.mean(cand_rates))
    sd_hz = float(np.std(cand_rates))
    pct = (mean_hz / base_mean * 100.0) if base_mean > 0 else 0.0

    # Pass criterion per seed
    passes = 0
    for bh, ch in zip(base_rates, cand_rates):
        cp = (ch / bh * 100.0) if bh > 0 else 0.0
        if scenario == "stroke":
            if ch >= 40.0 and cp <= 130.0:
                passes += 1
        else:
            if 70.0 <= cp <= 130.0:
                passes += 1
    pass_rate = 100.0 * passes / len(seeds)

    verdict, badge, reason = classify_verdict(scenario, pct, mean_hz)
    return {
        "scenario": scenario,
        "name": name,
        "mechanism": mechanism,
        "bias_mv": bias_mv,
        "gain_scale": gain_scale,
        "n_targets": len(targets),
        "baseline_hz": round(base_mean, 1),
        "ceiling_hz": round(base_mean * 1.30, 1),
        "mean_hz": round(mean_hz, 1),
        "sd_hz": round(sd_hz, 1),
        "pct": round(pct, 1),
        "pass_rate": round(pass_rate, 0),
        "verdict": verdict,
        "badge": badge,
        "reason": reason,
        "latency_s": round(elapsed / max(1, len(seeds)), 2),
        "total_s": round(elapsed, 2),
        "last_res": last_res,
        "targets_used": targets,
        "readout": ro,
    }


def default_catalog():
    """Preclinical drug & neurostimulation candidates for Stroke and Parkinson's.
    Each tuple: (name, mechanism, bias_mv, gain_scale, n_targets, scramble)
    """
    pd_candidates = [
        ("Wrong Drug: Blind Boost (12)", "Excitatory (+6 mV, 3.0x, 12 nodes)", 6.0, 3.0, 12, False),
        ("Wrong Drug: Mod Boost (6)", "Excitatory (+6 mV, 3.0x, 6 nodes)", 6.0, 3.0, 6, False),
        ("Untreated (30% DAN Loss)", "No Intervention (Disinhibition)", 0.0, 1.0, 3, False),
        ("Defender++ Cooling (3 nodes)", "Precision Cooling (0.33x, 3 nodes)", 0.0, 0.33, 3, False),
        ("Defender++ Cooling (6 nodes)", "Precision Cooling (0.33x, 6 nodes)", 0.0, 0.33, 6, False),
        ("Heavy Suppression (12 nodes)", "Over-Cooling (0.33x, 12 nodes)", 0.0, 0.33, 12, False),
        ("Over-Sedated Block (0.10x, 12)", "Excessive Cooling (0.10x, 12 nodes)", 0.0, 0.10, 12, False),
    ]
    stroke_candidates = [
        ("Untreated (3 Hubs Dead)", "No Intervention", 0.0, 1.0, 4, False),
        ("Low Detour (+2 mV, 1.5x)", "Weak Detour Drive", 2.0, 1.5, 4, False),
        ("Mid Detour (+4 mV, 2.0x)", "Moderate Detour Drive", 4.0, 2.0, 4, False),
        ("Defender++ (+6 mV, 3.0x)", "Optimal 2-Step Vicariation", 6.0, 3.0, 4, False),
        ("High Overdrive (+6.6 mV, 8x)", "Excessive Detour Drive", 6.6, 8.0, 4, False),
        ("Overdose (+6.9 mV, 15x)", "Excitotoxic Over-Boost", 6.9, 15.0, 4, False),
        ("Scrambled Brain Control", "Degree-Preserving Null (+6mV)", 6.0, 1.0, 4, True),
    ]
    return pd_candidates, stroke_candidates


def run_full_screen(seeds=(100, 101, 102, 103, 104)):
    ctx = prepare_contexts()
    pd_defs, stroke_defs = default_catalog()
    rows = []

    print("\n=== PRECLINICAL SAFETY SCREENING: PARKINSON'S (30% DAN LOSS, MBON-4306) ===")
    for name, mech, bias, scale, nt, scram in pd_defs:
        r = evaluate_candidate(ctx, "pd", name, mech, bias_mv=bias, gain_scale=scale, n_targets=nt, scramble=scram, seeds=seeds)
        rows.append(r)
        print(f"  {name:30s} | {r['mean_hz']:5.1f} +/- {r['sd_hz']:4.1f} Hz ({r['pct']:5.1f}%) | {r['verdict']} [{r['latency_s']:.2f}s/trial]")

    print("\n=== PRECLINICAL SAFETY SCREENING: FOCAL STROKE (3 HUBS DEAD, MN9) ===")
    for name, mech, bias, scale, nt, scram in stroke_defs:
        r = evaluate_candidate(ctx, "stroke", name, mech, bias_mv=bias, gain_scale=scale, n_targets=nt, scramble=scram, seeds=seeds)
        rows.append(r)
        print(f"  {name:30s} | {r['mean_hz']:5.1f} +/- {r['sd_hz']:4.1f} Hz ({r['pct']:5.1f}%) | {r['verdict']} [{r['latency_s']:.2f}s/trial]")

    out_dir = os.path.join(ROOT, "results", "live")
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, "preclinical_safety_screen.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Scenario", "Candidate", "Mechanism", "Baseline_Hz", "Mean_Hz", "SD_Hz", "Pct_Healthy", "Pass_Rate_Pct", "Verdict", "Avg_Trial_s"])
        for r in rows:
            w.writerow([r["scenario"], r["name"], r["mechanism"], r["baseline_hz"], r["mean_hz"], r["sd_hz"], r["pct"], r["pass_rate"], r["verdict"], r["latency_s"]])
    print(f"\nSaved screening CSV -> {csv_path}")

    png_path = os.path.join(out_dir, "preclinical_safety_window.png")
    build_safety_chart(rows, png_path)
    print(f"Saved Therapeutic Window figure -> {png_path}")
    return rows


def _bar_color(badge):
    if badge == "ok":
        return "#22c55e"
    if badge == "warn":
        return "#f59e0b"
    return "#ef4444"


def build_safety_chart(rows, out_path):
    """Render clean 2-panel clinical safety filter & therapeutic window figure."""
    pd_rows = [r for r in rows if r["scenario"] == "pd"]
    st_rows = [r for r in rows if r["scenario"] == "stroke"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.6), dpi=220)
    fig.patch.set_facecolor("#ffffff")

    # Panel A: Parkinson's Therapeutic Window
    base_pd = pd_rows[0]["baseline_hz"]
    names_pd = [r["name"].replace(" (", "\n(") for r in pd_rows]
    vals_pd = [r["pct"] for r in pd_rows]
    cols_pd = [_bar_color(r["badge"]) for r in pd_rows]
    y_pd = np.arange(len(pd_rows))
    max_x1 = max(355, max(vals_pd) + 105)

    ax1.axvspan(0, 70, color="#fef3c7", alpha=0.55, label="Over-Sedated / Bradykinesia (<70%)")
    ax1.axvspan(70, 130, color="#dcfce7", alpha=0.85, label="Safe Therapeutic Window (70%-130%)")
    ax1.axvspan(130, max_x1 - 5, color="#fee2e2", alpha=0.55, label="Excitotoxic / Seizure Risk (>130%)")
    ax1.axvline(100, color="#15803d", ls="--", lw=1.2, label=f"Healthy Baseline ({base_pd:.1f} Hz = 100%)")
    ax1.axvline(130, color="#b91c1c", ls="-", lw=1.8)
    ax1.axvline(70, color="#d97706", ls=":", lw=1.5)

    bars1 = ax1.barh(y_pd, vals_pd, color=cols_pd, edgecolor="#1e293b", linewidth=0.7, height=0.58)
    ax1.set_yticks(y_pd)
    ax1.set_yticklabels(names_pd, fontsize=8.5, fontweight="bold")
    ax1.invert_yaxis()
    ax1.set_xlabel("Motor Readout Activity (% of Healthy Baseline)", fontsize=9.5, fontweight="bold")
    ax1.set_title("A. Parkinson's (30% DAN Loss): Safe Dosage vs. Seizure & Sedation Filter", fontsize=10.5, fontweight="bold", pad=10)
    ax1.set_xlim(0, max_x1)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    for bar, r in zip(bars1, pd_rows):
        tag = "PASS" if r["badge"] == "ok" else ("SEIZURE!" if r["pct"] > 130 else "OVER-SEDATED")
        ax1.text(bar.get_width() + 5, bar.get_y() + bar.get_height() / 2,
                 f"{r['pct']:.0f}% ({r['mean_hz']:.0f} Hz) [{tag}]",
                 va="center", fontsize=8, fontweight="bold", color="#0f172a")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, fontsize=7.8, framealpha=0.98)

    # Panel B: Stroke Detour Stimulation Window
    base_st = st_rows[0]["baseline_hz"]
    ceil_st_pct = 130.0
    names_st = [r["name"].replace(" (", "\n(") for r in st_rows]
    vals_st = [r["pct"] for r in st_rows]
    cols_st = [_bar_color(r["badge"]) for r in st_rows]
    y_st = np.arange(len(st_rows))
    floor_pct = 40.0 / base_st * 100.0 if base_st > 0 else 40.0
    max_x2 = max(295, max(vals_st) + 85)

    ax2.axvspan(floor_pct, ceil_st_pct, color="#dcfce7", alpha=0.85, label="Safe Recovery Window (40 Hz to 130%)")
    ax2.axvspan(130, max_x2 - 5, color="#fee2e2", alpha=0.55, label="Excitotoxic / Seizure Risk (>130%)")
    ax2.axvline(floor_pct, color="#d97706", ls=":", lw=1.5, label=f"40 Hz Min Eating Threshold ({floor_pct:.0f}%)")
    ax2.axvline(130, color="#b91c1c", ls="-", lw=1.8)

    bars2 = ax2.barh(y_st, vals_st, color=cols_st, edgecolor="#1e293b", linewidth=0.7, height=0.58)
    ax2.set_yticks(y_st)
    ax2.set_yticklabels(names_st, fontsize=8.5, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlabel("MN9 Motor Output (% of Healthy Baseline)", fontsize=9.5, fontweight="bold")
    ax2.set_title("B. Focal Stroke (3 Hubs Dead): Detour Stimulation Safety Window", fontsize=10.5, fontweight="bold", pad=10)
    ax2.set_xlim(0, max_x2)
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    for bar, r in zip(bars2, st_rows):
        tag = "PASS" if r["badge"] == "ok" else ("OVERDOSE!" if r["pct"] > 130 else ("NULL" if r["mean_hz"] < 2 and "Scram" in r["name"] else "FAIL"))
        ax2.text(bar.get_width() + 4, bar.get_y() + bar.get_height() / 2,
                 f"{r['mean_hz']:.1f} Hz ({r['pct']:.0f}%) [{tag}]",
                 va="center", fontsize=8, fontweight="bold", color="#0f172a")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, fontsize=7.8, framealpha=0.98)

    fig.suptitle(
        "ConnectomeLab Preclinical Safety Filter: Virtual Drug & Stimulation Screening Before Animal Testing (5-Seed Mean)",
        fontsize=12.5, fontweight="bold", y=0.97
    )
    plt.tight_layout(rect=[0, 0.08, 1, 0.93])
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def load_saved_screen_rows():
    """Load precomputed 5-seed preclinical screening rows from results/live/preclinical_safety_screen.csv."""
    csv_path = os.path.join(ROOT, "results", "live", "preclinical_safety_screen.csv")
    if not os.path.exists(csv_path):
        return []
    rows = []
    with open(csv_path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hz = float(row["Mean_Hz"])
            pct = float(row["Pct_Healthy"])
            verdict = row["Verdict"]
            badge = "ok" if verdict.startswith("PASS") else ("bad" if ("SEIZURE" in verdict or pct <= 5.0 or hz < 10.0) else "warn")
            rows.append({
                "scenario": row["Scenario"],
                "name": row["Candidate"],
                "mechanism": row["Mechanism"],
                "baseline_hz": float(row["Baseline_Hz"]),
                "mean_hz": hz,
                "sd_hz": float(row["SD_Hz"]),
                "pct": pct,
                "pass_rate": float(row["Pass_Rate_Pct"]),
                "verdict": verdict,
                "badge": badge,
                "latency_s": float(row["Avg_Trial_s"]),
            })
    return rows


if __name__ == "__main__":
    run_full_screen()

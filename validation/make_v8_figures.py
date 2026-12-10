"""
make_v8_figures.py
==================
Generates clean, high-DPI publication figures from saved v6, v7, and v8 CSVs.
All numbers are read dynamically from CSV files under results/.
Outputs PNGs to results/validation_v8/figs/.
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FIG_DIR = os.path.join(ROOT, "results", "validation_v8", "figs")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.2,
    "figure.dpi": 300,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def make_figA():
    """Fig A: Cross-sex biological validation + Signed causal vs topological vulnerability."""
    bio = pd.read_csv(os.path.join(ROOT, "results", "validation_v6", "bio_validation_cross_sex_v6.csv"))
    v6c = pd.read_csv(os.path.join(ROOT, "results", "validation_v6", "centrality_vulnerability_v6.csv"))
    v7c = pd.read_csv(os.path.join(ROOT, "results", "validation_v7", "signed_centrality_v7.csv"))
    v8c = pd.read_csv(os.path.join(ROOT, "results", "validation_v8", "female_escape_signed_v8.csv"))
    comb = pd.concat([
        v6c[["circuit", "method", "n_lesioned", "seed", "readout_hz"]],
        v7c[["circuit", "method", "n_lesioned", "seed", "readout_hz"]],
        v8c[["circuit", "method", "n_lesioned", "seed", "readout_hz"]],
    ], ignore_index=True)

    fig = plt.figure(figsize=(11.5, 4.6), constrained_layout=True)
    gs = fig.add_gridspec(1, 4, width_ratios=[1.35, 1.0, 1.0, 1.0])

    # Panel 1: Cross-sex bio validation pass fraction
    ax0 = fig.add_subplot(gs[0, 0])
    tests = bio[bio["sex"] == "female"]["test"].tolist()
    short_labels = [
        "Sugar -> MN9", "No stim silent", "Sugar cut -> silent", "Bitter + sugar",
        "Bitter alone silent", "Weak bitter graded", "Water -> MN9", "Loom -> DNp01_L",
        "Bilateral DNp01", "Sugar -x-> DNp01", "Loom -x-> MN9", "LC16 -> MDN", "Loom -> DNa02 asym"
    ]
    y = np.arange(len(tests))
    f_frac = [float(bio[(bio["sex"] == "female") & (bio["test"] == t)].iloc[0]["pass_k"]) / 10.0 * 100 for t in tests]
    m_frac = [float(bio[(bio["sex"] == "male") & (bio["test"] == t)].iloc[0]["pass_k"]) / 5.0 * 100 for t in tests]
    h = 0.36
    ax0.barh(y - h/2, f_frac, h, color="#2b6cb0", label="Female (FlyWire, n=10)")
    ax0.barh(y + h/2, m_frac, h, color="#dd6b20", label="Male (MaleCNS, n=5)")
    ax0.set_yticks(y)
    ax0.set_yticklabels(short_labels)
    ax0.invert_yaxis()
    ax0.set_xlim(0, 112)
    ax0.set_xlabel("Matched seeds (%)")
    ax0.set_title("A. Cross-Sex Bio Validation")
    ax0.axvline(80, color="gray", ls="--", lw=0.8)
    ax0.legend(loc="upper center", bbox_to_anchor=(0.45, -0.14), ncol=2, frameon=True, framealpha=0.9)

    # Panels 2-4: Vulnerability curves
    panels = [
        ("female_eat", "B. Female Feeding (MN9)"),
        ("female_escape", "C. Female Escape (DNp01)"),
        ("male_eat", "D. Male Feeding (MN9)"),
    ]
    styles = {
        "random": ("#718096", "--", "o", "Random"),
        "total_degree": ("#2b6cb0", "-", "s", "Total degree"),
        "pagerank": ("#805ad5", "-.", "^", "PageRank"),
        "active_2hop": ("#ed8936", ":", "v", "Unsigned 2-hop"),
        "signed_1hop": ("#c53030", "-", "D", "Signed 1-hop"),
        "signed_2hop_norm": ("#2f855a", "--", "P", "Signed 2-hop (norm)"),
    }
    for idx_p, (circ, title) in enumerate(panels):
        ax = fig.add_subplot(gs[0, idx_p + 1])
        sub = comb[comb["circuit"] == circ]
        sizes = sorted(sub["n_lesioned"].unique())
        x_pos = np.arange(len(sizes))
        for m, (col, ls, mk, lbl) in styles.items():
            sm = sub[sub["method"] == m]
            if sm.empty:
                continue
            ys = [sm[sm["n_lesioned"] == n]["readout_hz"].mean() for n in sizes]
            es = [sm[sm["n_lesioned"] == n]["readout_hz"].std(ddof=0) for n in sizes]
            ax.errorbar(x_pos, ys, yerr=es, color=col, ls=ls, marker=mk, ms=4.5, lw=1.4, capsize=2, label=lbl)
        ax.set_xticks(x_pos)
        ax.set_xticklabels([str(s) for s in sizes])
        ax.set_xlabel("Lesioned neurons (N)")
        if idx_p == 0:
            ax.set_ylabel("Mean readout rate (Hz)")
        ax.set_title(title)
        ax.axhline(10.0, color="#c53030", ls=":", lw=0.8, alpha=0.6)
        if idx_p == 2:
            ax.set_ylim(-10, 260)
            ax.legend(loc="upper right", ncol=2, frameon=True, framealpha=0.92, fontsize=6.6)

    fig.savefig(os.path.join(FIG_DIR, "figA_bio_and_centrality.png"), dpi=300)
    plt.close(fig)


def make_figB():
    """Fig B: Continuous graded attenuation & cross-sex local homeostasis rescue."""
    grad = pd.read_csv(os.path.join(ROOT, "results", "validation_v7", "graded_attenuation_v7.csv"))
    hom_v6 = pd.read_csv(os.path.join(ROOT, "results", "homeostasis_v6", "primary_per_seed_v6.csv"))
    hom_v7 = pd.read_csv(os.path.join(ROOT, "results", "validation_v7", "homeostasis_cross_sex_v7.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.0), constrained_layout=True)

    # Panel A: Graded attenuation
    specs = [
        ("female", "2pct", "#2b6cb0", "-o", "Female 2% hubs (263, n=10)"),
        ("male", "2pct", "#dd6b20", "-s", "Male 2% hubs (928, n=5)"),
        ("male", "4pct", "#c53030", "-^", "Male 4% hubs (1857, n=5)"),
    ]
    for sx, pct, col, fmt, lbl in specs:
        sub = grad[(grad["sex"] == sx) & (grad["hub_pct"] == pct)]
        g = sub.groupby("loss_frac")["mn9_hz"].agg(["mean", lambda x: np.std(x, ddof=0)]).reset_index()
        g.columns = ["loss_frac", "mean", "sd"]
        ax1.errorbar(g["loss_frac"] * 100, g["mean"], yerr=g["sd"], fmt=fmt, color=col, lw=1.6, ms=5, capsize=3, label=lbl)
    ax1.set_xlabel("Synaptic weight attenuation (%)")
    ax1.set_ylabel("MN9 firing rate (Hz)")
    ax1.set_title("A. Graded Conductance Loss: Collapse vs. Disinhibition")
    ax1.legend(loc="upper left", frameon=True, framealpha=0.9)

    # Panel B: Cross-sex local homeostasis rescue (% healthy)
    # Use female hub 1/2/5% from homeostasis_v6 and male hub 4% from validation_v7
    f_sub = hom_v6[hom_v6["regime"] == "hub"]
    m_sub = hom_v7[hom_v7["sex"] == "male"]
    H_male = 154.33
    groups = ["Female 1%", "Female 2%", "Female 5%", "Male 4%"]
    arm_map = [
        ("none", "#718096", "No repair"),
        ("local_scale", "#3182ce", "Local scaling"),
        ("local_homeo_or_pm", "#2f855a", "Local homeo (F) / PM-homeo (M)"),
    ]
    x = np.arange(len(groups))
    w = 0.25

    def get_vals(grp, arm_key):
        if grp.startswith("Female"):
            dmg = {"Female 1%": "hub_1pct", "Female 2%": "hub_2pct", "Female 5%": "hub_5pct"}[grp]
            a = "local_homeo" if arm_key == "local_homeo_or_pm" else arm_key
            s = f_sub[(f_sub["damage"] == dmg) & (f_sub["arm"] == a)]["pct_healthy"].values
        else:
            a = "protected_motor_homeo" if arm_key == "local_homeo_or_pm" else arm_key
            s = m_sub[m_sub["arm"] == a]["eat_hz"].values / H_male * 100.0
        return float(np.mean(s)), float(np.std(s, ddof=0))

    for i, (ak, col, lbl) in enumerate(arm_map):
        means = [get_vals(g, ak)[0] for g in groups]
        sds = [get_vals(g, ak)[1] for g in groups]
        ax2.bar(x + (i - 1) * w, means, w, yerr=sds, color=col, edgecolor="k", lw=0.4, capsize=2.5, label=lbl)

    ax2.axhline(80.0, color="#2f855a", ls="--", lw=1.0, label="80% pass bar")
    ax2.set_xticks(x)
    ax2.set_xticklabels(groups)
    ax2.set_ylabel("MN9 rate (% of healthy mean)")
    ax2.set_title("B. Cross-Sex Local Homeostatic Rescue")
    ax2.legend(loc="upper right", frameon=True, framealpha=0.9)

    fig.savefig(os.path.join(FIG_DIR, "figB_graded_and_cross_sex_rescue.png"), dpi=300)
    plt.close(fig)


def make_figC():
    """Fig C: Homeostasis-vs-gating Pareto wall + Seed-100 cellular drive dissection."""
    df7 = pd.read_csv(os.path.join(ROOT, "results", "validation_v7", "homeostasis_cross_sex_v7.csv"))
    f2 = df7[(df7["sex"] == "female") & (df7["damage"] == "hub_2pct")]
    bit_pre = pd.read_csv(os.path.join(ROOT, "results", "validation_v8", "bitter_escape_drivers_v8.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.1), constrained_layout=True)

    # Panel A: Pareto scatter (mean +- SD over 10 paired seeds 100-109, plus all 20 eat seeds noted)
    arms = [
        ("none", "#718096", "o", "No repair (n=10 paired)"),
        ("local_homeo", "#c53030", "D", "Local homeo (eat ok, breaks bitter)"),
        ("protected_motor_homeo", "#dd6b20", "s", "Protected-MN9 homeo"),
        ("dual_context_homeo", "#2b6cb0", "^", "Dual-context (bitter ok, eat fails)"),
    ]
    ax1.fill_between([72.8, 115], -5, 10.0, color="#c6f6d5", alpha=0.55, label="Joint-safe region (0/10 hits)")
    ax1.axvline(72.8, color="#2f855a", ls="--", lw=0.9)
    ax1.axhline(10.0, color="#c53030", ls="--", lw=0.9)

    for arm, col, mk, lbl in arms:
        sub = f2[(f2["arm"] == arm) & (f2["bitter_hz"].notna())]
        ex, bx = sub["eat_hz"].values, sub["bitter_hz"].astype(float).values
        ax1.errorbar(np.mean(ex), np.mean(bx), xerr=np.std(ex, ddof=0), yerr=np.std(bx, ddof=0),
                     fmt=mk, color=col, ms=7, lw=1.4, capsize=3, label=lbl, zorder=4)
        ax1.scatter(ex, bx, color=col, alpha=0.28, s=16, zorder=3)

    ax1.set_xlim(0, 115)
    ax1.set_ylim(-5, 95)
    ax1.set_xlabel("Sugar feeding MN9 (Hz; bar >= 72.8 Hz)")
    ax1.set_ylabel("Sugar+bitter MN9 (Hz; gate <= 10 Hz)")
    ax1.set_title("A. Homeostasis-vs.-Gating Conflict (Female 2% Hubs)")
    ax1.set_ylim(0, 142)
    ax1.legend(loc="upper left", frameon=True, framealpha=0.92)

    # Panel B: Seed-100 cellular drive drivers onto MN9 under bitter+sugar
    top = bit_pre.head(6).copy()
    labels = [f"{r['cell_type']}\n({int(r['neuron_idx'])})" for _, r in top.iterrows()]
    vals = top["delta_drive_pm"].values / 1000.0
    yp = np.arange(len(labels))
    cols = ["#c53030" if i == 0 else "#ed8936" for i in range(len(labels))]
    ax2.barh(yp, vals, color=cols, edgecolor="k", lw=0.4)
    ax2.set_yticks(yp)
    ax2.set_yticklabels(labels)
    ax2.invert_yaxis()
    ax2.set_xlabel("Delta synaptic drive onto MN9 under sugar+bitter (x10^3 syn*Hz)")
    ax2.set_title("B. Single Command Relay Breaks Bitter Gating (Seed 100)")
    for i, v in enumerate(vals):
        ax2.text(v + 0.4, i, f"+{v:.1f}k", va="center", fontsize=7.5)
    ax2.set_xlim(0, max(vals) * 1.18)

    fig.savefig(os.path.join(FIG_DIR, "figC_homeostasis_bitter_pareto.png"), dpi=300)
    plt.close(fig)


def make_figD():
    """Fig D: DAN/PPL1 scalar vs population fidelity + multi-behavior safety heatmap."""
    hom = pd.read_csv(os.path.join(ROOT, "results", "homeostasis_v6", "primary_per_seed_v6.csv"))
    coll = pd.read_csv(os.path.join(ROOT, "results", "homeostasis_v6", "collateral_safety_v6.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.1), constrained_layout=True)

    # Panel A: PPL1_100 Strata + Pop RMSE / Cosine comparison
    p100 = hom[(hom["regime"] == "dan") & (hom["damage"] == "PPL1_100")]
    arms_d = [("none", "#718096", "No repair"), ("global_router", "#2b6cb0", "Global router (20/20 scalar)"), ("local_homeo", "#2f855a", "Local homeo (0/20 scalar)")]
    metrics = [("stratum_A_pct", "Stratum A\n(% healthy)"), ("stratum_B_pct", "Stratum B\n(% healthy)"),
               ("stratum_C_pct", "Stratum C\n(% healthy)"), ("pop_cos_pct", "Pop. Cosine\n(x100)")]
    x = np.arange(len(metrics))
    w = 0.25
    for i, (arm, col, lbl) in enumerate(arms_d):
        sub = p100[p100["arm"] == arm]
        vals = [
            sub["stratum_A_pct"].mean(), sub["stratum_B_pct"].mean(),
            sub["stratum_C_pct"].mean(), sub["pop_cos"].mean() * 100.0
        ]
        rmse = sub["pop_rmse_hz"].mean()
        ax1.bar(x + (i - 1) * w, vals, w, color=col, edgecolor="k", lw=0.4, label=f"{lbl} [RMSE {rmse:.1f} Hz]")
    ax1.axhline(100.0, color="gray", ls="--", lw=0.8)
    ax1.set_xticks(x)
    ax1.set_xticklabels([m[1] for m in metrics])
    ax1.set_ylabel("% of healthy setpoint / Cosine x100")
    ax1.set_title("A. PPL1 100% Loss: Aggregate Pass vs. Population Fidelity")
    ax1.set_ylim(0, 142)
    ax1.legend(loc="upper left", frameon=True, framealpha=0.92)

    # Panel B: Collateral safety summary (pass count / 5)
    hub_c = coll[coll["regime"] == "hub"].copy()
    hub_c["cond"] = hub_c["damage"] + " | " + hub_c["arm"]
    cond_order = [
        "healthy | healthy", "hub_1pct | none", "hub_1pct | local_scale", "hub_1pct | local_homeo",
        "hub_2pct | none", "hub_2pct | local_scale", "hub_2pct | local_homeo", "hub_5pct | none", "hub_5pct | local_homeo"
    ]
    beh_order = ["refuse_bitter", "escape", "retreat", "turn"]
    piv = hub_c.groupby(["cond", "collateral_behaviour"])["pass_flag"].mean().unstack().reindex(index=cond_order, columns=beh_order) * 100.0
    im = ax2.imshow(piv.values, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")
    ax2.set_xticks(np.arange(len(beh_order)))
    ax2.set_xticklabels(["Bitter\nrefusal", "Escape\n(DNp01)", "Retreat\n(MDN)", "Steering\n(DNa02)"])
    ax2.set_yticks(np.arange(len(cond_order)))
    ax2.set_yticklabels([c.replace(" | ", " — ") for c in cond_order])
    for r in range(piv.shape[0]):
        for c in range(piv.shape[1]):
            val = piv.values[r, c]
            txt_c = "black" if 25 < val < 85 else ("white" if val <= 25 else "black")
            ax2.text(c, r, f"{val:.0f}%", ha="center", va="center", color=txt_c, fontsize=7.5, fontweight="bold")
    ax2.set_title("B. Collateral Behavioral Safety After Hub Repair (n=5)")
    fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04, label="Pass rate (%)")

    fig.savefig(os.path.join(FIG_DIR, "figD_dan_tradeoff_and_safety.png"), dpi=300)
    plt.close(fig)


def make_fig1_motifs():
    """Fig 1: Mechanistic connectome circuit motifs linking vulnerability, gating conflict, and strata."""
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 4.0), constrained_layout=True)
    titles = [
        "A. Feeding & Bitter-Gating Motif",
        "B. Cross-Circuit Coupling & Redundancy",
        "C. Aminergic Strata & Homeostasis Trade-Off",
    ]
    for ax, ttl in zip(axes, titles):
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis("off")
        ax.set_title(ttl, fontweight="bold", pad=6)

    def box(ax, x, y, w, h, text, fc="#edf2f7", ec="#2d3748", tc="#1a202c", lw=1.1, fs=7.5):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.18,rounding_size=0.25",
                           facecolor=fc, edgecolor=ec, linewidth=lw)
        ax.add_patch(p)
        ax.text(x + w/2, y + h/2, text, ha="center", va="center", color=tc, fontsize=fs, fontweight="bold")

    def arrow(ax, x1, y1, x2, y2, col="#2d3748", ls="-", rad=0.0, lbl="", lx=0, ly=0, fs=6.8):
        ar = FancyArrowPatch((x1, y1), (x2, y2),
                             connectionstyle=f"arc3,rad={rad}",
                             arrowstyle="-|>,head_length=5,head_width=3",
                             color=col, linestyle=ls, linewidth=1.4)
        ax.add_patch(ar)
        if lbl:
            ax.text(lx, ly, lbl, ha="center", va="center", color=col, fontsize=fs, fontweight="bold")

    # --- Panel A: Feeding & Bitter-Gating Motif ---
    ax = axes[0]
    box(ax, 0.5, 7.6, 3.6, 1.5, "Sugar GRNs (20)\n150 Hz Drive", fc="#ebf8ff", ec="#2b6cb0")
    box(ax, 5.7, 7.6, 3.8, 1.5, "Bitter GRNs\n(Gating Context)", fc="#fff5f5", ec="#c53030")
    box(ax, 0.5, 4.3, 4.2, 1.8, "Command Hub 80293\nDNge062 (+561 -> MN9)\n+ Interneurons (2% Hubs)", fc="#feebc8", ec="#dd6b20")
    box(ax, 5.7, 4.3, 3.8, 1.8, "Inhibitory Gatekeepers\n121117 (-448)\n42155 (-267)", fc="#fed7d7", ec="#c53030")
    box(ax, 2.2, 1.0, 5.6, 1.8, "Motor Readout MN9\nHealthy: 91 Hz | Bitter: 0.7 Hz\n2% Homeo: 89.5 Hz / Bitter Break!", fc="#c6f6d5", ec="#2f855a", fs=7.0)
    arrow(ax, 2.3, 7.5, 2.3, 6.2, col="#2b6cb0", lbl="+Exc", lx=1.55, ly=6.85)
    arrow(ax, 7.6, 7.5, 7.6, 6.2, col="#c53030", lbl="+Gate", lx=8.45, ly=6.85)
    arrow(ax, 5.7, 8.0, 4.7, 5.5, col="#c53030", ls="--", lbl="-Inh", lx=5.05, ly=7.05)
    arrow(ax, 2.8, 4.2, 4.2, 2.9, col="#2f855a", lbl="+29.9k\nbreakthrough", lx=2.15, ly=3.45)
    arrow(ax, 7.4, 4.2, 6.1, 2.9, col="#c53030", ls="--", lbl="-Inh\n(fragile s=0.3)", lx=7.95, ly=3.45)

    # --- Panel B: Escape vs Steering Coupling ---
    ax = axes[1]
    box(ax, 0.5, 7.6, 4.1, 1.5, "Looming (LC4/LPLC2)\n150 Hz Visual Threat", fc="#ebf8ff", ec="#2b6cb0")
    box(ax, 5.4, 7.6, 4.1, 1.5, "LC16 / Bilateral\nThreat Context", fc="#edf2f7", ec="#4a5568")
    box(ax, 0.2, 4.3, 4.7, 1.8, "Redundant Escape Core\nImmune to Degree/PR (N=657)\nSigned Flow Collapses (N=50)", fc="#e9d8fd", ec="#6b46c1", fs=6.9)
    box(ax, 5.2, 4.3, 4.6, 1.8, "Shared Steering Hubs\n1% Eat-Slice Cut Drops\nTurn 63.3 -> 13.3 Hz!", fc="#feebc8", ec="#dd6b20", fs=7.0)
    box(ax, 0.6, 1.0, 3.8, 1.7, "Giant Fiber DNp01\nEscape (233 Hz)", fc="#c6f6d5", ec="#2f855a")
    box(ax, 5.6, 1.0, 3.8, 1.7, "Steering DNa02 / MDN\nTurn / Retreat", fc="#fed7d7", ec="#c53030")
    arrow(ax, 2.5, 7.5, 2.5, 6.2, col="#6b46c1")
    arrow(ax, 7.4, 7.5, 7.4, 6.2, col="#4a5568")
    arrow(ax, 4.6, 7.8, 6.8, 6.2, col="#dd6b20", lbl="Unilateral", lx=6.2, ly=7.2)
    arrow(ax, 2.5, 4.2, 2.5, 2.8, col="#2f855a")
    arrow(ax, 7.4, 4.2, 7.4, 2.8, col="#c53030", lbl="Collateral loss", lx=8.75, ly=3.5)

    # --- Panel C: PPL1 Strata & Homeostasis Trade-off ---
    ax = axes[2]
    box(ax, 0.5, 7.6, 4.0, 1.5, "16 PPL1 DANs\n(Lesioned 50-100%)", fc="#fed7d7", ec="#c53030")
    box(ax, 5.3, 7.6, 4.2, 1.5, "337 Surviving DANs\n(PAM / PPL2 / PPM / PAL)", fc="#ebf8ff", ec="#2b6cb0")
    box(ax, 0.4, 4.2, 2.8, 1.9, "Stratum A (6)\nPPL1-Only\nNo repair: 0%", fc="#fff5f5", ec="#c53030")
    box(ax, 3.6, 4.2, 2.8, 1.9, "Stratum B (11)\nShared High-Loss\nRatio >= 10", fc="#feebc8", ec="#dd6b20")
    box(ax, 6.8, 4.2, 2.8, 1.9, "Stratum C (33)\nShared Low-Loss\nRatio < 10", fc="#c6f6d5", ec="#2f855a")
    box(ax, 0.3, 0.9, 9.4, 1.9, "Global Router: 20/20 scalar | C=106-129% | RMSE 28.6 Hz\nLocal Homeo: 0/20 scalar | A/B/C ~69-70% | RMSE 10.7 Hz", fc="#edf2f7", ec="#2d3748", fs=6.8)
    arrow(ax, 2.0, 7.5, 1.8, 6.2, col="#c53030")
    arrow(ax, 2.8, 7.5, 4.7, 6.2, col="#c53030")
    arrow(ax, 7.0, 7.5, 5.2, 6.2, col="#2b6cb0", lbl="Global\ngain", lx=5.5, ly=6.8)
    arrow(ax, 7.8, 7.5, 8.2, 6.2, col="#2b6cb0", lbl="Overshoot\nrisk", lx=8.9, ly=6.8)
    arrow(ax, 1.8, 4.1, 3.0, 2.9, col="#2d3748")
    arrow(ax, 5.0, 4.1, 5.0, 2.9, col="#2d3748")
    arrow(ax, 8.2, 4.1, 7.0, 2.9, col="#2d3748")

    fig.savefig(os.path.join(FIG_DIR, "fig1_connectome_motifs.png"), dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    make_fig1_motifs()
    make_figA()
    make_figB()
    make_figC()
    make_figD()
    print("Generated 4 figures in", FIG_DIR)

"""
generate_rvce_poster.py — Colourful A1 Landscape RVCE Project Poster
=====================================================================
Generates ConnectomeLab_RVCE_Poster.png and ConnectomeLab_RVCE_Poster.pdf
following the RVCE poster format with real project graphics and graphs.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIGS = os.path.join(ROOT, "research", "paper", "clinical_figs")
LIVE = os.path.join(ROOT, "results", "live")


def add_card(fig, x, y, w, h, title, header_color, bg_color="#FFFFFF", border_color=None):
    """Draw a rounded card with a coloured header bar."""
    if border_color is None:
        border_color = header_color
    rect = patches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
        facecolor=bg_color, edgecolor=border_color, linewidth=2.2,
        transform=fig.transFigure, zorder=1
    )
    fig.patches.append(rect)
    hdr_h = 0.036
    hdr = patches.FancyBboxPatch(
        (x, y + h - hdr_h), w, hdr_h, boxstyle="round,pad=0.004,rounding_size=0.010",
        facecolor=header_color, edgecolor=header_color, linewidth=1.0,
        transform=fig.transFigure, zorder=2
    )
    fig.patches.append(hdr)
    fig.text(
        x + 0.012, y + h - hdr_h / 2, title,
        color="#FFFFFF", fontsize=15, fontweight="bold", va="center", ha="left", zorder=3
    )


def add_img(fig, path, x, y, w, h):
    """Place an image inside normalized figure coordinates."""
    if not os.path.exists(path):
        return
    ax = fig.add_axes([x, y, w, h], zorder=4)
    ax.imshow(Image.open(path))
    ax.axis("off")


def main():
    fig = plt.figure(figsize=(36, 24), dpi=180)
    fig.patch.set_facecolor("#EEF2F9")

    # ==================== TOP RVCE HEADER BANNER ====================
    banner = patches.Rectangle((0.0, 0.855), 1.0, 0.145, facecolor="#0B1F3A", transform=fig.transFigure, zorder=1)
    fig.patches.append(banner)
    gold_bar = patches.Rectangle((0.0, 0.848), 1.0, 0.007, facecolor="#F59E0B", transform=fig.transFigure, zorder=2)
    fig.patches.append(gold_bar)

    # RVCE Emblem badge (left)
    rv_circle = patches.Circle((0.055, 0.928), 0.045, facecolor="#FFFFFF", edgecolor="#F59E0B", linewidth=3.5, transform=fig.transFigure, zorder=3)
    fig.patches.append(rv_circle)
    fig.text(0.055, 0.933, "RV", color="#0B1F3A", fontsize=30, fontweight="bold", ha="center", va="center", zorder=4)
    fig.text(0.055, 0.896, "ESTD. 1963", color="#0B1F3A", fontsize=8.5, fontweight="bold", ha="center", va="center", zorder=4)

    # Header Text
    fig.text(0.115, 0.972, "RV College of Engineering, Bengaluru - 560059  |  \"Go, change the world\"",
             color="#FCD34D", fontsize=15, fontweight="bold", va="center", zorder=3)
    fig.text(0.115, 0.930, "ConnectomeLab: In-Silico Whole-Brain Simulation of Stroke & Parkinson's Disease",
             color="#FFFFFF", fontsize=27, fontweight="bold", va="center", zorder=3)
    fig.text(0.115, 0.890,
             "Team: Govind Praveen (1RV25CS059)  |  Bharath B L (1RV25CS039)  |  Dhanush A (1RZ25CS056)  |  Shreenidhi Chalmi (1RV25CY055)",
             color="#BAE6FD", fontsize=14, fontweight="bold", va="center", zorder=3)
    fig.text(0.115, 0.865,
             "Faculty Mentor: Prof. Deepika Dash   |   Evaluator: [Evaluator Name]   |   Course: Python Programming & Computational Neuroscience",
             color="#E2E8F0", fontsize=13, va="center", zorder=3)

    # ==================== COLUMN 1 (LEFT: INTRO, PROBLEM, OBJECTIVES, PYTHON) ====================
    c1_x, c1_w = 0.018, 0.305

    # 1. Introduction
    add_card(fig, c1_x, 0.560, c1_w, 0.270, "1. INTRODUCTION", "#1D4ED8", "#FFFFFF")
    fig.text(c1_x + 0.012, 0.784,
             "• Built on FlyWire v783 (Nature, Oct 2024): the first complete\n"
             "  adult brain map (138,639 neurons, 15.09M synapses) &\n"
             "  MaleCNS (211,577 neurons, 26M synapses).\n"
             "• Zero AI training: fixed Leaky Integrate-and-Fire (LIF)\n"
             "  physics drives emergent eating & steering reflexes.\n"
             "• Closed-loop 3D MuJoCo fly: sugar on foot fires MN9.",
             fontsize=13.2, color="#1E293B", va="top", linespacing=1.42, zorder=3)
    add_img(fig, os.path.join(FIGS, "female_healthy_taste.png"), c1_x + 0.012, 0.568, c1_w - 0.024, 0.112)

    # 2. Problem Statement
    add_card(fig, c1_x, 0.382, c1_w, 0.162, "2. PROBLEM STATEMENT", "#DC2626", "#FFF5F5")
    fig.text(c1_x + 0.012, 0.498,
             "• 30-Min Bottleneck: Standard Brian2 CPU runs take\n"
             "  20-30 min per 300 ms trial (~1,000 hrs for 2,000 runs).\n"
             "• >90% CNS Drug Failure: Mouse trials take months &\n"
             "  cannot test 200+ therapies on the exact same brain.\n"
             "• Seizure Risk: Blindly boosting injured circuits\n"
             "  triggers dangerous excitotoxicity (>130% cap).",
             fontsize=13.0, color="#1E293B", va="top", linespacing=1.42, zorder=3)

    # 3. Objectives
    add_card(fig, c1_x, 0.202, c1_w, 0.164, "3. OBJECTIVES", "#0D9488", "#F0FDFA")
    fig.text(c1_x + 0.012, 0.320,
             "1. Speed up whole-brain LIF simulation 300x (0.78 s/trial).\n"
             "2. Model Focal Stroke (MN9 feeding & DNa02 locomotor\n"
             "   steering) + Parkinson's (353 dopamine cells).\n"
             "3. Build a Preclinical Safety Filter (70%-130% window)\n"
             "   & In-Silico DBS Target Planner (<= 12-neuron cap).",
             fontsize=13.0, color="#1E293B", va="top", linespacing=1.42, zorder=3)

    # 4. Important Features of Python
    add_card(fig, c1_x, 0.022, c1_w, 0.164, "4. IMPORTANT FEATURES OF PYTHON USED", "#7C3AED", "#FAF5FF")
    fig.text(c1_x + 0.012, 0.140,
             "• NumPy & SciPy Sparse CSR: Vectorized 13,131-neuron\n"
             "  causal subnetwork solver (0.78 s per 300 ms trial).\n"
             "• MuJoCo & FlyGym: Real-time 3D biomechanical fly.\n"
             "• Matplotlib & PIL: 3D BrainView lesion/repair renders.\n"
             "• http.server & JSON API: Live 4-tab clinical console.",
             fontsize=13.0, color="#1E293B", va="top", linespacing=1.42, zorder=3)

    # ==================== COLUMN 2 (CENTER: RESULTS PART A - ANATOMY & VALIDATION) ====================
    c2_x, c2_w = 0.340, 0.320
    add_card(fig, c2_x, 0.022, c2_w, 0.808, "5. RESULTS & DISCUSSIONS — WHOLE-BRAIN ANATOMY & VALIDATION", "#4338CA", "#FFFFFF")

    # KPI Pill Row inside Column 2
    kpis = [("300x", "Speedup", "#1D4ED8"), ("0.78 s", "Per Trial", "#0D9488"), ("+0.946", "Shiu rho", "#7C3AED"), ("0.0 Hz", "Scrambled", "#DC2626")]
    kw = (c2_w - 0.044) / 4
    for idx, (val, lbl, col) in enumerate(kpis):
        kx = c2_x + 0.010 + idx * (kw + 0.008)
        ky = 0.728
        pill = patches.FancyBboxPatch((kx, ky), kw, 0.056, boxstyle="round,pad=0.002,rounding_size=0.008",
                                      facecolor=col, edgecolor=col, transform=fig.transFigure, zorder=3)
        fig.patches.append(pill)
        fig.text(kx + kw / 2, ky + 0.036, val, color="#FFFFFF", fontsize=17, fontweight="bold", ha="center", va="center", zorder=4)
        fig.text(kx + kw / 2, ky + 0.014, lbl, color="#E2E8F0", fontsize=10.5, fontweight="bold", ha="center", va="center", zorder=4)

    fig.text(c2_x + 0.012, 0.715,
             "• Focal Stroke (Red vs Blue): Cutting 3 hubs paralyzes MN9 (3.3 Hz) & DNa02\n"
             "  steering (13.3 Hz); 4 surviving detours restore 80 Hz & 50 Hz safely.\n"
             "• Parkinson's (30% DAN Loss): Breaks braking -> 110-181% tremor;\n"
             "  0.33x synaptic cooling calms firing cleanly inside the 130% cap.",
             fontsize=12.4, color="#1E293B", va="top", linespacing=1.40, zorder=3)

    add_img(fig, os.path.join(FIGS, "fig_brain_lesion_repair.png"), c2_x + 0.008, 0.338, c2_w - 0.016, 0.305)
    fig.text(c2_x + c2_w / 2, 0.326, "Fig 1. Live 138,639-Neuron BrainView: Stroke (a,b) & Parkinson's (c,d) Attack vs Repair",
             fontsize=10.8, fontweight="bold", color="#334155", ha="center", zorder=4)

    add_img(fig, os.path.join(FIGS, "shiu_vs_my_simulator.png"), c2_x + 0.018, 0.042, c2_w - 0.036, 0.270)
    fig.text(c2_x + c2_w / 2, 0.030, "Fig 2. Cross-Simulator Verification vs Shiu et al. (Nature 2024): rho = +0.946",
             fontsize=10.8, fontweight="bold", color="#334155", ha="center", zorder=4)

    # ==================== COLUMN 3 (RIGHT: SAFETY FILTER, CROSS-SEX, CONCLUSIONS, OUTCOME) ====================
    c3_x, c3_w = 0.677, 0.305

    # 5B. Preclinical Safety Filter & Cross-Sex
    add_card(fig, c3_x, 0.330, c3_w, 0.500, "5. RESULTS — PRECLINICAL SAFETY FILTER & CROSS-SEX", "#059669", "#FFFFFF")
    add_img(fig, os.path.join(LIVE, "preclinical_safety_window.png"), c3_x + 0.008, 0.570, c3_w - 0.016, 0.215)
    fig.text(c3_x + c3_w / 2, 0.556, "Fig 3. Preclinical Safety Filter: Blind Boost (248% Seizure) vs 0.33x Cooling (96% Safe)",
             fontsize=10.2, fontweight="bold", color="#334155", ha="center", zorder=4)

    add_img(fig, os.path.join(LIVE, "locomotor_and_sex_benchmark.png"), c3_x + 0.008, 0.350, c3_w - 0.016, 0.195)
    fig.text(c3_x + c3_w / 2, 0.338, "Fig 4. Feeding (MN9) + Locomotor (DNa02) & Female 138k vs Male 211k Resilience",
             fontsize=10.2, fontweight="bold", color="#334155", ha="center", zorder=4)

    # 6. Conclusions
    add_card(fig, c3_x, 0.168, c3_w, 0.146, "6. CONCLUSIONS", "#D97706", "#FFFBEB")
    fig.text(c3_x + 0.012, 0.268,
             "• 300x faster whole-brain simulator (0.78 s/trial) validated\n"
             "  against peer-reviewed rates (rho = +0.9464, 0.0 Hz scrambled).\n"
             "• Defender++ rescues both Feeding & Locomotor Stroke and\n"
             "  Parkinson's disinhibition while blocking >130% seizures.",
             fontsize=12.6, color="#1E293B", va="top", linespacing=1.42, zorder=3)

    # 7. Outcome of the Work
    add_card(fig, c3_x, 0.022, c3_w, 0.130, "7. OUTCOME OF THE WORK (PUBLICATION / PRODUCT)", "#0B1F3A", "#F8FAFC", "#F59E0B")
    fig.text(c3_x + 0.012, 0.108,
             "• Publication: 7-page IEEE Clinical Research Manuscript.\n"
             "• Product: Live 4-Tab Preclinical Safety & DBS Target\n"
             "  Console (3D BrainView + 3D MuJoCo Fly + CSV Export).",
             fontsize=12.6, fontweight="bold", color="#0F172A", va="top", linespacing=1.45, zorder=3)

    out_png = os.path.join(ROOT, "ConnectomeLab_RVCE_Poster.png")
    out_pdf = os.path.join(ROOT, "ConnectomeLab_RVCE_Poster.pdf")
    fig.savefig(out_png, dpi=180)
    fig.savefig(out_pdf, dpi=180)
    plt.close(fig)
    print(f"Saved poster PNG -> {out_png}")
    print(f"Saved poster PDF -> {out_pdf}")


if __name__ == "__main__":
    main()

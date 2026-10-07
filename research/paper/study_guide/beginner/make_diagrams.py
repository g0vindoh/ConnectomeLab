"""Simple teaching diagrams for the beginner's edition of the study guide (all drawn here, no data needed except
the LIF example, which uses the project's model equations with toy inputs)."""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, FancyArrowPatch, Ellipse

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams"); os.makedirs(OUT, exist_ok=True)
NAVY, BLUE, GREEN, RED, ORANGE, GREY = "#1F2D5C", "#2E86C1", "#1E8E3E", "#C0392B", "#E67E22", "#7F8C8D"
plt.rcParams.update({"font.size": 12, "font.family": "DejaVu Sans"})


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=180, bbox_inches="tight", facecolor="white"); plt.close(fig)


# 1. a neuron: dendrites -> soma -> axon -> synapse
fig, ax = plt.subplots(figsize=(10, 3.2)); ax.set_xlim(0, 10); ax.set_ylim(0, 3.2); ax.axis("off")
for a in np.linspace(-0.9, 0.9, 6):
    ax.plot([0.4, 1.6], [1.6 + a, 1.6 + a * 0.2], color=BLUE, lw=3)
ax.add_patch(Circle((2.1, 1.6), 0.55, color=NAVY))
ax.plot([2.65, 7.6], [1.6, 1.6], color=GREEN, lw=5)
for a in (-0.5, 0, 0.5): ax.plot([7.6, 8.2], [1.6, 1.6 + a], color=GREEN, lw=3)
for a in (-0.5, 0, 0.5): ax.add_patch(Circle((8.3, 1.6 + a), 0.1, color=ORANGE))
ax.add_patch(Ellipse((9.3, 1.6), 1.0, 1.6, color="#D6EAF8"))
ax.text(9.3, 1.6, "next\nneuron", ha="center", va="center", fontsize=10, color=NAVY)
ax.text(0.9, 2.9, "Dendrites\n(receive)", ha="center", color=BLUE, fontweight="bold")
ax.text(2.1, 0.55, "Cell body\n(adds up)", ha="center", color=NAVY, fontweight="bold")
ax.text(5.1, 2.0, "Axon (sends the spike)", ha="center", color=GREEN, fontweight="bold")
ax.text(8.3, 0.5, "Synapses", ha="center", color=ORANGE, fontweight="bold")
ax.add_patch(FancyArrowPatch((3.3, 1.15), (6.9, 1.15), arrowstyle="->", mutation_scale=20, color=GREY))
ax.text(5.1, 0.75, "signal travels this way", ha="center", color=GREY, fontsize=10)
save(fig, "d1_neuron.png")

# 2. LIF voltage trace (the project's equations, toy input)
dt, tm, ts, vr, vt = 0.1, 20.0, 5.0, -52.0, -45.0
T = np.arange(0, 120, dt); v = vr; g = 0.0; vs, spikes = [], []
rng = np.random.default_rng(3); refr = 0
for t in T:
    if 20 < t < 90 and rng.random() < 0.06: g += 4.0
    if refr > 0: refr -= dt
    else: v += dt / tm * (vr - v + g)
    g *= np.exp(-dt / ts)
    if v > vt: spikes.append(t); vs.append(10.0); v = vr; refr = 2.2
    else: vs.append(v)
fig, ax = plt.subplots(figsize=(10, 3.6))
ax.plot(T, vs, color=NAVY, lw=1.6)
ax.axhline(vt, color=RED, ls="--"); ax.text(1, vt + 1.5, "threshold  -45 mV", color=RED)
ax.axhline(vr, color=GREY, ls=":"); ax.text(1, vr - 4, "rest  -52 mV", color=GREY)
ax.axvspan(20, 90, color=GREEN, alpha=0.08); ax.text(55, 14, "input switched ON", ha="center", color=GREEN)
ax.set_ylim(-60, 20); ax.set_xlabel("time (ms)"); ax.set_ylabel("voltage (mV)")
ax.set_title("One model neuron: voltage climbs with input, spikes at the threshold, then resets", fontsize=12)
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
save(fig, "d2_lif_trace.png")

# 3. a tiny network: excitation vs inhibition
fig, ax = plt.subplots(figsize=(10, 3.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 3.6); ax.axis("off")
nodes = {"Input\n(eye)": (1, 1.8), "Driver A": (4, 2.8), "Driver B": (4, 1.8), "Brake\n(inhibitory)": (4, 0.6), "Output\n(command)": (8, 1.8)}
for name, (x, y) in nodes.items():
    c = RED if "Brake" in name else (GREEN if "Output" in name else NAVY)
    ax.add_patch(Circle((x, y), 0.48, color=c)); ax.text(x, y, name, ha="center", va="center", color="white", fontsize=9, fontweight="bold")
for a, b, col, lab in (("Input\n(eye)", "Driver A", BLUE, "+"), ("Input\n(eye)", "Driver B", BLUE, "+"),
                       ("Driver A", "Output\n(command)", BLUE, "+ 20 synapses"), ("Driver B", "Output\n(command)", BLUE, "+ 12 synapses"),
                       ("Brake\n(inhibitory)", "Output\n(command)", RED, "− 15 synapses")):
    (x1, y1), (x2, y2) = nodes[a], nodes[b]
    ax.add_patch(FancyArrowPatch((x1 + 0.5, y1), (x2 - 0.5, y2), arrowstyle="-|>", mutation_scale=18, color=col, lw=2))
    if lab != "+": ax.text(5.3, {"+ 20 synapses": 2.75, "+ 12 synapses": 1.95, "− 15 synapses": 0.3}[lab], lab, color=col, fontsize=10, fontweight="bold")
save(fig, "d3_network.png")

# 4. seeds: search vs verify
fig, ax = plt.subplots(figsize=(10, 2.4)); ax.set_xlim(0, 26); ax.set_ylim(0, 2.4); ax.axis("off")
for s_ in range(1, 26):
    if 9 <= s_ <= 10: continue
    col = BLUE if s_ <= 3 else (NAVY if s_ <= 8 else GREEN)
    ax.add_patch(FancyBboxPatch((s_ - 0.45, 0.9), 0.9, 0.9, boxstyle="round,pad=0.02", color=col)); ax.text(s_, 1.35, str(s_), ha="center", va="center", color="white", fontsize=9)
ax.text(2, 0.5, "1-3: quick tries", ha="center", color=BLUE, fontsize=10)
ax.text(6, 0.1, "4-8: must also pass", ha="center", color=NAVY, fontsize=10)
ax.text(18, 0.45, "seeds 11-25: the final exam (never seen during the search)", ha="center", color=GREEN, fontsize=10)
ax.text(13, 2.15, "Search on the left, verify on the right", ha="center", fontsize=12, fontweight="bold")
save(fig, "d4_seeds.png")

# 5. permutation test picture
rng = np.random.default_rng(0); null = rng.normal(0.0005, 0.004, 10000).clip(0)
fig, ax = plt.subplots(figsize=(10, 3.4))
ax.hist(null, bins=np.linspace(0, 0.27, 110), color=GREY, alpha=0.9, label="10,000 shuffles (pure chance)")
ax.annotate("all 10,000 chance results\nare piled up down here", xy=(0.006, 2000), xytext=(0.06, 3800), arrowprops=dict(arrowstyle="->", color=GREY), color=GREY)
ax.axvline(0.25, color=RED, lw=3, label="our real result (0.25)")
ax.set_xlabel("overlap between attacks in two flies (Jaccard)"); ax.set_ylabel("how often")
ax.set_xlim(-0.01, 0.27); ax.legend(frameon=False)
ax.set_title("Permutation test: chance almost never comes close to the real result", fontsize=12)
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
save(fig, "d5_permutation.png")

# 6. red team / blue team story
fig, ax = plt.subplots(figsize=(10, 2.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 2.6); ax.axis("off")
steps = [("Healthy", "output 233 Hz\nbehaviour ON", GREEN), ("Red team attacks", "switch on 3 brakes\noutput 0 Hz", RED),
         ("Blue team repairs", "boost 5 survivors\noutput back to 200 Hz", BLUE), ("Referee checks", "15 unseen seeds\nSOLID / MARGINAL / FAIL", NAVY)]
for k, (h, b, c) in enumerate(steps):
    x = 0.2 + k * 2.5
    ax.add_patch(FancyBboxPatch((x, 0.5), 2.1, 1.6, boxstyle="round,pad=0.05", color=c))
    ax.text(x + 1.05, 1.65, h, ha="center", color="white", fontweight="bold"); ax.text(x + 1.05, 0.95, b, ha="center", color="white", fontsize=9.5)
    if k < 3: ax.add_patch(FancyArrowPatch((x + 2.15, 1.3), (x + 2.45, 1.3), arrowstyle="-|>", mutation_scale=16, color=GREY))
ax.text(5, 0.15, "(illustrative numbers)", ha="center", color=GREY, fontsize=9)
save(fig, "d6_story.png")
print("diagrams in", OUT)

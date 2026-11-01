# AGENTS.md — Antigravity Context & System Directives

This document provides complete operational, architectural, and behavioral context for **Antigravity** (and any other AI coding assistant or subagent) operating within the **ConnectomeLab** workspace.

---

## 1. Project Mission & Identity

**ConnectomeLab** (encompassing **NeuroRedTeam**) is a computational neuroscience and embodied biomechanics platform built on the world's first complete adult animal brain connectomes:
1. **Female Drosophila melanogaster (FlyWire v783, Nature October 2024)**: 138,639 neurons, 15,091,983 physical synapses (`data/female_flywire/`).
2. **Male Drosophila melanogaster (MaleCNS v1.0, Google / Janelia, Sep 2026)**: 211,577 neurons, ~26,000,000 synapses including the ventral nerve cord (`data/male_malecns/`).

### Core Accomplishments
* **300× High-Performance Simulator**: Replaced the 20–30 minute per-trial Brian2 CPU simulator from *Shiu et al., Nature 2024* with a vectorized, sparse-matrix Leaky Integrate-and-Fire (LIF) engine in Python/NumPy/SciPy that simulates 300 ms of whole-brain biological dynamics in **0.7 seconds**.
* **Validated Biological Emergence**: Stimulating 20 sugar gustatory neurons (`SUGAR_IDS`) at 100 Hz causes feeding motor neuron **MN9** (`720575940660219265`) to automatically fire at **76.0 ± 4.4 Hz** (matching peer-reviewed literature with Spearman $\rho = +0.9464$). Scrambled connectomes yield **0.0 Hz**, proving behavior is purely emergent from evolved physical topology.
* **Closed-Loop Embodied 3D Fly**: Coupled the connectome to a 3D biomechanical fly in MuJoCo physics (`virtual_fly/`). Physical foot collisions with sugar activate the connectome, which fires MN9, actuating the 3D proboscis mouthparts into the food.
* **Neuro-Red Teaming**: Adversarial agents locate minimal biological attacks (2-neuron inhibition blocks feeding; 1-neuron injection forces feeding) and algorithmic defenders restore function via synaptic plasticity.
* **Live Interactive Suite**: Full CLI presenter (`validation/live_demo.py --present`), a browser-based real-time dashboard (`validation/run_dashboard.py`), and a widescreen slide deck (`ConnectomeLab_Live_Presentation.pptx`).

---

## 2. Environment & System Rules for Antigravity

### Platform & Tooling
* **OS**: Windows 11.
* **Python Runtime**: Python 3.14.3. Always invoke using the `py` launcher in PowerShell (e.g., `py validation/live_demo.py`).
* **Terminal Sandbox**: Standard sandbox isolates external Python binaries. When running commands that require the local Python environment, run with `BypassSandbox: true`.
* **Windows Console Encoding**: Windows console defaults to cp1252. Any script printing to stdout must reconfigure encoding or fallback safely:
  ```python
  if hasattr(sys.stdout, "reconfigure"):
      sys.stdout.reconfigure(encoding="utf-8", errors="replace")
  ```

### Absolute Scientific & Behavioral Constraints
1. **Zero Hardcoding**: Never fake or hardcode simulation outputs, firing rates, trial times, or correlation metrics. All numbers displayed in tables, cards, or takeaways must be 100% computed dynamically from live simulations or loaded baseline CSVs.
2. **Preserve Benchmark Baselines**: Never modify or overwrite baseline benchmark results in `results/validation/` or existing scripts in `neuroredteam/` and `simulator/`. All live runs must write exclusively to `results/live/`.
3. **Never Print p-values**: When reporting comparisons, use descriptive statistics (mean ± SD, percentage difference, Spearman correlation $\rho$, Jaccard overlap). Do not emit p-values.
4. **Honest Reporting of Divergence**: If live numbers differ slightly from baseline (e.g., due to different seeds or subnetwork caching), report the difference transparently.
5. **Preserve Comments & Docstrings**: When editing files, maintain documentation integrity across the codebase.

---

## 3. Codebase Architecture & Key Files

```
ConnectomeLab/
├── AGENTS.md                          # This file (Antigravity operational context)
├── HANDOFF.md                         # Detailed project handoff & technical log
├── README.md                          # Repository homepage & executive guide
├── TESTING_AND_VALIDATION.md          # Guide to all 17 testing & validation files
├── ConnectomeLab_Live_Presentation.pptx # Widescreen 7-slide presentation deck
│
├── validation/                        # Live presentation & validation suite
│   ├── live_demo.py                   # 5-step live demonstration engine (--present, --seed_base)
│   ├── run_dashboard.py               # Local HTTP web server (port 8050)
│   └── web/                           # Modern browser GUI (index.html, style.css, app.js)
│
├── virtual_fly/                       # 3D Embodied Biomechanical Simulation (MuJoCo/FlyGym)
│   ├── body.py                        # Kinematic & joint actuation (proboscis, legs)
│   ├── demo.py                        # Headless/video runner (healthy, attacked, repaired)
│   ├── live.py                        # Interactive real-time 3D viewer
│   └── out/                           # Rendered split-screen demonstration MP4s
│
├── neuroredteam/                      # Attack, defense, and fragility atlas
│   ├── brain.py                       # High-performance Brain class (LIF simulation)
│   ├── behaviours.py                  # Formal behavior definitions (eat, escape, refuse_bitter)
│   ├── agents.py                      # Attacker (greedy, search, brake) & Defender (plasticity)
│   ├── run_redteam.py                 # Single-behaviour pipeline runner
│   ├── batch.py                       # Multi-seed fragility atlas generator
│   └── atlas/                         # JSON and CSV atlas entries for female & male
│
├── simulator/                         # Baseline reproduction scripts
│   ├── sugar_test.py                  # Full-brain reproduction of Shiu et al. (Nature 2024)
│   ├── lesion_test.py                 # Targeted wiring ablation tests
│   └── compare_brian2.py              # Cross-simulator accuracy verification
│
├── flappy/                            # Connectome reservoir computing experiment
│   ├── live_flappy.py                 # Interactive Flappy Bird played by 3,000 fly neurons
│   └── flappy_fly.py                  # Real vs scrambled reservoir comparison
│
└── results/
    ├── live/                          # Live demo outputs (my_rates_live.csv, rate_sweep.csv, PNGs)
    │   └── WHAT_YOU_WILL_SEE.md       # Exact step-by-step cheatsheet for live demo
    └── validation/                    # Saved peer-reviewed benchmarks (shiu_rates.csv, etc.)
```

---

## 4. How the Biological Simulation Works

### Leaky Integrate-and-Fire (LIF) Equations
The simulation implements the biophysical model established by *Shiu et al., Nature 2024*:
$$\tau_m \frac{dV_i}{dt} = -(V_i - V_0) + \sum_j W_{ij} S_j(t - \Delta) + I_{\text{stim}}(t)$$

* **Resting potential ($V_0$)**: $-52\text{ mV}$
* **Firing threshold ($V_{\text{th}}$)**: $-45\text{ mV}$
* **Membrane time constant ($\tau_m$)**: $20\text{ ms}$
* **Synaptic decay constant ($\tau_s$)**: $5\text{ ms}$
* **Refractory period ($t_{\text{ref}}$)**: $2.2\text{ ms}$
* **Synaptic axonal delay ($\Delta$)**: $1.8\text{ ms}$
* **Unit synaptic weight**: $0.275\text{ mV}$ per physical synapse
* **Dale’s Principle**: Glutamatergic and GABAergic neurons are strictly inhibitory (negative weights); all others are excitatory (positive weights).

### Speedup Innovation: Subnetwork Extraction
Full whole-brain matrices ($138,639 \times 138,639$) require excessive memory and overhead. `neuroredteam/brain.py` dynamically extracts the **depth-3, $\ge 5$ synapse causal subnetwork** from the stimulus set (13,131 neurons for sugar feeding). 
* Full-brain MN9 rate: $76.0\text{ Hz}$ in $0.78\text{ s}$ per trial.
* Pearson / Spearman correlation with full 138k brain: $\rho > 0.94$.
* Mathematically identical to full brain for all neurons downstream of the stimulus.

---

## 5. Embodied 3D Control Relay

```
[3D World: MuJoCo Physics]
       │  (1. Collision: Front leg touches sugar mesh)
       ▼
[Sensory Ingestion] 
       │  (Generates 100 Hz Poisson spike trains to 20 Gr64f sugar GRNs)
       ▼
[ConnectomeLab Brain]
       │  (Electricity propagates through 13,131 biological neurons in 0.7 s)
       ▼
[Motor Output Readout]
       │  (Neuron ID 720575940660219265 / MN9 fires at 76 Hz)
       ▼
[Physical Actuator: virtual_fly/body.py]
          (Calculates torque on rostrum & haustellum joints -> proboscis extends into food)
```

---

## 6. How to Run Key Tools

| Purpose | Command | Notes |
| :--- | :--- | :--- |
| **Interactive Presenter Mode** | `py validation/live_demo.py --present` | Pauses before each step, prints plain-English explanations and live computed takeaways. |
| **Custom Seed Validation** | `py validation/live_demo.py --seed_base 20` | Verifies robustness across seeds 20–24. |
| **Interactive Web Dashboard** | `py validation/run_dashboard.py` | Starts HTTP server at `http://localhost:8050` with live simulation triggers & slide deck. |
| **3D Embodied Fly Demo** | `py virtual_fly/demo.py --sex female` | Runs 3D MuJoCo simulation comparing healthy, attacked, and repaired fly. |
| **Flappy Bird Connectome** | `py flappy/live_flappy.py` | Plays Flappy Bird driven by 3,000 real fly neurons in real time. |
| **Unit Test Suite** | `py -m pytest tests/` | Runs all automated unit tests across simulator and agents. |

---

## 7. Evaluator Guidance (Presentation Strategy)

When explaining to evaluators who reject overly complex or hype-heavy proposals:
1. **Start with the Alien Computer Analogy**: We have the physical blueprint of a biological machine from an electron microscope scan. If we plug in electricity, will it do something meaningful without any code?
2. **The Groundbreaking Nature Paper**: *Shiu et al. (Nature 2024)* proved that stimulating sugar neurons causes the feeding motor neuron (MN9) to fire automatically. **No AI was trained, no loss function was optimized, and no code was written to eat.** Behavior is an emergent property of biological wiring.
3. **Our Innovation**: Their simulation took 30 minutes for a single bite. We made it run in **0.7 seconds** (300× faster), connected it to a physical 3D fly that extends its mouth, and built a system to break and repair damaged circuits.
4. **The Undeniable Proof**: When we scramble the wiring (keeping weight distributions and Dale's principle identical), MN9 drops to **0.0 Hz**. The fly starves. This mathematically proves the behavior is not hardcoded or accidental.

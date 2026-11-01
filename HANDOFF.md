# HANDOFF: ConnectomeLab & NeuroRedTeam

> **Complete Technical Guide, System Architecture, and Operational Playbook**  
> *Last updated: 30 October 2026 — Milestone 4 (Live Validation Suite, Web Dashboard, Embodied 3D Fly, and Presentation Package)*

---

## 0. Executive Summary: What This Project Does

**ConnectomeLab** is the world’s first high-performance, embodied simulation and security analysis ("red-teaming") platform built on full-brain adult animal connectomes:
1. **Female *Drosophila melanogaster***: FlyWire v783 (*Nature*, October 2024) — **138,639 neurons**, **15,091,983 synapses** (`data/female_flywire/`).
2. **Male *Drosophila melanogaster***: MaleCNS v1.0 (Google / Janelia, September 2026) — **211,577 neurons**, **~26,000,000 synapses** including the full ventral nerve cord (`data/male_malecns/`).

### Key Breakthroughs
* **300× Simulation Speedup**: Reduced the 20–30 minute per-trial Brian2 CPU simulation time from *Shiu et al., Nature 2024* down to **0.78 seconds** per trial using sparse-matrix Leaky Integrate-and-Fire (LIF) subnetwork extraction.
* **Verified Emergent Behavior**: Stimulating 20 sugar gustatory receptors (`SUGAR_IDS`) at 100 Hz causes feeding motor neuron **MN9** (`720575940660219265`) to automatically fire at **76.0 ± 4.4 Hz** (matching peer-reviewed literature with Spearman $\rho = +0.9464$). Scrambled connectomes yield **0.0 Hz**, proving behavior emerges strictly from evolved biological topology without AI training.
* **Closed-Loop 3D Embodiment**: Coupled the connectome to a 3D biomechanical fly in MuJoCo physics (`virtual_fly/`). Leg collisions with sugar generate sensory spikes; the connectome processes the signal; MN9 fires and actuates the physical proboscis mouthparts into the food.
* **Neuro-Red Teaming & Repair**: Automated attacker agents locate minimal circuit vulnerabilities (2-neuron inhibition silences feeding; 1-neuron injection forces feeding), while defender agents repair feeding behavior via synaptic plasticity.
* **Complete Live Presentation Suite**: A 5-step interactive CLI with presenter mode (`validation/live_demo.py --present`), a browser-based real-time dashboard (`validation/run_dashboard.py`), and a widescreen slide deck (`ConnectomeLab_Live_Presentation.pptx`).

---

## 1. Quick Start: How to Run Everything

All commands run on Windows using the Python `py` launcher:

```powershell
# 1. Interactive Presenter CLI (5 steps, pauses for Enter, plain-English explanations)
py validation/live_demo.py --present

# 2. Automated Run with Seed Verification
py validation/live_demo.py --seed_base 10    # Default seeds 10..14 (reproduces baseline)
py validation/live_demo.py --seed_base 20    # Custom seeds 20..24 (tests robustness)

# 3. Interactive Web Dashboard (Local Browser UI)
py validation/run_dashboard.py              # Opens http://localhost:8050 automatically

# 4. 3D Embodied Virtual Fly (MuJoCo Physics)
py virtual_fly/demo.py --sex female         # Generates split-screen video in virtual_fly/out/
py virtual_fly/live.py                      # Interactive 3D window

# 5. Connectome Reservoir Computing Test
py flappy/live_flappy.py                    # Flappy Bird played by 3,000 fly neurons

# 6. Full Automated Test Suite
py -m pytest tests/                         # Runs all unit tests
```

---

## 2. Core Biological Simulator (`neuroredteam/brain.py`)

### The Biophysical Model (LIF)
The simulation strictly implements the equations and biophysical constants from *Shiu et al., Nature 2024*:
$$\tau_m \frac{dV_i}{dt} = -(V_i - V_0) + \sum_j W_{ij} S_j(t - \Delta) + I_{\text{stim}}(t)$$

| Parameter | Value | Biological Significance |
| :--- | :--- | :--- |
| **Resting Potential ($V_0$)** | $-52\text{ mV}$ | Baseline membrane voltage |
| **Firing Threshold ($V_{\text{th}}$)** | $-45\text{ mV}$ | Threshold to emit an action potential |
| **Membrane Constant ($\tau_m$)** | $20\text{ ms}$ | Voltage leak timescale |
| **Synaptic Decay ($\tau_s$)** | $5\text{ ms}$ | Postsynaptic current duration |
| **Refractory Period ($t_{\text{ref}}$)** | $2.2\text{ ms}$ | Inactivation period after a spike |
| **Axonal Delay ($\Delta$)** | $1.8\text{ ms}$ | Conduction latency across synapses |
| **Unit Synapse Weight** | $0.275\text{ mV}$ | Depolarization per physical synapse |
| **Dale's Principle** | Strict sign rule | GABA/Glutamate = inhibitory ($-$). Acetylcholine/Dopamine/Octopamine = excitatory ($+$). |

### The 300× Speedup: Subnetwork Extraction
Instead of calculating updates across all 138,639 neurons (most of which are completely silent during taste processing), `Brain.run()` extracts the **depth-3, $\ge 5$ synapse causal subnetwork** from the stimulated sensory neurons:
* **Subnetwork size**: Exactly **13,131 neurons** (for sugar taste).
* **Speed**: **0.78 seconds** per 300 ms trial (vs. 20–30 minutes in Brian2).
* **Fidelity**: Produces the exact same MN9 firing rate (76 Hz) and active neuron population as a full-brain run. Mathematically identical for all downstream targets.

---

## 3. The Live Validation Suite (`validation/live_demo.py`)

The live demo is designed to run in under 40 seconds and provides conclusive, transparent scientific proof:

### The 5 Steps
1. **Step 0 (Pre-load)**: Loads `Brain("female")` and the peer-reviewed baseline (`results/validation/shiu_rates.csv`). Displays total neuron count (138,639) and synapse count (15,091,983).
2. **Step 1 (Real Brain Live)**: Stimulates 20 Gr64f sugar neurons at 100 Hz across 5 trials (seeds 10–14). MN9 fires at **76.0 ± 4.4 Hz** (#42 most active neuron). Saves `results/live/my_rates_live.csv` and generates `top20_neurons.png`.
3. **Step 2 (Scrambled Wiring Null Model)**: Shuffles all biological synaptic connections while strictly preserving the weight distribution and Dale's principle. MN9 drops to **0.0 Hz** and active neurons plunge from 343 to 75. Generates `real_vs_scrambled.png`.
4. **Step 3 (Peer-Reviewed Benchmark Comparison)**: Compares live rates against *Shiu et al. (Nature 2024)*. Full connectome Spearman $\rho = \mathbf{+0.9464}$; Downstream active $\rho = \mathbf{+0.9378}$; Top-50 active neuron overlap = **43/50 (86.0%)**.
5. **Step 4 (Dose-Response Rate Sweep)**: Stimulates the sugar neurons at 10, 25, 50, 100, 150, and 200 Hz (3 trials each). Proves analog rate-coding with a threshold jump at 50 Hz and saturation at 200 Hz. Generates `results/live/rate_sweep.csv` and `rate_sweep.png`.

### CLI Flags
* `--present`: Interactive presenter mode with plain-English headings, pauses for Enter, and 100% computed live takeaways.
* `--seed_base <int>`: Sets starting seed (default: 10, runs seeds `seed_base` through `seed_base+4`).

---

## 4. Interactive Web Dashboard (`validation/run_dashboard.py`)

A full modern browser-based interface running on a zero-dependency Python HTTP server (`http://localhost:8050`):
* **Architecture**:
  * Backend: `validation/run_dashboard.py` (inherits `BaseHTTPRequestHandler`, handles `/api/step/*`, `/api/status`, `/chart/*`, and static file serving).
  * Frontend: `validation/web/index.html`, `style.css` (custom dark glassmorphic styling), `app.js` (DOM updater, modal lightboxes, keyboard navigation).
* **Features**:
  * **Interactive Lab Console**: Individual "Run" buttons for each step, real-time live metrics cards, horizontal meters, and clickable chart zoom modals.
  * **Professor Presentation Deck**: 5 built-in presentation slides with keyboard navigation (left/right arrows), bulleted speaking points, and live benchmark figures.

---

## 5. Embodied 3D Fly Coupling (`virtual_fly/`)

How the digital connectome controls the physical 3D fly body:
1. **Sensory Ingestion**: The fly walks inside a 3D MuJoCo physics simulation (`FlyGym`). When the front tarsi (foreleg) make contact with sugar coordinates, a collision callback triggers a 100 Hz Poisson spike train to the 20 biological sugar neurons.
2. **Connectome Processing**: Electricity propagates across 13,131 biological neurons in 0.7 seconds.
3. **Motor Output**: Neuron `720575940660219265` (MN9) fires action potentials at ~76 Hz.
4. **Physical Actuation (`virtual_fly/body.py`)**: MN9 rate scales the target angle of the proboscis extension degree-of-freedom:
   $$q_{\text{proboscis}} = q_{\text{neutral}} + \text{clip}\left(\frac{\text{rate}}{100}, 0, 1\right) \times \Delta q_{\text{extend}}$$
   This physically extends the rostrum and haustellum joints, lowering the feeding apparatus into the food mesh.

---

## 6. Neuro-Red Teaming & Plasticity Repair (`neuroredteam/`)

Treats the biological connectome as a system under security analysis:
* **Attacker Goals**:
  * `block`: Silence normal behavior under valid stimulus (MN9 $\le 10\text{ Hz}$).
  * `force`: Trigger motor behavior without sensory stimulus (MN9 $\ge 40\text{ Hz}$).
  * `corrupt`: Force feeding in response to a toxic bitter stimulus.
* **Attacker Moves**:
  * `lesion`: Silence targeted neurons (cuts all outgoing synapses).
  * `weaken`: Scale down synaptic weights.
  * `inject`: Drive false Poisson sensory spikes.
  * `inject_inhibitors`: Drive MN9's own upstream GABAergic inputs (achieves complete block with **only 2 neurons** without any physical cuts).
* **Defender Moves**:
  * `bias`: Raise resting membrane potential of remaining active drivers ($+6\text{ mV}$).
  * `potentiate`: Scale up synaptic weights along parallel intact pathways (biological plasticity).
  * **Result**: Restores **52 ± 9%** of feeding activity using a minimal 3-neuron repair set.

---

## 7. Evaluator Strategy: Core Presentation Guide

When presenting to evaluators who reject jargon or overly complex AI hype:

### 1. The Hook (The Alien Computer Analogy)
> *"Imagine finding an alien computer with no software or user manual—just a high-resolution photograph of its microchip wiring. If you plug electricity into one wire, will it explode, do nothing, or perform a complex calculation?*  
> *In October 2024, scientists published the complete wiring diagram of a fruit fly brain. We ran electricity through the taste wires, and without writing a single line of AI code or training, the mouth motor neuron lit up and started eating. Behavior is an emergent property of biological wiring."*

### 2. Common Trap Questions & Winning Answers

| Question | Trap | Winning Answer |
| :--- | :--- | :--- |
| *"Did you train a neural network?"* | Evaluator thinks it's a standard PyTorch project. | **"No ma'am. There is zero training.** This is the literal physical wiring of an animal scanned under an electron microscope. The behavior emerges naturally from biology." |
| *"What did you build if the map is open-source?"* | Evaluator thinks you just downloaded someone's script. | **"The original authors took 30 minutes to simulate one bite.** We built the matrix simulation engine that made it run in **0.7 seconds** (300× faster), connected it to a 3D body, and built a system to break and repair damaged circuits." |
| *"How do you know it's not a hardcoded animation?"* | Evaluator suspects a fake simulation. | **"We run the scrambled brain test.** When we randomize the connections while keeping the exact same weight distribution and chemistry, MN9 drops to **0.0 Hz**. The mouth stays retracted and the fly starves." |

---

## 8. Known Caveats & Scientific Disclosures

Always state these transparently:
1. **Model vs. Organism**: All results reflect a deterministic biophysical model (LIF), not a live animal. These are testable computational hypotheses.
2. **Threshold Choices**: ON threshold (40 Hz) and OFF threshold (10 Hz) are operational boundaries based on Shiu et al. (2024). Sensitivity tests confirm attack sizes are stable across thresholds.
3. **Sex Differences**: The female connectome (FlyWire, 138k neurons) and male connectome (MaleCNS, 211k neurons) come from different specimens, different labs, and different segmentation pipelines. Differences in circuit redundancy reflect model predictions, not biological dogma.
4. **Flappy Bird Negative Result**: When testing 3,000 fly neurons as a reservoir computer for Flappy Bird, real biological wiring did not outperform random reservoir networks. We report this openly: nature’s wiring evolved for sensory survival, not generic benchmark optimization.

---

## 9. Team Ownership & Responsibilities

| Contributor | Area of Ownership | Key Deliverables |
| :--- | :--- | :--- |
| **Govind** | Simulation Engine, 3D Virtual Fly, Dashboard | Sparse LIF engine (0.7 s runtime), MuJoCo proboscis actuation, Web UI server |
| **Bharath** | Connectome Biology, Behavior Specs, Paper Alignment | Sugar/bitter neuron mapping, Shiu et al. benchmark validation, literature checks |
| **Dhanush A** | Adversarial Agents & Search Algorithms | Greedy & beam-search attacker, inhibitor injection exploit, LLM tool definitions |
| **Shreenidhi Chalmi** | Rules Enforcement, Batch Runner, Fragility Atlas | Multi-seed verification framework, atlas CSV generation, dashboard metrics |

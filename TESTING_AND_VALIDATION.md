# ConnectomeLab: Testing & Validation Guide (Explained Simply)

This document explains **every file** in the project responsible for testing, validating, and verifying our fruit fly brain simulator.

---

## 🧭 The Big Picture: Why Do We Need All These Tests?

Imagine you built a virtual copy of a fruit fly's brain based on real electron-microscope wiring diagrams (138,639 neurons and 15 million connections). Before you can use it for real neuroscience or AI research, you must prove three fundamental things:

1. **Math & Code Correctness:** Does the simulator do basic physics and math properly without software bugs?
2. **Biological Reality:** Does our fast subnetwork simulator match peer-reviewed scientific literature (*Shiu et al., Nature 2024*)?
3. **True Biology vs. Lucky Coincidence:** Does the fly eat sugar because of its *exact biological wiring*, or would *any random network* of neurons do the same thing?
4. **Adversarial Reliability:** When we test attacks (lesioning neurons) and repairs (synaptic hardening), do they work reliably across fresh, unseen conditions, or were they just lucky on one random run?

---

## 🗂️ Map of Testing & Validation Files

```
ConnectomeLab/
│
├── tests/                                   # 1. Automated code & sanity tests
│   └── test_simulator.py                    # Checks basic math, determinism, and data counts
│
├── validation/                              # 2. Scientific & biological validation
│   ├── run_my_simulator_trials.py           # Runs our simulator on the sugar-feeding reflex
│   ├── run_shiu_trials.py                   # Runs the Nature 2024 reference model (Brian2)
│   ├── compare_shiu.py                      # Compares our simulator vs. Shiu et al.
│   ├── shuffle_test.py                      # Scrambled-wiring null test (proves biological specificity)
│   ├── live_demo.py                         # Live presentation demo (fast, step-by-step)
│   ├── shiu_nature2024_colab.ipynb          # Original Jupyter/Colab replication notebook
│   ├── PROOF_OF_VALIDITY.md                 # Full scientific evidence and benchmark paper
│   └── README.md                            # Validation guide and run instructions
│
├── neuroredteam/                            # 3. Adversarial & generalization tests
│   ├── verify_phase3.py                     # Evaluates attacks and defenses on 15 unseen seeds
│   ├── nullmodels.py                        # Helpers to scramble wiring and shuffle weights
│   ├── fidelity.py                          # Checks if brain maintains healthy activity
│   ├── robustness.py                        # Tests how much damage the brain can absorb
│   └── sensitivity.py                       # Tests how sensitive behaviors are to parameter shifts
│
└── simulator/                               # 4. Prototype & visual circuit tests
    ├── sugar_test.py                        # Prototype: Does sugar trigger MN9 motor neuron?
    ├── lesion_test.py                       # Prototype: What happens when we knock out neurons?
    ├── defender_test.py / defender_test2.py # Prototype: Can we strengthen synapses to heal damage?
    └── animate.py / animate2.py             # Visual check: Watch spike signals flow through the brain
```

---

## 1. Automated Code & Sanity Tests (`tests/`)

These are automated unit tests run via `pytest` to make sure the core simulator engine has no bugs.

### [tests/test_simulator.py](file:///c:/Users/hp/Desktop/ConnectomeLab/tests/test_simulator.py)
* **What it is:** The primary unit testing file.
* **What it does in simple terms:**
  1. **Toy 3-Neuron Sanity Check:** Creates a mini test brain with just 3 neurons ($A \to B \leftarrow C$). Neuron $A$ excites $B$, and Neuron $C$ inhibits $B$. The test verifies:
     * When $A$ fires, $B$ fires.
     * When $C$ fires, $B$ is silenced.
     * When nothing fires, $B$ stays completely quiet.
  2. **Determinism Test:** Runs the simulator twice with the exact same random seed and verifies that every single firing rate matches down to the last decimal digit.
  3. **Data Integrity Test:** Asserts that the loaded files contain the correct biological neuron counts (138,639 neurons for female; 179,307 for male) and synapse counts (15,091,983 female; 28,197,364 male).
  4. **Subnetwork BFS Extraction:** Verifies that extracting reachable subnetworks preserves connected pathways.
* **How to run:**
  ```bash
  pytest tests/test_simulator.py -v
  ```

---

## 2. Scientific & Biological Validation (`validation/`)

These files prove that our simulator matches published literature and that biological wiring is essential.

### [validation/run_my_simulator_trials.py](file:///c:/Users/hp/Desktop/ConnectomeLab/validation/run_my_simulator_trials.py)
* **Location:** `validation/run_my_simulator_trials.py`
* **What it does in simple terms:**
  * Simulates the fruit fly's feeding circuit. It delivers a 100 Hz sensory signal to 20 sugar-sensing neurons on the fly's proboscis across 5 trials (using seeds 10 to 14, 300 ms each).
  * Measures which downstream neurons turn on and how fast the motor neuron **MN9** (which extends the tongue to eat) fires.
* **Output:** Saves results to `results/validation/my_rates.csv`.

### [validation/run_shiu_trials.py](file:///c:/Users/hp/Desktop/ConnectomeLab/validation/run_shiu_trials.py)
* **Location:** `validation/run_shiu_trials.py`
* **What it does in simple terms:**
  * Runs (or recreates) the reference baseline using the original full-brain Brian2 code published in *Nature 2024* by Shiu et al.
* **Output:** Produces the reference dataset `results/validation/shiu_rates.csv` (364 active neurons, MN9 rate = 60.0 Hz).

### [validation/compare_shiu.py](file:///c:/Users/hp/Desktop/ConnectomeLab/validation/compare_shiu.py)
* **Location:** `validation/compare_shiu.py`
* **What it does in simple terms:**
  * Puts our simulator side-by-side with the *Nature 2024* results and computes statistical agreement:
    * **Spearman Rank Correlation ($\rho$):** Do the most active neurons in Shiu's model also rank as the most active in ours? ($\rho = +0.946$ — exceptionally high correlation).
    * **log-Pearson ($r$):** Do the firing rate magnitudes scale proportionally? ($r = +0.915$).
    * **Top-50 Overlap:** Out of the top 50 most active neurons in both models, how many are identical? (82% overlap in full circuit, 86% in downstream).
  * Evaluates both the full circuit and the downstream circuit (excluding the injected sugar neurons).
* **Output:**
  * `results/validation/shiu_vs_my_simulator.png` (correlation scatter plot with downstream inset).
  * `results/validation/comparison_summary.json` (all numerical statistics).

### [validation/shuffle_test.py](file:///c:/Users/hp/Desktop/ConnectomeLab/validation/shuffle_test.py)
* **Location:** `validation/shuffle_test.py`
* **What it does in simple terms:**
  * **The Null Hypothesis Test:** "Does the fly extend its tongue because of its exact wiring, or would a random scrambled brain do it too?"
  * Creates two scrambled null brains:
    1. **Weight Shuffle:** Synapse strengths are randomly mixed up across edges, keeping excitatory and inhibitory signs intact.
    2. **Degree-Preserving Rewiring:** Who connects to whom is randomized, while preserving each neuron's exact number of input and output connections.
  * **The Result:** In the real brain, MN9 fires at ~76 Hz (100% success). In both scrambled models, MN9 firing drops to **0.0 Hz (0% success)**. This proves that feeding behavior requires the real, evolved biological connectome wiring.
* **Output:**
  * `results/validation/shuffle_runs.csv`
  * `results/validation/shuffle_summary.csv`
  * `results/validation/shuffle_distribution.png`

### [validation/live_demo.py](file:///c:/Users/hp/Desktop/ConnectomeLab/validation/live_demo.py)
* **Location:** `validation/live_demo.py`
* **What it does in simple terms:**
  * An interactive demo designed for presentations and live defense.
  * Loads the massive connectome **once** in memory (Step 0) in ~2 seconds so subsequent steps run in real time:
    * **Step 1:** Runs the real-brain 100 Hz sugar stimulus (5 trials, ~4 seconds) and draws a top-20 active neuron chart.
    * **Step 2:** Scrambles synaptic weights on the fly, shows MN9 firing collapse to 0 Hz in ~1 second, restores the original brain, and draws a real vs. scrambled comparison bar chart.
    * **Step 3:** Computes correlation against saved Shiu data and plots the live scatter plot with honest disclosure labels.
* **How to run:**
  ```bash
  python validation/live_demo.py --step all
  ```

### [validation/PROOF_OF_VALIDITY.md](file:///c:/Users/hp/Desktop/ConnectomeLab/validation/PROOF_OF_VALIDITY.md)
* **Location:** `validation/PROOF_OF_VALIDITY.md`
* **What it is:** The complete scientific report documenting every metric, mathematical formula, timing benchmark (subnetwork runs take 0.7 s vs 230 s in Brian2 — a **300× speedup**), and honest discussion of differences.

### [validation/README.md](file:///c:/Users/hp/Desktop/ConnectomeLab/validation/README.md)
* **Location:** `validation/README.md`
* **What it is:** The quick user manual explaining how to run the validation scripts and how to read the resulting CSVs and figures.

### [validation/shiu_nature2024_colab.ipynb](file:///c:/Users/hp/Desktop/ConnectomeLab/validation/shiu_nature2024_colab.ipynb)
* **Location:** `validation/shiu_nature2024_colab.ipynb`
* **What it is:** The Jupyter/Colab notebook reproducing the original *Nature 2024* Brian2 simulation for interactive inspection in Google Colab.

---

## 3. Adversarial & Generalization Verification (`neuroredteam/`)

These files verify that the "AI Red Team" (attackers discovering circuit vulnerabilities and defenders repairing them) isn't memorizing or overfitting to single simulation runs.

### [neuroredteam/verify_phase3.py](file:///c:/Users/hp/Desktop/ConnectomeLab/neuroredteam/verify_phase3.py)
* **Location:** `neuroredteam/verify_phase3.py`
* **What it does in simple terms:**
  * When an attacker finds a weak point or a defender fixes a circuit, did it only work because of lucky random noise in that one trial?
  * This script tests every attack and repair on **15 fresh, unseen random seeds** (seeds 11 to 25).
  * It verifies:
    1. Does the attack still knock out the behavior on all 15 fresh seeds?
    2. Does the repair restore the behavior on all 15 fresh seeds?
    3. Did the repair "cheat" (e.g. making the tongue motor neuron fire constantly even when no sugar is present)?
    4. Did the repair break unrelated behaviors (e.g. fixing bitter avoidance while accidentally ruining escape)?

### [neuroredteam/nullmodels.py](file:///c:/Users/hp/Desktop/ConnectomeLab/neuroredteam/nullmodels.py)
* **Location:** `neuroredteam/nullmodels.py`
* **What it does in simple terms:**
  * Contains the math tools that shuffle weights (`shuffle_weights`) or swap connections (`degree_preserving_rewire`) while keeping neurotransmitter signs (Dale's principle) strictly intact.

### [neuroredteam/fidelity.py](file:///c:/Users/hp/Desktop/ConnectomeLab/neuroredteam/fidelity.py)
* **Location:** `neuroredteam/fidelity.py`
* **What it does in simple terms:**
  * Scores behavioral fidelity: Checks whether defended or intervened circuits maintain natural, healthy background activity rather than causing epileptic-like over-firing.

### [neuroredteam/robustness.py](file:///c:/Users/hp/Desktop/ConnectomeLab/neuroredteam/robustness.py) & [neuroredteam/sensitivity.py](file:///c:/Users/hp/Desktop/ConnectomeLab/neuroredteam/sensitivity.py)
* **Location:** `neuroredteam/`
* **What they do in simple terms:**
  * Measure how fragile the connectome is. They generate sensitivity curves by gradually scaling synaptic strengths, measuring the breaking points of behaviors like escape, feeding, and grooming.

---

## 4. Circuit Prototype & Visualization Tests (`simulator/`)

These standalone scripts test specific biological behaviors in isolation and provide visual animations.

### [simulator/sugar_test.py](file:///c:/Users/hp/Desktop/ConnectomeLab/simulator/sugar_test.py)
* **Location:** `simulator/sugar_test.py`
* **What it does in simple terms:**
  * The original prototype that confirmed our leaky integrate-and-fire (LIF) equations could propagate sugar signals from taste receptors to the proboscis motor neuron (MN9) on the FlyWire v783 connectome.

### [simulator/lesion_test.py](file:///c:/Users/hp/Desktop/ConnectomeLab/simulator/lesion_test.py)
* **Location:** `simulator/lesion_test.py`
* **What it does in simple terms:**
  * Tests simulated surgical lesions: What happens to the feeding reflex when you silence individual candidate chokepoint neurons?

### [simulator/defender_test.py](file:///c:/Users/hp/Desktop/ConnectomeLab/simulator/defender_test.py) & [simulator/defender_test2.py](file:///c:/Users/hp/Desktop/ConnectomeLab/simulator/defender_test2.py)
* **Location:** `simulator/`
* **What they do in simple terms:**
  * Early prototypes testing whether increasing synaptic weights (synaptic potentiation) on alternative pathways can reroute signals around damaged neurons.

### [simulator/animate.py](file:///c:/Users/hp/Desktop/ConnectomeLab/simulator/animate.py) & [simulator/animate2.py](file:///c:/Users/hp/Desktop/ConnectomeLab/simulator/animate2.py)
* **Location:** `simulator/`
* **What they do in simple terms:**
  * Renders visual video/GIF animations of spikes cascading through 3D connectome coordinates over time to verify signal flow visually.

---

## 📊 Summary Cheat Sheet

| Question You Want to Answer | Run This File |
| :--- | :--- |
| **"Is the simulator code free of basic bugs?"** | `pytest tests/test_simulator.py` |
| **"Does our simulator match Nature 2024 results?"** | `python validation/compare_shiu.py` |
| **"Does the fly eat because of true wiring or random luck?"** | `python validation/shuffle_test.py --quick` |
| **"I have 30 seconds to show this working live in a presentation!"** | `python validation/live_demo.py --step all` |
| **"Do our AI attacks and repairs hold up on new unseen data?"** | `python neuroredteam/verify_phase3.py` |

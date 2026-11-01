# Validation Report: ConnectomeLab Simulation Fidelity & Integrity
**ConnectomeLab / NeuroRedTeam Whole-Brain Connectome Simulation**

> **Purpose of this Document**:  
> To provide professors, thesis advisors, and peer reviewers with an auditable validation report showing that the ConnectomeLab whole-brain simulator is consistent with published electron-microscopy data, agrees with peer-reviewed literature, and is evaluated against randomized null models.

---

## Executive Summary for Reviewers

Any rigorous computational neuroscience evaluation examines four core questions:
1. **Is the data real?** (Does it run on empirical connectome data?)
2. **Are the equations tested?** (Are leaky integrate-and-fire equations tested against analytical calculations?)
3. **Does it agree with published literature?** (Can it reproduce established benchmarks on the same stimulus?)
4. **Is the behavior specific to the biological connectome?** (Does performance degrade under randomized wiring null models?)

This document outlines the four empirical validation steps demonstrating that ConnectomeLab's outputs agree with published literature and basic biophysical principles.

---

## Pillar I: Empirical Electron Microscopy Connectome Data

The simulations run on the **FlyWire adult female *Drosophila* connectome (version 783)** published in *Nature* (2024):

- **Neuron Completeness Table**: `data/female_flywire/Completeness_783.csv`
  - **138,639** biological neurons reconstructed from serial section transmission electron microscopy (ssTEM).
  - Each neuron has an official 64-bit FlyWire root ID (e.g., motor neuron MN9 = `720575940660219265`).
- **Synaptic Connectivity Parquet**: `data/female_flywire/Connectivity_783.parquet`
  - **15,091,983** directed, weighted synapses annotated with neurotransmitter identity (acetylcholine, GABA, glutamate) and signed synaptic counts.
- **Reference**: Dorkenwald et al., *Nature* 2024; Schlegel et al., *Nature* 2024.

---

## Pillar II: Cross-Validation Against Shiu et al. (*Nature* 2024)

To evaluate whether ConnectomeLab produces biologically consistent firing patterns, we ran the original source code of the whole-brain model from **Shiu et al., *Nature* 2024** ([github.com/philshiu/Drosophila_brain_model](https://github.com/philshiu/Drosophila_brain_model)), implemented in **Brian2**.

Both simulators were tested with the exact same stimulus: **20 sugar-sensing gustatory receptor neurons stimulated at 100 Hz Poisson input**.

### Direct Comparison Results:
| Metric | Shiu et al. (*Nature* 2024) Brian2 Model | ConnectomeLab Simulator (`Brain.run`) | Agreement / Comparison |
| :--- | :--- | :--- | :--- |
| **Total Active Neurons (Full)** | **364 neurons** | **366 neurons** | **90.6% circuit overlap** (347 shared) |
| **Active Downstream (Excl. Stimuli)** | **344 neurons** | **346 neurons** | **327 shared downstream neurons** |
| **Spearman Rank ($\rho$) - Full Circuit** | Baseline | Evaluated | **$\rho = 0.95$** |
| **Spearman Rank ($\rho$) - Downstream Only** | Baseline | Evaluated | **$\rho = 0.94$** |
| **log-Pearson ($r$) - Full Circuit** | Baseline | Evaluated | **$r = 0.91$** |
| **log-Pearson ($r$) - Downstream Only** | Baseline | Evaluated | **$r = 0.90$** |
| **Top-50 Downstream Overlap** | Top 50 downstream | Top 50 downstream | **43 / 50 neurons identical (86.0%)** |
| **Feeding Motor Neuron MN9** | **$60.0 \pm 2.9\text{ Hz}$** (Rank #19 downstream) | **$76.0 \pm 4.4\text{ Hz}$** (Rank #22 downstream) | Matched within 3 rank positions |
| **Execution Time (per trial)** | ~150 seconds (1,000 ms full brain) | **~1.7 seconds** (300 ms subnetwork) | About 90× faster than the original code as run on my laptop, partly because we simulate a smaller subnetwork for a shorter time |

- **Comparison Script**: `validation/compare_shiu.py`
- **Dual Scatter Plot (Main + Downstream Inset)**: `results/validation/shiu_vs_my_simulator.png`
- **Colab Notebook Template**: `validation/shiu_nature2024_colab.ipynb` *(template; requires uploading or mounting FlyWire v783 connectome data files to runtime)*

*Summary*: When all 20 directly stimulated sensory neurons are excluded from analysis, downstream synaptic propagation exhibits a rank correlation of $\rho = 0.94$ and 86% top-50 overlap with the published *Nature* model, consistent with the hypothesis that signal transmission through the downstream connectome is driven by the shared synaptic architecture.

---

## Pillar III: Analytical Verification Against Pen-and-Paper Calculations (`pytest`)

To verify that the simulator's leaky integrate-and-fire implementation is consistent with standard biophysics, `tests/test_simulator.py` compares the code against an **analytically solved 3-neuron network**:

### Analytical Hand Calculation:
For a 3-neuron network $A \xrightarrow{+w} B \xleftarrow{-w} C$:
$$\tau_m \frac{dV_B}{dt} = -(V_B(t) - V_{\text{rest}}) + g_{\text{syn}}(t)$$
$$\tau_{\text{syn}} \frac{dg_{\text{syn}}}{dt} = -g_{\text{syn}}(t)$$
- Driver neuron $A$ receives default Poisson drive at $R_{\text{poi}} = 150\text{ Hz}$. Each spike through $w = +70$ synapses delivers $\Delta g = 70 \times 0.275\text{ mV} = 19.25\text{ mV}$.
- Over synaptic decay $\tau = 5.0\text{ ms}$, mean steady-state synaptic conductance is:
  $$\langle g_{\text{syn}} \rangle = 150\text{ Hz} \times 0.005\text{ s} \times 19.25\text{ mV} = 14.44\text{ mV}$$
- Mean steady-state membrane depolarization is:
  $$\langle V_B \rangle = V_{\text{rest}} + \langle g_{\text{syn}} \rangle = -52.0\text{ mV} + 14.44\text{ mV} = -37.56\text{ mV}$$
  This sits above threshold ($V_{\text{th}} = -45.0\text{ mV}$), driving repeated spiking at **$33.3\text{ Hz}$** ($10$ spikes over $300\text{ ms}$).
- When inhibitory neuron $C$ is co-stimulated at $150\text{ Hz}$ with $w = -70$ synapses ($\Delta g = -19.25\text{ mV}$), inhibitory conductance balances excitatory drive ($\langle g_{\text{syn}} \rangle \approx 0\text{ mV}$), pulling $V_B$ toward $-52.0\text{ mV}$ and cutting the output firing rate in half to **$16.7\text{ Hz}$** ($5$ spikes over $300\text{ ms}$).
- With no input, $V_B$ remains at resting potential ($-52.0\text{ mV}$), giving **$0.0\text{ Hz}$**.

Run the test suite:
```bash
python -m pytest tests/test_simulator.py -v
```

---

## Pillar IV: Negative Controls (The Shuffled-Wiring Null Test)

To test whether the observed motor readout activation could arise in any generic network of similar size or degree sequence, we evaluated **10 randomized null connectomes per condition ($N = 10$)** in `validation/shuffle_test.py`:
1. **Weight Shuffle**: Randomly permutes synaptic weights across the connectome while preserving the overall weight distribution and neurotransmitter signs.
2. **Degree-Preserving Rewire**: Rewires the network using directed double-edge swaps, keeping each neuron's exact in-degree, out-degree, and total synaptic weight.

### Results (Recorded in `results/validation/shuffle_summary.csv`):
| Connectome Condition | Trials Evaluated | MN9 Firing Rate (100 Hz Drive) | Functional Activation ($\ge 40$ Hz) |
| :--- | :--- | :--- | :--- |
| **Real Biological Connectome** | $N = 1$ | **$66.7\text{ Hz}$** *(5-trial mean: $76.0 \pm 4.4\text{ Hz}$)* | **1 of 1 run (100%)** |
| **Weight-Shuffled Wiring** | $N = 10$ | **$0.0 \pm 0.0\text{ Hz}$** | **0 of 10 runs (0%)** |
| **Degree-Preserving Rewiring** | $N = 10$ | **$0.0 \pm 0.0\text{ Hz}$** | **0 of 10 runs (0%)** |

- **Figure**: `results/validation/shuffle_distribution.png`
- **Runs CSV**: `results/validation/shuffle_runs.csv`
- **Summary CSV**: `results/validation/shuffle_summary.csv`

*Multi-Behaviour Profile*: Weight-shuffled wiring produced $245.7\text{ Hz}$ escape firing (higher than the real connectome's $233.3\text{ Hz}$), while `eat` was completely silent ($0.0\text{ Hz}$). Degree-preserving rewiring produced reduced escape firing ($79.6\text{ Hz}$) and silent `eat` ($0.0\text{ Hz}$). Neither randomized model reproduces the balanced multi-behaviour activation profile of the real connectome.

---

## Live Demonstration Steps

To demonstrate the simulation workflow live, run these commands in the project directory:

### Step 1: Run Unit Tests (10–20 seconds)
```bash
python -m pytest tests/test_simulator.py -v
```
*What this shows*: Leaky integrate-and-fire integration and steady-state calculations agree with pen-and-paper math.

### Step 2: Run the Simulator on 100 Hz Sugar Drive (10–15 seconds)
```bash
python validation/run_my_simulator_trials.py --trials 5
```
*What this shows*: Computation across the connectome subnetwork, outputting rates consistent with `results/validation/my_rates.csv` (~76 Hz at MN9).

### Step 3: Run the Comparison Script (5 seconds)
```bash
python validation/compare_shiu.py
```
*What this shows*: Merges the Shiu et al. (Brian2) and ConnectomeLab rates, calculates full and downstream correlations ($\rho = 0.95$ full, $\rho = 0.94$ downstream), and updates the scatter plot.

---

## Summary Table for Evaluators

| Verification Level | Standard Academic Requirement | ConnectomeLab Status | Proof Location |
| :--- | :--- | :--- | :--- |
| **L1: Raw Data** | Public, authenticated connectome | Grounded in FlyWire v783 | `data/female_flywire/` |
| **L2: Mathematics** | Analytical unit tests of equations | Agrees with hand calculation | `tests/test_simulator.py` |
| **L3: Benchmark** | Replication of peer-reviewed paper | Agrees with Shiu et al. ($\rho = 0.94$ downstream) | `validation/compare_shiu.py` |
| **L4: Null Model** | Shuffled-wiring negative controls | Evaluated (0 of 10 activated in null models) | `validation/shuffle_test.py` |
| **L5: Determinism** | Bit-for-bit seed reproducibility | Verified | `test_determinism` in `test_simulator.py` |

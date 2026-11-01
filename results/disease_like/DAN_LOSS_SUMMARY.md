# Parkinson's-Inspired Loss of Dopaminergic-Neuron Output — Summary

> **Important Scientific Disclaimer**: This is a **Parkinson's-inspired loss of dopaminergic-neuron output, not a dopamine or disease model**. The biological simulation contains no neurotransmitter chemistry, no dopamine receptors, no synaptic vesicles, and no neurodegenerative pathology. It is an in silico circuit analysis on the physical adult connectome graph.

---

## 1. Experimental Setup & Step 1 Baseline
* **Dopaminergic Driver Group**: **331** PAM and PPL cluster neurons (`PAM01`–`PAM15`, `PPL101`–`PPL108`) identified via regex annotation.
* **Driver Activation Verification**: When driven at 150 Hz Poisson input, **331/331** DANs actively fire at a mean of **149.8 Hz**.
* **Downstream Target Circuit**: Top **50** downstream targets selected by total incoming physical synaptic weight (18369 physical synapses; range 88 to 1572 synapses per target).
* **Healthy Readout**: **63.03 ± 1.10 Hz** across 5 baseline seeds.
* **80% Target Recovery Bar**: **50.42 Hz**.

---

## 2. Step 2: Damage Progression (5 Seeds per Level)

| Damage Level (% DANs Removed) | Neurons Removed | Readout Rate (Hz) | Output Drop (%) | Passes 80% Bar |
| :---: | :---: | :---: | :---: | :---: |
| 0.0% | 0 | 63.03 ± 1.10 | 0.0% | Yes |
| 10.0% | 33 | 57.59 ± 1.11 | 8.6% | Yes |
| 20.0% | 66 | 51.68 ± 0.66 | 18.0% | Yes |
| 25.0% | 83 | 48.68 ± 0.90 | 22.8% | **No (Fails)** |
| 30.0% | 99 | 45.37 ± 0.78 | 28.0% | **No (Fails)** |
| 40.0% | 132 | 41.23 ± 0.60 | 34.6% | **No (Fails)** |
| 50.0% | 166 | 36.16 ± 0.47 | 42.6% | **No (Fails)** |
| 60.0% | 199 | 29.48 ± 0.52 | 53.2% | **No (Fails)** |
| 70.0% | 232 | 21.41 ± 0.36 | 66.0% | **No (Fails)** |
| 80.0% | 265 | 13.49 ± 0.66 | 78.6% | **No (Fails)** |
| 90.0% | 298 | 8.01 ± 0.65 | 87.3% | **No (Fails)** |
| 100.0% | 331 | 0.00 ± 0.00 | 100.0% | **No (Fails)** |

* **First Failing Damage Level**: **25.0% DAN loss** (83 neurons removed), dropping readout to **48.68 Hz** (22.8% drop).
* **100% Ablation**: Completely silences downstream target firing (0.0 Hz) because the input drive is completely eliminated.

---

## 3. Step 3: Repair Benchmark Comparison (N=20 Fresh Evaluation Seeds)

| Condition | Tested Intervention | Touched Neurons | Success Rate (>= 80% Bar) | Mean Output Rate |
| :--- | :--- | :---: | :---: | :---: |
| **Damaged State** | None (25% DAN loss) | 0 | 0.0% (0/20) | 48.7 Hz |
| **Defender Repair** | 3.0x potentiation (14 synapses) | **7** | **85.0% (17/20)** | **51.3 ± 0.9 Hz** |
| **Random Repair** | Equal-size random potentiation (14 synapses) | 7 | 20.0% (4/20) | 49.4 ± 1.0 Hz |
| **Shuffled Brain Control** | Defender repair on weight-shuffled connectome | 7 | 0.0% (0/20) | 339.6 ± 1.7 Hz* |

*\*Note on Shuffled Brain: Shuffling weights destroys physiological synaptic balance, causing uncalibrated recurrent runaway excitation (339.6 Hz) rather than functional circuit restoration.*

---

## 4. Key Takeaways & Performance
1. **Biological Specificity**: Defender repair achieves **85.0%** recovery on the real connectome, outperforming equal-size random synaptic potentiation (**20.0%**) by **65.0 percentage points**.
2. **Minimal Intervention Footprint**: Repair requires modifying only **14 synapses across 7 surviving neurons** to recover over 80% of healthy output.
3. **Execution Time**: Entire analysis completed in **199.0 seconds** (3.3 minutes).

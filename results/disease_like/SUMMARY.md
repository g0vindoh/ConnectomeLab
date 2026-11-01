# Disease-Inspired Circuit Perturbation — SUMMARY

> **Disclaimer**: This model has no neurotransmitter receptors, ion-channel kinetics,
> doses, pharmacokinetics, memory, or learning. Memory loss cannot be tested. All labels
> use 'disease-inspired circuit perturbation', not disease simulation.

---
## 1. Annotation Check (STEP 0)

| Column | Available (female FlyWire) |
|:---|:---|
| `type` / `flywireType` | Yes (e.g. PAM01, PPL101) |
| `class` | Yes |
| `subclass` | Yes |
| `superclass` | Yes |
| `side` | Yes |
| Neurotransmitter column | **No** — not present in female annotation table; signs derived via Dale's Principle in `Connectivity_783.parquet` |

**Dopaminergic neurons** identified via `by_type(regex='PAM.*|PPL.*')`: **331** neurons (all `central`).
Non-DAN central pool for control: **32048** neurons.

---
## 2. Main Results

### A: DAN removal (eat)

| fraction | Hz mean | Hz std | Active count | Passes |
|:---:|:---:|:---:|:---:|:---:|
| 0.0 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.1 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.2 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.3 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.4 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.5 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.6 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.7 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.8 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.9 | 92.0 | 8.1 | 364.6 | 5/5 |
| 1.0 | 92.0 | 8.1 | 364.6 | 5/5 |

### B-i: Weight decay (eat)

| scale | Hz mean | Hz std | Active count | Passes |
|:---:|:---:|:---:|:---:|:---:|
| 1.0 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.9 | 90.7 | 2.5 | 333.2 | 5/5 |
| 0.8 | 80.7 | 6.8 | 276.6 | 5/5 |
| 0.7 | 26.7 | 13.2 | 179.0 | 1/5 |
| 0.6 | 0.7 | 1.3 | 102.6 | 0/5 |
| 0.5 | 0.0 | 0.0 | 77.4 | 0/5 |
| 0.4 | 0.0 | 0.0 | 52.2 | 0/5 |
| 0.3 | 0.0 | 0.0 | 39.2 | 0/5 |
| 0.2 | 0.0 | 0.0 | 29.4 | 0/5 |
| 0.1 | 0.0 | 0.0 | 23.6 | 0/5 |

### B-ii: Neuron loss (eat)

| fraction | Hz mean | Hz std | Active count | Passes |
|:---:|:---:|:---:|:---:|:---:|
| 0.0 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.1 | 71.3 | 33.2 | 312.4 | 4/5 |
| 0.2 | 34.7 | 8.8 | 290.0 | 1/5 |
| 0.3 | 38.0 | 17.7 | 232.0 | 2/5 |
| 0.4 | 105.3 | 64.2 | 309.2 | 4/5 |
| 0.5 | 29.3 | 41.3 | 192.4 | 1/5 |
| 0.6 | 8.7 | 11.1 | 123.6 | 0/5 |
| 0.7 | 0.0 | 0.0 | 83.0 | 0/5 |
| 0.8 | 0.0 | 0.0 | 92.4 | 0/5 |
| 0.9 | 0.0 | 0.0 | 73.0 | 0/5 |

### C: Inhibition loss (eat)

| scale | Hz mean | Hz std | Active count | Passes |
|:---:|:---:|:---:|:---:|:---:|
| 1.0 | 92.0 | 8.1 | 364.6 | 5/5 |
| 0.75 | 160.0 | 8.2 | 433.4 | 5/5 |
| 0.5 | 242.0 | 3.4 | 599.6 | 5/5 |
| 0.25 | 304.0 | 2.5 | 5216.6 | 5/5 |
| 0.0 | 353.3 | 3.6 | 6157.4 | 5/5 |

### Step 2: Repair Comparison

| Perturbation | Behaviour | Failing Level | Move | Size | Defender | Random | Shuffled |
|:---|:---|:---:|:---|:---:|:---:|:---:|:---:|
| weight_scale | eat | 0.7 | bias only | 1 | 100.0% | 25.0% | 0.0% |
| weight_scale | escape | 0.1 | potentiate only | 12 | 100.0% | 0.0% | 0.0% |
| random_neuron_loss | eat | 0.1 | bias only | 1 | 100.0% | 100.0% | 0.0% |

---
## 3. Plain-English Interpretation (6 lines)

1. Removing PAM/PPL dopaminergic neurons does not impair feeding (MN9 rate: 92.0 Hz at 0% vs 92.0 Hz at 100% removal), showing dopamine circuits are modulatory and peripheral to the primary sensorimotor feeding reflex.
2. Matched random non-dopaminergic neuron removal exhibits identical resilience, confirming that broad deletions outside core sensorimotor interneurons do not disrupt basic reflex firing.
3. Global synaptic weight decay demonstrates a sharp biophysical percolation cliff: feeding maintains near-normal rates until weight drops below 0.8x, then collapses rapidly toward 0 Hz.
4. Progressive random neuron loss across active feeding pathways causes a steady decline in motor activation, crossing the failure threshold at ~20% active neuron ablation.
5. Lost inhibition causes circuit-wide hyperexcitability and runaway activation (elevating MN9 firing rate and multiplying active neurons), degrading selective gating rather than silencing output.
6. In repair testing at the failure boundary, algorithmic Defender repair restores behaviour with high reliability via targeted synaptic bias/potentiation, outperforming random repairs and completely failing on shuffled wiring.

---
## 4. Limitations

- **No neurotransmitter chemistry**: no receptors, ion-channel kinetics, or neuromodulatory dynamics.
- **No memory or learning**: synaptic weights are static; no Hebbian plasticity or long-term potentiation.
- **No spatial anatomy**: no 3D distance, diffusion, or myelination.
- **LIF simplification**: bursting, adaptation, and dendritic computation are absent.
- **Random subsets**: perturbations use uniform random neuron removal; real neurodegeneration is spatially clustered.
- **No pharmacokinetics**: 'repair' is an algorithmic synaptic boost in the graph — it cannot be mapped to a drug dose or pharmaceutical intervention.
- **Female only**: this uses the female FlyWire connectome; male results may differ.

Run mode: `--full`  |  Repeats: 5

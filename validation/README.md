# ConnectomeLab / NeuroRedTeam Validation Suite

This directory contains null-model validation tests comparing real fruit fly connectome performance and fragility against randomized null networks.

---

## 1. Motivation: The Shuffled-Wiring Null Test

A central question in connectomics is whether observed sensorimotor behaviors and circuit vulnerabilities (fragility choke-points) reflect **specific biological wiring**, or whether any generic recurrent network with similar synaptic weights or degree statistics would behave the same way.

`validation/shuffle_test.py` tests this with two null models:
1. **Weight Shuffle (`weight_shuffle`)**:
   Randomly permutes synaptic weights across the connectome while strictly preserving the weight distribution and Dale's principle / neurotransmitter signs (excitatory synapses stay excitatory; GABA/glutamate inhibitory synapses stay inhibitory).
2. **Degree-Preserving Rewire (`degree_preserving`)**:
   Randomizes who connects to whom using directed double-edge swaps, keeping each neuron's exact in-degree, out-degree, outgoing weight magnitude, and neurotransmitter sign.

For each condition, the script:
- Drives sugar-sensing gustatory receptor neurons at 100 Hz Poisson input and measures proboscis extension motor neuron (MN9) firing.
- Evaluates readout firing for `eat`, `escape`, and `refuse_bitter`.
- Calculates MN9 activation success rate and readout firing rates against the real connectome.
- Exports results to CSV and generates comparison figures.

---

## 2. How to Run

### Quick Run ($N = 10$ repetitions per condition, ~20–30 minutes):
```bash
python validation/shuffle_test.py --quick
```

### Full Run ($N = 100$ repetitions per condition, ~3–4 hours):
```bash
python validation/shuffle_test.py --full
```

### Custom Arguments:
```bash
python validation/shuffle_test.py --n 20 --sex female --seed 42 --out_dir results/validation/
```

### Sanity & Unit Tests (`pytest`):
```bash
python -m pytest tests/test_simulator.py -v
```

---

## 3. How to Read the Results

Outputs are saved in `results/validation/`:
- `results/validation/shuffle_runs.csv`: Detailed record of every single shuffled run (repetition index, seed, MN9 rate, and behaviour firing rates).
- `results/validation/shuffle_summary.csv`: Aggregated comparison table (activation fractions and mean firing rates).
- `results/validation/shuffle_distribution.png`: Multi-panel summary figure showing:
  - **Panel A**: MN9 firing rate histogram under 100 Hz sugar drive.
  - **Panel B**: Percentage of runs that elicit functional readout firing ($\ge 40$ Hz).
  - **Panel C**: Readout firing rates across `eat`, `escape`, and `refuse_bitter`.
  - **Panel D**: Multi-behaviour profile and null model summary.

### Interpreting the Current Completed Run ($N = 10$):
- **MN9 Activation Fraction**:
  - Real connectome = **100% (1 of 1 run)**; MN9 fired at **66.7 Hz** in `shuffle_runs.csv` (and averages **76.0 ± 4.4 Hz** across trials in `my_rates.csv`).
  - Weight-shuffled wiring = **0 of 10 runs** activated MN9 (mean rate = **0.0 Hz**).
  - Degree-preserving wiring = **0 of 10 runs** activated MN9 (mean rate = **0.0 Hz**).
- **Multi-Behaviour Profile**:
  - Weight-shuffled wiring produced **245.7 Hz** escape firing (higher than the real brain's **233.3 Hz**), while `eat` was completely silent (**0.0 Hz**).
  - Degree-preserving rewire produced reduced escape firing (**79.6 Hz**) and silent `eat` (**0.0 Hz**).
  - Neither randomized model reproduces the balanced multi-behaviour activation profile of the real biological connectome.

# `results/final_v4/` — Reproducibility Package

This directory contains the regenerated statistical tables, recovered PPL1 target-stratum mapping, and exact degree-preserving rewiring verification for `ConnectomeLab_IEEE_Paper_FINAL`.

## How to Reproduce

1. **Statistical pipeline (`validation/final_statistics_v4.py`):**
   ```powershell
   py validation/final_statistics_v4.py
   ```
   Reads:
   - `results/audit_rerun/stroke_repair_per_seed.csv`
   - `results/defender_pp/per_seed_v2.csv`
   - `results/defender_pp/per_seed_v3.csv`
   - `results/final_v4/ppl1_strata_original.csv`
   - `data/female_flywire/flywire_annotations.tsv`

   Writes:
   - `tier1_stroke_stats_v4.csv` (paired Wilcoxon + exact McNemar, Holm over 4 tests, primary 73.6 Hz & sensitivity 72.8 Hz)
   - `tier2_diffuse_dan_stats_v4.csv` (Set B 300–319, Arm R 400–419, paired Wilcoxon + exact McNemar, explicit Holm families)
   - `tier2_ppl1_v3_stats_v4.csv` (Set B & Arm R at 50/75/100% PPL1 loss, all arms)
   - `tier2_ppl1_v3_headline_stats_v4.csv` (6-condition router-vs-none headline family)
   - `ppl1_strata_annotated_v4.csv` (50 PPL1 targets with Stratum A=6, B=11, C=33 and FlyWire cell types)
   - `MANIFEST.json`

2. **Duplicate-safe exact rewiring (`validation/run_exact_rewire_v4.py`):**
   ```powershell
   py validation/run_exact_rewire_v4.py
   ```
   Writes `shuffle_exact_v4.csv` (10 independent duplicate-safe, collision-free networks verifying exact preservation of in-degree, out-degree, outgoing weight multiset, sign class, and total edge count).

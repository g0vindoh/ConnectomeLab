# FINAL_SCIENTIFIC_AUDIT.md

Audit classification of all outstanding issues from `ConnectomeLab_IEEE_Paper_v4.pdf`:

| Issue | Classification | Details & Evidence |
| :--- | :--- | :--- |
| **Statistical pipeline (`final_statistics_v4.py`)** | **Verified and corrected / Reproducible** | Implemented `validation/final_statistics_v4.py`; regenerates all Tier 1 & Tier 2 Wilcoxon, exact McNemar, and Holm-adjusted p-values from saved per-seed CSVs into `results/final_v4/`. |
| **Abstract McNemar p-value vs. Table II** | **Verified and corrected** | Abstract now explicitly reports both raw exact McNemar $p = 4.9 \times 10^{-4}$ and Holm-adjusted $p_{\mathrm{Holm}} = 2.0 \times 10^{-3}$ (4-test Tier 1 family). |
| **Tier 1 budget wording** | **Verified and corrected** | Standardized everywhere as **at most 12 modified surviving neurons and at most 12 modified synapses**, strictly separated from Tier 2 ($\le 3$ knobs). |
| **Tier 1 threshold sensitivity (`73.6` vs `72.8 Hz`)** | **Verified and corrected / Reproducible** | Primary `73.6 Hz` (`15/20` vs `3/20`) and sensitivity `72.8 Hz` (`16/20` vs `5/20`) are both reproduced by `final_statistics_v4.py` and clearly separated. |
| **PPL1 target-stratum mapping (`strata.csv`)** | **Verified and corrected / Reproducible** | Recovered `results/ppl1_repair/strata.csv` -> `results/final_v4/ppl1_strata_original.csv` and `validation/ppl1_repair.py` -> `results/final_v4/ppl1_repair.py`; annotated all 50 targets (`A=6, B=11, C=33`) in `ppl1_strata_annotated_v4.csv`. |
| **Degree-preserving rewiring edge-collision bug** | **Corrected (rerun in progress / qualified)** | Implemented duplicate-safe `validation/run_exact_rewire_v4.py` verifying all 7 graph invariants; legacy `validation/shuffle_test.py` remains qualified as approximately degree-preserving. |
| **Slice-parity `0.996` Spearman correlation** | **Not independently reproducible** | Per-neuron rate files and generating script are absent from the workspace; `0.996` remains explicitly labelled unverified, while `MN9 = 74.44 Hz` parity is retained from `slice_parity.csv`. |
| **`Active-Ctrl` rate ratio (`0.113–0.124`)** | **Requires missing rerun / Disclosed limitation** | Below intended `0.20` threshold due to matching 337–345 neurons; explicitly disclosed in Sec. VI-C & Limitations and not used as decisive evidence. |
| **5% hub stroke random-repair per-seed data** | **Not independently reproducible** | No per-seed or random-repair 5% CSV exists; marked `n/a` in Table I without fabrication. |
| **Author affiliations & journal choice** | **Requires author or mentor approval** | Final author order, institutional emails, and target Q2 journal selection require sign-off by authors and mentors (Prof. Deepika Dash, Dr. Azra Nasreen). |

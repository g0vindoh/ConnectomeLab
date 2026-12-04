# FINAL_SUBMISSION_CHECKLIST.md

- [x] **Statistical reproducibility:** `validation/final_statistics_v4.py` committed and verified against `results/final_v4/*.csv`.
- [x] **PPL1 strata provenance:** `results/final_v4/ppl1_strata_original.csv`, `results/final_v4/ppl1_repair.py`, and `results/final_v4/ppl1_strata_annotated_v4.csv` verified.
- [x] **P-value & budget consistency:** `p` vs `p_Holm`, `73.6 Hz` primary vs `72.8 Hz` sensitivity, and `<= 12 modified surviving neurons and <= 12 modified synapses` standardized across Abstract, Methods, Results, Tables, and Limitations.
- [x] **Unverified/missing items disclosed:** `0.996` slice-parity correlation labelled unverified; `5%` hub random-repair marked `n/a`; `Active-Ctrl` `0.11–0.12` ratio limitation retained.
- [x] **Code & data availability:** Verified commits (`eeb200a`, `3b1cb24`); no fabricated hashes or DOIs.
- [x] **AI disclosure & Acknowledgments:** Present and compliant with IEEE / COPE guidelines; Prof. Deepika Dash and Dr. Azra Nasreen acknowledged.
- [ ] **Author & mentor sign-off:** Pending final approval from all four authors (Govind Praveen, Shreenidhi Chalmi, Bharath B L, Dhanush A) and mentors (Prof. Deepika Dash, Dr. Azra Nasreen) on target Q2 journal selection and institutional emails.
- [ ] **LaTeX compilation:** Compile `ConnectomeLab_IEEE_Paper_FINAL.tex` in Overleaf/TeXLive if submitting LaTeX source directly (local machine lacks `pdflatex`; `ConnectomeLab_IEEE_Paper_FINAL.pdf` generated via Python/ReportLab).

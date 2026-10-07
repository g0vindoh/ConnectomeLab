# Part F — Mastery

## Lesson 22 · The code: where everything lives

### The core (frozen; never edit)
| File | What it does |
|---|---|
| `neuroredteam/brain.py` | Loads a connectome into the matrix W; `run()` simulates the LIF network with interventions; `subnetwork()` builds the 3-step neighbourhood |
| `neuroredteam/behaviours.py` | Defines behaviours (input, output, 40/10 Hz thresholds); `measure()` returns the output rate; the RULES for attack/defence limits |
| `neuroredteam/agents.py` | `Attacker` (greedy, inject_inhibitors, weaken_only, minimise) and `Defender` (restore, restore_off) |

### The research layer (`research/`)
| File | What it does |
|---|---|
| `guard.py` | Checks the 132 protected files before/after every run; puts output only in `research/results/` |
| `PREREGISTRATION.md` | Every hypothesis and amendment, dated, committed before each run |
| `banc.py`, `malecns.py` | Load the BANC and MaleCNS connectomes in the same format as FlyWire |
| `instances.py` | Defines every pathway: screen (`s_`), mirror (`x_`), and their inputs/outputs |
| `screen.py`, `freeze_screen.py` | The pathway screen (stages A and B) and freezing the attack set |
| `run_instance.py` | Red team + blue team + 15-seed verification for one fly-run |
| `run_parallel.py` | Runs many jobs at once, one process each (identical results) |
| `h1_wiring.py`, `h1_screen.py` | R1/R2 and the H1 test |
| `h2_bottleneck.py`, `h3_screen.py`, `h5_screen.py`, `h5_transfer_screen.py` | H2, H3, H5 |
| `robust_ac.py`, `robust_b_analysis.py` | Controls A, B, C |
| `baseline_b1.py`, `minimal_b2.py` | Wiring-only baseline and minimality check |
| `h4_screen.py`, `state_repair.py` | H4 (degeneracy, network state) and H6 |
| `mirror_analysis.py` | The mirror replication tests |
| `dn_wiring.py`, `dn_validate.py`, `dn_explore.py`, `dn_v2_10k.py` | Descending-neuron study |
| `holm.py`, `audit.py`, `supp_tables.py` | Multiple-comparison correction, re-derivation of reported numbers, the S1 table |
| `driver_lines.py`, `literature_novelty.py`, `predictions.py` | Predictions, fly lines, novelty |
| `figures.py` | All result figures |
| `paper/build_ieee_full.py` | Builds the IEEE paper |

### How to re-run something (example)
```
cd research
python run_instance.py s_12_FlyWire block --outdir test     # one fly-run: attack, repair, verify (a few minutes)
python run_parallel.py --workers 6 --screen --outdir test    # the whole screen in parallel (hours)
python audit.py                                              # re-derive the reported numbers from result files
```

! Every number in the paper traces back to a JSON file in `research/results/`. If someone asks "where does 45 of 56 come from?", the answer is `results/h3/h3_screen.json`.

## Lesson 23 · The paper, section by section

- **Title and abstract** — red teaming three fly connectomes: small, conserved weak spots, costly repairs.
- **I. Introduction** — connectomes exist; models predict behaviour (Shiu 2024); nobody has systematically asked how behaviours *fail*; we bring red teaming from AI safety; five contributions.
- **II. Related work** — connectomes and cell typing; connectome models; lesion and network-control analyses (e.g. Yan 2017 in *C. elegans*); descending control of behaviour; red teaming.
- **III. Methods** — connectomes, model, cross-dataset scale, pre-registration and safeguards, screen, red team, blue team, verification and hypotheses, scaling and controls, DN wiring.
- **IV. Results** — A screen; B small attacks; C H3; D H1; E H2; F H5; G scaling; H robustness; I DN study; J conserved brakes (Table II). To be added: the reviewer checks, H4, H6, the mirror replication, fly lines and novelty.
- **V. Discussion** — brakes rather than cables; conserved kinds, individual instances; a caution about global scaling; DNs; limitations; future work.
- **Back matter** — data and code availability, use of AI tools, acknowledgment, 21 verified references.

How to describe the main message in two sentences:

! "In whole-brain models of three fruit-fly connectomes, most sensorimotor pathways can be blocked by perturbing about three neurons — usually by switching on an existing inhibitory 'brake' — while repairing them costs more and never restores the brain's original state. The kinds of weak spot are conserved across animals and across the two sides of the brain, and we provide them as new, testable predictions."

## Lesson 24 · Limitations and related work (know these cold)

### Limitations — and how to answer each
| Limitation | Honest answer |
|---|---|
| The model is simple (no gap junctions, neuromodulation, plasticity, dendrites) | Deliberately the published, experimentally validated model (Shiu 2024); our claims are about what the wiring implies; listed as a limitation; better biology is future work |
| No experiments in real flies | True; we give 44 conserved weak-spot types as predictions, most never studied (31/40 never named), and some have existing top-quality fly lines (e.g. PLP230) |
| Nerve-cord simulation failed | Reported openly; we switched, in a pre-registered amendment, to a wiring-based measure |
| "No attack found" ≠ unbreakable | Stated; the search is near-minimal for small attacks (B2: 0/17 smaller) |
| Inclusion used only the "with input" condition | Stated: the model has no spontaneous activity |
| Weight scaling distorted BANC | Discovered and reported as a finding; checked at raw counts |
| Several hypotheses not confirmed (H1-R2, H4b, H5 transfer, H6, DN V1) | All pre-registered and reported; they sharpen the story (weak spots are about active drivers and kinds, not exact neurons; repair fixes output, not state) |
| Weak spots are largely visible in the wiring (B1) | The paper never claims otherwise; it makes the predictions easier for others to use |
| One connectome per animal | Three independent animals plus a mirror replication within each |
| Heavy AI assistance | Disclosed; the authors designed, decided, checked and take responsibility |

### Related work you should be able to name
- **Dorkenwald et al. 2024; Schlegel et al. 2024** (Nature) — the FlyWire connectome and its cell typing.
- **Bates et al. 2026** (Nature) — BANC, brain and nerve cord. **Berg et al. 2026** (Cell) — the male CNS connectome.
- **Shiu et al. 2024** (Nature) — the LIF whole-brain model we use; predictions confirmed in flies.
- **Lappalainen et al. 2024** (Nature) — connectome-constrained networks predict visual-system activity.
- **Lin et al. 2024** (Nature) — network statistics of the fly connectome.
- **Yan et al. 2017** (Nature) — network-control theory predicts neuron function in *C. elegans* (a graph-based relative of our question).
- **Namiki 2018; Cande 2018; Braun 2024** — descending neurons and optogenetic screens. **von Reyn 2017; Ache 2019** — giant-fibre escape. **Bidaye 2014** — moonwalker backward walking. **Hampel 2015** — antennal grooming.
- **Ganguli et al. 2022** — red teaming language models (the AI-safety idea we borrow).
- **Meissner et al. 2025** (eLife) — the split-GAL4 driver line collection.

## Lesson 25 · Reviewer question bank

Practise answering each in 2–4 sentences, then compare with the model answer.

1. **Why should we believe a simplified model?** — It is the published model whose predictions were confirmed in real flies; our results hold under parameter changes (control B), on the whole brain (A), in three animals and on both sides of the brain.
2. **Isn't attack size just the number of inputs?** — No: random attacks of the same size break pathways in a median 0 % of draws (control C); the attacks are specific.
3. **Did you just find the obvious strongest inputs?** — Largely yes, and we say so: a wiring-only baseline gets close (B1). The red team is slightly better, its attacks are near-minimal (B2), and the simulation is what confirms that a set actually blocks the behaviour.
4. **How do you know you didn't cherry-pick pathways?** — Systematic screen of 96 input types, inclusion rule fixed in advance, one random pathway per output group drawn before any attack.
5. **How do you know you didn't p-hack?** — Pre-registration in git before every run; all results reported including five that were not confirmed; Holm correction.
6. **Why did BANC break less?** — An artefact of the global weight scale: at raw counts BANC equals FlyWire (80 % vs 89 %, p = 0.43).
7. **Why does repair cost more than attack?** — Breaking needs only to silence or overpower a few strong drivers; repair must rebuild drive from weaker survivors without undoing the attack and without overshooting (80–130 %).
8. **What does "weak spots are conserved" mean exactly?** — The same cell *types* are used across animals (J = 0.25 vs 0.0005) and across the two sides of one brain (J = 0.57 vs 0.0008), but the exact attack rarely transfers (31 %).
9. **What would falsify your predictions?** — Activating, say, PLP230-expressing neurons with a split-GAL4 line and finding no effect on the predicted pathway's behaviour.
10. **Why didn't the DN simulation work?** — The LIF model lacks rhythm generators, gap junctions and neuromodulation needed in the nerve cord; the pre-registered checks caught it, and we switched to a wiring measure in an amendment.
11. **What is new compared with Shiu 2024?** — They predicted which neurons *drive* behaviours; we systematically ask how behaviours *fail* and are *repaired*, across three animals, with adversarial agents and held-out verification.
12. **What is the role of AI in your work?** — Coding and analysis assistance, disclosed; the study design, decisions, checks and responsibility are the authors'.
13. **Why one-sided tests?** — Directions were predicted in the pre-registration (e.g. repair larger than attack).
14. **Why Spearman, not Pearson, for H1?** — Small integer costs, outliers, and "no attack found" as a rank above all; Spearman uses ranks.
15. **What is the most important single result?** — Most pathways break with ~3 neurons, usually by activating an existing inhibitory brake; repairing costs more; and these weak-spot kinds replicate across animals and across hemispheres.

# Appendix A · Glossary

| Term | Meaning |
|---|---|
| Action potential / spike | brief all-or-nothing electrical pulse fired when voltage crosses threshold |
| BANC | female brain-and-nerve-cord connectome (Bates 2026) |
| Connectome | complete wiring diagram of a nervous system |
| Descending neuron (DN) | carries commands from the brain to the nerve cord |
| Driver line (split-GAL4) | fly strain that targets one cell type for manipulation |
| Fly-run | one pathway attacked in one connectome |
| Holm correction | multiple-comparison correction that adjusts p-values |
| Inhibitory / excitatory | lowers / raises the target neuron's voltage |
| Jaccard index | shared items ÷ all items of two sets |
| LIF model | leaky integrate-and-fire neuron model |
| MaleCNS | male central nervous system connectome (Berg 2026) |
| Mirror replication | the same pathways on the other side of the brain |
| Null hypothesis | "no real effect" baseline for a test |
| Optogenetics | switching neurons on/off with light |
| p-value | chance of a result this extreme if the null were true |
| Permutation test | p-value from shuffling the data many times |
| Pre-registration | writing the plan and tests down before the data exist |
| R1 / R2 | strong-driver count / minimum vertex cut |
| Seed | number that fixes the random sequence of a simulation |
| SOLID / MARGINAL / FAIL | works on 15 / 12–14 / < 12 of 15 unseen seeds |
| Spearman ρ | rank correlation |
| Sub-network | neurons within 3 synaptic steps (≥ 5 synapses) of the input |
| Weight scale | global factor applied to synapse counts to align connectomes |

# Appendix B · Key numbers cheat sheet

| Item | Number |
|---|---|
| Neurons: FlyWire / MaleCNS (used) | 138,639 / 165,733 |
| Input types screened → candidates → included → in all three | 96 → 164 → 128 → 105 |
| Output groups / fly-runs | 35 / 87 (28 FlyWire, 27 BANC, 32 MaleCNS) |
| Attacks found (FlyWire / BANC / MaleCNS) | 25/28, 13/27, 27/32; medians 3, 5, 3 |
| Attack grades | 41 SOLID, 19 MARGINAL, 5 FAIL |
| H3 repair > attack | 45 vs 11 (p = 2.7 × 10⁻⁶); mirror 36 vs 9 |
| H1 R1 / R2 pooled ρ | 0.78 / 0.23; mirror 0.72 / 0.09 |
| H2 | 50/65 (77 %); by group 23/33 |
| H5 overlap / transfer | J 0.25 vs 0.0005 / 32 of 102 (31 %) |
| Mirror left–right overlap | J 0.57 vs 0.0008; 40/45 pairs |
| H4a / H4b / H6 | 47/56 / 39/56 (70 %) / 4/39 |
| B1 / B2 | 15 vs 6 (66 ties), Holm p 0.16 / 0 of 17 smaller |
| Controls A / B / C | 95 % & 98 % / ρ 0.97–1.00 / median 0 % |
| Scaling (BANC ×1.0 / 1.4 / 1.815) | 80 % / 61 % / 48 % broken |
| DN V1 / V2 / E1 | p 0.19, 0.16 / ρ 0.55 (p 10⁻⁴) / top-1 7.9 %, top-5 25 % |
| Predictions | 44 weak-spot types (10 in all three), 113 DN predictions |
| Fly lines / novelty | 7/44, 21/113 / 31 of 40 never named |

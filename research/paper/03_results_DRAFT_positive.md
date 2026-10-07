# Results (DRAFT 1, 3 Oct 2026 — POSITIVE-ONLY working draft, NOT complete)

> Sections marked **[pending]** will be added after team approval. This file must not be shared as a finished Results
> section. Every number below is from the committed result files (re-derived by `research/audit.py` where noted).

## R1. A systematic screen yields 128 reliable pathways across three animals (Fig 2)

We screened every sensory and visual-projection cell type present under the same name in all three connectomes (96
types). Driving each type's left-side neurons identified 164 candidate input→descending-neuron pathways; 128 of them
passed the pre-registered reliability test (output ≥ 40 Hz with the input on 8/8 seeds) in at least two animals, and 105
in all three (`results/screen/stage_B.json`). The included pathways converge on 35 output groups; DNb05 alone receives 82
of them. Because pathways sharing an output are not independent, we use the output group as the unit of analysis and
attacked one randomly drawn pathway per group in every animal where it passed (87 animal-runs).

## R2. Most pathways can be blocked by perturbing about three neurons (Fig 3A)

The red team found a blocking attack in 25 of 28 FlyWire runs and 27 of 32 MaleCNS runs, with a median size of 3 neurons
in both (`results/instances/`). Attacks were verified on 15 seeds never used in the search.

## R3. Repair costs more than attack (H3; Fig 3B)

Whenever an attack was found, the blue team searched for the smallest repair restoring ≥ 80 % of healthy firing; 56 of
58 repairs held on all 15 unseen seeds. Repair was larger than attack in 45 of 56 non-tied runs (80 %; one-sided sign
test p = 3 × 10⁻⁶), and the result holds when each output group is counted once (21 vs 9 groups, p = 0.02)
(`results/h3/h3_screen.json`, `results/audit/audit.json`). H3 is confirmed.

## R4. The number of strong drivers predicts how hard a pathway is to break (H1, R1 measure; Fig 4)

R1 — the number of neurons with ≥ 10 excitatory synapses onto the output that fire in the healthy run — predicts attack
cost in every animal (Spearman ρ = 0.84 FlyWire, 0.72 BANC, 0.78 MaleCNS; pooled ρ = 0.78, permutation p = 10⁻⁴). This
is not a by-product of the greedy attacker, which cuts exactly these drivers: among the 44 attacks that instead activate
the output's inhibitory inputs, R1 still predicts cost (ρ = 0.64, p = 3 × 10⁻⁶) (`results/h1/`, `results/audit/`).
**[pending: the second H1 measure]**

## R5. **[pending]** — H2

## R6. The kinds of weak spot are conserved across animals (H5 overlap; Fig 6A)

For pathways attacked in two or more animals, the attacks used overlapping cell types far more than expected by chance:
mean Jaccard 0.25 against 0.0005 under the pre-registered null and 0.009 under a stricter null restricted to the output's
direct inputs (both p = 10⁻⁴); 23 of 38 animal pairs share at least one type (`results/h5/`). Several cell types —
including PLP018 and PVLP020 for the LC31a→DNp09 pathway — are used in all three animals. **[pending: transfer test]**

## R7. **[pending]** — weight-scale sweep

## R8. Results are robust to the model's approximations (Fig 7)

*Whole brain.* Re-testing every attack and repair on the full network instead of the 3-step sub-network, 95 % of attacks
(57/60) and 98 % of repairs (57/58) still met the 12/15-seed criterion (pre-registered bar 90 %).
*Random attacks.* Random interventions of the same size and type, drawn from the output's direct inputs, blocked the
pathway in a median of 0 % of draws (maximum 10 %).
*Model parameters.* Re-running the attack search with synaptic weight × 0.85 / × 1.15 and threshold −46 / −44 mV
preserved the ranking of attack costs (Spearman ρ = 0.97–1.00 in all four variants; bar 0.7) (`results/robust/`).

## R9. Conserved weak spots are mostly inhibitory "brakes" — testable predictions (Table 1)

Forty-four cell types were used by the red team to break the same pathway in two or more animals, ten of them in all
three (`results/predictions/predictions.md`). Most act by being *activated*: they are inhibitory neurons whose recruitment
shuts the pathway down (e.g. IB117 for LLPC3→DNa10, PLP029 for LC10a→DNae002, CB0600 for BM_Taste→DNge036, IB008 for
LPC2→DNp31). Each is a concrete prediction for optogenetic activation experiments.

## R10. Male and female nerve cords wire descending neurons to the same motor pools (Fig 8)

For every descending-neuron type we computed its one- and two-step influence on eight motor pools (front, middle and hind
legs, wing, neck, abdomen, haltere, proboscis) from the wiring alone. Across 393 types present in both MaleCNS and BANC,
the motor profiles agree (mean Spearman ρ = 0.55 vs 0.01 for random pairings, p = 5 × 10⁻⁴). Agreement is specific enough
to identify neurons across animals: from a type's male profile, the same type is the single best match in the female in
7.9 % of cases (chance 0.22 %) and among the top five in 25 % (chance 1.1 %) (exploratory). Profiles also recover known
circuits: the giant fibre DNp01 targets middle-leg and wing motor neurons (the take-off muscles), MDN targets hind-leg
motor neurons (backward walking), oviDN targets the abdomen (egg-laying), DNa01 the legs (turning) and aDN1 the front
legs (antennal grooming). One hundred and thirteen descending neurons without a published phenotype have the same
specific profile in both animals and are listed as predictions (`results/dn_wiring/`). **[pending: V1 overall test]**

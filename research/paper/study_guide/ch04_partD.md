# Part D — The experiments and what they found

## Lesson 12 · The systematic pathway screen

### Technical version
Instead of hand-picking a few famous behaviours (which risks choosing the ones that give nice results), we **screened systematically**:

1. **Candidate inputs:** every sensory or visual-projection cell type present under the same name in all three connectomes, with 10–300 neurons on the left side → **96 input types**.
2. **Stage A:** drive each type's left neurons (seed 1) in each fly; record the descending neuron that fires most. Every input → output pair reaching ≥ 40 Hz in any fly became a candidate → **164 candidate pathways**.
3. **Stage B:** test every candidate in all three flies on seeds 1–8 (two-condition test). **Included** if it passes 8/8 in at least two flies → **128 pathways** (105 pass in all three).
4. **Unit of analysis:** many pathways end on the same output (DNb05 alone receives 82). Pathways sharing an output are not independent, so we grouped them into **35 output groups** and drew **one pathway per group at random** (before any attack), then attacked it in every fly where it passed → **87 fly-runs** (28 FlyWire, 27 BANC, 32 MaleCNS).

[[fig:fig2_screen.png|Figure 2: the screen funnel (A) and how strongly pathways converge on a few outputs (B).]]

> Instead of testing only the doors we already know are weak, we walked down every corridor of three buildings, listed every door that reliably opens, grouped doors that lead to the same room, and picked one door per room to attack.

! Why "one per output group"? If 82 pathways all end on DNb05 and we counted them separately, DNb05 would dominate every statistic. Counting each group once avoids this *pseudo-replication*.

### Self-check
1. Why screen systematically instead of choosing famous behaviours?
2. What were stages A and B?
3. Why did we attack only one pathway per output group?

## Lesson 13 · The hypotheses and what each found

All hypotheses were pre-registered (Lesson 21). Results are given with their pre-registered pass/fail rule.

### Basic result — most pathways break with about three neurons
The red team blocked **25/28** FlyWire runs (median **3** neurons), **27/32** MaleCNS (median **3**) and **13/27** BANC (median **5**). Attacks graded 41 SOLID, 19 MARGINAL, 5 FAIL. 44 attacks worked by *activating inhibitory inputs*, 21 by *silencing excitatory drivers*.

### H3 — repair costs more than attack (CONFIRMED)
- Rule: repair larger than attack in ≥ 75 % of runs, one-sided sign test p < 0.05.
- Result: repair larger in **45 of 56** non-tied runs (**80 %**, p = 2.7 × 10⁻⁶). Counting each output group once: 21 vs 9 (p = 0.02). Per fly: significant in FlyWire and MaleCNS, not in BANC (8 vs 3, p = 0.11 — fewest runs).

[[fig:fig3_attack_repair.png|Figure 3: (A) attack size per fly-run; (B) repair vs attack size — points above the diagonal are runs where repair cost more.]]

> Breaking is cheaper than fixing — like a single bad brick vs re-laying a wall.

### H1 — redundancy predicts how hard a pathway is to break (NOT CONFIRMED as a whole; R1 part holds)
- Two measures: **R1** = number of active neurons with ≥ 10 excitatory synapses onto the output (strong drivers). **R2** = the minimum vertex cut — the fewest neurons whose removal disconnects input from output in the graph.
- Rule: both R1 and R2 must correlate with attack cost at Spearman ρ ≥ 0.6, p < 0.05.
- Result: **R1 works** in every fly (ρ = 0.84 FlyWire, 0.72 BANC, 0.78 MaleCNS; pooled 0.78, p = 10⁻⁴), and even for attacks that don't cut drivers (injection-only, ρ = 0.64). **R2 fails** (pooled ρ = 0.23). Because both were required, **H1 as a whole is not confirmed**.
- Caveats: using SOLID attacks only, pooled ρ falls to 0.64; within BANC's 13 found attacks alone ρ = 0.07 (BANC's correlation comes from separating breakable from unbreakable pathways).

[[fig:fig4_h1_drivers.png|Figure 4: attack size against the number of strong drivers (R1) in each fly; open circles = no attack found.]]

> The more strong supply lines a pathway has, the harder it is to cut off — counting active supply lines works; a pure "map-based" bottleneck count (R2) does not, because it ignores which lines are actually carrying traffic.

### H2 — attacks act right next to the output (CONFIRMED, narrowly)
- Rule: when every direct input of the output is forbidden to the attacker, the attack costs ≥ 2× or becomes impossible in ≥ 75 % of runs.
- Result: **50 of 65 (76.9 %)** — just above the bar; with each output group counted once, 23 of 33 (70 %), below it. So: confirmed by its rule, but narrowly.

### H4 — repair restores the output, not the brain
- **(a) Degeneracy (CONFIRMED):** after excluding every neuron used by earlier repairs, could the defender still find a new repair? **47 of 56 (84 %)** pathways had at least two completely separate SOLID repairs; 35 had six (the maximum searched). Bar: 50 %.
- **(b) Non-restoration (NOT CONFIRMED):** we compared the activity of every nearby neuron in the healthy brain vs the attacked-and-repaired brain (distance = 1 − correlation). The repaired brain stayed clearly different from healthy in **39 of 56 (70 %)**; bar 75 %. Typical distance: repaired 0.040, attacked 0.042, healthy-vs-healthy 95th percentile 0.010 — the repair barely moves the network back.
- H4 as a whole required both, so it is **not confirmed**; but (a) is a strong positive and (b) is a near-miss with a large effect.

> There are many detours around a blocked road (H4a), but taking a detour doesn't rebuild the road — traffic in the rest of the city stays disrupted (H4b).

### H5 — weak spots are conserved across animals
- **Overlap (CONFIRMED):** for the same pathway attacked in different flies, the attacks used overlapping cell types: mean Jaccard **0.25** vs **0.0005** by chance (and 0.009 under a stricter chance model), p = 10⁻⁴; 23 of 38 pairs shared at least one type.
- **Transfer (NOT CONFIRMED):** copying an attack neuron-type-for-type into another fly broke the pathway in only **32 of 102 (31 %)**; bar 75 %.
- Meaning: the *kinds* of weak spot are shared; the exact set that suffices differs between individuals.

[[fig:fig6_across_flies.png|Figure 5 of the paper: (A) overlap of attack cell types across flies vs chance; (B) copied attacks mostly do not break the other fly.]]

### H6 — can a small extra repair restore the whole brain? (NOT CONFIRMED)
- On the 39 runs whose state was not restored, we biased up to 12 of the most suppressed neurons (≤ 6 mV). Restored and verified in only **4 of 39 (10 %)**; bar 50 %.
- Meaning: fixing the output is cheap; restoring the network is hard.

### The scaling sweep — a methodological discovery
BANC broke much less often (48 %) than FlyWire (89 %). Was BANC's wiring more robust? We re-ran BANC at different global weight scales: **80 %** broken at ×1.0, **61 %** at ×1.4, **48 %** at ×1.815. At raw counts (×1.0) BANC did **not** differ from FlyWire (p = 0.43). On the 20 BANC pathways included at both scales: 16 broken at ×1.0, only 8 at ×1.815. MaleCNS barely changed.

[[fig:fig5_scaling.png|Figure 6 of the paper: break rate falls as the global weight scale rises.]]

! Lesson for the field: multiplying all synapse counts by one factor to "align" connectomes is **not neutral** — it raises every neuron's drive, adds apparent redundancy, and can hide weak spots. Cross-connectome comparisons should be checked at raw counts too.

### Self-check
1. Which hypotheses were confirmed, which not, and which narrowly?
2. Explain R1 and R2, and why only R1 works.
3. What is the difference between H5 overlap and H5 transfer?
4. What did the scaling sweep reveal?

## Lesson 14 · Robustness controls (are the results artefacts?)

### Technical version
Three pre-registered controls checked whether the results come from shortcuts in our method:

| Control | Question | Result | Bar | Verdict |
|---|---|---|---|---|
| **A. Whole brain** | Do attacks/repairs found on the 3-step sub-network still work on the full network? | 57/60 attacks (95 %), 57/58 repairs (98 %) | ≥ 90 % | holds |
| **B. Model parameters** | Is the ranking of attack costs stable if we change weight (×0.85, ×1.15) or threshold (−46, −44 mV)? | Spearman ρ = 1.00, 0.97, 1.00, 0.97 | ρ ≥ 0.7 | holds |
| **C. Random attacks** | Would random neurons of the same number and type also break the pathway? | median 0 % of random draws break it (max 10 %) | ≤ 10 % | holds |

The three whole-brain mismatches were all BANC runs at the ×1.815 scale (consistent with the scaling finding).

[[fig:fig7_robustness.png|Figure 7: robustness controls A, B and C.]]

> We checked that the result isn't caused by the shortcut (A), by the exact knob settings (B), or by luck — random cuts of the same size almost never work (C). The red team found *specific* weak spots, not just "enough damage".

## Lesson 15 · The reviewer checks and the mirror replication

### The reviewer checks (3 Oct)
| Check | What it tested | Result |
|---|---|---|
| **B1** wiring-only baseline | Can you find weak spots from the wiring alone? | Mostly yes: red team smaller in 15 runs, baseline in 6, tied in 66 (p = 0.039; after Holm correction p = 0.16) |
| **B2** minimality | Is the red team's attack the smallest? | Yes: no smaller attack in 0/17 runs |
| **V2 re-run** | Male–female DN wiring agreement with the planned 10,000 shuffles | Same ρ = 0.55, p = 10⁻⁴ |
| **Holm correction** | Do results survive testing many hypotheses? | H1-R1, H3, H5 overlap, V2 all survive |
| **Fly lines** | Can labs test our predictions? | Published split-GAL4 lines exist for 7/44 weak-spot types (PLP230 has two top-quality lines) and 21/113 DN predictions |
| **Literature novelty** | Have these weak spots been studied? | 31/40 types never named with "Drosophila" in Europe PMC; 38/40 in ≤ 2 papers |

### The mirror replication (3–4 Oct)
The screen used the **left** side only. We repeated the whole attack/repair pipeline on the **right** side: the same input type's right neurons into the same output type on the opposite side, in all three flies (103 fly-runs; 78 passed inclusion). This is an **independent replication** — new neurons, new simulations, pre-registered tests.

| Test | Left (original) | Right (mirror) | Replicated? |
|---|---|---|---|
| H3 repair > attack | 45 vs 11 | **36 vs 9** (p = 3 × 10⁻⁵) | yes |
| H1 R1 predicts cost | ρ = 0.78 | **ρ = 0.72** (p = 10⁻⁴) | yes |
| H1 R2 | ρ = 0.23 (failed) | ρ = 0.09 (failed again) | consistently not |
| Same weak-spot types left vs right | — | **Jaccard 0.57 vs 0.0008**, p = 10⁻⁴; 40/45 pairs share a type | yes |
| Break rate left vs right | — | no difference in any fly | consistent |

Attack sizes on the two sides were also strongly correlated (ρ = 0.78, exploratory).

> We did the whole experiment again on the mirror half of the brain, with rules written down in advance — and got the same answers. Replication is the strongest evidence that a finding is real.

## Lesson 16 · The descending-neuron study

### Technical version
**Question:** can the model tell what a descending neuron (DN) does — e.g. "DNp01 triggers take-off" — and compare male and female nerve cords?

1. **Ground truth:** published optogenetic phenotypes for 20 DN types, copied word-for-word from three papers (Cande 2018, Braun 2024, Hampel 2015) and frozen before any analysis.
2. **First plan — simulation (failed its checks).** The pre-registered pipeline checks required the giant fibre (DNp01) to drive mid-leg and wing motor neurons, and MDN the leg motor neurons. In the nerve cord the model either went silent or spread activity everywhere (DNp01 and MDN gave nearly identical profiles). The LIF model was validated for the brain; nerve-cord motor control relies on rhythm generators, gap junctions and neuromodulation it lacks. **We reported this and switched, in a dated amendment before computing anything new, to a wiring-based measure.**
3. **Wiring measure:** influence matrix A[i, j] = signed synapses from i to j ÷ all synapses onto j; a DN type's influence = one-step + two-step influence (E = a + aA); summed over 8 motor pools (front/middle/hind leg, wing, neck, abdomen, haltere, proboscis).

| Test | Result | Verdict |
|---|---|---|
| **V1** influence on the expected pools vs shuffled labels | 0.27 / 0.28 vs 0.23, p = 0.19 / 0.16 | not confirmed |
| **V2** same DN type wired alike in male and female | ρ = 0.55 vs 0.01, p = 10⁻⁴ (393 types) | confirmed |
| **E1** identify a DN across animals from its motor profile (exploratory) | top-1 7.9 % (chance 0.22 %), top-5 25 % (chance 1.1 %) | strong |
| **V3** predictions | 113 DN types with the same specific profile in both animals | listed |

Individual known circuits were recovered: DNp01 → middle leg + wing (take-off), MDN → hind legs (backward walking), DNa01 → legs (steering), aDN1 → front legs (antennal grooming), oviDN → abdomen (egg-laying).

[[fig:fig8_dn_screen.png|Figure 8: (A) share of each DN's influence on its expected motor pools; (B) identifying DN types across animals.]]

> The wiring can't yet predict the whole-body behaviour that biologists see when they switch on a DN — but male and female flies wire the same DNs to the same body parts so consistently that you can recognise a DN in the other sex just from where it connects.

### Self-check
1. Why did the simulation version of the DN study fail, and what did we do about it?
2. What is the difference between V1 and V2, and which was confirmed?
3. Why does it matter that the switch to the wiring measure was pre-registered before computing it?

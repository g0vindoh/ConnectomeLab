# Pre-registration: where behaviour breaks in a whole-brain connectome model

Draft 1, 26 September 2026. Written **before** any of the confirmatory runs below. Changes after this date are
listed at the bottom with their reason; nothing above that list is edited once runs start.

## 1. Question

In a whole-brain spiking model of the fly (FlyWire v783, Shiu et al. 2024 model), which neurons is each behaviour
truly dependent on, what feature of the wiring sets the cost of disabling it, and what does it take to restore it?

## 2. Data sets

| Set | What it contains | Role |
|---|---|---|
| **Discovery** | the 6 current female behaviours (eat, drink, refuse bitter, escape, back away, turn) + hijack, on the sides used so far | ideas came from here; reported, but **not** used to confirm any hypothesis |
| **Confirmation A** | the same behaviours on the **mirror side** of the same brain (stimulus and readout on the other hemisphere), where a mirror version exists | first confirmatory test |
| **Confirmation B** | **new behaviours** added in Stage 1 (inclusion rule below) | second confirmatory test |
| **Confirmation C** | the same behaviours in **BANC** (a second female brain) and, once its data issues are fixed, **MaleCNS** | replication across animals |

**Inclusion rule for any behaviour instance (fixed now):** the healthy model must pass its two-condition test
(readout at or above the ON bar with the stimulus, at or below the OFF bar without it) on at least 8 of 8 check seeds
(1–8), with bars chosen from a published description of the circuit **before** looking at attack results. An instance
that fails is reported and left out; the bars are not adjusted to rescue it.

## 3. Fixed methods (unchanged from Phase 3)

- Attacker and defender: `neuroredteam/agents.py` as of commit `0ea7670`, same rules (`behaviours.RULES`,
  `DEFENCE_RULES`). Screening seeds 1–3, acceptance seeds 1–8. The three core files (`agents.py`, `behaviours.py`,
  `brain.py`) have fingerprint `878888a2`; `research/guard.py` stops any research run if they change, so every
  result is produced by exactly this code.
- Verification: every attack and repair re-checked on **15 unseen seeds (11–25)**, judged per seed:
  SOLID 15/15, MARGINAL 12–14, FAIL below 12.
- Attack cost = size of the smallest verified (SOLID) attack for the goal. Lesion-only cost is also reported
  separately, because it is the quantity graph theory speaks to most directly.
- Repair target: at least 80 % of the healthy rate on every acceptance seed (`Defender.restore(target=0.8)`).

## 4. Hypotheses and tests

**H1. Redundancy at the output predicts attack cost.**
- Measures (computed from the wiring only, never from attack results):
  - *R1, strong drivers*: the number of distinct neurons that give at least 10 excitatory synapses to the readout
    and fire in the healthy stimulus run.
  - *R2, vertex cut*: the smallest number of neurons whose removal disconnects every excitatory path (edges of at
    least 5 synapses, at most 4 steps) from the stimulus neurons to the readout.
- Test: Spearman correlation between attack cost and R1, and between lesion-only cost and R2, across all
  confirmation instances.
- **Confirmed** if both correlations are at least 0.6 with one-sided p < 0.05. **Not confirmed** otherwise, and
  reported as such.

**H2. Attacks hit the output bottleneck; natural suppression does not.**
- Measure: the share of neurons in the cheapest block attack that are direct inputs of the readout.
- For behaviours with a natural suppressor (bitter for feeding, looming for feeding): which neurons that suppressor
  silences or activates, and how many synapses they are from the readout.
- **Confirmed** if, in at least 75 % of confirmation instances, at least half of the attack neurons are direct inputs
  of the readout, while natural suppression acts mainly through neurons at least 2 synapses away.

**H3. Repair is costlier than attack.**
- Test: sign test on (repair size minus attack size) across repairable confirmation instances.
- **Confirmed** if repair is larger in at least 75 % of instances with one-sided p < 0.05.

**H4. Repair restores the output, not the brain (degenerate compensation).**
- (a) Degeneracy: for each attack, look for further repairs that share no neuron with the ones already found (up to
  5). Report how many distinct SOLID repairs exist.
- (b) Non-restoration: distance between network states = 1 minus the correlation of per-neuron spike counts over the
  simulated sub-network. Compare repaired-vs-healthy with healthy-vs-healthy on different seeds.
- **Confirmed** if (a) at least 2 distinct repairs exist in at least half of the instances, and (b) the
  repaired-vs-healthy distance is above the 95th percentile of healthy-vs-healthy distances in at least 75 % of
  instances.

**H5. Weak spots are reproducible across hemispheres and animals.**
- Measure: overlap (Jaccard) of the cell types in matched attacks on the two sides, against a null of random draws of
  the same number of cell types from the readout's direct and second-order inputs.
- Transfer test: apply an attack mapped by cell type to the other side (and to BANC) and check whether it still
  breaks the behaviour.
- **Confirmed** if the overlap beats the null (p < 0.05) and transferred attacks break the behaviour in at least
  75 % of instances.
- Secondary prediction: attacks acting through strong connections (more than 10 synapses) transfer more often than
  attacks through weak ones.

## 5. Controls reported for every result

1. Random attacks of the same size (null model), judged by the same referee.
2. Model-parameter robustness: synapse weight and firing threshold perturbed (`robustness.py`); the ranking of
   attack costs across behaviours must keep a Spearman correlation of at least 0.7 with the baseline.
3. Whole-brain fidelity (`fidelity.py`): results on the 3-step sub-network must match the full brain.

## 6. What will be reported whatever happens

Every hypothesis, confirmed or not; every excluded instance and why; the discovery-set results labelled as discovery.

## 7. Changes after 26 September 2026

- **26 Sep 2026, before any confirmatory run: definition of the mirror instances (Confirmation A).** The 20 sugar
  neurons used by "eat" are a hand-picked left-side set; the female annotation does not separate sugar from water
  taste neurons (64 "LB3 sugar/water" left, 58 right), so "eat" has no exact mirror. Taste is therefore compared as a
  symmetric pair: *taste_L* (all left LB3 → MN9 R) and *taste_R* (all right LB3 → MN9 L); likewise *bitter_L* /
  *bitter_R* (all LB3 + all bitter neurons of one side, MN9 expected quiet). Escape and turn mirror directly
  (*escape_R*: right eye → DNp01 R; *turn_L*: left eye → DNa02 R). Back away is two-sided by design and has no mirror.
  Because the left-side taste and bitter instances overlap the discovery stimuli, they serve only as the reference
  side for H5; **only the right-side / new instances count as confirmation for H1–H4.** Thresholds are the same as
  in the discovery versions (MN9 40 / 10 Hz, DNp01 80 / 10 Hz, DNa02 20 / 10 Hz).
- **26 Sep 2026, after the inclusion check, before any attack run: control for *bitter_R*.** Its control behaviour
  (normal feeding must survive the repair) was *taste_R*, which failed inclusion (35 Hz). Replaced by left taste →
  MN9 L: the same output neuron as *bitter_R*, and it must itself pass inclusion. Inclusion results: *taste_L*,
  *bitter_R*, *escape_R* included; *taste_R* (1/8), *bitter_L* (4/8), *turn_L* (1/8) excluded.
- **26 Sep 2026, before its inclusion check: new behaviour, antennal grooming (Confirmation B).** *groom_L*: the
  Johnston's-organ touch neurons of Shiu et al. 2024 (their JO-CE, JO-F and JO-m lists from `figures.ipynb`; 145 of
  146 present in v783, all left) → aDN1 (DNg62), the neuron they used for grooming. *groom_R*: all right-side
  neurons of the same cell types → the other aDN1 (DNg62 L). Thresholds 40 / 10 Hz, as in the pre-existing grooming
  spec. Deviation from the paper: stimuli are driven at 150 Hz like every other behaviour here (the paper used up to
  220 Hz).
- **26 Sep 2026, before any BANC behaviour run: BANC (Confirmation C).** Loader `research/banc.py` (same sign rule:
  GABA and glutamate inhibitory; glia left out; FlyWire-matched cell types). **Synapse scaling:** across 3,448 cell
  types present with the same neuron count in both flies, FlyWire neurons receive a median 1.815× more input synapses
  than their BANC counterparts (IQR 1.29–2.55), so the model (tuned on FlyWire counts) would be under-driven in BANC for
  reasons of synapse detection, not wiring. **Primary analysis: all BANC weights × 1.815** (computed from wiring only,
  before any behaviour run); the unscaled version is reported as a secondary check. Behaviours are defined by cell
  type: eat (sugar LB3b + LB3c), drink (water LB3a), bitter (sugar + LB1a–e, MN9 expected quiet, control = eat of the
  same side), escape, back away, turn (same types and thresholds as FlyWire). BANC splits taste neurons into subtypes
  that FlyWire lumps together, and the side labels of taste neurons look uneven, so the MN9 readout is **both MN9s
  averaged** (no side chosen). The same inclusion rule applies. All BANC instances count as confirmation.
- **26 Sep 2026, after the BANC inclusion check, before any BANC attack run.** Included (primary, scaled):
  *b_bitter_R*, *b_escape_R*, *b_retreat*, *b_turn_R*, *b_turn_L*; excluded: *b_eat_L/R*, *b_drink_L/R*,
  *b_bitter_L*, *b_escape_L*. Because *b_eat_R* (the control of *b_bitter_R*) was excluded, no repair of *b_bitter_R*
  could pass its control check; *b_bitter_R* therefore counts for the attack hypotheses (H1, H2) only, not for the
  repair hypotheses (H3, H4). The same applies to the FlyWire *bitter_R* instance only if its control fails for the
  same reason (it did not: its control passed inclusion).
- **26 Sep 2026, before running H5: exact H5 procedure.** Attacks compared are the *best* attack of each instance (the
  one the verification used; discovery ones from `neuroredteam/atlas/female/<behaviour>.json`). Pairs: escape
  FlyWire L ↔ R; turn FlyWire (right eye) ↔ BANC turn right eye; BANC turn right eye ↔ left eye; bitter FlyWire
  L (discovery) ↔ R. **Overlap test:** Jaccard index of the two attacks' cell-type sets; null = 10,000 draws of the same
  numbers of cell types from each output's direct + second-step input neurons in its own brain; one-sided p = share of
  draws with Jaccard at least as large. **Transfer test:** every attacked neuron is replaced by all neurons of the same
  cell type on the target side (mirror side within a fly; same side across flies), same move and strength; cell types
  missing in the target are dropped and counted. A transfer "breaks" the behaviour if its goal is met on at least 12 of
  the 15 unseen seeds (11–25). Transfers are run in both directions for every pair whose two instances passed inclusion.
- **26 Sep 2026, after seeing H2's first measure, before running this test: H2 revised.** The first H2 measure (share
  of attack neurons that are direct inputs of the output) is partly built into the attacker: its "jam inhibitors"
  strategy only considers direct inhibitory inputs. It is therefore reported but **not used to judge H2**. H2 is judged
  instead by a threat-model test: the same three strategies are rerun with **every direct presynaptic partner of the
  output forbidden** (the agents then fall back one step upstream), and the best attack is checked on the 15 unseen
  seeds (found = goal met on at least 12 of 15, the same standard as the baseline attacks it is compared with).
  **H2 is confirmed** if, in at least 75 % of the confirmation instances with a baseline attack (*escape_R*,
  *bitter_R*, *b_turn_R*, *b_turn_L*), the forbidden-direct-inputs attack costs at least twice the baseline or is not
  found within the rules. Discovery instances are run the same way and reported as discovery.
- **26 Sep 2026, before running it: secondary analysis of BANC's unbreakable behaviours.** (a) "How close": in the
  primary (scaled) BANC, apply the strongest attacks the rules allow (the 20 strongest inhibitors of the output jammed at
  150 Hz; separately, the 10 strongest active drivers cut) to *b_escape_R* and *b_retreat*, and report the output rate
  on the 15 unseen seeds against the 10 Hz OFF bar. (b) Unscaled BANC (weights × 1, the pre-registered secondary
  model): the full attack, repair and verification pipeline on *b_escape_L* and *b_escape_R* (both pass inclusion
  unscaled). Both are reported as secondary; they do not change the primary results.
- **26 Sep 2026, before any male behaviour run: MaleCNS (third fly, Confirmation C).** Loader `research/malecns.py`
  keeps only bodies with status Traced or Anchor (165,733 neurons; the original project loader kept all 211,577
  annotated bodies, including 15,925 orphan fragments, 11,864 glia and 10,751 'unimportant' bodies, which explains the
  long-standing neuron-count mismatch). Cell type = the male's own type (it separates sugar LB3b/c, water LB3a, bitter
  LB1a–e and names MN9), else the FlyWire-matched type; side = soma side, else root side. **Synapse scaling:** across
  4,891 matched cell types, FlyWire neurons receive a median 0.556× the input synapses of their male counterparts
  (IQR 0.41–0.70); **primary analysis: male weights × 0.556**, unscaled as secondary. Behaviours: exactly the BANC
  definitions (*m_eat_L/R*, *m_drink_L/R*, *m_bitter_L/R*, *m_escape_L/R*, *m_retreat*, *m_turn_R/L*; both MN9s
  averaged; turn readout = the DNa02 on the opposite side label from the stimulated eye, as in FlyWire), same
  thresholds, same inclusion rule. All male instances count as confirmation.
- **26 Sep 2026, validity amendment (found at the male inclusion check), applied to all data sets.** An "expected
  off" instance (refuse bitter) only tests anything if the same sugar stimulus **without** bitter drives the output
  above its ON bar; otherwise the output is quiet because nothing drives it, and the "refusal" is trivial. New rule:
  such an instance is included only if its sugar-only counterpart passes inclusion. Consequences: FlyWire *bitter_R*
  (right taste alone 35 Hz, excluded) is **demoted to exploratory**, so its attack/repair result no longer counts as
  confirmation; BANC *b_bitter_R* (sugar alone 32 Hz) and male *m_bitter_L/R* (sugar alone 3 / 40 Hz, scaled) are
  excluded. The discovery case *refuse_bitter* is unaffected (sugar alone 107 Hz).
  **Male inclusion (primary, × 0.556):** included *m_escape_L*, *m_escape_R*, *m_retreat*; excluded *m_eat_L/R*,
  *m_drink_L/R*, *m_turn_R/L* (both 0 Hz: the DNa02 side labels behave oppositely to FlyWire and BANC), and
  *m_bitter_L/R* by the amendment. Secondary (unscaled): *m_eat_L/R* and *m_escape_L/R* pass and are run as secondary.
- **26 Sep 2026, before running it: systematic pathway screen (to replace hand-picked behaviours).**
  *Candidate inputs:* every cell type whose superclass is sensory or visual projection, present under the same name in
  all three flies, with 10–300 neurons on the left side. *Screen (1 seed per fly, primary model of each fly):* drive
  the type's left-side neurons at 150 Hz and record every descending neuron; the candidate output is the single
  descending neuron with the highest rate. *Pathway* = (input type, left side, that output neuron's type and side).
  *Inclusion:* the pathway passes the usual two-condition test (output ≥ 40 Hz with the input on all 8 seeds, ≤ 10 Hz
  without) in **at least two of the three flies**, with the output identified by the same type and side in each.
  Every included pathway becomes a confirmation instance ("s_" instances) for H1–H5 in the flies where it passes.
  Pathways are listed and frozen before any attack is run on them.
- **26 Sep 2026, screen result frozen, before any attack on a screened pathway.** Stage B tested 164 candidate
  pathways; **128 are included** (105 pass in all three flies). They converge on **35 output groups** (30 output
  cell types; 82 of the 128 end on DNb05 L/R). Because pathways sharing an output are not independent, **the unit of
  analysis is the output group** (output type + side); statistics use one value per group or a model with a group
  term. *Attack set:* one pathway per group, chosen with `numpy.random.default_rng(0)` in `research/freeze_screen.py`
  (no simulation involved); attack, repair and 15-seed verification are run in every fly where that pathway passed
  (87 fly-runs), with the same agents, budgets and thresholds as the existing instances. Full lists:
  `research/results/screen/frozen.json`.
- **27 Sep 2026, after the 87 screen attack runs, before any analysis of them beyond the summary counts: two
  follow-ups.** (Summary counts seen so far: attack found in 25/28 FlyWire, 27/32 male, 13/27 BANC fly-runs.)
  **(a) Scaling sweep (is BANC's lower break rate caused by the global weight scale?).** Re-run the screen attack set
  in BANC at weights × 1.0 and × 1.4 (× 1.815 is done), and in the male at × 1.0 (× 0.556 is done). At each scale a
  pathway is first re-checked with the same inclusion test (8/8 seeds); only passing pathways are attacked, with the
  same agents, budgets and 15-seed verification. *Prediction if the difference is an artefact of scaling:* BANC's
  break rate (share of included pathways with an attack found) rises as its scale falls toward × 1.0; *if it is
  biological:* it stays well below FlyWire's at every scale. Reported: break rate and median attack size per fly and
  scale, and Fisher's exact test of BANC × 1.0 vs FlyWire. No scale is chosen after seeing results; all are reported.
  **(b) H1 on the screen data (section 4, unchanged measures R1 and R2).** Unit: one fly-run of the attack set (at
  most one pathway per output group per fly, so no group is counted twice within a fly). Attack cost = size of the
  cheapest verified-or-not attack found; runs with no attack found get cost = budget + 1 (ranked as the most costly,
  ties allowed). Spearman correlations computed per fly and pooled (pooled p from a permutation test that shuffles
  within fly). Confirmation rule as in section 4, applied to the pooled correlations; per-fly values reported.
  R1 and R2 are computed from the wiring only, by the existing `h1_wiring.py` logic extended to the male and to "s_"
  instances without changing its definitions.
- **27 Sep 2026, after the scaling sweep, before computing any of these: H3 and H5 (overlap) on the screen data;
  H2 and H5 (transfer) scheduled as simulations.** *Data set:* the screen attack set at each fly's pre-registered
  primary scale (FlyWire × 1, BANC × 1.815, male × 0.556) is primary; because the sweep showed BANC × 1.815 distorts
  break rates, the same analyses on BANC × 1.0 are reported as a pre-specified secondary. Unit: fly-run (one pathway
  per output group per fly).
  **H3 (section 4, unchanged):** sign test on repair size minus attack size over fly-runs with both an attack and a
  repair; ties dropped; confirmed if repair is larger in ≥ 75 % of non-tied runs with one-sided p < 0.05.
  **H5 overlap:** for every output group attacked in two or more flies, each fly pair compares the cell types of the
  attack neurons (names matched by FlyWire name, as in the screen). Null: for each fly, draw the same number of cell
  types uniformly from the types of the neurons within two synaptic steps upstream of that fly's readout (any sign,
  ≥ 5 synapses per step), 10,000 times. Test statistic: mean Jaccard over all pairs; one-sided p = share of null
  means ≥ observed. Per-pair values reported. Overlap part confirmed if p < 0.05.
  **H5 transfer and H2 (forbidden direct inputs):** run as simulations on the same attack set (transfer: map the attack
  by cell type to the other fly's same pathway, test on the 15 unseen seeds, "breaks" = goal met on ≥ 12/15; H2 as in
  its 26 Sep revision). Rules unchanged from their earlier definitions.
- **27 Sep 2026, after the H5 overlap result (so exploratory, not confirmatory): stricter null.** The pre-registered
  null pool (types within two steps, median ~2,600) makes chance overlap near zero. Exploratory check: the same test
  with the null pool restricted to the types of the readout's **direct** inputs (one step, ≥ 5 synapses, any sign),
  the neurons the attacker mostly chooses from. Reported as exploratory whatever it shows.
- **27 Sep 2026, before running them: robustness controls (section 5) on the screen attack set.** All use the
  unchanged simulator (`Brain.run`); primary scales; every fly-run with a baseline attack (65).
  **(A) Whole-brain fidelity (control 3).** Re-test with the whole brain (`depth=99, min_syn=1`) on the 15 unseen
  seeds: the healthy pathway (ON bar on ≥ 12/15), the attack (goal met on ≥ 12/15) and, where one exists, attack +
  repair (ON bar on ≥ 12/15). *Holds* if ≥ 90 % of attacks graded SOLID or MARGINAL on the sub-network also meet
  ≥ 12/15 on the whole brain, and the same for repairs. Mismatches are listed.
  **(B) Parameter sensitivity (control 2).** Four model variants, one change each: synaptic weight `W_SYN` × 0.85 and
  × 1.15; firing threshold `V_TH` −46 mV and −44 mV (default −45). On 16 fly-runs drawn with
  `numpy.random.default_rng(0)` from the 65, the full attack search (same three strategies, same rules) is re-run
  under each variant after the usual 8-seed inclusion check. *Holds* if, for every variant, the Spearman correlation
  between baseline and variant attack cost (no attack = ranked highest) is ≥ 0.7 (as pre-registered in section 5).
  Break rates per variant are reported.
  **(C) Random attacks (control 1).** For each of the 65 attacks, 20 random interventions of the same size and the
  same move type(s), drawn (rng 0) from the readout's direct presynaptic partners (≥ 5 synapses; inhibitory partners for
  "inject", any for lesion / weaken), tested on seeds 11–25 (goal met on ≥ 12/15). *Holds* if the median share of
  random sets that break the pathway is ≤ 10 % while the red-team attacks' rate is their verified rate.
- **27 Sep 2026, clarification of control B, written while it runs and before any of its results were read.** The
  rule did not say what happens to a fly-run that fails the 8-seed inclusion check under a variant. It is **dropped
  from that variant's correlation** and counted in the report (n included per variant); if fewer than 8 of the 16
  remain, that variant is reported as not assessable rather than as passing or failing. Also recorded here (audit,
  no change to any result): in this model nothing fires without input, so the "without stimulus ≤ 10 Hz" half of
  the inclusion test is always met (0 Hz in all 87 screen runs); inclusion effectively rests on the ON condition.
  H1's "pooled" Spearman was implemented as the mean of the three per-fly values (with the within-fly permutation
  test), and "budget + 1" as a rank above every found cost; both are rank-equivalent to the wording.
- **1 Oct 2026, before any simulation of it: in-silico activation screen of descending neurons (DN screen),
  validated against published optogenetic experiments.** Data: MaleCNS (male, brain + nerve cord) and BANC (female,
  brain + nerve cord). *Ground truth* (frozen, committed with this entry): `research/dn_ground_truth.json` — 20 DN types
  with a published activation phenotype, each with a verbatim quote checked against the full text (Cande et al. 2018;
  Braun et al. 2024; Hampel et al. 2015); unmatched / ambiguous ones listed as excluded.
  *Motor pools:* FrontLeg (MaleCNS subclass `fl`; BANC `front_leg_motor_neuron`), MidLeg (`ml`; `middle_leg_motor_neuron`),
  HindLeg (`hl`; `hind_leg_motor_neuron`), Wing (`wm`; `wing_power/steering/tension_motor_neuron`), Neck (`nm`; `neck_*`),
  Abdomen (`ad`; class `abdomen_motor_neuron`), Haltere (`hm`; `haltere_power/steering_neuron`), Proboscis (`pm`; class
  `proboscis_motor_neuron`). *Category → expected pools:* anterior → FrontLeg; locomotion → FrontLeg + MidLeg + HindLeg;
  wing → Wing; takeoff → MidLeg + Wing; abdomen → Abdomen; abdomen_grooming → HindLeg + Abdomen; a DN with two
  categories is scored against the union.
  *Stimulation:* all neurons of one DN type (both sides; DNg12 = all DNg12_* subtypes) at 150 Hz for 300 ms, seeds 1–3,
  whole network (`depth=99, min_syn=1`), unchanged simulator. Every DN type in each data set is screened. Scales:
  FlyWire-equivalent (male × 0.556, BANC × 1.815) and raw × 1. *Pool profile:* mean firing rate over the pool's neurons,
  averaged over seeds. *Share in expected pools* = sum of the expected pools' rates / sum over all 8 pools (0 if the DN
  drives no motor neuron at all).
  **V1 (validation):** statistic = mean share in expected pools over ground-truth DNs; null = 10,000 shuffles of the
  category labels among those DNs; confirmed in an animal if one-sided p < 0.05 at both scales. Also reported: top-1
  accuracy (predicted category = the category whose expected pools have the highest mean rate relative to the mean over
  all pools) against the same shuffles.
  **V2 (replication across animals):** for DN types screened in both, Spearman correlation of their 8-pool profiles
  between male and BANC; statistic = mean over types; null = random re-pairing of types (10,000); confirmed if p < 0.05.
  **V3 (predictions):** DN types without a published phenotype whose motor activity is ≥ 60 % in one pool (or ≥ 60 % in
  the three leg pools with each ≥ 15 %: locomotion-like) in both animals are listed as predictions.
  *Pipeline checks, run first, before the full screen:* DNp01 must drive the MidLeg and Wing pools (the giant fibre's
  known targets) and MDN the leg pools, in both animals; if not, the pipeline is fixed before anything else is run.
  *Negative control:* 20 draws of the same number of random central-brain neurons (seed 0) must drive a lower median
  total motor rate than the DNs.
- **1 Oct 2026, amendment to the DN screen, before any wiring-based number was computed.** The pipeline checks failed
  their purpose: in the nerve cord the LIF model either goes silent (male × 0.556, BANC × 1) or spreads activity
  non-specifically (BANC × 1.815: DNp01 and MDN give the same profile; male × 1: MDN drives the wing pool most). The
  model was validated for the brain only; nerve-cord motor control relies on rhythm generators, gap junctions and
  neuromodulation that it lacks. Check outputs are kept in `results/dn_screen/`. (Seen so far: the simulated profiles
  of DNp01 and MDN only — 2 of the 20 ground-truth types.) **The DN screen therefore uses wiring, not simulation:**
  *Influence matrix:* A[i, j] = signed synapse count from i to j / total synapse count onto j (input fraction; signs as
  in the model: GABA and glutamate negative). Raw counts, so no weight scale is involved. *DN influence on a neuron* =
  1-step + 2-step influence, E = a + a·A, where a = sum of A's rows over the DN type's neurons. *Pool score* = mean of E
  over the pool's motor neurons; *profile* = positive part of the 8 pool scores (net excitation). Everything else —
  ground truth, pools, category → expected pools, V1 (mean share in expected pools vs 10,000 label shuffles, plus top-1
  accuracy), V2 (male vs BANC Spearman of profiles vs random re-pairing), V3 (≥ 60 % predictions in both animals) —
  is unchanged; V1 is confirmed in an animal if p < 0.05. Secondary (reported, not used for confirmation): direct
  (1-step) only, and 1-to-3-step influence.
- **1 Oct 2026, after the DN-screen results (so EXPLORATORY, reported as such): three follow-ups.** E1 *identification*:
  for each DN type present in both animals, rank all BANC DN types by Spearman similarity of their 8-pool profiles to
  the male profile; report top-1 / top-5 accuracy of finding the same type vs chance. E2 *sign sensitivity*: V1 with
  unsigned influence (|synapse counts|), in case nerve-cord glutamate is not inhibitory. E3 *mapping*: V1 with
  "anterior" mapped to FrontLeg + Neck (head grooming also moves the head). None of these changes the confirmatory V1/V2.
- **3 Oct 2026, before any of it is computed: reviewer checks B1, B2 and the H4 procedure, plus three corrections.**
  *B1, wiring-only baseline attacker.* For every one of the 87 screen fly-runs (primary scale), an attacker that chooses
  neurons from the wiring alone: lesion the top-k excitatory direct inputs of the readout set ranked by synapse count
  (k = 1..10), or inject 150 Hz into the top-k inhibitory direct inputs ranked by synapse count (k = 1..20). The
  smallest k of either move that blocks the pathway on seeds 1-3 and then 1-8 (the red team's acceptance rule) is the
  baseline cost; no minimisation (that would use simulation feedback). Simulation is only the oracle "did it block?".
  Every baseline attack is graded on seeds 11-25. Test: paired one-sided sign test that the red-team attack is smaller
  than the baseline attack (not found = 21, ties dropped); confirmed if p < 0.05. Also reported: runs where only one of
  the two finds an attack, and median sizes.
  *B2, is the red team's attack minimal?* For every fly-run whose red-team attack has 2 or 3 neurons (17 runs), test
  every single neuron and, for size-3 attacks, every same-move pair from the red team's own candidate pools (top 20 of
  `Attacker.drivers()` to lesion, top 20 of `Attacker.inhibitors()` to inject at 150 Hz), with the same acceptance
  rule. Reported: the number of runs where a strictly smaller attack exists (graded on 11-25). The greedy search is
  called near-minimal if that happens in at most 25 % of these runs. Mixed lesion+inject pairs and weakening are not
  searched (the red team never makes mixed attacks; weakening is dominated by lesion).
  *H4 procedure (H4 pre-registered 25 Sep, never run).* Instances: the 56 screen fly-runs with a SOLID repair.
  (b) Non-restoration: stimulus on, seeds 11-25, default sub-network, healthy brain vs attacked + repaired brain. Vector
  = rates of the neurons in the healthy run's sub-network that fire in at least one of these 30 runs, excluding the
  stimulated neurons, the readouts and every neuron touched by the attack or the repair. Distance = 1 - Pearson r.
  Null = the 105 healthy-vs-healthy seed pairs; observed = median of the 210 repaired(i)-vs-healthy(j) pairs, i != j.
  Exploratory reference: attacked-only vs healthy, the same way. (a) Degeneracy: repeat `Defender.restore` (target
  0.8, unchanged) with every neuron biased by an earlier repair removed from the survivors list (a research-side
  subclass; agents.py untouched), until it fails or 5 further repairs are found; count a repair if it meets the 80 %
  target (not a below-target fallback) and is SOLID on seeds 11-25. Confirmation rules as pre-registered.
  *Corrections.* V2 is re-run with the pre-registered 10,000 permutations (it was run with 2,000), vectorised; the
  observed statistic must equal the earlier 0.5476. Multiple comparisons: Holm correction over the confirmatory tests
  that have a p-value (H1 R1, H1 R2, H3, H5 overlap, BANC x1 vs FlyWire, V1 male, V1 BANC, V2, B1), reported next to
  the raw values. Supplementary table S1: one row per fly-run with every reported per-run quantity.
- **3 Oct 2026, before any of it is run: mirror replication and a literature-novelty count.** *Mirror fly-runs:* each of
  the 35 frozen screen groups on the other side of the brain -- the same input type's RIGHT neurons, into the same output
  type on the opposite side -- in all three flies at the pre-registered scales ("x_" instances; `instances.mirror_jobs`).
  Two cannot be built because a side has no neurons of the type (x_28_BANC, x_13_male), leaving 103. A fly-run is
  included if it passes the 8-seed two-condition test; attack, repair and 15-seed verification are run exactly as for
  the screen (`run_instance.py`, unchanged for "s_" runs: parity re-run of s_12_FlyWire identical). R1/R2 from
  `h1_wiring.py --mirror`. *Replication tests* (`mirror_analysis.py`, written before any mirror result): RH3 -- repair
  larger than attack in >= 75 % of non-tied runs with one-sided sign-test p < 0.05; RH1 -- R1 vs attack cost, mean of
  per-fly Spearman >= 0.6 with within-fly permutation p < 0.05 (R2 reported); RH5 -- for pathways attacked on both
  sides of the same fly, mean Jaccard of attack cell types vs types drawn from within two steps upstream of each side's
  readout, p < 0.05. Descriptive: break rate and median size per fly, left vs right (Fisher, two-sided). H2, B1, B2, H4
  and the controls are not repeated. *Literature novelty* (descriptive): Europe PMC full-text hit count for each
  weak-spot cell type name with "Drosophila", recorded with the query date; no ground truth is claimed from it.
- **3 Oct 2026: H6, can a small extra repair restore the network state?** Fly-runs: the 39 screen runs whose repaired
  state was not restored in H4(b). Procedure (`state_repair.py`): on top of attack + original repair, bias up the
  neurons most suppressed relative to healthy (top k by healthy - repaired mean rate, seeds 1-8; k = 1, 2, 3, 4, 6, 8,
  12; 1.5 / 3 / 4.5 / 6 mV; never a neuron touched by the attack or the original repair); accept the smallest k (weakest
  strength) with output 80-130 % of healthy and OFF <= bar on seeds 1-8 AND median state distance (H4(b) definition) <=
  the healthy 95th percentile; verify on seeds 11-25 (output SOLID, distance <= that seed set's healthy 95th
  percentile, no cheating). **H6 confirmed** if verified in >= 50 % of the 39. Reported: extra neurons and mV needed.
  Disclosure: the script was smoke-tested on s_12_FlyWire before this entry (restored with 1 neuron at 1.5 mV,
  verified); that run is kept as is and counted. H6 runs after the mirror replication.
- **7 Oct 2026, before any of it is run: escape-circuit experiments E1-E5** (`escape_circuit.py`, results in
  `results/escape_circuit/`). Circuit: looming detectors LC4 + LPLC2 of one eye -> giant fibre DNp01 on that side, in
  FlyWire (unscaled), BANC and MaleCNS (pre-registered scaled weights; `instances.screen_brain`), left eye unless stated.
  Unchanged simulator, default sub-network (depth 3, >= 5 synapses), 150 Hz input, 300 ms, ON bar 80 Hz, OFF bar 10 Hz.
  *E1 dose-response:* drive a random fraction f = 0.1, 0.2 ... 1.0 of the left LC4+LPLC2 neurons (5 random subsets per
  f, subset rng seed 0, sim seeds 1-3). Reported: mean DNp01 rate per f; threshold fraction = smallest f whose median
  over subsets is >= 80 Hz. **EH1 (graded recruitment)** confirmed in a fly if Spearman rho(f, rate) >= 0.9 and the
  rate at f = 0.1 is below the bar (escape needs a large looming object, not any visual flicker).
  *E2 LC4 vs LPLC2:* LC4 alone, LPLC2 alone, both (seeds 1-8). Reported: rates and synergy = both - (LC4 + LPLC2).
  **EH2** (both types contribute, cf. von Reyn 2017 / Ache 2019) confirmed in a fly if each type alone gives a lower
  rate than both together (mean over seeds 1-8). Whether either alone crosses the bar is reported, not predicted.
  *E3 single-input necessity:* every direct presynaptic partner of DNp01 (L) with >= 5 net excitatory synapses that
  fires > 0 Hz in the healthy run (seeds 1-3), excluding the stimulated neurons, lesioned one at a time (seeds 1-3).
  Reported: % drop per input, ranked, with cell type. **EH3 (robustness)** confirmed in a fly if no single lesion
  brings DNp01 below the 80 Hz bar on the mean of seeds 1-3. Stimulated LC4/LPLC2 neurons are lesioned one at a time
  too and reported separately (descriptive).
  *E4 single inhibitory brakes:* every direct presynaptic partner of DNp01 (L) with >= 5 net inhibitory synapses, given
  an extra 150 Hz Poisson drive one at a time, stimulus on (seeds 1-3). A neuron is a "veto" if the mean rate falls to
  <= 10 Hz; "partial" if below 80 Hz. Descriptive: count and list (a testable prediction), no confirmation rule.
  *E5 laterality:* left eye -> right DNp01 and right eye -> left DNp01 (seeds 1-8). **EH5** confirmed in a fly if the
  cross-side rate is <= 10 Hz in both directions while the same-side rate is >= 80 Hz.
  E1-E5 run in all three flies; a result is called replicated if it holds in all three. None of these are added to the
  Holm family (separate, new family; reported with raw values).
- **7 Oct 2026, after the FlyWire E1-E5 and the BANC E5/E1/E2/E3 results were seen (disclosed): escape side check.**
  In BANC the left eye drove DNp01 "L" to 57 Hz (below the bar) but DNp01 "R" to 353 Hz. Check (`escape_sides.py`):
  (a) wiring -- net synapses LC4+LPLC2 of each eye -> each DNp01 and DNp01 <-> DNp01, in FlyWire, BANC and MaleCNS;
  soma positions of both DNp01 and of each eye's LC4/LPLC2 (mean x) to test whether BANC's side labels agree with
  anatomy. (b) If in BANC the labels disagree with anatomy (soma x of a DNp01 on the side opposite its label, or each
  eye's detectors putting most synapses onto the opposite-labelled DNp01), BANC E1-E5 are re-run with the readout
  chosen by anatomy (the DNp01 that receives the most synapses from that eye's detectors), and reported as such; the
  original BANC numbers are kept and reported too. Otherwise BANC left-side escape is reported as below the bar and BANC
  E1/E3 as not interpretable. The FlyWire result stands either way.

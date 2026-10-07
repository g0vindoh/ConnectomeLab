# Abstract and figure legends (DRAFT 1, 3 Oct 2026 — positive-only working draft, not complete)

## Abstract (working version; final version after all results are approved)

Whole-brain connectomes now allow the entire nervous system of an animal to be simulated, but it is unclear how fragile
the behaviours these models produce are, and whether that fragility is shared across animals. We adapted red teaming —
the adversarial testing used in AI safety — to connectome models: an automated attacker searches for the smallest set of
neurons whose perturbation blocks a sensorimotor pathway, a defender searches for the smallest repair, and every result is
re-tested on held-out random seeds. In a pre-registered screen of 128 pathways that work reliably in at least two of three
Drosophila connectomes (FlyWire, BANC and MaleCNS), most pathways were blocked by perturbing about three neurons, repairs
cost more than attacks, and the number of strong drivers of a pathway's output predicted how hard it was to break in every
animal. The cell types used to break a pathway were shared across animals far above chance and were mostly inhibitory
neurons whose activation shuts the pathway down. Results held on the whole brain, against random attacks of the same size
and under changes to the model's parameters. A wiring-based screen of all descending neurons showed that male and female
nerve cords route the same descending neurons to the same motor pools, closely enough to identify neurons across animals.
We provide the conserved weak-spot cell types and 113 descending-neuron motor predictions as testable hypotheses.

## Figure legends

**Figure 1. Red-team / blue-team framework.** A connectome (FlyWire, BANC or MaleCNS) is simulated as a leaky
integrate-and-fire network. A pathway passes its test if its descending-neuron output fires above threshold when the
input is driven. The red team searches for the smallest attack that blocks the output; the blue team for the smallest
repair; an independent referee re-tests both on 15 seeds unseen during the search.

**Figure 2. Systematic pathway screen.** (A) Screen funnel: 96 input types present in all three animals, 164 candidate
pathways, 128 passing in ≥ 2 animals, 105 in all three, 35 output groups. (B) Included pathways per output group;
pathways converge on few outputs (DNb05 receives 82).

**Figure 3. Small attacks and costlier repairs.** (A) Size of the smallest verified attack for each animal-run (dots) with
the median (line). (B) Repair size against attack size per run; points above the diagonal are runs where repair cost
more (45 of 56; sign test p = 3 × 10⁻⁶).

**Figure 4. Strong drivers predict attack cost.** Attack size against the number of strong drivers of the output (R1,
log scale) for each animal; open circles mark runs with no attack within the attacker's limits. Spearman ρ per animal and
pooled (permutation test).

**Figure 6. Weak spots across animals.** (A) Mean Jaccard overlap of the cell types used by matched attacks in different
animals, compared with two chance levels. (B) [pending]

**Figure 7. Robustness.** (A) Share of attacks and repairs found on the 3-step sub-network that also hold on the whole
brain. (B) Share of random same-size attacks that block the pathway. (C) Rank correlation between baseline and re-run
attack costs under four changes to the model's parameters.

**Figure 8. Descending-neuron motor wiring.** (A) Share of each descending neuron's influence that reaches the motor pools
expected from its published phenotype, per animal. (B) Identification of descending-neuron types across animals from
their motor-pool profiles (top-1 and top-5 accuracy against chance).

**Table 1. Conserved weak-spot cell types.** Cell types used by the red team to break the same pathway in two or more
animals, with the move that breaks it (activation or silencing), predicted transmitter and the animals in which it was
found (`results/predictions/predictions.md`).

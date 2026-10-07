# Introduction and Related Work (DRAFT 1, 3 Oct 2026 — positive-only working draft, not complete)

## Introduction

Complete synapse-level wiring diagrams now exist for whole animal brains. The FlyWire consortium reconstructed every one
of ~139,000 neurons in the brain of an adult female *Drosophila melanogaster* [Dorkenwald 2024] and typed them
[Schlegel 2024]; a second female brain and nerve cord (BANC) and a male central nervous system (MaleCNS) followed. Shiu et
al. [2024] showed that a leaky integrate-and-fire network built directly from the FlyWire wiring, with no fitted
parameters, predicts which neurons drive sensorimotor behaviours such as feeding, and these predictions were confirmed
experimentally. Connectome-constrained models are therefore becoming predictive tools in their own right
[Lappalainen 2024].

A wiring diagram invites questions that go beyond what a circuit does: how a behaviour can *fail*. Which neurons is a
behaviour truly dependent on? How few perturbations are enough to disable it, and what does it take to restore it? Is
this fragility a property of a particular animal, or of the species' wiring plan? Answering these by hand is
impractical: the number of neuron combinations grows combinatorially, and intuitive choices — the most connected or most
active neurons — are not necessarily the ones that matter.

In AI safety and computer security, such questions are answered by *red teaming*: an adversary systematically searches
for the smallest input or change that makes a system fail, and a defender searches for fixes [Ganguli 2022]. Here we
bring this approach to whole-brain connectome models. An automated red-team agent searches for the smallest set of
neurons whose silencing, inhibition or weakening blocks a sensorimotor pathway; a blue-team agent searches for the
smallest repair that restores it; and an independent referee re-tests every result on random seeds never used during
the search. All hypotheses, inclusion rules and analyses were pre-registered before the corresponding simulations.

We apply this framework to three connectomes — FlyWire, BANC and MaleCNS — through a systematic, pre-registered screen
of 128 sensory-to-descending pathways that work reliably in at least two of the three animals. We find that most
pathways can be blocked by perturbing about three neurons, that repair costs more than attack, that the number of strong
drivers of a pathway's output predicts how hard it is to break, and that the cell types used to break a pathway are
shared across animals far above chance. A wiring-based screen of every descending neuron type shows that male and female
nerve cords route the same descending neurons to the same motor pools, closely enough to identify neurons across animals
from their motor wiring alone. We list the conserved weak-spot cell types as testable predictions.

## Related work

**Whole-brain connectomes and cell typing.** FlyWire [Dorkenwald 2024; Schlegel 2024], BANC and MaleCNS provide complete
or near-complete wiring diagrams with matched cell types, enabling comparison of the same circuits across animals and
sexes.

**Connectome-based models.** Shiu et al. [2024] simulated the entire FlyWire brain as a leaky integrate-and-fire network
and predicted neurons for feeding and grooming; Lappalainen et al. [2024] showed that connectome-constrained networks
predict neural activity across the visual system. We use the Shiu et al. model unchanged.

**Perturbation and lesion analysis.** Classical lesion studies and network-control analyses ask which nodes a function
depends on. Our approach differs in three ways: the search is performed by agents on a dynamical model rather than on
graph statistics alone; repair is searched for as well as attack; and every result is verified on held-out seeds.

**Descending control of behaviour.** Optogenetic activation screens have mapped descending neurons to behaviours
[Cande 2018; Braun 2024], and individual descending neurons for escape [von Reyn 2017; Ache 2019], backward walking
[Bidaye 2014] and steering are well characterised. These studies provide the ground truth for our descending-neuron
analysis.

**Embodied simulation.** NeuroMechFly [Lobato-Rios 2022; Wang-Chen 2024] on MuJoCo [Todorov 2012] lets the model's
decisions drive a physics-simulated body; we use it for the interactive demonstration accompanying this work.

**Red teaming.** Systematic adversarial testing is standard for AI models [Ganguli 2022]; to our knowledge it has not
previously been applied, in automated form with repair and held-out verification, to a whole-brain connectome model.

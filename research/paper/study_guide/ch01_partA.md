# How to use this guide

This guide takes you from zero to the level where you can defend the NeuroRedTeam paper in front of a journal reviewer, your mentor or an interview panel. It is written in six parts, each building on the one before:

- **Part A — Foundations:** neurons, synapses, the fruit-fly brain, connectomes.
- **Part B — Simulating a brain:** the leaky integrate-and-fire model, networks, randomness and seeds.
- **Part C — Our method:** pathways, the red team, the blue team, verification on unseen seeds.
- **Part D — Our experiments:** the screen, hypotheses H1–H6, robustness controls, the reviewer checks, the mirror replication and the descending-neuron study.
- **Part E — Statistics from zero:** p-values, correlation, sign tests, permutation tests, multiple comparisons, pre-registration.
- **Part F — Mastery:** the code, the paper section by section, limitations, related work, and a reviewer question bank.

Every lesson explains things twice: first the **technical version** (the words you will use in the paper and in front of experts), then an **everyday-terms box** that makes the idea concrete. Yellow **key-point boxes** mark things you must remember. Each lesson ends with self-check questions — try to answer them out loud before moving on.

! You do not need to memorise every number. You need to understand every idea well enough to explain it in your own words, and know where to look up the exact numbers (Appendix B is a cheat sheet).

# Part A — Foundations

## Lesson 1 · What is a neuron?

### Technical version
A **neuron** is a cell that carries electrical signals. It has three main parts:

- **Dendrites** — branches that *receive* signals from other neurons.
- **Cell body (soma)** — combines (adds up) the incoming signals.
- **Axon** — the output cable that *sends* the neuron's signal to other neurons.

Every neuron keeps an electrical voltage across its membrane, the **membrane potential**. At rest it sits at a negative value — in our model **−52 mV** (millivolts), the *resting potential*. Incoming signals push the voltage up (excitation) or down (inhibition). If the voltage crosses a **threshold** — **−45 mV** in our model — the neuron fires a **spike** (an *action potential*): a brief, all-or-nothing electrical pulse that travels down the axon. Immediately afterwards the voltage is reset and the neuron cannot fire again for a short **refractory period** (2.2 ms in our model).

A neuron's activity is usually described by its **firing rate**: spikes per second, in hertz (Hz). 40 spikes in one second = 40 Hz. In our project, a behaviour counts as "ON" when the output neuron fires at **40 Hz or more**, and "OFF" when it fires at **10 Hz or less**.

> Think of a neuron as a bucket with a small hole in the bottom. Water poured in is incoming signal; the hole slowly drains it (the "leak"); when the water reaches a line near the top (the threshold) the bucket tips over and splashes (a spike), empties, and starts filling again. The faster you pour, the more often it tips — a higher firing rate.

! The bucket picture is not just an analogy: it is exactly the model we use, the *leaky integrate-and-fire* neuron (Lesson 5).

### Self-check
1. Name the three parts of a neuron and what each does.
2. What must happen for a neuron to spike? What happens right after?
3. A neuron fires 25 spikes in half a second. What is its firing rate?

## Lesson 2 · Synapses, excitation and inhibition

### Technical version
Neurons talk to each other at **synapses** — tiny contact points where the axon of one neuron (the *presynaptic* neuron) meets the dendrite of another (the *postsynaptic* neuron). When the presynaptic neuron spikes, it releases chemical messengers called **neurotransmitters** into the synapse, which change the voltage of the postsynaptic neuron.

- **Excitatory** synapses push the postsynaptic voltage *up*, towards the threshold — they make firing more likely. In the fly brain the main excitatory transmitter is **acetylcholine**.
- **Inhibitory** synapses push the voltage *down*, away from the threshold — they make firing less likely. In the fly brain the main inhibitory transmitters are **GABA** and, in most of the brain, **glutamate** (which in flies often acts through an inhibitory chloride channel).

Two neurons are often connected by many synapses. The **number of synapses** from A to B is a good proxy for how strongly A influences B. This is the key assumption of connectome models: **connection strength ∝ synapse count**.

In our model each synapse changes the target's voltage by **0.275 mV** per spike (positive for excitatory, negative for inhibitory). A connection with 20 synapses therefore delivers 20 × 0.275 = 5.5 mV per spike — enough to bring a resting neuron (−52 mV) most of the way to threshold (−45 mV) on its own.

> Excitatory synapses are like people pouring water into your bucket; inhibitory synapses are like people scooping water out. Whether the bucket tips depends on the balance — and on how many cups each person holds (synapse count).

! **Inhibition is central to our results.** The red team's favourite way to break a pathway turned out to be *switching on* inhibitory neurons that already connect to the output — pressing the brake rather than cutting the cable.

### Self-check
1. What is the difference between an excitatory and an inhibitory synapse?
2. Which transmitters are excitatory and inhibitory in our fly model?
3. Why do we treat synapse count as connection strength? What could be wrong with that assumption? (Hint: synapses differ in size and type.)

## Lesson 3 · Why the fruit fly?

### Technical version
*Drosophila melanogaster*, the common fruit fly, is one of the most important animals in neuroscience:

- Its brain has about **140,000 neurons** (a human brain has about 86 billion) — small enough to map completely, but complex enough to produce rich behaviour: walking, flying, escaping, feeding, grooming, courtship, learning.
- It has the best **genetic toolkit** of any animal: scientists can switch specific neuron types on or off using light (**optogenetics**) or heat, using genetically engineered fly strains called **driver lines** (for example *split-GAL4* lines, which target one cell type).
- Many neurons are **identifiable**: the same neuron type, with the same name, exists in every fly, on both sides of the brain. This lets us compare *the same circuit* across animals.

Key anatomical terms you will meet:

- **Brain** (in the head) and **ventral nerve cord (VNC)** — the fly's equivalent of a spinal cord, in the thorax, which controls the legs, wings and neck.
- **Sensory neurons** — detect light, touch, taste, smell and so on. **Visual projection neurons** (names like LC4, LPLC2, LC10a) carry processed visual information from the eye's optic lobes into the central brain.
- **Descending neurons (DNs)** — about 500 types of neurons that carry commands *down* from the brain to the nerve cord. They are the bottleneck between "decision" and "action". Famous examples: the **giant fibre (DNp01)**, which triggers escape take-off, and the **moonwalker descending neuron (MDN)**, which triggers backward walking.
- **Motor neurons** — in the nerve cord, they drive the muscles.

> The fly brain is like a small city that is fully mapped and where you can switch on any single street light by remote control. That makes it the perfect place to test ideas about how wiring produces behaviour.

### Self-check
1. Give three reasons neuroscientists use the fruit fly.
2. What is a descending neuron, and why are they important for our project?
3. What is a driver line, and why does it matter for testing our predictions?

## Lesson 4 · What is a connectome?

### Technical version
A **connectome** is a complete wiring diagram of a nervous system: every neuron and every synapse between them. It is made by:

1. Cutting the brain into thousands of ultra-thin slices and imaging each one with an **electron microscope** (resolution of a few nanometres — enough to see individual synapses).
2. Using AI to trace each neuron through the image stack (**segmentation**) and to detect synapses.
3. Having human experts **proofread** the result, fixing errors, and **annotating** each neuron with a cell type, side (left/right), predicted neurotransmitter, and class (sensory, descending, motor…).

The result is, mathematically, a **directed weighted graph**: nodes = neurons, edges = connections, weights = synapse counts with a sign (+ excitatory, − inhibitory). In code this is a big sparse matrix **W**, where W[i, j] is the signed synapse count from neuron i to neuron j.

We used **three connectomes** from three different flies:

| Connectome | Animal | What it covers | Size we used | Paper |
|---|---|---|---|---|
| **FlyWire v783** | female | brain | 138,639 neurons | Dorkenwald et al. 2024; Schlegel et al. 2024 (Nature) |
| **BANC v888** | female | brain + nerve cord | all non-glial bodies | Bates et al. 2026 (Nature) |
| **MaleCNS v1.0** | male | brain + nerve cord | 165,733 traced bodies | Berg et al. 2026 (Cell) |

Why three? Because a result found in only one animal might be an accident of that particular fly or that particular reconstruction. If it holds in three independently reconstructed flies — two females and one male — it is much more likely to be a real property of the fly's wiring plan.

**Matching across connectomes.** To compare the same circuit in different flies we match neurons by **cell-type name**, using the FlyWire name as the common language (BANC provides FlyWire-matched names; MaleCNS provides a `flywireType` column).

**A subtle but important problem — different synapse counts.** Different reconstructions count synapses differently (different imaging, different AI detectors). Over matched cell types, FlyWire neurons receive a median **1.815×** as many input synapses as their BANC counterparts, and **0.556×** as many as their MaleCNS counterparts. To compare like with like, our pre-registered plan multiplied all BANC weights by 1.815 and all MaleCNS weights by 0.556 (the "global weight scale"). We later discovered this choice matters a lot (Lesson 13, scaling sweep).

> A connectome is the complete road map of a city — every street and how many lanes it has. Three connectomes are three road maps of three different cities built from the same town plan. If you find the same traffic bottleneck in all three, it is probably part of the plan, not an accident of one city.

! A connectome shows **structure**, not **activity**. It tells you who is connected to whom, not who is firing right now. To get activity you need a model — that is Part B.

### Self-check
1. How is a connectome made, in three steps?
2. Why did we use three connectomes instead of one?
3. What is the "global weight scale", and why was it needed?

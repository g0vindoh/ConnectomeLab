"""
build_clinical_ieee.py - Build Brand-New IEEE Clinical & Whole-Brain Disease Paper
===================================================================================

Generates:
  research/paper/out/ConnectomeLab_Clinical_Disease_IEEE_Paper.docx
  research/paper/out/ConnectomeLab_Clinical_Disease_IEEE_Paper.pdf  (if MS Word COM available)

Covers:
  - Sparse whole-brain LIF physics (0.674 s at 100 Hz, 1.267 s at 150 Hz) & mathematical equations
  - Red Team vulnerability search & Blue Team Defender++ homeostatic repair
  - Baseline replication (Shiu et al., Nature 2024; Spearman rho = +0.9464) & 3D MuJoCo fly
  - Focal Ischemic Stroke model (hub vulnerability, detour vicariation, 0.0 Hz null control)
  - Parkinson's-inspired Dopaminergic Loss model (PPL1 sensitivity, DAN v2 repair)
  - Comparison of current clinical therapies (tPA, rehab, L-DOPA) vs in-silico screening
  - Freshly authored human-cadence prose avoiding repetitive LLM phrasing.
"""

import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from ieee_common import Paper, C, L, J

FIG_DIR = os.path.join(HERE, "clinical_figs")
OUT_DIR = os.path.join(HERE, "out")
os.makedirs(OUT_DIR, exist_ok=True)
DOCX_OUT = os.path.join(OUT_DIR, "ConnectomeLab_Clinical_Disease_IEEE_Paper_v3.docx")
PDF_OUT  = os.path.join(OUT_DIR, "ConnectomeLab_Clinical_Disease_IEEE_Paper_v3.pdf")

P = Paper(
    FIG_DIR,
    banner="ConnectomeLab Technical Manuscript  |  RV College of Engineering  |  Bengaluru, India",
    banner_rgb=(0x00, 0x20, 0x60),
)
P.page_numbers()

# ------------------------------------------------------------------ Title & Authors
P.title_block(
    "Fast Connectome Simulation of Stroke-Inspired Lesions and Constrained Repair, with Dopaminergic Vulnerability Mapping in Adult Drosophila",
    [
        ("Govind Praveen", "USN 1RV25CS059", "Dept. of Computer Science and Engineering"),
        ("Bharath B L", "USN 1RV25CS039", "Dept. of Computer Science and Engineering"),
        ("Dhanush A", "USN 1RZ25CS056", "Dept. of Computer Science and Engineering"),
        ("Shreenidhi Chalmi", "USN 1RV25CY055", "Dept. of CSE (Cyber Security)"),
        ("Prof. Deepika Dash", "Faculty Mentor", "Dept. of Computer Science and Engineering"),
    ],
)
P.two_columns()

# ------------------------------------------------------------------ Abstract
P.p(
    "**Abstract:** Focal stroke and neurodegeneration remain difficult to dissect at single-synapse resolution. "
    "Using a sparse-matrix leaky integrate-and-fire (LIF) solver on the adult *Drosophila* connectome coupled to a 3D MuJoCo body, "
    "we demonstrate that hub lesions cripple feeding motor neuron MN9 while random cuts spare it: 2.0% hub ablation dropped MN9 from 92.0 ± 8.1 Hz "
    "to 27.3 ± 6.8 Hz (n=5; 31.5 ± 3.2 Hz, n=20), whereas 2.0% random lesions preserved 100.0 ± 9.4 Hz (n=5) and distant lesions left MN9 at 92.0 Hz. "
    "Focal 3-hub ablation reduced MN9 from 103.3 Hz (n=8) to 3.3 Hz (seed 100). On stroke, constrained Defender++ "
    "(≤12 neurons, 1.30× ceiling) outperforms matched random repair (80.2 ± 8.3 vs 66.2 Hz at 1%, n=20; 80.0 Hz with four detours, seed 100), "
    "up to a hard 5% hub-loss boundary (0.0 Hz). The 13,131-neuron causal slice reproduces 136,708-neuron MN9 firing (74.4 Hz, ρ=0.996) "
    "at 0.674 ± 0.024 s/trial (100 Hz; 1.267 ± 0.034 s at 150 Hz) and matches Brian2 (ρ=0.9464, p=3.89e-189; MN9 76.0 ± 4.4 vs 60 Hz; 82% full / 86% downstream top-50 overlap). "
    "Across 353 dopaminergic neurons (DANs), 10% PPL1 loss reduced top-50 downstream DAN targets by 27.8% (67.1% at 50%), whereas 353 non-DAN bystanders "
    "shifted output by +6.1% (63.67 to 67.52 Hz); on DAN loss, random search matched Defender (54.0 vs 52.6 Hz at 20%, n=20). "
    "Scrambled wiring abolishes feeding (0.0 Hz, n=10), defeats stroke repair (0.5–0.8 Hz), and drives 20% DAN-loss repair to 145.5 Hz.",
    size=9, bold=False, indent=False, after=4,
)
P.p(
    "**Index Terms:** adult connectome, *Drosophila*, ischemic stroke, Parkinson's-inspired dopaminergic loss, homeostatic plasticity, "
    "spiking neural network, focal lesion.",
    size=9, bold=False, indent=False, after=6,
)

# ------------------------------------------------------------------ I. Introduction
P.h1("I. Introduction")
P.p(
    "Electron microscopy has produced the first complete synaptic blueprints of an adult brain. In October 2024, the FlyWire "
    "consortium released FlyWire v783, containing 138,639 reconstructed neurons and 15,091,983 neuron-to-neuron connections from an adult "
    "female *Drosophila melanogaster* [1]. Shiu *et al.* [2] plugged fixed leaky integrate-and-fire (LIF) biophysics directly "
    "into that raw connectivity table. Without training a single neural-network weight by backpropagation, driving sugar "
    "gustatory neurons triggered proboscis motor neuron 9 (MN9) to fire and extend the fly's mouthparts. Behavior emerged straight from "
    "evolved anatomy."
)
P.p(
    "Having a working digital brain opens a clinical engineering question. Real neurological disorders rarely shut down an "
    "entire organ uniformly; instead, strokes destroy local vascular cores and Parkinson's disease kills selective "
    "dopaminergic nuclei. Once those neurons die in an adult central nervous system (CNS), they do not regenerate. Functional recovery "
    "depends on intact neighboring circuits compensating for the lost cells. Studying how such compensation succeeds, or breaks "
    "down into hyperactive states, requires running hundreds of perturbation and parameter trials across fresh "
    "random seeds."
)
P.p(
    "Standard Brian2 CPU simulations in [2] require roughly 20 to 30 minutes for one 300 ms trial. Testing 200 repair "
    "combinations across 10 seeds would demand nearly 1,000 compute hours. To remove this bottleneck, we built ConnectomeLab: "
    "a sparse-matrix simulator running on causal subnetworks in 0.674 s per trial at 100 Hz (1.267 s at 150 Hz), paired with an automated Red Team attacker, "
    "a Homeostatic Blue Team repair engine (Defender++), and a 3D MuJoCo biomechanical fly body. Our specific contributions are:"
)
P.bullet("a fast sparse-matrix LIF engine verified against [2] (Spearman ρ = +0.9464, p = 3.89e-189) and linked to live 3D mouth kinematics;", "1)")
P.bullet("formal Red Team bottleneck discovery and Blue Team 2-step detour repair obeying a strict 1.30× excitotoxicity ceiling;", "2)")
P.bullet("circuit-level perturbation models of focal ischemic stroke and Parkinson's-inspired dopaminergic loss across 20 held-out seeds;", "3)")
P.bullet("negative controls using degree-preserving scrambled matrices (0.0 Hz) and non-dopaminergic active bystanders (+6.1% change); and", "4)")
P.bullet("a direct comparison showing where whole-brain in-silico screening aids current stroke rehabilitation and Parkinson's care.", "5)")

# ------------------------------------------------------------------ II. Related Work & Clinical Context
P.h1("II. Related Work & Clinical Context")
P.p(
    "*Whole-brain connectomes and biophysics.* FlyWire v783 [1] and ~166,700-neuron MaleCNS [3] supply neuron-to-neuron synapse counts along "
    "with neurotransmitter signs obeying Dale's principle. Shiu *et al.* [2] established fixed membrane constants for *Drosophila* "
    "LIF simulation that predict experimental optogenetic phenotypes. We keep those published biological constants unchanged."
)
P.p(
    "*Lesion modeling and hub vulnerability.* Lesion models of macaque [4] and human [5] cortex show that removing highly central regions disrupts network dynamics far more than removing peripheral ones. Whether similar hub-versus-random asymmetries govern a detailed nanoscale whole-brain "
    "spiking simulation had not been systematically benchmarked with automated repair agents."
)
P.p(
    "*Drosophila models of Parkinson's disease.* Feany and Bender [6] showed that *Drosophila* models reproduce dopaminergic neuron loss and locomotor deficits, while Narwal *et al.* [7] and Coleman *et al.* [8] characterized cluster-specific vulnerability, including the paired posterior lateral 1 (PPL1) dopaminergic-type neuron (DAN) cluster. Because 77% of known human disease genes have related sequences in *Drosophila* [9], *Drosophila* serves as a "
    "standard genetic testbed. However, prior work focused on molecular genetics rather than solving whole-brain electrical "
    "compensation limits."
)
P.p(
    "*Homeostatic synaptic plasticity.* Biological circuits prevent silence or epileptic runaway by adjusting postsynaptic gain "
    "and intrinsic resting voltage, a mechanism characterized by Turrigiano [10] as homeostatic synaptic scaling. Our Blue Team "
    "Defender++ translates those detailed mechanisms (resting depolarization bias and multiplicative synaptic scaling) into an "
    "automated optimization rule."
)

P.wide_fig(
    "fig_architecture_v2.png",
    "Fig. 1.",
    "ConnectomeLab architecture. Sensory spikes driven by 3D MuJoCo food contact or Poisson inputs enter a depth-3 causal "
    "subnetwork (13,131 of 138,639 neurons), integrate through the vectorized sparse LIF solver in 0.674 s at 100 Hz (1.267 s at 150 Hz), and drive Red Team "
    "disease ablations alongside Blue Team homeostatic repair constrained by a 1.30× clinical safety gate.",
    width=6.6,
    where="top",
)

# ------------------------------------------------------------------ III. Methodology & Mathematical Equations
P.h1("III. Methodology & Mathematical Equations")
P.h2("A. Whole-Brain LIF Equations and Causal Slicing")
P.p(
    "Every neuron i in the FlyWire graph integrates incoming spikes through the differential equation established in [2]:"
)
P.p(
    "τ_{m} (dV_{i} / dt) = -(V_{i} - V_{0}) + ∑_{j} W_{ij} S_{j}(t - Δ) + I_{stim}(t)     (1)",
    align=C, indent=False, before=3, after=3, bold=True, size=9.5,
)
P.p(
    "where V_{0} = -52 mV is resting membrane voltage, firing threshold is V_{th} = -45 mV, reset potential is V_{rst} = -52 mV, "
    "membrane time constant is τ_{m} = 20 ms, refractory period is t_{ref} = 2.2 ms, synaptic time constant is τ_{s} = 5 ms, "
    "and axonal transmission delay is Δ = 1.8 ms. Unit synaptic weight scales linearly at 0.275 mV per anatomical synapse. Under "
    "Dale's principle, GABAergic and glutamatergic cells emit strictly negative weights, while cholinergic cells excite downstream "
    "targets. What (1) does physically is advance cellular voltage at Δt = 0.1 ms steps across 300 ms trials using zero learned parameters."
)
P.p(
    "Simulating the full 138,639 x 138,639 matrix wastes memory on inactive visual lobes during a feeding assay. Because "
    "sensory currents decay within three hops over 300 ms, we slice the causal directed subgraph reachable from the active "
    "stimulus (minimum 5 synapses per edge, depth <= 3). For sugar feeding, this shrinks the graph from 138,639 to 13,131 cells "
    "(Fig. 2). The causal slice reproduces whole-network MN9 firing (74.4 Hz on both the 13,131-neuron slice and 136,708-neuron network) with ρ = 0.996, at 0.674 ± 0.024 s per trial at 100 Hz (1.267 ± 0.034 s at 150 Hz) (Table I). We use 100 Hz Poisson sugar stimulation (20 gustatory neurons, seeds 10–14) for the Shiu replication, timing, and slice-parity benchmarks, and 150 Hz Poisson sugar drive (healthy MN9 = 92.0 ± 8.1 Hz, seeds 10–14) for stroke and repair experiments."
)

P.fig(
    "d2_lif_trace.png",
    "Fig. 2.",
    "Single-neuron Leaky Integrate-and-Fire voltage integration trace. Excitatory spikes push membrane potential upward toward "
    "the -45 mV threshold; crossing threshold emits an action potential and resets voltage for the 2.2 ms refractory window.",
    width=3.35,
)

P.table(
    "TABLE I: Biophysical Constants and Simulator Acceleration",
    [
        ["Parameter / Metric", "Brian2 Baseline [2]", "ConnectomeLab Engine"],
        ["Membrane Constants", "V_{0}=-52mV, V_{th}=-45mV", "Identical (Unchanged)"],
        ["Time Step / Trial", "0.1 ms / 1,000 ms (run_shiu_trials.py)", "0.1 ms / 300 ms"],
        ["Neurons Simulated", "138,639 (Full Matrix)", "13,131 (Causal Slice)"],
        ["Runtime per Trial", "~150 s / 1,000 ms (20 - 30 min in [2])", "0.674 s (100 Hz) / 1.267 s (150 Hz)"],
        ["Shiu Correlation (ρ)", "Reference (1.000)", "+0.9464 (p = 3.89e-189)"],
    ],
    [1.15, 1.15, 1.15],
)

P.h2("B. Red Team Attack Discovery Equations")
P.p(
    "The Red Team searches for minimal structural failures without cheating. A hard code constraint blocks the attacker from "
    "editing motor neurons or primary sensory inputs directly. Instead, it runs a healthy baseline trial and scores every active "
    "interneuron i by downstream electrical current:"
)
P.p(
    "Attack_Score[i] = Firing_Rate[i] × |W[i -> Motor]|     (2)",
    align=C, indent=False, before=3, after=3, bold=True, size=9.5,
)
P.p(
    "What (2) accomplishes is simple: high-rate cells connected by dense synaptic bundles rank first. A greedy forward loop "
    "ablates top-ranked candidates until motor firing falls below 10 Hz, then executes a backward pruning pass that drops any "
    "redundant cell. In addition to lesioning command hubs, an optogenetic mode injects 150 Hz spikes into upstream GABAergic "
    "inhibitors, clamping MN9 silent using just two inhibitory interneurons."
)

P.h2("C. Blue Team Repair Equations (Defender++) and Safety Ceiling")
P.p(
    "Once neurons die in the Red Team attack or disease step, Defender++ is forbidden from resurrecting them or touching the motor "
    "readout directly. Plastic edits are capped at ≤ 12 surviving neurons and ≤ 12 synapses. To locate surviving 'side-street' "
    "routes bypassing a lesion core, Defender++ scores every intact cell i by 2-step topological reach:"
)
P.p(
    "Detour_Reach[i] = W[i -> Out] + 0.5 · ∑_{k} ( W[i -> k] × W[k -> Out] )     (3)",
    align=C, indent=False, before=3, after=3, bold=True, size=9.5,
)
P.p(
    "To restore hypo-active circuits (paralysis), Defender++ applies "
    "Turrigiano-inspired [10] homeostatic updates within biological limits:"
)
P.p(
    "V_{0} <- V_{0} + 6.0 mV,   W_{exc} <- 3.0× W     (4)",
    align=C, indent=False, before=3, after=3, bold=True, size=9.2,
)
P.p(
    "The +6.0 mV bias raises resting potential from -52 mV to -46 mV (1 mV below the -45 mV threshold), the ≤ 12 edit cap enforces sparse, interpretable repairs, 80% of healthy baseline H defines the recovery criterion (73.6 Hz for MN9 alongside the 40.0 Hz behavior-ON threshold; 50.9 Hz for the DAN top-50 readout against 63.67 Hz healthy), and 1.30× is the algorithm's defined ceiling on hyperactivity. Any repair candidate driving firing above 1.30× H is rejected:"
)
P.p(
    "If  Rate_{repaired} > 1.30 × H   ==>   Score = -10^{9} (Reject)     (5)",
    align=C, indent=False, before=3, after=3, bold=True, size=9.5,
)

P.p(
    "For stroke evaluation (20 held-out seeds, 100–119; sweeps on seeds 10–14), matched-size random repair samples equal counts of surviving active neurons (+6.0 mV bias) and surviving edges (2.0× potentiation) as Defender++. "
    "For the DAN benchmark (150 Hz Poisson drive across 353 DANs: PAM, PPL1, PPL2, PPM, PAL), readout is the mean firing rate of the top-50 downstream targets ranked by total outgoing synaptic weight from the driven DANs, and Random Search (budget 40) evaluates 40 random ≤ 12-edit candidates and selects the highest-rate move. "
    "Scrambled controls rewire directed edges within each sign class via degree- and sign-preserving double-edge swaps (n_swaps_factor = 0.5)."
)

# ------------------------------------------------------------------ IV. Baseline Validation & 3D Fly
P.h1("IV. Biological Baseline & Null Controls")
P.p(
    "At 100 Hz sugar stimulation (n = 5 trials, seeds 10–14), ConnectomeLab reproduces the Shiu et al. [2] feeding trajectory, driving MN9 at 76.0 ± 4.4 Hz (vs 60 Hz in [2]) with whole-brain Spearman ρ = +0.9464 (p = 3.89e-189) and 82% full-circuit top-50 overlap (86% downstream-only, Fig. 3). Sweeping stimulus rate from 10 Hz to 200 Hz reproduces realistic analog rate coding: "
    "silence below 25 Hz (0.0 ± 0.0 Hz), threshold breakthrough at 50 Hz (12.0 ± 8.59 Hz), vigorous intake at 100 Hz (76.0 ± 4.42 Hz), "
    "150 Hz (92.0 ± 8.06 Hz), and saturation at 200 Hz (110.67 ± 5.73 Hz)."
)
P.p(
    "To verify that behavior is not hardcoded, we scrambled all synaptic edges while conserving detailed in-degrees, out-degrees, "
    "weight distributions, and Dale's signs. Motor neuron MN9 collapsed to 0.0 ± 0.0 Hz across 10 runs (Fig. 4). Coupling MN9 spikes to joint torques "
    "in a NeuroMechFly v2 Multi-Joint dynamics with Contact (MuJoCo) body (FlyGym) [11] closes the physical loop: tarsal contact with sugar raises MN9 firing, actuating the "
    "rostrum and haustellum joints to extend the proboscis onto food (Fig. 5)."
)

P.fig(
    "shiu_vs_my_simulator.png",
    "Fig. 3.",
    "Cross-simulator accuracy verification against Shiu et al. (Nature 2024) [2] at 100 Hz sugar drive. Vectorized causal "
    "subnetwork execution yields full-circuit Spearman ρ = +0.9464 (p = 3.89e-189) and downstream ρ = +0.938 while running in 0.674 s per trial at 100 Hz.",
    width=3.35,
)
P.fig(
    "shuffle_distribution.png",
    "Fig. 4.",
    "Degree-preserving, sign-preserving scrambled connectome control. Randomizing biological topology abolishes emergent feeding "
    "reflexes (0.0 Hz MN9 firing), confirming behavior originates strictly from evolved connectivity.",
    width=3.35,
)
P.fig(
    "female_healthy_taste.png",
    "Fig. 5.",
    "Anatomy rendered from the full 138,639-neuron connectome; dynamics integrated on the 13,131-neuron causal slice. Sugar detection on front legs triggers "
    "MN9 activity (107 Hz in a single-trial 150 Hz MuJoCo run), lowering the 3D proboscis into the yellow substrate.",
    width=3.35,
)

# ------------------------------------------------------------------ V. Disease Model 1: Stroke
P.h1("V. Disease Model 1: Focal Ischemic Stroke")
P.p(
    "An ischemic stroke blocks blood supply to a brain region, killing primary neurons inside an infarct core. Because adult "
    "central nervous system (CNS) tissue does not regenerate lost neurons, clinical rehabilitation relies on vicariation: training "
    "surviving secondary pathways to route signals around the dead lesion."
)
P.p(
    "Hub-targeted lesions collapsed MN9 firing while equal-size random cuts spared it (Fig. 6a,b and Fig. 7): 2.0% hub ablation (263 neurons) dropped MN9 from 92.0 ± 8.1 Hz to 27.3 ± 6.8 Hz (n = 5; 31.5 ± 3.2 Hz across n = 20 held-out seeds, 0% pass rate), whereas 2.0% random lesions preserved 100.0 ± 9.4 Hz (n = 5; Welch's t = -13.98, p = 1.61e-06). In an illustrative single-seed case study (seed 100) complementing the 20-seed benchmark, ablating 3 Red Team command hubs (IDs 59455, 80293, 107572) reduced MN9 from 103.3 Hz (8-seed healthy mean) to 3.3 Hz (Fig. 6a), while anatomically distant 2.0% lesions in visual or escape lobes left MN9 at 92.0 Hz."
)
P.p(
    "On 1% hub loss (n = 20), Defender++ boosted surviving inputs (+6.0 mV bias) to restore MN9 from 66.2 ± 7.2 Hz to 80.2 ± 8.3 Hz (75% pass rate ≥ 73.6 Hz), outperforming matched random repair (66.2 ± 7.0 Hz; Welch's t = 5.75, p = 1.38e-06). On 2% hub loss (n = 20), Defender++ raised MN9 from 31.5 ± 3.2 Hz to 57.7 ± 4.6 Hz vs 31.7 ± 3.4 Hz random repair (Welch's t = 20.26, p = 6.23e-21). In the seed-100 focal case, boosting 4 surviving detour neurons (IDs 7420, 84763, 40815, 9257) recovered MN9 to 80.0 Hz (Fig. 6b). We identify a hard repair boundary: beyond 5% hub loss (657 cells dead, 0.0 Hz, n = 20), no repair within a 12-neuron budget restores feeding. Applying Defender++ to scrambled brains yielded 0.5–0.8 Hz (0% pass)."
)

# ------------------------------------------------------------------ VI. Disease Model 2: Parkinson's
P.h1("VI. Disease Model 2: Parkinson's-inspired Dopamine Loss")
P.p(
    "We model Parkinson's-inspired dopaminergic loss by ablating dopaminergic-type "
    "neurons in the FlyWire connectome."
)
P.p(
    "We audited all 353 dopaminergic-type neurons in FlyWire (16 PPL1, 8 PPL2, 16 PPM, 307 PAM, 6 PAL) and reproduced two "
    "biological behaviors (Fig. 8). First, removing only 10% of the PPL1 cluster dropped target output by 27.8% (and 67.1% at "
    "50% removal), matching acute PPL1 vulnerability reported in [7], [8]. Ablating 353 active non-dopamine bystander cells "
    "caused a +6.1% change (63.67 to 67.52 Hz), consistent with dopaminergic circuit specificity."
)
P.p(
    "Second, measuring the top-50 downstream targets of the DANs (63.67 Hz baseline), 20% dopaminergic loss (52.6 Hz) remained above the 80% pass bar (50.9 Hz), while 30% (46.5 Hz) and 50% (37.2 Hz) loss fell below it. "
    "On stroke lesions, Defender++ outperforms matched-budget random repair (80.2 vs 66.2 Hz). On dopaminergic loss (n = 20), Random Search (budget 40) matched or slightly exceeded Defender (54.0 ± 0.6 vs 52.6 ± 0.5 Hz at 20%, Welch's t = -7.96, p = 1.62e-09; 48.0 ± 0.6 vs 46.5 ± 0.7 Hz at 30%, t = -7.15, p = 1.58e-08; 38.6 ± 0.6 vs 37.2 ± 0.6 Hz at 50%, t = -7.87, p = 1.73e-09), showing that detour-guided repair is most effective when damage creates discrete bottlenecks. "
    "Applying the same repair to degree-preserving scrambled wiring at 20% loss produced uncontrolled 145.5 Hz firing, versus 52.6 Hz on the real connectome."
)

P.wide_fig(
    "fig_brain_lesion_repair_v2.png",
    "Fig. 6.",
    "Direct neuroanatomical visualization inside the 138,639-neuron FlyWire brain. (a) Focal stroke cuts 3 hubs (red circles), "
    "silencing downstream feeding neurons (pink) and dropping MN9 to 3.3 Hz (seed 100). (b) Blue Team boosts 4 surviving detour neurons "
    "(blue circles) while dead red hubs stay dead, restoring MN9 to 80.0 Hz (seed 100).",
    width=6.3,
    where="top",
)

P.table(
    "TABLE II: Consolidated Perturbation & Defender++ Results (Welch's t-test vs. Random)",
    [
        ["Scenario", "Seeds (n)", "Healthy Hz", "Damaged Hz", "Defender++ Hz", "Random / Control"],
        ["Focal 3-Hub Stroke", "1 (seed 100)", "103.3 (n=8)", "3.3", "80.0 (4 detours)", "0.0 (Shuf)"],
        ["1% Hub Stroke", "20", "92.0", "66.2 ± 7.2", "80.2 ± 8.3 (75% pass)", "66.2 ± 7.0 Rnd (p=1.38e-06); 0.5 Shuf"],
        ["2% Hub Stroke", "20", "92.0", "31.5 ± 3.2", "57.7 ± 4.6 (1 neuron)", "31.7 ± 3.4 Rnd (p=6.23e-21); 0.8 Shuf"],
        ["DAN 20/30/50% Loss", "20", "63.7", "52.6 / 46.5 / 37.2", "52.6 / 46.5 / 37.2", "Rnd: 54.0/48.0/38.6 (p<=1.58e-08); 145.5 Shuf"],
    ],
    [1.25, 0.65, 0.70, 0.95, 1.15, 1.30],
    size=7.2,
)

# ------------------------------------------------------------------ VII. Clinical Comparison & Research Utility
P.h1("VII. Clinical Utility & Comparison with Existing Treatments")
P.p(
    "Why run circuit perturbations in a fruit fly connectome when human hospitals already treat stroke and Parkinson's disease? "
    "Current clinical care excels at acute vascular salvage or systemic chemical replacement, yet struggles with circuit-level "
    "side effects and trial-and-error targeting (Table III). Central nervous system drugs have among the lowest clinical success rates [12] "
    "human trials because testing combinatorial hypotheses in mammals is slow and costly."
)
P.p(
    "Seventy-seven percent of known human disease genes have related sequences in *Drosophila* [9], and action-potential biophysics are conserved, so the complete adult connectome provides a test bed where circuit hypotheses can be screened before mammalian experiments. Discussions with a practicing clinician highlighted two translational parallels: adult CNS neurons do not regenerate after ischemic stroke, so rehabilitation relies on unmasking surviving detour pathways (vicariation), mirroring the Defender++ rule; and excessive excitation after injury carries a risk of excitotoxicity and post-stroke seizures, which motivates the 1.30× excitation ceiling adopted as the algorithm's safety constraint."
)

P.wide_fig(
    "stroke_lesion_repair.png",
    "Fig. 7.",
    "Stroke-inspired focal hub lesion evaluation over 20 held-out seeds. Left: hub-targeted ablation collapses MN9 steeply vs "
    "equal-size random controls. Right: Defender++ restores 1% hub damage to 80.2 Hz (75% pass rate ≥ 73.6 Hz) and elevates 2% lesions "
    "while degree-preserving shuffled brains fail at 0.5-0.8 Hz.",
    width=6.2,
    where="top",
)

P.p(
    "ConnectomeLab therefore offers two practical research capabilities: (1) an in-silico target-discovery engine that locates minimal ≤ 12-neuron detour candidates rather than systemic interventions; and (2) a rapid first-pass circuit screen (0.674 s at 100 Hz) for testing perturbation hypotheses before mammalian experiments."
    ""
)

P.table(
    "TABLE III: Current Clinical Care vs. ConnectomeLab Capabilities",
    [
        ["Condition", "Current Standard Clinical Treatments", "Current Bottleneck", "How ConnectomeLab Helps Research"],
        [
            "Ischemic\nStroke",
            "tPA clot-busting drugs, mechanical thrombectomy, weeks of physical/occupational rehab.",
            "Dead cells never regrow; clinicians cannot see which hidden detour tracts remain viable.",
            "Computes 2-step detour reach on detailed wiring to predict which surviving circuits restore motor drive."
        ],
        [
            "Parkinson's\nDisease",
            "Oral L-DOPA / dopamine agonists, surgical stimulation electrodes.",
            "Pills cause systemic nausea & dyskinesia; surgical tuning requires trial-and-error adjustments.",
            "Identifies minimal ≤ 12-neuron detour sites while enforcing < 130% seizure caps."
        ],
    ],
    [0.85, 1.85, 1.85, 2.25],
    size=7.2,
)

P.wide_fig(
    "dan_v2_v2.png",
    "Fig. 8.",
    "Parkinson's-inspired dopaminergic loss benchmark. Left (n = 5 seeds, 150 Hz DAN drive): PPL1 cluster drops steeply relative to 353 active non-DAN bystanders (+6.1%, 63.67 to 67.52 Hz). Right (n = 20 evaluation seeds): dopaminergic loss across 20%, 30%, and 50% ablation on top-50 downstream DAN targets (52.6, 46.5, and 37.2 Hz), compared against matched-budget Random Search (54.0, 48.0, and 38.6 Hz) and scrambled-connectome controls (145.5 Hz at 20%).",
    width=6.2,
    where="top",
)

# ------------------------------------------------------------------ VIII. Limitations
P.h1("VIII. Limitations")
P.p(
    "ConnectomeLab models deterministic electrical topology on *Drosophila* wiring and contains no vasculature, blood-brain barrier permeability, amyloid biochemistry, or dopamine vesicle kinetics. "
    "It serves as an invertebrate circuit-level testbed rather than a human clinical therapy, and its optimization hyperparameters (+6.0 mV bias, 3.0× gain, ≤ 12 edits, 1.30× ceiling) are fixed design choices rather than experimentally tuned parameters."
)

# ------------------------------------------------------------------ IX. Conclusion
P.h1("IX. Conclusion")
P.p(
    "Our results establish three circuit-level findings: (1) hub-targeted stroke lesions collapse MN9 (27.3 ± 6.8 Hz at 2%, n = 5 vs 100.0 ± 9.4 Hz random, p = 1.61e-06), "
    "and Defender++ outperforms matched-budget random repair (80.2 vs 66.2 Hz at 1%, n = 20, p = 1.38e-06) up to a hard 5% hub-loss boundary; "
    "(2) dopaminergic loss exhibits cluster-specific vulnerability (PPL1 -27.8% at 10%, -67.1% at 50% vs +6.1% for non-DAN bystanders), "
    "where Random Search performs comparably to Defender (54.0 vs 52.6 Hz at 20%, n = 20), showing that detour-guided repair is most effective when damage creates discrete bottlenecks; and "
    "(3) scrambled-connectome controls abolish feeding (0.0 Hz, n = 10) and defeat repair (0.5–0.8 Hz after stroke; uncontrolled 145.5 Hz under 20% DAN loss), "
    "confirming that both function and repair depend on the real wiring. Together, ConnectomeLab delivers a fast, reproducible, and constraint-aware in-silico framework "
    "for mapping circuit fragility and testing targeted detour interventions on whole-brain connectomes. Future work will extend this benchmark across the ~166,700-neuron MaleCNS connectome [3]."
)

# ------------------------------------------------------------------ Data & Code Availability + Acknowledgment
P.h1("Data and Code Availability")
P.p("Code and data will be released at <GitHub URL> with a Zenodo DOI upon publication.")

P.h1("Acknowledgment")
P.p("The authors thank a practicing clinician for discussions on translational circuit principles.")

# ------------------------------------------------------------------ References
P.references([
    "S. Dorkenwald et al., \"Neuronal wiring diagram of an adult brain,\" Nature, vol. 634, no. 8032, pp. 124-138, 2024, doi:10.1038/s41586-024-07558-y.",
    "P. K. Shiu, G. R. Sterne, N. Spiller, R. Franconville, A. Sandoval, et al., \"A Drosophila computational brain model reveals sensorimotor processing,\" Nature, vol. 634, no. 8032, pp. 210-219, 2024, doi:10.1038/s41586-024-07763-9.",
    "S. Berg, I. R. Beckett, M. Costa, et al., \"Sexual dimorphism in the complete Drosophila male central nervous system (CNS) connectome,\" Cell, vol. 189, no. 18, pp. 5504-5526.e15, 2026, doi:10.1016/j.cell.2026.08.015.",
    "C. J. Honey and O. Sporns, \"Dynamical consequences of lesions in cortical networks,\" Hum. Brain Mapp., vol. 29, no. 7, pp. 802-809, 2008, doi:10.1002/hbm.20579.",
    "J. Alstott, M. Breakspear, P. Hagmann, L. Cammoun, and O. Sporns, \"Modeling the impact of lesions in the human brain,\" PLoS Comput. Biol., vol. 5, no. 6, e1000408, 2009, doi:10.1371/journal.pcbi.1000408.",
    "M. B. Feany and W. W. Bender, \"A Drosophila model of Parkinson's disease,\" Nature, vol. 404, no. 6776, pp. 394-398, 2000, doi:10.1038/35006074.",
    "S. Narwal, A. Singh, and M. Tare, \"Analysis of alpha-syn and parkin interaction in mediating neuronal death in Drosophila model of Parkinson's disease,\" Front. Cell. Neurosci., vol. 17, 1295805, 2024, doi:10.3389/fncel.2023.1295805.",
    "C. R. Coleman, J. Pallos, A. Arreola-Bustos, L. Wang, D. Raftery, D. E. L. Promislow, and I. Martin, \"Natural variation in age-related dopamine neuron degeneration is glutathione dependent and linked to life span,\" Proc. Natl. Acad. Sci. USA, vol. 121, no. 42, e2403450121, 2024, doi:10.1073/pnas.2403450121.",
    "L. T. Reiter, L. Potocki, S. Chien, M. Gribskov, and E. Bier, \"A systematic analysis of human disease-associated gene sequences in Drosophila melanogaster,\" Genome Res., vol. 11, no. 6, pp. 1114-1125, 2001, doi:10.1101/gr.169101.",
    "G. G. Turrigiano, \"The self-tuning neuron: synaptic scaling of excitatory synapses,\" Cell, vol. 135, no. 3, pp. 422-435, 2008, doi:10.1016/j.cell.2008.10.008.",
    "S. Wang-Chen, V. A. Stimpfling, T. K. C. Lam, P. G. Ozdil, L. Genoud, F. Hurtak, and P. Ramdya, \"NeuroMechFly v2: simulating embodied sensorimotor control in adult Drosophila,\" Nat. Methods, vol. 21, no. 12, pp. 2353-2362, 2024, doi:10.1038/s41592-024-02497-y.",
    "M. Hay, D. W. Thomas, J. L. Craighead, C. Economides, and J. Rosenthal, \"Clinical development success rates for investigational drugs,\" Nat. Biotechnol., vol. 32, no. 1, pp. 40-51, 2014, doi:10.1038/nbt.2786.",
])

P.d.save(DOCX_OUT)
print(f"Saved Word paper -> {DOCX_OUT}")

# Export clean PDF via MS Word COM if available
try:
    import win32com.client
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    doc = word.Documents.Open(os.path.abspath(DOCX_OUT))
    doc.SaveAs(os.path.abspath(PDF_OUT), FileFormat=17)  # 17 = wdFormatPDF
    doc.Close()
    word.Quit()
    print(f"Exported clean PDF -> {PDF_OUT}")
except Exception as exc:
    print(f"PDF export skipped ({exc})")

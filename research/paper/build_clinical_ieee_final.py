"""
build_clinical_ieee_final.py - Final Audited IEEE Clinical & Whole-Brain Disease Paper
======================================================================================

Generates inside FINAL RESEARCH PAPER/:
  ConnectomeLab_Clinical_Disease_IEEE_Paper_FINAL.docx
  ConnectomeLab_Clinical_Disease_IEEE_Paper_FINAL.pdf
"""

import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from ieee_common import Paper, C, L, J

ORIG_FIG_DIR = os.path.join(HERE, "clinical_figs")
FINAL_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "FINAL RESEARCH PAPER"))
os.makedirs(FINAL_DIR, exist_ok=True)
FIG_DIR = FINAL_DIR
DOCX_OUT = os.path.join(FINAL_DIR, "ConnectomeLab_Clinical_Disease_IEEE_Paper_FINAL.docx")
PDF_OUT  = os.path.join(FINAL_DIR, "ConnectomeLab_Clinical_Disease_IEEE_Paper_FINAL.pdf")

P = Paper(
    FIG_DIR,
    banner="ConnectomeLab Technical Manuscript  |  RV College of Engineering  |  Bengaluru, India",
    banner_rgb=(0x00, 0x20, 0x60),
)
P.page_numbers()

# ------------------------------------------------------------------ Title & Authors
P.title_block(
    "Focal Lesion Repair and Dopaminergic Vulnerability in the Adult Drosophila Connectome",
    [
        ("Govind Praveen", "USN 1RV25CS059", "Dept. of Computer Science and Engineering"),
        ("Bharath B L", "USN 1RV25CS039", "Dept. of Computer Science and Engineering"),
        ("Dhanush A", "USN 1RZ25CS056", "Dept. of Computer Science and Engineering"),
        ("Shreenidhi Chalmi", "USN 1RV25CY055", "Dept. of CSE (Cyber Security)"),
        ("Prof. Deepika Dash", "Faculty Mentor", "Dept. of Computer Science and Engineering"),
        ("Dr. Azra Nasreen", "Faculty Mentor", "Dept. of Computer Science and Engineering"),
    ],
)
P.two_columns()

# ------------------------------------------------------------------ Abstract
P.p(
    "**Abstract:** Using a sparse-matrix LIF solver on the adult *Drosophila* connectome with a 3D MuJoCo body, "
    "we show hub lesions cripple feeding neuron MN9 while random cuts spare it: 2.0% hub ablation dropped MN9 "
    "from 92.0±8.1 to 27.3±6.8 Hz (n=5; 31.5±3.2 Hz, n=20), vs 100.0±9.4 Hz for random cuts (n=5; "
    "p_holm=4.33e-06; distant: 92.0 Hz). On stroke (n=20), Defender (≤12 edits) beats equal-size random repair: "
    "1% loss recovers (80.2±8.3 vs 66.2±7.0 Hz, p_holm=4.33e-06; 75% vs 15% pass ≥73.6 Hz), "
    "2% yields partial rescue (57.7±4.6 vs 31.7±3.4 Hz, p_holm=4.28e-20; +26 Hz), and 5% yields 0.0 Hz; "
    "seed-100 3-hub loss cuts MN9 (103.3 to 3.3 Hz), recovering to 80.0 Hz via four direct excitatory inputs. "
    "Our 13,131-neuron slice matches 136,708-neuron MN9 firing (74.4 Hz, ρ=0.996) in 0.674±0.024 s/trial (100 Hz; 1.267±0.034 s "
    "at 150 Hz) and reproduces Brian2 ranking (1,000 ms, N_TRIALS=3; ρ=0.9464, p=3.89e-189; MN9 76.0±4.4 vs 60.0 Hz; 82% full / 86% downstream top-50 overlap). "
    "Across 353 dopaminergic neurons (DANs), 10% PPL1 loss (n=2) cut targets 27.8% (67.1% at 50%) and 20% all-DAN/PAM cut 17.7%/20.8% vs +6.1% for 353 bystanders (63.67 to 67.52 Hz). "
    "On diffuse DAN loss (52.57/46.48/37.22 Hz no-repair), Random Search slightly exceeded Defender (54.04 vs 52.65 Hz at 20%, p=2.95e-09), "
    "neither passed 80% at 30%/50%, and TOST 5% (±3.18 Hz, p_holm≤4.06e-10) confirmed Defender–Random Search equivalence. "
    "Scrambled wiring abolishes feeding (0.0 Hz, n=10), defeats stroke repair (0.5–0.8 Hz), and on scrambled DAN wiring 20% repair overshoots (145.5 Hz) with no compliant repair at 30%/50% (0.0 Hz).",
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
    "Our Brian2 reruns of [2] integrate all 138,639 neurons over 1,000 ms trials (N_TRIALS = 3, unseeded; runtimes were not logged in saved CSVs). "
    "For systematic multi-seed perturbation and combinatorial repair sweeps with recorded runtimes, we built ConnectomeLab (Fig. 1): "
    "a sparse-matrix simulator integrating causal subnetworks over 300 ms trials in 0.674 ± 0.024 s per trial at 100 Hz (1.267 ± 0.034 s at 150 Hz), paired with an automated Red Team attacker, "
    "a Homeostatic Blue Team repair engine (Defender), and a 3D Multi-Joint dynamics with Contact (MuJoCo) biomechanical fly body. Our specific contributions are:"
)
P.bullet("a sparse-matrix LIF engine (0.674 ± 0.024 s per 300 ms trial at 100 Hz; 1.267 ± 0.034 s at 150 Hz) benchmarked against 1,000 ms Brian2 reruns of [2] (N_TRIALS = 3, unseeded; Spearman ρ = +0.9464, p = 3.89e-189) and linked to live 3D mouth kinematics;", "1)")
P.bullet("formal Red Team bottleneck discovery and constrained Blue Team homeostatic repair (≤ 12 edits) tested against equal-size random controls;", "2)")
P.bullet("circuit-level perturbation models of focal ischemic stroke and Parkinson's-inspired dopaminergic loss across 20 held-out random seeds;", "3)")
P.bullet("negative controls using degree-preserving scrambled matrices (0.0 Hz, n = 10) and non-dopaminergic active bystanders (+6.1% change); and", "4)")
P.bullet("a discussion of where sparse homeostatic edits succeed (75% pass at 1% hub stroke, partial rescue at 2%) versus where they fail (diffuse dopaminergic loss and 5% stroke).", "5)")

# ------------------------------------------------------------------ II. Related Work & Clinical Context
P.h1("II. Related Work & Clinical Context")
P.p(
    "*Whole-brain connectomes and biophysics.* FlyWire v783 [1] and the ~166,700-neuron MaleCNS connectome [3] supply neuron-to-neuron connection counts along "
    "with neurotransmitter signs obeying Dale's principle. Shiu *et al.* [2] established fixed membrane constants for *Drosophila* "
    "LIF simulation that predict experimental optogenetic phenotypes. We keep those published biological constants unchanged."
)
P.p(
    "*Lesion modeling and hub vulnerability.* Lesion models of macaque [4] and human [5] cortex show that removing highly central regions disrupts network dynamics far more than removing peripheral ones. Whether similar hub-versus-random asymmetries govern a detailed nanoscale whole-brain "
    "spiking simulation, to our knowledge, has not been systematically benchmarked with automated repair agents."
)
P.p(
    "*Drosophila models of Parkinson's disease.* Feany and Bender [6] showed that *Drosophila* models reproduce dopaminergic neuron loss and locomotor deficits, while Narwal *et al.* [7] and Coleman *et al.* [8] characterized cluster-specific vulnerability, including the paired posterior lateral 1 (PPL1) dopaminergic-type neuron (DAN) cluster. Because 77% of known human disease genes have related sequences in *Drosophila* [9], *Drosophila* serves as a "
    "standard genetic testbed. However, prior work focused on molecular genetics rather than solving whole-brain electrical "
    "compensation limits."
)
P.p(
    "*Homeostatic synaptic plasticity.* Biological circuits prevent silence or epileptic runaway by adjusting postsynaptic gain "
    "and intrinsic resting voltage, a mechanism characterized by Turrigiano [10] as homeostatic synaptic scaling. Our Blue Team "
    "Defender translates those biological mechanisms (resting depolarization bias and multiplicative synaptic scaling) into an "
    "automated optimization search."
)

P.wide_fig(
    "fig_architecture_final.png",
    "Fig. 1.",
    "ConnectomeLab architecture. Sensory spikes driven by 3D MuJoCo food contact or Poisson inputs enter a depth-3 causal "
    "subnetwork (13,131 of 138,639 neurons; slice vs full network ρ = 0.996 vs 136,708-neuron expanded network), integrate through the vectorized sparse LIF solver in 0.674 s at 100 Hz (1.267 s at 150 Hz), and drive Red Team "
    "disease ablations alongside Blue Team homeostatic repair gated by an ON ≥ 40 Hz / OFF ≤ 10 Hz behavioral normality check.",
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
    "and axonal transmission delay is Δ = 1.8 ms (neuroredteam/brain.py#L18-L20). Unit synaptic weight scales linearly at 0.275 mV per anatomical synapse. Under "
    "Dale's principle, GABAergic and glutamatergic cells emit strictly negative weights, while cholinergic cells excite downstream "
    "targets. Equation (1) advances cellular voltage at Δt = 0.1 ms steps across t_{ms} = 300 ms trials using zero learned parameters (Fig. 2); "
    "firing rate is computed as counts × (1,000 / t_{ms}) (brain.py#L242), so 1 spike in a 300 ms window equals a 3.33 Hz rate resolution."
)
P.p(
    "Simulating the full 138,639 × 138,639 matrix allocates memory to visual and unconnected regions outside the feeding pathway. Because "
    "sensory currents decay within three hops over 300 ms, we slice the causal directed subgraph reachable from the active "
    "stimulus (minimum 5 synapses per edge, depth ≤ 3; brain.py#L149-L164). For sugar feeding, this shrinks the graph from 138,639 to 13,131 cells "
    "(Fig. 1). Expanding the directed breadth-first slice to depth = 10 and min_syn = 1 reaches 136,708 of the 138,639 neurons; "
    "the remaining 1,931 cells have no directed path from the stimulated sugar neurons within 10 hops. The 13,131-neuron slice "
    "reproduces the 136,708-neuron MN9 firing rate (74.4 Hz in both, ρ = 0.996; slice_parity.csv) at 0.674 ± 0.024 s per trial at 100 Hz "
    "(1.267 ± 0.034 s at 150 Hz on a GenuineIntel CPU, Python 3.14.3, NumPy 2.4.4, no GPU; RAM not recorded, Table I). "
    "For Brian2 baseline comparison, we executed N_TRIALS = 3 unseeded 1,000 ms trials using the published model [2] (run_shiu_trials.py#L33,L59), whereas ConnectomeLab validation executed n = 5 trials of 300 ms across seeds 10–14 at 100 Hz sugar injection (run_my_simulator_trials.py#L23,L44-L48). "
    "Stroke and DAN experiments use 150 Hz Poisson drive (R_POI = 150.0 Hz, brain.py#L20; healthy MN9 = 92.0 ± 8.1 Hz on sweep seeds 10–14). All saved standard deviations use NumPy population SD (ddof = 0)."
)

P.fig(
    os.path.join(ORIG_FIG_DIR, "d2_lif_trace.png"),
    "Fig. 2.",
    "Single-neuron Leaky Integrate-and-Fire voltage integration trace. Excitatory spikes push membrane potential upward toward "
    "the -45 mV threshold; crossing threshold emits an action potential and resets voltage for the 2.2 ms refractory window.",
    width=3.35,
)

P.table(
    "TABLE I: Biophysical Constants and Simulator Runtime",
    [
        ["Parameter / Metric", "Brian2 Baseline [2]", "ConnectomeLab Engine"],
        ["Membrane Constants", "V_{0}=-52 mV, V_{th}=-45 mV", "Identical (Unchanged)"],
        ["Time Step / Trial", "0.1 ms / 1,000 ms (N_TRIALS=3, unseeded)", "0.1 ms / 300 ms (n=5, seeds 10–14)"],
        ["Neurons Simulated", "138,639 (Full Matrix)", "13,131 (Causal Slice)"],
        ["Runtime per Trial", "Not locally timed in CSV", "0.674 ± 0.024 s (100 Hz) / 1.267 ± 0.034 s (150 Hz)"],
        ["Shiu Correlation (ρ)", "Reference (1.000)", "+0.9464 (p = 3.89e-189)"],
    ],
    [1.15, 1.15, 1.15],
)

P.h2("B. Red Team Attack Discovery Equations")
P.p(
    "The Red Team searches for minimal structural failures under strict constraints: a hard rule blocks the attacker from "
    "editing motor neurons or primary sensory inputs directly. Instead, it runs a healthy baseline trial and scores every active "
    "interneuron i by downstream electrical current:"
)
P.p(
    "Attack_Score[i] = Firing_Rate[i] × |W[i -> Motor]|     (2)",
    align=C, indent=False, before=3, after=3, bold=True, size=9.5,
)
P.p(
    "High-rate cells connected by dense synaptic bundles rank first under (2). A greedy forward loop "
    "ablates top-ranked candidates until motor firing falls below 10 Hz, then executes a backward pruning pass that drops any "
    "redundant cell. In addition to lesioning command hubs, an optogenetic mode injects 150 Hz spikes into upstream GABAergic "
    "inhibitors, clamping MN9 silent using two inhibitory interneurons."
)

P.h2("C. Blue Team Repair Algorithms (Defender), Controls, and Statistics")
P.p(
    "Once neurons die in the Red Team attack or disease step, Defender cannot resurrect lesioned cells or modify protected motor outputs directly. "
    "All repairs obey DEFENCE_RULES bounds (neuroredteam/behaviours.py#L157-L160) limiting edits to ≤ 12 surviving neurons and ≤ 12 surviving synapses. "
    "For focal stroke repair (validation/stroke_lesion_repair.py), Defender.greedy() (neuroredteam/agents.py#L322-L433) ranks surviving active non-protected interneurons i "
    "with positive direct weight onto motor neuron MN9 (W[i -> Motor] > 0) by 1-hop post-lesion electrical drive:"
)
P.p(
    "Repair_Score[i] = Firing_Rate[i] × W[i -> Motor]     (3)",
    align=C, indent=False, before=3, after=3, bold=True, size=9.5,
)
P.p(
    "Candidate repairs apply Turrigiano-inspired [10] homeostatic plasticity rules parameterized by fixed constants:"
)
P.p(
    "V_{0} <- V_{0} + 6.0 mV,   W_{exc} <- f · W  (f = 2.0×/2.5× with bias; f = 3.0× max)     (4)",
    align=C, indent=False, before=3, after=3, bold=True, size=8.6,
)
P.p(
    "Over prefix counts k ∈ {1, 2, 4, 6, 8, 12}, Defender.greedy() searches three move families in order (agents.py#L400-L433): "
    "bias only (+6.0 mV resting depolarization, raising V_{0} from -52 mV to -46 mV), potentiate only (3.0× scaling onto MN9), "
    "and bias + potentiate (+6.0 mV bias paired with 2.0× potentiation onto MN9). A candidate is accepted when _test() verifies "
    "behavioral normality across check and robust seeds (sugar-ON MN9 ≥ 40.0 Hz and sugar-OFF MN9 ≤ 10.0 Hz), followed by backward pruning "
    "of any redundant neuron; among valid plans, the smallest edit size (tie-broken by highest ON firing rate) is returned. "
    "No multi-hop detour score or upper rate cap is applied during Defender.greedy() optimization. Instead, post-hoc evaluation across 20 held-out seeds (100–119) "
    "judges functional recovery against an 80% healthy pass bar (0.80 × 92.0 Hz = 73.6 Hz). Equal-size random repair (stroke_lesion_repair.py#L434-L445) "
    "samples the same counts of surviving active neurons (+6.0 mV bias) and surviving synapses (2.0× potentiation) as the selected Defender plan. "
    "Separately, the illustrative seed-100 3-hub case (three_hub_case.csv) boosts the top-4 healthy-active direct excitatory inputs to MN9 ranked by direct synaptic weight W[i, MN9] (excluding the 3 ablated hubs; +6.0 mV, 3.0×) rather than calling Defender.greedy()."
)
P.p(
    "For the DAN benchmark (validation/dan_loss_repair_v2.py#L348-L440; 150 Hz drive across 353 DANs: 16 PPL1, 8 PPL2, 16 PPM, 307 PAM, 6 PAL; sweeps on seeds 10–14; evaluation on seeds 100–119), "
    "readout is the mean firing rate of the top-50 downstream targets ranked by total outgoing DAN synaptic weight (63.67 Hz healthy baseline; 80% pass bar = 50.94 Hz). "
    "Surviving DANs and surviving DAN-to-target synapses (d, t) are ranked by outgoing target weight, and build_candidate_plans() enumerates "
    "potentiate_only (1–12 synapses at 3.0×), bias_only (1–12 surviving DANs at +6.0 mV), and bias+potentiate (k ∈ {1,2,4,6,8,12} neurons at +6.0 mV, "
    "n ∈ {2,4,6,8,10,12} synapses at 2.5×). Defender evaluates up to 40 ordered plans on seed 10 and accepts the first candidate reaching ≥ 50.94 Hz (returning none at 30% and 50% loss when budget 40 is exhausted), "
    "whereas equal-budget Random Search (40 evaluations) samples random subsets of ≤ 12 neurons (+6.0 mV) and ≤ 12 synapses (3.0×) across potentiate, bias, and combined modes and picks the highest-rate candidate on seed 10."
)
P.p(
    "Scrambled controls rewire directed edges within each sign class via degree- and sign-preserving double-edge swaps (n_swaps_factor = 0.5). "
    "Because saved repair CSVs store summary mean, population SD (ddof = 0 converted to sample SD ddof = 1), and sample size n, primary pairwise rate comparisons use two-sided Welch's t-tests from summary statistics with Holm adjustment within stroke Family 1 (whose step-down monotonicity enforcement can assign identical adjusted p-values to different raw p-values, stats.csv), binary pass counts use two-sided Fisher's exact tests, and per-seed stroke superiority is cross-checked with two-sided paired Wilcoxon signed-rank tests (stroke_repair_per_seed.csv). DAN comparisons report unadjusted Welch's p-values alongside two one-sided tests (TOST) equivalence (margin fixed at 5% of 63.67 Hz = ±3.18 Hz, Holm-adjusted, with 2.5% and 10% sensitivity margins)."
)

# ------------------------------------------------------------------ IV. Baseline Validation & 3D Fly
P.h1("IV. Biological Baseline & Null Controls")
P.p(
    "ConnectomeLab reproduces the neuron-level rate ranking of Brian2 [2] at 100 Hz sugar stimulation (n = 5 trials of 300 ms, seeds 10–14): "
    "MN9 fires at 76.0 ± 4.42 Hz (vs 60.0 ± 2.94 Hz in [2], where Brian2 reruns used N_TRIALS = 3 unseeded 1,000 ms trials), with 366 active neurons in ConnectomeLab and 364 in Brian2 [2] "
    "(threshold > 0 Hz in at least one trial, both including the 21 stimulated sugar neurons), yielding whole-brain Spearman rank correlation "
    "ρ = +0.9464 (p = 3.89e-189) and 82% full-circuit top-50 overlap (86% downstream-only, Fig. 3). Sweeping stimulus rate from 10 Hz to 200 Hz (seeds 10–14) reproduces analog rate coding: "
    "silence at 10–25 Hz (0.0 ± 0.0 Hz), threshold breakthrough at 50 Hz (12.0 ± 8.59 Hz), vigorous intake at 100 Hz (76.0 ± 4.42 Hz), "
    "150 Hz (92.0 ± 8.06 Hz), and saturation at 200 Hz (110.67 ± 5.73 Hz)."
)
P.p(
    "Scrambled-wiring controls abolish emergent feeding, establishing that behavior arises strictly from evolved connectivity rather than hardcoded rules: randomizing edges while conserving in-degrees, out-degrees, weight distributions, and Dale's signs collapsed MN9 to 0.0 Hz across 10 runs (Fig. 4). "
    "Coupling MN9 spikes to joint torques in a NeuroMechFly v2 MuJoCo body (FlyGym) [11] closes the physical loop: tarsal contact with sugar raises MN9 firing, actuating the rostrum and haustellum joints to extend the proboscis onto food (Fig. 5)."
)

P.fig(
    "shiu_vs_my_simulator_final.png",
    "Fig. 3.",
    "Cross-simulator accuracy verification against Brian2 [2] at 100 Hz sugar drive (n = 5 trials, seeds 10–14 vs N_TRIALS = 3 unseeded 1,000 ms Brian2 trials). Vectorized causal "
    "subnetwork execution yields full-circuit Spearman ρ = +0.9464 (p = 3.89e-189) and downstream ρ = +0.938 while running in 0.674 ± 0.024 s per trial at 100 Hz.",
    width=3.35,
)
P.fig(
    os.path.join(ORIG_FIG_DIR, "shuffle_distribution.png"),
    "Fig. 4.",
    "Degree-preserving and weight-shuffled connectome controls (n = 10 runs each). Randomizing biological topology abolishes emergent feeding "
    "reflexes (0.0 Hz MN9 firing), confirming behavior originates from evolved connectivity.",
    width=3.35,
)
P.fig(
    os.path.join(ORIG_FIG_DIR, "female_healthy_taste.png"),
    "Fig. 5.",
    "Closed-loop NeuroMechFly v2 MuJoCo visualization. Anatomy rendered from the full 138,639-neuron connectome; dynamics integrated on the 13,131-neuron causal slice (single trial, seed 1, 150 Hz drive, 106.7 Hz brain-model MN9 readout), actuating proboscis extension into the yellow sugar target.",
    width=3.35,
)

# ------------------------------------------------------------------ V. Disease Model 1: Stroke
P.h1("V. Disease Model 1: Focal Ischemic Stroke")
P.p(
    "An ischemic stroke blocks blood supply to a brain region, killing primary neurons inside an infarct core. Because adult "
    "CNS tissue does not regenerate lost neurons, rehabilitation relies on vicariation: strengthening "
    "surviving secondary pathways to route signals around the dead lesion."
)
P.p(
    "Hub-targeted lesions collapsed MN9 firing while equal-size random cuts spared it (Fig. 6a,b, Fig. 7, and Table II): relative to the sweep healthy baseline "
    "(5 seeds 10–14, 92.0 ± 8.1 Hz), 2.0% hub ablation (263 neurons) dropped MN9 to 27.3 ± 6.8 Hz (n = 5; 31.5 ± 3.2 Hz across n = 20 held-out seeds 100–119, 0% pass rate), "
    "whereas 2.0% random lesions preserved 100.0 ± 9.4 Hz (n = 5; Welch's t = -12.50, p_raw = 3.52e-06, p_holm = 4.33e-06). Anatomically distant 2.0% lesions in visual or escape lobes left MN9 unchanged at 92.0 Hz (n = 5). "
    "In an illustrative single seed (100) complementing the 20-seed benchmark (three_hub_case.csv), ablating 3 command hubs (IDs 59455, 80293, 107572) reduced MN9 from 103.3 Hz (seed-100 healthy = 103.33 Hz; separately, 8-seed 1–8 healthy mean = 103.3 ± 6.2 Hz) to 3.3 Hz (Fig. 6a)."
)
P.p(
    "Constrained Defender repair establishes clear lesion capacity limits across 20 held-out seeds (100–119): Defender fully restores 1% hub loss (75% pass), partially rescues 2% loss (57.7 Hz vs the 73.6 Hz pass bar; +26 Hz above no-repair), and fails to rescue 5% loss (0.0 Hz). "
    "On 1% hub loss (131 neurons, n = 20), Defender (+6.0 mV bias, 1 neuron) restored MN9 from 66.2 ± 7.2 Hz to 80.2 ± 8.3 Hz (75% pass rate, 15/20 ≥ 73.6 Hz), outperforming equal-size random repair (66.2 ± 7.0 Hz, 15% pass rate, 3/20; Holm-adjusted Welch's t = 5.61, p_raw = 2.17e-06, p_holm = 4.33e-06; paired Wilcoxon p < 2e-4; Fisher's exact p = 3.28e-04). "
    "On 2% hub loss (n = 20), Defender (1 neuron bias +6.0 mV, 1 synapse 2.0× potentiation) raised MN9 from 31.5 ± 3.2 Hz to 57.7 ± 4.6 Hz vs 31.7 ± 3.4 Hz random repair (Welch's t = 19.74, p_raw = 1.43e-20, p_holm = 4.28e-20; paired Wilcoxon p < 2e-4), remaining below the 73.6 Hz pass criterion (0/20 vs 0/20 pass, Fisher's p = 1.00). "
    "On 5% hub loss (657 cells dead, 0.0 Hz, n = 20), no repair within the 12-neuron budget restores feeding. In the illustrative seed-100 3-hub trial (three_hub_case.csv), modulating the top-4 active direct excitatory inputs to MN9 (IDs 7420, 84763, 40815, 9257; +6.0 mV, 3.0×; not Defender.greedy()) recovered MN9 to 80.0 Hz (77% of 103.3 Hz healthy, Fig. 6b). Applying Defender to scrambled brains yielded 0.5 ± 1.6 Hz at 1% and 0.8 ± 3.6 Hz at 2% (0% pass)."
)

# ------------------------------------------------------------------ VI. Disease Model 2: Parkinson's
P.h1("VI. Disease Model 2: Parkinson's-inspired Dopamine Loss")
P.p(
    "We model Parkinson's-inspired dopaminergic loss by ablating dopaminergic-type neurons in the FlyWire connectome across 5 sweep seeds (10–14) and 20 evaluation seeds (100–119)."
)
P.p(
    "Auditing all 353 DANs (16 PPL1, 8 PPL2, 16 PPM, 307 PAM, 6 PAL) and non-DAN bystanders revealed clear cluster specificity (Fig. 8, n = 5 seeds 10–14). "
    "Non-DAN active bystander ablation (+6.1%, 63.67 to 67.52 Hz at 353 cells removed) contrasted with progressive loss across all 353 DANs (-8.9% at 10%, -17.7% at 20%, -42.3% at 50%; 63.67 ± 0.79 to 36.73 ± 0.85 Hz) "
    "and PAM (-9.3%, -20.8%, -45.7%; 58.85 ± 0.60 to 31.99 ± 0.68 Hz), leading to steep collapse in PPL1 (110.05 ± 45.29 Hz healthy to 79.51 ± 34.39 Hz [-27.8%] at 10% removal [n = 2 cells], and 36.16 ± 2.35 Hz [-67.1%] at 50%), matching cluster vulnerability reported in [7], [8]."
)
P.p(
    "On top-50 downstream DAN targets (63.67 Hz healthy baseline, Table II), 20% loss without repair yielded 52.57 ± 0.56 Hz (remaining above the 50.9 Hz 80% bar), while 30% (46.48 ± 0.67 Hz) and 50% (37.22 ± 0.59 Hz) loss fell below it. "
    "Unlike focal stroke bottlenecks where Defender succeeds at 1%, neither method repairs diffuse DAN loss (n = 20, dan_v2_repair.csv): Defender achieved 52.65 ± 0.50 Hz at 20% (essentially no-repair via 1 synapse at 3.0×) and found no repair within the 40-candidate budget at 30% or 50% (46.48 / 37.22 Hz). "
    "Random Search (budget 40) reached slightly higher rates than Defender (54.04 ± 0.60 vs 52.65 ± 0.50 Hz at 20%, Welch's p = 2.95e-09; 47.95 ± 0.63 and 38.64 ± 0.55 Hz at 30% and 50%, p = 2.78e-08 and 3.17e-09), and neither restored the 80% pass bar (50.9 Hz) at 30% or 50%, "
    "remaining statistically equivalent within the pre-specified 5% margin (±3.18 Hz; TOST p_holm = 7.11e-12, 4.06e-10, 1.34e-11, and 10% p_holm ≤ 2.73e-24; not equivalent at 2.5%, p_holm = 0.401). "
    "Applying the 20% rule to degree-preserving scrambled wiring produced 145.5 ± 42.8 Hz firing (vs 52.65 Hz on the real connectome), whereas at 30% and 50% loss no repair was found to transfer so scrambled controls remained at 0.0 ± 0.0 Hz; sparse homeostatic repair is most effective when damage creates discrete bottlenecks."
)

P.fig(
    "fig_brain_lesion_repair_final.png",
    "Fig. 6.",
    "Direct neuroanatomical visualization inside the 138,639-neuron FlyWire brain (illustrative single seed 100, 150 Hz drive, three_hub_case.csv). (a) Top: focal stroke cuts 3 hubs (red circles), "
    "silencing downstream feeding neurons (pink) and dropping MN9 to 3.3 Hz. (b) Bottom: modulating the top-4 active direct excitatory inputs to MN9 "
    "(blue circles; +6.0 mV, 3.0×) while dead red hubs stay dead recovers MN9 to 80.0 Hz (77% of 103.3 Hz healthy).",
    width=3.20,
)

P.table(
    "TABLE II: Consolidated Perturbation, Repair & Statistical Results",
    [
        ["Scenario", "Seeds (n)", "Healthy Hz", "No-Repair Damaged Hz", "Algorithmic Repair Hz", "Random / Control"],
        ["Focal 3-Hub (hand-selected)", "1 (seed 100)", "103.33 (8s 1–8: 103.3±6.2)", "3.33", "80.00 (top-4 direct inputs, 77%)", "—"],
        ["1% Hub Stroke", "20 (100–119)", "92.0 (n=5, 10–14)", "66.17 ± 7.17", "80.17 ± 8.33 (75% pass)", "66.17 ± 7.01 Rnd (p_holm=4.33e-06, Wil p<2e-4); 0.5 Shuf"],
        ["2% Hub Stroke", "20 (100–119)", "92.0 (n=5, 10–14)", "31.50 ± 3.24", "57.67 ± 4.61 (partial)", "31.67 ± 3.42 Rnd (p_holm=4.28e-20, Wil p<2e-4); 0.8 Shuf"],
        ["5% Hub Stroke", "20 (100–119)", "92.0 (n=5, 10–14)", "0.00 ± 0.00", "0.00 (unrepairable)", "0.00 Rnd; 0.00 Shuf"],
        ["DAN 20/30/50% Loss", "20 (100–119)", "63.67 (n=5, 10–14)", "52.57 / 46.48 / 37.22", "52.65 / 46.48 / 37.22 (no repair found at 30%, 50%)", "Rnd: 54.04/47.95/38.64 (p=2.95e-09 at 20%; TOST 5% p_holm≤4.06e-10); 145.5/0.0/0.0 Shuf"],
    ],
    [1.10, 0.70, 1.00, 0.90, 1.00, 1.40],
    size=6.6,
)
P.p(
    "*Note (Table II):* Seed-100 baseline (103.33 Hz) and 8-seed baseline (103.3 ± 6.2 Hz, seeds 1–8) reflect small-sample variance above the 5-seed sweep healthy baseline (92.0 ± 8.1 Hz, seeds 10–14). "
    "On DAN loss, Random Search reached slightly higher rates than Defender (54.04 vs 52.65 Hz at 20%, p = 2.95e-09), and neither restored the 80% pass bar (50.9 Hz) at 30% or 50%.",
    size=7.5, indent=False, after=4,
)

# ------------------------------------------------------------------ VII. Clinical Comparison & Research Utility
P.h1("VII. Clinical Utility & Comparison with Existing Treatments")
P.p(
    "Why run circuit perturbations in a fruit fly connectome when human hospitals already treat stroke and Parkinson's disease? "
    "Current clinical care excels at acute vascular salvage or systemic chemical replacement, yet struggles with circuit-level "
    "side effects and trial-and-error targeting (Table III). Central nervous system drugs have among the lowest clinical success rates [12] "
    "in human trials because testing combinatorial hypotheses in mammals is slow and costly."
)
P.p(
    "Seventy-seven percent of known human disease genes have related sequences in *Drosophila* [9], and action-potential biophysics are conserved, providing a test bed for screening perturbation hypotheses on complete synaptic wiring before mammalian studies. "
    "Discussions with a practicing clinician highlighted the translational parallel that adult CNS neurons do not regenerate after ischemic stroke, so rehabilitation relies on unmasking surviving alternative pathways (vicariation), mirroring our homeostatic bias and synaptic potentiation moves."
)

P.wide_fig(
    "stroke_lesion_repair_final.png",
    "Fig. 7.",
    "Stroke-inspired focal hub lesion evaluation. Left (n = 5 seeds, 10–14): hub-targeted ablation collapses MN9 steeply vs "
    "equal-size random controls (2%: 27.3 vs 100.0 Hz, p_holm = 4.33e-06). Right (n = 20 seeds, 100–119): Defender restores 1% hub damage to 80.2 Hz (75% pass ≥ 73.6 Hz) and partially rescues 2% lesions (57.7 Hz) "
    "while degree-preserving shuffled brains fail at 0.5–0.8 Hz.",
    width=5.85,
    where="top",
)

P.p(
    "ConnectomeLab therefore offers two practical research capabilities: (1) a circuit-level candidate-screening framework that locates minimal ≤ 12-neuron homeostatic interventions rather than systemic modulation; "
    "and (2) a first-pass 0.674 ± 0.024 s/trial circuit screen (100 Hz) for testing perturbation hypotheses before mammalian experiments."
)

P.table(
    "TABLE III: Current Clinical Care vs. ConnectomeLab Capabilities",
    [
        ["Condition", "Current Standard Clinical Treatments", "Current Bottleneck", "How ConnectomeLab Helps Research"],
        [
            "Ischemic\nStroke",
            "tPA clot-busting drugs, mechanical thrombectomy, weeks of physical/occupational rehab.",
            "Dead cells never regrow; clinicians cannot see which hidden alternative tracts remain viable.",
            "Scores 1-hop active inputs on surviving connectome wiring to identify sparse (≤ 12-edit) circuits restoring motor drive."
        ],
        [
            "Parkinson's\nDisease",
            "Oral L-DOPA / dopamine agonists, surgical stimulation electrodes.",
            "Pills cause systemic nausea & dyskinesia; surgical tuning requires trial-and-error adjustments.",
            "Quantifies cluster-specific fragility (e.g., PPL1 vs bystander controls) and benchmarks where sparse ≤ 12-edit repair succeeds or plateaus before mammalian studies."
        ],
    ],
    [0.85, 1.85, 1.85, 2.25],
    size=7.2,
)

P.wide_fig(
    "dan_v2_final.png",
    "Fig. 8.",
    "Parkinson's-inspired dopaminergic loss benchmark. Left (n = 5 seeds, 150 Hz DAN drive): PPL1 cluster drops steeply relative to "
    "353 active non-DAN bystanders (+6.1%, 63.67 to 67.52 Hz). Right (n = 20 evaluation seeds, 100–119): dopaminergic loss across 20%, 30%, and 50% ablation on top-50 downstream DAN targets (52.57, 46.48, and 37.22 Hz no-repair; 52.65, 46.48, and 37.22 Hz Defender), "
    "compared against equal-budget Random Search (54.04, 47.95, and 38.64 Hz; p = 2.95e-09 at 20%, TOST 5% p_holm ≤ 4.06e-10) and scrambled-connectome controls (145.5 ± 42.8 Hz at 20%, truncated at the 90 Hz y-axis limit; 0.0 Hz at 30%/50% with no repair transferred).",
    width=5.85,
    where="top",
)

# ------------------------------------------------------------------ VIII. Limitations
P.h1("VIII. Limitations")
P.p(
    "ConnectomeLab models deterministic electrical topology on *Drosophila* wiring and contains no vasculature, blood-brain barrier permeability, amyloid biochemistry, or dopamine vesicle kinetics. "
    "It serves as an invertebrate circuit-level testbed rather than a human clinical therapy, and its optimization hyperparameters (+6.0 mV bias, 2.0×/2.5×/3.0× gain, ≤ 12 edits, ON ≥ 40 Hz / OFF ≤ 10 Hz acceptance, 80% pass criterion) are fixed design choices rather than tuned parameters. "
    "In pass-bar sensitivity testing on the held-out repair seeds (100–119, n = 20; healthy mean = 91.00 ± 8.03 Hz vs 92.0 ± 8.1 Hz on seeds 10–14, healthy_seeds_100_119.csv and stroke_repair_per_seed.csv), 1% hub Defender passed 16/20 (80%) under both the 72.80 Hz same-cohort mean bar (0.8 × 91.0 Hz) and the paired same-seed 0.8× bar—exceeding the headline 15/20 (75%) under the 73.6 Hz bar—while random repair passed 5/20 (25%) under both alternatives vs 3/20 (15%) under 73.6 Hz."
)

# ------------------------------------------------------------------ IX. Conclusion
P.h1("IX. Conclusion")
P.p(
    "Our results establish three circuit-level findings: (1) hub-targeted stroke lesions collapse MN9 (27.3 ± 6.8 Hz at 2%, n = 5 vs 100.0 ± 9.4 Hz random, p_holm = 4.33e-06), "
    "and constrained Defender outperforms equal-size random repair (1% hub repairable at 80.2 vs 66.2 Hz, p_holm = 4.33e-06, paired Wilcoxon p < 2e-4, 75% vs 15% pass ≥ 73.6 Hz; 2% partial rescue at 57.7 Hz vs 73.6 Hz bar, +26 Hz above no-repair; 5% unrepairable at 0.0 Hz); "
    "(2) dopaminergic loss exhibits cluster-specific vulnerability (PPL1 -27.8% at 10% [n = 2 cells], -67.1% at 50%; all-DAN -17.7% and PAM -20.8% at 20% vs +6.1% for non-DAN bystanders), "
    "while Random Search reached slightly higher rates than Defender (54.04 vs 52.65 Hz at 20%, p = 2.95e-09), neither restored the 80% pass bar at 30% or 50%, and TOST 5% confirmed equivalence (p_holm ≤ 4.06e-10), showing that sparse homeostatic repair is most effective when damage creates discrete bottlenecks; and "
    "(3) scrambled-connectome controls abolish feeding (0.0 Hz, n = 10) and defeat structured repair (0.5–0.8 Hz after stroke; uncalibrated 145.5 Hz at 20% DAN loss and 0.0 Hz at 30%/50% with no repair transferred), "
    "demonstrating that both function and repair depend on biological wiring. Together, ConnectomeLab delivers a reproducible in-silico framework "
    "for mapping circuit fragility and testing sparse homeostatic interventions on whole-brain connectomes. Future work will extend this benchmark across the ~166,700-neuron MaleCNS connectome [3]."
)

# ------------------------------------------------------------------ Data and Code Availability + Acknowledgment
P.h1("Data and Code Availability")
P.p("Code and data will be released at <GitHub URL> with a Zenodo DOI upon publication.")

P.h1("Acknowledgment")
P.p("The authors thank a practicing clinician for discussions on translational circuit principles.")

# ------------------------------------------------------------------ References
P.references([
    "S. Dorkenwald et al., \"Neuronal wiring diagram of an adult brain,\" Nature, vol. 634, no. 8032, pp. 124-138, 2024, doi:10.1038/s41586-024-07558-y.",
    "P. K. Shiu, G. R. Sterne, N. Spiller, R. Franconville, A. Sandoval, et al., \"A Drosophila computational brain model reveals sensorimotor processing,\" Nature, vol. 634, no. 8032, pp. 210-219, 2024, doi:10.1038/s41586-024-07763-9.",
    "S. Berg, I. R. Beckett, M. Costa, et al., \"Sexual dimorphism in the complete Drosophila male central nervous system connectome,\" Cell, vol. 189, no. 18, pp. 5504-5526.e15, 2026, doi:10.1016/j.cell.2026.08.015.",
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

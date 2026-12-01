from pathlib import Path
import re

p = Path("research/paper/build_clinical_ieee_v3.py")
s = p.read_text(encoding="utf-8")

# 1. Output paths -> v3
s = s.replace("ConnectomeLab_Clinical_Disease_IEEE_Paper_v2.docx", "ConnectomeLab_Clinical_Disease_IEEE_Paper_v3.docx")
s = s.replace("ConnectomeLab_Clinical_Disease_IEEE_Paper_v2.pdf", "ConnectomeLab_Clinical_Disease_IEEE_Paper_v3.pdf")

# 2. Abstract (trimmed to <= 250 words) + Index Terms
abs_start = s.index('    "**Abstract:')
abs_end = s.index('    size=9, bold=False, indent=False, after=4,')
new_abs = (
    '    "**Abstract:** Focal ischemic stroke and neurodegenerative circuit loss remain difficult to dissect at single-synapse resolution. "\n'
    '    "Using a vectorized sparse-matrix leaky integrate-and-fire (LIF) solver on the adult *Drosophila* connectome coupled to a 3D MuJoCo body, "\n'
    '    "we demonstrate that hub-targeted lesions cripple motor output while equal-size random cuts spare it: 2.0% hub ablation collapsed feeding "\n'
    '    "motor neuron MN9 from 92.0 ± 8.1 Hz to 27.3 ± 6.8 Hz (n = 5; 31.5 ± 3.2 Hz, n = 20), whereas 2.0% random lesions preserved 100.0 ± 9.4 Hz (n = 5) "\n'
    '    "and distant lesions left MN9 at 92.0 Hz. Focal 3-hub ablation reduced MN9 from 103.3 Hz (n = 8) to 3.3 Hz (seed 100). On stroke lesions, "\n'
    '    "our constrained Blue Team algorithm (Defender++, ≤ 12 neurons, 1.30× safety ceiling) outperforms matched-budget random repair "\n'
    '    "(80.2 ± 8.3 vs 66.2 Hz at 1% hub loss, n = 20; 80.0 Hz with four detours at seed 100), up to a hard boundary at 5% hub loss (0.0 Hz). "\n'
    '    "The 13,131-neuron causal slice reproduces 136,708-neuron MN9 firing (74.4 Hz, ρ = 0.996) at 0.674 ± 0.024 s/trial (100 Hz; 1.267 ± 0.034 s at 150 Hz) "\n'
    '    "and matches the published Brian2 model (ρ = 0.9464, p = 3.89e-189; MN9 76.0 ± 4.4 vs 60 Hz; 82% full-circuit / 86% downstream-only top-50 overlap). "\n'
    '    "Across 353 dopaminergic neurons (DANs), 10% PPL1 loss reduced top-50 downstream DAN targets by 27.8% (67.1% at 50%), whereas 353 non-DAN bystanders "\n'
    '    "shifted output by +6.1% (63.67 to 67.52 Hz); on DAN loss, random search matched or exceeded Defender++ (54.0 vs 52.6 Hz at 20%, n = 20). "\n'
    '    "Scrambled wiring abolishes feeding (0.0 Hz, n = 10), defeats stroke repair (0.5–0.8 Hz), and drives 20% DAN-loss repair to 145.5 Hz.",\n'
)
s = s[:abs_start] + new_abs + s[abs_end:]

s = s.replace(
    '"**Index Terms:** adult connectome, *Drosophila*, ischemic stroke, Parkinson\'s disease, homeostatic plasticity, "\n'
    '    "spiking neural network, disinhibition, deep brain stimulation.",',
    '"**Index Terms:** adult connectome, *Drosophila*, ischemic stroke, Parkinson\'s-inspired dopaminergic loss, homeostatic plasticity, "\n'
    '    "spiking neural network, focal lesion.",',
)

# 3. Section I & II minor polish + first-use definitions + +/- -> ±
replacements = [
    ("motor neuron MN9", "proboscis motor neuron 9 (MN9)"),
    ("central nervous system", "central nervous system (CNS)"),
    ("1.30x", "1.30×"),
    ("3.0x", "3.0×"),
    ("+/-", "±"),
    ("<= 12", "≤ 12"),
    ("PPL1 dopaminergic cluster", "paired posterior lateral 1 (PPL1) dopaminergic-type neuron (DAN) cluster"),
    # Methods III.A-C additions (only values read from code)
    (
        "The causal slice reproduces whole-network MN9 firing (74.4 Hz on both the 13,131-neuron slice and 136,708-neuron network) with ρ = 0.996, at 0.674 ± 0.024 s per trial at 100 Hz (1.267 ± 0.034 s at 150 Hz) (Table I).",
        "The causal slice reproduces whole-network MN9 firing (74.4 Hz on both the 13,131-neuron slice and 136,708-neuron network) with ρ = 0.996, at 0.674 ± 0.024 s per trial at 100 Hz (1.267 ± 0.034 s at 150 Hz) (Table I). "
        "We use 100 Hz Poisson sugar stimulation (20 gustatory neurons, seeds 10–14) for the Shiu replication, timing, and slice-parity benchmarks, and 150 Hz Poisson sugar drive (healthy MN9 = 92.0 ± 8.1 Hz, seeds 10–14) for stroke and repair experiments.",
    ),
    (
        "non-essential cell.",
        "redundant cell.",
    ),
    (
        "What (3) and (4) do together is turn up gain only on viable surviving detours after stroke or neuron loss. Crucially, to guard against simulated epileptic excitotoxicity, any repair candidate \"\n"
        '    "that drives firing above 1.30× healthy baseline H is instantly rejected:',
        "The +6.0 mV bias raises resting potential from -52 mV to -46 mV (1 mV below the -45 mV threshold), the ≤ 12 edit cap enforces sparse, interpretable repairs, 80% of healthy baseline H defines the recovery criterion (73.6 Hz for MN9 alongside the 40.0 Hz behavior-ON threshold; 50.9 Hz for the DAN top-50 readout against 63.67 Hz healthy), and 1.30× is the algorithm's defined ceiling on hyperactivity. Any repair candidate driving firing above 1.30× H is rejected:",
    ),
    (
        "If  Rate_{repaired} > 1.30 × H   ==>   Score = -10^{9} (Reject)     (5)",
        "If  Rate_{repaired} > 1.30 × H   ==>   Score = -10^{9} (Reject)     (5)",
    ),
    # Add random-repair, DAN readout, and scrambled-control Methods paragraph after Eq. (5)
    (
        "# ------------------------------------------------------------------ IV. Baseline Validation & 3D Fly",
        'P.p(\n'
        '    "For stroke evaluation (20 held-out seeds, 100–119; sweeps on seeds 10–14), matched-size random repair samples equal counts of surviving active neurons (+6.0 mV bias) and surviving edges (2.0× potentiation) as Defender++. "\n'
        '    "For the DAN benchmark (150 Hz Poisson drive across 353 DANs: PAM, PPL1, PPL2, PPM, PAL), readout is the mean firing rate of the top-50 downstream targets ranked by total outgoing synaptic weight from the driven DANs, and Random Search (budget 40) evaluates 40 random ≤ 12-edit candidates and selects the highest-rate move. "\n'
        '    "Scrambled controls rewire directed edges within each sign class via degree- and sign-preserving double-edge swaps (n_swaps_factor = 0.5)."\n'
        ')\n\n'
        "# ------------------------------------------------------------------ IV. Baseline Validation & 3D Fly",
    ),
    # Section IV: remove "343", define MuJoCo, lead with finding
    (
        "At 100 Hz sugar stimulation across 5 trials, ConnectomeLab drives MN9 at 76.0 ± 4.42 Hz (matching the 60 Hz benchmark \"\n"
        '    "trajectory in [2]), activating 343 interneurons with a whole-brain Spearman rank correlation of ρ = +0.9464 (p = 3.89e-189) and 82% "\n'
        '    "full-circuit top-50 neuron overlap (86% downstream-only, Fig. 3).',
        "At 100 Hz sugar stimulation (n = 5 trials, seeds 10–14), ConnectomeLab reproduces the Shiu et al. [2] feeding trajectory, driving MN9 at 76.0 ± 4.4 Hz (vs 60 Hz in [2]) with whole-brain Spearman ρ = +0.9464 (p = 3.89e-189) and 82% full-circuit top-50 overlap (86% downstream-only, Fig. 3).",
    ),
    (
        "in a NeuroMechFly v2 MuJoCo body (FlyGym) [11]",
        "in a NeuroMechFly v2 Multi-Joint dynamics with Contact (MuJoCo) body (FlyGym) [11]",
    ),
    (
        "Motor neuron MN9 collapsed to 0.0 Hz (Fig. 4).",
        "Motor neuron MN9 collapsed to 0.0 ± 0.0 Hz across 10 runs (Fig. 4).",
    ),
    (
        "MN9 activity (107 Hz at 150 Hz input), lowering the 3D proboscis into the yellow substrate.",
        "MN9 activity (107 Hz in a single-trial 150 Hz MuJoCo run), lowering the 3D proboscis into the yellow substrate.",
    ),
    # Section V: remove repetition, remove [4], add Welch's p-values, label seed 100 illustrative
    (
        "We tested this principle on the feeding circuit across 20 held-out seeds (Fig. 6a,b and Fig. 7). Deleting top-degree \"\n"
        '    "command hubs collapsed MN9 firing: 2% hub cuts drove MN9 to 27.3 Hz (5-seed mean), whereas equal-size random cuts left it at 100.0 Hz. At 2.0% hub ablation "\n'
        '    "(263 neurons), feeding fell from 92.0 ± 8.1 Hz to 27.3 ± 6.8 Hz (5-seed mean; 31.5 ± 3.2 Hz across 20 seeds, 0% pass rate), whereas random lesions of 263 neurons "\n'
        '    "preserved 100.0 ± 9.4 Hz. Targeted focal ablation of just 3 Red Team command hubs (IDs 59455, 80293, 107572) paralyzed "\n'
        '    "MN9 from 103.3 Hz (8-seed mean) to 3.3 Hz (seed 100, Fig. 6a). Anatomically distant 2.0% lesions in visual or escape lobes left MN9 unchanged at 92.0 Hz [4].',
        "Hub-targeted lesions collapsed MN9 firing while equal-size random cuts spared it (Fig. 6a,b and Fig. 7): 2.0% hub ablation (263 neurons) dropped MN9 from 92.0 ± 8.1 Hz to 27.3 ± 6.8 Hz (n = 5; 31.5 ± 3.2 Hz across n = 20 held-out seeds, 0% pass rate), whereas 2.0% random lesions preserved 100.0 ± 9.4 Hz (n = 5; Welch's t = -13.98, p = 1.61e-06). In an illustrative single-seed case study (seed 100) complementing the 20-seed benchmark, ablating 3 Red Team command hubs (IDs 59455, 80293, 107572) reduced MN9 from 103.3 Hz (8-seed healthy mean) to 3.3 Hz (Fig. 6a), while anatomically distant 2.0% lesions in visual or escape lobes left MN9 at 92.0 Hz.",
    ),
    (
        "Applying Blue Team detour repair boosted surviving inputs (+6.0 mV bias on 1% hubs) to restore MN9 from 66.2 Hz to \"\n"
        '    "80.2 ± 8.3 Hz (75% success across 20 seeds). On the focal 3-hub attack, boosting 4 surviving detour neurons (IDs 7420, "\n'
        '    "84763, 40815, 9257) recovered MN9 to 80.0 Hz (seed 100, Fig. 6b). We identify a hard repair boundary: beyond 5% hub loss (657 cells dead, 0.0 Hz), no repair within a 12-neuron budget restores feeding. Applying the identical Defender move on scrambled brains yielded 0.5 Hz (0%).',
        "On 1% hub loss (n = 20), Defender++ boosted surviving inputs (+6.0 mV bias) to restore MN9 from 66.2 ± 7.2 Hz to 80.2 ± 8.3 Hz (75% pass rate ≥ 73.6 Hz), outperforming matched random repair (66.2 ± 7.0 Hz; Welch's t = 5.75, p = 1.38e-06). On 2% hub loss (n = 20), Defender++ raised MN9 from 31.5 ± 3.2 Hz to 57.7 ± 4.6 Hz vs 31.7 ± 3.4 Hz random repair (Welch's t = 20.26, p = 6.23e-21). In the seed-100 focal case, boosting 4 surviving detour neurons (IDs 7420, 84763, 40815, 9257) recovered MN9 to 80.0 Hz (Fig. 6b). We identify a hard repair boundary: beyond 5% hub loss (657 cells dead, 0.0 Hz, n = 20), no repair within a 12-neuron budget restores feeding. Applying Defender++ to scrambled brains yielded 0.5–0.8 Hz (0% pass).",
    ),
    # Section VI: add Welch's p-values for DAN 20/30/50%
    (
        "On dopaminergic loss, random search performs comparably (54.0 vs 52.6 Hz at 20%, 48.0 vs 46.5 Hz at 30%, 38.6 vs 37.2 Hz at 50%), showing that detour-guided repair is most effective when damage creates discrete bottlenecks.",
        "On dopaminergic loss (n = 20), Random Search (budget 40) matched or slightly exceeded Defender (54.0 ± 0.6 vs 52.6 ± 0.5 Hz at 20%, Welch's t = -7.96, p = 1.62e-09; 48.0 ± 0.6 vs 46.5 ± 0.7 Hz at 30%, t = -7.15, p = 1.58e-08; 38.6 ± 0.6 vs 37.2 ± 0.6 Hz at 50%, t = -7.87, p = 1.73e-09), showing that detour-guided repair is most effective when damage creates discrete bottlenecks.",
    ),
    # Table II: add Seeds (n) column + p-values
    (
        '    "TABLE II: Consolidated Perturbation & Defender++ Results",\n'
        '    [\n'
        '        ["Scenario", "Healthy Hz", "Damaged Hz", "Defender++ Hz", "Control"],\n'
        '        ["Focal 3-Hub Stroke", "103.3 (8-seed)", "3.3 (seed 100)", "80.0 (seed 100, 4 detours)", "0.0 (Shuf)"],\n'
        '        ["1% Hub Stroke (20s)", "92.0", "66.2 ± 7.2", "80.2 ± 8.3 (75%)", "0.5 (Shuf)"],\n'
        '        ["2% Hub Stroke (20s)", "92.0", "31.5 ± 3.2", "57.7 ± 4.6 (N=1)", "0.8 (Shuf)"],\n'
        '        ["DAN 20% / 30% / 50% Loss", "63.7", "52.6 / 46.5 / 37.2", "52.6 / 46.5 / 37.2 (Rnd: 54.0 / 48.0 / 38.6)", "145.5 (Shuf)"],\n'
        '    ],\n'
        '    [1.55, 0.85, 1.15, 1.35, 0.90],',
        '    "TABLE II: Consolidated Perturbation & Defender++ Results (Welch\'s t-test vs. Random)",\n'
        '    [\n'
        '        ["Scenario", "Seeds (n)", "Healthy Hz", "Damaged Hz", "Defender++ Hz", "Random / Control"],\n'
        '        ["Focal 3-Hub Stroke", "1 (seed 100)", "103.3 (n=8)", "3.3", "80.0 (4 detours)", "0.0 (Shuf)"],\n'
        '        ["1% Hub Stroke", "20", "92.0", "66.2 ± 7.2", "80.2 ± 8.3 (75% pass)", "66.2 ± 7.0 Rnd (p=1.38e-06); 0.5 Shuf"],\n'
        '        ["2% Hub Stroke", "20", "92.0", "31.5 ± 3.2", "57.7 ± 4.6 (1 neuron)", "31.7 ± 3.4 Rnd (p=6.23e-21); 0.8 Shuf"],\n'
        '        ["DAN 20/30/50% Loss", "20", "63.7", "52.6 / 46.5 / 37.2", "52.6 / 46.5 / 37.2", "Rnd: 54.0/48.0/38.6 (p<=1.58e-08); 145.5 Shuf"],\n'
        '    ],\n'
        '    [1.25, 0.65, 0.70, 0.95, 1.15, 1.30],',
    ),
    # Section VII clinician paragraph (exact wording from user item 2)
    (
        "In an in-person clinical consultation reviewing these simulation traces, a practicing medical physician confirmed four \"\n"
        '    "translational parallels. First, because 77% of known human disease genes have related sequences in *Drosophila* [9] and action potential physics "\n'
        '    "do not vary across species, FlyWire provides the only complete synaptic blueprint currently available to screen circuit "\n'
        '    "hypotheses prior to mammalian testing. Second, adult central nervous system (CNS) neurons cannot regenerate after ischemic stroke; "\n'
        '    "clinical physical therapy relies strictly on unmasking detour pathways (vicariation), matching our Defender++ rule. Third, "\n'
        '    "The complete adult connectome provides a test bed where circuit hypotheses can be screened exhaustively before mammalian experiments. "\n'
        '    "Fourth, avoiding stimulation overshoot past 1.30× is medically necessary "\n'
        '    "because excessive excitation causes NMDA-mediated calcium excitotoxicity and post-stroke epilepsy.',
        "Seventy-seven percent of known human disease genes have related sequences in *Drosophila* [9], and action-potential biophysics are conserved, so the complete adult connectome provides a test bed where circuit hypotheses can be screened before mammalian experiments. Discussions with a practicing clinician highlighted two translational parallels: adult CNS neurons do not regenerate after ischemic stroke, so rehabilitation relies on unmasking surviving detour pathways (vicariation), mirroring the Defender++ rule; and excessive excitation after injury carries a risk of excitotoxicity and post-stroke seizures, which motivates the 1.30× excitation ceiling adopted as the algorithm's safety constraint.",
    ),
    # Fig 7 & Fig 8 captions
    (
        "Defender restores 1% hub damage to 80.2 Hz (75% pass rate)",
        "Defender++ restores 1% hub damage to 80.2 Hz (75% pass rate ≥ 73.6 Hz)",
    ),
    (
        "Parkinson's-inspired dopaminergic loss benchmark across 20 evaluation seeds. Left: PPL1 cluster plunges steeply relative to \"\n"
        '    "353 active non-dopamine bystanders (flat at ~67 Hz). Right: dopaminergic loss across 20%, 30%, and 50% ablation on top-50 downstream targets of the DANs (52.6, 46.5, and 37.2 Hz), "\n'
        '    "compared against matched-budget random search (54.0, 48.0, and 38.6 Hz) and scrambled-connectome controls (145.5 Hz).',
        "Parkinson's-inspired dopaminergic loss benchmark. Left (n = 5 seeds, 150 Hz DAN drive): PPL1 cluster drops steeply relative to 353 active non-DAN bystanders (+6.1%, 63.67 to 67.52 Hz). Right (n = 20 evaluation seeds): dopaminergic loss across 20%, 30%, and 50% ablation on top-50 downstream DAN targets (52.6, 46.5, and 37.2 Hz), compared against matched-budget Random Search (54.0, 48.0, and 38.6 Hz) and scrambled-connectome controls (145.5 Hz at 20%).",
    ),
    # Section VII stray sub-1 mW & three -> two
    (
        "ConnectomeLab therefore offers three concrete benefits to biomedical research: (1) an in-silico \"\n"
        '    "target discovery engine that locates minimal ≤ 12-neuron detour nodes rather than flooding the body with systemic "\n'
        '    "pills; (2) provides a rapid first-pass circuit screen (0.674 s at 100 Hz) for testing perturbation hypotheses before mammalian experiments. Future work may explore neuromorphic hardware. sub-1 mW ',
        "ConnectomeLab therefore offers two practical research capabilities: (1) an in-silico target-discovery engine that locates minimal ≤ 12-neuron detour candidates rather than systemic interventions; and (2) a rapid first-pass circuit screen (0.674 s at 100 Hz) for testing perturbation hypotheses before mammalian experiments.",
    ),
]

for old, new in replacements:
    assert old in s, f"NOT FOUND: {old[:80]}"
    s = s.replace(old, new)

# Replace Section VIII with VIII. Limitations + IX. Conclusion + Data and Code Availability + Acknowledgment
c0 = s.index('# ------------------------------------------------------------------ VIII.')
c1 = s.index('# ------------------------------------------------------------------ References', c0)
new_tail = (
    '# ------------------------------------------------------------------ VIII. Limitations\n'
    'P.h1("VIII. Limitations")\n'
    'P.p(\n'
    '    "ConnectomeLab models deterministic electrical topology on *Drosophila* wiring and contains no vasculature, blood-brain barrier permeability, amyloid biochemistry, or dopamine vesicle kinetics. "\n'
    '    "It serves as an invertebrate circuit-level testbed rather than a human clinical therapy, and its optimization hyperparameters (+6.0 mV bias, 3.0× gain, ≤ 12 edits, 1.30× ceiling) are fixed design choices rather than experimentally tuned parameters."\n'
    ')\n\n'
    '# ------------------------------------------------------------------ IX. Conclusion\n'
    'P.h1("IX. Conclusion")\n'
    'P.p(\n'
    '    "Our results establish three circuit-level findings: (1) hub-targeted stroke lesions collapse MN9 (27.3 ± 6.8 Hz at 2%, n = 5 vs 100.0 ± 9.4 Hz random, p = 1.61e-06), "\n'
    '    "and Defender++ outperforms matched-budget random repair (80.2 vs 66.2 Hz at 1%, n = 20, p = 1.38e-06) up to a hard 5% hub-loss boundary; "\n'
    '    "(2) dopaminergic loss exhibits cluster-specific vulnerability (PPL1 -27.8% at 10%, -67.1% at 50% vs +6.1% for non-DAN bystanders), "\n'
    '    "where Random Search performs comparably to Defender (54.0 vs 52.6 Hz at 20%, n = 20), showing that detour-guided repair is most effective when damage creates discrete bottlenecks; and "\n'
    '    "(3) scrambled-connectome controls abolish feeding (0.0 Hz, n = 10) and defeat repair (0.5–0.8 Hz after stroke; uncontrolled 145.5 Hz under 20% DAN loss), "\n'
    '    "confirming that both function and repair depend on the real wiring. Together, ConnectomeLab delivers a fast, reproducible, and constraint-aware in-silico framework "\n'
    '    "for mapping circuit fragility and testing targeted detour interventions on whole-brain connectomes. Future work will extend this benchmark across the ~166,700-neuron MaleCNS connectome [3]."\n'
    ')\n\n'
    '# ------------------------------------------------------------------ Data & Code Availability + Acknowledgment\n'
    'P.h1("Data and Code Availability")\n'
    'P.p("Code and data will be released at <GitHub URL> with a Zenodo DOI upon publication.")\n\n'
    'P.h1("Acknowledgment")\n'
    'P.p("The authors thank a practicing clinician for discussions on translational circuit principles.")\n\n'
)
s = s[:c0] + new_tail + s[c1:]

p.write_text(s, encoding="utf-8")
print("Applied all v3 edits cleanly to", p)

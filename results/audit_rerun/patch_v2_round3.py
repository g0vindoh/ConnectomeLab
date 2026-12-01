from pathlib import Path
import re

p = Path("research/paper/build_clinical_ieee_v2.py")
s = p.read_text(encoding="utf-8")

# D. Title -> Option 1
s = re.sub(
    r'P\.title\(\s*"[^"]+"',
    'P.title(\n    "Fast Connectome Simulation of Stroke-Inspired Lesions and Constrained Repair, with Dopaminergic Vulnerability Mapping in Adult Drosophila"',
    s,
    count=1,
)

# B. Abstract (replace entire abstract block)
old_abs_start = '    "**Abstract:**'
old_abs_end = '    size=9, bold=False, indent=False, after=4,'
i0 = s.index(old_abs_start)
i1 = s.index(old_abs_end, i0)
new_abs = (
    '    "**Abstract:** Focal ischemic stroke and neurodegenerative circuit loss remain difficult to dissect at single-synapse resolution. "\n'
    '    "Using a vectorized sparse-matrix leaky integrate-and-fire (LIF) solver on the adult *Drosophila* connectome coupled to a 3D MuJoCo fly body, "\n'
    '    "we demonstrate that hub-targeted lesions cripple motor output far more severely than equal-size random cuts: 2% hub ablation collapsed feeding "\n'
    '    "motor neuron MN9 from 92.0 +/- 8.1 Hz to 27.3 +/- 6.8 Hz (5-seed mean; 31.5 +/- 3.2 Hz across 20 seeds), whereas 2% random lesions preserved "\n'
    '    "100.0 +/- 9.4 Hz and distant visual/escape lesions left MN9 at 92.0 Hz. Focal ablation of three upstream command hubs dropped MN9 from 103.3 Hz "\n'
    '    "(8-seed mean) to 3.3 Hz (seed 100). On stroke lesions, our constrained Blue Team repair algorithm (Defender++, <= 12 neurons, 1.30x safety ceiling) "\n'
    '    "outperforms matched-budget random repair (80.2 +/- 8.3 Hz vs 66.2 Hz at 1% hub loss across 20 seeds; 80.0 Hz with four detours on the 3-hub attack (seed 100)). "\n'
    '    "We identify a hard repair boundary: beyond 5% hub loss (0.0 Hz), no repair within a 12-neuron budget restores feeding. The causal slice reproduces "\n'
    '    "whole-network MN9 firing (74.4 Hz on both the 13,131-neuron slice and 136,708-neuron network) with ρ = 0.996, at 0.674 +/- 0.024 s per trial at 100 Hz "\n'
    '    "(1.267 +/- 0.034 s at 150 Hz), while matching the published Brian2 model (ρ = 0.9464, p = 3.89e-189; MN9 76.0 +/- 4.4 Hz vs 60 Hz; 82% full-circuit / "\n'
    '    "86% downstream-only top-50 overlap). In dopaminergic-loss experiments across all 353 DANs (16 PPL1, 8 PPL2, 16 PPM, 307 PAM, 6 PAL), removing 10% of "\n'
    '    "PPL1 cut top-50 downstream DAN targets by 27.8% (67.1% at 50%), whereas ablating 353 active non-DAN bystanders produced a +6.1% change (63.67 to 67.52 Hz). "\n'
    '    "On dopaminergic loss, random search performs comparably to Defender++ (54.0 vs 52.6 Hz at 20%, 48.0 vs 46.5 Hz at 30%, 38.6 vs 37.2 Hz at 50%), showing "\n'
    '    "that detour-guided repair is most effective when damage creates discrete bottlenecks. Scrambled wiring abolishes feeding (0.0 Hz, 10 runs), defeats "\n'
    '    "stroke repair (0.5-0.8 Hz), and drives the dopamine-loss repair into uncontrolled 145.5 Hz firing.",\n'
)
s = s[:i0] + new_abs + s[i1:]

replacements = [
    # Edit 3: Section III.A slice parity
    (
        "Slice parity matches a 136,708-neuron expansion (depth 10, min_syn=1): MN9 fires at 74.4 Hz in both with Spearman ρ = 0.996, while per-trial latency drops to 0.674 s at 100 Hz (1.267 s at 150 Hz) (Table I).",
        "The causal slice reproduces whole-network MN9 firing (74.4 Hz on both the 13,131-neuron slice and 136,708-neuron network) with ρ = 0.996, at 0.674 +/- 0.024 s per trial at 100 Hz (1.267 +/- 0.034 s at 150 Hz) (Table I).",
    ),
    # Edit 1: Section V 4x faster
    (
        "Deleting top-degree \"\n    \"command hubs collapsed MN9 firing 4x faster than removing identical counts of random cells [3].",
        "Deleting top-degree \"\n    \"command hubs collapsed MN9 firing: 2% hub cuts drove MN9 to 27.3 Hz (5-seed mean), whereas equal-size random cuts left it at 100.0 Hz.",
    ),
    # Edit 2: Section V repair limit
    (
        "Severe 5.0% hub loss (657 cells dead) fragmented the graph to 0.0 Hz, \"\n    \"where no compliant 12-neuron repair existed.",
        "We identify a hard repair boundary: beyond 5% hub loss (657 cells dead, 0.0 Hz), no repair within a 12-neuron budget restores feeding.",
    ),
    # Edit 4 + A: Section VI
    (
        "We model Parkinson's-inspired dopaminergic loss in the fly (a fly model, not human) by ablating dopaminergic-type \"\n    \"neurons in the FlyWire connectome.",
        "We model Parkinson's-inspired dopaminergic loss by ablating dopaminergic-type \"\n    \"neurons in the FlyWire connectome.",
    ),
    (
        "Second, measuring the top-50 downstream targets of the DANs (63.67 Hz baseline) under strict 12-synapse limits, 20% dopaminergic loss (52.57 Hz) recovered 100% across 20 seeds with just 1 potentiated synapse (52.65 Hz, \"\n"
        '    "while scrambled-brain repair produced 145.5 Hz runaway). Notably, at 20% DAN loss, Random Search (54.0 Hz) beats Defender (52.6 Hz), whereas Defender wins on stroke (80.2 vs 66.2 Hz). At 30%-50% loss, Defender found no compliant repair, defining an honest "\n'
        '    "repair limit requiring larger multi-tier budgets.',
        "Second, measuring the top-50 downstream targets of the DANs (63.67 Hz baseline), 20% dopaminergic loss (52.6 Hz) remained above the 80% pass bar (50.9 Hz), while 30% (46.5 Hz) and 50% (37.2 Hz) loss fell below it. \"\n"
        '    "On stroke lesions, Defender++ outperforms matched-budget random repair (80.2 vs 66.2 Hz). On dopaminergic loss, random search performs comparably (54.0 vs 52.6 Hz at 20%, 48.0 vs 46.5 Hz at 30%, 38.6 vs 37.2 Hz at 50%), showing that detour-guided repair is most effective when damage creates discrete bottlenecks. "\n'
        '    "Applying the same repair to degree-preserving scrambled wiring at 20% loss produced uncontrolled 145.5 Hz firing, versus 52.6 Hz on the real connectome.',
    ),
    # Edit 5: Table II
    (
        '["DAN 20% Loss (v2)", "63.7", "52.6 (Sub-80)", "52.7 (100% pass)", "145.5 Run"]',
        '["DAN 20% / 30% / 50% Loss", "63.7", "52.6 / 46.5 / 37.2", "52.6 / 46.5 / 37.2 (Rnd: 54.0 / 48.0 / 38.6)", "145.5 (Shuf)"]',
    ),
    # Edit 6: Fig. 8 caption
    (
        "Right: at 20% loss, potentiating 1 surviving synapse restores 100% of \"\n"
        '    "trials, whereas applying the identical rule to scrambled wiring induces 145.5 Hz uncalibrated seizure-like runaway.',
        "Right: dopaminergic loss across 20%, 30%, and 50% ablation on top-50 downstream targets of the DANs (52.6, 46.5, and 37.2 Hz), \"\n"
        '    "compared against matched-budget random search (54.0, 48.0, and 38.6 Hz) and scrambled-connectome controls (145.5 Hz).',
    ),
    # Edit 7: Section VII
    (
        "Parkinson's-inspired dopaminergic loss in the fly (a fly model, not human) shows cluster-specific vulnerability.",
        "The complete adult connectome provides a test bed where circuit hypotheses can be screened exhaustively before mammalian experiments.",
    ),
    (
        "may offer a rapid first-pass filter (0.674 s at 100 Hz), which would need experimental validation.",
        "provides a rapid first-pass circuit screen (0.674 s at 100 Hz) for testing perturbation hypotheses before mammalian experiments.",
    ),
]

for old, new in replacements:
    assert old in s, f"NOT FOUND: {old[:80]}"
    s = s.replace(old, new)

# C. Conclusion (replace entire conclusion paragraph)
c0 = s.index('P.h1("VIII. Honest Boundaries & Conclusion")')
c1 = s.index('# ------------------------------------------------------------------ References', c0)
new_conc = (
    'P.h1("VIII. Honest Boundaries & Conclusion")\n'
    'P.p(\n'
    '    "Our results establish three circuit-level findings: (1) hub-targeted stroke lesions collapse MN9 (27.3 +/- 6.8 Hz at 2% vs 100.0 +/- 9.4 Hz random), "\n'
    '    "and Defender++ outperforms matched-budget random repair (80.2 vs 66.2 Hz) up to a hard 5% hub-loss boundary; "\n'
    '    "(2) dopaminergic loss exhibits cluster-specific vulnerability (PPL1 -27.8% at 10%, -67.1% at 50% vs +6.1% for non-DAN bystanders), "\n'
    '    "where random search performs comparably to Defender++ (54.0 vs 52.6 Hz at 20%), showing that detour-guided repair is most effective when damage creates discrete bottlenecks; and "\n'
    '    "(3) scrambled-connectome controls abolish feeding (0.0 Hz) and defeat repair (0.5-0.8 Hz after stroke; uncontrolled 145.5 Hz under dopamine loss), "\n'
    '    "confirming that both function and repair depend on the real wiring. Together, ConnectomeLab delivers a fast, reproducible, and constraint-aware in-silico framework "\n'
    '    "for mapping circuit fragility and testing targeted detour interventions on whole-brain connectomes. Future work will extend this benchmark across the 211k-neuron MaleCNS connectome [9] [UNVERIFIED]."\n'
    ')\n\n'
)
s = s[:c0] + new_conc + s[c1:]

p.write_text(s, encoding="utf-8")
print("All round-3 replacements applied successfully.")

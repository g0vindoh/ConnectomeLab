import re
from pathlib import Path

p = Path("research/paper/build_clinical_ieee_v2.py")
s = p.read_text(encoding="utf-8")

replacements = [
    # 1 & 2: Docstrings
    (
        "Sparse whole-brain LIF physics (0.78 s, 300x speedup vs Brian2) & mathematical equations",
        "Sparse whole-brain LIF physics (0.674 s at 100 Hz, 1.267 s at 150 Hz) & mathematical equations",
    ),
    (
        "Parkinsonian Dopaminergic Loss model (PPL1 sensitivity, disinhibition surge, 0.33x cooling)",
        "Parkinsonian Dopaminergic Loss model (PPL1 sensitivity, DAN v2 repair)",
    ),
    (
        "Comparison of current clinical therapies (tPA, rehab, L-DOPA, DBS) vs in-silico screening",
        "Comparison of current clinical therapies (tPA, rehab, L-DOPA) vs in-silico screening",
    ),
    # 3: proving, validating, exact, tipping point
    ("hyperactive tremors and seizures", "hyperactive states"),
    ("govern an exact nanoscale", "govern a detailed nanoscale"),
    ("translates those exact mechanisms", "translates those detailed mechanisms"),
    ("conserving exact in-degrees", "conserving detailed in-degrees"),
    ("exact wiring to predict", "detailed wiring to predict"),
    ("establish exact circuit-level", "establish detailed circuit-level"),
    ("proving dopaminergic circuit specificity.", "consistent with dopaminergic circuit specificity."),
    ("tipping point requiring larger multi-tier budgets.", "repair limit requiring larger multi-tier budgets."),
    # 4: substantia nigra / basal ganglia -> fly model, not human
    (
        '"Parkinson\'s disease destroys dopaminergic cells in the substantia nigra, disrupting basal ganglia motor loops. Beyond "\n'
        '    "simple signal weakening, dopamine modulates local GABAergic inhibitory interneurons; losing dopamine removes inhibitory "\n'
        '    "braking (disinhibition) and drives hyperactive oscillations underlying resting tremor."',
        '"We model Parkinson\'s-inspired dopaminergic loss in the fly (a fly model, not human) by ablating dopaminergic-type "\n'
        '    "neurons in the FlyWire connectome."',
    ),
    # 5: ~75% and >90% -> [CITATION NEEDED]
    (
        "Because ~75% of human disease genes share functional fly orthologs,",
        "Because ~75% of human disease genes share functional fly orthologs [CITATION NEEDED],",
    ),
    (
        "More than 90% of candidate central nervous system drugs fail in",
        "More than 90% of candidate central nervous system drugs fail in [CITATION NEEDED]",
    ),
    (
        "because roughly 75% of human disease genes exist in *Drosophila*",
        "because roughly 75% of human disease genes exist in *Drosophila* [CITATION NEEDED]",
    ),
    # 6 & 1: Section VII clinical / Case C / DBS / neuromorphic
    (
        "basal ganglia dopamine loss in Parkinson's clinically triggers hyperactive disinhibition tremors rather than passive silence,",
        "Parkinson's-inspired dopaminergic loss in the fly (a fly model, not human) shows cluster-specific vulnerability.",
    ),
    (
        "validating our Case C synaptic cooling approach. ",
        "",
    ),
    (
        "an in-silico Deep Brain Stimulation (DBS)",
        "an in-silico",
    ),
    (
        "detour or cooling nodes",
        "detour nodes",
    ),
    (
        "a rapid 0.78 s preclinical filter to reject excitotoxic protocols before animal experiments; and (3) a",
        "a rapid 0.674 s (100 Hz) preclinical filter to reject excitotoxic protocols before animal experiments. Future work may explore neuromorphic hardware.",
    ),
    (
        '"biological blueprint for adaptive neuromorphic control."',
        '""',
    ),
    # Table III
    (
        "Oral L-DOPA / dopamine agonists, surgical Deep Brain Stimulation (DBS) electrodes in STN/GPi.",
        "Oral L-DOPA / dopamine agonists, surgical stimulation electrodes.",
    ),
    (
        "surgical DBS tuning",
        "surgical tuning",
    ),
    (
        "<= 12-neuron cooling sites that normalize disinhibition",
        "<= 12-neuron detour sites",
    ),
    # 7 & 8: Parkinson's section readout + Random Search vs Defender
    (
        '"Second, under strict 12-synapse limits on overall top-50 "\n'
        '    "readouts (63.67 Hz baseline), 20% dopaminergic loss (52.57 Hz) recovered 100% across 20 seeds with just 1 potentiated synapse (52.65 Hz, "\n'
        '    "while scrambled-brain repair produced 145.5 Hz runaway), whereas 30%-50% loss defined an honest "\n'
        '    "repair limit requiring larger multi-tier budgets."',
        '"Second, measuring the top-50 downstream targets of the DANs (63.67 Hz baseline) under strict 12-synapse limits, 20% dopaminergic loss (52.57 Hz) recovered 100% across 20 seeds with just 1 potentiated synapse (52.65 Hz, "\n'
        '    "while scrambled-brain repair produced 145.5 Hz runaway). Notably, at 20% DAN loss, Random Search (54.0 Hz) beats Defender (52.6 Hz), whereas Defender wins on stroke (80.2 vs 66.2 Hz). At 30%-50% loss, Defender found no compliant repair, defining an honest "\n'
        '    "repair limit requiring larger multi-tier budgets."',
    ),
    # 1 & 6: Conclusion
    (
        "that dopaminergic loss causes 132%-180.6% disinhibition rescued by",
        "that 20% dopaminergic loss recovers 100% with 1 potentiated synapse (52.6 to 52.7 Hz),",
    ),
    (
        "0.33x synaptic cooling, and ",
        "and ",
    ),
    (
        "and test sparse solvers on neuromorphic Loihi 2 hardware.",
        "and explore neuromorphic hardware.",
    ),
]

for old, new in replacements:
    assert old in s, f"NOT FOUND: {old[:80]}"
    s = s.replace(old, new)

# 9: Mark references [1]-[9] as UNVERIFIED
s = re.sub(r'(\[\d+\]\s+)', r'\1[UNVERIFIED] ', s)

p.write_text(s, encoding="utf-8")
print("All replacements applied successfully.")

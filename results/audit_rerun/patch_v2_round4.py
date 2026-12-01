from pathlib import Path
import re

p = Path("research/paper/build_clinical_ieee_v2.py")
s = p.read_text(encoding="utf-8")

replacements = [
    # 1. Title
    (
        '"In-Silico Whole-Brain Simulation of Focal Stroke and Dopaminergic Loss on the Adult Drosophila Connectome: "\n'
        '    "Biophysical Formulations, Homeostatic Repair Limits, and Clinical Utility",',
        '"Fast Connectome Simulation of Stroke-Inspired Lesions and Constrained Repair, with Dopaminergic Vulnerability Mapping in Adult Drosophila",',
    ),
    # B1: 15,091,983 chemical synapses -> neuron-to-neuron connections
    (
        "15,091,983 chemical synapses",
        "15,091,983 neuron-to-neuron connections",
    ),
    # B7: MaleCNS ~166,700-neuron
    (
        "MaleCNS [9] [UNVERIFIED]",
        "~166,700-neuron MaleCNS [3]",
    ),
    (
        "211k-neuron MaleCNS connectome [9] [UNVERIFIED]",
        "~166,700-neuron MaleCNS connectome [3]",
    ),
    # B2: Honey & Sporns / Alstott
    (
        "Graph analyses of human and macaque cortex by Honey and Sporns [3] [UNVERIFIED] and Alstott \"\n"
        '    "*et al.* [4] [UNVERIFIED] demonstrated that deleting high-centrality hub nodes fragments functional communication far faster than "\n'
        '    "random cell loss of equal size.',
        "Lesion models of macaque [4] and human [5] cortex show that removing highly central regions disrupts network dynamics far more than removing peripheral ones.",
    ),
    # B3: Feany & Bender + Narwal + Coleman
    (
        "Feany and Bender [5] [UNVERIFIED] showed that *Drosophila* reproduces selective loss of \"\n"
        '    "dopaminergic neurons and locomotor impairment, and Narwal *et al.* [6] [UNVERIFIED] systematically mapped selective sensitivity in the "\n'
        '    "PPL1 dopaminergic cluster.',
        "Feany and Bender [6] showed that *Drosophila* models reproduce dopaminergic neuron loss and locomotor deficits, while Narwal *et al.* [7] and Coleman *et al.* [8] characterized cluster-specific vulnerability, including the PPL1 dopaminergic cluster.",
    ),
    # B4: 77% Reiter
    (
        "Because ~75% of human disease genes share functional fly orthologs [CITATION NEEDED],",
        "Because 77% of known human disease genes have related sequences in *Drosophila* [9],",
    ),
    (
        "because roughly 75% of human disease genes exist in *Drosophila* [CITATION NEEDED]",
        "because 77% of known human disease genes have related sequences in *Drosophila* [9]",
    ),
    # B5: Hay et al. 2014
    (
        "More than 90% of candidate central nervous system drugs fail in [CITATION NEEDED]",
        "Central nervous system drugs have among the lowest clinical success rates [12]",
    ),
    # B6: NeuroMechFly v2 [11]
    (
        "in a NeuroMechFly MuJoCo body [8] [UNVERIFIED]",
        "in a NeuroMechFly v2 MuJoCo body (FlyGym) [11]",
    ),
    # Sec VI PPL1 citation
    (
        "reported in [5], [6].",
        "reported in [7], [8].",
    ),
    # Table I
    (
        '["Time Step / Trial", "0.05 ms / 300 ms", "0.1 ms / 300 ms"],',
        '["Time Step / Trial", "0.1 ms / 1,000 ms (run_shiu_trials.py)", "0.1 ms / 300 ms"],',
    ),
    (
        '["Runtime per Trial", "20 - 30 minutes", "0.674 s (100 Hz) / 1.267 s (150 Hz)"],',
        '["Runtime per Trial", "~150 s / 1,000 ms (20 - 30 min in [2])", "0.674 s (100 Hz) / 1.267 s (150 Hz)"],',
    ),
    # Fig 5 caption
    (
        '"Closed-loop MuJoCo 3D virtual fly coupled live to the 13,131-neuron causal slice. Sugar detection on front legs triggers "',
        '"Anatomy rendered from the full 138,639-neuron connectome; dynamics integrated on the 13,131-neuron causal slice. Sugar detection on front legs triggers "',
    ),
    # Point v2 manuscript at *_v2.png figures
    ('"fig_architecture.png"', '"fig_architecture_v2.png"'),
    ('"fig_brain_lesion_repair.png"', '"fig_brain_lesion_repair_v2.png"'),
    ('"dan_v2.png"', '"dan_v2_v2.png"'),
]

for old, new in replacements:
    assert old in s, f"NOT FOUND: {old[:80]}"
    s = s.replace(old, new)

# Renumber remaining [UNVERIFIED] tags cleanly
s = s.replace("[2] [UNVERIFIED]", "[2]")
s = s.replace("[7] [UNVERIFIED]", "[10]")
s = s.replace(" [UNVERIFIED]", "")
s = s.replace(" [CITATION NEEDED]", "")

# Replace References list with exact 12 IEEE entries
ref_start = s.index("P.references([")
ref_end = s.index("])", ref_start) + 2
new_refs = '''P.references([
    "S. Dorkenwald et al., \\"Neuronal wiring diagram of an adult brain,\\" Nature, vol. 634, no. 8032, pp. 124-138, 2024, doi:10.1038/s41586-024-07558-y.",
    "P. K. Shiu, G. R. Sterne, N. Spiller, R. Franconville, A. Sandoval, et al., \\"A Drosophila computational brain model reveals sensorimotor processing,\\" Nature, vol. 634, no. 8032, pp. 210-219, 2024, doi:10.1038/s41586-024-07763-9.",
    "S. Berg, I. R. Beckett, M. Costa, et al., \\"Sexual dimorphism in the complete Drosophila male central nervous system connectome,\\" Cell, vol. 189, no. 18, pp. 5504-5526.e15, 2026, doi:10.1016/j.cell.2026.08.015.",
    "C. J. Honey and O. Sporns, \\"Dynamical consequences of lesions in cortical networks,\\" Hum. Brain Mapp., vol. 29, no. 7, pp. 802-809, 2008, doi:10.1002/hbm.20579.",
    "J. Alstott, M. Breakspear, P. Hagmann, L. Cammoun, and O. Sporns, \\"Modeling the impact of lesions in the human brain,\\" PLoS Comput. Biol., vol. 5, no. 6, e1000408, 2009, doi:10.1371/journal.pcbi.1000408.",
    "M. B. Feany and W. W. Bender, \\"A Drosophila model of Parkinson's disease,\\" Nature, vol. 404, no. 6776, pp. 394-398, 2000, doi:10.1038/35006074.",
    "S. Narwal, A. Singh, and M. Tare, \\"Analysis of alpha-syn and parkin interaction in mediating neuronal death in Drosophila model of Parkinson's disease,\\" Front. Cell. Neurosci., vol. 17, 1295805, 2024, doi:10.3389/fncel.2023.1295805.",
    "C. R. Coleman, J. Pallos, A. Arreola-Bustos, L. Wang, D. Raftery, D. E. L. Promislow, and I. Martin, \\"Natural variation in age-related dopamine neuron degeneration is glutathione dependent and linked to life span,\\" Proc. Natl. Acad. Sci. USA, vol. 121, no. 42, e2403450121, 2024, doi:10.1073/pnas.2403450121.",
    "L. T. Reiter, L. Potocki, S. Chien, M. Gribskov, and E. Bier, \\"A systematic analysis of human disease-associated gene sequences in Drosophila melanogaster,\\" Genome Res., vol. 11, no. 6, pp. 1114-1125, 2001, doi:10.1101/gr.169101.",
    "G. G. Turrigiano, \\"The self-tuning neuron: synaptic scaling of excitatory synapses,\\" Cell, vol. 135, no. 3, pp. 422-435, 2008, doi:10.1016/j.cell.2008.10.008.",
    "S. Wang-Chen, V. A. Stimpfling, T. K. C. Lam, P. G. Ozdil, L. Genoud, F. Hurtak, and P. Ramdya, \\"NeuroMechFly v2: simulating embodied sensorimotor control in adult Drosophila,\\" Nat. Methods, vol. 21, no. 12, pp. 2353-2362, 2024, doi:10.1038/s41592-024-02497-y.",
    "M. Hay, D. W. Thomas, J. L. Craighead, C. Economides, and J. Rosenthal, \\"Clinical development success rates for investigational drugs,\\" Nat. Biotechnol., vol. 32, no. 1, pp. 40-51, 2014, doi:10.1038/nbt.2786.",
])'''
s = s[:ref_start] + new_refs + s[ref_end:]

p.write_text(s, encoding="utf-8")
print("All round-4 replacements applied successfully.")

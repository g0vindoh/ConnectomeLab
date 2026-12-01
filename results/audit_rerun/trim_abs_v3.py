from pathlib import Path

p = Path("research/paper/build_clinical_ieee_v3.py")
s = p.read_text(encoding="utf-8")

abs_start = s.index('    "**Abstract:')
abs_end = s.index('    size=9, bold=False, indent=False, after=4,')
new_abs = (
    '    "**Abstract:** Focal stroke and neurodegeneration remain difficult to dissect at single-synapse resolution. "\n'
    '    "Using a sparse-matrix leaky integrate-and-fire (LIF) solver on the adult *Drosophila* connectome coupled to a 3D MuJoCo body, "\n'
    '    "we demonstrate that hub lesions cripple feeding motor neuron MN9 while random cuts spare it: 2.0% hub ablation dropped MN9 from 92.0 ± 8.1 Hz "\n'
    '    "to 27.3 ± 6.8 Hz (n=5; 31.5 ± 3.2 Hz, n=20), whereas 2.0% random lesions preserved 100.0 ± 9.4 Hz (n=5) and distant lesions left MN9 at 92.0 Hz. "\n'
    '    "Focal 3-hub ablation reduced MN9 from 103.3 Hz (n=8) to 3.3 Hz (seed 100). On stroke, constrained Defender++ "\n'
    '    "(≤12 neurons, 1.30× ceiling) outperforms matched random repair (80.2 ± 8.3 vs 66.2 Hz at 1%, n=20; 80.0 Hz with four detours, seed 100), "\n'
    '    "up to a hard 5% hub-loss boundary (0.0 Hz). The 13,131-neuron causal slice reproduces 136,708-neuron MN9 firing (74.4 Hz, ρ=0.996) "\n'
    '    "at 0.674 ± 0.024 s/trial (100 Hz; 1.267 ± 0.034 s at 150 Hz) and matches Brian2 (ρ=0.9464, p=3.89e-189; MN9 76.0 ± 4.4 vs 60 Hz; 82% full / 86% downstream top-50 overlap). "\n'
    '    "Across 353 dopaminergic neurons (DANs), 10% PPL1 loss reduced top-50 downstream DAN targets by 27.8% (67.1% at 50%), whereas 353 non-DAN bystanders "\n'
    '    "shifted output by +6.1% (63.67 to 67.52 Hz); on DAN loss, random search matched Defender (54.0 vs 52.6 Hz at 20%, n=20). "\n'
    '    "Scrambled wiring abolishes feeding (0.0 Hz, n=10), defeats stroke repair (0.5–0.8 Hz), and drives 20% DAN-loss repair to 145.5 Hz.",\n'
)
s = s[:abs_start] + new_abs + s[abs_end:]
p.write_text(s, encoding="utf-8")
print("Trimmed abstract in", p)

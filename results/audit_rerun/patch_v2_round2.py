from pathlib import Path

p = Path("research/paper/build_clinical_ieee_v2.py")
s = p.read_text(encoding="utf-8")

replacements = [
    # 1. Conclusion: 20% DAN loss
    (
        "that 20% dopaminergic loss recovers 100% with 1 potentiated synapse (52.6 to 52.7 Hz),",
        "that at 20% dopaminergic loss, a 1-synapse repair produced a negligible gain (52.6 to 52.7 Hz against a measured 63.67 Hz healthy baseline), and Random Search matched or exceeded it (54.0 Hz),",
    ),
    # 2. Conclusion: 4x faster -> measured comparison
    (
        "hub \"\n    \"lesions cripple behavior 4x faster than random cuts,",
        "2% hub cuts gave MN9 27.3 Hz (5-seed) versus 100.0 Hz under equal random cuts,",
    ),
    # 3. Abstract: 1-synapse repair + Random Search vs Defender++
    (
        "At 20% dopaminergic loss, Defender++ potentiated 1 synapse (52.6 to 52.7 Hz) inside a strict \"\n"
        '    "1.30x seizure safety limit.',
        "At 20% dopaminergic loss, Defender++ applied a minimal 1-synapse repair (52.6 to 52.7 Hz) inside a strict \"\n"
        '    "1.30x seizure safety limit. Random Search matched or exceeded Defender++ on this dopaminergic repair (54.0 vs 52.6 Hz at 20% loss), whereas Defender++ clearly outperformed it on stroke (80.2 vs 66.2 Hz).',
    ),
    # 4. Abstract: scrambled-connectome controls
    (
        'Applying identical repairs to degree-preserving scrambled matrices yielded 0.0 Hz for stroke "\n'
        '    "or uncalibrated 145.5 Hz runaway under dopamine loss.',
        'In scrambled-connectome controls, degree-preserving randomization yielded 0.0 Hz for stroke "\n'
        '    "and 145.5 Hz under dopamine loss.',
    ),
    # 5. Parkinsonian -> Parkinson's-inspired everywhere
    ("Parkinsonian", "Parkinson's-inspired"),
    # 6. Line ~372: soften preclinical filter
    (
        "a rapid 0.674 s (100 Hz) preclinical filter to reject excitotoxic protocols before animal experiments.",
        "may offer a rapid first-pass filter (0.674 s at 100 Hz), which would need experimental validation.",
    ),
]

for old, new in replacements:
    assert old in s, f"NOT FOUND: {old[:80]}"
    s = s.replace(old, new)

p.write_text(s, encoding="utf-8")
print("All round-2 replacements applied successfully.")

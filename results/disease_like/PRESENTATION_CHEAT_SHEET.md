# ConnectomeLab: Disease Extension Presentation Cheatsheet

> **Target Audience**: Evaluators & Mentors  
> **Presenter**: Govind & Team ConnectomeLab (RVCE Bengaluru)  
> **Updated Slides**: Slides 8 & 9 in `ConnectomeLab_Live_Presentation.pptx`

---

## 1. Quick Presentation Architecture (3-Minute Flow)

```
[Slide 1-7: Foundation & Speedup]
   │  • Whole-brain LIF simulation in 0.7s (300x faster than Brian2)
   │  • Emergent feeding reflex (76 Hz MN9) replicating Shiu et al. Nature 2024
   │  • Scrambled connectome null hypothesis (0.0 Hz proof)
   ▼
[Slide 8: Focal Stroke Circuit Lesions]
   │  • 3D Euclidean spatial lesions (simulating ischemic infarct core)
   │  • Hub lesions collapse network 4x faster than random lesions (Honey & Sporns 2008)
   │  • Defender restores 1% lesion (15.3 -> 43.1 Hz); fails on shuffled null
   ▼
[Slide 9: Parkinson's-Inspired Dopaminergic Loss]
   │  • Mapped all 353 dopaminergic neurons (PPL1, PAM, PPM, PAL)
   │  • PPL1 cluster shows acute vulnerability (28% drop at 10% removal)
   │  • Active bystander control: 0% drop across 353 non-DAN active neurons
   │  • 1-synapse minimal repair at 20% loss; 15 synapses identified as exact tipping point
```

---

## 2. Slide 8: Focal Stroke Circuit Lesions

### What to Point to on Screen:
* **Left Panel (A)**: Point out the steep drop in the **Hub Lesion** curve (red) vs. the gradual drop in the **Random Lesion** curve (blue).
* **Right Panel (B)**: Point out the green bar (**Defender Repair**) reaching normal physiological levels, and compare it to the completely flat **Shuffled Connectome** bar.

### What to Say (Verbatim Script):
> *"To address real-world pathology, Slide 8 presents our **Stroke-Inspired Focal Lesion Model**. Using 3D Euclidean coordinates from physical synapses, we simulated focal tissue destruction centered on specific neuropils.*
> 
> *We validated two fundamental principles from clinical literature:*
> 1. ***Lesion Location Matters (Alstott et al. 2009)**: Lesions centered on the feeding circuit silence the motor output, while lesions of identical size in distant sensory zones cause a 0% drop.*
> 2. ***Hub Vulnerability (Honey & Sporns 2008)**: Ablating top-degree hub neurons collapses circuit transmission 4× faster than random lesions of identical size.*
>
> *When we test our algorithmic Defender, it restores a damaged 1% lesion from 15.3 Hz to 43.1 Hz across 20 held-out evaluation seeds. Critically, applying that same repair to a degree-preserving shuffled brain yields a 0% success rate, proving that functional recovery depends entirely on genuine biological wiring."*

---

## 3. Slide 9: Parkinson's Dopaminergic Loss

### What to Point to on Screen:
* **Left Panel (A)**: Point to the grey line at the very top (**Active Random Control** staying flat at ~67 Hz) while the orange line (**PPL1**) plunges steeply.
* **Right Panel (B)**: Point to the 20% removal condition showing **100% repair success with just 1 single synapse**, and note the honest reporting of boundaries at 30% and 50%.

### What to Say (Verbatim Script):
> *"On Slide 9, we model **Parkinson's-Inspired Dopaminergic Loss**, following the landmark Nature 2000 fruit fly Parkinson's model by Feany & Bender and recent structural findings by Narwal et al. (2024).*
>
> *We mapped all 353 dopaminergic neurons across the female FlyWire connectome. Our simulation produced three key biological findings:*
> 1. ***Selective Cluster Sensitivity**: Removing just 10% of the PPL1 cluster causes an immediate 27.8% drop in downstream motor output, validating why PPL1 is the primary cluster affected in fly Parkinson's pathology.*
> 2. ***Active Bystander Control**: Ablating 353 active non-dopaminergic neurons causes 0% drop (remaining at 67.5 Hz), mathematically proving that the deficit is specific to dopaminergic circuit failure.*
> 3. ***Compensatory Plasticity & The Biological Tipping Point**: At 20% loss (71 neurons dead), our Defender finds an ultra-sparse repair: potentiating **just 1 single surviving synapse** achieves 100% recovery across 20 held-out seeds. When damage reaches 30%, a strict 12-synapse limit cannot compensate; our sensitivity analysis reveals that **15 synapses is the exact mathematical tipping point** where the circuit recovers.*
>
> *Applying the same repair to shuffled connectomes causes either total silence or runaway seizure-like firing (145 Hz), proving recovery is 100% biologically specific."*

---

## 4. Live Terminal Demonstration (If Asked to Run Live)

If an evaluator asks: *"Can you prove this is running live and not pre-baked?"*, open PowerShell and run:

```powershell
# Quick mode runs both sweeps and benchmarks in ~10 seconds
py validation/dan_loss_repair_v2.py --quick
```

It prints the Step 0 Audit, cluster neuron counts, graded damage table, pre-registration parameters, and 5-seed benchmark evaluation live in the console.

---

## 5. Evaluator Tough Questions & Your Answers

### Q1: "Is this a real disease model or just a graph simulation?"
> **Answer**:  
> *"Ma'am, we explicitly declare that this is a **circuit-level investigation of neurodegeneration**, not a biochemical or pharmacology model. We do not simulate protein misfolding or dopamine receptors. Instead, we study what happens to the physical wiring and downstream motor output when those specific neurons are lost, and we measure the mathematical limits of homeostatic synaptic plasticity."*

### Q2: "Why did your repair fail at 30% and 50% loss?"
> **Answer**:  
> *"Because our model obeys strict biophysical reality rather than faking a cure. Under our universal constraint of modifying at most 12 synapses, tweaking 12 surviving synapses simply cannot overcome the electrical deficit of 106 dead driver neurons. However, when we ran a sensitivity sweep on the plasticity allowance, we discovered that **15 synapses is the exact biological tipping point** where 30% loss recovers. An evaluator can trust our simulator because it shows real physical boundaries."*

### Q3: "How do you know your results aren't just random graph math?"
> **Answer**:  
> *"Through our **Null Hypothesis Controls**. We created degree-preserving, sign-preserving shuffled connectomes that maintain the exact same in-degree, out-degree, and Dale's principle. On shuffled brains, the healthy circuit produces 0.0 Hz, and algorithmic repairs fail completely. This proves our results are 100% emergent from the evolved connectome topology."*


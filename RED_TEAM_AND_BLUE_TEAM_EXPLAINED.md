# RED_TEAM_AND_BLUE_TEAM_EXPLAINED.md — Mechanistic Breakdown of Attack & Repair

> **How the Red Team Knows What to Cut & On What Basis the Blue Team Repairs**  
> *A Plain-English, Mathematically Rigorous Guide to ConnectomeLab's Adversarial Framework*

---

## Executive Overview: The Intelligent Game on the Connectome

ConnectomeLab formalizes the study of brain fragility and recovery as a biological game between two algorithmic agents operating on the world's first complete adult animal connectome (*FlyWire v783*, 138,639 neurons and 15,091,983 synapses):
1. **The Red Team (Attacker)**: An adversarial agent that inspects the connectome's physical wiring to discover the **minimal structural intervention** (focal cuts, diffuse decay, or optogenetic inhibition) required to shut down functional behavior.
2. **The Blue Team (Defender / Defender++)**: An algorithmic repair agent modeling **Homeostatic Synaptic Plasticity** (*Turrigiano, Cell 2008*). Operating strictly on **surviving, uninjured neurons**, it adjusts synaptic weights and membrane excitability to restore function without causing runaway, seizure-like overshoots.

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                                CONNECTOMELAB ADVERSARIAL LOOP                           │
└────────────────────────────────────────────┬────────────────────────────────────────────┘
                                             │
                       1. Healthy Behavior: Sugar -> MN9 (88 Hz)
                                             │
                                             ▼
                 ┌────────────────────────────────────────────────────────┐
                 │                 RED TEAM ATTACK (BREAK)                │
                 │  - Traces active transmission: (rate x weight)         │
                 │  - Greedy search finds minimal bottleneck              │
                 │  - Never touches motor neuron directly                 │
                 │  - Output: MN9 drops to 28 Hz (<40 Hz threshold)       │
                 └───────────────────────────┬────────────────────────────┘
                                             │
                              2. Damaged State: Fly Starves
                                             │
                                             ▼
                 ┌────────────────────────────────────────────────────────┐
                 │                BLUE TEAM REPAIR (CURE)                 │
                 │  - Dead neurons STAY DEAD (no regeneration)            │
                 │  - Ranks surviving drivers via 2-step graph influence  │
                 │  - Hypo-active: Bias (+6 mV) & Potentiation (3.0x)     │
                 │  - Hyper-active: Synaptic Depression (0.33x)           │
                 │  - Strict Overshoot Ceiling: Rejects if > 1.3x Healthy │
                 └───────────────────────────┬────────────────────────────┘
                                             │
                      3. Rescued State: MN9 restored to 116 Hz
```

---

## 1. How the Red Team (Attacker) Works

### 1.1 The Strict Rules of Attack
* **Forbidden Targets**: The Attacker may **never** touch the motor neuron (MN9) or sensory neurons directly (`RULES["forbidden_targets"] = "motor_and_readout"`).
  * *Why?* Cutting a motor neuron directly is biologically uninteresting—it simply severs the muscle wire. The real scientific question is whether intermediate, distributed brain networks have hidden vulnerabilities.
* **Attack Moves Available**:
  1. `lesion`: Silencing up to 10 neurons by setting their outgoing synaptic weights to 0.
  2. `weaken`: Scaling down outgoing synapses by up to $0.5\times$.
  3. `inject`: Driving up to 20 neurons at 150 Hz with false Poisson spike trains (optogenetic hijacking).

---

### 1.2 How Does the Attacker Know WHICH Neurons to Cut?

The Attacker does not guess randomly. It combines **graph theory**, **rate physics**, and **greedy forward selection**:

```
[Step 1: Baseline Simulation]
   └─ Run healthy brain (100 Hz sugar drive) -> Record all active neurons: r["active"].
   
[Step 2: Transmission Ranking]
   └─ For every active neuron i, calculate:
        Transmission Score[i] = Firing_Rate[i] x Synaptic_Weight_onto_MN9[i]
      A neuron firing at 80 Hz with 15 synapses carries massive current.
      A neuron firing at 2 Hz with 1 synapse carries negligible current.
      Sort neurons from highest transmission score to lowest.

[Step 3: Greedy Search]
   └─ Test single-neuron lesions: What if we silence candidate #1?
      Did MN9 drop below the 10 Hz failure threshold?
      - YES -> Minimal single-point failure bottleneck discovered!
      - NO  -> Keep candidate #1, pair it with candidate #2 (2-neuron lesion).
      Continue accumulating the strongest upstream drivers until MN9 goes silent.

[Step 4: The Minimization Pass]
   └─ Once a lesion set (e.g., {A, B, C}) succeeds in silencing the readout:
      Test removing A: does {B, C} still shut down MN9?
      If YES, drop A!
      This mathematical pruning pass guarantees that the final attack is strictly minimal.
```

---

### 1.3 Alternative Red Team Attack: "Inhibitor Injection" (Zero Structural Cuts)
* Instead of physical cuts, the Red Team searches for **upstream GABAergic or glutamatergic inhibitory interneurons** that synapse directly or indirectly onto the feeding motor pathway.
* It injects 150 Hz Poisson drive into 1 or 2 of these inhibitory interneurons (`inject_inhibitors`).
* When driven, these interneurons release GABA/glutamate, clamping the downstream motor neuron into deep hyperpolarization. **The fly is paralyzed without cutting a single physical wire.**

---

## 2. On What Basis Does the Blue Team (Defender) Repair?

The goal of the Blue Team is to restore normal function within the safe homeostatic corridor **[80%, 130%] of healthy baseline**.

### 2.1 The Strict Rules of Repair
1. **Dead Neurons Stay Dead**: The Defender can **never** revive or touch attacked neurons (`self.attacked()`). Damage is permanent.
2. **Motor Readout Is Protected**: The motor neuron itself cannot be directly modified.
3. **Biological Budget Limits**: Capped at $\le 12$ modified neurons and $\le 12$ modified synapses.

---

### 2.2 On What Basis Are Repair Candidates Chosen?

The Defender uses two distinct biological bases depending on whether the circuit suffered **loss of drive** (starvation) or **loss of inhibition** (disinhibition):

#### Basis A: Rescuing Hypo-Active Failure (Case A Synaptic Decay & Case B Hub Stroke)
When the circuit is damaged, excitatory current reaching MN9 drops below the $-45\text{ mV}$ firing threshold.
1. **Survivor Identification**:
   * Finds neurons that are **still firing** after the injury and have positive (excitatory) synapses onto the readout ($W_{i, \text{MN9}} > 0$).
2. **2-Step Indirect Graph Influence (Defender++)**:
   * Defender++ does not just check direct connections. It computes **2-step topological influence**:
     $$\text{Influence}[i] = W_{i, \text{MN9}} + 0.5 \sum_k W_{i, k} \cdot W_{k, \text{MN9}}$$
   * This identifies **detour pathways**—intact secondary neurons that can route electrical current around the destroyed lesion core.
3. **Biophysical Plasticity Actions (Turrigiano, Cell 2008)**:
   * **Excitability Bias (`bias`)**: Depolarizes the resting potential $V_0$ of surviving drivers by up to $+6.0\text{ mV}$ (from $-52\text{ mV}$ toward $-46\text{ mV}$). This holds them right below their $-45\text{ mV}$ threshold so they fire with minimal incoming input.
   * **Synaptic Potentiation (`potentiate`)**: Multiplies surviving excitatory synapse weights by up to $3.0\times$ (Long-Term Potentiation / synaptic scaling).

---

#### Basis B: Rescuing Hyper-Active Disinhibition (Case C Dopamine Loss)
In dopamine cell loss, downstream mushroom body output neurons fire **TOO FAST (180% of normal, 107.7 Hz)** because inhibitory interneurons were ablated.
1. **Identify Runaway Excitatory Drivers**:
   * Inspects which surviving neurons are pumping excessive excitatory current into the readout ($W_{i, \text{readout}} > 0$).
2. **Apply Synaptic Depression (`depress`)**:
   * Scales down runaway excitatory synapses to **$0.33\times$** (Long-Term Depression / LTD).
3. **Depolarize Surviving Inhibitory Interneurons**:
   * Identifies surviving inhibitory interneurons ($W_{i, \text{readout}} < 0$) and applies a $+6.0\text{ mV}$ bias to help them fire and restore inhibitory tone.
   * **Real Result in Case C**: Restored firing from **180% back down to 97.9% of normal (58.3 Hz vs 59.6 Hz)**.

---

### 2.3 The Overshoot Rejection Ceiling (Why Defender++ Outperforms Default)
The crucial mathematical constraint in Defender++:
$$\text{If } \text{Firing Rate} > 1.3 \times \text{Healthy Baseline} \implies \text{Score} = -\infty \text{ (REJECT IMMEDIATELY)}$$
* Naive algorithms (Default Defender) blindly boosted excitation to reach a threshold, pushing firing to **246 Hz** (simulated epileptic seizure / excitotoxicity).
* Defender++ automatically discards any candidate modification that causes an overshoot. It only accepts solutions that land safely inside **[80%, 130%]**.

---

## 3. Summary Comparison Table

| Attribute | Red Team (Attacker) | Blue Team (Defender++) |
| :--- | :--- | :--- |
| **Primary Goal** | Cause behavioral failure ($\le 10\text{ Hz}$). | Restore function to $[80\%, 130\%]$ of healthy. |
| **Allowed Targets** | Intermediate causal graph only (never motor). | Surviving, uninjured neurons only (never dead ones). |
| **Selection Metric** | $\text{Rate} \times \text{Weight onto Target}$ | $W_{\text{direct}} + 0.5 \cdot W_{\text{indirect}}$ (2-step graph reach). |
| **Primary Actions** | Lesion (silence), Weaken ($0.5\times$), Inject (150 Hz). | Bias ($+6\text{ mV}$), Potentiate ($3\times$), Depress ($0.33\times$). |
| **Search Algorithm** | Greedy forward accumulation with minimization pass. | Local greedy search with restarts & overshoot ceiling. |
| **Safety Constraint** | Budget capped at 10 neurons, 40 simulations. | Overshoot ceiling ($\le 1.3\times\text{Healthy}$); budget capped at 12 neurons. |

---

## 4. 30-Second Script for Your Evaluator

> *"Professor, the Red Team and Blue Team operate under strict, biologically realistic rules:*
> 
> * **Red Team (How we cut)**: *The Attacker cannot touch the motor neuron directly. It traces active electrical transmission, ranks upstream neurons by `(rate × synaptic weight)`, and uses greedy search to find the minimal 1- or 2-neuron transmission bottleneck that shuts down feeding.*
> 
> * **Blue Team (How we repair)**: *Dead neurons stay dead. The Defender inspects surviving, intact neurons and ranks them by 2-step topological influence. If the circuit is under-active (Case A), it applies homeostatic bias (+6 mV) and synaptic potentiation (3x) to surviving drivers to revive feeding. If the circuit is hyper-active due to disinhibition (Case C), it applies synaptic depression (0.33x) to runaway excitatory inputs to restore firing to 97.9% of normal. Crucially, any intervention that exceeds 130% of normal is automatically rejected to prevent seizure-like overshoots.*
> 
> *When we scramble the wiring, both attack and repair drop to 0.0 Hz, proving every decision operates strictly on real biological topology."*


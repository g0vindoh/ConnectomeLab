# Part B — Simulating a brain

## Lesson 5 · The leaky integrate-and-fire (LIF) neuron

### Technical version
To simulate a brain we replace each real neuron with a simple mathematical model. We use the **leaky integrate-and-fire (LIF)** model of Shiu et al. (2024), unchanged. Each neuron *i* has a membrane voltage *v_i* and a synaptic input *g_i*. Every time step (0.1 ms):

1. **Leak + integrate:** the voltage moves towards rest and adds the synaptic input:
   v ← v + (Δt / τ_m) · (V_rest − v + g)   with τ_m = 20 ms (membrane time constant), V_rest = −52 mV.
2. **Synaptic decay:** the synaptic input fades away: g ← g · e^(−Δt/τ_s), with τ_s = 5 ms.
3. **Fire:** if v > V_threshold (−45 mV), the neuron spikes: its voltage is reset to −52 mV, it is refractory for 2.2 ms, and after a 1.8 ms delay every neuron it connects to receives W_ij × 0.275 mV added to its g.

The parameters, which come from fly physiology and were *not* fitted to any behaviour:

| Parameter | Value | Meaning |
|---|---|---|
| Resting / reset potential | −52 mV | where the voltage sits and returns to |
| Threshold | −45 mV | voltage at which a spike is fired |
| Membrane time constant τ_m | 20 ms | how fast the voltage leaks back to rest |
| Synaptic time constant τ_s | 5 ms | how fast synaptic input fades |
| Refractory period | 2.2 ms | dead time after a spike |
| Synaptic delay | 1.8 ms | travel time from spike to effect |
| Weight per synapse | 0.275 mV | voltage change per synapse per spike |
| Time step Δt | 0.1 ms | simulation resolution |
| Simulation length | 300 ms | one "trial" |

**Why this model is trusted.** Shiu et al. (2024, Nature) built exactly this model from the FlyWire connectome with no fitted parameters and showed that it predicts which neurons drive feeding and grooming — and several predictions were then confirmed in real flies. That published validation is why we use their model unchanged rather than inventing our own.

**What it leaves out.** Real neurons have complex shapes, many kinds of ion channels, electrical synapses (*gap junctions*), slow chemical signals (*neuromodulators* such as dopamine or octopamine), and synapses that change with experience (*plasticity*). The LIF model has none of these. It is a deliberate simplification: it captures the effect of the wiring, and nothing else.

> Every neuron becomes a leaky bucket that follows three rules: water drains slowly, cups poured in from other buckets fade quickly, and when the level hits the line the bucket tips and pours a fixed cup (0.275 mV × number of synapses) into each bucket it connects to, 1.8 ms later.

! If a reviewer says "your model is too simple", the honest answer is: yes, it is simple on purpose; it is the same published model that already made confirmed predictions (Shiu 2024); and our results are about what the *wiring* implies. We list the missing biology as a limitation.

### Self-check
1. Describe the three steps of one LIF time step.
2. Which parameter controls how fast the voltage leaks back to rest?
3. Name two things real neurons have that this model leaves out.

## Lesson 6 · From one neuron to a whole brain

### Technical version
In the whole-brain model, every neuron in the connectome is one LIF unit, and every connection in W delivers its synapse count × 0.275 mV. To **stimulate** a sensory input (e.g. "the fly sees a looming object"), we drive the input neurons with random spikes at **150 Hz** (a *Poisson* input, explained in Lesson 7). We then simulate 300 ms and count the spikes of the **output** neuron(s) — the readout.

**The sub-network shortcut.** Simulating all ~140,000 neurons for every test is slow. Most neurons are far from the pathway and never fire. So for speed each simulation uses only the neurons reachable from the stimulated neurons within **3 synaptic steps** over connections of **at least 5 synapses**, plus the output and any manipulated neurons. This is an approximation, so we *tested* it: control A re-ran every result on the whole brain (every reachable neuron, any synapse count). 95 % of attacks and 98 % of repairs gave the same answer (Lesson 14).

**Interventions** — the ways we can manipulate the model, all implemented in `brain.run()`:

| Intervention | What it does in the model | Real-world equivalent |
|---|---|---|
| **lesion** | removes all outgoing synapses of a neuron | silencing a neuron (e.g. with a toxin or Kir channel) |
| **weaken** | scales its outgoing synapses down (to ≥ 50 %) | partial damage |
| **inject** | adds extra 150 Hz random input to a neuron | optogenetic activation |
| **bias** | raises its resting potential (≤ 6 mV, kept below threshold) | making a neuron more excitable |
| **potentiate** | multiplies one specific synapse (≤ 3×) | strengthening a connection (plasticity) |

The attacker (red team) may use lesion, weaken and inject; the defender (blue team) uses bias and potentiate, plus switching off its "listening" to hijacked inputs.

> The whole brain becomes a huge network of buckets with pipes between them. We pour water into the "eye" buckets and watch whether the "escape command" bucket tips fast enough. To save time we only simulate the neighbourhood of the pipes that matter — and we checked that the rest of the city doesn't change the answer.

### Self-check
1. How do we "show" the fly a stimulus in the model?
2. What is the 3-step sub-network, and how did we check it was safe to use?
3. Which interventions can the attacker use, and which can the defender use?

## Lesson 7 · Randomness, seeds and why we verify on unseen seeds

### Technical version
The stimulus is **Poisson input**: at every 0.1 ms step, each stimulated neuron receives an input "kick" with probability 150 Hz × 0.1 ms = 1.5 %. The exact timing is random, so two runs of the same experiment give slightly different firing rates — like two real trials with a real fly.

To make every run **exactly reproducible**, the random number generator is started from a fixed number, the **seed**. Seed 1 always gives the same random sequence; seed 2 a different one; and so on. Same seed + same model + same intervention ⇒ identical result, bit for bit.

We use seeds in three separate roles:

| Seeds | Used for | Analogy |
|---|---|---|
| 1–3 | quick screening of candidate attacks/repairs | practice questions |
| 1–8 | a candidate is only *accepted* if it works on all 8 | mock exam |
| **11–25** | **independent verification**: never seen during the search | the real exam |

Every final attack and repair was re-tested on the 15 unseen seeds and graded:

- **SOLID** — works on 15/15 seeds.
- **MARGINAL** — works on 12–14 seeds.
- **FAIL** — works on fewer than 12 seeds.

All grades are reported; nothing was thrown away.

> If you tune a recipe until it tastes perfect to *you*, you might just have tuned it to your own taste. The honest test is to give it to 15 strangers who never tasted it before. Seeds 11–25 are those strangers.

! This is the same idea as a **train/test split** in machine learning. A result that only works on the seeds used to find it is *overfitted*. Verifying on unseen seeds protects us from that.

### Self-check
1. What is a random seed, and why does it make a simulation reproducible?
2. Why do we search on seeds 1–8 but verify on seeds 11–25?
3. What do SOLID, MARGINAL and FAIL mean?

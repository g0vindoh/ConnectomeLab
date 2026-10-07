# Part C — Our method: red team vs blue team

## Lesson 8 · Pathways: what "a behaviour works" means in the model

### Technical version
A **pathway** is an input → output link: a set of input neurons (e.g. the left-eye LC10d visual projection neurons) and an output (e.g. the left DNa02 descending neuron). A pathway **works** if it passes the **two-condition test** on every seed:

- **With the input driven:** output ≥ **40 Hz** (the behaviour is ON).
- **Without the input:** output ≤ **10 Hz** (nothing fires on its own).

In the screen, a pathway had to pass on **8 out of 8** seeds to be included.

An honest detail you must know: in this model **nothing fires without input** (there is no spontaneous activity), so the "without" half of the test was always met (0 Hz in every run). Inclusion therefore really rested on the "with input" half. The paper states this openly.

**Goal of an attack ("block"):** make the output fall to **≤ 10 Hz** *while the input is still driven* — the fly sees the threat but the escape command never fires.

> A pathway is a doorbell circuit: pressing the button (input) must ring the bell (output ≥ 40 Hz), and the bell must stay silent when nobody presses (≤ 10 Hz). An attack cuts or jams the wiring so that pressing the button no longer rings the bell.

### Self-check
1. State the two-condition test.
2. Why was the "without input" condition always met?
3. What does a successful "block" attack achieve?

## Lesson 9 · The red team (attacker)

### Technical version
The red team is an automated search for the **smallest** intervention that blocks a pathway. It may not touch the output neuron(s) or motor neurons. It runs **three strategies** and keeps the smallest successful attack:

1. **Greedy lesion.** Rank the output's *active excitatory inputs* by (firing rate × synapses onto the output). Silence them one by one, strongest first (up to 10), until the pathway is blocked. Then **minimise**: try removing each silenced neuron in turn; if the pathway stays blocked without it, drop it.
2. **Inject inhibitors.** Rank the output's *inhibitory inputs* by synapse count. Drive the top 1, 2, 3, 5, 8, 12, 16, 20 of them with extra 150 Hz input until the pathway is blocked; then minimise.
3. **Weaken only.** Like greedy lesion, but only scale the drivers' synapses down to 50 % instead of silencing them.

Rules that make it fair and cheap: each strategy has a **budget of 40 simulations**; candidates are screened on seeds 1–3 and **accepted only if they hold on seeds 1–8**. The **cost** (or size) of an attack is the number of distinct neurons touched.

! "No attack found" means **no attack within these limits** (10 lesions, 20 injections, 40 simulations) — not that the pathway is unbreakable.

Two later checks tested how good this search is:

- **B2 (minimality):** for all 17 attacks of size 2–3, we tried *every* single neuron and every pair from the red team's candidate pools. **No smaller attack existed in any of the 17.**
- **B1 (wiring-only baseline):** a simpler attacker that picks neurons only from the wiring (top synapse counts), without looking at simulated activity, found attacks of nearly the same size (red team smaller in 15 runs, baseline smaller in 6, tie in 66). So the weak spots are largely *visible in the wiring* — the simulation confirms them and sometimes finds smaller ones.

> The red team is a burglar trying to stop the doorbell with as few cuts as possible. It tries cutting the thickest wires first, or jamming the bell with "off" signals, and once it succeeds it tries undoing each cut to see which ones were really needed.

### Self-check
1. Describe the three attack strategies in one sentence each.
2. What does "minimise" mean and why is it done?
3. What did B1 and B2 tell us about the red team's search?

## Lesson 10 · The blue team (defender)

### Technical version
After a successful attack, the blue team searches for the **smallest repair** that brings the behaviour back **without undoing the attack** (the attacker's changes are permanent). The defender uses `restore`:

- Rank the **surviving drivers** of the output (excitatory inputs still firing after the attack) by rate × synapses.
- For k = 1, 2, 3, 4, 6, 8, 12 drivers, try four strengths: raise their resting potential (**bias**, up to 6 mV) and strengthen their synapses onto the output (**potentiate**, up to 3×). Optionally also "stop listening" to inputs the attacker hijacked (depress those synapses to 10 %).
- A repair is accepted if, on all 8 acceptance seeds, the output returns to **80–130 % of its healthy rate** with the input, and stays ≤ 10 Hz without it (otherwise it would be "cheating" by making the output fire all the time).
- The **cost** of the repair is the number of distinct neurons it touches.

Results you should know: repairs were found for 58 of 65 attacks; 56 of 58 were SOLID on unseen seeds; **none cheated**.

> The blue team is an electrician who can't undo the burglar's cuts, but can boost the remaining wires so the bell rings properly again — not too quietly (≥ 80 %) and not too loudly (≤ 130 %), and never by itself.

### Self-check
1. Why can't the defender simply undo the attack?
2. What are the two main repair moves?
3. What is "cheating" for a repair, and how is it prevented?

## Lesson 11 · Verification and why it makes the results trustworthy

### Technical version
Every final attack and every final repair is re-tested by an **independent referee** on seeds 11–25, which were never used in any search (Lesson 7), and graded SOLID / MARGINAL / FAIL. All grades are reported, including the weak ones (attacks: 41 SOLID, 19 MARGINAL, 5 FAIL out of 65).

Three further protections were used throughout the project:

- **Frozen code.** The attacker, defender, behaviour and simulator code (`agents.py`, `behaviours.py`, `brain.py`) was frozen for the whole study (fingerprint `878888a2`). A guard script checked 132 protected files before and after every research run and stopped any run if something had changed.
- **Parity checks.** Whenever new tooling reused old machinery (a parallel launcher, a new option), we re-ran finished jobs through it and required **identical** results.
- **Pre-registration.** Every hypothesis, threshold and analysis was written down and committed to git *before* the run it concerns (Lesson 21).

[[fig:fig1_framework.png|Figure 1 of the paper: the framework. Connectome → spiking model → behaviour tests → red team and blue team → independent referee on unseen seeds.]]

> Imagine a sports competition where the athletes train on practice tracks (seeds 1–8), but the medals are decided on a track nobody has seen (seeds 11–25), by a referee who doesn't know the athletes, under rules that were published before the season started (pre-registration), and nobody is allowed to change the equipment mid-season (frozen code).

### Self-check
1. What does the referee do, and which seeds does it use?
2. What is the "guard", and what does it protect?
3. Why is it important that weak grades (MARGINAL, FAIL) are reported, not discarded?

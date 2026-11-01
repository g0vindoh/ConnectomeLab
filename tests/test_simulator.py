"""
Sanity tests for NeuroRedTeam connectome simulator.

STEP 2 Requirements:
1. Toy 3-neuron network (A excites B, C inhibits B):
   Assert B's activity increases with A, decreases with C, and is zero with no input.
   Compute the expected behaviour by hand in comments.
2. Determinism:
   Assert that running with the same seed produces identical output.
3. Data integrity:
   Assert that neuron and synapse counts match the loaded dataset.
"""
import os
import sys
import numpy as np
import pytest
import scipy.sparse as sp

# Ensure neuroredteam modules can be imported
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NRT_DIR = os.path.join(ROOT, "neuroredteam")
if NRT_DIR not in sys.path:
    sys.path.insert(0, NRT_DIR)

from brain import Brain, W_SYN, DT, V0, V_RST, V_TH, T_MBR, TAU, T_RFC, T_DLY, R_POI, F_POI
from behaviours import Behaviour, SUGAR_IDS, MN9_ID


class ToyBrain:
    """
    A minimal 3-neuron network sharing the exact Brain.run and Brain.subnetwork logic.
    Neuron 0: A (Sensory / Excitatory input)
    Neuron 1: B (Readout neuron)
    Neuron 2: C (Inhibitory input)
    """
    def __init__(self, exc_synapses=70.0, inh_synapses=-70.0):
        self.sex = "toy"
        self.N = 3
        self.ids = np.array([101, 102, 103], dtype=np.int64)
        self.id2idx = {101: 0, 102: 1, 103: 2}
        self.types = None

        # Connectivity: A -> B (+exc_synapses), C -> B (inh_synapses < 0)
        row = np.array([0, 2], dtype=np.int64)
        col = np.array([1, 1], dtype=np.int64)
        data = np.array([exc_synapses, inh_synapses], dtype=np.float32)
        self.W = sp.csr_matrix((data, (row, col)), shape=(3, 3), dtype=np.float32)
        self._sub_cache = {}
        self._run_cache = {}

    subnetwork = Brain.subnetwork
    run = Brain.run
    idx = Brain.idx


def test_toy_3neuron_network():
    """
    1. Toy 3-neuron network (A excites B, C inhibits B):
       Assert B's activity increases with A, decreases with C, and is zero with no input.
       Compute the expected behaviour by hand in comments.

    =============================================================================
    HAND COMPUTATION OF EXPECTED DYNAMICS:
    =============================================================================
    Model equations (Leaky Integrate-and-Fire, Shiu et al. 2024 / brain.py):
      dv/dt = (V0 - v + gsyn) / T_MBR
      dgsyn/dt = -gsyn / TAU
      Spike triggered when: v > V_TH (-45.0 mV)
      Upon spike: v resets to V_RST (-52.0 mV), gsyn resets to 0, refractory timer = T_RFC (2.2 ms)
      Synaptic transmission: post-spike conductance increment arrives after T_DLY = 1.8 ms delay:
        gsyn += W[pre, post] * W_SYN (0.275 mV/synapse)
      Poisson input drive: R_POI = 150 Hz, spike amplitude w_poi = W_SYN * F_POI = 0.275 * 250 = 68.75 mV
      Simulation duration: t_ms = 300 ms, DT = 0.1 ms (3000 steps).

    --- Case 1: No Input (stimulate = []) ---
      - Initial conditions: v_B(0) = V0 = -52.0 mV, gsyn_B(0) = 0.
      - With stimulate=[], no Poisson spikes are injected into any neuron.
      - Delay queue remains empty -> arriving = empty on all 3000 steps.
      - dv_B/dt = (-52.0 - (-52.0) + 0) / 20.0 = 0.
      - v_B(t) remains strictly at -52.0 mV for all t in [0, 300] ms.
      - Because -52.0 mV < V_TH (-45.0 mV), B NEVER crosses threshold.
      - Hand-computed expected spikes for B = 0 -> firing rate = 0.0 Hz.

    --- Case 2: A Stimulated (stimulate = [A], neuron 0) ---
      - A receives Poisson drive at 150 Hz. Over 300 ms, expected A spikes ~ 150 * 0.3 = 45 spikes.
      - Each spike of A enters queue and arrives at B after T_DLY = 1.8 ms.
      - Synapse A -> B: W[0, 1] = +70 synapses.
      - Conductance boost per arrival: delta_g = 70 * 0.275 mV = +19.25 mV.
      - gsyn decays with time constant TAU = 5.0 ms. At 150 Hz input rate, mean steady-state
        synaptic conductance is:
          <gsyn> = rate * TAU * delta_g = 150 Hz * 0.005 s * 19.25 mV = 14.44 mV.
      - Mean membrane depolarization:
          <v_B> = V0 + <gsyn> = -52.0 mV + 14.44 mV = -37.56 mV.
      - Since -37.56 mV is substantially above threshold V_TH (-45.0 mV), v_B repeatedly
        reaches threshold, triggers spikes, resets to -52.0 mV, and enters 2.2 ms refractory.
      - Hand-computed expected behavior:
          B activity MUST increase from baseline (rate_B > 0.0 Hz, expected ~50-100 Hz).

    --- Case 3: A and C Stimulated (stimulate = [A, C], neurons 0 and 2) ---
      - Both A (excitatory) and C (inhibitory) are driven at 150 Hz (~45 Poisson spikes each).
      - Synapse C -> B: W[2, 1] = -70 synapses -> delta_g = -70 * 0.275 mV = -19.25 mV per spike.
      - Inhibitory spikes arrive from C and directly cancel excitatory conductance in gsyn_B:
          gsyn_B += (+19.25 mV from A spike) + (-19.25 mV from C spike).
      - Mean steady-state conductance becomes:
          <gsyn> = 14.44 mV (from A) - 14.44 mV (from C) = 0.0 mV.
      - The membrane potential v_B is pulled back toward resting potential V0 (-52.0 mV),
        preventing it from crossing threshold or severely cutting the spike count.
      - Hand-computed expected behavior:
          B activity MUST decrease compared to A alone (rate_B(A + C) < rate_B(A)).
    =============================================================================
    """
    toy = ToyBrain(exc_synapses=70.0, inh_synapses=-70.0)

    # 1. No input: B must be completely silent (0.0 Hz)
    out_none = toy.run(stimulate=[], record=[1], seed=42, t_ms=300)
    rate_none = out_none["rates"][1]
    assert rate_none == 0.0, f"Expected B to be silent with no input, got {rate_none} Hz"

    # 2. A excites B: B must become active (rate > 0)
    out_A = toy.run(stimulate=[0], record=[1], seed=42, t_ms=300)
    rate_A = out_A["rates"][1]
    assert rate_A > 0.0, f"Expected B's activity to increase with A, got {rate_A} Hz"

    # 3. C inhibits B: B's activity must decrease when C is co-activated
    out_AC = toy.run(stimulate=[0, 2], record=[1], seed=42, t_ms=300)
    rate_AC = out_AC["rates"][1]
    assert rate_AC < rate_A, (
        f"Expected B's activity to decrease with inhibitory C co-active. "
        f"Got rate(A)={rate_A} Hz vs rate(A+C)={rate_AC} Hz"
    )

    print(f"\n[Toy 3-Neuron Test Passed] None: {rate_none} Hz | A alone: {rate_A} Hz | A + C: {rate_AC} Hz")


def test_simulation_determinism():
    """
    2. Determinism:
       Assert that running the simulator with the exact same seed gives identical output,
       and running with different seeds produces stochastic variations.
    """
    brain = Brain(sex="female")
    b = Behaviour(brain, "eat")

    # Run 1 and Run 2 with identical seed (42)
    res1 = brain.run(stimulate=b.stim, record=b.readouts, seed=42, t_ms=300)
    # Clear cache to guarantee fresh re-computation rather than memoized dictionary lookup
    brain._run_cache.clear()
    res2 = brain.run(stimulate=b.stim, record=b.readouts, seed=42, t_ms=300)

    # Rates must match exactly
    for ro in b.readouts:
        assert res1["rates"][ro] == res2["rates"][ro], (
            f"Non-deterministic rate for readout {ro}: {res1['rates'][ro]} != {res2['rates'][ro]}"
        )

    # All active neuron firing rates must match exactly
    assert res1["active"] == res2["active"], "Active neuron rate dicts differ on same seed"
    assert res1["n_sub"] == res2["n_sub"], "Subnetwork size differs on same seed"

    # Run 3 with a different seed (43): Poisson realizations differ
    brain._run_cache.clear()
    res3 = brain.run(stimulate=b.stim, record=b.readouts, seed=43, t_ms=300)

    # At least some active neuron rates should differ due to independent Poisson spike trains
    active_rates1 = [res1["active"][k] for k in sorted(res1["active"])]
    active_rates3 = [res3["active"].get(k, 0.0) for k in sorted(res1["active"])]
    assert active_rates1 != active_rates3, "Different seeds produced identical spike trains (expected stochastic variation)"

    print(f"\n[Determinism Test Passed] Seed 42 MN9: {res1['rates'][b.readout]} Hz == {res2['rates'][b.readout]} Hz")


def test_dataset_integrity():
    """
    3. Data integrity:
       Assert neuron count and synapse count match the loaded dataset.
    """
    brain = Brain(sex="female")

    # FlyWire v783 completeness count: exactly 138,639 neurons
    expected_neurons = 138639
    assert brain.N == expected_neurons, f"Neuron count {brain.N} != expected {expected_neurons}"
    assert len(brain.ids) == expected_neurons, f"Length of brain.ids {len(brain.ids)} != {expected_neurons}"
    assert len(brain.id2idx) == expected_neurons, f"Length of brain.id2idx {len(brain.id2idx)} != {expected_neurons}"

    # Matrix dimensions
    assert brain.W.shape == (expected_neurons, expected_neurons), f"Matrix shape {brain.W.shape} unexpected"

    # Synapse count: FlyWire v783 connectivity parquet contains ~15.1 million non-zero edges
    assert brain.W.nnz > 15_000_000, f"Synapse count {brain.W.nnz} is lower than expected 15M+"

    # Critical sensory and motor neurons exist in mapping
    assert MN9_ID in brain.id2idx, f"Feeding motor neuron MN9 ({MN9_ID}) missing from id2idx"

    # Behaviour test harnesses instantiate and resolve indices properly
    b_eat = Behaviour(brain, "eat")
    # In FlyWire v783, 19 of the 21 literature sugar neurons exist
    assert len(b_eat.stim) >= 15, f"Sugar stimulus count unexpectedly low: {len(b_eat.stim)}"
    for idx in b_eat.stim:
        assert 0 <= idx < brain.N, f"Sugar stimulus index {idx} out of range [0, {brain.N})"
    assert b_eat.readout == brain.id2idx[MN9_ID], "b_eat.readout index does not match MN9_ID index"

    b_esc = Behaviour(brain, "escape")
    assert len(b_esc.stim) > 0, "Escape stimulus resolved to empty set"
    assert len(b_esc.readouts) > 0, "Escape readout resolved to empty set"

    b_ref = Behaviour(brain, "refuse_bitter")
    assert len(b_ref.stim) > len(b_eat.stim), "Refuse bitter stimulus should include sugar + bitter GRNs"
    assert b_ref.expected == "off", "refuse_bitter expected state should be 'off'"

    print(f"\n[Dataset Integrity Test Passed] {brain.N:,} neurons, {brain.W.nnz:,} synapses verified")

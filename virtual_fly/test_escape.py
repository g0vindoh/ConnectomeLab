"""Escape-circuit checks: does the model's escape behaviour (looming detectors LC4 + LPLC2 -> giant fibre DNp01) work
exactly as the demo claims? Female FlyWire brain, the unchanged simulator, the demo's own cached attack and repair.

  1  a looming object on the left eye drives the left giant fibre above its 80 Hz bar (seeds 1-3), and nothing fires
     without it (<= 10 Hz)
  2  the right eye drives the right giant fibre the same way (each eye has its own escape neuron)
  3  specificity: looming does not drive the feeding neuron MN9, and sugar does not drive the giant fibre
  4  the looming detectors connect to the giant fibre directly (excitatory synapses in the wiring)
  5  determinism: the same seed gives exactly the same firing rate twice
  6  the demo's cached red-team attack blocks escape (<= 10 Hz) on its acceptance seeds 1-8
  7  the demo's cached blue-team repair, on top of that attack, brings escape back (>= 80 Hz) without firing on its own
  8  the signal route drawn in the demo starts at a looming detector and ends at the giant fibre

Usage: python virtual_fly/test_escape.py        (or: python -m pytest virtual_fly/test_escape.py -q)
"""
import glob, os, pickle, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "neuroredteam")); sys.path.insert(0, HERE)
from brain import Brain
from behaviours import Behaviour
from agents import merge_iv
from showtime import signal_route

SEEDS, ACCEPT = (1, 2, 3), tuple(range(1, 9))
_B = {}


def brain():
    if "b" not in _B: _B["b"] = Brain("female")
    return _B["b"]


def esc(side="L"): return Behaviour(brain(), "escape", side=side)


def rates(b, stim=True, seeds=SEEDS, **iv): return [b.measure(stim, seed=s, **iv)[0] for s in seeds]


def cached(kind):
    f = sorted(glob.glob(os.path.join(HERE, "cache", f"female_{kind}_escape_block_*.pkl")))
    assert f, f"no cached {kind} for escape in virtual_fly/cache (run the Phase 3 demo once)"
    return pickle.load(open(f[-1], "rb"))[0]["intervention"]


def test_left_eye_drives_left_giant_fibre():
    b = esc("L"); on, off = rates(b), rates(b, stim=False)
    assert min(on) >= b.on_thr, f"giant fibre below its bar with looming: {on}"
    assert max(off) <= b.off_thr, f"giant fibre fires with no stimulus: {off}"


def test_right_eye_drives_right_giant_fibre():
    b = esc("R"); on = rates(b)
    assert min(on) >= b.on_thr, f"right eye -> right giant fibre below its bar: {on}"


def test_escape_is_specific():
    eat, e = Behaviour(brain(), "eat"), esc("L")
    mn9_with_looming = [brain().run(e.stim, record=eat.readouts, seed=s)["rates"][eat.readouts[0]] for s in SEEDS]
    df_with_sugar = [np.mean([brain().run(eat.stim, record=e.readouts, seed=s)["rates"][r] for r in e.readouts]) for s in SEEDS]
    assert max(mn9_with_looming) <= 10, f"looming drives the feeding neuron: {mn9_with_looming}"
    assert max(df_with_sugar) <= 10, f"sugar drives the giant fibre: {df_with_sugar}"


def test_direct_wiring_lc4_lplc2_to_giant_fibre():
    e = esc("L"); W = brain().W
    syn = np.asarray(W[np.asarray(e.stim)][:, e.readouts].sum(axis=0)).ravel()
    assert (syn > 0).all(), f"no net excitatory synapses from the looming detectors to DNp01: {syn}"


def test_same_seed_same_result():
    b = esc("L"); assert rates(b, seeds=(7,)) == rates(b, seeds=(7,))


def test_cached_attack_blocks_escape():
    b = esc("L"); r = rates(b, seeds=ACCEPT, **cached("attack"))
    assert max(r) <= b.off_thr, f"cached attack does not block escape on seeds 1-8: {r}"


def test_cached_repair_restores_escape():
    b = esc("L"); full = merge_iv(cached("attack"), cached("repair"))
    on, off = rates(b, seeds=ACCEPT, **full), rates(b, stim=False, seeds=ACCEPT, **full)
    assert min(on) >= b.on_thr, f"repair does not bring escape back on seeds 1-8: {on}"
    assert max(off) <= b.off_thr, f"repaired brain fires with no stimulus: {off}"


def test_signal_route_reaches_giant_fibre():
    b = esc("L"); r = brain().run(b.stim, record=b.readouts, seed=1, spikes=True)
    edges, _ = signal_route(brain(), b.stim, b.readouts, r["spike_t"], r["spike_i"])
    assert edges, "no route found"
    assert any(post in b.readouts for _, post in edges), "route never reaches the giant fibre"
    assert any(pre in set(int(s) for s in b.stim) for pre, _ in edges), "route never starts at a looming detector"


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    failed = 0
    for n, f in tests:
        try: f(); print(f"PASS  {n}", flush=True)
        except AssertionError as e: failed += 1; print(f"FAIL  {n}: {e}", flush=True)
    print(f"\n{len(tests) - failed}/{len(tests)} escape checks passed")
    sys.exit(1 if failed else 0)

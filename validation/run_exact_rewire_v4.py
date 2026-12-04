"""
run_exact_rewire_v4.py — Duplicate-Safe, Collision-Free Degree-Preserving Rewiring
==================================================================================
Tests exact preservation of:
  1. Directed in-degree of every neuron
  2. Directed out-degree of every neuron
  3. Outgoing weight multiset (sorted weights per presynaptic neuron)
  4. Sign-class distribution
  5. Total edge count
  6. Absence of duplicate endpoint pairs
  7. Absence of self-loops

Runs 10 independent networks (n_swaps_factor=1.0) on the FlyWire v783 connectome
and evaluates 100 Hz sugar feeding (MN9) and escape (DNa01) readouts, saving to
results/final_v4/shuffle_exact_v4.csv.
"""

import os
import sys
import time
import numpy as np
import pandas as pd
import scipy.sparse as sp

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from neuroredteam.brain import Brain
from neuroredteam.behaviours import Behaviour


def rewire_degree_preserving_exact(W, seed, n_swaps_factor=1.0):
    """Duplicate-safe, collision-free directed double-edge swap."""
    rng = np.random.default_rng(seed)
    coo = W.tocoo()
    rows = coo.row.astype(np.int64).copy()
    cols = coo.col.astype(np.int64).copy()
    data = coo.data.copy()
    N = np.int64(W.shape[0])
    E = len(data)
    total_swaps = int(E * n_swaps_factor)

    edge_keys = np.sort(rows * N + cols)
    assert len(np.unique(edge_keys)) == E, "Input graph has duplicate edges"

    swapped = 0
    batch_size = 200_000
    while swapped < total_swaps:
        k = min(batch_size, total_swaps - swapped)
        idx1 = rng.integers(0, E, size=k)
        idx2 = rng.integers(0, E, size=k)
        u1, v1 = rows[idx1], cols[idx1]
        u2, v2 = rows[idx2], cols[idx2]

        # Reject self-loops and shared endpoints
        valid = (idx1 != idx2) & (u1 != u2) & (v1 != v2) & (u1 != v2) & (u2 != v1)
        if not np.any(valid):
            continue
        i1 = idx1[valid]
        i2 = idx2[valid]
        u1, v1, u2, v2 = u1[valid], v1[valid], u2[valid], v2[valid]

        # Reject collisions among edge indices in the batch
        all_idx = np.concatenate([i1, i2])
        bc = np.bincount(all_idx, minlength=E)
        keep = (bc[i1] == 1) & (bc[i2] == 1)
        i1, i2 = i1[keep], i2[keep]
        u1, v1, u2, v2 = u1[keep], v1[keep], u2[keep], v2[keep]
        if len(i1) == 0:
            continue

        k1_new = u1 * N + v2
        k2_new = u2 * N + v1

        # Reject if either proposed edge already exists in edge_keys
        pos1 = np.searchsorted(edge_keys, k1_new)
        ex1 = (pos1 < E) & (edge_keys[np.minimum(pos1, E - 1)] == k1_new)
        pos2 = np.searchsorted(edge_keys, k2_new)
        ex2 = (pos2 < E) & (edge_keys[np.minimum(pos2, E - 1)] == k2_new)
        no_exist = (~ex1) & (~ex2)
        i1, i2 = i1[no_exist], i2[no_exist]
        u1, v1, u2, v2 = u1[no_exist], v1[no_exist], u2[no_exist], v2[no_exist]
        k1_new, k2_new = k1_new[no_exist], k2_new[no_exist]
        if len(i1) == 0:
            continue

        # Reject intra-batch duplicate proposed edges
        all_new = np.concatenate([k1_new, k2_new])
        vals, cnts = np.unique(all_new, return_counts=True)
        if np.any(cnts > 1):
            bad_new = set(vals[cnts > 1].tolist())
            keep2 = np.array([(int(a) not in bad_new) and (int(b) not in bad_new) for a, b in zip(k1_new, k2_new)], dtype=bool)
            i1, i2 = i1[keep2], i2[keep2]
            u1, v1, u2, v2 = u1[keep2], v1[keep2], u2[keep2], v2[keep2]
            k1_new, k2_new = k1_new[keep2], k2_new[keep2]
        if len(i1) == 0:
            continue

        # Apply swaps
        cols[i1] = v2
        cols[i2] = v1
        edge_keys = np.sort(rows * N + cols)
        swapped += len(i1)

    W_new = sp.csr_matrix((data, (rows, cols)), shape=W.shape, dtype=W.dtype)
    return W_new


def verify_invariants(W_orig, W_new):
    c0 = W_orig.tocoo()
    c1 = W_new.tocoo()
    assert W_new.nnz == W_orig.nnz, f"nnz mismatch: {W_new.nnz} != {W_orig.nnz}"
    assert np.sum(c1.row == c1.col) == 0, "Self-loops detected"
    N = np.int64(W_orig.shape[0])
    assert len(np.unique(c1.row.astype(np.int64) * N + c1.col.astype(np.int64))) == W_orig.nnz, "Duplicate edges detected"
    in0 = np.bincount(c0.col, minlength=W_orig.shape[1])
    in1 = np.bincount(c1.col, minlength=W_orig.shape[1])
    assert np.array_equal(in0, in1), "In-degree mismatch"
    out0 = np.bincount(c0.row, minlength=W_orig.shape[0])
    out1 = np.bincount(c1.row, minlength=W_orig.shape[0])
    assert np.array_equal(out0, out1), "Out-degree mismatch"
    assert np.sum(c0.data > 0) == np.sum(c1.data > 0) and np.sum(c0.data < 0) == np.sum(c1.data < 0), "Sign-class mismatch"
    # Check outgoing weight multiset per neuron via CSR indptr/data
    for u in range(W_orig.shape[0]):
        s0, e0 = W_orig.indptr[u], W_orig.indptr[u + 1]
        s1, e1 = W_new.indptr[u], W_new.indptr[u + 1]
        if not np.array_equal(np.sort(W_orig.data[s0:e0]), np.sort(W_new.data[s1:e1])):
            raise AssertionError(f"Weight multiset mismatch at neuron {u}")


def main():
    t0 = time.time()
    brain = Brain(sex="female")
    W_orig = brain.W.copy()
    b_eat = Behaviour(brain, "eat")
    b_esc = Behaviour(brain, "escape")
    inject_eat = {int(idx): 100.0 for idx in b_eat.stim}

    rows = []
    for run_idx in range(10):
        t_r = time.time()
        W_new = rewire_degree_preserving_exact(W_orig, seed=5000 + run_idx, n_swaps_factor=1.0)
        verify_invariants(W_orig, W_new)
        brain.W = W_new
        out_eat = brain.run(stimulate=[], inject=inject_eat, record=[b_eat.readout], seed=10 + run_idx, t_ms=300)
        out_esc = brain.run(stimulate=b_esc.stim, record=[b_esc.readout], seed=10 + run_idx, t_ms=300)
        mn9_hz = float(out_eat["rates"].get(b_eat.readout, 0.0))
        esc_hz = float(out_esc["rates"].get(b_esc.readout, 0.0))
        rows.append({
            "run": run_idx,
            "seed": 5000 + run_idx,
            "nnz_exact": int(W_new.nnz == W_orig.nnz),
            "invariants_verified": True,
            "eat_mn9_hz": mn9_hz,
            "escape_hz": esc_hz,
            "elapsed_s": round(time.time() - t_r, 2),
        })
        print(f"Run {run_idx+1}/10: invariants=OK, eat_MN9={mn9_hz:.2f} Hz, escape={esc_hz:.2f} Hz ({rows[-1]['elapsed_s']}s)")

    out_df = pd.DataFrame(rows)
    out_path = os.path.join(ROOT, "results", "final_v4", "shuffle_exact_v4.csv")
    out_df.to_csv(out_path, index=False)
    print(f"Saved {out_path} in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()

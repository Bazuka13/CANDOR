"""Shared harness for the Week 3 experiments. Contains NO routing code.

Everything here builds inputs (circuits, devices) or measures outputs. The routers are
called only through `candor.pipeline.route`, exactly as `run_benchmarks.py` calls them,
so every experiment runs the same code that produced the Week 2 headline table.

Calibration samples
-------------------
The study's reference device is `load_backend("synthetic")`, which is
`heavy_hex(3, 3)` with its default noise seed 0: 68 qubits, log-normal coupler errors
with 15% "hot" couplers. A second calibration sample is the SAME topology with noise
seed 1. Both are SYNTHETIC calibrations; nothing in this module touches real
calibration data, and no result from it may be described as hardware calibration.

Why two samples: a single error map can make one router look good by luck of where
the hot couplers fall. Two samples on one topology separate "router X is better" from
"router X is better on this particular error map".
"""

from __future__ import annotations

import os
import random
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qiskit import QuantumCircuit  # noqa: E402

from candor.benchmarks import qaoa_maxcut, qft, random_cx  # noqa: E402
from candor.circuit import DependencyDAG, prepare_circuit  # noqa: E402
from candor.depth import depth_metrics  # noqa: E402
from candor.hardware import (  # noqa: E402
    SYNTHETIC_DEVICE_COLS,
    SYNTHETIC_DEVICE_ROWS,
    Hardware,
    heavy_hex,
)
from candor.pipeline import BEFORE_V0_2, build_routed_circuit, route  # noqa: E402

# Parameters shared with run_benchmarks.py / reproduce.sh, so Week 3 rows are
# directly comparable with the Week 2 headline table.
BETA = 10.0
MAX_NODES = 20_000

# Two synthetic calibration samples on the reference topology.
CALIBRATION_SEEDS = (0, 1)


def device(cal_seed: int) -> Hardware:
    """The 68-qubit reference topology with synthetic calibration sample `cal_seed`.

    `cal_seed=0` is identical to `load_backend("synthetic")`; a test pins that.
    """
    hw = heavy_hex(SYNTHETIC_DEVICE_ROWS, SYNTHETIC_DEVICE_COLS, seed=cal_seed)
    hw.name = f"heavy_hex_3x3_cal{cal_seed}"
    return hw


# ---------------------------------------------------------------------------
# Circuit generators (inputs only)
# ---------------------------------------------------------------------------

def tunable_commuting(n: int, n_2q: int, p_commute: float, seed: int) -> QuantumCircuit:
    """Random two-qubit circuit whose commuting content is set by `p_commute`.

    Each of `n_2q` gates acts on a uniformly random qubit pair. With probability
    `p_commute` it is an RZZ (diagonal, so RZZ gates commute with each other); otherwise
    it is a CX with randomly chosen direction. Between gates, single-qubit H gates are
    inserted with probability 0.2 on a random qubit, which breaks commutation and keeps
    p_commute = 1 from being a single giant commuting block.

    This exists only so the structure analysis can sweep commuting content while
    holding width and gate count fixed. Without it, commuting fraction is almost
    perfectly confounded with circuit family (QAOA high, everything else low), and a
    correlation across families would mostly measure "is this QAOA".
    """
    rng = random.Random(seed)
    qc = QuantumCircuit(n)
    for _ in range(n_2q):
        a, b = rng.sample(range(n), 2)
        if rng.random() < p_commute:
            qc.rzz(rng.uniform(0.1, 3.0), a, b)
        else:
            qc.cx(a, b)
        if rng.random() < 0.2:
            qc.h(rng.randrange(n))
    return qc


# The fixed Week 3 benchmark set. Seeds are recorded here and in every output row.
RANDOM_SET_SEEDS = list(range(1000, 1030))          # 30 random circuits
RANDOM_SET_WIDTHS = [6, 7, 8, 9, 10]                # cycled over the 30 seeds
RANDOM_SET_DEPTH = 6


def benchmark_set() -> List[Dict[str, Any]]:
    """QAOA-8, QAOA-10, QFT-5, QFT-6 and 30 seeded random circuits.

    Each entry records the generator and every parameter needed to rebuild it.
    QAOA uses the same graph seeds as the Week 2 suite (qaoa_8: 2, qaoa_10: 3).
    """
    out: List[Dict[str, Any]] = [
        dict(name="qaoa_8", family="qaoa", n=8, seed=2,
             build=lambda: qaoa_maxcut(8, p=1, degree=3, seed=2)),
        dict(name="qaoa_10", family="qaoa", n=10, seed=3,
             build=lambda: qaoa_maxcut(10, p=1, degree=3, seed=3)),
        dict(name="qft_5", family="qft", n=5, seed=None, build=lambda: qft(5)),
        dict(name="qft_6", family="qft", n=6, seed=None, build=lambda: qft(6)),
    ]
    for i, s in enumerate(RANDOM_SET_SEEDS):
        w = RANDOM_SET_WIDTHS[i % len(RANDOM_SET_WIDTHS)]
        out.append(dict(
            name=f"rand_{w}_s{s}", family="random", n=w, seed=s,
            build=(lambda w=w, s=s: random_cx(w, depth=RANDOM_SET_DEPTH, seed=s)),
        ))
    return out


# ---------------------------------------------------------------------------
# Structure metric
# ---------------------------------------------------------------------------

def _closure_2q(dag: DependencyDAG) -> Tuple[int, List[int]]:
    """Count ordered pairs (i < j) of 2Q gates with j transitively depending on i.

    Gates are indexed in program order and every predecessor has a smaller index, so
    one forward pass computes the transitive closure as bitmasks.
    """
    reach: List[int] = [0] * dag.n_gates
    for j in range(dag.n_gates):
        m = 0
        for p in dag.preds[j]:
            m |= (1 << p) | reach[p]
        reach[j] = m
    mask_2q = 0
    for g in dag.gates:
        if g.is2q:
            mask_2q |= 1 << g.idx
    pairs = 0
    for g in dag.gates:
        if g.is2q:
            pairs += bin(reach[g.idx] & mask_2q).count("1")
    return pairs, reach


def commuting_fraction(circ: QuantumCircuit) -> float:
    """Fraction of 2Q ordering constraints that commutation analysis removes.

        1 - (2Q pairs ordered in the commutation DAG) / (2Q pairs ordered in program order)

    0 means the commutation-aware DAG is no freer than program order; values near 1
    mean almost every ordering between two-qubit gates has been released. Measured
    with the same `DependencyDAG` the router uses, so it describes the freedom the
    search actually had, not an idealised one. Returns 0.0 when program order has no
    2Q-2Q constraints at all.
    """
    prepared = prepare_circuit(circ)
    strict, _ = _closure_2q(DependencyDAG(prepared, commutative=False))
    relaxed, _ = _closure_2q(DependencyDAG(prepared, commutative=True))
    if strict == 0:
        return 0.0
    return 1.0 - relaxed / strict


def n_2q_gates(circ: QuantumCircuit) -> int:
    return DependencyDAG(prepare_circuit(circ), commutative=False).n_2q


# ---------------------------------------------------------------------------
# One routing run -> one row
# ---------------------------------------------------------------------------

def run_one(
    circ: QuantumCircuit,
    hw: Hardware,
    method: str,
    *,
    weight: float = 1.0,
    max_nodes: int = MAX_NODES,
    beta: float = BETA,
) -> Dict[str, Any]:
    """Route once, untraced, and return the measured row.

    Untraced (`measure_memory=False`) so `runtime_s` is an honest wall-clock figure
    (KNOWN_ISSUES K-12). `runtime_s` is still a machine measurement: it is reported
    only as a range, never as a point value.
    """
    t0 = time.perf_counter()
    res, info = route(
        circ, hw, method=method, region=False, beta=beta, weight=weight,
        max_nodes=max_nodes, verify=True, measure_memory=False, **BEFORE_V0_2,
    )
    wall = time.perf_counter() - t0
    row: Dict[str, Any] = dict(
        method=method,
        weight=weight,
        ok=res.success,
        fallback=bool(res.fallback),
        optimal_flag=bool(getattr(res, "optimal", False)),
        unitary_check=res.unitary_check,
        swaps=res.swaps if res.success else None,
        esp=round(res.esp, 6) if res.success else None,
        expanded=res.nodes_expanded,
        runtime_s=round(res.runtime, 4),
        wall_s=round(wall, 4),
        note=res.note,
    )
    if res.success:
        row.update(depth_metrics(build_routed_circuit(res, info)))
    else:
        row.update(depth=None, depth_2q=None, depth_2q_cx=None)
    return row


def write_csv(path: str, rows: List[Dict[str, Any]]) -> None:
    import csv
    import io

    os.makedirs(os.path.dirname(path), exist_ok=True)
    cols: List[str] = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def time_range(values: List[float]) -> str:
    """Timings are reported as ranges, never as point values (see run_one)."""
    vals = [v for v in values if v is not None]
    if not vals:
        return "n/a"
    return f"{min(vals):.3f}-{max(vals):.3f} s"

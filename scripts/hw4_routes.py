"""Experiment 2: route one circuit with CANDOR and with SABRE from the same placement, and predict both with the noise model of experiment 1.

CANDOR is the frozen router v0.2. SABRE is Qiskit's, heuristic `decay`, 5 trials, seed 42: the comparison behind the paper's -6.88 SWAPs. Both start from CANDOR's greedy
placement and both routes pass the same checks. A SWAP counts as three two-qubit gates. No gates are cancelled for either side.
"""
from __future__ import annotations

import os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np  # noqa: E402
from qiskit.quantum_info import Statevector  # noqa: E402

from candor.circuit import DependencyDAG, prepare_circuit  # noqa: E402
from candor.pipeline import FROZEN_V0_2, build_routed_circuit, route  # noqa: E402
from candor.placement import greedy_placement  # noqa: E402
from hw3_run import METHOD, noisy_output, two_scores  # noqa: E402
from scripts import run_fairness as fair  # noqa: E402
from candor.verify import check_physical_circuit, check_routing, check_unitary_tracked, circuit_operator  # noqa: E402

ROUTERS, TRIALS = ("candor", "sabre"), 5


def routes(circuit, hw, layout=None):
    """{router: (result, routed circuit on the qubits of `hw`)}, both checked against the original circuit."""
    circuit = prepare_circuit(circuit)
    layout = greedy_placement(DependencyDAG(circuit), hw) if layout is None else layout
    expected, out = circuit_operator(circuit), {}
    res, info = route(circuit, hw, method=METHOD, initial_layout=layout, **FROZEN_V0_2)
    out["candor"] = res, build_routed_circuit(res, info)
    res, info = fair.baseline("sabre", circuit, hw, layout, TRIALS)
    out["sabre"] = res, info["routed_qc"]
    for name, (res, routed) in out.items():
        if tuple(res.l2p_init) != tuple(layout):
            raise SystemExit(f"{name} did not keep the placement")
        fair.check(circuit, routed, hw, res, name, expected)      # existing couplers only, and the operator of the original circuit
    return out


class _Noisier:
    """A device whose coupler errors are `factor` times the reported ones. Only noisy_output reads it."""
    def __init__(self, hw, factor):
        self.err = lambda u, v: min(0.75, factor * hw.err(u, v))


def predictions(circuit, found, hw, times, readout, shots=0, rng=None, resamples=300, factor=1.0):
    """{router: predicted scores}. With `shots`, also the shot noise of one score. `factor` makes every reported source of noise that much stronger."""
    if factor != 1:
        hw, times, readout = _Noisier(hw, factor), (times[0], times[1] / factor, times[2] / factor), [min(0.5, e * factor) for e in readout]
    ideal = np.abs(Statevector(prepare_circuit(circuit)).data) ** 2
    out = {}
    for name, (res, routed) in found.items():
        noisy = noisy_output(routed, res, hw, times, readout)[1]
        hellinger, linear = two_scores(noisy, ideal)
        out[name] = dict(swaps=res.swaps, esp=round(res.esp, 6), finished=not res.fallback, hellinger=round(hellinger, 6), linear=round(linear, 6))
        if shots:
            sampled = rng.multinomial(shots, noisy, size=resamples) / shots
            size = len(ideal)
            out[name].update(hellinger_se=round(float(((np.sqrt(sampled) @ np.sqrt(ideal)) ** 2).std(ddof=1)), 6), linear_se=round(float(((size * sampled @ ideal - 1) / (size * ideal @ ideal - 1)).std(ddof=1)), 6))
    return out

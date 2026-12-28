"""Why the simulated dry run keeps more of the signal than predicted (docs/HARDWARE_PREREG_V3.md, section 21.6).

The prediction includes decoherence (T1, T2) during gates and while qubits wait. The simulator attaches noise to gates only, and the
executed circuits hold no delays. This script predicts the 8-qubit circuits of the dry run again without decoherence and compares both
predictions with the simulated counts. SIMULATION. No account is used. Under a minute.

Usage: python scripts/hw3_signal_check.py
"""
from __future__ import annotations

import csv, os, sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
import numpy as np  # noqa: E402

import hw3_run as run  # noqa: E402

FOLDER = os.path.join(ROOT, "results", "hardware_v3", "dry_run")
OUT = os.path.join(FOLDER, "signal_check.csv")


def predict(name):
    """Linear score of one circuit from both placements: [(circuit, placement, with decoherence, without)]."""
    from qiskit_ibm_runtime.fake_provider import FakeFez
    backend = FakeFez()
    hw, _ = run.usable_device(backend)
    times, readout = run.noise_data(backend, hw)
    circuit = run.builders()[name]()
    prepared, rows = run.prepare_circuit(circuit), []
    dag, ideal = run.DependencyDAG(prepared), run.Statevector(prepared).probabilities()
    for placement, place in run.PLACEMENTS.items():
        res, info = run.route(circuit, hw, method=run.METHOD, initial_layout=place(dag, hw), **run.FROZEN_V0_2)
        routed, scores = run.build_routed_circuit(res, info), []
        for noise in ("full", "gates only"):
            rho, _ = run.simulate(routed, res.l2p_init, res.l2p_final, hw.err, times, noise)
            p = run.read_out(np.clip(np.diag(rho).real, 0, None), [readout[q] for q in res.l2p_final])
            scores.append(run.two_scores(p / p.sum(), ideal)[1])
        rows.append((name, placement, *scores))
    return rows


def main():
    with open(os.path.join(FOLDER, "pubs.csv"), encoding="utf-8", newline="") as f:
        simulated = {(r["circuit"], r["placement"]): float(r["linear_fidelity"]) for r in csv.DictReader(f)}
    names = sorted({c for c, _ in simulated if c.startswith("qaoa_8_")})
    with ProcessPoolExecutor(5) as pool:
        rows = [row for both in pool.map(predict, names) for row in both]
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["source", "circuit", "placement", "predicted_with_decoherence", "predicted_gates_and_readout_only", "simulated_counts"])
        for circuit, placement, full, gates in rows:
            w.writerow(["SIMULATION", circuit, placement, round(full, 6), round(gates, 6), simulated[circuit, placement]])
    full, gates, counts = (sum(v) for v in zip(*((a, b, simulated[c, p]) for c, p, a, b in rows)))
    print(f"[SIMULATION] {len(names)} circuits, {len(rows)} routes: counts / prediction with decoherence {counts / full:.3f}, without {counts / gates:.3f}")


if __name__ == "__main__":
    main()

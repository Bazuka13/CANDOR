"""Noisy Quantum Circuit Simulation and Output Fidelity Evaluation.

Simulates the physical execution of a routed circuit on target hardware using
Qiskit Aer with a calibration-derived depolarizing noise model.

Fidelity Metric:
Computes the classical Hellinger fidelity between the ideal probability distribution
of the original circuit and the noisy measurement distribution of the physical routed circuit:
    F_H(P, Q) = ( sum_x sqrt(P(x) * Q(x)) )^2
"""

from __future__ import annotations
from typing import Tuple

from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector, hellinger_fidelity

from .hardware import Hardware


class FidelityUnavailable(Exception):
    """Fidelity could not be computed for this result.

    Raised instead of leaking an IndexError when the inputs do not describe a
    measurable circuit, e.g. a result with no final layout (KNOWN_ISSUES K-2).
    Callers should record the row with an empty fidelity column rather than
    dropping it.
    """


def noisy_fidelity(
    original: QuantumCircuit,
    routed: QuantumCircuit,
    l2p_final: Tuple[int, ...],
    hw: Hardware,
    shots: int = 8192,
    error_scale: float = 1.0,
    seed: int = 7,
) -> float:
    """Calculate the Hellinger output fidelity between ideal and noisy execution.

    Constructs a localized two-qubit depolarizing noise model where the average
    gate infidelity on each hardware coupler matches its empirical calibration error rate.

    Args:
        original: Ideal abstract circuit without SWAP overhead.
        routed: Synthesized physical circuit including explicit SWAP gates.
        l2p_final: Final logical-to-physical placement mapping to un-permute measurement registers.
        hw: Target Hardware instance with coupler calibration error rates.
        shots: Number of Monte Carlo sampling measurement shots.
        error_scale: Multiplier on hardware error rates (default: 1.0).
        seed: Random seed for simulator repeatability.

    Returns:
        Hellinger fidelity in [0.0, 1.0].

    Raises:
        FidelityUnavailable: if `l2p_final` does not cover every logical qubit,
            or names a physical qubit outside the hardware.
    """
    from qiskit_aer import AerSimulator
    from qiskit_aer.noise import NoiseModel, depolarizing_error

    n_log = original.num_qubits

    if len(l2p_final) < n_log:
        raise FidelityUnavailable(
            f"final layout covers {len(l2p_final)} qubits but the circuit has {n_log}; "
            "cannot map measurements back to logical qubits"
        )
    out_of_range = [p for p in l2p_final[:n_log] if not 0 <= p < hw.n]
    if out_of_range:
        raise FidelityUnavailable(
            f"final layout names physical qubit(s) {out_of_range} outside the "
            f"{hw.n}-qubit device"
        )
    ideal_probs = Statevector(
        original.remove_final_measurements(inplace=False)
    ).probabilities_dict()

    # Construct physical noise model
    noise_model = NoiseModel()
    for u, v in hw.edges:
        # Qiskit's depolarizing_error(p, 2) builds E(rho) = (1-p) rho + p I/d with
        # d = 4, whose AVERAGE GATE infidelity is e = p (d-1)/d = 3p/4. Inverting
        # gives p = 4e/3, which is what this line computes.
        #
        # Verified numerically, not assumed: see tests/test_noise_convention.py.
        # p = 4e/3 reproduces the target average gate error exactly (0% relative
        # error across e = 0.001..0.05); the 5/3 alternative raised in fix item 12
        # overshoots by exactly 25%. A 5/4 discrepancy would appear only if this
        # were compared against a PROCESS infidelity, which is 5e/4 at this p.
        #
        # Caveat worth keeping: this treats hw.err(u, v) as an average gate error,
        # which is the convention IBM reports for two-qubit gates. The ESP metric
        # elsewhere in this project treats the same number as a per-gate failure
        # probability, which is a different (looser) convention.
        p = min(4.0 * hw.err(u, v) * error_scale / 3.0, 15.0 / 16.0)
        err = depolarizing_error(p, 2)
        noise_model.add_quantum_error(err, "cx", [u, v])
        noise_model.add_quantum_error(err, "cx", [v, u])

    # Build measurement circuit, mapping logical measurement bits to final physical qubit positions
    qc = QuantumCircuit(hw.n, n_log)
    qc.compose(routed, inplace=True)
    for l in range(n_log):
        qc.measure(l2p_final[l], l)

    basis_circ = transpile(qc, basis_gates=["cx", "u"], optimization_level=0)
    sim = AerSimulator(noise_model=noise_model, seed_simulator=seed)
    counts = sim.run(basis_circ, shots=shots).result().get_counts()

    noisy_probs = {k: v / shots for k, v in counts.items()}
    return float(hellinger_fidelity(ideal_probs, noisy_probs))

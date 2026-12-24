"""Pins the depolarizing-parameter convention (PROJECT_BRIEF.md fix item 12).

Resolved numerically, not by assumption. `candor.quantum_eval` converts a coupler
calibration error `e` into Qiskit's depolarizing parameter with p = 4e/3. Fix item
12 asked whether that factor should be 5/3 instead, which would change the error
parameter by 25%.

Measurement: Qiskit's `depolarizing_error(p, 2)` builds
    E(rho) = (1 - p) rho + p I/d,  d = 4
whose average gate infidelity is e = p (d-1)/d = 3p/4 exactly. Inverting gives
p = 4e/3. The existing formula is correct and needs no change; see
docs/DECISIONS.md (D-11).

These tests fail if a future Qiskit changes the parameterisation.
"""

from __future__ import annotations

import numpy as np
import pytest
from qiskit.quantum_info import Choi, Operator, average_gate_fidelity, process_fidelity
from qiskit_aer.noise import depolarizing_error

TWO_QUBIT_DIM = 4


def _avg_gate_error(p: float) -> float:
    """Average gate infidelity of a two-qubit depolarizing channel with parameter p."""
    channel = depolarizing_error(p, 2)
    fidelity = average_gate_fidelity(
        Choi(channel), target=Operator(np.eye(TWO_QUBIT_DIM))
    )
    return 1.0 - fidelity


@pytest.mark.parametrize("p", [0.001, 0.004, 0.01, 0.04, 0.1, 0.5])
def test_average_gate_error_is_three_quarters_of_p(p) -> None:
    """The parameterisation this conversion depends on: e = 3p/4 for d = 4."""
    assert _avg_gate_error(p) == pytest.approx(0.75 * p, rel=1e-12, abs=1e-15)


@pytest.mark.parametrize("e", [0.001, 0.005, 0.01, 0.0228, 0.035, 0.05])
def test_four_thirds_recovers_the_intended_error_rate(e) -> None:
    """p = 4e/3 must reproduce the target average gate error exactly."""
    p = 4.0 * e / 3.0
    assert _avg_gate_error(p) == pytest.approx(e, rel=1e-12, abs=1e-15)


@pytest.mark.parametrize("e", [0.01, 0.0228])
def test_five_thirds_overshoots_by_twenty_five_percent(e) -> None:
    """The rejected alternative, measured rather than assumed."""
    measured = _avg_gate_error(5.0 * e / 3.0)
    assert measured == pytest.approx(1.25 * e, rel=1e-12)
    assert measured != pytest.approx(e, rel=1e-6)


@pytest.mark.parametrize("e", [0.01, 0.0228])
def test_process_infidelity_is_the_other_convention(e) -> None:
    """Documents where a 5/4 discrepancy would come from if conventions were mixed.

    With p = 4e/3 the *process* infidelity is 5e/4, not e. Anyone comparing against a
    process-fidelity figure would see exactly the 25% gap fix item 12 asked about.
    """
    channel = depolarizing_error(4.0 * e / 3.0, 2)
    pf = process_fidelity(Choi(channel), target=Operator(np.eye(TWO_QUBIT_DIM)))
    assert (1.0 - pf) == pytest.approx(1.25 * e, rel=1e-12)


def test_noisy_fidelity_uses_the_four_thirds_conversion() -> None:
    """Guard the call site, so the formula cannot drift from this measurement."""
    import inspect

    from candor import quantum_eval

    src = inspect.getsource(quantum_eval.noisy_fidelity)
    assert "4.0 * hw.err(u, v)" in src and "/ 3.0" in src, (
        "the depolarizing conversion in noisy_fidelity no longer reads as p = 4e/3"
    )


def test_depolarizing_clamp_never_binds_for_real_error_rates() -> None:
    """hw errors are capped at 0.5, so p = 4e/3 <= 0.667 stays under the 15/16 clamp."""
    max_hw_error = 0.5
    p_at_max = 4.0 * max_hw_error / 3.0
    assert p_at_max < 15.0 / 16.0

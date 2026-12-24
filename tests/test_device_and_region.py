"""Tests pinning the device and region decision (KNOWN_ISSUES K-4, K-5, K-11).

K-4: `load_backend("synthetic")` returns a 68-qubit heavy-hex lattice. The
     docstring and README claimed 24.

K-11: `run_benchmarks.py` used the `region=True` default while
     `compare_with_qiskit` passed `region=False`, so the two entry points
     produced numbers for different hardware. Worse, with `region=True` the
     extracted region is sized from the circuit, so *every circuit saw a
     different device* (7 to 12 qubits across the suite) and cross-circuit
     comparison was incoherent.

     Decision: one device (heavy_hex(3,3), 68 qubits), one region setting
     (region=False, the full device) for every method and every circuit.

K-5: `from_backend` silently replaces placeholder calibration data with
     synthetic noise. That substitution must be recorded on the Hardware object
     and logged, not just emitted as a warning nobody sees.
"""

from __future__ import annotations

import logging

import pytest

from candor import heavy_hex, load_backend, route
from candor.benchmarks import SUITE
from candor.hardware import SYNTHETIC_DEVICE_QUBITS

EXPECTED_DEVICE_QUBITS = 68


# --------------------------------------------------------------------------
# K-4: one device, correctly documented
# --------------------------------------------------------------------------


def test_synthetic_device_qubit_count() -> None:
    """The documented size must match the object actually returned."""
    hw = load_backend("synthetic")
    assert hw.n == EXPECTED_DEVICE_QUBITS
    assert SYNTHETIC_DEVICE_QUBITS == EXPECTED_DEVICE_QUBITS
    assert heavy_hex(3, 3).n == EXPECTED_DEVICE_QUBITS


def test_synthetic_and_heavy_hex_aliases_agree() -> None:
    """Both aliases must name the same device."""
    assert load_backend("synthetic").n == load_backend("heavy_hex").n


def test_docstring_does_not_claim_24_qubits() -> None:
    """The 24-qubit claim must be gone from the loader docstring."""
    assert load_backend.__doc__ is not None
    assert "24" not in load_backend.__doc__


# --------------------------------------------------------------------------
# K-11: one region setting
# --------------------------------------------------------------------------


def test_route_defaults_to_the_full_device() -> None:
    """region must default to False so every circuit sees the same graph."""
    import inspect

    sig = inspect.signature(route)
    assert sig.parameters["region"].default is False


def test_every_circuit_in_the_suite_sees_the_same_device() -> None:
    """The decisive K-11 property: one device across the whole suite."""
    hw = load_backend("synthetic")
    sizes = set()
    for _cname, make_circuit in SUITE.items():
        _res, info = route(make_circuit(), hw, "Greedy", beta=10.0)
        sizes.add(info["hw"].n)

    assert sizes == {EXPECTED_DEVICE_QUBITS}, (
        f"circuits were routed on differently sized devices: {sorted(sizes)}"
    )


def test_both_entry_points_use_the_same_region_setting() -> None:
    """run_benchmarks and compare_with_qiskit must agree (K-11)."""
    import inspect

    from candor.qiskit_bench import compare_with_qiskit

    src = inspect.getsource(compare_with_qiskit)
    assert "region=True" not in src, "compare_with_qiskit must not force a region"


# --------------------------------------------------------------------------
# K-5: synthetic-noise substitution is recorded and logged
# --------------------------------------------------------------------------


def test_hardware_records_whether_noise_is_synthetic() -> None:
    """Every Hardware must state the provenance of its error rates."""
    hw = heavy_hex(2, 2, seed=1)
    assert hasattr(hw, "synthetic_noise")
    assert hw.synthetic_noise is True, "heavy_hex error rates are generated, not measured"


@pytest.mark.parametrize(
    "backend_name, expect_synthetic",
    [("fake_brisbane", False), ("fake_kyoto", True)],
)
def test_fake_backend_noise_provenance(backend_name, expect_synthetic) -> None:
    """fake_kyoto carries placeholder errors and is substituted; brisbane is not."""
    hw = load_backend(backend_name)
    assert hw.synthetic_noise is expect_synthetic, (
        f"{backend_name}: synthetic_noise={hw.synthetic_noise}, "
        f"expected {expect_synthetic}"
    )


def test_synthetic_substitution_is_logged(caplog) -> None:
    """The substitution must reach a log, not only warnings.warn."""
    with caplog.at_level(logging.WARNING, logger="candor.hardware"):
        load_backend("fake_kyoto")

    messages = [r.getMessage() for r in caplog.records]
    assert any("synthetic" in m.lower() for m in messages), (
        f"no synthetic-noise log record emitted; got {messages}"
    )


def test_no_substitution_means_no_log(caplog) -> None:
    """A backend with usable calibration must not log a substitution."""
    with caplog.at_level(logging.WARNING, logger="candor.hardware"):
        load_backend("fake_brisbane")

    messages = [r.getMessage() for r in caplog.records]
    assert not any("synthetic" in m.lower() for m in messages), messages

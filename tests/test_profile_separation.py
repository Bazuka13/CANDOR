"""Timing and memory must come from separate passes (KNOWN_ISSUES K-12).

`run_benchmarks.py` hard-coded `measure_memory=True` for every row. `tracemalloc`
hooks every allocation, so `runtime_s` in every committed CSV up to this point was
inflated, worst on exactly the methods that allocate most -- the A* search.

Measured on this machine, untraced against traced, same code and same instance:

    qft_6   A*-hop           0.32s ->  2.59s   8.0x
    qft_6   A*-noise+comm    1.29s ->  7.84s   6.1x
    qaoa_10 A*-hop           1.58s ->  8.04s   5.1x
    qaoa_10 A*-noise+comm    3.15s -> 12.27s   3.9x

So the historical runtime column was not slightly off; it was several times the
true cost. These tests pin the separation that fixes it.
"""

from __future__ import annotations

import inspect

import pytest

from candor import load_backend
from candor.benchmarks import SUITE
from candor.pipeline import route

import run_benchmarks


@pytest.fixture(scope="module")
def hw():
    return load_backend("synthetic")


# ---------------------------------------------------------------------------
# The runner no longer forces tracing
# ---------------------------------------------------------------------------

def test_the_runner_does_not_hard_code_memory_tracing():
    """`measure_memory=True` must not appear as a literal in the pass body."""
    src = inspect.getsource(run_benchmarks.run_pass)
    assert "measure_memory=measure_memory" in src, (
        "run_pass no longer forwards its measure_memory argument"
    )
    assert "measure_memory=True" not in src, (
        "run_pass hard-codes tracing again; that is the K-12 defect returning"
    )


def test_profile_flag_exists_with_three_modes():
    parser_src = inspect.getsource(run_benchmarks.main)
    assert "--profile" in parser_src
    for mode in ("timing", "memory", "both"):
        assert mode in parser_src


def test_run_pass_accepts_and_honours_both_settings():
    sig = inspect.signature(run_benchmarks.run_pass)
    for param in ("measure_memory", "with_fidelity", "label"):
        assert param in sig.parameters, f"run_pass is missing {param}"
        assert sig.parameters[param].kind is inspect.Parameter.KEYWORD_ONLY


# ---------------------------------------------------------------------------
# Tracing really does cost time, so the separation is not cosmetic
# ---------------------------------------------------------------------------

def test_tracing_measurably_inflates_runtime(hw):
    """The premise of K-12, checked rather than assumed.

    If tracing were free, two passes would be wasted effort. On a search-heavy
    instance it is not free. A loose threshold is used because the exact factor
    depends on the machine; the committed measurements are 3.9x to 8.0x.
    """
    circ = SUITE["qft_6"]()
    untraced, _ = route(circ, hw, method="A*-noise+comm", region=False, beta=10.0,
                        max_nodes=20_000, verify=False, measure_memory=False)
    traced, _ = route(circ, hw, method="A*-noise+comm", region=False, beta=10.0,
                      max_nodes=20_000, verify=False, measure_memory=True)

    assert untraced.success and traced.success
    # Same search, so the routing result must be unchanged by instrumentation.
    assert untraced.swaps == traced.swaps
    assert traced.nodes_expanded == untraced.nodes_expanded

    assert traced.runtime > untraced.runtime * 1.5, (
        f"tracing cost less than 50% here (untraced {untraced.runtime:.3f}s, "
        f"traced {traced.runtime:.3f}s). If that holds generally, K-12 does not "
        "need two passes and this test should be revisited rather than relaxed."
    )


def test_untraced_runs_report_no_memory(hw):
    """An untraced run must not report 0.0 KB, which reads as 'used nothing'."""
    res, info = route(SUITE["qaoa_8"](), hw, method="A*-noise+comm", region=False,
                      beta=10.0, max_nodes=20_000, verify=False, measure_memory=False)
    row = run_benchmarks.build_row("qaoa_8", "A*-noise+comm", res, info)
    row["timing_source"] = "untraced"
    # build_row itself still copies peak_mem_kb; run_pass is what blanks it.
    src = inspect.getsource(run_benchmarks.run_pass)
    assert 'row["mem_kb"] = None' in src, (
        "run_pass does not blank mem_kb on an untraced pass, so the CSV will show "
        "0.0 KB for rows where nothing measured memory"
    )


def test_traced_runs_do_report_memory(hw):
    res, _ = route(SUITE["qaoa_8"](), hw, method="A*-noise+comm", region=False,
                   beta=10.0, max_nodes=20_000, verify=False, measure_memory=True)
    assert res.peak_mem_kb > 0.0


# ---------------------------------------------------------------------------
# Every row states how it was measured
# ---------------------------------------------------------------------------

def test_rows_carry_a_timing_source(hw):
    """A number whose measurement conditions are not recorded is not reproducible."""
    src = inspect.getsource(run_benchmarks.run_pass)
    assert 'row["timing_source"]' in src
    assert '"traced" if measure_memory else "untraced"' in src


def test_memory_pass_skips_fidelity():
    """Aer dominates a pass that only wants allocation counts."""
    src = inspect.getsource(run_benchmarks.main)
    assert "with_fidelity=False" in src, (
        "the memory pass still runs Aer simulation, roughly doubling its cost for "
        "numbers that pass already measured"
    )


def test_both_mode_takes_runtime_from_timing_and_memory_from_memory():
    """The merge must not let traced runtimes reach the output rows."""
    src = inspect.getsource(run_benchmarks.main)
    assert 'row["mem_kb"] = mem_by_key.get' in src, (
        "both-mode does not merge mem_kb from the memory pass"
    )
    assert 'row["runtime_s"] = ' not in src, (
        "both-mode overwrites runtime_s from the memory pass, which defeats the "
        "entire separation"
    )

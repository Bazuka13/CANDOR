"""The timing of the frozen configuration: the rule for keeping a pass, and the tables against the raw times (scripts/frozen_timing.py)."""
import os
import sys
from statistics import median

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import frozen_timing as f  # noqa: E402


@pytest.fixture(autouse=True)
def in_the_repository(monkeypatch):
    monkeypatch.chdir(ROOT)


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def test_the_kept_passes_are_the_quiet_ones():
    for r in f.read(f.PASSES):
        quiet = int(r["slow_checks"]) <= f.ALLOWED * int(r["checks"])
        check(quiet == (r["kept"] == "True"), f"the rule and the record disagree: {r}")
    for version in f.VERSIONS:
        kept = {r["pass"] for r in f.read(f.PASSES) if r["version"] == version and r["kept"] == "True"}
        timed = {r["pass"] for r in f.read(f.TIMES) if r["version"] == version}
        check(len(kept) == f.WANTED and timed == kept, f"{version}: kept {kept}, timed {timed}")


def test_every_pair_is_timed_once_per_pass_and_router():
    for version in f.VERSIONS:
        rows = [r for r in f.read(f.TIMES) if r["version"] == version]
        keys = {(r["pass"], r["circuit"], r["calibration"], r["router"], r["effort"]) for r in rows}
        check(len(rows) == len(keys) == f.WANTED * 420 * len(f.CALLS), f"{version}: {len(rows)} rows, {len(keys)} different")


def test_the_ratio_is_that_of_the_medians():
    for r in f.read(f"{f.DIR}/summary.csv"):
        if r["rows"] == "QAOA and random":
            table = f.times(r["version"])
            ours, theirs = (median(table[k].values()) for k in (("candor", ""), (r["against"], r["effort"])))
            check(abs(float(r["ratio"]) - ours / theirs) < 0.01, f"{r['version']} against {r['against']}: {r['ratio']} is not {ours / theirs}")
            check(float(r["ratio_low"]) <= float(r["ratio"]) <= float(r["ratio_high"]), f"the interval misses the ratio: {r}")


def test_more_time_changes_no_swap_count():
    given = {(r["circuit"], r["calibration"]): float(r["seconds_allowed"]) for r in f.read("results/block_default/equal_time.csv") if r["router"] == "sabre"}
    quiet, rows = f.times("cx-rz-cx")["candor", ""], f.read(f"{f.DIR}/more_time.csv")
    check({(r["circuit"], r["calibration"]) for r in rows} == {k for k in given if given[k] < quiet[k]}, "the pairs are not those with less than the quiet time")
    check(all(r["swaps"] == r["swaps_before"] for r in rows), "a pair needs another number of SWAPs")

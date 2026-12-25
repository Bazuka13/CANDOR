"""Corrected companions sit beside the frozen files and change only SABRE's SWAPs (K-32)."""

import csv
import json
from pathlib import Path

import pytest

from scripts.analyse_sabre_matrix import completed_astar_pairs, load, paired, win_tie_loss
from scripts.correct_sabre_swaps import program_swaps

ROOT = Path(__file__).resolve().parent.parent / "results"
RAW = [("week3/benchmark_set", {"swaps"}), ("week3/scaling", {"swaps"}), ("week3/noisy_simulation", {"swaps"}),
       ("hardware/plan_candidates", {"sabre_swaps"})] + \
      [(f"sabre_matrix/config_{c}", {"swaps", "noise_cost"}) for c in ("a", "b", "b-decay", "c")]


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("name, columns", RAW)
def test_only_sabre_swap_columns_change_and_by_the_circuits_own_swaps(name, columns):
    before, after = rows(ROOT / f"{name}.csv"), rows(ROOT / f"{name}.corrected.csv")
    assert len(before) == len(after)
    changed = 0
    for a, b in zip(before, after):
        different = {c for c in a if a[c] != b[c]}
        assert different <= columns
        circuit = a.get("circuit") or f"{a['family']}_{a['n_qubits']}_s{a['circuit_seed']}"
        sabre = a.get("method", "Qiskit").startswith("Qiskit")
        key = "sabre_swaps" if "sabre_swaps" in a else "swaps"
        own = program_swaps(circuit) if sabre and a[key] not in ("", "None") else 0
        assert bool(different) == bool(own)
        if own:
            assert float(a[key]) - float(b[key]) == own
            changed += 1
    assert changed


def test_job_records_differ_only_in_sabre_swaps():
    before, after = ([json.loads(line) for line in open(ROOT / "hardware" / f, encoding="utf-8")]
                     for f in ("jobs.jsonl", "jobs.corrected.jsonl"))
    assert len(before) == len(after)
    fixed = 0
    for a, b in zip(before, after):
        for p, q in zip(a.get("pubs", []), b.get("pubs", [])):
            own = program_swaps(p["circuit"]) if p["router"].startswith("Qiskit") else 0
            assert p.pop("swaps") - q.pop("swaps") == own
            fixed += bool(own)
        assert a == b
    assert fixed == 6       # two circuits on each of three days


def test_load_never_mixes_the_two_sets():
    folder = str(ROOT / "sabre_matrix")
    old, new = load(folder), load(folder, corrected=True)
    assert set(old) == set(new) == {"a", "b", "b-decay", "c", "d", "qroute"}
    split = lambda data: win_tie_loss(paired(data, "qroute", "b-decay", "swaps", completed_astar_pairs(data))[0], "lower")
    assert split(old) == (18, 11, 0)
    assert split(new) == (13, 16, 0)

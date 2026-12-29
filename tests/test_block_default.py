"""Results behind block detection as the default (docs/DECOMPOSED_RZZ.md, sections 10 and 11) and behind the schedule of the hardware jobs."""
from __future__ import annotations

import json, os, sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
from scripts import block_default as run, central_tables as central, decomposed_rzz as rzz  # noqa: E402


@pytest.fixture(autouse=True)
def at_the_root(monkeypatch):
    monkeypatch.chdir(ROOT)


def require(condition, message=""):
    if not condition:
        raise AssertionError(message)


@pytest.mark.parametrize("path, rows", ((run.SPOT, 416), (run.EQUAL, 840), (f"{run.DIR}/equal_time_first_run.csv", 840), (run.SLICE_ROUTES, 240)))
def test_every_new_route_passed_both_checks(path, rows):
    found = rzz.read(path)
    require(len(found) == rows and {(r["physical_check"], r["unitary_check"]) for r in found} == {("passed", "passed")}, path)


def test_the_spot_check_gave_the_routes_on_record():
    record = {(r["circuit"], r["calibration"]): r for r in rzz.read("results/fairness/independent_candor.csv") if (r["placement"], r["beta"], r["setting"]) == ("G", "10.0", "k=100")}
    mine = [r for r in rzz.read(run.SPOT) if r["family"] == "qaoa"]
    require(len(mine) == 120)
    for r in mine:
        require(all(r[c] == record[r["circuit"], r["calibration"]][c] for c in ("swaps", "esp", "depth", "layout", "expanded")), r["circuit"])


def test_the_slice_uses_graphs_that_nothing_else_uses():
    rows = run.slice_rows()                                   # drawn again and compared with every earlier graph
    require([{k: str(v) for k, v in r.items()} for r in rows] == rzz.read(run.SLICE) and len(rows) == 20)


def test_every_generated_table_stands_in_its_document():
    for document, tables in (("docs/DECOMPOSED_RZZ.md", (central.blocks_central, central.blocks_equal_time, central.blocks_one_gate, central.blocks_slice)),
                             ("docs/FREEZE_v0.2.md", (central.blocks_central, central.blocks_equal_time, central.blocks_one_gate))):
        with open(document, encoding="utf-8") as f:
            text = f.read()
        for table in tables:
            require("\n".join(table()) in text, f"{document}: {table.__name__}")


def test_the_schedule_in_the_plan_is_the_simulated_one():
    with open("results/hardware_v3/schedule.json", encoding="utf-8") as f, open("docs/HARDWARE_PREREG_V3.md", encoding="utf-8") as g:
        found, text = json.load(f), g.read()
    one, three, bad_one, bad_three = (found["designs"][k] for k in ("one sitting, normal scatter", "three days, normal scatter", "one sitting, scatter as on day 3", "three days, scatter as on day 3"))
    require(f"| {100 * one['power']:.0f}% | **{100 * three['power']:.0f}%** |" in text)
    require(f"(worst case) | {100 * bad_one['power']:.0f}% | {100 * bad_three['power']:.0f}% |" in text)
    require(f"| {100 * one['below_half_of_the_prediction']:.0f}% | {100 * three['below_half_of_the_prediction']:.0f}% |" in text)
    counts = list(found["expected_among_all_candidates"].values())
    require(f"that is {min(counts)} to {max(counts)}, and on {sum(c < 54 for c in counts)} of the {len(counts)} days fewer than 54" in text and min(counts) > 18)

"""Where the SWAP-counting bug (KNOWN_ISSUES K-32) reached, file by file.

Every committed record holding a SABRE SWAP count is read. A count is wrong if it was written
before the fix and its circuit has SWAP gates of its own; the error is the number of those gates.
Reads only. Writes results/sabre_swap_correction/scope.csv.
Usage: python scripts/check_swap_bug_scope.py
"""
from __future__ import annotations

import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from correct_sabre_swaps import program_swaps, read  # noqa: E402
from scripts.week3_common import write_csv  # noqa: E402

BEFORE_FIX = ["results.csv", "results/results.csv", "results/week3/benchmark_set.csv",
              "results/week3/scaling.csv", "results/week3/structure_runs.csv",
              "results/week3/noisy_simulation.csv"] + \
             [f"results/sabre_matrix/config_{c}.csv" for c in ("a", "b", "b-decay", "c")]
AFTER_FIX = [f"results/expanded_matrix/config_{c}.csv" for c in ("a", "b", "b-decay", "c")]


def main() -> None:
    rows = []

    def add(record, counts, fixed=False):
        """counts: (circuit, reported SABRE SWAPs) pairs."""
        errors = [(c, program_swaps(c)) for c, s in counts if s not in ("", "None", None)]
        wrong = [] if fixed else [(c, n) for c, n in errors if n]
        rows.append(dict(record=record, sabre_counts=len(errors), wrong_counts=len(wrong),
                         swaps_overcounted=sum(n for _, n in wrong), largest_error=max([n for _, n in wrong], default=0),
                         circuits_affected=len({c for c, _ in wrong}), written="after the fix" if fixed else "before the fix"))

    def circuit(r):
        return r.get("circuit") or f"{r['family']}_{r['n_qubits']}_s{r['circuit_seed']}"

    for path in BEFORE_FIX + AFTER_FIX:
        add(path, [(circuit(r), r["swaps"]) for r in read(path) if r["method"].startswith("Qiskit-Sabre")],
            fixed=path in AFTER_FIX)
    add("results/hardware/plan_candidates.csv",
        [(r["circuit"], r["sabre_swaps"]) for r in read("results/hardware/plan_candidates.csv")])
    with open("results/hardware/jobs.jsonl", encoding="utf-8") as f:
        jobs = [json.loads(line) for line in f]
    for job in jobs:
        if "pubs" in job:
            add(f"results/hardware/jobs.jsonl day {job['day']}",
                [(p["circuit"], p["swaps"]) for p in job["pubs"] if p["router"].startswith("Qiskit")])
        else:
            add("results/hardware/jobs.jsonl test job",
                [(job["circuit"], v["swaps"]) for k, v in job["routers"].items() if k.startswith("Qiskit")])
    write_csv("results/sabre_swap_correction/scope.csv", rows)
    for r in rows:
        print(f"{r['record']:46s} {r['wrong_counts']:3d} of {r['sabre_counts']:3d} wrong, "
              f"+{r['swaps_overcounted']} SWAPs, largest {r['largest_error']}, {r['written']}")


if __name__ == "__main__":
    main()

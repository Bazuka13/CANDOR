"""How much slower does memory tracing make the router? Needs a quiet machine.

Routes every circuit of the reproduce.sh suite with every search method, with and without tracemalloc, in alternation, and takes the median
of three. The "4-8x" of docs/DECISIONS.md D-26 stood only in the docstring of tests/test_profile_separation.py, for four rows.

Writes results/tracing_overhead/{rows,summary}.csv. Usage: python scripts/tracing_overhead.py
"""
from __future__ import annotations

import os, sys
from statistics import median
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor import load_backend, route  # noqa: E402
from candor.benchmarks import SUITE  # noqa: E402
from scripts.week3_common import write_csv  # noqa: E402

METHODS, REPEATS, SEARCH_HEAVY = ("A*-noise+comm", "A*-noise", "A*-hop+comm", "A*-hop"), 3, 0.5      # seconds without tracing


def main():
    hw, rows = load_backend("synthetic"), []
    for name, make in SUITE.items():
        for method in METHODS:
            seconds = {False: [], True: []}
            for repeat in range(REPEATS):
                for traced in ((False, True), (True, False))[repeat % 2]:
                    res, _ = route(make(), hw, method=method, measure_memory=traced, merge_blocks=False)
                    seconds[traced].append(res.runtime)
            plain, slow = median(seconds[False]), median(seconds[True])
            rows.append(dict(circuit=name, method=method, states_expanded=res.nodes_expanded, seconds_untraced=round(plain, 5), seconds_traced=round(slow, 5),
                             factor=round(slow / plain, 3), search_heavy=plain >= SEARCH_HEAVY))
            print(rows[-1])
    summary = []
    for label, part in (("search-heavy rows, 0.5 s or more", [r for r in rows if r["search_heavy"]]), ("all rows", rows)):
        factors = sorted(r["factor"] for r in part)
        summary.append(dict(rows=label, count=len(part), smallest_factor=factors[0], median_factor=round(median(factors), 3), largest_factor=factors[-1]))
    write_csv("results/tracing_overhead/rows.csv", rows), write_csv("results/tracing_overhead/summary.csv", summary)
    print(*summary, sep="\n")


if __name__ == "__main__":
    main()

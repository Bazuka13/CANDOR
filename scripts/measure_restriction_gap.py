"""Measure the cost of frontier-restricted SWAP pruning (KNOWN_ISSUES K-13, fix item 17).

`astar.py` carried a docstring claiming "99%+ optimality" for the frontier-restricted
action set. That number had no measurement behind it and has been withdrawn. This script
produces the measurement it should have had.

For each of about 200 small instances it computes:

  optimal     the true minimum cost over the UNRESTRICTED action set, by an
              independent uniform-cost search (the same reference used by
              tests/test_properties_vs_exhaustive.py)
  restricted  the cost A* returns with frontier-restricted pruning on, w = 1

and reports the gap, in both noise-weighted cost and raw SWAP count:

  gap_cost  = restricted_cost  - optimal_cost
  gap_swaps = restricted_swaps - optimal_swaps

Reported as a distribution, not a single headline: median, 90th percentile, worst case,
and the fraction of instances where restriction costs nothing. Rows where the reference
search hit its cap are excluded and counted, never treated as zero-gap.

Usage:
    python scripts/measure_restriction_gap.py [--out results/restriction_gap.csv]

The device set and instance generator are deliberately the same as the property tests,
so the two can be read together.
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import statistics
import sys
from typing import List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qroute.astar import astar_route  # noqa: E402
from qroute.circuit import DependencyDAG, prepare_circuit  # noqa: E402
from qroute.problem import RoutingProblem  # noqa: E402

# Reuse the exact instance set and reference solver the property tests use, so the
# gap numbers and the property results describe the same population.
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
from test_properties_vs_exhaustive import (  # noqa: E402
    INSTANCES,
    exhaustive_optimum,
)

CAP = 400_000


def _count_swaps(ops) -> int:
    return sum(1 for op in ops if op and op[0] == "swap")


def measure() -> Tuple[List[dict], int]:
    rows: List[dict] = []
    skipped = 0

    for i, (name, circ, hw, l2p0, commute) in enumerate(INSTANCES, 1):
        dag = DependencyDAG(prepare_circuit(circ), commutative=commute)
        problem = RoutingProblem(hw, dag, beta=5.0)

        opt_cost, opt_path = exhaustive_optimum(problem, l2p0, cap=CAP)
        if opt_cost is None:
            skipped += 1
            continue
        opt_swaps = sum(
            1 for node in opt_path for op in node.ops if op and op[0] == "swap"
        )

        restricted = astar_route(
            problem, l2p0, weight=1.0, restrict_swaps=True,
            max_nodes=CAP, name="A*-restricted",
        )
        if not restricted.success:
            rows.append(dict(
                instance=name, device=hw.name, commute=commute,
                optimal_cost=round(opt_cost, 6), optimal_swaps=opt_swaps,
                restricted_cost="", restricted_swaps="",
                gap_cost="", gap_swaps="",
                status="restricted search did not complete",
            ))
            continue

        rows.append(dict(
            instance=name, device=hw.name, commute=commute,
            optimal_cost=round(opt_cost, 6), optimal_swaps=opt_swaps,
            restricted_cost=round(restricted.swap_cost, 6),
            restricted_swaps=restricted.swaps,
            gap_cost=round(restricted.swap_cost - opt_cost, 6),
            gap_swaps=restricted.swaps - opt_swaps,
            status="fallback" if restricted.fallback else "ok",
        ))

        if i % 25 == 0:
            print(f"   {i}/{len(INSTANCES)} instances measured", flush=True)

    return rows, skipped


def summarise(rows: List[dict], skipped: int) -> None:
    usable = [r for r in rows if r["status"] == "ok" and r["gap_swaps"] != ""]
    gaps_s = [r["gap_swaps"] for r in usable]
    gaps_c = [r["gap_cost"] for r in usable]

    print()
    print("=" * 72)
    print("RESTRICTION GAP: frontier-restricted pruning vs unrestricted optimum")
    print("=" * 72)
    print(f"instances generated      : {len(INSTANCES)}")
    print(f"reference search capped  : {skipped}  (excluded, NOT counted as zero gap)")
    print(f"restricted incomplete    : {len(rows) - len(usable)}")
    print(f"instances compared       : {len(usable)}")

    if not usable:
        print("\nNo comparable instances. No gap can be stated.")
        return

    exact = sum(1 for g in gaps_s if g == 0)
    print()
    print(f"zero-gap instances       : {exact}/{len(usable)} = {exact/len(usable):.1%}")
    print()
    print("SWAP-count gap (restricted - optimal):")
    print(f"  median                 : {statistics.median(gaps_s)}")
    print(f"  mean                   : {statistics.mean(gaps_s):.4f}")
    print(f"  90th percentile        : {sorted(gaps_s)[int(0.9 * (len(gaps_s) - 1))]}")
    print(f"  worst case             : {max(gaps_s)}")
    print()
    print("Noise-weighted cost gap (restricted - optimal):")
    print(f"  median                 : {statistics.median(gaps_c):.6f}")
    print(f"  mean                   : {statistics.mean(gaps_c):.6f}")
    print(f"  worst case             : {max(gaps_c):.6f}")

    dist = {}
    for g in gaps_s:
        dist[g] = dist.get(g, 0) + 1
    print()
    print("SWAP-gap distribution:")
    for g in sorted(dist):
        bar = "#" * max(1, round(40 * dist[g] / len(usable)))
        print(f"  +{g:<3} {dist[g]:>4} ({dist[g]/len(usable):5.1%}) {bar}")

    print()
    print("Reading this honestly:")
    print(f"  Restriction returns the unrestricted optimum on {exact/len(usable):.1%} of")
    print("  these instances. That is a statement about small random CX circuits on")
    print("  5-9 qubit devices, not about the benchmark suite, and certainly not the")
    print("  withdrawn '99%+ optimality' claim, which cited no measurement at all.")
    if max(gaps_s) > 0:
        worst = max(usable, key=lambda r: r["gap_swaps"])
        print(f"  Worst case costs {worst['gap_swaps']} extra SWAP(s) on {worst['instance']}")
        print(f"  ({worst['device']}, commute={worst['commute']}).")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join("results", "restriction_gap.csv"))
    args = ap.parse_args()

    print(f"measuring restriction gap over {len(INSTANCES)} instances "
          f"(reference cap {CAP:,} states)...", flush=True)
    rows, skipped = measure()

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    if rows:
        with io.open(args.out, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print(f"\nwrote {args.out} ({len(rows)} rows)")

    summarise(rows, skipped)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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

from candor.astar import astar_route  # noqa: E402
from candor.circuit import DependencyDAG, prepare_circuit  # noqa: E402
from candor.problem import RoutingProblem  # noqa: E402

# Reuse the exact instance set and reference solver the property tests use, so the
# gap numbers and the property results describe the same population.
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
from test_properties_vs_exhaustive import (  # noqa: E402
    INSTANCES,
    exhaustive_optimum,
    replay,
)

CAP = 400_000


def pruning_strength(sample: int = 400) -> dict:
    """How much the restriction actually removes, here and on the reference device.

    A zero gap means nothing if the restriction barely prunes. This measures the
    fraction of the action set it keeps, on the small instances the gap is measured
    on and on the 68-qubit device the study actually reports, so the two can be
    compared instead of assumed equivalent.
    """
    import statistics

    kept = []
    for name, circ, hw, l2p0, commute in INSTANCES:
        dag = DependencyDAG(prepare_circuit(circ), commutative=commute)
        problem = RoutingProblem(hw, dag, beta=5.0)
        node = problem.initial_node(l2p0)
        frontier = [node]
        seen = {(node.l2p, node.done)}
        for _ in range(2):
            nxt = []
            for nd in frontier:
                if not nd.frontier:
                    continue
                u = len(problem.candidates(nd, restrict=False))
                r = len(problem.candidates(nd, restrict=True))
                if u:
                    kept.append(r / u)
                for a, b in problem.candidates(nd, restrict=False)[:6]:
                    c = problem.apply_swap(nd, a, b)
                    k = (c.l2p, c.done)
                    if k not in seen:
                        seen.add(k)
                        nxt.append(c)
            frontier = nxt[:10]
        if len(kept) > sample * 4:
            break

    out = {
        "small_kept_mean": statistics.mean(kept) if kept else float("nan"),
        "small_kept_median": statistics.median(kept) if kept else float("nan"),
        "small_states": len(kept),
    }

    # The device the study reports on.
    try:
        from candor import load_backend
        from candor.benchmarks import SUITE
        from candor.placement import greedy_placement

        hw68 = load_backend("synthetic")
        dag = DependencyDAG(prepare_circuit(SUITE["qaoa_8"]()), commutative=True)
        p68 = RoutingProblem(hw68, dag, beta=10.0)
        n68 = p68.initial_node(greedy_placement(dag, hw68))
        u = len(p68.candidates(n68, restrict=False))
        r = len(p68.candidates(n68, restrict=True))
        out.update(ref_unrestricted=u, ref_restricted=r, ref_kept=r / u if u else float("nan"))
    except Exception as exc:  # pragma: no cover
        out["ref_error"] = str(exc)
    return out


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
        # astar_route leaves swaps/swap_cost unset; replay the schedule to get the
        # cost it actually achieved under the problem's own pricing.
        if restricted.success:
            r_cost, r_swaps, r_done = replay(problem, l2p0, restricted.ops)
        else:
            r_cost = r_swaps = None
            r_done = False

        if not restricted.success or not r_done:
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
            restricted_cost=round(r_cost, 6),
            restricted_swaps=r_swaps,
            gap_cost=round(r_cost - opt_cost, 6),
            gap_swaps=r_swaps - opt_swaps,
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

    ps = pruning_strength()
    print()
    print("How hard the restriction is actually pruning:")
    print(f"  on these instances  : keeps {ps['small_kept_mean']:.1%} of the action set "
          f"(median {ps['small_kept_median']:.1%}, {ps['small_states']} states)")
    if "ref_kept" in ps:
        print(f"  on the 68q device   : keeps {ps['ref_kept']:.1%} "
              f"({ps['ref_restricted']} of {ps['ref_unrestricted']} actions at the qaoa_8 root)")

    print()
    print("Reading this honestly:")
    print(f"  Restriction returns the unrestricted optimum on {exact/len(usable):.1%} of")
    print("  these instances, in SWAP count.")
    if max(gaps_c) > 0:
        print(f"  It is NOT free in noise-weighted cost: mean gap {statistics.mean(gaps_c):.6f},")
        print(f"  worst {max(gaps_c):.6f}. Same SWAP count, slightly noisier route.")
    if "ref_kept" in ps and ps["ref_kept"] == ps["ref_kept"]:
        factor = ps["small_kept_mean"] / ps["ref_kept"] if ps["ref_kept"] else float("nan")
        print()
        print("  *** This does NOT transfer to the benchmark device. *** On these small")
        print(f"  devices the restriction keeps {ps['small_kept_mean']:.0%} of actions; on the 68-qubit")
        print(f"  device it keeps {ps['ref_kept']:.0%} - about {factor:.1f}x more aggressive. The gap was")
        print("  measured where the pruning is weakest, because that is where exhaustive")
        print("  search is tractable. A zero gap here is consistent with a real gap there,")
        print("  and says nothing either way about it.")
    print()
    print("  This is emphatically not the withdrawn '99%+ optimality' claim, which cited")
    print("  no measurement at all and was stated without any of these conditions.")
    if max(gaps_s) > 0:
        worst = max(usable, key=lambda r: r["gap_swaps"])
        print(f"  Worst SWAP gap: {worst['gap_swaps']} extra on {worst['instance']}")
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

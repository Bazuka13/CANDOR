"""Run CANDOR search variants on the 212-circuit sample and record the hand-over to greedy.

  split  the default search, only on rows that fell back in results/expanded_matrix/
  beta0  pure SWAP minimisation: every SWAP costs 1 (docs/COST_FUNCTION_EXPERIMENT.md)
  c1     the default cost with the noise-weighted heuristic (docs/C1_RESULT.md)

Each row adds what the search had done when it stopped and what greedy completion added. The
router is not changed: two functions of candor.astar are wrapped to read their arguments.

Usage: python scripts/run_search_variants.py split|beta0|c1 [--workers 5]
"""
from __future__ import annotations

import argparse, builtins, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import candor.astar as astar  # noqa: E402
from candor.verify import check_states_transpiled  # noqa: E402
from candor.pipeline import build_routed_circuit  # noqa: E402
from scripts.analyse_sabre_matrix import load  # noqa: E402
from scripts.expanded_set import check_against_committed, committed_rows, expanded_set  # noqa: E402
from scripts.run_sabre_matrix import route_row  # noqa: E402
from scripts.week3_common import CALIBRATION_SEEDS, write_csv  # noqa: E402

# id: (method, options for route(), description, output)
VARIANTS = {
    "split": ("A*-noise+comm", {}, "default search, fallback rows only", "results/fallback_analysis/handover.csv"),
    "beta0": ("A*-hop+comm", {}, "same search with every SWAP costing 1", "results/cost_function/config_beta0.csv"),
    "c1": ("A*-noise+comm", {"heuristic": "noise"}, "default cost, noise-weighted heuristic", "results/c1/config_c1.csv"),
}
_open, _seen = [], {}
_greedy_finish = astar.greedy_finish


def _recording_min(heap, key):
    _open[:] = [heap]
    return builtins.min(heap, key=key)


def _recording_greedy_finish(problem, node):
    """Measure the hand-over state, then complete the route exactly as before."""
    two_q = sum(1 << g.idx for g in problem.dag.gates if g.is2q)
    done = lambda n: (n.done & two_q).bit_count()
    swaps = lambda n: sum(op[0] == "swap" for op in problem.trace_ops(n))
    nodes = [entry[3] for entry in _open.pop()]
    furthest = max(nodes, key=lambda n: (done(n), -n.g))
    ops = _greedy_finish(problem, node)
    _seen.update(
        search_2q=done(node), search_gates=node.done.bit_count(), search_swaps=swaps(node), search_h=problem.h(node),
        greedy_2q=two_q.bit_count() - done(node), greedy_gates=problem.dag.n_gates - node.done.bit_count(),
        greedy_swaps=sum(op[0] == "swap" for op in ops),
        open_states=len(nodes), furthest_2q=done(furthest), furthest_swaps=swaps(furthest))
    return ops


astar.min, astar.greedy_finish = _recording_min, _recording_greedy_finish
COLUMNS = ("search_2q", "search_gates", "search_swaps", "search_h", "greedy_2q", "greedy_gates", "greedy_swaps",
           "open_states", "furthest_2q", "furthest_swaps")


def job(variant, index, cal):
    method, options, description, _ = VARIANTS[variant]
    _seen.clear()
    row = route_row(variant, method, description, expanded_set()[index], cal, **options)
    routed = row.pop("_routed", None)
    row.pop("runtime_s"), row.pop("wall_s")
    row["state_check"] = ""
    if routed is not None:
        res, info = routed
        if res.unitary_check == "skipped":
            row["state_check"] = check_states_transpiled(
                info["circ"], build_routed_circuit(res, info), res.l2p_init, res.l2p_final).label
        if res.fallback and _seen["search_swaps"] + _seen["greedy_swaps"] != res.swaps:
            raise AssertionError(f"hand-over split does not add up on {row['circuit']}")
    row.update({c: _seen.get(c, "") for c in COLUMNS})
    return index, cal, row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", choices=VARIANTS)
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args()
    check_against_committed()
    listed, default = committed_rows(), load("results/expanded_matrix")["qroute"]
    todo = [(i, cal) for cal in CALIBRATION_SEEDS for i, e in enumerate(listed)
            if args.variant != "split" or default[e["circuit"], cal]["fallback"] == "True"]
    t0, rows = time.perf_counter(), {}
    with ProcessPoolExecutor(args.workers) as pool:
        for done in as_completed([pool.submit(job, args.variant, i, cal) for i, cal in todo]):
            i, cal, row = done.result()
            rows[cal, i] = dict(row, group=listed[i]["group"], original_set=listed[i]["original_set"])
            if len(rows) % 20 == 0:
                print(f"  {args.variant}: {len(rows)}/{len(todo)} after {time.perf_counter() - t0:.0f} s", flush=True)
    rows = [rows[k] for k in sorted(rows)]
    if args.variant == "split":
        for r in rows:
            assert str(r["swaps"]) == default[r["circuit"], r["calibration"]]["swaps"], r["circuit"]
    write_csv(VARIANTS[args.variant][3], rows)
    bad = [r for r in rows if r["unitary_check"] != "passed" and r["state_check"] != "passed"]
    print(f"{args.variant}: {len(rows)} rows, {sum(bool(r['error']) for r in rows)} errors, "
          f"{sum(bool(r['fallback']) for r in rows)} fallbacks, {len(bad)} not verified, {time.perf_counter() - t0:.0f} s")


if __name__ == "__main__":
    main()

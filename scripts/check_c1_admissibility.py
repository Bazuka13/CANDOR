"""Is a new heuristic ever above the true remaining cost?

  --heuristic noise      the noise-weighted bound (docs/C1_RESULT.md), the default
  --heuristic remaining  the bound over all remaining gates (docs/FALLBACK_EXPERIMENT.md)

  small   200 instances on 5-9 qubit devices (those of tests/test_properties_vs_exhaustive.py),
          at beta 5 and 10. The true remaining cost is computed for EVERY reachable state by a
          backwards uniform-cost sweep over the whole state graph, with unrestricted SWAPs.
  sample  every row of the 212-circuit sample whose default search finished. The route found has
          the least cost for the restricted SWAP set, so the cost still to pay is known at each
          state along it.

Writes results/c1/admissibility.csv, or results/fallback_experiment/admissibility.csv for
"remaining", and exits with an error on any violation.
Usage: python scripts/check_c1_admissibility.py [--heuristic remaining] [--workers 4]
"""
from __future__ import annotations

import argparse, heapq, os, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.circuit import DependencyDAG, prepare_circuit  # noqa: E402
from candor.pipeline import route  # noqa: E402
from candor.problem import RoutingProblem  # noqa: E402
from scripts.analyse_sabre_matrix import load  # noqa: E402
from scripts.expanded_set import expanded_set  # noqa: E402
from scripts.week3_common import BETA, MAX_NODES, device, write_csv  # noqa: E402
from tests.test_properties_vs_exhaustive import INSTANCES  # noqa: E402

TOLERANCE, STATE_CAP = 1e-9, 400_000
OUTPUT = {"noise": "results/c1/admissibility.csv", "remaining": "results/fallback_experiment/admissibility.csv"}


def compare(rows):
    """Summary of (h, true remaining cost) pairs."""
    gaps = [h - true for h, true in rows]
    ratios = [h / true for h, true in rows if true > TOLERANCE]
    return dict(states=len(rows), violations=sum(g > TOLERANCE for g in gaps), largest_excess=max(gaps),
                states_where_h_is_exact=sum(abs(g) <= TOLERANCE for g in gaps),
                mean_h_over_true=sum(ratios) / len(ratios) if ratios else "")


def small(job):
    index, beta, heuristic = job
    name, circ, hw, l2p0, commute = INSTANCES[index]
    dag = DependencyDAG(prepare_circuit(circ), commutative=commute)
    new, old = (RoutingProblem(hw, dag, beta=beta, heuristic=h) for h in (heuristic, "hop"))
    root = new.initial_node(l2p0)
    nodes, back, todo = {(root.l2p, root.done): root}, defaultdict(list), [root]
    while todo:                                             # every reachable state
        node = todo.pop()
        for u, v in new.candidates(node, restrict=False) if node.frontier else ():
            child = new.apply_swap(node, u, v)
            key = (child.l2p, child.done)
            back[key].append(((node.l2p, node.done), child.g - node.g))
            if key not in nodes:
                nodes[key] = child
                todo.append(child)
        if len(nodes) > STATE_CAP:
            return dict(part="small", instance=name, beta=beta, outcome="too large")
    true = {}
    heap = [(0.0, k) for k, n in nodes.items() if not n.frontier]
    while heap:                                             # cost to the nearest finished state
        cost, key = heapq.heappop(heap)
        if key in true:
            continue
        true[key] = cost
        for parent, step in back[key]:
            if parent not in true:
                heapq.heappush(heap, (cost + step, parent))
    pairs = [(new.h(n), true[k]) for k, n in nodes.items()]
    drops = sum(new.h(nodes[p]) > step + new.h(nodes[k]) + TOLERANCE for k, ps in back.items() for p, step in ps)
    base = compare([(old.h(n), true[k]) for k, n in nodes.items()])
    return dict(part="small", instance=name, beta=beta, outcome="checked", **compare(pairs),
                consistency_violations=drops, old_mean_h_over_true=base["mean_h_over_true"], old_violations=base["violations"])


def sample(job):
    index, cal, heuristic = job
    entry = expanded_set()[index]
    res, info = route(entry["build"](), device(cal), method="A*-noise+comm", beta=BETA, max_nodes=MAX_NODES, verify=False,
                      heuristic="hop", merge_blocks=False)
    out = dict(part="sample", instance=f"{entry['name']} cal{cal}", beta=BETA)
    if res.fallback:
        return dict(out, outcome="search did not finish")
    new = RoutingProblem(info["hw"], info["dag"], beta=BETA, heuristic=heuristic)
    node = new.initial_node(res.l2p_init)
    path = [node] + [node := new.apply_swap(node, op[1], op[2]) for op in res.ops if op[0] == "swap"]
    assert not node.frontier and abs(node.g - res.swap_cost) < 1e-9
    old = compare([(info["problem"].h(n), node.g - n.g) for n in path])
    return dict(out, outcome="checked", **compare([(new.h(n), node.g - n.g) for n in path]),
                old_mean_h_over_true=old["mean_h_over_true"], old_violations=old["violations"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--heuristic", choices=OUTPUT, default="noise"); args = ap.parse_args()
    done = {k for k, r in load("results/expanded_matrix")["qroute"].items() if r["fallback"] == "False"}
    index = {e["name"]: i for i, e in enumerate(expanded_set())}
    with ProcessPoolExecutor(args.workers) as pool:
        a = pool.map(small, [(i, b, args.heuristic) for b in (5.0, 10.0) for i in range(len(INSTANCES))], chunksize=4)
        b = pool.map(sample, sorted((index[c], cal, args.heuristic) for c, cal in done), chunksize=2)
        rows = list(a) + list(b)
    write_csv(OUTPUT[args.heuristic], rows)
    bad = 0
    for part in ("small", "sample"):
        rs = [r for r in rows if r["part"] == part and r["outcome"] == "checked"]
        skipped = sum(r["part"] == part and r["outcome"] != "checked" for r in rows)
        n = sum(r["states"] for r in rs); v = sum(r["violations"] for r in rs); bad += v
        c = sum(r.get("consistency_violations", 0) for r in rs); bad += c
        weigh = lambda col: sum(r[col] for r in rs if r[col] != "") / sum(r[col] != "" for r in rs)
        print(f"{part}: {len(rs)} instances checked, {skipped} not checked, {n} states, {v} above the true cost, "
              f"{c} consistency violations, largest h - true = {max(r['largest_excess'] for r in rs):.2e}; "
              f"mean h/true {weigh('mean_h_over_true'):.4f} (old {weigh('old_mean_h_over_true'):.4f})")
    print("VERDICT:", "ADMISSIBLE on everything checked" if not bad else f"VIOLATED ({bad})")
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()

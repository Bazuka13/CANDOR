"""Re-compare CANDOR with exact solvers under MATCHED gate-order rules (5-7 qubits).

Why this exists. `verify_optimality.py` compared CANDOR with MQT QMAP's exact mapper and
found one instance where CANDOR used fewer SWAPs. The two were solving different problems:
QMAP keeps two-qubit gates in the order the circuit lists them, CANDOR only keeps them in
dependency order (see `scripts/diagnose_disagreement.py`). This script compares like with like
under three ordering rules, each against an exact reference:

  written     every gate in listed order            reference: QMAP, and the search below
  dependency  gates sharing a qubit stay in order    reference: the search below
  commuting   only non-commuting gates stay in order reference: the search below

The reference search is a breadth-first search over (layout, executed gates) written here. It
uses no CANDOR search, DAG or commutation code: commutation is decided by multiplying the gate
matrices. It is exact because breadth-first order visits states by SWAP count, and a state is
dropped only if the same layout was already reached, in no more SWAPs, with a superset executed.

Negative control. Agreement means little if the check could not fail, so every comparison is
repeated with the A* weight at 5.0, where the heuristic is no longer a lower bound and the
search may return too many SWAPs. The columns `control_*` record those runs.

Usage: python scripts/recheck_optimality.py [--workers 6]
"""
from __future__ import annotations

import argparse, csv, functools, itertools, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
from qiskit import QuantumCircuit  # noqa: E402
from qiskit.quantum_info import Operator  # noqa: E402

SRC = "results/optimality_check/optimality_check.csv"
OUT = "results/optimality_check/matched_order.csv"
RULES = ("written", "dependency", "commuting")
CONTROL_WEIGHT = 5.0


# ------------------------------------------------------------ independent reference
def gate_list(circ):
    return [(i.operation, tuple(circ.find_bit(q).index for q in i.qubits)) for i in circ.data]


@functools.lru_cache(maxsize=None)
def _commute(na, pa, qa, nb, pb, qb):
    qs = sorted(set(qa) | set(qb)); pos = {q: i for i, q in enumerate(qs)}
    mats = []
    for name, params, q in ((na, pa, qa), (nb, pb, qb)):
        qc = QuantumCircuit(len(qs)); getattr(qc, name)(*params, *[pos[x] for x in q])
        mats.append(Operator(qc).data)
    return bool(np.allclose(mats[0] @ mats[1], mats[1] @ mats[0], atol=1e-9))


def predecessor_masks(gates, rule):
    masks = []
    for j, (oj, qj) in enumerate(gates):
        m = 0
        for i in range(j):
            oi, qi = gates[i]
            if rule == "written":
                dep = True
            elif not set(qi) & set(qj):
                dep = False
            elif rule == "dependency":
                dep = True
            else:
                dep = not _commute(oi.name, tuple(map(float, oi.params)), qi,
                                   oj.name, tuple(map(float, oj.params)), qj)
            if dep:
                m |= 1 << i
        masks.append(m)
    return masks


def exact_min_swaps(gates, masks, edges, starts):
    adj = {(a, b) for a, b in edges} | {(b, a) for a, b in edges}
    items = [(1 << k, masks[k], q) for k, (_, q) in enumerate(gates)]
    full = (1 << len(gates)) - 1

    def settle(p, done):                     # one pass suffices: predecessors have lower index
        for bit, pre, q in items:
            if not done & bit and pre & done == pre and (len(q) == 1 or (p[q[0]], p[q[1]]) in adj):
                done |= bit
        return done

    seen, frontier, depth, visited = {}, [], 0, 0
    for p in starts:
        d = settle(p, 0); seen[p] = [d]; frontier.append((p, d))
    while frontier:
        if any(d == full for _, d in frontier):
            return depth, visited
        nxt = []
        for p, d in frontier:
            if d not in seen[p]:             # superseded by a superset at the same depth
                continue
            visited += 1
            for a, b in edges:
                q = tuple(b if x == a else a if x == b else x for x in p)
                nd = settle(q, d); have = seen.setdefault(q, [])
                if any(nd & h == nd for h in have):
                    continue
                have[:] = [h for h in have if h & nd != h] + [nd]
                nxt.append((q, nd))
        frontier, depth = nxt, depth + 1
    raise RuntimeError("disconnected device")


# ------------------------------------------------------------------------ CANDOR side
def candor_swaps(circ, hw, rule, layout, weight=1.0):
    from candor.astar import astar_route
    from candor.circuit import DependencyDAG
    from candor.problem import RoutingProblem
    from candor.verify import check_routing, check_unitary

    dag = DependencyDAG(circ, commutative=(rule == "commuting"))
    if rule == "written":                    # force listed order: each gate waits for the last
        n = dag.n_gates
        dag.preds = [[k - 1] if k else [] for k in range(n)]
        dag.pred_mask = [1 << (k - 1) if k else 0 for k in range(n)]
        dag.succ = [[k + 1] if k + 1 < n else [] for k in range(n)]
    prob = RoutingProblem(hw, dag, beta=0.0)
    r = astar_route(prob, layout, weight=weight, restrict_swaps=False, max_nodes=300_000)
    n_swaps = sum(1 for op in r.ops if op[0] == "swap")
    check_routing(prob, layout, r.ops)
    status = check_unitary(circ, prob, r.ops)
    if not (status.checked and status.equivalent):
        raise RuntimeError(f"unitary check: {status.reason}")
    return n_swaps, bool(r.optimal), bool(r.fallback)


def job(name, rule, layout_name, layout):
    from scripts.verify_optimality import instances
    n = int(name.split("@")[0].split("_")[1])
    inst = next(i for i in instances(n, n) if i["instance"] == name)
    circ, hw = inst["circuit"], inst["hw"]
    gates = gate_list(circ); masks = predecessor_masks(gates, rule)
    edges = [(int(a), int(b)) for a, b in hw.edges]
    t = time.perf_counter()
    starts = list(itertools.permutations(range(n))) if layout_name == "any" else [layout]
    ref, visited = exact_min_swaps(gates, masks, edges, starts)
    row = {"instance": name, "n_qubits": n, "rule": rule, "layout": layout_name,
           "exact_swaps": ref, "candor_swaps": "", "agree": "", "candor_optimal": "",
           "candor_fallback": "", "control_swaps": "", "control_optimal": "", "exact_states": visited,
           "exact_runtime_s": round(time.perf_counter() - t, 2)}
    if layout_name != "any":
        s, opt, fb = candor_swaps(circ, hw, rule, layout)
        cs, copt, _ = candor_swaps(circ, hw, rule, layout, weight=CONTROL_WEIGHT)
        row.update(candor_swaps=s, agree=s == ref, candor_optimal=opt, candor_fallback=fb,
                   control_swaps=cs, control_optimal=copt)
    return row


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    src = {}
    for r in csv.DictReader(open(SRC, encoding="utf-8")):
        src[r["instance"]] = r
    lay = lambda s: tuple(int(x) for x in s.split("-")) if s else None
    jobs = []
    for name, r in src.items():
        jobs.append((name, "written", "any", None))           # QMAP's actual problem
        for tag, col in (("own", "candor_own_layout"), ("qmap", "qmap_layout")):
            if lay(r[col]):
                jobs += [(name, rule, tag, lay(r[col])) for rule in RULES]
    jobs.sort(key=lambda j: -int(j[0].split("@")[0].split("_")[1]))
    rows, t0 = [], time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        futs = {ex.submit(job, *j): j for j in jobs}
        for f in as_completed(futs):
            row = f.result(); rows.append(row)
            q = src[row["instance"]]["qmap_swaps"]
            row["qmap_swaps"] = q if row["rule"] == "written" and row["layout"] != "own" else ""
            print(f"[{time.time()-t0:5.0f}s {len(rows):3d}/{len(jobs)}] {row['instance']:16s} {row['rule']:10s} "
                  f"{row['layout']:4s} exact={row['exact_swaps']} candor={row['candor_swaps']} qmap={row['qmap_swaps']}",
                  flush=True)
    rows.sort(key=lambda r: (r["instance"], RULES.index(r["rule"]), r["layout"]))
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    print("\nSUMMARY")
    for rule in RULES:
        s = [r for r in rows if r["rule"] == rule and r["layout"] != "any"]
        print(f"  CANDOR vs exact search, {rule:10s}: {sum(r['agree'] for r in s)}/{len(s)} agree, "
              f"{sum(r['candor_swaps'] > r['exact_swaps'] for r in s)} higher, "
              f"{sum(r['candor_swaps'] < r['exact_swaps'] for r in s)} lower, "
              f"{sum(r['candor_fallback'] for r in s)} fallbacks; negative control (weight {CONTROL_WEIGHT}): "
              f"{sum(r['control_swaps'] > r['exact_swaps'] for r in s)} higher, "
              f"{sum(r['control_optimal'] for r in s)} flagged optimal")
    s = [r for r in rows if r["layout"] == "any" and r["qmap_swaps"] != ""]
    print(f"  QMAP vs exact search, written order, any layout: {sum(int(r['qmap_swaps']) == r['exact_swaps'] for r in s)}/{len(s)} agree")
    s = [r for r in rows if r["layout"] == "qmap" and r["rule"] == "written"]
    print(f"  CANDOR (written order) vs QMAP, QMAP's layout: {sum(int(r['qmap_swaps']) == r['candor_swaps'] for r in s)}/{len(s)} agree")


if __name__ == "__main__":
    main()

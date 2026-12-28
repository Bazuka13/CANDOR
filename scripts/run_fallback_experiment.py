"""Run the pre-registered fallback experiment (docs/FALLBACK_EXPERIMENT.md).

  run     both searches ("hop", "remaining") on the 212-circuit sample, completing every
          unfinished one with each hand-over policy. The policy acts after the search has
          stopped, so one search serves all five. Writes results/fallback_experiment/
          config_<search>_<policy>.csv.
  timing  routing time of each configuration, end to end, one process at a time, on every
          tenth circuit and calibration sample 0. Each call adds one pass to timing.csv.
          Run it with nothing else running.

Usage: python scripts/run_fallback_experiment.py run|timing [--workers 5]
"""
from __future__ import annotations

import argparse, csv, dataclasses, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qiskit import QuantumCircuit  # noqa: E402

import candor.astar as astar  # noqa: E402
from candor.circuit import prepare_circuit  # noqa: E402
from candor.depth import depth_metrics  # noqa: E402
from candor.pipeline import build_routed_circuit, route  # noqa: E402
from candor.problem import evaluate  # noqa: E402
from candor.verify import (  # noqa: E402
    check_physical_circuit, check_routing, check_states_transpiled, check_unitary_transpiled)
from scripts.expanded_set import check_against_committed, committed_rows, expanded_set  # noqa: E402
from scripts.week3_common import BETA, CALIBRATION_SEEDS, MAX_NODES, device, write_csv  # noqa: E402

OUT = "results/fallback_experiment"
SEARCHES = ("hop", "remaining")
SETTINGS = dict(method="A*-noise+comm", region=False, beta=BETA, weight=1.0, max_nodes=MAX_NODES, merge_blocks=False)      # gate-level detection, as when it was run
_complete_greedily = astar.complete_greedily


def verify(res, info):
    """Every correctness check on one route. Raises on a failure, returns the two labels."""
    circuit, problem = info["circ"], info["problem"]
    check_routing(problem, res.l2p_init, res.ops)
    routed = build_routed_circuit(res, info)
    check_physical_circuit(routed, info["hw"], label="CANDOR")
    # A route may move idle device qubits. Track them as extra logical qubits with no gates,
    # so that the start and end positions form a complete permutation.
    swaps = [op[1:] for op in res.ops if op[0] == "swap"]
    idle = sorted({p for pair in swaps for p in pair} - set(res.l2p_init))
    start = tuple(res.l2p_init) + tuple(idle)
    end = list(start)
    for u, v in swaps:
        end = [v if p == u else u if p == v else p for p in end]
    assert tuple(end[:circuit.num_qubits]) == tuple(res.l2p_final)
    widened = QuantumCircuit(len(start))
    widened.compose(circuit, range(circuit.num_qubits), inplace=True)
    operators, states = check_unitary_transpiled(widened, routed, start, tuple(end)), None
    if operators.skipped:                               # more than 10 device qubits
        states = check_states_transpiled(widened, routed, start, tuple(end), max_qubits=24)
    final = operators if states is None else states
    if not final.verified:
        raise AssertionError(final.reason)
    return routed, operators.label, "" if states is None else states.label


def job(search, index, cal):
    entry, taken = expanded_set()[index], {}

    def complete_with_every_policy(problem, open_heap, policy):
        for name in astar.HANDOVER_POLICIES:
            start, end = _complete_greedily(problem, open_heap, name)
            swaps = lambda node: sum(op[0] == "swap" for op in problem.trace_ops(node))
            done = problem.gates_done(start)
            taken[name] = problem.trace_ops(end), dict(
                search_2q=done, search_swaps=swaps(start), greedy_2q=len(problem.two_qubit_gates) - done,
                greedy_swaps=swaps(end) - swaps(start), open_states=len(open_heap))
        return start, end

    astar.complete_greedily = complete_with_every_policy
    base, info = route(entry["build"](), device(cal), heuristic=search, verify=False, **SETTINGS)
    problem, out, checked = info["problem"], {}, {}
    for policy in astar.HANDOVER_POLICIES:
        ops, handed = taken.get(policy, (base.ops, {}))
        key = tuple(ops)
        if key not in checked:                      # two policies can give the same route
            m = evaluate(info["hw"], info["dag"], base.l2p_init, ops, beta=BETA)
            res = dataclasses.replace(base, ops=ops, swaps=m["swaps"], swap_cost=m["swap_cost"], esp=m["esp"], l2p_final=m["l2p_final"])
            routed, unitary, states = verify(res, info)
            checked[key] = dict(swaps=res.swaps, noise_cost=round(res.swap_cost, 6), esp=round(res.esp, 10), physical_check="passed",
                                unitary_transpiled_check=unitary, state_check=states, **depth_metrics(routed))
        if handed and handed["search_swaps"] + handed["greedy_swaps"] != checked[key]["swaps"]:
            raise AssertionError(f"hand-over split does not add up on {entry['name']}")
        out[policy] = dict(
            configuration=f"{search}_{policy}", heuristic=search, handover=policy, method=base.method, circuit=entry["name"],
            family=entry["family"], n_qubits=entry["n"], circuit_seed=entry["seed"], calibration=cal, n_2q=len(problem.two_qubit_gates),
            trivial=not problem.two_qubit_gates, fallback=bool(base.fallback), expanded=base.nodes_expanded, generated=base.nodes_generated,
            **checked[key], layout=",".join(map(str, base.l2p_init)),
            **{c: handed.get(c, "") for c in ("search_2q", "search_swaps", "greedy_2q", "greedy_swaps", "open_states")})
    return search, index, cal, out


def run(workers):
    listed, t0 = committed_rows(), time.perf_counter()
    rows = {(s, p): {} for s in SEARCHES for p in astar.HANDOVER_POLICIES}
    todo = [(s, i, cal) for s in SEARCHES for cal in CALIBRATION_SEEDS for i in range(len(listed))]
    done, partial = [], f"{OUT}/partial.jsonl"          # finished rows survive an interrupted run
    if os.path.exists(partial):
        with open(partial, encoding="utf-8") as f:
            done = [json.loads(line) for line in f]
    left = sorted(set(todo) - {tuple(d[:3]) for d in done}, key=todo.index)
    with open(partial, "a", encoding="utf-8") as f, ProcessPoolExecutor(workers) as pool:
        for future in as_completed([pool.submit(job, *t) for t in left]):
            if future.exception():                      # any failed check stops the run
                pool.shutdown(wait=False, cancel_futures=True)
            done.append(future.result())
            f.write(json.dumps(done[-1]) + "\n"); f.flush()
            if len(done) % 40 == 0:
                print(f"  {len(done)}/{len(todo)} after {time.perf_counter() - t0:.0f} s", flush=True)
    for search, i, cal, out in done:
        for policy, row in out.items():
            rows[search, policy][cal, i] = dict(row, group=listed[i]["group"], original_set=listed[i]["original_set"])
    for (search, policy), found in rows.items():
        ordered = [found[k] for k in sorted(found)]
        write_csv(f"{OUT}/config_{search}_{policy}.csv", ordered)
        print(f"{search:9s} {policy:12s} {len(ordered)} rows, {sum(r['fallback'] for r in ordered)} fallbacks, "
              f"{sum(r['unitary_transpiled_check'] == 'passed' for r in ordered)} by operator, "
              f"{sum(r['state_check'] == 'passed' for r in ordered)} by states")
    os.remove(partial)
    print(f"done after {time.perf_counter() - t0:.0f} s")


def timing():
    chosen, rows, path = [(i, e) for i, e in enumerate(expanded_set()) if i % 10 == 0], [], f"{OUT}/timing.csv"
    earlier = list(csv.DictReader(open(path, newline="", encoding="utf-8"))) if os.path.exists(path) else []
    number = 1 + max((int(r["pass"]) for r in earlier), default=0)
    configurations = [(s, p) for s in SEARCHES for p in astar.HANDOVER_POLICIES]
    route(chosen[0][1]["build"](), device(0), **SETTINGS)                       # warm up imports and caches
    for turn, (i, entry) in enumerate(chosen):
        shift = turn % len(configurations)              # no configuration always goes first
        for search, policy in configurations[shift:] + configurations[:shift]:
            res, _ = route(entry["build"](), device(0), heuristic=search, handover=policy, verify=False, **SETTINGS)
            rows.append({"pass": number} | dict(heuristic=search, handover=policy, circuit=entry["name"], calibration=0, fallback=res.fallback,
                             expanded=res.nodes_expanded, swaps=res.swaps, runtime_s=round(res.runtime, 4)))
    rows.sort(key=lambda r: (SEARCHES.index(r["heuristic"]), astar.HANDOVER_POLICIES.index(r["handover"])))
    write_csv(path, earlier + rows)
    base = sum(r["runtime_s"] for r in rows if (r["heuristic"], r["handover"]) == ("hop", "lowest-h"))
    for s, p in configurations:
        total = sum(r["runtime_s"] for r in rows if (r["heuristic"], r["handover"]) == (s, p))
        print(f"{s:9s} {p:12s} {total:7.2f} s  {total / base:.3f} x")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=("run", "timing"))
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args()
    check_against_committed()
    run(args.workers) if args.part == "run" else timing()

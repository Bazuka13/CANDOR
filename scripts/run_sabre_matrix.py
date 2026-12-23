"""Run the SABRE comparison matrix of docs/SABRE_COMPARISON_PLAN.md.

Five configurations over the Week 3 benchmark set. The plan is the only source of the
design; this script adds no configuration and changes no routing code. Every router is
called through `qroute.pipeline.route`, which verifies each result, so no row here is
reported on a different footing from any other (KNOWN_ISSUES K-7).

Checkpointing: one CSV per configuration, written as soon as that configuration
finishes, plus a progress file naming the configurations already done. Re-running skips
whatever is already complete, so a crash loses at most one configuration.

Usage:
    python scripts/run_sabre_matrix.py [--out results/sabre_matrix] [--force]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from typing import Any, Dict, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qroute.circuit import DependencyDAG, prepare_circuit  # noqa: E402
from qroute.depth import depth_metrics  # noqa: E402
from qroute.pipeline import build_routed_circuit, route  # noqa: E402
from scripts.week3_common import (  # noqa: E402
    BETA,
    CALIBRATION_SEEDS,
    MAX_NODES,
    benchmark_set,
    commuting_fraction,
    device,
    n_2q_gates,
    write_csv,
)

# The five configurations, in the plan's own lettering. (e) LightSABRE is absent
# because SabreSwap IS LightSABRE in Qiskit 2.6.1, so it is not separately runnable
# (plan section 1).
CONFIGURATIONS = [
    ("a", "Qiskit-Sabre-L1", "SABRE default, optimization level 1, Qiskit's own layout"),
    ("b", "Qiskit-Sabre", "SABRE level 0, QRoute's placement, heuristic basic"),
    ("b-decay", "Qiskit-Sabre-L0-decay", "SABRE level 0, QRoute's placement, heuristic decay"),
    ("c", "Qiskit-Sabre-L0-ownlayout", "SABRE level 0, SABRE's reverse-traversal layout"),
    ("d", "A*-noise+comm", "QRoute using the layout from configuration (c)"),
    # QRoute with its own greedy placement. Not one of the plan's lettered SABRE
    # configurations, but every comparison pair in plan section 2.1 except
    # (b)-vs-(b-decay), (b-decay)-vs-(c) and (c)-vs-(a) is measured against it, so the
    # matrix cannot be analysed without it. Identical settings to the Week 3
    # benchmark set, which lets the column be cross-checked against
    # results/week3/benchmark_set.csv.
    ("qroute", "A*-noise+comm", "QRoute with its own greedy interaction-graph placement"),
]


def _routed_2q_count(res, info) -> int:
    """Two-qubit gate count of the ROUTED circuit, SWAPs expanded as the router left them."""
    qc = info.get("routed_qc")
    if qc is None:
        qc = build_routed_circuit(res, info)
    return sum(1 for inst in qc.data if len(inst.qubits) == 2)


def run_configuration(config_id: str, method: str, description: str) -> List[Dict[str, Any]]:
    """Route every circuit-device pair under one configuration.

    A pair that raises is recorded with its error and `ok=False`; it is never dropped,
    because a silently shorter denominator is how a comparison lies.
    """
    from qroute.qiskit_bench import sabre_reverse_traversal_layout

    rows: List[Dict[str, Any]] = []
    entries = benchmark_set()
    total = len(entries) * len(CALIBRATION_SEEDS)
    done = 0

    for cal in CALIBRATION_SEEDS:
        hw = device(cal)
        for e in entries:
            circ = e["build"]()
            prepared = prepare_circuit(circ)
            n2q = n_2q_gates(circ)
            row: Dict[str, Any] = dict(
                configuration=config_id,
                config_description=description,
                method=method,
                circuit=e["name"],
                family=e["family"],
                n_qubits=e["n"],
                circuit_seed=e["seed"],
                calibration=cal,
                n_2q=n2q,
                trivial=(n2q == 0),
                commuting_fraction=round(commuting_fraction(circ), 6),
            )
            done += 1

            try:
                kwargs: Dict[str, Any] = {}
                if config_id == "d":
                    # Configuration (d) is QRoute handed configuration (c)'s layout.
                    # Recomputed here with the same seed (c) uses, so the two columns
                    # genuinely share one placement.
                    kwargs["initial_layout"] = sabre_reverse_traversal_layout(
                        prepared, hw, seed=42
                    )

                t0 = time.perf_counter()
                res, info = route(
                    circ,
                    hw,
                    method=method,
                    region=False,
                    beta=BETA,
                    weight=1.0,
                    max_nodes=MAX_NODES,
                    verify=True,
                    measure_memory=False,
                    **kwargs,
                )
                wall = time.perf_counter() - t0

                row.update(
                    ok=res.success,
                    fallback=bool(res.fallback),
                    unitary_check=res.unitary_check,
                    swaps=res.swaps if res.success else None,
                    noise_cost=round(res.swap_cost, 6) if res.success else None,
                    esp=round(res.esp, 10) if res.success else None,
                    expanded=res.nodes_expanded,
                    generated=res.nodes_generated,
                    runtime_s=round(res.runtime, 4),
                    wall_s=round(wall, 4),
                    note=res.note,
                    error="",
                )
                if res.success:
                    row.update(depth_metrics(build_routed_circuit(res, info)))
                    row["n_2q_routed"] = _routed_2q_count(res, info)
                    row["layout"] = ",".join(str(p) for p in res.l2p_init)
                else:
                    row.update(depth=None, depth_2q=None, depth_2q_cx=None,
                               n_2q_routed=None, layout="")

            except Exception as exc:  # noqa: BLE001 - the error is the datum here
                row.update(
                    ok=False, fallback=None, unitary_check="error", swaps=None,
                    noise_cost=None, esp=None, expanded=None, generated=None,
                    runtime_s=None, wall_s=None, note="", depth=None, depth_2q=None,
                    depth_2q_cx=None, n_2q_routed=None, layout="",
                    error=f"{type(exc).__name__}: {exc}",
                )
                print(f"    ERROR {e['name']} cal{cal}: {type(exc).__name__}: {exc}",
                      flush=True)
                traceback.print_exc(limit=3)

            rows.append(row)
            print(f"  [{done:3d}/{total}] cal{cal} {e['name']:16s} "
                  f"ok={row['ok']!s:5s} fb={row['fallback']!s:5s} "
                  f"swaps={row['swaps']!s:5s} depth={row['depth']!s:5s} "
                  f"{row['unitary_check']}", flush=True)

    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/sabre_matrix")
    ap.add_argument("--force", action="store_true",
                    help="Re-run configurations that already have a CSV.")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    progress_path = os.path.join(args.out, "checkpoint.json")
    progress: Dict[str, Any] = {"completed": [], "qiskit_version": None}
    if os.path.exists(progress_path) and not args.force:
        with open(progress_path, encoding="utf-8") as f:
            progress = json.load(f)

    import qiskit
    progress["qiskit_version"] = qiskit.__version__

    t_start = time.perf_counter()
    for config_id, method, description in CONFIGURATIONS:
        csv_path = os.path.join(args.out, f"config_{config_id}.csv")
        if config_id in progress["completed"] and os.path.exists(csv_path) and not args.force:
            print(f"=== configuration ({config_id}) already complete, skipping ===",
                  flush=True)
            continue

        print(f"\n=== configuration ({config_id}): {method} ===")
        print(f"    {description}", flush=True)
        rows = run_configuration(config_id, method, description)
        write_csv(csv_path, rows)

        n_err = sum(1 for r in rows if r["error"])
        n_ok = sum(1 for r in rows if r["ok"])
        print(f"    wrote {len(rows)} rows to {csv_path} "
              f"({n_ok} ok, {n_err} errored)", flush=True)

        if config_id not in progress["completed"]:
            progress["completed"].append(config_id)
        progress[f"config_{config_id}"] = {
            "method": method,
            "description": description,
            "rows": len(rows),
            "ok": n_ok,
            "errored": n_err,
            "elapsed_s": round(time.perf_counter() - t_start, 1),
        }
        with open(progress_path, "w", encoding="utf-8") as f:
            json.dump(progress, f, indent=2)

    print(f"\ntotal elapsed: {time.perf_counter() - t_start:.0f} s")


if __name__ == "__main__":
    main()

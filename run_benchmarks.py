"""Batch Benchmark Runner and Performance Visualizer.

Executes routing algorithms across the standard benchmark suite, including
CANDOR algorithms (A*-noise+comm, A*-noise, A*-hop+comm, A*-hop, Greedy, BFS) and
Qiskit's built-in transpiler routing passes (Qiskit-Sabre, Qiskit-Lookahead-L1),
plus CANDOR's own randomized trial baseline (CANDOR-Randomized).

Measures:
- Circuit Depth
- SWAP Gate Overhead
- Noise-Weighted SWAP Cost (1 + beta * eps)
- Estimated Success Probability (ESP = prod(1 - error))
- Search Nodes Expanded & Generated
- Execution Runtime & Peak Heap Memory

Saves quantitative results to CSV and comparative charts to PNG.

Usage:
    python run_benchmarks.py --backend synthetic --beta 10.0 --out results
    python run_benchmarks.py --backend synthetic --methods A*-noise+comm Qiskit-Sabre CANDOR-Randomized
"""

from __future__ import annotations
import argparse
import os
from typing import Any, Dict, List

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from candor import load_backend, route, METHODS
from candor.pipeline import build_routed_circuit
from candor.depth import depth_metrics
from candor.benchmarks import SUITE
from candor.problem import RouteResult


def build_row(
    cname: str,
    method_name: str,
    res: RouteResult,
    info: Dict[str, Any],
) -> Dict[str, Any]:
    """Build one results row from a routing result.

    Always emits the `fallback` and `unitary_check` columns, so a greedy
    completion can never be read as a search result (KNOWN_ISSUES K-3) and a
    skipped unitary check can never be read as a pass (K-6).
    """
    # One depth scheme for every method (K-10). Both the Qiskit and the CANDOR path
    # go through build_routed_circuit and then the same ASAP layering, rather than
    # Qiskit reporting transpiled.depth() and CANDOR reporting something computed
    # here. info["depth"] is deliberately ignored; see candor/depth.py.
    if res.success:
        metrics = depth_metrics(build_routed_circuit(res, info))
    else:
        metrics = {"depth": 0, "depth_2q": 0, "depth_2q_cx": 0}

    row: Dict[str, Any] = {
        "circuit": cname,
        "method": method_name,
        "ok": res.success,
        "fallback": res.fallback,
        "unitary_check": res.unitary_check,
        "swaps": res.swaps,
        "depth": metrics["depth"],
        "depth_2q": metrics["depth_2q"],
        "depth_2q_cx": metrics["depth_2q_cx"],
        "noise_cost": round(res.swap_cost, 3),
        "esp": res.esp,
        "expanded": res.nodes_expanded,
        "generated": res.nodes_generated,
        "runtime_s": round(res.runtime, 4),
        "mem_kb": round(res.peak_mem_kb, 1),
        "note": res.note,
    }
    if not res.success:
        row.update(swaps=None, depth=None, depth_2q=None, depth_2q_cx=None,
                   noise_cost=None, esp=None)
    return row


def run_pass(
    hw: Any,
    args: Any,
    methods: List[str],
    *,
    measure_memory: bool,
    with_fidelity: bool,
    label: str,
) -> List[Dict[str, Any]]:
    """Run the whole suite once, either traced or untraced (KNOWN_ISSUES K-12).

    `tracemalloc` hooks every allocation, so a traced pass cannot report an honest
    runtime. Keeping the pass as a unit, rather than toggling tracing per row, is
    what makes `runtime_s` and `mem_kb` attributable to known conditions.

    Args:
        measure_memory: run under tracemalloc. Populates `mem_kb` and inflates
            `runtime_s`.
        with_fidelity: run Aer noisy simulation. Skipped on a memory-only pass,
            where it would dominate the runtime without affecting allocation counts.
        label: recorded in `timing_source` so each row states how it was measured.
    """
    rows: List[Dict[str, Any]] = []
    for cname, make_circuit in SUITE.items():
        circ = make_circuit()
        for method_name in methods:
            try:
                res, info = route(
                    circ,
                    hw,
                    method=method_name,
                    beta=args.beta,
                    weight=args.weight,
                    max_nodes=args.max_nodes,
                    # time_limit deliberately not passed: it is inert (K-24, K-29).
                    # results.csv is a record made with gate-level detection (docs/DECISIONS.md D-95).
                    merge_blocks=False,
                    measure_memory=measure_memory,
                )
                row = build_row(cname, method_name, res, info)
                row["timing_source"] = "traced" if measure_memory else "untraced"
                if not measure_memory:
                    # Untraced: peak_mem_kb is 0.0 because nothing measured it, which
                    # would read as "used no memory". Leave it empty instead.
                    row["mem_kb"] = None
                depth = row["depth"] or 0

                if with_fidelity and res.success and circ.num_qubits <= 10:
                    attach_fidelity(row, info["circ"], res, info)
                    if row["sim_fidelity_note"]:
                        print(
                            f"[{cname:7s}] {method_name:18s} | fidelity "
                            f"{row['sim_fidelity_note']}"
                        )

                rows.append(row)
                print(
                    f"[{cname:7s}] {method_name:18s} | Success={str(res.success):5s} | "
                    f"SWAPs={str(res.swaps):3s} | Depth={depth:3d} | ESP={res.esp:.4f} | "
                    f"Time={res.runtime:.3f}s [{label}]"
                )
            except Exception as e:
                print(f"[{cname:7s}] {method_name:18s} | FAILED: {e}")
    return rows


def attach_fidelity(
    row: Dict[str, Any],
    original: Any,
    res: RouteResult,
    info: Dict[str, Any],
    *,
    layout: Any = None,
    shots: int = 8192,
) -> Dict[str, Any]:
    """Add the noisy-simulation fidelity to a row, without ever dropping the row.

    At v0.1-baseline the fidelity call sat inside the same `try` as the row
    build, so one IndexError removed the entire row from results.csv
    (KNOWN_ISSUES K-2). The column is always written: a float on success, None
    with an explanatory note when the fidelity cannot be computed.
    """
    from candor.quantum_eval import FidelityUnavailable, noisy_fidelity

    l2p_final = res.l2p_final if layout is None else layout
    try:
        row["sim_fidelity"] = noisy_fidelity(
            original,
            build_routed_circuit(res, info),
            l2p_final,
            info["hw"],
            shots=shots,
        )
        row["sim_fidelity_note"] = ""
    except FidelityUnavailable as e:
        row["sim_fidelity"] = None
        row["sim_fidelity_note"] = f"unavailable: {e}"
    except Exception as e:  # simulator or memory failure: report, do not drop
        row["sim_fidelity"] = None
        row["sim_fidelity_note"] = f"{type(e).__name__}: {e}"
    return row


def main() -> None:
    parser = argparse.ArgumentParser(description="CANDOR: Benchmark routing methods against Qiskit Transpiler.")
    parser.add_argument("--backend", default="synthetic", help="Hardware backend ('synthetic', 'fake_brisbane')")
    parser.add_argument("--beta", type=float, default=10.0, help="Coupler error penalty multiplier beta")
    parser.add_argument("--weight", type=float, default=1.0, help="Weighted-A* factor w")
    parser.add_argument("--max-nodes", type=int, default=20000, help="Search node budget")
    parser.add_argument(
        "--time-limit", type=float, default=None,
        help=(
            "INERT. No search is clock-bounded any more (K-24, K-29): a wall-clock "
            "bound makes the routing result depend on machine speed. Use --max-nodes. "
            "Accepted so older invocations do not break; a notice is printed if given."
        ),
    )
    parser.add_argument("--methods", nargs="*", default=None, help="Subset of methods to benchmark (defaults to all)")
    parser.add_argument("--fidelity", action="store_true", help="Run Aer noisy simulator to compute Hellinger fidelity")
    parser.add_argument(
        "--profile",
        choices=("timing", "memory", "both"),
        default="both",
        help=(
            "Which cost to measure (KNOWN_ISSUES K-12). tracemalloc instruments every "
            "allocation, so one pass cannot report an honest runtime and an honest peak "
            "memory at once. 'timing': one untraced pass, mem_kb empty. 'memory': one "
            "traced pass, runtime_s inflated. 'both' (default): two separate passes, "
            "runtime_s from the untraced one and mem_kb from the traced one."
        ),
    )
    parser.add_argument("--out", default="results", help="Output directory for CSV and plots")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    hw = load_backend(args.backend)
    active_methods = args.methods if args.methods else list(METHODS.keys())
    print(f"Target Hardware: {hw.name} | Qubits: {hw.n} | Mean Coupler Error: {hw.mean_error():.4f}")
    print(f"Evaluating Methods: {active_methods}")
    if args.time_limit is not None:
        print(
            f"NOTICE: --time-limit {args.time_limit} was given and is IGNORED. No search "
            "is bounded by the clock any more (K-24, K-29); use --max-nodes instead."
        )
    print(f"Profile mode: {args.profile}"
          + ("  (timing untraced, memory from a separate pass)" if args.profile == "both"
             else "  (runtime_s is inflated by tracemalloc)" if args.profile == "memory"
             else "  (no memory figures; runtime_s is untraced)"))

    rows = run_pass(
        hw, args, active_methods,
        measure_memory=(args.profile == "memory"),
        with_fidelity=args.fidelity,
        label="timing" if args.profile != "memory" else "memory",
    )

    if args.profile == "both":
        # A SECOND, SEPARATE pass for memory (K-12). tracemalloc instruments every
        # allocation, so a row cannot carry an honest runtime and an honest peak
        # memory at the same time. The timing pass above ran untraced; this one
        # runs traced and contributes only mem_kb. Fidelity is skipped here: it is
        # a property of the routed circuit, already measured, and Aer dominates the
        # runtime of a pass that is only after allocation counts.
        print()
        print("=== second pass: memory (tracemalloc on; runtimes here are discarded) ===")
        mem_rows = run_pass(
            hw, args, active_methods,
            measure_memory=True, with_fidelity=False, label="memory",
        )
        mem_by_key = {(r["circuit"], r["method"]): r["mem_kb"] for r in mem_rows}
        for row in rows:
            row["mem_kb"] = mem_by_key.get((row["circuit"], row["method"]))

    df = pd.DataFrame(rows)
    csv_path = os.path.join(args.out, "results.csv")
    df.to_csv(csv_path, index=False)
    print(f"\nSaved benchmark results to {csv_path}")

    # 1. Comprehensive comparative plot
    plot_methods = [m for m in active_methods if m in df["method"].unique()]
    metrics = [
        ("noise_cost", "Noise-Weighted Cost (Lower is Better)"),
        ("esp", "Estimated Success Probability (Higher is Better)"),
        ("depth", "Circuit Depth (Lower is Better)"),
        ("runtime_s", "Execution Runtime [Seconds, Log Scale]"),
    ]
    fig, axs = plt.subplots(2, 2, figsize=(15, 9), dpi=200)
    for ax, (col, title) in zip(axs.ravel(), metrics):
        pivot = df.pivot(index="circuit", columns="method", values=col)[plot_methods]
        pivot.plot.bar(ax=ax, logy=(col == "runtime_s"), rot=15)
        ax.set_title(title, fontweight="bold", fontsize=11)
        ax.set_xlabel("")
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.legend(frameon=True, fontsize=8)

    plt.tight_layout()
    chart_path = os.path.join(args.out, "comparison.png")
    plt.savefig(chart_path)
    print(f"Saved comparative chart to {chart_path}")

    # 2. Focused CANDOR vs Qiskit Transpiler Head-to-Head plot
    # Head-to-head figure. 'Qiskit-Sabre' is the fair protocol (level 0, layout
    # matched to CANDOR); 'Qiskit-Sabre-L1' is Qiskit's own default settings,
    # shown as a separate labelled column so the effect of the fairness change
    # is visible rather than hidden (KNOWN_ISSUES K-9).
    FOCUS_COLOURS = {
        "A*-noise+comm": "#10B981",
        "Qiskit-Sabre": "#3B82F6",
        "Qiskit-Sabre-L1": "#93C5FD",
        "CANDOR-Randomized": "#8B5CF6",
    }
    qiskit_focus = [m for m in FOCUS_COLOURS if m in df["method"].unique()]
    if len(qiskit_focus) >= 2:
        fig2, (ax_esp, ax_depth) = plt.subplots(1, 2, figsize=(14, 5), dpi=200)
        
        # ESP comparison
        pivot_esp = df.pivot(index="circuit", columns="method", values="esp")[qiskit_focus]
        pivot_esp.plot.bar(ax=ax_esp, rot=15, color=[FOCUS_COLOURS[m] for m in qiskit_focus])
        ax_esp.set_title("Fidelity Advantage: Estimated Success Probability (ESP)", fontweight="bold", fontsize=11)
        ax_esp.set_ylabel("ESP (Product of 1 - error)")
        ax_esp.grid(True, linestyle=":", alpha=0.6)
        ax_esp.legend(frameon=True, fontsize=9)

        # Depth comparison
        pivot_depth = df.pivot(index="circuit", columns="method", values="depth")[qiskit_focus]
        pivot_depth.plot.bar(ax=ax_depth, rot=15, color=[FOCUS_COLOURS[m] for m in qiskit_focus])
        ax_depth.set_title("Depth Reduction: Commutativity DAG Optimization", fontweight="bold", fontsize=11)
        ax_depth.set_ylabel("Circuit Gate Depth (Lower is Better)")
        ax_depth.grid(True, linestyle=":", alpha=0.6)
        ax_depth.legend(frameon=True, fontsize=9)

        plt.tight_layout()
        qiskit_chart_path = os.path.join(args.out, "qiskit_comparison.png")
        plt.savefig(qiskit_chart_path)
        print(f"Saved Qiskit head-to-head comparison chart to {qiskit_chart_path}")


if __name__ == "__main__":
    main()

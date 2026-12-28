"""Verify CANDOR's optimality claim against an independent exact solver (MQT QMAP).

`docs/ADMISSIBILITY.md` argues that CANDOR's heuristic is admissible. The argument is
checked in this repository only against a reference search written in this repository
(`tests/test_properties_vs_exhaustive.py`), which shares the state-space code: a shared
misconception about the state space would not be caught. This script closes that gap by
comparing against **MQT QMAP's exact mapper** (SMT-based, `mqt.qmap.sc.map_` with
`Method.exact`), which shares no code with CANDOR.

MATCHING THE COST MODELS
------------------------
QMAP's exact mapper minimises **SWAP count** under a unit cost model. CANDOR minimises
`1 + beta * eps`. These are different objectives and are not comparable as they stand, so
CANDOR is run at **beta = 0**, which makes its cost pure SWAP count. A comparison at
beta = 10 would be meaningless and is never produced by this script.

MATCHING THE INITIAL LAYOUT
---------------------------
There is a second mismatch the task's cost-model fix does not cover, and it decides how the
numbers must be read. QMAP's exact mapper searches over the **initial layout as well as the
routing**; its `Configuration.initial_layout` field does not constrain it (checked by running
it under each `InitialLayout` setting and getting the same answer). CANDOR routes from a fixed
initial placement.

So the script runs two comparisons per instance:

  own-layout    CANDOR from its own greedy interaction-graph placement, against QMAP.
                CANDOR exceeding QMAP here is EXPECTED and is not a defect: the gap measures
                layout plus routing, and only QMAP searched the layout.

  fixed-layout  QMAP's chosen initial layout is read back off the mapped circuit and handed
                to CANDOR via `route(initial_layout=...)`, so both route from the same layout.
                CANDOR returning MORE SWAPs here, while its own `optimal` flag is True, is a
                confirmed bug in the search.

GATE ORDER IS NOT MATCHED HERE
------------------------------
QMAP keeps the two-qubit gates in the order the circuit lists them; CANDOR keeps only the order
dependencies force. CANDOR can therefore correctly return FEWER SWAPs than QMAP's exact minimum,
so a lower count here is not a win and an equal one is not by itself proof of optimality.
`scripts/recheck_optimality.py` is the comparison under matched rules.

COMMUTATION
-----------
Every instance is run twice, with the commutation-aware dependency graph ENABLED
(`A*-noise+comm`) and DISABLED (`A*-noise`). If the flag is sound with commutation off and
wrong with it on, the problem is localised to the relaxed state space, and the summary says so
in as many words.

A timeout is reported as a timeout. It is never reported as agreement.

Usage:
    python scripts/verify_optimality.py                     # full set
    python scripts/verify_optimality.py --timeout 120       # seconds per QMAP instance
    python scripts/verify_optimality.py --max-qubits 8      # stop before the slow end
    python scripts/verify_optimality.py --out results/optimality_check

Requires `mqt.qmap` (recorded in requirements.lock.txt as a dev dependency; it is NOT
installed into the pinned environment, which reproduce.sh verifies package-for-package).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qiskit import transpile  # noqa: E402

from candor.benchmarks import ghz, qaoa_maxcut, qft, random_cx  # noqa: E402
from candor.hardware import Hardware, grid, line  # noqa: E402
from candor.pipeline import route  # noqa: E402

# QMAP's exact mapper refuses CANDOR's native basis: `rzz`, `cp` and `cz` come back as
# "gates with more than one control". A comparison in which the two tools route DIFFERENT
# gate sets would be worthless, so every instance is decomposed once, to a basis both
# accept, and that one circuit is given to both. The cost is stated in
# docs/OPTIMALITY_CHECK.md: with rzz decomposed into cx-rz-cx, CANDOR's commutation
# relaxation works on CX role rules rather than on diagonal-gate commutation, so the
# commutation-on/off contrast here is weaker than in the study's own runs.
COMPARISON_BASIS = ["cx", "rz", "sx", "x"]


def prepare_for_comparison(circ):
    """One circuit, in a basis both tools accept, routed by both."""
    return transpile(circ.remove_final_measurements(inplace=False),
                     basis_gates=COMPARISON_BASIS, optimization_level=0)

BETA = 0.0          # pure SWAP count; see the module docstring
WEIGHT = 1.0        # admissible
# Generous for 5-10 qubits and still a bound: a run that exhausts it falls back to
# greedy, which is recorded as a fallback and never as an A* result.
MAX_NODES = 300_000
OUT_DIR = "results/optimality_check"


# ---------------------------------------------------------------------------
# Instances: the existing benchmark families, 5 to 10 qubits
# ---------------------------------------------------------------------------

def devices_for(n: int) -> List[Tuple[str, Hardware]]:
    """Devices with EXACTLY n physical qubits.

    Exactly n matters twice over. It keeps the exact solver from searching over qubit
    subsets on top of permutations, and it makes the two tools face the identical
    architecture. The study's own 68-qubit heavy-hex device is far beyond any exact
    solver, which is why this check runs on small topologies and says so.
    """
    out: List[Tuple[str, Hardware]] = [(f"line_{n}", line(n, seed=1))]
    shapes = {6: (2, 3), 8: (2, 4), 9: (3, 3), 10: (2, 5)}
    if n in shapes:
        r, c = shapes[n]
        out.append((f"grid_{r}x{c}", grid(r, c, seed=3)))
    return out


def instances(min_q: int, max_q: int) -> List[Dict[str, Any]]:
    """Benchmark-family circuits of 5 to 10 qubits, each on every device of its width."""
    families = {
        # degree 3 needs n*d even, so odd widths use degree 2. Recorded here rather
        # than silently skipped: the qaoa rows at odd n are a sparser interaction graph.
        "qaoa": lambda n: qaoa_maxcut(n, p=1, degree=3 if n % 2 == 0 else 2, seed=1),
        "qft": qft,
        "ghz": ghz,
        "rand": lambda n: random_cx(n, depth=6, seed=1),
    }
    out = []
    for n in range(min_q, max_q + 1):
        for fam, make in families.items():
            circ = prepare_for_comparison(make(n))
            for dev_name, hw in devices_for(n):
                out.append({
                    "instance": f"{fam}_{n}@{dev_name}",
                    "family": fam,
                    "n_qubits": n,
                    "device": dev_name,
                    "circuit": circ,
                    "n_2q": sum(1 for inst in circ.data if len(inst.qubits) == 2),
                    "hw": hw,
                })
    return out


# ---------------------------------------------------------------------------
# The independent solver
# ---------------------------------------------------------------------------

def qmap_exact(circ, hw: Hardware, timeout_s: float) -> Dict[str, Any]:
    """Run QMAP's exact mapper and return its SWAP count and chosen initial layout.

    The returned `l2p` is CANDOR's convention (logical -> physical). QMAP reports
    `initial_layout` the other way round, as device qubit -> circuit qubit, so it is
    inverted here. Verified against a hand-checked 4-qubit instance before use.
    """
    from mqt.core.plugins.qiskit import qiskit_to_mqt
    from mqt.qmap import sc

    coupling = set()
    for u, v in hw.edges:
        coupling.add((int(u), int(v)))
        coupling.add((int(v), int(u)))

    cfg = sc.Configuration()
    cfg.method = sc.Method.exact
    cfg.timeout = int(timeout_s * 1000)   # QMAP takes milliseconds
    cfg.use_subsets = False               # the architecture is already sized to the circuit
    cfg.post_mapping_optimizations = False
    cfg.pre_mapping_optimizations = False

    t0 = time.perf_counter()
    try:
        mapped, res = sc.map_(qiskit_to_mqt(circ), sc.Architecture(hw.n, coupling), cfg)
    except Exception as exc:                                  # pragma: no cover
        return {"swaps": None, "l2p": None, "timeout": False, "runtime_s": time.perf_counter() - t0,
                "error": f"{type(exc).__name__}: {exc}"}
    runtime = time.perf_counter() - t0

    if res.timeout:
        # A timeout is a timeout. Never an agreement, never a zero.
        return {"swaps": None, "l2p": None, "timeout": True, "runtime_s": runtime, "error": ""}

    phys_to_log = dict(mapped.initial_layout.items())
    l2p: List[Optional[int]] = [None] * circ.num_qubits
    for phys, log in phys_to_log.items():
        if 0 <= int(log) < circ.num_qubits:
            l2p[int(log)] = int(phys)
    layout = None if any(p is None for p in l2p) else tuple(int(p) for p in l2p)

    return {"swaps": int(res.output.swaps), "l2p": layout, "timeout": False,
            "runtime_s": runtime, "error": ""}


# ---------------------------------------------------------------------------
# CANDOR
# ---------------------------------------------------------------------------

def candor_route(circ, hw: Hardware, *, commute: bool,
                 initial_layout: Optional[Tuple[int, ...]] = None) -> Dict[str, Any]:
    """CANDOR at beta = 0, w = 1, unrestricted candidates, no clock bound."""
    method = "A*-noise+comm" if commute else "A*-noise"
    t0 = time.perf_counter()
    try:
        res, _info = route(
            circ, hw, method=method,
            beta=BETA, weight=WEIGHT, restrict_swaps=False,
            max_nodes=MAX_NODES,
            time_limit=None,            # no clock bound; max_nodes is the only bound
            placement="greedy",
            initial_layout=initial_layout,
            merge_blocks=False,         # gate-level detection, as when the results were made
            verify=True,
        )
    except Exception as exc:                                  # pragma: no cover
        return {"swaps": None, "optimal": None, "fallback": None, "ok": False,
                "runtime_s": time.perf_counter() - t0,
                "error": f"{type(exc).__name__}: {exc}", "l2p": None}
    return {
        "swaps": int(res.swaps) if res.success else None,
        "optimal": bool(res.optimal),
        "fallback": bool(res.fallback),
        "ok": bool(res.success),
        "runtime_s": time.perf_counter() - t0,
        "error": "",
        "l2p": tuple(res.l2p_init),
        "unitary_check": res.unitary_check,
        "expanded": int(res.nodes_expanded),
    }


# ---------------------------------------------------------------------------
# Fallback trigger rate (5.5)
# ---------------------------------------------------------------------------

def fallback_rates() -> Dict[str, Any]:
    """Fallback trigger rate per benchmark family, from the committed results.

    An optimality claim with an unreported fallback rate is unfalsifiable: a fallback row
    carries no guarantee at all, so the rate is the fraction of the benchmark run the claim
    does not even apply to. Read from frozen files; nothing here is regenerated.
    """
    from candor.pipeline import canonical_method_name

    out: Dict[str, Any] = {}

    src = "results/week3/benchmark_set.csv"
    if os.path.exists(src):
        rows = list(csv.DictReader(io.open(src, encoding="utf-8")))
        per: Dict[Tuple[str, str], List[bool]] = {}
        for r in rows:
            m = canonical_method_name(r["method"])
            if not m.startswith("A*"):
                continue          # the flag applies only to the A* methods
            per.setdefault((m, r.get("family", "?")), []).append(r.get("fallback") == "True")
        out["benchmark_set"] = {
            f"{m} / {fam}": {"rows": len(v), "fallback": sum(v),
                             "rate": round(sum(v) / len(v), 4) if v else None}
            for (m, fam), v in sorted(per.items())
        }

    src2 = "results/results.csv"
    if os.path.exists(src2):
        rows = list(csv.DictReader(io.open(src2, encoding="utf-8")))
        per2: Dict[str, List[bool]] = {}
        for r in rows:
            m = canonical_method_name(r["method"])
            if not m.startswith("A*"):
                continue
            per2.setdefault(m, []).append(r.get("fallback") == "True")
        out["results_csv"] = {
            m: {"rows": len(v), "fallback": sum(v),
                "rate": round(sum(v) / len(v), 4) if v else None}
            for m, v in sorted(per2.items())
        }
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

COLUMNS = [
    "instance", "family", "n_qubits", "device", "n_2q", "commutation",
    "candor_swaps_own_layout", "qmap_swaps", "qmap_timeout",
    "agreement_own_layout", "candor_optimal_own_layout", "candor_fallback_own_layout",
    "candor_swaps_qmap_layout", "agreement_qmap_layout",
    "candor_optimal_qmap_layout", "candor_fallback_qmap_layout",
    "qmap_layout", "candor_own_layout",
    "candor_runtime_s_own", "candor_runtime_s_qmap_layout", "qmap_runtime_s",
    "candor_unitary_check_own", "candor_unitary_check_qmap_layout",
    "candor_expanded_own", "error",
]


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--timeout", type=float, default=120.0,
                    help="seconds allowed to QMAP's exact mapper per instance (recorded in the output)")
    ap.add_argument("--min-qubits", type=int, default=5)
    ap.add_argument("--max-qubits", type=int, default=10)
    ap.add_argument("--out", default=OUT_DIR)
    args = ap.parse_args(argv)

    os.makedirs(args.out, exist_ok=True)
    inst = instances(args.min_qubits, args.max_qubits)
    print(f"instances: {len(inst)}  x 2 commutation settings = {len(inst) * 2} comparisons")
    print(f"CANDOR: beta={BETA} weight={WEIGHT} restrict_swaps=False max_nodes={MAX_NODES} time_limit=None")
    print(f"QMAP:   exact mapper, timeout {args.timeout}s per instance, use_subsets=False")
    print()

    rows: List[Dict[str, Any]] = []
    confirmed_bugs: List[str] = []

    for item in inst:
        circ, hw = item["circuit"], item["hw"]
        q = qmap_exact(circ, hw, args.timeout)

        for commute in (True, False):
            own = candor_route(circ, hw, commute=commute)
            fixed: Dict[str, Any] = {"swaps": None, "optimal": None, "fallback": None,
                                     "runtime_s": None, "error": "", "ok": False}
            if q["l2p"] is not None:
                fixed = candor_route(circ, hw, commute=commute, initial_layout=q["l2p"])

            def agree(a, b):
                if a is None or b is None:
                    return ""          # unknown, never "True"
                return str(a == b)

            row = {
                "instance": item["instance"],
                "family": item["family"],
                "n_qubits": item["n_qubits"],
                "device": item["device"],
                "n_2q": item["n_2q"],
                "commutation": "on" if commute else "off",
                "candor_swaps_own_layout": own["swaps"],
                "qmap_swaps": q["swaps"],
                "qmap_timeout": q["timeout"],
                "agreement_own_layout": agree(own["swaps"], q["swaps"]),
                "candor_optimal_own_layout": own["optimal"],
                "candor_fallback_own_layout": own["fallback"],
                "candor_swaps_qmap_layout": fixed["swaps"],
                "agreement_qmap_layout": agree(fixed["swaps"], q["swaps"]),
                "candor_optimal_qmap_layout": fixed["optimal"],
                "candor_fallback_qmap_layout": fixed["fallback"],
                "qmap_layout": "-".join(map(str, q["l2p"])) if q["l2p"] else "",
                "candor_own_layout": "-".join(map(str, own["l2p"])) if own.get("l2p") else "",
                "candor_runtime_s_own": round(own["runtime_s"], 4),
                "candor_runtime_s_qmap_layout": (round(fixed["runtime_s"], 4)
                                                 if fixed["runtime_s"] is not None else ""),
                "qmap_runtime_s": round(q["runtime_s"], 4),
                "candor_unitary_check_own": own.get("unitary_check", ""),
                "candor_unitary_check_qmap_layout": fixed.get("unitary_check", ""),
                "candor_expanded_own": own.get("expanded", ""),
                "error": "; ".join(x for x in (q["error"], own["error"], fixed["error"]) if x),
            }
            rows.append(row)

            # 5.7: the only comparison in which CANDOR > QMAP means a bug.
            if (fixed["swaps"] is not None and q["swaps"] is not None
                    and fixed["swaps"] > q["swaps"] and fixed["optimal"]):
                confirmed_bugs.append(
                    f"{item['instance']} commutation={'on' if commute else 'off'}: "
                    f"CANDOR {fixed['swaps']} > QMAP exact {q['swaps']} from the SAME initial "
                    f"layout, with optimal=True"
                )

            mark = "TIMEOUT" if q["timeout"] else (
                "agree" if row["agreement_qmap_layout"] == "True" else
                ("CANDOR>QMAP" if (fixed["swaps"] or 0) > (q["swaps"] or 0) else "differ"))
            print(f"  {item['instance']:22s} commute={'on ' if commute else 'off'} "
                  f"own={str(own['swaps']):>4s} qmap={str(q['swaps']):>4s} "
                  f"fixed={str(fixed['swaps']):>4s}  [{mark}]")

        # Checkpoint after every instance, so a long run can be inspected or resumed.
        _write_csv(os.path.join(args.out, "optimality_check.csv"), rows)

    summary = summarise(rows, args, confirmed_bugs)
    with io.open(os.path.join(args.out, "summary.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=2, sort_keys=True)
        f.write("\n")

    print()
    print(json.dumps({k: v for k, v in summary.items() if k != "fallback_rates"},
                     indent=2, sort_keys=True))
    if confirmed_bugs:
        print()
        print("=" * 72)
        print("CONFIRMED BUG: CANDOR returned MORE SWAPs than the exact solver from the")
        print("SAME initial layout while reporting optimal=True. Not fixed here, by")
        print("instruction. Each case:")
        for line in confirmed_bugs:
            print(f"  - {line}")
        print("=" * 72)
        return 2
    return 0


def _write_csv(path: str, rows: List[Dict[str, Any]]) -> None:
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


NOTE = ("QMAP chooses the initial layout as well as the routing, so own_layout_candor_higher is "
        "expected and is not a defect. QMAP also keeps the listed gate order while CANDOR keeps "
        "only dependency order, so QMAP's count is NOT a lower bound on CANDOR's and a lower "
        "CANDOR count is not a win. For the comparison under matched gate order see "
        "matched_order.csv (scripts/recheck_optimality.py) and docs/OPTIMALITY_CHECK.md.")


def summarise(rows, args, confirmed_bugs) -> Dict[str, Any]:
    def subset(commute: str):
        return [r for r in rows if r["commutation"] == commute]

    def block(rs):
        solved = [r for r in rs if r["qmap_swaps"] is not None]
        fixed_cmp = [r for r in solved if r["candor_swaps_qmap_layout"] is not None]
        own_cmp = [r for r in solved if r["candor_swaps_own_layout"] is not None]
        return {
            "comparisons": len(rs),
            "qmap_timeouts": sum(1 for r in rs if r["qmap_timeout"]),
            "qmap_solved": len(solved),
            "fixed_layout_compared": len(fixed_cmp),
            "fixed_layout_agree": sum(1 for r in fixed_cmp if r["agreement_qmap_layout"] == "True"),
            "fixed_layout_candor_higher": sum(
                1 for r in fixed_cmp if r["candor_swaps_qmap_layout"] > r["qmap_swaps"]),
            "fixed_layout_candor_lower": sum(
                1 for r in fixed_cmp if r["candor_swaps_qmap_layout"] < r["qmap_swaps"]),
            "own_layout_compared": len(own_cmp),
            "own_layout_agree": sum(1 for r in own_cmp if r["agreement_own_layout"] == "True"),
            "own_layout_candor_higher": sum(
                1 for r in own_cmp if r["candor_swaps_own_layout"] > r["qmap_swaps"]),
            "own_layout_candor_lower": sum(
                1 for r in own_cmp if r["candor_swaps_own_layout"] < r["qmap_swaps"]),
            "candor_fallbacks": sum(1 for r in rs if r["candor_fallback_own_layout"]),
        }

    on, off = block(subset("on")), block(subset("off"))
    verdict = "PASS" if not confirmed_bugs else "CONFIRMED BUG"
    localised = ""
    if on["fixed_layout_candor_higher"] and not off["fixed_layout_candor_higher"]:
        localised = ("LOCALISED TO THE RELAXED STATE SPACE: the fixed-layout comparison is sound "
                     "with commutation OFF and wrong with it ON.")
    elif off["fixed_layout_candor_higher"] and not on["fixed_layout_candor_higher"]:
        localised = ("The fixed-layout comparison is sound with commutation ON and wrong with it "
                     "OFF, which does NOT point at the relaxed state space.")

    return {
        "verdict": verdict,
        "localisation": localised,
        "confirmed_bugs": confirmed_bugs,
        "commutation_on": on,
        "commutation_off": off,
        "candor_settings": {"beta": BETA, "weight": WEIGHT, "restrict_swaps": False,
                            "max_nodes": MAX_NODES, "time_limit": None},
        "qmap_timeout_s": args.timeout,
        "qubit_range": [args.min_qubits, args.max_qubits],
        "note": NOTE,
        "fallback_rates": fallback_rates(),
    }


if __name__ == "__main__":
    raise SystemExit(main())

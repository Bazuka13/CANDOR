"""Run the enlarged comparison matrix (docs/SABRE_COMPARISON_PLAN.md sections 10 and 11).

Same routing call and row format as run_sabre_matrix.py, with the t|ket> configurations
added and the circuits taken from the committed seed list. Configurations run one after
another; the pairs inside one run in parallel, so timings would mean nothing and are not
written. Finished configurations are skipped on a re-run.

Usage: python scripts/run_expanded_matrix.py [--workers 5] [--only t t-bridge]
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.verify import check_states_transpiled  # noqa: E402
from scripts.expanded_set import OUT_DIR, check_against_committed, committed_rows, expanded_set  # noqa: E402
from scripts.run_sabre_matrix import CONFIGURATIONS, route_row  # noqa: E402
from scripts.week3_common import CALIBRATION_SEEDS, write_csv  # noqa: E402

TKET_CONFIGURATIONS = [
    ("t", "TKET-swap", "t|ket> LexiRoute, CANDOR's placement, SWAPs only"),
    ("t-bridge", "TKET-bridge", "t|ket> LexiRoute, CANDOR's placement, BRIDGE allowed"),
    ("t-own", "TKET-ownlayout", "t|ket> LexiRoute, GraphPlacement, BRIDGE allowed"),
]
ALL = TKET_CONFIGURATIONS + [
    (c, m, "CANDOR with its own greedy placement" if c == "qroute" else d)
    for c, m, d in CONFIGURATIONS
]


def job(config, index, cal):
    row = route_row(*config, expanded_set()[index], cal)
    routed = row.pop("_routed", None)
    row.pop("runtime_s"), row.pop("wall_s")
    row["bridges"], row["state_check"] = 0, ""
    if routed is not None:
        res, info = routed
        row["bridges"] = info.get("bridges", 0)
        if res.unitary_check == "skipped":
            row["state_check"] = check_states_transpiled(
                info["circ"], info["routed_qc"], res.l2p_init, res.l2p_final).label
    row["added_ops"] = None if row["swaps"] is None else row["swaps"] + row["bridges"]
    return index, cal, row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--only", nargs="*", help="configuration ids to run")
    args = ap.parse_args()
    check_against_committed()
    listed = committed_rows()

    for config in ALL:
        path = os.path.join(OUT_DIR, f"config_{config[0]}.csv")
        if (args.only and config[0] not in args.only) or os.path.exists(path):
            continue
        t0, rows = time.perf_counter(), {}
        with ProcessPoolExecutor(args.workers) as pool:
            jobs = [pool.submit(job, config, i, cal)
                    for cal in CALIBRATION_SEEDS for i in range(len(listed))]
            for done in as_completed(jobs):
                i, cal, row = done.result()
                rows[cal, i] = dict(row, group=listed[i]["group"],
                                    original_set=listed[i]["original_set"])
                if len(rows) % 50 == 0:
                    print(f"  {config[0]}: {len(rows)}/{len(jobs)} "
                          f"after {time.perf_counter() - t0:.0f} s", flush=True)
        ordered = [rows[k] for k in sorted(rows)]
        write_csv(path, ordered)
        unchecked = [r for r in ordered
                     if r["unitary_check"] != "passed" and r["state_check"] != "passed"]
        print(f"({config[0]}) {config[1]}: {len(ordered)} rows, "
              f"{sum(bool(r['error']) for r in ordered)} errors, "
              f"{sum(bool(r['fallback']) for r in ordered)} fallbacks, "
              f"{len(unchecked)} not verified, {time.perf_counter() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()

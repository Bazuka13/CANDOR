"""The paper's comparison at the frozen configuration (docs/FREEZE_v0.2.md). Simulation only.

Routes the 212-circuit sample on both calibration samples with the frozen CANDOR, SABRE (level 0,
`decay`) and t|ket> (SWAPs only), all from CANDOR's placement. Writes to results/freeze_v0.2/:
  config_candor.csv, config_sabre.csv, config_tket.csv   one row per circuit and calibration
  headline.csv   CANDOR minus each baseline: win / tie / loss, median and mean with 95% intervals

It stops if a CANDOR route fails a check, if CANDOR differs from the same configuration in
results/fallback_experiment/, or if a baseline differs from its row in results/expanded_matrix/.
headline.csv also compares with SABRE on its OWN placement, from the committed config_c.csv.
Needs pytket. Usage: python scripts/freeze_comparison.py [--workers 6] [--analyse-only]
"""
from __future__ import annotations

import argparse, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.pipeline import FROZEN_V0_2  # noqa: E402
from scripts.analyse_excess import interval, mean  # noqa: E402
from scripts.analyse_fallback_experiment import cells  # noqa: E402
from scripts.analyse_sabre_matrix import load, win_tie_loss  # noqa: E402
from scripts.expanded_set import check_against_committed, committed_rows, expanded_set  # noqa: E402
from scripts.run_fallback_experiment import verify  # noqa: E402
from scripts.run_sabre_matrix import route_row  # noqa: E402
from scripts.week3_common import BETA, CALIBRATION_SEEDS, MAX_NODES, write_csv  # noqa: E402

OUT = "results/freeze_v0.2"
ROUTERS = {"candor": ("A*-noise+comm", "CANDOR, frozen configuration v0.2"),
           "sabre": ("Qiskit-Sabre-L0-decay", "SABRE level 0, CANDOR's placement, heuristic decay"),
           "tket": ("TKET-swap", "t|ket> LexiRoute, CANDOR's placement, SWAPs only")}
BASELINES = {"SABRE": ("sabre", "b-decay"), "t|ket>": ("tket", "t")}
SAME = ("swaps", "noise_cost", "esp", "depth", "depth_2q", "layout", "fallback", "expanded")
METRICS = {"swaps": "lower", "esp": "higher", "depth": "lower", "depth_2q": "lower"}


def job(router, index, cal):
    method, description = ROUTERS[router]
    options = {k: FROZEN_V0_2[k] for k in ("heuristic", "handover")} if router == "candor" else {}
    row = route_row(router, method, description, expanded_set()[index], cal, **options)
    routed = row.pop("_routed", None)
    row.pop("runtime_s", None), row.pop("wall_s", None)         # machine measurements: see timing.csv of the experiment
    if row.get("error") or routed is None:
        raise AssertionError(f"{router} failed on {row['circuit']}: {row.get('error')}")
    if router == "candor":
        _, unitary, states = verify(*routed)
        row.update(physical_check="passed", unitary_transpiled_check=unitary, state_check=states)
    return router, index, cal, row


def run(workers):
    assert (BETA, MAX_NODES, 1.0, True, False, "greedy") == tuple(FROZEN_V0_2[k] for k in ("beta", "max_nodes", "weight", "restrict_swaps", "region", "placement"))
    check_against_committed()
    listed, t0, rows = committed_rows(), time.perf_counter(), {r: {} for r in ROUTERS}
    todo = [(r, i, cal) for r in ROUTERS for cal in CALIBRATION_SEEDS for i in range(len(listed))]
    with ProcessPoolExecutor(workers) as pool:
        for n, future in enumerate(as_completed([pool.submit(job, *t) for t in todo]), 1):
            if future.exception():
                pool.shutdown(wait=False, cancel_futures=True)
            router, i, cal, row = future.result()
            rows[router][cal, i] = dict(row, group=listed[i]["group"], original_set=listed[i]["original_set"])
            if n % 100 == 0:
                print(f"  {n}/{len(todo)} after {time.perf_counter() - t0:.0f} s", flush=True)
    for router, found in rows.items():
        write_csv(f"{OUT}/config_{router}.csv", [found[k] for k in sorted(found)])


def analyse():
    new, old, experiment = load(OUT), load("results/expanded_matrix"), load("results/fallback_experiment")
    frozen = experiment[f"{FROZEN_V0_2['heuristic']}_{FROZEN_V0_2['handover']}"]
    for name, table, reference in (("candor", new["candor"], frozen), *((n, new[n], old[c]) for n, c in BASELINES.values())):
        assert table.keys() == reference.keys() and len(table) == 424
        for k, r in table.items():
            different = [c for c in SAME if r[c] != reference[k][c]]
            assert not different, (name, k, different)
    print("CANDOR equals the experiment's rows, and both baselines equal their committed rows, on all 424")
    candor, out, own = new["candor"], [], "SABRE, own placement"
    tables = {label: new[name] for label, (name, _) in BASELINES.items()} | {own: old["c"]}
    for (where, family, width, cal), keys in cells(candor).items():
        for label, baseline in tables.items():
            for metric, better in METRICS.items():
                d = [(k, float(candor[k][metric]) - float(baseline[k][metric])) for k in keys]
                group = {k: candor[k]["group"] for k in keys}
                row = dict(baseline=label, rows=where, family=family, n_qubits=width, calibration=cal, metric=metric, pairs=len(keys),
                           **dict(zip(("wins", "ties", "losses"), win_tie_loss(d, better))))
                for stat_name, stat in (("median", None), ("mean", mean)):
                    row.update({f"{stat_name}{s}": "" if v is None else round(v, 6) for s, v in zip(("", "_low", "_high"), interval(d, group, stat))})
                out.append(row)
    write_csv(f"{OUT}/headline.csv", out)
    for r in out:
        if r["metric"] in ("swaps", "esp") and r["family"] == "ALL" and r["calibration"] == "both":
            print(f"{r['rows']:9s} {r['baseline']:20s} {r['metric']:6s} {r['wins']:3d}/{r['ties']:3d}/{r['losses']:3d}  "
                  f"median {r['median']:+.4f} [{r['median_low']:+.4f}, {r['median_high']:+.4f}]  mean {r['mean']:+.4f} [{r['mean_low']:+.4f}, {r['mean_high']:+.4f}]")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--analyse-only", action="store_true")
    args = ap.parse_args()
    if not args.analyse_only:
        run(args.workers)
    analyse()

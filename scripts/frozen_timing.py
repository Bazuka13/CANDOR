"""Routing time of the frozen configuration against SABRE and t|ket> (docs/DECOMPOSED_RZZ.md, section 12, committed before the run).

  passes one-gate | cx-rz-cx   three passes over the 420 QAOA and random pairs of the independent test set. A pass is thrown away if the machine was slow
  analyse                      writes results/frozen_timing/{summary,budget,against_earlier}.csv
  more-time                    writes results/frozen_timing/more_time.csv: SABRE again where the equal-time run gave it less than CANDOR's quiet time

One thread for every router, from CANDOR's placement. A second process watches the machine (decision D-88): every two seconds it computes for 50 ms and reads from the
cycle counter which share of that time a core was really given to it. If more than 5% of the checks see less than 80%, the pass is thrown away, and that is recorded.
Needs pytket, and Windows for the check. Usage: python scripts/frozen_timing.py passes one-gate
"""
from __future__ import annotations

import csv, ctypes, os, subprocess, sys, time
from statistics import median
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

DIR, PLAN = "results/frozen_timing", "docs/DECOMPOSED_RZZ.md"
VERSIONS = {"one-gate": "independent_set", "cx-rz-cx": "decomposed_set"}
TIMES, PASSES, EARLIER = f"{DIR}/times.csv", f"{DIR}/passes.csv", "results/fairness/independent_timing.csv"
WANTED, MOST, SLOW, ALLOWED = 3, 8, 0.8, 0.05
CALLS = (("candor", ""), ("sabre", 5), ("sabre", 1000), ("tket", 10))          # SABRE at 1,000 trials gives the price of one trial, for the equal-time check


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# --- the watcher --------------------------------------------------------------------------------------------------------------------

class Watcher:
    """Which share of a core this thread gets. The ordinary processor-time clock moves in steps of 15.6 ms and is too coarse."""

    def __init__(self):
        self.kernel, self.top = ctypes.windll.kernel32, 0.0
        self.kernel.GetCurrentThread.restype = ctypes.c_void_p
        self.kernel.QueryThreadCycleTime.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint64)]
        for _ in range(40):
            self.share()

    def cycles(self):
        c = ctypes.c_uint64()
        self.kernel.QueryThreadCycleTime(self.kernel.GetCurrentThread(), ctypes.byref(c))
        return c.value

    def share(self, wall=0.05):
        t, c = time.perf_counter(), self.cycles()
        while time.perf_counter() - t < wall:
            pass
        rate = (self.cycles() - c) / (time.perf_counter() - t)
        self.top = max(self.top, rate)
        return rate / self.top

    def wait_until_fast(self):
        """20 seconds with at most one slow check."""
        while True:
            seen = []
            for _ in range(20):
                time.sleep(1)
                seen.append(self.share())
            if sum(v < SLOW for v in seen) <= 1:
                return
            print(time.strftime("%H:%M:%S"), f"the machine is slow, waiting (lowest share of a core {min(seen):.2f})", flush=True)


def passes(version):
    from scripts.block_default import full_speed
    from scripts.run_fairness import committed
    from scripts.week3_common import write_csv
    for path in (PLAN, "candor", "scripts/frozen_timing.py"):
        if not committed(path):
            raise SystemExit(f"REFUSED: {path} is not committed")
    os.makedirs(DIR, exist_ok=True)
    full_speed()                                              # section 12, addition of 30 December 2026: for the watcher and for the pass
    watcher = Watcher()
    while True:
        history = [r for r in read(PASSES) if r["version"] == version]
        kept = sum(r["kept"] == "True" for r in history)
        if kept >= WANTED:
            return print(f"{kept} passes kept for {version}")
        if len(history) >= MOST:
            raise SystemExit(f"only {kept} clean passes for {version} in {MOST} tries")
        watcher.wait_until_fast()
        part, checks, start = f"{DIR}/part.csv", [], time.time()
        child = subprocess.Popen([sys.executable, "-W", "ignore", os.path.abspath(__file__), "one-pass", version, part])
        while child.poll() is None:
            time.sleep(2)
            checks.append(watcher.share())
        if child.returncode:
            raise SystemExit(f"the pass failed with {child.returncode}")
        slow = sum(v < SLOW for v in checks)
        keep = slow <= ALLOWED * len(checks)
        number = 1 + len(history)
        if keep:
            write_csv(TIMES, read(TIMES) + [dict({"version": version, "pass": str(number)}, **r) for r in read(part)])
        write_csv(PASSES, read(PASSES) + [dict({"version": version, "pass": number}, checks=len(checks), slow_checks=slow, seconds=round(time.time() - start), kept=keep)])
        os.remove(part)
        print(time.strftime("%H:%M:%S"), f"{version} pass {number}: {slow} of {len(checks)} checks slow, {'kept' if keep else 'THROWN AWAY'}", flush=True)


def one_pass(version, target):
    from scripts import decomposed_set, independent_set, run_fairness as fair
    from scripts.block_default import full_speed
    from scripts.week3_common import device, write_csv
    from candor.circuit import DependencyDAG, merge_zz_blocks, prepare_circuit
    from candor.placement import greedy_placement
    source = dict(independent_set=independent_set, decomposed_set=decomposed_set)[VERSIONS[version]]
    full_speed()
    entries, out = getattr(source, VERSIONS[version])(), []
    todo = [(e, cal) for cal in independent_set.CALIBRATION_SEEDS for e in entries if e["family"] in ("qaoa", "random")]
    for turn, (entry, cal) in enumerate(todo[:1] + todo):     # the first one warms up and is not kept
        circuit, hw, shift = prepare_circuit(entry["build"]()), device(cal), turn % len(CALLS)
        layout = greedy_placement(DependencyDAG(circuit, commutative=True), hw)
        for router, effort in CALLS[shift:] + CALLS[:shift]:  # no router always goes first
            finding = 0.0
            if router == "candor":
                start = time.perf_counter()
                merge_zz_blocks(circuit)
                finding = time.perf_counter() - start         # the router's own clock starts after it
                res = fair.candor_search(circuit, hw, layout, 10.0, old_rule=False, merge_blocks=True)[0]
            else:
                res = fair.baseline(router, circuit, hw, layout, effort)[0]
            if turn:
                out.append(dict(circuit=entry["name"], family=entry["family"], calibration=cal, router=router, effort=effort, seconds=round(res.runtime + finding, 6), finding_blocks=round(finding, 6)))
    write_csv(target, out)


# --- the tables ---------------------------------------------------------------------------------------------------------------------

def rows_of(version):
    if version != "earlier":
        return [r for r in read(TIMES) if r["version"] == version]
    keep = {"k=100": "", "trials=5": "5", "lookahead=10": "10"}      # the passes behind the factor of 243: RZZ as one gate, gate-level detection
    return [dict(r, effort=keep[r["setting"]]) for r in read(EARLIER) if r["setting"] in keep and not r["circuit"].startswith(("qft", "ghz"))]


def times(version, number=None):
    """(router, effort) -> {(circuit, calibration): median seconds over the kept passes, or the seconds of one pass}"""
    found = {}
    for r in rows_of(version):
        if number in (None, r["pass"]):
            found.setdefault((r["router"], r["effort"]), {}).setdefault((r["circuit"], r["calibration"]), []).append(float(r["seconds"]))
    return {k: {p: median(v) for p, v in rows.items()} for k, rows in found.items()}


def summary():
    import numpy as np
    out = []
    family = {r["circuit"]: r["family"] for r in read(TIMES)}
    for version in (*VERSIONS, "earlier"):
        table, numbers = times(version), sorted({r["pass"] for r in rows_of(version)})
        for rows in ("QAOA and random", "qaoa", "random"):
            pairs = sorted(k for k in table["candor", ""] if rows in ("QAOA and random", family[k[0]]))
            names = sorted({c for c, _ in pairs})
            ours = np.array([[table["candor", ""][c, cal] for cal in sorted({k[1] for k in pairs})] for c in names])
            for router, effort in (("sabre", "5"), ("tket", "10")):
                theirs = np.array([[table[router, effort][c, cal] for cal in sorted({k[1] for k in pairs})] for c in names])
                ratio = lambda a, b: float(np.median(a) / np.median(b))
                rng = np.random.default_rng(20261222)
                drawn = [ratio(ours[i], theirs[i]) for i in rng.integers(0, len(names), (2000, len(names)))]      # circuits are drawn, with both their calibrations
                single = [ratio(np.array([t["candor", ""][k] for k in pairs]), np.array([t[router, effort][k] for k in pairs])) for t in (times(version, n) for n in numbers)]
                each = np.array([table["candor", ""][k] / table[router, effort][k] for k in pairs])
                out.append(dict(version=version, rows=rows, pairs=len(pairs), passes=len(numbers), against=router, effort=effort, candor_median_seconds=round(float(np.median(ours)), 6), other_median_seconds=round(float(np.median(theirs)), 6),
                                ratio=round(ratio(ours, theirs), 2), ratio_low=round(float(np.percentile(drawn, 2.5)), 2), ratio_high=round(float(np.percentile(drawn, 97.5)), 2),
                                lowest_pass=round(min(single), 2), highest_pass=round(max(single), 2), ratio_of_means=round(float(ours.mean() / theirs.mean()), 2),
                                pair_ratio_5=round(float(np.percentile(each, 5)), 2), pair_ratio_median=round(float(np.median(each)), 2), pair_ratio_95=round(float(np.percentile(each, 95)), 2)))
    return out


def budget():
    """Were the two equal-time runs on decomposed circuits unfair to SABRE? The time it was given and took, against CANDOR's time on a quiet machine."""
    table, out, runs = times("cx-rz-cx"), [], {}
    quiet, trial = table["candor", ""], table["sabre", "1000"]
    for name, path in (("first run", "results/block_default/equal_time_first_run.csv"), ("repeat, the result", "results/block_default/equal_time.csv")):
        rows = runs[name] = {(r["circuit"], r["calibration"]): r for r in read(path) if r["router"] == "sabre"}
        given = {k: float(r["seconds_allowed"]) / quiet[k] for k, r in rows.items()}
        few = {k for k, r in rows.items() if int(r["effort"]) < 0.5 * quiet[k] / (trial[k] / 1000)}               # fewer than half of the trials that a quiet budget holds, at the price of a trial in a run of 1,000
        at = lambda v, q: round(sorted(v)[min(len(v) - 1, int(q * len(v)))], 3)
        out.append(dict(run=name, pairs=len(rows), given_over_quiet_median=at(given.values(), 0.5), given_over_quiet_5=at(given.values(), 0.05), given_over_quiet_95=at(given.values(), 0.95), given_over_quiet_lowest=at(given.values(), 0),
                        pairs_given_less_than_90_percent=sum(v < 0.9 for v in given.values()), pairs_with_less_than_half_of_the_trials=len(few), of_these_at_the_minimum_of_100_trials=sum(rows[k]["effort"] == "100" for k in few),
                        used_over_given_on_these_median=at([float(rows[k]["seconds_used"]) / float(rows[k]["seconds_allowed"]) for k in few], 0.5)))
    best = {k: max(float(r[k]["seconds_allowed"]) for r in runs.values()) / quiet[k] for k in quiet}
    out.append(dict(run="the more generous of the two", pairs=len(best), given_over_quiet_lowest=round(min(best.values()), 3), pairs_given_less_than_90_percent=sum(v < 0.9 for v in best.values()),
                    pairs_with_different_swaps_in_the_two_runs=sum(len({r[k]["swaps"] for r in runs.values()}) > 1 for k in best)))
    return out


def more_time():
    """Not planned: SABRE again, with CANDOR's full quiet time, on the pairs where the repeated equal-time run gave it less than that."""
    from scripts import decomposed_set, run_fairness as fair
    from scripts.week3_common import device, write_csv
    from candor.circuit import DependencyDAG, prepare_circuit
    from candor.placement import greedy_placement
    quiet, out = times("cx-rz-cx")["candor", ""], []
    build = {e["name"]: e["build"] for e in decomposed_set.decomposed_set()}
    for r in read("results/block_default/equal_time.csv"):
        allowed = quiet.get((r["circuit"], r["calibration"]), 0)
        if r["router"] == "sabre" and float(r["seconds_allowed"]) < allowed:
            circuit, hw = prepare_circuit(build[r["circuit"]]()), device(int(r["calibration"]))
            trials, used, run = fair.sabre_in(circuit, hw, greedy_placement(DependencyDAG(circuit, commutative=True), hw), allowed)
            out.append(dict(circuit=r["circuit"], calibration=r["calibration"], seconds_given_before=r["seconds_allowed"], trials_before=r["effort"], swaps_before=r["swaps"], seconds_given=allowed, trials=trials, seconds_used=round(used, 6), swaps=run[0].swaps))
    write_csv(f"{DIR}/more_time.csv", out)
    print(len(out), "pairs,", sum(int(r["swaps"]) != int(r["swaps_before"]) for r in out), "with another number of SWAPs")


def against_earlier():
    """Not planned: CANDOR's time pair by pair, frozen configuration against gate-level detection."""
    before, out = times("earlier")["candor", ""], []
    for version in VERSIONS:
        now, spent = times(version)["candor", ""], {}
        for r in rows_of(version):
            if r["router"] == "candor":
                spent.setdefault((r["circuit"], r["calibration"]), []).append(float(r["finding_blocks"]))
        factor = {k: now[k] / before[k] for k in before}
        at = lambda q: round(sorted(factor.values())[int(q * len(factor))], 3)
        slower = [k for k in factor if factor[k] > 2]
        out.append(dict(version=version, pairs=len(factor), factor_5=at(0.05), factor_median=round(median(factor.values()), 3), factor_95=at(0.95), pairs_more_than_twice_as_slow=len(slower), pairs_more_than_twice_as_fast=sum(v < 0.5 for v in factor.values()),
                        median_seconds_before_on_the_slower=round(median(before[k] for k in slower), 6), median_seconds_now_on_the_slower=round(median(now[k] for k in slower), 6),
                        slower_pairs_above_10_ms_now=sum(now[k] > 0.01 for k in slower), finding_blocks_median_seconds=round(median(median(v) for v in spent.values()), 6)))
    return out


def analyse():
    from scripts.week3_common import write_csv
    for path, rows in ((f"{DIR}/summary.csv", summary()), (f"{DIR}/budget.csv", budget()), (f"{DIR}/against_earlier.csv", against_earlier())):
        write_csv(path, rows)
        for r in rows:
            print(r)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "passes" and sys.argv[2] in VERSIONS:
        passes(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "one-pass":
        one_pass(sys.argv[2], sys.argv[3])
    elif sys.argv[1:] == ["analyse"]:
        analyse()
    elif sys.argv[1:] == ["more-time"]:
        more_time()
    else:
        raise SystemExit(__doc__)

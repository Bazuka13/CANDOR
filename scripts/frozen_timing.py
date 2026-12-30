"""Routing time of the frozen configuration against SABRE and t|ket> (docs/DECOMPOSED_RZZ.md, section 12, committed before the run).

  passes one-gate | cx-rz-cx   three passes over the 420 QAOA and random pairs of the independent test set. A pass is thrown away if the machine was slow
  analyse                      writes results/frozen_timing/{summary,budget}.csv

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
TIMES, PASSES = f"{DIR}/times.csv", f"{DIR}/passes.csv"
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

def times(version, number=None):
    """(router, effort) -> {(circuit, calibration): median seconds over the kept passes, or the seconds of one pass}"""
    found = {}
    for r in read(TIMES):
        if r["version"] == version and number in (None, r["pass"]):
            found.setdefault((r["router"], r["effort"]), {}).setdefault((r["circuit"], r["calibration"]), []).append(float(r["seconds"]))
    return {k: {p: median(v) for p, v in rows.items()} for k, rows in found.items()}


def summary():
    import numpy as np
    out = []
    family = {r["circuit"]: r["family"] for r in read(TIMES)}
    for version in VERSIONS:
        table, numbers = times(version), sorted({r["pass"] for r in read(TIMES) if r["version"] == version})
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
    """Were the two equal-time runs on decomposed circuits unfair to SABRE? Trials it got, against the trials that fit in CANDOR's time on a quiet machine."""
    quiet, out = times("cx-rz-cx"), []
    for name, path in (("first run", "results/block_default/equal_time_first_run.csv"), ("repeat, the result", "results/block_default/equal_time.csv")):
        rows = {(r["circuit"], r["calibration"]): r for r in read(path) if r["router"] == "sabre"}
        allowance = sorted(float(r["seconds_allowed"]) / quiet["candor", ""][k] for k, r in rows.items())
        trials = sorted(int(r["effort"]) / max(1, quiet["candor", ""][k] / (quiet["sabre", "1000"][k] / 1000)) for k, r in rows.items())
        at = lambda v, q: round(v[min(len(v) - 1, int(q * len(v)))], 3)
        out.append(dict(run=name, pairs=len(rows), allowance_over_quiet_median=at(allowance, 0.5), allowance_over_quiet_5=at(allowance, 0.05), allowance_over_quiet_95=at(allowance, 0.95),
                        trials_over_quiet_median=at(trials, 0.5), trials_over_quiet_5=at(trials, 0.05), trials_over_quiet_95=at(trials, 0.95), pairs_with_fewer_trials_than_quiet=sum(v < 1 for v in trials), pairs_with_less_than_half=sum(v < 0.5 for v in trials)))
    return out


def analyse():
    from scripts.week3_common import write_csv
    for path, rows in ((f"{DIR}/summary.csv", summary()), (f"{DIR}/budget.csv", budget())):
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
    else:
        raise SystemExit(__doc__)

"""Where do the 16 qubits of the greedy placement stand on ibm_fez, now and at job 1? (docs/HARDWARE_PREREG_V3.md, section 23, committed before the check.)

Every coupler that the greedy versions of job 1 used gets its percentile among all usable couplers of the chip, by reported two-qubit error (0 is the best).
The test value is the mean of these percentiles, weighted by the number of two-qubit gates job 1 ran on each. It HAS MOVED if it differs by at least 10 points from job 1.
Reads the account, sends nothing. Each check is added to results/hardware_v3/standing.csv.

    python scripts/hw3_standing.py               check now
    python scripts/hw3_standing.py --history     the updates of the last weeks, to standing_history.csv
    python scripts/hw3_standing.py --readout     the readout errors under job 1's circuits, to job_1_readout.csv
"""
from __future__ import annotations

import csv, datetime, json, os, sys
from collections import Counter
from statistics import mean, median

DIR, DEVICE, MATERIAL, UNUSABLE = "results/hardware_v3", "ibm_fez", 10.0, 0.5
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
JOB_1 = datetime.datetime(2026, 12, 29, 14, 4, 47, tzinfo=IST)


def used_by(placement):
    """Two-qubit gates of job 1 on every coupler, over all circuits of one placement."""
    with open(f"{DIR}/jobs.jsonl", encoding="utf-8") as f:
        job = next(r for r in map(json.loads, f) if r["day"] == 1)
    total = Counter()
    for p in job["pubs"]:
        if p["placement"] == placement:
            for name, gates in p["couplers"].items():
                total[tuple(sorted(map(int, name.split("-"))))] += gates
    return total


def percentile(value, everything):
    return 100 * (sum(v < value for v in everything) + 0.5 * sum(v == value for v in everything)) / len(everything)


def standing(errors, gates):
    """(weighted mean percentile of the couplers, plain mean, mean percentile of the qubits by the mean error of their couplers, {coupler: percentile})"""
    usable = {k: v for k, v in errors.items() if v < UNUSABLE}
    each = {k: percentile(errors[k], usable.values()) for k in gates}
    around = {}
    for pair, v in usable.items():
        for q in pair:
            around.setdefault(q, []).append(v)
    around = {q: mean(v) for q, v in around.items()}
    qubits = {q for pair in gates for q in pair}
    return sum(each[k] * n for k, n in gates.items()) / sum(gates.values()), mean(each.values()), mean(percentile(around[q], around.values()) for q in qubits), each


def read(properties):
    """Two-qubit errors, the times they were measured, and readout errors, from one calibration record."""
    errors, dates = {}, {}
    for g in properties.gates:
        if g.gate == "cz":
            p = next(p for p in g.parameters if p.name == "gate_error")
            errors[tuple(sorted(g.qubits))], dates[tuple(sorted(g.qubits))] = float(p.value), p.date
    return errors, dates, [next(float(p.value) for p in q if p.name == "readout_error") for q in properties.qubits]


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def check(backend):
    gates, scored = used_by("greedy"), used_by("scored")
    then, now = read(backend.properties(datetime=JOB_1)), read(backend.properties(refresh=True))
    a, b = standing(then[0], gates), standing(now[0], gates)
    moved = abs(b[0] - a[0]) >= MATERIAL
    measured = Counter(d.astimezone(IST).strftime("%Y-%m-%d %H:00") for d in now[1].values()).most_common(1)[0]
    row = dict(checked=datetime.datetime.now(IST).isoformat(timespec="seconds"), device=DEVICE, couplers_changed=sum(then[0][k] != now[0][k] for k in then[0]), couplers=len(then[0]), most_measured_in_the_hour=measured[0], couplers_measured_then=measured[1],
               readout_changed=sum(x != y for x, y in zip(then[2], now[2])), qubits=len(now[2]), median_readout_at_job_1=round(median(then[2]), 5), median_readout_now=round(median(now[2]), 5), greedy_at_job_1=round(a[0], 1), greedy_now=round(b[0], 1), moved_by=round(b[0] - a[0], 1), plain_at_job_1=round(a[1], 1), plain_now=round(b[1], 1),
               qubits_at_job_1=round(a[2], 1), qubits_now=round(b[2], 1), scored_at_job_1=round(standing(then[0], scored)[0], 1), scored_now=round(standing(now[0], scored)[0], 1), limit=MATERIAL, verdict="MOVED" if moved else "NOT MOVED")
    path = f"{DIR}/standing.csv"
    old = list(csv.DictReader(open(path, encoding="utf-8"))) if os.path.exists(path) else []
    write(path, old + [row])
    for k, v in row.items():
        print(f"{k:28s}{v}")
    for k, n in gates.most_common():
        print(f"  coupler {k[0]}-{k[1]:<4d} {n:4d} gates  percentile {a[3][k]:5.1f} -> {b[3][k]:5.1f}")


def readout(backend):
    """The readout errors of the qubits that job 1 measured. The scored placement does not look at them."""
    errors = read(backend.properties(datetime=JOB_1))[2]
    with open(f"{DIR}/jobs.jsonl", encoding="utf-8") as f:
        job = next(r for r in map(json.loads, f) if r["day"] == 1)
    rows = [dict(circuit=p["circuit"], placement=p["placement"], mean_readout_error=round(mean(errors[q] for q in p["measured_qubits"]), 6), worst_readout_error=round(max(errors[q] for q in p["measured_qubits"]), 6)) for p in job["pubs"]]
    write(f"{DIR}/job_1_readout.csv", rows)
    by = {(r["circuit"], r["placement"]): r["mean_readout_error"] for r in rows}
    names = {c for c, _ in by}
    for placement in ("scored", "greedy"):
        print(placement, round(mean(by[c, placement] for c in names), 5))
    print("scored placement worse on", sum(by[c, "scored"] > by[c, "greedy"] for c in names), "of", len(names))


def history(backend, days=20):
    from concurrent.futures import ThreadPoolExecutor
    now, gates, rows, last = datetime.datetime.now(IST), used_by("greedy"), [], None
    times = [now - datetime.timedelta(hours=6 * i) for i in range(4 * days, -1, -1)]
    with ThreadPoolExecutor(4) as pool:
        records = [read(p) for p in pool.map(lambda t: backend.properties(datetime=t), times) if p is not None]
    for errors, dates, _ in records:
        if errors != last:
            at = sorted(dates.values())[len(dates) // 2].astimezone(IST)
            value = standing(errors, gates)[0]
            rows.append(dict(device=DEVICE, median_time_measured=at.isoformat(timespec="minutes"), couplers_changed="" if last is None else sum(errors[k] != last.get(k) for k in errors), hours_since_the_update_before="" if not rows else round((at - datetime.datetime.fromisoformat(rows[-1]["median_time_measured"])).total_seconds() / 3600, 1),
                             greedy_standing=round(value, 1), moved_by="" if not rows else round(value - rows[-1]["greedy_standing"], 1)))
            last = errors
    write(f"{DIR}/standing_history.csv", rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    from qiskit_ibm_runtime import QiskitRuntimeService
    device = QiskitRuntimeService().backend(DEVICE)             # the ONLY credential path
    {"--history": history, "--readout": readout}.get("".join(sys.argv[1:]), check)(device)

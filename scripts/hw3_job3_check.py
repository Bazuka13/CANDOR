"""May job 3 of hardware experiment 1 be asked for today? The two conditions of docs/HARDWARE_PREREG_V3.md, section 26. Reads the account, sends nothing.

(a) IBM measured the two-qubit errors again after job 2, AND greedy starts on no qubit that it started on in jobs 1 or 2.
(b) No coupler that the greedy circuits would use has a reported error above 0.80%.

The 18 circuits are those that hw3_run.py would send now. Each check is added to results/hardware_v3/job_3_checks.csv and to the table in docs/HARDWARE_SCHEDULE.md.
A yes only means that the owner is asked. This script cannot send a job.
"""
from __future__ import annotations

import csv, datetime, json, os, sys
from multiprocessing import Pool
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

from hw3_circuits import builders  # noqa: E402
from hw3_run import DEVICE, DIR, PLAN, build_pair, noise_data, records, usable_device  # noqa: E402
from hw3_standing import IST, read, write  # noqa: E402

LIMIT, REMEASURED, WANTED = 0.0080, 100, 18
SCHEDULE, OUT, MARK = "docs/HARDWARE_SCHEDULE.md", f"{DIR}/job_3_checks.csv", "<!-- job 3 checks: scripts/hw3_job3_check.py adds a row above this line -->"


def used_qubits(pub):
    return set(pub["l2p_initial"]) | set(pub["l2p_final"]) | {int(q) for c in pub["couplers"] for q in c.split("-")}


def prepare():
    """In each worker: what build_pair needs, read once from the account."""
    global READY
    from qiskit_ibm_runtime import QiskitRuntimeService
    backend = QiskitRuntimeService().backend(DEVICE)            # the ONLY credential path
    hw = usable_device(backend)[0]
    READY = builders(), hw, backend, noise_data(backend, hw)


def greedy_half(job):
    """The greedy version of one candidate, or None if hw3_run.py would pass it over today."""
    entry, gain = job
    build, hw, backend, noise = READY
    pair, _ = build_pair(entry, build[entry["circuit"]], hw, backend, gain, noise)
    return pair and next({k: v for k, v in p.items() if k != "native"} for p in pair if p["placement"] == "greedy")


def first_that_qualify(used, workers=6):
    """The same circuits as hw3_run.build_day: the first WANTED candidates in list order that qualify. Several at a time, because on a clean place all 599 have to be tried."""
    with open(PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    if plan["circuits_per_job"] != {"qaoa": WANTED}:
        raise SystemExit("the plan holds another number of circuits per job")
    jobs, found = [(e, plan["minimum_predicted_gain"]) for e in plan["candidates"]["qaoa"] if e["circuit"] not in used], []
    with Pool(workers, prepare) as pool:
        for one in pool.imap(greedy_half, jobs):                # in order
            found += [one] if one else []
            if len(found) == WANTED:
                break
    return found


def verdict(changed, overlap, worst, circuits):
    """(condition a, condition b, what follows). `worst` is None if no circuit qualifies."""
    a, b = changed >= REMEASURED and overlap == 0, worst is not None and worst <= LIMIT
    if circuits < WANTED:
        return a, b, f"NO REQUEST: only {circuits} of {WANTED} circuits have a predicted gain of 0.05"
    if a and b:
        return a, b, "ASK THE OWNER: both conditions hold"
    if a:
        return a, b, "NO REQUEST: greedy has moved onto another bad coupler, so the job would repeat job 2"
    why = "the two-qubit errors are those of job 2" if changed < REMEASURED else f"greedy shares {overlap} starting qubits with jobs 1 and 2"
    return a, b, f"NO REQUEST: {why}" + ("" if b else ", and it would use a coupler above 0.80%")


def main(backend):
    jobs = {r["day"]: r for r in records(DIR)}
    if set(jobs) != {1, 2}:
        raise SystemExit(f"jobs on record: {sorted(jobs)}. This check is for the time after job 2 and before job 3")
    greedy = {d: [p for p in r["pubs"] if p["placement"] == "greedy"] for d, r in jobs.items()}
    then = read(backend.properties(datetime=datetime.datetime.fromisoformat(jobs[2]["submitted_utc"])))[0]
    errors, dates, _ = read(backend.properties(refresh=True))
    mine = first_that_qualify({p["circuit"] for r in jobs.values() for p in r["pubs"]})
    start, touched = {q for p in mine for q in p["l2p_initial"]}, set().union(*map(used_qubits, mine))
    before = {d: {q for p in greedy[d] for q in p["l2p_initial"]} for d in greedy}
    changed = sum(errors[k] != then.get(k) for k in errors)
    worst = max((p["worst_coupler_error"] for p in mine), default=None)
    bad = sorted({c for p in mine for c in p["couplers"] if errors[tuple(sorted(map(int, c.split("-"))))] > LIMIT})
    a, b, what = verdict(changed, len(start & (before[1] | before[2])), worst, len(mine))
    row = dict(checked=datetime.datetime.now(IST).isoformat(timespec="minutes"), errors_measured=sorted(dates.values())[len(dates) // 2].astimezone(IST).isoformat(timespec="minutes"), couplers_changed_since_job_2=changed, couplers=len(errors), circuits=len(mine), greedy_start_qubits=len(start), shared_with_job_1=len(start & before[1]), shared_with_job_2=len(start & before[2]),
               all_greedy_qubits=len(touched), of_these_used_by_greedy_before=len(touched & set().union(*(used_qubits(p) for d in greedy for p in greedy[d]))), worst_coupler_error=worst, couplers_above_limit=" ".join(bad), greedy_circuits_above_limit=sum(p["worst_coupler_error"] > LIMIT for p in mine), condition_a=a, condition_b=b, verdict=what)
    old = list(csv.DictReader(open(OUT, encoding="utf-8"))) if os.path.exists(OUT) else []
    write(OUT, old + [row])
    with open(SCHEDULE, encoding="utf-8") as f:
        text = f.read()
    if MARK not in text:
        raise SystemExit(f"{SCHEDULE} has no table for the checks")
    when = lambda t: datetime.datetime.fromisoformat(t).strftime("%d %b, %H:%M").lstrip("0")
    line = f"| {when(row['checked'])} | {when(row['errors_measured'])}, {changed} of {len(errors)} couplers changed since job 2 | {row['shared_with_job_1']} and {row['shared_with_job_2']} of {len(start)} | {'none' if worst is None else f'{100 * worst:.2f}%'}{' (' + ', '.join(bad) + ')' if bad else ''} | {'Holds' if a else '**Fails**'} | {'Holds' if b else '**Fails**'} | {what} |\n"
    with open(SCHEDULE, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.replace(MARK, line + MARK))
    for k, v in row.items():
        print(f"{k:34s}{v}")


if __name__ == "__main__":
    from qiskit_ibm_runtime import QiskitRuntimeService
    main(QiskitRuntimeService().backend(DEVICE))                # the ONLY credential path

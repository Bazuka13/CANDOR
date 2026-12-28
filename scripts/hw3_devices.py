"""Which IBM devices the instance offers today: queue, calibration, and the errors the power calculation needs. Reads only, submits nothing.

Writes results/hardware_v3/devices.json: for every device its size, status, queue and calibration time, the median errors and times, the
error of every coupler and the readout error of every qubit. Also results/hardware_v3/calibration_history.json: the same errors on each of the last
DAYS days, which show how much a prediction loses when the calibration moves on. scripts/hw3_power.py reads both, so the calculation can be repeated
without an account.

CREDENTIALS: only `QiskitRuntimeService()` with no arguments (tests/test_ibm_job_script.py). Of the usage record only the fields in QUOTA_FIELDS
are read. The library's own messages are switched off, because they can name the instance.

With --after it writes only the history, to results/hardware_v3/calibration_after.json, once the last job has run: section 21 of the plan scores the executed
routes again with the next calibration. The two files above are inputs of the power calculation and stay as they are.

Usage: python scripts/hw3_devices.py [--after]
"""
from __future__ import annotations

import datetime, json, logging, sys, warnings
from statistics import median

OUT, HISTORY, AFTER, DAYS = "results/hardware_v3/devices.json", "results/hardware_v3/calibration_history.json", "results/hardware_v3/calibration_after.json", 8
QUOTA_FIELDS = ("usage_consumed_seconds", "usage_limit_seconds", "usage_remaining_seconds", "usage_limit_reached")


def describe(backend):
    target, status = backend.target, backend.status()
    name = next(g for g in ("cz", "ecr", "cx") if g in target.operation_names)
    couplers = {}
    for pair, p in target[name].items():
        if p is not None and p.error is not None:
            key = "-".join(map(str, sorted(pair)))
            couplers[key] = min(couplers.get(key, 1.0), float(p.error))
    readout = [getattr(target["measure"].get((q,)), "error", None) for q in range(backend.num_qubits)]
    qubits, half = target.qubit_properties, 0.5
    updated = backend.properties().last_update_date
    return dict(qubits=backend.num_qubits, processor=" r".join(str(backend.processor_type.get(k, "")) for k in ("family", "revision")), operational=bool(status.operational), status=str(status.status_msg), jobs_waiting=int(status.pending_jobs),
                calibration=updated.isoformat(), two_qubit_gate=name, couplers=len(couplers), couplers_at_half_or_more=sum(e >= half for e in couplers.values()),
                median_two_qubit_error=median(couplers.values()), gate_seconds=median(p.duration for p in target[name].values() if p is not None and p.duration),
                median_t1=median(q.t1 for q in qubits if q is not None and q.t1), median_t2=median(q.t2 for q in qubits if q is not None and q.t2), median_readout_error=median(e for e in readout if e is not None),
                coupler_errors=couplers, readout_errors=readout)


def past(backend, when):
    """Coupler and readout errors of the calibration that was valid at `when`."""
    properties = backend.properties(datetime=when)
    couplers = {}
    for gate in properties.gates:
        if gate.gate == "cz":
            key, found = "-".join(map(str, sorted(gate.qubits))), [float(p.value) for p in gate.parameters if p.name == "gate_error"]
            couplers[key] = min([couplers.get(key, 1.0), *found])
    value = lambda q, name: next((float(p.value) for p in properties.qubits[q] if p.name == name), None)
    return dict(calibration=properties.last_update_date.isoformat(), coupler_errors=dict(sorted(couplers.items())), readout_errors=[value(q, "readout_error") for q in range(len(properties.qubits))])


def main():
    logging.disable(logging.CRITICAL); warnings.filterwarnings("ignore")
    from qiskit_ibm_runtime import QiskitRuntimeService
    try:
        service = QiskitRuntimeService()                        # the ONLY credential path
        backends, now = service.backends(simulator=False), datetime.datetime.now(datetime.timezone.utc)
        found = {b.name: describe(b) for b in backends}
        history = {b.name: [past(b, now - datetime.timedelta(days=d)) for d in reversed(range(DAYS))] for b in backends}
        raw = service.usage()
    except Exception as problem:                                # its text could name the instance
        sys.exit(f"the account could not be read: {type(problem).__name__}")
    quota = {k: raw[k] for k in QUOTA_FIELDS if k in raw}
    if "--after" in sys.argv:
        with open(AFTER, "w", encoding="utf-8", newline="\n") as f:
            json.dump(dict(source="reported by IBM, not measured here", read_utc=now.isoformat(timespec="seconds"), devices=history), f, separators=(",", ":")); f.write("\n")
        return print(AFTER, {n: [d["calibration"] for d in days] for n, days in history.items()})
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(source="reported by IBM, not measured here", read_utc=now.isoformat(timespec="seconds"), quota=quota, devices=found), f, indent=1); f.write("\n")
    with open(HISTORY, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(source="reported by IBM, not measured here", devices=history), f, separators=(",", ":")); f.write("\n")
    for name, days in history.items():
        print(name, "calibrations:", [d["calibration"] for d in days])
    for name, d in sorted(found.items()):
        print(name, {k: v for k, v in d.items() if k not in ("coupler_errors", "readout_errors")})
    print("quota", quota)


if __name__ == "__main__":
    main()

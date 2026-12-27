"""Which IBM devices the instance offers today: queue, calibration, and the errors the power calculation needs. Reads only, submits nothing.

Writes results/hardware_v3/devices.json: for every device its size, status, queue and calibration time, the median errors and times, the
error of every coupler and the readout error of every qubit. scripts/hw3_power.py reads it, so the calculation can be repeated without an account.

CREDENTIALS: only `QiskitRuntimeService()` with no arguments (tests/test_ibm_job_script.py). Of the usage record only the fields in QUOTA_FIELDS
are read. The library's own messages are switched off, because they can name the instance.

Usage: python scripts/hw3_devices.py
"""
from __future__ import annotations

import datetime, json, logging, sys, warnings
from statistics import median

OUT = "results/hardware_v3/devices.json"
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


def main():
    logging.disable(logging.CRITICAL); warnings.filterwarnings("ignore")
    from qiskit_ibm_runtime import QiskitRuntimeService
    try:
        service = QiskitRuntimeService()                        # the ONLY credential path
        found = {b.name: describe(b) for b in service.backends(simulator=False)}
        raw = service.usage()
    except Exception as problem:                                # its text could name the instance
        sys.exit(f"the account could not be read: {type(problem).__name__}")
    quota = {k: raw[k] for k in QUOTA_FIELDS if k in raw}
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(source="reported by IBM, not measured here", read_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), quota=quota, devices=found), f, indent=1); f.write("\n")
    for name, d in sorted(found.items()):
        print(name, {k: v for k, v in d.items() if k not in ("coupler_errors", "readout_errors")})
    print("quota", quota)


if __name__ == "__main__":
    main()

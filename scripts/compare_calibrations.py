"""Compare a backend's reported calibration at two submission times. Submits nothing.

For each time, reads `backend.properties(datetime=...)` and records:
  * the calibration timestamp (`last_update_date`);
  * every two-qubit (CZ) gate error, and the date stamped on each of those values;
  * how many single-qubit gate errors, readout errors, T1 and T2 values differ.
QRoute routes on the two-qubit errors only, so those decide whether routing can change.

Writes results/hardware/calibration_compare_<label>.json.

CREDENTIALS: only `QiskitRuntimeService()` with no arguments (tests/test_ibm_job_script.py).

    python scripts/compare_calibrations.py ibm_fez day1_vs_day2 2026-12-18T18:14:39Z now
    python scripts/compare_calibrations.py ibm_fez <label> <t_a> <t_b> results/hardware/<job>_resources.json

With a resources file (scripts/router_resources.py) it also reports, per circuit, the two-qubit
error at both times on every coupler that circuit's executed pubs actually used.
"""

from __future__ import annotations

import datetime as dt
import io
import json
import os
import sys

OUT_DIR = os.path.join("results", "hardware")
TWO_Q = ("cz", "cx", "ecr")


def _when(s: str):
    if s == "now":
        return None
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def _gate_errors(props, names):
    out = {}
    for g in props.gates:
        if g.gate in names:
            for p in g.parameters:
                if p.name == "gate_error":
                    out[(g.gate, tuple(g.qubits))] = (float(p.value), p.date.isoformat())
    return out


def _qubit_prop(props, q, name):
    try:
        return float(props.qubit_property(q, name)[0])
    except Exception:
        return None


def main() -> None:
    backend_name, label, t_a, t_b = sys.argv[1:5]
    resources_path = sys.argv[5] if len(sys.argv) > 5 else None
    from qiskit_ibm_runtime import QiskitRuntimeService
    backend = QiskitRuntimeService().backend(backend_name)   # the ONLY credential path
    snaps = {}
    for key, t in (("a", t_a), ("b", t_b)):
        w = _when(t)
        snaps[key] = backend.properties(datetime=w) if w else backend.properties()

    a2, b2 = _gate_errors(snaps["a"], TWO_Q), _gate_errors(snaps["b"], TWO_Q)
    common = sorted(set(a2) & set(b2))
    changed_2q = [k for k in common if abs(a2[k][0] - b2[k][0]) > 1e-12]
    def _by_day(d):
        out = {}
        for v in d.values():
            out[v[1][:10]] = out.get(v[1][:10], 0) + 1
        return dict(sorted(out.items()))
    restamped = [dict(gate=k[0], qubits=list(k[1]), error_a=a2[k][0], error_b=b2[k][0],
                      date_a=a2[k][1], date_b=b2[k][1])
                 for k in common if a2[k][1] != b2[k][1]]
    span = lambda d: [min(v[1] for v in d.values()), max(v[1] for v in d.values())]

    a1, b1 = _gate_errors(snaps["a"], ("sx", "x")), _gate_errors(snaps["b"], ("sx", "x"))
    changed_1q = sum(abs(a1[k][0] - b1[k][0]) > 1e-12 for k in a1 if k in b1)
    qprops = {}
    for name in ("readout_error", "T1", "T2"):
        n = ch = 0
        for q in range(backend.num_qubits):
            x, y = _qubit_prop(snaps["a"], q, name), _qubit_prop(snaps["b"], q, name)
            if x is None or y is None:
                continue
            n += 1
            ch += abs(x - y) > 1e-15
        qprops[name] = dict(changed=ch, compared=n)

    out = dict(
        backend=backend_name, label=label, source="IBM backend properties (reported calibration)",
        query_a=t_a, query_b=t_b,
        calibration_timestamp_a=snaps["a"].last_update_date.isoformat(),
        calibration_timestamp_b=snaps["b"].last_update_date.isoformat(),
        timestamps_differ=snaps["a"].last_update_date != snaps["b"].last_update_date,
        two_qubit=dict(gates=sorted({k[0] for k in common}), compared=len(common),
                       changed=len(changed_2q),
                       measured_on_by_day_a=_by_day(a2), measured_on_by_day_b=_by_day(b2),
                       measured_span_a=span(a2), measured_span_b=span(b2),
                       restamped_with_new_date=restamped),
        single_qubit_gate_error=dict(changed=changed_1q, compared=len(a1)),
        qubit_properties=qprops,
        note=("QRoute's noise model uses the two-qubit gate errors only. If they are unchanged, "
              "QRoute routes identically even though the calibration timestamp moved."),
    )
    if resources_path:
        with io.open(resources_path, encoding="utf-8") as f:
            res = json.load(f)
        def _err(d, a, b):
            vals = [d[k][0] for k in d if set(k[1]) == {a, b}]
            return min(vals) if vals else None
        used = {}
        for cname, v in res["circuits"].items():
            cps = sorted({c for r in ("A*-noise+comm", "Qiskit-Sabre") for c in v[r]["couplers"]})
            per = []
            for c in cps:
                a, b = map(int, c.split("-"))
                ea, eb = _err(a2, a, b), _err(b2, a, b)
                per.append(dict(coupler=c, error_a=ea, error_b=eb,
                                relative_change=None if not ea else round((eb - ea) / ea, 4)))
            rel = [abs(x["relative_change"]) for x in per if x["relative_change"] is not None]
            used[cname] = dict(couplers=per, n_couplers=len(per), n_changed=sum(
                abs((x["error_b"] or 0) - (x["error_a"] or 0)) > 1e-12 for x in per),
                max_abs_relative_change=max(rel) if rel else None)
        out["used_couplers"] = dict(resources=resources_path, circuits=used)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, f"calibration_compare_{label}.json")
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

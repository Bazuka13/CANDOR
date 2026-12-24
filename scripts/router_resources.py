"""Which physical qubits and couplers each router's executed circuit used. Submits nothing.

Reads IBM's copy of the executed circuits (`job.inputs`) for a recorded day run and writes
results/hardware/<job>_resources.json: per (circuit, router) the active physical qubits, the
couplers carrying two-qubit gates with their gate counts, and the native depth; per circuit,
the qubits and couplers used by only one router.

CREDENTIALS: only `QiskitRuntimeService()` with no arguments (tests/test_ibm_job_script.py).

    python scripts/router_resources.py dcj6uue3bgfs73dols90
"""

from __future__ import annotations

import io
import json
import os
import sys
from collections import Counter

OUT_DIR = os.path.join("results", "hardware")
CANDOR, SABRE = "A*-noise+comm", "Qiskit-Sabre"


def main() -> None:
    job_id = sys.argv[1]
    with io.open(os.path.join(OUT_DIR, "jobs.jsonl"), encoding="utf-8") as f:
        rec = next(r for r in map(json.loads, f) if r["job_id"] == job_id)
    from qiskit_ibm_runtime import QiskitRuntimeService
    job = QiskitRuntimeService().job(job_id)   # the ONLY credential path
    per = {}
    for pub, meta in zip(job.inputs["pubs"], rec["pubs"]):
        c = pub[0] if isinstance(pub, (tuple, list)) else pub
        ops = [i for i in c.data if i.operation.name != "barrier"]
        qubits = sorted({c.find_bit(q).index for i in ops for q in i.qubits})
        cz = Counter(tuple(sorted(c.find_bit(q).index for q in i.qubits))
                     for i in ops if i.operation.num_qubits == 2)
        per[(meta["circuit"], meta["router"])] = dict(
            qubits=qubits, two_qubit_gates=sum(cz.values()),
            couplers={f"{a}-{b}": n for (a, b), n in sorted(cz.items())}, native_depth=c.depth())
    circuits = list(dict.fromkeys(m["circuit"] for m in rec["pubs"]))
    out = dict(job_id=job_id, backend=rec["backend"], source="executed circuits from IBM job inputs",
               circuits={})
    for name in circuits:
        q, s = per[(name, CANDOR)], per[(name, SABRE)]
        out["circuits"][name] = {
            CANDOR: q, SABRE: s,
            # These two keys keep their old spelling: they are keys in the frozen
            # results/hardware/*_resources.json records (D-42).
            "qubits_only_qroute": sorted(set(q["qubits"]) - set(s["qubits"])),
            "qubits_only_sabre": sorted(set(s["qubits"]) - set(q["qubits"])),
            "couplers_only_qroute": sorted(set(q["couplers"]) - set(s["couplers"])),
            "couplers_only_sabre": sorted(set(s["couplers"]) - set(q["couplers"])),
        }
    out["same_qubits_and_couplers_for_every_circuit"] = all(
        not (v["qubits_only_qroute"] or v["qubits_only_sabre"]
             or v["couplers_only_qroute"] or v["couplers_only_sabre"])
        for v in out["circuits"].values())
    path = os.path.join(OUT_DIR, f"{job_id}_resources.json")
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    for name, v in out["circuits"].items():
        print(f"{name:13s} 2Q gates CANDOR {v[CANDOR]['two_qubit_gates']} / SABRE {v[SABRE]['two_qubit_gates']}; "
              f"depth {v[CANDOR]['native_depth']} / {v[SABRE]['native_depth']}; "
              f"differing qubits {v['qubits_only_qroute'] + v['qubits_only_sabre']}, "
              f"differing couplers {v['couplers_only_qroute'] + v['couplers_only_sabre']}")
    print("same qubits and couplers for every circuit:", out["same_qubits_and_couplers_for_every_circuit"])
    print(f"wrote {path}")


if __name__ == "__main__":
    main()

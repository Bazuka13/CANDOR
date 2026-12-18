"""Retrieve a finished IBM job, verify what ran, and score it against the ideal output.

Submits nothing. Reads one existing job by ID and writes four files to results/hardware/:

  <job>_counts.json      the HARDWARE counts, per pub, exactly as returned
  <job>_mapping.json     which router's circuit each pub is, and the measured bit mapping
  <circuit>_ideal.json   the IDEAL output distribution (exact noiseless statevector)
  <job>_fidelity.csv     Hellinger fidelity of each pub's HARDWARE counts against the ideal

What is checked, against the circuits IBM actually executed (`job.inputs`), not a rebuild
(a rebuild today would use newer calibration and could route differently):

  1. Router identity. Each pub's native gate counts must equal the counts recorded for one
     router at submission, and that router must be the one `pub_order` puts there.
  2. Bit mapping. Every measurement in the executed circuit must read physical qubit
     `l2p_final[i]` into classical bit i, for every logical qubit i.
  3. End to end. The executed circuit, reduced to its active qubits and simulated WITHOUT
     noise, must reproduce the ideal distribution (Hellinger fidelity 1 to numerical
     precision). This is what makes the comparison meaningful: it proves that counts key
     `b5 b4 b3 b2 b1 b0` and ideal key `b5 ... b0` both mean logical qubit i in bit i.

Any failed check stops the script before anything is written.

Bit order: Qiskit's convention throughout. In a key such as "010011", the RIGHTMOST
character is classical bit 0, which holds logical qubit 0.

CREDENTIALS: only `QiskitRuntimeService()` with no arguments, used only to fetch the job.
Nothing secret is read, printed or written (tests/test_ibm_job_script.py).

    python scripts/analyse_ibm_job.py dcimrksf4m3s73cdnik0
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from typing import Dict, List

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qiskit import QuantumCircuit  # noqa: E402
from qiskit.quantum_info import Statevector, hellinger_fidelity  # noqa: E402

from qroute.benchmarks import SUITE  # noqa: E402

OUT_DIR = os.path.join("results", "hardware")
RECORDS = os.path.join(OUT_DIR, "jobs.jsonl")
N_BOOT = 2000
BOOT_SEED = 20261218

# Why not the percentile bootstrap: resampling an EMPIRICAL distribution adds shot noise a
# second time, and Hellinger fidelity falls as noise is added, so the resampled values sit
# systematically below the observed one. On the first job the percentile "95% CI" for QRoute
# was [0.9267, 0.9541] around an observed 0.9551 -- it excluded its own point estimate. The
# bootstrap's SPREAD is still a fair estimate of shot-noise variability, so the interval is
# centred on the observed value and takes only its width from the bootstrap.
INTERVAL_METHOD = ("observed +/- 1.96 x bootstrap SE (2,000 multinomial resamples of the counts); "
                   "shot noise only, one job, one calibration window")


class CheckFailed(RuntimeError):
    pass


def _record(job_id: str) -> Dict:
    with io.open(RECORDS, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["job_id"] == job_id:
                return r
    raise CheckFailed(f"no submission record for {job_id} in {RECORDS}")


def _pub_circuit(pub) -> QuantumCircuit:
    return pub[0] if isinstance(pub, (tuple, list)) else getattr(pub, "circuit", pub)


def _native_ops(circ: QuantumCircuit) -> Dict[str, int]:
    return {k: int(v) for k, v in circ.count_ops().items()}


def _measured_map(circ: QuantumCircuit) -> Dict[int, int]:
    """classical bit index -> physical qubit index, read from the executed circuit."""
    out: Dict[int, int] = {}
    for inst in circ.data:
        if inst.operation.name == "measure":
            q = circ.find_bit(inst.qubits[0]).index
            c = circ.find_bit(inst.clbits[0]).index
            if c in out:
                raise CheckFailed(f"classical bit {c} is written twice")
            out[c] = q
    return out


def _noiseless_distribution(circ: QuantumCircuit, clbit_to_phys: Dict[int, int]) -> Dict[str, float]:
    """Exact output distribution of the executed circuit, keyed in clbit order.

    Reduces the 156-qubit circuit to the qubits it actually touches, drops measurements
    and barriers, and takes the statevector. `qargs` lists the measured qubits in
    classical-bit order, so qargs[0] (classical bit 0) is the rightmost key character.
    """
    active = sorted({circ.find_bit(q).index for inst in circ.data
                     if inst.operation.name not in ("barrier",) for q in inst.qubits})
    idx = {p: i for i, p in enumerate(active)}
    red = QuantumCircuit(len(active))
    for inst in circ.data:
        if inst.operation.name in ("measure", "barrier"):
            continue
        red.append(inst.operation, [idx[circ.find_bit(q).index] for q in inst.qubits])
    qargs = [idx[clbit_to_phys[c]] for c in range(len(clbit_to_phys))]
    probs = Statevector(red).probabilities_dict(qargs=qargs)
    return {k: float(v) for k, v in probs.items() if v > 1e-15}


def _ideal(circuit_name: str) -> Dict[str, float]:
    circ = SUITE[circuit_name]().remove_final_measurements(inplace=False)
    probs = Statevector(circ).probabilities_dict()
    return {k: float(v) for k, v in probs.items() if v > 1e-15}


def _to_vec(dist: Dict[str, float], keys: List[str]) -> np.ndarray:
    return np.array([dist.get(k, 0.0) for k in keys], dtype=float)


def _boot_fidelities(counts: Dict[str, int], ideal: Dict[str, float], rng) -> np.ndarray:
    """Shot-noise CI: resample the observed counts multinomially and recompute F."""
    keys = sorted(set(counts) | set(ideal))
    shots = sum(counts.values())
    p_obs = _to_vec(counts, keys) / shots
    q = _to_vec(ideal, keys)
    draws = rng.multinomial(shots, p_obs, size=N_BOOT) / shots
    return (np.sqrt(draws * q).sum(axis=1)) ** 2


def _ceiling(ideal: Dict[str, float], shots: int, rng) -> np.ndarray:
    """F that a PERFECT device would score with this many shots (finite-sample bias)."""
    keys = sorted(ideal)
    q = _to_vec(ideal, keys)
    draws = rng.multinomial(shots, q / q.sum(), size=N_BOOT) / shots
    return (np.sqrt(draws * q).sum(axis=1)) ** 2


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("job_id")
    args = ap.parse_args()
    job_id = args.job_id
    rec = _record(job_id)

    from qiskit_ibm_runtime import QiskitRuntimeService
    job = QiskitRuntimeService().job(job_id)   # the ONLY credential path; nothing passed in

    status = str(job.status())
    backend = job.backend().name
    if status not in ("DONE", "JobStatus.DONE"):
        raise CheckFailed(f"job status is {status}, not DONE")
    if backend != rec["backend"]:
        raise CheckFailed(f"backend {backend} != recorded {rec['backend']}")

    pubs = job.inputs["pubs"]
    result = job.result()
    if len(pubs) != len(rec["pub_order"]) or len(result) != len(pubs):
        raise CheckFailed("pub count differs from the submission record")

    ideal = _ideal(rec["circuit"])
    n_logical = len(next(iter(ideal)))
    mapping_out, counts_out, rows = [], [], []
    rng = np.random.default_rng(BOOT_SEED)
    boots: Dict[str, np.ndarray] = {}

    for i, (pub, pub_res) in enumerate(zip(pubs, result)):
        circ = _pub_circuit(pub)
        router = rec["pub_order"][i]
        meta = rec["routers"][router]

        # 1. Router identity, from IBM's copy of the executed circuit.
        ops = _native_ops(circ)
        matches = [r for r, m in rec["routers"].items() if m["native_ops"] == ops]
        if matches != [router]:
            raise CheckFailed(f"pub {i}: native ops {ops} match {matches}, expected only [{router}]")

        # 2. Bit mapping.
        measured = _measured_map(circ)
        expected = {c: p for c, p in enumerate(meta["l2p_final"])}
        if measured != expected:
            raise CheckFailed(f"pub {i}: measured map {measured} != l2p_final map {expected}")
        if len(measured) != n_logical:
            raise CheckFailed(f"pub {i}: {len(measured)} measured bits, ideal has {n_logical}")

        # 3. End to end: the executed circuit, noiseless, must reproduce the ideal.
        noiseless = _noiseless_distribution(circ, measured)
        f_e2e = hellinger_fidelity(noiseless, ideal)
        if f_e2e < 1 - 1e-9:
            raise CheckFailed(f"pub {i}: executed circuit without noise gives F={f_e2e} against ideal")

        field = list(pub_res.data.keys())[0]
        counts = {k: int(v) for k, v in pub_res.data[field].get_counts().items()}
        shots = sum(counts.values())
        if shots != rec["shots"]:
            raise CheckFailed(f"pub {i}: {shots} shots returned, {rec['shots']} recorded")

        f_hw = hellinger_fidelity(counts, ideal)
        b = _boot_fidelities(counts, ideal, rng)
        boots[router] = b

        mapping_out.append(dict(
            pub=i, router=router, identified_by="native gate counts of the executed circuit",
            native_ops=ops, clbit_to_physical_qubit={str(c): p for c, p in sorted(measured.items())},
            l2p_final=meta["l2p_final"], l2p_initial=meta["l2p_initial"],
            check_router_identity="passed", check_bit_mapping="passed",
            check_end_to_end_noiseless_fidelity=round(f_e2e, 12),
        ))
        counts_out.append(dict(pub=i, router=router, classical_register=field, shots=shots,
                               counts=dict(sorted(counts.items()))))
        rows.append(dict(
            job_id=job_id, backend=backend, circuit=rec["circuit"], pub=i, router=router,
            shots=shots, source="HARDWARE",
            hellinger_fidelity=round(f_hw, 6),
            shot_noise_se=round(float(np.std(b, ddof=1)), 6),
            ci95_low=round(f_hw - 1.96 * float(np.std(b, ddof=1)), 6),
            ci95_high=round(f_hw + 1.96 * float(np.std(b, ddof=1)), 6),
            interval_method=INTERVAL_METHOD,
            predicted_esp_model=meta["esp_model"],
            label=("HARDWARE result: measured counts from the device against the exact ideal "
                   "distribution. Not simulation. predicted_esp_model is a model prediction, "
                   "not a measurement, and is a different quantity from Hellinger fidelity."),
        ))

    # Finite-shot ceiling: a perfect device would not score 1.0 with this many shots.
    ceil = _ceiling(ideal, rec["shots"], rng)
    # Router difference, shot noise only (one job, one calibration window).
    r0, r1 = rec["pub_order"]
    diff = boots[r0] - boots[r1]
    d_obs = rows[0]["hellinger_fidelity"] - rows[1]["hellinger_fidelity"]
    rows.append(dict(
        job_id=job_id, backend=backend, circuit=rec["circuit"], pub="", router=f"{r0} minus {r1}",
        shots=rec["shots"], source="HARDWARE",
        hellinger_fidelity=round(d_obs, 6),
        shot_noise_se=round(float(np.std(diff, ddof=1)), 6),
        ci95_low=round(d_obs - 1.96 * float(np.std(diff, ddof=1)), 6),
        ci95_high=round(d_obs + 1.96 * float(np.std(diff, ddof=1)), 6),
        interval_method=INTERVAL_METHOD,
        predicted_esp_model="",
        label=("Difference in HARDWARE fidelity. CI covers shot noise only, from ONE job in ONE "
               "calibration window; it says nothing about variation across days or circuits."),
    ))
    rows.append(dict(
        job_id=job_id, backend="(none: computed)", circuit=rec["circuit"], pub="",
        router="shot-noise ceiling (perfect device)", shots=rec["shots"], source="COMPUTED",
        hellinger_fidelity=round(float(np.median(ceil)), 6),
        shot_noise_se=round(float(np.std(ceil, ddof=1)), 6),
        ci95_low=round(float(np.percentile(ceil, 2.5)), 6),
        ci95_high=round(float(np.percentile(ceil, 97.5)), 6),
        interval_method="median and 2.5-97.5 percentile range of 2,000 simulated perfect-device runs",
        predicted_esp_model="",
        label=("Not a hardware result. Fidelity a noiseless device would score with this many "
               "shots, from sampling the ideal distribution; the best any router could reach."),
    ))

    os.makedirs(OUT_DIR, exist_ok=True)
    common = dict(job_id=job_id, backend=backend, circuit=rec["circuit"],
                  bit_order="Qiskit little-endian: rightmost key character is classical bit 0, "
                            "which holds logical qubit 0")
    _write_json(os.path.join(OUT_DIR, f"{job_id}_counts.json"), dict(
        common, source="HARDWARE", status=status,
        note="Raw counts as returned by IBM Quantum. Hardware, not simulation.",
        execution_metadata=_jsonable(result.metadata.get("execution")),
        pubs=counts_out))
    _write_json(os.path.join(OUT_DIR, f"{job_id}_mapping.json"), dict(common, pubs=mapping_out))
    _write_json(os.path.join(OUT_DIR, f"{rec['circuit']}_ideal.json"), dict(
        circuit=rec["circuit"], source="IDEAL",
        note=("Exact noiseless output distribution from the statevector of the unrouted circuit. "
              "Neither hardware nor noisy simulation. Outcomes with probability below 1e-15 omitted."),
        bit_order=common["bit_order"], probabilities=dict(sorted(ideal.items()))))
    path = os.path.join(OUT_DIR, f"{job_id}_fidelity.csv")
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    for m in mapping_out:
        print(f"pub {m['pub']}: {m['router']:15s} identity=passed bit_mapping=passed "
              f"end_to_end_noiseless_F={m['check_end_to_end_noiseless_fidelity']}")
    for r in rows:
        print(f"[{r['source']:8s}] {r['router']:38s} F={r['hellinger_fidelity']} "
              f"CI95=[{r['ci95_low']}, {r['ci95_high']}]")
    print(f"wrote 4 files to {OUT_DIR}")


def _jsonable(o):
    try:
        json.dumps(o)
        return o
    except TypeError:
        return json.loads(json.dumps(o, default=str))


def _write_json(path: str, obj) -> None:
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=1, sort_keys=False)
        f.write("\n")


if __name__ == "__main__":
    main()

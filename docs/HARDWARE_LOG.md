# Hardware job log

One entry per IBM Quantum job. These are the only **hardware** results in the project;
everything else is simulation. Machine-readable records, written by `scripts/ibm_test_job.py`
at submission, are in `results/hardware/jobs.jsonl`. Results are added here only after they
are retrieved and matched to their job record.

---

## Job 1: test job

| Field | Value | Source |
|---|---|---|
| **Job ID** | `dcimrksf4m3s73cdnik0` | `jobs.jsonl`; IBM console |
| **Device** | `ibm_fez` (156 qubits) | `jobs.jsonl`; script output |
| **Submitted** | 18 December 2026, 17:30:58 UTC (23:00:58 IST) | `jobs.jsonl` `submitted_utc` |
| **Shots** | 1,000 per circuit | `jobs.jsonl` |
| Calibration timestamp | 18 December 2026, 21:49:37 IST (16:19:37 UTC), about 1 h 11 min before submission | `jobs.jsonl` |
| Status | Completed | IBM console, as seen by the user |
| Usage | 0.04 RUs, open instance | IBM console, as seen by the user |
| Kind | Test job (the plan's "one small test job first") | `jobs.jsonl` |
| Code | commit `f1b5c0f` | `jobs.jsonl` `git_commit` |

**What was submitted:** QAOA-6 routed twice from the **same initial layout**, as two circuits in
one SamplerV2 job, in this order:

| Pub | Router | SWAPs | Native depth | Unitary check | Model ESP (not a hardware result) |
|:---:|---|:---:|:---:|---|:---:|
| 0 | `A*-noise+comm` | 5 | 101 | passed | 0.9444 |
| 1 | `Qiskit-Sabre` (level 0) | 8 | 135 | passed | 0.9314 |

Model ESP is computed from the device's reported calibration at submission time. It is a
prediction, not a measurement, and is listed only so the measured result can later be compared
with it.

**Results: not yet retrieved.** No counts, fidelities or success rates from this job exist in
the repository, and none may be quoted until they are retrieved, matched to this record, and
committed.

**Purpose and limits.** This job checks that the hardware path works end to end: live backend,
both routers, shared native translation, submission and record-keeping. With one circuit, 1,000
shots and one calibration window, it is not evidence that either router performs better on
hardware. The real runs (4-6 circuits, at least 4,000 shots, repeated over 2-3 days) are still
to be submitted, by 2 January.

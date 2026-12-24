# Future changes register

Plain-text copy of the register, in the given order: A, B, C, D.

---

## A. Literature reading — done

Done.

---

## B. SABRE comparison

See `docs/SABRE_COMPARISON_PLAN.md`. Not run; awaiting approval.

---

## C. Circuits and hardware

C. Circuits and hardware. Choose 20 to 30 new circuits in advance (QAOA, QFT and
random, 7 to 8 qubits), with fixed seeds written down before any run. Run four to five
hardware jobs, each with the same protocol as days 1 to 3. Record the two-qubit
calibration at submission and at execution for every job. Use a second device if one is
available. Quota is not the constraint; time is.

---

## D. Algorithm changes C1–C6

**C1.** Noise-aware admissible heuristic h = (max distance − 1)·(1 + β·ε_min), in `problem.py`.

**C2.** Fidelity SWAP cost −3·log(1−ε), with a gate term.

**C3.** Readout term (Murali weight ω; which Murali paper is the right citation is open — see [R7]/[R8] in [REFERENCES.md](REFERENCES.md)).

**C4.** Beam search fallback, width 8, replacing greedy above 16 qubits.

**C5.** Idle decoherence term.

**C6.** Hardware programme of 20–30 new pre-registered circuits, four to five runs, calibration
checked at submission and execution.

Each has a test and a success criterion.

Freeze (4 January 2027) locks v0.1-results; changes go to v0.2.

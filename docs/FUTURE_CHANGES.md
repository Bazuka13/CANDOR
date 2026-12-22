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

---

## D. Algorithm changes C1–C6

**C1.** Noise-aware admissible heuristic h = (max distance − 1)·(1 + β·ε_min), in `problem.py`.

**C2.** Fidelity SWAP cost −3·log(1−ε), with a gate term.

**C3.** Readout term (Murali weight ω).

**C4.** Beam search fallback, width 8, replacing greedy above 16 qubits.

**C5.** Idle decoherence term.

**C6.** Hardware programme of 20–30 new pre-registered circuits, four to five runs, calibration
checked at submission and execution.

Each has a test and a success criterion.

Freeze (4 January 2027) locks v0.1-results; changes go to v0.2.

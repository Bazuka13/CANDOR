# Decision Log

Append-only. Every entry records what changed and why, per `CLAUDE.md` ground rule 8.

---

## 2026-12-17 — Week 1 session 1 (environment, baseline, bug survey)

**D-1. Pinned the environment by freezing the existing `.venv` rather than resolving fresh.**
PyPI throughput this session was roughly 6 KB/s; `uv pip install -r requirements.txt` timed
out after 100 s and a retry with a 300 s timeout had not finished resolving after several
minutes. Freezing the existing `.venv` instead produced `requirements.lock.txt`
(76 packages, qiskit 2.6.1 / Python 3.12.7). This has a benefit beyond expedience: that
env is the one that produced the pilot `results.csv`, so the lock describes the
environment the existing numbers came from rather than whatever resolves today. The
existing `.venv` was verified byte-for-byte identical to the lock before the tests were
run in it. Recorded as open issue E-1 in `KNOWN_ISSUES.md`: the lock is not yet
demonstrated to install from clean, and the Week 1 `reproduce.sh` clean-clone checkpoint
is what will establish it.

**D-2. Created `.venv-pinned` as a second environment instead of replacing `.venv`.**
Replacing `.venv` would have destroyed the environment the pilot results came from before
a clean install was proven to work. `.venv-pinned` was then built from the lock, verified
byte-for-byte identical to it, and the test suite run there: 11 passed in 17.99s, matching
the 11 passed in 17.42s from `.venv`. `.venv-pinned` is now the environment of record;
`.venv` is kept until the clean-clone test at the `reproduce.sh` checkpoint, then it can
go. The clean install resolved against a warm pip HTTP cache rather than a cold network,
which is recorded as the caveat on E-1.

**D-3. Tagged `v0.1-baseline` at `e74f5a1`, excluding two uncommitted whitespace changes.**
`qroute/qiskit_bench.py` and `tests/test_qiskit.py` each carried one added trailing blank
line. The baseline is meant to mark the original repository state, so the tag points at
the commit rather than a new commit of the working tree. Noted in `KNOWN_ISSUES.md`
section 7; the two newlines are still uncommitted.

**D-4. Recorded verified defects, not just test failures, in `KNOWN_ISSUES.md`.**
The test suite passes 11/11, so a literal "list of failures" would have been empty and
would have read as a clean bill of health. The eleven green tests detect none of the
defects in `CLAUDE.md` section 5. Six defects were reproduced directly with read-only
probe scripts run outside the repository (K-1 through K-6) and eight more were located in
the baseline source (K-7 through K-14). No project code was changed.

**D-5. Did not fix anything.** Per the Week 1 instruction and ground rule 6, the bug list
was recorded and the baseline tagged before any code change. Fixes for issues 1, 3, 11 and
the stochastic rename (issue 6) are the next step and are not started.

**Open from this session:**
- The root `.gitignore` has `.venv/` and `venv/` but not `.venv-pinned/`. No commit risk
  today: `uv venv` wrote a self-ignoring `.venv-pinned/.gitignore` containing `*`. Still
  worth adding the pattern to the root file so the protection does not depend on a
  tool-generated file inside the env.
- `requirements.txt` (unpinned) and `requirements.lock.txt` (pinned) both exist with
  nothing stating which `reproduce.sh` uses.

# Audit: what AI assistance was actually used for

**Purpose.** To make the disclosure in `README.md` and `docs/DISCLOSURE.md` accurate rather
than approximate. This file was written **before** that disclosure wording was fixed, and
the wording was then corrected against it.

**Date of audit:** 24 December 2026, at commit `f56f865` (branch `week3-experiments`).

**Method.** Every commit message in the full history was read (`git log --all`), together
with `docs/DECISIONS.md`, `docs/KNOWN_ISSUES.md`, `PROJECT_BRIEF.md` and the docs reports.
Commits were classified by the files they touch. Nothing here is inferred from memory; every
row names the commits or the document that evidences it.

---

## 1. The headline finding

The owner's understanding was that AI assistance covered **four** things: hardware job
scheduling and run scripts, verification code, benchmarking, and comparison runs.

**The evidence covers all four, and six more.** The categories beyond the owner's list are:

1. **Test authoring** — 22 commits.
2. **Documentation drafting** — 47 commits, including the whole of `docs/PROJECT_REPORT.md`.
3. **README writing and revision** — 10 of the 15 commits that have ever touched `README.md`.
4. **Routing-package source changes**, including `pipeline.py`, `astar.py` and `problem.py`
   — 11 commits.
5. **Build and environment work** — `reproduce.sh`, the requirements pinning — 9 commits.
6. **The project brief itself** (`PROJECT_BRIEF.md`, formerly `CLAUDE.md`) — 2 commits.

The disclosure must therefore say considerably more than "scheduling, verification,
benchmarking and comparison runs". It is stated in full in section 4.

---

## 2. The primary evidence

**57 of the 70 commits in this repository carry a `Co-Authored-By: Claude Opus 5`
trailer.** They run from `31b712a` (17 December 2026) to `0892d99` (21 December 2026) —
that is, every commit in that window.

Three groups of commits do **not** carry the trailer, and absence means different things in
each:

| Group | Commits | What the absence means |
|---|---|---|
| Original project, Oct–Nov 2026 | `4f0c60a`, `ec543e2`, `1d0bc16`, `e74f5a1`, `0e01040` | Predates the trailer convention. `0e01040`'s own message is direct evidence of AI use in this period: *"Replace AI-generated UI mockups with authentic live browser screenshots"*, and it deletes `assets/routing_graph_mockup.jpg` and other generated mockups. |
| 22–23 December 2026 | `a8203ea`, `b88bc6a`, `0e5a9f0`, `67ba0f1`, `7d03fe7`, `30575b6`, `f4ddca5`, `f56f865` | The trailer was **deliberately removed** from new commits by owner instruction; see section 3. Assistance continued. Absence here is a policy, not a fact about authorship. |
| This task's commits | 24 December 2026 | Same policy, now written down (`docs/DECISIONS.md` D-43). |

**`docs/PROJECT_REPORT.md` is the case that matters most.** All 1,097 lines of it arrived in
a single commit, `a8203ea` (22 December 2026), which carries **no** trailer because it falls
in the second group. It is nonetheless AI-drafted work: `PROJECT_BRIEF.md` line 133 specifies
the report's section order — *"introduction and question; formal model and what the proofs
establish; method; evaluation protocol including fairness decisions; simulation, scaling, and
structure results; hardware results; limitations; related work; reproduction instructions;
disclosure of AI tool use and how output was verified"* — and the report implements that
order. A disclosure that omitted documentation drafting would be understated specifically
because of this file.

---

## 3. Category by category, with evidence

### 3.1 In the owner's list, and confirmed

| Category | Evidence |
|---|---|
| **Hardware job scheduling and run scripts** | 18 commits. `c684f14` (first test job), `26df926` (`scripts/ibm_day_run.py`, dry run by default), `5ac1b9a` (`scripts/plan_hardware_runs.py`), `a6a92cb` (selection rules fixed before evaluating candidates, D-33), `af28044`, `a99d74c`, `8013517` (the three day runs), `09c8e3e` (`scripts/ibm_test_job.py`). Also `docs/HARDWARE_LOG.md` throughout. |
| **Verification code** | `8e76419` (explicit exceptions in verification, fallback flagging — `qroute/verify.py`, `problem.py`, `astar.py`), `34aa1a5` (Qiskit-path verification and layout matching — K-7, K-9, K-18, K-21), `bc39546` (final layout populated; rows never dropped on fidelity failure), `6768a37` (depolarizing convention resolved numerically). |
| **Benchmarking** | 12 commits touching `scripts/`: `4cbbaef` (benchmark set on two calibration samples), `41b0488` (scaling sweep), `1eec4b8` (structure analysis), `9c8ee55` (noisy simulation), `87c4219` (`scripts/measure_restriction_gap.py`), `90e7530` (the week-3 harness itself). |
| **Comparison runs** | 11 commits touching `results/`: `3064f4e`, `10eaa03`, `e9a9696`, `17e0e5c` (four regenerations of `results/results.csv`, each verified over three runs), `b4116e4` (the fair-protocol headline comparison), plus the SABRE matrix in `f4ddca5` (no trailer; same work). |

### 3.2 Beyond the owner's list

| Category | Evidence |
|---|---|
| **Test authoring** | 22 commits touch `tests/`. `15d4025` alone adds the property tests against exhaustive search on ~200 instances. The current suite is 362 tests across 20 files; the original project (`4f0c60a`) shipped `tests/test_core.py` with 57 lines. Essentially the whole suite is assisted work. |
| **Documentation drafting** | 47 commits touch `docs/`. `docs/PROJECT_REPORT.md` (1,097 lines, `a8203ea`), `docs/KNOWN_ISSUES.md` (1,277 lines), `docs/DECISIONS.md` (661 lines), `docs/HARDWARE_LOG.md` (456 lines), `docs/SABRE_COMPARISON_PLAN.md`, `docs/WEEK3_FINDINGS.md`, `docs/CASE_RAND7_S1006.md`, `docs/REPORT_HARDWARE_DRAFT.md`. Seeded by `f4f9414`. |
| **README writing and revision** | 10 of the 15 commits that have ever touched `README.md` carry the trailer: `3064f4e`, `6d4be1b`, `2b5f4a5` (withdrawing pilot claims), `b4116e4`, `10eaa03`, `17e0e5c`, `1078e0e`, `c794403`, `56d8221`, `34aa1a5`. The Provenance section listing the withdrawn claims is assisted work, as is the headline comparison table. |
| **Routing-package source changes** | 11 commits touch the package: `8e76419` (6 modules), `7398d6e` (`astar.py`, `hardware.py`, `pipeline.py`, `qiskit_bench.py`), `f6f7346` (`astar.py`, `pipeline.py` — node-bounded A\*), `a1e6b67` (`baselines.py`, `pipeline.py` — node-bounded BFS), `56d8221` (`depth.py`), `b87259c` (`pipeline.py` — the `A*-hop+comm` ablation), `6d4be1b`, `bc39546`, `31b712a`, `6768a37`, `34aa1a5`. This is more than refactoring: the node budgets, the uniform depth scheme and the fourth ablation cell are behaviour. |
| **Build and environment** | 9 commits: `f0c8e01` (`reproduce.sh`, 339 lines), `2541978` (pinning `requirements.txt` to the lock file, E-2), plus `.gitignore` and `.gitattributes` work. |
| **The project brief** | `f4f9414` and `c794403` touch `CLAUDE.md` (now `PROJECT_BRIEF.md`). The brief that governs the work was itself partly assisted. |
| **Generated images (historical)** | `0e01040` removed AI-generated UI mockups from `assets/` and replaced them with real screenshots. No generated mockup remains in the tree; the record of their having existed does. |

### 3.3 What AI assistance was *not* used for

Stated so the disclosure is not inflated either. There is no evidence in the repository, and
no claim here, that AI assistance chose any of the following:

- **The research question.** `PROJECT_BRIEF.md` sets it, and the brief is the owner's
  instrument: its ground rules, its fix list and its weekly plan direct the work.
- **The claims.** Every withdrawal in the README's Provenance section, and the decision to
  report a FAILED pre-registered criterion rather than restate it (`results/sabre_matrix/`
  `SUMMARY.md` §10.4), was made under the brief's rule 1 and rule 2.
- **The experimental design decisions**, which are logged with their reasoning in
  `docs/DECISIONS.md` (D-1 … D-42) and were fixed before the runs they govern — notably
  `a6a92cb` (hardware selection rules fixed before any candidate was evaluated) and
  `67ba0f1` (the SABRE comparison pre-registered before any configuration ran).
- **Reviewing and accepting the output.** Every commit is the owner's; the test suite, the
  secret scans and the frozen-file checks are the mechanism by which output was checked.

---

## 4. The disclosure wording this audit supports

The base wording's bracket is filled from section 3, not from the owner's four-item list:

> The research question, the router design, the experimental design and the claims in this
> work are the author's own. Claude Code was used as a development tool for implementing and
> refactoring the routing package, authoring the test suite, writing the benchmark, scaling,
> structure and comparison harnesses, scheduling and scoring the IBM Quantum hardware runs,
> building the reproduction pipeline, and drafting the documentation — including the project
> report, the issue and decision logs, and this README. All generated output was reviewed,
> tested and verified by the author, who takes full responsibility for the correctness and
> originality of this work.

Differences from the owner's draft list, stated plainly:

| Owner's draft | Audit |
|---|---|
| hardware job scheduling and run scripts | confirmed |
| verification code | confirmed |
| benchmarking | confirmed |
| comparison runs | confirmed |
| — | **test authoring** added |
| — | **documentation drafting, including `docs/PROJECT_REPORT.md` and this README** added |
| — | **routing-package implementation and refactoring** added |
| — | **the reproduction pipeline (`reproduce.sh`) and dependency pinning** added |

A published precedent for this form of disclosure in the same field is cited in
`docs/REFERENCES.md`: arXiv 2605.21960 (dSABRE), acknowledgments section. That identifier is
recorded as **IDENTIFIERS UNCONFIRMED** — it was supplied with the task and not opened in
this session.

---

## 5. Scope and limits of this audit

- It reads **commit messages and tracked files**. It cannot see conversations, prompts, or
  work that was done and then discarded.
- The `Co-Authored-By` trailer is the strongest evidence and it covers only 17–21 December
  2026. For the five October–November commits and the nine from 22 December onward, the
  evidence is indirect, and section 2 says which kind it is for each.
- It does not quantify *how much* of any file is assisted output versus edited output. The
  disclosure therefore names activities, not proportions.

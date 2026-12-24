# Disclosure of AI development-tool use

This file holds one paragraph, written to be pasted into the paper's acknowledgments. It and
the corresponding section of `README.md` are the **only two places** this project discloses AI
assistance; the policy is recorded as `docs/DECISIONS.md` D-43.

Its content is fixed by `docs/AI_USE_AUDIT.md`, an evidence-based audit of the repository's own
history written before this wording. Do not edit the paragraph without re-running that audit:
the whole point of it is that the list of activities is checkable against commits, not
estimated.

---

## For the acknowledgments section

> The research question, the router design, the experimental design and the claims in this
> work are the author's own. Claude Code was used as a development tool for implementing and
> refactoring the routing package, authoring the test suite, writing the benchmark, scaling,
> structure and comparison harnesses, scheduling and scoring the IBM Quantum hardware runs,
> building the reproduction pipeline, and drafting the documentation — including the project
> report, the issue and decision logs, and the README. All generated output was reviewed,
> tested and verified by the author, who takes full responsibility for the correctness and
> originality of this work.

---

## Notes for whoever edits the paper

**Precedent.** A published precedent for a disclosure of this form, in this field, is the
acknowledgments section of **dSABRE, arXiv 2605.21960**. That identifier was supplied with the
task and **not opened in this session**; `docs/REFERENCES.md` records it as
`IDENTIFIERS UNCONFIRMED`. Check it before citing it in the paper.

**The brief requires this.** `PROJECT_BRIEF.md` line 133 lists the report's section order and
ends it with "disclosure of AI tool use and how output was verified". The paragraph above is
the first half of that requirement; the second half — *how* output was verified — is the
reproduction pipeline itself, and the paper should point at it:

- `reproduce.sh` rebuilds the environment, runs the suite twice (normally and under
  `python -O`, which guards against `K-1`), regenerates `results/results.csv` and the figures;
- 362 tests, including ~200 random instances checked against an independent uniform-cost
  search (`tests/test_properties_vs_exhaustive.py`) and an independent exact solver
  (`docs/OPTIMALITY_CHECK.md`);
- every number in the report traces to a committed results file (`PROJECT_BRIEF.md` rule 1),
  and every withdrawn claim is listed with the reason it failed (README, "Provenance").

**What this paragraph deliberately does not say.** It does not claim the assistance was
limited to mechanical work: documentation drafting, including all 1,097 lines of
`docs/PROJECT_REPORT.md`, is named. It also does not overstate: the research question, the
withdrawal of unsupported claims, and the pre-registered designs in
`docs/SABRE_COMPARISON_PLAN.md` and `docs/DECISIONS.md` D-33 are the author's, and
`docs/AI_USE_AUDIT.md` §3.3 says so with its evidence.

**History is not rewritten.** 57 of this repository's 70 commits carry a `Co-Authored-By`
trailer and keep it. Rewriting them would change every subsequent hash and break the hashes
cited in `docs/HARDWARE_LOG.md` and `results/run-manifest.txt`. If a reviewer asks why the
trailers stop partway through the history, the answer is a policy change on 22 December 2026,
not a change in how the work was done — `docs/AI_USE_AUDIT.md` §2 lays out which commits fall
in which group.

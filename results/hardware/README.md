# Hardware records: which file to use

**What was wrong.** Some random circuits contain SWAP gates of their own. Until commit `7cb7928`
(25 December 2026) the scorer counted those as SWAPs that SABRE had inserted, which favoured CANDOR
(`docs/KNOWN_ISSUES.md` K-32, `docs/DECISIONS.md` D-60 and D-61).

**What to use.** The files without a suffix are the original records and are never edited. A file named
`X.corrected.csv` sits beside `X.csv` and has the same rows and columns. **Recompute from the corrected file.**

| Original | Corrected | What changed |
|---|---|---|
| `jobs.jsonl` | `jobs.corrected.jsonl` | The recorded `swaps` of SABRE for `rand_6_s1000` (1 less) and `rand_6_s1005` (2 less), on days 1, 2 and 3 |
| `plan_candidates.csv` | `plan_candidates.corrected.csv` | `sabre_swaps` on 13 of 36 candidate circuits |
| Every other file here | none needed | No SWAP count |

**No measured result changes.** The circuits that ran, the counts, the fidelities, the intervals and the
verdicts do not use a SWAP count. `jobs.jsonl` is the record written at submission and stays the reference
for what was submitted.

Everything else is identical, including all CANDOR rows, predicted success (ESP) and depth. The corrected
files were written on 25 December 2026 by `scripts/write_corrected_files.py`.

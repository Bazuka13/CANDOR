# SABRE comparison matrix: which file to use

**What was wrong.** Some random circuits contain SWAP gates of their own. Until commit `7cb7928`
(25 December 2026) the scorer counted those as SWAPs that SABRE had inserted, which favoured CANDOR
(`docs/KNOWN_ISSUES.md` K-32, `docs/DECISIONS.md` D-60 and D-61).

**What to use.** The files without a suffix are the original records and are never edited. A file named
`X.corrected.csv` sits beside `X.csv` and has the same rows and columns. **Recompute from the corrected file.**

| Original | Corrected | What changed |
|---|---|---|
| `config_a.csv`, `config_b.csv`, `config_b-decay.csv`, `config_c.csv` | `config_a.corrected.csv` and so on | `swaps` and `noise_cost` on 26 of 68 rows in each file |
| `analysis.json` | `analysis.corrected.json` | Every SWAP statistic that involves SABRE, and the v1 verdict's condition 3 |
| `config_qroute.csv`, `config_d.csv` | none needed | CANDOR rows only |
| `SUMMARY.md`, `VERDICT_V2.md` | erratum at the end of each | Original text and numbers left in place |

`python scripts/analyse_sabre_matrix.py --corrected` recomputes the analysis from the corrected files.
Without the flag it reproduces the original numbers.

The corrected values are not estimates. The same routes were scored again after the fix, in
`results/expanded_matrix/`. Layout, depth, gate count and ESP matched on every row, and each SWAP count fell by
exactly the circuit's own SWAP gates.

Everything else is identical, including all CANDOR rows, predicted success (ESP) and depth. The corrected
files were written on 25 December 2026 by `scripts/write_corrected_files.py`.

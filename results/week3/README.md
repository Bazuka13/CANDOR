# Week 3 results: which file to use

**What was wrong.** Some random circuits contain SWAP gates of their own. Until commit `7cb7928`
(25 December 2026) the scorer counted those as SWAPs that SABRE had inserted, which favoured CANDOR
(`docs/KNOWN_ISSUES.md` K-32, `docs/DECISIONS.md` D-60 and D-61).

**What to use.** The files without a suffix are the original records and are never edited. A file named
`X.corrected.csv` sits beside `X.csv` and has the same rows and columns. **Recompute from the corrected file.**

| Original | Corrected | What changed |
|---|---|---|
| `benchmark_set.csv` | `benchmark_set.corrected.csv` | `swaps` on 52 of 136 SABRE rows |
| `scaling.csv` | `scaling.corrected.csv` | `swaps` on 24 of 96 SABRE rows |
| `noisy_simulation.csv` | `noisy_simulation.corrected.csv` | `swaps` on 18 of 42 SABRE rows |
| `benchmark_summary.csv` | `benchmark_summary.corrected.csv` | SWAP wins, ties, losses and ratios |
| `scaling_summary.csv` | `scaling_summary.corrected.csv` | SWAP ratios only |
| `structure_benchmark_circuits.csv` | `structure_benchmark_circuits.corrected.csv` | `sabre_swaps` and the gain on 26 of 68 rows |
| `structure_benchmark_correlation.csv` | `structure_benchmark_correlation.corrected.csv` | The correlation, its interval and the median gain |
| `structure_summary.csv` | `structure_summary.corrected.csv` | The `benchmark_set` row for the gain over SABRE |
| `structure_runs.csv`, `noisy_simulation_summary.csv` | none needed | No affected circuit, or no SWAP count |

Everything else is identical, including all CANDOR rows, predicted success (ESP) and depth. The corrected
files were written on 25 December 2026 by `scripts/write_corrected_files.py`.

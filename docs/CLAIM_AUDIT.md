# Claim audit

What was checked, how, and what was wrong. First done on 26 December 2026. `scripts/audit_claims.py` repeats it, and
`tests/test_claim_audit.py` runs it with the test suite.

## Method

Matching numbers against the result files is not enough: the files hold so many values that almost any three digits
turn up somewhere. So each statement is **rebuilt**. The script computes the values from the file the statement names,
writes the sentence or table row with them, and requires that text to stand in the document. It also lists every line
with a number that no rebuilt statement covers (`--uncovered`), so nothing is skipped without a trace.

## Result, 26 December 2026

Two passes: before the fairness results were written into the documents, and after.

| Document | Lines with a number | Rebuilt from a file | Before the fairness results |
|---|---:|---:|---:|
| `README.md` | 236 | 81 | 69 of 220 |
| `docs/PROJECT_REPORT.md` | 477 | 208 | 175 of 428 |

**255 statements were rebuilt and all of them match** after the corrections below (210 in the first pass). The fairness tables are generated and not
typed, and every interval quoted in `FAIRNESS_EXPERIMENTS.md` (results), `FREEZE_v0.2.md` (section 2), `COST_FUNCTION_EXPERIMENT.md` (section 14) and
decisions D-77 to D-80 is looked up in the result files by `tests/test_fairness_tables.py`. The remaining lines were read one by one.
They are figures from other papers (listed with their reading status in `docs/REFERENCES.md`), formulas and settings,
dates and section numbers, or repeats of a rebuilt statement in other words. The withdrawn pilot table was compared with
the old `results.csv` in the repository root and agrees with it.

## Corrected

| Where | Was | Is |
|---|---|---|
| README, devices | Synthetic coupler errors in [0.5%, 3.5%] | 0.3% to 16.6%, median 1.1% |
| README, noise section | Brisbane couplers 0.5-0.8% and 3.0-5.5% | Half lie between 0.6% and 1.4%; 11 exceed 3%; one reports 99.9% |
| README, overview | Errors "from 0.5%" | Below 0.5% to above 5% on the Brisbane snapshot |
| README, larger comparison | The lead on QAOA without the noise term is "the same size" | It is larger: 5.61 SWAPs against 4.73 |
| README, reproduction | Spreads of 8.34 s and 235 KB | Removed: no result file holds them |
| README, two-qubit depth | QAOA-8 missing from the table | Added |
| Report 10.1 | 1 SWAP loss and 6 ESP losses, setting not named | 1 and 8 against SABRE with `decay` (6 was against `basic`) |
| Report 10.5 | 1.13× median, the value before the K-32 correction | 1.18× |
| Report 8.6 | Other couplers within a factor of 1.4 of the median | 1.5 |
| Report 11, item 2 | "Fallback pairs of section 9" | Section 10.1 |
| Report 11, item 4 | `rand_7_s1006` beyond shot noise "by two orders of magnitude" | About 10 times its interval |

Corrected in the second pass, because the new results contradict the text:

| Where | Was | Is |
|---|---|---|
| README, larger comparison; report 1 and 14 | SABRE from its own placement: "no detectable difference", "level overall" | SABRE is ahead by 2.30 SWAPs [+1.56, +3.19] |
| README, larger comparison | The noise term gives "no detectable benefit over all rows" | True with the old fallback only. With the current one it raises predicted success |
| README, larger comparison | CANDOR "searches for seconds" | A median of 0.52 s, 244 times SABRE's |
| Report 14 | "No result here shows [the noise term] doing independent work" | It costs SWAPs and raises predicted success, in the model |
| Report 10.6 and 12 | The effect of error rates on the placement "not tested" | Tested in simulation, not on hardware |
| README, reproduction | `reproduce.sh` takes "about 6.5 minutes", two fewer without the memory pass | About 15 minutes (14.5 measured, `docs/FREEZE_v0.2.md` section 4). The saving was never recorded and is removed |
| `DISCLOSURE.md`, `AI_USE_AUDIT.md` | 616 tests | 663 tests |

## Not in a result file

- **15 QPU-seconds per hardware job** (report 8, `docs/HARDWARE_PREREG_V3.md`) comes from IBM's job record, not from this repository.
- **Runtimes slowed 4-8x by memory tracing** was measured when the two passes were separated (`docs/DECISIONS.md` D-26). The runs were not kept.
  **It is an estimate, and every document now says so.** On 27 December 2026 `scripts/tracing_overhead.py` was run three times to replace it. The laptop was too slow for all three (`docs/DECISIONS.md` D-88), so no measured value is filed.
- **57 of 70 commits with a trailer** is a count of the git history at `f56f865`. Repeated today: the same.

## Third pass, 27 December 2026

| Where | Was | Is |
|---|---|---|
| README, report, freeze: headline | CANDOR against SABRE on the first test set, −1.33 SWAPs | Placement against routing on real calibrations. The comparison with SABRE is supporting evidence, on the independent test set |
| README, report: selection bias | "No selection bias is detectable" | True of the numbers, but 53 of the 60 QAOA graphs were development graphs. Tested again on new ones |
| README, report, freeze: ESP gains of the placement and of β | Synthetic calibrations, not always stated | Real calibrations first, synthetic ones labelled ([`REAL_CALIBRATION.md`](REAL_CALIBRATION.md)) |
| README, report, freeze: β = 10 | Raises predicted success | In simulated fidelity on real calibrations the gain cannot be told from zero ([`ESP_VALIDATION.md`](ESP_VALIDATION.md)) |
| README, report | Random circuits: no detectable difference to SABRE | A small loss on the independent test set |
| `DISCLOSURE.md`, `AI_USE_AUDIT.md`, README, report | 663 tests | 725 tests, counted on 28 December 2026 |

## Fourth pass, 28 December 2026

| Where | Was | Is |
|---|---|---|
| README, report, freeze: central claim | Placement against routing | Two parts: commutation pays in the routing, error rates pay in the placement |
| README, report, freeze: the QAOA lead | "RZZ written as CX, RZ, CX is not recognised", without a size | Measured: −6.87 falls to −0.89 SWAPs ([`DECOMPOSED_RZZ.md`](DECOMPOSED_RZZ.md)) |
| README, report, freeze: ratio of the two gains | Real and synthetic values side by side, no comparison | They cannot be told apart, because the intervals overlap |
| README, report, freeze: limits | Spread over the text | Listed directly under the claim: written form of RZZ, random circuits, searches that hit the budget, routing time, optimism of ESP |
| `DISCLOSURE.md`, `AI_USE_AUDIT.md`, README, report | 725 tests | 819 tests |

**Searched and not found:** a statement that CANDOR's advantage appears only from the weaker layout, or that the ratio of the gains grows from synthetic to real calibrations. Both were already rejected in D-85 and D-87. The audit now rebuilds 324 statements, and all match.

## Fifth pass, 29 December 2026

| Where | Was | Is |
|---|---|---|
| README, report, freeze: block detection | An option, off by default | The default since 28 December 2026 (D-95), with the order of events stated next to it |
| README, report, freeze: written form of RZZ | The lead depends on it | It holds for CX, RZ, CX with the default, and 13% is left with gate-level detection. Other forms are missed |
| README, report, freeze: random circuits, QFT, searches that hit the budget | One value | Two values, with gate-level detection and with the default. The earlier ones do not hold for the default, because these circuits contain CX, RZ, CX blocks |
| README, report, freeze: limits | No QFT | QFT-9 and QFT-10, the largest losses, stand first |
| `REFERENCES.md` [R47] | Numbers unverified | Verified: the owner read the full text |

The audit now rebuilds 366 statements, and all match.

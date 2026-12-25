# Verdict under criterion v2

> **ERRATUM, 25 December 2026.** SABRE's SWAP counts in this file are too high for 13 of the 34 circuits.
> The text and numbers below are left as published. Corrected figures are in the erratum at the end.

Computed 23 December 2026 from the CSVs already in this directory. **No configuration
was re-run and no CSV was modified**; every number below is read from
`config_*.csv` as committed in `f4ddca5`.

Criterion: `docs/SABRE_COMPARISON_PLAN.md` §7.2. **v2 was written after the v1 result
was known**, which the plan states at the top of §7.2 and which this file repeats here,
because it bears on how much the verdict is worth. The v1 verdict is preserved in
`SUMMARY.md` §10 and is not withdrawn.

---

## Verdict at a glance

| Condition | What it tests | Result |
|---|---|---|
| 1 — headline | (qroute) vs (b-decay), median SWAP difference ≤ 0 | **PASS** |
| 2 — sensitivity | (qroute) vs (b), same rule | **PASS** |
| 3 — routing effect, directional | (d) vs (c), median SWAP difference ≤ 0 | **PASS** |
| 4 — placement effect | (qroute) vs (d), SWAPs and predicted ESP | report only |
| Depth, optimization passes | (c) vs (a) and depth throughout | report only |

**All three pass/fail conditions passed.**

---

## Subset and method

| | |
|---|---|
| Subset | **Completed-A\* pairs**: QRoute's search finished inside the 20,000-node budget and the circuit is non-trivial |
| n | **29 pairs** |
| Distinct circuits behind those pairs | **15** (14 appear on both calibration samples, `rand_9_s1028` on seed 0 only) |
| Excluded | 37 fallback pairs and 2 trivial pairs, per plan §3 and K-3 |
| Bootstrap | Cluster bootstrap over **whole circuits**, 2,000 resamples, **seed 20261222** |
| Difference convention | **QRoute minus the comparison configuration**; negative SWAP difference favours QRoute |

The resampling unit is the circuit, not the row, so both calibration samples of a circuit
move together. **The effective sample size is 15 circuits, not 29 pairs** — the intervals
below are wide for that reason, and no test treating the pairs as independent is reported.

---

## Condition 1 — headline (PASS)

**(qroute) vs (b-decay)**, SWAP count, completed-A\* subset.

| | |
|---|---|
| n | 29 (0 skipped) |
| **Median difference** | **−1.00** |
| Bootstrap 95% interval | **[−3.00, 0.00]** |
| Mean difference | −1.72, 95% CI [−2.83, −0.80] |
| Wins / ties / losses | **18 / 11 / 0** |
| Pairs with difference ≤ 0 | **29 of 29** |

Median −1.00 ≤ 0, so the condition **passes**. QRoute loses no pair. The interval's upper
bound touches zero, so the median difference is not distinguishable from zero at 95% on
15 circuits; the win/loss split (18–0) and the mean interval, which excludes zero, are
what carry the result.

## Condition 2 — sensitivity (PASS)

**(qroute) vs (b)**, SWAP count, same subset and rule.

| | |
|---|---|
| n | 29 (0 skipped) |
| **Median difference** | **−1.00** |
| Bootstrap 95% interval | **[−3.00, 0.00]** |
| Mean difference | −1.93, 95% CI [−3.10, −0.93] |
| Wins / ties / losses | **20 / 9 / 0** |
| Pairs with difference ≤ 0 | **29 of 29** |

Median −1.00 ≤ 0, so the condition **passes**. Conditions 1 and 2 agree: the headline does
not depend on which fair-column variant it is judged against. Both medians are −1.00; the
means differ by 0.21 SWAPs, which is the whole size of the heuristic effect.

## Condition 3 — routing effect, directional (PASS)

**(d) vs (c)**, SWAP count. Both configurations use SABRE's reverse-traversal layout and
neither runs Qiskit's optimization passes, so this compares the two searches with the
layout held equal rather than matched.

| | |
|---|---|
| n | 29 (0 skipped) |
| **Median difference** | **−1.00** |
| Bootstrap 95% interval | **[−2.00, 0.00]** |
| Mean difference | −0.62, 95% CI [−1.37, +0.41] |
| Wins / ties / losses | **17 / 11 / 1** |
| Pairs with difference ≤ 0 | 28 of 29 |

Median −1.00 ≤ 0, so the condition **passes**: QRoute is not worse in the median, which is
the only direction in which v2's condition 3 can fail.

**The single loss is `rand_9_s1028` cal0: (d) 21 SWAPs against (c) 11, a difference of
+10.** It is the largest single difference in the whole comparison and the only pair where
QRoute's search does much worse with SABRE's layout. The mean interval includes zero
largely because of it — with 17 wins and 11 ties against one outlying loss, the median is
the more robust summary here, which is why the condition is stated on the median.

## Condition 4 — placement effect (report only)

**(qroute) vs (d)**: QRoute's own noise-aware placement against SABRE's layout, both with
QRoute's search. Not scored.

| Metric | Median | 95% CI | Mean | 95% CI | W / T / L |
|---|---:|---|---:|---|---|
| SWAP count | +0.00 | [0.00, +1.00] | +0.28 | [−0.93, +1.30] | 6 / 10 / 13 |
| **Predicted ESP** | **+0.0645** | **[+0.0020, +0.1713]** | +0.1050 | [+0.0497, +0.1626] | **20 / 0 / 9** |

**The two metrics disagree, which is why this is reported and not scored.** SABRE's layout
gives QRoute fewer SWAPs on 13 pairs against 6. QRoute's own placement gives higher
predicted ESP on 20 pairs against 9, with an interval excluding zero. QRoute's placement
is noise-aware and SABRE's is not, so it trades SWAP count for better couplers — which is
what it is for. **ESP is a model prediction**, a product of reported per-gate error rates,
so this is a statement about the error model and not about hardware.

## Depth (report only)

| Pair | Median | 95% CI | W / T / L |
|---|---:|---|---|
| (qroute) vs (b-decay) | 0.00 | [−1.00, +2.00] | 11 / 7 / 11 |
| (qroute) vs (a) | **+12.00** | [+6.00, +17.00] | 2 / 0 / **27** |
| (c) vs (a) | +8.00 | [+5.00, +18.00] | 0 / 0 / **29** |
| (d) vs (c) | −1.00 | [−2.00, 0.00] | 15 / 8 / 6 |

Against default-settings SABRE, QRoute is worse on depth on 27 of 29 pairs, median +12
layers. Most of that is not routing: at level 0 with the same layout, (c) loses to (a) on
**29 of 29**, median +8. QRoute does not optimise depth and runs no post-routing
optimization passes, so this is a difference in scope. It is a real limitation and is
reported as one.

## Optimization passes, (c) vs (a) (report only)

| Metric | Median | 95% CI | Mean | 95% CI | W / T / L |
|---|---:|---|---:|---|---|
| SWAP count | 0.00 | [0.00, +1.00] | +0.52 | [+0.17, +0.93] | 0 / 18 / 11 |
| Two-qubit gate count | 0.00 | [0.00, +1.00] | +0.52 | [+0.17, +0.93] | 0 / 18 / 11 |
| Depth | +8.00 | [+5.00, +18.00] | +10.28 | [+6.80, +13.64] | 0 / 0 / 29 |
| Predicted ESP | 0.00 | [−0.0131, 0.00] | −0.0132 | [−0.0281, +0.0006] | 8 / 8 / 13 |

Qiskit's optimization passes are worth about half a SWAP on average and about 10 layers of
depth. They never make SWAP count worse — 0 wins for (c) on that metric — but the median
effect is zero, with 18 of 29 pairs tied.

---

## Exact rows used

All 29 rows below, from `config_qroute.csv`, `config_b-decay.csv`, `config_b.csv`,
`config_c.csv` and `config_d.csv`, keyed by `(circuit, calibration)`. SWAP counts as
recorded; `C1 diff` is (qroute − b-decay), `C3 diff` is (d − c).

| # | circuit | cal | qroute | (b) | (b-decay) | (c) | (d) | C1 diff | C3 diff |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | qaoa_8 | 0 | 6 | 11 | 11 | 9 | 7 | −5 | −2 |
| 2 | qaoa_8 | 1 | 10 | 20 | 19 | 9 | 7 | −9 | −2 |
| 3 | qft_5 | 0 | 5 | 8 | 6 | 5 | 5 | −1 | 0 |
| 4 | qft_5 | 1 | 6 | 7 | 7 | 5 | 5 | −1 | 0 |
| 5 | qft_6 | 0 | 9 | 13 | 12 | 11 | 9 | −3 | −2 |
| 6 | qft_6 | 1 | 9 | 13 | 13 | 11 | 9 | −4 | −2 |
| 7 | rand_10_s1024 | 0 | 9 | 9 | 9 | 9 | 7 | 0 | −2 |
| 8 | rand_10_s1024 | 1 | 9 | 9 | 9 | 9 | 7 | 0 | −2 |
| 9 | rand_6_s1000 | 0 | 5 | 8 | 8 | 5 | 4 | −3 | −1 |
| 10 | rand_6_s1000 | 1 | 6 | 9 | 9 | 5 | 5 | −3 | 0 |
| 11 | rand_6_s1005 | 0 | 7 | 12 | 12 | 11 | 10 | −5 | −1 |
| 12 | rand_6_s1005 | 1 | 10 | 14 | 13 | 11 | 9 | −3 | −2 |
| 13 | rand_6_s1010 | 0 | 6 | 6 | 6 | 8 | 8 | 0 | 0 |
| 14 | rand_6_s1010 | 1 | 6 | 6 | 6 | 8 | 8 | 0 | 0 |
| 15 | rand_6_s1015 | 0 | 10 | 11 | 11 | 8 | 5 | −1 | −3 |
| 16 | rand_6_s1015 | 1 | 6 | 7 | 7 | 8 | 5 | −1 | −3 |
| 17 | rand_6_s1020 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 18 | rand_6_s1020 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 19 | rand_6_s1025 | 0 | 7 | 11 | 11 | 8 | 7 | −4 | −1 |
| 20 | rand_6_s1025 | 1 | 6 | 7 | 7 | 8 | 7 | −1 | −1 |
| 21 | rand_7_s1006 | 0 | 9 | 9 | 9 | 9 | 8 | 0 | −1 |
| 22 | rand_7_s1006 | 1 | 8 | 9 | 8 | 9 | 8 | 0 | −1 |
| 23 | rand_7_s1021 | 0 | 2 | 3 | 3 | 3 | 2 | −1 | −1 |
| 24 | rand_7_s1021 | 1 | 4 | 5 | 5 | 3 | 2 | −1 | −1 |
| 25 | rand_7_s1026 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 26 | rand_7_s1026 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 27 | rand_9_s1013 | 0 | 8 | 9 | 8 | 5 | 5 | 0 | 0 |
| 28 | rand_9_s1013 | 1 | 10 | 12 | 13 | 5 | 5 | −3 | 0 |
| 29 | rand_9_s1028 | 0 | 10 | 11 | 11 | 11 | 21 | −1 | **+10** |

Four of these pairs (17, 18, 25, 26) route with zero SWAPs under every configuration and
so contribute a tie to every comparison.

(b) and (b-decay) differ on **7 of the 29 pairs** (2, 3, 5, 12, 22, 27, 28). On six of
them the decay heuristic saves SABRE a SWAP; on pair 28, `rand_9_s1013` cal1, it costs
one (12 against 13), which is the single (b) win in the 1 / 22 / 6 split of §6.1 in
`SUMMARY.md`.

---

## What the v2 verdict does and does not change

**Does not change:** any number in `SUMMARY.md`. The underlying measurements are identical
— the same CSVs, the same 29 pairs, the same bootstrap seed. Only the criterion applied to
them differs.

**Does change:** the verdict, from FAILED under v1 to all-conditions-pass under v2. That
difference comes entirely from v1's condition 3 and failure clause not checking direction.

**Carries less evidential weight than v1 would have.** v1 was pre-registered; v2 was not.
A criterion written with the numbers in view cannot support the same claim strength, and
the honest reading of this file is: the pre-registered test failed for a reason that was a
defect in the test, and a corrected test written afterwards passes. The strongest claim
the evidence supports is the measurements themselves — 18 wins and 0 losses against
(b-decay), 17 wins and 1 loss on the layout-held comparison — not the fact that a
criterion was met.

**Still conditional on the search completing.** 29 of 66 non-trivial pairs. On the other
37 the greedy fallback is far worse than any SABRE configuration (`SUMMARY.md` §5, §9).

**Still simulation.** Synthetic calibration; ESP is a model prediction.

---

## ERRATUM, 25 December 2026

Everything above this block, except the pointer under the title, is as published on 23 December 2026.

**Cause.** The scorer counted every gate named `swap` in SABRE's output as one the router had inserted. Some
random circuits contain `swap` gates of their own, so those were charged to SABRE. CANDOR's counts never
included them, so **the error favoured CANDOR**. It affected 13 of the 34 circuits, by 1 to 3 SWAPs each
(`docs/KNOWN_ISSUES.md` K-32, `docs/DECISIONS.md` D-60).

**Who found it.** This project's own audit, on 25 December 2026. No reviewer or outside reader reported it.

| v2 condition | Published | Corrected | Result |
|---|---|---|---|
| 1, (qroute) vs (b-decay) | median −1.00 [−3.00, 0.00], mean −1.72 [−2.83, −0.80], 18 / 11 / 0 | median **0.00** [−2.00, 0.00], mean **−1.31** [−2.41, −0.48], **13 / 16 / 0** | still passes |
| 2, (qroute) vs (b) | median −1.00 [−3.00, 0.00], mean −1.93 [−3.10, −0.93], 20 / 9 / 0 | median **−1.00** [−2.00, 0.00], mean **−1.52** [−2.73, −0.59], **15 / 14 / 0** | still passes |
| 3, (d) vs (c) | median −1.00 [−2.00, 0.00], mean −0.62 [−1.37, +0.41], 17 / 11 / 1 | median **0.00** [−2.00, 0.00], mean **−0.21** [−0.97, +0.78], **10 / 16 / 3** | still passes |

**Conditions 1 and 3 now pass with nothing to spare**: the rule is a median of at most 0, and both are
exactly 0.

**What else changes in this file.**

- "18 wins and 0 losses against (b-decay), 17 wins and 1 loss on the layout-held comparison" becomes 13 wins
  and 0 losses, and 10 wins and 3 losses.
- "Both medians are −1.00" no longer holds: they are 0.00 against (b-decay) and −1.00 against (b).
- In "Exact rows used", the (b), (b-decay) and (c) columns are too high by the circuit's own SWAPs:
  `rand_6_s1000`, `rand_6_s1015`, `rand_6_s1025` and `rand_7_s1021` by 1, and `rand_6_s1005` by 2. The other
  ten circuits in that table are correct.

**What does not change.** Every CANDOR count, condition 4, depth, predicted ESP, and the comparison of (c)
with (a), where both sides carry the same error.

The CSV files in this directory are not edited. Published and corrected values are in
`results/sabre_swap_correction/corrections.csv`.

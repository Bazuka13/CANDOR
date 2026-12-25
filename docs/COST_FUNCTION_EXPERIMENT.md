# Does a noise-weighted SWAP cost help? A pre-registered test

**Sections 1 to 6 were written and committed on 25 December 2026, before any run. Results are added below
them and do not change them.** Everything here is simulation on synthetic calibration data.

## 1. The question

CANDOR prices a SWAP at 1 + β × (error of the coupler it uses), with β = 10. The alternative is to price every
SWAP at 1, which is β = 0 and simply minimises SWAPs. Does the noise-weighted cost give routes with a higher
estimated success probability?

## 2. The outside claim, and how we know it

We believe that Sivarajah et al. (the t|ket⟩ paper, Quantum Science and Technology 2020, section 7.2) report
trying a SWAP heuristic based on fidelity and finding that plain SWAP minimisation was generally better.

**This is second-hand. Nobody on this project has read that section.** We do not know which metric, devices or
circuits they used, and we do not quote them. Any comparison with their claim below is a comparison with our
understanding of it.

## 3. What is compared

| | Noise-weighted | SWAPs only |
|---|---|---|
| β | 10 | 0 |
| Registry entry | `A*-noise+comm` | `A*-hop+comm` |
| Data | `results/expanded_matrix/config_qroute.csv`, already run | `results/cost_function/config_beta0.csv`, new |

Everything else is the same: search, heuristic, restricted SWAP candidates, commutation-aware dependency
graph, 20,000-state budget, greedy fallback, starting placement, circuits and seeds. The placement does look at
error rates, so **both sides start from a noise-aware placement**. The test is about the routing cost only.

`A*-hop+comm` was checked to be β = 0 exactly: on 26 circuit-device pairs it returned the same route, gate by
gate, as `A*-noise+comm` run with β = 0, and the placement matched the β = 10 one every time.

**Sample.** The 212 circuits of `results/expanded_matrix/seed_list.csv` on two calibration samples: 424 rows,
418 with at least one two-qubit gate.

**Three-way comparison.** The same two configurations against t|ket⟩ (`TKET-swap`, configuration (t), from
CANDOR's placement, bridges off). The t|ket⟩ rows already exist, and their placement is identical to CANDOR's
on all 424 rows.

## 4. What we already know

This is not a blind test, and the reader should know what had been seen:

- The β = 10 and t|ket⟩ results on all 212 circuits (`docs/EXPANDED_SAMPLE.md`).
- β = 0 on the original 34 circuits. On the 29 pairs where both searches finished, the SWAP counts were equal on
  28. The success probabilities of the two had not been compared directly in any document.
- **β = 0 on the other 178 circuits has never been run.** 58 of the 60 QAOA circuits are among them.

One thing follows from the method and is not a finding: where both searches finish, β = 0 cannot use more SWAPs
than β = 10, because each search returns the cheapest route it can reach under its own cost.

The metric also leans towards β = 10. Predicted success is computed from the same error rates that β = 10 is
allowed to see. **A gain would therefore be a gain under the model, not evidence about hardware. No gain, even
here, would be strong evidence against the cost.**

## 5. Metrics and reporting

- **Primary metric:** estimated success probability (ESP), as β = 10 minus β = 0 on the same row.
- **Secondary:** SWAPs added, and depth.
- **For each:** median difference with a 95% interval, mean difference with a 95% interval, and win / tie / loss.
- **Intervals:** cluster bootstrap, 2,000 resamples, seed 20261222, once over circuits and once over distinct
  problems (QAOA has 16 distinct graphs). Where they disagree about zero, the wider one is quoted.
- **Row classes, always separate:** both searches finished; both fell back to greedy; only β = 10 finished; only
  β = 0 finished. In the three-way comparison, t|ket⟩ has no such class, so rows are split by whether that
  CANDOR configuration finished.
- **Families, always separate:** QAOA is the primary family. Random and QFT are reported beside it, then all
  together.

## 6. Criteria, fixed before the run

**The primary test is one number:** the median ESP difference on **QAOA rows where both searches finished**.

| Outcome | Rule | How it will be reported |
|---|---|---|
| **The noise-weighted cost helps** | Median above 0, and both intervals exclude 0 | Does not support the claim in section 2, under our metric |
| **It hurts** | Median below 0, and both intervals exclude 0 | Reproduces the claim |
| **No detectable benefit** | Anything else | Reproduces the claim, as "no benefit" and not as "worse" |

- Success means the first outcome. Failure means either of the other two.
- The result for the other families and row classes is reported beside the primary one, whatever it says. If
  they disagree with it, the headline has to say so.
- **A result in either direction is reportable.** If the cost does not help, that is an independent reproduction
  of the reported finding and is written up as one.
- Nothing is re-run with another β, budget, seed or metric after the result is seen.

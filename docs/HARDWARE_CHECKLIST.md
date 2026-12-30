# Checklist before every hardware submission

Standing rules, given by the owner on 30 December 2026. They hold for every job of [`HARDWARE_PREREG_V3.md`](HARDWARE_PREREG_V3.md) (experiment 1), [`HARDWARE_PREREG_V4.md`](HARDWARE_PREREG_V4.md) (experiment 2) and [`HARDWARE_SCHEDULE.md`](HARDWARE_SCHEDULE.md). The answers for each job go into its section of
[`HARDWARE_LOG.md`](HARDWARE_LOG.md).

## Always

1. **No IBM token and no CRN** is printed, pasted, logged or committed. `QiskitRuntimeService()` without arguments is the only way to the account.
2. **Only jobs that the owner approved in a message are sent.** The schedule says what is planned. It approves nothing.
3. No merge to `master`, no tag, no force-push, no attribution trailers. The analysis plan of experiment 1, jobs 2 and 3, does not change.
4. Results that go against the project are reported like any other. No rule is written afterwards to make a result look expected.

## Before a submission

| # | Question | Needed |
|---:|---|---|
| 1 | Does this run test a current main claim of the project? | Name the claim |
| 2 | Is the baseline of that claim in the comparison? | Name it |
| 3 | Is the power computed? | A number from a results file |
| 4 | Is the calibration different where the design needs it? | Age of the two-qubit errors, not only the date of the record |
| 5 | Are both versions of every pair in this job, next to each other? | The script refuses otherwise |
| 6 | Are the counts of the previous job checked? | Yes, with its job ID |
| 7 | Are there rules for a result above the prediction as well as below it? | Section of the plan |
| 8 | Is the quota read and recorded? | Seconds used and left |

## After a completed job, before the next submission

1. Update [`HARDWARE_SCHEDULE.md`](HARDWARE_SCHEDULE.md) first.
2. No circuit reads all zeros, and no outcome has more than half of the shots.
3. The bit order is right.
4. The executed circuits show which version ran in which place.
5. Report what came back.

**If a circuit reads all zeros: send nothing more.** Report the circuit, its position in the job and the output of the check at once.

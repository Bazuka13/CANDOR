# Hardware schedule, 30 December 2026 to 14 January 2027

**This file is the state of the hardware campaign.** It is updated after every submission and every finished job, before anything else is done. Plan given by the owner on 30 December 2026. Rules before each job: [`HARDWARE_CHECKLIST.md`](HARDWARE_CHECKLIST.md). **It plans and approves nothing: each job needs a message from the owner.**

## Jobs

| Planned | Experiment | Job | Status | Job ID | QPU s | Two-qubit calibration | Result | Finished |
|---|---|---|---|---|---:|---|---|---|
| 29 Dec | 1, placement | Job 1 | **Done,** counts checked | `dcpn19pfk25c73816kh0` | 41 | 26 Dec, 20:27 IST | Scored minus greedy: +0.0439 [+0.0305, +0.0574] in Hellinger fidelity, 17 of 18 circuits (interim) | 29 Dec |
| 30 Dec | 1, placement | Job 2 | **Done,** counts checked | `dcqcoqe0csbc73fi3me0` | 40 | 30 Dec, about 13:30 IST (record of 30 Dec, 14:21) | **Jobs 1 and 2: scored minus greedy +0.0501 [+0.0328, +0.0675].** Greedy shares 0 qubits with job 1 | 30 Dec, 14:49 IST |
| none | 1, placement | Job 3 | **Not run.** The conditions of V3, section 26, were not met by 2 January | | | | | |
| 30 Dec | 2, routing | Job A | **Done** | `dcqb1j8q40ec73fttt60` | 41 | 26 Dec, 20:27 IST (record of 30 Dec, 12:36) | Scored with job C | 30 Dec, 12:52 IST |
| 30 Dec | 2, routing | Job B | **Done** | `dcqcrinqvvas73apqteg` | 41 | 30 Dec, about 13:30 IST (record of 30 Dec, 14:21) | Scored with job C | 30 Dec, 14:55 IST |
| 30 Dec | 2, routing | Job C | **Done** | `dcqjcj8q40ec73fu9ajg` | 41 | Record of 30 Dec, 21:53 IST | **Jobs A to C: CANDOR minus SABRE +0.0126 [+0.0068, +0.0183], predicted +0.0118.** Same starting qubits as job B | 30 Dec, 22:21 IST |
| 30 Dec | 2, unselected circuits | Job U | **Done** | `dcqjec8q40ec73fu9d1g` | 28 | Record of 30 Dec, 21:53 IST | −0.0142 [−0.0480, +0.0196], decides nothing (12 circuits) | 30 Dec, 22:29 IST |
| 31 Dec | 2, SABRE at 20 trials | Job A again | **Done,** counts checked | `dcqv5v0q40ec73fuvoq0` | 41 | Record of 31 Dec, 11:30 IST | Scored with job C | 31 Dec, 12:07 IST |
| 31 Dec | 2, SABRE at 20 trials | Job B again | **Done,** counts checked | `dcqvi8nqvvas73aqq98g` | 41 | Record of 31 Dec, 11:55 IST | Scored with job C | 31 Dec, 12:12 IST |
| 31 Dec | 2, SABRE at 20 trials | Job C again | **Done,** counts checked | `dcqvkhnqvvas73aqqet0` | 41 | Record of 31 Dec, 11:55 IST | **Jobs A to C with 20 trials: CANDOR minus SABRE +0.0106 [+0.0020, +0.0192], predicted +0.0106** | 31 Dec, 12:17 IST |

**Quota:** 403 of 600 QPU-seconds used, **197 left** (read on 31 Dec, 12:17 IST). The repeat of experiment 2 at 20 trials is complete (123 seconds). No further job is planned.

## Job 3 of experiment 1: daily check until 2 January

**Why it matters:** both gains of experiment 1 came from greedy sitting in a poor place. Job 3 could tell "the scored placement is better in general" from "greedy was in two bad places". Either answer would be reported. Rule: [`HARDWARE_PREREG_V3.md`](HARDWARE_PREREG_V3.md), section 26. **Both conditions are needed before the owner is asked:**

- **(a)** IBM measured the two-qubit errors again after job 2, and greedy starts on no qubit it started on in jobs 1 or 2.
- **(b)** No coupler that the greedy circuits would use has a reported error above 0.80%.

If they do not both hold by the end of 2 January, job 3 does not happen. The conclusion of the paper stays as it is, and the freeze does not wait.

| Checked (IST) | Two-qubit errors measured | Greedy's starting qubits shared with jobs 1 and 2 | Worst coupler greedy would use | (a) | (b) | Verdict |
|---|---|---:|---|---|---|---|
| 31 Dec, 12:36 | 31 Dec, 09:48, 169 of 176 couplers changed since job 2 | 0 and 11 of 20 | 12.18% (102-103, 127-128) | **Fails** | **Fails** | NO REQUEST: greedy shares 11 starting qubits with jobs 1 and 2, and it would use a coupler above 0.80% |
| 1 Jan, 20:54 | 1 Jan, 10:04, 172 of 176 couplers changed since job 2 | 13 and 0 of 13 | 2.35% (0-1, 17-27, 26-27) | **Fails** | **Fails** | NO REQUEST: greedy shares 13 starting qubits with jobs 1 and 2, and it would use a coupler above 0.80% |
| 2 Jan, 22:03 | 2 Jan, 10:07, 173 of 176 couplers changed since job 2 | 0 and 0 of 21 | 1.44% (112-113, 113-114, 113-119, 149-150) | Holds | **Fails** | NO REQUEST: greedy has moved onto another bad coupler, so the job would repeat job 2 |
<!-- job 3 checks: scripts/hw3_job3_check.py adds a row above this line -->

**Closed on 2 January 2027:** the two conditions never held together, so job 3 does not happen. The conclusion of the paper does not change. The hardware series is complete.

## The two experiments

- **Experiment 1,** [`HARDWARE_PREREG_V3.md`](HARDWARE_PREREG_V3.md): greedy against error-scored placement, both routed by CANDOR. It tests the placement half of the paper's claim.
- **Experiment 2,** [`HARDWARE_PREREG_V4.md`](HARDWARE_PREREG_V4.md): CANDOR against SABRE from the same placement, and a small set of unselected circuits. It tests the routing half, the paper's main claim (−6.88 SWAPs on QAOA circuits with RZZ written as CX, RZ, CX). That claim rests on simulation so far.
  Both versions start from the same placement, so it does not need a new calibration and does not wait for experiment 1.
- **Device:** `ibm_fez`. On `ibm_kingston` none of 599 candidates reached the predicted gain of 0.05 on 27 December.

## Day by day

| Day | Work |
|---|---|
| **30 Dec** | Power calculation, plan V4, circuits and seeds, dry run. Diagnostics of job 1. Experiment 2, job A. At about 20:00 the check for experiment 1, job 2 |
| **31 Dec** | SABRE at 20 trials: simulation, then experiment 2 again on hardware (jobs A, B, C). Experiment 1 analysed on its two jobs. Paper: abstract, 4.5, 4.8, 4.9. First check for job 3 |
| **1 Jan** | Check for job 3 at about 15:07 IST. Anything of the repeat that is still open |
| **2 Jan** | Checks for job 3 at about 15:07 and 21:07 IST. The last one closes the question. No other hardware is planned |
| **3 to 5 Jan** | Results section complete. Results frozen. The tag command is prepared for the owner, and not run |
| **6 to 12 Jan** | Writing and revision. Audit: every number in the text comes from a file in `results/` |
| **13 to 14 Jan** | Last checks and the arXiv package. The owner submits. **14 January does not move** |

## Decided in advance

| If | Then |
|---|---|
| A circuit reads all zeros | Nothing more is sent. Report the circuit, its position and the output of the check |
| The power calculation says that CANDOR against SABRE cannot be seen within the quota | No underpowered run. Report what would be needed |
| The two-qubit errors never change through 1 January | Experiment 1 runs anyway, with the limitation that all jobs share one two-qubit calibration |
| The quota runs low | Protected in this order: the repeat of experiment 2 at 20 trials, then experiment 1 job 3 if its conditions hold. The unselected circuits are not extended (D-114) |
| Something slips by more than a day | The next report gives new dates and says what is cut |

**Without asking:** analysis, power calculations, plans, circuits, dry runs, checks of counts, documents, commits on `experiments`. **Only with a message from the owner:** every submission, the freeze tag, any merge to `master`.

## Notes that change what a plan assumed

- **The place of job A got much worse overnight and the calibration did not show it** (31 December, [`HARDWARE_LOG.md`](HARDWARE_LOG.md)). A place that is clean by calibration can still be bad, so condition (b) for job 3 does not guarantee a good one.
- **Greedy placement uses the calibration, in a coarse way, and moves when it changes** (`DECISIONS.md`, D-108). The plan of 30 December assumed that it does not ([`HARDWARE_LOG.md`](HARDWARE_LOG.md), 30 December).

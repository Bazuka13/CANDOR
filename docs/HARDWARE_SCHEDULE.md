# Hardware schedule, 30 December 2026 to 14 January 2027

**This file is the state of the hardware campaign.** It is updated after every submission and every finished job, before anything else is done. Plan given by the owner on 30 December 2026. Rules before each job: [`HARDWARE_CHECKLIST.md`](HARDWARE_CHECKLIST.md). **It plans and approves nothing: each job needs a message from the owner.**

## Jobs

| Planned | Experiment | Job | Status | Job ID | QPU s | Two-qubit calibration | Result | Finished |
|---|---|---|---|---|---:|---|---|---|
| 29 Dec | 1, placement | Job 1 | **Done,** counts checked | `dcpn19pfk25c73816kh0` | 41 | 26 Dec, 20:27 IST | Scored minus greedy: +0.0439 [+0.0305, +0.0574] in Hellinger fidelity, 17 of 18 circuits (interim) | 29 Dec |
| 30 Dec, 20:00, or 31 Dec, 10:00 | 1, placement | Job 2 | **Waiting for the owner.** New two-qubit errors since 30 Dec, about 13:30. Old place not moved by the test, but greedy now uses 16 other qubits | | | | | |
| 1 Jan | 1, placement | Job 3 | Planned, needs approval | | | | | |
| 30 Dec | 2, routing | Job A | **Done,** counts checked, not scored | `dcqb1j8q40ec73fttt60` | 41 | 26 Dec, 20:27 IST (record of 30 Dec, 12:36) | Scored after job C, by V4 section 4 | 30 Dec, 12:52 IST |
| 31 Dec, possible on 30 Dec | 2, routing | Job B | **Ready, waiting for the owner.** Dry run done | | | | | |
| 1 Jan | 2, routing | Job C | Planned, needs approval | | | | | |
| 1 Jan | 2, unselected circuits | Job U | Planned, needs approval | | | | | |

**Quota:** 130 of 600 QPU-seconds used, **470 left** (read on 30 December, 12:52 IST). Planned and not sent: about 191 (jobs 2, 3, B and C at 41 each, job U at 27). That leaves about 279.

## The two experiments

- **Experiment 1,** [`HARDWARE_PREREG_V3.md`](HARDWARE_PREREG_V3.md): greedy against error-scored placement, both routed by CANDOR. It tests the placement half of the paper's claim.
- **Experiment 2,** [`HARDWARE_PREREG_V4.md`](HARDWARE_PREREG_V4.md): CANDOR against SABRE from the same placement, and a small set of unselected circuits. It tests the routing half, the paper's main claim (−6.88 SWAPs on QAOA circuits with RZZ written as CX, RZ, CX). That claim rests on simulation so far.
  Both versions start from the same placement, so it does not need a new calibration and does not wait for experiment 1.
- **Device:** `ibm_fez`. On `ibm_kingston` none of 599 candidates reached the predicted gain of 0.05 on 27 December.

## Day by day

| Day | Work |
|---|---|
| **30 Dec** | Power calculation, plan V4, circuits and seeds, dry run. Diagnostics of job 1. Experiment 2, job A. At about 20:00 the check for experiment 1, job 2 |
| **31 Dec** | Report the counts of job A. Prepare job B and ask. At about 10:00 the second check for experiment 1, job 2, then ask |
| **1 Jan** | Report the counts of job B. Prepare job C and the unselected circuits, and ask. Prepare experiment 1, job 3, and ask |
| **2 Jan** | Repeats if needed. Full analysis of both experiments by their plans; experiment 1 over all its jobs, with length and place separated; experiment 2 with the regression on the gate count; the unselected circuits on their own. Both results go into the hardware section of the paper |
| **3 to 5 Jan** | Results section complete. Results frozen. The tag command is prepared for the owner, and not run |
| **6 to 12 Jan** | Writing and revision. Audit: every number in the text comes from a file in `results/` |
| **13 to 14 Jan** | Last checks and the arXiv package. The owner submits. **14 January does not move** |

## Decided in advance

| If | Then |
|---|---|
| A circuit reads all zeros | Nothing more is sent. Report the circuit, its position and the output of the check |
| The power calculation says that CANDOR against SABRE cannot be seen within the quota | No underpowered run. Report what would be needed |
| The two-qubit errors never change through 1 January | Experiment 1 runs anyway, with the limitation that all jobs share one two-qubit calibration |
| The quota runs low | Protected in this order: experiment 2 against SABRE, experiment 1 job 3, the unselected circuits |
| Something slips by more than a day | The next report gives new dates and says what is cut |

**Without asking:** analysis, power calculations, plans, circuits, dry runs, checks of counts, documents, commits on `experiments`. **Only with a message from the owner:** every submission, the freeze tag, any merge to `master`.

## Notes that change what a plan assumed

- **Greedy placement does not always use the same qubits.** The plan of 30 December assumed so. It is true between two jobs on the same two-qubit calibration. When IBM measures the two-qubit errors again, it often moves ([`HARDWARE_LOG.md`](HARDWARE_LOG.md), 30 December).

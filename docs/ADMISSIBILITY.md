# Admissibility of CANDOR's heuristic

**Status: argued here, and checked against exact references on 5-7 qubit instances (25 December
2026). Not a proof checked by a third party.** Section 5 records the check. CANDOR matched an
exact reference on **90 of 90** comparisons, with both sides under the same gate-order rule, and
matched MQT QMAP's exact mapper on **14 of 14**; see `docs/OPTIMALITY_CHECK.md`. That covers
5-7 qubits at β = 0 only. It does not establish that the argument below holds at the 68-qubit
width the study reports, where more than half of the searches do not finish. Read the fallback
rate before quoting anything here as established.

The claim this document supports, and no more:

> CANDOR's search is **admissible with respect to our cost model, over the SWAP-only action
> space, at weight 1.0 with unrestricted candidates**.

It is not global optimality. The fixed initial placement and the commutation-relaxed
dependency graph are *part of the model*, not results of it.

---

## 1. The objects

Code references are to `candor/problem.py` and `candor/astar.py`.

- **State** $s = (\pi, G_{\text{rem}})$: $\pi$ is the injective logical-to-physical mapping
  (`Node.l2p`), $G_{\text{rem}}$ the set of unexecuted gates (`Node.done` is its complement
  as a bitmask).
- **Action**: `SWAP(u, v)` for a coupler $(u, v) \in E_P$. This is the whole action space.
  No bridge gates, no gate re-synthesis, no change of initial placement.
- **Step cost**: $c = 1 + \beta\,\varepsilon(u, v)$ with $\beta \ge 0$ and
  $\varepsilon \ge 0$, so $c \ge 1$ always (`RoutingProblem.apply_swap`).
- **Settle**: when a gate's operands become adjacent it executes immediately and at zero
  cost, together with every other gate that has become executable, before the next SWAP is
  considered. The state space is therefore over permutations, not over interleavings.
- **Frontier** `Node.frontier`: the gates that are ready to execute under the dependency
  graph in force.
- **Heuristic** (`RoutingProblem.h`):

  $$h(s) = \max_{g = (q_a, q_b)\ \in\ \mathrm{frontier}(s)} \big(\mathrm{dist}_H(\pi(q_a), \pi(q_b)) - 1\big)$$

  with $h(s) = 0$ when the frontier is empty. It is measured in SWAP-count units and
  deliberately ignores the noise term. (An optional variant includes it; section 2.2.)

---

## 2. The argument

### 2.1 A SWAP moves one gate's endpoints closer by at most one

A SWAP exchanges the logical occupants of two adjacent physical qubits. For a fixed gate
$g = (q_a, q_b)$, the shortest-path distance $\mathrm{dist}_H(\pi(q_a), \pi(q_b))$ can fall
by at most 1 per SWAP: only one endpoint of $g$ can be moved by a single SWAP (a SWAP that
moves both is a SWAP of $q_a$ with $q_b$ themselves, after which the distance is unchanged),
and moving one endpoint along one coupler changes a shortest-path distance by at most 1.

A frontier gate whose operands are $d$ hops apart therefore needs **at least $d - 1$ further
SWAPs** before it can execute, because execution requires $d = 1$.

### 2.2 Counting one unit per SWAP underestimates the true remaining cost

The step cost is $1 + \beta\varepsilon$, with $\beta \ge 0$ and $\varepsilon \ge 0$, so every
SWAP costs **at least 1**. The true remaining cost of a state needing $k$ more SWAPs is
therefore at least $k$. Since $h$ counts one unit per required SWAP, $h(s) \le h^*(s)$:

$$h^*(s) \ \ge\ \sum_{i=1}^{k}(1 + \beta\varepsilon_i) \ \ge\ k \ \ge\ d - 1 \ = \ h(s)\ \text{ for the maximising gate.}$$

Taking the maximum over the frontier is still a lower bound, because *each* frontier gate
independently needs its own $d - 1$ SWAPs, and the cost of satisfying all of them is at least
the cost of satisfying the hardest one. **Hence $h = \max(d - 1)$ over the frontier is
admissible.**

This is the loose step, and it is loose on purpose. A tighter admissible bound would be
$(d-1) \cdot c_{\min}$ with $c_{\min} = 1 + \beta\min\varepsilon$; dropping the noise factor
is what makes the bound safe without having to reason about which couplers a future path
uses.

**That tighter bound now exists as an option** (`heuristic="noise"`, 25 December 2026), with the minimum taken
over every coupler the search may use. The argument above carries over with $k \cdot c_{\min}$ in place of $k$:
each of the $d-1$ SWAPs costs at least $c_{\min}$, whichever coupler it uses. It was also checked by computation:
0 violations over 523,662 states whose exact remaining cost is known, and 0 over 1,561 states along finished
routes on the 68-qubit device. The default is unchanged. See `docs/C1_RESULT.md`.

### 2.3 Commutation strengthens the bound rather than threatening it

A commutation-relaxed frontier is a **superset** of the strict-program-order frontier: every
gate ready under strict order is ready under the relaxed order, and commuting gates add more.

Two consequences:

1. **The bound stays valid.** Every gate in the relaxed frontier must eventually execute, so
   each still contributes a genuine $d - 1$ lower bound. A maximum over a larger set of valid
   lower bounds is still a valid lower bound.
2. **The bound gets tighter.** The maximum over a superset is greater than or equal to the
   maximum over the subset, so the relaxed-DAG heuristic is at least as informed as the
   strict-order one.

Commutation therefore makes the heuristic **stronger**, not riskier. Relaxation cannot break
admissibility, because it only ever adds gates that are genuinely required.

### 2.4 The search reopens nodes, and that is sufficient

`candor/astar.py` keeps **no closed set**. What it keeps is `best_g`, a map from
`(l2p, done)` to the lowest $g$ discovered for that state:

- a child is pushed only when `child.g < best_g[child_key]`, which **re-pushes** a state
  whenever a cheaper path to it is found;
- a popped entry whose $g$ exceeds `best_g` for its state is skipped as stale;
- the **goal is tested on pop**, not on generation.

This is A\* with node reopening. For that variant, **admissibility alone is sufficient for
optimality** within the searched model: the first goal node popped has minimal $f$, and since
$h = 0$ at a goal, minimal $f$ means minimal $g$. Consistency (the triangle inequality
$h(n) \le c(n, a, n') + h(n')$) would only remove re-expansions — it buys speed, not
correctness. The README states consistency as a separate property with its own argument; this
document does not rely on it.

### 2.5 How this compares with TOQM's proof

TOQM (Zhang et al., ASPLOS '21, [R6]) proves the same kind of result for a different objective: circuit time in
cycles rather than SWAPs. Lemma A.1 bounds $h$ by the cost of every path to a terminal node, Lemma 5.1 concludes
that $f = g + h$ is admissible, and Theorem 5.2 claims completeness and optimality given finite branching, a
cost that increases at each transition, and admissibility.

Two choices here are more conservative or more explicit. Neither is a claim that their result is wrong.

- **Pruning.** They support equivalence and comparative pruning with an informal argument in their Section 4.2.
  Here, SWAP candidates are pruned by default and `RouteResult.optimal` is then left False.
- **Reopening.** They do not discuss a closed set or reopening. Here, a state reached again by a cheaper path is
  reopened (section 2.4), which is what makes admissibility enough on its own.

### 2.6 The bound over all remaining gates (`heuristic="remaining"`)

Added 25 December 2026. This optional heuristic takes the maximum over **all** remaining two-qubit gates, not only
the ready ones. **The idea is TOQM's [R6], not ours.** Sections 2.1 and 2.2 apply unchanged, because they use only
that a gate at distance $d$ still has to run, and every remaining gate does. The ready gates are among the
remaining ones, so this bound is never below the default one.

It was checked before it was used. None of 523,662 states with an exactly computed remaining cost had $h$ above
that cost, and none of 1,561 states along 258 finished routes did (`results/fallback_experiment/admissibility.csv`).

---

## 3. What the claim excludes

Each of these is part of the *model*, so nothing in section 2 says anything about it.

| Excluded | Why it is excluded |
|---|---|
| **The initial placement** | $\pi_0$ comes from greedy interaction-graph placement and is never searched over. An exact mapper that also chooses the layout solves a strictly larger problem and may legitimately return fewer SWAPs. |
| **Frontier-restricted candidates** (`restrict_swaps=True`, the **default**) | The action set is pruned to couplers touching a frontier-occupied qubit. `RouteResult.optimal` is left `False` whenever this is on. Its measured cost is 0 extra SWAPs on 200 of 200 instances of 5 to 9 qubits (`results/restriction_gap.csv`); it is **unmeasured** on the 68-qubit device (`KNOWN_ISSUES` K-13). |
| **Weighted search** ($w > 1$) | Bounded sub-optimal by construction. `RouteResult.optimal` is `False`. |
| **Budget-exhausted runs** | The greedy fail-safe produces the route. No guarantee of any kind, and the `fallback` flag marks every such row (`KNOWN_ISSUES` K-3). |
| **Gates outside the frontier** | The default $h$ maxes over ready gates only. Maxing over all remaining gates is also admissible and never looser; it is available as an option (section 2.6). |
| **Anything but SWAPs** | No bridge gates, no re-synthesis, no mirroring. A method with a larger action space can beat this one without contradicting anything here. |

`RouteResult.optimal` is set by exactly one line, and it encodes the conditions above:

```python
optimal = (goal is not None) and (weight == 1.0) and (not restrict_swaps)
```

---

## 4. What already tests this, and what does not

Already in the suite, and these are tests of the *implementation*, not proofs:

- `tests/test_properties_vs_exhaustive.py` checks three properties on ~200 random instances
  of 5 to 9 qubits against an independent uniform-cost search: admissibility at the root and
  at every node on an optimal path, consistency, and exactness of unrestricted A\* at $w = 1$.
- `tests/test_core.py` checks that exact A\* matches exhaustive BFS on small circuits.
- `scripts/measure_restriction_gap.py` measures what the default pruning costs.

What none of those is: an **independent** solver. The reference search in the property tests
is written in this repository and shares its state-space code, so a shared misconception
about the state space would not be caught. That is the gap section 5 closes.

---

## 5. Verification against an independent solver

`scripts/verify_optimality.py` compares CANDOR against **MQT QMAP's exact mapper**
(SMT-based, `mqt.qmap.sc.map_` with `Method.exact`), which shares no code with this
repository.

The two tools do not minimise the same thing by default, and the script matches them
explicitly:

- **Cost model.** QMAP's exact mapper minimises **SWAP count** under a unit cost model;
  CANDOR minimises $1 + \beta\varepsilon$. CANDOR is therefore run at **$\beta = 0$**, which
  makes its cost pure SWAP count. Any comparison at $\beta = 10$ is meaningless and is not
  reported.
- **Initial layout.** QMAP's exact mapper searches over the initial layout as well as the
  routing, and its `initial_layout` configuration field does not constrain it (verified by
  running it with each `InitialLayout` setting and getting the same answer). CANDOR routes
  from a fixed placement. The script therefore runs **two** comparisons: one from CANDOR's
  own placement, where CANDOR exceeding QMAP is expected rather than a defect, because only
  QMAP chose its layout; and one where **QMAP's own chosen initial layout is handed to
  CANDOR**, which holds the layout equal.
- **Gate order.** QMAP keeps the two-qubit gates in the order the circuit lists them; CANDOR
  keeps only the order that dependencies force. The first version of this check missed that.
  `scripts/recheck_optimality.py` compares both sides under one rule at a time, and uses an
  independent exact search for the two rules QMAP does not implement. This is the comparison
  that can falsify section 2.

The result, including the fallback trigger rate without which an optimality claim is
unfalsifiable, is in [`OPTIMALITY_CHECK.md`](OPTIMALITY_CHECK.md).

**Outcome, 25 December 2026.** 16 instances at 5-7 qubits. Under matched rules CANDOR's SWAP
count equalled the exact minimum on **30 of 30** comparisons in written order, **30 of 30** in
dependency order and **30 of 30** with commutation, and equalled QMAP's on **14 of 14**. It was
never higher and never lower.

An earlier version of this section reported 13 of 14 against QMAP, with CANDOR lower on
`qft_6@grid_2x3` (5 against 6). The cause is the gate-order rule, not a CANDOR advantage: given
the same circuit in CANDOR's order, QMAP also returns 5 (`OPTIMALITY_CHECK.md` §4.1).

Two limits belong here as well as in the results file. The planned 8-, 9- and 10-qubit widths
were **not run**. And the fallback rate on the 68-qubit benchmark set is **50-75% on QAOA and
55-60% on random circuits**, so the argument in this file applies to a minority of those rows,
however sound it is where the search completes.

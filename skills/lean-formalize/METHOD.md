# The recursive formalization method

## The recursion

Writing a theorem's full proof at once is enormous, so decompose:

1. **Pick a target** (see Traversal).
2. **Attempt its proof.** After a real effort (see Effort threshold), identify the complex chunks.
3. **Abstract each chunk into a `sorry`'d lemma in its own file**, with a precise statement and a
   short proof sketch, and **use those lemmas to finish the current proof**. The current file
   ends with no local `sorry`; the debt moves into the leaf files.
4. **Recurse** on each leaf until chunks are small enough to prove directly.
5. **The floor is real Mathlib.** The run terminates when every leaf is proved from Mathlib.

**Invariant:** the gate is green at the end of every pass; the only `sorry`s live in leaf files
and are listed in the log's debt ledger.

## Grounding — the trusted base shrinks, never grows

- **Search Mathlib before writing anything.** A leaf that "should be in Mathlib" usually is.
  Search by concept and by likely name; reproving a Mathlib one-liner is the most common waste.
- **Ground the object, not a property of it.** Instead of an opaque `def op := sorry` with its
  laws as separate `sorry`s, realise the object as a real Mathlib construction parameterised by
  one deferred fact (e.g. a closed subspace as `Submodule.topologicalClosure …` makes its
  orthogonal projection a theorem; a map as `Lp.compMeasurePreservingₗᵢ … h` over one deferred
  `MeasurePreserving h` makes its norm and composition laws theorems). Several sorried laws
  become one deeper, atomic leaf.
- **Defer as `sorry`, not `axiom`.** A deferred property is `theorem := sorry`; a deferred
  object/scalar/operator/subspace is `def := sorry`; a missing space is grounded as Mathlib `Lp`
  if possible, else `def : Type := sorry` + `instance := sorry`. Both `sorry` and `axiom` enter
  the trusted base; `sorry` is visible (`sorryAx` in `#print axioms`), greppable, and
  dischargeable in place. Relocating a `sorry` into an `axiom` hides debt and is never progress.
- **Scope boundaries** are the only axioms ever permitted, and only with the user's explicit
  authorisation: a declared modelling limit (an object class deliberately not modelled). They
  live in a single file named in `formalization.json` → `scopeBoundaryFile`, each with a
  "deliberately not modelled because …" line, and their names go in `scopeBoundaryAxioms`. The
  default and the norm is none. A numbered result is never an axiom.
- **`sorryAx`-free is the per-declaration "done" signal.** Track which declarations are free of
  it (the gate counts them), not just the raw `sorry` count.

### Probe for enabling primitives

"Not in Mathlib as a named lemma" ≠ "infeasible". Mathlib routinely has the *building blocks* —
a measure construction, an FTC variant, a change-of-variables or `withDensity` bridge, an
invariance lemma — even when the target theorem is absent. Before deferring, grep for the
primitives the proof would reduce to, and **re-probe after every lemma you prove**: each new
tool unlocks the next. Foundational lemmas the run builds itself (an integration-by-parts
identity, a Parseval) are the highest-value primitives, because one discharges a whole cluster.

### Two kinds of deep leaf

Classify before estimating:

- **Buildable now** — primitives exist; a bounded build (tens to a few hundred lines). Do it.
- **Whole missing theory** — no primitive bridges it; a multi-day subproject. Name the missing
  theory in the ledger and ask the user before starting it.

A run can be honestly incomplete: numbered results proved as glue over open leaves
("skeleton-green") is reported as debt, never as done.

## Traversal

Once all statements exist (step 3), none is blocked on another, so:

- **Wave 0 — the glue of every numbered result**, breadth-first: formalise each source proof,
  treating cited results and atomic facts as sorried. Result: a green, inspectable skeleton of
  the whole document.
- **Wave 1+ — discharge leaves**, each possibly spawning sub-leaves.
- **Depth-first inside deep foundational subtrees** (missing infrastructure).

Breadth-first surfaces shared atomic needs together, so they become one shared facts module
instead of duplicated per-branch leaves, and validates every signature early.

## Operating rules

- **Per-pass scope:** one numbered result fully reduced (no local `sorry`, gaps pushed to named
  leaves, gate green), or one subagent wave.
- **Reuse, don't re-spawn:** cited results are used as their own declarations; new leaf files
  only for genuinely new gaps.
- **Effort threshold:** defer a chunk only after a primitive hunt and several failed tactic
  attempts with no progress. Re-attempt deferred leaves as later passes add tools.
- **Factor shared primitives:** when siblings need the same missing fact, push them one level
  down onto a single named, more primitive leaf in a shared `Facts/` module.
- **Defining-value leaves:** a "theorem" that is really the value of an object (a moment, a
  constant) gets a real `def`, so its equations become provable theorems.
- **Isolate the finite→infinite bridge:** keep `tsum`/limits out of intermediate statements; one
  named bridge lemma carries the passage.
- **Opaque terms:** bridge `‖·‖`/`|·|`/coercion mismatches in a separate `have` (e.g.
  `Real.norm_eq_abs`) rather than letting a tactic unfold an opaque term; prefer focused lemmas
  over `maxHeartbeats` increases.
- **Signature discipline:** never silently change a statement — parents depend on it, and frozen
  statements are gate-enforced. If one is wrong (false, too weak, missing a hypothesis), stop
  and report it with the proposed fix.
- **Leaf files:** one file per leaf, named after the lemma; shared facts (needed by ≥2 parents)
  in `LIB/Facts/`, one-off leaves in `LIB/Leaves/<Parent>/`. Each leaf holds: the exact
  signature, a docstring (what it proves, what it may assume, a one-paragraph proof sketch), the
  source LaTeX in a provenance comment if it has one, and `:= by sorry`. Import it from
  `LIB.lean` (the gate rejects orphan modules).

## Subagents (only if the user allowed them in step 1)

Prove the pattern solo on one result first. Then:

- **Disjoint file ownership.** Each agent owns its section file(s) plus new leaf files it
  creates. No agent edits `Basic.lean`, shared `Facts/` files it does not own, the scope-boundary
  file, `formalization.json`, `LIB.lean`, or the log.
- **Cluster coupled leaves under one agent**, so shared primitives are introduced once.
- **Isolation:** run agents one at a time in the working folder, or each in its own git worktree
  (WORKSPACE.md). Concurrent builds in one folder compile each other's half-written files.
- **Agent brief:** this file + its source section + `Basic.lean` + reusable proved facts; edit
  only owned files; change no signature; introduce no `axiom`; keep `lake build` green; do not
  commit; report new leaves (each with a discharge sketch) and `#print axioms` of what it proved.
- **Integrate one agent at a time:** merge, run the gate yourself, update the ledger, commit.

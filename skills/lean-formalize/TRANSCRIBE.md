# Transcribing the statements

Goal: every in-scope result of the source exists as a Lean statement that type-checks against the
pinned Mathlib, with `:= by sorry` proofs, before any proving starts. A faithful statement is
worth more than any proof of an unfaithful one.

## Layout

- `LIB/Basic.lean` — the shared vocabulary: every object the source uses. Build it alone first
  (`lake build LIB.Basic`) and settle notation and instances there before writing sections.
- One module per source section (`LIB/Section2.lean`, …), each holding that section's numbered
  results; `LIB.lean` imports them all.

## Rules

1. **Ground every object in Mathlib.** Search before defining (`grep` Mathlib for the concept and
   likely names). Use real carriers (`ZMod p`, `Finset`, `EuclideanSpace ℝ (Fin d)`,
   `MeasureTheory.Lp`, `gaussianReal`, `Polynomial.hermite`, …) so their laws are theorems.
2. **Defer, never axiomatise.** An object Mathlib lacks and you cannot yet build is
   `def X … := sorry` (a missing type: `def T : Type := sorry` + `instance … := sorry`), with a
   docstring saying what it should be. A property is `theorem … := by sorry`. The `axiom`
   keyword is reserved for scope boundaries the user explicitly authorises (see METHOD.md).
3. **Every result, nothing silently dropped.** Lemma/Proposition/Theorem/Corollary → `theorem`.
   Definitions → `def`. Remarks → comments. An asymptotic claim (`O(·)`, `Ω(·)`, "for large n")
   is stated with explicit quantifiers and constants (`∃ C > 0, ∃ N, ∀ n ≥ N, …`) or with the
   explicit constant the source's proof yields; record which in the log.
4. **Provenance comment** above each declaration: the source's LaTeX, verbatim, plus its
   locator (`/- Source §3, Lemma 3.2: $…$ -/`). Never pretty-print it into Lean syntax.
5. **Keep it finite where you can.** Prefer `Finset` sums and explicit bounds in statements;
   when the source genuinely needs `tsum`/limits, state them faithfully and note it.
6. **Pointwise vs. a.e.** A statement about a point `x` needs a function-level object, not an
   `Lp` class; pick the carrier the statement actually needs.
7. **Hypotheses the source leaves implicit** (nonemptiness, `n ≥ 2`, primality, measurability)
   go in explicitly, and each addition is listed in the log under "Decisions" for the user's
   approval in step 3.

## Done

`python3 gate.py` green; every in-scope result appears; every non-Mathlib object is a real
definition or a documented `sorry`; the log lists each added hypothesis and modelling choice.

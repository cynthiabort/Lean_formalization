# {{LIB}} formalization log

The per-instance ledger. The method lives in the `lean-formalize` skill; this
file records what is specific to this run. Update it at the end of every pass.

## Target

- Source document: `source/<file>` (hashes in `source/SHA256SUMS`)
- Results in scope: <list the numbered results the user asked for>
- Frozen statements (`formalization.json` → `frozen`): <names, approved by the user on DATE>

## Environment

- Lean toolchain: <lean-toolchain>; Mathlib: <rev>
- Dependency source: <reused cache at PATH | fresh cache download>
- Proving agents: <1 = solo | N in parallel worktrees>
- Build: `lake build {{LIB}}`; gate: `python3 gate.py` (`--terminal` at the end)

## Decisions and divergences

Modelling choices, deviations from the source's proof route, and signature
problems flagged to the user (with their answer).

## Scope boundaries

Axioms the user explicitly authorised, each with "deliberately not modelled
because …". Normally empty.

## Debt ledger

Every open `sorry`; equals the gate's OPEN list. Empty at terminal.

| Declaration | File | Parent | Kind (buildable-now / missing theory) | Discharge sketch | Status |
|---|---|---|---|---|---|

## Pass history

### Pass 0 — workspace and transcription

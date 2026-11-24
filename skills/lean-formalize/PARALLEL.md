# Parallel proving agents

Used from pass 2 when `formalization.json` → `agents` is greater than 1. You are the
supervisor: you plan the wave, dispatch, integrate, gate and commit. Agents only prove.

## 1. Plan the wave

List the open targets (numbered results whose glue is not written yet, then the gate's `OPEN`
leaves). Group them into **clusters**:

- a cluster is a set of targets one agent can work on without touching another cluster's
  files: usually one source section, or a family of leaves that share a primitive (put coupled
  leaves under one agent so shared primitives are introduced once);
- make at most `agents` clusters; if there are fewer than two, prove solo this pass;
- if a cluster needs a new shared definition in `Basic.lean` or a shared `Facts/` lemma
  statement, add it yourself **before** dispatch (as `sorry` if needed), so every agent sees it.

Commit, then for each cluster:

```bash
bash SKILL_DIR/scripts/agent_worktree.sh create DIR <cluster-name>   # prints AGENT_DIR
```

## 2. Dispatch

Send **all** agent calls in one message so they run concurrently. Each brief is self-contained
(the agent has none of your context):

> You are proving Lean 4 results in the working folder `AGENT_DIR` (a git worktree; build there
> with `lake build LIB` or `lake build LIB.Module`; Mathlib is prebuilt, never rebuild it).
>
> **Read first:** `SKILL_DIR/METHOD.md`; the source excerpt `source/<file>` §<section>;
> `LIB/Basic.lean`; and these already-proved facts you may reuse: <list>.
>
> **Your targets:** <declarations, with file paths>. For each, replace the `sorry` with a
> proof. Where a chunk is too big after a real search for Mathlib primitives, move it into a
> new `sorry`'d leaf lemma in its own file under `LIB/Leaves/<Parent>/` (exact signature,
> docstring with a proof sketch, source LaTeX if any) and import it from the file that uses it.
>
> **You own only:** <files> and new files you create under `LIB/Leaves/<cluster>/`.
> Do not edit any other file, change any existing signature, add an `axiom`, or commit.
> If a target statement looks false or under-specified, stop working on it and report why.
>
> **Report back:** which targets are fully proved (with `#print axioms` output for each:
> only `propext`, `Classical.choice`, `Quot.sound`, and `sorryAx` while leaves remain); the
> new leaves (name, file, one-line discharge sketch, buildable-now or missing theory); the
> new files you created that must be imported from `LIB.lean`; and the final
> `lake build LIB` result.

## 3. Integrate, one agent at a time

For each finished agent, in any order:

1. Review its report; add the imports it names to `LIB.lean` **in its worktree** (so the
   gate sees no orphans), or after merging.
2. `bash SKILL_DIR/scripts/agent_worktree.sh merge DIR <cluster-name> "<one-line summary>"`.
3. `python3 gate.py` in `DIR`. If red, fix or revert that merge before the next one.
4. Update the debt ledger from the report; commit.

A failed or confused agent: `agent_worktree.sh discard DIR <cluster-name>`, note it in the log,
and re-plan its targets next wave (smaller cluster, or solo).

The pass ends when every agent of the wave is integrated or discarded and the gate is green.

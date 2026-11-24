---
name: lean-informalize
description: Turn a Lean 4 library into a human-readable mathematical paper whose statements and proofs are each traced back to a Lean declaration, at a reading depth and audit level the user chooses. Use when the user asks to informalize, explain, or write up Lean code in natural language.
---

# Lean informalization

Read a Lean library and write the mathematics it proves as a paper a mathematician can read:
statements, proofs at human granularity, a glossary, and a backlink from every surfaced claim to
its Lean declaration. **The Lean statement is the sole ground truth**; docstrings and comments
are untrusted hints.

Skill files: [METHOD.md](METHOD.md) (how to write; read before step 5),
[VERIFIER.md](VERIFIER.md) (the reviewer brief, step 6), `scripts/`, `templates/`.
`SKILL_DIR` below means this skill's folder. The Lean input is **read-only** throughout.

## Step 1 — Locate the Lean input

Use the folder the user names. If they do not name one, infer it from context (the current
project, a recently discussed path): find `lakefile.toml`/`lakefile.lean`, read its
`[[lean_lib]]` entries, and confirm the library name with the user in step 2. Note whether it
is built (`lake build LIB --no-build` exits 0) and whether it has its own gate script.

## Step 2 — Ask the user

One `AskUserQuestion` round:

1. **Output folder** (default: `<lean-project>/informal/`, or beside it if the input must stay
   pristine). Nothing is written outside it.
2. **Tier — how much to surface:**
   - **T1** — main results only, with proofs that cite supporting lemmas by name; lemmas appear
     in the glossary as statements without proofs. Shortest.
   - **T1+T2** (recommended) — main results and substantive lemmas, all with proofs; Lean
     plumbing absorbed into the prose.
   - **T1+T2+T3** — as T1+T2, plus an appendix mapping prose steps to the plumbing lemmas.
3. **Audit level — how much independent checking:**
   - **light** — one writer, no reviewer, dependencies read from the source text; no Lean
     toolchain run at all. The paper carries an "Audit level: light" banner. Cheapest.
   - **standard** (recommended) — exact dependencies from the existing build (no
     recompilation; if the library is not built, ask before building or fall back to source
     reading), and an independent reviewer per surfaced declaration: statement round-trip on
     paper plus proof checks. Roughly twice the writing cost.
   - **full** — standard, plus re-run the Lean check (the project's gate, or an axiom audit of
     every declaration), review of the absorbed T3 plumbing as well, KaTeX rendering required,
     and the divergence pass whenever a source paper exists. Most expensive; may recompile
     the library (never Mathlib).
4. **Main results** — propose the roots (the theorems the library exists to prove); the user
   confirms or edits.
5. **Source paper** (optional) — if given, a separate post-lock pass reports where the Lean
   diverges from it.

Done when all five are recorded in `OUT/informal.json` (template: `templates/informal.json`).

## Step 3 — Dependencies and pin

- light: `python3 SKILL_DIR/scripts/deps_source.py LEAN_ROOT LIB OUT/dependencies.json`
- standard/full: `bash SKILL_DIR/scripts/deps_exact.sh LAKE_PROJECT LIB OUT/dependencies.json`
  (exit 3 = not built: ask the user, then re-run with `--allow-build`, or fall back to
  `deps_source.py` and record that in the log).
- full only: run the project's own gate if it has one, else check the `axioms` field of every
  declaration; save the output under `OUT/evidence/`.

Then `python3 SKILL_DIR/scripts/closure_check.py OUT --pin` (records hashes of the Lean files;
the gate fails if they change). Copy `templates/INFORMALIZATION_LOG.md` and
`templates/GLOSSARY.md` into `OUT`. If a declaration in scope depends on `sorryAx` (or has a
literal `sorry`), tell the user now: it will be flagged as unproved in the paper, never
presented as proved.

## Step 4 — Classify

Write `OUT/ledger.json`: one row per declaration in the roots' dependency cone, with `tier`
(T1/T2/T3, definitions in METHOD.md), a one-line `reason`, `status: "TODO"`, and `gap: true`
where it rests on `sorry`. Done when `closure_check.py OUT --partial` reports no unclassified
declaration.

## Step 5 — Write bottom-up

Follow [METHOD.md](METHOD.md): topological order, glossary first, each declaration written in
terms of the already-admitted names. Set each row to `drafted`. At light audit, rows end here.

## Step 6 — Review (standard and full)

Dispatch reviewers per [VERIFIER.md](VERIFIER.md): a fresh subagent per batch, blind to
docstrings and to the source paper, refute-by-default. Save each verdict file under
`OUT/reviews/`; on ACCEPT set the row to `accepted` with `roundTrip`/`proofChecks` = `PASS` and
`review` = the file path; on a flag set `flagged`, revise, and re-review. A declaration is
reused upward only after acceptance.

## Step 7 — Divergences (only with a source paper)

After every T1/T2 row is accepted (or drafted, at light), one separate pass — the only one that
reads the source paper's claims — compares each locked statement with the paper's and writes
inline `⚠ differs from the source: …` notes plus a "Divergences from the source" section. It
annotates; it never edits the locked mathematics.

## Step 8 — Assemble and close

Assemble `OUT/PAPER.md` (layout in METHOD.md). Run
`python3 SKILL_DIR/scripts/closure_check.py OUT` until `CLOSURE GREEN`. For the KaTeX check,
`npm install --prefix OUT/.tools katex` once (gitignore `.tools/`). Update the log, commit if
the output folder is under git, and report: tier, audit level, counts surfaced/absorbed,
flagged gaps, divergences, and what the audit level did *not* check.

Optional: if the user supplies a writing style guide, offer an editorial rewrite as a separate
file (`PAPER_EDITED.md`), leaving the checked `PAPER.md` untouched.

---
name: lean-formalize
description: Formalize mathematics from a document (paper, notes, PDF, LaTeX, Markdown) into a sorry-free Lean 4 + Mathlib library with an offline HTML reading guide, built in a self-contained working folder with managed Lean dependencies. Use when the user points at a document and asks for a Lean formalization, to check its results in Lean, or to resume such a run.
---

# Lean formalization

Turn the results of a mathematical document into a Lean library that compiles with **zero
`sorry` and only Lean's standard axioms**, so that "it builds" *is* the proof check. The run is
recursive: prove each result as glue over named, `sorry`'d leaf lemmas, then discharge the leaves
the same way until nothing is left.

Everything lives in one **working folder** the user names: Lean config, pinned dependencies,
the copied source, the library, the log, the gate and the HTML reading guide. Nothing is written
elsewhere except Lake's own toolchain and Mathlib-cache downloads.

Skill files: [METHOD.md](METHOD.md) (the recursive method, read before step 4),
[TRANSCRIBE.md](TRANSCRIBE.md) (step 3), [PARALLEL.md](PARALLEL.md) (parallel waves, step 4),
[WORKSPACE.md](WORKSPACE.md) (dependency management,
read before step 2 and whenever a Lake/toolchain question comes up),
[templates/reading-guide-prompt.txt](templates/reading-guide-prompt.txt) (read and execute in step 6),
`scripts/`, `templates/`.
`SKILL_DIR` below means this skill's folder.

## Step 1 — Intake

Read the source document end to end. Then ask the user in two `AskUserQuestion` calls (at
most 4 questions each: 1–3, then 4–6), proposing a default for each:

1. **Working folder** — path and name (default: `./<short-slug>-lean`).
2. **Library name** — an UpperCamelCase Lean module name (default from the slug).
3. **Scope** — all numbered results, or a list. Record the exact target statements in their words.
4. **Dependencies** — run `SKILL_DIR/scripts/init_workspace.sh --list-caches` first. If a built
   Mathlib exists on the machine, offer to reuse it (no download; same versions); otherwise a
   fresh setup at a Mathlib release tag (downloads several GB of prebuilt cache). See
   [WORKSPACE.md](WORKSPACE.md) for the trade-offs.
5. **Version control** — `git init` the working folder (recommended), use the enclosing
   repository, or none.
6. **Subagents** — whether to use subagents, and how many may prove at once in step 4. Ask
   this as its own question with the options **Solo (1, no subagents)**, **2**, **4**, **8**, and say what it costs:
   each agent is a separate session with its own context and its own library build, so token
   use grows roughly with the number of agents; wall-clock time drops when the document has
   many independent results. Recommend 4 for a document with ≥4 numbered results, Solo for a
   single theorem. More than 1 needs git (agents work in separate worktrees); if the user chose
   no version control, say so and offer `git init` or Solo.

**Question 6 is mandatory.** Always ask the user whether to use subagents, even if the request
seems to imply an answer. Do not decide it yourself or leave the template default
(`"agents": 1`) in place. If the request already names a count, still ask, and offer that
count as the recommended option.

Done when every answer is recorded: the agent count goes in `formalization.json` → `agents`,
and everything goes into the log in step 2.

## Step 2 — Workspace

```bash
bash SKILL_DIR/scripts/init_workspace.sh --dir DIR --lib LIB --reuse PROJECT
#   or: --fresh --mathlib vX.Y.Z
```

Then copy the source document(s) into `DIR/source/`, write `DIR/source/SHA256SUMS`
(`cd source && sha256sum * > SHA256SUMS`), and fill the Target/Environment sections of
`DIR/FORMALIZATION_LOG.md`. Commit if the user chose git (branch first if on a default branch).

Done when `python3 gate.py` in `DIR` prints `GATE GREEN`.

## Step 3 — Transcribe the statements

Follow [TRANSCRIBE.md](TRANSCRIBE.md): every in-scope result becomes a `theorem … := by sorry`
with its source LaTeX above it, over vocabulary grounded in Mathlib.

Then **show the user each target statement** (Lean + a one-line English reading) and ask for
approval. On approval, list them in `formalization.json` → `frozen` and run
`python3 gate.py --freeze`. From then on the gate rejects any change to those statements or to
the library definitions they mention; changing one needs the user's explicit consent and a
fresh `--freeze`, recorded in the log.

Done when the gate is green, every in-scope result has a declaration, and the frozen set is
approved and recorded.

## Step 4 — Recursive proving passes

Read [METHOD.md](METHOD.md) in full, then run passes. Each pass:

1. picks targets (breadth-first over the numbered results, then the open leaves);
2. proves them as glue over new or existing leaves, grounding in Mathlib;
3. ends with `python3 gate.py` green, the log's debt ledger equal to the gate's `OPEN` list,
   a pass entry in the log, and a commit (if git).

**Pass 1 is always solo**, on one result, to validate the pattern and the shared vocabulary.

**From pass 2, if `agents` > 1, every pass is a wave of subagents** — dispatching is the
default from then on, not something to reconsider each pass. Follow
[PARALLEL.md](PARALLEL.md): split the open targets into up to `agents` clusters with disjoint
files, create one worktree per cluster with `scripts/agent_worktree.sh`, dispatch all agents
in a single message so they run concurrently, then integrate them one at a time. Prove solo
only when fewer than two independent clusters remain, and say so in the pass entry.

Stop and ask the user when a frozen statement looks false or too weak, when a leaf needs a
whole missing theory (multi-day build), or before introducing any `axiom`.

## Step 5 — Terminal check and statement review

1. `python3 gate.py --terminal` prints `GATE GREEN (terminal)`.
2. Dispatch one fresh subagent (or, without subagents, a separate clean pass) as an
   **independent statement reviewer**: give it only `source/` and the frozen statements (from
   `statements.lock.json`); it reports, per statement, whether the Lean says what the source
   says — hypotheses, quantifiers, constants — defaulting to "flag if uncertain". Record its
   verdict in the log; resolve flags with the user.

## Step 6 — Offline reading guide and final report

After the terminal check and statement review, generate the reading guide as part of the
completed formalization. Read and execute
[templates/reading-guide-prompt.txt](templates/reading-guide-prompt.txt), resolving its inputs
from the working folder, authoritative source documents, and approved scope. Reuse any existing
guide infrastructure when appropriate; no reference guide is required.

The main reading view groups results by mathematical topic. Each result presents a conventional
natural-language mathematical statement with its **exact Lean directly below**. Keep explanations,
correspondence notes and review controls after the pair or on supporting pages. Do not insert
summary labels or separate parameter/hypothesis/conclusion/proof-route tutorial panels.

Write `DIR/lean-statement-guide.html` and its reproducible generator, resolved prompt, source
manifest, validation report and opening/regeneration instructions under `DIR/guide/` (preserve
established paths when updating). The HTML works offline and retains linked definitions and
proofs, source browsing, search, paper correspondence and verification provenance. Guide
generation must not change Lean statements or proofs.

Validate source fidelity, topic/result coverage, statement-to-Lean pairing, formulas, links and
interactions as specified in the prompt. Inspect the actual browser layout when available and
record any unavailable checks honestly. Use the step 5 evidence for the matching source snapshot;
HTML checks are not a new Lean proof audit. Record the guide paths and validation outcome in the
formalization log, and commit the guide with the final deliverables if git was chosen.

Report to the user: gate output (declarations audited, axioms), frozen statements, divergences
from the source's proof route, the guide link and regeneration command, validation limitations,
and anything left open. A run that stops short reports remaining proof debt plainly; any guide
generated for such a run must identify that incomplete status.

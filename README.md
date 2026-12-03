# Lean formalization skills

Two agent skills for turning mathematical documents into Lean 4 + Mathlib proofs,
and for turning Lean libraries back into readable mathematics.

You give an agent a paper or a Lean project. These skills supply the workflow:
which questions to ask, how to organize the work, how to track unfinished proofs,
and which checks to run before calling the result complete. Each skill combines
instructions in `SKILL.md` with scripts and templates that the agent uses in your
project.

The intended users are mathematicians formalizing a paper, collaborators reviewing
what a formalization actually proves, and readers who want to follow a Lean library
without starting from a directory of source files.

| Skill | Input | Output | Mechanical gate |
|---|---|---|---|
| [`lean-formalize`](skills/lean-formalize/SKILL.md) | a document (PDF, LaTeX, Markdown) | a Lean library with zero `sorry` and only Lean's standard axioms, plus an offline HTML reading guide, in a self-contained working folder | `gate.py`: build, all-declaration axiom audit, `sorry` ledger, frozen target statements |
| [`lean-informalize`](skills/lean-informalize/SKILL.md) | a Lean library folder | `PAPER.md` + `GLOSSARY.md`, every claim backlinked to its Lean declaration | `closure_check.py`: coverage, citation closure, review records, Lean inputs unchanged, KaTeX |

## What you get

**From a paper:** a self-contained Lean project, a record of the source statements
and modelling decisions, a ledger of remaining proof obligations, and an offline
HTML guide. A completed formalization passes the terminal build and axiom checks;
a run with unfinished proofs reports them explicitly.

**From a Lean library:** a mathematical paper with statements and human-readable
proofs, a glossary, and links back to the Lean declarations. You choose how much
supporting mathematics to include and how much independent review to perform.

## The HTML reading guide

The guide makes a formalization readable result by result. Results are grouped by
mathematical topic, and each result has a conventional natural-language statement
with its **exact Lean declaration immediately underneath**. Distinct versions of
a result receive separate statement-and-code pairs when needed.

![Screenshot of the WeylSums reading guide showing topic navigation, Theorem 1 in mathematical notation, and its corresponding Lean declaration.](docs/images/reading-guide.png)

*Screenshot of the WeylSums reading guide: Theorem 1 appears in natural language
and mathematical notation, with its corresponding Lean declaration directly
below. The sidebar organizes results by topic.*

A reader can:

- **Read by topic** or search for a paper result, declaration or source module.
- **Follow definitions and supporting lemmas** through linked names, expand a
  complete Lean proof, and open its full source with line numbers and context.
- **Compare the paper with the code.** A correspondence table and scope notes
  identify changed hypotheses, corrected claims, omitted cases and unresolved
  matches. Paper links point to the relevant pages of the local source document.
- **Inspect the evidence.** The guide records the source snapshot, dependency
  versions and available verification results, distinguishing saved checks from
  checks performed for the current run.
- **Keep a personal review.** Optional checklists and notes are stored in the
  browser and can be exported. They record the reader’s review, not proof status.

Definitions, correspondence notes and review controls stay below the
statement-and-code pair or on supporting pages. The main reading view remains
focused on the mathematics and its formal statement.

Open `lean-statement-guide.html` directly in a browser. Scripts, styles, fonts,
mathematical rendering and indexed source are bundled for offline use; the source
paper can remain a separate local PDF. No server is needed to read the guide.
The generated `guide/` folder contains its regeneration instructions and tool
requirements, so it can be refreshed after source changes.

The guide is generated after the terminal proof check and statement review. Its
[reusable prompt](skills/lean-formalize/templates/reading-guide-prompt.txt) specifies
both the presentation and the validation: source fidelity, coverage, formulas,
links, statement-to-code pairing and navigation. Actual browser inspection is
performed when available, with unavailable checks reported explicitly.

## Install

As a Claude Code plugin:

```
/plugin marketplace add cynthiabort/Lean_formalization
/plugin install lean-formalization@lean-formalization
```

Or copy (or symlink) the two folders under `skills/` into `~/.claude/skills/` (all projects) or
`<project>/.claude/skills/` (one project). The skills are plain Markdown plus scripts and work
with any agent that reads `SKILL.md` files.

Requirements: `elan`/`lake` (Lean), `python3`, `git`; `node` + `npm` for the optional KaTeX
check; `curl` for a fresh Mathlib setup.

## lean-formalize

Give the agent a source document and a target scope, for example:

> Use lean-formalize to formalize the main results of `notes/paper.pdf` in Lean.
> Work in `paper-lean/` and generate the HTML reading guide when the formalization
> is complete.

The skill:

1. asks for the working-folder name, library name, scope, how to obtain Mathlib, git, and
   whether to use subagents and how many to run in parallel (Solo, 2, 4 or 8); it always asks
   the subagent question;
2. creates the working folder with `scripts/init_workspace.sh` — reusing a Mathlib build already
   on the machine (symlinked, no download) or a fresh pinned setup with the prebuilt cache;
   Mathlib is never compiled;
3. transcribes the statements (`theorem … := by sorry`, grounded in Mathlib, source LaTeX above
   each), shows them to you, and freezes the approved ones;
4. proves them by recursive decomposition into named `sorry` leaves, keeping the gate green and
   a debt ledger in `FORMALIZATION_LOG.md` every pass. After a solo first pass, each pass is a
   wave of up to N agents, each in its own git worktree (`scripts/agent_worktree.sh`: shared
   Mathlib, private incremental build), merged and gated one at a time;
5. runs `gate.py --terminal` and an independent review of the frozen statements
   against the source;
6. generates `lean-statement-guide.html`: results grouped by mathematical topic, with each
   natural-language statement immediately followed by its exact Lean declaration. Definitions,
   expandable proofs, source navigation, search, paper correspondence and verification evidence
   remain accessible. The generator, resolved prompt, source manifest, validation report and
   regeneration instructions live under `guide/`.

### How the proof work is tracked

The recursive method turns a difficult proof into named supporting lemmas. The
agent first proves the main argument using those lemmas, then works through their
proofs in turn. During development, unfinished leaves use `sorry` and remain
listed in the debt ledger. Moving a gap into another lemma does not count as
finishing it.

An intermediate green gate means the project satisfies the rules for its current
stage; it may still contain recorded proof debt. The **terminal** gate requires
that debt to be discharged. The gate also checks that approved target statements
and their protected definitions have not silently changed. A separate statement
review checks whether those Lean statements express the intended mathematics in
the source paper.

The default target is zero `sorry` and only Lean’s standard axioms. Additional
scope-boundary axioms require explicit authorization and are recorded; ordinary
unfinished work stays visible as `sorry`.

### Typical working folder

```text
paper-lean/
├── source/                       Original paper and source hashes
├── MyLibrary/                    Lean definitions, lemmas and proofs
├── MyLibrary.lean                Library entry point
├── lakefile.toml                 Project and dependency configuration
├── lean-toolchain                Pinned Lean version
├── formalization.json            Scope, frozen targets and run settings
├── statements.lock.json          Approved statement snapshot
├── FORMALIZATION_LOG.md           Decisions, divergences and proof debt
├── gate.py                       Build and formalization checks
├── lean-statement-guide.html      Offline reading guide
└── guide/                        Generator, prompt, manifest and validation
```

The library name and selected configuration format follow the project. The guide’s
mathematical explanations are editorial: Lean checks the exact formal statements
and proofs, while source correspondence and prose need their own review.

## lean-informalize

Use this skill when the starting point is already Lean code and the desired
output is a mathematical paper with explanations of its proofs:

> Use lean-informalize to write up the Lean library in `./MyProject`.
> Include the main results and substantive supporting lemmas, with standard audit.

The Lean declarations determine the mathematics. The agent writes from the
supporting results upward and links every surfaced claim back to its declaration.
If a claim depends on an unfinished proof, the paper marks that gap.

The skill asks for:

- **tier** — `T1` (main results), `T1+T2` (plus substantive lemmas, recommended), or
  `T1+T2+T3` (plus an appendix on Lean plumbing). It always asks, even when your request
  suggests a tier;
- **audit level** — the cost knob:

| Level | Lean toolchain | Independent review | Cost |
|---|---|---|---|
| `light` | none: dependencies read from source text | none; paper is bannered | lowest |
| `standard` | reads the existing build only (asks before building) | statement round-trip (on paper, nothing compiled) + proof checks per surfaced result | ~2× writing |
| `full` | re-runs the Lean check; may rebuild the library (never Mathlib) | also covers absorbed plumbing; KaTeX required; divergence pass if a source exists | highest |

- the main results, the output folder, optionally the source paper for a divergence report,
  and how many agents to run at once (Solo, 2, 4 or 8). After a solo first section,
  `scripts/plan_waves.py` schedules sections bottom-up: each section starts as soon as
  everything it cites is admitted, with writers and blind reviewers running in parallel.

The Lean input is never modified; the checker pins its file hashes. The output
includes `PAPER.md`, `GLOSSARY.md`, a declaration ledger, dependency information,
review records and an informalization log. If a source paper is supplied, a
separate comparison records differences between it and the Lean.

The HTML guide and the informalized paper serve different reading tasks. The
guide places results next to their code and supports navigation through the
library. The paper develops a continuous mathematical exposition, including
proofs at the selected level of detail.

## Choosing a scope

Start with named theorems or a clearly identified section of a paper. The agent
records that scope before proving, and it asks before changing an approved target
statement. Some projects need mathematical infrastructure that is not yet present
in Mathlib; the workflow records these dependencies and can stop with an explicit
account of what remains.

Parallel agents can reduce elapsed time when results are independent, but each
agent has its own context and build work. Choose Solo for a small task and increase
the count when the project has independent parts worth proving or writing at once.
The logs, frozen statements and pinned dependencies support resuming a run.

## Origin

Extracted from the recursive-formalization and informalization method prompts of a completed
formalization + informalization run, generalised to be paper-agnostic. The bundled scripts were
regression-tested against that run and a toy library.

## License

MIT. See [LICENSE](LICENSE).

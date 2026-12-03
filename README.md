# Lean formalization skills

Two agent skills for working between mathematical documents and Lean 4 + Mathlib.

| Skill | Input | Output | Mechanical gate |
|---|---|---|---|
| [`lean-formalize`](skills/lean-formalize/SKILL.md) | a document (PDF, LaTeX, Markdown) | a Lean library with zero `sorry` and only Lean's standard axioms, plus an offline HTML reading guide, in a self-contained working folder | `gate.py`: build, all-declaration axiom audit, `sorry` ledger, frozen target statements |
| [`lean-informalize`](skills/lean-informalize/SKILL.md) | a Lean library folder | `PAPER.md` + `GLOSSARY.md`, every claim backlinked to its Lean declaration | `closure_check.py`: coverage, citation closure, review records, Lean inputs unchanged, KaTeX |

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

Ask, for example: *"Formalize the main theorem of `notes/paper.pdf` in Lean."* The skill:

1. asks for the working-folder name, library name, scope, how to obtain Mathlib, git, and how
   many proving agents to run in parallel (Solo, 2, 4 or 8);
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

The reusable [reading-guide prompt](skills/lean-formalize/templates/reading-guide-prompt.txt)
specifies the presentation and checks. The guide opens locally without a server or internet;
HTML validation and any unavailable browser checks are reported separately from the Lean audit.

`axiom` is reserved for scope boundaries you explicitly authorise; deferral is always `sorry`.

## lean-informalize

Ask, for example: *"Informalize the Lean library in `./MyProject`."* The skill asks for:

- **tier** — `T1` (main results), `T1+T2` (plus substantive lemmas, recommended), or
  `T1+T2+T3` (plus an appendix on Lean plumbing);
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

The Lean input is never modified; the checker pins its file hashes.

## Origin

Extracted from the recursive-formalization and informalization method prompts of a completed
formalization + informalization run, generalised to be paper-agnostic. The bundled scripts were
regression-tested against that run and a toy library.

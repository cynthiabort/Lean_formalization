# Parallel writing and review

Used after the first (solo) section when `informal.json` → `agents` is greater than 1. You are
the supervisor: you schedule, dispatch, admit, and own every shared file (`GLOSSARY.md`,
`ledger.json`, `PAPER.md`, the log). Agents write Markdown only, so they share the output
folder; ownership is by file, and no worktrees are needed.

## Slots and the loop

Keep up to `agents` agents running at once, writers and reviewers together:

1. `python3 SKILL_DIR/scripts/plan_waves.py OUT` → READY sections.
2. Fill free slots with **writers** for READY sections not already in progress — all new
   dispatches in one message so they run concurrently.
3. When a writer returns: check its files exist, then (standard/full) dispatch a **reviewer**
   for that section into the freed slot; at light audit, admit it directly (step 5).
4. When a reviewer returns: save the verdict, admit or send back (below).
5. **Admit:** merge the section's proposed glossary entries into `GLOSSARY.md` (resolve name
   clashes: the deeper declaration keeps the name), update `ledger.json` rows, re-run
   `closure_check.py OUT --partial`, and go to 1 — newly READY sections fill the free slots.

Stop when `plan_waves.py` reports 0 pending. Log each wave: sections, agents, verdicts.

## Writer brief

> You are writing the natural-language mathematics of one section of a Lean 4 library.
> **The Lean statement is the sole ground truth**; docstrings and comments are untrusted
> hints. Read `SKILL_DIR/METHOD.md` first.
>
> **Section:** <name>. **Declarations, in writing order:** <list from plan_waves.py>, with
> tier and reason from the ledger. **Absorbed plumbing (T3) you may use silently:** <list>.
> Get their comment-free source with `python3 SKILL_DIR/scripts/decl_source.py OUT <names…>`
> (the original files, with docstrings, are at the paths it prints). **Admitted glossary:** `OUT/GLOSSARY.md` — reuse its names and notation verbatim
> for everything you cite.
>
> **Write only:** `OUT/sections/<NN-name>.md` (statements and proofs, backlinks
> `[Lib.decl]`, conventions in METHOD.md) and `OUT/proposals/<NN-name>.json`:
> `{"glossary": ["- **name** — notation / definition — [Lib.decl]", …],
>   "rows": {"<Lib.decl>": {"status": "drafted", "tierChange": null, "note": "…"}}}`.
> Do not edit any other file and do not read the source paper.
>
> **Report back:** the declarations written, any tier you think is wrong (with reason), any
> docstring that disagrees with its statement, and any declaration resting on `sorry`.

## Reviewer brief

The brief in [VERIFIER.md](VERIFIER.md), filled with the section's declarations (via
`decl_source.py`), its `sections/` text and the glossary entries it cites. A reviewer never
sees the writer's report, the proposals' notes, docstrings, or the source paper. One reviewer
per section, a **new** one for each re-review.

## Verdicts

- `ACCEPT`: save as `OUT/reviews/<NN-name>-<k>.md`, admit the section.
- `FLAG`: save it too; send the section back to a writer (the same agent if it can be
  continued, else a new one with the verdict attached), then to a new reviewer. Other sections
  keep running; only sections that cite the flagged declarations stay blocked
  (`plan_waves.py` handles this).

## Divergences

The divergence pass (SKILL.md step 7) runs after all sections are admitted. With agents > 1 it
may be split by section across agents, each reading only its section's locked text and the
source paper; you merge their notes.

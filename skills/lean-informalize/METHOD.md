# Writing the informalization

## The faithfulness contract

Every sentence of output is derived from, and reconciled against, the `theorem`/`def` it
renders. Docstrings, proof sketches in comments, and provenance LaTeX are untrusted leads:
usable to find phrasing or a locator, never as the source of a claim — they drift from the
statements beside them. When a docstring and its statement disagree, the statement wins and the
disagreement goes in the log. A declaration resting on `sorry` is written with the marker
`⚠ Lean proof incomplete: [Lib.name]` and never described as proved.

## Tiers

Classify every declaration in scope explicitly, with a reason. `private` and naming are signals,
not the test; the test is: *does this carry mathematical content a human prover would assert,
or is it an artifact of working in Lean?*

- **T1 — main results**: the roots and the numbered results of the development.
- **T2 — substantive lemmas and definitions**: genuine mathematical infrastructure, including
  what a source paper would have assumed.
- **T3 — plumbing**: coercion and representative bridges, measurability side goals,
  a.e.-equality shims, structure projections, compiler-generated helpers. Absorbed into the
  prose of the parent that uses them; surfaced only in the T1+T2+T3 appendix.

Which tiers get statements and proofs depends on the user's choice (SKILL.md step 2). Every T1
and T2 declaration gets a glossary entry at every tier choice.

## Proofs — human granularity, three checks

Proofs show the case splits, the invoked results and the key identities, with depth scaled to
the mathematics (glue over three lemmas gets a short paragraph; a workhorse lemma gets a full
argument). Lean-only bookkeeping (`simp`/`ring` steps, coercions, representative bridging) is
elided. A proof is **faithful** when:

1. **Supported** — every mathematical claim in the prose is established by the Lean proof.
2. **Same dependencies** — the results the prose cites are exactly the T1/T2 declarations the
   Lean proof uses (modulo absorbed T3). Read them off the proof source; cross-check against
   `dependencies.json`.
3. **Same skeleton** — case splits and inductions mirror the Lean's (`by_cases`, `induction`,
   `match`, `rcases`, `if`).

## Bottom-up, with a glossary

1. Order the cone topologically (`dependencies.json`); leaves depend only on Mathlib.
2. Write each declaration after all its dependencies, **in terms of their admitted names**.
3. `GLOSSARY.md` names every concept **once, at its deepest occurrence**, and everything above
   reuses that name and notation verbatim. Entry format:
   `- **informal name** — notation / one-line definition — [Lib.decl]`.

Write per section into `OUT/sections/NN-name.md` so drafts and reviews stay small; record each
row's status in `ledger.json` as you go.

## Output — generated bottom-up, presented top-down

`PAPER.md`, one file, in the order a reader needs:

- a short introduction stating the main results;
- sections following the Lean modules' (or the source paper's) order;
- **Supporting development** for infrastructure with no natural home in the narrative;
- **Divergences from the source** (only with a source paper);
- **Appendix: Lean plumbing** (only at T1+T2+T3);
- a closing note on what was checked: tier, audit level, Lean toolchain/Mathlib versions, and
  for `light`, the line `Audit level: light — not independently reviewed.`

Conventions:

- Callout statements: `> **Theorem 2.3** ([Lib.decl]). …`; inline math `$…$`, display `$$…$$`,
  KaTeX-compatible.
- Every surfaced statement carries a backlink `[Lib.decl]` (the user-facing name, also for
  `private` declarations). Make them clickable with reference definitions at the end of the
  file: `[Lib.decl]: <path-from-OUT-to-file>#L<line>`.
- Underscores: bare in backlinks and in ordinary math (`K_{2m}`). Escape as `\_` only inside
  text-mode macros within math (`\text{[Lib.foo\_bar]}`); the checker unescapes them.

## Orchestration

- **Solo first:** run one chain (a root and its cone) end to end — write, review, admit — before
  scaling out.
- **Wave 0, the glossary floor:** the shared definitions and deepest lemmas first.
- **Wave 1+:** sections in parallel only if the user allows subagents; each writer owns one
  section file, reads the whole glossary, and proposes new entries; the supervisor alone edits
  `GLOSSARY.md`, `ledger.json` and `PAPER.md`.

## The log (`INFORMALIZATION_LOG.md`)

Records the input (path, library, commit), tier and audit level, how dependencies were
obtained, docstring/statement disagreements found, gaps, reviewer flags and how each was
resolved, divergences, and a pass history.

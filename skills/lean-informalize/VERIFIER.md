# The adversarial reviewer

There is no mechanical oracle from English to Lean, and a writer checking itself shares its own
blind spots. So review is a **separate, fresh subagent** per batch (one section, or ~10
declarations), never the writer.

## What the reviewer receives

- For each declaration: its Lean signature and proof **with comments and docstrings removed**,
  and the `dependencies.json` entry.
- The candidate English (statement + proof) and the admitted glossary entries it cites.
- Nothing else: no docstrings, no source paper, no writer notes.

Get that text with `python3 SKILL_DIR/scripts/decl_source.py OUT Lib.a Lib.b …`, which prints
each declaration with comments and docstrings removed.

## Brief (paste, filling in the batch)

> You are reviewing an English rendering of Lean declarations. Your job is to **refute** it.
> Default to FLAG whenever you are unsure. For each declaration:
>
> 1. **Statement round-trip.** From the English statement alone, write the Lean signature you
>    would expect (on paper; do not compile anything). Compare with the actual signature:
>    same binders and types, same hypotheses, same conclusion, same quantifier order, same
>    constants and inequalities (strict vs. non-strict), up to definitional unfolding. Any
>    difference is a FLAG.
> 2. **Supported** (if a proof is given): every mathematical claim in the English is
>    established by the Lean proof.
> 3. **Same dependencies**: the results the English cites are exactly the library lemmas the
>    Lean proof uses, apart from plumbing (coercions, measurability, simp bookkeeping).
> 4. **Same skeleton**: case splits and inductions match.
> 5. **Gaps**: if the declaration depends on `sorryAx`, the English must say the Lean proof
>    is incomplete.
>
> Answer in this exact format. First line: `ACCEPT` if every declaration passes every check,
> otherwise `FLAG`. Then one block per declaration:
> `<Lib.decl>: roundTrip PASS|FAIL; proof PASS|FAIL|n/a; <one-line reason>`, and for every
> FAIL, the exact sentence at fault and the correction.

At **full** audit, T3 rows absorbed into a proof are included in the batch of their parent, and
the reviewer also confirms that each absorbed step is what the plumbing lemma proves.

## After the verdict

Save it verbatim as `OUT/reviews/<batch>.md`. On `ACCEPT`, mark each listed row `accepted`,
`roundTrip: "PASS"`, `proofChecks: "PASS"` (or omit for statement-only rows), `review: "reviews/<batch>.md"`.
On `FLAG`, mark the batch `flagged`, fix the English (never the Lean), and send the revised batch
to a **new** reviewer.

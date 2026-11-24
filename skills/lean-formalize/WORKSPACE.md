# Workspace and dependency management

The working folder is a standalone Lake project:

```
DIR/
  lakefile.toml        package + Mathlib pin + the one lean_lib
  lean-toolchain       Lean version, must equal Mathlib's
  lake-manifest.json   exact package revisions
  .lake/               packages + build output (gitignored)
  .gitignore
  source/              copied input document(s) + SHA256SUMS, never edited
  LIB.lean             root module: imports every module of the library
  LIB/                 the library (Basic.lean, sections, Leaves/, Facts/)
  formalization.json   gate config: lib, scope boundaries, frozen statements
  statements.lock.json written by `gate.py --freeze`
  gate.py              the mechanical gate (copied from the skill)
  FORMALIZATION_LOG.md the per-instance ledger
```

Keep scratch experiments in `DIR/scratch/` (add it to `.gitignore`) or delete them; the library
holds only modules imported by `LIB.lean` (the gate enforces that).

## Choosing the dependency source

`init_workspace.sh --list-caches [ROOT...]` lists Lake projects on the machine that hold a
Mathlib checkout, with Mathlib revision, toolchain and whether Mathlib's `.olean`s are built.

- **Reuse** (`--reuse PROJECT`): symlinks `PROJECT/.lake/packages/*` and copies its manifest
  and toolchain. Zero download, identical versions, instant. Prefer a project with
  `oleans=yes`. The packages are shared, so in this workspace **never run `lake update`,
  `lake exe cache get`, or anything that rewrites `.lake/packages`** — it would mutate the other
  project's checkout. Changing the Mathlib version means a new fresh workspace.
- **Fresh** (`--fresh --mathlib vX.Y.Z`): pins a Mathlib release tag, runs `lake update` and
  `lake exe cache get` (several GB, into `DIR/.lake` and `~/.cache/mathlib`). Pick the newest
  release tag unless the user names one:
  `git ls-remote --tags https://github.com/leanprover-community/mathlib4 'v4.*'`.

Either way, **Mathlib is never built from source**. If `lake build` starts compiling `Mathlib.*`
modules, stop it: the cache is missing or mismatched. Fix the pin (fresh: `lake exe cache get`;
reuse: choose a project whose `oleans=yes`) rather than waiting hours.

`elan` installs the toolchain named in `lean-toolchain` automatically on first use. If `elan`
itself is missing, ask the user to install it
(`curl https://elan.lean-lang.org/elan-init.sh -sSf | sh`).

## Other dependencies

Add a non-Mathlib package only with the user's approval, as a `[[require]]` in `lakefile.toml`
at a pinned revision compatible with the Mathlib pin, in a fresh workspace (a reused workspace
shares its package set). Record it in the log.

## Build hygiene

- Iterate on one module: `lake build LIB.Module`, or `lake env lean LIB/Module.lean` for a quick
  check. The full gate runs the whole library.
- Import the Mathlib modules a file needs rather than all of `Mathlib` once the file
  stabilises; loading all of Mathlib costs minutes on slow filesystems.
- Explore Mathlib with `grep -rn` under `.lake/packages/mathlib/Mathlib`, `#check`, `exact?`,
  `apply?`, and `#print axioms`.
- With concurrent subagents, each writer gets its own git worktree whose `.lake/packages` is
  symlinked to the same packages, and its own `.lake/build`; never two builds in one folder.

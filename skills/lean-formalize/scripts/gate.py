#!/usr/bin/env python3
"""Per-pass mechanical gate for a lean-formalize workspace.

    python3 gate.py               # per-pass gate: green build, no stray axioms, debt ledger
    python3 gate.py --terminal    # also require zero sorry / sorryAx anywhere
    python3 gate.py --freeze      # record the frozen statements listed in formalization.json
    python3 gate.py --no-build    # skip `lake build` (only after an unchanged green build)

Run from the workspace root. Reads formalization.json:
  lib                 library / root module name
  scopeBoundaryFile   the only file allowed to contain `axiom` (null = none allowed)
  scopeBoundaryAxioms fully-qualified axiom names the user authorised
  frozen              declarations whose statements may not change once approved

Checks, in order:
  1. `lake build LIB` succeeds.
  2. Every module under LIB/ is imported (transitively) by LIB.lean, so nothing escapes the build.
  3. Source scan (comments/strings stripped): no `axiom` outside the scope file, no `admit`,
     no explicit `sorryAx`; every `sorry` is listed as OPEN debt.
  4. Kernel audit of every declaration defined in a LIB module (private and generated helpers
     included): its axioms are within {propext, Classical.choice, Quot.sound} + the authorised
     scope boundaries + sorryAx (sorryAx rejected with --terminal).
  5. Frozen statements: the elaborated type of each frozen declaration, and the bodies of the
     library definitions its type mentions (transitively), are unchanged since --freeze.
  6. source/SHA256SUMS matches, if present.
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path.cwd()
STD_AXIOMS = ["propext", "Classical.choice", "Quot.sound"]


def fail(msg):
    print(f"GATE FAILED: {msg}")
    sys.exit(1)


def code_only(text):
    """Blank out comments (nested) and strings, preserving newlines/offsets."""
    out, i, depth, string = [], 0, 0, False
    while i < len(text):
        if depth:
            if text.startswith("/-", i):
                depth += 1; out.append("  "); i += 2
            elif text.startswith("-/", i):
                depth -= 1; out.append("  "); i += 2
            else:
                out.append("\n" if text[i] == "\n" else " "); i += 1
        elif string:
            if text[i] == "\\":
                out.append("  "); i += 2
            else:
                string = text[i] != '"'
                out.append("\n" if text[i] == "\n" else " "); i += 1
        elif text.startswith("/-", i):
            depth = 1; out.append("  "); i += 2
        elif text.startswith("--", i):
            end = text.find("\n", i); end = len(text) if end == -1 else end
            out.append(" " * (end - i)); i = end
        elif text[i] == '"':
            string = True; out.append(" "); i += 1
        else:
            out.append(text[i]); i += 1
    if depth or string:
        raise SystemExit("unterminated comment or string")
    return "".join(out)


AUDIT = r"""
import {lib}
import Lean.Util.CollectAxioms
open Lean Elab Command Meta

/-- Library-defined constants referenced by `e`. -/
def libConsts (inLib : Name → Bool) (e : Expr) : Array Name :=
  e.getUsedConstants.filter inLib

run_cmd do
  let env ← getEnv
  let mods := env.header.moduleNames
  let inLib : Name → Bool := fun n =>
    match env.getModuleIdxFor? n with
    | some idx => (`{lib}).isPrefixOf mods[idx.toNat]!
    | none => false
  let allowed : List Name := [{allowed}]
  let mut checked := 0
  let mut sorried : Array Json := #[]
  let mut bad : Array Json := #[]
  for (name, _) in env.constants.map₁.toList do
    unless inLib name do continue
    checked := checked + 1
    for ax in (← Lean.collectAxioms name) do
      if ax == ``sorryAx then sorried := sorried.push (toJson name.toString)
      else unless allowed.contains ax do
        bad := bad.push (Json.mkObj [("decl", toJson name.toString), ("axiom", toJson ax.toString)])
  -- Frozen statements: type of each frozen decl + bodies of library defs reachable from it.
  let mut frozen : Array Json := #[]
  for root in ([{frozen}] : List Name) do
    let some ci := env.find? root
      | frozen := frozen.push (Json.mkObj [("name", toJson root.toString), ("missing", toJson true)])
    let pretty ← liftTermElabM do return toString (← ppExpr ci.type)
    let mut seen : NameSet := {{}}
    let mut todo := libConsts inLib ci.type
    let mut parts : Array String := #[s!"{{root}} : {{ci.type.hash}}"]
    while !todo.isEmpty do
      let n := todo.back!
      todo := todo.pop
      if seen.contains n then continue
      seen := seen.insert n
      if let some (.defnInfo d) := env.find? n then
        parts := parts.push s!"{{n}} := {{d.type.hash}} {{d.value.hash}}"
        todo := todo ++ libConsts inLib d.type ++ libConsts inLib d.value
    frozen := frozen.push (Json.mkObj [("name", toJson root.toString),
      ("fingerprint", toJson (String.intercalate "\n" (parts.qsort (· < ·)).toList)),
      ("statement", toJson pretty)])
  let report := Json.mkObj [("checked", toJson checked), ("sorried", toJson sorried),
    ("badAxioms", toJson bad), ("frozen", toJson frozen)]
  IO.FS.writeFile ".lake/gate/audit.json" report.pretty
"""


def lean_name_list(names):
    return ", ".join("`" + n for n in names)


def main():
    args = set(sys.argv[1:])
    unknown = args - {"--terminal", "--freeze", "--no-build"}
    if unknown:
        fail(f"unknown arguments {sorted(unknown)}")
    cfg = json.loads((ROOT / "formalization.json").read_text())
    lib = cfg["lib"]
    scope_file = cfg.get("scopeBoundaryFile")
    scope_axioms = cfg.get("scopeBoundaryAxioms", [])
    frozen_names = cfg.get("frozen", [])

    if "--no-build" not in args:
        print(f"== lake build {lib}")
        if subprocess.run(["lake", "build", lib]).returncode:
            fail("lake build")

    # 2. import coverage
    lib_dir, root_file = ROOT / lib, ROOT / f"{lib}.lean"
    seen, stack = set(), [root_file]
    while stack:
        p = stack.pop()
        if p in seen or not p.exists():
            continue
        seen.add(p)
        for m in re.finditer(rf"^\s*import\s+({lib}(?:\.\w+)+)\s*$", code_only(p.read_text()), re.M):
            stack.append(ROOT / (m[1].replace(".", "/") + ".lean"))
    files = sorted(lib_dir.rglob("*.lean")) + [root_file]
    orphans = [str(f.relative_to(ROOT)) for f in files if f not in seen]
    if orphans:
        fail(f"modules not imported by {lib}.lean (unbuilt, unaudited): {orphans}")

    # 3. source scan
    debt = []
    for f in files:
        code = code_only(f.read_text())
        rel = str(f.relative_to(ROOT))
        for tok in ("admit", "sorryAx"):
            if re.search(rf"\b{tok}\b", code):
                fail(f"forbidden token `{tok}` in {rel}")
        if re.search(r"^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+)?axiom\b", code, re.M) \
                and rel != scope_file:
            fail(f"`axiom` outside the scope-boundary file: {rel}")
        for m in re.finditer(r"\bsorry\b", code):
            debt.append(f"{rel}:{code.count(chr(10), 0, m.start()) + 1}")

    # 4 + 5. kernel audit
    gate_dir = ROOT / ".lake" / "gate"
    gate_dir.mkdir(parents=True, exist_ok=True)
    audit = gate_dir / "Audit.lean"
    audit.write_text(AUDIT.format(lib=lib, allowed=lean_name_list(STD_AXIOMS + scope_axioms),
                                  frozen=lean_name_list(frozen_names)))
    print("== kernel axiom audit")
    if subprocess.run(["lake", "env", "lean", str(audit)]).returncode:
        fail("audit file did not elaborate")
    report = json.loads((gate_dir / "audit.json").read_text())
    if report["badAxioms"]:
        for b in report["badAxioms"]:
            print(f"  UNAUTHORISED AXIOM {b['axiom']} in {b['decl']}")
        fail("unauthorised axioms in the proof cone")

    lock_path = ROOT / "statements.lock.json"
    current = {f["name"]: f for f in report["frozen"]}
    missing = [n for n, f in current.items() if f.get("missing")]
    if missing:
        fail(f"frozen declarations not found: {missing}")
    if "--freeze" in args:
        lock_path.write_text(json.dumps(
            {n: {"statement": f["statement"],
                 "sha256": hashlib.sha256(f["fingerprint"].encode()).hexdigest()}
             for n, f in current.items()}, indent=1, ensure_ascii=False) + "\n")
        print(f"Froze {len(current)} statement(s) into statements.lock.json")
    elif frozen_names:
        if not lock_path.exists():
            fail("frozen statements configured but statements.lock.json missing (run --freeze)")
        lock = json.loads(lock_path.read_text())
        for n, f in current.items():
            if n not in lock:
                fail(f"{n} listed as frozen but never recorded (run --freeze after user approval)")
            if hashlib.sha256(f["fingerprint"].encode()).hexdigest() != lock[n]["sha256"]:
                fail(f"frozen statement changed: {n} (its type, or a library definition it "
                     f"mentions)\n  was: {lock[n]['statement']}\n  now: {f['statement']}")

    # 6. source hashes
    sums = ROOT / "source" / "SHA256SUMS"
    if sums.exists():
        if subprocess.run(["sha256sum", "--quiet", "-c", "SHA256SUMS"], cwd=sums.parent).returncode:
            fail("source/ changed since it was recorded")

    for d in debt:
        print(f"OPEN {d}")
    print(f"Declarations audited: {report['checked']}; open sorry: {len(debt)}; "
          f"declarations depending on sorryAx: {len(report['sorried'])}; "
          f"scope-boundary axioms: {len(scope_axioms)}; frozen statements: {len(frozen_names)}")
    if "--terminal" in args and (debt or report["sorried"]):
        fail("NOT TERMINAL: open sorry remains")
    print("GATE GREEN" + (" (terminal)" if "--terminal" in args else ""))


if __name__ == "__main__":
    main()

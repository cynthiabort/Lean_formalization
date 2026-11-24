#!/usr/bin/env python3
"""Mechanical gate for a lean-informalize output folder.

    python3 closure_check.py OUT_DIR            # per-pass gate
    python3 closure_check.py OUT_DIR --partial  # mid-run: TODO rows allowed, reports coverage
    python3 closure_check.py OUT_DIR --pin      # record hashes of the Lean sources (run once, at start)

OUT_DIR holds informal.json, dependencies.json, ledger.json, GLOSSARY.md, PAPER.md.
This checks closure and bookkeeping. It is not an English-to-Lean proof checker.

informal.json:
  lib          Lean library prefix used in backlinks, e.g. "MyLib"
  leanRoot     path from OUT_DIR to the folder holding LIB.lean (backlink targets)
  surface      "T1" | "T1+T2" | "T1+T2+T3"
  audit        "light" | "standard" | "full"
  roots        main results; the scope is their dependency cone ([] = every declaration)
  extraAxioms  axioms the Lean library is allowed to use besides the standard three

ledger.json rows: {id, tier, reason, status, gap, roundTrip, proofChecks, review}
  status: TODO | drafted | verified | accepted | flagged
"""
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys

STD = {"propext", "Classical.choice", "Quot.sound"}
GAP_MARK = "⚠ Lean proof incomplete"
LIGHT_BANNER = "Audit level: light"


def main():
    out = pathlib.Path(sys.argv[1]).resolve()
    flags = set(sys.argv[2:])
    cfg = json.loads((out / "informal.json").read_text())
    lib, audit, surface = cfg["lib"], cfg["audit"], cfg["surface"]
    lean_root = (out / cfg["leanRoot"]).resolve()
    nodes = json.loads((out / "dependencies.json").read_text())
    by_id = {n["id"]: n for n in nodes}

    if "--pin" in flags:
        files = sorted({n["file"] for n in nodes if n.get("file")})
        pins = {f: hashlib.sha256((lean_root / f).read_bytes()).hexdigest() for f in files}
        (out / "lean-hashes.json").write_text(json.dumps(pins, indent=1) + "\n")
        print(f"Pinned {len(pins)} Lean source files")
        return

    fails, warns = [], []
    check = lambda ok, msg: ok or fails.append(msg)

    # Lean inputs untouched since --pin.
    pins_path = out / "lean-hashes.json"
    check(pins_path.exists(), "lean-hashes.json missing: run --pin before writing")
    if pins_path.exists():
        for f, h in json.loads(pins_path.read_text()).items():
            p = lean_root / f
            check(p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == h,
                  f"Lean source changed since pin: {f}")

    # Scope = cone of the roots.
    roots = cfg.get("roots") or [n["id"] for n in nodes]
    for r in roots:
        check(r in by_id, f"root not in dependencies.json: {r}")
    cone, todo = set(), [r for r in roots if r in by_id]
    while todo:
        x = todo.pop()
        if x in cone:
            continue
        cone.add(x)
        n = by_id[x]
        todo += [d for d in n["typeDependencies"] + n["proofDependencies"] if d in by_id]

    rows = json.loads((out / "ledger.json").read_text())
    ledger = {r["id"]: r for r in rows}
    check(len(ledger) == len(rows), "duplicate ledger ids")
    paper = (out / "PAPER.md").read_text()
    glossary = (out / "GLOSSARY.md").read_text()

    def citations(text):
        text = re.sub(rf"^\[{re.escape(lib)}\.[^\]\n]+\]:.*$", "", text, flags=re.M)
        return {m.replace("\\_", "_") for m in re.findall(rf"\[({re.escape(lib)}\.[\w.'\\·-￿]+?)\]", text)}

    # Backlinks use the user-facing name; private declarations have mangled kernel ids.
    alias = {n.get("userName", n["id"]): n["id"] for n in nodes}
    glossed = {alias.get(c, c) for c in citations(glossary)}
    cited = {alias.get(c, c) for c in citations(paper)}
    surfaced_tiers = {"T1": {"T1"}, "T1+T2": {"T1", "T2"}, "T1+T2+T3": {"T1", "T2", "T3"}}[surface]
    with_proof = {"T1"} if surface == "T1" else {"T1", "T2"}
    reviewed = audit in ("standard", "full")
    allowed_axioms = STD | set(cfg.get("extraAxioms", []))
    pending = 0

    for x in sorted(cone):
        n, r = by_id[x], ledger.get(x)
        if r is None:
            check(False, f"unclassified declaration in scope: {x}")
            continue
        if r.get("status") == "TODO":
            pending += 1
            check("--partial" in flags, f"TODO in scope: {x}")
            continue
        tier = r.get("tier")
        check(tier in ("T1", "T2", "T3"), f"invalid tier for {x}: {tier}")
        check(bool(r.get("reason")), f"tier without a reason: {x}")
        check(r.get("status") != "flagged", f"verifier flag unresolved: {x}")
        gap = n.get("hasSorry") or "sorryAx" in (n.get("axioms") or [])
        if gap:
            check(r.get("gap") is True, f"declaration rests on sorry but ledger gap≠true: {x}")
        for ax in n.get("axioms") or []:
            check(ax in allowed_axioms or ax == "sorryAx", f"{x} uses undeclared axiom {ax}")
        if tier in ("T1", "T2"):
            check(x in glossed, f"{tier} declaration has no glossary entry: {x}")
        if tier in surfaced_tiers:
            check(x in cited, f"surfaced {tier} declaration not cited in PAPER.md: {x}")
            if gap:
                shown = n.get("userName", x)
                check(f"{GAP_MARK}: [{shown}]" in paper.replace("\\_", "_"),
                      f"PAPER.md must flag the gap: '{GAP_MARK}: [{shown}]'")
        if reviewed and tier in ("T1", "T2") and not n.get("generated"):
            check(r.get("status") == "accepted", f"not accepted by the verifier: {x}")
            check(r.get("roundTrip") == "PASS", f"statement round-trip missing: {x}")
            if tier in with_proof:
                check(r.get("proofChecks") == "PASS", f"proof checks missing: {x}")
            rv = r.get("review")
            check(bool(rv) and (out / rv).exists() and (out / rv).read_text().lstrip().startswith("ACCEPT"),
                  f"no ACCEPT review file for {x}")
        elif tier in ("T1", "T2"):
            check(r.get("status") in ("drafted", "verified", "accepted"), f"not drafted: {x}")

    for c in sorted(cited | glossed):
        check(c in by_id, f"backlink to unknown declaration: {c}")
    for c in sorted(cited):
        check(c in glossed or ledger.get(c, {}).get("tier") == "T3",
              f"PAPER.md cites a declaration with no glossary entry: {c}")
    if audit == "light":
        check(LIGHT_BANNER in paper, f"light audit: PAPER.md must state '{LIGHT_BANNER}'")
    if any(n.get("approximate") for n in nodes) and audit == "full":
        check(False, "full audit requires exact dependencies (deps_exact.sh)")

    # Math rendering (KaTeX), when node + katex are available.
    katex = pathlib.Path(__file__).with_name("katex_check.mjs")
    if shutil.which("node"):
        res = subprocess.run(["node", str(katex), str(out / "PAPER.md"), str(out / "GLOSSARY.md")],
                             capture_output=True, text=True, cwd=out)
        if res.returncode == 3:
            (fails if audit == "full" else warns).append(
                "KaTeX not installed: npm install --prefix " + str(out / ".tools") + " katex")
        elif res.returncode:
            fails.append("math does not render:\n" + res.stdout + res.stderr)
    else:
        (fails if audit == "full" else warns).append("node not found: math rendering unchecked")

    surfaced = sum(1 for x in cone if ledger.get(x, {}).get("tier") in surfaced_tiers)
    print(f"Scope: {len(cone)} declarations; surfaced: {surfaced}; pending: {pending}; "
          f"surface={surface}; audit={audit}")
    for w in warns:
        print("WARN", w)
    for f in fails:
        print("FAIL", f)
    if fails:
        sys.exit(1)
    print("CLOSURE GREEN" + (" (partial)" if pending else ""))


if __name__ == "__main__":
    main()

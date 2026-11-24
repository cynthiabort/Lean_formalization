#!/usr/bin/env python3
"""Which sections can be written now, given what the glossary has admitted.

    python3 plan_waves.py OUT_DIR          # human-readable plan
    python3 plan_waves.py OUT_DIR --json   # machine-readable

A section is a Lean module by default, or a group from informal.json → "sections"
({"Section name": ["Lib.ModuleA", "Lib.Dir"], …}; a module joins the group whose
listed prefix matches it longest).

A section is READY when it has pending T1/T2 rows (TODO, drafted-but-flagged, or
unclassified) and every T1/T2 declaration it depends on *in another section* is
admitted: `accepted` (standard/full audit) or at least `drafted` (light audit).
T3 plumbing never blocks: the writer of the section that uses it absorbs it.
Pending rows inside a section are listed in dependency order (write in that order).
"""
import json
import pathlib
import sys


def main():
    out = pathlib.Path(sys.argv[1])
    cfg = json.loads((out / "informal.json").read_text())
    nodes = {n["id"]: n for n in json.loads((out / "dependencies.json").read_text())}
    ledger_path = out / "ledger.json"
    ledger = {r["id"]: r for r in json.loads(ledger_path.read_text())} if ledger_path.exists() else {}
    admitted = {"drafted", "verified", "accepted"} if cfg["audit"] == "light" else {"accepted"}

    groups = cfg.get("sections") or {}
    def section_of(n):
        mod = n.get("module") or ""
        best, best_len = mod, -1
        for name, prefixes in groups.items():
            for p in prefixes:
                if (mod == p or mod.startswith(p + ".")) and len(p) > best_len:
                    best, best_len = name, len(p)
        return best

    roots = cfg.get("roots") or list(nodes)
    cone, todo = set(), [r for r in roots if r in nodes]
    while todo:
        x = todo.pop()
        if x not in cone:
            cone.add(x)
            todo += [d for d in nodes[x]["typeDependencies"] + nodes[x]["proofDependencies"] if d in nodes]

    def deps(x):
        n = nodes[x]
        return [d for d in n["typeDependencies"] + n["proofDependencies"] if d in cone and d != x]

    def tier(x):
        return ledger.get(x, {}).get("tier")

    def is_admitted(x):
        return tier(x) == "T3" or ledger.get(x, {}).get("status") in admitted

    def pending(x):
        r = ledger.get(x)
        return r is None or r.get("tier") in ("T1", "T2", None) and r.get("status") not in admitted

    # Dependency closure through T3 plumbing: a T3 helper's own T1/T2 deps still block.
    def blocking(x, seen=None):
        seen = seen if seen is not None else set()
        for d in deps(x):
            if d in seen:
                continue
            seen.add(d)
            if tier(d) == "T3":
                yield from blocking(d, seen)
            else:
                yield d

    sections = {}
    for x in cone:
        sections.setdefault(section_of(nodes[x]), []).append(x)

    plan = []
    for name, members in sorted(sections.items()):
        todo_rows = [x for x in members if pending(x)]
        if not todo_rows:
            continue
        mine = set(members)
        waiting = sorted({section_of(nodes[d]) for x in todo_rows for d in blocking(x)
                          if d not in mine and not is_admitted(d)})
        # topological order inside the section
        order, done = [], set()
        def visit(x, stack=()):
            if x in done or x in stack:
                return
            for d in deps(x):
                if d in mine:
                    visit(d, stack + (x,))
            done.add(x)
            if x in todo_rows:
                order.append(x)
        for x in sorted(todo_rows):
            visit(x)
        plan.append({"section": name, "ready": not waiting, "waitingOn": waiting,
                     "pending": order,
                     "absorbedT3": sorted(x for x in members if tier(x) == "T3"
                                          and ledger[x].get("status") == "TODO")})

    if "--json" in sys.argv:
        print(json.dumps(plan, indent=1))
        return
    ready = [p for p in plan if p["ready"]]
    print(f"{len(ready)} ready section(s), {len(plan) - len(ready)} blocked, "
          f"{sum(len(p['pending']) for p in plan)} pending T1/T2 declaration(s)")
    for p in plan:
        tag = "READY  " if p["ready"] else "BLOCKED"
        extra = "" if p["ready"] else f"  (waits on: {', '.join(p['waitingOn'])})"
        print(f"{tag} {p['section']}: {len(p['pending'])} pending{extra}")
        if p["ready"]:
            for x in p["pending"]:
                print(f"    {x}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Approximate dependency dump by reading Lean source only (audit level `light`).

    python3 deps_source.py SRC_ROOT LIB OUT.json

No Lean toolchain, no build. SRC_ROOT is the directory containing LIB.lean and LIB/.
Emits the same schema as deps_exact.sh with `"approximate": true` per node and
`axioms: null` (unknown). Dependencies are names in a declaration's text that
resolve to another library declaration (full name, or suffix under the open
namespaces). Misses dependencies introduced by simp sets, instances, notation and
`open ... in`; may add spurious ones from shadowed short names. Good enough for
traversal order, never for a soundness claim. `hasSorry` flags a literal `sorry`.
"""
import json
import pathlib
import re
import sys

DECL = re.compile(
    r"^(?:@\[[^\]]*\]\s*)*(?P<mods>(?:(?:private|protected|noncomputable|partial|unsafe|nonrec)\s+)*)"
    r"(?P<kind>theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b\s*"
    r"(?P<name>[^\s:({\[]*)", re.M)
SCOPE = re.compile(r"^(namespace|section|end)\b\s*([\w.]*)", re.M)
IDENT = re.compile(r"[A-Za-z_Ͱ-Ͽᴀ-ᶿ][\w.'Ͱ-Ͽ₀-ₜ]*")


def strip(text):
    text = re.sub(r"/-.*?-/", lambda m: re.sub(r"[^\n]", " ", m.group()), text, flags=re.S)
    text = re.sub(r"--[^\n]*", "", text)
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', text)


def main():
    root, lib, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
    files = sorted((root / lib).rglob("*.lean")) + [root / f"{lib}.lean"]
    decls = []
    for f in files:
        raw = f.read_text()
        code = strip(raw)
        events = sorted([(m.start(), "scope", m) for m in SCOPE.finditer(code)] +
                        [(m.start(), "decl", m) for m in DECL.finditer(code)], key=lambda e: e[0])
        stack, pending = [], []
        for pos, typ, m in events:
            if typ == "scope":
                kw, nm = m.group(1), m.group(2)
                if kw == "end":
                    if stack:
                        stack.pop()
                else:
                    stack.append((kw, nm))
                continue
            ns = ".".join(n for k, n in stack if k == "namespace" and n)
            name = m.group("name") or f"_anon_{m.group('kind')}_{pos}"
            full = name[1:] if name.startswith("_root_.") else (f"{ns}.{name}" if ns else name)
            pending.append(dict(id=full, ns=ns, kind=m.group("kind"),
                                private="private" in m.group("mods"),
                                module=str(f.relative_to(root).with_suffix("")).replace("/", "."),
                                file=str(f.relative_to(root)),
                                line=code.count("\n", 0, pos) + 1, start=pos))
        for i, d in enumerate(pending):
            end = pending[i + 1]["start"] if i + 1 < len(pending) else len(code)
            body = code[d["start"]:end]
            body = re.split(r"^(?:namespace|section|end|open|variable|set_option|#)\b", body, flags=re.M)[0]
            cut = re.search(r":=|\bwhere\b|^\s*\|", body, re.M)
            sig, val = (body[:cut.start()], body[cut.start():]) if cut else (body, "")
            d["sig"], d["val"] = sig, val
            d["hasSorry"] = bool(re.search(r"\bsorry\b", body))
        decls += pending

    by_full = {d["id"]: d for d in decls}

    def resolve(tok, ns):
        parts = ns.split(".") if ns else []
        for k in range(len(parts), -1, -1):
            cand = ".".join(parts[:k] + [tok])
            if cand in by_full:
                return cand
        return None

    nodes = []
    for d in decls:
        def deps(text):
            found = []
            for tok in set(IDENT.findall(text)):
                # `foo.bar` may be a name or a projection/field access on `foo`
                r = resolve(tok, d["ns"]) or ("." in tok and resolve(tok.rsplit(".", 1)[0], d["ns"]))
                if r and r != d["id"] and r not in found:
                    found.append(r)
            return sorted(found)
        nodes.append(dict(id=d["id"], userName=d["id"], module=d["module"], kind=d["kind"],
                          private=d["private"], generated=False, file=d["file"], line=d["line"],
                          typeDependencies=deps(d["sig"]), proofDependencies=deps(d["val"]),
                          axioms=None, hasSorry=d["hasSorry"], approximate=True))
    out.write_text(json.dumps(nodes, indent=1, ensure_ascii=False) + "\n")
    print(f"Wrote {out} ({len(nodes)} declarations, approximate, "
          f"{sum(n['hasSorry'] for n in nodes)} with literal sorry)")


if __name__ == "__main__":
    main()

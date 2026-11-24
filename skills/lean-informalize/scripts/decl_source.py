#!/usr/bin/env python3
"""Print declarations' Lean source with comments and docstrings removed (reviewer input).

    python3 decl_source.py OUT_DIR Lib.decl [Lib.decl ...]

Uses OUT_DIR/dependencies.json (file, line) and informal.json (leanRoot). A declaration's
text runs from its line to the next handwritten declaration in the same file.
"""
import json
import pathlib
import re
import sys


def strip_comments(text):
    out, i, depth = [], 0, 0
    while i < len(text):
        if text.startswith("/-", i):
            depth += 1; i += 2
        elif depth and text.startswith("-/", i):
            depth -= 1; i += 2
        elif depth:
            out.append("\n" if text[i] == "\n" else ""); i += 1
        elif text.startswith("--", i):
            j = text.find("\n", i); i = len(text) if j == -1 else j
        elif text[i] == '"':
            j = i + 1
            while j < len(text) and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1]); i = j + 1
        else:
            out.append(text[i]); i += 1
    return "".join(out)


def main():
    out = pathlib.Path(sys.argv[1])
    cfg = json.loads((out / "informal.json").read_text())
    root = (out / cfg["leanRoot"]).resolve()
    nodes = json.loads((out / "dependencies.json").read_text())
    by_name = {}
    for n in nodes:
        by_name[n["id"]] = n
        by_name.setdefault(n.get("userName", n["id"]), n)
    starts = {}
    for n in nodes:
        if n.get("file") and n.get("line") and not n.get("generated"):
            starts.setdefault(n["file"], set()).add(n["line"])
    for name in sys.argv[2:]:
        n = by_name.get(name)
        if not n or not n.get("file"):
            print(f"-- {name}: not found\n"); continue
        lines = (root / n["file"]).read_text().splitlines(keepends=True)
        later = sorted(l for l in starts[n["file"]] if l > n["line"])
        end = later[0] - 1 if later else len(lines)
        text = strip_comments("".join(lines[n["line"] - 1:end]))
        text = re.sub(r"\n\s*\n+", "\n", text).strip()
        text = re.sub(r"(\n(end|namespace|section|open|variable)\b[^\n]*)+$", "", text)
        print(f"-- {n.get('userName', name)}  ({n['file']}:{n['line']})\n{text}\n")


if __name__ == "__main__":
    main()

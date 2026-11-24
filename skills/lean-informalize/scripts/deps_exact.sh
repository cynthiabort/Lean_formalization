#!/usr/bin/env bash
# Exact dependency dump from the elaborated environment (audit levels `standard`/`full`).
#
#   deps_exact.sh PROJECT LIB OUT.json [--allow-build]
#
# PROJECT is the Lake project root that builds LIB. Reads the existing .olean
# files; it never modifies the Lean sources. If LIB is not already built and
# --allow-build is absent, it stops with exit code 3 so the caller can ask the
# user (building can be expensive; Mathlib itself is never rebuilt by this).
#
# Output: one JSON object per declaration defined in a LIB module (private and
# compiler-generated helpers included):
#   id, userName, module, kind, private, generated, file, line,
#   typeDependencies, proofDependencies (library-local only), axioms
set -euo pipefail
[[ $# -ge 3 ]] || { sed -n '2,15p' "$0"; exit 2; }
project=$(cd "$1" && pwd); lib=$2; out=$(realpath -m "$3"); allow=${4:-}
cd "$project"
if ! lake build "$lib" --no-build >/dev/null 2>&1; then
  if [[ $allow != --allow-build ]]; then
    echo "deps_exact: $lib is not built (or stale). Re-run with --allow-build after the user agrees." >&2
    exit 3
  fi
  lake build "$lib"
fi
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/Deps.lean" <<EOF
import $lib
import Lean.Util.CollectAxioms
open Lean Elab Command

run_cmd do
  let env ← getEnv
  let mods := env.header.moduleNames
  let modOf : Name → Option Name := fun n =>
    (env.getModuleIdxFor? n).map fun idx => mods[idx.toNat]!
  let inLib : Name → Bool := fun n => match modOf n with
    | some m => (\`$lib).isPrefixOf m
    | none => false
  let mut nodes : Array Json := #[]
  for (name, ci) in env.constants.map₁.toList do
    unless inLib name do continue
    let kind := match ci with
      | .thmInfo _ => "theorem" | .defnInfo _ => "def" | .axiomInfo _ => "axiom"
      | .opaqueInfo _ => "opaque" | .inductInfo _ => "inductive" | .ctorInfo _ => "constructor"
      | .recInfo _ => "recursor" | .quotInfo _ => "quot"
    let typeDeps := ci.type.getUsedConstants.filter inLib
    let proofDeps := ((ci.value? (allowOpaque := true)).map (·.getUsedConstants)).getD #[] |>.filter inLib
    let ranges ← findDeclarationRanges? name
    let (file, line) := match modOf name, ranges with
      | some m, some r => (m.toString.replace "." "/" ++ ".lean", r.range.pos.line)
      | some m, none => (m.toString.replace "." "/" ++ ".lean", 0)
      | none, _ => ("", 0)
    let axioms ← Lean.collectAxioms name
    nodes := nodes.push <| Json.mkObj [
      ("id", toJson name.toString),
      ("userName", toJson (privateToUserName name).toString),
      ("module", toJson ((modOf name).map Name.toString)),
      ("kind", toJson kind),
      ("private", toJson (isPrivateName name)),
      ("generated", toJson ((privateToUserName name).isInternalDetail || ranges.isNone)),
      ("file", toJson file), ("line", toJson line),
      ("typeDependencies", toJson (typeDeps.map Name.toString)),
      ("proofDependencies", toJson (proofDeps.map Name.toString)),
      ("axioms", toJson (axioms.map Name.toString))]
  IO.FS.writeFile "$out" (toJson nodes).pretty
EOF
lake env lean "$tmp/Deps.lean"
echo "Wrote $out ($(python3 -c 'import json,sys;print(len(json.load(open(sys.argv[1]))))' "$out") declarations)"

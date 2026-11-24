#!/usr/bin/env bash
# Create a self-contained Lean + Mathlib formalization workspace.
#
#   init_workspace.sh --list-caches [ROOT...]
#   init_workspace.sh --dir DIR --lib LIB --reuse PROJECT
#   init_workspace.sh --dir DIR --lib LIB --fresh --mathlib vX.Y.Z
#
# --reuse PROJECT  symlink PROJECT/.lake/packages/* (an existing, already built
#                  Mathlib checkout) and copy its manifest + toolchain, so the
#                  new workspace pins exactly the same versions. No download.
# --fresh          resolve Mathlib at the given tag and download the prebuilt
#                  cache (`lake exe cache get`, several GB). Never builds Mathlib.
#
# Everything the run produces lives under DIR. Nothing outside DIR is written,
# except Lake's normal ~/.elan toolchain install and ~/.cache/mathlib downloads.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
skill=$(cd "$here/.." && pwd)

die() { echo "init_workspace: $*" >&2; exit 1; }

list_caches() {
  local roots=("$@"); [[ ${#roots[@]} -gt 0 ]] || roots=("$HOME")
  for root in "${roots[@]}"; do
    find "$root" -maxdepth 6 \( -name node_modules -o -name .git \) -prune -o \
      -type d -path '*/.lake/packages' -print 2>/dev/null
  done | while read -r pk; do
    proj=$(dirname "$(dirname "$pk")")
    [[ -e "$pk/mathlib" && -f "$proj/lake-manifest.json" ]] || continue
    case "$proj" in */.lake/packages/*) continue;; esac
    rev=$(python3 -c 'import json,sys;m=json.load(open(sys.argv[1]));print(next((p.get("inputRev") or p.get("rev","")[:12] for p in m["packages"] if p["name"]=="mathlib"),"?"))' "$proj/lake-manifest.json")
    tc=$(cat "$proj/lean-toolchain" 2>/dev/null || echo '?')
    built=no; [[ -f "$pk/mathlib/.lake/build/lib/lean/Mathlib.olean" ]] && built=yes
    printf '%s\tmathlib=%s\ttoolchain=%s\toleans=%s\n' "$proj" "$rev" "$tc" "$built"
  done | sort -u
}

dir= lib= mode= reuse= rev=
while [[ $# -gt 0 ]]; do
  case "$1" in
    --list-caches) shift; list_caches "$@"; exit 0;;
    --dir) dir=$2; shift 2;;
    --lib) lib=$2; shift 2;;
    --reuse) mode=reuse; reuse=$2; shift 2;;
    --fresh) mode=fresh; shift;;
    --mathlib) rev=$2; shift 2;;
    -h|--help) sed -n '2,17p' "$0"; exit 0;;
    *) die "unknown argument $1";;
  esac
done
[[ -n $dir && -n $lib && -n $mode ]] || die "need --dir, --lib and --reuse PROJECT or --fresh"
[[ $lib =~ ^[A-Z][A-Za-z0-9]*$ ]] || die "--lib must be an UpperCamelCase Lean module name"
if [[ -e $dir && -n $(ls -A "$dir" 2>/dev/null | grep -vx source || true) ]]; then
  die "$dir exists and is not empty (only a source/ folder may pre-exist)"
fi
mkdir -p "$dir"
dir=$(cd "$dir" && pwd)
pkg=$(echo "$lib" | tr '[:upper:]' '[:lower:]')

if [[ $mode == reuse ]]; then
  reuse=$(cd "$reuse" && pwd)
  [[ -d $reuse/.lake/packages/mathlib && -f $reuse/lake-manifest.json ]] \
    || die "$reuse has no .lake/packages/mathlib or lake-manifest.json"
  rev=$(python3 -c 'import json,sys;m=json.load(open(sys.argv[1]));print(next(p.get("inputRev") or p["rev"] for p in m["packages"] if p["name"]=="mathlib"))' "$reuse/lake-manifest.json")
  cp "$reuse/lean-toolchain" "$dir/lean-toolchain"
  # Same package set and revisions; only the root package name changes.
  python3 - "$reuse/lake-manifest.json" "$dir/lake-manifest.json" "$pkg" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
m["name"] = sys.argv[3]
m["packagesDir"] = ".lake/packages"
json.dump(m, open(sys.argv[2], "w"), indent=1)
open(sys.argv[2], "a").write("\n")
PY
  mkdir -p "$dir/.lake/packages"
  for p in "$reuse"/.lake/packages/*; do
    ln -s "$(realpath "$p")" "$dir/.lake/packages/$(basename "$p")"
  done
else
  [[ -n $rev ]] || die "--fresh needs --mathlib TAG (e.g. v4.30.0)"
  curl -fsSL "https://raw.githubusercontent.com/leanprover-community/mathlib4/$rev/lean-toolchain" \
    -o "$dir/lean-toolchain" || die "cannot fetch lean-toolchain for mathlib $rev"
fi

cat > "$dir/lakefile.toml" <<EOF
name = "$pkg"
version = "0.1.0"
defaultTargets = ["$lib"]

[leanOptions]
pp.unicode.fun = true
relaxedAutoImplicit = false
autoImplicit = false

[[require]]
name = "mathlib"
scope = "leanprover-community"
rev = "$rev"

[[lean_lib]]
name = "$lib"
EOF

mkdir -p "$dir/$lib" "$dir/source"
[[ -f $dir/$lib/Basic.lean ]] || cat > "$dir/$lib/Basic.lean" <<EOF
import Mathlib

/-!
# Shared vocabulary for $lib

Objects the source document uses, grounded in Mathlib. Anything not yet
groundable is a \`def … := sorry\` with a docstring, never an \`axiom\`.
-/

namespace $lib

end $lib
EOF
[[ -f $dir/$lib.lean ]] || printf 'import %s.Basic\n' "$lib" > "$dir/$lib.lean"
cat > "$dir/.gitignore" <<'EOF'
/.lake/
*.olean
*.ilean
EOF
cat > "$dir/formalization.json" <<EOF
{
  "lib": "$lib",
  "scopeBoundaryFile": null,
  "scopeBoundaryAxioms": [],
  "frozen": [],
  "agents": 1
}
EOF
cp "$skill/scripts/gate.py" "$dir/gate.py"
sed "s/{{LIB}}/$lib/g" "$skill/templates/FORMALIZATION_LOG.md" > "$dir/FORMALIZATION_LOG.md"

cd "$dir"
if [[ $mode == fresh ]]; then
  lake update   # clones the pinned packages under .lake/packages
  lake exe cache get
fi
lake build "$lib.Basic"
echo "Workspace ready: $dir (mathlib $rev, $(cat lean-toolchain))"

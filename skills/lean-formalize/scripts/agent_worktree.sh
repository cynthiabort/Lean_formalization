#!/usr/bin/env bash
# Isolated git worktrees for parallel proving agents.
#
#   agent_worktree.sh create  WORKSPACE NAME            # prints the agent's workspace path
#   agent_worktree.sh merge   WORKSPACE NAME "summary"  # commit agent's work, merge, clean up
#   agent_worktree.sh discard WORKSPACE NAME            # drop the agent's work
#
# WORKSPACE is the lean-formalize working folder (the repo root or a folder inside it).
# Worktrees live under WORKSPACE/.lake/agents/NAME (gitignored), on branch agent/NAME,
# branched from the current HEAD — commit the supervisor's work before `create`.
# Each worktree symlinks the shared .lake/packages (Mathlib is never rebuilt) and starts
# from a copy of the library's own .lake/build, so its first build is incremental.
set -euo pipefail
die() { echo "agent_worktree: $*" >&2; exit 1; }
[[ $# -ge 3 ]] || { sed -n '2,13p' "$0"; exit 2; }
cmd=$1; ws=$(cd "$2" && pwd); name=$3; msg=${4:-"agent $name"}
[[ $name =~ ^[A-Za-z0-9_-]+$ ]] || die "NAME must be [A-Za-z0-9_-]+"
top=$(git -C "$ws" rev-parse --show-toplevel 2>/dev/null) || die "$ws is not in a git repository"
rel=$(realpath --relative-to="$top" "$ws")
wt=$ws/.lake/agents/$name
wws=$wt/$rel; [[ $rel == . ]] && wws=$wt
branch=agent/$name

case $cmd in
  create)
    [[ -z $(git -C "$ws" status --porcelain --untracked-files=no -- .) ]] \
      || die "uncommitted changes in $ws: commit them first so the agent starts from them"
    [[ ! -e $wt ]] || die "$wt already exists"
    mkdir -p "$ws/.lake/agents"
    git -C "$top" worktree add -q -b "$branch" "$wt" HEAD
    mkdir -p "$wws/.lake/packages"
    for p in "$ws"/.lake/packages/*; do ln -s "$(realpath "$p")" "$wws/.lake/packages/$(basename "$p")"; done
    [[ -d $ws/.lake/build ]] && cp -a --reflink=auto "$ws/.lake/build" "$wws/.lake/build"
    echo "$wws"
    ;;
  merge)
    [[ -d $wt ]] || die "no worktree $wt"
    git -C "$wws" add -A -- .
    if ! git -C "$wws" diff --cached --quiet; then
      git -C "$wws" commit -q -m "$msg"
    fi
    if ! git -C "$ws" merge -q --no-ff "$branch" -m "Merge $branch: $msg"; then
      git -C "$ws" merge --abort || true
      die "merge conflict with $branch: worktree kept at $wt for inspection"
    fi
    git -C "$top" worktree remove --force "$wt"
    git -C "$top" branch -q -D "$branch"
    echo "merged $branch; now run: python3 gate.py"
    ;;
  discard)
    git -C "$top" worktree remove --force "$wt" 2>/dev/null || rm -rf "$wt"
    git -C "$top" worktree prune
    git -C "$top" branch -q -D "$branch" 2>/dev/null || true
    echo "discarded $branch"
    ;;
  *) die "unknown command $cmd";;
esac

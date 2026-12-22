#!/bin/bash
# Usage: evals/setup_case.sh CASE_ID DEST
# Builds a throwaway git repo: the demo code on main, and the case's change on a branch.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
[ -e "$2" ] && { echo "$2 already exists"; exit 1; }
mkdir -p "$2"
cp -R "$here/../demo-repo/." "$2"
cd "$2"
git init -q -b main
git config user.name demo
git config user.email demo@example.com
git add -A && git commit -qm "Client report tool"
git checkout -qb change
git apply "$here/cases/$1.patch"
git add -A && git commit -qF "$here/cases/$1.msg"

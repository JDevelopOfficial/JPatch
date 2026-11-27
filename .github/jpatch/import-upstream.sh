#!/usr/bin/env bash
set -euo pipefail
upstream="$1"
previous="$(cat .github/jpatch/upstream-revision)"
[[ "$previous" =~ ^[0-9a-f]{40}$ && "$upstream" =~ ^[0-9a-f]{40}$ ]]
git merge-base --is-ancestor "$previous" "$upstream"
git diff --quiet "$previous" "$upstream" -- .github/workflows
git diff --binary "$previous" "$upstream" | git apply --3way --index
printf '%s\n' "$upstream" > .github/jpatch/upstream-revision
git add -- .github/jpatch/upstream-revision
git -c user.name='JPatch CI' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
    commit -m "Import upstream Morphe Patches changes" -m "Upstream range: $previous..$upstream"

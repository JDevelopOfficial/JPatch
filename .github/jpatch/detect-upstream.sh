#!/usr/bin/env bash
set -euo pipefail

git fetch --no-tags \
    https://github.com/MorpheApp/morphe-patches.git \
    '+refs/tags/v*:refs/upstream/tags/v*'

latest="$(git for-each-ref \
    --format='%(refname:strip=3)' \
    refs/upstream/tags |
    grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' |
    sort -V |
    tail -n 1)"

[[ -n "$latest" ]]

previous="$(cat .github/jpatch/upstream-revision)"
target="$(git rev-parse "refs/upstream/tags/$latest^{commit}")"

echo "Latest stable upstream: $latest"
echo "Upstream commit: $target"

if git merge-base --is-ancestor "$target" "$previous"; then
    echo "Already up to date"
elif git merge-base --is-ancestor "$previous" "$target"; then
    echo "New stable update available"
else
    echo "Upstream history diverged; manual review required"
    exit 1
fi

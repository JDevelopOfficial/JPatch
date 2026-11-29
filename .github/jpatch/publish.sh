#!/usr/bin/env bash
# Only invoked by the gated, trusted main-branch job. Never builds/imports here.
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == JDevelopOfficial/JPatch && "$GITHUB_REF" == refs/heads/main ]]
[[ "$VERSION" =~ ^[0-9]+[.][0-9]+[.][0-9]+$ && "$CANDIDATE" =~ ^[0-9a-f]{40}$ ]]
cd validated
sha256sum --check release/SHA256SUMS
cd ..
git bundle verify validated/candidate.bundle
git fetch --no-tags validated/candidate.bundle HEAD
test "$(git rev-parse FETCH_HEAD)" = "$CANDIDATE"
git merge-base --is-ancestor "$GITHUB_SHA" "$CANDIDATE"
test "$(git show "$CANDIDATE:.github/jpatch/version")" = "$VERSION"
tag="v$VERSION"
remote_main="$(gh api "repos/$GITHUB_REPOSITORY/git/ref/heads/main" --jq .object.sha)"
[[ "$remote_main" == "$GITHUB_SHA" || "$remote_main" == "$CANDIDATE" ]]
# Existing public releases are immutable to this script. A failed draft can be
# resumed, but only when its tag still identifies this exact tested commit.
tag_sha="$(git ls-remote origin "refs/tags/$tag" | cut -f1)"
draft=''
if [[ -n "$tag_sha" ]]; then
  test "$tag_sha" = "$CANDIDATE"
  # A prior attempt may have pushed both refs before creating the draft.
  draft="$(gh api --paginate "repos/$GITHUB_REPOSITORY/releases?per_page=100" |
    jq -r --arg tag "$tag" '.[] | select(.tag_name == $tag) | .draft')"
  if [[ "$draft" == false ]]; then
    echo 'This candidate is already published'; exit 0
  fi
fi
git switch --detach "$CANDIDATE"
python3 .github/jpatch/check_branding.py --history
python3 .github/jpatch/audit_publication.py --history
git config user.name 'JPatch CI'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
git tag -f "$tag" "$CANDIDATE"
# Use a temporary auth header, never a credential-bearing remote URL.
auth="$(printf 'x-access-token:%s' "$GH_TOKEN" | base64 -w0)"
echo "::add-mask::$auth"
git -c "http.https://github.com/.extraheader=AUTHORIZATION: basic $auth" push --atomic \
  "--force-with-lease=refs/heads/main:$remote_main" origin "$CANDIDATE:refs/heads/main" "refs/tags/$tag"
if [[ "$draft" != true ]]; then
  gh release create "$tag" --verify-tag --draft --title "JPatch $VERSION" --notes-file validated/release/CHANGELOG.md
fi
gh release upload "$tag" validated/release/* --clobber
gh release edit "$tag" --draft=false --latest

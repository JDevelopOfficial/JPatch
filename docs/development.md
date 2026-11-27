# JPatch development and releases

Use `main` for production and one `feature/<name>` branch per feature.
Speed & Pitch development takes place on `feature/speed-pitch`.

## Upstream sync

The daily JPatch workflow fetches the official upstream branch and applies
changes since `.github/jpatch/upstream-revision` with a three-way patch.
It imports source changes without importing upstream Git history. Conflicts,
workflow changes, retired artwork, test failures and a moved destination branch
stop the automatic update. A scheduled run cannot publish a release.

## First publication

The private development repository retains its original history, including prior
upstream artwork. Publish from a clean JPatch repository with new root commits
and keep the private history and refs locally. Preserve `LICENSE` and `NOTICE`
with the complete corresponding source and any distributed MPP. The JPatch artwork
replaces the upstream mark. The two upstream-only custom Rive glow presets
were retired, while the stock glow and JPatch splash remain available.

1. Set the public repository's default branch to `main`.
2. Run **JPatch** on `main` with publishing unchecked. If the upstream package
   registry needs authentication, trusted builds can use a registry read token
   in `UPSTREAM_PACKAGES_TOKEN` and a username in `UPSTREAM_PACKAGES_USER`.
3. After review, set `JPATCH_PUBLICATION_APPROVED=true`. Enable automatic
   upstream writes independently with `JPATCH_SYNC=true`.
4. To publish a validated build, set `JPATCH_PUBLISH=true` and manually dispatch
   with the release version and publishing checked.

The workflow generates Manager metadata from the actual release bundle.
Use `https://github.com/OWNER/REPO/releases/latest/download/patches-bundle.json`
as the remote source after release. Keep APKs, credentials, private build
settings and personal logs outside the public repository and its releases.

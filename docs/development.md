# JPatch development and releases

See [permanent branding](branding/README.md) for the asset inventory, regeneration,
previews and upstream-import protection.

Use main for production and a feature branch for development. The daily job checks numeric stable Morphe tags under refs/upstream/tags. An unchanged baseline skips the build. A new release advances the JPatch patch version once, starting at 3.0.4. The import uses a disposable worktree, preserves local automation and stops on merge conflicts or changed upstream licensing files.

CI runs the automation scenarios, Gradle tests, checks, patch list generation, Android compilation, branding and DEX validation. Release assets include the MPP, Manager metadata, patch list, scoped changelog, checksums, LICENSE and NOTICE. Managers can use https://github.com/JDevelopOfficial/JPatch/releases/latest/download/patches-bundle.json after first publication.

## GitHub configuration

Keep JPATCH_PUBLICATION_APPROVED, JPATCH_SYNC and JPATCH_PUBLISH unset or false during development. The automatic write job requires all three to equal true on main. Configure the public repository with a reviewed main snapshot, GitHub Actions enabled, access to the pinned official actions and a jpatch-release environment restricted to main. Branch and tag rules must permit the release job's atomic main and version tag update. Validation uses contents and packages read access. Only the release job requests contents write access.

If the upstream package registry does not grant the default token access, configure UPSTREAM_PACKAGES_TOKEN with package read access and UPSTREAM_PACKAGES_USER with the matching username. Pull requests receive only the repository token and need package access through that identity. Preserve the private development repository, backups and isolated upstream refs locally. Review artwork, archives, notices and candidate history before authorizing the first public snapshot. The automated scan covers known retired artwork, private path patterns and recognizable current-tree credential formats.

## Hosted build settings

1. Set the default branch to `main` once its reviewed source is present. Under **Settings → Actions → General**, enable Actions and allow the four pinned GitHub actions in `.github/workflows/jpatch.yml` (checkout, setup-java, upload-artifact and download-artifact). Use the read-only default workflow permissions. Leave permission to create and approve pull requests off.
2. Under **Secrets and variables → Actions → Variables**, set `JPATCH_SYNC=false`, `JPATCH_PUBLISH=false` and `JPATCH_PUBLICATION_APPROVED=false`, or omit all three. Validation needs only `contents: read` and `packages: read`. The workflow requests `contents: write` only for the gated release job. No release PAT is required.
3. Test package downloads from `https://maven.pkg.github.com/MorpheApp/registry` with the workflow token. If a separate credential is needed on trusted runs, add repository secret `UPSTREAM_PACKAGES_TOKEN` containing a classic PAT with `read:packages` from an account with package read access. Set repository variable `UPSTREAM_PACKAGES_USER` to its owner's GitHub login. PR builds still require the repository token to have package read access. [GitHub Gradle registry authentication](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-gradle-registry)
4. Run **Actions → JPatch → Run workflow** on `main` with both `update` and `retry_release` unchecked. This exercises the full hosted build even when the upstream baseline is current. Hosted validation needs no environment or ruleset exception.
5. For future publication, use **Settings → Environments → jpatch-release → Selected branches and tags** and add the branch `main`. The writer must be allowed a direct fast-forward of `main` and creation of a new lightweight tag matching `v*.*.*`. Block deletion and force pushes on main, and block updates and deletions of existing release tags. PR-only, signed-commit or required-check rules on the newly created import commit can block this direct writer. If existing policy requires them, keep publication disabled until an authorized writer or a PR-based release flow is configured. [GitHub ruleset behavior](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)

## Retry a failed update

After a conflict, reproduce the upstream range in a disposable checkout and review overlapping edits before advancing the baseline. A failed validation leaves remote refs unchanged. Rerun the failed release job using its retained artifacts. If these expire after main and the tag have advanced, dispatch on the same main commit with update unchecked and retry_release checked to rebuild and validate. The writer checks the current main and version tag before resuming a draft. A published tag cannot be replaced by this workflow.

Run the local scenarios with python -m unittest discover -s .github/jpatch/tests -v. Run detect-upstream.sh --no-fetch for an offline check of the isolated refs.

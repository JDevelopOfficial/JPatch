"""Stable upstream detection and transactional, source-only JPatch imports."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from upstream_merge import merge_sources, git_failure

UPSTREAM = "https://github.com/MorpheApp/morphe-patches.git"
STATE = Path(".github/jpatch")
SEMVER = r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
# Fork-owned files stay local. Source/build changes elsewhere must merge cleanly.
EXCLUDES = [".github", "gradle.properties", "README.md", "JPATCH-CHANGELOG.md",
            "docs/development.md", "docs/automation-audit.md", "patches-list.json",
            "patches-bundle.json", "docs/branding",
            # Dependencies of upstream's excluded GitHub automation, removed in JPatch.
            "package.json", "package-lock.json"]


def branding_paths():
    """Protect only fork-owned artwork, leaving upstream code available to merge."""
    manifest = Path("docs/branding/manifest.json")
    return list(json.loads(manifest.read_text(encoding="utf-8"))) if manifest.exists() else []


def git(*args, cwd=None, data=None):
    try:
        return subprocess.run(["git", *args], cwd=cwd, input=data, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, check=True).stdout
    except subprocess.CalledProcessError as error:
        raise ValueError(git_failure(args, error)) from None


def phase(name):
    print('Import phase: ' + name, flush=True)


def value(*args, cwd=None):
    return git(*args, cwd=cwd).decode().strip()


def output(**fields):
    for key, item in fields.items():
        print(f"{key}={item}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.writelines(f"{key}={item}\n" for key, item in fields.items())


def detect(fetch=True):
    if fetch:
        git("fetch", "--no-tags", "--prune", UPSTREAM,
            "+refs/tags/v*:refs/upstream/tags/v*")
    tags = value("for-each-ref", "--format=%(refname:strip=3)", "refs/upstream/tags").splitlines()
    stable = [tag for tag in tags if re.fullmatch("v" + SEMVER, tag)]
    if not stable:
        raise ValueError("No stable upstream tags found")
    tag = max(stable, key=lambda t: tuple(map(int, t[1:].split("."))))
    target = value("rev-parse", f"refs/upstream/tags/{tag}^{{commit}}")
    previous = (STATE / "upstream-revision").read_text().strip()
    if not re.fullmatch(r"[0-9a-f]{40}", previous):
        raise ValueError("Invalid upstream baseline")
    def ancestor(a, b):
        return subprocess.run(["git", "merge-base", "--is-ancestor", a, b]).returncode == 0
    if ancestor(target, previous):
        available = "false"
    elif ancestor(previous, target):
        available = "true"
    else:
        raise ValueError("Upstream history diverged; manual review required")
    output(available=available, upstream=target, upstream_tag=tag)
    return tag, target, available


def import_release(target, tag):
    phase('check clean checkout, target tag and ancestry')
    if value("status", "--porcelain"):
        raise ValueError("Import requires a clean checkout, including untracked files")
    if not re.fullmatch(r"[0-9a-f]{40}", target) or not re.fullmatch("v" + SEMVER, tag):
        raise ValueError("Expected a full commit and stable vMAJOR.MINOR.PATCH tag")
    if value("rev-parse", f"refs/upstream/tags/{tag}^{{commit}}") != target:
        raise ValueError("Target does not match the fetched stable tag")
    previous = (STATE / "upstream-revision").read_text().strip()
    git("merge-base", "--is-ancestor", previous, target)
    if previous == target:
        return
    phase('check licensing and attribution')
    if git("diff", previous, target, "--", "LICENSE", "NOTICE", "archive"):
        raise ValueError("Upstream licensing/attribution changed; manual review required")
    current = (STATE / "version").read_text().strip()
    if not re.fullmatch(SEMVER, current):
        raise ValueError("Invalid JPatch version")
    major, minor, patch = map(int, current.split("."))
    version = f"{major}.{minor}.{patch + 1}"
    if value("tag", "--list", "v" + version):
        raise ValueError("JPatch version already tagged; review release state")
    base = value("rev-parse", "HEAD")
    print(f'Import range: {previous}..{target}; tag={tag}; base={base}', flush=True)
    with tempfile.TemporaryDirectory(prefix="jpatch-import-") as temporary:
        work = Path(temporary) / "candidate"
        phase('create disposable candidate')
        git("worktree", "add", "--detach", str(work), base)
        try:
            phase('three-way source integration')
            merge_sources(previous, target, work, EXCLUDES + branding_paths())
            phase('update candidate version and provenance')
            (work / STATE / "upstream-revision").write_text(target + "\n")
            (work / STATE / "version").write_text(version + "\n")
            props = work / "gradle.properties"
            text = props.read_text()
            if len(re.findall(r"(?m)^version\s*=.*$", text)) != 1:
                raise ValueError("Expected exactly one Gradle version")
            props.write_text(re.sub(r"(?m)^version\s*=.*$", "version = " + version, text))
            paths = value("diff", "--name-only", previous, target, cwd=work).splitlines()
            apps = []
            for app, label in [("youtube", "YouTube"), ("music", "YouTube Music"), ("reddit", "Reddit")]:
                if any(f"/{app}/" in p for p in paths):
                    apps.append(f"* **{label}:** Imported stable upstream fixes and patches from {tag}.")
            if not apps:
                apps = [f"* **YouTube / YouTube Music / Reddit:** Updated the shared upstream baseline to {tag}."]
            # Keep upstream's patch names, user-facing descriptions and credit
            # links when the release already has app-scoped changelog entries.
            changelog_diff = git("diff", "--unified=0", previous, target, "--", "CHANGELOG.md").decode("utf-8")
            scoped = [line[1:] for line in changelog_diff.splitlines()
                      if re.match(r"^\+\* \*\*(YouTube Music|YouTube|Reddit)(?: - | / |:\*\*)", line)]
            if scoped:
                apps = list(dict.fromkeys(scoped))
            notes = (f"## {version} ({dt.date.today().isoformat()})\n\n" + "\n".join(apps)
                     + f"\n\nBased on Morphe Patches {tag}; upstream range `{previous}..{target}`.\n"
                     + "JPatch custom patches, independent branding and upstream attribution are retained.\n")
            changelog = work / "JPATCH-CHANGELOG.md"
            old = changelog.read_text(encoding="utf-8")
            old = old.removeprefix("\ufeff")
            if not old.startswith("# JPatch Changelog\n"):
                raise ValueError("Unexpected changelog format")
            changelog.write_text(old.replace("# JPatch Changelog\n", "# JPatch Changelog\n\n" + notes, 1), encoding="utf-8")
            git("add", "--", str(STATE), "gradle.properties", "JPATCH-CHANGELOG.md", cwd=work)
            phase('audit branding')
            subprocess.run([os.sys.executable, str(work / STATE / "check_branding.py")], cwd=work, check=True)
            phase('commit isolated candidate')
            git("-c", "user.name=JPatch CI", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                "commit", "-m", f"JPatch {version}: import Morphe {tag}", "-m",
                f"Upstream range: {previous}..{target}", cwd=work)
            candidate = value("rev-parse", "HEAD", cwd=work)
            if value("rev-parse", "HEAD") != base or value("status", "--porcelain"):
                raise ValueError("Checkout moved during import")
            phase('fast-forward validated source candidate')
            git("merge", "--ff-only", candidate)
            output(version=version, commit=candidate)
        finally:
            failed = sys.exc_info()[0] is not None
            try:
                git("worktree", "remove", "--force", str(work))
            except ValueError:
                if not failed:
                    raise
                print('Candidate cleanup failed; original import error retained', file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("detect").add_argument("--no-fetch", action="store_true")
    imp = sub.add_parser("import")
    imp.add_argument("target")
    imp.add_argument("tag")
    args = parser.parse_args()
    try:
        if args.command == "detect":
            detect(not args.no_fetch)
        else:
            import_release(args.target, args.tag)
    except (ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Upstream operation failed: {error if isinstance(error, ValueError) else 'Candidate validation failed (exit ' + str(error.returncode) + '); see the audit phase above'}\n")

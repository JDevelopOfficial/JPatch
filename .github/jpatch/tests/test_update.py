import os
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPTS = Path(__file__).resolve().parents[1]


class UpdateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.git("init", "-q", "-b", "upstream")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.write("extensions/music/patch", "base")
        self.write(".github/workflows/test.yml", "upstream")
        self.commit("base")
        self.base = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/upstream/tags/v2.4.0", self.base)
        self.git("switch", "-c", "fork")
        self.write(".github/workflows/test.yml", "fork")
        self.write(".github/jpatch/upstream-revision", self.base)
        self.write(".github/jpatch/version", "3.0.4")
        self.write("gradle.properties", "version = 3.0.4")
        self.write("JPATCH-CHANGELOG.md", "# JPatch Changelog")
        self.write("custom-feature", "fork feature")
        for name in ["check_branding.py", "retired-branding-blobs.txt"]:
            shutil.copyfile(SCRIPTS / name, self.repo / ".github/jpatch" / name)
        self.commit("fork")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True,
                                       stderr=subprocess.PIPE).strip()

    def write(self, name, value):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value + "\n")

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)

    def script(self, script, *args):
        env = os.environ.copy()
        env.pop("GITHUB_OUTPUT", None)
        return subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                              cwd=self.repo, capture_output=True, text=True, env=env)

    def update(self):
        self.git("switch", "upstream")
        self.write(".github/workflows/test.yml", "replacement")
        self.write("extensions/music/patch", "new")
        self.write("CHANGELOG.md", "* **YouTube Music - Test patch:** Updated a music setting.")
        self.commit("update")
        target = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/upstream/tags/v2.5.0", target)
        self.git("switch", "fork")
        return target

    def test_no_update(self):
        target = self.update()
        self.git("update-ref", "-d", "refs/upstream/tags/v2.5.0")
        self.git("update-ref", "refs/upstream/tags/v3.0.0-beta", target)
        self.assertIn("available=false", self.script("upstream.py", "detect", "--no-fetch").stdout)

    def test_import(self):
        target = self.update()
        self.assertIn("available=true", self.script("upstream.py", "detect", "--no-fetch").stdout)
        result = self.script("upstream.py", "import", target, "v2.5.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        for path, expected in [(".github/jpatch/version", "3.0.5"), ("custom-feature", "fork feature"),
                               (".github/workflows/test.yml", "fork"), ("extensions/music/patch", "new")]:
            self.assertEqual((self.repo / path).read_text().strip(), expected)
        self.assertIn("YouTube Music - Test patch:** Updated a music setting.", (self.repo / "JPATCH-CHANGELOG.md").read_text())
        self.assertIn("available=false", self.script("upstream.py", "detect", "--no-fetch").stdout)

    def test_conflict_recovery(self):
        target = self.update()
        self.write("extensions/music/patch", "fork change")
        self.commit("customize")
        before = self.git("rev-parse", "HEAD")
        self.assertNotEqual(self.script("upstream.py", "import", target, "v2.5.0").returncode, 0)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("worktree", "list", "--porcelain").count("worktree "), 1)

    def test_import_preserves_permanent_branding(self):
        artwork = b"\x89PNG\x00approved JPatch artwork"
        (self.repo / "patches-bundle.png").write_bytes(artwork)
        self.write("docs/branding/manifest.json", json.dumps({
            "patches-bundle.png": hashlib.sha256(artwork).hexdigest()
        }))
        self.commit("permanent fork artwork")
        target = self.update()
        self.git("switch", "upstream")
        self.write("patches-bundle.png", "replacement upstream artwork")
        self.commit("upstream artwork changed")
        target = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/upstream/tags/v2.5.0", target)
        self.git("switch", "fork")
        result = self.script("upstream.py", "import", target, "v2.5.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.repo / "patches-bundle.png").read_bytes(), artwork)
        self.assertEqual((self.repo / "extensions/music/patch").read_text().strip(), "new")

    def test_branding_audit_rejects_worktree_drift(self):
        self.write("art.svg", "approved")
        self.write("docs/branding/manifest.json", json.dumps({
            "art.svg": hashlib.sha256(b"approved\n").hexdigest()
        }))
        self.commit("approved art")
        self.assertEqual(self.script("check_branding.py").returncode, 0)
        self.write("art.svg", "overwritten")
        self.assertIn("artwork drift", self.script("check_branding.py").stderr)
        (self.repo / "art.svg").unlink()
        self.assertIn("Missing or invalid", self.script("check_branding.py").stderr)

    def test_malformed_bundle(self):
        bundle = self.repo / "test.mpp"
        with zipfile.ZipFile(bundle, "w") as archive:
            archive.writestr("META-INF/MANIFEST.MF", "Name: JPatch\nVersion: 3.0.4\n")
        result = self.script("release_metadata.py", str(bundle), "3.0.4", "test/test", "v3.0.4")
        self.assertIn("missing Android DEX", result.stderr)
        with zipfile.ZipFile(bundle, "a") as archive:
            archive.writestr("classes.dex", b"not Android bytecode")
        (self.repo / "build-tools/test").mkdir(parents=True)
        (self.repo / "build-tools/test/dexdump").touch()
        result = self.script("validate_dex.py", str(bundle), "--sdk", str(self.repo))
        self.assertIn("malformed DEX header", result.stderr)
        # Extension payloads must not evade validation through their MPE suffix.
        with zipfile.ZipFile(bundle, "w") as archive:
            archive.writestr("extensions/shared.mpe", b"not Android bytecode")
        result = self.script("validate_dex.py", str(bundle), "--sdk", str(self.repo))
        self.assertIn("malformed DEX header", result.stderr)

    def test_bundle_notices(self):
        bundle = self.repo / "test.mpp"
        resources = SCRIPTS.parents[1] / "patches/src/main/resources/spoof/raw"
        notices = ["astring_1_9_0_license.txt", "meriyah_6_1_4_license.txt", "sponsorblock-logo-MIT.txt"]
        (self.repo / "patches-list.json").write_text(json.dumps({
            "version": "3.0.4", "patches": [{"name": "fixture"}]
        }))
        # DEX structure is checked separately by validate_dex.py.
        for missing in [None, *notices]:
            for corrupt in ([False] if missing is None else [False, True]):
                with zipfile.ZipFile(bundle, "w") as archive:
                    archive.writestr("META-INF/MANIFEST.MF", "Name: JPatch\nVersion: 3.0.4\n")
                    archive.writestr("classes.dex", b"fixture")
                    for notice in notices:
                        if notice == missing:
                            if corrupt:
                                archive.writestr("spoof/raw/" + notice, b"incomplete notice")
                            continue
                        if notice == "sponsorblock-logo-MIT.txt":
                            source = SCRIPTS.parents[1] / "patches/src/main/resources/sponsorblock/drawable" / notice
                            archive.writestr("sponsorblock/drawable/" + notice, source.read_bytes())
                        else:
                            archive.writestr("spoof/raw/" + notice, (resources / notice).read_bytes())
                result = self.script("release_metadata.py", str(bundle), "3.0.4", "test/test", "v3.0.4")
                if missing is None:
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Missing or modified third-party notice: " + missing, result.stderr)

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
sys.path.insert(0, str(SCRIPTS))


class UpdateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.git("init", "-q", "-b", "upstream")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.write("extensions/music/patch", "base")
        self.write("already-removed-upstream", "same file")
        self.write("delete-modify", "base")
        self.write(".github/workflows/test.yml", "upstream")
        self.commit("base")
        self.base = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/upstream/tags/v2.4.0", self.base)
        self.git("switch", "-c", "fork")
        self.write(".github/workflows/test.yml", "fork")
        self.write(".github/jpatch/upstream-revision", self.base)
        self.write(".github/jpatch/version", "3.0.4")
        self.write("gradle.properties", "version = 3.0.4")
        self.write("JPATCH-CHANGELOG.md", "\ufeff# JPatch Changelog")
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
        path.write_text(value + "\n", encoding="utf-8")

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)

    def script(self, script, *args):
        env = os.environ.copy()
        env.pop("GITHUB_OUTPUT", None)
        return subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                              cwd=self.repo, capture_output=True, text=True, env=env)

    def test_manual_feature_validation_artifact_is_separate_and_limited(self):
        workflow = (SCRIPTS.parents[1] / ".github/workflows/jpatch.yml").read_text(encoding="utf-8")
        condition = "success() && github.event_name == 'workflow_dispatch' && startsWith(github.ref, 'refs/heads/feature/') && steps.candidate.outputs.ready == 'true'"
        self.assertEqual(workflow.count(condition), 2)
        prepare = workflow.split("      - name: Prepare feature validation artifact", 1)[1].split(
            "      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9", 1
        )[0]
        self.assertIn('cp "release/jpatch-$VERSION.mpp" feature-validation-artifact/', prepare)
        self.assertIn("sha256sum \"jpatch-$VERSION.mpp\"", prepare)
        self.assertIn("candidate-commit.txt", prepare)
        self.assertIn("upstream-revision.txt", prepare)
        self.assertNotIn("GITHUB_TOKEN", prepare)
        self.assertNotIn("PACKAGE_USER", prepare)
        self.assertNotIn(".apk", prepare)
        self.assertIn("name: feature-validation-${{ github.run_id }}", workflow)
        self.assertIn("retention-days: 7", workflow)
        upload = workflow.split("name: feature-validation-${{ github.run_id }}", 1)[1].split(
            "      - name: Audit publication candidate", 1
        )[0]
        for artifact_file in [
            "jpatch-${{ steps.candidate.outputs.version }}.mpp",
            "jpatch-${{ steps.candidate.outputs.version }}.mpp.sha256",
            "patches-list.json",
            "candidate-commit.txt",
            "upstream-revision.txt",
        ]:
            self.assertIn(artifact_file, upload)
        self.assertNotIn("release/", upload)
        self.assertNotIn(".apk", upload)
        self.assertNotIn("candidate.bundle", upload)
        self.assertIn("name: validated-release-${{ github.run_id }}", workflow)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)

    def test_about_screen_keeps_compact_branding_links_and_plain_maintainer_credit(self):
        root = SCRIPTS.parents[1]
        about = (root / "extensions/shared/library/src/main/java/app/morphe/extension/shared/settings/preference/about/MorpheAboutPreference.java").read_text(encoding="utf-8")
        routes = (root / "extensions/shared/library/src/main/java/app/morphe/extension/shared/settings/preference/about/AboutRoutes.java").read_text(encoding="utf-8")
        artwork = (root / "extensions/shared/library/src/main/java/app/morphe/extension/shared/settings/preference/about/JPatchArtwork.java").read_text(encoding="utf-8")
        self.assertIn('class=\\"app-logo\\"', about)
        self.assertIn("Maintained by JDevelopOfficial", about)
        self.assertIn("CREDITS_LINK_PLACEHOLDER_URL", about)
        self.assertIn("SUPPORTERS_LINK_PLACEHOLDER_URL", about)
        self.assertIn('https://github.com/JDevelopOfficial/JPatch', routes)
        self.assertNotIn('WebLink("JPatch maintainer', routes)
        self.assertIn("viewBox='0 0 512 512'", artwork)
        self.assertNotIn("fill='#000000'", artwork)

    def test_unpublished_bundle_404_is_expected_but_other_http_errors_are_not(self):
        root = SCRIPTS.parents[1]
        routes = (root / "extensions/shared/library/src/main/java/app/morphe/extension/shared/settings/preference/about/AboutRoutes.java").read_text(encoding="utf-8")
        status = (root / "extensions/shared/library/src/main/java/app/morphe/extension/shared/settings/preference/about/PatchesBundleStatus.java").read_text(encoding="utf-8")
        self.assertIn("PatchesBundleStatus.isExpectedMissing(responseCode)", routes)
        self.assertIn("responseCode == HttpURLConnection.HTTP_NOT_FOUND", status)
        self.assertIn("patchesVersionChecked = true", routes)
        self.assertIn("No published JPatch patches bundle is available yet", routes)
        self.assertIn('throw new IOException("Unexpected HTTP response " + responseCode)', routes)
        self.assertIn('Logger.printException(() -> "Failed to get patches version", ex)', routes)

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
        result = self.script("upstream.py", "import", target, "v2.5.0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('"path": "extensions/music/patch"', result.stdout)
        self.assertIn("text conflict; explicit review required", result.stdout)
        self.assertIn("unresolved upstream conflicts", result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("worktree", "list", "--porcelain").count("worktree "), 1)

    def test_import_merges_shared_deletion(self):
        self.git("switch", "upstream")
        (self.repo / "already-removed-upstream").unlink()
        self.commit("upstream removes shared file")
        target = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/upstream/tags/v2.5.0", target)
        self.git("switch", "fork")
        (self.repo / "already-removed-upstream").unlink()
        self.commit("fork removed same file")
        result = self.script("upstream.py", "import", target, "v2.5.0")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((self.repo / "already-removed-upstream").exists())

    def test_import_rejects_delete_modify_conflict_with_path(self):
        self.git("switch", "upstream")
        (self.repo / "delete-modify").unlink()
        self.commit("upstream removes file")
        target = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/upstream/tags/v2.5.0", target)
        self.git("switch", "fork")
        self.write("delete-modify", "fork customization")
        self.commit("fork modifies file")
        before = self.git("rev-parse", "HEAD")
        result = self.script("upstream.py", "import", target, "v2.5.0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('"path": "delete-modify"', result.stdout)
        self.assertIn("modified locally, deleted upstream", result.stdout)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("worktree", "list", "--porcelain").count("worktree "), 1)

    def test_reviewed_compatibility_resolution_is_applied_for_exact_inputs(self):
        target = self.update()
        path = "custom-feature"
        original = subprocess.check_output(["git", "show", "HEAD:" + path], cwd=self.repo)
        resolved = b"v2.5.0-compatible feature\n"
        self.write(".github/jpatch/import-resolutions/" + target + ".json", json.dumps({
            "compatibility": {path: {
                "inputs": [None, hashlib.sha256(original).hexdigest(), None],
                "file": "compatibility.resolved",
                "sha256": hashlib.sha256(resolved).hexdigest(),
                "reason": "Test-only exact input compatibility review"
            }}
        }))
        (self.repo / ".github/jpatch/import-resolutions/compatibility.resolved").write_bytes(resolved)
        self.commit("add reviewed API compatibility fixture")
        result = self.script("upstream.py", "import", target, "v2.5.0")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.repo / path).read_bytes().replace(b"\r\n", b"\n"), resolved)

    def test_reviewed_compatibility_resolution_rejects_changed_inputs(self):
        target = self.update()
        path = "custom-feature"
        resolved = b"must not apply\n"
        self.write(".github/jpatch/import-resolutions/" + target + ".json", json.dumps({
            "compatibility": {path: {
                "inputs": [None, "0" * 64, None],
                "file": "compatibility.resolved",
                "sha256": hashlib.sha256(resolved).hexdigest(),
                "reason": "Test-only exact input compatibility review"
            }}
        }))
        (self.repo / ".github/jpatch/import-resolutions/compatibility.resolved").write_bytes(resolved)
        self.commit("add stale API compatibility fixture")
        before = self.git("rev-parse", "HEAD")
        result = self.script("upstream.py", "import", target, "v2.5.0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('"path": "custom-feature"', result.stdout)
        self.assertIn("reviewed compatibility input hash mismatch", result.stdout)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_v250_speed_pitch_resolutions_preserve_settings_and_use_public_apis(self):
        import_resolutions = SCRIPTS / "import-resolutions"
        review = json.loads((import_resolutions / "26846266c8c5f747507cddb92fc3965bb02e4d0c.json").read_text(encoding="utf-8"))
        speed_path = "extensions/music/src/main/java/app/morphe/extension/music/patches/SpeedPitchActionBar.java"
        patch_path = "patches/src/main/kotlin/app/morphe/patches/music/video/speed/PlaybackSpeedPatch.kt"
        speed = (import_resolutions / review["compatibility"][speed_path]["file"]).read_text(encoding="utf-8")
        patch = (import_resolutions / review["compatibility"][patch_path]["file"]).read_text(encoding="utf-8")
        self.assertIn("new CustomDialog.Builder(current)", speed)
        self.assertIn('CustomDialog.createButton(current, "Reset"', speed)
        self.assertIn("themed.addContent(reset)", speed)
        self.assertIn("reset.setMinHeight(dp(current, 48))", speed)
        self.assertIn("new Slider(current, controls, SPEED, 25, 300)", speed)
        self.assertIn("new Slider(current, controls, PITCH, 50, 200)", speed)
        self.assertIn("private static final int STEP = 5", speed)
        self.assertIn("Settings.PLAYBACK_SPEED.save(value)", speed)
        self.assertIn("Settings.PLAYBACK_PITCH.save(value)", speed)
        self.assertIn("Settings.PLAYBACK_SPEED_CHANGE_PITCH.save(checked)", speed)
        self.assertIn("Settings.PLAYBACK_SPEED_CHANGE_PITCH.get()", speed)
        self.assertIn("Settings.PLAYBACK_SPEED.save(100)", speed)
        self.assertIn("Settings.PLAYBACK_PITCH.save(100)", speed)
        self.assertIn("PlaybackSpeedPatch.requestRefresh()", speed)
        self.assertIn("app.morphe.patcher.util.addInstructionsAtControlFlowLabel", patch)
        self.assertNotIn("app.morphe.util.addInstructionsAtControlFlowLabel", patch)

    def test_branding_transform_is_limited_to_explicit_string_keys(self):
        from upstream_merge import branded, merge_string_resources
        policy = {"replace_morphe": ["morphe_about_title"], "overrides": {"morphe_settings_about_update_hint": "Use JPatch"}}
        original = (b'<resources><!-- <string name="morphe_about_title">Morphe sample</string> -->'
                    b'<string name="morphe_about_title">Morphe about</string>'
                    b'<string name="morphe_other">Morphe service</string></resources>')
        result = branded("patches/src/main/resources/addresources/values/shared/strings.xml", original, policy)
        self.assertIn(b">JPatch about</string>", result)
        self.assertIn(b"Morphe sample", result)
        self.assertIn(b">Morphe service</string>", result)
        self.assertEqual(branded("patches/src/main/resources/other/strings.xml", original, policy), original)

    def test_string_resources_merge_by_key_and_keep_both_additions(self):
        from upstream_merge import merge_string_resources
        path = "patches/src/main/resources/addresources/values/strings.xml"
        base = (b'<resources>\n<string name="title">Morphe</string>\n'
                b'<string name="old">Old</string>\n</resources>\n')
        local = (b'<resources>\n<string name="title">JPatch</string>\n'
                 b'<string name="old">Old</string>\n<string name="custom">Fork</string>\n</resources>\n')
        upstream = (b'<resources>\n<string name="title">Morphe</string>\n'
                    b'<string name="old">Old</string>\n<string name="new">Upstream</string>\n</resources>\n')
        result = merge_string_resources(path, base, local, upstream,
                                        {"replace_morphe": ["title"]})
        self.assertIn(b'<string name="title">JPatch</string>', result)
        self.assertIn(b'<string name="custom">Fork</string>', result)
        self.assertIn(b'<string name="new">Upstream</string>', result)

    def test_string_resources_reject_divergent_edits_to_same_key(self):
        from upstream_merge import ImportConflict, merge_string_resources
        path = "patches/src/main/resources/addresources/values/strings.xml"
        base = b'<resources><string name="title">Original</string></resources>'
        local = b'<resources><string name="title">Fork</string></resources>'
        upstream = b'<resources><string name="title">Upstream</string></resources>'
        with self.assertRaisesRegex(ImportConflict, 'title'):
            merge_string_resources(path, base, local, upstream, {})

    def test_import_preserves_permanent_branding(self):
        artwork = b"\x89PNG\x00approved JPatch artwork"
        about_artwork_path = "extensions/shared/library/src/main/java/app/morphe/extension/shared/settings/preference/about/JPatchArtwork.java"
        about_artwork = b"static final String LOGO = \"approved compact JP mark\";\n"
        (self.repo / "patches-bundle.png").write_bytes(artwork)
        self.write("docs/branding/manifest.json", json.dumps({
            "patches-bundle.png": hashlib.sha256(artwork).hexdigest(),
            about_artwork_path: hashlib.sha256(about_artwork).hexdigest()
        }))
        (self.repo / about_artwork_path).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / about_artwork_path).write_bytes(about_artwork)
        self.commit("permanent fork artwork")
        target = self.update()
        self.git("switch", "upstream")
        self.write("patches-bundle.png", "replacement upstream artwork")
        self.write(about_artwork_path, "upstream logo replacement")
        self.commit("upstream artwork changed")
        target = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/upstream/tags/v2.5.0", target)
        self.git("switch", "fork")
        result = self.script("upstream.py", "import", target, "v2.5.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.repo / "patches-bundle.png").read_bytes(), artwork)
        self.assertEqual((self.repo / about_artwork_path).read_bytes().replace(b"\r\n", b"\n"), about_artwork)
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

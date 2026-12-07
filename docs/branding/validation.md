# Branding validation — 3.0.4

Validated locally on Windows on 2026-11-30, on `feature/branding`.

**Follow-up on 2026-12-07:** the stock-APK run passed all 77 tests with no
skips, including the five APK-dependent tests below. See the follow-up details
at the end of this page; the table records the original branding build.

| Check | Result |
| --- | --- |
| Branding audit, including Git history | Passed; 67 protected assets/wiring/source files |
| Automation and branding tests | 11 passed |
| Gradle `:patches:test :patches:check :patches:buildAndroid` | BUILD SUCCESSFUL; 72 tests passed, 5 skipped, no failures/errors |
| Android resource compatibility | 54 resources compiled and linked with SDK aapt2, minSdk 26 |
| Raster dimensions and alpha | 23 outputs checked; transparent corners on foregrounds, opaque corners on black backgrounds |
| Adaptive icon geometry | All foreground control points within centered 66dp safe circle |
| MPP archive and identity | Integrity passed; Name JPatch, Version 3.0.4 |
| MPP branding resources | All 54 bundled resource files match current source |
| Android DEX validation | All 8 payloads passed header, SHA-1, Adler-32 and Android dexdump checks (2 DEX + 6 MPE) |
| Scope and notices | Version files, Speed & Pitch, button placement, LICENSE, NOTICE and third-party artwork unchanged |

The Gradle command used `-Pversion=3.0.4 --offline --no-daemon`. The final
successful run took 2m 49s (238 actionable tasks). The five skipped tests are
existing Jam tests requiring a target APK through `-PjamApk`; no APK was supplied.
Gradle also reported existing deprecated-feature warnings for Gradle 10.

The DEX validator now includes raw `.mpe` extension payloads in addition to
`.dex`, with an automation regression check for malformed MPE data.
The compiled shared extensions contain the new About vector and the exact splash
colour mapping. The interactive preview's JavaScript also passes `node --check`.

Local build artifact: `patches/build/libs/patches-3.0.4.mpp` (19,329,625 bytes).
SHA-256: `489cb5c393868917ac6e1aca6ff164f38c8ab9902599e369c450f3e95cfa08c2`.
The generated MPP remains ignored by Git and is not a published release.

Local logs are in `.local-tools/validation/branding-automation.log`,
`branding-gradle.log`, `branding-aapt.log` and `branding-dex.log`.
The Gradle HTML report is `patches/build/reports/tests/test/index.html`.

Review [the static contact sheet](preview.png), [interactive splash preview](preview.html),
[master SVG](jpatch-master.svg), [asset inventory](README.md) and
[complete changed-file list](changed-files.txt).

Remaining visual validation: install a patched target app and inspect OEM launcher
masks, actual Lottie playback and splash behaviour on a device. The local preview
is a geometry/easing preview, not an Android emulator. The approved deep red has
deliberately modest contrast on black; functional icons use monochrome variants.

No merge, push, release, publication enablement or remote change was performed.

## Stock APK test follow-up — 2026-12-07

Located the existing stock APK in Downloads:
`com.google.android.apps.youtube.music_9.30.53-93053240_minAPI26(arm64-v8a)(nodpi)_apkmirror.com.apk`.
Its SHA-256 is
`1fe8d535ae445265c7250ed76a24c340e1dc89f2ab5d265f755800fe23ad334e`.

Android SDK `aapt2 dump badging` confirms package
`com.google.android.apps.youtube.music`, version `9.30.53`, version code
`93053240` and minimum API 26. `apksigner verify --verbose --print-certs`
passes APK signature schemes v2, v3 and v3.1 and source-stamp verification.
The signer certificate identities name Google Inc.; signer SHA-256 digests are
`a2a1ad7ba7f41dfca4514e2afeb90691719af6d0fdbed4b09bbf0ed897701ceb`
(API 24–32) and
`6a2f65ec694a6a632acdcb5080912a565f903d4b8d83f0eb8e44fbdf2660d8e1`
(API 33+).

With `$stockApk` set to the absolute path of that file, ran:

```powershell
.\gradlew.bat :patches:test :patches:check "-PjamApk=$stockApk" '-Pversion=3.0.4' --offline --no-daemon
```

**BUILD SUCCESSFUL in 3m 37s: 77 tests passed, zero failures, errors or skips.**
All five formerly skipped tests in `JamPatchRegressionTest` executed and passed:

- `queue ABI rejects ambiguous constructors`
- `queue ABI rejects a missing required constructor`
- `dispatcher resolution ignores unused merged fields and rejects ambiguous enqueue fields`
- `Jam fingerprints resolve against the supplied target APK`
- `both player layouts resolve clicks and share the native state renderer`

No assertions, test code, application functionality or button placement changed.
Version remains 3.0.4. Existing Gradle deprecation warnings remain.
The branding audit also passed; README local links resolve.

Run log: `.local-tools/validation/readme-stock-apk-gradle.log`.
JUnit results: `patches/build/test-results/test/`; HTML report:
`patches/build/reports/tests/test/index.html`.
This follow-up ran tests and checks; it did not rebuild or publish the MPP.
The installed-app visual checks described above remain outstanding.

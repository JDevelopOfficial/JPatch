# Branding validation — 3.0.4

Validated locally on Windows on 2026-11-30, on `feature/branding`.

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

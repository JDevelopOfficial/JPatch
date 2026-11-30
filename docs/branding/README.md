# JPatch permanent branding

The approved `JPatch-logo.png` reference is 2172 × 724 pixels; SHA-256:
`e01eee18c6a2da23a108da6d96286c0eaa64652f1e33cbff60a15f20e24a0c54`.
The reference remains in the owner's Downloads folder and is not needed to build.

The futuristic italic lettering was reconstructed by hand as cubic vector paths.
`geometry.json` is the editable geometry source and `jpatch-master.svg` is the
transparent master SVG. No artwork uses a font, external image, network request,
or installed typeface. The compact JP uses the same J and P paths.

## Palette and surfaces

| Use | Treatment |
| --- | --- |
| Full-colour wordmark / JP | Dark red `#8B0005` J; white `#FFFFFF` Patch/P |
| Headers, About, bundle and splash | Black backing, retained on light themes |
| Notification and themed launcher icons | Single-colour alpha silhouette, tinted by Android |
| Settings icons | Dark silhouette on light themes; white on dark themes; Reddit XML uses theme foreground |

The approved deep red is intentionally unchanged: its contrast against black is
approximately 2.1:1. The white lettering is 21:1 against black. Logos preserve the
approved colour; small functional settings/notification icons use monochrome for
readability. Transparent white lettering is intended for dark surfaces; use the
black-backed variant on light surfaces.

## Inventory and replacements

| Location | Replacement |
| --- | --- |
| `patches-bundle.png` | 512 × 512 black-backed JP |
| `custom-branding/drawable` | Five foregrounds/backgrounds, six monochrome and six notification icons |
| `custom-branding/mipmap-*` | Custom foreground/background at 108, 162, 216, 324 and 432 px; six existing adaptive-icon definitions retained and protected |
| `change-header/drawable-*` | Both theme headers at all four existing densities; original canvas dimensions retained |
| `settings/drawable/morphe_settings_icon*` | Five JP silhouettes; dynamic wrapper retained |
| `lyricsbrand/drawable` | Matching monochrome JP |
| Reddit `MorpheSettingsIconVectorDrawable.java` | Matching path-based silhouette; original mandatory notice retained |
| About `JPatchArtwork.java` / `AboutDialogStyle.java` | Inline, font-free JP SVG with black backing |
| `custom-branding/raw` | Two 432 × 432 Lottie variants using the full wordmark |
| `README.md` | Black-backed vector wordmark |

The adaptive foreground fits within Android's centered 66dp safe circle on the
108dp canvas. Monochrome and notification images contain no opaque backing.
The original resource names remain stable so existing patch wiring continues to work.
The old purple/gold/block-letter artwork is replaced; user-supplied artwork and
original app icon choices continue to work as before.

## Splash animation and previews

The original 900ms animation reveals the lettering with staggered opacity and
a six-pixel upward settle, using cubic easing. Seven vector layers, no images,
effects, masks, fonts or external assets; each JSON is under 12 KB. The final
frame is held. Existing app playback and disabled-animation options are retained.
Monochrome mode maps the lettering to white on the black backing.

- Open [preview.html](preview.html) for light/dark surfaces, mask examples, replay
  and frame scrubbing. Its small preview renderer reads the shipped Lottie geometry
  and easing; it is not a substitute for testing the actual Android Lottie player.
- [preview.png](preview.png) is a static light/dark contact sheet with adaptive
  canvases at 108, 72, 48 and 24 pixels, monochrome marks and the wordmark.
- `jpatch-wordmark-transparent.png` (1434 × 231) and
  `jpatch-jp-transparent.png` (512 × 512) are transparent exports.
- `jpatch-wordmark.svg`, `jpatch-wordmark.png` and `jpatch-icon.svg` include black.

## Regeneration and protection

From the repository root on Windows, run:

```powershell
python .github/jpatch/generate_branding.py
python .github/jpatch/check_branding.py
python -m unittest discover -s .github/jpatch/tests -v
python .github/jpatch/validate_branding_android.py --sdk "$env:ANDROID_HOME"
```

Generation uses Python's standard library and Windows System.Drawing with 3×
supersampling. The PowerShell execution-policy override applies only to the renderer
process; it does not change machine settings. The renderer clears opaque canvases
before rasterizing so background corners stay fully opaque.

`manifest.json` records SHA-256 hashes of the artwork and adaptive wiring. Text
hashes normalize CRLF to LF. The audit detects missing files and working-tree drift,
and checks that About still uses JPatch artwork. Upstream imports exclude these
exact paths and `docs/branding`, retain upstream source merging elsewhere, and
audit before committing. Conflicts in runtime integration stop the import for
review. Tests exercise actual upstream artwork replacement and drift detection.

Copyright notices, LICENSE, NOTICE, SponsorBlock, DeArrow and other third-party
artwork are retained. No version, playback functionality, button placement or
publication gate is changed by this branding work.

## Validation limits

The resources can be compiled and linked with Android SDK aapt2 at minSdk 26,
and the MPP can be validated with dexdump. Physical-device launcher masks, OEM
splash behaviour and the host apps' Lottie playback still need an installed-app
visual check. The HTML preview supports reduced motion by showing the final frame;
on-device animation behaviour remains controlled by the host app.

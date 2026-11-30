# Third-party licence review

This supplements the required upstream attribution in `LICENSE`, `NOTICE`, resource
headers and bundled icon archives; it does not replace those notices. Internal
Morphe namespaces and copyright credits are not permission to use Morphe branding.

## JavaScript bundled by Spoof video streams

| Library | Version | Licence | Verbatim notice beside the library |
| --- | --- | --- | --- |
| Astring | 1.9.0 | MIT, David Bonnet | [astring_1_9_0_license.txt](../patches/src/main/resources/spoof/raw/astring_1_9_0_license.txt) |
| Meriyah | 6.1.4 | ISC, KFlash and others | [meriyah_6_1_4_license.txt](../patches/src/main/resources/spoof/raw/meriyah_6_1_4_license.txt) |

Exact upstream licence sources:

- https://raw.githubusercontent.com/davidbonnet/astring/v1.9.0/LICENSE
- https://raw.githubusercontent.com/meriyah/meriyah/v6.1.4/LICENSE.md

Notice SHA-256 values (original bytes, protected from checkout newline conversion):

```text
d7e882d386050a13b3244078d95b1e3d943b4741fb1b2d7d936cf39a08f52a09  astring_1_9_0_license.txt
e9a5df5a6ae5cd51ca430715f4c62fb5424946e8da07b7caa058a1ba0582a848  meriyah_6_1_4_license.txt
```

Version verification: the npm distributions `astring-1.9.0.tgz` and
`meriyah-6.1.4.tgz` each identify the stated version in `package.json`.
Their `dist/astring.mjs` and `dist/meriyah.mjs`, respectively, reproduce the
vendored code with esbuild 0.25.9 using `--bundle --minify --format=iife` and
`--global-name=astring` / `--global-name=meriyah`. The results match after
normalizing line endings and trimming outer whitespace; the JavaScript is unchanged.

Both notices are packaged in the MPP under `spoof/raw/` and copied into the
patched app's `res/raw/` alongside the libraries. Release metadata validation
rejects absent or byte-modified notices. Retain these files in downstream
redistributions, including extracted JavaScript copies.

## SponsorBlock animated artwork

Both `sponsorblock/drawable/morphe_sb_logo.xml` and `morphe_sb_logo_bold.xml`
cite [this exact SVG at revision e1d656f43f8b3cfb40e1c521e4103d61db756872](https://github.com/ajayyy/SponsorBlock/blob/e1d656f43f8b3cfb40e1c521e4103d61db756872/public/icons/PlayerStartIconSponsorBlocker.svg).
The path history identifies its introduction as
`bcfe4924e298873d7e8a37c18ad99bdb03dfbdd8` ("Switch player buttons to svg").

The original has a 565.15 by 568 viewport, a white shield outline, and a white
inner shield with a triangular play cutout. The regular Android adaptation uses
a 24 by 24 viewport, an outlined shield and a filled play triangle (inverting
the interior). The bold adaptation widens the shield border and rounds the
filled play triangle, using two paths. Both add scale animations on
`icon_group`. These are adaptations of the cited drawing, not independent art.
Their Ajay Ramachandran copyright comments are retained.

The SVG's RDF metadata contains a format/type but no licence grant. The
[README at the cited revision](https://github.com/ajayyy/SponsorBlock/blob/e1d656f43f8b3cfb40e1c521e4103d61db756872/README.md)
separately credits icons to Gregor Cresnar and Freepik under CC BY 3.0 and
Alexander Kahlkopf under the iconmonstr licence, without mapping this SVG to
an author or licence. The repository's GPL statement, licence history and
dependency attribution files do not resolve that mapping. Neither the source
URL nor the Android copyright comments establish an artwork-specific grant.
SponsorBlock maintainer Ajay Ramachandran directly confirmed to the project
that this logo is licensed under the MIT License. This confirmation covers
the logo artwork and its adaptations; private correspondence and personal
details are not included here. The source commit
`bcfe4924e298873d7e8a37c18ad99bdb03dfbdd8` also identifies Ajay as author of
the SVG introduction. The complete [MIT notice](../patches/src/main/resources/sponsorblock/drawable/sponsorblock-logo-MIT.txt)
is retained with source, copied into the JPatch MPP, and copied into patched
apps as `res/raw/sponsorblock-logo-MIT.txt`.

MIT permits modification and redistribution subject to retaining its copyright
and permission notice; those terms are compatible with GPLv3. The MIT notice
accompanies the artwork while the containing patch project retains its GPLv3
terms. No SponsorBlock trademark permission is implied; the artwork identifies
the SponsorBlock integration and remains credited to its source and author.

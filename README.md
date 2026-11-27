# JPatch

JPatch is an independent patch bundle based on
[Morphe Patches](https://github.com/MorpheApp/morphe-patches).

## Custom features

- **Speed & Pitch for YouTube Music 9.30.53** adds a player action-bar button
  with playback speed from 25% to 300%, independent pitch from 50% to 200%,
  linked pitch, and reset. Settings apply during playback and are saved for
  later tracks and app restarts. See [Speed & Pitch](docs/speed-pitch.md).

## Use the bundle

Import the JPatch `.mpp` as a local source in a compatible patch manager, then
select a compatible stock APK and the patches you want to apply.

## Development

`main` is the production branch. Create a separate feature branch for each
custom feature. See the [development and release guide](docs/development.md).

## License and upstream credit

JPatch is distributed under [GPLv3](LICENSE), with the additional terms and
upstream notices in [NOTICE](NOTICE). The original patches and patching
infrastructure are credited to [Morphe contributors](https://github.com/MorpheApp).
JPatch is independently maintained.

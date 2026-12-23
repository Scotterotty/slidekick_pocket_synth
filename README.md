# Slidekick

A pocket synth for Android: a 16-step drum machine, a bass line, four sample pads with auto-tune,
and a hold button with a note strip locked to a scale. Changing octave moves the backing with you.

## Getting the app

Every push to `main` builds an APK and attaches it to a new release. On your phone, open
**Releases**, download `Slidekick.apk` from the newest one and open it to install.

## How it's put together

- `web/index.html` is the whole instrument: one page with its own styles and script.
- `web/kits`, `web/tones` and `web/fonts` hold the drum hits, sampled notes and typefaces.
- `tools/build_assets.py` packs those into the app's assets at build time.
- `app/` is a small Android shell that shows the page full screen and passes on the microphone
  and file picker.

## Signing

The APK is signed with a key kept in four repository secrets, so each build installs over the last:
`ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` (`sidekick`) and
`ANDROID_KEY_PASSWORD`. If they are missing, the build is signed with a temporary key instead and
the release notes say so. If one is pasted wrong, the build stops and says which.

## Sounds and typefaces

- Drum hits and sampled notes: the Sonic Pi sample set, public domain (CC0).
- Wavetable tones: single cycles from WaveEdit Online banks, public domain (CC0).
- Typefaces: Unbounded, Instrument Sans and DM Mono, SIL Open Font License.

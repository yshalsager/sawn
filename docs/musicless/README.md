# صَوْن / Sawn

[Sawn](https://github.com/yshalsager/sawn) adds on-device music removal to WizeStream. Voices (including singing) remain; processing adds latency.
Enable **Remove music** in Video and audio settings or the playback parameter dialog.
Android 7 / API 24+ is required; older devices retain normal playback.

## Identity and distribution

The application ID and label are defined in `buildSrc/src/main/kotlin/ProjectConfig.kt`
and applied by `app/build.gradle.kts`. Debug and nightly append `.debug` / `.nightly`.
Versions use `<upstream>-sawn.<build>`, starting at `1.59.0-sawn.1`. Increment `WIZESTREAM_MUSICLESS_BUILD` (1..99) independently for fork releases. Android version code = upstream code × 100 + fork build (`105900001` for this release); keep upstream version constants unchanged.
Plugin compatibility uses the separate, unscaled `BuildConfig.UPSTREAM_VERSION_CODE`,
not Android's fork/nightly install code, so newer-host requirements still apply.
Release tags are `v<version>`; their annotated tag messages supply the release notes.
Source packages remain `org.schabi.newpipe`. Sawn installs alongside upstream and older Musicless prototypes, not as an in-place upgrade. Export a backup from the old installation and import it into Sawn to migrate data. Sawn has no IzzyOnDroid listing.
The fork README is `.github/README.md` (GitHub shows it instead of the root one); the root README, upstream docs and website stay upstream's text.

[Sawn releases](https://github.com/yshalsager/sawn/releases/latest) provide these assets:

- `sawn_v<ver>_arm64-v8a.apk`: ARM64
- `sawn_v<ver>_armeabi-v7a.apk`: ARMv7
- `sawn_v<ver>.apk`: ARM-only universal, also the updater fallback
- `sawn_v<ver>_x86_64.apk`: native x86_64

The updater compares fork revisions numerically. Install the first Sawn build manually if you are coming from a Musicless prototype.

## Cutting a release

1. Update `WIZESTREAM_MUSICLESS_BUILD` in `buildSrc/src/main/kotlin/ProjectConfig.kt`. Add the release at the top of [Sawn's changelog](../sawn/changelog.md), including the exact Gradle version, version code (upstream code × 100 + fork build), and date. Use one change per line; prefix Arabic lines with `ar: ` and leave English lines unprefixed. Run `python3 scripts/generate-sawn-changelog.py`, then commit the changelog and both generated assets with the version change on `sawn` and push the branch.
2. Create and push an annotated tag using the same notes (substitute the new version):

   ```bash
   version=1.62.0-sawn.2
   notes=$(python3 scripts/generate-sawn-changelog.py --tag-message "$version") &&
     git tag -a "v$version" -m "$notes" &&
     git push origin "refs/tags/v$version"
   ```

3. The **Build Sawn release** workflow uses the tag-protected `sawn-release` environment to build and sign the four APKs, generate `SHA256SUMS`, attest the assets, and attach them and the bilingual notes to a draft release. Review the draft, then publish it as a stable release and mark it as latest. The app reads GitHub Releases directly; it does not need a separate update manifest.
4. Publishing in GitHub triggers the Telegram job. It uses `TELEGRAM_BOT_TOKEN` (a secret for a bot with channel posting rights) and `TELEGRAM_CHAT_ID` from the `telegram` environment. It posts Arabic notes (English fallback) with direct APK links, or does nothing if either setting is absent. To retry, manually run **Build Sawn release** and supply the published tag; rerunning a successful announcement posts again.

Keep the inherited workflows disabled on GitHub. Sawn does not publish nightlies or deploy APKs by FTP. For the [landing page](https://yshalsager.github.io/sawn/), set **Settings → Pages → Source** to **GitHub Actions**, then run **Publish Sawn site** on `sawn` or push changes to `site/`.

## Building

Follow upstream's [prerequisites and signing instructions](../../BUILDING.md), but
clone this fork and have `python3` on `PATH` for `scripts/generate-sawn-res.py`. It combines the checked-in overlay in `app/src/musicless/res` with branded variants of upstream strings. Do not copy upstream translations into the overlay solely to rename the app. `scripts/build.sh debug` builds debug; `scripts/build.sh release`
builds ARM64, ARMv7 and ARM-only universal release splits. Use
`scripts/build.sh release -PreleaseAbi=x86_64` for a single x86_64 APK.
`releaseAbi` accepts only `arm` (default) and `x86_64`.

AGP's splits DSL is build-wide: splits are enabled for release/nightly or aggregate
`assemble`/`build` requests. Do not mix debug and release tasks if you need the normal
all-ABI debug APK. ARM packaging explicitly excludes non-ARM dependency JNI entries.
Release/nightly jniLibs are compressed and extracted at install time; AGP derives the
manifest setting, with no `extractNativeLibs` override. All outputs share a version code.

`scripts/prepare-apk-assets.py` reads ABI filters from `output-metadata.json`, verifies
the native ABIs and names every output; do not select an arbitrary APK with `find | head`.
`scripts/reproducible-build.sh --verify` compares every split and preserves both sets
on mismatch; pass `-- -PreleaseAbi=x86_64` for x86_64. Release CI verifies APK identity and signatures.
The inherited benchmark scripts default to upstream; set
`APP_ID=com.yshalsager.sawn` to benchmark this fork.

## Implementation and models

Fork-owned code lives in `app/src/main/java/org/schabi/newpipe/player/musicless/`.
`CustomRenderersFactory` wraps the audio sink when enabled. The sink/processor perform
windowed ONNX separation; `App` initializes model state. `MusiclessPlayerHooks` owns
preference listeners, engine restarts and the model-download playback gate. Player,
transport, intent, error, lifecycle and audio-focus hooks preserve intended play/pause
state while the real engine is held. Video UI hooks show download/preparation holds;
settings/dialog hooks wire the toggle. About hooks provide license notices.
Musicless strings are in separate `strings_musicless.xml` files (English and Arabic).

Models download on demand from:
`https://github.com/yshalsager/newtube-musicless/releases/download/musicless-models-v1/`
(`vocals.onnx.gz`, `accompaniment.onnx.gz`, about 36 MB total). SHA-256 of unpacked files:

- vocals: `f6fce89a06c9a98846e1b38e45dcd79ade2c256c3ce11119b33474da726be552`
- accompaniment: `5e3f3048bf2936658a9ab3a9742b2e24765a06cc6c6c7de638aa93ea86330a45`

Downloads resume, verify hashes and persist in no-backup storage. Playback waits until
models are ready rather than leaking unprocessed music. ONNX requires API 24+.
Provenance, licenses and third-party notices live in `app/src/main/assets/musicless/`.

## Merging upstream

Merge, **do not rebase**, upstream tags into `pipe`; then merge `pipe` into the working
fork branch. Enable `git config rerere.enabled true` to reuse conflict resolutions.
After every merge run `./gradlew :app:testDebugUnitTest :app:runCheckstyle` and the
project's ktlint check, build both release ABI targets, and smoke-test music removal.
Record the upstream tag and commit in `UPSTREAM.md`. Keep fork docs here and logic in
`player/musicless/`; leave upstream docs and website untouched. Do not commit signing
keys or local signing changes.

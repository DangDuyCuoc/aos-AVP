# P6-06 Cinema Customization Overlay

Overlay and build automation for customizing **Nova Video Player** (`org.courville.nova`) into **P6-06 Cinema** directly from `DangDuyCuoc/aos-AVP` without creating additional repositories.

## What Is Customized
- **Branding & Icons**: Renames display labels to `P6-06 Cinema` across `donottranslate.xml` and localized `strings.xml`, generates `ic_launcher`, `ic_launcher_round`, adaptive `foreground`/`background`, all `mipmap-*` densities, and Android TV `nova_banner` from `assets/p606_logo_source.jpg`. Preserves `applicationId = "org.courville.nova"`.
- **Pure Black & Gold Theme**: Replaces all legacy Nova blue colors/themes with `#000000` / `#121212` backgrounds, `#D4AF37` / `#F5C518` gold accents, `#F5F5F5` primary text, and `#A0A0A0` secondary text.
- **Dual-Mode Poster Grid**: Sets Movies poster grid as the default phone home view and toggles between Mode 1 (poster + title) and Mode 2 (poster + title + basic info).
- **Streamlined Navigation**: Hides TV Shows, Video Lists, Watched/Recently Played, and duplicate All Videos entries from primary navigation while keeping all databases, playback engine, codecs, SMB, scanner, subtitles, and resume history 100% intact.

## CI/CD
Triggered via `.github/workflows/build-apk.yml` on `push` (`nova`) or `workflow_dispatch`, uploading the signed APK as artifact `P6-06-Cinema-APK`.

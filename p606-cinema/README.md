# P6-06 Cinema Customization Overlay

Overlay and build automation for customizing **Nova Video Player** (`org.courville.nova`) into **P6-06 Cinema** directly from `DangDuyCuoc/aos-AVP` without creating additional repositories.

## What Is Customized
- **Branding & Icons**: Renames display labels to `P6-06 Cinema` across `donottranslate.xml` and localized `strings.xml`, generates `ic_launcher`, `ic_launcher_round`, adaptive `foreground`/`background`, all `mipmap-*` densities, and Android TV `nova_banner` from `assets/p606_logo_source.jpg`. Preserves `applicationId = "org.courville.nova"`.
- **Pure Black & Gold Theme**: Replaces all legacy Nova blue colors/themes with `#000000` / `#121212` backgrounds, `#D4AF37` / `#F5C518` gold accents, `#F5F5F5` primary text, and `#A0A0A0` secondary text.
- **Streamlined Top Bar & Cleaned Settings Drawer**: Removes left hamburger, search icon, sort dropdown, and 3-dot overflow; places fixed `Phim` | `Video Clip` tabs on the top-left and a unified Gold Settings Gear icon on the top-right opening a cleaned drawer containing Network & Files (Internal Storage, SMB, UPnP, Network Shortcuts, Cloud) + Settings + Rescan (Library group, Nova version line, and Help/FAQ removed).
- **Dual Display Modes & One-Tap Play**: Toggles between Mode 1 (Poster Grid) and Mode 2 (Split List on left + Poster & Plot Preview on right). Tapping a poster or title in either mode launches the Player directly (preserving resume bookmarks).
- **Player Enhancements**: Adds a top-bar Screen Rotation button (Landscape / Portrait / Auto) and defensive fallback guards around the bottom-right cutout button and Floating Window / PiP to prevent crashes on restricted ROMs.

## CI/CD
Triggered via `.github/workflows/build-apk.yml` on `push` (`nova`) or `workflow_dispatch`, uploading the signed APK as artifact `P6-06-Cinema-APK`.

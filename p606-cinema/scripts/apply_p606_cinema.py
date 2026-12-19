#!/usr/bin/env python3
"""
Apply P6-06 Cinema branding, Pure Black & Gold theme, dual-mode poster grid,
and streamlined navigation onto the synced aos-Video module.

Strict guarantees:
- Keeps applicationId / package name as "org.courville.nova".
- Does NOT modify video playback engine, codecs, SMB, scanner, database, or background services.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

APP_NAME = "P6-06 Cinema"
REQUIRED_APP_ID = "org.courville.nova"


def replace_exact(path: Path, old: str, new: str, label: str):
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise RuntimeError(f"[P6-06] Pattern not found for {label} in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"[P6-06] Patched {label} in {path.name}")


def copy_overlay(overlay_res: Path, target_res: Path):
    # Remove any legacy raster background_2014 files that would collide with background_2014.xml
    for p in target_res.rglob("background_2014*"):
        if p.suffix.lower() in (".png", ".webp", ".jpg", ".9.png"):
            p.unlink()
            print(f"[P6-06] Removed legacy raster background: {p.relative_to(target_res)}")

    for src in overlay_res.rglob("*"):
        if src.is_file():
            rel = src.relative_to(overlay_res)
            dst = target_res / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            print(f"[P6-06] Installed overlay: res/{rel}")


def patch_manifest(manifest_path: Path):
    text = manifest_path.read_text(encoding="utf-8")
    if 'android:roundIcon=' not in text:
        replace_exact(
            manifest_path,
            'android:icon="@mipmap/ic_launcher"',
            'android:icon="@mipmap/ic_launcher"\n        android:roundIcon="@mipmap/ic_launcher_round"',
            "AndroidManifest roundIcon",
        )
    else:
        text = re.sub(
            r'android:roundIcon="[^"]+"',
            'android:roundIcon="@mipmap/ic_launcher_round"',
            text,
            count=1,
        )
        manifest_path.write_text(text, encoding="utf-8")


def patch_build_gradle(gradle_path: Path):
    text = gradle_path.read_text(encoding="utf-8")
    if f'applicationId = "{REQUIRED_APP_ID}"' not in text:
        raise RuntimeError(f"Expected applicationId = \"{REQUIRED_APP_ID}\" in {gradle_path}")
    text = text.replace(
        'resValue "string", "APP_INFO", "Nova v" + versionName + " (" + applicationId + ")"',
        'resValue "string", "APP_INFO", "P6-06 Cinema v" + versionName + " (" + applicationId + ")"',
    )
    gradle_path.write_text(text, encoding="utf-8")
    print("[P6-06] Updated APP_INFO in build.gradle (applicationId preserved: org.courville.nova)")


def patch_strings(res_dir: Path):
    # 1. donottranslate.xml -> primary app label (@string/nova)
    dnt = res_dir / "values" / "donottranslate.xml"
    text = dnt.read_text(encoding="utf-8")
    text = re.sub(
        r'(<string\s+name="nova"[^>]*>).*?(</string>)',
        rf'\g<1>{APP_NAME}\g<2>',
        text,
    )
    dnt.write_text(text, encoding="utf-8")
    print(f"[P6-06] Set @string/nova = {APP_NAME} in donottranslate.xml")

    # 2. All values*/strings.xml and widget_strings.xml: update user-facing brand strings only
    # Preserve URLs, keys, and format placeholders.
    brand_patterns = [
        (re.compile(r'Nova Video Player'), APP_NAME),
        (re.compile(r'Nova Video WebView'), f"{APP_NAME} WebView"),
        (re.compile(r'Nova Video Database Dump'), f"{APP_NAME} Database Dump"),
        (re.compile(r'Nova Video\b'), APP_NAME),
        (re.compile(r'(?<=<string name="nova">).*?(?=</string>)'), APP_NAME),
    ]
    updated_files = 0
    for xml_file in list(res_dir.glob("values*/strings.xml")) + list(res_dir.glob("values*/widget_strings.xml")):
        orig = xml_file.read_text(encoding="utf-8")
        new = orig
        for pat, repl in brand_patterns:
            new = pat.sub(repl, new)
        if new != orig:
            xml_file.write_text(new, encoding="utf-8")
            updated_files += 1
    print(f"[P6-06] Updated Nova branding strings across {updated_files} localized XML files.")


def patch_styles(res_dir: Path):
    styles = res_dir / "values" / "styles.xml"
    text = styles.read_text(encoding="utf-8")
    text = text.replace("@color/lightblue500", "@color/p606_gold_primary")
    text = text.replace("@color/lightblue400", "@color/p606_gold_bright")
    styles.write_text(text, encoding="utf-8")
    print("[P6-06] Patched styles.xml accent colors to P6-06 Cinema Gold")

    # Patch dimens.xml in-place to optimize phone poster grid without duplicate resource names
    dimens = res_dir / "values" / "dimens.xml"
    if dimens.is_file():
        d_text = dimens.read_text(encoding="utf-8")
        updates = {
            "video_grid_column_width": "114dip",
            "video_grid_poster_width": "124dip",
            "video_grid_poster_height": "186dip",
            "content_grid_vertical_spacing_between_items": "12dip",
            "content_list_left_margin": "10dip",
            "content_list_right_margin": "10dip",
        }
        for key, val in updates.items():
            d_text = re.sub(
                rf'(<dimen\s+name="{key}"[^>]*>).*?(</dimen>)',
                rf'\g<1>{val}\g<2>',
                d_text,
            )
        dimens.write_text(d_text, encoding="utf-8")
        print("[P6-06] Updated phone poster grid dimensions in dimens.xml")

    # Patch widget_colors.xml in-place to avoid duplicate resource error with colors.xml
    wcolors = res_dir / "values" / "widget_colors.xml"
    if wcolors.is_file():
        w_text = wcolors.read_text(encoding="utf-8")
        w_text = re.sub(
            r'(<color\s+name="empty_widget_background_color"[^>]*>).*?(</color>)',
            r'\g<1>#121212\g<2>',
            w_text,
        )
        w_text = re.sub(
            r'(<color\s+name="label_background_color"[^>]*>).*?(</color>)',
            r'\g<1>#CC000000\g<2>',
            w_text,
        )
        wcolors.write_text(w_text, encoding="utf-8")
        print("[P6-06] Updated widget_colors.xml to P6-06 Cinema dark surface")


def patch_theme_manager(video_dir: Path):
    tm = video_dir / "src/main/java/com/archos/mediacenter/video/utils/ThemeManager.java"
    replace_exact(
        tm,
        'return mPrefs.getString(KEY_APP_THEME, THEME_BLUE);',
        'return THEME_BLACK;',
        "ThemeManager default black-gold theme",
    )


def patch_browser_category_video(video_dir: Path):
    bcv = video_dir / "src/main/java/com/archos/mediacenter/video/browser/BrowserCategoryVideo.java"
    # 1. Make Movies poster grid the default home view
    replace_exact(
        bcv,
        'protected int getDefaultId(){return ITEM_ID_RECENTLY_ADDED;}',
        'protected int getDefaultId(){return ITEM_ID_MOVIES;}',
        "BrowserCategoryVideo default home -> ITEM_ID_MOVIES",
    )
    # 2. Streamline navigation menu: hide TV Shows, All Videos (duplicate), Recently Played (watched), Video Lists
    #    Keep Movies, Recently Added, Non-Scraped, plus Folders/SMB/Network/Storage from BrowserCategory.
    #    Do NOT delete any Fragment, Loader, or Database code.
    old_block = """    @Override
    public void setLibraryList(ArrayList<Object> categoryList) {
        ItemData itemData;

        itemData = new ItemData();
        itemData.icon = R.drawable.category_video_movie;
        itemData.text = R.string.movies;
        itemData.id = ITEM_ID_MOVIES;
        categoryList.add(itemData);

        itemData = new ItemData();
        itemData.icon = R.drawable.category_video_tvshow;
        itemData.text = R.string.all_tv_shows;
        itemData.id = ITEM_ID_TV_SHOWS;
        categoryList.add(itemData);

        //ALL VIDEO COLLECTION TABLET/PHONE UI
        itemData = new ItemData();
        itemData.icon = R.drawable.category_video_all;
        itemData.text = R.string.all_videos;
        itemData.id = ITEM_ID_ALL_VIDEOS;
        categoryList.add(itemData);

        itemData = new ItemData();
        itemData.icon = R.drawable.category_video_added;
        itemData.text = LoaderUtils.isSmartRecentlyRows() ? R.string.new_and_unwatched_videos : R.string.recently_added_videos;
        itemData.id = ITEM_ID_RECENTLY_ADDED;
        categoryList.add(itemData);

        itemData = new ItemData();
        itemData.icon = R.drawable.category_video_played;
        itemData.text = LoaderUtils.isSmartRecentlyRows() ? R.string.keep_watching_videos : R.string.recently_played_videos;
        itemData.id = ITEM_ID_RECENTLY_PLAYED;
        categoryList.add(itemData);

        itemData = new ItemData();
        itemData.icon = R.drawable.category_video_played;
        itemData.text = R.string.video_lists;
        itemData.id = ITEM_ID_LISTS;
        categoryList.add(itemData);

        itemData = new ItemData();
        itemData.icon = R.drawable.category_non_scraped_videos;
        itemData.text = R.string.non_scraped_videos;
        itemData.id = ITEM_ID_NON_SCRAPED;
        categoryList.add(itemData);"""

    new_block = """    @Override
    public void setLibraryList(ArrayList<Object> categoryList) {
        ItemData itemData;

        // P6-06 Cinema streamlined home navigation (TV Shows, Video Lists, Watched/Recently Played,
        // and duplicate All Videos entries are hidden from navigation; underlying DB & services remain intact)
        itemData = new ItemData();
        itemData.icon = R.drawable.category_video_movie;
        itemData.text = R.string.movies;
        itemData.id = ITEM_ID_MOVIES;
        categoryList.add(itemData);

        itemData = new ItemData();
        itemData.icon = R.drawable.category_video_added;
        itemData.text = LoaderUtils.isSmartRecentlyRows() ? R.string.new_and_unwatched_videos : R.string.recently_added_videos;
        itemData.id = ITEM_ID_RECENTLY_ADDED;
        categoryList.add(itemData);

        itemData = new ItemData();
        itemData.icon = R.drawable.category_non_scraped_videos;
        itemData.text = R.string.non_scraped_videos;
        itemData.id = ITEM_ID_NON_SCRAPED;
        categoryList.add(itemData);"""

    replace_exact(bcv, old_block, new_block, "BrowserCategoryVideo streamlined setLibraryList")


def patch_browser_dual_grid_mode(video_dir: Path):
    browser = video_dir / "src/main/java/com/archos/mediacenter/video/browser/Browser.java"

    # 1. Toggle MENU_VIEW_MODE cleanly between Mode 1 (VIEW_MODE_GRID_SHORT: poster + title)
    #    and Mode 2 (VIEW_MODE_GRID: poster + title + basic info)
    replace_exact(
        browser,
        """                } else if (item.getItemId() == MENU_VIEW_MODE) {
                    if (mViewMode == VideoUtils.VIEW_MODE_LIST) {
                        applySelectedViewMode(VideoUtils.VIEW_MODE_GRID);
                    } else if (mViewMode == VideoUtils.VIEW_MODE_GRID) {
                        applySelectedViewMode(VideoUtils.VIEW_MODE_DETAILS);
                    } else if (mViewMode == VideoUtils.VIEW_MODE_DETAILS) {
                        applySelectedViewMode(VideoUtils.VIEW_MODE_LIST);
                    }""",
        """                } else if (item.getItemId() == MENU_VIEW_MODE) {
                    if (mViewMode == VideoUtils.VIEW_MODE_GRID_SHORT) {
                        applySelectedViewMode(VideoUtils.VIEW_MODE_GRID);
                    } else {
                        applySelectedViewMode(VideoUtils.VIEW_MODE_GRID_SHORT);
                    }""",
        "Browser dual-mode poster toggle",
    )

    # 2. Persist VIEW_MODE_GRID_SHORT in onPause()
    replace_exact(
        browser,
        'if (mViewMode!= VideoUtils.VIEW_MODE_GRID_SHORT && (viewMode == -1 || viewMode != mViewMode)) {',
        'if (viewMode == -1 || viewMode != mViewMode) {',
        "Browser persist VIEW_MODE_GRID_SHORT",
    )

    # 3. Restore VIEW_MODE_GRID_SHORT in onCreateView() and use grid view for both modes
    replace_exact(
        browser,
        'if(mViewMode== VideoUtils.VIEW_MODE_GRID){',
        'if(mViewMode== VideoUtils.VIEW_MODE_GRID || mViewMode== VideoUtils.VIEW_MODE_GRID_SHORT){',
        "Browser onCreateView grid check",
    )
    replace_exact(
        browser,
        'setViewMode(viewMode!=VideoUtils.VIEW_MODE_GRID_SHORT?viewMode:VideoUtils.VIEW_MODE_GRID);',
        'setViewMode(viewMode);',
        "Browser restore VIEW_MODE_GRID_SHORT",
    )

    # 4. Default view mode -> Mode 1 (poster + title)
    replace_exact(
        browser,
        """    public int getDefaultViewMode() {
        return VideoUtils.VIEW_MODE_LIST;
    }""",
        """    public int getDefaultViewMode() {
        return VideoUtils.VIEW_MODE_GRID_SHORT;
    }""",
        "Browser getDefaultViewMode -> VIEW_MODE_GRID_SHORT",
    )

    # 5. Menu icon reflects the next toggle mode cleanly
    replace_exact(
        browser,
        """    protected int getViewModeMenuIcon(int currentViewMode) {
        if (currentViewMode == VideoUtils.VIEW_MODE_LIST) return R.drawable.ic_menu_poster_mode;
        if (currentViewMode == VideoUtils.VIEW_MODE_GRID) return R.drawable.ic_menu_details_mode2;
        if (currentViewMode == VideoUtils.VIEW_MODE_DETAILS) return R.drawable.ic_menu_list_mode2;
        return 0;
    }""",
        """    protected int getViewModeMenuIcon(int currentViewMode) {
        if (currentViewMode == VideoUtils.VIEW_MODE_GRID_SHORT) return R.drawable.ic_menu_details_mode2;
        return R.drawable.ic_menu_poster_mode;
    }""",
        "Browser getViewModeMenuIcon for dual poster modes",
    )

    # 6. Apply responsive phone poster grid sizing/spacing to BOTH VIEW_MODE_GRID and VIEW_MODE_GRID_SHORT
    replace_exact(
        browser,
        'if (mode == VideoUtils.VIEW_MODE_GRID) {',
        'if (mode == VideoUtils.VIEW_MODE_GRID || mode == VideoUtils.VIEW_MODE_GRID_SHORT) {',
        "Browser responsive phone grid for both poster modes",
    )

    # 7. Also make BrowserByVideoSelection default to Mode 1 (poster + title)
    bbvs = video_dir / "src/main/java/com/archos/mediacenter/video/browser/BrowserByIndexedVideos/BrowserByVideoSelection.java"
    if bbvs.is_file():
        replace_exact(
            bbvs,
            'return VideoUtils.VIEW_MODE_GRID;',
            'return VideoUtils.VIEW_MODE_GRID_SHORT;',
            "BrowserByVideoSelection default -> VIEW_MODE_GRID_SHORT",
        )


def patch_leanback_defaults(video_dir: Path):
    vpc = video_dir / "src/main/java/com/archos/mediacenter/video/utils/VideoPreferencesCommon.java"
    if not vpc.is_file():
        return
    text = vpc.read_text(encoding="utf-8")
    replacements = [
        ("SHOW_LAST_PLAYED_ROW_DEFAULT = true;", "SHOW_LAST_PLAYED_ROW_DEFAULT = false;"),
        ("SHOW_ALL_TV_SHOWS_ROW_DEFAULT = true;", "SHOW_ALL_TV_SHOWS_ROW_DEFAULT = false;"),
        ("SHOW_WATCHING_UP_NEXT_ROW_DEFAULT = true;", "SHOW_WATCHING_UP_NEXT_ROW_DEFAULT = false;"),
        ("SHOW_ALL_MOVIES_ROW_DEFAULT = false;", "SHOW_ALL_MOVIES_ROW_DEFAULT = true;"),
    ]
    changed = 0
    for old, new in replacements:
        if old in text:
            text = text.replace(old, new)
            changed += 1
    vpc.write_text(text, encoding="utf-8")
    print(f"[P6-06] Updated {changed} Leanback default row preferences in VideoPreferencesCommon.java")


def verify(video_dir: Path):
    print("\n=== P6-06 Cinema Self-Verification ===")
    gradle_text = (video_dir / "build.gradle").read_text(encoding="utf-8")
    assert f'applicationId = "{REQUIRED_APP_ID}"' in gradle_text, "applicationId mismatch!"

    manifest_text = (video_dir / "AndroidManifest.xml").read_text(encoding="utf-8")
    assert 'android:label="@string/nova"' in manifest_text, "manifest label mismatch!"
    assert 'android:icon="@mipmap/ic_launcher"' in manifest_text, "manifest icon mismatch!"
    assert 'android:roundIcon="@mipmap/ic_launcher_round"' in manifest_text, "manifest roundIcon missing!"
    assert 'android:banner="@drawable/nova_banner"' in manifest_text, "manifest banner mismatch!"

    dnt_text = (video_dir / "res/values/donottranslate.xml").read_text(encoding="utf-8")
    assert f'<string name="nova">{APP_NAME}</string>' in dnt_text, "donottranslate @string/nova mismatch!"

    for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
        for fname in ("ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png"):
            p = video_dir / f"res/mipmap-{density}/{fname}"
            assert p.is_file(), f"Missing generated icon: {p}"
        b = video_dir / f"res/drawable-{density}/nova_banner.png"
        assert b.is_file(), f"Missing generated banner: {b}"
        # Ensure no legacy webp icons left behind
        for legacy in ("ic_launcher.webp", "nova.webp"):
            assert not (video_dir / f"res/mipmap-{density}/{legacy}").exists(), f"Legacy webp left: {legacy}"

    for f in ("ic_launcher.xml", "ic_launcher_round.xml", "nova.xml"):
        assert (video_dir / f"res/mipmap-anydpi-v26/{f}").is_file(), f"Missing adaptive xml: {f}"

    print("[PASS] applicationId = org.courville.nova")
    print(f"[PASS] App display label = {APP_NAME}")
    print("[PASS] All mipmap-* icons, roundIcon, adaptive icons, and TV banners verified.")
    print("[PASS] Pure Black & Gold theme + Dual-mode poster grid + Streamlined navigation applied.")


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path_to_Video_module>", file=sys.stderr)
        sys.exit(1)

    video_dir = Path(sys.argv[1]).resolve()
    script_dir = Path(__file__).resolve().parent
    p606_root = script_dir.parent
    logo_src = p606_root / "assets" / "p606_logo_source.jpg"
    overlay_res = p606_root / "overlay" / "res"

    # 1. Generate icons from logo
    subprocess.run(
        [sys.executable, str(script_dir / "generate_icons.py"), str(logo_src), str(video_dir)],
        check=True,
    )

    # 2. Copy Pure Black & Gold theme, drawables, adaptive XMLs, and dual-mode grid layouts
    copy_overlay(overlay_res, video_dir / "res")

    # 3. Patch manifest, build.gradle, strings, styles, and Java UI classes
    patch_manifest(video_dir / "AndroidManifest.xml")
    patch_build_gradle(video_dir / "build.gradle")
    patch_strings(video_dir / "res")
    patch_styles(video_dir / "res")
    patch_theme_manager(video_dir)
    patch_browser_category_video(video_dir)
    patch_browser_dual_grid_mode(video_dir)
    patch_leanback_defaults(video_dir)

    # 4. Verify everything
    verify(video_dir)


if __name__ == "__main__":
    main()

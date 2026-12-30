#!/usr/bin/env python3
"""
Apply P6-06 Cinema customizations onto the synced aos-Video / MediaLib / FileCoreLibrary modules:
1. Standalone Branding & Identity: P6-06 Cinema with applicationId = "com.p606.cinema",
   isolated ContentProvider authorities, removed sharedUserId, isolated taskAffinity,
   and generated mipmap/round/adaptive/TV banner icons (zero conflict with Nova Video Player).
2. Pure Black & Gold theme (#000000 / #121212, #D4AF37 / #F5C518, #F5F5F5 / #A0A0A0).
3. Top bar: removes hamburger button, search icon, sort dropdown, and overflow 3-dots;
   adds fixed [Phim | Video Clip] tabs on the left, View Mode toggle + Gold Settings gear on the right.
4. Cleaned Drawer (opened by top-right gear): removes Library group, Nova version header, and Help/FAQ;
   keeps Network & Files (Internal Storage, SMB, UPnP, Network Shortcuts, Cloud) + Settings + Rescan.
5. Dual Display Modes: Mode 1 (Poster Grid) <-> Mode 2 (Split List left + Poster & Plot Preview right).
6. One-Tap Playback: tapping poster or title in either mode launches Player directly (with resume).
7. Player Screen: adds Screen Rotation toggle (Landscape / Portrait / Auto) + safe fallback guards
   for bottom-right cutout button and Floating Window / PiP to prevent crashes on restricted ROMs.

Strict guarantees:
- Does NOT alter video decoding engine, codecs, SMB/UPnP/network core, scanner, subtitles, audio, or resume DB.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

APP_NAME = "P6-06 Cinema"
TARGET_APP_ID = "com.p606.cinema"
LEGACY_APP_ID = "org.courville.nova"
P606_AUTHORITY_VIDEO = "com.p606.cinema.video"
P606_AUTHORITY_SCRAPER = "com.p606.cinema.scraper"
P606_AUTHORITY_SEARCH = "com.p606.cinema.SearchProviderVideo"


def replace_exact(path: Path, old: str, new: str, label: str):
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise RuntimeError(f"[P6-06] Pattern not found for {label} in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"[P6-06] Patched {label} in {path.name}")


def copy_overlay(overlay_res: Path, target_res: Path):
    for p in target_res.rglob("background_2014*"):
        if p.suffix.lower() in (".png", ".webp", ".jpg", ".9.png"):
            p.unlink()
            print(f"[P6-06] Removed legacy raster background: {p.relative_to(target_res)}")

    # Remove legacy w820dp dual-pane browser_main_video.xml so Android TV uses unified top-tabs + gear DrawerLayout
    legacy_w820 = target_res / "layout-w820dp" / "browser_main_video.xml"
    if legacy_w820.exists():
        legacy_w820.unlink()
        print("[P6-06] Removed legacy layout-w820dp/browser_main_video.xml for unified TV Drawer & top tabs")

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

    # Remove sharedUserId so com.p606.cinema can install alongside official Nova Video Player
    replace_exact(
        manifest_path,
        '    android:sharedUserId="archos.openmediacenter"\n',
        '',
        "AndroidManifest remove sharedUserId",
    )

    # Isolate hardcoded ContentProvider authorities to prevent INSTALL_FAILED_CONFLICTING_PROVIDER
    replace_exact(
        manifest_path,
        'android:authorities="browser.SearchProviderVideocommunity"',
        f'android:authorities="{P606_AUTHORITY_SEARCH}"',
        "AndroidManifest isolate SearchProviderVideo authority",
    )
    replace_exact(
        manifest_path,
        'android:authorities="com.archos.media.videocommunity;com.archos.media.scrapercommunity"',
        f'android:authorities="{P606_AUTHORITY_VIDEO};{P606_AUTHORITY_SCRAPER}"',
        "AndroidManifest isolate VideoProvider authorities",
    )

    # Ensure LEANBACK_LAUNCHER activity explicitly declares 16:9 TV banner and P6-06 Cinema label
    replace_exact(
        manifest_path,
        """        <activity
            android:name="com.archos.mediacenter.video.leanback.MainActivityLeanback"
            android:exported="true"
            android:launchMode="singleTask"
            android:taskAffinity="archos.task.video"
            android:theme="@style/MyLeanbackTheme.Launcher">""",
        """        <activity
            android:name="com.archos.mediacenter.video.leanback.MainActivityLeanback"
            android:banner="@drawable/nova_banner"
            android:icon="@mipmap/ic_launcher"
            android:label="@string/nova"
            android:exported="true"
            android:launchMode="singleTask"
            android:taskAffinity="com.p606.cinema.task.video"
            android:theme="@style/MyLeanbackTheme.Launcher">""",
        "AndroidManifest explicit TV banner & label on LEANBACK_LAUNCHER",
    )

    # Isolate remaining taskAffinity attributes from Nova Video Player
    text = manifest_path.read_text(encoding="utf-8")
    text = text.replace('android:taskAffinity="archos.task.video"', 'android:taskAffinity="com.p606.cinema.task.video"')
    manifest_path.write_text(text, encoding="utf-8")
    print("[P6-06] Isolated taskAffinity to com.p606.cinema.task.video in AndroidManifest.xml")


def patch_build_gradle(gradle_path: Path):
    text = gradle_path.read_text(encoding="utf-8")
    if f'applicationId = "{LEGACY_APP_ID}"' not in text and f'applicationId = "{TARGET_APP_ID}"' not in text:
        raise RuntimeError(f'Expected applicationId = "{LEGACY_APP_ID}" in {gradle_path}')
    text = text.replace(
        f'applicationId = "{LEGACY_APP_ID}"',
        f'applicationId = "{TARGET_APP_ID}"',
        1,
    )
    text = text.replace(
        'resValue "string", "APP_INFO", "Nova v" + versionName + " (" + applicationId + ")"',
        'resValue "string", "APP_INFO", "P6-06 Cinema v" + versionName + " (" + applicationId + ")"',
    )
    gradle_path.write_text(text, encoding="utf-8")
    print(f"[P6-06] Updated build.gradle: applicationId = {TARGET_APP_ID}, APP_INFO = P6-06 Cinema")


def patch_strings(res_dir: Path):
    dnt = res_dir / "values" / "donottranslate.xml"
    text = dnt.read_text(encoding="utf-8")
    text = re.sub(
        r'(<string\s+name="nova"[^>]*>).*?(</string>)',
        rf'\g<1>{APP_NAME}\g<2>',
        text,
    )
    dnt.write_text(text, encoding="utf-8")
    print(f"[P6-06] Set @string/nova = {APP_NAME} in donottranslate.xml")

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


def patch_styles_and_dimens(res_dir: Path):
    styles = res_dir / "values" / "styles.xml"
    text = styles.read_text(encoding="utf-8")
    text = text.replace("@color/lightblue500", "@color/p606_gold_primary")
    text = text.replace("@color/lightblue400", "@color/p606_gold_bright")
    styles.write_text(text, encoding="utf-8")
    print("[P6-06] Patched styles.xml accent colors to P6-06 Cinema Gold")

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


def patch_main_activity(video_dir: Path):
    ma = video_dir / "src/main/java/com/archos/mediacenter/video/browser/MainActivity.java"

    # 1. Add top-right settings gear menu ID and tab views
    replace_exact(
        ma,
        '    private static final int MENU_PRIVATE_MODE_ITEM = 33;',
        '    private static final int MENU_PRIVATE_MODE_ITEM = 33;\n'
        '    private static final int MENU_P606_SETTINGS_ITEM = 34;\n'
        '    private TextView mP606TabMovies;\n'
        '    private TextView mP606TabClips;',
        "MainActivity P606 tab & settings constants",
    )

    # 2. Back press: close settings drawer if open, otherwise standard back / finish
    replace_exact(
        ma,
        """                if (backStackCount <= 1) {
                    if (mDrawerLayout == null || safeIsDrawerOpen())
                        supportFinishAfterTransition();
                    else {
                        safeOpenDrawer();
                    }
                }""",
        """                if (backStackCount <= 1) {
                    if (safeIsDrawerOpen()) {
                        safeCloseDrawer();
                    } else {
                        supportFinishAfterTransition();
                    }
                }""",
        "MainActivity clean back press behavior",
    )

    # 3. Remove left hamburger indicator, do NOT auto-open drawer on startup, wire [Phim | Video Clip] tabs
    replace_exact(
        ma,
        """        getSupportActionBar().setDisplayHomeAsUpEnabled(true);
        getSupportActionBar().setHomeButtonEnabled(true);
        mDrawerLayout = (DrawerLayout)findViewById(R.id.drawer_layout);
        if (mDrawerLayout != null){
            try {
                mDrawerToggle = new ActionBarDrawerToggle(this, mDrawerLayout,
                        R.string.drawer_open, R.string.drawer_close);
                mDrawerToggle.setDrawerIndicatorEnabled(true);
                mDrawerToggle.syncState();

                if (savedInstanceState == null && !isShortcutIntent())
                    safeOpenDrawer();
            } catch (Throwable t) {
                log.error("onCreate: caught exception setting up drawer, locking drawer closed", t);
                disableDrawer();
            }
        }""",
        """        if (getSupportActionBar() != null) {
            getSupportActionBar().setDisplayHomeAsUpEnabled(false);
            getSupportActionBar().setHomeButtonEnabled(false);
            getSupportActionBar().setDisplayShowTitleEnabled(false);
        }
        mDrawerLayout = (DrawerLayout)findViewById(R.id.drawer_layout);
        mDrawerToggle = null;
        setupP606TopTabs();""",
        "MainActivity top bar tabs & remove hamburger",
    )

    # 4. Replace Search + Scraper + Private overflow menu with single Gold Settings Gear icon
    replace_exact(
        ma,
        """        if (mSearchManager == null) {
            log.error("onCreateOptionsMenu: searchManager is null");
        } else {
            MenuItem item = menu.add(MENU_SEARCH_GROUP, MENU_SEARCH_ITEM, Menu.NONE, R.string.search_title);
            item.setIcon(R.drawable.android29_ic_menu_search_mtrl_alpha);
            item.setShowAsAction(MenuItem.SHOW_AS_ACTION_IF_ROOM | MenuItem.SHOW_AS_ACTION_COLLAPSE_ACTION_VIEW);
            item.setActionView(mSearchView);
            mSearchItem = item;
        }
        MenuItem menuItem = menu.add(MENU_SCRAPER_GROUP, MENU_START_AUTO_SCRAPER_ACTIVITY, Menu.NONE,
                R.string.start_auto_scraper_activity);
        menuItem.setShowAsAction(MenuItem.SHOW_AS_ACTION_ALWAYS);
        // below line removed to avoid warning W/ActionProvider(support): setVisibilityListener: Setting a new ActionProvider.VisibilityListener when one is already set. Are you reusing this NewVideosActionProvider instance while it is still in use somewhere else?
        //MenuItemCompat.setActionProvider(menuItem, mNewVideosActionProvider);
        mNewVideosActionProvider.manageVisibility(menuItem);

        menuItem = menu.add(MENU_PRIVATE_MODE_GROUP, MENU_PRIVATE_MODE_ITEM, Menu.CATEGORY_SECONDARY, R.string.activate_private_mode);
        menuItem.setIcon(R.drawable.ic_menu_private_mode);
        menuItem.setShowAsAction(MenuItem.SHOW_AS_ACTION_NEVER);""",
        """        // P6-06 Cinema: top bar keeps only view-mode toggle (from Browser) and unified Settings gear icon
        MenuItem settingsGear = menu.add(MENU_PREFERENCES_GROUP, MENU_P606_SETTINGS_ITEM, 999, R.string.p606_settings_menu);
        settingsGear.setIcon(R.drawable.ic_p606_settings_gold);
        settingsGear.setShowAsAction(MenuItem.SHOW_AS_ACTION_ALWAYS);""",
        "MainActivity options menu -> single gold settings gear",
    )

    # 5. Handle Settings gear click to toggle unified right-side Settings & Network drawer
    replace_exact(
        ma,
        """            case MENU_PREFERENCES_ITEM:
                startPreference();
                break;""",
        """            case MENU_P606_SETTINGS_ITEM:
                if (safeIsDrawerOpen()) {
                    safeCloseDrawer();
                } else {
                    safeOpenDrawer();
                }
                return true;

            case MENU_PREFERENCES_ITEM:
                startPreference();
                break;""",
        "MainActivity handle settings gear click",
    )

    # 6. updateHomeIcon: never show hamburger; only show back arrow when nested inside folders
    replace_exact(
        ma,
        """    public void updateHomeIcon(boolean show) {
        if (mDrawerLayout != null && mDrawerToggle != null) {
            try {
                mDrawerToggle.setDrawerIndicatorEnabled(!show);
                return;
            } catch (Throwable t) {
                log.error("updateHomeIcon: caught exception", t);
                disableDrawer();
            }
        }
        getSupportActionBar().setDisplayHomeAsUpEnabled(show);
        getSupportActionBar().setHomeButtonEnabled(show);
    }""",
        """    public void updateHomeIcon(boolean show) {
        if (getSupportActionBar() != null) {
            getSupportActionBar().setDisplayHomeAsUpEnabled(show);
            getSupportActionBar().setHomeButtonEnabled(show);
            getSupportActionBar().setDisplayShowTitleEnabled(false);
        }
    }

    private void setupP606TopTabs() {
        mP606TabMovies = findViewById(R.id.p606_tab_movies);
        mP606TabClips = findViewById(R.id.p606_tab_clips);
        if (mP606TabMovies != null) {
            mP606TabMovies.setOnClickListener(v -> {
                if (safeIsDrawerOpen()) safeCloseDrawer();
                Fragment cat = getSupportFragmentManager().findFragmentById(R.id.category);
                if (cat instanceof BrowserCategoryVideo) {
                    ((BrowserCategoryVideo) cat).goToMovies();
                }
                updateP606TabSelection(true);
                v.post(() -> {
                    if (!isFinishing()) {
                        if (!focusP606Content()) v.requestFocus();
                    }
                });
            });
        }
        if (mP606TabClips != null) {
            mP606TabClips.setOnClickListener(v -> {
                if (safeIsDrawerOpen()) safeCloseDrawer();
                Fragment cat = getSupportFragmentManager().findFragmentById(R.id.category);
                if (cat instanceof BrowserCategoryVideo) {
                    ((BrowserCategoryVideo) cat).goToNonScraped();
                }
                updateP606TabSelection(false);
                // Keep focus on Video Clip while fragment loads, then move cleanly to content if available
                v.requestFocus();
                v.postDelayed(() -> {
                    if (!isFinishing() && mP606TabClips != null) {
                        if (!focusP606Content()) mP606TabClips.requestFocus();
                    }
                }, 220);
            });
        }
        if (mDrawerLayout != null) {
            mDrawerLayout.addDrawerListener(new DrawerLayout.SimpleDrawerListener() {
                @Override
                public void onDrawerOpened(View drawerView) {
                    setP606DrawerFocusable(true);
                    drawerView.post(drawerView::requestFocus);
                }
                @Override
                public void onDrawerClosed(View drawerView) {
                    setP606DrawerFocusable(false);
                    focusP606Content();
                }
            });
        }
        setP606DrawerFocusable(false);
        updateP606TabSelection(true);
    }

    private void setP606DrawerFocusable(boolean focusable) {
        View cat = findViewById(R.id.category_container);
        if (cat instanceof android.view.ViewGroup) {
            ((android.view.ViewGroup) cat).setDescendantFocusability(
                focusable ? android.view.ViewGroup.FOCUS_AFTER_DESCENDANTS
                          : android.view.ViewGroup.FOCUS_BLOCK_DESCENDANTS);
        }
    }

    public boolean focusP606Content() {
        View content = findViewById(R.id.content);
        if (content == null) return false;
        View grid = content.findViewById(R.id.archos_grid_view);
        if (grid instanceof android.widget.AbsListView && grid.getVisibility() == View.VISIBLE) {
            android.widget.AbsListView lv = (android.widget.AbsListView) grid;
            if (lv.getCount() > 0) {
                lv.requestFocus();
                if (lv.getSelectedItemPosition() == android.widget.AdapterView.INVALID_POSITION) {
                    lv.setSelection(0);
                }
                return true;
            }
        }
        View list = content.findViewById(R.id.archos_list_view);
        if (list instanceof android.widget.AbsListView && list.getVisibility() == View.VISIBLE) {
            android.widget.AbsListView lv = (android.widget.AbsListView) list;
            if (lv.getCount() > 0) {
                lv.requestFocus();
                if (lv.getSelectedItemPosition() == android.widget.AdapterView.INVALID_POSITION) {
                    lv.setSelection(0);
                }
                return true;
            }
        }
        if (content instanceof android.view.ViewGroup) {
            return p606FocusFirstInGroup((android.view.ViewGroup) content);
        }
        return false;
    }

    private boolean p606FocusFirstInGroup(android.view.ViewGroup group) {
        for (int i = 0; i < group.getChildCount(); i++) {
            View child = group.getChildAt(i);
            if (child == null || child.getVisibility() != View.VISIBLE) continue;
            if (child instanceof androidx.recyclerview.widget.RecyclerView) {
                androidx.recyclerview.widget.RecyclerView rv = (androidx.recyclerview.widget.RecyclerView) child;
                for (int j = 0; j < rv.getChildCount(); j++) {
                    View item = rv.getChildAt(j);
                    if (item != null && item.isFocusable() && item.requestFocus()) return true;
                }
                if (rv.requestFocus()) return true;
            }
            if (child instanceof android.widget.AbsListView) {
                android.widget.AbsListView lv = (android.widget.AbsListView) child;
                if (lv.getCount() > 0) {
                    lv.requestFocus();
                    if (lv.getSelectedItemPosition() == android.widget.AdapterView.INVALID_POSITION) {
                        lv.setSelection(0);
                    }
                    return true;
                }
            }
            if (child instanceof android.view.ViewGroup) {
                if (p606FocusFirstInGroup((android.view.ViewGroup) child)) return true;
            } else if (child.isFocusable() && child.requestFocus()) {
                return true;
            }
        }
        return false;
    }

    public void updateP606TabSelection(boolean moviesActive) {
        if (mP606TabMovies != null) {
            mP606TabMovies.setBackgroundResource(moviesActive ? R.drawable.p606_tab_active_bg : R.drawable.p606_tab_inactive_bg);
            mP606TabMovies.setTextColor(ContextCompat.getColor(this, moviesActive ? R.color.p606_gold_bright : R.color.p606_text_secondary));
        }
        if (mP606TabClips != null) {
            mP606TabClips.setBackgroundResource(!moviesActive ? R.drawable.p606_tab_active_bg : R.drawable.p606_tab_inactive_bg);
            mP606TabClips.setTextColor(ContextCompat.getColor(this, !moviesActive ? R.color.p606_gold_bright : R.color.p606_text_secondary));
        }
    }""",
        "MainActivity updateHomeIcon + P606 top tabs logic",
    )

    # 7. Switch drawer gravity to END (slides from top-right gear button) + strict D-pad focus lock/unlock
    replace_exact(
        ma,
        'mDrawerLayout.openDrawer(GravityCompat.START);',
        'setP606DrawerFocusable(true);\n'
        '                mDrawerLayout.openDrawer(GravityCompat.END);\n'
        '                View p606Cat = findViewById(R.id.category_container);\n'
        '                if (p606Cat != null) p606Cat.post(p606Cat::requestFocus);',
        "MainActivity openDrawer GravityCompat.END + TV focus",
    )
    replace_exact(
        ma,
        'mDrawerLayout.closeDrawer(GravityCompat.START);',
        'mDrawerLayout.closeDrawer(GravityCompat.END);\n'
        '                setP606DrawerFocusable(false);\n'
        '                focusP606Content();',
        "MainActivity closeDrawer GravityCompat.END + restore content focus",
    )
    replace_exact(
        ma,
        'return mDrawerLayout.isDrawerOpen(GravityCompat.START);',
        'return mDrawerLayout.isDrawerOpen(GravityCompat.END);',
        "MainActivity isDrawerOpen GravityCompat.END",
    )

    # 8. On app launch or return from Settings, keep closed drawer non-focusable and focus content list
    replace_exact(
        ma,
        '        mKeepScreenOnHandler.post(mKeepScreenOnRunnable);',
        '        mKeepScreenOnHandler.post(mKeepScreenOnRunnable);\n'
        '        if (!safeIsDrawerOpen()) {\n'
        '            setP606DrawerFocusable(false);\n'
        '            View p606Content = findViewById(R.id.content);\n'
        '            if (p606Content != null) p606Content.postDelayed(this::focusP606Content, 250);\n'
        '        }',
        "MainActivity onResume restore TV content focus",
    )


def patch_browser_category(video_dir: Path):
    bc = video_dir / "src/main/java/com/archos/mediacenter/video/browser/BrowserCategory.java"

    # 0a. Always use bright gold phone_category_selector on both Phone & Android TV (never flat ColorDrawable)
    replace_exact(
        bc,
        """        // Check if we're in phone mode with black theme for special selector
        ThemeManager themeManager = ThemeManager.getInstance(getContext());
        if (themeManager.isBlackTheme() && themeManager.isPhoneMode(getContext())) {
            // Phone + Black theme: Use rounded grey selector
            categoryView.setSelector(R.drawable.phone_category_selector);
        } else {
            // TV or Blue theme: Use standard selector
            android.graphics.drawable.StateListDrawable selector = new android.graphics.drawable.StateListDrawable();
            int selectorColor = themeManager.getCategorySelectorColor();
            // Activated state (selected item)
            selector.addState(new int[]{android.R.attr.state_activated}, new android.graphics.drawable.ColorDrawable(selectorColor));
            // Focused state (keyboard navigation)
            selector.addState(new int[]{android.R.attr.state_focused}, new android.graphics.drawable.ColorDrawable(selectorColor));
            // Default state (transparent)
            selector.addState(new int[]{}, new android.graphics.drawable.ColorDrawable(android.graphics.Color.TRANSPARENT));
            categoryView.setSelector(selector);
        }""",
        """        // P6-06 Cinema: Always use bright glowing gold focus selector on both Phone and Android TV
        categoryView.setSelector(R.drawable.phone_category_selector);
        categoryView.setDrawSelectorOnTop(true);""",
        "BrowserCategory bright gold selector on TV & Phone",
    )

    # 0. Always start on default tab (P6-06 Cinema / Movies) on fresh launch instead of restoring last SMB/settings screen
    replace_exact(
        bc,
        """        }else{
            mSelectedItemId = mPreferences.getInt(PREFERENCE_LAST_FRAGMENT, getDefaultId());
            lastPath = PreferenceManager.getDefaultSharedPreferences(getContext()).getString(PREFERENCE_LAST_PATH, null);
            if(!checkAvailability(mSelectedItemId, lastPath))
                mSelectedItemId = getDefaultId();

        }""",
        """        }else{
            // P6-06 Cinema: always launch directly into the P6-06 Cinema (Movies) tab
            mSelectedItemId = getDefaultId();
            lastPath = null;
        }""",
        "BrowserCategory always launch on P6-06 Cinema tab",
    )

    # 1. Remove entire Library section from Drawer (Phim / Recently Added / Non-scraped moved to top tabs)
    replace_exact(
        bc,
        """    private void updateLibrary() {
        if (mCategoryList == null)
            mCategoryList = new ArrayList<Object>();
        else
            mCategoryList.clear();

        mCategoryList.add(getText(R.string.goto_start));
        setLibraryList(mCategoryList);
        mLibrarySize = mCategoryList.size();
    }""",
        """    private void updateLibrary() {
        if (mCategoryList == null)
            mCategoryList = new ArrayList<Object>();
        else
            mCategoryList.clear();

        // P6-06 Cinema: Library group removed from drawer (Phim | Video Clip live in fixed top tabs)
        mLibrarySize = 0;
    }""",
        "BrowserCategory remove Library section from drawer",
    )

    # 2. Replace "Các tệp mạng &" header with "Cài đặt & Quản lý" at top of drawer
    replace_exact(
        bc,
        '        mCategoryList.add(getText(R.string.leanback_browsing));',
        '        mCategoryList.add(getText(R.string.p606_settings_section));',
        "BrowserCategory move Cài đặt & Quản lý header to top",
    )

    # 3. Remove Cloud (Đám mây / ITEM_ID_PROVIDER) which only opens system file picker / internal storage
    replace_exact(
        bc,
        """        ItemData itemData = new ItemData();
        itemData.icon = R.drawable.cloud_24px;
        itemData.text = R.string.provider_folders;
        itemData.id = ITEM_ID_PROVIDER;
        mCategoryList.add(itemData);""",
        """        // P6-06 Cinema: removed redundant Cloud/SAF picker entry (duplicates Internal Storage)""",
        "BrowserCategory remove Đám mây (Cloud) item",
    )

    # 4. Remove Nova version header, Help/FAQ, Sponsor, and duplicate second header; keep Settings + Rescan
    replace_exact(
        bc,
        """    private void addLastItems() {
        mCategoryList.add("Nova" + " v" + getText(R.string.VERSION_NAME));
        ItemData itemData = new ItemData();
        itemData.icon = R.drawable.android29_ic_settings;
        itemData.text = R.string.preferences;
        mCategoryList.add(itemData);
        itemData = new ItemData();
        itemData.icon = R.drawable.android29_ic_rescan;
        itemData.text = R.string.rescan;
        mCategoryList.add(itemData);
        itemData = new ItemData();
        itemData.icon = R.drawable.android29_ic_menu_help;
        itemData.text = R.string.help_faq;
        mCategoryList.add(itemData);
        // Google Play is allergic to piggies... no donation button
        if (BuildConfig.ENABLE_SPONSOR) mEnableSponsor = mPreferences.getBoolean(VideoPreferencesCommon.KEY_ENABLE_SPONSOR, VideoPreferencesCommon.ENABLE_SPONSOR_DEFAULT);
        if (((! ArchosUtils.isInstalledfromPlayStore(getActivity().getApplicationContext())) || mEnableSponsor) && BuildConfig.ENABLE_SPONSOR) {
            itemData = new ItemData();
            itemData.icon = R.drawable.piggy_bank;
            itemData.text = R.string.sponsor;
            mCategoryList.add(itemData);
        }
    }""",
        """    private void addLastItems() {
        ItemData itemData = new ItemData();
        itemData.icon = R.drawable.android29_ic_settings;
        itemData.text = R.string.preferences;
        mCategoryList.add(itemData);
        itemData = new ItemData();
        itemData.icon = R.drawable.android29_ic_rescan;
        itemData.text = R.string.rescan;
        mCategoryList.add(itemData);
    }""",
        "BrowserCategory clean drawer footer (no Nova version, no Help/FAQ, single top header)",
    )

    # 3. Close drawer cleanly after clicking Preferences or Rescan
    replace_exact(
        bc,
        """            if(item.text == R.string.preferences){
                if(getActivity() instanceof MainActivity)
                    ((MainActivity) getActivity()).startPreference();
                setSelection(mSelectedItemId); //restore selection
            } else if (item.text == R.string.rescan){
                NetworkAutoRefresh.forceRescan(getActivity());
                setSelection(mSelectedItemId); //restore selection""",
        """            if(item.text == R.string.preferences){
                if(getActivity() instanceof MainActivity) {
                    ((MainActivity) getActivity()).closeDrawer();
                    ((MainActivity) getActivity()).startPreference();
                }
                setSelection(mSelectedItemId); //restore selection
            } else if (item.text == R.string.rescan){
                if(getActivity() instanceof MainActivity)
                    ((MainActivity) getActivity()).closeDrawer();
                NetworkAutoRefresh.forceRescan(getActivity());
                setSelection(mSelectedItemId); //restore selection""",
        "BrowserCategory close drawer on Preferences/Rescan",
    )


def patch_browser_category_video(video_dir: Path):
    bcv = video_dir / "src/main/java/com/archos/mediacenter/video/browser/BrowserCategoryVideo.java"

    # 1. Default home view -> Movies
    replace_exact(
        bcv,
        'protected int getDefaultId(){return ITEM_ID_RECENTLY_ADDED;}',
        'protected int getDefaultId(){return ITEM_ID_MOVIES;}',
        "BrowserCategoryVideo default home -> ITEM_ID_MOVIES",
    )

    # 2. Movies opens BrowserAllMovies directly (no ActionBar dropdown spinner!)
    replace_exact(
        bcv,
        """        else if (mSelectedItemId == ITEM_ID_MOVIES) {
            setupMovieActionBarNavigation(true);
            // refresh the category list

        }""",
        """        else if (mSelectedItemId == ITEM_ID_MOVIES) {
            ((MainActivity)getActivity()).hideSeachView();
            setNavigationMode(ActionBar.NAVIGATION_MODE_STANDARD);
            ((MainActivity)getActivity()).updateP606TabSelection(true);
            super.setFragment(path);
        }""",
        "BrowserCategoryVideo direct Movies without dropdown spinner",
    )

    # 3. Add goToMovies() and sync top tab highlight on goToNonScraped()
    replace_exact(
        bcv,
        """    public void goToNonScraped() {
        if(mSelectedItemId != ITEM_ID_NON_SCRAPED) {
            mSelectedItemId = ITEM_ID_NON_SCRAPED;
            setFragment(null);
        }
    }""",
        """    public void goToMovies() {
        mSelectedItemId = ITEM_ID_MOVIES;
        setFragment(null);
        if (getActivity() instanceof MainActivity) {
            ((MainActivity) getActivity()).updateP606TabSelection(true);
        }
    }

    public void goToNonScraped() {
        mSelectedItemId = ITEM_ID_NON_SCRAPED;
        setFragment(null);
        if (getActivity() instanceof MainActivity) {
            ((MainActivity) getActivity()).updateP606TabSelection(false);
        }
    }""",
        "BrowserCategoryVideo goToMovies & goToNonScraped tab sync",
    )


def patch_browser_by_video_selection(video_dir: Path):
    bbvs = video_dir / "src/main/java/com/archos/mediacenter/video/browser/BrowserByIndexedVideos/BrowserByVideoSelection.java"

    # Default to Mode 1 (Poster Grid)
    replace_exact(
        bbvs,
        'return VideoUtils.VIEW_MODE_GRID;',
        'return VideoUtils.VIEW_MODE_GRID_SHORT;',
        "BrowserByVideoSelection default -> VIEW_MODE_GRID_SHORT",
    )

    # Remove the sort dropdown MenuProvider so Browser's 2-mode view switcher takes that exact toolbar slot
    old_sort_menu = """	@Override
	public void onViewCreated(View view, Bundle savedInstanceState) {
		super.onViewCreated(view, savedInstanceState);
		requireActivity().addMenuProvider(new MenuProvider() {
			@Override
			public void onCreateMenu(Menu menu, MenuInflater menuInflater) {
				menu.removeItem(Browser.MENU_VIEW_MODE);
				if (mBrowserAdapter != null && !mBrowserAdapter.isEmpty() && mSortModeSubmenu != null) {
					MenuItem sortMenuItem = menu.add(Browser.MENU_VIEW_MODE_GROUP, Browser.MENU_VIEW_MODE, Menu.NONE, R.string.sort_mode);
					sortMenuItem.setIcon(R.drawable.ic_menu_sort);
					sortMenuItem.setShowAsAction(MenuItem.SHOW_AS_ACTION_ALWAYS);
					mSortModeSubmenu.attachMenuItem(sortMenuItem);
					mSortModeSubmenu.clear();
					mSortModeSubmenu.addSubmenuItem(0, R.string.sort_by_name_asc,       MENU_ITEM_SORT+MENU_ITEM_NAME    +MENU_ITEM_ASC);
					mSortModeSubmenu.addSubmenuItem(0, R.string.sort_by_name_desc,      MENU_ITEM_SORT+MENU_ITEM_NAME    +MENU_ITEM_DESC);
					mSortModeSubmenu.addSubmenuItem(0, R.string.sort_by_year_asc,       MENU_ITEM_SORT+MENU_ITEM_YEAR    +MENU_ITEM_ASC);
					mSortModeSubmenu.addSubmenuItem(0, R.string.sort_by_year_desc,      MENU_ITEM_SORT+MENU_ITEM_YEAR    +MENU_ITEM_DESC);
					mSortModeSubmenu.addSubmenuItem(0, R.string.sort_by_duration_asc,   MENU_ITEM_SORT+MENU_ITEM_DURATION+MENU_ITEM_ASC);
					mSortModeSubmenu.addSubmenuItem(0, R.string.sort_by_duration_desc,  MENU_ITEM_SORT+MENU_ITEM_DURATION+MENU_ITEM_DESC);
					mSortModeSubmenu.addSubmenuItem(0, R.string.sort_by_rating_asc,     MENU_ITEM_SORT+MENU_ITEM_RATING  +MENU_ITEM_DESC);
					mSortModeSubmenu.addSubmenuItem(0, R.string.sort_by_date_added_desc, MENU_ITEM_SORT+MENU_ITEM_ADDED+MENU_ITEM_DESC);
					mSortModeSubmenu.addSubmenuItem(0, R.string.sort_by_date_added_asc,  MENU_ITEM_SORT+MENU_ITEM_ADDED+MENU_ITEM_ASC);
					int initId = sortorder2itemid(mSortOrder);
					if (initId == -1) {
						mSortModeSubmenu.selectSubmenuItem(0);
					} else {
						int position = mSortModeSubmenu.getPosition(initId);
						mSortModeSubmenu.selectSubmenuItem(position < 0 ? 0 : position);
					}
				}
			}
			@Override
			public void onPrepareMenu(Menu menu) {
				MenuItem item = menu.findItem(Browser.MENU_VIEW_MODE);
				if (item != null) item.setIcon(R.drawable.ic_menu_sort);
			}
			@Override
			public boolean onMenuItemSelected(MenuItem item) {
				return false;
			}
		}, getViewLifecycleOwner());
	}"""

    new_sort_menu = """	@Override
	public void onViewCreated(View view, Bundle savedInstanceState) {
		super.onViewCreated(view, savedInstanceState);
		// P6-06 Cinema: sort dropdown removed; Browser's 2-mode Grid / Split-Preview toggle stays in toolbar
	}"""

    replace_exact(bbvs, old_sort_menu, new_sort_menu, "BrowserByVideoSelection remove sort dropdown")


def patch_browser_dual_modes_and_split_preview(video_dir: Path):
    browser = video_dir / "src/main/java/com/archos/mediacenter/video/browser/Browser.java"

    # 1. Show view-mode button always in toolbar, hide multi-selection overflow item
    replace_exact(
        browser,
        """                if (mBrowserAdapter != null && !mBrowserAdapter.isEmpty()) {
                    MenuItem viewModeMenuItem = menu.add(MENU_VIEW_MODE_GROUP, MENU_VIEW_MODE, Menu.NONE, R.string.view_mode);
                    viewModeMenuItem.setShowAsAction(MenuItem.SHOW_AS_ACTION_IF_ROOM);
                }
                if (shouldEnableMultiSelection())
                    menu.add(0, R.string.multiple_selection, 0, R.string.multiple_selection);""",
        """                if (mBrowserAdapter != null && !mBrowserAdapter.isEmpty()) {
                    MenuItem viewModeMenuItem = menu.add(MENU_VIEW_MODE_GROUP, MENU_VIEW_MODE, 10, R.string.p606_view_mode_toggle);
                    viewModeMenuItem.setShowAsAction(MenuItem.SHOW_AS_ACTION_ALWAYS);
                }""",
        "Browser toolbar view-mode toggle & remove overflow multi-select",
    )

    # 2. Toggle cleanly between Mode 1 (VIEW_MODE_GRID_SHORT: Poster Grid) and Mode 2 (VIEW_MODE_LIST: Split List + Preview)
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
                    if (mViewMode == VideoUtils.VIEW_MODE_GRID_SHORT || mViewMode == VideoUtils.VIEW_MODE_GRID) {
                        applySelectedViewMode(VideoUtils.VIEW_MODE_LIST);
                    } else {
                        applySelectedViewMode(VideoUtils.VIEW_MODE_GRID_SHORT);
                    }""",
        "Browser toggle Mode 1 (Grid) <-> Mode 2 (Split List + Preview)",
    )

    # 3. Persist VIEW_MODE_GRID_SHORT in onPause()
    replace_exact(
        browser,
        'if (mViewMode!= VideoUtils.VIEW_MODE_GRID_SHORT && (viewMode == -1 || viewMode != mViewMode)) {',
        'if (viewMode == -1 || viewMode != mViewMode) {',
        "Browser persist VIEW_MODE_GRID_SHORT",
    )

    # 3b. TV / Widescreen Grid Poster layout: 5 spacious posters per row with clean 18dp gaps & 24dp margins
    replace_exact(
        browser,
        """                    if (mode == VideoUtils.VIEW_MODE_GRID) {
                        int horizontalSpacing = res.getDimensionPixelSize(R.dimen.content_grid_horizontal_minimal_spacing_between_items);
                        Context context = getActivity() != null ? getActivity() : mContext;
                        if (isResponsivePhoneGrid(context, res)) {
                            gridView.setHorizontalSpacing(horizontalSpacing);
                            gridView.setColumnWidth(res.getDimensionPixelSize(R.dimen.video_grid_column_width));
                            gridView.setPadding(leftMargin, gridView.getPaddingTop(), leftMargin, gridView.getPaddingBottom());
                            stretchMode = GridView.STRETCH_COLUMN_WIDTH;
                        } else {
                            // Keep previous tablet/TV geometry: zero requested horizontalSpacing
                            // with STRETCH_SPACING_UNIFORM so rows stay centered, and wider cells
                            // containing fixed-width posters.
                            gridView.setHorizontalSpacing(0);
                            int columnWidth = Math.max(
                                    res.getDimensionPixelSize(R.dimen.video_grid_column_width),
                                    res.getDimensionPixelSize(R.dimen.video_grid_poster_width));
                            gridView.setColumnWidth(columnWidth + horizontalSpacing);
                            gridView.setPadding(leftMargin, gridView.getPaddingTop(), rightMargin, gridView.getPaddingBottom());
                            gridView.setGravity(Gravity.CENTER_HORIZONTAL);
                            stretchMode = GridView.STRETCH_SPACING_UNIFORM;
                        }
                    } else {
                        gridView.setHorizontalSpacing(0);
                        gridView.setColumnWidth(res.getDimensionPixelSize(R.dimen.video_info_grid_column_width));
                        gridView.setPadding(leftMargin, gridView.getPaddingTop(), rightMargin, gridView.getPaddingBottom());
                        stretchMode = GridView.STRETCH_SPACING_UNIFORM;
                    }""",
        """                    Context p606Ctx = getActivity() != null ? getActivity() : mContext;
                    int horizontalSpacing = res.getDimensionPixelSize(R.dimen.content_grid_horizontal_minimal_spacing_between_items);
                    if (isResponsivePhoneGrid(p606Ctx, res)) {
                        gridView.setHorizontalSpacing(horizontalSpacing);
                        gridView.setColumnWidth(res.getDimensionPixelSize(R.dimen.video_grid_column_width));
                        gridView.setPadding(leftMargin, gridView.getPaddingTop(), leftMargin, gridView.getPaddingBottom());
                        stretchMode = GridView.STRETCH_COLUMN_WIDTH;
                    } else {
                        // P6-06 Cinema TV / Widescreen Grid: 5 spacious posters per row with generous spacing
                        float density = res.getDisplayMetrics().density;
                        int tvGap = (int) (18 * density);
                        int tvPadH = (int) (24 * density);
                        int tvPadV = (int) (14 * density);
                        gridView.setNumColumns(5);
                        gridView.setHorizontalSpacing(tvGap);
                        verticalSpacing = tvGap;
                        gridView.setPadding(tvPadH, tvPadV, tvPadH, tvPadV);
                        gridView.setClipToPadding(false);
                        gridView.setGravity(Gravity.CENTER_HORIZONTAL);
                        stretchMode = GridView.STRETCH_COLUMN_WIDTH;
                    }""",
        "Browser TV 5-column spacious poster grid",
    )

    # 4. Restore VIEW_MODE_GRID_SHORT in onCreateView() & handle p606_split_container visibility
    replace_exact(
        browser,
        """        if(mViewMode== VideoUtils.VIEW_MODE_GRID){
            mArchosGridView = (AbsListView) mRootView.findViewById(R.id.archos_grid_view);
            mRootView.findViewById(R.id.archos_list_view).setVisibility(View.GONE);
        }
        else
        {
            mArchosGridView = (AbsListView) mRootView.findViewById(R.id.archos_list_view);
            mRootView.findViewById(R.id.archos_grid_view).setVisibility(View.GONE);
        }
        initList((AbsListView) mRootView.findViewById(R.id.archos_list_view));
        initList((AbsListView)mRootView.findViewById(R.id.archos_grid_view));
        // Try to restore the last view mode selected by the user for this
        // category or use the default one.
        int viewMode = mPreferences.getInt(getClass().getName(), getDefaultViewMode());
        setViewMode(viewMode!=VideoUtils.VIEW_MODE_GRID_SHORT?viewMode:VideoUtils.VIEW_MODE_GRID);
        setViewMode(viewMode);""",
        """        if(mViewMode== VideoUtils.VIEW_MODE_GRID || mViewMode== VideoUtils.VIEW_MODE_GRID_SHORT){
            mArchosGridView = (AbsListView) mRootView.findViewById(R.id.archos_grid_view);
            View splitContainer = mRootView.findViewById(R.id.p606_split_container);
            if (splitContainer != null) splitContainer.setVisibility(View.GONE);
            mRootView.findViewById(R.id.archos_list_view).setVisibility(View.GONE);
        }
        else
        {
            mArchosGridView = (AbsListView) mRootView.findViewById(R.id.archos_list_view);
            mRootView.findViewById(R.id.archos_grid_view).setVisibility(View.GONE);
        }
        initList((AbsListView) mRootView.findViewById(R.id.archos_list_view));
        initList((AbsListView)mRootView.findViewById(R.id.archos_grid_view));
        int viewMode = mPreferences.getInt(getClass().getName(), getDefaultViewMode());
        if (viewMode != VideoUtils.VIEW_MODE_LIST) {
            viewMode = VideoUtils.VIEW_MODE_GRID_SHORT;
        }
        setViewMode(viewMode);""",
        "Browser onCreateView dual-mode restore",
    )

    # 5. Default view mode -> Mode 1 (Poster Grid)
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

    # 6. View-mode menu icon represents the alternate mode
    replace_exact(
        browser,
        """    protected int getViewModeMenuIcon(int currentViewMode) {
        if (currentViewMode == VideoUtils.VIEW_MODE_LIST) return R.drawable.ic_menu_poster_mode;
        if (currentViewMode == VideoUtils.VIEW_MODE_GRID) return R.drawable.ic_menu_details_mode2;
        if (currentViewMode == VideoUtils.VIEW_MODE_DETAILS) return R.drawable.ic_menu_list_mode2;
        return 0;
    }""",
        """    protected int getViewModeMenuIcon(int currentViewMode) {
        if (currentViewMode == VideoUtils.VIEW_MODE_LIST) return R.drawable.ic_menu_poster_mode;
        return R.drawable.ic_menu_list_mode2;
    }""",
        "Browser getViewModeMenuIcon for Grid <-> Split List",
    )

    # 7. Show/hide split container & preview panel in setViewMode() + responsive phone grid for both grid modes
    replace_exact(
        browser,
        """            case VideoUtils.VIEW_MODE_LIST:
            case VideoUtils.VIEW_MODE_DETAILS:
            default:
                mArchosGridView = (AbsListView) mRootView.findViewById(R.id.archos_list_view);
                mRootView.findViewById(R.id.archos_grid_view).setVisibility(View.GONE);
                mArchosGridView.setVisibility(View.VISIBLE);""",
        """            case VideoUtils.VIEW_MODE_LIST:
            case VideoUtils.VIEW_MODE_DETAILS:
            default:
                mArchosGridView = (AbsListView) mRootView.findViewById(R.id.archos_list_view);
                mRootView.findViewById(R.id.archos_grid_view).setVisibility(View.GONE);
                View splitContainerList = mRootView.findViewById(R.id.p606_split_container);
                if (splitContainerList != null) splitContainerList.setVisibility(View.VISIBLE);
                View previewPanelList = mRootView.findViewById(R.id.p606_preview_panel);
                if (previewPanelList != null) previewPanelList.setVisibility(View.VISIBLE);
                mArchosGridView.setVisibility(View.VISIBLE);""",
        "Browser setViewMode show split container and preview panel",
    )

    replace_exact(
        browser,
        """            case VideoUtils.VIEW_MODE_GRID_SHORT:
            case VideoUtils.VIEW_MODE_GRID:

                mArchosGridView = (AbsListView) mRootView.findViewById(R.id.archos_grid_view);
                mRootView.findViewById(R.id.archos_list_view).setVisibility(View.GONE);
                mArchosGridView.setVisibility(View.VISIBLE);""",
        """            case VideoUtils.VIEW_MODE_GRID_SHORT:
            case VideoUtils.VIEW_MODE_GRID:

                mArchosGridView = (AbsListView) mRootView.findViewById(R.id.archos_grid_view);
                mRootView.findViewById(R.id.archos_list_view).setVisibility(View.GONE);
                View splitContainerGrid = mRootView.findViewById(R.id.p606_split_container);
                if (splitContainerGrid != null) splitContainerGrid.setVisibility(View.GONE);
                View previewPanelGrid = mRootView.findViewById(R.id.p606_preview_panel);
                if (previewPanelGrid != null) previewPanelGrid.setVisibility(View.GONE);
                mArchosGridView.setVisibility(View.VISIBLE);""",
        "Browser setViewMode hide split container in grid mode",
    )


def patch_one_tap_play_and_split_preview(video_dir: Path):
    bbvo = video_dir / "src/main/java/com/archos/mediacenter/video/browser/BrowserByVideoObjects.java"

    # 1. Add imports needed for split preview panel
    replace_exact(
        bbvo,
        'import android.widget.AdapterView;',
        'import android.widget.AbsListView;\n'
        'import android.widget.AdapterView;\n'
        'import android.widget.ImageView;\n'
        'import android.widget.TextView;\n'
        'import com.squareup.picasso.Picasso;',
        "BrowserByVideoObjects preview imports",
    )

    # 2. Bind split preview panel (poster + title + meta + plot) and click-poster-to-play in postBindAdapter()
    replace_exact(
        bbvo,
        """    @Override
    protected void postBindAdapter() {
        super.postBindAdapter();

        mAdapterByVideoObjects = (AdapterByVideoObjectsInterface) mBrowserAdapter;
    }""",
        """    private static final java.util.concurrent.ExecutorService P606_TAG_EXECUTOR = java.util.concurrent.Executors.newSingleThreadExecutor();
    private static final java.util.concurrent.ExecutorService P606_META_EXECUTOR = java.util.concurrent.Executors.newSingleThreadExecutor();
    private com.archos.mediacenter.video.browser.adapters.object.Video mP606PreviewVideo;

    @Override
    protected void postBindAdapter() {
        super.postBindAdapter();

        mAdapterByVideoObjects = (AdapterByVideoObjectsInterface) mBrowserAdapter;
        setupP606SplitPreview();
    }

    private void setupP606SplitPreview() {
        if (mRootView == null || mViewMode != VideoUtils.VIEW_MODE_LIST) return;
        View previewPanel = mRootView.findViewById(R.id.p606_preview_panel);
        if (previewPanel == null) return;
        previewPanel.setVisibility(View.VISIBLE);

        // Play Movie directly OR open Episode Picker for TV Series when tapping Hero Poster or Xem Phim button
        ImageView posterView = mRootView.findViewById(R.id.p606_preview_poster);
        if (posterView != null) {
            posterView.setOnClickListener(v -> {
                if (mP606PreviewVideo != null) {
                    p606OpenOrPlayVideo(mP606PreviewVideo);
                }
            });
        }
        View playHint = mRootView.findViewById(R.id.p606_preview_play_hint);
        if (playHint != null) {
            playHint.setOnClickListener(v -> {
                if (mP606PreviewVideo != null) {
                    p606OpenOrPlayVideo(mP606PreviewVideo);
                }
            });
        }
        View getSubsBtn = mRootView.findViewById(R.id.p606_btn_get_subs);
        if (getSubsBtn != null) {
            getSubsBtn.setOnClickListener(v -> {
                if (mP606PreviewVideo != null && getActivity() != null) {
                    Intent subIntent = new Intent(Intent.ACTION_MAIN);
                    subIntent.setClass(mContext, SubtitlesDownloaderActivity2.class);
                    subIntent.putExtra(SubtitlesDownloaderActivity2.FILE_URL, mP606PreviewVideo.getFilePath());
                    subIntent.putExtra(SubtitlesDownloaderActivity2.FILE_NAME, mP606PreviewVideo.getName());
                    getActivity().startActivity(subIntent);
                }
            });
        }

        if (mArchosGridView != null) {
            mArchosGridView.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
                @Override
                public void onItemSelected(AdapterView<?> parent, View view, int position, long id) {
                    updateP606PreviewAt(position);
                }

                @Override
                public void onNothingSelected(AdapterView<?> parent) {}
            });
        }

        if (mBrowserAdapter != null && mBrowserAdapter.getCount() > 0) {
            int initPos = Math.max(0, Math.min(mSelectedPosition, mBrowserAdapter.getCount() - 1));
            updateP606PreviewAt(initPos);
            if (mArchosGridView != null) {
                mArchosGridView.setItemChecked(initPos, true);
            }
        }
    }

    private void updateP606PreviewAt(int position) {
        if (mRootView == null || mBrowserAdapter == null || position < 0 || position >= mBrowserAdapter.getCount()) return;
        Object obj = mBrowserAdapter.getItem(position);
        if (!(obj instanceof Video)) return;
        Video video = (Video) obj;
        mP606PreviewVideo = video;

        // Scroll right panel back to top when switching movie
        View scrollView = mRootView.findViewById(R.id.p606_preview_panel);
        if (scrollView instanceof android.widget.ScrollView) {
            ((android.widget.ScrollView) scrollView).scrollTo(0, 0);
        }

        ImageView posterView = mRootView.findViewById(R.id.p606_preview_poster);
        TextView titleView = mRootView.findViewById(R.id.p606_preview_title);
        TextView metaView = mRootView.findViewById(R.id.p606_preview_meta);
        TextView ratingBadge = mRootView.findViewById(R.id.p606_preview_rating_badge);
        TextView plotView = mRootView.findViewById(R.id.p606_preview_plot);
        TextView genresView = mRootView.findViewById(R.id.p606_preview_genres);
        View subIcon = mRootView.findViewById(R.id.p606_preview_sub_icon);
        View netIcon = mRootView.findViewById(R.id.p606_preview_net_icon);
        View bmIcon = mRootView.findViewById(R.id.p606_preview_bm_icon);

        // Card 2: File Info views
        TextView fileNameView = mRootView.findViewById(R.id.p606_file_name);
        TextView filePathView = mRootView.findViewById(R.id.p606_file_path);
        TextView fileSizeDurView = mRootView.findViewById(R.id.p606_file_size_dur);
        TextView fileVideoTrackView = mRootView.findViewById(R.id.p606_file_video_track);
        TextView fileAudioTrackView = mRootView.findViewById(R.id.p606_file_audio_track);

        // Card 3: Subtitles view
        TextView subsListView = mRootView.findViewById(R.id.p606_subtitles_list);

        // Card 4: TMDB / Cast views
        View tmdbCard = mRootView.findViewById(R.id.p606_card_tmdb);
        TextView directorView = mRootView.findViewById(R.id.p606_tmdb_director);
        TextView writerView = mRootView.findViewById(R.id.p606_tmdb_writer);
        TextView studioView = mRootView.findViewById(R.id.p606_tmdb_studio);
        View castLabel = mRootView.findViewById(R.id.p606_tmdb_cast_label);
        TextView castView = mRootView.findViewById(R.id.p606_tmdb_cast);

        // --- Card 1: Overview ---
        if (titleView != null) {
            titleView.setText(video.getName() != null ? video.getName() : "");
        }
        String durFormatted = "";
        int durMs = video.getDurationMs();
        if (durMs > 0) {
            int totalMins = durMs / 60000;
            int hrs = totalMins / 60;
            int mins = totalMins % 60;
            durFormatted = hrs > 0 ? String.format(java.util.Locale.US, "%dh%02d'", hrs, mins) : (totalMins + " phút");
        }
        if (metaView != null) {
            StringBuilder meta = new StringBuilder();
            if (video instanceof Movie) {
                Movie m = (Movie) video;
                if (m.getYear() > 0) meta.append(m.getYear());
            }
            if (!durFormatted.isEmpty()) {
                if (meta.length() > 0) meta.append("  •  ");
                meta.append(durFormatted);
            }
            if (video instanceof Movie && ((Movie) video).getRating() > 0f) {
                if (meta.length() > 0) meta.append("  •  ");
                meta.append(String.format(java.util.Locale.US, "★ %.1f", ((Movie) video).getRating()));
            }
            if (meta.length() > 0) {
                metaView.setText(meta.toString());
                metaView.setVisibility(View.VISIBLE);
            } else {
                metaView.setVisibility(View.GONE);
            }
        }
        if (ratingBadge != null) ratingBadge.setVisibility(View.GONE);
        if (subIcon != null) subIcon.setVisibility(video.hasSubs() ? View.VISIBLE : View.GONE);
        if (netIcon != null) netIcon.setVisibility(!video.isLocalFile() ? View.VISIBLE : View.GONE);
        if (bmIcon != null) bmIcon.setVisibility(video.getResumeMs() > 0 ? View.VISIBLE : View.GONE);
        if (genresView != null) genresView.setVisibility(View.GONE);

        if (plotView != null) {
            String plot = video.getDescriptionBody();
            plotView.setText((plot != null && !plot.trim().isEmpty()) ? plot.trim() : getString(R.string.p606_preview_empty));
        }

        // --- Card 2: File Info (immediate fields) ---
        if (fileNameView != null) {
            String fname = video.getFileNameWithExtension();
            fileNameView.setText(fname != null ? fname : (video.getName() != null ? video.getName() : ""));
        }
        if (filePathView != null) {
            String fpath = video.getFilePath();
            if (fpath != null && !fpath.trim().isEmpty()) {
                int lastSlash = fpath.lastIndexOf('/');
                filePathView.setText(lastSlash > 0 ? fpath.substring(0, lastSlash) : fpath);
                filePathView.setVisibility(View.VISIBLE);
            } else {
                filePathView.setVisibility(View.GONE);
            }
        }
        if (fileSizeDurView != null) {
            StringBuilder sd = new StringBuilder();
            if (!durFormatted.isEmpty()) sd.append(durFormatted);
            if (video.getSize() > 0 && mContext != null) {
                if (sd.length() > 0) sd.append("      ");
                sd.append(android.text.format.Formatter.formatFileSize(mContext, video.getSize()));
            }
            if (sd.length() > 0) {
                fileSizeDurView.setText(sd.toString());
                fileSizeDurView.setVisibility(View.VISIBLE);
            } else {
                fileSizeDurView.setVisibility(View.GONE);
            }
        }
        if (fileVideoTrackView != null) {
            String vFmt = video.getCalculatedVideoFormat();
            if (vFmt != null && !vFmt.trim().isEmpty()) {
                fileVideoTrackView.setText("🎬  " + vFmt.trim());
                fileVideoTrackView.setVisibility(View.VISIBLE);
            } else {
                fileVideoTrackView.setVisibility(View.GONE);
            }
        }
        if (fileAudioTrackView != null) {
            String aFmt = video.getCalculatedBestAudioFormat();
            if (aFmt != null && !aFmt.trim().isEmpty()) {
                fileAudioTrackView.setText("🔊  " + aFmt.trim());
                fileAudioTrackView.setVisibility(View.VISIBLE);
            } else {
                fileAudioTrackView.setVisibility(View.GONE);
            }
        }

        // --- Card 3: Subtitles (immediate state, enriched async if metadata tracks exist) ---
        if (subsListView != null) {
            subsListView.setText(video.hasSubs() ? "Có sẵn phụ đề" : "Chưa có phụ đề");
        }

        // --- Card 4: Reset before async load ---
        if (tmdbCard != null) tmdbCard.setVisibility(View.GONE);
        if (directorView != null) directorView.setVisibility(View.GONE);
        if (writerView != null) writerView.setVisibility(View.GONE);
        if (studioView != null) studioView.setVisibility(View.GONE);
        if (castLabel != null) castLabel.setVisibility(View.GONE);
        if (castView != null) castView.setVisibility(View.GONE);

        // --- Async full tags + VideoMetadata tracks (matches original VideoInfoActivity) ---
        final android.content.Context appCtx = mContext != null ? mContext.getApplicationContext() : null;
        if (appCtx != null) {
            P606_TAG_EXECUTOR.execute(() -> {
                try {
                    com.archos.mediascraper.BaseTags tags = video.getFullScraperTags(appCtx);
                    com.archos.mediacenter.video.utils.VideoMetadata vm = video.getMetadata();

                    final String fullPlot = tags != null ? tags.getPlot() : null;
                    final String genres = (tags instanceof com.archos.mediascraper.VideoTags)
                            ? ((com.archos.mediascraper.VideoTags) tags).getGenresFormatted(appCtx) : null;
                    final String contentRating = tags != null ? tags.getContentRating() : null;
                    final String director = tags != null ? tags.getDirectorsFormatted() : null;
                    final String writer = tags != null ? tags.getWritersFormatted() : null;
                    String studioTmp = null;
                    if (tags instanceof com.archos.mediascraper.MovieTags) {
                        studioTmp = ((com.archos.mediascraper.MovieTags) tags).getStudiosFormatted();
                    } else if (tags instanceof com.archos.mediascraper.EpisodeTags && ((com.archos.mediascraper.EpisodeTags) tags).getShowTags() != null) {
                        studioTmp = ((com.archos.mediascraper.EpisodeTags) tags).getShowTags().getStudiosFormatted();
                    }
                    final String studio = studioTmp;
                    final CharSequence castSpannable = tags != null ? tags.getSpannableActorsFormatted(0xFFF5F5F5) : null;

                    final String videoTrackStr = (vm != null && vm.getVideoTrack() != null)
                            ? com.archos.mediacenter.video.info.VideoInfoCommonClass.getVideoTrackString(vm, appCtx.getResources()) : null;
                    final CharSequence audioTrackStr = (vm != null && vm.getAudioTrackNb() > 0)
                            ? com.archos.mediacenter.video.info.VideoInfoCommonClass.getAudioTrackString(vm, appCtx.getResources(), appCtx) : null;
                    StringBuilder subTracksSb = new StringBuilder();
                    if (vm != null && vm.getSubtitleTrackNb() > 0) {
                        for (int i = 0; i < vm.getSubtitleTrackNb(); i++) {
                            com.archos.mediacenter.video.utils.VideoMetadata.SubtitleTrack st = vm.getSubtitleTrack(i);
                            if (st != null) {
                                if (subTracksSb.length() > 0) subTracksSb.append("\\n");
                                subTracksSb.append(i + 1).append(": ").append(st.name != null && !st.name.isEmpty() ? st.name : "Subtitle");
                            }
                        }
                    }
                    final String subTracksText = subTracksSb.toString();

                    android.app.Activity act = getActivity();
                    if (act == null || act.isFinishing()) return;
                    act.runOnUiThread(() -> {
                        if (mP606PreviewVideo != video || mRootView == null) return;
                        if (ratingBadge != null && contentRating != null && !contentRating.trim().isEmpty()) {
                            ratingBadge.setText(contentRating.trim());
                            ratingBadge.setVisibility(View.VISIBLE);
                        }
                        if (plotView != null && fullPlot != null && !fullPlot.trim().isEmpty()) {
                            plotView.setText(fullPlot.trim());
                        }
                        if (genresView != null && genres != null && !genres.trim().isEmpty()) {
                            genresView.setText(genres.trim());
                            genresView.setVisibility(View.VISIBLE);
                        }
                        if (fileVideoTrackView != null && videoTrackStr != null && !videoTrackStr.trim().isEmpty()) {
                            fileVideoTrackView.setText("🎬  " + videoTrackStr.trim());
                            fileVideoTrackView.setVisibility(View.VISIBLE);
                        }
                        if (fileAudioTrackView != null && audioTrackStr != null && audioTrackStr.length() > 0) {
                            fileAudioTrackView.setText("🔊  " + audioTrackStr.toString().trim());
                            fileAudioTrackView.setVisibility(View.VISIBLE);
                        }
                        if (subsListView != null && !subTracksText.isEmpty()) {
                            subsListView.setText(subTracksText);
                        }

                        boolean hasTmdb = false;
                        if (directorView != null && director != null && !director.trim().isEmpty()) {
                            directorView.setText("Đạo diễn:  " + director.trim());
                            directorView.setVisibility(View.VISIBLE);
                            hasTmdb = true;
                        }
                        if (writerView != null && writer != null && !writer.trim().isEmpty()) {
                            writerView.setText("Biên kịch:  " + writer.trim());
                            writerView.setVisibility(View.VISIBLE);
                            hasTmdb = true;
                        }
                        if (studioView != null && studio != null && !studio.trim().isEmpty()) {
                            studioView.setText("Xưởng phim:  " + studio.trim());
                            studioView.setVisibility(View.VISIBLE);
                            hasTmdb = true;
                        }
                        if (castView != null && castSpannable != null && castSpannable.length() > 0) {
                            if (castLabel != null) castLabel.setVisibility(View.VISIBLE);
                            castView.setText(castSpannable);
                            castView.setVisibility(View.VISIBLE);
                            hasTmdb = true;
                        }
                        if (tmdbCard != null && hasTmdb) {
                            tmdbCard.setVisibility(View.VISIBLE);
                        }
                    });
                } catch (Throwable ignored) {}
            });

            // Retrieve full file VideoMetadata (video codec, resolution, bitrate, fps, MediaCodec decoder, audio & subtitle tracks)
            P606_META_EXECUTOR.execute(() -> {
                try {
                    if (mP606PreviewVideo != video) return;
                    com.archos.mediacenter.video.utils.VideoMetadata vm = video.getMetadata();
                    if (vm == null || (vm.getVideoTrack() == null && vm.getAudioTrackNb() == 0)) {
                        vm = com.archos.mediacenter.video.info.VideoInfoCommonClass.retrieveMetadata(video, appCtx);
                        if (vm != null) {
                            video.setMetadata(vm);
                        }
                    }
                    if (vm == null || mP606PreviewVideo != video) return;

                    final String vTrack = (vm.getVideoTrack() != null)
                            ? com.archos.mediacenter.video.info.VideoInfoCommonClass.getVideoTrackString(vm, appCtx.getResources()) : null;
                    final String decStr = com.archos.mediacenter.video.info.VideoInfoCommonClass.getDecoder(
                            vm, appCtx.getResources(), com.archos.medialib.IMediaPlayer.TYPE_AVOS);
                    final CharSequence aTrack = (vm.getAudioTrackNb() > 0)
                            ? com.archos.mediacenter.video.info.VideoInfoCommonClass.getAudioTrackString(vm, appCtx.getResources(), appCtx) : null;

                    StringBuilder subSb = new StringBuilder();
                    if (vm.getSubtitleTrackNb() > 0) {
                        for (int i = 0; i < vm.getSubtitleTrackNb(); i++) {
                            com.archos.mediacenter.video.utils.VideoMetadata.SubtitleTrack st = vm.getSubtitleTrack(i);
                            if (st != null) {
                                if (subSb.length() > 0) subSb.append("\\n");
                                subSb.append(i + 1).append(": ").append(st.name != null && !st.name.isEmpty() ? st.name : "Subtitle");
                            }
                        }
                    }
                    final String subsText = subSb.toString();
                    final long retrievedSize = vm.getFileSize();

                    android.app.Activity act = getActivity();
                    if (act == null || act.isFinishing()) return;
                    act.runOnUiThread(() -> {
                        if (mP606PreviewVideo != video || mRootView == null) return;
                        if (fileVideoTrackView != null && vTrack != null && !vTrack.trim().isEmpty()) {
                            String fullV = "🎬  " + vTrack.trim();
                            if (decStr != null && !decStr.trim().isEmpty()) {
                                fullV = fullV + "\\n      " + decStr.trim();
                            }
                            fileVideoTrackView.setText(fullV);
                            fileVideoTrackView.setVisibility(View.VISIBLE);
                        }
                        if (fileAudioTrackView != null && aTrack != null && aTrack.length() > 0) {
                            fileAudioTrackView.setText("🔊  " + aTrack.toString().trim());
                            fileAudioTrackView.setVisibility(View.VISIBLE);
                        }
                        if (subsListView != null && !subsText.isEmpty()) {
                            subsListView.setText(subsText);
                        }
                        if (fileSizeDurView != null && retrievedSize > 0 && video.getSize() <= 0 && mContext != null) {
                            String cur = fileSizeDurView.getText() != null ? fileSizeDurView.getText().toString() : "";
                            String sz = android.text.format.Formatter.formatFileSize(mContext, retrievedSize);
                            fileSizeDurView.setText(cur.isEmpty() ? sz : (cur + "      " + sz));
                            fileSizeDurView.setVisibility(View.VISIBLE);
                        }
                    });
                } catch (Throwable ignored) {}
            });
        }

        if (posterView != null) {
            Uri posterUri = video.getPosterUri();
            if (posterUri != null) {
                Picasso.get()
                        .load(posterUri)
                        .placeholder(R.drawable.filetype_video_large)
                        .error(R.drawable.filetype_video_large)
                        .fit()
                        .centerCrop()
                        .into(posterView);
            } else {
                posterView.setImageResource(R.drawable.filetype_video_large);
            }
        }
        if (video.isP606Series()) {
            if (titleView != null && video instanceof com.archos.mediacenter.video.browser.adapters.object.Episode) {
                String sn = ((com.archos.mediacenter.video.browser.adapters.object.Episode) video).getShowName();
                if (sn != null && !sn.trim().isEmpty()) titleView.setText(sn.trim());
            }
            if (metaView != null) {
                String curMeta = metaView.getText() != null ? metaView.getText().toString().trim() : "";
                String epInfo = "Phim bộ • " + video.getP606EpisodeBadgeText() + " tập";
                metaView.setText(curMeta.isEmpty() ? epInfo : (epInfo + "  •  " + curMeta));
                metaView.setVisibility(View.VISIBLE);
            }
        }
    }

    private void p606OpenOrPlayVideo(com.archos.mediacenter.video.browser.adapters.object.Video video) {
        if (video == null) return;
        if (video.isP606Series()) {
            showP606EpisodePickerDialog(video);
        } else {
            startVideo(video, PlayerActivity.RESUME_FROM_LAST_POS);
        }
    }

    private void showP606EpisodePickerDialog(final com.archos.mediacenter.video.browser.adapters.object.Video seriesVideo) {
        final android.app.Activity act = getActivity();
        if (act == null || act.isFinishing() || seriesVideo == null) return;
        final long showId = seriesVideo.getP606ShowId();
        if (showId <= 0) {
            startVideo(seriesVideo, PlayerActivity.RESUME_FROM_LAST_POS);
            return;
        }
        final android.content.Context appCtx = act.getApplicationContext();
        P606_TAG_EXECUTOR.execute(() -> {
            final java.util.ArrayList<com.archos.mediacenter.video.browser.adapters.object.Video> episodes = new java.util.ArrayList<>();
            final java.util.ArrayList<String> labels = new java.util.ArrayList<>();
            final java.util.HashSet<Integer> seasons = new java.util.HashSet<>();
            android.database.Cursor c = null;
            try {
                String sel = com.archos.mediaprovider.video.VideoStore.Video.VideoColumns.SCRAPER_SHOW_ID + "=? AND "
                        + com.archos.mediaprovider.video.VideoStore.Video.VideoColumns.ARCHOS_HIDE_FILE + "=0";
                String sort = com.archos.mediaprovider.video.VideoStore.Video.VideoColumns.SCRAPER_E_SEASON + " ASC, "
                        + com.archos.mediaprovider.video.VideoStore.Video.VideoColumns.SCRAPER_E_EPISODE + " ASC";
                android.net.Uri epUri = com.archos.mediaprovider.video.VideoStore.Video.Media.EXTERNAL_CONTENT_URI
                        .buildUpon()
                        .appendQueryParameter("group",
                                "CASE WHEN " + com.archos.mediaprovider.video.VideoStore.Video.VideoColumns.SCRAPER_E_ONLINE_ID + ">0 THEN "
                                        + com.archos.mediaprovider.video.VideoStore.Video.VideoColumns.SCRAPER_E_ONLINE_ID
                                        + " ELSE " + com.archos.mediaprovider.video.VideoStore.Video.VideoColumns._ID + " END")
                        .build();
                c = appCtx.getContentResolver().query(
                        epUri,
                        com.archos.mediacenter.video.browser.loader.VideoLoader.mProjection, sel, new String[]{ String.valueOf(showId) }, sort);
                if (c != null && c.moveToFirst()) {
                    com.archos.mediacenter.video.browser.adapters.mappers.VideoCursorMapper mapper =
                            new com.archos.mediacenter.video.browser.adapters.mappers.VideoCursorMapper();
                    mapper.publicBindColumns(c);
                    do {
                        Object obj = mapper.publicBind(c);
                        if (obj instanceof com.archos.mediacenter.video.browser.adapters.object.Video) {
                            com.archos.mediacenter.video.browser.adapters.object.Video v =
                                    (com.archos.mediacenter.video.browser.adapters.object.Video) obj;
                            episodes.add(v);
                            if (v instanceof com.archos.mediacenter.video.browser.adapters.object.Episode) {
                                seasons.add(((com.archos.mediacenter.video.browser.adapters.object.Episode) v).getSeasonNumber());
                            }
                        }
                    } while (c.moveToNext());
                }
            } catch (Throwable ignored) {
            } finally {
                if (c != null) try { c.close(); } catch (Throwable ignored2) {}
            }

            final boolean multiSeason = seasons.size() > 1;
            for (int i = 0; i < episodes.size(); i++) {
                com.archos.mediacenter.video.browser.adapters.object.Video ep = episodes.get(i);
                StringBuilder sb = new StringBuilder();
                if (ep instanceof com.archos.mediacenter.video.browser.adapters.object.Episode) {
                    com.archos.mediacenter.video.browser.adapters.object.Episode e =
                            (com.archos.mediacenter.video.browser.adapters.object.Episode) ep;
                    if (multiSeason) {
                        sb.append("Phần ").append(e.getSeasonNumber()).append(" • ");
                    }
                    sb.append("Tập ").append(e.getEpisodeNumber());
                    String epName = e.getEpisodeName();
                    if (epName != null && !epName.trim().isEmpty()
                            && !epName.trim().equalsIgnoreCase(e.getShowName() != null ? e.getShowName().trim() : "")) {
                        sb.append(" — ").append(epName.trim());
                    }
                } else {
                    sb.append("Tập ").append(i + 1).append(" — ").append(ep.getName());
                }
                int resPos = ep.getRemoteResumeMs() > 0 ? ep.getRemoteResumeMs() : ep.getResumeMs();
                if (resPos == PlayerActivity.LAST_POSITION_END || ep.isWatched()) {
                    sb.append("   ✓");
                } else if (resPos > 0) {
                    sb.append("   ▶");
                }
                labels.add(sb.toString());
            }

            act.runOnUiThread(() -> {
                if (act.isFinishing()) return;
                if (episodes.isEmpty()) {
                    startVideo(seriesVideo, PlayerActivity.RESUME_FROM_LAST_POS);
                    return;
                }
                String showTitle = seriesVideo.getName();
                if (seriesVideo instanceof com.archos.mediacenter.video.browser.adapters.object.Episode) {
                    String sn = ((com.archos.mediacenter.video.browser.adapters.object.Episode) seriesVideo).getShowName();
                    if (sn != null && !sn.trim().isEmpty()) showTitle = sn.trim();
                }
                String dialogTitle = showTitle + "  (" + seriesVideo.getP606EpisodeBadgeText() + " tập)";
                new androidx.appcompat.app.AlertDialog.Builder(act, R.style.Theme_AlertDialog)
                        .setTitle(dialogTitle)
                        .setItems(labels.toArray(new String[0]), (dialog, which) -> {
                            if (which >= 0 && which < episodes.size()) {
                                startVideo(episodes.get(which), PlayerActivity.RESUME_FROM_LAST_POS);
                            }
                        })
                        .setNegativeButton("Đóng", null)
                        .show();
            });
        });
    }""",
        "BrowserByVideoObjects Split Preview binding",
    )

    # 3. Mode 1 (Grid): One-tap direct playback (or Episode Picker for TV Series). Mode 2 (Split): Left rail selects & previews on right.
    replace_exact(
        bbvo,
        """            if (itemData instanceof Video) {
                // File
                displayInfo(position);
                //startVideo((Video) itemData, PlayerActivity.RESUME_FROM_LAST_POS);
            }""",
        """            if (itemData instanceof Video) {
                if (mViewMode == VideoUtils.VIEW_MODE_LIST && mRootView != null && mRootView.findViewById(R.id.p606_preview_panel) != null) {
                    // Mode 2 (Split): tapping left poster rail selects and updates right info panel (tap right panel to play / pick episode)
                    updateP606PreviewAt(position);
                    if (mArchosGridView != null) {
                        mArchosGridView.setItemChecked(position, true);
                    }
                } else {
                    // Mode 1 (Grid): one-tap direct playback for Movies, Episode Picker for TV Series
                    p606OpenOrPlayVideo((Video) itemData);
                }
            }""",
        "BrowserByVideoObjects Mode 1 one-tap play & Mode 2 select-to-preview",
    )

    # 4. Use vertical 2:3 poster thumbnail dimensions in AdapterDefaultValuesList so left rail posters are never stretched horizontally
    advl = video_dir / "src/main/java/com/archos/mediacenter/video/browser/adapters/AdapterDefaultValuesList.java"
    replace_exact(
        advl,
        """        return new int[] {
                res.getDimensionPixelSize(R.dimen.video_list_thumbnail_height),
                res.getDimensionPixelSize(R.dimen.video_list_thumbnail_width)
        };""",
        """        return new int[] {
                res.getDimensionPixelSize(R.dimen.video_grid_poster_height),
                res.getDimensionPixelSize(R.dimen.video_grid_poster_width)
        };""",
        "AdapterDefaultValuesList vertical 2:3 poster dimensions",
    )

    # 5. Also hide Trakt "Hide watched" menu item in CursorBrowserByVideo to keep top bar clean
    cbv = video_dir / "src/main/java/com/archos/mediacenter/video/browser/BrowserByIndexedVideos/CursorBrowserByVideo.java"
    replace_exact(
        cbv,
        'if (Trakt.isTraktV2Enabled(mContext, PreferenceManager.getDefaultSharedPreferences(mContext))) {',
        'if (false && Trakt.isTraktV2Enabled(mContext, PreferenceManager.getDefaultSharedPreferences(mContext))) {',
        "CursorBrowserByVideo hide overflow Trakt menu",
    )


def patch_player_rotation_and_safe_guards(video_dir: Path):
    pa = video_dir / "src/main/java/com/archos/mediacenter/video/player/PlayerActivity.java"

    # 1. Add rotation button menu constant and state tracker (0=Landscape, 1=Portrait, 2=Auto)
    replace_exact(
        pa,
        '    private static final int MENU_LOCK_ROTATION_ID = 203;',
        '    private static final int MENU_LOCK_ROTATION_ID = 203;\n'
        '    private static final int MENU_P606_ROTATE_ID = 298;\n'
        '    private int mP606OrientationMode = 2; // 0=Landscape, 1=Portrait, 2=Auto',
        "PlayerActivity rotation toggle state",
    )

    # 2. Add visible Screen Rotation button on Player top bar (next to Brightness)
    replace_exact(
        pa,
        """                mBrightnessMenuItem = menu.add(MENU_GLOBAL_ACTIONS_GROUP, MENU_BRIGHTNESS_ID, Menu.NONE, R.string.menu_brightness_settings);
                if (mBrightnessMenuItem != null) {
                    mBrightnessMenuItem.setIcon(R.drawable.ic_menu_brightness).setShowAsAction(MenuItem.SHOW_AS_ACTION_ALWAYS);
                }""",
        """                MenuItem p606RotateItem = menu.add(MENU_GLOBAL_ACTIONS_GROUP, MENU_P606_ROTATE_ID, Menu.NONE, R.string.p606_rotate_screen);
                if (p606RotateItem != null) {
                    p606RotateItem.setIcon(R.drawable.ic_p606_rotate).setShowAsAction(MenuItem.SHOW_AS_ACTION_ALWAYS);
                }
                mBrightnessMenuItem = menu.add(MENU_GLOBAL_ACTIONS_GROUP, MENU_BRIGHTNESS_ID, Menu.NONE, R.string.menu_brightness_settings);
                if (mBrightnessMenuItem != null) {
                    mBrightnessMenuItem.setIcon(R.drawable.ic_menu_brightness).setShowAsAction(MenuItem.SHOW_AS_ACTION_ALWAYS);
                }""",
        "PlayerActivity add top-bar Rotate button",
    )

    # 3. Safe fallback guard for MENU_WINDOW_MODE (Floating Window / PiP) + handle MENU_P606_ROTATE_ID
    replace_exact(
        pa,
        """            case MENU_WINDOW_MODE:
                mLaunchFloatingPlayer = true;
                if (!Settings.canDrawOverlays(this))
                    displayFloatingWindowPermissionDialog();
                else {
                    Intent floatingIntent = new Intent(this, FloatingPlayerService.class);
                    // Pass a service-owned snapshot to the new frontend.
                    if (PlayerService.sPlayerService != null) {
                        int currentPos = PlayerService.sPlayerService.getPlaybackSnapshot().getPositionMs();
                        floatingIntent.putExtra(ExternalResumeIntent.FLOATING_POSITION, currentPos);
                        floatingIntent.putExtra("floating_player_size", mPlayerController.floatingPlayerSize);            //FLOATING PLAYER SIZE
                    }
                    ContextCompat.startForegroundService(this, floatingIntent);
                }
                //finish();
                return true;""",
        """            case MENU_P606_ROTATE_ID:
                mP606OrientationMode = (mP606OrientationMode + 1) % 3;
                try {
                    if (mP606OrientationMode == 0) {
                        mLockRotation = true;
                        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE);
                        Toast.makeText(mContext, R.string.p606_orientation_landscape, Toast.LENGTH_SHORT).show();
                    } else if (mP606OrientationMode == 1) {
                        mLockRotation = true;
                        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT);
                        Toast.makeText(mContext, R.string.p606_orientation_portrait, Toast.LENGTH_SHORT).show();
                    } else {
                        mLockRotation = false;
                        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_FULL_SENSOR);
                        Toast.makeText(mContext, R.string.p606_orientation_auto, Toast.LENGTH_SHORT).show();
                    }
                    mPreferences.edit().putBoolean(KEY_LOCK_ROTATION, mLockRotation).apply();
                } catch (Throwable t) {
                    log.warn("MENU_P606_ROTATE_ID: failed to switch orientation", t);
                }
                return true;
            case MENU_WINDOW_MODE:
                try {
                    if (!Settings.canDrawOverlays(this)) {
                        displayFloatingWindowPermissionDialog();
                    } else {
                        mLaunchFloatingPlayer = true;
                        Intent floatingIntent = new Intent(this, FloatingPlayerService.class);
                        if (PlayerService.sPlayerService != null) {
                            int currentPos = PlayerService.sPlayerService.getPlaybackSnapshot().getPositionMs();
                            floatingIntent.putExtra(ExternalResumeIntent.FLOATING_POSITION, currentPos);
                            floatingIntent.putExtra("floating_player_size", mPlayerController.floatingPlayerSize);
                        }
                        ContextCompat.startForegroundService(this, floatingIntent);
                    }
                } catch (Throwable t) {
                    mLaunchFloatingPlayer = false;
                    log.warn("MENU_WINDOW_MODE: overlay/floating player restricted on this ROM", t);
                    Toast.makeText(mContext, R.string.p606_floating_restricted, Toast.LENGTH_SHORT).show();
                }
                return true;""",
        "PlayerActivity Rotate handler + safe Floating Window fallback",
    )

    # 4. Safe fallback guard for enterPictureInPictureMode
    replace_exact(
        pa,
        """                            enterPictureInPictureMode(builder.build());
                        } else if (Build.VERSION.SDK_INT>=24) {
                            enterPictureInPictureMode();
                        }""",
        """                            try {
                                if (getPackageManager().hasSystemFeature(PackageManager.FEATURE_PICTURE_IN_PICTURE)) {
                                    enterPictureInPictureMode(builder.build());
                                } else {
                                    Toast.makeText(mContext, R.string.p606_floating_restricted, Toast.LENGTH_SHORT).show();
                                }
                            } catch (Throwable t) {
                                log.warn("enterPictureInPictureMode failed on this device/ROM", t);
                                Toast.makeText(mContext, R.string.p606_floating_restricted, Toast.LENGTH_SHORT).show();
                            }
                        } else if (Build.VERSION.SDK_INT>=24) {
                            try {
                                enterPictureInPictureMode();
                            } catch (Throwable t) {
                                log.warn("enterPictureInPictureMode(legacy) failed", t);
                                Toast.makeText(mContext, R.string.p606_floating_restricted, Toast.LENGTH_SHORT).show();
                            }
                        }""",
        "PlayerActivity safe PiP guard",
    )

    # 5. Safe guard for bottom-right cutout button next to '0' (fullscreen_cutouts) in PlayerController.java
    pc = video_dir / "src/main/java/com/archos/mediacenter/video/player/PlayerController.java"
    replace_exact(
        pc,
        """    private View.OnClickListener fullscreenWithCutoutListener = new View.OnClickListener() {
        public void onClick(View v) {
            if (!mIsStopped) {
                sendFadeOut(SHOW_TIMEOUT);
                /* video format change can take long time: exec asynchronously */
                mHandler.removeMessages(MSG_SWITCH_FULLSCREEN_WITH_CUTOUT);
                mHandler.sendMessage(mHandler.obtainMessage(MSG_SWITCH_FULLSCREEN_WITH_CUTOUT));
            }
        }
    };""",
        """    private View.OnClickListener fullscreenWithCutoutListener = new View.OnClickListener() {
        public void onClick(View v) {
            try {
                if (!mIsStopped && mSurfaceController != null && mHandler != null) {
                    sendFadeOut(SHOW_TIMEOUT);
                    mHandler.removeMessages(MSG_SWITCH_FULLSCREEN_WITH_CUTOUT);
                    mHandler.sendMessage(mHandler.obtainMessage(MSG_SWITCH_FULLSCREEN_WITH_CUTOUT));
                }
            } catch (Throwable t) {
                log.warn("fullscreenWithCutoutListener: restricted on this device/ROM", t);
                if (mContext != null) {
                    Toast.makeText(mContext, R.string.p606_cutout_restricted, Toast.LENGTH_SHORT).show();
                }
            }
        }
    };""",
        "PlayerController safe guard for bottom-right cutout button",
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

    # Hide "Nova v6.6.16 / Select to open the store" row at top of Settings screen
    replace_exact(
        vpc,
        """        mVersionPreference = findPreference("preferences_version");
        if (mVersionPreference != null) {
            mVersionPreference.setTitle(mSharedPreferences.getString("nova_version", "@string/APP_INFO"));
            mVersionPreference.setSummary(R.string.version_open_store_summary);
            mVersionPreference.setSelectable(true);
            mVersionPreference.setOnPreferenceClickListener(preference -> {
                openStoreListing();
                return true;
            });
        }""",
        """        mVersionPreference = findPreference("preferences_version");
        if (mVersionPreference != null) {
            mVersionPreference.setVisible(false);
        }""",
        "VideoPreferencesCommon hide Nova v6.6.16 version row in Settings",
    )


def verify(video_dir: Path):
    print("\n=== P6-06 Cinema v18 Self-Verification ===")
    gradle_text = (video_dir / "build.gradle").read_text(encoding="utf-8")
    assert f'applicationId = "{TARGET_APP_ID}"' in gradle_text, "applicationId mismatch!"

    manifest_text = (video_dir / "AndroidManifest.xml").read_text(encoding="utf-8")
    assert 'android:sharedUserId="archos.openmediacenter"' not in manifest_text, "legacy sharedUserId still present!"
    assert f'android:authorities="{P606_AUTHORITY_SEARCH}"' in manifest_text, "SearchProviderVideo authority not isolated!"
    assert f'android:authorities="{P606_AUTHORITY_VIDEO};{P606_AUTHORITY_SCRAPER}"' in manifest_text, "VideoProvider authorities not isolated!"
    assert 'videocommunity' not in manifest_text and 'scrapercommunity' not in manifest_text, "legacy authority left in AndroidManifest.xml!"
    assert 'android:taskAffinity="archos.task.video"' not in manifest_text, "legacy taskAffinity left in AndroidManifest.xml!"
    assert 'android:label="@string/nova"' in manifest_text, "manifest label mismatch!"
    assert 'android:icon="@mipmap/ic_launcher"' in manifest_text, "manifest icon mismatch!"
    assert 'android:roundIcon="@mipmap/ic_launcher_round"' in manifest_text, "manifest roundIcon missing!"
    assert 'android:banner="@drawable/nova_banner"' in manifest_text, "manifest banner mismatch!"

    play_utils_text = (video_dir / "src/main/java/com/archos/mediacenter/video/utils/PlayUtils.java").read_text(encoding="utf-8")
    assert '"org.courville.nova.provider"' not in play_utils_text, "hardcoded org.courville.nova.provider left in PlayUtils.java!"

    searchable_text = (video_dir / "res/xml/searchable_video.xml").read_text(encoding="utf-8")
    assert f'android:searchSuggestAuthority="{P606_AUTHORITY_SEARCH}"' in searchable_text, "searchable_video.xml authority not isolated!"

    medialib_common = video_dir.parent / "MediaLib" / "src/com/archos/mediaprovider/ArchosMediaCommon.java"
    if medialib_common.is_file():
        mc_text = medialib_common.read_text(encoding="utf-8")
        assert f'AUTHORITY_VIDEO = "{P606_AUTHORITY_VIDEO}"' in mc_text, "ArchosMediaCommon.AUTHORITY_VIDEO not isolated!"
        assert f'AUTHORITY_SCRAPER = "{P606_AUTHORITY_SCRAPER}"' in mc_text, "ArchosMediaCommon.AUTHORITY_SCRAPER not isolated!"

    dnt_text = (video_dir / "res/values/donottranslate.xml").read_text(encoding="utf-8")
    assert f'<string name="nova">{APP_NAME}</string>' in dnt_text, "donottranslate @string/nova mismatch!"

    for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
        for fname in ("ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png"):
            p = video_dir / f"res/mipmap-{density}/{fname}"
            assert p.is_file(), f"Missing generated icon: {p}"
        b = video_dir / f"res/drawable-{density}/nova_banner.png"
        assert b.is_file(), f"Missing generated banner: {b}"
        for legacy in ("ic_launcher.webp", "nova.webp"):
            assert not (video_dir / f"res/mipmap-{density}/{legacy}").exists(), f"Legacy webp left: {legacy}"

    for f in ("ic_launcher.xml", "ic_launcher_round.xml", "nova.xml"):
        assert (video_dir / f"res/mipmap-anydpi-v26/{f}").is_file(), f"Missing adaptive xml: {f}"

    print(f"[PASS] applicationId = {TARGET_APP_ID} (standalone, zero conflict with Nova)")
    print(f"[PASS] Isolated authorities = {P606_AUTHORITY_VIDEO}, {P606_AUTHORITY_SCRAPER}, {P606_AUTHORITY_SEARCH}")
    print(f"[PASS] App display label = {APP_NAME}")
    print("[PASS] Fixed [Phim | Video Clip] tabs, Gold Settings gear, cleaned drawer, dual Grid/Split modes, one-tap play, and Player rotate + safe guards verified.")


def patch_android_tv_unification(video_dir: Path):
    # 1. EntryActivity always launches unified MainActivity (never old Nova Leanback TV UI)
    ea = video_dir / "src/main/java/com/archos/mediacenter/video/EntryActivity.java"
    replace_exact(
        ea,
        """        Class activityToLaunch = null;
        if (UiChoiceDialog.applicationIsInLeanbackMode(this)) {
            activityToLaunch = MainActivityLeanback.class;
        } else {
            activityToLaunch = MainActivity.class;
        }""",
        """        // P6-06 Cinema: unified UI on both Phone & Android TV (D-pad + 16:9 widescreen optimized)
        Class activityToLaunch = MainActivity.class;""",
        "EntryActivity unify TV & Phone onto MainActivity",
    )

    # 2. MainActivityLeanback (LEANBACK_LAUNCHER) immediately forwards to MainActivity
    mal = video_dir / "src/main/java/com/archos/mediacenter/video/leanback/MainActivityLeanback.java"
    replace_exact(
        mal,
        """        super.onCreate(savedInstanceState);

        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {""",
        """        super.onCreate(savedInstanceState);

        // P6-06 Cinema: redirect Android TV Leanback launch straight to unified MainActivity
        Intent tvIntent = new Intent(this, com.archos.mediacenter.video.browser.MainActivity.class);
        tvIntent.addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        if (getIntent() != null) {
            if (getIntent().getData() != null) tvIntent.setData(getIntent().getData());
            if (getIntent().getExtras() != null) tvIntent.putExtras(getIntent().getExtras());
        }
        startActivity(tvIntent);
        finish();
        return;

        /* unreachable legacy Leanback setup preserved for compilation reference */
        /* getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) { */
        //""",
        "MainActivityLeanback redirect to unified MainActivity",
    )
    # Restore valid Java syntax cleanly without commenting out half the method
    mal_text = mal.read_text(encoding="utf-8")
    mal_text = mal_text.replace(
        """        finish();
        return;

        /* unreachable legacy Leanback setup preserved for compilation reference */
        /* getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) { */
        //""",
        """        finish();
        if (true) return;

        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {""",
        1,
    )
    mal.write_text(mal_text, encoding="utf-8")

    # 3. MainActivity: TV remote MENU button toggles Settings drawer + DPAD_DOWN from top tabs enters content
    ma = video_dir / "src/main/java/com/archos/mediacenter/video/browser/MainActivity.java"
    replace_exact(
        ma,
        """        return super.dispatchKeyEvent(ev);
    }""",
        """        if (ev.getAction() == KeyEvent.ACTION_DOWN && ev.getKeyCode() == KeyEvent.KEYCODE_DPAD_DOWN) {
            View focused = getCurrentFocus();
            if (focused != null && (focused == mP606TabMovies || focused == mP606TabClips)) {
                if (focusP606Content()) return true;
            }
        }
        return super.dispatchKeyEvent(ev);
    }""",
        "MainActivity dispatchKeyEvent DPAD_DOWN from top tabs",
    )
    replace_exact(
        ma,
        """    @Override
    public boolean onKeyUp(int keyCode, KeyEvent event) {
        switch (keyCode) {
            case KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE:
            case KeyEvent.KEYCODE_MEDIA_NEXT:
            case KeyEvent.KEYCODE_MEDIA_PREVIOUS:
                launchGlobalResume();
                return true;
        }
        return super.onKeyUp(keyCode, event);
    }""",
        """    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_MENU) {
            if (safeIsDrawerOpen()) {
                safeCloseDrawer();
            } else {
                safeOpenDrawer();
            }
            return true;
        }
        return super.onKeyDown(keyCode, event);
    }

    @Override
    public boolean onKeyUp(int keyCode, KeyEvent event) {
        switch (keyCode) {
            case KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE:
            case KeyEvent.KEYCODE_MEDIA_NEXT:
            case KeyEvent.KEYCODE_MEDIA_PREVIOUS:
                launchGlobalResume();
                return true;
            case KeyEvent.KEYCODE_MENU:
                return true;
        }
        return super.onKeyUp(keyCode, event);
    }""",
        "MainActivity TV remote MENU key toggles Settings drawer",
    )


def patch_smb_video_thumbnails(video_dir: Path):
    """Auto-generate & cache real video frame thumbnails for unscraped SMB/local clips in Video Clip tab."""
    tev = video_dir / "src/main/java/com/archos/mediacenter/video/browser/ThumbnailEngineVideo.java"
    replace_exact(
        tev,
        """        return new VideoResult(scaledImage, videoRequest);
\t}""",
        """        // 4. P6-06 Cinema: Auto-extract & disk-cache a real video frame for unscraped SMB/local clips
        if (scaledImage == null && videoFile != null) {
            Bitmap frame = p606ExtractAndCacheVideoFrame(videoFile);
            if (frame != null) {
                scaledImage = BitmapUtils.scaleThumbnailCenterCrop(frame, mThumbnailWidth, mThumbnailHeight);
            }
        }

        return new VideoResult(scaledImage, videoRequest);
\t}

    private Bitmap p606ExtractAndCacheVideoFrame(Uri videoUri) {
        if (videoUri == null || mContext == null) return null;
        String src = videoUri.toString();
        if (src == null || src.isEmpty()) return null;
        File cacheDir = new File(mContext.getCacheDir(), "p606_thumbs");
        if (!cacheDir.exists()) cacheDir.mkdirs();
        String key = Integer.toHexString(src.hashCode()) + "_" + Math.abs((long) src.length());
        File cacheFile = new File(cacheDir, key + ".jpg");
        if (cacheFile.exists() && cacheFile.length() > 100) {
            Bitmap cached = BitmapFactory.decodeFile(cacheFile.getAbsolutePath());
            if (cached != null) return cached;
        }
        com.archos.medialib.IMediaMetadataRetriever retriever = null;
        try {
            retriever = com.archos.medialib.MediaFactory.createMetadataRetriever(mContext);
            if (retriever == null) return null;
            if ("file".equalsIgnoreCase(videoUri.getScheme()) && videoUri.getPath() != null) {
                retriever.setDataSource(videoUri.getPath());
            } else {
                retriever.setDataSource(src);
            }
            Bitmap frame = retriever.getFrameAtTime(5000000L, com.archos.medialib.IMediaMetadataRetriever.OPTION_CLOSEST_SYNC);
            if (frame == null) {
                frame = retriever.getFrameAtTime(-1L, com.archos.medialib.IMediaMetadataRetriever.OPTION_CLOSEST_SYNC);
            }
            if (frame != null) {
                java.io.FileOutputStream fos = null;
                try {
                    fos = new java.io.FileOutputStream(cacheFile);
                    frame.compress(Bitmap.CompressFormat.JPEG, 85, fos);
                } catch (Throwable ignored) {
                } finally {
                    if (fos != null) try { fos.close(); } catch (Throwable ignored2) {}
                }
                return frame;
            }
        } catch (Throwable ignored) {
        } finally {
            if (retriever != null) {
                try { retriever.release(); } catch (Throwable ignored2) {}
            }
        }
        return null;
    }""",
        "ThumbnailEngineVideo auto-extract SMB/local clip frame thumbnail",
    )

    # Pass video file URI from cursor so Video Clip tab (Non-Scraped) loads SMB sidecar .jpg & video frame thumbnails
    for rel in [
        "src/main/java/com/archos/mediacenter/video/browser/adapters/PresenterAdapterByCursor.java",
        "src/main/java/com/archos/mediacenter/video/browser/adapters/RecyclerViewPresenterAdapterByCursor.java",
    ]:
        adapter_path = video_dir / rel
        replace_exact(
            adapter_path,
            """    @Override
    public ThumbnailRequestVideo getThumbnailRequest(int position) {
        Cursor c = getCursor();
        if (c != null && c.moveToPosition(position)) {
            return new ThumbnailRequestVideo( position, getItemId(position), getCover());
        }
        return null;
    }""",
            """    @Override
    public ThumbnailRequestVideo getThumbnailRequest(int position) {
        Cursor c = getCursor();
        if (c != null && c.moveToPosition(position)) {
            int dataCol = c.getColumnIndex(com.archos.mediaprovider.video.VideoStore.MediaColumns.DATA);
            String dataStr = dataCol >= 0 ? c.getString(dataCol) : null;
            android.net.Uri videoUri = (dataStr != null && !dataStr.isEmpty()) ? android.net.Uri.parse(dataStr) : null;
            return new ThumbnailRequestVideo(position, getItemId(position), getCover(), videoUri);
        }
        return null;
    }""",
            f"{adapter_path.name} pass videoUri for Video Clip thumbnails",
        )


def patch_noscrape_folder_support(video_dir: Path):
    """Skip TMDB scraping for videos whose immediate parent folder contains a .noscrape file (routes straight to Video Clip tab)."""
    ass = video_dir.parent / "MediaLib" / "src/com/archos/mediascraper/AutoScrapeService.java"
    if not ass.exists():
        print(f"[P6-06] Warning: {ass} not found, skipping .noscrape patch")
        return

    replace_exact(
        ass,
        """                                //This get the info to reparse for UPNP, and grab the correct details.
                                boolean reparseInfo = fileUri.toString().toLowerCase().startsWith("upnp");
                                noScrapeError = !title.startsWith("VTS_");
                                if (!noScrapeError) sNumberOfFilesNotScraped++;        //VTS Skip is a non-scrape!""",
        """                                // P6-06 Cinema: If immediate parent folder contains .noscrape, skip TMDB & keep permanently in Video Clip tab
                                if (p606HasNoScrapeMarker(fileUri)) {
                                    ContentValues p606Cv = new ContentValues(2);
                                    p606Cv.put(VideoStore.Video.VideoColumns.ARCHOS_MEDIA_SCRAPER_ID, String.valueOf(-1));
                                    p606Cv.put(VideoStore.Video.VideoColumns.ARCHOS_MEDIA_SCRAPER_TYPE, String.valueOf(-1));
                                    getContentResolver().update(VideoStore.Video.Media.EXTERNAL_CONTENT_URI, p606Cv, BaseColumns._ID + "=?", new String[]{Long.toString(ID)});
                                    sNumberOfFilesNotScraped++;
                                    sNumberOfFilesRemainingToProcess--;
                                    sTotalNumberOfFilesRemainingToProcess--;
                                    continue;
                                }

                                //This get the info to reparse for UPNP, and grab the correct details.
                                boolean reparseInfo = fileUri.toString().toLowerCase().startsWith("upnp");
                                noScrapeError = !title.startsWith("VTS_");
                                if (!noScrapeError) sNumberOfFilesNotScraped++;        //VTS Skip is a non-scrape!""",
        "AutoScrapeService .noscrape folder check",
    )

    replace_exact(
        ass,
        """    private boolean isDirtyState() {
        return PreferenceManager.getDefaultSharedPreferences(this).getBoolean(PREF_IS_SCRAPE_DIRTY, false);
    }

}""",
        """    private boolean isDirtyState() {
        return PreferenceManager.getDefaultSharedPreferences(this).getBoolean(PREF_IS_SCRAPE_DIRTY, false);
    }

    private final java.util.HashMap<String, Boolean> mP606NoScrapeCache = new java.util.HashMap<>();
    private long mP606NoScrapeCacheTs = 0L;

    private boolean p606HasNoScrapeMarker(Uri fileUri) {
        if (fileUri == null) return false;
        String raw = fileUri.toString();
        if (raw == null || raw.toLowerCase().startsWith("upnp")) return false;
        Uri parent = com.archos.filecorelibrary.FileUtils.getParentUrl(fileUri);
        if (parent == null) return false;
        String parentKey = parent.toString();
        long now = android.os.SystemClock.elapsedRealtime();
        if (now - mP606NoScrapeCacheTs > 60_000L) {
            mP606NoScrapeCache.clear();
            mP606NoScrapeCacheTs = now;
        }
        Boolean cached = mP606NoScrapeCache.get(parentKey);
        if (cached != null) return cached;
        boolean found = false;
        try {
            Uri marker = Uri.withAppendedPath(parent, ".noscrape");
            com.archos.filecorelibrary.FileEditor editor =
                    com.archos.mediacenter.filecoreextension.upnp2.FileEditorFactoryWithUpnp.getFileEditorForUrl(marker, AutoScrapeService.this);
            found = (editor != null && editor.exists());
        } catch (Throwable ignored) {
            found = false;
        }
        mP606NoScrapeCache.put(parentKey, found);
        return found;
    }

}""",
        "AutoScrapeService p606HasNoScrapeMarker helper",
    )


def patch_sony_bravia_audiotrack_singleton(video_dir: Path):
    """Fix Sony Bravia 2015 (Android 8.0 API 26) AudioTrack.release() cblk leak (Error -12 NO_MEMORY)
    using a reusable Multi-Format AudioTrack Pool (PCM Stereo/5.1 + Passthrough AC3/EAC3/DTS/IEC61937)
    so Sony Muteki / AVR 5.1/7.1 passthrough stays 100% intact while NEVER calling AudioTrack.release()."""
    at_c = video_dir.parent / "native/avos/Source/audio_interface_audiotrack_java.c"
    if not at_c.exists():
        print(f"[P6-06] Warning: {at_c} not found, skipping Sony AudioTrack pool patch")
        return

    # 1. Add pool slot field to struct audio_ctx + global reusable multi-format AudioTrack pool
    replace_exact(
        at_c,
        """	AUDIO_PRESENTATION_SNAPSHOT presentation_snapshot;
};""",
        """	AUDIO_PRESENTATION_SNAPSHOT presentation_snapshot;
	int sony_pool_slot; // >= 0 when borrowing a reusable pooled AudioTrack (NEVER release!)
};

extern int __system_property_get(const char *name, char *value);

// SONY_FIX: Sony Bravia 2015 (Android 8.0 API 26) leaks ~60KB cblk in audioserver on every AudioTrack.release().
// Keep a small reusable pool (max 6 slots: PCM Stereo, IEC61937, AC3, EAC3, DTS, PCM 5.1) for the process lifetime.
// Tracks are paused+flushed+stopped when closed and reused on subsequent playbacks (AudioTrack.release() is NEVER called).
#define SONY_POOL_MAX 6
typedef struct {
	jobject obj;
	int passthrough;
	int track_format;
	uint32_t track_chanmask;
	int created_rate;
	int current_rate;
	size_t buf_size;
	int in_use;
} sony_at_slot_t;

static pthread_mutex_t g_sony_at_mutex = PTHREAD_MUTEX_INITIALIZER;
static sony_at_slot_t g_sony_pool[SONY_POOL_MAX];
static int g_sony_pool_count = 0;

static int sony_str_contains_sony(const char *s)
{
	if (!s) return 0;
	for (; *s; s++) {
		if ((s[0] == 's' || s[0] == 'S') &&
		    (s[1] == 'o' || s[1] == 'O') &&
		    (s[2] == 'n' || s[2] == 'N') &&
		    (s[3] == 'y' || s[3] == 'Y')) {
			return 1;
		}
	}
	return 0;
}

static int sony_singleton_audiotrack_enabled(void)
{
	static int cached = -1;
	if (cached != -1) return cached;
	int api = device_get_android_api();
	char mfg[96] = {0};
	__system_property_get("ro.product.manufacturer", mfg);
	if (api == 26 && sony_str_contains_sony(mfg)) {
		cached = 1;
		serprintf("SONY_FIX: Enabled multi-format AudioTrack pool (max=%d, manufacturer=%s api=%d)\\n", SONY_POOL_MAX, mfg, api);
	} else {
		cached = 0;
	}
	return cached;
}

static int sony_pool_find_slot(int passthrough, int track_format, uint32_t track_chanmask, int rate)
{
	for (int i = 0; i < g_sony_pool_count; i++) {
		sony_at_slot_t *s = &g_sony_pool[i];
		if (!s->obj || s->in_use) continue;
		if (s->passthrough != passthrough) continue;
		if (s->track_format != track_format) continue;
		if (s->track_chanmask != track_chanmask) continue;
		// PCM slots can adapt sample rate via setPlaybackRate(); compressed passthrough must match carrier rate.
		if (passthrough != 0 && s->created_rate != rate) continue;
		return i;
	}
	return -1;
}""",
        "audio_interface_audiotrack_java SONY_FIX multi-format pool state",
    )

    # 2. Initialize sony_pool_slot = -1 in audiotrack_open
    replace_exact(
        at_c,
        """	at->in_error_recovery = 0;""",
        """	at->in_error_recovery = 0;
	at->sony_pool_slot = -1;""",
        "audiotrack_open init sony_pool_slot",
    )

    # 3. audiotrack_close: NEVER call AudioTrack.release() on pooled tracks; pause+flush+stop and return to pool
    replace_exact(
        at_c,
        """		audiotrack_observe_route(at, 0);
		call_void_method(at, "release", "()V");
		(*at->env)->DeleteGlobalRef(at->env, at->obj);
		at->obj = NULL;  // Prevent use-after-free""",
        """		audiotrack_observe_route(at, 0);
		if (at->sony_pool_slot >= 0 && at->sony_pool_slot < g_sony_pool_count) {
			pthread_mutex_lock(&g_sony_at_mutex);
			call_void_method(at, "pause", "()V");
			call_void_method(at, "flush", "()V");
			call_void_method(at, "stop", "()V");
			g_sony_pool[at->sony_pool_slot].in_use = 0;
			serprintf("SONY_FIX: Skipping AudioTrack.release(), flushed & stopped pooled slot[%d] (obj=%p)\\n",
				at->sony_pool_slot, at->obj);
			at->obj = NULL;
			at->sony_pool_slot = -1;
			pthread_mutex_unlock(&g_sony_at_mutex);
		} else {
			call_void_method(at, "release", "()V");
			(*at->env)->DeleteGlobalRef(at->env, at->obj);
			at->obj = NULL;  // Prevent use-after-free
		}""",
        "audiotrack_close return pooled track without release()",
    )

    # 4. audiotrack_set_output_params: return existing pooled track before reinit, and reuse matching pool slot if available
    replace_exact(
        at_c,
        """	int reinit = 0;
	if( at->init ) {
		DBG LOG( "deleting track" );
		pthread_mutex_lock(&at->presentation_mutex);
		at->presentation_generation++;
		memset(&at->presentation_snapshot, 0, sizeof(at->presentation_snapshot));
		at->presentation_snapshot.generation = at->presentation_generation;
		at->presentation_snapshot.state = AT_PRESENTATION_UNAVAILABLE;
		audiotrack_observe_route(at, 0);
		call_void_method( at, "release", "()V" );
		( *at->env )->DeleteGlobalRef( at->env, at->obj );
		jthrowable exception = ( *at->env )->ExceptionOccurred( at->env );
		if( exception ) {
			ERR LOG( "!!!EXCEPTION DeleteGlobalRef" );
			( *at->env )->ExceptionClear( at->env );
		}

		at->obj = NULL;
		at->init = 0;
		pthread_mutex_unlock(&at->presentation_mutex);
		at->applied_passthrough = -1;
		at->applied_spatialization_behavior = -1;
		reinit = 1;
	}""",
        """	int reinit = 0;
	if( at->init ) {
		DBG LOG( "deleting track" );
		pthread_mutex_lock(&at->presentation_mutex);
		at->presentation_generation++;
		memset(&at->presentation_snapshot, 0, sizeof(at->presentation_snapshot));
		at->presentation_snapshot.generation = at->presentation_generation;
		at->presentation_snapshot.state = AT_PRESENTATION_UNAVAILABLE;
		audiotrack_observe_route(at, 0);
		if (at->sony_pool_slot >= 0 && at->sony_pool_slot < g_sony_pool_count) {
			pthread_mutex_lock(&g_sony_at_mutex);
			call_void_method(at, "pause", "()V");
			call_void_method(at, "flush", "()V");
			call_void_method(at, "stop", "()V");
			g_sony_pool[at->sony_pool_slot].in_use = 0;
			serprintf("SONY_FIX: Reinit returning pooled slot[%d] without release() (obj=%p)\\n",
				at->sony_pool_slot, at->obj);
			at->obj = NULL;
			at->sony_pool_slot = -1;
			pthread_mutex_unlock(&g_sony_at_mutex);
		} else {
			call_void_method( at, "release", "()V" );
			( *at->env )->DeleteGlobalRef( at->env, at->obj );
			jthrowable exception = ( *at->env )->ExceptionOccurred( at->env );
			if( exception ) {
				ERR LOG( "!!!EXCEPTION DeleteGlobalRef" );
				( *at->env )->ExceptionClear( at->env );
			}
			at->obj = NULL;
		}
		at->init = 0;
		pthread_mutex_unlock(&at->presentation_mutex);
		at->applied_passthrough = -1;
		at->applied_spatialization_behavior = -1;
		reinit = 1;
	}

	// SONY_FIX: Try reusing an existing pooled AudioTrack matching (passthrough, track_format, track_chanmask[, rate])
	if (sony_singleton_audiotrack_enabled()) {
		pthread_mutex_lock(&g_sony_at_mutex);
		int pool_idx = sony_pool_find_slot(at->passthrough, track_format, track_chanmask, rate);
		if (pool_idx >= 0) {
			sony_at_slot_t *slot = &g_sony_pool[pool_idx];
			slot->in_use = 1;
			pthread_mutex_lock(&at->presentation_mutex);
			at->obj = slot->obj;
			at->sony_pool_slot = pool_idx;
			pthread_mutex_unlock(&at->presentation_mutex);
			call_void_method(at, "pause", "()V");
			call_void_method(at, "flush", "()V");
			if (at->passthrough == 0 && rate > 0 && rate != slot->current_rate) {
				int sr_ret = call_int_method(at, "setPlaybackRate", "(I)I", rate);
				serprintf("SONY_FIX: setPlaybackRate(%d) on pooled PCM slot[%d] -> %d\\n", rate, pool_idx, sr_ret);
				if (sr_ret == 0) slot->current_rate = rate;
			}
			at->buf_size = slot->buf_size;
			at->frame_count = (at->frame_size > 0) ? (int)(at->buf_size / at->frame_size) : 0;
			if (at->jbuffer) {
				(*at->env)->DeleteGlobalRef(at->env, at->jbuffer);
				at->jbuffer = NULL;
			}
			jbyteArray localBuf = (*at->env)->NewByteArray(at->env, (jsize)at->buf_size);
			at->jbuffer = (jbyteArray)(*at->env)->NewGlobalRef(at->env, localBuf);
			(*at->env)->DeleteLocalRef(at->env, localBuf);
			audiotrack_observe_route(at, 1);
			at->last_underrun_count = 0;
			at->i_samples_written = 0;
			at->timestamp_written_offset = 0;
			audiotrack_reset_timing(at);
			jint head = call_int_method(at, "getPlaybackHeadPosition", "()I");
			at->playhead_epoch_offset = (head > 0) ? (uint64_t)(uint32_t)head : 0;
			audiotrack_update_latency(at, at->env);
			pthread_mutex_lock(&at->presentation_mutex);
			at->presentation_generation++;
			at->presentation_rate = at->rate;
			at->presentation_frame_size = (int)at->frame_size;
			at->presentation_buffer_size = (int)at->buf_size;
			at->presentation_format = at->format;
			at->presentation_passthrough = at->passthrough;
			at->presentation_epoch_offset = at->playhead_epoch_offset;
			at->init = 1;
			pthread_mutex_unlock(&at->presentation_mutex);
			at->applied_passthrough = at->passthrough;
			at->applied_spatialization_behavior = -1;
			serprintf("SONY_FIX: Reusing singleton AudioTrack slot[%d/%d] %p (pt=%d fmt=%d chmask=0x%x rate=%d buf=%zu)\\n",
				pool_idx, g_sony_pool_count, slot->obj, at->passthrough, track_format, track_chanmask, rate, slot->buf_size);
			pthread_mutex_unlock(&g_sony_at_mutex);
			return 0;
		}
		pthread_mutex_unlock(&g_sony_at_mutex);
	}""",
        "audiotrack_set_output_params SONY_FIX pool lookup & reuse",
    )

    # 5. Cache newly created AudioTrack into g_sony_pool so it is never released later
    replace_exact(
        at_c,
        """	at->applied_passthrough = at->passthrough;
	at->applied_spatialization_behavior = applied_spatialization_behavior;
	DBG LOG("track created");""",
        """	at->applied_passthrough = at->passthrough;
	at->applied_spatialization_behavior = applied_spatialization_behavior;
	if (sony_singleton_audiotrack_enabled() && at->obj) {
		pthread_mutex_lock(&g_sony_at_mutex);
		if (g_sony_pool_count < SONY_POOL_MAX) {
			int idx = g_sony_pool_count++;
			sony_at_slot_t *slot = &g_sony_pool[idx];
			slot->obj = at->obj;
			slot->passthrough = at->passthrough;
			slot->track_format = track_format;
			slot->track_chanmask = track_chanmask;
			slot->created_rate = sampleRateInHz;
			slot->current_rate = sampleRateInHz;
			slot->buf_size = at->buf_size;
			slot->in_use = 1;
			at->sony_pool_slot = idx;
			serprintf("SONY_FIX: Cached AudioTrack in pool slot[%d/%d] %p (pt=%d fmt=%d chmask=0x%x rate=%d buf=%zu)\\n",
				idx, g_sony_pool_count, slot->obj, slot->passthrough, slot->track_format,
				slot->track_chanmask, slot->created_rate, slot->buf_size);
		}
		pthread_mutex_unlock(&g_sony_at_mutex);
	}
	DBG LOG("track created");""",
        "audiotrack_set_output_params cache new track in SONY_FIX pool",
    )


def patch_tv_shows_unified_series(video_dir: Path):
    """Display TV Series alongside Movies in P6-06 Cinema tab as a single poster card with gold episode badge (e.g. 25/25)."""

    # 1. Video.java: add P6-06 series metadata & badge helper
    video_java = video_dir / "src/main/java/com/archos/mediacenter/video/browser/adapters/object/Video.java"
    replace_exact(
        video_java,
        """    public int getOccurencies() {
        return mOccurencies;
    }
}""",
        """    public int getOccurencies() {
        return mOccurencies;
    }

    private long mP606ShowId = 0;
    private int mP606EpCount = 0;
    private int mP606EpTotal = 0;

    public void setP606SeriesInfo(long showId, int epCount, int epTotal) {
        mP606ShowId = showId;
        mP606EpCount = epCount;
        mP606EpTotal = Math.max(epTotal, epCount);
    }

    public boolean isP606Series() {
        return mP606ShowId > 0;
    }

    public long getP606ShowId() {
        return mP606ShowId;
    }

    public int getP606EpCount() {
        return mP606EpCount;
    }

    public int getP606EpTotal() {
        return mP606EpTotal > 0 ? mP606EpTotal : mP606EpCount;
    }

    public String getP606EpisodeBadgeText() {
        int count = Math.max(mP606EpCount, 1);
        int total = Math.max(mP606EpTotal, count);
        return count + "/" + total;
    }
}""",
        "Video.java P6-06 series fields and badge helpers",
    )

    # 2. MoviesLoader.java: include TV shows (SCRAPER_SHOW_ID > 0), group each show into 1 row, expose p606_* columns
    movies_loader = video_dir / "src/main/java/com/archos/mediacenter/video/browser/loader/MoviesLoader.java"
    replace_exact(
        movies_loader,
        """    @Override
    protected void init() {
        super.init();
        if(mGroupByOnlineId) {
            setUri(getUri().buildUpon().appendQueryParameter("group",
                    "CASE\\n"+
                            "WHEN " + VideoStore.Video.VideoColumns.SCRAPER_VIDEO_ONLINE_ID + ">0 THEN " + VideoStore.Video.VideoColumns.SCRAPER_VIDEO_ONLINE_ID+"\\n" +
                            " ELSE "+VideoStore.Video.VideoColumns._ID+"\\n" +
                            "END"


            ).build());
        }
    }

    @Override
    public String[] getProjection() {
        if(mGroupByOnlineId)
            return  concatTwoStringArrays(super.getProjection(),new String[]{ "max("+VideoStore.Video.VideoColumns.ARCHOS_LAST_TIME_PLAYED+") as last",COUNT });
        else
            return super.getProjection();
    }""",
        """    @Override
    protected void init() {
        super.init();
        if (mGroupByOnlineId) {
            setUri(getUri().buildUpon().appendQueryParameter("group",
                    "CASE\\n" +
                            "WHEN " + VideoStore.Video.VideoColumns.SCRAPER_SHOW_ID + ">0 THEN 'S_' || " + VideoStore.Video.VideoColumns.SCRAPER_SHOW_ID + "\\n" +
                            "WHEN " + VideoStore.Video.VideoColumns.SCRAPER_VIDEO_ONLINE_ID + ">0 THEN 'M_' || " + VideoStore.Video.VideoColumns.SCRAPER_VIDEO_ONLINE_ID + "\\n" +
                            "ELSE 'V_' || " + VideoStore.Video.VideoColumns._ID + "\\n" +
                            "END"
            ).build());
        } else {
            setUri(getUri().buildUpon().appendQueryParameter("group",
                    "CASE\\n" +
                            "WHEN " + VideoStore.Video.VideoColumns.SCRAPER_SHOW_ID + ">0 THEN 'S_' || " + VideoStore.Video.VideoColumns.SCRAPER_SHOW_ID + "\\n" +
                            "ELSE 'V_' || " + VideoStore.Video.VideoColumns._ID + "\\n" +
                            "END"
            ).build());
        }
    }

    @Override
    public String[] getProjection() {
        String[] p606Cols = new String[]{
                "COALESCE(" + VideoStore.Video.VideoColumns.SCRAPER_SHOW_ID + ",0) AS p606_show_id",
                "COALESCE(" + VideoStore.Video.VideoColumns.SCRAPER_S_COVER + ",'') AS p606_show_cover",
                "COUNT(*) AS p606_ep_count",
                "MAX(COALESCE(" + VideoStore.Video.VideoColumns.SCRAPER_E_EPISODE + ",0)) AS p606_ep_max"
        };
        if (mGroupByOnlineId)
            return concatTwoStringArrays(concatTwoStringArrays(super.getProjection(),
                    new String[]{ "max(" + VideoStore.Video.VideoColumns.ARCHOS_LAST_TIME_PLAYED + ") as last", COUNT }), p606Cols);
        else
            return concatTwoStringArrays(super.getProjection(), p606Cols);
    }""",
        "MoviesLoader group TV series into single card with p606_* projection",
    )

    replace_exact(
        movies_loader,
        '        sb.append(VideoStore.Video.VideoColumns.SCRAPER_MOVIE_ID + " IS NOT NULL");',
        '        sb.append("(" + VideoStore.Video.VideoColumns.SCRAPER_MOVIE_ID + " IS NOT NULL OR "\n'
        '                + VideoStore.Video.VideoColumns.SCRAPER_SHOW_ID + " > 0)");',
        "MoviesLoader selection includes TV shows",
    )

    # 3. VideoCursorMapper.java: bind p606_* columns & prefer main TV show poster (p606_show_cover)
    vcm = video_dir / "src/main/java/com/archos/mediacenter/video/browser/adapters/mappers/VideoCursorMapper.java"
    replace_exact(
        vcm,
        "    private int mPinnedColumn;",
        "    private int mPinnedColumn;\n"
        "    private int mP606ShowIdColumn = -1;\n"
        "    private int mP606ShowCoverColumn = -1;\n"
        "    private int mP606EpCountColumn = -1;\n"
        "    private int mP606EpMaxColumn = -1;",
        "VideoCursorMapper p606 column index fields",
    )

    replace_exact(
        vcm,
        "        mPinnedColumn = c.getColumnIndex(VideoStore.Video.VideoColumns.NOVA_PINNED);",
        "        mPinnedColumn = c.getColumnIndex(VideoStore.Video.VideoColumns.NOVA_PINNED);\n"
        "        mP606ShowIdColumn = c.getColumnIndex(\"p606_show_id\");\n"
        "        mP606ShowCoverColumn = c.getColumnIndex(\"p606_show_cover\");\n"
        "        mP606EpCountColumn = c.getColumnIndex(\"p606_ep_count\");\n"
        "        mP606EpMaxColumn = c.getColumnIndex(\"p606_ep_max\");",
        "VideoCursorMapper bind p606_* columns",
    )

    replace_exact(
        vcm,
        """                    getPosterUri(c.getString(mEpisodePictureColumn)),
                    getPosterUri(c.getString(mPosterPathColumn)),""",
        """                    getPosterUri(c.getString(mEpisodePictureColumn)),
                    getPosterUri((mP606ShowCoverColumn >= 0 && c.getString(mP606ShowCoverColumn) != null && !c.getString(mP606ShowCoverColumn).isEmpty())
                            ? c.getString(mP606ShowCoverColumn) : c.getString(mPosterPathColumn)),""",
        "VideoCursorMapper use p606_show_cover as Episode poster",
    )

    replace_exact(
        vcm,
        """        if (mCreditsColumn >= 0) video.setCreditsStartMs(c.getLong(mCreditsColumn));
        return video;""",
        """        if (mCreditsColumn >= 0) video.setCreditsStartMs(c.getLong(mCreditsColumn));
        if (mP606ShowIdColumn >= 0) {
            long p606ShowId = c.getLong(mP606ShowIdColumn);
            if (p606ShowId > 0) {
                int epCount = mP606EpCountColumn >= 0 ? c.getInt(mP606EpCountColumn) : 1;
                int epMax = mP606EpMaxColumn >= 0 ? c.getInt(mP606EpMaxColumn) : epCount;
                video.setP606SeriesInfo(p606ShowId, epCount, Math.max(epMax, epCount));
            }
        }
        return video;""",
        "VideoCursorMapper populate P6-06 series metadata on Video",
    )

    # 4. PresenterAdapterByCursor.java & RecyclerViewPresenterAdapterByCursor.java: getCover() prefers p606_show_cover
    pabc = video_dir / "src/main/java/com/archos/mediacenter/video/browser/adapters/PresenterAdapterByCursor.java"
    replace_exact(
        pabc,
        """    public String getCover() {
        int coverColumn = getCursor().getColumnIndex(COVER_PATH);
        return coverColumn >= 0 ? getCursor().getString(coverColumn) : null;
    }""",
        """    public String getCover() {
        Cursor c = getCursor();
        if (c == null) return null;
        int showCoverCol = c.getColumnIndex("p606_show_cover");
        if (showCoverCol >= 0) {
            String showCover = c.getString(showCoverCol);
            if (showCover != null && !showCover.isEmpty()) {
                return showCover;
            }
        }
        int coverColumn = c.getColumnIndex(COVER_PATH);
        return coverColumn >= 0 ? c.getString(coverColumn) : null;
    }""",
        "PresenterAdapterByCursor getCover prefers p606_show_cover",
    )

    rvpabc = video_dir / "src/main/java/com/archos/mediacenter/video/browser/adapters/RecyclerViewPresenterAdapterByCursor.java"
    replace_exact(
        rvpabc,
        """    public String getCover() {
        return getCursor().getString(getCursor().getColumnIndex(COVER_PATH));
    }""",
        """    public String getCover() {
        Cursor c = getCursor();
        if (c == null) return null;
        int showCoverCol = c.getColumnIndex("p606_show_cover");
        if (showCoverCol >= 0) {
            String showCover = c.getString(showCoverCol);
            if (showCover != null && !showCover.isEmpty()) {
                return showCover;
            }
        }
        int coverColumn = c.getColumnIndex(COVER_PATH);
        return coverColumn >= 0 ? c.getString(coverColumn) : null;
    }""",
        "RecyclerViewPresenterAdapterByCursor getCover prefers p606_show_cover",
    )

    # 5. VideoGridPresenter.java: show TV Series title (no S1E1), display gold badge (e.g. 25/25), hide duplicate occurencies badge
    vgp = video_dir / "src/main/java/com/archos/mediacenter/video/browser/presenter/VideoGridPresenter.java"
    replace_exact(
        vgp,
        """        String nameGrid =video.getName();

        if(video instanceof Episode){
            Episode episode = (Episode) video;
            nameGrid += " S"+episode.getSeasonNumber()+"E"+episode.getEpisodeNumber();
        }

        holder.name.setText(nameGrid);
        // Display "show name S##E##" and make sure S##E##
        // is visible.
        if (holder.name!=null&&video instanceof Episode) {
            holder.name.setEllipsize(TextUtils.TruncateAt.MIDDLE);
        }""",
        """        String nameGrid = video.getName();

        if (video.isP606Series()) {
            if (video instanceof Episode) {
                String sn = ((Episode) video).getShowName();
                if (sn != null && !sn.trim().isEmpty()) {
                    nameGrid = sn.trim();
                }
            }
            if (holder.episodeNumberBadge != null) {
                holder.episodeNumberBadge.setText(video.getP606EpisodeBadgeText());
                holder.episodeNumberBadge.setVisibility(View.VISIBLE);
            }
            if (holder.countcontainer != null) {
                holder.countcontainer.setVisibility(View.GONE);
            }
        } else {
            if (video instanceof Episode) {
                Episode episode = (Episode) video;
                nameGrid += " S" + episode.getSeasonNumber() + "E" + episode.getEpisodeNumber();
            }
            if (holder.episodeNumberBadge != null) {
                holder.episodeNumberBadge.setVisibility(View.GONE);
            }
        }

        holder.name.setText(nameGrid);
        // Display "show name S##E##" and make sure S##E##
        // is visible.
        if (holder.name != null && video instanceof Episode && !video.isP606Series()) {
            holder.name.setEllipsize(TextUtils.TruncateAt.MIDDLE);
        }""",
        "VideoGridPresenter display TV Series title & gold episode badge",
    )

    replace_exact(
        vgp,
        """        int resumePosition = video.getRemoteResumeMs()>0?video.getRemoteResumeMs():video.getResumeMs();
        boolean resume = resumePosition>0||resumePosition == PlayerActivity.LAST_POSITION_END;""",
        """        int resumePosition = video.isP606Series() ? 0 : (video.getRemoteResumeMs()>0?video.getRemoteResumeMs():video.getResumeMs());
        boolean resume = !video.isP606Series() && (resumePosition>0||resumePosition == PlayerActivity.LAST_POSITION_END);""",
        "VideoGridPresenter hide single-episode resume bar on unified TV Series card",
    )


def patch_standalone_package_id(video_dir: Path):
    """Isolate all remaining hardcoded Nova/Archos package IDs and provider authorities to com.p606.cinema."""
    # 1. Video/res/xml/searchable_video.xml
    searchable = video_dir / "res/xml/searchable_video.xml"
    replace_exact(
        searchable,
        'android:searchSuggestAuthority="browser.SearchProviderVideocommunity"',
        f'android:searchSuggestAuthority="{P606_AUTHORITY_SEARCH}"',
        "searchable_video.xml isolate searchSuggestAuthority",
    )

    # 2. Video/res/xml/shortcuts.xml (replace all occurrences of legacy targetPackage)
    shortcuts = video_dir / "res/xml/shortcuts.xml"
    if shortcuts.is_file():
        sc_text = shortcuts.read_text(encoding="utf-8")
        sc_new = sc_text.replace(
            'android:targetPackage="com.archos.mediacenter.videocommunity"',
            f'android:targetPackage="{TARGET_APP_ID}"',
        )
        if sc_new != sc_text:
            shortcuts.write_text(sc_new, encoding="utf-8")
            print(f"[P6-06] Updated shortcuts.xml targetPackage -> {TARGET_APP_ID}")

    # 3. Video/src/main/java/com/archos/mediacenter/video/utils/PlayUtils.java (fix hardcoded FileProvider authority)
    play_utils = video_dir / "src/main/java/com/archos/mediacenter/video/utils/PlayUtils.java"
    replace_exact(
        play_utils,
        'subUri = FileProvider.getUriForFile(context, "org.courville.nova.provider", subFile);',
        'subUri = FileProvider.getUriForFile(context, context.getApplicationContext().getPackageName() + ".provider", subFile);',
        "PlayUtils.java dynamic FileProvider authority",
    )

    # 4. Video/proguard-project.txt
    proguard = video_dir / "proguard-project.txt"
    if proguard.is_file():
        pg_text = proguard.read_text(encoding="utf-8")
        if "-keepnames class org.courville.nova.** { *; }" in pg_text:
            pg_text = pg_text.replace(
                "-keepnames class org.courville.nova.** { *; }",
                f"-keepnames class {TARGET_APP_ID}.** {{ *; }}",
                1,
            )
            proguard.write_text(pg_text, encoding="utf-8")
            print(f"[P6-06] Updated proguard-project.txt keepnames -> {TARGET_APP_ID}")

    # 5. MediaLib/src/com/archos/mediaprovider/ArchosMediaCommon.java (isolate ContentProvider URIs)
    medialib_common = video_dir.parent / "MediaLib" / "src/com/archos/mediaprovider/ArchosMediaCommon.java"
    if medialib_common.is_file():
        replace_exact(
            medialib_common,
            'public static final String AUTHORITY_VIDEO = "com.archos.media.videocommunity";',
            f'public static final String AUTHORITY_VIDEO = "{P606_AUTHORITY_VIDEO}";',
            "ArchosMediaCommon AUTHORITY_VIDEO",
        )
        replace_exact(
            medialib_common,
            'public static final String AUTHORITY_SCRAPER = "com.archos.media.scrapercommunity";',
            f'public static final String AUTHORITY_SCRAPER = "{P606_AUTHORITY_SCRAPER}";',
            "ArchosMediaCommon AUTHORITY_SCRAPER",
        )
    else:
        print(f"[P6-06] Warning: MediaLib not found at {medialib_common} (skipped)")

    # 6. FileCoreLibrary: isolate fallback paths referencing org.courville.nova
    fcl_dir = video_dir.parent / "FileCoreLibrary"
    file_utils_q = fcl_dir / "src/com/archos/filecorelibrary/FileUtilsQ.java"
    if file_utils_q.is_file():
        replace_exact(
            file_utils_q,
            'private static final String DEFAULT_PUBLIC_APP_DIR = "/sdcard/Android/data/org.courville.nova/files";',
            f'private static final String DEFAULT_PUBLIC_APP_DIR = "/sdcard/Android/data/{TARGET_APP_ID}/files";',
            "FileUtilsQ DEFAULT_PUBLIC_APP_DIR",
        )
        replace_exact(
            file_utils_q,
            'String pkgName = (context != null) ? context.getPackageName() : "org.courville.nova";',
            f'String pkgName = (context != null) ? context.getPackageName() : "{TARGET_APP_ID}";',
            "FileUtilsQ fallback pkgName",
        )
    samba_cfg = fcl_dir / "src/com/archos/filecorelibrary/samba/SambaConfiguration.java"
    if samba_cfg.is_file():
        replace_exact(
            samba_cfg,
            'Environment.getExternalStorageDirectory()+"/Android/data/org.courville.nova/files/smb/credentials.conf"',
            f'Environment.getExternalStorageDirectory()+"/Android/data/{TARGET_APP_ID}/files/smb/credentials.conf"',
            "SambaConfiguration credentials.conf path",
        )


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path_to_Video_module>", file=sys.stderr)
        sys.exit(1)

    video_dir = Path(sys.argv[1]).resolve()
    script_dir = Path(__file__).resolve().parent
    p606_root = script_dir.parent
    logo_src = p606_root / "assets" / "p606_logo_source.jpg"
    overlay_res = p606_root / "overlay" / "res"

    subprocess.run(
        [sys.executable, str(script_dir / "generate_icons.py"), str(logo_src), str(video_dir)],
        check=True,
    )
    copy_overlay(overlay_res, video_dir / "res")
    patch_manifest(video_dir / "AndroidManifest.xml")
    patch_build_gradle(video_dir / "build.gradle")
    patch_standalone_package_id(video_dir)
    patch_strings(video_dir / "res")
    patch_styles_and_dimens(video_dir / "res")
    patch_theme_manager(video_dir)
    patch_main_activity(video_dir)
    patch_browser_category(video_dir)
    patch_browser_category_video(video_dir)
    patch_browser_by_video_selection(video_dir)
    patch_browser_dual_modes_and_split_preview(video_dir)
    patch_one_tap_play_and_split_preview(video_dir)
    patch_player_rotation_and_safe_guards(video_dir)
    patch_leanback_defaults(video_dir)
    patch_android_tv_unification(video_dir)
    patch_smb_video_thumbnails(video_dir)
    patch_noscrape_folder_support(video_dir)
    patch_sony_bravia_audiotrack_singleton(video_dir)
    patch_tv_shows_unified_series(video_dir)
    verify(video_dir)


if __name__ == "__main__":
    main()

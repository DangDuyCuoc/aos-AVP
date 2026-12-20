#!/usr/bin/env python3
"""Generate all P6-06 Cinema launcher icons, round icons, adaptive foregrounds, and TV banners."""

import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw

MIPMAP_SIZES = {
    "mdpi": 48,
    "hdpi": 72,
    "xhdpi": 96,
    "xxhdpi": 144,
    "xxxhdpi": 192,
}

ADAPTIVE_FG_SIZES = {
    "mdpi": 108,
    "hdpi": 162,
    "xhdpi": 216,
    "xxhdpi": 324,
    "xxxhdpi": 432,
}

TV_BANNER_SIZES = {
    "mdpi": (160, 90),
    "hdpi": (240, 135),
    "xhdpi": (320, 180),
    "xxhdpi": (480, 270),
    "xxxhdpi": (640, 360),
}


def make_square_canvas(src: Image.Image, size: int, fill_ratio: float = 0.96, bg_color=(0, 0, 0, 255)) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), bg_color)
    target = max(1, int(round(size * fill_ratio)))
    img = src.copy()
    img.thumbnail((target, target), Image.Resampling.LANCZOS)
    x = (size - img.width) // 2
    y = (size - img.height) // 2
    canvas.paste(img, (x, y), img)
    return canvas


def make_round_icon(src: Image.Image, size: int) -> Image.Image:
    sq = make_square_canvas(src, size, fill_ratio=0.96, bg_color=(0, 0, 0, 255))
    # Anti-aliased circular mask at 4x resolution
    scale = 4
    mask_big = Image.new("L", (size * scale, size * scale), 0)
    draw = ImageDraw.Draw(mask_big)
    draw.ellipse((0, 0, size * scale - 1, size * scale - 1), fill=255)
    mask = mask_big.resize((size, size), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(sq, (0, 0), mask)
    return out


def make_adaptive_foreground(src: Image.Image, size: int) -> Image.Image:
    # Keep logo inside Android adaptive icon safe zone (66/108 ≈ 61%, use 68% for crisp visual weight)
    return make_square_canvas(src, size, fill_ratio=0.68, bg_color=(0, 0, 0, 0))


def make_tv_banner(src: Image.Image, width: int, height: int) -> Image.Image:
    # Full-bleed 16:9 center-crop from dedicated TV banner artwork (no black corner bars)
    img = src.copy()
    target_ratio = width / float(height)
    src_ratio = img.width / float(img.height)
    if src_ratio > target_ratio:
        new_w = int(round(img.height * target_ratio))
        left = (img.width - new_w) // 2
        img = img.crop((left, 0, left + new_w, img.height))
    elif src_ratio < target_ratio:
        new_h = int(round(img.width / target_ratio))
        top = (img.height - new_h) // 2
        img = img.crop((0, top, img.width, top + new_h))
    return img.resize((width, height), Image.Resampling.LANCZOS)


def remove_if_exists(path: Path):
    if path.exists():
        path.unlink()


def main():
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <source_logo_image> <video_module_dir>", file=sys.stderr)
        sys.exit(1)

    src_path = Path(sys.argv[1]).resolve()
    video_dir = Path(sys.argv[2]).resolve()
    res_dir = video_dir / "res"

    if not src_path.is_file():
        raise FileNotFoundError(f"Source logo not found: {src_path}")
    if not res_dir.is_dir():
        raise FileNotFoundError(f"Video res/ dir not found: {res_dir}")

    src_img = Image.open(src_path).convert("RGBA")
    banner_src_path = src_path.parent / "p606_tv_banner_source.jpg"
    banner_src_img = Image.open(banner_src_path).convert("RGBA") if banner_src_path.is_file() else src_img

    # 1. Generate all mipmap densities for phone icons (unchanged) and remove legacy .webp icons
    for density, px in MIPMAP_SIZES.items():
        d_dir = res_dir / f"mipmap-{density}"
        d_dir.mkdir(parents=True, exist_ok=True)
        for legacy in ("ic_launcher.webp", "ic_launcher_round.webp", "ic_launcher_foreground.webp",
                       "nova.webp", "nova_foreground.webp", "nova_private.webp"):
            remove_if_exists(d_dir / legacy)

        launcher_img = make_square_canvas(src_img, px, fill_ratio=0.96)
        round_img = make_round_icon(src_img, px)
        fg_img = make_adaptive_foreground(src_img, ADAPTIVE_FG_SIZES[density])

        launcher_img.save(d_dir / "ic_launcher.png", format="PNG", optimize=True)
        round_img.save(d_dir / "ic_launcher_round.png", format="PNG", optimize=True)
        fg_img.save(d_dir / "ic_launcher_foreground.png", format="PNG", optimize=True)

        launcher_img.save(d_dir / "nova.png", format="PNG", optimize=True)
        fg_img.save(d_dir / "nova_foreground.png", format="PNG", optimize=True)
        launcher_img.save(d_dir / "nova_private.png", format="PNG", optimize=True)

    # 2. Generate 16:9 Android TV banners across all drawable-*dpi and mipmap-*dpi densities (320x180 at xhdpi)
    for density, (w, h) in TV_BANNER_SIZES.items():
        banner = make_tv_banner(banner_src_img, w, h)
        d_dir = res_dir / f"drawable-{density}"
        d_dir.mkdir(parents=True, exist_ok=True)
        remove_if_exists(d_dir / "nova_banner.webp")
        banner.save(d_dir / "nova_banner.png", format="PNG", optimize=True)

        m_dir = res_dir / f"mipmap-{density}"
        m_dir.mkdir(parents=True, exist_ok=True)
        remove_if_exists(m_dir / "nova_banner.webp")
        banner.save(m_dir / "nova_banner.png", format="PNG", optimize=True)

    # 3. Replace top-level store/web icons
    store_icon = make_square_canvas(src_img, 512, fill_ratio=0.96)
    store_icon.save(video_dir / "ic_launcher-playstore.png", format="PNG", optimize=True)
    store_icon.save(video_dir / "ic_launcher-web.png", format="PNG", optimize=True)
    if (video_dir / "nova-playstore.png").exists():
        store_icon.save(video_dir / "nova-playstore.png", format="PNG", optimize=True)

    print("[P6-06 Cinema] Generated all phone icons + 16:9 Android TV banners (drawable-*dpi & mipmap-*dpi).")


if __name__ == "__main__":
    main()

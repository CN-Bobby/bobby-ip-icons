"""Generate the sunglasses-beagle icon family, full platform set.

Strategy
--------
The source SVGs are clean vector with a rounded gradient tile + transparent
outer corners (viewBox 0 0 512 512). We render with headless Chrome because
svglib cannot handle the clipPath/filter stack used here.

Three render variants per semantic icon:
  * faithful  - original SVG, rounded tile, transparent corners
  * unmasked  - square opaque background from the tile's darkest stop color,
                no baked rounding, for Apple / Android system masking
  * foreground - remove the tile rects, keep the dog + feature badge,
                for Android 108dp adaptive foreground (kept inside 66dp safe zone)

Then export to the same platform layout used by the shiba family.

Usage
-----
    python tools/build_beagle_icons.py [--series <id>]

The series id defaults to ``beagle-sunglasses``; inputs are read from
``source/<series>/*.svg`` and outputs go to ``icons/<series>/`` plus previews
in ``catalog/<series>/``. Requires Pillow + numpy and a headless Chrome
(``CHROME_PATH`` env var overrides auto-detection).
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import icon_export_lib as lib  # noqa: E402

SRC_DIR = REPO_ROOT / "source" / "beagle-sunglasses"
OUT = REPO_ROOT / "icons" / "beagle-sunglasses"
PREVIEW_DIR = REPO_ROOT / "catalog" / "beagle-sunglasses"
CHROME = (
    os.environ.get("CHROME_PATH")
    or shutil.which("chrome")
    or shutil.which("google-chrome")
    or r"C:/Program Files/Google/Chrome/Application/chrome.exe"
)

MASTER_PX = 1024
IOS_SIZES = [
    ("iPhone_Notification_20@2x", 40), ("iPhone_Notification_20@3x", 60),
    ("iPhone_Settings_29@2x", 58), ("iPhone_Settings_29@3x", 87),
    ("iPhone_Spotlight_40@2x", 80), ("iPhone_Spotlight_40@3x", 120),
    ("iPhone_Home_60@2x", 120), ("iPhone_Home_60@3x", 180),
    ("iPad_Notification_20", 20), ("iPad_Notification_20@2x", 40),
    ("iPad_Settings_29", 29), ("iPad_Settings_29@2x", 58),
    ("iPad_Spotlight_40", 40), ("iPad_Spotlight_40@2x", 80),
    ("iPad_Home_76", 76), ("iPad_Home_76@2x", 152),
    ("iPad_Pro_83.5@2x", 167), ("AppStore_1024", 1024),
]
WIN_SIZES = [16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 128, 256]


def render_svg(svg_text: str, px: int = MASTER_PX) -> Image.Image:
    """Render SVG to a transparent RGBA PNG via headless Chrome."""
    html = (
        "<!doctype html><html><head><meta charset='utf-8'><style>"
        "html,body{margin:0;padding:0;background:transparent;"
        f"width:{px}px;height:{px}px;overflow:hidden}}"
        f"svg{{display:block;width:{px}px;height:{px}px}}"
        "</style></head><body>" + svg_text + "</body></html>"
    )
    with tempfile.TemporaryDirectory() as td:
        hp = Path(td) / "page.html"
        op = Path(td) / "shot.png"
        hp.write_text(html, encoding="utf-8")
        cmd = [
            CHROME, "--headless", "--disable-gpu", "--no-sandbox",
            "--hide-scrollbars", "--default-background-color=00000000",
            f"--window-size={px},{px}", f"--screenshot={op}", hp.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return Image.open(op).convert("RGBA")


def tile_colors(text: str) -> tuple[str, str]:
    """Extract the tile gradient stops to pick a solid unmasked background."""
    m = re.search(r'<linearGradient id="tile"[^>]*>(.*?)</linearGradient>', text, re.S)
    stops = re.findall(r'stop-color="(#[0-9A-Fa-f]{6})"', m.group(1)) if m else []
    return (stops[0] if stops else "#00C7AB", stops[-1] if len(stops) > 1 else "#008B85")


def make_variants(text: str) -> tuple[str, str, str, str]:
    """Produce faithful / unmasked / foreground SVG strings + solid bg color."""
    c0, c1 = tile_colors(text)
    # solid bg: blend of the two gradient ends, slightly toward the darker end
    rgb0 = tuple(int(c0[i:i + 2], 16) for i in (1, 3, 5))
    rgb1 = tuple(int(c1[i:i + 2], 16) for i in (1, 3, 5))
    solid = tuple((a + b) // 2 for a, b in zip(rgb0, rgb1))
    bg = "#%02X%02X%02X" % solid

    # Remove the three tile rects (gradient fill, light overlay, rim stroke).
    rect_pat = re.compile(r'<rect[^>]*(?:fill="url\(#tile\)"|fill="url\(#tileLight\)"|stroke="url\(#tileRim\)")[^>]*/>')
    foreground = rect_pat.sub("", text)

    # Unmasked: insert a full-bleed opaque square behind everything, then drop tile rects.
    insert_at = text.find("<defs>")
    insert_at = text.find("</defs>") + len("</defs>") if insert_at >= 0 else 0
    unmasked = (
        text[:insert_at]
        + f'\n<rect x="0" y="0" width="512" height="512" fill="{bg}"/>'
        + rect_pat.sub("", text[insert_at:])
    )
    return text, unmasked, foreground, bg


def resize(im: Image.Image, size: int) -> Image.Image:
    return im.resize((size, size), Image.Resampling.LANCZOS)


def build_one(name: str, faithful_svg: str, unmasked_svg: str, foreground_svg: str, bg: str) -> dict:
    root = OUT / name
    for sub in ["master", "svg", "apple/ios", "android/adaptive", "android/legacy", "windows", "web"]:
        (root / sub).mkdir(parents=True, exist_ok=True)

    faithful = render_svg(faithful_svg)
    unmasked = render_svg(unmasked_svg).convert("RGB")
    foreground = render_svg(foreground_svg)

    (root / "svg" / f"{name}.svg").write_text(faithful_svg, encoding="utf-8")
    (root / "svg" / f"{name}_unmasked.svg").write_text(unmasked_svg, encoding="utf-8")
    (root / "svg" / f"{name}_foreground.svg").write_text(foreground_svg, encoding="utf-8")

    faithful.save(root / "master" / f"{name}_exact_alpha.png")
    unmasked.save(root / "master" / f"{name}_unmasked_square.png")
    foreground.save(root / "master" / f"{name}_foreground.png")

    # Apple
    resize(unmasked, 1024).save(root / "apple" / "AppIcon-1024-unmasked.png")
    for label, size in IOS_SIZES:
        resize(unmasked, size).save(root / "apple" / "ios" / f"{label}.png")
    lib.save_icns(unmasked, root / "apple" / f"{name}_unmasked.icns")
    lib.save_icns(faithful, root / "apple" / f"{name}_rounded_preview.icns")

    # Android adaptive
    rgb = tuple(int(bg[i:i + 2], 16) for i in (1, 3, 5))
    for size in [108, 216, 432, 1080]:
        Image.new("RGB", (size, size), rgb).save(root / "android" / "adaptive" / f"ic_launcher_background_{size}.png")
        fg = lib.place_crop(foreground, size, 66 / 108)
        fg.save(root / "android" / "adaptive" / f"ic_launcher_foreground_{size}.png")
        mono = fg.copy()
        arr = np.array(mono)
        arr[:, :, :3] = 255
        Image.fromarray(arr, "RGBA").save(root / "android" / "adaptive" / f"ic_launcher_monochrome_{size}.png")
    lib.write_android_xml(root / "android" / "adaptive" / "ic_launcher.xml")

    for size in [48, 72, 96, 144, 192, 512]:
        resize(unmasked, size).save(root / "android" / "legacy" / f"ic_launcher_{size}.png")

    # Windows
    lib.save_ico(faithful, root / "windows" / f"{name}.ico")
    for size in WIN_SIZES:
        resize(faithful, size).save(root / "windows" / f"AppList.targetsize-{size}.png")

    # Web
    for size in [16, 32, 48, 64, 180, 192, 512]:
        src = faithful if size <= 64 else unmasked
        resize(src.convert("RGBA"), size).save(root / "web" / f"favicon-{size}.png")
    resize(unmasked, 180).save(root / "web" / "apple-touch-icon.png")

    print(f"  built {name} ({len(list(root.rglob('*')))} files)")
    return {"name": name, "bg": bg, "faithful": faithful, "unmasked": unmasked, "foreground": foreground}


def make_previews(entries: list[dict]) -> None:
    prev = PREVIEW_DIR
    prev.mkdir(parents=True, exist_ok=True)

    sheet = Image.new("RGB", (1180, 660), (238, 238, 238))
    d = ImageDraw.Draw(sheet)
    for row, bg in enumerate([(255, 255, 255), (24, 27, 34)]):
        for i, e in enumerate(entries):
            x, y = 20 + i * 166, 20 + row * 310
            base = Image.new("RGBA", (150, 150), bg + (255,))
            art = resize(e["faithful"], 140)
            base.alpha_composite(art, (5, 5))
            sheet.paste(base.convert("RGB"), (x, y))
            d.text((x + 4, y + 157), e["name"], fill=(20, 20, 20))
    sheet.save(prev / "palette_sheet.png")

    masks = Image.new("RGB", (1180, 400), (238, 238, 238))
    d = ImageDraw.Draw(masks)
    for row, (label, kind) in enumerate([("iOS/macOS squircle", "squircle"), ("Android circle", "circle")]):
        for i, e in enumerate(entries):
            x, y = 20 + i * 166, 20 + row * 188
            canvas = Image.new("RGBA", (150, 150), (255, 255, 255, 255))
            art = resize(e["unmasked"], 150)
            m = Image.new("L", (150, 150), 0)
            if kind == "circle":
                ImageDraw.Draw(m).ellipse((0, 0, 149, 149), fill=255)
            else:
                ImageDraw.Draw(m).rounded_rectangle((0, 0, 149, 149), radius=34, fill=255)
            canvas.paste(art, (0, 0), m)
            masks.paste(canvas.convert("RGB"), (x, y))
            d.text((x + 2, y + 153), label if i == 0 else "", fill=(20, 20, 20))
    masks.save(prev / "platform_masks_all.png")

    # Small-size readability check on the first variant.
    first = entries[0]
    small = Image.new("RGB", (960, 230), (238, 238, 238))
    d = ImageDraw.Draw(small)
    for i, size in enumerate([16, 20, 24, 32, 48, 64, 96, 128]):
        art = resize(first["faithful"], size)
        if size < 128:
            art = art.resize((128, 128), Image.Resampling.NEAREST)
        x = 16 + i * 118
        small.paste(art, (x, 25), art)
        d.text((x, 160), str(size), fill=(20, 20, 20))
    small.save(prev / "small_sizes.png")


def main() -> None:
    global SRC_DIR, OUT, PREVIEW_DIR
    ap = argparse.ArgumentParser(description="Build the sunglasses-beagle series (Chrome SVG renderer)")
    ap.add_argument("--series", default="beagle-sunglasses", help="series id under source/ and icons/")
    args = ap.parse_args()
    SRC_DIR = REPO_ROOT / "source" / args.series
    OUT = REPO_ROOT / "icons" / args.series
    PREVIEW_DIR = REPO_ROOT / "catalog" / args.series
    OUT.mkdir(parents=True, exist_ok=True)
    entries = []
    for path in sorted(SRC_DIR.glob("*.svg")):
        text = path.read_text(encoding="utf-8")
        faithful, unmasked, foreground, bg = make_variants(text)
        entries.append(build_one(path.stem, faithful, unmasked, foreground, bg))
    make_previews(entries)
    print("Output:", OUT)
    print("Previews:", PREVIEW_DIR)


if __name__ == "__main__":
    main()

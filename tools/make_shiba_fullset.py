from __future__ import annotations

import importlib.util
import io
import re
import shutil
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from reportlab.graphics import renderPM
from svglib.svglib import svg2rlg

SRC_DIR = Path(r"C:/Users/Administrator/Desktop/shiba")
OUT = Path(r"D:/GITHUB_SKILL操作/workbench/shiba_fullset")

# Reuse the platform-export helpers from the v2 icon pack.
V2_PATH = Path(r"D:/GITHUB_SKILL操作/workbench/make_coolcat_icons_v2.py")
spec = importlib.util.spec_from_file_location("v2icons", V2_PATH)
v2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2)

MASTER_PX = 1260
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


def render_svg(svg_text: str, bg: int) -> Image.Image:
    drawing = svg2rlg(io.StringIO(svg_text))
    return renderPM.drawToPIL(drawing, dpi=96, bg=bg).convert("RGB")


def render_svg_alpha(svg_text: str) -> Image.Image:
    """Recover true alpha by rendering on black and white."""
    black = np.asarray(render_svg(svg_text, 0x000000), dtype=np.float32)
    white = np.asarray(render_svg(svg_text, 0xFFFFFF), dtype=np.float32)
    alpha = np.clip(1.0 - (white - black).mean(axis=2) / 255.0, 0, 1)
    rgb = np.zeros_like(black)
    nz = alpha > 0.001
    rgb[nz] = np.clip(black[nz] / alpha[nz, None], 0, 255)
    rgba = np.concatenate([rgb, (alpha * 255).astype(np.uint8)[:, :, None]], axis=2)
    return Image.fromarray(rgba.astype(np.uint8), "RGBA")


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    s = value.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def build_variants(text: str) -> tuple[str, str, str, str]:
    m = re.search(r'id="background"[^>]*fill="(#[0-9A-Fa-f]{6})"', text)
    if not m:
        raise ValueError("background fill not found")
    color = m.group(1)
    faithful = text
    unmasked = re.sub(
        r'<rect id="background"[^>]*/>',
        f'<rect id="background" x="0" y="0" width="420" height="420" fill="{color}"/>',
        text,
    )
    foreground = re.sub(r'<rect id="background"[^>]*/>', '', text)
    return faithful, unmasked, foreground, color


def resize(im: Image.Image, size: int) -> Image.Image:
    return im.resize((size, size), Image.Resampling.LANCZOS)


def build_one(name: str, faithful_svg: str, unmasked_svg: str, foreground_svg: str, color: str) -> dict:
    root = OUT / name
    for sub in ["master", "svg", "apple/ios", "android/adaptive", "android/legacy", "windows", "web"]:
        (root / sub).mkdir(parents=True, exist_ok=True)

    faithful = render_svg_alpha(faithful_svg)
    unmasked = render_svg(unmasked_svg, 0xFFFFFF).convert("RGB")
    foreground = render_svg_alpha(foreground_svg)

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
    v2.save_icns(unmasked, root / "apple" / f"{name}_unmasked.icns")
    v2.save_icns(faithful, root / "apple" / f"{name}_rounded_preview.icns")

    # Android adaptive
    rgb = hex_to_rgb(color)
    for size in [108, 216, 432, 1080]:
        Image.new("RGB", (size, size), rgb).save(root / "android" / "adaptive" / f"ic_launcher_background_{size}.png")
        fg = v2.place_crop(foreground, size, 66 / 108)
        fg.save(root / "android" / "adaptive" / f"ic_launcher_foreground_{size}.png")
        mono = fg.copy()
        arr = np.array(mono)
        arr[:, :, :3] = 255
        Image.fromarray(arr, "RGBA").save(root / "android" / "adaptive" / f"ic_launcher_monochrome_{size}.png")
    v2.write_android_xml(root / "android" / "adaptive" / "ic_launcher.xml")

    for size in [48, 72, 96, 144, 192, 512]:
        resize(unmasked, size).save(root / "android" / "legacy" / f"ic_launcher_{size}.png")

    # Windows
    v2.save_ico(faithful, root / "windows" / f"{name}.ico")
    for size in WIN_SIZES:
        resize(faithful, size).save(root / "windows" / f"AppList.targetsize-{size}.png")

    # Web
    for size in [16, 32, 48, 64, 180, 192, 512]:
        src = faithful if size <= 64 else unmasked
        resize(src.convert("RGBA"), size).save(root / "web" / f"favicon-{size}.png")
    resize(unmasked, 180).save(root / "web" / "apple-touch-icon.png")

    return {"name": name, "color": color, "faithful": faithful, "unmasked": unmasked, "foreground": foreground}


def make_previews(entries: list[dict]) -> None:
    prev = OUT / "previews"
    prev.mkdir(exist_ok=True)

    # All colors on white and dark backgrounds.
    sheet = Image.new("RGB", (1180, 660), (238, 238, 238))
    d = ImageDraw.Draw(sheet)
    for row, bg in enumerate([(255, 255, 255), (24, 27, 34)]):
        for i, e in enumerate(entries):
            x, y = 20 + i * 166, 20 + row * 310
            base = Image.new("RGBA", (150, 150), bg + (255,))
            art = resize(e["faithful"], 140)
            base.alpha_composite(art, (5, 5))
            sheet.paste(base.convert("RGB"), (x, y))
            d.text((x + 4, y + 157), f"{e['name']} {e['color']}", fill=(20, 20, 20))
    sheet.save(prev / "palette_sheet.png")

    # Platform masks for all colors.
    masks = Image.new("RGB", (1180, 400), (238, 238, 238))
    d = ImageDraw.Draw(masks)
    for row, (label, kind) in enumerate([("iOS/macOS squircle", "squircle"), ("Android circle", "circle")]):
        for i, e in enumerate(entries):
            x, y = 20 + i * 166, 20 + row * 188
            canvas = Image.new("RGBA", (150, 150), (255, 255, 255, 255))
            art = resize(e["unmasked"], 150)
            if kind == "circle":
                m = Image.new("L", (150, 150), 0)
                ImageDraw.Draw(m).ellipse((0, 0, 149, 149), fill=255)
            else:
                m = Image.new("L", (150, 150), 0)
                ImageDraw.Draw(m).rounded_rectangle((0, 0, 149, 149), radius=34, fill=255)
            canvas.paste(art, (0, 0), m)
            masks.paste(canvas.convert("RGB"), (x, y))
            d.text((x + 2, y + 153), label if i == 0 else "", fill=(20, 20, 20))
    masks.save(prev / "platform_masks_all.png")

    # Small sizes for the teal variant (same geometry across all colors).
    teal = next(e for e in entries if e["name"] == "shiba-05")
    small = Image.new("RGB", (960, 230), (238, 238, 238))
    d = ImageDraw.Draw(small)
    for i, size in enumerate([16, 20, 24, 32, 48, 64, 96, 128]):
        art = resize(teal["faithful"], size)
        art = art.resize((128, 128), Image.Resampling.NEAREST) if size < 128 else resize(teal["faithful"], 128)
        small.paste(art, (16 + i * 118, 25), art)
        d.text((16 + i * 118, 160), str(size), fill=(20, 20, 20))
    small.save(prev / "small_sizes.png")


def write_readme() -> None:
    text = """# Shiba 全套配色图标包

源目录：`C:\\Users\\Administrator\\Desktop\\shiba\\`，共 7 个真 SVG：

| 文件 | 底色 |
|---|---|
| shiba-01 | #EF4053 红 |
| shiba-02 | #F57429 橙 |
| shiba-03 | #FFDA36 黄 |
| shiba-04 | #30CA72 绿 |
| shiba-05 | #00D5C5 青 |
| shiba-06 | #3475F6 蓝 |
| shiba-07 | #9250E9 紫 |

每个配色目录内结构一致：

- `svg/`：原始 SVG + 未遮罩方形 SVG + 前景 SVG
- `master/`：忠实透明 PNG、未遮罩方形 PNG、前景 PNG
- `apple/`：1024 未遮罩主图、iOS 尺寸、未遮罩 ICNS、圆角预览 ICNS
- `android/adaptive/`：108dp 前景/背景/单色层 + `ic_launcher.xml`
- `android/legacy/`：旧版启动器/商店用正方形图标
- `windows/`：15 尺寸 ICO + AppList 目标尺寸 PNG
- `web/`：favicon 与 Apple Touch Icon

规范同上一版：App 图标用未遮罩方形，系统遮罩圆角；Windows ICO 用忠实透明轮廓；Android 前景控制在 66dp 安全区。

`previews/palette_sheet.png`：七色白底/深色底总览。
`previews/platform_masks_all.png`：七色平台遮罩预览。
"""
    (OUT / "README.md").write_text(text, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    entries = []
    for path in sorted(SRC_DIR.glob("shiba-*.svg")):
        text = path.read_text(encoding="utf-8")
        faithful, unmasked, foreground, color = build_variants(text)
        entries.append(build_one(path.stem, faithful, unmasked, foreground, color))
    make_previews(entries)
    write_readme()

    zp = OUT / "shiba_fullset.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in OUT.rglob("*"):
            if f.is_file() and f != zp:
                z.write(f, f.relative_to(OUT))
    print(f"Output: {OUT}")
    print(f"ZIP: {zp}")


if __name__ == "__main__":
    main()

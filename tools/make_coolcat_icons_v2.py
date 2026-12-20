from __future__ import annotations

import io
import struct
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

try:
    import vtracer
except Exception:  # optional
    vtracer = None

SRC = Path(r"C:/Users/Administrator/Desktop/ChatGPT 图像 2026年12月20日 18_58_33.png")
OUT = Path(r"D:/GITHUB_SKILL操作/workbench/coolcat_icon_pack_v2")
TEAL = np.array([2, 221, 202], dtype=np.float32)


def shift_mask(mask: np.ndarray, dx: int, dy: int) -> np.ndarray:
    out = np.zeros_like(mask, dtype=bool)
    h, w = mask.shape
    ys = slice(max(0, dy), min(h, h + dy))
    xs = slice(max(0, dx), min(w, w + dx))
    sy = slice(max(0, -dy), min(h, h - dy))
    sx = slice(max(0, -dx), min(w, w - dx))
    out[ys, xs] = mask[sy, sx]
    return out


def dilate(mask: np.ndarray, radius: int = 1) -> np.ndarray:
    out = mask.copy()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx or dy:
                out |= shift_mask(mask, dx, dy)
    return out


def erode(mask: np.ndarray, radius: int = 1) -> np.ndarray:
    out = mask.copy()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx or dy:
                out &= shift_mask(mask, dx, dy)
    return out


def flood_from_border(mask: np.ndarray) -> np.ndarray:
    """mask=True means passable. Returns connected-to-border mask."""
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    q: deque[int] = deque()
    flat_mask = mask.ravel()
    for x in range(w):
        if flat_mask[x] and not visited[0, x]:
            visited[0, x] = True
            q.append(x)
        if flat_mask[(h - 1) * w + x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1) * w + x)
    for y in range(h):
        if flat_mask[y * w] and not visited[y, 0]:
            visited[y, 0] = True
            q.append(y * w)
        if flat_mask[y * w + w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append(y * w + w - 1)

    while q:
        idx = q.popleft()
        y, x = divmod(idx, w)
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                visited[ny, nx] = True
                q.append(ny * w + nx)
    return visited


def reconstruct_alpha(src: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return faithful RGBA, alpha, and saturated-teal silhouette mask."""
    rgb = src.astype(np.float32)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    chroma = np.clip(((g - r) / 219.0 + (b - r) / 200.0) / 2.0, 0, 1)

    # Background checkerboard is neutral gray; interior white/black shapes are
    # enclosed by the teal tile, so connectivity separates them reliably.
    sat = rgb.max(2) - rgb.min(2)
    # The checkerboard is neutral but JPEG/AI-generated noise can push its
    # channel spread above 30; a generous threshold still cannot enter the
    # opaque tile because the teal ring is highly saturated.
    outside = flood_from_border(sat < 85)
    inside = ~outside

    boundary = inside & dilate(outside, 1)
    outer_band = outside & dilate(inside, 2)

    alpha = np.zeros(inside.shape, dtype=np.float32)
    alpha[inside] = 1.0
    # Edge pixels: derive coverage from teal-vs-neutral chroma, not a hard mask.
    alpha[boundary] = np.clip(chroma[boundary], 0, 1)
    alpha[outer_band] = np.clip(chroma[outer_band], 0, 1) * 0.85

    # Decontaminate: transparent / semi-transparent edge pixels carry the
    # checkerboard RGB in the source; replace with the true tile color.
    clean = rgb.copy()
    edge = alpha < 0.999
    clean[edge] = TEAL
    clean[alpha <= 0.001] = TEAL

    rgba = np.concatenate([clean, (alpha * 255).astype(np.uint8)[:, :, None]], axis=2)
    return rgba.astype(np.uint8), alpha, inside


def square_crop_indices(alpha: np.ndarray) -> tuple[int, int, int, int]:
    ys, xs = np.where(alpha > 0.5)
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    side = max(x1 - x0 + 1, y1 - y0 + 1)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    left = int(round(cx - side / 2))
    top = int(round(cy - side / 2))
    return left, top, left + side, top + side


def faithful_master(rgba: np.ndarray, alpha: np.ndarray, box: tuple[int, int, int, int]) -> Image.Image:
    l, t, r, b = box
    return Image.fromarray(rgba[t:b, l:r], "RGBA")


def unmasked_master(rgba: np.ndarray, alpha: np.ndarray, box: tuple[int, int, int, int]) -> Image.Image:
    l, t, r, b = box
    a = alpha[t:b, l:r][:, :, None]
    rgb = rgba[t:b, l:r, :3].astype(np.float32)
    out = a * rgb + (1 - a) * TEAL
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def android_foreground(square: Image.Image) -> Image.Image:
    arr = np.array(square.convert("RGB")).astype(np.float32)
    dist = np.linalg.norm(arr - TEAL, axis=2)
    tealish = dist < 48
    bg = flood_from_border(tealish)
    fg = ~bg

    boundary_fg = fg & dilate(bg, 1)
    boundary_bg = bg & dilate(fg, 1)
    a = np.zeros(fg.shape, dtype=np.float32)
    a[fg] = 1.0
    a[boundary_fg] = np.clip(dist[boundary_fg] / 48.0, 0, 1)
    a[boundary_bg] = np.clip(dist[boundary_bg] / 48.0, 0, 1) * 0.6

    # Unmix teal from semi-transparent edge pixels.
    clean = arr.copy()
    edge = (a > 0.001) & (a < 0.999)
    if edge.any():
        ae = a[edge][:, None]
        clean[edge] = np.clip((arr[edge] - (1 - ae) * TEAL) / ae, 0, 255)

    ys, xs = np.where(a > 0.04)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    crop = np.concatenate([clean[y0:y1 + 1, x0:x1 + 1], (a[y0:y1 + 1, x0:x1 + 1] * 255).astype(np.uint8)[:, :, None]], axis=2)
    return Image.fromarray(np.clip(crop, 0, 255).astype(np.uint8), "RGBA")


def place_crop(im: Image.Image, size: int, fill_ratio: float) -> Image.Image:
    inner = max(1, round(size * fill_ratio))
    art = im.copy()
    art.thumbnail((inner, inner), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.alpha_composite(art, ((size - art.width) // 2, (size - art.height) // 2))
    return canvas


def save_ico(faithful: Image.Image, path: Path) -> None:
    sizes = [16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 128, 256]
    images = [(s, faithful.resize((s, s), Image.Resampling.LANCZOS)) for s in sizes]
    buf = io.BytesIO()
    buf.write(struct.pack("<HHH", 0, 1, len(images)))
    offset = 6 + 16 * len(images)
    entries = []
    for size, im in images:
        raw = io.BytesIO()
        im.save(raw, format="PNG", optimize=True)
        data = raw.getvalue()
        dim = 0 if size >= 256 else size
        buf.write(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        entries.append((offset, data))
        offset += len(data)
    for _, data in entries:
        buf.write(data)
    path.write_bytes(buf.getvalue())


def save_icns(base: Image.Image, path: Path) -> None:
    entries = [
        ("icp4", 16, 1), ("icp5", 32, 1), ("icp6", 64, 1),
        ("ic07", 128, 1), ("ic08", 256, 1), ("ic09", 512, 1),
        ("ic10", 1024, 1), ("ic11", 32, 2), ("ic12", 64, 2),
        ("ic13", 256, 2), ("ic14", 512, 2),
    ]
    payloads = []
    for typ, pt, scale in entries:
        px = pt * scale
        im = base.convert("RGBA").resize((px, px), Image.Resampling.LANCZOS)
        raw = io.BytesIO()
        im.save(raw, format="PNG", optimize=True)
        data = raw.getvalue()
        payloads.append((typ.encode("ascii"), data))
    body = b"".join(t + struct.pack(">I", 8 + len(d)) + d for t, d in payloads)
    path.write_bytes(b"icns" + struct.pack(">I", 8 + len(body)) + body)


def write_android_xml(path: Path) -> None:
    path.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@mipmap/ic_launcher_background" />\n'
        '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
        '    <monochrome android:drawable="@mipmap/ic_launcher_monochrome" />\n'
        '</adaptive-icon>\n',
        encoding="utf-8",
    )


def make_previews(faithful: Image.Image, unmasked: Image.Image, fg: Image.Image, android_dir: Path) -> None:
    prev = OUT / "previews"
    prev.mkdir(parents=True, exist_ok=True)

    # Edge comparison on light/dark backgrounds.
    sheet = Image.new("RGB", (1040, 560), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    for i, (label, bg) in enumerate([("white", (255, 255, 255)), ("dark", (25, 28, 34))]):
        base = Image.new("RGBA", (500, 500), bg + (255,))
        im = faithful.resize((460, 460), Image.Resampling.LANCZOS)
        base.alpha_composite(im, (20, 20))
        sheet.paste(base.convert("RGB"), (20 + i * 520, 30))
        d.text((30 + i * 520, 505), f"faithful alpha on {label}", fill=(20, 20, 20))
    sheet.save(prev / "edge_comparison.png")

    # Platform mask previews: circle, squircle, rounded rect, unmasked.
    masks = Image.new("RGB", (1080, 290), (238, 238, 238))
    d = ImageDraw.Draw(masks)
    for i, (label, kind) in enumerate([
        ("iOS / macOS squircle", "squircle"),
        ("Android circle", "circle"),
        ("Android squircle", "squircle"),
        ("Unmasked square", "square"),
    ]):
        canvas = Image.new("RGBA", (240, 240), (255, 255, 255, 255))
        art = unmasked.resize((240, 240), Image.Resampling.LANCZOS)
        if kind == "circle":
            m = Image.new("L", (240, 240), 0)
            ImageDraw.Draw(m).ellipse((0, 0, 239, 239), fill=255)
        elif kind == "squircle":
            m = Image.new("L", (240, 240), 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, 239, 239), radius=54, fill=255)
        else:
            m = Image.new("L", (240, 240), 255)
        canvas.paste(art, (0, 0), m)
        masks.paste(canvas.convert("RGB"), (20 + i * 265, 20))
        d.text((24 + i * 265, 265), label, fill=(20, 20, 20))
    masks.save(prev / "platform_masks.png")

    # Small sizes.
    small = Image.new("RGB", (960, 230), (238, 238, 238))
    d = ImageDraw.Draw(small)
    for i, size in enumerate([16, 20, 24, 32, 48, 64, 96, 128]):
        im = faithful.resize((128, 128), Image.Resampling.LANCZOS) if size == 128 else faithful.resize((size, size), Image.Resampling.LANCZOS).resize((128, 128), Image.Resampling.NEAREST)
        small.paste(im, (16 + i * 118, 25), im)
        d.text((16 + i * 118, 160), str(size), fill=(20, 20, 20))
    small.save(prev / "small_sizes.png")

    # Android foreground on teal / white.
    a = Image.new("RGB", (620, 320), (245, 245, 245))
    d = ImageDraw.Draw(a)
    for i, bg in enumerate([TEAL.astype(int).tolist(), [255, 255, 255]]):
        base = Image.new("RGBA", (300, 300), tuple(bg) + (255,))
        art = place_crop(fg, 300, 66 / 108)
        base.alpha_composite(art)
        a.paste(base.convert("RGB"), (10 + i * 310, 10))
        d.text((15 + i * 310, 290), "foreground on teal/white", fill=(20, 20, 20))
    a.save(prev / "android_foreground.png")


def write_svg(faithful: Image.Image, unmasked: Image.Image) -> None:
    svgdir = OUT / "svg"
    svgdir.mkdir(parents=True, exist_ok=True)
    for name, im in [("coolcat_vector.svg", faithful), ("coolcat_unmasked_vector.svg", unmasked.convert("RGBA"))]:
        if vtracer is None:
            continue
        tmp = OUT / f"_{name}.png"
        im.save(tmp)
        cfg = vtracer.Config(
            mode="spline",
            filter_speckle=6,
            color_precision=6,
            layer_difference=16,
            corner_threshold=60,
            length_threshold=4.0,
            max_iterations=10,
            splice_threshold=45,
            path_precision=2,
            max_colors=24,
        )
        vtracer.convert_file(str(tmp), str(svgdir / name), config=cfg)
        tmp.unlink(missing_ok=True)


def write_readme() -> None:
    text = """# Cool Cat 图标包 v2（按平台规范重制）

## 这版改了什么

1. 源图外围是棋盘格预览背景，上一版用近似圆角矩形硬套，且透明像素仍保留棋盘格 RGB，导致边缘灰边/圆角不准。
2. 本版用色彩连通性重建真实 alpha：棋盘格为中性灰，青色底板为高饱和色；边缘覆盖率由青色与中性灰的混合比例反推，并清除透明像素里的棋盘格颜色。
3. 按官方规范区分两种用途：
   - Apple / Android 应用图标：系统负责遮罩与圆角，源图必须是**未遮罩的正方形**，不能自己烘焙圆角。
   - Windows 桌面/任务栏图标：保留精确透明轮廓（圆角底板），Windows ICO 使用多尺寸条目。
4. Android 额外提供 108dp 自适应前景/背景/单色层，前景控制在 66dp 安全区内。

## 规范依据

- Apple HIG App Icons：iOS/iPadOS/macOS 布局为正方形，系统应用圆角遮罩；提供正方形层，不要预遮罩；1024×1024。
- Android Adaptive Icons：图层 108×108dp，安全区 66×66dp，外侧 18dp 预留给遮罩和视差；图层不得预加遮罩或阴影。
- Microsoft Learn：Windows 11 至少 16/24/32/48/256，并覆盖 20/30/36/40/60/64/72/80/96 等缩放尺寸；透明背景效果最佳。

## 目录说明

- `master/coolcat_exact_alpha.png`：忠实还原原图的透明母版，精确圆角，无棋盘格灰边。
- `master/coolcat_unmasked_square.png`：未遮罩正方形母版，Apple / Android / Google Play 用。
- `apple/AppIcon-1024-unmasked.png`：Apple 应用图标主文件，无烘焙圆角。
- `apple/ios/`：iOS 常用尺寸。
- `apple/coolcat_unmasked.icns`：按 Apple 规范生成的未遮罩 ICNS。
- `apple/coolcat_rounded_preview.icns`：圆角预览版，仅供桌面预览，不建议作为 App 图标提交。
- `android/adaptive/`：108dp 自适应图标前景/背景/单色层与 XML。
- `android/legacy/`：旧版启动器与商店用正方形图标。
- `windows/coolcat.ico`：Windows 多尺寸 ICO，含官方推荐的 15 个尺寸。
- `windows/AppList.targetsize-*.png`：Windows 11 目标尺寸资源。
- `web/`：favicon 与 Apple Touch Icon。
- `svg/`：vtracer 生成的真正路径 SVG（非内嵌位图）。
- `previews/`：边缘、平台遮罩、小尺寸与 Android 前景预览。
"""
    (OUT / "README.md").write_text(text, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    src = np.array(Image.open(SRC).convert("RGB"))
    rgba, alpha, _ = reconstruct_alpha(src)
    box = square_crop_indices(alpha)

    faithful = faithful_master(rgba, alpha, box)
    unmasked = unmasked_master(rgba, alpha, box)

    master = OUT / "master"
    master.mkdir(exist_ok=True)
    faithful.save(master / "coolcat_exact_alpha.png")
    unmasked.save(master / "coolcat_unmasked_square.png")

    # Apple
    apple = OUT / "apple"
    ios = apple / "ios"
    ios.mkdir(parents=True, exist_ok=True)
    unmasked.resize((1024, 1024), Image.Resampling.LANCZOS).save(apple / "AppIcon-1024-unmasked.png")
    for name, size in [
        ("iPhone_Notification_20@2x", 40), ("iPhone_Notification_20@3x", 60),
        ("iPhone_Settings_29@2x", 58), ("iPhone_Settings_29@3x", 87),
        ("iPhone_Spotlight_40@2x", 80), ("iPhone_Spotlight_40@3x", 120),
        ("iPhone_Home_60@2x", 120), ("iPhone_Home_60@3x", 180),
        ("iPad_Notification_20", 20), ("iPad_Notification_20@2x", 40),
        ("iPad_Settings_29", 29), ("iPad_Settings_29@2x", 58),
        ("iPad_Spotlight_40", 40), ("iPad_Spotlight_40@2x", 80),
        ("iPad_Home_76", 76), ("iPad_Home_76@2x", 152),
        ("iPad_Pro_83.5@2x", 167), ("AppStore_1024", 1024),
    ]:
        unmasked.resize((size, size), Image.Resampling.LANCZOS).save(ios / f"{name}.png")
    save_icns(unmasked, apple / "coolcat_unmasked.icns")
    save_icns(faithful, apple / "coolcat_rounded_preview.icns")

    # Android
    android = OUT / "android"
    adaptive = android / "adaptive"
    legacy = android / "legacy"
    adaptive.mkdir(parents=True, exist_ok=True)
    legacy.mkdir(parents=True, exist_ok=True)
    fg = android_foreground(unmasked)
    for size in [108, 216, 432, 1080]:
        bgim = Image.new("RGB", (size, size), tuple(int(x) for x in TEAL))
        bgim.save(adaptive / f"ic_launcher_background_{size}.png")
        place_crop(fg, size, 66 / 108).save(adaptive / f"ic_launcher_foreground_{size}.png")
        mono = place_crop(fg, size, 66 / 108)
        monoarr = np.array(mono)
        monoarr[:, :, :3] = 255
        Image.fromarray(monoarr, "RGBA").save(adaptive / f"ic_launcher_monochrome_{size}.png")
    write_android_xml(adaptive / "ic_launcher.xml")
    for size in [48, 72, 96, 144, 192, 512]:
        unmasked.resize((size, size), Image.Resampling.LANCZOS).save(legacy / f"ic_launcher_{size}.png")

    # Windows
    windows = OUT / "windows"
    windows.mkdir(exist_ok=True)
    std_sizes = [16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 256]
    save_ico(faithful, windows / "coolcat.ico")
    for size in std_sizes:
        faithful.resize((size, size), Image.Resampling.LANCZOS).save(windows / f"AppList.targetsize-{size}.png")

    # Web
    web = OUT / "web"
    web.mkdir(exist_ok=True)
    for size in [16, 32, 48, 64, 180, 192, 512]:
        srcim = faithful if size <= 64 else unmasked
        srcim.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS).save(web / f"favicon-{size}.png")
    unmasked.resize((180, 180), Image.Resampling.LANCZOS).save(web / "apple-touch-icon.png")

    write_svg(faithful, unmasked)
    make_previews(faithful, unmasked, fg, android)
    write_readme()
    print(f"Output: {OUT}")


if __name__ == "__main__":
    main()

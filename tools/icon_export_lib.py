"""Shared platform-export helpers for the bobby-ip-icons build scripts.

Pure Pillow + stdlib; no repo paths, no I/O outside the ``path`` arguments.
Used by ``build_shiba_icons.py`` and ``build_beagle_icons.py``.
"""
from __future__ import annotations

import io
import struct
from pathlib import Path

from PIL import Image

ICO_SIZES = [16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 128, 256]

ICNS_ENTRIES = [
    ("icp4", 16, 1), ("icp5", 32, 1), ("icp6", 64, 1),
    ("ic07", 128, 1), ("ic08", 256, 1), ("ic09", 512, 1),
    ("ic10", 1024, 1), ("ic11", 32, 2), ("ic12", 64, 2),
    ("ic13", 256, 2), ("ic14", 512, 2),
]

ANDROID_ADAPTIVE_XML = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
    '    <background android:drawable="@mipmap/ic_launcher_background" />\n'
    '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
    '    <monochrome android:drawable="@mipmap/ic_launcher_monochrome" />\n'
    '</adaptive-icon>\n'
)


def place_crop(im: Image.Image, size: int, fill_ratio: float) -> Image.Image:
    """Center ``im`` on a transparent square canvas, scaled to ``fill_ratio`` of it."""
    inner = max(1, round(size * fill_ratio))
    art = im.copy()
    art.thumbnail((inner, inner), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.alpha_composite(art, ((size - art.width) // 2, (size - art.height) // 2))
    return canvas


def save_ico(faithful: Image.Image, path: Path) -> None:
    """Write a multi-size Windows .ico (15 entries, 16-256 px, PNG-compressed)."""
    images = [(s, faithful.resize((s, s), Image.Resampling.LANCZOS)) for s in ICO_SIZES]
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
    """Write a multi-resolution macOS .icns."""
    payloads = []
    for typ, pt, scale in ICNS_ENTRIES:
        px = pt * scale
        im = base.convert("RGBA").resize((px, px), Image.Resampling.LANCZOS)
        raw = io.BytesIO()
        im.save(raw, format="PNG", optimize=True)
        payloads.append((typ.encode("ascii"), raw.getvalue()))
    body = b"".join(t + struct.pack(">I", 8 + len(d)) + d for t, d in payloads)
    path.write_bytes(b"icns" + struct.pack(">I", 8 + len(body)) + body)


def write_android_xml(path: Path) -> None:
    """Write the adaptive-icon descriptor referencing the three mipmap layers."""
    path.write_text(ANDROID_ADAPTIVE_XML, encoding="utf-8")

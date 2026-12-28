#!/usr/bin/env python3
"""Validate icon-manifest.json (v3) against the actual repository contents.

stdlib-only on purpose: runs in CI / pre-commit without Pillow, numpy or Chrome.

    python tools/validate_icons.py

Exit code 0 = all checks pass, 1 = at least one error (printed with context).
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "icon-manifest.json"
EXPECTED_SCHEMA = "bobby-ip-icons/manifest/v3"

IOS_LABELS = [
    "iPhone_Notification_20@2x", "iPhone_Notification_20@3x",
    "iPhone_Settings_29@2x", "iPhone_Settings_29@3x",
    "iPhone_Spotlight_40@2x", "iPhone_Spotlight_40@3x",
    "iPhone_Home_60@2x", "iPhone_Home_60@3x",
    "iPad_Notification_20", "iPad_Notification_20@2x",
    "iPad_Settings_29", "iPad_Settings_29@2x",
    "iPad_Spotlight_40", "iPad_Spotlight_40@2x",
    "iPad_Home_76", "iPad_Home_76@2x",
    "iPad_Pro_83.5@2x", "AppStore_1024",
]
ADAPTIVE_SIZES = [108, 216, 432, 1080]
ADAPTIVE_LAYERS = ["background", "foreground", "monochrome"]
LEGACY_SIZES = [48, 72, 96, 144, 192, 512]
WINDOWS_SIZES = [16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 128, 256]
WEB_SIZES = [16, 32, 48, 64, 180, 192, 512]
ICO_ENTRIES = 15

ENTRY_KEYS = [
    "svg", "svg_unmasked", "svg_foreground",
    "master_exact_alpha", "master_unmasked_square", "master_foreground",
    "apple_main", "apple_icns", "apple_icns_preview",
    "android_launcher_xml", "windows_ico",
]
SHA_KEYS = ["source_svg", "svg", "svg_unmasked", "svg_foreground"]
VARIANT_KEYS = {"id", "label", "label_en", "dir", "source_svg", "entry", "sha256", "file_count"}

errors: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    return struct.unpack(">II", head[16:24])


def expected_variant_files(vid: str) -> set[str]:
    """The exact 70 relative file paths every variant directory must contain."""
    out = {
        # svg
        f"svg/{vid}.svg",
        f"svg/{vid}_unmasked.svg",
        f"svg/{vid}_foreground.svg",
        # master
        f"master/{vid}_exact_alpha.png",
        f"master/{vid}_unmasked_square.png",
        f"master/{vid}_foreground.png",
        # apple
        "apple/AppIcon-1024-unmasked.png",
        f"apple/{vid}_unmasked.icns",
        f"apple/{vid}_rounded_preview.icns",
        # android
        "android/adaptive/ic_launcher.xml",
        # windows
        f"windows/{vid}.ico",
        # web
        "web/apple-touch-icon.png",
    }
    out |= {f"apple/ios/{label}.png" for label in IOS_LABELS}
    out |= {
        f"android/adaptive/ic_launcher_{layer}_{size}.png"
        for layer in ADAPTIVE_LAYERS for size in ADAPTIVE_SIZES
    }
    out |= {f"android/legacy/ic_launcher_{size}.png" for size in LEGACY_SIZES}
    out |= {f"windows/AppList.targetsize-{size}.png" for size in WINDOWS_SIZES}
    out |= {f"web/favicon-{size}.png" for size in WEB_SIZES}
    return out


def check_repo_hygiene() -> None:
    """Global rules that are independent of the manifest."""
    for bad in REPO_ROOT.rglob("*.miora"):
        if ".git" not in bad.parts:
            err(f"editor metadata file must not be committed: {bad.relative_to(REPO_ROOT).as_posix()}")
    icons = REPO_ROOT / "icons"
    for d in icons.rglob("previews"):
        err(f"previews/ is not allowed under icons/: {d.relative_to(REPO_ROOT).as_posix()}")
    if not (REPO_ROOT / "catalog" / "all-series.png").is_file():
        err("catalog/all-series.png is missing")


def check_variant(sid: str, s: dict, v: dict) -> None:
    vid = v["id"]
    where = f"[{sid}/{vid}]"
    rel_dir = Path(v["dir"])
    vdir = REPO_ROOT / rel_dir
    if not vdir.is_dir():
        err(f"{where} missing directory {v['dir']}")
        return

    # exact file set (also catches missing / extra / renamed files)
    actual = {p.relative_to(vdir).as_posix() for p in vdir.rglob("*") if p.is_file()}
    expected = expected_variant_files(vid)
    for missing in sorted(expected - actual):
        err(f"{where} missing file {rel_dir.as_posix()}/{missing}")
    for extra in sorted(actual - expected):
        err(f"{where} unexpected file {rel_dir.as_posix()}/{extra}")
    if len(actual) != v["file_count"]:
        err(f"{where} file_count={v['file_count']} but directory has {len(actual)} files")

    # entry paths
    entry = v.get("entry", {})
    if sorted(entry) != sorted(ENTRY_KEYS):
        err(f"{where} entry keys differ from schema: {sorted(set(entry) ^ set(ENTRY_KEYS))}")
    for key, rel in entry.items():
        if not (REPO_ROOT / rel).is_file():
            err(f"{where} entry.{key} points to missing file {rel}")
    if entry.get("dir") == rel_dir.as_posix():
        err(f"{where} entry must not contain 'dir'")

    # hashes + source copy rule
    digests = v.get("sha256", {})
    if sorted(digests) != sorted(SHA_KEYS):
        err(f"{where} sha256 keys differ from schema: {sorted(digests)}")
    paths = {
        "source_svg": REPO_ROOT / v["source_svg"],
        "svg": REPO_ROOT / entry.get("svg", ""),
        "svg_unmasked": REPO_ROOT / entry.get("svg_unmasked", ""),
        "svg_foreground": REPO_ROOT / entry.get("svg_foreground", ""),
    }
    for key, path in paths.items():
        if not path.is_file():
            continue
        if sha256(path) != digests.get(key):
            err(f"{where} sha256 mismatch for {key}: {path.relative_to(REPO_ROOT).as_posix()}")
    if digests.get("source_svg") != digests.get("svg"):
        err(f"{where} icons .../svg/{vid}.svg is not a byte-identical copy of {v['source_svg']}")

    # svg purity + viewBox + color
    viewbox = s.get("canvas", {}).get("viewBox")
    for key, path in paths.items():
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "<image" in text or "data:image" in text:
            err(f"{where} {key} embeds raster data; SVGs must be pure vector")
        if viewbox:
            m = re.search(r'viewBox="([^"]+)"', text)
            if not m or m.group(1) != viewbox:
                err(f"{where} {key} viewBox {m.group(1) if m else '?'} != canvas.viewBox {viewbox}")
    if "color" in v:
        if not re.fullmatch(r"#[0-9A-F]{6}", v["color"]):
            err(f"{where} color {v['color']!r} is not #RRGGBB uppercase")
        src = paths["source_svg"]
        if src.is_file() and f'fill="{v["color"]}"' not in src.read_text(encoding="utf-8", errors="replace"):
            err(f"{where} source SVG does not contain fill=\"{v['color']}\"")

    # platform invariants
    xml = REPO_ROOT / entry.get("android_launcher_xml", "")
    if xml.is_file():
        xt = xml.read_text(encoding="utf-8", errors="replace")
        for layer in ADAPTIVE_LAYERS:
            if f"@mipmap/ic_launcher_{layer}" not in xt:
                err(f"{where} ic_launcher.xml missing layer reference for {layer}")
    ico = REPO_ROOT / entry.get("windows_ico", "")
    if ico.is_file():
        head = ico.read_bytes()[:6]
        if head[:4] != b"\x00\x00\x01\x00":
            err(f"{where} windows ico has invalid header")
        else:
            count = struct.unpack("<H", head[4:6])[0]
            if count != ICO_ENTRIES:
                err(f"{where} windows ico has {count} entries, expected {ICO_ENTRIES}")
    main = REPO_ROOT / entry.get("apple_main", "")
    if main.is_file():
        try:
            if png_size(main) != (1024, 1024):
                err(f"{where} apple_main is {png_size(main)}, expected 1024x1024")
        except ValueError as exc:
            err(f"{where} apple_main unreadable: {exc}")


def check_series(s: dict) -> None:
    sid = s["id"]
    for key in ["id", "name", "name_en", "kind", "description", "canvas", "generator",
                "source_dir", "icons_dir", "previews_dir", "preview_files",
                "variant_count", "file_count", "variants"]:
        if key not in s:
            err(f"[{sid}] series missing key {key}")
    sdir = REPO_ROOT / "icons" / sid
    if not sdir.is_dir():
        err(f"[{sid}] missing icons dir {s['icons_dir']}")
        return

    expected_variant_keys = VARIANT_KEYS | ({"color"} if s["kind"] == "colorway" else set())
    for v in s["variants"]:
        keys = set(v)
        if keys != expected_variant_keys:
            err(f"[{sid}/{v.get('id')}] variant keys {sorted(keys)} != {sorted(expected_variant_keys)}")
        if "color" in v and s["kind"] != "colorway":
            err(f"[{sid}/{v.get('id')}] color is only allowed on colorway series")
        check_variant(sid, s, v)

    # variant ids vs directories
    ids = [v["id"] for v in s["variants"]]
    if len(ids) != len(set(ids)):
        err(f"[{sid}] duplicate variant ids")
    if s["variant_count"] != len(ids):
        err(f"[{sid}] variant_count={s['variant_count']} but manifest lists {len(ids)}")
    dirs = {p.name for p in sdir.iterdir() if p.is_dir()}
    for d in sorted(dirs - set(ids)):
        err(f"[{sid}] directory icons/{sid}/{d} is not listed in manifest")
    for i in sorted(set(ids) - dirs):
        err(f"[{sid}] variant {i} has no directory icons/{sid}/{i}")
    total = sum(1 for p in sdir.rglob("*") if p.is_file())
    if s["file_count"] != total:
        err(f"[{sid}] file_count={s['file_count']} but icons/{sid}/ has {total} files")

    # source dir mirrors variants
    src = REPO_ROOT / "source" / sid
    if not src.is_dir():
        err(f"[{sid}] missing source dir {s['source_dir']}")
    else:
        src_svgs = {p.stem for p in src.glob("*.svg")}
        for i in sorted(set(ids) - src_svgs):
            err(f"[{sid}] source/{sid}/{i}.svg is missing")
        for i in sorted(src_svgs - set(ids)):
            err(f"[{sid}] source/{sid}/{i}.svg has no matching variant")

    # previews live in catalog/<series>/, exactly the declared files
    pdir = REPO_ROOT / "catalog" / sid
    if not pdir.is_dir():
        err(f"[{sid}] missing previews dir {s['previews_dir']}")
    else:
        present = sorted(p.name for p in pdir.iterdir() if p.is_file())
        if present != sorted(s["preview_files"]):
            err(f"[{sid}] catalog/{sid}/ has {present}, expected {sorted(s['preview_files'])}")


def main() -> int:
    if not MANIFEST_PATH.is_file():
        print("FAIL: icon-manifest.json not found")
        return 1
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"FAIL: icon-manifest.json is not valid JSON: {exc}")
        return 1

    if manifest.get("schema") != EXPECTED_SCHEMA:
        err(f"manifest schema is {manifest.get('schema')!r}, expected {EXPECTED_SCHEMA!r}")

    check_repo_hygiene()

    series = manifest.get("series", [])
    sids = [s.get("id") for s in series]
    if len(sids) != len(set(sids)):
        err("duplicate series ids in manifest")
    icons_root = REPO_ROOT / "icons"
    if icons_root.is_dir():
        for d in sorted({p.name for p in icons_root.iterdir() if p.is_dir()} - set(sids)):
            err(f"directory icons/{d} is not listed in manifest")
    for s in series:
        check_series(s)

    n_var = sum(len(s.get("variants", [])) for s in series)
    n_files = sum(s.get("file_count", 0) for s in series)
    if errors:
        print(f"FAIL: {len(errors)} error(s)")
        for e in errors:
            print("  -", e)
        return 1
    print(f"OK: {len(series)} series / {n_var} variants / {n_files} variant files validated; "
          f"previews in catalog/<series>/; all SVGs pure vector.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

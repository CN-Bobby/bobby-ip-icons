# 生成工具

- `build_beagle_icons.py`：墨镜比格犬系列生成器（Chrome 无头渲染 SVG → 平台导出）。
- `make_shiba_fullset.py`：柴犬系列生成器。
- `make_coolcat_icons_v2.py`：平台导出公共函数库（ICO / ICNS / Android 图层 / 裁切）。

新增系列时复制 `build_beagle_icons.py`，改 `SRC_DIR` 与 `OUT` 即可。
依赖：`Pillow numpy svglib reportlab`，以及本机 Chrome（用于 SVG 高保真渲染）。

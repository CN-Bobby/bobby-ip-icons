# Changelog

## v2.1.0 (2026-12-28)

仓库整理（不改动任何图标产物本身）：

- 预览与产物分离：`icons/<系列>/previews/` 迁到 `catalog/<系列>/`；删除与 beagle 预览重复的 `catalog/platform-masks.png`；补齐 beagle 缺失的 `small_sizes.png`。
- 删除误提交的编辑器画布文件 `icons/shiba/previews/palette_sheet.miora`。
- `icon-manifest.json` 升级到 schema v3：两个系列统一变体结构（`label` / `label_en` / `color?` / `entry` / `sha256` / `file_count`），系列增加 `canvas`、`generator`、`previews_dir`、`preview_files`；`file_count` 口径统一为 `icons/` 下实际文件数（各系列 490）。
- 新增 `tools/validate_icons.py`（纯标准库）：校验路径、精确文件集、计数、sha256、SVG 纯矢量、预览位置与禁提交文件。
- 生成脚本去掉本机绝对路径，改为仓库相对路径并支持 `--series`；公共导出函数抽到 `tools/icon_export_lib.py`；移除与仓库无关的 `make_coolcat_icons_v2.py`；`make_shiba_fullset.py` 更名为 `build_shiba_icons.py`；新增 `tools/requirements.txt`。
- README / AGENTS 同步：catalog 为派生预览层、icons 只放交付产物、删除不存在的 `series.json` 引用、SOP 加入校验步骤。

## v2.0.0 (2026-12-20)

- 仓库从单系列 `bobby-ip-icon-shiba` 重构为多系列图标库 `bobby-ip-icons`。
- 目录改为「系列 → 变体 → 平台」三层结构，新增 IP 图标只需加一个系列目录。
- 新增「墨镜比格犬 / Sunglasses Beagle」系列：7 个语义图标（main-agent / keyword / vision / trend / data / idea / automation），全套 Apple / Android / Windows / Web 导出。
- 迁移「彩色柴犬 / Shiba」系列到 `icons/shiba/`，7 配色产物不变。
- 新增 `icon-manifest.json` 机器可读总清单、`AGENTS.md` agent 指南与新增系列 SOP、`catalog/` 全库总览、`tools/` 可复用生成脚本。
- 原始矢量源统一归档到 `source/<系列>/`。

## v1.0.0 (2026-12-20)

- 首次发布：彩色柴犬 7 配色图标包，含 SVG/PNG/ICO/ICNS 与多平台尺寸。

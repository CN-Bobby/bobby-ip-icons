# AGENTS.md

给 AI agent 与自动化脚本的仓库操作指南。人读请用 README.md。

## 仓库是什么

Bobby 个人 IP 图标库。按「系列 → 变体 → 平台」组织，可持续加入新 IP 图标。当前两个系列：`shiba`（7 配色）、`beagle-sunglasses`（7 语义）。

## 读取约定

- 想知道有哪些系列/变体/文件：`icon-manifest.json` 是唯一权威来源（schema v3）。
- `source/<系列>/<变体>.svg` 是唯一的原始矢量源（手改入口），永不修改。
- `icons/<系列>/<变体>/` 是生成产物，可整体重建；其中 `svg/<变体>.svg` 是 `source/` 的逐字节构建副本，两者必须保持一致，`svg/<变体>_unmasked.svg` 与 `svg/<变体>_foreground.svg` 由它派生。
- `icons/` 下只允许出现变体目录及其固定平台子目录（`svg/ master/ apple/ android/ windows/ web/`），不得出现 `previews/` 或任何中间文件。
- `catalog/` 是派生预览（`all-series.png` 全局总览 + `catalog/<系列>/` 的 `palette_sheet.png`、`platform_masks_all.png`、`small_sizes.png`），仅用于快速比对，不作为生成输入。

## 文件可用性

| 文件 | 用途 | 能否直接提交应用商店 |
|---|---|---|
| `master/*_exact_alpha.png` | 忠实透明母版（含真实圆角） | 否（仅母版/设计稿） |
| `master/*_unmasked_square.png` | 未遮罩方形母版 | 否（母版） |
| `apple/AppIcon-1024-unmasked.png` | Apple 主图 | 是 |
| `apple/*_unmasked.icns` | macOS 未遮罩图标 | 是 |
| `apple/*_rounded_preview.icns` | 圆角效果预览 | **否**，仅预览 |
| `android/adaptive/*` | 自适应图标三层 + XML | 是 |
| `android/legacy/*` | 旧版启动器/商店 | 是 |
| `windows/*.ico` | Windows 桌面 | 是 |
| `web/*` | favicon / PWA | 是 |
| `svg/*_unmasked.svg` / `*_foreground.svg` | 未遮罩 / 前景矢量源 | 是（作为源） |
| `catalog/**` | 总览与系列预览图 | 否（仅展示） |

## 平台规则（务必遵守）

1. **不要烘焙圆角**：Apple / Android 应用图标必须是正方形、无圆角、无透明像素；系统自行遮罩。仓库里的 `*_unmasked_*` 才是提审素材。
2. **Windows 用透明轮廓**：`windows/*.ico` 保留原始透明轮廓，含 16–256px 共 15 个条目。
3. **Android 安全区**：自适应前景内容限制在 108dp 画布的 66dp 中心圆内，不要放重要信息在边缘。
4. **小尺寸可读**：低于 32px 时细线可能糊，优先用 `*_exact_alpha` 的粗轮廓版本。

## 新增系列 SOP

1. 把原始 SVG 放进 `source/<新系列>/`，保持文件名与变体 ID 一致（纯矢量：不得含 `<image>` 或 base64 位图）。
2. 用 `tools/` 里的生成脚本（`build_beagle_icons.py` 为模板：改 `SERIES_ID` 即可）产出到 `icons/<新系列>/<变体>/`，每个变体包含：`svg/`、`master/`、`apple/`、`android/`、`windows/`、`web/`。
3. 在 `icon-manifest.json` 追加一个 series 对象（结构见 manifest 的 `schema` 字段与 `tools/validate_icons.py`）。
4. 生成系列预览到 `catalog/<新系列>/`（`palette_sheet.png`、`platform_masks_all.png`、`small_sizes.png`），并更新 `catalog/all-series.png`。
5. 更新 README.md 的系列总览表。
6. 跑 `python tools/validate_icons.py`，必须 0 错误。
7. 提交信息格式：`feat(icons): add <系列名> series`。

## 改 manifest 时

- 变体 ID 必须与 `source/<系列>/<变体>.svg` 和 `icons/<系列>/<变体>/` 目录名完全一致。
- 配色 HEX 用 6 位大写，带 `#`。
- 改完必须跑 `python tools/validate_icons.py`（校验路径、计数、sha256、预览位置与 SVG 纯度）。

## 不要做的事

- 不要删除或修改 `source/` 下的原始 SVG。
- 不要把 `*_rounded_preview.*` 当作提审素材。
- 不要把预览图、编辑器画布文件（`*.miora` 等）提交进 `icons/`；预览只允许放 `catalog/<系列>/`。
- 不要改动平台目录结构（工具链按固定路径读取）。

# AGENTS.md — Bobby IP Icon 仓库操作规则

本文件给 AI agent / 自动化工具阅读。人请看 `README.md`，程序请看 `icon-manifest.json`。

## 仓库身份

- 仓库：`CN-Bobby/bobby-ip-icon-shiba`
- 用途：Bobby 个人 IP 的彩色柴犬图标资产库
- 版本：`1.0.0`
- 权属：Bobby 个人 IP，未授权复用

## 资产定位规则

| 需求 | 正确文件 | 禁止 |
|---|---|---|
| Apple App Icon 1024 主图 | `shiba-0X/apple/AppIcon-1024-unmasked.png` | 不要用 `*_rounded_preview.icns` 提交 |
| iOS 具体尺寸 | `shiba-0X/apple/ios/` | 不要从透明母版自行加圆角 |
| Android 自适应图标 | `shiba-0X/android/adaptive/` | 不要给前景/背景层预加遮罩或阴影 |
| Android 旧版 / 商店 | `shiba-0X/android/legacy/` | 不要使用透明圆角版 |
| Windows 桌面 ICO | `shiba-0X/windows/shiba-0X.ico` | 不要用未遮罩方形图当桌面图标 |
| Web favicon | `shiba-0X/web/` | 小尺寸优先用透明轮廓版 |
| 可编辑矢量源 | `shiba-0X/svg/shiba-0X.svg` | 不要从 PNG 反推矢量 |

## 不可违反的设计约束

1. **不要烘焙圆角**：Apple / Android 应用图标源图必须是正方形、未遮罩；系统负责圆角或形状遮罩。预烘焙圆角会导致双重圆角、锯齿高光或边缘不一致。
2. **Windows ICO 保留透明轮廓**：桌面图标使用 `master/*_exact_alpha.png` 生成的版本，透明区域 RGB 已清理，无棋盘格灰边。
3. **Android 安全区**：前景内容必须位于 108dp 画布中央 66dp 区域内，外侧 18dp 留给系统效果。
4. **配色不得混用**：七套图的图形几何完全一致，只有背景色不同；替换颜色时只改 `id="background"` 的 `fill`，不要改动柴犬路径。
5. **不要重新生成小尺寸**：仓库已提供各平台精确尺寸；如必须重新采样，使用 LANCZOS 并保留透明通道。

## 颜色映射

| ID | 名称 | HEX | 目录 |
|---|---|---|---|
| shiba-01 | red | `#EF4053` | `shiba-01/` |
| shiba-02 | orange | `#F57429` | `shiba-02/` |
| shiba-03 | yellow | `#FFDA36` | `shiba-03/` |
| shiba-04 | green | `#30CA72` | `shiba-04/` |
| shiba-05 | teal | `#00D5C5` | `shiba-05/` |
| shiba-06 | blue | `#3475F6` | `shiba-06/` |
| shiba-07 | purple | `#9250E9` | `shiba-07/` |

## 推荐读取顺序

1. `icon-manifest.json` — 结构化元数据
2. `README.md` — 人类说明与视觉链接
3. `previews/palette_sheet.png` — 七色白底/深色底确认
4. `previews/platform_masks_all.png` — 平台遮罩确认

## 回答用户时的措辞

- 明确说明使用的是哪个配色 ID 与哪个平台目录。
- 若用户要求“桌面图标”，给 `.ico`；若要求“App 图标”，给 `AppIcon-1024-unmasked.png` 或 Android adaptive 层。
- 不要声称这些图标可以自由商用；权属为 Bobby 个人 IP。

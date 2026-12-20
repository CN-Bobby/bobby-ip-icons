# Bobby IP Icon — 彩色柴犬

> Bobby 个人 IP 图标资产库：同一只戴墨镜的柴犬，七套配色，覆盖 SVG / PNG / ICO / ICNS 与多平台尺寸。

这是 Bobby（GitHub: [CN-Bobby](https://github.com/CN-Bobby)）的个人 IP 图标项目。主体形象为彩色柴犬，含橙色耳朵、白色面部、黑色墨镜与青色镜片高光。仓库同时提供人读文档、agent 可读规则和机器可读清单，方便人与 AI 快速定位正确文件。

## 配色总览

| 目录 | 颜色 | HEX | 预览 |
|---|---|---|---|
| [`shiba-01`](shiba-01) | 红 | `#EF4053` | [PNG](shiba-01/master/shiba-01_exact_alpha.png) |
| [`shiba-02`](shiba-02) | 橙 | `#F57429` | [PNG](shiba-02/master/shiba-02_exact_alpha.png) |
| [`shiba-03`](shiba-03) | 黄 | `#FFDA36` | [PNG](shiba-03/master/shiba-03_exact_alpha.png) |
| [`shiba-04`](shiba-04) | 绿 | `#30CA72` | [PNG](shiba-04/master/shiba-04_exact_alpha.png) |
| [`shiba-05`](shiba-05) | 青 | `#00D5C5` | [PNG](shiba-05/master/shiba-05_exact_alpha.png) |
| [`shiba-06`](shiba-06) | 蓝 | `#3475F6` | [PNG](shiba-06/master/shiba-06_exact_alpha.png) |
| [`shiba-07`](shiba-07) | 紫 | `#9250E9` | [PNG](shiba-07/master/shiba-07_exact_alpha.png) |

整体预览：[palette_sheet.png](previews/palette_sheet.png) · [平台遮罩效果](previews/platform_masks_all.png) · [小尺寸可读性](previews/small_sizes.png)

## 每个配色目录里有什么

```text
shiba-0X/
├── svg/                 原始 SVG / 未遮罩方形 SVG / 前景 SVG
├── master/              忠实透明 PNG / 未遮罩方形 PNG / 前景 PNG
├── apple/               AppIcon-1024-unmasked.png + iOS 常用尺寸 + ICNS
├── android/
│   ├── adaptive/        108dp 前景/背景/单色层 + ic_launcher.xml
│   └── legacy/          旧版启动器与商店用正方形图标
├── windows/             15 尺寸 ICO + AppList 目标尺寸 PNG
└── web/                 favicon 与 Apple Touch Icon
```

## 快速使用

- **Windows 桌面 / 快捷方式**：用 `shiba-0X/windows/shiba-0X.ico`
- **iOS / macOS App 图标**：用 `shiba-0X/apple/AppIcon-1024-unmasked.png`，拖入 Xcode `Assets.xcassets → AppIcon`
- **Android 自适应图标**：用 `shiba-0X/android/adaptive/` 中的前景、背景、单色层与 XML
- **网站 favicon**：用 `shiba-0X/web/`
- **继续设计 / 改色**：用 `shiba-0X/svg/` 里的真 SVG

## 关键规则

1. App 图标必须是**未遮罩正方形**，圆角/形状由系统添加。不要把圆角烘焙进 Apple / Android 源图。
2. Windows 桌面图标使用**忠实透明轮廓**版本，保留原始圆角矩形底板。
3. Android 前景内容控制在 **66dp 安全区**内，外侧 18dp 留给系统遮罩和视差效果。
4. 七套配色的图形完全一致，仅 `id="background"` 的 `fill` 不同。

## 给 AI / Agent

- 先读 [`AGENTS.md`](AGENTS.md) 获取操作规则。
- 再读 [`icon-manifest.json`](icon-manifest.json) 获取机器可读的配色、路径与平台映射。
- 需要确认视觉时看 [`previews/`](previews/)。

## 权属

版权所有 © 2026 Bobby。本项目为 Bobby 个人 IP 图标资产，未授权他人复用、改造或商业分发。详见 [LICENSE.md](LICENSE.md)。

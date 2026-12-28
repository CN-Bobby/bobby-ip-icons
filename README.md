# Bobby IP Icons

> Bobby 个人 IP 图标库 — 彩色柴犬 + 墨镜比格犬，多平台、多尺寸、可持续扩展。

Bobby 的个人 IP 图标资产总库。每个图标系列都从**原始矢量源**生成完整的 Apple / Android / Windows / Web 平台导出，遵循各平台官方圆角与安全区规范。仓库名不含具体角色，方便后续持续加入新 IP 图标。

## 系列总览

| 系列 | 目录 | 变体 | 说明 |
|---|---|---|---|
| 彩色柴犬 Shiba | [`icons/shiba/`](icons/shiba/) | 7 | 同一柴犬造型的 7 种配色（红/橙/黄/绿/青/蓝/紫） |
| 墨镜比格犬 Beagle | [`icons/beagle-sunglasses/`](icons/beagle-sunglasses/) | 7 | 同一比格犬造型的 7 种语义（主智能体/关键词/视觉/趋势/数据/创意/自动化） |

视觉总览见 [`catalog/`](catalog/)。

### 柴犬配色

| 变体 | 底色 |
|---|---|
| shiba-01 | `#EF4053` 红 |
| shiba-02 | `#F57429` 橙 |
| shiba-03 | `#FFDA36` 黄 |
| shiba-04 | `#30CA72` 绿 |
| shiba-05 | `#00D5C5` 青 |
| shiba-06 | `#3475F6` 蓝 |
| shiba-07 | `#9250E9` 紫 |

### 比格犬语义

| 变体 | 含义 |
|---|---|
| main-agent | 主智能体 |
| keyword | 关键词 |
| vision | 视觉识别 |
| trend | 趋势 |
| data | 数据 |
| idea | 创意 |
| automation | 自动化 |

## 仓库结构

```text
bobby-ip-icons/
├── README.md                 本文件（人读）
├── AGENTS.md                 agent 操作指南与新增系列 SOP
├── icon-manifest.json        机器可读总清单
├── LICENSE.md                权属声明
├── catalog/                  派生预览（只给人看，非生成输入）
│   ├── all-series.png        跨系列总览（14 个变体）
│   ├── shiba/                系列预览：palette_sheet.png / platform_masks_all.png / small_sizes.png
│   └── beagle-sunglasses/    系列预览：palette_sheet.png / platform_masks_all.png / small_sizes.png
├── source/                   原始矢量源（按系列隔离，唯一手改入口）
│   ├── shiba/                shiba-01..07.svg
│   └── beagle-sunglasses/    main-agent..automation.svg
├── icons/                    生成产物（按系列 → 变体 → 平台，不含预览）
│   ├── shiba/
│   │   ├── shiba-01/
│   │   │   ├── svg/          矢量：忠实件（与 source/ 逐字节一致）/ 未遮罩 / 前景
│   │   │   ├── master/       高清母版 PNG（透明 / 方形 / 前景）
│   │   │   ├── apple/        AppIcon-1024 + iOS 全套 + ICNS
│   │   │   ├── android/      adaptive 108dp 三层 + legacy
│   │   │   ├── windows/      15 尺寸 ICO + AppList PNG
│   │   │   └── web/          favicon + apple-touch-icon
│   │   └── ...
│   └── beagle-sunglasses/
│       └── ...
└── tools/                    生成脚本 + 校验脚本（见 tools/README.md）
```

## 怎么用

### Windows 桌面 / 快捷方式
用对应变体目录下的 `windows/<名称>.ico`，右键 → 属性 → 更改图标 → 浏览选中。

### iOS / macOS App
用 `apple/AppIcon-1024-unmasked.png` 拖入 Xcode `Assets.xcassets → AppIcon`。圆角由系统遮罩，不要用 `*_rounded_preview.icns` 提审。

### Android App
`android/adaptive/` 下的 `ic_launcher_background` / `foreground` / `monochrome` 分别放入对应 `res/mipmap-*`，`ic_launcher.xml` 放入 `res/mipmap-anydpi-v26/`。前景已控制在 66dp 安全区内。旧版启动器用 `android/legacy/`。

### Web / PWA
`web/` 下 `favicon-32.png`、`favicon-180.png`、`favicon-192/512.png` 分别用于浏览器标签、Apple Touch、PWA。

## 平台规范要点

- **Apple / Android 应用图标**：交付正方形、不烘焙圆角、无透明的源图，圆角/形状由系统遮罩。
- **Windows 桌面图标**：保留透明轮廓，提供多尺寸 ICO。
- **Android 自适应图标**：前景内容控制在 66dp 可见安全区内（108dp 画布），不要自带圆角或阴影。
- **母版**：`master/*_exact_alpha.png` 为忠实透明原图；`*_unmasked_square.png` 为未遮罩方形源。
- **预览与产物分离**：`catalog/` 只放总览与系列预览图；`icons/` 只放可直接交付的产物，不放 `previews/`、编辑器画布文件（`*.miora`）等中间物。

## 校验

```bash
python tools/validate_icons.py
```

检查 `icon-manifest.json`（schema v3）与实物是否一致：每个变体必须正好 70 个文件、路径与 `entry` 全部存在、`sha256` 与文件一致、`icons/.../svg/<变体>.svg` 是 `source/` 的原样副本、SVG 纯矢量无位图、`catalog/<系列>/` 预览齐全且 `icons/` 下没有 `previews/` 或 `*.miora` 之类的杂物。纯标准库，不需要装依赖。

## 新增图标系列

见 [`AGENTS.md`](AGENTS.md) 的「新增系列 SOP」。核心三步：源 SVG 放进 `source/<新系列>/`，生成产物放进 `icons/<新系列>/`，更新 `icon-manifest.json` 后跑一遍校验。

## 权属

Bobby 个人 IP，详见 [`LICENSE.md`](LICENSE.md)。未经授权不得复用。

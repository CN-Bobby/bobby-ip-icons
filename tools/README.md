# 生成工具

所有脚本都以仓库根为基准（`Path(__file__).resolve().parents[1]`），无需改路径即可重跑：

```bash
pip install -r tools/requirements.txt

python tools/build_shiba_icons.py        # 柴犬 7 配色 → icons/shiba/ + catalog/shiba/
python tools/build_beagle_icons.py       # 墨镜比格 7 语义 → icons/beagle-sunglasses/ + catalog/beagle-sunglasses/
python tools/validate_icons.py           # 校验 manifest 与实物一致性（stdlib-only）
```

- `build_shiba_icons.py`：柴犬系列生成器，用 svglib 渲染（纯 path、无滤镜），依赖 `svglib` + `reportlab`。
- `build_beagle_icons.py`：墨镜比格系列生成器，用无头 Chrome 渲染（含渐变 / clipPath / filter），
  自动探测 Chrome，找不到时设环境变量 `CHROME_PATH`；`--series <id>` 可指向其他同构系列。
- `icon_export_lib.py`：平台导出公共函数（`place_crop` / `save_ico` / `save_icns` / `write_android_xml`），
  两个生成器共用；原 `make_coolcat_icons_v2.py`（另一个 IP 的完整流程）已移出仓库。

依赖：见 `requirements.txt`（Pillow、numpy、svglib、reportlab）+ 本机 Chrome。

新增系列时复制 `build_beagle_icons.py`，改 `--series` 默认值即可（预览写到 `catalog/<系列>/`）。

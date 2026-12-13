# 工具代码 · src

| 目录 | 内容 |
|---|---|
| `yuhuchun/` | **可运行的 8 步全链**（玉壶春 v9–v15）。自包含：脚本 + 只读源资产 + 验收数据同层，不向外部写路径；内含与根 `index.html` 同版的谱页副本供 CI 校验 |
| `ai_decor/` | **六卷 AI 多元纹饰全链**：Text2Image 母本 → 四道后处理 → 三态派生 → 九形制上器单文件页 |
| `embryo/` | **21 器单一数据源 + 原胚全链 + 通体青花线稿全链**：参数化建模 → 合并 VBO → 单文件 3D 页 → 六层矢量线稿上器 |
| `legacy/` | 梅瓶 / 鸮尊 / 声律阶段的工具代码副本，供阅读与二次开发 |

## 一键运行（玉壶春全链）

```bash
cd src/yuhuchun
python3 run_workflow.py                  # 第 0–5 步
python3 run_workflow.py --vis            # 加第 6–8 步（回渲闭环 + 视觉效果谱）
python3 run_workflow.py --vis --audit    # 全链 + 浏览器验收
```

实跑：基础链 **16.3s**（全新目录）、`--vis` 全链 **235.1s**。

## yuhuchun 脚本清单

| 脚本 | 作用 |
|---|---|
| `环面矢量化.py` | 第 0 步：`S¹×I` 环面矢量化，出四份 SVG + 接缝验收 JSON |
| `重建_v10资产.py` | 观感版网格 / OBJ / 矢量稿 |
| `形纹突破.py` | 准形版 GrabCut 实测 lathe + 原图反投影展开 |
| `磁吸修复.py` | 相位 / 路径 / 端点三层吸附（v10） |
| `v12_页面生成.py` | 派生三档并存的生成器 |
| `页面生成_v9/v10/v11/v12.py` | 各版本成品页生成（含 GLSL、五态、自检、螺旋相位） |
| `回渲比对.py` | 渲回照片视角，量化几何与节奏 |
| `视觉效果谱_采样.py` | 12 个视觉样本 + 谱.json |
| `视觉效果谱_注入.py` | 幂等注入，输出谱页 |
| `run_workflow.py` | 一键全链 + `--vis` / `--audit` |

## 依赖

`numpy` `opencv-python` `Pillow` `cairosvg`；`--audit` 另需 `playwright` + Chromium（WebGL via SwiftShader）。

## 路径约定

所有脚本用 `HERE = os.path.dirname(os.path.abspath(__file__))` 定位资产，因此**整个 `yuhuchun/` 目录拷到任何位置都能跑**。完整说明见 `yuhuchun/WORKFLOW.md`。

## 器型原胚（v16）

```bash
cd src/embryo
python3 原胚形制库.py        # 九形制网格 + 9 OBJ + 合并二进制
python3 原胚3D_页面生成.py    # 单文件零外链 HTML
python3 验收_原胚.py         # 桌面 / 移动端 / reduced-motion
```

详见 `src/embryo/README.md`、`examples/05_原胚形制谱/完整事例.md`。

## 通体上绘（v17）

```bash
cd src/embryo
python3 通体青花_线稿生成器.py    # 十张纯 SVG：三档线稿 + 六层分层 + 分水稿
python3 通体3D_页面生成.py        # 单文件通体 3D 页（三态 / 三档 / 逐层 / 导出 SVG）
python3 验收_通体.py             # 桌面 / 移动端 / reduced-motion
```

详见 `examples/06_通体青花线稿/完整事例.md`、`docs/通体青花线稿谱_报告.md`。

## AI 多元纹饰（v18）

```bash
cd src/ai_decor
# ① 六卷 Text2Image 母本（提示词见 六卷生成提示词.json；此步带人工挑选）
python3 母本后处理.py       # 去水印 / 边缘校正 / 相位吸附 / 端点焊接 / 三态派生 → 18 张贴图
python3 AI纹饰_页面生成.py   # 单文件 3D 页（六卷 × 四态 × 九形制）
python3 验收_AI纹饰.py       # 桌面 / 移动端 / reduced-motion
```

详见 `examples/07_AI多元纹饰/完整事例.md`、`docs/AI多元纹饰谱_报告.md`、`playbook/16_AI创作再上器与多元纹饰.md`。

## 21 器单一数据源（v19）

```bash
cd src/embryo
python3 原胚形制库.py          # 21 器 → 原胚_形制.json + 原胚_合并.bin + 21 OBJ
python3 原胚3D_页面生成.py      # 原胚谱（16/16 自检）
python3 通体3D_页面生成.py      # 通体线稿谱（25/25）
cd ../ai_decor && python3 AI纹饰_页面生成.py   # AI 多元纹饰谱（30/30，B 全体纹饰）
cd ../../ && python3 src/ai_decor/验收_v20.py    # v20 全体纹饰验收 + 三张总览图
cd ../../ && V19_OUT=/path/to/截图 python3 src/embryo/验收_v19.py
```

三个页面生成器都读同一份 `原胚_形制.json`，按 `kind / atlas / bronze / group` 分支，不再依赖数组索引。详见 `docs/器型全谱_报告.md`、`playbook/17_器型全谱与单一数据源.md`、`examples/08_器型全谱/完整事例.md`；全体纹饰见 `docs/全体纹饰_报告.md`、`playbook/18_全体纹饰与逐格贴图.md`、`examples/09_全体纹饰/完整事例.md`。

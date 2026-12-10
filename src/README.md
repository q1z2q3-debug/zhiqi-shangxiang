# 工具代码 · src

| 目录 | 内容 |
|---|---|
| `yuhuchun/` | **可运行的 8 步全链**（玉壶春 v9–v15）。自包含：脚本 + 只读源资产 + 验收数据同层，不向外部写路径；内含谱页副本供 CI 校验（根 `index.html` 已改为全库门户，15 MB 查看器移至 `viewer/index.html`） |
| `legacy/` | 梅瓶 / 鸮尊 / 声律阶段的工具代码副本，供阅读与二次开发 |

## 一键运行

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

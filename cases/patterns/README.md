# 纹饰谱 · 可复用的上器链路

一件器换纹饰，原本是一次性的活：写 prompt、出母本、手工贴。这里把它做成一条命令。

    python3 cases/patterns/gen.py --key chanzhilian     # 出单一种
    python3 cases/patterns/gen.py --all                 # 全部重出
    python3 cases/patterns/gen.py --all --exact         # 高取 1244，零畸变

## 链路

    AI 母本 → 裁白边 → 整圈闭合（首尾交叉淡化 220 列）→ 颈部蕉叶（程序）→
    线稿档 → 单文件 3D（内嵌 three，零外链）→ chromium 出上器图

几何交给算法，写意交给模型：颈部蕉叶必须等分绕圈、叶尖同高、跨接缝周期复制，AI 给不了；
器身山水花鸟要的是笔意，才交给母本。

## 画幅：黄金比与真实展开比

梅瓶最大半径 262、高 1000，真实展开比 2πr/H = **1.6462**；黄金比 φ = **1.6180**，差 1.7%。

| 档 | 尺寸 | 说明 |
|---|---|---|
| 默认 | 2048 × 1266 | 取 φ 排版，横向压 1.7%，肉眼无感 |
| `--exact` | 2048 × 1244 | 零畸变，比例略宽于 φ |

## 已收录

| key | 纹饰 | 工 | 贴图 | 接缝比 | 器身覆盖 |
|---|---|---|---|---|---|
| `chanzhilian` | 缠枝莲 | 青花单色 | 1828×1266 | 1.14 | ≥99.9% |
| `yunchuan` | 云龙（海水江崖） | 青花＋釉里红 | 1828×1266 | 0.92 | ≥99.9% |
| `suihan` | 岁寒三友 | 青花＋釉里红 | 1828×1266 | 0.80 | ≥81.0% |

另有 `cases/xiaoqiao`（小桥流水人家）、`cases/qinyuanchun`（沁园春·雪）同法器，未走本脚本。

接缝比 = 首末列差 ÷ 邻列中位差，1 附近即与普通相邻列无异；器身覆盖按颈肩线以下逐行统计。

## 加一种新的

1. 母本放 `cases/patterns/<key>/ref/master.jpg`
2. `spec.json` 的 `designs` 里加一条（key / title / sub / file / master / leaves / neck_frac / note1 / note2）
3. `python3 cases/patterns/gen.py --key <key>`

产出四件：`01_展开贴图.png`、`02_线稿.png`、`03_<名>.html`、`04_上器.png`，并写 `metrics.json`。
目录页 `cases/patterns/index.html` 可重跑 `scripts/mkindex.py` 刷新，或直接改卡片。

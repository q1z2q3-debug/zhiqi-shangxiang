# 工作流详解（七步）

## Step 1 · 灵魂卡
写四句话：本体 / 内核 / 隐喻 / 情景。写不出就停，不要靠出图碰运气。
→ `templates/soul-card.md`

## Step 2 · 元素表
把灵魂拆成：造型骨架、铭文三级、材质色彩、比例基准。
→ `templates/element-sheet.md`

## Step 3 · 母版图（最强的一步）
先出**一张**承载全部强保留信息的图（如带铭文的正面视图）。
此后所有图都以它为参考，它自己不再重画。

## Step 4 · 视角派生
以母版为参考，cv_seed 逐个派生：正视 → 侧视 → 俯视 → 等轴测。
每次只改视角，其他一律写“保持不变”。

## Step 5 · 版式装配
三栏等分、基线对齐、米格纸背景、图签、页脚声明。
→ `skills/drafting-board/`

## Step 6 · 约束标注
用户点名什么就只标什么，并显式列举要删掉的旧标注。
→ `skills/dimension-discipline/`

## Step 7 · 复核交付
跑 `review-gate` 清单；不通过就回退到对应层，不要在成品上叠改。

---

## 本次「舍利子空相水洗」实际执行轨迹

| 轮次 | 做了什么 | 用了哪一层 |
|---|---|---|
| 1 | 按图纸出单张立体展示图 | isometric-render |
| 2 | 用户要“三维立体”→ 改 3/4 俯视等轴测，补内壁/圈足厚度/接地阴景 | isometric-render + style-anchor |
| 3 | 要“立体三视图”→ 正·侧·俯三栏图纸 | orthographic-views + drafting-board |
| 4 | “只标内径200mm，其他不用标注，图不动” | dimension-discipline（指令型） |
| 5 | 参考菩提无蔽壶版式，做同风格水洗三视图 | soul-card 复用 + drafting-board |

**关键判断**：第 4 轮没有重画图，只做了一次指令型图生图；这正是“图不动”纪律的价值。

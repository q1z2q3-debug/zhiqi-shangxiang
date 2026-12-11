# 器物造像 · artifact-3d-view-workflow v0.7.0

把"器物概念设计图"从一次性的运气，变成可复用、可审计、会自我批评的产线。

## 这个版本最大的变化

v0.1~v0.6 只有 skills（会做什么）。**v0.7 增加了 agent/（为什么这么做、怎么知道自己做错了、怎么自己改）。**

```
L5 突破层  agent/plugins/          插件化扩展
L4 迭代层  agent/self-improvement/ 自指导闭环（感知→反思→提案→验证→固化→回灌）
L3 元认知层 agent/metacognition/    三问自检 / 置信度评分 / 漂移检测 / 停手条件 / 12项审计
L2 灵魂层  agent/soul/charter.md    价值锚 / 审美判据 / 拒绝清单 / 灵魂自检
L1 技能层  skills/                  11 个技能
L0 记忆层  agent/guidance/          用户指导日志 ledger + 复盘 retro
```

## 快速开始

1. 先读 `agent/MANIFESTO.md`（内核总纲，5 分钟）
2. 再读 `agent/metacognition/audit.md`（交付前 12 项，每次必勾）
3. 做具体图时查 `skills/<技能名>/SKILL.md`
4. 记住一条铁律：**用户在对话里给的每一条纠正，必须写进 `agent/guidance/ledger.md`**

## 三次最痛的教训（都写在 ledger 里）

| 事故 | 根因 | 补丁 |
|---|---|---|
| 用户说"完全不一样" | 把器物当名字而非锁定结构 | form-lock |
| 嘴把画成一条直线 | 未定义正交投影可见性 | 俯视三要素 |
| HTML 打开一片空白 | 相对路径在 file:// 下失效 | 内嵌 + 审计第9项 |

## 目录

- `agent/` —— 内核：灵魂、元认知、迭代引擎、指导日志、插件（**v0.7 新增，项目重心**）
- `skills/` —— 11 个可调用技能
- `templates/` —— 灵魂卡、元素表、提示词模板
- `docs/` —— 工作流与设计系统
- `projects/bodhi-water-washer/` —— 菩提水洗/菩提壶完整案例
- `index.html` —— 浏览器翻阅全部文件

## 边界

所有产出均为**概念设计效果图，不是工程图纸**，不可直接交付加工。

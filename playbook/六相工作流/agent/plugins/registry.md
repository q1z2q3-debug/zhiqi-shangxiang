# 插件注册表 Plugin Registry v0.7.0

## 插件契约（任何扩展必须满足）

1. 有唯一触发条件，不与其他插件重叠
2. 有输入/输出声明
3. 有边界说明（不做什么）
4. 有至少一条 ledger 条目支撑其存在
5. 可被审计（能写进 audit 表某一项）

## 已注册

| 插件 | 类型 | 来源教训 | 状态 |
|---|---|---|---|
| isometric-45 | 视角 | G-02 | 稳定 |
| orthographic-3view | 视角 | G-03 | 稳定 |
| wireframe-coord | 表达 | G-04 | 稳定 |
| form-lock | 约束 | G-05 | 稳定（核心） |
| material-region × 6 | 材质 | v0.6 需求 | 稳定 |
| self-contained-html | 交付 | G-08 | 稳定 |
| metacog-audit | 审计 | G-09 | 新增 |
| low-angle-shot | 视角 | — | 预留，未启用 |

## 插件化方向（突破候选）

- `export-gltf`：把概念图约束下的几何导出为可编辑模型（H-011）
- `dna-params`：壶型数值化参数表，使"同一壶型"可被机器校验（H-012）
- `inscription-vector`：铭文矢量模板库，消除逐张重绘的文字漂移（H-010）

# 参与维护

## 目录约定

- `src/yuhuchun/` 是**自包含可运行工作目录**：脚本、只读源资产、验收数据都在同一层，`python run_workflow.py` 不写外部路径。
- `src/legacy/` 是梅瓶 / 鸮尊 / 声律阶段的工具代码副本，供阅读与二次开发。
- `assets/` 是展示用的精选资产（不可复现的只读设计输入、导出模型、矢量稿）。
- `docs/` 收录全部阶段报告；`playbook/` 是方法论技能卡；`prompts/` 是可复用提示词模板；`examples/` 是端到端完整事例。

## 改东西之前先看

1. `README.md` 的「验收基线」与 `playbook/10_自检驱动验收.md`
2. `src/yuhuchun/WORKFLOW.md`（8 步全链与改哪里怎么扩展）
3. `docs/玉壶春/` 里对应版本的报告（每条取舍都写了证伪记录）

## 三条硬规矩

1. **先证伪再修**：任何「修复」都要先给出根因量化，再改；改完必须有 A/B 对照与确定性断言。
2. **不镜像、不平滑、不留白**：v9 镜像折点、v11 均值白线、全剥贴边点空白经线都已证伪并撤掉。
3. **自检驱动**：新增改动必须同步加断言，页面内按 `A` 能当场验，不能只靠目检。

## 复现命令

```bash
cd src/yuhuchun
python3 run_workflow.py              # 第 0–5 步：环面矢量化 + 生成成品 HTML
python3 run_workflow.py --vis        # 加第 6–8 步：回渲闭环 + 视觉效果谱
python3 run_workflow.py --vis --audit# 全链 + 浏览器验收
```

依赖：`numpy`、`opencv-python`、`Pillow`、`cairosvg`。浏览器验收另需 `playwright` 与 Chromium（WebGL via SwiftShader）。

## 提交前检查

- 根目录 `index.html` 与 `src/yuhuchun/矢量诗器_玉壶春·视觉效果谱.html` md5 一致
- `python -m py_compile src/**/*.py` 通过
- 页面自检 15/15、谱自检 7/7、`glError=0`、真外链 0、源码诗字 0

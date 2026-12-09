# -*- coding: utf-8 -*-
"""生成可校验的完整备份清单（工作区文件，不含 .git 内部对象与清单自身）。

产物：
  BACKUP_MANIFEST.sha256   标准 sha256sum 格式，可 `sha256sum -c`
  备份清单.md               人读版：总量、分组统计、目录说明、校验方法

运行： python3 tools/生成备份清单.py
"""
import hashlib
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_FILES = {"BACKUP_MANIFEST.sha256", "备份清单.md"}
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "_site", "_diag"}


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


files = []
for p in sorted(ROOT.rglob("*")):
    if not p.is_file():
        continue
    rel = p.relative_to(ROOT)
    if any(part in SKIP_DIRS for part in rel.parts):
        continue
    if rel.name in SKIP_FILES or rel.name.endswith(".pyc"):
        continue
    files.append((rel.as_posix(), p.stat().st_size, digest(p)))

total = sum(s for _, s, _ in files)
lines = [f"{h}  {name}" for name, _, h in files]
(ROOT / "BACKUP_MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")

groups = defaultdict(lambda: [0, 0])
for name, size, _ in files:
    top = name.split("/")[0] if "/" in name else "（根目录）"
    groups[top][0] += 1
    groups[top][1] += size

DESC = {
    "（根目录）": "GitHub 项目标配 + 单文件 HTML + 封面",
    ".github": "Pages 部署 / CI 自检 / ISSUE 模板",
    "assets": "原图、四阶段贴图、SVG、JSON 数据源、反馈裁图",
    "archive": "v4.1 历史发布整包（离线备份）",
    "docs": "评审报告、修订记录、实验对比、修复对照、技术说明",
    "runs": "历次运行的参数 / 指标 / provenance 归档",
    "shots": "全视角实拍（含 03b 侧视常驻目检项）",
    "tools": "生成 / 评估 / 截图 / 构建 / 验证 / 清单脚本",
    "vendor": "three.js r128 及其 MIT 许可",
}

out = [
    "# 完整备份清单",
    "",
    f"- 生成时间：{datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')}",
    f"- 工作区文件数：**{len(files)}**",
    f"- 工作区总字节：**{total:,}**（{total / 1024 / 1024:.2f} MB）",
    "- 逐文件 SHA-256：见 `BACKUP_MANIFEST.sha256`",
    "- 排除项：`.git/` 内部对象（由 `git fsck` 校验）、清单自身、`__pycache__`、`_site/`、临时诊断文件",
    "",
    "## 分组统计",
    "",
    "| 目录 | 文件数 | 体积 | 内容 |",
    "|---|---:|---:|---|",
]
for k in sorted(groups):
    n, s = groups[k]
    out.append(f"| `{k}` | {n} | {s / 1024 / 1024:.2f} MB | {DESC.get(k, '')} |")
out += [
    "",
    "## 校验方法",
    "",
    "```bash",
    "cd <解压后的仓库目录>",
    "sha256sum -c BACKUP_MANIFEST.sha256        # 标准校验",
    "python3 tools/校验备份.py                  # 等价的跨平台校验",
    "git fsck --full                            # 校验 .git 提交历史完整",
    "python3 tools/ci_check.py                  # 一致性 / 语法 / 证据链自检",
    "```",
    "",
    "## 说明",
    "",
    "`青花瓷瓶3D复原.html` 是零外部引用的单文件离线版，双击即可打开；",
    "`index.html` 是 GitHub Pages 入口，需同目录 `vendor/` 与 `assets/`。",
    "素材版权边界见 `NOTICE.md`；若把仓库设为 Public，`assets/参考图.jpg` 会被公开。",
    "",
    "清单按文件名排序生成；中文文件名按 UTF-8 记录，`.gitattributes` 已配置对应规则。",
    "",
]
(ROOT / "备份清单.md").write_text("\n".join(out), encoding="utf-8")
print(f"清单生成：{len(files)} 个文件，{total / 1024 / 1024:.2f} MB")
print("→ BACKUP_MANIFEST.sha256 / 备份清单.md")

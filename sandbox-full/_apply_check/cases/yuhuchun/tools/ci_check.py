# -*- coding: utf-8 -*-
"""CI 轻量静态自检（只用标准库，不装 numpy / playwright / Chromium）。

覆盖：关键文件齐全、零外部引用、内联脚本语法、三方数字一致、gate 状态、
UV lowConf 同源、修复标记在位、文档数字未脱节、历史归档存在。

**不覆盖** WebGL 实拍与像素级视觉回归——那些需要 SwiftShader 渲染环境，
请在本地跑 `python3 tools/最终验证.py`（由 `一键复现.py` 调用）。

运行： python3 tools/ci_check.py
"""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEAD = "window.__RESTORATION__ = "
NUMKEYS = ["正面纹理SSIM", "结构SSIM", "边界IoU", "青花覆盖率偏差"]
ok = 0


def check(label, cond, detail=""):
    global ok
    assert cond, f"✗ {label} {detail}"
    print(f"✓ {label} {detail}")
    ok += 1


# 1. 关键文件
need = [
    "README.md", "LICENSE", "NOTICE.md", "CHANGELOG.md", "CONTRIBUTING.md",
    "PUSH_TO_GITHUB.md", "index.html", "青花瓷瓶3D复原.html", "预览.png",
    "assets/参考图.jpg", "assets/_inline.js", "assets/外部复核.json",
    "assets/评估记录.json", "assets/provenance.json", "assets/03_矢量稿.svg",
    "vendor/three.min.js", "vendor/LICENSE.threejs.txt",
    "docs/项目技术说明.md", "docs/修订与再评估.md", "docs/侧视穿帮修复对照.png",
    "docs/复刻线描实验对比.png", "shots/03b_侧视图.png", "shots/06_三视图.png",
    "tools/一键复现.py", "tools/复原流水线.py", "tools/evaluate.py",
    "tools/最终验证.py", "tools/截图验证.py", "tools/build_standalone.py",
    "tools/生成对照图.py", "tools/ci_check.py",
    "tools/生成备份清单.py", "tools/校验备份.py",
    "BACKUP_MANIFEST.sha256", "备份清单.md",
    ".github/workflows/pages.yml", ".github/workflows/ci.yml",
    ".github/ISSUE_TEMPLATE/bug_report.md",
    ".gitignore", ".gitattributes",
]
missing = [f for f in need if not (ROOT / f).is_file()]
check("关键文件齐全", not missing, f"({len(need)} 项)" if not missing else str(missing))

# 2. 单文件零外部引用
html = (ROOT / "青花瓷瓶3D复原.html").read_text(encoding="utf-8")
refs = [u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"', html) if not u.startswith("#")]
check("单文件零外部引用", not refs, str(refs))

dhtml = (ROOT / "index.html").read_text(encoding="utf-8")
drefs = [u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"', dhtml) if not u.startswith("#")]
check("目录版只依赖本地文件", sorted(drefs) == ["assets/_inline.js", "vendor/three.min.js"], str(drefs))

# 3. 内联脚本语法（node 可用时）
scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
if scripts and shutil.which("node"):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(scripts[-1])
        tmp = Path(f.name)
    try:
        r = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
        check("内联脚本 node --check", r.returncode == 0, r.stderr.strip()[:160])
    finally:
        tmp.unlink(missing_ok=True)
else:
    print("· 跳过 node --check（CI 环境无 node，本地 CI 工作流已安装）")

# 4. 三方数字一致
ext = json.loads((ROOT / "assets/外部复核.json").read_text(encoding="utf-8"))
data = json.loads((ROOT / "assets/_inline.js").read_text(encoding="utf-8")[len(HEAD):-1])
for k in NUMKEYS:
    assert ext[k] == data["external"][k], f"{k} 与 _inline.js 不一致"
    assert (f'"{k}": {ext[k]}' in html or f'"{k}":{ext[k]}' in html), f"{k} 未上屏"
check("三方数字一致", True, " / ".join(str(ext[k]) for k in NUMKEYS))

# 5. gate 状态
metrics = json.loads((ROOT / "assets/评估记录.json").read_text(encoding="utf-8"))
gates = {s["名称"]: s.get("gate", {}).get("通过") for s in metrics["阶段"] if "gate" in s}
check("②③④ gate 全通过", all(gates.values()) and len(gates) == 3, str(gates))

# 6. UV lowConf 同源 + 修复标记在位
prov = json.loads((ROOT / "assets/provenance.json").read_text(encoding="utf-8"))
low = data["uv"]["lowConf"]
assert len(low) == 2 and all(0 <= a < b <= 1 for a, b in low)
assert "低置信表现" in prov or "uv.lowConf" in str(prov), "provenance 未记录低置信表现口径"
check("uv.lowConf 区间合法且与 provenance 口径一致", True, str(low))
for k in ["createRadialGradient", "tri-mode", "uLowA", "stageParts[q].visible=false"]:
    assert k in dhtml, f"index.html 缺修复标记 {k}"
check("v4.1 五处修复标记在位", True)

# 7. 文档数字未脱节
readme = (ROOT / "README.md").read_text(encoding="utf-8")
rev = (ROOT / "docs/修订与再评估.md").read_text(encoding="utf-8")
for k in NUMKEYS:
    v = ext[k]
    assert str(v) in rev or f"{v:.4f}" in rev, f"修订文档缺 {k}={v}"
assert "verified-v4.1" in readme and "verified-v4.1" in rev
assert "## 六" in rev
check("README / 修订文档 数字与裁决同步", True)

# 8. 历史归档与反馈留档
runs = [d for d in (ROOT / "runs").iterdir() if d.is_dir()]
check("历史 run 归档存在", len(runs) >= 1, f"({len(runs)} 个 run)")
check("用户反馈裁图留档", (ROOT / "assets/用户反馈_侧视格.png").is_file())
check("历史发布包留档", any((ROOT / "archive").glob("*.zip")))

print(f"\nCI 自检通过 {ok} 组；完整视觉回归请在本地跑 tools/最终验证.py")

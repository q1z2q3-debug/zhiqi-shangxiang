# -*- coding: utf-8 -*-
"""按 BACKUP_MANIFEST.sha256 逐文件校验备份完整性（纯标准库，跨平台）。

运行： python3 tools/校验备份.py
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "BACKUP_MANIFEST.sha256"


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


if not MANIFEST.is_file():
    sys.exit("✗ 找不到 BACKUP_MANIFEST.sha256，备份不完整")

entries = []
for line in MANIFEST.read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    h, name = line.split(None, 1)
    entries.append((name.strip(), h.strip()))

missing, bad, ok = [], [], 0
for name, expect in entries:
    p = ROOT / name
    if not p.is_file():
        missing.append(name)
        continue
    got = digest(p)
    if got != expect:
        bad.append((name, expect[:12], got[:12]))
    else:
        ok += 1

total = sum((ROOT / n).stat().st_size for n, _ in entries if (ROOT / n).is_file())
print(f"清单条目 {len(entries)} | 校验通过 {ok} | 缺失 {len(missing)} | 不符 {len(bad)} | {total / 1024 / 1024:.2f} MB")
for n in missing:
    print("  缺失:", n)
for n, e, g in bad:
    print("  哈希不符:", n, e, "→", g)

if missing or bad:
    sys.exit("✗ 备份校验未通过")
print("✓ 工作区全部文件与备份清单一致")
print("  提示：.git 提交历史请用 `git fsck --full` 另行校验")

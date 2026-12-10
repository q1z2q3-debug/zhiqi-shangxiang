#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布前总闸门：一条命令跑完所有「能不能推」的判据。

    python3 scripts/gate.py            # 全跑
    python3 scripts/gate.py --no-size  # 跳过体积预算（CI 上浅克隆没有 .git）

七道闸：
    1 静态校验   tests/verify_repo.py 全绿
    2 清单一致   MANIFEST.json 与工作树一致（--check）
    3 首页内链   index.html 相对链接全部存在
    4 首页外链   assert_offline 通过（只放行 w3.org 与 github.com 指向的链接）
    5 上器齐全   每一卷都有 02_线稿 / 03_三维 / 04_上器
    6 接缝与覆盖 seam_ratio ≤ 1.35 且贴图非空（body_cover_min ≥ 10，防丢图不防留白）
    7 体积预算   工作树 ≤ 900 MB，.git ≤ 620 MB
任何一道不过，退出码 1。
"""
import json
import os
import re
import subprocess
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEAM_MAX = 1.35
COVER_MIN = 10.0     # 只防贴图丢失/全白；图式本身的大留白不在此闸
TREE_MAX_MB = 900
GIT_MAX_MB = 620

rows = []


def add(name, ok, detail=''):
    rows.append((name, ok, detail))
    print('  %s %-10s %s' % ('✓' if ok else '✗', name, detail))


def du_mb(path):
    total = 0
    for r, _d, fs in os.walk(path):
        if os.sep + '.git' in r + os.sep and path != os.path.join(ROOT, '.git'):
            continue
        for f in fs:
            try:
                total += os.path.getsize(os.path.join(r, f))
            except OSError:
                pass
    return total / 1e6


def gate_verify():
    p = subprocess.run([sys.executable, 'tests/verify_repo.py'], cwd=ROOT,
                       capture_output=True, text=True)
    tail = [l for l in p.stdout.strip().split('\n') if l.startswith('PASS')]
    add('静态校验', p.returncode == 0 and 'FAIL 0' in p.stdout,
        tail[-1] if tail else p.stdout.strip()[-80:])


def gate_manifest():
    p = subprocess.run([sys.executable, 'scripts/mkmanifest.py', '--check'],
                       cwd=ROOT, capture_output=True, text=True)
    add('清单一致', p.returncode == 0, (p.stdout or p.stderr).strip().split('\n')[-1][:60])


def gate_links():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    hrefs = re.findall(r'href="([^"]+)"', s)
    bad = []
    for h in hrefs:
        if h.startswith('#') or h.startswith('http'):
            continue
        rel = urllib.parse.unquote(h.split('?')[0].split('#')[0])
        if not os.path.exists(os.path.join(ROOT, rel)):
            bad.append(rel)
    add('首页内链', not bad, '%d 条，坏 %d' % (len(hrefs), len(bad))
        + ('：' + bad[0] if bad else ''))


def gate_offline():
    sys.path.insert(0, ROOT)
    from core.page import assert_offline
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    try:
        assert_offline(s, allow_hosts=('www.w3.org', 'github.com'))
        add('首页外链', True, '零外链')
    except Exception as e:
        add('首页外链', False, str(e)[:70])


def gate_vessels():
    spec = json.load(open(os.path.join(ROOT, 'cases/qinghua/上器/spec.json'),
                          encoding='utf-8'))
    miss = []
    for d in spec['designs']:
        base = os.path.join(ROOT, d.get('dir') or d['key'])
        need = ['02_线稿.webp', '04_上器.png']
        if not all(os.path.exists(os.path.join(base, n)) for n in need):
            miss.append(d['key'])
            continue
        if not any(f.startswith('03_') and f.endswith('.html')
                   for f in os.listdir(base)):
            miss.append(d['key'])
    add('上器齐全', not miss, '%d 卷，缺 %d' % (len(spec['designs']), len(miss))
        + ('：' + miss[0] if miss else ''))


def gate_metrics():
    met = json.load(open(os.path.join(ROOT, 'cases/patterns/metrics.json'),
                         encoding='utf-8'))
    spec = json.load(open(os.path.join(ROOT, 'cases/qinghua/上器/spec.json'),
                          encoding='utf-8'))
    # 只对「上梅瓶的三十卷」立判据；曼陀罗与葫芦留白另有口径，不在此闸
    keys = {d['key'] for d in spec['designs']}
    seam = {k: v['seam_ratio'] for k, v in met.items()
            if 'seam_ratio' in v and k in keys}
    cover = {k: v.get('body_cover_min', 100) for k, v in met.items() if k in keys}
    bad_seam = [k for k, v in seam.items() if v > SEAM_MAX]
    bad_cover = [k for k, v in cover.items() if v < COVER_MIN]
    worst = max(seam.values()) if seam else 0
    add('接缝闭合', not bad_seam, '%d 卷，最大 %.2f（上限 %.2f）'
        % (len(seam), worst, SEAM_MAX))
    low = sorted(cover.items(), key=lambda kv: kv[1])[:3]
    add('贴图非空', not bad_cover, '%d 卷，最低 %s（下限 %.0f%%）'
        % (len(cover), '、'.join('%s %.1f%%' % (k, v) for k, v in low), COVER_MIN))


def gate_size(skip):
    if skip:
        add('体积预算', True, '跳过')
        return
    tree = du_mb(ROOT)
    git = du_mb(os.path.join(ROOT, '.git'))
    ok = tree <= TREE_MAX_MB and git <= GIT_MAX_MB
    add('体积预算', ok, '工作树 %.0f MB／.git %.0f MB（上限 %d／%d）'
        % (tree, git, TREE_MAX_MB, GIT_MAX_MB))


def main():
    print('制器尚象 · 发布闸门\n')
    gate_verify()
    gate_manifest()
    gate_links()
    gate_offline()
    gate_vessels()
    gate_metrics()
    gate_size('--no-size' in sys.argv)
    bad = [r for r in rows if not r[1]]
    print('\n%d 道闸，%d 道未过%s'
          % (len(rows), len(bad), '' if not bad else '：' + '、'.join(r[0] for r in bad)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
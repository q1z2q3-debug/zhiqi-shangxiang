# -*- coding: utf-8 -*-
"""纹饰母本 → 上器：可复用的出图链路

一件器的纹饰原本是一次性的活：写一段 prompt、出一张母本、手工贴上去。
这里把「一次」变成「一套」，同一件器（`core.profile.MEIPING`）换不同母本即可批量出图。

链路（全自动，跑一条命令）：

    AI 母本 → 裁白边 → 整圈闭合（首尾交叉淡化）→ 颈部蕉叶（程序画）→
    线稿档 → 单文件 3D 页（内嵌 three，零外链）→ chromium 出上器图

画幅取黄金比 φ：2048 × 1266。梅瓶真实展开比是 2πr/H = 1.6462，与 φ 只差 1.7%，
所以按 φ 排版既好看又几乎不拉伸；要绝对零畸变就把 `--exact` 打开，高取 1244。

用法：

    python3 cases/patterns/gen.py --spec cases/patterns/spec.json --key chanzhilian
    python3 cases/patterns/gen.py --all

每个纹样落到 `cases/patterns/<key>/`：

    01_展开贴图.png   整圈（2048 × 2048/φ − 220）
    02_线稿.png       蓝红压成墨线的线稿档
    03_<名>.html      三档单文件页
    04_上器.png       chromium 出的正视上器图
"""
import argparse
import base64
import io
import json
import math
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO)

from core import profile as CP, tex as CT   # noqa: E402

PHI = (1 + math.sqrt(5)) / 2                # 黄金比 1.6180339887
W = 2048
H = int(round(W / PHI))                     # 1266
H_EXACT = int(round(W / (2 * math.pi * CP.get('梅瓶').rmax)))   # 1244，零畸变
HEIGHT = 1000.0
PROF = CP.get('梅瓶', H=HEIGHT)
THREE = os.path.join(REPO, 'cases', 'yuhuchun', 'vendor', 'three.min.js')
CHROME = 'chromium'


# ------------------------------------------------------------------ 图像
def trim_white(im, tol=248):
    a = np.array(im.convert('L'))
    m = a < tol
    rows, cols = np.where(m.any(axis=1))[0], np.where(m.any(axis=0))[0]
    if not len(rows):
        return im
    return im.crop((max(0, cols[0] - 4), max(0, rows[0] - 4),
                    min(im.width, cols[-1] + 5), min(im.height, rows[-1] + 5)))


def to_wrap(im, k=220, height=None):
    """整圈闭合：首尾 k 列交叉淡化，输出宽 W−k。

    不再缩回 W —— wrap_blend 的第 0 列正是原图第 W−k 列，末列是第 W−k−1 列，
    二者原图相邻，绕一圈严格闭合；一旦 resize 回去，重采样就把这份相邻抹掉了。
    """
    hh = height or H
    im = im.resize((W, hh), Image.LANCZOS)
    a = CT.wrap_blend(np.array(im), k)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def add_neck(im, rows, leaves=12, feather=14, ground=(246, 249, 252)):
    """颈部蕉叶：等分绕圈、叶尖同高、跨 u=0 周期复制。

    程序画而不用 AI —— 要的是几何精度；器身写意部分才交给母本。
    """
    a = np.array(im).astype(np.float32)
    _, w = a.shape[:2]
    band = Image.new('RGB', (w, rows + 34), ground)
    d = ImageDraw.Draw(band)
    step = w / float(leaves)
    ink, wash, deep = (26, 58, 104), (204, 218, 240), (163, 189, 222)
    for i in range(leaves):
        cx = (i + 0.5) * step
        for off in (-w, 0, w):
            x, hw, base, tip = cx + off, step * 0.50, rows, 10
            mid = base - rows * 0.52
            poly = [(x - hw, base), (x - hw * 0.62, mid), (x, tip),
                    (x + hw * 0.62, mid), (x + hw, base)]
            d.polygon(poly, fill=wash)
            d.polygon([(x - hw * 0.30, base), (x - hw * 0.14, mid + 16),
                       (x, tip + 14), (x, base)], fill=deep)
            d.line(poly + [poly[0]], fill=ink, width=3)
            d.line([(x, tip + 8), (x, base)], fill=ink, width=2)
    d.line([(0, 6), (w, 6)], fill=ink, width=4)
    for y in (rows + 9, rows + 19):
        d.line([(0, y), (w, y)], fill=ink, width=4)
    b = np.array(band).astype(np.float32)
    a[:b.shape[0]] = b
    y0 = b.shape[0]
    for j in range(feather):
        t = j / float(feather)
        a[y0 + j] = a[y0 + j] * t + b[-1] * (1 - t)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def to_line(im, paper=(247, 244, 236), ink=(22, 61, 110)):
    g = np.array(im.convert('L'), np.float32) / 255.0
    t = np.clip((0.93 - g) / 0.62, 0, 1) ** 0.85
    rgb = np.array(paper, np.float32)[None, None, :] * (1 - t[..., None]) + \
        np.array(ink, np.float32)[None, None, :] * t[..., None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')


def data_uri(im, fmt='PNG', **kw):
    buf = io.BytesIO()
    im.save(buf, fmt, **kw)
    return ('data:image/png;base64,' if fmt == 'PNG' else 'data:image/jpeg;base64,') + \
        base64.b64encode(buf.getvalue()).decode()


# ------------------------------------------------------------------ 度量
def metrics(wrap):
    a = np.array(wrap, np.float32)
    d = np.abs(np.diff(a, axis=1)).mean(axis=(0, 2))
    joint = float(np.abs(a[:, 0] - a[:, -1]).mean())
    g = a.mean(axis=2)
    cov = (g < 235).mean(axis=1)
    band = int(cov.shape[0] * 0.20)   # 颈肩线在 0.112，加羽化 0.02，取 0.20 起算器身
    return dict(seam_joint=round(joint, 2), seam_median=round(float(np.median(d)), 2),
                seam_ratio=round(joint / max(float(np.median(d)), 1e-6), 3),
                body_cover_min=round(float(cov[band:].min()) * 100, 1),
                body_cover_median=round(float(np.median(cov[band:])) * 100, 1),
                gap_rows=int((cov[band:] < 0.30).sum()))


def horizon_ratio(master):
    """找母本里最强的一条水平线（地平/水岸），返回它在画幅高度上的位置（自顶）。"""
    a = np.array(master.convert('L'), np.float32)
    gy = np.abs(np.diff(a, axis=0)).mean(axis=1)
    gy = np.convolve(gy, np.ones(5) / 5, mode='same')
    return round(float(gy.argmax()) / a.shape[0], 3)


# ------------------------------------------------------------------ 出页
def build_one(spec, exact=False, shoot=True):
    key = spec['key']
    out = os.path.join(HERE, key)
    os.makedirs(os.path.join(out, 'ref'), exist_ok=True)
    master = Image.open(spec['master']).convert('RGB')
    hh = H_EXACT if exact else H

    im = trim_white(master)
    wrap = to_wrap(im, k=220, height=hh)
    if spec.get('neck', True):
        wrap = add_neck(wrap, rows=int(round(hh * spec.get('neck_frac', 0.112))),
                        leaves=spec.get('leaves', 12))
    wrap.save(os.path.join(out, '01_展开贴图.png'))
    line = to_line(wrap)
    line.save(os.path.join(out, '02_线稿.png'))

    prof = [[round(PROF.r(i / 160.0), 2), round((1 - i / 160.0) * HEIGHT, 2)] for i in range(161)]
    tpl = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
    html = (tpl.replace('__THREE__', open(THREE, encoding='utf-8').read())
               .replace('__TITLE__', spec['title'])
               .replace('__SUB__', spec.get('sub', ''))
               .replace('__NOTE1__', spec.get('note1', ''))
               .replace('__NOTE2__', spec.get('note2', ''))
               .replace('__TEX_COL__', data_uri(wrap, 'JPEG', quality=92))
               .replace('__TEX_LINE__', data_uri(line, 'JPEG', quality=92))
               .replace('__PROF__', repr(prof))
               .replace('__FLAT__', '<img src="%s" alt="展开贴图">' % data_uri(wrap, 'JPEG', quality=90))
               .replace('__SOLID__', '<img src="%s" alt="线稿">' % data_uri(line, 'JPEG', quality=90)))
    page = os.path.join(out, '03_%s.html' % spec['file'])
    open(page, 'w', encoding='utf-8').write(html)
    from core.page import assert_offline
    assert_offline(html, allow_hosts=('www.w3.org',))

    m = metrics(wrap)
    m['horizon'] = horizon_ratio(im)
    m['phi_gap'] = round((hh / (W / PHI) - 1) * 100, 2)
    if shoot:
        png = os.path.join(out, '04_上器.png')
        subprocess.run([CHROME, '--headless', '--no-sandbox', '--use-gl=angle',
                        '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
                        '--hide-scrollbars', '--virtual-time-budget=8000',
                        '--window-size=1240,1560', '--screenshot=' + png,
                        'file://' + page], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        m['shot'] = os.path.exists(png) and os.path.getsize(png) > 200000
    print('%-12s 接缝比 %.2f  器身覆盖 最低%.1f%%/中位%.1f%%  画面主线 %.3f  高 %d' % (
        key, m['seam_ratio'], m['body_cover_min'], m['body_cover_median'], m['horizon'], hh))
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--spec', default=os.path.join(HERE, 'spec.json'))
    ap.add_argument('--key', default=None)
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--exact', action='store_true', help='高取 1244，零畸变')
    ap.add_argument('--no-shot', action='store_true')
    a = ap.parse_args()
    specs = json.load(open(a.spec, encoding='utf-8'))['designs']
    todo = [s for s in specs if a.all or s['key'] == a.key]
    if not todo:
        raise SystemExit('没有匹配的 key：%s' % a.key)
    res = {}
    for s in todo:
        res[s['key']] = build_one(s, exact=a.exact, shoot=not a.no_shot)
    json.dump(res, open(os.path.join(HERE, 'metrics.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print('→ cases/patterns/metrics.json')


if __name__ == '__main__':
    main()
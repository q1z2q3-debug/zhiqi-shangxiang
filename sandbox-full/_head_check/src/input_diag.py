# -*- coding: utf-8 -*-
"""输入类型诊断：这张"平面图"该走哪条还原路径。

一张图进来，先判它属于哪一类平面，再决定映射方式——判错入口，后面全错。

    A 透视实拍（三维器物被镜头压平）       → 柱面反投影 + 可见半圈之外镜像补全
    B 正交立面（三视图里的正视轮廓）       → 母线直接旋转，不做反投影
    C 柱面展开（已经是 u-θ 平面）          → 直接按 (u,θ) 贴回，禁止再反投影
    D 疑似 AI 生成的"渲染式平面图"          → 不作实测源，只作母本候选

    python3 src/input_diag.py IMAGE [IMAGE ...] [--mask M.png] [--json]

判据（都能量出来，但都要人复核）：
  1) 满幅率 mask_fill   接近 1 → 画面被器物/底色填满，多半是展开图或裁到边
  2) 宽度变异 width_cv  旋转体轮廓上宽下窄 → 明显大于 0；展开图恒为 0
  3) 顶边曲率 top_curve 口沿呈椭圆弧（透视）→ 有值；正交立面与展开图顶边近直线
  4) 上下细节比 detail_ratio  透视压缩会让远端（上部）细节密度异常；展开图为 1 左右
  5) 多段率 multi_seg   有耳/流/把，或纹样断开 → 单值母线假设失效

不做什么：不自动下结论。分割失败（mask_fill > 0.95 或掩膜触边）时直接报"不可判定"，
只给原始量。宁可说不知道，也不给一个看着像的答案。
"""
import sys
import json
import argparse
import numpy as np
import cv2


def load(path, maxw=900):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None:
        return None
    h, w = im.shape[:2]
    if w > maxw:
        s = maxw / w
        im = cv2.resize(im, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return im


def segment(im):
    """底色距离 + Otsu + 最大连通域。返回 (mask, ok, note)。"""
    h, w = im.shape[:2]
    border = np.concatenate([im[0:3].reshape(-1, 3), im[-3:].reshape(-1, 3),
                             im[:, 0:3].reshape(-1, 3), im[:, -3:].reshape(-1, 3)])
    bg = np.median(border, axis=0).astype(np.uint8)
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    lbg = cv2.cvtColor(bg.reshape(1, 1, 3), cv2.COLOR_BGR2LAB).astype(np.float32)[0, 0]
    d = np.linalg.norm(lab - lbg, axis=2)
    d8 = cv2.normalize(d, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    t, _ = cv2.threshold(d8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    t = max(t, 10)
    m = (d8 > t).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        return np.zeros_like(m), False, '找不到前景'
    idx = 1 + int(np.argmax(stats[1:, 4]))
    mm = (lbl == idx).astype(np.uint8)
    fill = float(mm.mean())
    if fill < 0.06:
        return mm, False, '前景过小（%.2f），底色与器物太近，分割失效' % fill
    if fill > 0.93:
        return mm, False, '掩膜满幅（%.2f），无法分离器物' % fill
    touch = (mm[0].any() or mm[-1].any() or mm[:, 0].any() or mm[:, -1].any())
    note = '掩膜触边，器物被裁切，口沿/底沿不可见' if touch else ''
    return mm, True, note


def measure(im, m):
    h, w = im.shape[:2]
    rows = []
    for y in range(h):
        xs = np.where(m[y] > 0)[0]
        if len(xs) == 0:
            rows.append(None)
            continue
        seg = 1 + int(np.sum(np.diff(xs) > 1))
        rows.append((int(xs.min()), int(xs.max()), seg))
    valid = [r for r in rows if r]
    if not valid:
        return None
    ys = [y for y, r in enumerate(rows) if r]
    y0, y1 = ys[0], ys[-1]
    widths = np.array([r[1] - r[0] + 1 for r in valid], dtype=float)
    width_cv = float(widths.std() / max(1e-6, widths.mean()))

    tops = []
    for x in range(w):
        yy = np.where(m[:, x] > 0)[0]
        if len(yy):
            tops.append((x, yy.min()))
    tops = np.array(tops)
    band = max(1, int(0.03 * h))
    sel = tops[tops[:, 1] < y0 + band] if len(tops) else tops
    if len(sel) > 10:
        top_curve = float(sel[:, 1].max() - sel[:, 1].min()) / max(1, sel[:, 0].max() - sel[:, 0].min())
    else:
        top_curve = 0.0

    multi = float(np.mean([r[2] > 1 for r in valid]))

    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    e = np.sqrt(cv2.Sobel(g, cv2.CV_32F, 1, 0, 3) ** 2 + cv2.Sobel(g, cv2.CV_32F, 0, 1, 3) ** 2)

    def dens(a, b):
        mm = m[a:b] > 0
        if mm.sum() == 0:
            return 0.0
        return float((e[a:b] * mm).sum() / mm.sum())

    dt = dens(y0, y0 + max(1, (y1 - y0) // 3))
    db = dens(y1 - max(1, (y1 - y0) // 3), y1)
    ratio = dt / max(1e-6, db)

    mf = m[:, ::-1]
    miou = float((m & mf).sum() / max(1, (m | mf).sum()))

    return dict(
        size=[w, h], fill=round(float(m.mean()), 3),
        width_cv=round(width_cv, 3), top_curve=round(top_curve, 3),
        detail_ratio=round(ratio, 2), multi_seg=round(multi, 3),
        mirror_iou=round(miou, 3),
    )


def verdict(d, ok, note=''):
    if not ok:
        return '?', '不可判定：先修分割（换底、加 --mask），不要据此选路径', '低'
    conf = '低' if note else '中'
    if d['width_cv'] < 0.05 and d['top_curve'] < 0.02:
        return 'C', '疑似柱面展开或满幅裁切：宽度恒定、顶边为直线。若图上还有口沿椭圆就不是 C', conf
    if d['top_curve'] >= 0.03 and d['width_cv'] >= 0.08:
        return 'A', '透视实拍：轮廓上宽下窄且口沿呈弧 → 柱面反投影 + 半圈镜像', conf
    if d['top_curve'] < 0.02 and d['width_cv'] >= 0.08:
        return 'B', '正交立面：轮廓单值、顶边近直线 → 母线直取，不做反投影', conf
    return '?', '特征混杂（常见于 AI 渲染式平面图）→ 不作实测源，只作母本候选', '低'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('images', nargs='+')
    ap.add_argument('--mask', help='用外部掩膜（同尺寸）替代自动分割')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    out = []
    for p in a.images:
        im = load(p)
        if im is None:
            print('%-46s  读不出来' % p)
            continue
        if a.mask:
            mk = cv2.imread(a.mask, cv2.IMREAD_GRAYSCALE)
            if mk is None:
                print('%-46s  掩膜读不出来' % p)
                continue
            mk = cv2.resize(mk, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
            m = (mk > 127).astype(np.uint8)
            fill = float(m.mean())
            ok = fill < 0.90
            note = '' if ok else '掩膜满幅'
        else:
            m, ok, note = segment(im)
        d = measure(im, m)
        if d is None:
            print('%-46s  无前景' % p)
            continue
        tag, why, conf = verdict(d, ok, note)
        rec = dict(image=p.split('/')[-1], type=tag, confidence=conf, why=why, note=note, **d)
        out.append(rec)
        if not a.json:
            print('%-34s %s(%s) fill=%.2f cv=%.2f top=%.2f detail=%5.2f multi=%.2f mirror=%.2f  %s%s'
                  % (rec['image'], tag, conf, d['fill'], d['width_cv'], d['top_curve'],
                     d['detail_ratio'], d['multi_seg'], d['mirror_iou'], why,
                     (' ｜ ' + note) if note else ''))
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
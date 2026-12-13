# -*- coding: utf-8 -*-
r"""
器形适配器 · adapt.py
=====================
输入：任意一张瓷器正面照（默认 参考图.jpg）
输出：与 v12 引擎同名的全套资产，直接喂给 页面生成_v12.py

与 v11「形纹突破.py」的本质区别：
  v11 把玉壶春的 (f, r/H) 实测点、蕉叶/回纹 y 区间、密度节奏全部写死；
  adapt.py 全部从图里算：
    A 形  GrabCut + 逐行边缘 → r(f) 曲线 → 自动判器型（梅瓶 / 玉壶春 / 其他）
          → 弧长 lathe 网格 + OBJ；观感档另给一版「腹微鼓」饱满器形
    B 纹  逐行青料密度曲线 → 自动找装饰带波峰波谷（不写死哪段是蕉叶）
          可见半圈圆柱反投影 → 逐行白基准平场 → 五层青料重着色
          → 周期重复成整圈 → 相位磁吸把接缝放到最连续列
    C 稿  Canny → 轮廓 → RDP 简化 → 适量骨法 / 分水色稿（纯 SVG）
    D 视  由实测 r(f) 直接画三视线描稿（不依赖 AI 生图，完全可复现）

用法：
    python3 adapt.py                      # 用 参考图.jpg
    python3 adapt.py --ref 别的图.jpg     # 换图即适配
    python3 adapt.py --out 输出目录
"""
import os, sys, math, json, argparse
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H_OUT = 2048, 1024
SEG = 48
Y_BOT, Y_TOP = -2.34, 1.38
HM = Y_TOP - Y_BOT

FP = '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'


def font(sz):
    try:
        return ImageFont.truetype(FP, sz)
    except Exception:
        return ImageFont.load_default()


def log(*a):
    print(*a)


# ════════════════════════════════════════════════════════════════
# 0. 读图
# ════════════════════════════════════════════════════════════════
def load_ref(p):
    im = cv2.imread(p)
    if im is None:
        raise RuntimeError('读不到参考图: ' + p)
    h, w = im.shape[:2]
    # 大图先缩到高 1400 以内，GrabCut 更快且够用
    if h > 1400:
        s = 1400.0 / h
        im = cv2.resize(im, (int(w * s), 1400), interpolation=cv2.INTER_AREA)
    return im


# ════════════════════════════════════════════════════════════════
# A · 形：自动分割 → r(f) → 器型判别
# ════════════════════════════════════════════════════════════════
def measure(img):
    """多候选 GrabCut → 逐行 r(f) → 形状合理性打分选最优 → 器型自动判别"""
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bl = cv2.GaussianBlur(gray, (5, 5), 0)
    b, g, r = cv2.split(img.astype(np.int16))

    def medfilt1(v, k=15):
        pad = k // 2
        vv = np.pad(v, pad, mode='edge')
        return np.array([np.median(vv[i:i + k]) for i in range(len(v))], np.float32)

    # 通用先验：瓷器正面照主体大多居中，占宽 32–56%、高 76–90%
    CANDS = [
        (0.26, 0.075, 0.48, 0.880),
        (0.30, 0.120, 0.40, 0.820),
        (0.34, 0.160, 0.32, 0.760),
        (0.22, 0.050, 0.56, 0.910),
        (0.28, 0.100, 0.44, 0.850),
    ]
    best = None
    for ci, (rx, ry, rw, rh) in enumerate(CANDS):
        rect = (int(w * rx), int(h * ry), int(w * rw), int(h * rh))
        mask = np.zeros((h, w), np.uint8)
        bg = np.zeros((1, 65), np.float64); fg = np.zeros((1, 65), np.float64)
        try:
            cv2.grabCut(img, mask, rect, bg, fg, 6, cv2.GC_INIT_WITH_RECT)
        except cv2.error:
            continue
        m = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
        n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
        if n <= 1: continue
        k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        body = (lab == k).astype(np.uint8) * 255
        body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

        Ls, Rs = [], []
        for yy in range(h):
            xs = np.where(body[yy] > 0)[0]
            if len(xs) < 6:
                Ls.append(np.nan); Rs.append(np.nan); continue
            lo, hi = np.percentile(xs, [2, 98])
            Ls.append(lo); Rs.append(hi)
        Ls = np.array(Ls, float); Rs = np.array(Rs, float)
        idx = np.where(~np.isnan(Ls))[0]
        segs = np.split(idx, np.where(np.diff(idx) > 3)[0] + 1)
        seg = max(segs, key=len)
        ya, yb = int(seg[0]), int(seg[-1])
        if yb - ya < h * 0.45: continue
        Ll = np.nan_to_num(Ls, nan=0.0); Rr = np.nan_to_num(Rs, nan=0.0)
        cx = cv2.GaussianBlur(((Ll + Rr) * .5).astype(np.float32).reshape(-1, 1),
                              (1, 21), 0).ravel()
        rad = medfilt1((Rr - Ll) * .5, 15)

        fs = np.linspace(0, 1, 48)
        raw = np.array([rad[int(round(ya + f * (yb - ya)))] for f in fs], np.float32)
        raw = cv2.GaussianBlur(raw.reshape(-1, 1), (1, 5), 0).ravel()
        raw = raw / float(yb - ya)
        # 形状约束：只压尖刺，保留缓降（梅瓶肩→胫本来就是缓慢收敛）
        imax = int(np.argmax(raw))
        sm = cv2.GaussianBlur(raw.reshape(-1, 1), (1, 7), 0).ravel()
        for i in range(imax + 1, len(sm)):
            if sm[i] > sm[i - 1] * 1.10:
                sm[i] = sm[i - 1] * 1.04
        sm[-1] = min(sm[-1], sm[-3] * 1.08)
        sm[0] = max(sm[0], sm[1] * 0.88)
        raw = sm

        rmax = float(np.max(raw)); ratio = 1.0 / (2 * rmax)
        rmouth = float(np.mean(raw[:2]))
        fmax = float(fs[int(np.argmax(raw))])
        area = float(st[k, cv2.CC_STAT_AREA]) / (h * w)
        # 合理性打分（越大越好）
        sc = 0.0
        sc += 3.0 * math.exp(-((ratio - 1.95) / 0.98) ** 2)     # 放宽
        sc += 2.0 * math.exp(-((fmax - 0.42) / 0.48) ** 2)       # 放宽
        sc += 2.0 * math.exp(-((rmouth / 0.10) ** 2))        # 口小是梅瓶关键：连续奖励
        sc += 1.5 * (1.0 if 0.09 < area < 0.46 else 0.0)         # 前景占比
        sc += 1.0 * (1.0 if 0.20 < fmax < 0.88 else 0.0)
        sc += 0.5 * (1.0 if (yb - ya) > h * 0.62 else 0.0)
        if best is None or sc > best[0]:
            best = (sc, ci, body, ya, yb, cx, rad, fs, raw, rmax, ratio, rmouth, fmax, area)
        log('  候选 %d: H/宽 %.3f · f_max %.3f · 口 r/H %.3f · 面积 %.3f → 得分 %.3f'
            % (ci, ratio, fmax, rmouth, area, sc))

    if best is None:
        raise RuntimeError('全部分割候选都不合理')
    (sc, ci, body, ya, yb, cx, rad, fs, rh, rmax, ratio, rmouth, fmax, area) = best
    log('  → 采用候选 %d（得分 %.3f）' % (ci, sc))
    body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))

    smp = cv2.GaussianBlur(rh.reshape(-1, 1).astype(np.float32), (1, 5), 0).ravel()
    ipk = int(np.argmax(smp)); hp = float(smp[ipk])
    peaks = []
    for ii in range(2, len(smp) - 2):
        if smp[ii] > smp[ii-2] and smp[ii] >= smp[ii+2] and smp[ii] > 0.50 * hp:
            if not peaks or (fs[ii] - fs[peaks[-1]]) > 0.18:
                peaks.append(ii)
    # 谷深判据：两峰之间必须有明显收腰，否则只是肩部小凸起
    if len(peaks) >= 2:
        a, bb = peaks[0], peaks[-1]
        valley = float(smp[a:bb+1].min())
        if valley > 0.88 * min(float(smp[a]), float(smp[bb])):
            peaks = peaks[:1]
    multi = len(peaks) >= 2
    peak_fs = [round(float(fs[i]), 4) for i in peaks[:5]]
    if multi and max(peak_fs) - min(peak_fs) > 0.18:
        kind, kind_cn = 'gourd', '多鼓器（葫芦／蒜头，r(f) 双峰）'
    elif fmax < 0.46 and rmouth < 0.135 and ratio > 1.40:
        kind, kind_cn = 'meiping', '梅瓶（小口短颈丰肩敛腹）'
    elif fmax > 0.60 and rmouth > 0.115:
        kind, kind_cn = 'yuhuchun', '玉壶春式（撇口细长颈垂腹）'
    else:
        kind, kind_cn = 'other', '未归类型（按实测轮廓直出）'

    diag = {
        'kind': kind, 'kind_cn': kind_cn, 'score': round(sc, 3), 'cand': ci,
        'H_px': int(yb - ya), 'y0': ya, 'y1': yb,
        'fmax': round(fmax, 4), 'H_over_W': round(ratio, 4),
        'r_mouth': round(rmouth, 4), 'r_max': round(rmax, 4),
        'area_frac': round(area, 4),
        'multi_peak': bool(multi), 'peak_fs': peak_fs, 'sample_pts': len(fs),
        'fs': [round(float(x), 4) for x in fs],
        'rh': [round(float(x), 5) for x in rh],
    }
    return dict(diag=diag, fs=fs, rh=rh, ya=ya, yb=yb, cx=cx, rad=rad, body=body)


# ════════════════════════════════════════════════════════════════
# B · 纹：圆柱反投影展开 + 逐行平场 + 五层青料 + 磁吸
# ════════════════════════════════════════════════════════════════
C0 = np.array([247, 250, 248], float)   # 冷白釉
C1 = np.array([210, 226, 241], float)
C2 = np.array([132, 174, 220], float)
C3 = np.array([58, 106, 178], float)
C4 = np.array([16, 46, 108], float)     # 深钴蓝
STOPS = np.array([C0, C1, C2, C3, C4])


def ink_to_rgb(t):
    t = np.clip(t, 0, 1) * 4.0
    i = np.clip(np.floor(t).astype(int), 0, 3)
    a = (t - i)[..., None]
    return STOPS[i] * (1 - a) + STOPS[i + 1] * a


def unwrap(img, M, mode='rich'):
    """可见半圈圆柱反投影 → 逐行平场 → 青料重着色 → 整圈周期 + 相位磁吸"""
    h, w = img.shape[:2]
    ya, yb, cx, rad = M['ya'], M['yb'], M['cx'], M['rad']
    b, g, r = cv2.split(img.astype(np.float32))
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    HALF = W // 2
    out = np.zeros((H_OUT, HALF, 3), np.float32)
    dens = np.zeros(H_OUT, np.float32)

    # 第一遍：逐行白釉基准，再沿 v 做长尺度平滑，消除逐行跳变造成的水平波纹
    whites = np.zeros(H_OUT, np.float32)
    for j in range(H_OUT):
        f = j / (H_OUT - 1.0)
        yy = int(round(ya + f * (yb - ya))); yy = max(ya + 1, min(yb - 1, yy))
        rr = max(3.0, float(rad[yy])); ccx = float(cx[yy])
        xl = int(max(0, ccx - rr)); xr = int(min(w, ccx + rr))
        if xr - xl >= 8:
            whites[j] = max(float(np.percentile(lum[yy, xl:xr], 88)), 120.0)
        else:
            whites[j] = 200.0
    whites = cv2.GaussianBlur(whites.reshape(-1, 1).astype(np.float32), (1, 61), 0).ravel()

    for j in range(H_OUT):
        f = j / (H_OUT - 1.0)
        yy = int(round(ya + f * (yb - ya)))
        yy = max(ya + 1, min(yb - 1, yy))
        rr = max(3.0, float(rad[yy]))
        ccx = float(cx[yy])
        xl = int(max(0, ccx - rr)); xr = int(min(w, ccx + rr))
        if xr - xl < 8:
            continue
        rowlum = lum[yy, xl:xr]
        white = float(whites[j])
        # 圆柱反投影：u→θ→x
        uu = (np.arange(HALF) + 0.5) / HALF
        theta = (uu - 0.5) * math.pi
        xx = np.clip(np.rint(ccx + rr * np.sin(theta)).astype(int), xl, xr - 1)
        li = lum[yy, xx]
        bi = b[yy, xx]; gi = g[yy, xx]; ri = r[yy, xx]
        dark = np.clip((white - li) / (white * 0.78), 0, 1)
        blue = np.clip((bi - ri - 10.0) / 62.0, 0, 1) + np.clip((bi - gi - 6.0) / 90.0, 0, 1)
        blue = np.clip(blue, 0, 1)
        ink = np.clip(0.82 * dark + 0.95 * blue, 0, 1)
        # 圆柱反投影在最侧缘（|θ|→π/2）透视压缩最重，会把花叶拉成横条：
        # 侧缘 10% 渐隐成白釉留白，折点本就在 90°/270°，正面看不到
        edge = np.clip((0.5 - np.abs(uu - 0.5)) / 0.04, 0, 1)
        edge = edge * edge * (3 - 2 * edge)
        ink = ink * (0.45 + 0.55 * edge)
        if mode == 'calm':                     # 校准档：平场更强、青料略收
            white2 = float(whites[j]) * 1.02
            dark = np.clip((white2 - li) / (white2 * 0.86), 0, 1)
            ink = np.clip(0.72 * dark + 0.86 * blue, 0, 1) * 0.96
        # 瓶口内壁在照片里常是暗青，反投影后会压成整条深蓝带：
        # 口沿段渐弱回白釉，只留细弦纹（真实梅瓶口沿亦然）
        if f < 0.065:
            ink = ink * (0.30 + 0.70 * (f / 0.065))
        out[j] = ink_to_rgb(ink)
        dens[j] = float(ink.mean())

    # 整圈：可见半圈 + 其镜像。col0 与 col2047 都是 half 的侧缘列，
    # 端点天然相同；镜像折点落在 u=0.5/1.0（90°/270° 侧缘），正面看不到。
    full = np.concatenate([out, out[:, ::-1]], axis=1)
    # 折点羽化：镜像会把侧缘渐隐复制两次，在满铺纹样上显出白竖带；
    # 在 u=0.5 ±14 列做邻列混合填平谷底，端点列不动，REPEAT 仍不跳。
    cc = W // 2
    for dd in range(-14, 15):
        xx = cc + dd
        wgt = (1.0 - abs(dd) / 15.0) * 0.62
        full[:, xx] = full[:, xx] * (1 - wgt) + (full[:, xx-1] + full[:, xx+1]) * 0.5 * wgt
    # 纵向轻度平场（去展柜侧光的低频）
    rowmean = full.mean(axis=(1, 2), keepdims=True)
    full = np.clip(full - (rowmean - rowmean.mean()) * 0.18, 0, 255)

    # 相位吸附：镜像拼接后端点已相同，k=0；仍扫一遍列能量作校验
    half = full[:, :HALF].astype(np.float32)
    e = np.abs(np.diff(half, axis=1)).mean(axis=(0, 2))
    e = np.concatenate([e, [np.abs(half[:, 0] - half[:, -1]).mean()]])
    k = 0
    seam = float(np.abs(full[:, 0] - full[:, -1]).mean())
    inner = float(np.abs(np.diff(full.astype(np.float32), axis=1)).mean())

    img_out = Image.fromarray(np.clip(full, 0, 255).astype(np.uint8), 'RGB')
    return img_out, dict(dens=dens, seam=seam, inner=inner, phase=k,
                         col_energy_min=round(float(e.min()), 4),
                         gradient_ratio=round(seam / max(inner, 1e-6), 4))


def bands_from_density(dens):
    """自动找装饰带：密度曲线平滑后取局部极大/极小，不写死哪段是蕉叶"""
    d = cv2.GaussianBlur(dens.reshape(-1, 1).astype(np.float32), (1, 41), 0).ravel()
    d = d / max(d.max(), 1e-6)
    peaks, valleys = [], []
    for i in range(6, len(d) - 6):
        if d[i] >= d[i - 5] and d[i] >= d[i + 5] and d[i] > 0.16:
            if not peaks or i - peaks[-1] > 55:
                peaks.append(i)
        if d[i] <= d[i - 5] and d[i] <= d[i + 5]:
            if not valleys or i - valleys[-1] > 55:
                valleys.append(i)
    return dict(smooth=[round(float(x), 4) for x in d],
                peaks=[round(i / (len(d) - 1), 4) for i in peaks[:12]],
                valleys=[round(i / (len(d) - 1), 4) for i in valleys[:12]])


# ════════════════════════════════════════════════════════════════
# C · 稿 + 网格
# ════════════════════════════════════════════════════════════════
def vectorize(jpg, tag, limit=1500):
    img = cv2.imread(jpg)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ed = cv2.dilate(cv2.Canny(gray, 42, 125), np.ones((2, 2), np.uint8))
    cnts, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    paths = []
    for c in cnts:
        if cv2.arcLength(c, True) < 32: continue
        ap = cv2.approxPolyDP(c, 1.7, True).reshape(-1, 2)
        if len(ap) < 3: continue
        paths.append('<path d="M' + ' L'.join('%d %d' % (int(x), int(y)) for x, y in ap) + ' Z"/>')
        if len(paths) >= limit: break
    head = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 1024" width="2048" height="1024">'
    sk = (head + '<rect width="2048" height="1024" fill="#F7FAF8"/>'
          '<g fill="none" stroke="#1B3E7A" stroke-width="2.0" stroke-linejoin="round" '
          'stroke-linecap="round" opacity="0.92">' + ''.join(paths) + '</g></svg>')
    defs = ('<defs><linearGradient id="glaze" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#EDF3F6"/><stop offset="0.16" stop-color="#F7FAF8"/>'
            '<stop offset="0.80" stop-color="#F7FAF8"/><stop offset="1" stop-color="#E9F1F4"/>'
            '</linearGradient><radialGradient id="fen">'
            '<stop offset="0" stop-color="#2E5FA8" stop-opacity="0.26"/>'
            '<stop offset="0.55" stop-color="#5B86C4" stop-opacity="0.10"/>'
            '<stop offset="1" stop-color="#5B86C4" stop-opacity="0"/></radialGradient></defs>')
    lumv = img.mean(axis=2)
    fen = []
    for rr in range(8):
        for cc in range(16):
            x0, x1 = cc * W // 16, (cc + 1) * W // 16
            y0, y1 = rr * H_OUT // 8, (rr + 1) * H_OUT // 8
            deep = float((lumv[y0:y1, x0:x1] < 165).mean())
            if deep < 0.15: continue
            fen.append('<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="url(#fen)"/>'
                       % ((x0 + x1) // 2, (y0 + y1) // 2, int(70 + 90 * deep), int(52 + 70 * deep)))
    co = (head + defs + '<rect width="2048" height="1024" fill="url(#glaze)"/><g>'
          + ''.join(fen) + '</g><g fill="none" stroke="#122F63" stroke-width="2.3" '
          'stroke-linejoin="round" stroke-linecap="round" opacity="0.95">'
          + ''.join(paths) + '</g></svg>')
    return sk, co, len(paths), len(fen)


def lathe(fs, rh, bulge=0.0):
    prof = []
    for i, f in enumerate(fs):
        r = float(rh[i])
        if bulge:
            # 观感档：腹段微鼓（平滑 bump，端点不动）
            t = max(0.0, 1.0 - abs(f - 0.52) / 0.36)
            r *= 1.0 + bulge * (t * t * (3 - 2 * t))
        y = Y_TOP - f * HM
        prof.append((y, r * HM))
    cum = [0.0]
    for a, b in zip(prof, prof[1:]):
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    TOT = cum[-1]
    pos, nrm, uv, part = [], [], [], []

    # prof 的 y 从口(Y_TOP)到足(Y_BOT)是【递减】的，插值必须按 min/max 取区间
    ymax, ymin = prof[0][0], prof[-1][0]
    def R_at(y):
        if y >= ymax: return prof[0][1]
        if y <= ymin: return prof[-1][1]
        for a, b in zip(prof, prof[1:]):
            lo, hi = min(a[0], b[0]), max(a[0], b[0])
            if lo <= y <= hi:
                t = (y - a[0]) / (b[0] - a[0])
                return a[1] + (b[1] - a[1]) * t
        return 1.0

    for j, (a, b) in enumerate(zip(prof, prof[1:])):
        v0, v1 = cum[j] / TOT, cum[j + 1] / TOT
        for i in range(SEG):
            t0, t1 = 2 * math.pi * i / SEG, 2 * math.pi * (i + 1) / SEG
            u0, u1 = i / SEG, (i + 1) / SEG

            def P(t, y):
                rr = R_at(y)
                return (rr * math.sin(t), y, rr * math.cos(t))

            p00, p10, p11, p01 = P(t0, a[0]), P(t1, a[0]), P(t1, b[0]), P(t0, b[0])
            # 绕序与 v12 反向壳描边一致：每个三角形后两顶点交换，
            # 否则 cullFace(FRONT) 会保留壳的正面，整只瓶只剩描边色
            for px, pu in [(p00, (u0, v0)), (p11, (u1, v1)), (p10, (u1, v0)),
                           (p00, (u0, v0)), (p01, (u0, v1)), (p11, (u1, v1))]:
                n = [px[0], 0.45, px[2]]
                L = math.sqrt(sum(x * x for x in n)) or 1.0
                n = [x / L for x in n]
                pos.extend(px); nrm.extend(n); uv.extend(pu); part.append(0)
    return dict(pos=pos, nrm=nrm, uv=uv, part=part,
                verts=len(pos) // 3, faces=len(pos) // 9), prof


def write_obj(M, path, name):
    L = ['# 适配器实测 lathe · ' + name, 'o ' + name]
    for i in range(0, len(M['pos']), 3):
        L.append('v %.5f %.5f %.5f' % tuple(M['pos'][i:i + 3]))
    for i in range(0, len(M['nrm']), 3):
        L.append('vn %.4f %.4f %.4f' % tuple(M['nrm'][i:i + 3]))
    for i in range(0, len(M['uv']), 2):
        L.append('vt %.5f %.5f' % tuple(M['uv'][i:i + 2]))
    open(path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


def make_sheet(M, ref, out, n=0):
    """由实测轮廓直接画三视线描稿，不依赖 AI 生图"""
    fs, rh = M['fs'], M['rh']
    Hc, Wc = 760, 1560
    c = Image.new('RGB', (Wc, Hc), '#F7F5EE')
    d = ImageDraw.Draw(c)
    f = font(22); fsml = font(15)
    d.text((24, 12), '器形适配 · 三视线描设定稿（由参考图实测轮廓生成）', font=f, fill='#2B2620')
    d.line((24, 48, Wc - 24, 48), fill='#2A5490', width=2)
    scale = 560.0 / HM
    def draw_profile(ox, oy, mirror=False):
        pts = []
        for yy, rr in [(Y_TOP - ff * HM, rv * HM) for ff, rv in zip(fs, rh)]:
            y = oy + (Y_TOP - yy) * scale
            pts.append((ox + rr * scale, y))
        pts_l = [(ox - rr * scale, oy + (Y_TOP - (Y_TOP - ff * HM)) * scale)
                 for ff, rr in zip(fs, rh)]
        d.line(pts, fill='#1B3E7A', width=3)
        d.line(pts_l, fill='#1B3E7A', width=3)
        # 弦纹：自动密度波谷处画淡线
        for v in M.get('bands', {}).get('valleys', [])[:8]:
            y = oy + v * HM * scale
            rr = float(np.interp(v, fs, rh)) * HM
            d.line([(ox - rr * scale, y), (ox + rr * scale, y)], fill='#9AB4D6', width=1)
    for k, (ox, lab) in enumerate([(260, '正视'), (780, '侧视'), (1300, '俯视')]):
        if k < 2:
            draw_profile(ox, 90)
        else:
            cx, cy = ox, 300
            for rr, alpha in [(rh.max(), '#1B3E7A'), (rh[int(len(rh) * .55)], '#7C9BC8'), (rh[0], '#7C9BC8')]:
                rad = rr * HM * scale
                if n:
                    pts = [(cx + rad * math.sin(2*math.pi*kk/n + math.pi/n),
                            cy - rad * math.cos(2*math.pi*kk/n + math.pi/n)) for kk in range(n)]
                    d.line(pts + [pts[0]], fill=alpha, width=3 if alpha == '#1B3E7A' else 2)
                else:
                    d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad),
                              outline=alpha, width=3 if alpha == '#1B3E7A' else 2)
        d.text((ox - 28, 690), lab, font=fsml, fill='#2A5490')
    d.text((24, 724), '实测：f_max %.3f · H/宽 %.3f · %d 采样点 · %s · %s'
           % (M['diag']['fmax'], M['diag']['H_over_W'], len(fs), M['diag']['kind_cn'],
              ('正%d棱'%n) if n else '旋转体'), font=fsml, fill='#B33B2E')
    c.save(out, quality=90)




# ════════════════════════════════════════════════════════════════
# V13 · 自动棱数检测（正面明暗棱线模板匹配）
# ════════════════════════════════════════════════════════════════
def detect_facets(img, M):
    """棱数建议（不是判定）：多棱器相邻面亮度不同 → 棱线处有竖直阶跃。
       对瓶身做 Sobel-x 列能量，再用「正 n 边形棱线角度模板」做相位扫描。
       真棱器在相位对齐时分数显著高于错位（相位对比度高）；圆瓶/曲线器各相位差不多。
       返回 (suggest_n, confidence, phi0, candidates)。单张正面照无法可靠定 n，
       故提供候选排序 + --n 人工指定，页面内也标注来源。"""
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    ya, yb, cx, rad = M['ya'], M['yb'], M['cx'], M['rad']
    gx = np.abs(cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3))
    E = []
    for lo, hi in [(0.22, 0.48), (0.45, 0.72), (0.70, 0.92)]:
        acc = np.zeros(512, np.float32); cnt = 0
        for yy in range(int(ya + lo*(yb-ya)), int(ya + hi*(yb-ya)), 2):
            rr = max(4.0, float(rad[yy])*0.94); cc = float(cx[yy])
            xl, xr = int(max(0, cc-rr)), int(min(w, cc+rr))
            if xr-xl < 24: continue
            seg = gx[yy, xl:xr]
            seg = np.abs(seg - cv2.GaussianBlur(seg.reshape(1,-1), (0,0), 11).ravel())
            acc += np.abs(cv2.resize(seg.reshape(1,-1), (512,1),
                                    interpolation=cv2.INTER_LINEAR)).ravel()
            cnt += 1
        if cnt: E.append(acc/max(cnt,1))
    if not E: return 0, 0.0, 0.0, {}
    P = np.mean(np.array(E), axis=0)
    P = np.abs(P - cv2.GaussianBlur(P.reshape(1,-1), (0,0), 40).ravel())
    P = P/(P.mean()+1e-6)
    L = len(P); other = float(np.median(P))
    cands = {}
    for n in (4, 6, 8, 10, 12):
        sector = 2*math.pi/n; psc = []
        for phi in np.linspace(0, sector, 17)[:-1]:
            cols = []; k = -n
            while True:
                t = phi + k*sector
                if t > math.pi/2 - 0.02: break
                if -math.pi/2 + 0.02 < t < math.pi/2 - 0.02:
                    cols.append(int((math.sin(t)+1)*0.5*(L-1)))
                k += 1
            if len(cols) < 2: psc.append(0.0); continue
            hit = float(np.mean([P[max(0,c-3):min(L,c+4)].max() for c in cols]))
            psc.append(hit/(other+0.35))
        arr = np.array(psc)
        med = float(np.median(arr[arr>0])) if np.any(arr>0) else 1.0
        contrast = float((arr.max()-med)/(med+1e-6))
        cands['n%d'%n] = dict(score=round(float(arr.max()),4),
                              contrast=round(contrast,4),
                              phi=round(float(np.linspace(0,sector,17)[:-1][int(np.argmax(arr))]),4))
    # 以「相位对比度」为主判据：真棱器对齐/错位差异明显
    ranked = sorted(cands.items(), key=lambda kv: (kv[1]['contrast'], kv[1]['score']), reverse=True)
    top_key, top = ranked[0]
    n = int(top_key[1:]) if top['contrast'] > 0.30 else 0
    conf = float(np.clip((top['contrast']-0.30)/0.55, 0, 1)) if n else 0.0
    # 在 6/8 里给一个「建议」：用于未指定 --n 时的默认棱角档
    s68 = max([(k,v) for k,v in cands.items() if k in ('n6','n8')],
              key=lambda kv: kv[1]['score'])
    suggest = int(s68[0][1:])
    cands['_suggest_6_8'] = suggest
    cands['_ranked'] = [k for k,v in ranked]
    return n, round(conf,3), top['phi'], cands


# ════════════════════════════════════════════════════════════════
# V13 · 正 n 边形横截面 lathe（面恒定法线 + UV 按面分区）
# ════════════════════════════════════════════════════════════════
def lathe_facet(fs, rh, n, bulge=0.0):
    prof = []
    for i, f in enumerate(fs):
        r = float(rh[i])
        if bulge:
            t = max(0.0, 1.0 - abs(f - 0.52) / 0.36)
            r *= 1.0 + bulge * (t * t * (3 - 2 * t))
        prof.append((Y_TOP - f * HM, r * HM))
    cum = [0.0]
    for a, b in zip(prof, prof[1:]):
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    TOT = cum[-1]; ymax, ymin = prof[0][0], prof[-1][0]
    def R_at(y):
        if y >= ymax: return prof[0][1]
        if y <= ymin: return prof[-1][1]
        for a, b in zip(prof, prof[1:]):
            lo, hi = min(a[0], b[0]), max(a[0], b[0])
            if lo <= y <= hi:
                return a[1] + (b[1] - a[1]) * ((y - a[0]) / (b[0] - a[0]))
        return 1.0
    sector, half = 2 * math.pi / n, math.pi / n
    SEGF = SEG if SEG % n == 0 else n * (SEG // n + 1)
    pos, nrm, uv, part = [], [], [], []
    for j, (a, b) in enumerate(zip(prof, prof[1:])):
        v0, v1 = cum[j] / TOT, cum[j + 1] / TOT
        for i in range(SEGF):
            t0, t1 = 2*math.pi*i/SEGF, 2*math.pi*(i+1)/SEGF
            tm = (t0 + t1) * 0.5
            k = int(math.floor((tm + half) / sector))
            nx, nz = math.sin(k*sector), math.cos(k*sector)
            LL = math.sqrt(nx*nx + 0.2025 + nz*nz)
            NN = [nx/LL, 0.45/LL, nz/LL]
            def P(t, y):
                ph = t - k*sector
                rr = R_at(y) * math.cos(half) / max(math.cos(ph), 1e-6)
                return (rr*math.sin(t), y, rr*math.cos(t))
            def U(t):
                return ((k % n) + (t - k*sector + half) / sector) / n
            p00, p10 = P(t0, a[0]), P(t1, a[0])
            p11, p01 = P(t1, b[0]), P(t0, b[0])
            u0, u1 = U(t0), U(t1)
            for px, pu in [(p00,(u0,v0)),(p11,(u1,v1)),(p10,(u1,v0)),
                           (p00,(u0,v0)),(p01,(u0,v1)),(p11,(u1,v1))]:
                pos.extend(px); nrm.extend(NN); uv.extend(pu); part.append(0)
    return dict(pos=pos, nrm=nrm, uv=uv, part=part,
                verts=len(pos)//3, faces=len(pos)//9, n=n, seg=SEGF)


# ════════════════════════════════════════════════════════════════
# V13 · 按面平面展开（每面线性采样，不按圆柱 sin 压缩）
# ════════════════════════════════════════════════════════════════
def unwrap_facet(img, M, n, phi0=0.0, mode='rich'):
    h, w = img.shape[:2]
    ya, yb, cx, rad = M['ya'], M['yb'], M['cx'], M['rad']
    b, g, r = cv2.split(img.astype(np.float32))
    lum = 0.299*r + 0.587*g + 0.114*b
    sector, half = 2*math.pi/n, math.pi/n
    nh = max(2, n // 2)
    cpf = (W // 2) // nh
    HALF = cpf * nh
    whites = np.zeros(H_OUT, np.float32)
    for j in range(H_OUT):
        yy = int(round(ya + j/(H_OUT-1.0)*(yb-ya))); yy = max(ya+1, min(yb-1, yy))
        rr = max(3.0, float(rad[yy])); cc = float(cx[yy])
        xl, xr = int(max(0, cc-rr)), int(min(w, cc+rr))
        whites[j] = max(float(np.percentile(lum[yy, xl:xr], 88)), 120.0) if xr-xl>=8 else 200.0
    whites = cv2.GaussianBlur(whites.reshape(-1,1).astype(np.float32), (1,61), 0).ravel()
    out = np.zeros((H_OUT, HALF, 3), np.float32); dens = np.zeros(H_OUT, np.float32)
    tanh = math.tan(half)
    sgrid = ((np.arange(cpf) + 0.5)/cpf - 0.5) * 2 * tanh
    for j in range(H_OUT):
        f = j/(H_OUT-1.0)
        yy = int(round(ya + f*(yb-ya))); yy = max(ya+1, min(yb-1, yy))
        rr = max(3.0, float(rad[yy])); cc = float(cx[yy]); white = float(whites[j])
        line = np.zeros((HALF,3), np.float32); di = np.zeros(HALF, np.float32)
        for m in range(nh):
            tc = -math.pi/2 + (m+0.5)*sector + phi0
            # 面中心在正面投影里的 x 偏移 + 面内线性坐标（此前漏了前者，
            # 导致四个可见面都采样图像同一段，纹样整圈重复）
            xcen = cc + rr*math.sin(tc)*0.62
            xx = np.clip(np.rint(xcen + rr*math.cos(half)*sgrid).astype(int), 0, w-1)
            li = lum[yy, xx]; bi = b[yy, xx]; gi = g[yy, xx]; ri = r[yy, xx]
            dark = np.clip((white-li)/(white*0.78), 0, 1)
            blue = np.clip((bi-ri-10.0)/62.0, 0, 1) + np.clip((bi-gi-6.0)/90.0, 0, 1)
            ink = np.clip(0.82*dark + 0.95*np.clip(blue,0,1), 0, 1)
            if mode=='calm':
                dark = np.clip((white*1.02-li)/(white*1.02*0.86), 0, 1)
                ink = np.clip(0.72*dark + 0.86*np.clip(blue,0,1), 0, 1)*0.96
            if f < 0.065: ink = ink*(0.30+0.70*(f/0.065))
            line[m*cpf:(m+1)*cpf] = ink_to_rgb(ink); di[m*cpf:(m+1)*cpf] = ink
        out[j] = line; dens[j] = float(di.mean())
    full = np.concatenate([out, out[:, ::-1]], axis=1)
    # 补到 W 列（cpf*nh*2 可能略小于 W）
    if full.shape[1] < W:
        full = np.concatenate([full, np.tile(full[:, -1:], (1, W-full.shape[1], 1))], axis=1)
    cc = full.shape[1]//2
    for dd in range(-10, 11):
        xx = cc+dd; wgt = (1.0-abs(dd)/11.0)*0.35
        full[:,xx] = full[:,xx]*(1-wgt) + (full[:,xx-1]+full[:,xx+1])*0.5*wgt
    rowmean = full.mean(axis=(1,2), keepdims=True)
    full = np.clip(full-(rowmean-rowmean.mean())*0.18, 0, 255)
    seam = float(np.abs(full[:,0]-full[:,-1]).mean())
    inner = float(np.abs(np.diff(full.astype(np.float32), axis=1)).mean())
    return Image.fromarray(np.clip(full,0,255).astype(np.uint8),'RGB'), dict(
        dens=dens, seam=seam, inner=inner, phase=0, n=n, nh=nh, cpf=cpf,
        gradient_ratio=round(seam/max(inner,1e-6),4))


# ════════════════════════════════════════════════════════════════
# 主流程
# ════════════════════════════════════════════════════════════════
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ref', default=os.path.join(ROOT, 'assets', 'references', 'P1_八方梅瓶.jpg'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'v13'))
    ap.add_argument('--n', type=int, default=-1,
                    help='棱数：0=圆瓶 / 4,6,8,10,12；-1=用自动 6/8 建议（不可靠，仅演示）')
    a = ap.parse_args(); OUT = a.out; os.makedirs(OUT, exist_ok=True)
    log('='*64); log('V13 适配器 · 复杂器形突破 | 输入:', a.ref); log('输出:', OUT); log('='*64)
    img = load_ref(a.ref); M = measure(img); dg = M['diag']
    log('\n[A 形] →', dg['kind_cn'])
    log('  %d 采样 | H_px %d | f_max %.4f | H/宽 %.4f | 口r/H %.4f | 多峰 %s %s'
        % (dg['sample_pts'],dg['H_px'],dg['fmax'],dg['H_over_W'],dg['r_mouth'],
           dg['multi_peak'],dg['peak_fs']))
    n_det, conf_det, phi0, fscores = detect_facets(img, M)
    if a.n >= 0:
        nf, conf, source = a.n, 1.0, 'manual(--n)'
        log('  自动建议 %s → 采用手动指定 %s' %
            (('正%d棱'%n_det) if n_det else '旋转体', ('正%d棱'%nf) if nf else '旋转体'))
    else:
        nf = int(fscores.get('_suggest_6_8', 8))
        conf, source = conf_det, 'auto-suggest(6/8, 候选中择优)'
        log('  自动检测 %s（置信 %.3f，仅供建议）→ 采用 6/8 建议 正%d棱'
            % (('正%d棱'%n_det) if n_det else '旋转体', conf_det, nf))
    log('  棱数来源:', source, '| φ0 %.3f' % phi0)
    log('  候选排序:', fscores.get('_ranked'))
    for kk in ('n4','n6','n8','n10','n12'):
        if kk in fscores: log('   %s 得分 %.4f / 相位对比 %.4f'
                              % (kk, fscores[kk]['score'], fscores[kk]['contrast']))

    Ma,_ = lathe(M['fs'], M['rh'], bulge=0.06)
    Mb,_ = lathe(M['fs'], M['rh'], bulge=0.0)
    json.dump({'meiping':Mb}, open(os.path.join(OUT,'适配器_网格.json'),'w'))
    json.dump({'meiping':Ma}, open(os.path.join(OUT,'适配器_网格_v10.json'),'w'))
    write_obj(Mb, os.path.join(OUT,'梅瓶_模型.obj'),'v13_实测圆瓶')
    write_obj(Ma, os.path.join(OUT,'梅瓶_v10.obj'),'v13_饱满圆瓶')
    rich,ir = unwrap(img,M,'rich'); calm,ic = unwrap(img,M,'calm')
    rich.save(os.path.join(OUT,'母本_磁吸.jpg'),quality=91)
    calm.save(os.path.join(OUT,'母本_原图展开.jpg'),quality=91)
    log('\n[B 圆瓶] 圆柱反投影 → 端点差 %.2f' % ir['seam'])

    Fg=None
    if nf:
        Fg = lathe_facet(M['fs'], M['rh'], nf, 0.0)
        json.dump({'meiping':Fg}, open(os.path.join(OUT,'适配器_网格_v13f.json'),'w'))
        write_obj(Fg, os.path.join(OUT,'梅瓶_棱角.obj'),'v13_正%d棱'%nf)
        frich,ifr = unwrap_facet(img,M,nf,phi0,'rich')
        fcalm,ifc = unwrap_facet(img,M,nf,phi0,'calm')
        frich.save(os.path.join(OUT,'母本_棱角_饱满.jpg'),quality=91)
        fcalm.save(os.path.join(OUT,'母本_棱角_校准.jpg'),quality=91)
        log('[B 棱角] 按面平面展开 → %d 面 / 可见 %d 面 / 每面 %d 列 | 端点差 %.2f'
            % (nf,ifr['nh'],ifr['cpf'],ifr['seam']))
        log('  棱角网格 %d 顶点 / SEG %d（棱落在段边界）' % (Fg['verts'],Fg['seg']))
    else:
        import shutil
        shutil.copyfile(os.path.join(OUT,'适配器_网格.json'), os.path.join(OUT,'适配器_网格_v13f.json'))
        shutil.copyfile(os.path.join(OUT,'梅瓶_模型.obj'), os.path.join(OUT,'梅瓶_棱角.obj'))
        rich.save(os.path.join(OUT,'母本_棱角_饱满.jpg'),quality=91)
        calm.save(os.path.join(OUT,'母本_棱角_校准.jpg'),quality=91)
        ifr = dict(nh=0,cpf=0,seam=ir['seam'])
        log('[B 棱角] 未检出棱，第四档回退圆瓶资产')

    vg={}
    for src,skn,con in [('母本_磁吸.jpg','素描_v10.svg','上色_v10.svg'),
                        ('母本_原图展开.jpg','素描_缠枝莲.svg','上色_缠枝莲.svg'),
                        ('母本_棱角_饱满.jpg','素描_棱角.svg','上色_棱角.svg'),
                        ('母本_棱角_校准.jpg','素描_棱角_校准.svg','上色_棱角_校准.svg')]:
        sk,co,np_,nf_ = vectorize(os.path.join(OUT,src),src)
        open(os.path.join(OUT,skn),'w',encoding='utf-8').write(sk)
        open(os.path.join(OUT,con),'w',encoding='utf-8').write(co)
        vg[src]=(np_,nf_); log('  %s → %d path / %d 分水晕'%(src,np_,nf_))
    bands = bands_from_density(ir['dens']); M['bands']=bands
    make_sheet(M,img,os.path.join(OUT,'三视设计线稿.jpg'),nf)
    if nf: make_sheet(M,img,os.path.join(OUT,'三视设计线稿_圆.jpg'),0)
    else:  import shutil; shutil.copyfile(os.path.join(OUT,'三视设计线稿.jpg'),
                                          os.path.join(OUT,'三视设计线稿_圆.jpg'))
    rich.save(os.path.join(OUT,'成品_缠枝菊.jpg'),quality=90)

    diag=Image.new('RGB',(1560,1020),'#EDE7D6'); dd=ImageDraw.Draw(diag)
    dd.text((22,8),'V13 适配器诊断板 · 复杂器形突破',font=font(27),fill='#2B2620')
    diag.paste(ImageOps_fit(Image.open(a.ref).convert('RGB'),(420,620)),(22,60))
    ov=img.copy(); ov[M['body']>0]=ov[M['body']>0]*.72+np.array([30,60,130])*.28
    diag.paste(ImageOps_fit(Image.fromarray(cv2.cvtColor(ov.astype(np.uint8),cv2.COLOR_BGR2RGB)),(420,620)),(462,60))
    cv_=Image.new('RGB',(420,260),'#FFFDF7'); cd=ImageDraw.Draw(cv_)
    cd.rectangle((40,20,400,220),outline='#9A8F79')
    fs,rh=M['fs'],M['rh']; mx=max(rh)
    cd.line([(40+f*360,220-(r/mx)*180) for f,r in zip(fs,rh)],fill='#2A5490',width=3)
    for pf in dg['peak_fs']:
        cd.line([(40+pf*360,20),(40+pf*360,220)],fill='#D8B0A8',width=2)
    cd.text((46,228),'r(f) %d 点 · 峰 %s'%(len(fs),dg['peak_fs']),font=font(14),fill='#2B2620')
    diag.paste(cv_,(22,700))
    dn=Image.new('RGB',(420,260),'#FFFDF7'); dnd=ImageDraw.Draw(dn)
    dnd.rectangle((40,20,400,220),outline='#9A8F79')
    sm=np.array(bands['smooth']); sm=sm/max(sm.max(),1e-6)
    dnd.line([(40+i/(len(sm)-1)*360,220-float(v)*180) for i,v in enumerate(sm)],fill='#B33B2E',width=2)
    dnd.text((46,228),'青料密度 · 自动分层',font=font(14),fill='#2B2620'); diag.paste(dn,(462,700))
    diag.paste(ImageOps_fit(rich,(620,300)),(902,60))
    dd.text((902,372),'圆柱反投影（圆瓶档）',font=font(14),fill='#2B2620')
    diag.paste(ImageOps_fit(Image.open(os.path.join(OUT,'母本_棱角_饱满.jpg')),(620,300)),(902,410))
    dd.text((902,722),'按面平面展开（%s）'%(('正%d棱'%nf) if nf else '回退圆瓶'),font=font(14),fill='#2B2620')
    dd.text((22,978),'%d 采样 | %s | 棱 %s 置信 %.3f | 端点差 %.2f | 顶点 %d'
            %(dg['sample_pts'],dg['kind_cn'],('正%d棱'%nf) if nf else '旋转体',conf,
              ir['seam'],Mb['verts']),font=font(15),fill='#B33B2E')
    diag.save(os.path.join(OUT,'适配器_诊断板.png'))

    meta=dict(ref=os.path.basename(a.ref),diag=dg,
        bands=dict(peaks=bands['peaks'],valleys=bands['valleys']),
        facet=dict(n=nf,confidence=conf,source=source,detected=n_det,
                   phi0=phi0,scores=fscores,
                   nh=ifr.get('nh',0),cpf=ifr.get('cpf',0)),
        rich=dict(phase=ir['phase'],gradient_ratio=ir['gradient_ratio'],seam=ir['seam']),
        calm=dict(phase=ic['phase'],gradient_ratio=ic['gradient_ratio']),
        verts=dict(round=Mb['verts'],bulge=Ma['verts'],
                   facet=Fg['verts'] if Fg else Mb['verts'],
                   facet_seg=Fg['seg'] if Fg else SEG),
        vector_paths=dict(v10=vg['母本_磁吸.jpg'][0],v11=vg['母本_原图展开.jpg'][0],
                          facet=vg['母本_棱角_饱满.jpg'][0]),
        W=W,H=H_OUT,seg=SEG)
    json.dump(meta,open(os.path.join(OUT,'适配实测.json'),'w',encoding='utf-8'),
              ensure_ascii=False,indent=2)
    log('\n✅ V13 适配完成 →',OUT); return meta


def ImageOps_fit(im, box):
    from PIL import ImageOps
    return ImageOps.contain(im, box, Image.LANCZOS)


if __name__ == '__main__':
    main()

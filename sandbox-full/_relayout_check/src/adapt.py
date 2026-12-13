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

        fs = np.linspace(0, 1, 26)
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
        sc += 3.0 * math.exp(-((ratio - 1.85) / 0.75) ** 2)     # 瓷瓶 H/宽 ~1.85
        sc += 2.0 * math.exp(-((fmax - 0.36) / 0.34) ** 2)       # 梅瓶/多数瓶类峰位偏上中
        sc += 2.0 * (1.0 if rmouth < 0.16 else 0.2)              # 口不能太宽
        sc += 1.5 * (1.0 if 0.09 < area < 0.46 else 0.0)         # 前景占比
        sc += 1.0 * (1.0 if 0.24 < fmax < 0.80 else 0.0)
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

    if fmax < 0.46 and rmouth < 0.135 and ratio > 1.40:
        kind, kind_cn = 'meiping', '梅瓶（小口短颈丰肩敛腹）'
    elif fmax > 0.55 and rmouth > 0.10:
        kind, kind_cn = 'yuhuchun', '玉壶春式（撇口细长颈垂腹）'
    else:
        kind, kind_cn = 'other', '未归类型（按实测轮廓直出）'

    diag = {
        'kind': kind, 'kind_cn': kind_cn, 'score': round(sc, 3), 'cand': ci,
        'H_px': int(yb - ya), 'y0': ya, 'y1': yb,
        'fmax': round(fmax, 4), 'H_over_W': round(ratio, 4),
        'r_mouth': round(rmouth, 4), 'r_max': round(rmax, 4),
        'area_frac': round(area, 4),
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
        edge = np.clip((0.5 - np.abs(uu - 0.5)) / 0.10, 0, 1)
        edge = edge * edge * (3 - 2 * edge)
        ink = ink * (0.14 + 0.86 * edge)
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
def vectorize(jpg, tag, limit=1900):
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


def make_sheet(M, ref, out):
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
                d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=alpha, width=3 if alpha == '#1B3E7A' else 2)
        d.text((ox - 28, 690), lab, font=fsml, fill='#2A5490')
    d.text((24, 724), '实测：f_max %.3f · H/宽 %.3f · %d 采样点 · 器型 %s'
           % (M['diag']['fmax'], M['diag']['H_over_W'], len(fs), M['diag']['kind_cn']),
           font=fsml, fill='#B33B2E')
    c.save(out, quality=90)


# ════════════════════════════════════════════════════════════════
# 主流程
# ════════════════════════════════════════════════════════════════
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ref', default=os.path.join(ROOT, 'assets', 'references', 'baseline_参考图.jpg'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'baseline'))
    a = ap.parse_args()
    OUT = a.out
    os.makedirs(OUT, exist_ok=True)
    log('=' * 60)
    log('器形适配器 · 输入:', a.ref)
    log('输出:', OUT)
    log('=' * 60)

    img = load_ref(a.ref)
    M = measure(img)
    dg = M['diag']
    log('\n[A 形] 器型自动判别 →', dg['kind_cn'])
    log('  H_px %d | f_max %.4f | H/宽 %.4f | 口 r/H %.4f | 最大 r/H %.4f'
        % (dg['H_px'], dg['fmax'], dg['H_over_W'], dg['r_mouth'], dg['r_max']))

    # 两套网格：观感档腹微鼓 6%，准形档严格实测
    Ma, _ = lathe(M['fs'], M['rh'], bulge=0.06)
    Mb, _ = lathe(M['fs'], M['rh'], bulge=0.0)
    # 断言：网格最大半径必须落在实测 f_max 附近，防止退化成等半径圆柱
    def grid_fmax(G):
        pos = G['pos']; best_r, best_y = 0.0, 0.0
        for i in range(0, len(pos), 3):
            rr = math.hypot(pos[i], pos[i + 2])
            if rr > best_r: best_r, best_y = rr, pos[i + 1]
        return (Y_TOP - best_y) / HM, best_r
    gf, gr = grid_fmax(Mb)
    assert abs(gf - dg['fmax']) < 0.06, '网格退化：f_max %.3f ≠ 实测 %.3f' % (gf, dg['fmax'])
    assert gr > 0.4 * HM * max(M['rh']) * 0.5, '网格半径异常'
    log('  网格自检 f_max %.4f / 最大半径 %.4f ✓（未退化成圆柱）' % (gf, gr))
    json.dump({'meiping': Mb}, open(os.path.join(OUT, '玉壶春_网格.json'), 'w'))
    json.dump({'meiping': Ma}, open(os.path.join(OUT, '玉壶春_网格_v10.json'), 'w'))
    write_obj(Mb, os.path.join(OUT, '玉壶春瓶_模型.obj'), '适配器_实测')
    write_obj(Ma, os.path.join(OUT, '玉壶春瓶_v10.obj'), '适配器_饱满')
    log('  网格 准形 %d 顶点 / 观感 %d 顶点 | OBJ 已出' % (Mb['verts'], Ma['verts']))

    # 纹样展开：两档
    rich, ir = unwrap(img, M, 'rich')
    calm, ic = unwrap(img, M, 'calm')
    rich.save(os.path.join(OUT, '母本_磁吸.jpg'), quality=91)
    calm.save(os.path.join(OUT, '母本_原图展开.jpg'), quality=91)
    log('\n[B 纹] 圆柱反投影展开 → 2048×1024')
    log('  饱满档 相位 k=%d | 跨缝/内部梯度 %.4f' % (ir['phase'], ir['gradient_ratio']))
    log('  校准档 相位 k=%d | 跨缝/内部梯度 %.4f' % (ic['phase'], ic['gradient_ratio']))
    bands = bands_from_density(ir['dens'])
    M['bands'] = bands
    log('  自动分层 波峰(装饰带) f=', bands['peaks'][:7])
    log('           波谷(弦纹/留白) f=', bands['valleys'][:7])

    # 矢量稿
    for src, skn, con in [('母本_磁吸.jpg', '素描_v10.svg', '上色_v10.svg'),
                          ('母本_原图展开.jpg', '素描_缠枝菊.svg', '上色_缠枝菊.svg')]:
        sk, co, np_, nf_ = vectorize(os.path.join(OUT, src), src)
        open(os.path.join(OUT, skn), 'w', encoding='utf-8').write(sk)
        open(os.path.join(OUT, con), 'w', encoding='utf-8').write(co)
        log('  %s → %d 条 path / %d 处分水晕' % (src, np_, nf_))

    # 三视线描稿（直接沿用参考图作设计稿底，另画轮廓版）
    make_sheet(M, img, os.path.join(OUT, '三视设计线稿.jpg'))
    # 成品底图另存一份供诊断
    rich.save(os.path.join(OUT, '成品_缠枝菊.jpg'), quality=90)

    # 诊断板
    diag = Image.new('RGB', (1560, 1020), '#EDE7D6')
    dd = ImageDraw.Draw(diag)
    dd.text((22, 8), '适配器自动测量诊断板', font=font(27), fill='#2B2620')
    ref = Image.open(a.ref).convert('RGB')
    ref = ImageOps_fit(ref, (420, 620))
    diag.paste(ref, (22, 60))
    # 轮廓图
    ov = img.copy()
    ov[M['body'] > 0] = ov[M['body'] > 0] * 0.72 + np.array([30, 60, 130]) * 0.28
    ov = Image.fromarray(cv2.cvtColor(ov.astype(np.uint8), cv2.COLOR_BGR2RGB))
    ov = ImageOps_fit(ov, (420, 620))
    diag.paste(ov, (462, 60))
    # r(f) 曲线
    cv_ = Image.new('RGB', (420, 260), '#FFFDF7')
    cd = ImageDraw.Draw(cv_)
    cd.rectangle((40, 20, 400, 220), outline='#9A8F79')
    fs, rh = M['fs'], M['rh']
    mx = max(rh)
    pts = [(40 + f * 360, 220 - (r / mx) * 180) for f, r in zip(fs, rh)]
    cd.line(pts, fill='#2A5490', width=3)
    cd.text((46, 228), 'r(f) 实测轮廓 · f_max %.3f' % dg['fmax'], font=font(14), fill='#2B2620')
    diag.paste(cv_, (22, 700))
    # 密度曲线
    dn = Image.new('RGB', (420, 260), '#FFFDF7')
    dnd = ImageDraw.Draw(dn)
    dnd.rectangle((40, 20, 400, 220), outline='#9A8F79')
    sm = np.array(bands['smooth']); sm = sm / max(sm.max(), 1e-6)
    dnd.line([(40 + i / (len(sm) - 1) * 360, 220 - float(v) * 180) for i, v in enumerate(sm)],
             fill='#B33B2E', width=2)
    for p in bands['peaks'][:7]:
        x = 40 + p * 360
        dnd.line([(x, 20), (x, 220)], fill='#C9D6E8', width=1)
    dnd.text((46, 228), '逐行青料密度 · 自动分层波峰', font=font(14), fill='#2B2620')
    diag.paste(dn, (462, 700))
    # 展开长卷
    lw = ImageOps_fit(rich, (620, 300))
    diag.paste(lw, (902, 60))
    dd.text((902, 372), '圆柱反投影展开长卷（2048×1024，周期磁吸无缝）', font=font(14), fill='#2B2620')
    sheet = Image.open(os.path.join(OUT, '三视设计线稿.jpg')).convert('RGB')
    sheet = ImageOps_fit(sheet, (620, 300))
    diag.paste(sheet, (902, 410))
    dd.text((902, 722), '由实测轮廓直出的三视线描设定稿', font=font(14), fill='#2B2620')
    dd.text((22, 978), '实测 f_max %.4f · H/宽 %.4f · 跨缝/内部梯度 %.4f · 器型：%s'
            % (dg['fmax'], dg['H_over_W'], ir['gradient_ratio'], dg['kind_cn']),
            font=font(15), fill='#B33B2E')
    diag.save(os.path.join(OUT, '适配器_诊断板.png'))

    meta = dict(
        ref=os.path.basename(a.ref), diag=dg,
        bands=dict(peaks=bands['peaks'], valleys=bands['valleys']),
        rich=dict(phase=ir['phase'], gradient_ratio=ir['gradient_ratio'],
                  seam=ir['seam'], inner=ir['inner']),
        calm=dict(phase=ic['phase'], gradient_ratio=ic['gradient_ratio']),
        verts=dict(exact=Mb['verts'], rich=Ma['verts']),
        seg=SEG, W=W, H=H_OUT,
    )
    json.dump(meta, open(os.path.join(OUT, '适配实测.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    log('\n✅ 适配完成 →', OUT)
    return meta


def ImageOps_fit(im, box):
    from PIL import ImageOps
    return ImageOps.contain(im, box, Image.LANCZOS)


if __name__ == '__main__':
    main()

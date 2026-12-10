"""青料：照片 → 柱面反投影 → 整圈贴图（圆柱版 / 按面版）。

来源：`src/adapt_v13.py` 的 `ink_to_rgb` / `unwrap` / `unwrap_facet`。搬运时不动运算，
只把模块全局 `W / H_OUT` 改成显式参数，另把「侧缘渐隐宽度」「折点羽化强度」提成
关键字参数 —— 这两处正是 adapt.py 与 adapt_v13.py 两份实现分岔的地方。

分岔的由来（已修）：
    adapt.py 侧缘渐隐用 0.10 宽、底值 0.14，且没有折点羽化。镜像拼接后两侧缘的
    渐隐被复制两次，在 u=0.5 处显出一条浅白竖带 —— 即用户截图里圈出的那条缝。
    adapt_v13 用 0.04 宽、底值 0.45，并在 u=0.5±14 列做邻列混合，缝才平掉。
现在两处都走这份内核，默认取修好的口径。
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

__all__ = ['STOPS', 'ink_to_rgb', 'half_cylinder_unwrap', 'facet_unwrap']

# 冷白釉 → 深钴蓝五档
STOPS = np.array([
    [247, 250, 248],
    [210, 226, 241],
    [132, 174, 220],
    [58, 106, 178],
    [16, 46, 108],
], float)

W_DEF, H_DEF = 2048, 1024


def ink_to_rgb(t):
    """青料浓度（0 白釉 → 1 深钴）→ RGB。"""
    t = np.clip(t, 0, 1) * 4.0
    i = np.clip(np.floor(t).astype(int), 0, 3)
    a = (t - i)[..., None]
    return STOPS[i] * (1 - a) + STOPS[i + 1] * a


def _blue(b, g, r):
    """青蓝偏色：蓝超红的量 + 蓝超绿的量，各归一后相加。"""
    v = np.clip((b - r - 10.0) / 62.0, 0, 1) + np.clip((b - g - 6.0) / 90.0, 0, 1)
    return np.clip(v, 0, 1)


def _ink(lum, blue, white):
    """浓档：白釉基准压暗 + 青蓝偏色加权。"""
    dark = np.clip((white - lum) / (white * 0.78), 0, 1)
    return np.clip(0.82 * dark + 0.95 * blue, 0, 1)


def _ink_calm(lum, blue, white):
    """校准档：平场更强（white×1.02、分母 0.86）、青料略收（0.96）。

    照旧实现：这一档**不乘侧缘渐隐**（原代码在渐隐之后整体覆盖 ink）。
    换成别的顺序会改动已交付的 `母本_原图展开.jpg`，故保持原样。
    """
    w2 = white * 1.02
    dark = np.clip((w2 - lum) / (w2 * 0.86), 0, 1)
    return np.clip(0.72 * dark + 0.86 * blue, 0, 1) * 0.96


def _whites(lum, M, H_OUT):
    """逐行白釉基准：取该行瓶身横向 88 分位，再沿 v 长尺度平滑。

    不平滑的话逐行基准跳变会在展开图上留水平波纹。
    """
    ya, yb = M['ya'], M['yb']
    rad, cx = M['rad'], M['cx']
    w = lum.shape[1]
    out = np.zeros(H_OUT, np.float32)
    for j in range(H_OUT):
        yy = int(round(ya + j / (H_OUT - 1.0) * (yb - ya)))
        yy = max(ya + 1, min(yb - 1, yy))
        rr = max(3.0, float(rad[yy]))
        cc = float(cx[yy])
        xl, xr = int(max(0, cc - rr)), int(min(w, cc + rr))
        out[j] = max(float(np.percentile(lum[yy, xl:xr], 88)), 120.0) if xr - xl >= 8 else 200.0
    import cv2
    return cv2.GaussianBlur(out.reshape(-1, 1), (1, 61), 0).ravel()


def half_cylinder_unwrap(img, M, mode='rich', W=W_DEF, H_OUT=H_DEF,
                         edge_soft=0.04, edge_base=0.45,
                         seam_feather=0.62, seam_span=14):
    """可见半圈圆柱反投影 → 逐行平场 → 青料重着色 → 镜像成整圈。

    u→θ→x 用 sin 反投影（`x = cx + r·sinθ`），所以侧缘透视压缩最重，靠 edge 渐隐压住。
    镜像后折点落在 u=0.5（90°/270° 侧缘），正面看不到。
    """
    h, w = img.shape[:2]
    ya, yb, cx, rad = M['ya'], M['yb'], M['cx'], M['rad']
    b, g, r = cv2_split(img)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    HALF = W // 2
    out = np.zeros((H_OUT, HALF, 3), np.float32)
    dens = np.zeros(H_OUT, np.float32)
    whites = _whites(lum, M, H_OUT)
    uu = (np.arange(HALF) + 0.5) / HALF
    theta = (uu - 0.5) * math.pi
    # 侧缘渐隐：硬折在 90° 会在边缘拉出横条，先压到白釉留白再随 u 回满
    edge = np.clip((0.5 - np.abs(uu - 0.5)) / edge_soft, 0, 1)
    edge = edge * edge * (3 - 2 * edge)

    for j in range(H_OUT):
        f = j / (H_OUT - 1.0)
        yy = int(round(ya + f * (yb - ya)))
        yy = max(ya + 1, min(yb - 1, yy))
        rr = max(3.0, float(rad[yy]))
        ccx = float(cx[yy])
        xl = int(max(0, ccx - rr))
        xr = int(min(w, ccx + rr))
        if xr - xl < 8:
            continue
        xx = np.clip(np.rint(ccx + rr * np.sin(theta)).astype(int), xl, xr - 1)
        li, bi, gi, ri = lum[yy, xx], b[yy, xx], g[yy, xx], r[yy, xx]
        blue = _blue(bi, gi, ri)
        white = float(whites[j])
        ink = _ink(li, blue, white) * (edge_base + (1 - edge_base) * edge)
        if mode == 'calm':
            ink = _ink_calm(li, blue, white)
        if f < 0.065:                       # 口沿内壁：渐弱回白釉，只留细弦纹
            ink = ink * (0.30 + 0.70 * (f / 0.065))
        out[j] = ink_to_rgb(ink)
        dens[j] = float(ink.mean())

    full = np.concatenate([out, out[:, ::-1]], axis=1)
    # 折点羽化：镜像把侧缘渐隐复制两次，满铺纹样上会显出白竖带；
    # 在 u=0.5±seam_span 列做邻列混合填平谷底，端点列不动，REPEAT 仍不跳。
    cc = W // 2
    for dd in range(-seam_span, seam_span + 1):
        xx = cc + dd
        wgt = (1.0 - abs(dd) / (seam_span + 1.0)) * seam_feather
        full[:, xx] = full[:, xx] * (1 - wgt) + (full[:, xx - 1] + full[:, xx + 1]) * 0.5 * wgt
    rowmean = full.mean(axis=(1, 2), keepdims=True)
    full = np.clip(full - (rowmean - rowmean.mean()) * 0.18, 0, 255)

    half = full[:, :HALF].astype(np.float32)
    e = np.abs(np.diff(half, axis=1)).mean(axis=(0, 2))
    e = np.concatenate([e, [np.abs(half[:, 0] - half[:, -1]).mean()]])
    seam = float(np.abs(full[:, 0] - full[:, -1]).mean())
    inner = float(np.abs(np.diff(full.astype(np.float32), axis=1)).mean())
    img_out = Image.fromarray(np.clip(full, 0, 255).astype(np.uint8), 'RGB')
    return img_out, dict(dens=dens, seam=seam, inner=inner, phase=0,
                         col_energy_min=round(float(e.min()), 4),
                         gradient_ratio=round(seam / max(inner, 1e-6), 4))


def facet_unwrap(img, M, n, phi0=0.0, mode='rich', W=W_DEF, H_OUT=H_DEF,
                 feather=0.35, feather_span=10):
    """按面平面展开：每面线性采样，不按圆柱 sin 压缩 —— 正 n 棱器的面本来是平的。

    每面中心的 x 偏移必须带上（`cx + r·sinθ_center·0.62`），否则几个可见面都
    采到图像同一段，整圈纹样重复。
    """
    h, w = img.shape[:2]
    ya, yb, cx, rad = M['ya'], M['yb'], M['cx'], M['rad']
    b, g, r = cv2_split(img)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sector, half = 2 * math.pi / n, math.pi / n
    nh = max(2, n // 2)
    cpf = (W // 2) // nh
    HALF = cpf * nh
    whites = _whites(lum, M, H_OUT)
    out = np.zeros((H_OUT, HALF, 3), np.float32)
    dens = np.zeros(H_OUT, np.float32)
    tanh = math.tan(half)
    sgrid = ((np.arange(cpf) + 0.5) / cpf - 0.5) * 2 * tanh      # 面内线性弧长坐标

    for j in range(H_OUT):
        f = j / (H_OUT - 1.0)
        yy = int(round(ya + f * (yb - ya)))
        yy = max(ya + 1, min(yb - 1, yy))
        rr = max(3.0, float(rad[yy]))
        cc = float(cx[yy])
        white = float(whites[j])
        line = np.zeros((HALF, 3), np.float32)
        di = np.zeros(HALF, np.float32)
        for m in range(nh):
            tc = -math.pi / 2 + (m + 0.5) * sector + phi0
            xcen = cc + rr * math.sin(tc) * 0.62
            xx = np.clip(np.rint(xcen + rr * math.cos(half) * sgrid).astype(int), 0, w - 1)
            li, bi, gi, ri = lum[yy, xx], b[yy, xx], g[yy, xx], r[yy, xx]
            blue = _blue(bi, gi, ri)
            ink = _ink(li, blue, white)
            if mode == 'calm':
                ink = _ink_calm(li, blue, white)
            if f < 0.065:
                ink = ink * (0.30 + 0.70 * (f / 0.065))
            line[m * cpf:(m + 1) * cpf] = ink_to_rgb(ink)
            di[m * cpf:(m + 1) * cpf] = ink
        out[j] = line
        dens[j] = float(di.mean())

    full = np.concatenate([out, out[:, ::-1]], axis=1)
    if full.shape[1] < W:                    # cpf*nh*2 可能略小于 W
        full = np.concatenate(
            [full, np.tile(full[:, -1:], (1, W - full.shape[1], 1))], axis=1)
    cc = full.shape[1] // 2
    for dd in range(-feather_span, feather_span + 1):
        xx = cc + dd
        wgt = (1.0 - abs(dd) / (feather_span + 1.0)) * feather
        full[:, xx] = full[:, xx] * (1 - wgt) + (full[:, xx - 1] + full[:, xx + 1]) * 0.5 * wgt
    rowmean = full.mean(axis=(1, 2), keepdims=True)
    full = np.clip(full - (rowmean - rowmean.mean()) * 0.18, 0, 255)
    seam = float(np.abs(full[:, 0] - full[:, -1]).mean())
    inner = float(np.abs(np.diff(full.astype(np.float32), axis=1)).mean())
    return Image.fromarray(np.clip(full, 0, 255).astype(np.uint8), 'RGB'), dict(
        dens=dens, seam=seam, inner=inner, phase=0, n=n, nh=nh, cpf=cpf,
        gradient_ratio=round(seam / max(inner, 1e-6), 4))


def cv2_split(img):
    import cv2
    return cv2.split(img.astype(np.float32))
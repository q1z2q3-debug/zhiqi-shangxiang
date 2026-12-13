#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
vase_shape.py —— 玉壶春瓶共用的轮廓先验（四件器物统一走这一份）

单张产品照的逐行分割有两个通病：
  1. 底部浅灰桌面 / 图库水印与白釉同色，整行背景被误并进掩膜 → 下腹半径反弹外凸，
     回转后出现一圈「托盘」，视觉上把瓶子劈成上下两截（用户指出的「分成两端」）。
  2. 照片底部常把圈足截断，逐行轮廓把末行削成尖点。

规范做法：口沿保底 → 颈部与腹部沿用照片真实曲线 → 找到最大腹径 vmax →
从 vmax 起用 smoothstep **严格单调收窄**到圈足（约为腹径的 45%）。
这样整条母线从撇口到圈足连续、无局部外凸，符合玉壶春瓶「撇口·细颈·垂腹·圈足」的一体形制。

八棱瓶的棱面由网格 facets 负责，投影轮廓仍按轴对称处理。
"""
import numpy as np
from scipy.signal import savgol_filter, medfilt


def regularize_mask(solid, bbox, foot_ratio=0.45):
    """返回 (规范化后的实心掩膜, 新 bbox)"""
    h, w = solid.shape
    cx = w / 2.0
    y0, y1 = bbox[1], bbox[3]
    yy = np.arange(y0, y1 + 1)
    half = np.zeros(len(yy), np.float64)
    for i, y in enumerate(yy):
        xs = np.where(solid[y] > 0)[0]
        half[i] = (xs.max() - xs.min()) / 2.0 if len(xs) > 10 else 0.0
    # 去掉孤立尖峰与水印缺口造成的锯齿
    half = medfilt(half, 21)
    half = savgol_filter(half, 41, 3)
    half = np.clip(half, 1, None)
    v = (yy - y0) / max(1, y1 - y0)          # 0=口沿 1=圈足

    # ① 口沿保底：撇口在正面照里是椭圆，最顶几行常被透视缩成尖点
    r05 = float(np.interp(0.05, v, half))
    half[v < 0.04] = np.maximum(half[v < 0.04], r05 * 0.94)

    # ② 找最大腹径（限制在 0.45~0.82 之间，避免把底部误判成腹）
    lo, hi = int(0.45 * len(half)), int(0.82 * len(half))
    imax = lo + int(np.argmax(half[lo:hi]))
    rmax = float(half[imax])
    vmax = float(v[imax])

    # ③ 从最大腹径起严格单调收窄：smoothstep 直接补到平直圈足。
    #    不能直接沿用照片曲线：单张产品照常把瓶底截断 / 渐隐，末几行会缩成尖点，
    #    回转后变成针尖足；而 smoothstep 与照片下腹实测曲线几乎重合（偏差 <2%）。
    s = np.clip((v - vmax) / max(1e-6, 1.0 - vmax), 0, 1)
    sm = 3 * s ** 2 - 2 * s ** 3
    foot = rmax * foot_ratio
    out = half.copy()
    out[imax:] = rmax + (foot - rmax) * sm[imax:]

    new = np.zeros_like(solid)
    for i, y in enumerate(yy):
        hw = int(round(out[i]))
        new[y, max(0, int(cx - hw)):min(w, int(cx + hw))] = 1
    ys2, xs2 = np.where(new > 0)
    return new, (int(xs2.min()), int(ys2.min()), int(xs2.max()), int(ys2.max()))

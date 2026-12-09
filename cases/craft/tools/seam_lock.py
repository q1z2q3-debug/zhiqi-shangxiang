#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
seam_lock.py —— 180° 周期平移锁定（非镜像）

审核发现的两个真实问题：
  1. 四件玉壶春瓶贴图是 [A|A] 拼接，只锁了整幅首尾列，A 的尾与 A 的首不同，
     导致 u=0.5（正面半周交界）出现 42~59 的单列断口 —— 转到这里会看到一条竖缝。
  2. 彩陶贴图叠加了随机「岁月剥落斑驳」，左右半因此不是严格 180° 平移重复，
     周期 SSIM 只有 0.71；著录约束要求正面半周 = 一个完整周期（180° 平移重复）。

统一修法：先把左半 A 做「首尾同相」窄带羽化，再整幅改为 [A|A] 平移重复，
首尾列锁同相。这样 ±90° 柱面压扁边界、u=0.5 半周交界、u=0/1 首尾三处都连续，
且严格 180° 周期、无镜像轴、不硬造细节。
"""
import numpy as np


def cyclic_lock(A, F=64, end_color=None):
    """让一段的首尾**都渐变到同一个中间色**，端点自然相等且各自与邻列连续。

    不再做任何「把某列硬拷成另一列」的锁定：那种写法只是把断口在
    x=W/2-2 ↔ x=W/2 之间来回搬（实测孤立列差 34~48），竖缝始终在。
    这里两端分别向同一个端点色线性淡出：
      A[0] = A[-1] = end_color，A[1] / A[-2] 也都接近它，
    因此 [A|A] 拼接、首尾 wrap、±90° 压扁边界三处同时平滑。

    end_color 传入地色时，纹样在 ±90° 柱面压扁边界自然淡出，
    符合「±90° 不硬造细节」的著录口径；不传则取原首尾均值。
    """
    A = A.astype(np.float32)
    t = np.linspace(0, 1, F)[None, :]
    if A.ndim == 3:
        t = t[:, :, None]
    a, b = A[:, :F].copy(), A[:, -F:].copy()
    if end_color is None:
        mid = 0.5 * (a[:, :1] + b[:, -1:])
    else:
        mid = np.asarray(end_color, np.float32).reshape(1, 1, 3)
    A[:, :F] = mid * (1 - t) + a * t
    A[:, -F:] = b * t[:, ::-1] + mid * (1 - t[:, ::-1])
    return A


def lock_180(band, F=64):
    """整幅贴图改为严格 180° 平移重复，并消除半周拼接单列断口"""
    b = np.asarray(band, np.float32)
    H, W = b.shape[:2]
    assert W % 2 == 0, "贴图宽度必须为偶数才能做 180° 平移"
    h = W // 2
    # 端点色取该器物地色：纹样在 ±90° 压扁边界淡出，不硬造细节也不留竖缝
    ground = np.median(b[:, :8].reshape(-1, 3), axis=0)
    A = cyclic_lock(b[:, :h].copy(), F=F, end_color=ground)
    out = np.concatenate([A, A], axis=1)
    return np.clip(out, 0, 255).astype(np.uint8)

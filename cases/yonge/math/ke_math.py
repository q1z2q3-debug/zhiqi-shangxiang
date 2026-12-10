# -*- coding: utf-8 -*-
"""咏鹅梅瓶 · 数理版纹样（v3）

全部纹样由解析函数生成，坐标是柱面 (θ, v)：
    每一笔先以 mm 记物理尺寸，再按 θ = x / r(v) 折成角度，
    所以同一片叶子在细颈与丰腹是同一物理宽度，上器不会被等角展开拉歪。

关键函数
    r_ay(v)                 剖面半径（build.PROFILE 的 Catmull-Rom）
    leaf()                  尖叶：w(t)=wmax·sin(π/2·(1−t))^p，底宽顶尖
    云肩  下缘 v(u)=v0+d·sin(πu)^0.8，单瓣下垂，逐格拼接不自交
    海水  逐列圆弧浪头 + 摆线尾巴
    荷叶  ρ(φ)=R(1+0.06cos7φ)
    荷花  七瓣，瓣宽 w(u)=R·0.30·sin(πu)^0.6
    鹅    单条闭合路径：超椭圆身 + 三次贝塞尔曲项 + 三角喙 + 尾翘

    python3 src/ke_math.py
"""
import os
import sys
import math

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build as B

ROOT = B.ROOT
REF = B.REF          # 生成的面板与母本同放 cases/yonge/ref/

W, H = 2400, 1200
S = 2
W2, H2 = W * S, H * S
HGT = float(B.H)

INK = (22, 44, 80)
INK2 = (70, 104, 148)
BG = (252, 251, 247)

LW = 4.2
LW2 = 2.9
LW3 = 1.9


# ------------------------------------------------------------------ 基础
def r_at(v):
    return max(B.r_of(min(max(v, 0.0), 1.0)), 1.0)


def sub(d, pts, w=LW, col=INK, fill=None, close=False):
    q = [(round(x, 2), round(y, 2)) for x, y in pts]
    if fill is not None:
        d.polygon(q, fill=fill)
    if close:
        q = q + [q[0]]
    d.line(q, fill=col, width=max(1, int(round(w))), joint='curve')


def th_of(th0, v, x, mirror=1):
    return th0 + mirror * x / r_at(v)


def M(th0, v0, x, y, mirror=1):
    v = v0 + y / HGT
    return th_of(th0, v, x, mirror) / (2 * math.pi) * W2, v * H2


def emit(d, th0, v0, pts_mm, mirror=1, w=LW, col=INK, fill=None, close=True):
    sub(d, [M(th0, v0, x, y, mirror) for x, y in pts_mm], w, col, fill, close)


def bez(p0, segs, n=16):
    """三次贝塞尔链 -> 折线。segs = [((cx1,cy1),(cx2,cy2),(x,y)), ...]"""
    out = [p0]
    x0, y0 = p0
    for c1, c2, p in segs:
        for k in range(1, n + 1):
            t = k / n
            mt = 1 - t
            out.append((mt**3*x0 + 3*mt*mt*t*c1[0] + 3*mt*t*t*c2[0] + t**3*p[0],
                        mt**3*y0 + 3*mt*mt*t*c1[1] + 3*mt*t*t*c2[1] + t**3*p[1]))
        x0, y0 = p
    out.append((x0, y0))
    return out


def leaf_pts(th0, v0, v1, wmax, p=0.65, n=60, mirror=1):
    """底在 v0（宽 wmax），尖在 v1。返回左右轮廓（用于闭合填充）。"""
    left, right = [], []
    for k in range(n + 1):
        t = k / n
        v = v0 + (v1 - v0) * t
        w = wmax * math.sin(math.pi / 2 * (1 - t)) ** p
        left.append((M(th0, v0, -w, (v - v0) * HGT, mirror)))
        right.append((M(th0, v0, w, (v - v0) * HGT, mirror)))
    return left + right[::-1]


# ------------------------------------------------------------- 蕉叶 / 莲瓣
def banana(d, v0=0.050, v1=0.150, n=8):
    cell = 2 * math.pi / n
    for i in range(n):
        t0 = i * cell + cell / 2
        wmax = 0.455 * cell * r_at(v0) / 2
        sub(d, leaf_pts(t0, v0, v1, wmax, 0.62), LW, INK, BG, True)
        for f in (0.0, 0.46, -0.46):
            p = []
            for k in range(41):
                t = k / 40
                v = v0 + (v1 - v0) * t
                w = wmax * math.sin(math.pi / 2 * (1 - t)) ** 0.62 * f
                p.append((th_of(t0, v, w) / (2 * math.pi) * W2, v * H2))
            sub(d, p, LW2 if f == 0 else LW3, INK2)


def lotus_band(d, v0=0.770, v1=0.956, n=16):
    cell = 2 * math.pi / n
    for i in range(n):
        t0 = i * cell + cell / 2
        wmax = 0.455 * cell * r_at(v1) / 2
        sub(d, leaf_pts(t0, v1, v0, wmax, 0.55), LW, INK, BG, True)
        for f in (0.0, 0.50, -0.50):
            p = []
            for k in range(41):
                t = k / 40
                v = v1 + (v0 - v1) * t
                w = wmax * math.sin(math.pi / 2 * (1 - t)) ** 0.55 * f
                p.append((th_of(t0, v, w) / (2 * math.pi) * W2, v * H2))
            sub(d, p, LW2 if f == 0 else LW3, INK2)


# ------------------------------------------------------------ 如意云肩
def ruyi(d, v0=0.174, v1=0.352, n=8):
    """云肩：逐格「竖边 + 半圆底」，相邻共用竖线，成垂帘式如意头。"""
    cell = 2 * math.pi / n
    depth = v1 - v0
    half = cell * 0.42
    for i in range(n):
        s0 = i * cell + cell / 2
        rm = r_at(v0 + depth * 0.5)
        up, low = [], []
        for k in range(41):
            a_ = k / 40 * math.pi
            low.append((th_of(s0, v0 + depth * 0.75, half * rm * math.cos(a_)) / (2 * math.pi) * W2,
                        (v0 + depth * (0.72 + 0.28 * math.sin(a_))) * H2))
        left = (th_of(s0, v0, -half * rm) / (2 * math.pi) * W2, v0 * H2)
        right = (th_of(s0, v0, half * rm) / (2 * math.pi) * W2, v0 * H2)
        top = [(th_of(s0, v0, -half * rm + 2 * half * rm * k / 20) / (2 * math.pi) * W2, v0 * H2)
               for k in range(21)]
        sub(d, top + low, LW, INK, BG, True)
        # 如意头内的双钩
        inner = []
        for k in range(41):
            a_ = k / 40 * math.pi
            inner.append((th_of(s0, v0 + depth * 0.7, half * rm * 0.86 * math.cos(a_)) / (2 * math.pi) * W2,
                          (v0 + depth * (0.72 + 0.28 * math.sin(a_)) - depth * 0.05) * H2))
        sub(d, inner, LW3, INK2)
        branch(d, s0, v0 + depth * 0.30, cell * r_at(v0) * 0.17)


def branch(d, th0, vc, R):
    """折枝小花：花头五瓣 + S 茎 + 双侧叶"""
    for k in range(5):
        a0 = -math.pi / 2 + k * 2 * math.pi / 5
        p = []
        for u in np.linspace(0, 1, 20):
            rr = R * (0.26 + 0.74 * math.sin(math.pi * u) ** 0.75)
            aa = a0 + 0.30 * (u - 0.5)
            p.append((th_of(th0, vc, rr * math.cos(aa)) / (2 * math.pi) * W2,
                      vc * H2 + rr * math.sin(aa) / HGT * H2))
        sub(d, p, LW3 + 0.4, INK2)
    cyc = [(th_of(th0, vc, R * 0.16 * math.cos(a)) / (2 * math.pi) * W2,
            vc * H2 + R * 0.16 * math.sin(a) / HGT * H2)
           for a in np.linspace(0, 2 * math.pi, 17)]
    sub(d, cyc, LW3)

    stem = [(th_of(th0, vc, R * 0.30 * math.sin(2.2 * t)) / (2 * math.pi) * W2,
             vc * H2 + R * 1.55 * t / HGT * H2) for t in np.linspace(0, 1, 34)]
    sub(d, stem, LW3)
    for sgn, tv in ((-1, 0.46), (1, 0.72)):
        cx = R * 0.30 * math.sin(2.2 * tv)
        cy = R * 1.55 * tv
        lp = []
        for u in np.linspace(0, 1, 22):
            lp.append((th_of(th0, vc + cy / HGT, cx + sgn * R * 1.05 * u) / (2 * math.pi) * W2,
                       (vc + cy / HGT) * H2 + R * 0.52 * math.sin(math.pi * u) / HGT * H2))
        sub(d, lp, LW3, INK2)


# ------------------------------------------------------------------ 海水
def sea(d, v0=0.676, v1=0.752, cols=16, amp=0.008):
    rows = 4
    for rw in range(rows):
        vv = v1 - rw * (v1 - v0) / (rows - 1 + 0.6)
        a = amp * (1 - 0.11 * rw)
        p = []
        for k in range(721):
            x = 2 * math.pi * k / 720
            v = vv + a * abs(math.sin(cols * x / 2)) ** 0.9
            p.append((x / (2 * math.pi) * W2, v * H2))
        sub(d, p, LW - 0.4 if rw == 0 else LW2)
    # 浪头：每列一段卷云
    for i in range(cols):
        x0 = (i + 0.5) * 2 * math.pi / cols
        vv = v1 - 2 * (v1 - v0) / (rows - 1 + 0.6)
        for t in range(2):
            p = []
            for k in range(26):
                u = k / 25
                an = math.pi * 0.15 + u * math.pi * 1.55
                rr = 0.0042 * (1 - 0.55 * u)
                p.append(((x0 + rr * math.cos(an) * 0.9) / (2 * math.pi) * W2,
                          (vv + rr * math.sin(an) * 0.6 + t * 0.008) * H2))
            sub(d, p, LW3 + 0.5, INK2)


# --------------------------------------------------------- 荷叶 / 荷花 / 芦
def lotus_leaf(d, th0, vc, R=52):
    p = []
    for a in np.linspace(0, 2 * math.pi, 241):
        rr = R * (1 + 0.055 * math.cos(7 * a))
        p.append((th_of(th0, vc, rr * math.cos(a)) / (2 * math.pi) * W2,
                  vc * H2 + rr * 0.86 * math.sin(a) / HGT * H2))
    sub(d, p, LW, INK, BG, True)
    p2 = [(th_of(th0, vc, 0.90 * R * (1 + 0.048 * math.cos(7 * a)) * math.cos(a)) / (2 * math.pi) * W2,
           vc * H2 + 0.90 * R * 0.86 * (1 + 0.048 * math.cos(7 * a)) * math.sin(a) / HGT * H2)
          for a in np.linspace(0, 2 * math.pi, 181)]
    sub(d, p2, LW3, INK2)
    for k in range(7):
        a = k / 7 * 2 * math.pi + 0.42
        sub(d, [(th_of(th0, vc, R * 0.12 * math.cos(a)) / (2 * math.pi) * W2,
                 vc * H2 + R * 0.12 * 0.86 * math.sin(a) / HGT * H2),
                (th_of(th0, vc, R * 0.94 * math.cos(a)) / (2 * math.pi) * W2,
                 vc * H2 + R * 0.94 * 0.86 * math.sin(a) / HGT * H2)], LW3, INK2)


def lotus_flower(d, th0, vc, R=34, petals=7):
    for k in range(petals):
        a0 = -math.pi / 2 - 1.34 + k * 2.68 / (petals - 1)
        tipx, tipy = 1.62 * R * math.cos(a0), 1.62 * R * math.sin(a0) * 0.94
        px, py = math.cos(a0 + math.pi / 2), math.sin(a0 + math.pi / 2) * 0.94
        left, right = [], []
        for u in np.linspace(0, 1, 26):
            bx_ = 0.52 * R * math.sin(math.pi * u) ** 0.85
            left.append((-(px * bx_) + tipx * u, -(py * bx_) + tipy * u))
            right.append(((px * bx_) + tipx * u, (py * bx_) + tipy * u))
        pts = [(th_of(th0, vc, x) / (2 * math.pi) * W2,
                vc * H2 + y / HGT * H2) for x, y in left + right[::-1]]
        sub(d, pts, LW2, INK, BG, True)
    sub(d, [(th_of(th0, vc, R * 0.24 * math.cos(a)) / (2 * math.pi) * W2,
             vc * H2 + R * 0.24 * math.sin(a) / HGT * H2)
            for a in np.linspace(0, 2 * math.pi, 19)], LW2)


def cloud(d, th0, vc, R=30):
    """三卷流云：三段半圆叠成云头，尾后拖一钩。"""
    for dx, dy, rr in ((-0.66, 0.10, 0.62), (0.0, -0.16, 0.86), (0.66, 0.10, 0.62)):
        p = []
        for a in np.linspace(-0.15, math.pi + 0.15, 24):
            p.append((th_of(th0, vc, (dx * R + rr * R * math.cos(a))) / (2 * math.pi) * W2,
                      vc * H2 + (dy * R * 0.7 - rr * R * math.sin(a) * 0.7) / HGT * H2))
        sub(d, p, LW2, INK)
    tail = []
    for u in np.linspace(0, 1, 26):
        an = 3.6 * math.pi * u
        rr = R * (1.02 - 0.55 * u)
        tail.append((th_of(th0, vc, rr * math.cos(an) * 1.5 + R * 0.9) / (2 * math.pi) * W2,
                     vc * H2 + (rr * math.sin(an) * 0.7 + R * 0.5) / HGT * H2))
    sub(d, tail, LW2, INK2)


def reed(d, th0, vc, hh=210, bow=20):
    stem = [(th_of(th0, vc, bow * math.sin(math.pi * t) * (1 - 0.3 * t)) / (2 * math.pi) * W2,
             (vc - hh * t / HGT) * H2) for t in np.linspace(0, 1, 40)]
    sub(d, stem, LW2)
    for k in range(3):
        tv = 0.34 + 0.20 * k
        c0x = bow * math.sin(math.pi * tv) * (1 - 0.3 * tv)
        c0y = -hh * tv / HGT
        sgn = 1 if k % 2 == 0 else -1
        ln = 30 - 5 * k
        lp = []
        for u in np.linspace(0, 1, 18):
            lp.append((th_of(th0, vc + c0y, c0x + sgn * ln * u * (1 - 0.15 * u)) / (2 * math.pi) * W2,
                       (vc + c0y) * H2 - (ln * 0.55 * math.sin(math.pi * u * 0.62)) / HGT * H2))
        sub(d, lp, LW3, INK2)


# ------------------------------------------------------------------ 鹅
# 设计坐标 y 向上（emit 时取负还原），单位 mm
GOOSE = [
    ((16, 26), [((10, 40), (2, 56), (-4, 68)),
                ((-8, 76), (-18, 80), (-24, 76)),
                ((-32, 77), (-40, 75), (-42, 72)),
                ((-44, 69), (-34, 66), (-26, 66)),
                ((-20, 55), (-10, 44), (0, 34)),
                ((-6, 20), (-12, 4), (-8, -12)),
                ((2, -26), (26, -30), (42, -18)),
                ((52, -10), (60, -2), (58, 6)),
                ((52, 18), (34, 26), (16, 26))]),
]


def goose(d, th0, vc, sc=1.0, mirror=1):
    pts = []
    for start, segs in GOOSE:
        pts += bez((start[0] * sc, start[1] * sc),
                   [((a[0] * sc, a[1] * sc), (b[0] * sc, b[1] * sc), (c[0] * sc, c[1] * sc))
                    for a, b, c in segs], 20)
    emit(d, th0, vc, [(x, -y) for x, y in pts], mirror, LW, INK, BG, True)

    # 翅羽三道
    for k in range(3):
        p = []
        for u in np.linspace(0, 1, 26):
            x = (4 + 40 * u) * sc
            y = (8 + (15 - 6 * k) * math.sin(math.pi * u) - 6 * k) * sc
            p.append((x, -y))
        emit(d, th0, vc, p, mirror, LW3 if k else LW2, INK2, None, False)
    # 眼
    ex, ey = -30 * sc, 73 * sc
    emit(d, th0, vc, [(ex + 2.2 * math.cos(a), -(ey + 2.2 * math.sin(a)))
                      for a in np.linspace(0, 2 * math.pi, 13)], mirror, LW3 + 0.4, INK, None, True)


# ------------------------------------------------------------------ 弦纹
def rules(d):
    for v in (0.017, 0.030, 0.158, 0.166, 0.360, 0.756, 0.962, 0.974):
        p = [(x / (2 * math.pi) * W2, v * H2) for x in np.linspace(0, 2 * math.pi, 721)]
        sub(d, p, LW, INK)


# ------------------------------------------------------------------ 组装
def build_panel():
    img = Image.new('RGB', (W2, H2), BG)
    d = ImageDraw.Draw(img)

    banana(d)
    rules(d)
    ruyi(d)

    for th0, vc, R in ((0.56, 0.676, 74), (2.50, 0.668, 80), (4.34, 0.680, 72)):
        lotus_leaf(d, th0, vc, R)
    for th0, vc in ((1.58, 0.596), (3.76, 0.588), (5.44, 0.600)):
        lotus_flower(d, th0, vc, 34)
    for th0, hh in ((0.10, 200), (1.02, 235), (1.98, 180), (3.04, 240),
                    (4.80, 195), (5.70, 225)):
        reed(d, th0, 0.688, hh)

    sea(d)

    for th0, vc, sc, mi in ((0.62, 0.596, 1.00, 1), (2.12, 0.586, 1.06, 1),
                            (3.40, 0.594, 1.12, -1), (4.50, 0.576, 0.96, 1),
                            (5.54, 0.588, 1.02, -1)):
        goose(d, th0, vc, sc, mi)
    for th0 in (1.92, 2.90, 4.02):
        cloud(d, th0, 0.430, 30)

    lotus_band(d)

    img = img.resize((W, H), Image.LANCZOS)
    img.save(os.path.join(REF, 'math_line.png'))
    return img


def colorize(line_img):
    a = np.asarray(Image.new('RGB', (W, H), (251, 251, 249))).astype(np.float32)
    ink = np.asarray(line_img.convert('L')).astype(np.float32)
    k = np.clip((240 - ink) / 240, 0, 1)[..., None] ** 0.75
    out = a * (1 - k) + np.array(INK, dtype=np.float32) * k
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(
        os.path.join(REF, 'math_color.png'))


if __name__ == '__main__':
    colorize(build_panel())
    print('panels ok')
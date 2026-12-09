# -*- coding: utf-8 -*-
"""咏鹅梅瓶 · 四态生成器

一稿四态，全部由同一套 (u,v) 参数驱动，不靠手描：
  ① 平面展开线稿   ② 矢量立体线稿   ③ 上色（软件渲染）   ④ 单文件 3D

    python3 src/build.py goose      # 单只鹅试笔
    python3 src/build.py flat       # ① 平面线稿
    python3 src/build.py solid      # ② 立体线稿
    python3 src/build.py color      # ③ 上色
    python3 src/build.py html       # ④ HTML
"""
import os
import sys
import math
import json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'out')
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- 器型
# 梅瓶：小口、短颈、丰肩、长腹渐收、胫部收、足微撇
PROFILE = [
    (0.000, 0.041), (0.010, 0.043), (0.022, 0.040), (0.034, 0.035),
    (0.050, 0.033), (0.068, 0.034), (0.086, 0.040), (0.104, 0.052),
    (0.124, 0.072), (0.146, 0.100), (0.170, 0.134), (0.196, 0.170),
    (0.224, 0.202), (0.254, 0.228), (0.286, 0.246), (0.320, 0.257),
    (0.358, 0.262), (0.400, 0.261), (0.445, 0.255), (0.490, 0.246),
    (0.535, 0.235), (0.580, 0.222), (0.625, 0.208), (0.670, 0.192),
    (0.715, 0.175), (0.760, 0.158), (0.800, 0.143), (0.840, 0.130),
    (0.875, 0.120), (0.905, 0.114), (0.930, 0.114), (0.950, 0.120),
    (0.968, 0.128), (0.984, 0.132), (1.000, 0.130),
]
H = 1000.0          # 器高（图纸单位）
RMAX = 259.0        # 半径 = frac × H；最大 259，高径比约 1.93


def r_of(v):
    """归一化半径 × H。Catmull-Rom 过控制点，保证轮廓无棱、无平段。"""
    v = min(max(v, 0.0), 1.0)
    P_ = PROFILE
    i = 0
    while i < len(P_) - 2 and v > P_[i + 1][0]:
        i += 1
    p0 = P_[max(i - 1, 0)]
    p1, p2 = P_[i], P_[i + 1]
    p3 = P_[min(i + 2, len(P_) - 1)]
    span = p2[0] - p1[0] or 1e-9
    t = (v - p1[0]) / span
    t2, t3 = t * t, t * t * t
    r = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
               (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
               (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
    return max(r, 0.0) * H


# ---------------------------------------------------------------- 线段工具
def P(pts):
    """点列 → SVG path（折线）。"""
    if not pts:
        return ''
    d = 'M%.2f %.2f' % pts[0]
    for q in pts[1:]:
        d += ' L%.2f %.2f' % q
    return d


def smooth(pts, closed=False, tension=1.0):
    """Catmull-Rom → 三次贝塞尔，便于手写控制点也能出顺滑线。"""
    n = len(pts)
    if n < 3:
        return P(pts)
    p = list(pts)
    if closed:
        p = [pts[-1]] + pts + [pts[0], pts[1]]
    else:
        p = [pts[0]] + pts + [pts[-1]]
    d = 'M%.2f %.2f' % p[1]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6 * tension, p1[1] + (p2[1] - p0[1]) / 6 * tension)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6 * tension, p2[1] - (p3[1] - p1[1]) / 6 * tension)
        d += ' C%.2f %.2f %.2f %.2f %.2f %.2f' % (c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if closed:
        d += ' Z'
    return d


class Art:
    """一张图：线按权重分层，面（分水）单独存。"""

    def __init__(self):
        self.stroke = []      # (d, w, role)
        self.fill = []        # (d, role, opacity)
        self.groups = []

    def line(self, d, w=1.0, role='main'):
        if d:
            self.stroke.append((d, w, role))

    def area(self, d, role='wash', op=0.30):
        if d:
            self.fill.append((d, op, role))


# ---------------------------------------------------------------- 纹样单元
def spiral(cx, cy, r0, turns=1.6, sweep=1, steps=44):
    pts = []
    for i in range(steps):
        t = i / (steps - 1.0)
        a = sweep * t * turns * 2 * math.pi
        r = r0 * (1 - 0.78 * t)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return smooth(pts)


def rosette(cx, cy, r, n, art, w=0.6):
    art.line('M%.2f %.2f a%.2f %.2f 0 1 1 %.2f 0 a%.2f %.2f 0 1 1 %.2f 0'
             % (cx - r, cy, r, r, 2 * r, r, r, -2 * r), w)
    for i in range(n):
        a = i * 2 * math.pi / n
        px, py = cx + r * 0.62 * math.cos(a), cy + r * 0.62 * math.sin(a)
        art.line('M%.2f %.2f m%.2f %.2f a%.2f %.2f 0 1 1 %.2f %.2f'
                 % (px, py, -r * 0.26, 0, r * 0.26, r * 0.26, r * 0.52, 0), w * 0.85)


def meander(x0, x1, y, h, n, art, w=0.9):
    """回纹（雷纹）带：n 个方折螺旋。"""
    step = (x1 - x0) / n
    for i in range(n):
        x = x0 + i * step
        s = step * 0.16
        d = ('M%.2f %.2f L%.2f %.2f L%.2f %.2f L%.2f %.2f L%.2f %.2f L%.2f %.2f '
             'L%.2f %.2f L%.2f %.2f') % (
            x, y + h, x, y + s, x + step * 0.72, y + s, x + step * 0.72, y + h - s * 1.2,
            x + step * 0.34, y + h - s * 1.2, x + step * 0.34, y + s * 2.4,
            x + step * 0.52, y + s * 2.4, x + step * 0.52, y + h - s * 2.2)
        art.line(d, w)
    art.line('M%.2f %.2f L%.2f %.2f' % (x0, y, x1, y), w * 1.2)
    art.line('M%.2f %.2f L%.2f %.2f' % (x0, y + h, x1, y + h), w * 1.2)


def banana_leaf(cx, y_top, y_bot, half_w, art, w=1.0, rib=True):
    """蕉叶：上尖、腰鼓、根阔而圆，中脊一线＋两脉。"""
    h = y_bot - y_top
    d = smooth([(cx, y_top),
                (cx + half_w * 0.52, y_top + h * 0.20),
                (cx + half_w * 0.92, y_top + h * 0.52),
                (cx + half_w * 1.00, y_top + h * 0.80),
                (cx + half_w * 0.72, y_bot - h * 0.02),
                (cx + half_w * 0.30, y_bot + 3),
                (cx, y_bot + 4),
                (cx - half_w * 0.30, y_bot + 3),
                (cx - half_w * 0.72, y_bot - h * 0.02),
                (cx - half_w * 1.00, y_top + h * 0.80),
                (cx - half_w * 0.92, y_top + h * 0.52),
                (cx - half_w * 0.52, y_top + h * 0.20)], closed=True)
    art.line(d, w)
    if rib:
        art.line('M%.2f %.2f Q%.2f %.2f %.2f %.2f' % (cx, y_top + 5, cx, y_top + h * 0.55, cx, y_bot - 2), w * 0.45)
        for sgn in (-1, 1):
            art.line('M%.2f %.2f Q%.2f %.2f %.2f %.2f'
                     % (cx, y_top + h * 0.45, cx + sgn * half_w * 0.30, y_top + h * 0.62,
                        cx + sgn * half_w * 0.62, y_top + h * 0.84), w * 0.35)


def ruyi_cloud(cx, cy, w_, h_, art, w=1.0):
    """如意云肩：三圆并集取上包络（圆凹自动成花口），端部收于基线，两角加如意卷。"""
    L, R = cx - w_ / 2, cx + w_ / 2
    disks = []
    for dx, rr, hh in ((-0.285, 0.208, 0.76), (0.0, 0.238, 1.0), (0.285, 0.208, 0.76)):
        r_ = w_ * rr
        disks.append((cx + w_ * dx, cy - h_ * hh + r_, r_))

    N = 300
    ys = []
    for i in range(N + 1):
        x = L + w_ * i / N
        top = cy
        for ax, ay, r_ in disks:
            if abs(x - ax) < r_:
                top = min(top, ay - math.sqrt(max(r_ ** 2 - (x - ax) ** 2, 0.0)))
        ys.append(top)
    # 5 点滑动平均，把圆与圆的尖交磨成圆凹
    sm = []
    for i in range(N + 1):
        seg = ys[max(0, i - 3):min(N + 1, i + 4)]
        sm.append(sum(seg) / len(seg))
    pts = [(L + w_ * i / N, sm[i]) for i in range(N + 1)]
    art.line(smooth(pts), w)
    # 下缘三弧
    for a1, a2, dep in ((0.05, 0.35, 0.10), (0.35, 0.65, 0.14), (0.65, 0.95, 0.10)):
        art.line('M%.2f %.2f Q%.2f %.2f %.2f %.2f'
                 % (L + a1 * w_, cy, L + (a1 + a2) / 2 * w_, cy + h_ * dep, L + a2 * w_, cy), w * 0.8)
    # 两角如意卷
    art.line(spiral(L + w_ * 0.052, cy - h_ * 0.085, w_ * 0.060, 1.45, 1, 40), w * 0.8)
    art.line(spiral(R - w_ * 0.052, cy - h_ * 0.085, w_ * 0.060, 1.45, -1, 40), w * 0.8)
    # 内填折枝：立枝 + 两叶 + 一朵五瓣小花
    bx, by = cx, cy - h_ * 0.02
    top = (bx + w_ * 0.010, by - h_ * 0.52)
    art.line(smooth([(bx, by), (bx - w_ * 0.012, by - h_ * 0.24), (bx + w_ * 0.004, by - h_ * 0.38), top]), w * 0.5)
    for sgn in (-1, 1):
        px, py = bx - w_ * 0.002, by - h_ * 0.26
        art.line('M%.2f %.2f c%.2f %.2f %.2f %.2f %.2f %.2f' %
                 (px, py, sgn * 20, -6, sgn * 34, -2, sgn * 40, -22), w * 0.45)
        art.line('M%.2f %.2f c%.2f %.2f %.2f %.2f %.2f %.2f' %
                 (px, py, sgn * 10, 2, sgn * 18, 10, sgn * 24, 6), w * 0.4)
    fn = 5
    for i in range(fn):
        ang = -math.pi / 2 + i * 2 * math.pi / fn
        p1 = (top[0] + 9 * math.cos(ang), top[1] + 9 * math.sin(ang))
        p2 = (top[0] + 20 * math.cos(ang), top[1] + 20 * math.sin(ang))
        art.line('M%.2f %.2f m%.2f %.2f a5 5 0 1 1 %.2f %.2f' %
                 (p1[0], p1[1], 4, 0, 8, 0), w * 0.42)


def lotus_petal(cx, y_top, y_bot, half_w, art, w=1.0):
    """仰莲瓣：上尖下圆，外廓＋主脉＋两副脉。"""
    h = y_bot - y_top
    d = smooth([(cx, y_top),
                (cx + half_w * 0.50, y_top + h * 0.24),
                (cx + half_w * 0.90, y_top + h * 0.58),
                (cx + half_w * 0.98, y_top + h * 0.84),
                (cx + half_w * 0.66, y_bot), (cx, y_bot + 2),
                (cx - half_w * 0.66, y_bot), (cx - half_w * 0.98, y_top + h * 0.84),
                (cx - half_w * 0.90, y_top + h * 0.58),
                (cx - half_w * 0.50, y_top + h * 0.24)], closed=True)
    art.line(d, w)
    art.line('M%.2f %.2f Q%.2f %.2f %.2f %.2f'
             % (cx, y_top + 4, cx + half_w * 0.06, y_top + h * 0.55, cx, y_bot - 3), w * 0.45)
    for sgn in (-1, 1):
        art.line('M%.2f %.2f Q%.2f %.2f %.2f %.2f'
                 % (cx + sgn * half_w * 0.10, y_top + h * 0.30,
                    cx + sgn * half_w * 0.34, y_top + h * 0.55,
                    cx + sgn * half_w * 0.52, y_bot - 6), w * 0.32)


def wave_line(x0, x1, y, amp, period, art, w=0.9, phase=0.0):
    d = 'M%.2f %.2f' % (x0, y + amp * math.sin(phase))
    x = x0
    step = period / 8.0
    while x < x1:
        x2 = min(x + step, x1)
        k = 2 * math.pi / period
        # 用二次贝塞尔近似正弦
        xm = (x + x2) / 2
        ym = y + amp * math.sin(k * (xm - x0) + phase)
        xe = y + amp * math.sin(k * (x2 - x0) + phase)
        d += ' Q%.2f %.2f %.2f %.2f' % (xm, y + (ym - y) * 1.6, x2, xe)
        x = x2
    art.line(d, w)


def reed(x, y_base, hgt, lean, art, w=0.8, leaves=2):
    top = (x + lean, y_base - hgt)
    art.line(smooth([(x, y_base), (x + lean * 0.35, y_base - hgt * 0.45), top]), w)
    for i in range(leaves):
        t = 0.35 + 0.22 * i
        px = x + lean * t
        py = y_base - hgt * t
        art.line(smooth([(px, py), (px + 26 - 8 * i, py - 12 - 4 * i), (px + 40 - 10 * i, py - 4)]), w * 0.85)
        art.line(smooth([(px, py), (px - 20 + 6 * i, py - 14), (px - 32 + 8 * i, py - 6)]), w * 0.85)
    # 芦花
    for k in range(6):
        a = -0.5 + k * 0.2
        art.line(smooth([top, (top[0] + 9 * math.sin(a), top[1] - 16 - 3 * (k % 2)),
                         (top[0] + 14 * math.sin(a), top[1] - 30)]), w * 0.6)


def _offset(pts, w0, w1):
    """沿折线法向做双侧等距，返回 (left, right) 两条点列。"""
    n = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        if i == 0:
            tx, ty = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            tx, ty = x - pts[-2][0], y - pts[-2][1]
        else:
            tx, ty = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        L = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / L, tx / L
        w = (w0 + (w1 - w0) * (i / (n - 1.0))) / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return left, right


def goose_art(art, tx, ty, s, flip=False, pose='sing', w=1.0):
    """一只青花白鹅（侧身，面向左）。pose: sing 曲项向天 / dive 低首拨水 / swim 平游"""
    def T(pts):
        return [((tx - x * s) if flip else (tx + x * s), ty + y * s) for x, y in pts]

    k = s ** 0.35                      # 线宽随尺度微调

    def white(d):
        art.area(d, role='paper', op=1.0)

    # 身形：胸饱、背平、尾短上扬、腹圆
    body = [(-58, -6), (-55, -20), (-44, -32), (-22, -39), (4, -40), (30, -35),
            (52, -27), (64, -20), (66, -12), (56, -12), (40, -6), (20, 12),
            (-8, 20), (-38, 16), (-56, 4)]
    d_body = smooth(T(body), closed=True)
    white(d_body)
    art.line(d_body, w * 1.1 * k)

    # 翅：S 形分界 + 四根飞羽
    art.line(smooth(T([(-34, -20), (-14, -28), (12, -27), (34, -20), (44, -13)])), w * 0.75 * k)
    for j in range(4):
        art.line(smooth(T([(30 - j * 13, -22 + j * 1.6), (18 - j * 13, -14 + j * 2.2),
                           (8 - j * 13, -6 + j * 2.4)])), w * 0.4 * k)
    # 尾羽两根
    art.line(smooth(T([(60, -22), (72, -16), (64, -10)])), w * 0.55 * k)

    # 颈：双线；头：椭圆；喙：楔形；眼：点
    if pose == 'sing':
        cl = [(-46, -14), (-50, -40), (-50, -62), (-45, -80), (-36, -90)]
        wb, wt = 34, 21
        head = (-33, -96); hrx, hry, tilt = 15, 13, -0.30
        beak = [(head[0] - 8, head[1] - 6), (head[0] - 31, head[1] - 10), (head[0] - 8, head[1] + 6)]
    elif pose == 'dive':
        cl = [(-46, -16), (-58, -20), (-70, -8), (-74, 8), (-70, 18)]
        wb, wt = 34, 19
        head = (-66, 24); hrx, hry, tilt = 14.5, 12, 0.55
        beak = [(head[0] - 7, head[1] + 8), (head[0] - 29, head[1] + 13), (head[0] - 7, head[1] - 2)]
    else:
        cl = [(-46, -16), (-56, -34), (-62, -48), (-54, -58), (-42, -58)]
        wb, wt = 34, 20
        head = (-36, -58); hrx, hry, tilt = 14, 12, 0.0
        beak = [(head[0] - 8, head[1] - 6), (head[0] - 29, head[1] - 3), (head[0] - 8, head[1] + 5)]

    L_, R_ = _offset(cl, wb, wt)
    art.line(smooth(T(L_)), w * 0.62 * k)
    art.line(smooth(T(R_)), w * 0.62 * k)

    hx, hy = T([head])[0]
    ct, st = math.cos(tilt), math.sin(tilt)
    def rot(px, py):
        return (head[0] + px * ct - py * st, head[1] + px * st + py * ct)
    arc = [rot(hrx * math.cos(t2), hry * math.sin(t2)) for t2 in
           [i * 2 * math.pi / 36 for i in range(36)]]
    d_head = smooth(T(arc), closed=True)
    white(d_head)
    art.line(d_head, w * 0.9 * k)

    d_beak = smooth(T([rot(*q) for q in [(x - head[0], y - head[1]) for x, y in beak]]), closed=True)
    white(d_beak)
    art.line(d_beak, w * 0.8 * k)

    ex, ey = T([rot(2.0, -3.0)])[0]
    art.area('M%.2f %.2f a2.4 2.4 0 1 1 4.8 0 a2.4 2.4 0 1 1 -4.8 0' % (ex - 2.4, ey), role='ink', op=1.0)
    

    # 承水线
    art.line(smooth(T([(-54, 20), (-18, 26), (20, 24), (52, 14)])), w * 0.55 * k)


def lotus_leaf(cx, cy, rx, ry, art, w=0.9):
    art.line(smooth([(cx - rx, cy), (cx - rx * 0.55, cy - ry), (cx, cy - ry * 0.82),
                     (cx + rx * 0.55, cy - ry), (cx + rx, cy),
                     (cx + rx * 0.45, cy + ry * 0.35), (cx, cy + ry * 0.42),
                     (cx - rx * 0.45, cy + ry * 0.35), (cx - rx, cy)], closed=True), w)
    for k in (-0.5, 0.0, 0.5):
        art.line(smooth([(cx, cy + ry * 0.3), (cx + rx * k * 0.9, cy - ry * 0.5)]), w * 0.5)

# ---------------------------------------------------------------- 版面
W = 2000.0     # 展开宽（u: 0..1）
HH = 1000.0    # 展开高（v: 0..1）


def band(art, colored=False):
    """在 (0..W, 0..HH) 上画整条展开纹样。"""
    Y = lambda v: v * HH

    # 口沿
    art.line('M0 6 L%.0f 6' % W, 1.2)
    art.line('M0 20 L%.0f 20' % W, 0.7)
    for y in (30, 46, 62):
        art.line('M0 %d L%.0f %d' % (y, W, y), 1.0 if y == 46 else 0.7)
    art.line('M0 76 L%.0f 76' % W, 1.1)
    art.line('M0 88 L%.0f 88' % W, 0.6)

    # 颈 · 蕉叶（12 片）
    n = 10
    for i in range(n):
        cx = (i + 0.5) * W / n
        banana_leaf(cx, 100, 168, W / n * 0.46, art, 1.0)
    art.line('M0 178 L%.0f 178' % W, 0.9)
    art.line('M0 190 L%.0f 190' % W, 0.6)

    # 肩 · 如意云肩（6 个头）
    n = 6
    for i in range(n):
        cx = (i + 0.5) * W / n
        ruyi_cloud(cx, 356, W / n * 0.88, 140, art, 1.1)
    art.line('M0 364 L%.0f 364' % W, 1.2)
    art.line('M0 378 L%.0f 378' % W, 0.6)

    # 主区 · 咏鹅
    # 远水（极细）
    for k, y in enumerate((404, 428, 452)):
        wave_line(0, W, y, 4.0 - k * 0.6, 260, art, 0.32)
    # 近水三条
    for k, y in enumerate((692, 712, 734)):
        wave_line(0, W, y, 6.0, 340, art, 0.55, phase=0.5 * k)
    # 莲叶
    lotus_leaf(500, 676, 104, 26, art, 0.9)
    lotus_leaf(1452, 690, 78, 20, art, 0.85)
    lotus_leaf(1770, 672, 96, 24, art, 0.9)
    art.line(smooth([(1770, 656), (1762, 606), (1778, 578)]), 0.8)
    art.line(smooth([(1778, 578), (1792, 562), (1782, 548), (1768, 560), (1778, 578)]), 0.8)
    # 芦苇
    reed(412, 700, 250, 18, art, 0.85, 3)
    reed(478, 706, 186, -14, art, 0.75, 2)
    reed(1610, 700, 232, 16, art, 0.8, 3)
    # 三只鹅
    goose_art(art, 960, 636, 1.80, pose='sing', w=1.1)
    goose_art(art, 1258, 660, 1.34, pose='dive', w=1.05)
    goose_art(art, 672, 650, 1.10, pose='swim', w=1.0)
    # 水点
    for x, y in ((360, 712), (760, 722), (1120, 706), (1400, 724), (1560, 712), (1860, 720)):
        art.line('M%.0f %.0f l14 0' % (x, y), 0.5)

    # 腹下双弦
    art.line('M0 750 L%.0f 750' % W, 1.1)
    art.line('M0 764 L%.0f 764' % W, 0.6)
    # 细卷草（8 组）
    for i in range(10):
        cx = (i + 0.5) * W / 10
        rosette(cx, 796, 20, 6, art, 0.7)

    # 胫 · 仰莲瓣（8 片）
    art.line('M0 828 L%.0f 828' % W, 0.9)
    n = 8
    for i in range(n):
        cx = (i + 0.5) * W / n
        lotus_petal(cx, 836, 942, W / n * 0.44, art, 1.1)
    art.line('M0 958 L%.0f 958' % W, 1.0)


FONT = "'Noto Serif CJK SC','AR PL UKai CN',serif"


def svg_doc(w, h, body, bg='#ffffff', defs=''):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.1f %.1f" width="%.0f" height="%.0f">'
            '<defs>%s</defs><style>text{font-family:%s}</style>'
            '<rect width="100%%" height="100%%" fill="%s"/>%s</svg>'
            % (w, h, w, h, defs, FONT, bg, body))


def art_to_svg(art, ink='#26405c', colored=False):
    s = []
    paper = '#f7f4ec' if colored else '#fdfbf4'
    for d, op, role in art.fill:
        col = paper if role == 'paper' else ink
        s.append('<path d="%s" fill="%s" fill-opacity="%.2f" stroke="none"/>' % (d, col, op))
    for d, w, role in art.stroke:
        s.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" '
                 'stroke-linecap="round" stroke-linejoin="round"/>' % (d, ink, w))
    return ''.join(s)


def cmd_goose():
    art = Art()
    goose_art(art, 300, 300, 1.6, pose='sing', w=1.4)
    goose_art(art, 700, 700, 1.4, pose='dive', w=1.3)
    goose_art(art, 1100, 300, 1.2, pose='swim', w=1.2, flip=True)
    svg = svg_doc(1400, 900, art_to_svg(art), '#fdfbf4')
    open(os.path.join(OUT, '_goose.svg'), 'w', encoding='utf-8').write(svg)
    import cairosvg
    cairosvg.svg2png(url=os.path.join(OUT, '_goose.svg'), write_to=os.path.join(OUT, '_goose.png'),
                     output_width=1100, background_color='#fdfbf4')
    print('goose ok')


def cmd_flat():
    art = Art()
    band(art)
    # 版面：左剖面 + 右展开
    pad = 70
    sheet_w = 300 + pad * 3 + W * 0.86
    sheet_h = HH * 0.86 + pad * 2 + 90
    k = 0.86
    parts = []
    parts.append('<text x="%.1f" y="46" font-size="26" fill="#26405c">'
                 '咏鹅梅瓶 · 平面展开线稿（u 为周向，v 为器高）</text>' % pad)
    # 剖面小图
    prof = []
    for i in range(121):
        v = i / 120
        prof.append((160 + r_of(v) * 0.60, 90 + v * HH * 0.86))
    for i in range(120, -1, -1):
        v = i / 120
        prof.append((160 - r_of(v) * 0.60, 90 + v * HH * 0.86))
    parts.append('<path d="%s" fill="none" stroke="#26405c" stroke-width="1.6"/>' % P(prof))
    parts.append('<line x1="160" y1="80" x2="160" y2="%.1f" stroke="#9aa6b2" stroke-width="0.8" stroke-dasharray="6 6"/>'
                 % (90 + HH * 0.86 + 14))
    parts.append('<text x="160" y="%.1f" text-anchor="middle"  font-size="15" fill="#6b7c8f">剖面</text>'
                 % (90 + HH * 0.86 + 40))
    # 展开图（缩到版面）
    body = art_to_svg(art)
    x0 = 160 + RMAX * 0.62 + pad
    parts.append('<g transform="translate(%.1f,90) scale(%.3f)">%s</g>' % (x0, k, body))
    parts.append('<rect x="%.1f" y="90" width="%.1f" height="%.1f" fill="none" stroke="#c9d3dc" stroke-width="1"/>'
                 % (x0, W * k, HH * k))
    # 接缝标记
    for xx, lab in ((x0, 'u=0'), (x0 + W * k, 'u=1')):
        parts.append('<line x1="%.1f" y1="70" x2="%.1f" y2="%.1f" stroke="#b4472f" stroke-width="1" '
                     'stroke-dasharray="5 5"/>' % (xx, xx, 90 + HH * k + 6))
        parts.append('<text x="%.1f" y="62" text-anchor="middle" font-size="13" '
                     'fill="#b4472f">%s</text>' % (xx, lab))
    parts.append('<text x="%.1f" y="%.1f" font-size="13" fill="#6b7c8f">'
                 '接缝：u=0 与 u=1 同一点 · 纹样跨边界 wrap 绘制 · 本展开为等角展开（1 格 u = 1/360 周长），<tspan dx="6">故颈、胫纹样在图中被横向拉伸，上器后按 r(v) 缩回</tspan></text>'
                 % (x0, 90 + HH * k + 44))
    svg = svg_doc(sheet_w, sheet_h, ''.join(parts), '#fdfbf4')
    p = os.path.join(OUT, '01_平面线稿.svg')
    open(p, 'w', encoding='utf-8').write(svg)
    import cairosvg
    cairosvg.svg2png(url=p, write_to=os.path.join(OUT, '01_平面线稿.png'),
                     output_width=1900, background_color='#fdfbf4')
    print('flat ok')


# ---------------------------------------------------------------- ② 立体线稿
def cmd_solid():
    """同一套 (u,v) 做正交柱面投影：screen x = r(v)·sinθ，y = v·H。"""
    import geo
    art = Art()
    band(art)
    CW, CH = 1000.0, 1100.0
    cx, top, Hpx = CW / 2, 60.0, 980.0
    n = 120

    def proj(pt):
        u, v = pt[0] / W, min(max(pt[1] / HH, 0.0), 1.0)
        th = 2 * math.pi * u + math.pi          # u=0 缝落在背面
        s, c = math.sin(th), math.cos(th)
        r = r_of(v)
        return (cx + r * s, top + v * Hpx, c)

    out = []
    # 器身轮廓（前后两条极限经线即外轮廓）
    sil = []
    for i in range(n + 1):
        v = i / n
        sil.append((cx + r_of(v), top + v * Hpx))
    for i in range(n, -1, -1):
        v = i / n
        sil.append((cx - r_of(v), top + v * Hpx))
    out.append('<path d="%s" fill="#fdfbf4" stroke="none"/>' % P(sil))
    out.append('<path d="%s" fill="none" stroke="#26405c" stroke-width="2.0"/>' % P(sil[:n + 1]))
    out.append('<path d="%s" fill="none" stroke="#26405c" stroke-width="2.0"/>' % P(sil[n + 1:]))

    # 纹样：只投前面半球，按 cosθ 衰减线宽，跨背面处断开
    for d, w, role in art.stroke:
        for pl in geo.flatten(d):
            run = []
            for q in pl:
                X, Y, c = proj(q)
                if c >= 0.02:
                    run.append((X, Y, c))
                else:
                    if len(run) > 1:
                        out.append(_run_path(run, w))
                    run = []
            if len(run) > 1:
                out.append(_run_path(run, w))

    # 足底椭圆与口沿内壁
    for v, rr in ((1.0, r_of(1.0)), (0.0, r_of(0.0))):
        e = [(cx + rr * math.cos(t), top + v * Hpx + rr * 0.16 * math.sin(t))
             for t in [i * 2 * math.pi / 90 for i in range(90)]]
        out.append('<path d="%s" fill="none" stroke="#26405c" stroke-width="%s"/>'
                   % (smooth(e, closed=True), '1.4' if v else '1.0'))

    body = ''.join(out)
    head = ('<text x="40" y="40" font-size="24" fill="#26405c">咏鹅梅瓶 · 矢量立体线稿（正交柱面投影，仅前半球可见）</text>')
    svg = svg_doc(CW, CH, head + body, '#fdfbf4')
    p = os.path.join(OUT, '02_立体线稿.svg')
    open(p, 'w', encoding='utf-8').write(svg)
    import cairosvg
    cairosvg.svg2png(url=p, write_to=os.path.join(OUT, '02_立体线稿.png'),
                     output_width=1200, background_color='#fdfbf4')
    print('solid ok')


def _run_path(run, w):
    d = 'M%.2f %.2f' % (run[0][0], run[0][1])
    for X, Y, c in run[1:]:
        d += ' L%.2f %.2f' % (X, Y)
    ww = max(w * (sum(r[2] for r in run) / len(run)) * 1.05, 0.16)
    return '<path d="%s" fill="none" stroke="#26405c" stroke-width="%.2f" stroke-linecap="round"/>' % (d, ww)


def washes(art):
    """青花分水：只为大块面铺淡蓝，线仍是线。"""

    # 云肩内淡染
    for i in range(6):
        cx = (i + 0.5) * W / 6
        art.area(smooth([(cx - 130, 352), (cx - 96, 268), (cx - 28, 224), (cx + 28, 224),
                         (cx + 96, 268), (cx + 130, 352)], closed=True), role='wash', op=0.08)
    # 莲瓣淡染
    for i in range(8):
        cx = (i + 0.5) * W / 8
        art.area(smooth([(cx, 812), (cx + 60, 850), (cx + 78, 918), (cx, 936),
                         (cx - 78, 918), (cx - 60, 850)], closed=True), role='wash', op=0.14)
    # 团花心
    for i in range(10):
        cx = (i + 0.5) * W / 10
        art.area('M%.1f 786 a14 14 0 1 1 28 0 a14 14 0 1 1 -28 0' % (cx - 14), role='wash', op=0.20)
    # 莲叶
    for cx, cy, rx, ry in ((500, 676, 104, 26), (1452, 690, 78, 20), (1770, 672, 96, 24)):
        art.area('M%.1f %.1f a%.1f %.1f 0 1 1 %.1f 0 a%.1f %.1f 0 1 1 %.1f 0'
                 % (cx - rx, cy, rx, ry, 2 * rx, rx, ry, -2 * rx), role='wash', op=0.16)


def cmd_color():
    """③ 上色：展开贴图 → 逐像素逆映射回器身（双线性采样），Lambert＋高光＋边缘光。"""
    import numpy as np
    from PIL import Image
    import io
    import cairosvg

    art = Art()
    washes(art)
    band(art)
    tex_svg = svg_doc(W, HH, art_to_svg(art, ink='#16386f', colored=True), '#f7f4ec')
    tp = os.path.join(OUT, '03_展开贴图.svg')
    open(tp, 'w', encoding='utf-8').write(tex_svg)
    png = cairosvg.svg2png(url=tp, output_width=1024, output_height=512,
                           background_color='#f7f4ec')
    tex = Image.open(io.BytesIO(png)).convert('RGB')
    tex.save(os.path.join(OUT, '03_展开贴图.png'))
    ta = np.asarray(tex).astype(np.float32) / 255.0
    TH, TW = ta.shape[:2]

    OW, OH = 1300, 1420
    cx, top, Hpx = OW / 2, 96.0, 1180.0
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    v = (yy - top) / Hpx
    vv = np.clip(v, 0, 1)
    prof = np.array([r_of(float(t)) for t in np.linspace(0, 1, 600)], dtype=np.float32)
    r = np.interp(vv, np.linspace(0, 1, 600), prof) * (Hpx / H)
    dx = xx - cx
    sinp = np.clip(dx / np.maximum(r, 1e-3), -1, 1)
    front = (v >= 0) & (v <= 1) & (np.abs(dx) <= r)
    u = (np.pi + np.arcsin(sinp)) / (2 * np.pi)

    # 双线性采样
    fx = np.clip(u * TW - 0.5, 0, TW - 1.001)
    fy = np.clip(vv * TH - 0.5, 0, TH - 1.001)
    x0, y0 = np.floor(fx).astype(np.int32), np.floor(fy).astype(np.int32)
    wx, wy = (fx - x0)[..., None], (fy - y0)[..., None]
    c00 = ta[y0, x0]; c10 = ta[y0, x0 + 1]; c01 = ta[y0 + 1, x0]; c11 = ta[y0 + 1, x0 + 1]
    col = (c00 * (1 - wx) * (1 - wy) + c10 * wx * (1 - wy) +
           c01 * (1 - wx) * wy + c11 * wx * wy)

    dr = np.gradient(prof, 1.0 / 599)
    rp = np.interp(vv, np.linspace(0, 1, 600), dr)
    theta = np.pi + np.arcsin(sinp)
    nx, ny, nz = np.sin(theta), -rp, np.cos(theta)
    L = np.array([-0.42, -0.52, 0.74], dtype=np.float32)
    L = L / np.linalg.norm(L)
    nl = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) + 1e-6
    lam = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / nl, 0, 1)
    Hh = (L + np.array([0, 0, 1], dtype=np.float32))
    Hh = Hh / np.linalg.norm(Hh)
    spec = np.clip((nx * Hh[0] + ny * Hh[1] + nz * Hh[2]) / nl, 0, 1) ** 30
    rim = (1 - np.abs(nz / nl)) ** 3.2

    shade = 0.90 + 0.20 * lam
    out = col * shade[..., None]
    out = out + spec[..., None] * 0.18
    out = out + rim[..., None] * 0.06 * np.array([0.78, 0.85, 1.0], dtype=np.float32)
    # 分水：水面自地平线以下渐入，至胫部渐出（无硬边）
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    band_v = sm((vv - 0.38) / 0.10) * (1 - sm((vv - 0.70) / 0.08))
    tint = np.array([0.80, 0.86, 0.95], dtype=np.float32)
    out = out * (1 - 0.22 * band_v[..., None]) + tint * (0.22 * band_v[..., None]) * 0.92
    out = np.clip(out, 0, 1)

    rgba = np.dstack([out, front.astype(np.float32)])
    img = Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA')
    page = Image.new('RGBA', (OW, OH), (253, 251, 244, 255))
    page.alpha_composite(img)

    # 口沿：内壁开口（椭圆），罩在器身之上
    from PIL import ImageDraw
    dr_ = ImageDraw.Draw(page, 'RGBA')
    rr = r_of(0.0) * (Hpx / H) * 0.98
    box = [cx - rr, top - rr * 0.26, cx + rr, top + rr * 0.26]
    dr_.ellipse(box, fill=(122, 140, 166, 255), outline=(38, 60, 92, 255), width=3)
    dr_.ellipse([box[0] + 8, box[1] + 5, box[2] - 8, box[3] - 4], fill=(70, 88, 114, 255))
    rr2 = r_of(1.0) * (Hpx / H)
    dr_.ellipse([cx - rr2, top + Hpx - rr2 * 0.13, cx + rr2, top + Hpx + rr2 * 0.13],
                fill=(206, 199, 184, 255), outline=(38, 60, 92, 255), width=3)
    page.convert('RGB').save(os.path.join(OUT, '03_上色.png'))
    print('color ok')

# ---------------------------------------------------------------- ④ 单文件 3D
def _tex_b64(art, ink='#16386f', w=1100):
    import cairosvg, base64
    svg = svg_doc(W, HH, art_to_svg(art, ink=ink, colored=True), '#f7f4ec')
    png = cairosvg.svg2png(bytestring=svg.encode('utf-8'),
                           output_width=w, output_height=int(w / 2),
                           background_color='#f7f4ec')
    return 'data:image/png;base64,' + base64.b64encode(png).decode()


def cmd_html():
    import base64
    three = open('/home/user/Doubao/chats/38459344203890434/zhiqi-shangxiang/'
                 'cases/yuhuchun/vendor/three.min.js', encoding='utf-8').read()

    line_art = Art(); band(line_art)
    tex_line = _tex_b64(line_art, ink='#16355f', w=1100)

    col_art = Art(); washes(col_art); band(col_art)
    tex_col = _tex_b64(col_art, ink='#0e2a54', w=1100)

    flat_svg = open(os.path.join(OUT, '01_平面线稿.svg'), encoding='utf-8').read()
    solid_svg = open(os.path.join(OUT, '02_立体线稿.svg'), encoding='utf-8').read()
    flat_svg = flat_svg.replace('<?xml version="1.0" encoding="UTF-8"?>', '')
    solid_svg = solid_svg.replace('<?xml version="1.0" encoding="UTF-8"?>', '')

    prof = [[round(r_of(i / 160.0), 2), round((1 - i / 160.0) * H, 2)] for i in range(161)]

    tpl = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
    col_b64 = base64.b64encode(open(os.path.join(OUT, '03_上色.png'), 'rb').read()).decode()
    html = (tpl.replace('__THREE__', three)
               .replace('__TEX_LINE__', tex_line)
               .replace('__TEX_COL__', tex_col)
               .replace('__PROF__', repr(prof))
               .replace('__FLAT__', flat_svg)
               .replace('__SOLID__', solid_svg)
               .replace('__COLOR_PNG__', col_b64))
    p = os.path.join(OUT, '04_咏鹅梅瓶.html')
    open(p, 'w', encoding='utf-8').write(html)
    print('html ok', round(os.path.getsize(p) / 1048576, 2), 'MB')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'flat'
    {'goose': cmd_goose, 'flat': cmd_flat, 'solid': cmd_solid, 'color': cmd_color, 'html': cmd_html}[cmd]()

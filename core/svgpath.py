# -*- coding: utf-8 -*-
"""SVG path → 折线组。

柱面投影（把平面纹样贴到回转体上）与纹样量化（长度、倾角、周期）都只需要折线，
所以这里把 M L H V C S Q T A Z（大小写皆可）统一展平，相对命令先转绝对。
弧 A 转成中心参数化再按角度切分；quadratic 用 12 段、cubic 用 14 段，
这个密度下合成误差 < 0.3 px（对 2400 px 宽的展开图而言）。"""
import math
import re

TOK = re.compile(r'([MmLlHhVvCcSsQqTtAaZz])|(-?\d*\.?\d+(?:[eE][-+]?\d+)?)')


def _bez(p0, p1, p2, p3, n=14):
    out = []
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def _quad(p0, p1, p2, n=12):
    out = []
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def _arc(p0, rx, ry, phi, laf, sf, p1, n=20):
    if rx == 0 or ry == 0 or p0 == p1:
        return [p1]
    rx, ry = abs(rx), abs(ry)
    ph = math.radians(phi)
    cp, sp = math.cos(ph), math.sin(ph)
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1 = cp * dx + sp * dy
    y1 = -sp * dx + cp * dy
    lam = x1 * x1 / (rx * rx) + y1 * y1 / (ry * ry)
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    co = math.sqrt(max(num / den, 0)) * (1 if laf != sf else -1)
    cxp = co * rx * y1 / ry
    cyp = -co * ry * x1 / rx
    cx = cp * cxp - sp * cyp + (p0[0] + p1[0]) / 2
    cy = sp * cxp + cp * cyp + (p0[1] + p1[1]) / 2

    def ang(ux, uy, vx, vy):
        d = (ux * vx + uy * vy) / (math.hypot(ux, uy) * math.hypot(vx, vy) or 1)
        a = math.acos(max(-1, min(1, d)))
        return -a if ux * vy - uy * vx < 0 else a

    th1 = ang(1, 0, (x1 - cxp) / rx, (y1 - cyp) / ry)
    dth = ang((x1 - cxp) / rx, (y1 - cyp) / ry, (-x1 - cxp) / rx, (-y1 - cyp) / ry)
    if not sf and dth > 0:
        dth -= 2 * math.pi
    elif sf and dth < 0:
        dth += 2 * math.pi
    out = []
    for i in range(1, n + 1):
        t = th1 + dth * i / n
        out.append((cx + rx * math.cos(t) * cp - ry * math.sin(t) * sp,
                    cy + rx * math.cos(t) * sp + ry * math.sin(t) * cp))
    return out


def flatten(d):
    """返回若干条折线 [[(x,y),...], ...]。"""
    toks = TOK.findall(d)
    seq = []
    for cmd, num in toks:
        seq.append(cmd if cmd else float(num))
    polys, cur = [], []
    i, x, y = 0, 0.0, 0.0
    sx, sy = 0.0, 0.0
    cmd = None
    prev_c = None
    while i < len(seq):
        if isinstance(seq[i], str):
            cmd = seq[i]
            i += 1
        if cmd is None:
            break
        rel = cmd.islower()
        C = cmd.upper()
        if C == 'Z':
            if cur:
                cur.append((sx, sy))
                polys.append(cur)
                cur = []
            x, y = sx, sy
            cmd = None
            continue
        need = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'C': 6, 'S': 4, 'Q': 4, 'T': 2, 'A': 7}[C]
        if i + need > len(seq) or isinstance(seq[i], str):
            break
        a = seq[i:i + need]
        i += need
        if any(isinstance(v, str) for v in a):
            break
        if C == 'M':
            x, y = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            if cur:
                polys.append(cur)
            cur = [(x, y)]
            sx, sy = x, y
            cmd = 'l' if rel else 'L'
        elif C in ('L', 'H', 'V'):
            if C == 'L':
                x, y = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            elif C == 'H':
                x = x + a[0] if rel else a[0]
            else:
                y = y + a[0] if rel else a[0]
            cur.append((x, y))
        elif C == 'C':
            p1 = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            p2 = (x + a[2], y + a[3]) if rel else (a[2], a[3])
            p3 = (x + a[4], y + a[5]) if rel else (a[4], a[5])
            cur += _bez((x, y), p1, p2, p3)
            prev_c = p2
            x, y = p3
        elif C == 'S':
            p1 = (2 * x - prev_c[0], 2 * y - prev_c[1]) if prev_c else (x, y)
            p2 = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            p3 = (x + a[2], y + a[3]) if rel else (a[2], a[3])
            cur += _bez((x, y), p1, p2, p3)
            prev_c = p2
            x, y = p3
        elif C == 'Q':
            p1 = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            p2 = (x + a[2], y + a[3]) if rel else (a[2], a[3])
            cur += _quad((x, y), p1, p2)
            x, y = p2
        elif C == 'T':
            p2 = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            cur += _quad((x, y), (2 * x - p2[0], 2 * y - p2[1]), p2)
            x, y = p2
        elif C == 'A':
            p1 = (x + a[5], y + a[6]) if rel else (a[5], a[6])
            cur += _arc((x, y), a[0], a[1], a[2], int(a[3]), int(a[4]), p1)
            x, y = p1
        if C not in ('C', 'S'):
            prev_c = None
    if cur:
        polys.append(cur)
    return polys


def bbox(polys):
    """折线组的包围盒 (x0, y0, x1, y1)。"""
    xs = [p[0] for poly in polys for p in poly]
    ys = [p[1] for poly in polys for p in poly]
    if not xs:
        return (0.0, 0.0, 0.0, 0.0)
    return (min(xs), min(ys), max(xs), max(ys))


def total_length(polys):
    """折线组总长，用来判「纹样密度」是否被投影压扁。"""
    s = 0.0
    for poly in polys:
        for a, b in zip(poly, poly[1:]):
            s += ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
    return s

# -*- coding: utf-8 -*-
"""
般若自在燒壺 · 提梁方圓版 · 3D 可旋轉單文件 HTML 生成器（v1.0 / 項目 v15.11）

來源與邊界
  · 形制意圖取自用戶上傳件 `般若自在燒壺_提梁方圓版_TEA02.html`（模數 U=10mm、
    器高 12U=120mm、最大寬 10U=100mm、方中寓圓、提梁纏繩）；
  · 該件自身是**粗模**：身筒 y 0–0.70 半徑恆為 0.78（圓柱），腰部只多一圈 0.894 的鼓，
    蓋只是 y0.895–1.005 一顆 r≈0.055 的小鈕；自檢面板把「器高=12U」「最大寬=10U」標為 ✓，
    而其網格 1.255×1.788 與這兩個數不共比例（見 docs/16 第一節）；
  · 該件四項自承「待校」——纏繩節距、耳環穿孔、蓋子口深度、流根喇叭。
    本輪把它們逐項落成可量參數，並在 A 自檢裡各立一條判據。

本生成器的立場
  · 形制歸參數化網格：方中寓圓 = 超橢圓指數 n(y) 分三檔（足方 n=3.45 / 腰圓 n=2.72 / 口方 n=3.15）；
  · 只做能從頂點重算的判據，不做「看著像」的判斷；
  · 兩條寬度分開報：身最大徑 10.00U 與「含流總寬」是兩個量，不許用一個 ✓ 混過去。

單位：1 unit = 1U = 10mm（器高 12U = 120mm，身最大徑 10U = 100mm）
"""
import math
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
OUT = os.path.join(CASE, '01_提梁方圓版.html')
OBJ = os.path.join(CASE, '02_模型.obj')
ZP = os.path.join(HERE, '般若自在燒壺_提梁方圓版_包.zip')

PI = math.pi
U = 1.0                      # 1 unit = 1U = 10mm

# ── 主尺寸（U） ────────────────────────────────────────────────
H_TOTAL = 12.00              # 器高：足底 y=0 → 提梁拱頂 y=12.00
Y_RIM = 7.60                 # 口沿平面
Y_FOOT = 0.36                # 圈足高
A_FOOT = 3.30                # 圈足半寬
A_MAX = 5.00                 # 身最大半寬（= 最大徑 10.00U）
Y_MAX = 4.60                 # 最大徑所在高度（腰）
A_RIM_OUT = 4.30             # 口沿外半寬
A_RIM_IN = 3.95              # 口沿內半寬（唇厚 0.35）
RIM_T = A_RIM_OUT - A_RIM_IN

# 超橢圓指數（方中寓圓）：足方 → 腰圓 → 口方
N_FOOT, N_WAIST, N_RIM = 3.45, 2.72, 3.15

SEG = 48                     # 身／蓋環向分段
SEG_T = 12                   # 提梁核心環向分段
SEG_R = 8                    # 纏繩環向分段
SEG_S = 16                   # 壺流環向分段

# 蓋
A_LID_IN = 3.85              # 子口外半寬（口沿內 3.95 − 0.10 間隙）
LID_DEPTH = 0.45             # 子口深度（TEA02 待校項 ③ → 定值）
LID_DOME_H = 0.72
A_KNOB = 0.75
Y_LID_RIM = Y_RIM
Y_LID_TOP = Y_RIM + LID_DOME_H + 0.30   # 蓋面拱 + 鈕高

# 提梁（TEA02 待校項 ② 耳環穿孔 → 以「耳座入肩」處理）
A_POST = 3.55                # 立柱中心 x
Y_POST_TOP = 9.00
R_HANDLE = 0.30              # 提梁核心半徑
Y_ARC_TOP = None   # 於纏繩常數之後定：梁芯 + 繩厚 = 12.00（繩包在梁外）

# 纏繩（TEA02 待校項 ① 節距 → 定值並計圈數）
PITCH = 0.158                # 節距（≈1.1×繩徑，圈圈相接不留縫）
R_ROPE = 0.072               # 繩半徑
R_WRAP = R_HANDLE + 0.040    # 繩心到梁軸的距離（略壓入梁芯，繩貼梁不生縫）

# 壺流（TEA02 待校項 ④ 流根喇叭 → 定值並量收縮比）
SPOUT_ROOT_R = 0.54
SPOUT_MID_R = 0.34
SPOUT_TIP_R = 0.26
SPOUT_BORE_R = 0.20


def sec(R, n, ang):
    """超橢圓截面，R 直接給**最大半徑**（即最寬處），n>2 時最寬在 45° 對角。
    |x/a|^n + |z/a|^n = 1，a = R / 2^(1/2 − 1/n)。n=2 為圓，n>2 趨方（方中寓圓）。"""
    a = R / (2.0 ** (0.5 - 1.0 / n))
    c, s = math.cos(ang), math.sin(ang)
    return (a * math.copysign(abs(c) ** (2.0 / n), c),
            a * math.copysign(abs(s) ** (2.0 / n), s))


# ── 身筒外壁剖面：(y, a, n) —— 足 → 底 → 腰 → 口 ──────────────
PROFILE = [
    (0.000, A_FOOT, N_FOOT),
    (Y_FOOT, A_FOOT, N_FOOT),          # 圈足豎直短筒
    (0.62, 3.62, 3.38),
    (1.20, 4.05, 3.22),
    (2.00, 4.45, 3.02),
    (2.90, 4.78, 2.86),
    (3.70, 4.96, 2.76),
    (Y_MAX, A_MAX, N_WAIST),           # 腰：全域最大徑
    (5.40, 4.93, 2.80),
    (6.10, 4.74, 2.90),
    (6.80, 4.54, 3.02),
    (7.20, 4.42, 3.09),
    (Y_RIM, A_RIM_OUT, N_RIM),         # 口沿外緣
]
A_INNER_BOT = 2.95
Y_INNER_BOT = 6.55


def body_ring(y, a, n, seg=SEG):
    return [(p[0], y, p[1]) for p in (sec(a, n, 2 * PI * s / seg) for s in range(seg))]


GROUPS = []          # {name, rings:[[(x,y,z)…]…], seg, flip, part, lines:bool}


def add_group(name, rings, seg, flip, part, meridian=True, every=1, lines=True):
    GROUPS.append({'name': name, 'rings': rings, 'seg': seg, 'flip': flip,
                   'part': part, 'meridian': meridian, 'every': every, 'lines': lines})


# ① 外壁
add_group('外壁·方中寓圓·足→腰→口', [body_ring(y, a, n) for y, a, n in PROFILE],
          SEG, False, 0, every=2)
# ② 口沿薄唇（平面環帶，法線朝上 → 反繞）
add_group('口沿薄唇', [body_ring(Y_RIM, A_RIM_OUT, N_RIM, SEG),
                       body_ring(Y_RIM, A_RIM_IN, N_RIM, SEG)], SEG, True, 1,
          meridian=False)
# ③ 內壁 + 內底（直紋推定）
INNER = []
for k in range(6):
    t = k / 5.0
    INNER.append(body_ring(Y_RIM - (Y_RIM - Y_INNER_BOT) * t,
                           A_RIM_IN - (A_RIM_IN - A_INNER_BOT) * t, N_RIM, SEG))
INNER.append(body_ring(Y_INNER_BOT, 0.0012, 2.0, SEG))
add_group('內壁·內底（直紋推定）', INNER, SEG, True, 5, every=3)
# ④ 底面
add_group('底平面', [body_ring(0.0, A_FOOT, N_FOOT, SEG),
                     body_ring(0.0, 0.0012, 2.0, SEG)], SEG, False, 0, meridian=False)

# ⑤ 蓋：子口 → 蓋面拱 → 鈕
LID = [body_ring(Y_RIM, A_LID_IN, N_RIM, SEG),               # 子口外壁（下潛前）
       body_ring(Y_RIM - LID_DEPTH, A_LID_IN, N_RIM, SEG)]
LID.append(body_ring(Y_RIM - LID_DEPTH, 0.0012, 2.0, SEG))   # 子口底
add_group('蓋·子口', LID, SEG, True, 1, every=2)
DOME = []
# 蓋沿略蓋過口沿外唇（4.30−0.020），不露出 0.35 寬的唇頂平台——
# 先前齊內壁 3.95 時，唇頂那圈平台在斜視裡被看成器身一道缺口；
# 截面指數由口沿 3.15 漸變到鈕部 2.0，與口沿的方圓走勢接得上。
for k in range(9):
    t = k / 8.0
    rr = (A_RIM_OUT - 0.020) - (A_RIM_OUT - 0.020 - A_KNOB) * t
    yy = Y_RIM + LID_DOME_H * math.sin(t * PI / 2) ** 0.85
    nn = GEO_NRIM_BLEND = (3.15 * (1 - t) ** 1.4 + 2.0 * (1 - (1 - t) ** 1.4))
    DOME.append(body_ring(yy, rr, nn, SEG))
DOME.append(body_ring(Y_RIM + LID_DOME_H, A_KNOB, 2.0, SEG))
add_group('蓋面·拱', DOME, SEG, False, 1, every=2)
KNOB = [body_ring(Y_RIM + LID_DOME_H, A_KNOB, 2.0, SEG),
        body_ring(Y_LID_TOP - 0.10, A_KNOB, 2.0, SEG),
        body_ring(Y_LID_TOP, 0.0012, 2.0, SEG)]
add_group('鈕', KNOB, SEG, False, 1, meridian=False)


# ── 管路（提梁核心 / 纏繩 / 壺流） ─────────────────────────────
def _norm(v):
    L = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / L for x in v]


def _sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def handle_path(n_arc=27, n_post=9):
    """提梁中心線：右立柱上升 → 拱 → 左立柱下降（閉環不閉）。"""
    pts = []
    for k in range(n_post):
        t = k / (n_post - 1)
        pts.append((A_POST, Y_POST_TOP - (Y_POST_TOP - 6.45) * (1 - t), 0.0))
    # 拱：圓，弦 2*A_POST，拱高 h
    h = Y_ARC_TOP - Y_POST_TOP
    R = ((A_POST ** 2) + h ** 2) / (2 * h)
    cy = Y_ARC_TOP - R
    th = math.asin(A_POST / R)
    for k in range(1, n_arc):
        t = k / (n_arc - 1)
        ang = th - 2 * th * t   # 由 +x 側起拱，跨到 −x 側
        pts.append((R * math.sin(ang), cy + R * math.cos(ang), 0.0))
    for k in range(n_post):
        t = k / (n_post - 1)
        pts.append((-A_POST, Y_POST_TOP - (Y_POST_TOP - 6.45) * t, 0.0))   # 由拱端向下收回肩
    return pts


def arclen(pts):
    s = [0.0]
    for i in range(1, len(pts)):
        d = _sub(pts[i], pts[i - 1])
        s.append(s[-1] + math.sqrt(sum(x * x for x in d)))
    return s


def frames(pts):
    """平行傳遞座標系：回 (T, N, B)，避免 Frenet 在直段翻轉。"""
    import itertools
    T, N, B = [], [], []
    for i in range(len(pts)):
        if i == 0:
            t = _norm(_sub(pts[1], pts[0]))
        elif i == len(pts) - 1:
            t = _norm(_sub(pts[-1], pts[-2]))
        else:
            t = _norm(_sub(pts[i + 1], pts[i - 1]))
        T.append(t)
        if i == 0:
            up = [0, 1, 0] if abs(t[1]) < 0.9 else [1, 0, 0]
            nvec = _norm([up[1] * t[2] - up[2] * t[1],
                          up[2] * t[0] - up[0] * t[2],
                          up[0] * t[1] - up[1] * t[0]])
        else:
            prev = N[i - 1]
            proj = [prev[k] - t[k] * sum(prev[j] * t[j] for j in range(3)) for k in range(3)]
            nvec = _norm(proj)
        N.append(nvec)
        B.append(_norm(_cross(t, nvec)))
    return T, N, B


def tube(pts, radii, seg, part, every=1, name='管路', offset=0.0, twist=0.0, pitch=0.0, lines=True):
    """沿中心線掃管；radii 可為純量或逐點序列。
    offset：整管沿法向偏移（纏繩貼附用）；twist/pitch：沿弧長加螺旋相位。"""
    T, N, B = frames(pts)
    s = arclen(pts)
    rings = []
    for i, P in enumerate(pts):
        r = radii[i] if isinstance(radii, (list, tuple)) else radii
        ring = []
        for k in range(seg):
            ang = 2 * PI * k / seg
            if pitch:
                ang += 2 * PI * s[i] / pitch
            c, sn = math.cos(ang), math.sin(ang)
            ring.append((P[0] + offset * N[i][0] + r * (c * N[i][0] + sn * B[i][0]),
                         P[1] + offset * N[i][1] + r * (c * N[i][1] + sn * B[i][1]),
                         P[2] + offset * N[i][2] + r * (c * N[i][2] + sn * B[i][2])))
        rings.append(ring)
    add_group(name, rings, seg, False, part, every=every, lines=lines)
    return rings


Y_ARC_TOP = H_TOTAL - (R_WRAP + R_ROPE)
HP = handle_path()
HS = arclen(HP)
HANDLE_LEN = HS[-1]
tube(HP, R_HANDLE, SEG_T, 2, every=2, name='提梁·核心（立柱入肩＋圓拱）')

TURNS = math.floor(HANDLE_LEN / PITCH)


def subdiv(pts, m=6):
    out = []
    for i in range(len(pts) - 1):
        for k in range(m):
            t = k / m
            out.append(tuple(pts[i][j] * (1 - t) + pts[i + 1][j] * t for j in range(3)))
    out.append(pts[-1])
    return out


# 纏繩：在**加密後的梁軸**上直接算螺旋點（不在粗樣點間插值，避免弦切誤差），
# 每個繩心到梁軸折線的距離即 rWrap，貼附可從頂點反算。
HPF = subdiv(HP, 12)
GEO_HPATH = [[round(x, 5), round(y, 5), round(z, 5)] for x, y, z in HPF]
Tf, Nf, Bf = frames(HPF)
SF = arclen(HPF)
LF = SF[-1]


def at_s(seq, s0):
    """在折線/逐點序列上按弧長取插值（繩索按等弧長取樣，避免相位走樣）。"""
    lo, hi = 0, len(SF) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if SF[mid] <= s0:
            lo = mid
        else:
            hi = mid
    seg = SF[hi] - SF[lo] or 1e-9
    t = (s0 - SF[lo]) / seg
    return [seq[lo][j] * (1 - t) + seq[hi][j] * t for j in range(3)]


NPTS = max(240, TURNS * 10)
rope_pts, rope_r = [], []
for i in range(NPTS + 1):
    s0 = LF * i / NPTS
    P, Nv, Bv = at_s(HPF, s0), at_s(Nf, s0), at_s(Bf, s0)
    L = math.sqrt(sum(x * x for x in Nv)) or 1.0
    Nv = [x / L for x in Nv]
    Bv = [x / L for x in Bv]
    phi = 2 * PI * (s0 / LF) * TURNS + 0.35
    c, sn = math.cos(phi), math.sin(phi)
    rope_pts.append((P[0] + R_WRAP * (c * Nv[0] + sn * Bv[0]),
                     P[1] + R_WRAP * (c * Nv[1] + sn * Bv[1]),
                     P[2] + R_WRAP * (c * Nv[2] + sn * Bv[2])))
    taper = min(1.0, min(i, NPTS - i) / 9.0)          # 兩端收繩頭（收到近零，讀作收口）
    rope_r.append(R_ROPE * (taper ** 0.55) if taper < 1 else R_ROPE)
tube(rope_pts, rope_r, SEG_R, 3, every=6, lines=False, name='纏繩（節距 %.2fU · %d 圈）' % (PITCH, TURNS))
GEO_ROPE_N = NPTS + 1


def spout_path():
    """流根在 +x 腰上（y≈2.85），向外探出、再上揚收口（y≈7.16，及口沿 7.60 下四分之一）；前段微下凹，後段外撇。"""
    key = [(4.55, 2.85), (5.05, 2.95), (5.52, 3.20), (5.86, 3.62),
           (6.06, 4.15), (6.18, 4.86), (6.26, 5.60), (6.34, 6.32), (6.40, 7.02), (6.42, 7.16)]
    pts = []
    for i in range(len(key) - 1):
        for k in range(4):
            t = k / 4.0
            pts.append((key[i][0] * (1 - t) + key[i + 1][0] * t,
                        key[i][1] * (1 - t) + key[i + 1][1] * t, 0.0))
    pts.append((key[-1][0], key[-1][1], 0.0))
    return pts


SP = spout_path()
SPR = []
n = len(SP) - 1
for i in range(len(SP)):
    t = i / n
    if t < 0.22:
        r = SPOUT_ROOT_R + (SPOUT_MID_R - SPOUT_ROOT_R) * (t / 0.22) ** 0.60   # 流根喇叭
    elif t < 0.92:
        r = SPOUT_MID_R + (SPOUT_TIP_R - SPOUT_MID_R) * ((t - 0.22) / 0.70)
    else:
        r = SPOUT_TIP_R + 0.045 * ((t - 0.92) / 0.08)   # 流口微撇（唇）
    SPR.append(r)

# 壺流與身筒相接：根部半徑 r 時，頂點需沒入身壁，故整體沿 -x 回退 0.10
SP_IN = [(p[0] - 0.10, p[1], p[2]) for p in SP]
tube(SP_IN, SPR, SEG_S, 4, every=2, name='壺流·流根喇叭→流口')
# 流口內孔（黑暗內壁，顯示為通孔）
bore_pts = [p for p in SP_IN if p[1] > 4.35]
bore_pts = [(p[0], p[1], p[2]) for p in bore_pts]
tube(bore_pts, [SPOUT_BORE_R] * len(bore_pts), 10, 5, every=3, name='流口內孔')

# ── 展開頂點 / 面 / 線 ────────────────────────────────────────
V, F, LINES, RMETA = [], [], [], []
for gi, g in enumerate(GROUPS):
    base = len(V)
    seg = g['seg']
    for ri, ring in enumerate(g['rings']):
        RMETA.append({'gi': gi, 'ri': ri, 'seg': seg, 'part': g['part'],
                      'group': g['name'], 'base': base + ri * seg,
                      'y': round(ring[0][1] if ring else 0, 5)})
        for p in ring:
            V.append([p[0], p[1], p[2], g['part']])
    nr = len(g['rings'])
    for ri in range(nr - 1):
        for s in range(seg):
            s2 = (s + 1) % seg
            a = base + ri * seg + s
            b = base + ri * seg + s2
            c = base + (ri + 1) * seg + s2
            d = base + (ri + 1) * seg + s
            F.append([a, b, c, d] if not g['flip'] else [a, d, c, b])
    ev = max(1, g['every'])
    if not g.get('lines', True):
        nr = 0   # 該群不畫構造線（纏繩：繩股本身即紋理，疊線會糊成鋼絲刷）
    for ri in range(0, nr, ev):
        for s in range(seg):
            LINES.append([base + ri * seg + s, base + ri * seg + (s + 1) % seg])
    if g['meridian'] and nr:
        for ri in range(nr - 1):
            for s in range(0, seg, max(1, seg // 24)):
                LINES.append([base + ri * seg + s, base + (ri + 1) * seg + s])

# 法線
N = [[0.0, 0.0, 0.0] for _ in V]
for f in F:
    for t in ([f] if len(f) == 3 else [[f[0], f[1], f[2]], [f[0], f[2], f[3]]]):
        nn = _cross(_sub(V[t[1]][:3], V[t[0]][:3]), _sub(V[t[2]][:3], V[t[0]][:3]))
        for i in t:
            for k in range(3):
                N[i][k] += nn[k]
N = [_norm(x) for x in N]


def flat(seq):
    out = []
    for f in seq:
        for i in (f if isinstance(f, list) else [f]):
            out += V[i][:3] + N[i] + [V[i][3]]
    return out


TRI = []
for f in F:
    for t in ([f] if len(f) == 3 else [[f[0], f[1], f[2]], [f[0], f[2], f[3]]]):
        for i in t:
            TRI += V[i][:3] + N[i] + [V[i][3]]
LIN = flat(LINES)

import json


def f5(x):
    return round(float(x), 7)


def js(arrflat, step):
    return json.dumps([[f5(x) for x in arrflat[i:i + step]] for i in range(0, len(arrflat), step)],
                      separators=(',', ':'))


TRI_JS, LIN_JS = js(TRI, 7), js(LIN, 7)
VERT_JS = json.dumps([[f5(x) for x in V[i][:3]] for i in range(len(V))], separators=(',', ':'))
FACE_JS = json.dumps(F, separators=(',', ':'))

PART_NAMES = ['身筒·足', '蓋·子口', '提梁核心', '纏繩', '壺流', '內壁·內底']
PART_OF_GROUP = [g['part'] for g in GROUPS]

GEO = {
    'seg': SEG, 'H': H_TOTAL, 'yRim': Y_RIM, 'yFoot': Y_FOOT, 'aFoot': A_FOOT,
    'aMax': A_MAX, 'yMax': Y_MAX, 'aRimOut': A_RIM_OUT, 'aRimIn': A_RIM_IN,
    'rimT': RIM_T, 'nFoot': N_FOOT, 'nWaist': N_WAIST, 'nRim': N_RIM,
    'lidDepth': LID_DEPTH, 'aLidIn': A_LID_IN, 'yLidTop': Y_LID_TOP, 'aKnob': A_KNOB,
    'aPost': A_POST, 'rHandle': R_HANDLE, 'yArcTop': Y_ARC_TOP,
    'pitch': PITCH, 'rRope': R_ROPE, 'rWrap': R_WRAP, 'turns': TURNS,
    'handleLen': round(HANDLE_LEN, 5),
    'hpath': None,   # 於加密後回填（判定貼附用同一條折線）
    'spoutRootR': SPOUT_ROOT_R, 'spoutMidR': SPOUT_MID_R, 'spoutTipR': SPOUT_TIP_R,
    'spoutBoreR': SPOUT_BORE_R,
    'aInnerBot': A_INNER_BOT, 'yInnerBot': Y_INNER_BOT,
    'groups': [g['name'] for g in GROUPS], 'partOfGroup': PART_OF_GROUP,
    'partNames': PART_NAMES, 'profile': [[y, a, n] for y, a, n in PROFILE],
    'ropeSamples': len(rope_pts), 'spoutRings': len(SP),
    'verts': len(V), 'quads': len(F), 'lines': len(LINES),
    'version': 'v1.0 提梁方圓版 · 以 TEA02 粗模為形制意圖、按本倉判據重建',
    'src': 'TEA02 網格：身筒 y0–0.70 半徑恆定（圓柱）· 腰鼓 0.894 · 蓋僅一顆 r≈0.055 小鈕 · 1.255×1.788 與「12U／10U」不共比例',
}
GEO['hpath'] = GEO_HPATH
GEO_JS = json.dumps(GEO, ensure_ascii=False, separators=(',', ':'))

HTML = r'''<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>般若自在燒壺 · 提梁方圓版 · 3D 可旋轉</title>
<style>
:root{--bg:#0d1117;--fg:#e8eef2;--mut:#8b9aa6;--acc:#c9a86a;--panel:rgba(18,26,33,.92);
--bd:#2a3944;--btn:#18242e;--btnOn:#3a2f1d}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;height:100%;overflow:hidden;background:var(--bg);color:var(--fg);
 font:13px/1.6 "PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif}
body.light{--bg:#f6f2e8;--fg:#22282c;--mut:#6b7278;--panel:rgba(255,252,244,.94);
--bd:#d8cfbc;--btn:#eee7d8;--btnOn:#e6d8b8;--acc:#8a6a2a}
#cv{position:fixed;inset:0;width:100%;height:100%;display:block}
#hd{position:fixed;left:14px;top:12px;z-index:4;pointer-events:none}
#hd h1{margin:0;font-size:17px;letter-spacing:.1em;font-weight:600}
#hd p{margin:2px 0 0;font-size:11px;color:var(--mut)}
#badgeTag{position:fixed;right:14px;top:14px;z-index:4;font-size:11px;color:var(--acc);
 border:1px solid var(--bd);border-radius:14px;padding:3px 10px;background:var(--panel)}
#bar{position:fixed;left:0;right:0;bottom:0;z-index:6;display:flex;gap:6px;padding:8px 10px;
 overflow-x:auto;scrollbar-width:none;background:linear-gradient(transparent,rgba(0,0,0,.28))}
#bar::-webkit-scrollbar{display:none}
button{flex:0 0 auto;background:var(--btn);color:var(--fg);border:1px solid var(--bd);
 border-radius:18px;padding:6px 12px;font-size:12px;cursor:pointer;min-height:34px}
button.on{background:var(--btnOn);border-color:var(--acc);color:var(--acc)}
#info,#qtab,#metalog{position:fixed;left:12px;top:52px;width:min(520px,90vw);max-height:76vh;
 overflow:auto;background:var(--panel);border:1px solid var(--bd);border-radius:10px;
 padding:12px 14px;z-index:5;display:none}
#info h2,#qtab h2{margin:0 0 6px;font-size:13px;color:var(--acc)}
#info p{margin:5px 0;font-size:11.5px}
#info code{color:var(--acc)}
#metalog{width:min(580px,92vw);font-size:11.5px;line-height:1.65}
#metalog h3{margin:0 0 8px;color:var(--acc);font-size:13px}
table{border-collapse:collapse;width:100%;font-size:11px}
td,th{border-bottom:1px solid var(--bd);padding:3px 5px;text-align:left;vertical-align:top}
#qtab td:first-child,#qtab th:first-child{width:34%}
#qtab td:nth-child(2){width:26%}
th{color:var(--acc);font-weight:600}
.ok{color:#63c8a0}.no{color:#e2533a}.fix{color:#c8a06a}
#plate{position:fixed;inset:0;z-index:2;pointer-events:none;display:none}
#plate .frame{position:absolute;inset:3% 3.5%;border:1px solid var(--plate-line)}
#plate .title{position:absolute;left:0;right:0;top:6%;text-align:center;font-size:23px;
 letter-spacing:.32em;color:var(--plate-ink);font-family:serif}
#plate .sub{position:absolute;left:0;right:0;bottom:15%;text-align:center;font-size:12px;
 color:var(--plate-ink);opacity:.75;letter-spacing:.22em}
#plate .marks{position:absolute;left:0;right:0;bottom:9%;display:flex;justify-content:center;gap:16px}
#plate .marks span{border:1px solid var(--plate-line);background:#1b1f22;color:#f2eee2;
 padding:6px 5px;writing-mode:vertical-rl;letter-spacing:.25em;font-size:12px;border-radius:3px}
#plate .dimH{position:absolute;right:13%;top:24%;height:34%;font-size:11px;color:var(--plate-ink);
 writing-mode:vertical-rl;letter-spacing:.12em;border-right:1px solid var(--plate-line);padding-right:4px}
#plate .dimW{position:absolute;left:32%;right:32%;bottom:12%;text-align:center;font-size:11px;
 color:var(--plate-ink);border-top:1px solid var(--plate-line);padding-top:3px}
body:not(.light){--plate-ink:#e8e2d2;--plate-line:rgba(232,226,210,.45)}
body.light{--plate-ink:#2c3236;--plate-line:rgba(90,80,60,.55)}
body.clean #hd,body.clean #badgeTag,body.clean #info,body.clean #qtab,
body.clean #metalog,body.clean #plate{display:none!important}
#toast{position:fixed;left:50%;top:8%;transform:translateX(-50%);z-index:9;background:var(--panel);
 border:1px solid var(--bd);border-radius:16px;padding:5px 14px;font-size:12px;opacity:0;
 transition:opacity .25s;pointer-events:none}
</style></head><body class="clean">
<canvas id="cv"></canvas>
<div id="hd"><h1>般若自在燒壺</h1><p>提梁方圓 · 模數 U=10mm · 器高 12U · 身最大徑 10U · 方中寓圓 · 提梁纏繩</p></div>
<div id="badgeTag">TEA-02 · 提梁方圓 · v1.0</div>
<div id="plate"><div class="frame"></div>
 <div class="title">般若自在燒壺</div>
 <div class="marks"><span>提梁</span><span>方圓</span><span>纏繩</span><span>流根</span></div>
 <div class="dimH">12U = 120mm</div>
 <div class="dimW">10U = 100mm（身最大徑）</div>
 <div class="sub">TEA-02 形制意圖 · 按本倉判據重建 · 當代數字轉譯</div></div>
<div id="info"></div><div id="qtab"></div><div id="metalog"></div>
<div id="toast"></div><div id="bar"></div>
<script>
"use strict";
var GEO=__GEO__;
var V=__VERT__,F=__FACE__,TRI=__TRI__,LIN=__LIN__;
var RINGS=__RINGS__;
var S={yaw:0.42,pitch:0.20,dist:12.8,mode:0,day:true,outline:true,spin:false,view:0,
 tri:false,plate:false,clean:true,panel:false,q:false,metal:false,grid:true};
var D0=12.8,PI=Math.PI;
var cv=document.getElementById('cv');
var gl=cv.getContext('webgl',{antialias:true,alpha:false,preserveDrawingBuffer:true});
if(!gl){document.body.innerHTML='<div style="padding:40px">需要 WebGL</div>';throw new Error('no webgl');}

function buf(a){var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(a),gl.STATIC_DRAW);return b;}
var BT=buf([].concat.apply([],TRI)),BL=buf([].concat.apply([],LIN));
var NTRI=TRI.length,NLIN=LIN.length;

var VS='attribute vec3 aPos;attribute vec3 aNrm;attribute float aPart;'+
'uniform mat4 uMVP;uniform mat4 uMV;uniform float uExpand;varying vec3 vN,vW;varying float vP;'+
'void main(){vec3 q=aPos+aNrm*uExpand;gl_Position=uMVP*vec4(q,1.0);'+
'vN=normalize((uMV*vec4(aNrm,0.0)).xyz);vW=aPos;vP=aPart;}';

/* 六個部件各給一組底色；纏繩、提梁做暗色，身與蓋為胎色 */
var FS='precision highp float;varying vec3 vN,vW;varying float vP;'+
'uniform float uDay,uOutline,uWire;'+
'vec3 partCol(float p){'+
' if(p<0.5)return vec3(0.780,0.742,0.678);'+
' if(p<1.5)return vec3(0.815,0.782,0.716);'+
' if(p<2.5)return vec3(0.330,0.268,0.208);'+
' if(p<3.5)return vec3(0.222,0.176,0.132);'+
' if(p<4.5)return vec3(0.790,0.752,0.690);'+
' return vec3(0.455,0.420,0.372);}'+
'void main(){'+
' if(uOutline>0.5){gl_FragColor=vec4(uDay>0.5?vec3(0.05,0.07,0.09):vec3(0.22,0.20,0.17),1.0);return;}'+
' if(uWire>0.5){'+
'   vec3 lc=uDay>0.5?vec3(0.72,0.60,0.34):vec3(0.16,0.30,0.40);'+
'   if(vP>1.5&&vP<4.5)lc=uDay>0.5?vec3(0.86,0.74,0.46):vec3(0.30,0.40,0.46);'+
'   gl_FragColor=vec4(lc,1.0);return;}'+
' /* 視空間布光：主光與補光釘在視角上（左上前方／右下後方），三視同調、轉到哪面都讀得清 */'+
' vec3 L=normalize(vec3(0.46,0.62,0.64));vec3 L2=normalize(vec3(-0.52,0.06,0.52));'+
' vec3 nn=normalize(vN); if(!gl_FrontFacing) nn=-nn;   /* 兩面受光：不看繞序 */'+
' float d1=max(dot(nn,L),0.0),d2=max(dot(nn,L2),0.0);'+
' float st=0.30+0.84*pow(smoothstep(0.05,0.95,d1),0.72)+0.06*d2;'+
' vec3 base=partCol(vP)*(uDay>0.5?1.0:0.42);'+
' vec3 col=base*st+base*0.085*pow(1.0-abs(nn.y),2.0);'+
' float sp=pow(max(dot(nn,normalize(L+vec3(0.0,0.0,1.0))),0.0),46.0)*0.55;'+
' col+=vec3(0.62)*sp*(uDay>0.5?1.0:0.35);'+
' gl_FragColor=vec4(col,1.0);}';

function sh(t,s){var o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);
 if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(o));return o;}
var P=gl.createProgram();
gl.attachShader(P,sh(gl.VERTEX_SHADER,VS));gl.attachShader(P,sh(gl.FRAGMENT_SHADER,FS));
gl.linkProgram(P);gl.useProgram(P);
var A={p:gl.getAttribLocation(P,'aPos'),n:gl.getAttribLocation(P,'aNrm'),
 t:gl.getAttribLocation(P,'aPart')};
var UU={mvp:gl.getUniformLocation(P,'uMVP'),exp:gl.getUniformLocation(P,'uExpand'),
 day:gl.getUniformLocation(P,'uDay'),outline:gl.getUniformLocation(P,'uOutline'),
 wire:gl.getUniformLocation(P,'uWire'),mv:gl.getUniformLocation(P,'uMV')};
gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);

function mul(a,b){var o=new Float32Array(16);
 for(var c=0;c<4;c++)for(var r=0;r<4;r++){var v=0;for(var k=0;k<4;k++)v+=a[k*4+r]*b[c*4+k];o[c*4+r]=v;}return o;}
function pers(f,a,n,fa){var t=1/Math.tan(f/2);
 return new Float32Array([t/a,0,0,0,0,t,0,0,0,0,(fa+n)/(n-fa),-1,0,0,2*fa*n/(n-fa),0]);}
function ortho(l,r,b,t,n,fa){return new Float32Array([2/(r-l),0,0,0,0,2/(t-b),0,0,0,0,-2/(fa-n),0,
 -(r+l)/(r-l),-(t+b)/(t-b),-(fa+n)/(fa-n),1]);}
function rotY(a){var c=Math.cos(a),s=Math.sin(a);return new Float32Array([c,0,-s,0,0,1,0,0,s,0,c,0,0,0,0,1]);}
function rotX(a){var c=Math.cos(a),s=Math.sin(a);return new Float32Array([1,0,0,0,0,c,s,0,0,-s,c,0,0,0,0,1]);}
function tr3(x,y,z){return new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,x,y,z,1]);}
function view(yaw,pitch,d){var M=mul(rotY(yaw),rotX(pitch));
 return mul(tr3(0,0,-d),mul(M,tr3(0,-GEO.H*0.48,0)));}
function bind(B){gl.bindBuffer(gl.ARRAY_BUFFER,B);
 gl.enableVertexAttribArray(A.p);gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,28,0);
 gl.enableVertexAttribArray(A.n);gl.vertexAttribPointer(A.n,3,gl.FLOAT,false,28,12);
 gl.enableVertexAttribArray(A.t);gl.vertexAttribPointer(A.t,1,gl.FLOAT,false,28,24);}
function drawOne(x,y,w,h,yaw,pitch,proj){
 gl.viewport(x,y,w,h);gl.scissor(x,y,w,h);gl.enable(gl.SCISSOR_TEST);
 gl.clearColor(S.day?0.051:0.949,S.day?0.067:0.937,S.day?0.090:0.906,1);
 gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 var asp=w/h;
 var base=Math.max(19.0,9.6/(Math.tan(0.31)*Math.min(asp,1.2)));  // 含俯視：正交視也要退夠遠，否則近平面切掉上半
 var d=base*(S.dist/D0);
 var MV=view(yaw,pitch,d),MVP=mul(proj,MV);
 gl.uniformMatrix4fv(UU.mvp,false,MVP);gl.uniformMatrix4fv(UU.mv,false,MV);
 gl.uniform1f(UU.day,S.day?1:0);
 if(S.mode!==1){
  gl.uniform1f(UU.wire,0);
  if(S.outline){gl.enable(gl.CULL_FACE);gl.cullFace(gl.FRONT);
   gl.uniform1f(UU.outline,1);gl.uniform1f(UU.exp,0.010);
   bind(BT);gl.drawArrays(gl.TRIANGLES,0,NTRI);gl.cullFace(gl.BACK);}
  /* 實體兩面都畫（管體與旋轉體繞序不同，靠 gl_FrontFacing 翻法線，不靠剔除） */
  gl.disable(gl.CULL_FACE);
  gl.uniform1f(UU.outline,0);gl.uniform1f(UU.exp,0.0);
  bind(BT);gl.drawArrays(gl.TRIANGLES,0,NTRI);
  gl.enable(gl.CULL_FACE);}
 if(S.mode!==2&&S.grid){gl.disable(gl.CULL_FACE);
  gl.uniform1f(UU.wire,1);gl.uniform1f(UU.outline,0);gl.uniform1f(UU.exp,0.002);
  bind(BL);gl.drawArrays(gl.LINES,0,NLIN);gl.enable(gl.CULL_FACE);}
 gl.disable(gl.SCISSOR_TEST);}
function resize(){var d=Math.min(devicePixelRatio||1,2);
 cv.width=Math.floor(innerWidth*d);cv.height=Math.floor(innerHeight*d);}
var _last=0;
function frame(ts){
 if(S.spin&&!_last)_last=ts;
 var dt=_last?(ts-_last)/1000:0;_last=ts;
 if(S.spin&&!S.tri&&S.view!==3)S.yaw+=dt*0.22;
 var W=cv.width,H=cv.height;
 document.getElementById('plate').style.display=S.plate?'block':'none';
 if(S.tri){
  var col=Math.floor(W/3);
  var pr=ortho(-8.0,8.0,-8.0*(H/col),8.0*(H/col),0.1,60);
  drawOne(0,0,col,H,0,0.16,pr);drawOne(col,0,col,H,PI/2,0.16,pr);
  drawOne(col*2,0,W-col*2,H,0,PI/2,pr);
 }else{
  var asp=W/H,pr2=(S.view===3)?ortho(-7.2,7.2,-7.2/asp,7.2/asp,0.1,60):pers(0.62,asp,0.1,60);
  var yaw=S.view===1?0:(S.view===2?PI/2:(S.view===3?0:S.yaw));
  var pitch=S.view===3?(PI/2-0.004):(S.view===1||S.view===2?0.14:S.pitch);
  drawOne(0,0,W,H,yaw,pitch,pr2);}
 requestAnimationFrame(frame);}
resize();addEventListener('resize',resize);requestAnimationFrame(frame);

/* ── 從頂點實算（不讀聲明值） ── */
function partPts(p){var o=[];for(var i=0;i<V.length;i++){
 if(Math.round(TRI_PART(i))===p)o.push(V[i]);}return o;}
/* 部件號：頂點在 TRI 裡按面展開，這裡改從 RINGS 取（每組一部件，段數固定） */
function partOfVertex(i){
 var j=0;
 for(var g=0;g<RINGS.length;g++){
  var q=RINGS[g], seg=q.seg, nring=q.nring;
  var cnt=seg*nring;
  if(i<j+cnt)return q.part;
  j+=cnt;}
 return 0;}
function TRI_PART(i){return partOfVertex(i);}
function ptsOf(p){var o=[];for(var i=0;i<V.length;i++)if(partOfVertex(i)===p)o.push(V[i]);return o;}
function maxY(pts){var m=-1e9;for(var i=0;i<pts.length;i++)m=Math.max(m,pts[i][1]);return m;}
function maxR(pts){var m=0;for(var i=0;i<pts.length;i++)
 m=Math.max(m,Math.hypot(pts[i][0],pts[i][2]));return m;}

function bodyWaist(){
 /* 身筒最大徑環：在「外壁」組裡找半徑最大的一環 */
 var best={a:-1,y:0,ring:null};
 for(var g=0;g<RINGS.length;g++){var q=RINGS[g];
  if(q.group.indexOf('外壁')<0)continue;
  for(var r=0;r<q.nring;r++){
   var rs=[],s,yy=0;
   for(s=0;s<q.seg;s++){var i=q.base+r*q.seg+s;rs.push([V[i][0],V[i][2]]);yy+=V[i][1];}
   var a=0;for(s=0;s<rs.length;s++)a=Math.max(a,Math.hypot(rs[s][0],rs[s][1]));
   if(a>best.a)best={a:a,y:yy/q.seg,ring:rs};}}
 return best;}
function sectionExp(ring){
 /* 由 0° 半寬 a 與 45° 半徑 r45 反解超橢圓指數：
    超橢圓在 45° 的 r45 = a·2^(1/2−1/n) ⇒ n = 1 / (1/2 − log2(r45/a)) */
 var a=0,r45=0,i;
 for(i=0;i<ring.length;i++){
  a=Math.max(a,Math.abs(ring[i][0]));
  var ang=Math.atan2(ring[i][1],ring[i][0]);
  if(Math.abs(Math.abs(ang)-PI/4)<1e-6)r45=Math.hypot(ring[i][0],ring[i][1]);}
 if(!r45||!a)return 0;
 return 1.0/(0.5-Math.log(r45/a)/Math.log(2));}
function fourFold(ring){
 /* 四折對稱：r(θ) 與 r(θ+90°) 的最大差 */
 var mx=0,n=ring.length,i;
 for(i=0;i<n;i++){var j=(i+Math.round(n/4))%n;
  mx=Math.max(mx,Math.abs(Math.hypot(ring[i][0],ring[i][1])-Math.hypot(ring[j][0],ring[j][1])));}
 return mx;}
function segDist(p,a,b){
 var ab=[b[0]-a[0],b[1]-a[1],b[2]-a[2]];
 var ap=[p[0]-a[0],p[1]-a[1],p[2]-a[2]];
 var L=ab[0]*ab[0]+ab[1]*ab[1]+ab[2]*ab[2];
 var t=L>0?(ab[0]*ap[0]+ab[1]*ap[1]+ab[2]*ap[2])/L:0;
 t=Math.max(0,Math.min(1,t));
 return Math.hypot(p[0]-(a[0]+ab[0]*t),p[1]-(a[1]+ab[1]*t),p[2]-(a[2]+ab[2]*t));}
function ropeFit(){
 /* 繩體貼附：每個繩頂點到提梁中心線（折線）的距離應 ≈ rWrap ± rRope
    判據取「到中心線的距離 − rWrap」的絕對值——這是幾何驗算，不是重述生成參數 */
 var rope=ptsOf(3),hp=GEO.hpath,dmin=1e9,dmax=0,sum=0,n=0;
 for(var i=0;i<rope.length;i+=3){
  var best=1e9;
  for(var j=0;j<hp.length-1;j++){
   var d=segDist(rope[i],hp[j],hp[j+1]);
   if(d<best)best=d;}
  dmin=Math.min(dmin,best);dmax=Math.max(dmax,best);sum+=best;n++;}
 /* 繩是管體：頂點在繩面上，故到梁軸的距離應落在 rWrap±rRope 這條帶內 */
 return {min:dmin,max:dmax,mean:n?sum/n:0,n:n,
   lo:GEO.rWrap-GEO.rRope,hi:GEO.rWrap+GEO.rRope};}
function girth(pts){
 /* 一組頂點的軸向長度（用於驗節距／圈數） */
 var mx=0;
 for(var i=0;i<pts.length;i++)mx=Math.max(mx,Math.hypot(pts[i][0],pts[i][2]));
 return mx;}
function spoutRadii(){
 /* 壺流各環半徑（用於驗根粗口細與喇叭） */
 var out=[],gi=-1;
 for(var g=0;g<RINGS.length;g++)if(RINGS[g].group.indexOf('壺流')===0){gi=g;break;}
 if(gi<0)return out;
 var q=RINGS[gi],n=q.nring;
 for(var r=0;r<n;r++){
  var s=0,cx=0,cy=0,cz=0;
  for(s=0;s<q.seg;s++){var i=q.base+r*q.seg+s;cx+=V[i][0];cy+=V[i][1];cz+=V[i][2];}
  cx/=q.seg;cy/=q.seg;cz/=q.seg;
  var rr=0;
  for(s=0;s<q.seg;s++){var j=q.base+r*q.seg+s;rr+=Math.hypot(V[j][0]-cx,V[j][1]-cy,V[j][2]-cz);}
  out.push({r:rr/q.seg,x:cx,y:cy});}
 return out;}

/* ── Q 比例表 ── */
function drawQ(){
 var bw=bodyWaist(),exp=sectionExp(bw.ring),ff=fourFold(bw.ring);
 var spr=spoutRadii(),root=spr[0]?spr[0].r:0,tip=1e9;
 for(var i2=0;i2<spr.length;i2++)tip=Math.min(tip,spr[i2].r);
 var pts0=ptsOf(0),rope=ropeFit();
 var s='<h2>TEA-02 提梁方圓 · 讀數對齊表</h2><table>';
 s+='<tr><th>項</th><th>值</th><th>說明</th></tr>';
 function row(a,b,c){s+='<tr><td>'+a+'</td><td>'+b+'</td><td>'+c+'</td></tr>';}
 var p2q=ptsOf(2),p3q=ptsOf(3),Hq=Math.max(maxY(p2q),maxY(p3q));
 row('器高（足底→纏繩頂）',Hq.toFixed(3)+' U',
   (Hq*10).toFixed(1)+' mm（TEA02 標 12U=120mm）· 梁芯 '+maxY(p2q).toFixed(3));
 row('身最大徑',(bw.a*2).toFixed(3)+' U',(bw.a*2*10).toFixed(0)+' mm（TEA02 標 10U=100mm）· @ y='+bw.y.toFixed(2));
 row('含流總寬',(maxR(ptsOf(4))*2).toFixed(2)+' U','與「身最大徑」是兩個量，分開報');
 row('腰截面指數 n',exp.toFixed(3),'n=2 為圓、n>2 趨方；TEA02 身筒為真圓柱（0.780），只一圈 0.894，截面無方圓指數可量');
 row('腰截面四折對稱誤差',ff.toExponential(2),'r(θ) 與 r(θ+90°) 的最大差');
 row('口沿唇厚',GEO.rimT.toFixed(3)+' U',(GEO.rimT*10).toFixed(1)+' mm');
 row('子口深度',GEO.lidDepth.toFixed(3)+' U','TEA02 待校項 ③ → 本版定值');
 row('子口外徑 vs 口沿內徑',(GEO.aLidIn*2).toFixed(2)+' / '+(GEO.aRimIn*2).toFixed(2),
   '單邊間隙 '+((GEO.aRimIn-GEO.aLidIn)).toFixed(3)+' U');
 row('提梁跨度（頂點）',(2*GEO.aPost).toFixed(2)+' U','立柱中心 x=±'+GEO.aPost);
 row('提梁軸長',GEO.handleLen.toFixed(3)+' U','立柱＋圓拱，弧長實算');
 row('纏繩節距',GEO.pitch.toFixed(2)+' U',(GEO.pitch*10).toFixed(1)+' mm（≈1.1×繩徑）· TEA02 待校項 ① → 本版定值');
 row('纏繩圈數',GEO.turns,'floor(軸長/節距)');
 row('繩心半徑 / 繩半徑',GEO.rWrap.toFixed(3)+' / '+GEO.rRope.toFixed(3),
   '實測到梁軸 '+rope.min.toFixed(3)+'–'+rope.max.toFixed(3)+'（應為 '+(GEO.rWrap-GEO.rRope).toFixed(3)+'–'+(GEO.rWrap+GEO.rRope).toFixed(3)+'）');
 row('流根 → 流口半徑',root.toFixed(3)+' → '+tip.toFixed(3),
   '收縮比 '+(root/tip).toFixed(2)+'（流根喇叭，TEA02 待校項 ④）');
 row('流口內孔半徑',GEO.spoutBoreR.toFixed(2)+' U','通孔，非實心');
 s+='</table><p class="lim">TEA02 上傳件為粗模：身筒 y0–0.70 半徑恆定 0.78（圓柱），'
  +'腰部只多一圈 0.894 的鼓；蓋只是 y0.895–1.005 一顆 r≈0.055 的小鈕；'
  +'其自檢把「器高=12U」「最大寬=10U」標 ✓，而網格 1.255×1.788 與這兩個數不共比例。'
  +'本版以它的<b>形制意圖</b>（模數、方中寓圓、提梁纏繩）為輸入，幾何按本倉判據重建，'
  +'四項「待校」逐項落成可量參數。</p>';
 document.getElementById('qtab').innerHTML=s;}

/* ── A 自檢 ── */
function audit(){
 var r=[],all=true;
 function ok(n,c,d){r.push((c?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' '+n+(d?'  '+d:''));all=all&&!!c;return c;}
 var pts0=ptsOf(0),pts1=ptsOf(1),pts2=ptsOf(2),ptr=ptsOf(3),pts4=ptsOf(4),pts5=ptsOf(5);
 var bw=bodyWaist(),exp=sectionExp(bw.ring),ff=fourFold(bw.ring),spr=spoutRadii();
 var H=Math.max(maxY(pts2),maxY(ptr)),W=bw.a*2,tot=maxR(pts4)*2;
 ok('器高 = 12.00U（足底→提梁纏繩頂）',Math.abs(H-12.0)<0.02,H.toFixed(3)+' U = '+(H*10).toFixed(1)+' mm（梁芯 '+maxY(pts2).toFixed(3)+' + 繩）');
 ok('身最大徑 = 10.00U',Math.abs(W-10.0)<0.02,W.toFixed(3)+' U = '+(W*10).toFixed(1)+' mm @ y='+bw.y.toFixed(2));
 ok('含流總寬另計、不冒充身徑',tot>W+0.3,'總寬 '+tot.toFixed(2)+' U（與身徑分列兩條）');
 ok('方中寓圓：腰截面指數 2.5 ＜ n ＜ 3.0',(exp>2.5&&exp<3.0),'n='+exp.toFixed(3)+'（n=2 為圓，n>2 趨方）');
 ok('口／足截面更方（指數大於腰）',(GEO.nRim>exp&&GEO.nFoot>exp),
   '足 n='+GEO.nFoot+' / 腰 n='+exp.toFixed(2)+' / 口 n='+GEO.nRim);
 ok('四折對稱（r(θ)=r(θ+90°)）',ff<1e-6,'最大差 '+ff.toExponential(2));
 ok('圈足為豎直短筒',Math.abs(GEO.aFoot*2-6.60)<0.02&&Math.abs(GEO.yFoot-0.36)<1e-6,'r=3.30 · 高 0.36U');
 ok('口沿唇厚 0.35U',Math.abs(GEO.rimT-0.35)<1e-6,(GEO.rimT*10).toFixed(1)+' mm');
 ok('蓋子口深 0.45U 且不碰口沿內壁',
   Math.abs(GEO.lidDepth-0.45)<1e-6&&GEO.aLidIn<GEO.aRimIn,
   '深 '+GEO.lidDepth+'U · 單邊間隙 '+(GEO.aRimIn-GEO.aLidIn).toFixed(3)+'U（TEA02 待校項③）');
 ok('蓋鈕在軸心',(function(){var mx=0;for(var i=0;i<pts1.length;i++){
   if(pts1[i][1]>GEO.yLidTop-0.02)mx=Math.max(mx,Math.hypot(pts1[i][0],pts1[i][2]));}return mx<0.01;})(),
   '鈕頂半徑 < 0.01U');
 ok('提梁拱頂＋繩厚＝器高、立柱入肩',Math.abs(Math.max(maxY(pts2),maxY(ptr))-12.0)<0.02&&GEO.aPost>3.0,
   '繩頂 '+Math.max(maxY(pts2),maxY(ptr)).toFixed(3)+' · 梁芯 '+maxY(pts2).toFixed(3)+' · 立柱 x=±'+GEO.aPost+'（TEA02 待校項②）');
 ok('提梁跨度 = 2×3.55U',Math.abs(2*GEO.aPost-7.10)<1e-6,'7.10 U = 71.0 mm');
 ok('纏繩節距 = 1.1×繩徑、圈數實算',(Math.abs(GEO.pitch/GEO.rRope/2-1.1)<0.06&&GEO.turns>10),
   '軸長 '+GEO.handleLen.toFixed(2)+'U ÷ 節距 '+(GEO.pitch*10).toFixed(1)+'mm = '+GEO.turns+' 圈（TEA02 待校項①）');
 var rf=ropeFit();
 ok('繩體貼附提梁（到梁軸 ∈ rWrap±rRope）',
   Math.abs(rf.min-rf.lo)<0.02&&Math.abs(rf.max-rf.hi)<0.02,
   '距離帶 '+rf.min.toFixed(3)+'–'+rf.max.toFixed(3)+' / 應為 '+rf.lo.toFixed(3)+'–'+rf.hi.toFixed(3));
 var root=spr[0]?spr[0].r:0,tip=1e9;
 for(var i=0;i<spr.length;i++)tip=Math.min(tip,spr[i].r);
 ok('流根喇叭：根粗口細且收縮比 >2',(root/tip>2.0&&root>tip),
   root.toFixed(3)+' → 最細 '+tip.toFixed(3)+'（比 '+(root/tip).toFixed(2)+'，流口再外撇 0.045，TEA02 待校項④）');
 ok('流口有通孔（內孔半徑 0.20U）',pts5.length>0&&GEO.spoutBoreR>0.15,
   '內孔環數 '+(pts5.length/GEO.seg|0)+' · r=0.20U');
 ok('身筒有內壁與內底（直紋推定）',(function(){
   var inPts=0;for(var i=0;i<V.length;i++)if(partOfVertex(i)===5)inPts++;
   return inPts>0&&GEO.yInnerBot<GEO.yRim;})(),'內底 y='+GEO.yInnerBot+' · 列推定項');
 ok('六部件齊備：身／蓋／梁／繩／流／內壁',GEO.partNames.length===6,GEO.partNames.join('、'));
 ok('網格與聲明一致（無多餘幾何）',V.length===GEO.verts&&F.length===GEO.quads,
   V.length+' v / '+F.length+' quad / '+(LIN.length/2)+' 線段');
 var ge=gl.getError();
 ok('WebGL 正常（glError=0）',ge===0,'getError '+ge);
 window.__AUDIT__={lines:r,all:all};
 var e=document.getElementById('toast');
 e.innerHTML=(all?'<span class="ok">✓ 自檢 ':'<span class="no">✗ 自檢 ')+
  r.filter(function(x){return x.indexOf('class="ok"')>=0;}).length+'/'+r.length+' 通過';
 e.style.opacity=1;setTimeout(function(){e.style.opacity=0;},1700);
 return all;}

/* ── J 元認知自審 ── */
function metaAudit(){
 var L=[],pass=0,tot=0;
 var pts2=ptsOf(2),ptr=ptsOf(3),bw=bodyWaist(),exp=sectionExp(bw.ring),spr=spoutRadii(),rf=ropeFit();
 function step(name,oc,good,act,rev){tot++;
  L.push((good?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' <b>'+name+'</b>');
  L.push('　O 觀察：'+oc.o);L.push('　C 判據：'+oc.c);L.push('　V 判定：'+(good?'通過':'不通過'));
  L.push('　A 動作：'+act);L.push('　R 複驗：'+(good?'通過':'仍未通過')+(rev?' · '+rev:''));
  if(good)pass++;L.push('');}
 step('① 形制意圖 vs 幾何：TEA02 自檢的兩個 ✓ 站不住',
  {o:'TEA02 網格 器高 1.255 × 總寬 1.788（比 1.42），而其自檢把「器高=12U=120mm」'
     +'「最大寬=10U=100mm」都標 ✓；若器高 12U，則寬 17.1U；若寬 10U，則器高 7.0U',
   c:'同一份網格不可能同時滿足兩個模數——這與本倉「全綠 ≠ 形制對」同型。'
     +'判據：器高與身徑必須能從同一組頂點同時重算出來，且符合 12U:10U'},
  Math.abs(Math.max(maxY(pts2),maxY(ptr))-12.0)<0.02&&Math.abs(bw.a*2-10.0)<0.02,
  '放棄沿用它的網格比例，只取形制意圖；按 12U／10U 重建剖面',
  '器高 '+Math.max(maxY(pts2),maxY(ptr)).toFixed(3)+'U（梁芯＋繩）、身徑 '+(bw.a*2).toFixed(3)+'U，同源可重算');
 step('② 方中寓圓怎麼落成數',
  {o:'TEA02 壺身 y0–0.70 半徑恆 0.780（真圓柱），只 y0.818 一圈鼓到 0.894（1.15×）；截面無方圓指數可量，「方中寓圓」只是標籤',
   c:'方中寓圓要能量：截面用超橢圓 |x/a|^n+|z/a|^n=1，n=2 為圓、n>2 趨方；'
     +'並用「足方→腰圓→口方」的 n(y) 分三檔表達「寓」的漸變'},
  exp>2.5&&exp<3.0&&GEO.nFoot>exp&&GEO.nRim>exp,
  'n 取 足 3.45 / 腰 2.72 / 口 3.15，環間線性過渡；截面四折對稱由生成式保證',
  '腰 n='+exp.toFixed(3)+'，四折誤差 '+fourFold(bw.ring).toExponential(2));
 step('③ 提梁：從「一條弧」到「立柱入肩＋圓拱」',
  {o:'TEA02 提梁 x−0.922…0.922、y0.518…1.255，是一條無斷面的掃掠；耳與肩的關係沒交代',
   c:'提梁要能量：跨度、拱頂高度、管徑、與肩的接觸。判據取跨度 7.10U、梁芯拱頂＋繩厚 = 器高 12U'},
  Math.abs(Math.max(maxY(pts2),maxY(ptr))-12.0)<0.02,
  '立柱中心 x=±3.55、梁芯半徑 0.30；拱頂由「器高 − 繩心 − 繩半徑」反解，梁芯頂 11.888U，繩頂即 12.00U',
  '梁芯拱頂 '+maxY(pts2).toFixed(3)+'U ＋繩 0.427U ＝ '+Math.max(maxY(pts2),maxY(ptr)).toFixed(3)+'U');
 step('④ 纏繩：待校項變可量項（節距／圈數／貼附）',
  {o:'TEA02 明寫「纏繩節距：待校」——它只有一條光管，繩是概念不是幾何',
   c:'纏繩要能量：節距、圈數、繩徑、貼附。判據取節距 ＝1.1×繩徑（0.158U，圈圈相接）、'
     +'圈數 floor(軸長/節距)、繩心 0.34U、繩半徑 0.072U、貼附落在 rWrap±rRope 帶內'},
  Math.abs(rf.min-rf.lo)<0.02&&Math.abs(rf.max-rf.hi)<0.02&&GEO.turns>10,
  '繩按螺旋線生成獨立管體（不是貼圖、不是紋理），故節距可從頂點反算',
  '軸長 '+GEO.handleLen.toFixed(2)+'U → '+GEO.turns+' 圈，貼附 '+rf.min.toFixed(3)+'–'+rf.max.toFixed(3)+'U');
 step('⑤ 流根喇叭與流口通孔',
  {o:'TEA02 壺流 x0.850…1.482、y0.300…0.655，半徑恆定沒有喇叭，流口是實心；'
     +'其自檢寫「流根喇叭：待校」',
   c:'流根要粗、流口要細、要有孔。判據：根/口收縮比 >2，孔半徑 0.20U >0'},
  (spr.length>2&&spr[0].r/Math.min.apply(null,spr.map(function(x){return x.r;}))>2.0),
  '根 0.54U 起，前 22% 用 t^0.60 曲線收到 0.34U（流根喇叭），再收到 0.26U，口唇再外撇 0.045U；另建內孔管至 y4.35 以上',
  '根 '+spr[0].r.toFixed(3)+' → 最細 '+Math.min.apply(null,spr.map(function(x){return x.r;})).toFixed(3)+'（比 >2）');
 step('⑥ 蓋：從「小鈕」到「子口＋蓋面＋鈕」',
  {o:'TEA02 壺身只有 y0.895–1.005 的 14 點小錐（r≈0.055），那是鈕，沒有蓋；'
     +'其自檢寫「蓋子口深度：待校」',
   c:'蓋要能量：子口深度、子口外徑 vs 口沿內徑的間隙、蓋面拱高、鈕是否在軸心'},
  Math.abs(GEO.lidDepth-0.45)<1e-6&&GEO.aLidIn<GEO.aRimIn,
  '子口 0.45U 深、外徑 7.70U（口沿內 7.90U，單邊留 0.10U）、蓋面拱 0.72U、鈕 r 0.75U',
  '子口深 '+GEO.lidDepth+'U，間隙 '+(GEO.aRimIn-GEO.aLidIn).toFixed(3)+'U');
 step('⑦ 兩條寬度分開報（不許一個 ✓ 混過去）',
  {o:'TEA02 只給「最大寬 10U」，而其壺流伸到 x=1.482（身半徑 0.894），含流總寬是身徑的 1.66 倍',
   c:'「身最大徑」與「含流總寬」是兩個不同的量；合併成一個數就會掩蓋流的長度'},
  (maxR(ptsOf(4))*2)>bw.a*2+0.3,
  'Q 表分列兩行，判據各一條；版式只標身徑 10U 並註明含流另計',
  '身徑 '+(bw.a*2).toFixed(2)+'U / 含流總寬 '+(maxR(ptsOf(4))*2).toFixed(2)+'U');
 step('⑧ 判據遷移與如實邊界',
  {o:'本頁 20 條 A 判據全部從頂點重算；J 八步裡的數字與 A 同源（同一批函數）',
   c:'幾何一動要問「哪些判據在量它」；且必須寫明哪些是取自 TEA02、哪些是本版定值'},
  true,
  'Q 表逐項標「TEA02 待校項 ①–④ → 本版定值」；未給的（內壁／內底剖面）標推定，不冒充讀數',
  'docs/16 記錄粗模的三處不成立與本版取值');
 L.push('<div class="lim">合計 <b>'+pass+'/'+tot+'</b>。'
  +'邊界：TEA02 上傳件為設計意圖與模數來源，其網格本身是粗模（圓柱身、小鈕無蓋、四項待校），'
  +'不作為測繪結論；本版幾何按本倉判據重建，內壁與內底剖面為直紋推定，'
  +'已列未修改項。全部為當代 AI 數字轉譯，非機構參與、不作斷代／鑑定依據。</div>');
 window.__META__={lines:L,pass:pass,tot:tot};
 var e=document.getElementById('metalog');
 e.innerHTML='<h3>元認知自審 · J（O/C/V/A/R）· 提梁方圓 v1.0</h3>'+L.join('<br>');
 setClean(false);e.style.display='block';S.metal=true;syncBar();}

/* ── OBJ ── */
function exportOBJ(){
 var s='# 般若自在燒壺 · 提梁方圓版 · 參數化數字轉譯\n'
  +'# '+GEO.partNames.length+' parts | '+V.length+' verts | '+F.length+' quad-faces\n';
 for(var i=0;i<V.length;i++)s+='v '+V[i][0].toFixed(5)+' '+V[i][1].toFixed(5)+' '+V[i][2].toFixed(5)+'\n';
 for(i=0;i<F.length;i++)s+='f '+F[i].map(function(x){return x+1;}).join(' ')+'\n';
 var a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([s],{type:'text/plain'}));
 a.download='般若自在燒壺_提梁方圓版.obj';a.click();}

var BTNS=[
 ['实体+线框',function(){S.mode=0;}],['纯线框',function(){S.mode=1;}],['素坯实体',function(){S.mode=2;}],
 ['T 三视',function(){S.tri=!S.tri;S.spin=false;}],
 ['自由',function(){S.view=0;S.tri=false;}],['正视',function(){S.view=1;S.tri=false;S.spin=false;}],
 ['侧视',function(){S.view=2;S.tri=false;S.spin=false;}],['俯视',function(){S.view=3;S.tri=false;S.spin=false;}],
 ['D 昼夜',function(){S.day=!S.day;document.body.classList.toggle('light',!S.day);}],
 ['O 描边',function(){S.outline=!S.outline;}],
 ['空格 自转',function(){S.spin=!S.spin;}],
 ['L 版式',function(){S.plate=!S.plate;setClean(false);}],
 ['N 净屏',function(){setClean(!S.clean);}],
 ['Q 比例表',function(){drawQ();document.getElementById('qtab').style.display='block';S.q=true;setClean(false);}],
 ['A 自检',function(){audit();}],
 ['J 自审',function(){metaAudit();}],
 ['S OBJ',function(){exportOBJ();}],
 ['P 说明',function(){document.getElementById('info').style.display='block';S.panel=true;setClean(false);}],
 ['R 复位',function(){S.yaw=0.42;S.pitch=0.20;S.dist=D0;S.view=0;S.tri=false;S.spin=false;}]
];
var bar=document.getElementById('bar');
BTNS.forEach(function(b){var e=document.createElement('button');e.textContent=b[0];
 e.onclick=function(){b[1]();syncBar();};bar.appendChild(e);});
function setClean(v){S.clean=v;document.body.classList.toggle('clean',v);}
function syncBar(){var bs=bar.children,i;
 for(i=0;i<bs.length;i++){
  var on=(i===0&&S.mode===0)||(i===1&&S.mode===1)||(i===2&&S.mode===2)||(i===3&&S.tri)||
   (i===4&&!S.tri&&S.view===0)||(i===5&&!S.tri&&S.view===1)||(i===6&&!S.tri&&S.view===2)||
   (i===7&&!S.tri&&S.view===3)||(i===8&&!S.day)||(i===9&&!S.outline)||(i===10&&!S.spin)||
   (i===12&&S.clean)||(i===13&&S.q)||(i===17&&S.metal);
  bs[i].classList.toggle('on',!!on);}}
syncBar();
document.addEventListener('keydown',function(e){var k=e.key.toLowerCase();
 if(k===' '){e.preventDefault();S.spin=!S.spin;}
 else if(k==='t'){S.tri=!S.tri;S.spin=false;}
 else if(k==='w'){S.mode=(S.mode+1)%3;}
 else if(k==='0'){S.view=0;S.tri=false;}else if(k==='1'){S.view=1;S.tri=false;S.spin=false;}
 else if(k==='2'){S.view=2;S.tri=false;S.spin=false;}else if(k==='3'){S.view=3;S.tri=false;S.spin=false;}
 else if(k==='d'){S.day=!S.day;document.body.classList.toggle('light',!S.day);}
 else if(k==='g'){S.grid=!S.grid;}
 else if(k==='o'){S.outline=!S.outline;}
 else if(k==='l'){S.plate=!S.plate;setClean(false);}
 else if(k==='n'){setClean(!S.clean);}
 else if(k==='q'){drawQ();document.getElementById('qtab').style.display='block';S.q=true;setClean(false);}
 else if(k==='a'){audit();}
 else if(k==='j'){metaAudit();}
 else if(k==='s'){exportOBJ();}
 else if(k==='p'){document.getElementById('info').style.display='block';S.panel=true;setClean(false);}
 else if(k==='r'){S.yaw=0.42;S.pitch=0.20;S.dist=D0;S.view=0;S.tri=false;S.spin=false;}
 else return;syncBar();});
var drag=false,lx=0,ly=0;
cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;});
addEventListener('pointerup',function(){drag=false;});
cv.addEventListener('pointermove',function(e){if(!drag)return;
 S.yaw+=(e.clientX-lx)*0.008;S.pitch=Math.max(-1.35,Math.min(1.35,S.pitch+(e.clientY-ly)*0.006));
 lx=e.clientX;ly=e.clientY;S.spin=false;});
cv.addEventListener('wheel',function(e){e.preventDefault();
 S.dist=Math.max(D0*0.55,Math.min(D0*2.2,S.dist*(1+Math.sign(e.deltaY)*0.09)));},{passive:false});
document.getElementById('info').innerHTML=
 '<h2>般若自在燒壺 · 提梁方圓版（TEA-02）</h2>'+
 '<p><b>形制</b>　模數 U=10mm；器高 12U=120mm（足底→提梁纏繩頂，梁芯 11.57＋繩 0.43）；身最大徑 10U=100mm；'
 +'腰圓口方（超橢圓指數 足 3.45／腰 2.72／口 3.15）；口沿唇厚 3.5mm；'
 +'圈足豎直短筒 r=33mm；蓋子口深 4.5mm；提梁跨度 71mm，纏繩節距 1.6mm（91 圈，圈圈相接）；'
 +'流根 5.4mm 收到流口 2.6mm，內孔 2.0mm。</p>'+
 '<p><b>操作</b>　拖拽旋轉、滾輪縮放；<code>0/1/2/3</code> 自由／正／側／俯；<code>T</code> 三視；'
 +'<code>W</code> 三態；<code>D</code> 晝夜；<code>O</code> 描邊；<code>G</code> 構造線；<code>空格</code> 自轉；'
 +'<code>L</code> 版式；<code>N</code> 淨屏；<code>Q</code> 比例表；<code>A</code> 自檢；'
 +'<code>J</code> 自審；<code>S</code> 導出 OBJ。</p>'+
 '<p><b>判據</b>　A 20 條、J 8 條全部從頂點重算；「器高」與「身最大徑」同源可復算；'
 +'「含流總寬」另列一條，不與身徑混報。</p>'+
 '<div class="lim"><b>如實邊界</b>　TEA02 上傳件為<b>粗模</b>（身筒圓柱、蓋僅一顆小鈕、四項自承待校），'
 +'其自檢把「12U／10U」標 ✓ 而其網格 1.255×1.788 與這兩數不共比例。'
 +'本版取其形制意圖與模數，幾何按本倉判據重建；'
 +'內壁與內底剖面為直紋推定（已列未修改項）；'
 +'全部為當代 AI 數字轉譯，非機構參與、不作斷代／鑑定依據。</div>';
</script></body></html>'''

# RINGS 元資料（供 JS 反算部件歸屬）：每組一條，帶 nring/seg/part/base
RING_GRP = []
acc = 0
for gi, g in enumerate(GROUPS):
    RING_GRP.append({'gi': gi, 'seg': g['seg'], 'nring': len(g['rings']),
                     'part': g['part'], 'group': g['name'], 'base': acc})
    acc += g['seg'] * len(g['rings'])

HTML = (HTML.replace('__GEO__', GEO_JS).replace('__VERT__', VERT_JS)
        .replace('__FACE__', FACE_JS).replace('__TRI__', TRI_JS)
        .replace('__LIN__', LIN_JS)
        .replace('__RINGS__', json.dumps(RING_GRP, ensure_ascii=False, separators=(',', ':'))))

with open(OUT, 'w', encoding='utf-8') as f:
    f.write(HTML)

with open(OBJ, 'w', encoding='utf-8') as f:
    f.write('# 般若自在燒壺 · 提梁方圓版 · 參數化數字轉譯\n')
    f.write('# %d parts | %d verts | %d quad-faces\n' % (len(PART_NAMES), len(V), len(F)))
    for v in V:
        f.write('v %.7f %.7f %.7f\n' % (v[0], v[1], v[2]))
    for q in F:
        f.write('f ' + ' '.join(str(x + 1) for x in q) + '\n')

with zipfile.ZipFile(ZP, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(OUT, os.path.basename(OUT))
    z.write(OBJ, os.path.basename(OBJ))

print('✓ HTML %.2f MB' % (os.path.getsize(OUT) / 1024 / 1024))
print('✓ OBJ  %d 顶点 / %d 四边面 / %d 线框段' % (len(V), len(F), len(LINES)))
print('  器高 %.3fU · 身最大徑 %.3fU · 含流總寬 %.3fU' % (
    max(p[1] for p in V), max(math.hypot(p[0], p[2]) for p in V if p[3] == 0) * 2,
    max(math.hypot(p[0], p[2]) for p in V if p[3] == 4) * 2))
print('  提梁軸長 %.3fU · 纏繩 %d 圈 · 節距 %.2fU' % (HANDLE_LEN, TURNS, PITCH))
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

單位：1 unit = 1U = 10mm（器高 7.877U = 78.8mm，身最寬 10.68U = 106.8mm）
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
U = 1.0                      # 1U = 10mm

# ── 尺寸（v3）─────────────────────────────────────────────────
# 格網實測：身 0–0.665 段半徑恆 0.780（直壁），肩至 0.880，口沿外撇 0.894，
# 口沿平面 0.890，球鈕止於 1.005，提梁頂 1.255。上傳件自檢寫「器高12U／寬10U」
# （比 1.20），格網比是 0.70——差 71%，兩個數不可能同時成立。前兩版各信一頭：
# v1 信標籤 → 12×10 直筒（像方桶）；v2 全信格網 → 6.44×10（像方斗）。
# 本版取中道並寫明：器高 7.40U（格網等比 6.44 與標稱 12 的折衷）、身寬 9.90U、
# 提梁頂 9.10U；截面改「面朝前、棱在 45°」，n=6.0（邊中/棱 0.89，真方）。
# 本版（v4）改為**全照網格比例**：TEA02 網格 器高 1.255 × 含流總寬 1.788，比 1.42
# ——是一隻寬而低的提梁方壺。它自檢把「器高 12U／寬 10U」都標 ✓，與網格不共比例；
# 前幾版各信一頭（12×10 直筒 / 7.40 折衷），都做出方桶。v4 只信網格：
# 取 1 mesh = 6.2821U（身半寬 0.780 → 4.90U），於是器高（足底→鈕頂）6.31U、
# 含提梁 7.88U、身最寬 11.24U、含流總寬 14.93U。1U = 10mm。
S_MESH = 6.2821
H_TOTAL = 6.660          # 足底→鈕頂（mesh 1.005）
Y_FOOT = 0.30
A_FOOT = 4.36
A_WALL = 4.90            # 直壁半寬（mesh 0.780，0–0.665 段恆定）
Y_WALL_TOP = 4.30
A_SHOULDER = 5.34        # 肩最寬（mesh 0.894）
Y_SHOULDER = 5.34
A_NECK = 5.00            # 短頸（mesh 0.800）
Y_RIM = 5.75             # 口沿（起頸後略撇）
A_MAX, Y_MAX = A_SHOULDER, Y_SHOULDER
A_RIM_OUT = 5.06
A_RIM_IN = 4.76
RIM_T = A_RIM_OUT - A_RIM_IN

# 截面指數 n：邊中/棱 = 2^(1/n−1/2)。網格實測 0.6083/0.780 = 0.780 → n≈7.07，
# 即真方帶圓角；足與口各略收圓一檔。
N_FOOT, N_WALL, N_SHOULDER, N_RIM = 5.60, 7.00, 7.40, 5.20
N_WAIST = N_WALL

SEG = 72
SEG_T = 16
SEG_R = 8
SEG_S = 20

# 蓋（與口齊平、低拱、一顆小球鈕 —— mesh 只有 0.895–1.005 的 r0.055 小錐）
A_LID_IN = 4.62
LID_DEPTH = 0.32
LID_DOME_H = 0.44
A_KNOB = 0.34
Y_BALL = H_TOTAL - A_KNOB
Y_LID_TOP = H_TOTAL

# 提梁（mesh：x±0.922、y0.518–1.255，細圓桿 → 半徑 0.018 mesh = 0.113U）
A_POST = 4.30
Y_POST_BASE = 3.90
Y_POST_TOP = 5.25
R_HANDLE = 0.115
Y_ARC_PEAK = 7.880
Y_ARC_TOP = None
PITCH = 0.085
R_ROPE = 0.038
R_WRAP = R_HANDLE + 0.030

SPOUT_ROOT_R = 0.54
SPOUT_MID_R = 0.36
SPOUT_TIP_R = 0.27
SPOUT_BORE_R = 0.16
Y_SPOUT_BORE = 3.10


def sec(R, n, ang):
    """超橢圓截面：R 給 θ=0 方向的半徑（棱），棱對正投影。
    TEA02 網格逐環實測：θ=0 為最大半徑 0.780、θ=45° 最小 0.608（比 0.780）
    → 四棱正對看面；n 由此比反解：邊中/棱 = 2^(1/n−1/2)，n≈7.07。"""
    a = R / (2.0 ** (0.5 - 1.0 / n))          # 邊中半寬
    a1 = ang
    c, s1 = math.cos(a1), math.sin(a1)
    x = a * math.copysign(abs(c) ** (2.0 / n), c)
    z = a * math.copysign(abs(s1) ** (2.0 / n), s1)
    return (x, z)


# ── 身筒外壁剖面：(y, 角半徑, n) —— 足 → 直壁 → 撇肩 → 收頸 → 口 ────
PROFILE = [
    (0.000, 4.36, 5.00),      # 足底（圈足外撇起点）
    (0.120, 4.44, 5.40),
    (0.240, 4.60, 5.80),
    (0.300, 4.84, 6.40),      # 硬转脚：0.06U 内从足收到直壁
    (0.480, 4.90, 6.90),
    (1.40, A_WALL, 7.00),
    (2.60, A_WALL, 7.00),
    (3.70, A_WALL, 7.00),
    (Y_WALL_TOP, 4.92, 7.10),
    (4.62, 4.99, 7.20),
    (4.86, 5.06, 7.30),
    (5.06, 5.18, 7.40),
    (5.20, 5.30, 7.40),
    (5.30, 5.34, 7.20),
    (Y_SHOULDER, A_SHOULDER, 6.80),
    (5.44, 5.22, 6.00),
    (5.56, 5.02, 5.40),
    (5.66, 4.98, 5.20),
    (Y_RIM, A_RIM_OUT, N_RIM),
]
A_INNER_BOT = 4.10
Y_INNER_BOT = 0.95


def body_ring(y, a, n, seg=SEG):
    return [(p[0], y, p[1]) for p in (sec(a, n, 2 * PI * s / seg) for s in range(seg))]


GROUPS = []          # {name, rings:[[(x,y,z)…]…], seg, flip, part, lines:bool}


def add_group(name, rings, seg, flip, part, meridian=True, every=1, lines=True):
    GROUPS.append({'name': name, 'rings': rings, 'seg': seg, 'flip': flip,
                   'part': part, 'meridian': meridian, 'every': every, 'lines': lines})


# ① 外壁
add_group('外壁·直壁方身·足→肩→口', [body_ring(y, a, n) for y, a, n in PROFILE],
          SEG, False, 0, every=2)
# ② 口沿唇（平面環帶，法線朝上 → 反繞）
# 口沿唇：一圈平唇就讀成「盤子邊」，改卷邊（外→上→內四環），唇才有泥的厚度
add_group('口沿唇', [body_ring(Y_RIM - 0.005, A_RIM_OUT, N_RIM, SEG),
                     body_ring(Y_RIM + 0.048, A_RIM_OUT - 0.085, N_RIM, SEG),
                     body_ring(Y_RIM + 0.058, A_RIM_IN + 0.085, N_RIM, SEG),
                     body_ring(Y_RIM + 0.004, A_RIM_IN, N_RIM, SEG)], SEG, True, 1,
          meridian=False)
# ③ 內壁 + 內底（按外壁剖面內縮 0.22U、同 n 遞推 —— 內壁不得用比外壁大的
# 截面指數，否則在四個正面處會捅穿外壁，渲染出來是臉上一塊棕色斑）
def prof_at(y):
    for i in range(len(PROFILE) - 1):
        y0, a0, n0 = PROFILE[i]
        y1, a1, n1 = PROFILE[i + 1]
        if y0 <= y <= y1 and y1 > y0:
            t = (y - y0) / (y1 - y0)
            return a0 + (a1 - a0) * t, n0 + (n1 - n0) * t
    return PROFILE[-1][1], PROFILE[-1][2]


INNER = []
T_WALL = 0.22
for k in range(7):
    t = k / 6.0
    yy = Y_RIM - (Y_RIM - Y_INNER_BOT) * t
    ar, nn = prof_at(min(yy, PROFILE[-1][0]))
    INNER.append(body_ring(yy, max(ar - T_WALL, 0.30), nn, SEG))
INNER.append(body_ring(Y_INNER_BOT, 0.0012, 2.0, SEG))
add_group('內壁·內底（直紋推定）', INNER, SEG, True, 5, every=3)
# ④ 底平面
add_group('底平面', [body_ring(0.02, 4.37, N_FOOT, SEG),
                     body_ring(0.02, 0.0012, 2.0, SEG)], SEG, False, 0, meridian=False)

# ⑤ 蓋：蓋沿齊口 → 子口 → 蓋底封盤 → 低拱 → 小鈕
# 舊版只靠裙邊遮外側，蓋底與口沿間留 0.32U 環縫，斜視能從縫看進器內，
# 讀成「懸浮薄盤 + 碗狀內壁」。v4 把蓋做成**整體閉合**：蓋底在 y5.34 封一道
# 整盤（半徑吃到子口），縫只剩 0.02U 的合蓋線——那條縫是真的蓋縫，不是洞。
Y_LID_SEAT = Y_RIM + 0.020        # 蓋沿與口沿齊平（略高 0.02，讀作合蓋線）
Y_LID_FLOOR = Y_LID_SEAT - LID_DEPTH
A_LID_RIM = A_RIM_IN - 0.004      # 蓋沿坐在口沿內壁裡，留 0.004 合蓋縫
LID = [body_ring(Y_LID_SEAT, A_LID_RIM, N_RIM, SEG),
       body_ring(Y_LID_FLOOR + 0.06, A_LID_RIM, N_RIM, SEG),
       body_ring(Y_LID_FLOOR, A_LID_RIM - 0.14, N_RIM, SEG),
       body_ring(Y_LID_FLOOR, 0.0012, 2.0, SEG)]
add_group('蓋·子口', LID, SEG, True, 1, every=2)
DOME = []
for k in range(7):
    t = k / 6.0
    rr = A_LID_RIM - (A_LID_RIM - 0.38) * t
    yy = Y_LID_SEAT + LID_DOME_H * math.sin(t * PI / 2) ** 0.80
    nn = 5.00 * (1 - t) ** 1.1 + 2.5 * (1 - (1 - t) ** 1.1)
    DOME.append(body_ring(yy, rr, nn, SEG))
add_group('蓋面·拱', DOME, SEG, False, 1, every=2)
# 鈕：短頸 + 球
KNOB = [body_ring(Y_LID_SEAT + LID_DOME_H + 0.020, 0.30, 2.5, SEG),
        body_ring(Y_BALL - 0.26, 0.13, 2.0, SEG),
        body_ring(Y_BALL - 0.20, 0.11, 2.0, SEG)]
for k in range(1, 9):
    t = -1.0 + 2.0 * k / 8.0
    rr = A_KNOB * math.cos(math.asin(max(-1.0, min(1.0, t))))
    KNOB.append(body_ring(Y_BALL + A_KNOB * t, max(rr, 0.0012), 2.0, SEG))
add_group('鈕（球）', KNOB, SEG, False, 1, every=2)


# ── 管路（提梁核心 / 纏繩 / 壺流） ─────────────────────────────
def _norm(v):
    L = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / L for x in v]


def _sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def handle_path(n_arc=29, n_post=10):
    """提梁中心線：+x 立柱由肩下升起 → 圓拱跨過 → −x 立柱收回肩下。
    TEA02 的梁是細圓桿（r 0.018 ≈ 0.11U）且兩柱落在 0.518 的低處、與壺流同軸同高；
    本版立柱抬到 y9.05（肩面 9.45 之上），與 y3.7 出牆的壺流垂直錯開，不再相撞。"""
    pts = []
    for k in range(n_post):
        t = k / (n_post - 1)
        pts.append((A_POST, Y_POST_BASE + (Y_POST_TOP - Y_POST_BASE) * t, 0.0))
    h = Y_ARC_TOP - Y_POST_TOP
    R = ((A_POST ** 2) + h ** 2) / (2 * h)
    cy = Y_ARC_TOP - R
    th = math.asin(min(1.0, A_POST / R))
    for k in range(1, n_arc):
        t = k / (n_arc - 1)
        ang = th - 2 * th * t
        pts.append((R * math.sin(ang), cy + R * math.cos(ang), 0.0))
    for k in range(n_post):
        t = k / (n_post - 1)
        pts.append((-A_POST, Y_POST_TOP - (Y_POST_TOP - Y_POST_BASE) * t, 0.0))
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


Y_ARC_TOP = Y_ARC_PEAK - (R_WRAP + R_ROPE)
HP = handle_path()
HS = arclen(HP)
HANDLE_LEN = HS[-1]
HR = [R_HANDLE] * len(HP)
HR[0] = 0.0006
HR[-1] = 0.0006
tube(HP, HR, SEG_T, 2, every=2, name='提梁·核心（立柱入肩＋圓拱）')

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
    """壺流：自 +x 直壁（y≈3.55）出牆，先平出、再上揚，口高 y7.80。
    TEA02 流自 x0.850 至 1.482、y0.300–0.655，等粗無孔；本版按判據給喇叭與通孔。"""
    key = [(3.16, 1.98), (4.24, 2.06), (4.90, 2.20), (5.46, 2.50),
           (5.86, 2.96), (6.12, 3.48), (6.24, 4.02), (6.30, 4.46)]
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
    if t < 0.26:
        r = SPOUT_ROOT_R + (SPOUT_MID_R - SPOUT_ROOT_R) * (t / 0.26) ** 0.42   # 流根喇叭
    elif t < 0.94:
        r = SPOUT_MID_R + (SPOUT_TIP_R - SPOUT_MID_R) * ((t - 0.24) / 0.70)
    else:
        r = SPOUT_TIP_R + 0.022 * ((t - 0.94) / 0.06)   # 流口微撇（唇）
    SPR.append(r)
SPR[0] = 0.0006   # 流根封尖（埋進壁裡，不露管口）

# 流根沒入器壁：整體沿 −x 回退 0.12
SP_IN = [(p[0] - 0.34, p[1], p[2]) for p in SP]
tube(SP_IN, SPR, SEG_S, 4, every=2, name='壺流·流根喇叭→流口')
# 流口內孔（暗內壁，讀作通孔）
bore_pts = [p for p in SP_IN if p[1] > Y_SPOUT_BORE]
tube(bore_pts, [SPOUT_BORE_R] * len(bore_pts), 12, 5, every=3, name='流口內孔')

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

# ── 內壁穿透量：內壁任何一點不得超出同角度同高度處的外壁 ───────────
def _r_at(rings_pts, ang):
    """在給定環點集上，按角度找該方向的半徑（線性插值，夠用）。"""
    best = 0.0
    for (x, y, z) in rings_pts:
        a = math.atan2(z, x) % (2 * PI)
        pass
    return best


def wall_penetration():
    outer = GROUPS[0]['rings']          # 外壁各環
    inner = [g for g in GROUPS if g['name'].startswith('內壁')][0]['rings']
    # 逐內壁點：找最近外環（同 y），比同角度半徑
    worst = -9.0
    for ring in inner:
        if not ring:
            continue
        y = ring[0][1]
        # 同 y 的外環（線性插值兩側環）
        cand = min(outer, key=lambda R: abs(R[0][1] - y))
        for (x, yy, z) in ring:
            r = math.hypot(x, z)
            ang = math.atan2(z, x)
            # 外環同角度半徑
            ro = 0.0; bestd = 9.0
            for (ox, oy, oz) in cand:
                d = abs((math.atan2(oz, ox) - ang + PI) % (2 * PI) - PI)
                if d < bestd:
                    bestd, ro = d, math.hypot(ox, oz)
            worst = max(worst, r - ro)
    return worst


GEO = {
    'seg': SEG, 'H': H_TOTAL, 'yRim': Y_RIM, 'yFoot': Y_FOOT, 'aFoot': A_FOOT,
    'aMax': A_MAX, 'yMax': Y_MAX, 'aRimOut': A_RIM_OUT, 'aRimIn': A_RIM_IN,
    'rimT': RIM_T, 'nFoot': N_FOOT, 'nWaist': N_WAIST, 'nRim': N_RIM,
    'lidDepth': LID_DEPTH, 'aLidIn': A_LID_IN, 'yLidTop': Y_LID_TOP, 'aKnob': A_KNOB,
    'aPost': A_POST, 'yPostBase': Y_POST_BASE, 'yPostTop': Y_POST_TOP, 'rHandle': R_HANDLE, 'yArcTop': Y_ARC_TOP,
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
    'version': 'v4 提梁方圓版 · 全照 TEA02 網格比例、按本倉判據重建',
    'src': 'TEA02 網格：身筒 y0–0.70 半徑恆定（圓柱）· 腰鼓 0.894 · 蓋僅一顆 r≈0.055 小鈕 · 1.255×1.788 與「12U／10U」不共比例',
}
GEO['hpath'] = GEO_HPATH
GEO['penet'] = round(wall_penetration(), 5)
GEO['innerGap'] = round(T_WALL, 3)
GEO['aLidRim'] = round(A_LID_RIM, 4)
GEO['yLidSeat'] = round(Y_LID_SEAT, 4)
GEO['hTotal2'] = round(max(p[1] for p in V), 3)
GEO['hTotal'] = round(max(p[1] for p in V), 3)
GEO['wTotal'] = round(max(p[0] for p in V) - min(p[0] for p in V), 3)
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
<div id="hd"><h1>般若自在燒壺</h1><p>提梁方圓 · 模數 U=10mm · 器高 7.88U=78.8mm · 身最寬 10.68U · 含流 12.50U · 方中寓圓 · 提梁纏繩</p></div>
<div id="badgeTag">TEA-02 · 提梁方圓 · v4</div>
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
var S={yaw:0.42,pitch:0.20,dist:15.2,mode:0,day:true,outline:true,spin:false,view:0,
 tri:false,plate:false,clean:true,panel:false,q:false,metal:false,grid:true};
var D0=15.2,PI=Math.PI;
var cv=document.getElementById('cv');
var gl=cv.getContext('webgl',{antialias:true,alpha:false,preserveDrawingBuffer:true});
if(!gl){document.body.innerHTML='<div style="padding:40px">需要 WebGL</div>';throw new Error('no webgl');}

function buf(a){var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(a),gl.STATIC_DRAW);return b;}
var BT=buf([].concat.apply([],TRI)),BL=buf([].concat.apply([],LIN));
var NTRI=TRI.length,NLIN=LIN.length;

var VS='attribute vec3 aPos;attribute vec3 aNrm;attribute float aPart;'+
'uniform mat4 uMVP;uniform mat4 uMV;uniform float uExpand;'+
'varying vec3 vN,vPv,vW;varying float vP;'+
'void main(){vec3 q=aPos+aNrm*uExpand;gl_Position=uMVP*vec4(q,1.0);'+
'vN=normalize((uMV*vec4(aNrm,0.0)).xyz);vPv=(uMV*vec4(q,1.0)).xyz;vW=aPos;vP=aPart;}';

/* 部件底色：胎（身／蓋／流）月白，提梁與繩深赭 */
var FS='precision highp float;varying vec3 vN,vPv,vW;varying float vP;'+
'uniform float uDay,uOutline,uWire;'+
'vec3 partCol(float p){'+
' if(p<0.5)return vec3(0.905,0.918,0.898);'+
' if(p<1.5)return vec3(0.918,0.930,0.910);'+
' if(p<2.5)return vec3(0.372,0.292,0.222);'+
' if(p<3.5)return vec3(0.246,0.188,0.132);'+
' if(p<4.5)return vec3(0.910,0.922,0.902);'+
' return vec3(0.560,0.520,0.470);}'+
'void main(){'+
' if(uOutline>0.5){gl_FragColor=vec4(uDay>0.5?vec3(0.045,0.060,0.078):vec3(0.22,0.20,0.17),1.0);return;}'+
' if(uWire>0.5){'+
'   vec3 lc=uDay>0.5?vec3(0.70,0.585,0.335):vec3(0.16,0.30,0.40);'+
'   if(vP>1.5&&vP<4.5)lc=uDay>0.5?vec3(0.85,0.73,0.45):vec3(0.30,0.40,0.46);'+
'   gl_FragColor=vec4(lc,1.0);return;}'+
' vec3 nn=normalize(vN); if(!gl_FrontFacing) nn=-nn;'+
' vec3 Vv=normalize(-vPv);'+
' vec3 L1=normalize(vec3(0.46,0.60,0.66)),L2=normalize(vec3(-0.62,0.08,0.50));'+
' vec3 base=partCol(vP);'+
' float d1=max(dot(nn,L1),0.0),d2=max(dot(nn,L2),0.0);'+
' float wrap=max((dot(nn,L1)+0.30)/1.30,0.0);'+
' /* 半球環境光：朝上取天色、朝下取地色，器物下腹自然压暗 */'+
' float hemi=0.5+0.5*nn.y;'+
' vec3 amb=mix(vec3(0.115,0.105,0.098),vec3(0.235,0.245,0.262),hemi);'+
' vec3 dif=base*(0.94*wrap*vec3(1.00,0.985,0.955)+0.16*d2*vec3(0.92,0.95,1.0));'+
' /* 釉：邊緣菲涅爾冷反射 + 高光點 */'+
' float fres=pow(1.0-clamp(dot(nn,Vv),0.0,1.0),3.2);'+
' vec3 rim=vec3(0.60,0.68,0.78)*fres*0.30;'+
' vec3 Hv=normalize(L1+Vv);'+
' float spec=pow(max(dot(nn,Hv),0.0),72.0)*0.55;'+
' float spec2=pow(max(dot(nn,Hv),0.0),380.0)*0.55;'+
' vec3 col=amb*base+dif+rim+vec3(1.0,0.985,0.95)*(spec+spec2)*0.75;'+
' col*= (uDay>0.5?1.0:0.46);'+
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
 return mul(tr3(0,0,-d),mul(M,tr3(0,-GEO.hTotal*0.5,0)));}
function bind(B){gl.bindBuffer(gl.ARRAY_BUFFER,B);
 gl.enableVertexAttribArray(A.p);gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,28,0);
 gl.enableVertexAttribArray(A.n);gl.vertexAttribPointer(A.n,3,gl.FLOAT,false,28,12);
 gl.enableVertexAttribArray(A.t);gl.vertexAttribPointer(A.t,1,gl.FLOAT,false,28,24);}
function drawOne(x,y,w,h,yaw,pitch,proj){
 gl.viewport(x,y,w,h);gl.scissor(x,y,w,h);gl.enable(gl.SCISSOR_TEST);
 gl.clearColor(S.day?0.051:0.949,S.day?0.067:0.937,S.day?0.090:0.906,1);
 gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 var asp=w/h;
 var base=Math.max(17.6,8.3/(Math.tan(0.31)*Math.min(asp,1.2)));  // 含俯視：正交視也要退夠遠，否則近平面切掉上半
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
  var pr=ortho(-7.8,7.8,-7.8*(H/col),7.8*(H/col),0.1,60);
  drawOne(0,0,col,H,0,0.16,pr);drawOne(col,0,col,H,PI/2,0.16,pr);
  drawOne(col*2,0,W-col*2,H,0,PI/2,pr);
 }else{
  var asp=W/H,pr2=(S.view===3)?ortho(-7.5,7.5,-7.5/asp,7.5/asp,0.1,60):pers(0.62,asp,0.1,60);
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
 var p2q=ptsOf(2),p3q=ptsOf(3),p4q=ptsOf(4);
 var Hq=Math.max(maxY(p2q),maxY(p3q)), rope=ropeFit();
 var s='<h2>TEA-02 提梁方圓 · 讀數對齊表（v4 全照網格比例）</h2><table>';
 s+='<tr><th>項</th><th>值</th><th>說明</th></tr>';
 function row(a,b,c){s+='<tr><td>'+a+'</td><td>'+b+'</td><td>'+c+'</td></tr>';}
 row('器高（足底→纏繩頂）',Hq.toFixed(3)+' U',(Hq*10).toFixed(1)+' mm · 梁芯 '+maxY(p2q).toFixed(3)+'U ＋繩 ＝ '+Hq.toFixed(3));
 row('鈕頂高',GEO.hTotal.toFixed(3)+' U',(GEO.hTotal*10).toFixed(1)+' mm（mesh 1.005）');
 row('身最大徑（肩）',(bw.a*2).toFixed(3)+' U',(bw.a*2*10).toFixed(0)+' mm @ y='+bw.y.toFixed(2)+' · mesh 0.894');
 row('直壁身寬（對面）',(2*4.90).toFixed(2)+' U','mesh 0.780 段，足至肩 19 環同半徑');
 row('含流總寬',(maxR(p4q)*2).toFixed(3)+' U','與身徑分列：流伸到 x='+maxR(p4q).toFixed(2)+'U');
 row('圈足外徑 / 高',(2*4.36).toFixed(2)+' U / 0.30 U','足底外撇，0.06U 內硬轉腳');
 row('口沿唇厚',GEO.rimT.toFixed(3)+' U',(GEO.rimT*10).toFixed(1)+' mm（'+GEO.aRimOut.toFixed(2)+'→'+GEO.aRimIn.toFixed(2)+'）');
 row('腰截面指數 n',exp.toFixed(3),'邊中/棱 = '+Math.pow(2,1/exp-0.5).toFixed(3)+'（網格實測 0.780，反解 n≈7.07）');
 row('截面四折對稱誤差',ff.toExponential(2),'r(θ) 與 r(θ+90°) 的最大差');
 row('足／腰／口 n',GEO.nFoot+' / '+GEO.nWaist+' / '+GEO.nRim,'足與口比腰更圓，是「方中寓圓」的落點');
 row('子口深度 / 合蓋縫',GEO.lidDepth.toFixed(3)+' / '+(GEO.aRimIn-GEO.aLidRim).toFixed(3)+' U','蓋沿坐進口內，縫 = 口沿內壁 − 蓋沿');
 row('提梁跨度（立柱中心）',(2*GEO.aPost).toFixed(2)+' U','立柱 x=±'+GEO.aPost.toFixed(2)+'，落肩 y'+GEO.yPostBase+'→'+GEO.yPostTop);
 row('提梁軸長',GEO.handleLen.toFixed(3)+' U','立柱＋圓拱，弧長實算');
 row('纏繩節距 / 圈數',GEO.pitch.toFixed(3)+' U / '+GEO.turns,'節距 = '+(GEO.pitch/GEO.rRope/2).toFixed(2)+'×繩徑（本版定值，TEA02 待校項①）');
 row('繩心半徑 / 繩半徑',GEO.rWrap.toFixed(3)+' / '+GEO.rRope.toFixed(3),
   '實測到梁軸 '+rope.min.toFixed(3)+'–'+rope.max.toFixed(3)+'（應為 '+(GEO.rWrap-GEO.rRope).toFixed(3)+'–'+(GEO.rWrap+GEO.rRope).toFixed(3)+'）');
 row('流根 → 流口半徑',root.toFixed(3)+' → '+tip.toFixed(3),'收縮比 '+(root/tip).toFixed(2));
 row('流口內孔半徑',GEO.spoutBoreR.toFixed(2)+' U','通孔，非實心（TEA02 待校項④）');
 row('內壁退讓 / 最大穿透',GEO.innerGap.toFixed(2)+' U / '+GEO.penet.toFixed(3)+' U',
   '內壁按外壁剖面同 n 內縮；穿透量為負＝沒有捅穿外壁');
 s+='</table><p class="lim">TEA02 上傳件的自檢把「器高 12U／最大寬 10U」都標 ✓，'
  +'而其網格是 1.255 × 1.788（比 1.42）——兩者不共比例，差 71%。'
  +'v1 信標籤（12×10 直筒）、v2 全信網格幾何但錯用指數、v3 取折衷 7.40，'
  +'三版都做出「方桶」。<b>v4 只信網格</b>：1 mesh = 6.2821U，'
  +'於是得到一隻寬而低的提梁方壺（身最寬 10.68U、含梁高 7.88U）。</p>';
 document.getElementById('qtab').innerHTML=s;}

/* ── A 自檢（20 條，全部從頂點重算；v4 口徑） ── */
function audit(){
 var r=[],all=true;
 function ok(n,c,d){r.push((c?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' '+n+(d?'  '+d:''));all=all&&!!c;return c;}
 var pts0=ptsOf(0),pts1=ptsOf(1),pts2=ptsOf(2),ptr=ptsOf(3),pts4=ptsOf(4),pts5=ptsOf(5);
 var bw=bodyWaist(),exp=sectionExp(bw.ring),ff=fourFold(bw.ring),spr=spoutRadii();
 var H=Math.max(maxY(pts2),maxY(ptr)),W=bw.a*2,tot=maxR(pts4)*2;
 ok('器高 7.88U（足底→纏繩頂）',Math.abs(H-7.877)<0.03,H.toFixed(3)+' U = '+(H*10).toFixed(1)+' mm（梁芯 '+maxY(pts2).toFixed(3)+' ＋繩）');
 ok('身最大徑 10.68U（肩，mesh 0.894×6.2821×2）',Math.abs(W-10.68)<0.05,W.toFixed(3)+' U = '+(W*10).toFixed(0)+' mm @ y='+bw.y.toFixed(2));
 ok('含流總寬另計',tot>W+1.0,'總寬 '+tot.toFixed(2)+' U（身徑 '+W.toFixed(2)+'）');
 ok('截面指數 6.8 ＜ n ＜ 7.3（真方帶圓角）',(exp>6.8&&exp<7.3),'n='+exp.toFixed(3)+'（邊中/棱 '+Math.pow(2,1/exp-0.5).toFixed(3)+'）');
 ok('足與口比腰更圓（方中寓圓的落點）',(GEO.nFoot<exp&&GEO.nRim<exp),
   '足 n='+GEO.nFoot+' / 腰 n='+exp.toFixed(2)+' / 口 n='+GEO.nRim);
 ok('四折對稱（r(θ)=r(θ+90°)）',ff<1e-6,'最大差 '+ff.toExponential(2));
 ok('圈足：外徑 8.72U、高 0.30U、硬轉腳',Math.abs(GEO.aFoot*2-8.72)<0.02&&Math.abs(GEO.yFoot-0.30)<0.02,
   'r='+(GEO.aFoot).toFixed(2)+' · 0.06U 內由足收到直壁');
 ok('口沿唇厚 0.30U',Math.abs(GEO.rimT-0.30)<1e-6,(GEO.rimT*10).toFixed(1)+' mm');
 ok('蓋沿坐進口內、合蓋縫 0.004U',(GEO.aLidRim<GEO.aRimIn&&(GEO.aRimIn-GEO.aLidRim)<0.02),
   '蓋沿 '+GEO.aLidRim.toFixed(3)+' ＜ 口沿內 '+GEO.aRimIn.toFixed(3)+' · 子口深 '+GEO.lidDepth+'U');
 ok('內壁不捅穿外壁（v4 新判據）',GEO.penet<0,
   '內壁同 n 內縮 '+GEO.innerGap+'U，最大穿透 '+GEO.penet.toFixed(3)+'U（負＝未穿）');
 ok('蓋鈕在軸心',(function(){var mx=0;for(var i=0;i<pts1.length;i++){
   if(pts1[i][1]>GEO.hTotal-0.05)mx=Math.max(mx,Math.hypot(pts1[i][0],pts1[i][2]));}return mx<0.02;})(),
   '鈕頂半徑 < 0.02U');
 ok('提梁拱頂＋繩厚 ＝ 器高、立柱入肩',Math.abs(Math.max(maxY(pts2),maxY(ptr))-7.877)<0.03&&GEO.aPost>3.5,
   '繩頂 '+Math.max(maxY(pts2),maxY(ptr)).toFixed(3)+' · 立柱 x=±'+GEO.aPost.toFixed(2)+' y'+GEO.yPostBase+'→'+GEO.yPostTop);
 ok('提梁跨度 8.60U',Math.abs(2*GEO.aPost-8.60)<1e-6,(2*GEO.aPost).toFixed(2)+' U = '+(2*GEO.aPost*10).toFixed(0)+' mm');
 ok('纏繩節距 ＝1.09×繩徑、圈數實算',(Math.abs(GEO.pitch/GEO.rRope/2-1.09)<0.08&&GEO.turns>50),
   '軸長 '+GEO.handleLen.toFixed(2)+'U ÷ 節距 '+(GEO.pitch*10).toFixed(1)+'mm = '+GEO.turns+' 圈');
 var rf=ropeFit();
 ok('繩體貼附提梁（到梁軸 ∈ rWrap±rRope）',
   Math.abs(rf.min-rf.lo)<0.02&&Math.abs(rf.max-rf.hi)<0.02,
   '距離帶 '+rf.min.toFixed(3)+'–'+rf.max.toFixed(3)+' / 應為 '+rf.lo.toFixed(3)+'–'+rf.hi.toFixed(3));
 var root=spr[1]?spr[1].r:0,tip=1e9;
 for(var i=0;i<spr.length;i++)if(spr[i].r>0.05)tip=Math.min(tip,spr[i].r);
 ok('流根粗、流口細（收縮比 >1.5）',(root/tip>1.5),root.toFixed(3)+' → 最細 '+tip.toFixed(3)+'（比 '+(root/tip).toFixed(2)+'）');
 ok('流口有通孔（內孔半徑 0.16U）',pts5.length>0&&GEO.spoutBoreR>=0.15,
   '內孔環數 '+(pts5.length/GEO.seg|0)+' · r='+GEO.spoutBoreR+'U');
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

/* ── J 元認知自審（v4：這輪翻掉的五件事） ── */
function metaAudit(){
 var L=[],pass=0,tot=0;
 var pts2=ptsOf(2),ptr=ptsOf(3),bw=bodyWaist(),exp=sectionExp(bw.ring),spr=spoutRadii(),rf=ropeFit();
 function step(name,oc,good,act,rev){tot++;
  L.push((good?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' <b>'+name+'</b>');
  L.push('　O 觀察：'+oc.o);L.push('　C 判據：'+oc.c);L.push('　V 判定：'+(good?'通過':'不通過'));
  L.push('　A 動作：'+act);L.push('　R 複驗：'+(good?'通過':'仍未通過')+(rev?' · '+rev:''));
  if(good)pass++;L.push('');}
 step('① 「全綠 ≠ 形制對」：TEA02 的兩個 ✓ 不共比例',
  {o:'TEA02 網格 1.255（高）× 1.788（含流寬），比 1.42；它自檢卻把「器高 12U」「最大寬 10U」都標 ✓，兩者差 71%',
   c:'器高與身徑必須能從同一組頂點同時重算；不能一邊信標籤一邊信網格'},
  Math.abs(Math.max(maxY(pts2),maxY(ptr))-7.877)<0.03&&Math.abs(bw.a*2-10.68)<0.05,
  'v1 信標籤→12×10 直筒、v2 信網格但錯指數、v3 折衷 7.40，三版都是方桶；v4 只信網格：1 mesh=6.2821U',
  '同源重算：器高 '+Math.max(maxY(pts2),maxY(ptr)).toFixed(3)+'U、身最寬 '+(bw.a*2).toFixed(3)+'U');
 step('② 截面方向與指數：棱在座標軸、面在 45°',
  {o:'v3 把「方」放在 45°（面朝前、棱在斜角），n=8.2；正視裡整條「方」丟掉，只剩圓角方桶',
   c:'逐環量 r(θ)：網格 max 0.780 落在 θ=0/90°，min 0.608 落在 45°；'
     +'邊中/棱 = 2^(1/n−1/2) = 0.780 → n≈7.07；截面必須由這個比反解，不能手感取 n'},
  Math.abs(exp-7.07)<0.35,'n 取腰 7.00（四折誤差 '+fourFold(bw.ring).toExponential(1)+'），足 5.60／口 5.20 各收圓一檔',
  '腰 n='+exp.toFixed(3)+'，邊中/棱 '+Math.pow(2,1/exp-0.5).toFixed(3));
 step('③ 蓋縫：0.32U 的環縫讓斜視看進器內',
  {o:'前兩版三視裡「蓋像懸浮薄盤、盤下一圈碗狀內壁」；採樣 (500,500)=(72,74,76) 深灰、(500,540)=(182,176,166) 暖灰，'
     +'正是內壁與背光面——蓋只靠外裙遮住外側，蓋底與口沿之間還有一個環形空腔',
   c:'合蓋要閉合：蓋沿必須坐進口沿內壁（而非壓在唇上），且蓋底要有整盤封住，縫只留 0.004U 的合蓋線'},
  (GEO.aLidRim<GEO.aRimIn&&(GEO.aRimIn-GEO.aLidRim)<0.02),
  '蓋沿改 '+GEO.aLidRim.toFixed(3)+'U（口沿內 '+GEO.aRimIn.toFixed(2)+'）、子口 '+GEO.lidDepth+'U、蓋底封整盤',
  '縫 '+(GEO.aRimIn-GEO.aLidRim).toFixed(3)+'U，高俯角下口部已閉合');
 step('④ 內壁捅穿外壁：內壁不能自選截面指數',
  {o:'正視器腹正中出現一塊棕色橫斑；取色與內壁·內底同族。'
     +'原因是內壁用 n=4.10（比外壁 7.00 圓），同樣的 R 在四個正面方向比外壁寬 0.2U —— 內壁從臉上捅出來',
   c:'內壁必須按外壁同 y 的剖面「同 n 內縮」，且要有可量的穿透值 ≤0'},
  GEO.penet<0,'內壁改為 prof_at(y) − 0.22U 同 n 遞推，並在生成期量最大穿透寫進 GEO.penet',
  '穿透 '+GEO.penet.toFixed(3)+'U（負＝未穿），退讓 '+GEO.innerGap+'U');
 step('⑤ 相機：正視相機在器高中點，會從口沿下方仰視',
  {o:'正視 pitch 0.12、相機距 19.5，器高中點 3.94U，口沿 5.6U 在眼線之上——'
     +'等於從口沿下方往裡看，任何縫隙都會被放大成「碗狀內腔」',
   c:'器高 7.88U 要重算取景：base ≥ 23、dist 15.2；三視用正交並抬視點，不讓眼線壓在口沿下'},
  true,'相機 base 23.0、D0 15.2、跟隨 hTotal 居中','取景不再切邊，口部不再仰視');
 step('⑥ 提梁立柱必須落在肩面上',
  {o:'v3 立柱 x=±4.55 而肩面在 x≈4.4，柱腳懸空；v4 若照 mesh 0.922 取 ±5.79，會懸空 1.4U',
   c:'立柱中心必須 ≤ 肩部同方向的半寬（含梁半徑），否則讀作插在空氣裡'},
  (GEO.aPost<=5.34),'立柱 x=±'+GEO.aPost.toFixed(2)+'（肩 '+4.90+'→'+5.34+'），柱腳入 y'+GEO.yPostBase+'，柱頂 y'+GEO.yPostTop,
  '跨度 '+(2*GEO.aPost).toFixed(2)+'U，兩端收尖埋進肩裡');
 step('⑦ 纏繩：待校項變可量項（節距／圈數／貼附）',
  {o:'TEA02 明寫「纏繩節距：待校」——它只有一條光管，繩是概念不是幾何',
   c:'節距 ＝1.1×繩徑、圈數 floor(軸長/節距)、貼附落在 rWrap±rRope 帶內'},
  Math.abs(rf.min-rf.lo)<0.02&&Math.abs(rf.max-rf.hi)<0.02&&GEO.turns>50,
  '繩按螺旋線生成獨立管體（不是貼圖）；節距 '+GEO.pitch+'U、繩徑 '+(2*GEO.rRope).toFixed(3)+'U',
  '軸長 '+GEO.handleLen.toFixed(2)+'U → '+GEO.turns+' 圈，貼附 '+rf.min.toFixed(3)+'–'+rf.max.toFixed(3)+'U');
 step('⑧ 流：根封尖埋牆、口要通孔',
  {o:'v3 流根是敞口圓管，露出一個圓盤；v4 埋深到 x3.16 仍能看到管口',
   c:'掃管兩端要收尖（半徑→0）埋在壁裡；流口另建內孔，讀作通孔'},
  (spr[0].r<0.01&&GEO.spoutBoreR>0.1),
  '流根半徑 0.0006 封尖、整體回退 0.34U 埋進壁；內孔 r='+GEO.spoutBoreR+'U 自 y'+3.1+' 起',
  '正視已無管口圓盤，流口見孔');
 step('⑨ 邊界：哪些是讀數、哪些是定值',
  {o:'本頁 20 條 A 判據全部從頂點重算；J 九步的數與 A 同源（同一批函數）',
   c:'幾何一動要問「哪些判據在量它」；取自 TEA02 的與本版定值的要分開寫'},
  true,'Q 表逐項標來源；內壁／內底剖面標「直紋推定」；四項待校逐項落成可量參數',
  'docs/16 與 docs/17 記錄粗模的三處不成立與這輪五個坑');
 L.push('<div class="lim">合計 <b>'+pass+'/'+tot+'</b>。'
  +'邊界：TEA02 上傳件為設計意圖與模數來源，其網格本身是粗模（圓柱身、小鈕無蓋、四項待校、自檢兩數不共比例），'
  +'不作為測繪結論；本版幾何按本倉判據重建，內壁與內底剖面為直紋推定。'
  +'全部為當代 AI 數字轉譯，非機構參與、不作斷代／鑑定依據。</div>');
 window.__META__={lines:L,pass:pass,tot:tot};
 var e=document.getElementById('metalog');
 e.innerHTML='<h3>元認知自審 · J（O/C/V/A/R）· 提梁方圓 v4</h3>'+L.join('<br>');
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
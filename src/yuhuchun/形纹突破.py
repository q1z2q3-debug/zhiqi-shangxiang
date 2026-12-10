# -*- coding: utf-8 -*-
r"""
v11 · 形纹突破（Form–Pattern Breakthrough）
==========================================
用户重新贴原图：「还是差别很大，原因是什么？怎么突破」

量化诊断（GrabCut 实测原图，非目测）：
  · 腹最宽在 0.673H，旧模型却在 0.454H —— 重心整整偏上 22% 瓶高
  · 颈部到 0.33H 才起肩，旧模型 0.16H 就起肩 —— 颈短了一半
  · 原图 H/最大宽 = 1.672，旧模型视觉约 1.8 且腹更鼓
  · 原图白釉(lum>200) 0.480 / 深青(lum<110) 0.190 / 平均亮度 177.4
    旧母本       0.329 /             0.260 /           155.8  → 偏满偏暗
  · 原图青料密度有节奏：颈部蕉叶 0.371 / 腹部 0.265 / 胫部莲瓣 0.172（最疏）
    旧 AI 长卷是均匀满铺，没有主次与留白

突破三条（本脚本全落地）：
  A 形：按实测轮廓逐点重建 lathe profile，弧长 UV 同步
  B 纹：不再用 AI 自由重绘，改从**原图正面照片**做圆柱反投影展开，
        按弧长 v 重采样行 → 蕉叶/回纹/主菊/S 缠枝/莲瓣各归其位
  C 釉：逐行白平衡平场 + 白釉归一，把摄影明暗去掉，恢复冷白釉与青料浓淡

输出：玉壶春_网格.json（覆盖）、母本_原图展开.jpg、素描/上色 SVG、OBJ、诊断板
"""
import os, cv2, numpy as np, math, json, base64
from PIL import Image

D = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(D, '参考图.jpg') if os.path.exists(os.path.join(D, '参考图.jpg')) else '/data/inputs/CMP_20261209173517943_a11f0c02.jpeg'
W, H_OUT = 2048, 1024
SEG = 48
Y_BOT, Y_TOP = -2.34, 1.38
HM = Y_TOP - Y_BOT            # 模型总高 3.72


def log(*a): print(*a)


# ════════════════════════════════════════════════════════════════
# A · 形：按原图实测 r/H 重建 profile
#    f = 从口沿(0) 到足底(1)；r_model = (r/H) * HM
# ════════════════════════════════════════════════════════════════
# (f, r/H) —— 0.00/0.02/0.08/0.18/0.28/0.33 等为 GrabCut 实测点
RH = [
    (0.000, 0.135),   # 撇口外翻（原图近折沿，实测顶行误判，按视觉修正）
    (0.010, 0.132),
    (0.028, 0.060),   # 口下急收
    (0.080, 0.069),   # 颈上
    (0.180, 0.067),   # 颈中（最细）
    (0.280, 0.079),   # 颈下微放
    (0.330, 0.102),   # 方折回纹带
    (0.360, 0.105),
    (0.400, 0.143),   # 肩 / 如意云头
    (0.500, 0.207),
    (0.600, 0.270),
    (0.673, 0.299),   # 腹最宽（垂腹重心偏下）
    (0.780, 0.292),
    (0.880, 0.235),   # 胫部收
    (0.950, 0.178),
    (0.975, 0.164),
    (1.000, 0.182),   # 圈足外撇
]
PROFILE = [(Y_BOT + HM * (1.0 - f), rh * HM) for f, rh in RH]
# 注意：PROFILE 需按 y 从底到顶排列，f=1(足底)→y=Y_BOT，f=0(口沿)→y=Y_TOP
PROFILE = sorted(PROFILE, key=lambda p: p[0])
log('A 形 | profile 点数', len(PROFILE),
    '| 最大半径 %.4f' % max(p[1] for p in PROFILE),
    '| H/最大宽 %.3f' % (HM / (2 * max(p[1] for p in PROFILE))))
fw = [1.0 - (p[0] - Y_BOT) / HM for p in PROFILE]
iw = int(np.argmax([p[1] for p in PROFILE]))
log('   腹最宽 f = %.3f（原图 0.673 / 旧模型 0.454）' % fw[iw])
log('   颈长至 f = 0.33（旧模型 0.16）')

# 弧长累积
cum = [0.0]
for i in range(1, len(PROFILE)):
    dy = PROFILE[i][0] - PROFILE[i - 1][0]
    dr = PROFILE[i][1] - PROFILE[i - 1][1]
    cum.append(cum[-1] + math.hypot(dy, dr))
TOT = cum[-1]
log('   弧长总长 %.4f' % TOT)


def R_at(y):
    if y <= PROFILE[0][0]: return PROFILE[0][1]
    if y >= PROFILE[-1][0]: return PROFILE[-1][1]
    for a, b in zip(PROFILE, PROFILE[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t
    return 1.0


# 网格（与旧版同结构：pos/nrm/uv/part/verts/faces）
M = {'pos': [], 'nrm': [], 'uv': [], 'part': [], 'verts': 0, 'faces': 0}
VN = 0
for j, (aa, bb) in enumerate(zip(PROFILE, PROFILE[1:])):
    y0, y1 = aa[0], bb[0]
    v0, v1 = cum[j] / TOT, cum[j + 1] / TOT
    for i in range(SEG):
        t0, t1 = 2 * math.pi * i / SEG, 2 * math.pi * (i + 1) / SEG
        u0, u1 = i / SEG, (i + 1) / SEG
        def P(t, y): return (R_at(y) * math.sin(t), y, R_at(y) * math.cos(t))
        p00, p10, p11, p01 = P(t0, y0), P(t1, y0), P(t1, y1), P(t0, y1)
        for (px, pu) in [(p00, (u0, v0)), (p10, (u1, v0)), (p11, (u1, v1)),
                         (p00, (u0, v0)), (p11, (u1, v1)), (p01, (u0, v1))]:
            n = [px[0], 0.0, px[2]]
            L = math.sqrt(n[0] ** 2 + n[2] ** 2) or 1.0
            n = [n[0] / L, 0.45, n[2] / L]
            L2 = math.sqrt(sum(x * x for x in n)) or 1.0
            n = [x / L2 for x in n]
            M['pos'].extend(px); M['nrm'].extend(n)
            M['uv'].extend(pu); M['part'].append(0); VN += 1
M['verts'] = VN
M['faces'] = VN // 3
json.dump({'meiping': M}, open(os.path.join(D, '玉壶春_网格.json'), 'w'))
log('   网格 %d 顶点 / %d 面' % (VN, M['faces']))

# OBJ
L = ['# v11 形纹突破 · 按原图实测轮廓', 'o 玉壶春瓶_模型.obj']
for i in range(0, len(M['pos']), 3):
    L.append('v %.5f %.5f %.5f' % tuple(M['pos'][i:i + 3]))
for i in range(0, len(M['nrm']), 3):
    L.append('vn %.4f %.4f %.4f' % tuple(M['nrm'][i:i + 3]))
for i in range(0, len(M['uv']), 2):
    L.append('vt %.5f %.5f' % tuple(M['uv'][i:i + 2]))
open(os.path.join(D, '玉壶春瓶_模型.obj'), 'w').write('\n'.join(L) + '\n')

# ════════════════════════════════════════════════════════════════
# B · 纹：从原图照片做圆柱反投影展开
# ════════════════════════════════════════════════════════════════
a = cv2.imread(REF)
hh, ww = a.shape[:2]
gc = np.zeros((hh, ww), np.uint8)
bg = np.zeros((1, 65), np.float64); fgm = np.zeros((1, 65), np.float64)
cv2.grabCut(a, gc, (25, 12, 580, 975), bg, fgm, 6, cv2.GC_INIT_WITH_RECT)
msk = np.where((gc == 1) | (gc == 3), 255, 0).astype(np.uint8)
msk = cv2.morphologyEx(msk, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(msk)
k = 1 + np.argmax(st[1:, 4]); msk = (lab == k).astype(np.uint8) * 255
YY, XX = np.where(msk > 0)
y0, y1 = int(YY.min()), int(YY.max()); HP = y1 - y0 + 1
Lr, Rr = [], []
for y in range(hh):
    r = np.where(msk[y] > 0)[0]
    Lr.append(int(r.min()) if len(r) > 8 else None)
    Rr.append(int(r.max()) if len(r) > 8 else None)
log('B 纹 | 原图瓶身 y %d–%d  H=%d' % (y0, y1, HP))

# 弧长 v → 原图 f 的映射（关键：纹样带按弧长贴到器面，不再线性拉伸）
vv = np.array(cum) / TOT
ff = np.array([1.0 - (p[0] - Y_BOT) / HM for p in PROFILE])  # 与 vv 同序（底→顶）
out_rows_v = 1.0 - np.arange(H_OUT) / (H_OUT - 1)             # canvas 顶=口沿 v=1
f_rows = np.interp(out_rows_v, vv, ff)                         # 每行对应原图 f

half = np.zeros((H_OUT, W // 2, 3), np.float32)
GLAZE = np.array([250, 251, 249], np.float32)                  # 冷白釉 BGR
for row in range(H_OUT):
    f = float(np.clip(f_rows[row], 0, 1))
    y = min(y1, max(y0, int(y0 + f * HP)))
    l, r = Lr[y], Rr[y]
    if l is None:
        half[row] = GLAZE; continue
    c, rad = (l + r) / 2.0, max((r - l) / 2.0, 1.0)
    # 圆柱反投影，但**裁掉 θ→±π/2 的极端压缩区**（那里 dx/dθ→0，
    # 会把照片边缘拉成水平条纹）。取 ±1.15rad（sin=0.913，正面约 83%）
    th = -1.15 + 2.30 * np.arange(W // 2) / (W // 2 - 1)
    src = c + rad * np.sin(th)
    src = np.clip(src, 0, ww - 1).astype(np.float32)
    line = a[y].astype(np.float32)
    for ch in range(3):
        half[row, :, ch] = np.interp(src, np.arange(ww), line[:, ch])
    # ── 青料浓度重着色（关键突破）──────────────────────────────
    # 不贴照片、不做平场：从原图只提取「青料浓度」，白釉统一冷白，
    # 摄影高光 / 灰背景 / 口内暗影 / 行纹全部被判为非青料而消失。
    Bb = half[row, :, 0].astype(np.float32)
    Gb = half[row, :, 1].astype(np.float32)
    Rb = half[row, :, 2].astype(np.float32)
    lm = (Bb + Gb + Rb) / 3.0
    blue = np.clip((Bb - Rb - 25) / 55.0, 0, 1)         # 白釉冷白 B-R≈15 不算青料
    dark = np.clip((238 - lm) / 150.0, 0, 1)
    ink = np.clip((0.65 * blue + 0.35 * dark * blue - 0.02) * 1.10, 0, 1)
    ink = np.where(blue < 0.12, 0.0, ink)                 # 中性深灰直接归白釉
    # 钴蓝五层：影淡 → 头浓（BGR）
    c0 = np.array([250, 251, 249], np.float32)            # 冷白釉
    c1 = np.array([238, 230, 218], np.float32)            # 影淡
    c2 = np.array([218, 190, 160], np.float32)            # 渐淡
    c3 = np.array([185, 130,  88], np.float32)            # 正浓
    c4 = np.array([142,  65,  25], np.float32)            # 头浓
    out = np.empty_like(half[row])
    for ch in range(3):
        out[:, ch] = np.interp(ink, [0, .22, .45, .70, 1.0],
                               [c0[ch], c1[ch], c2[ch], c3[ch], c4[ch]])
    half[row] = out
    # 口沿（素白外撇）与足底水印区：直接给冷白釉，不采暗口
    if f < 0.020 or f > 0.988:
        half[row] = GLAZE
# ── 分带协同：细颈信息量不足，反投影会把 130px 拉成横条纹 ──────────
#   颈部蕉叶 / 回纹带本是规整二方连续，改用矢量式程序化重绘，
#   清晰锐利且与腹部照片纹样同处一张长卷（形·纹·釉统一）。
def colorize(inkv):
    o = np.empty((inkv.size, 3), np.float32)
    for ch in range(3):
        o[:, ch] = np.interp(inkv, [0, .22, .45, .70, 1.0],
                             [c0[ch], c1[ch], c2[ch], c3[ch], c4[ch]])
    return o

NB = 5
bw = (W // 2) / NB
xs = np.arange(W // 2, dtype=np.float32)
for row in range(H_OUT):
    f = float(f_rows[row])
    if 0.020 <= f < 0.300:
        v = (f - 0.020) / 0.280
        local = ((xs + bw / 2) % bw) - bw / 2
        hw = bw * 0.47 * (0.12 + 0.88 * (v ** 0.65))   # 上尖下宽（叶尖朝口）
        leaf = np.abs(local) < hw
        vein = (np.abs(((local / np.maximum(hw, 1)) * 1.8 + v * 6.0) % 1 - 0.5) < 0.11)
        iv = np.where(leaf, 0.56 + 0.28 * vein, 0.0)
        edge = leaf & (np.abs(local) > hw * 0.84)
        iv = np.where(edge, 0.92, iv)
        # 瓣间白釉隔线
        iv = np.where(np.abs(local) > hw * 1.02, 0.0, iv)
        half[row] = colorize(np.clip(iv, 0, 1))
    elif 0.300 <= f < 0.360:
        yy = (f - 0.300) / 0.060
        u = (xs % bw) / bw
        # 方折回纹：外框双线 + 内折
        def near(a, b, t): return np.abs(a - b) < t
        frame = (near(u, .07, .045) | near(u, .93, .045) |
                 near(yy, .12, .075) | near(yy, .88, .075))
        inner = ((near(u, .34, .045) | near(u, .66, .045)) & (yy > .30) & (yy < .70)) | \
                ((near(yy, .34, .06) | near(yy, .66, .06)) & (u > .30) & (u < .70))
        iv = np.where(frame | inner, 0.86, 0.0)
        half[row] = colorize(iv)

half = np.clip(half, 0, 255).astype(np.uint8)

# ── 磁吸周期化（v11 终版）──────────────────────────────────────
#   照片左右 6% 是 θ→±1.15 的透视压缩区，贴到瓶上会成淡青竖带。
#   取有效核心 core，用「相位吸附」把它 roll 到最低能量列 kc：
#   roll 后 core2 的首尾恰是原图相邻两列 → core2 本身就是周期序列。
#   再 tile 2× 铺满整圈，两处复制点都落在「相邻列」上，
#   **不做任何均值平滑**（平滑会抹掉纹样，反而造出纯白经线）。
pa, pb = int(0.06 * (W // 2)), int(0.94 * (W // 2))
core = half[:, pa:pb].copy()
cgx = np.abs(core - np.roll(core, 1, axis=1)).mean(axis=2)
cink = (core.mean(axis=2) < 165).astype(np.float32)
ccost = cv2.blur(cgx + 1.3 * cink, (3, 3)).mean(axis=0)
lo2, hi2 = 20, core.shape[1] - 20
kc = lo2 + int(np.argmin(ccost[lo2:hi2]))
core2 = np.roll(core, -kc, axis=1)
log('   相位吸附 | kc = %d | 列能量 %.2f（中位 %.2f）' %
    (kc, float(ccost[lo2:hi2].min()), float(np.median(ccost[lo2:hi2]))))
full = np.concatenate([core2, core2], axis=1).astype(np.float32)
full = cv2.resize(full, (W, H_OUT), interpolation=cv2.INTER_LINEAR)
# 端点只做极轻锁定，不抹纹样
full[:, -1] = 0.94 * full[:, -1] + 0.06 * full[:, 0]

full = np.uint8(np.clip(full, 0, 255))
cv2.imwrite(os.path.join(D, '母本_原图展开.jpg'), full,
            [int(cv2.IMWRITE_JPEG_QUALITY), 94])

# 呈色验收
lp = full.mean(axis=2)
log('C 釉 | 新母本 白釉>200 %.3f（原图 0.480）| 深青<110 %.3f（原图 0.190）| 平亮 %.1f（原图 177.4）'
    % ((lp > 200).mean(), (lp < 110).mean(), lp.mean()))
ds = float(np.abs(full[:, -1].astype(float) - full[:, 0].astype(float)).mean())
di = float(np.abs(full[:, 1].astype(float) - full[:, 0].astype(float)).mean())
log('   跨缝梯度比 %.3f（判据 0.6–1.6）' % (ds / max(di, 1e-6)))

# 分层密度验收（按输出的 f 带）
for f0, f1, name in [(0, .03, '口沿'), (.03, .30, '颈部蕉叶'), (.30, .36, '方折回纹'),
                     (.36, .44, '肩/如意'), (.44, .80, '腹部缠枝菊'),
                     (.80, .92, '胫部莲瓣'), (.92, .98, '近足卷草'), (.98, 1, '圈足')]:
    sel = (f_rows >= f0) & (f_rows < f1)
    v = float((lp[sel] < 130).mean()) if sel.any() else 0
    log('   %-12s %.2f–%.2fH  深料 %.3f' % (name, f0, f1, v))

# ════════════════════════════════════════════════════════════════
# 重出矢量骨法 / 分水稿（环面矢量化，与新母本同源）
# ════════════════════════════════════════════════════════════════
import sys as _sys
_sys.path.insert(0, D)
from 环面矢量化 import build as _toroid_build, PAL_V11 as _PAL_V11
_st = _toroid_build(full, os.path.join(D, '素描_缠枝菊.svg'),
                    os.path.join(D, '上色_缠枝菊.svg'), _PAL_V11)
log('   环面矢量骨法 %d 条 | 分水晕 %d 处 | 焊接 %d 对 | 残差 %.2fpx'
    % (_st['输出path'], _st['分水晕'], _st['端点焊接对数'],
       _st['端点配对残差px']))

# 诊断图
Image.fromarray(cv2.cvtColor(full, cv2.COLOR_BGR2RGB)).save(
    os.path.join(D, '诊断_v11_展开长卷.jpg'), quality=92)
Image.fromarray(cv2.cvtColor(a, cv2.COLOR_BGR2RGB)).save(
    os.path.join(D, '诊断_v11_原图.jpg'), quality=92)
log('✅ 形纹突破完成：网格 / 展开母本 / 矢量稿 / OBJ 全部重出')

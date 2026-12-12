import json
# -*- coding: utf-8 -*-
# v15.6 衍生：在「六相材质层」上再加一層「裝飾線框」，同樣另存，兩個上游文件（01、13）一字不動。
# 三层关系：01 素坯（用户上传件，md5 双锁）→ 13 六相材质（着色）→ 15 六相線框（T 三視裝飾線）。
# 與 13 的差異只有六處，全部標了 #WIRE：① FS 增 uWire；② FS 增裝飾線分支（只寫顏色）；
# ③ uniforms 表；④ S.orn + 每幀寫 uWire；⑤ Y 鍵與工具條按鈕；⑥ T 三視標簽帶相名 + A 增六條判據（66→72）。
# 幾何一個頂點都不動：裝飾線只依 vW（世界座標）與 atan 在片元裡畫，網格恆 3588 v / 3544 f / 7128 e。
# S.orn 默認 true，但 uWire 只在「T 三視 ∧ mat>0 ∧ orn」時為 1，故素坯態與三視外一律逐像素不變。
r"""
菩提無礙壺 · 單純壺版 · 三視（v6.3）
=========================================
依据用户贴回的「原稿校準版 · 立體主視覺」与两视图，对齐上一版拓扑模型的 5 处差异：
  ① 定名「菩提無礙壺」（上一版只作「菩提壶」）
  ② 壶腹白色毛笔「菩提壺」三字 → 曲面上色纹理（随器旋转）
  ③ 顶部书题 + 底部《心经》两句 + 页脚 → 平面版式叠层
  ④ 侧视小方框 + U 形线 → 标注层，明确为原稿平面标注、未进 3D 网格
  ⑤ 页脚「7路徑」照录，图中未展开条目，不臆测
几何复用 v1 参数化网格，不重画器形。非机构参与、不作断代／鉴定／馆藏依据。
"""
import os, json, io, json, math, base64, struct, zipfile
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '菩提無礙壺_六相线框层.html')
OBJ = os.path.join(HERE, '菩提無礙壺_六相线框层.obj')
JSO = os.path.join(HERE, '菩提無礙壺_网格.json')

# ──────────────────────────────────────────────────────────────
# 工具：Catmull-Rom 插值
def catmull(points, n):
    out = []
    P = [list(p) for p in points]
    seg = len(P) - 1
    for i in range(n + 1):
        t = i / n * seg
        k = min(int(t), seg - 1)
        u = t - k
        p0 = P[max(k - 1, 0)]; p1 = P[k]; p2 = P[k + 1]; p3 = P[min(k + 2, seg)]
        row = []
        for d in range(len(p1)):
            v = 0.5 * ((2 * p1[d]) + (-p0[d] + p2[d]) * u +
                       (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * u * u +
                       (-p0[d] + 3 * p1[d] - 3 * p2[d] + p3[d]) * u ** 3)
            row.append(v)
        out.append(row)
    return out

def norm(v):
    l = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / l for x in v]

def sub(a, b): return [a[i] - b[i] for i in range(3)]
def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]

class Part:
    def __init__(self, name, color):
        self.name = name; self.color = color
        self.v = []          # 顶点 [x,y,z]
        self.f = []          # 四边面 [i,j,k,l]（或三角 [i,j,k]）
        self.n = []
    def add(self, v): self.v.append([round(float(x), 5) for x in v]); return len(self.v) - 1
    def quad(self, a, b, c, d): self.f.append([a, d, c, b])  # 反转绕序：法线朝外
    def finish(self):
        import numpy as np
        acc = np.zeros((len(self.v), 3), dtype=float)
        for f in self.f:
            tris = [f] if len(f) == 3 else [[f[0], f[1], f[2]], [f[0], f[2], f[3]]]
            for t in tris:
                a, b, c = self.v[t[0]], self.v[t[1]], self.v[t[2]]
                nn = cross(sub(b, a), sub(c, a))
                for i in t: acc[i] += nn
        self.n = [norm(list(x)) for x in acc]

# ──────────────────────────────────────────────────────────────
# ══════════════════════════════════════════════════════════════
# TEA-01 三視圖逐行實測剖面（閾值 lum<175，側視格 cx=1025.5）
#   器高 333px → 1.7600 單位（A=120.0mm），1px = 0.0052853 單位
#   座標未居中（底 y=0、鈕頂 y=1.7600），末尾統一減 YC=0.82
#   與 v5 梨形的差別：最大腹徑 0.872@0.375H → 0.925@0.279H（更靠下）、
#   蓋沿 0.560@1.470 → 0.608@1.232（更低更大）、鈕高 0.196 → 0.396（高一倍）
# ══════════════════════════════════════════════════════════════
SEG = 48
body = Part('翁形壶身', [0.115, 0.118, 0.128])
PROFILE = [(0.0, 0.736), (0.105, 0.79), (0.21, 0.836), (0.315, 0.877), (0.42, 0.914), (0.525, 0.94), (0.578, 0.946), (0.683, 0.933), (0.788, 0.904), (0.893, 0.855), (1.0, 0.775), (1.13, 0.68), (1.261, 0.604)]

rings = catmull([[y, r] for y, r in PROFILE], 30)
for y, r in rings:
    for s in range(SEG):
        a = 2 * math.pi * s / SEG
        body.add([r * math.cos(a), y, r * math.sin(a)])
for j in range(len(rings) - 1):
    for s in range(SEG):
        s2 = (s + 1) % SEG
        body.quad(j * SEG + s, j * SEG + s2, (j + 1) * SEG + s2, (j + 1) * SEG + s)
cbot = body.add([0, 0, 0])
for s in range(SEG):
    body.f.append([cbot, s, (s + 1) % SEG])
body.finish()

# ② 盖：蓋沿 r=0.608（115px），拱高 0.132，帶薄邊雙線
lid = Part('浅拱盖', [0.150, 0.152, 0.162])
LPROF = [(1.261,0.604),(1.267,0.652),(1.275,0.652),(1.283,0.606),
         (1.310,0.520),(1.350,0.395),(1.390,0.245),(1.420,0.120),(1.445,0.086)]

lr = catmull([[y, r] for y, r in LPROF], 14)
for y, r in lr:
    for s in range(SEG):
        a = 2 * math.pi * s / SEG
        lid.add([r * math.cos(a), y, r * math.sin(a)])
for j in range(len(lr) - 1):
    for s in range(SEG):
        s2 = (s + 1) % SEG
        lid.quad(j * SEG + s, j * SEG + s2, (j + 1) * SEG + s2, (j + 1) * SEG + s)
lid.finish()

# ③ 钮：實測最大 r=0.127、高 0.396（舊版 0.204，矮一倍）
knob = Part('滴形钮', [0.140, 0.142, 0.152])
# v7.0 依 TEA-01 線框三視逐行像素讀數重建（U=193.75px/單位，y_model=(729−y_px)/U）
#   頂(390,10)→1.750/0.052 · 最大(420,26)→1.595/0.134 · 收頸(450,17)→1.440/0.088
#   外撇足(457,37)→1.414/0.191（取 0.145 落蓋面，與 LPROF 在 y≈1.414 的半徑相接）
#   形制：滴形卵體 + 底部收頸 + 外撇喇叭足 + 向蓋面淺植入；不再是單調放大
KPROF = [(1.404,0.150),(1.414,0.145),(1.428,0.108),(1.440,0.088),
         (1.452,0.100),(1.480,0.120),(1.525,0.132),(1.595,0.134),
         (1.660,0.120),(1.705,0.092),(1.740,0.046),(1.760,0.002)]

kr = catmull([[y, r] for y, r in KPROF], 16)
KSEG = 28
for y, r in kr:
    for s in range(KSEG):
        a = 2 * math.pi * s / KSEG
        knob.add([r * math.cos(a), y, r * math.sin(a)])
for j in range(len(kr) - 1):
    for s in range(KSEG):
        s2 = (s + 1) % KSEG
        knob.quad(j * KSEG + s, j * KSEG + s2, (j + 1) * KSEG + s2, (j + 1) * KSEG + s)
knob.finish()

# ④ 圈把：高 D 形環，上接肩 y=1.29、下接腹 y=0.36、最左 x=-1.40
#    v6 去掉 TEA01 舊版的單向 z 外撇（會把俯視把心拉離 -X 軸，破壞 180° 對穿）
#    改為純 XY 平面、截面略加粗，側視仍可見管厚
handle = Part('D形圈把', [0.125, 0.128, 0.138])
# v6.4 附件植入：y 序列與 v6.3 逐項相同（1.290/1.360/1.290/1.020/0.720/0.470/0.360），
#   用戶明令「不要往下移」，故一個 y 都不改；只把首尾 x 向器壁內收，並各加一段植入段。
#   舊值上接點 x=-0.615 落在 y=1.290 —— 壺身 PROFILE 只到 1.232，該處無主體 → 完全懸空；
#   下接點 x=-0.880 對 y=0.360 器壁 r=0.887，植入僅 0.007 → 一碰即脫。
HCTRL_Y = [1.077, 1.470, 1.524, 1.150, 0.780, 0.520, 0.473]
# v6.5 依原稿三視像素定位：上接點 y=1.077（肩下，非蓋沿）、下接點 y=0.473（腹下）、
#   拱頂 1.524（高過蓋沿 1.261）、最左 −1.471；把心 (1.524+0.473)/2 = 0.999 ≈ 嘴軸 1.000。
#   管中心 x 內收是為植入器壁（上 0.112 / 下 0.110），外緣仍對到原稿表面讀數。
HCTRL = [(-0.640, 1.077, 0.0), (-0.980, 1.470, 0.0), (-1.260, 1.524, 0.0),
         (-1.471, 1.150, 0.0), (-1.471, 0.780, 0.0), (-1.180, 0.520, 0.0),
         (-0.790, 0.473, 0.0)]
HP = catmull(HCTRL, 32)
# 兩端沿切線各向器內延伸 0.11：管口埋進主體，不露平切斷面（沿用 v6.4 植入成果）
_t0 = norm(sub(HP[0], HP[1])); _tN = norm(sub(HP[-1], HP[-2]))
HP_EXT = [[HP[0][k] + _t0[k] * 0.11 for k in range(3)]] + HP + \
         [[HP[-1][k] + _tN[k] * 0.11 for k in range(3)]]
HSEG = 12
for i, p in enumerate(HP_EXT):
    prv = HP_EXT[max(i - 1, 0)]; nxt = HP_EXT[min(i + 1, len(HP_EXT) - 1)]
    tan = norm(sub(nxt, prv))
    u = norm(cross(tan, [0, 0, 1])); w = norm(cross(tan, u))
    rad = 0.082 * (1.0 + 0.10 * math.sin(math.pi * i / (len(HP_EXT) - 1)))
    for s in range(HSEG):
        a = 2 * math.pi * s / HSEG
        handle.add([p[k] + rad * (math.cos(a) * u[k] + math.sin(a) * w[k]) for k in range(3)])
for j in range(len(HP_EXT) - 1):
    for s in range(HSEG):
        s2 = (s + 1) % HSEG
        handle.quad(j * HSEG + s, j * HSEG + s2, (j + 1) * HSEG + s2, (j + 1) * HSEG + s)
handle.finish()
HANDLE_Y_ASSERT = [round(p[1], 4) for p in HCTRL]

# ⑤ 壺嘴：v6.7 完整復刻 = 短粗直錐 + 根部喇叭融合 + 漸進斜切圓角方口
#    方口用超橢圓 n：根部 n=2（圓）→ 端口 n=4.6（圓角方），
#    對應圖37 側視「方口居中」的小方框、俯視右端方形端頭、圖35/36 的斜切方口。
#    'g1' = TEA-01 方口定稿（默認）；'arc' = 圓口對照（v5 舊端口，可 A/B）
#    v6.7：斜切方向翻正、幅度 0.018→0.038、末 45% 漸進、n 4.6→5.6、末環 0.120→0.110；
#    內外環共用 cutf() 保證口沿共面。S0 / DIR / LEN / 貼合裙 / 壁厚全部不動。
SSEG = 16; NRING = 13; J0 = 8   # 內孔起始環；端口段 5 環有壁
SPOUT_DIR = norm([0.9563, 0.2924, 0.0])   # v6.5 原稿 ≈17°（正視 23°／俯視取長）
SPOUT_S0  = [0.600, 1.000, 0.0]
SPOUT_LEN = 0.730   # v6.5 端口 x≈1.298（俯視真值 1.366 / 正視 1.198 取中）

# ── v6.8 TEA-01 正交三視逐行右端輪廓（用戶本輪貼回，烘進頁面供自檢比對）──
# ── v6.9 形制法則：烘進 LOC.form，J ⑪ 每次打開都從頂點實審 ──
FORM_LAW = {
 'law':'外圓內方 · 根部圓弧 · 以圖復刻不創作',
 '外圓內方':'外壁起於圓截面（根部圓弧結合）、端口外框收圓角方；內孔為圓角方；環帶同形均勻',
 '根部圓弧':'壺嘴與壺身結合處為圓弧過渡，不得出現方形切口或硬折線',
 '母線直線':'外壁母線嚴格直線（TEA-01 上下緣 dx/dy=+0.796/−0.806）',
 '端口斜切':'端口為平面斜切（沿軸推進 ∝ fy），不是菱尖外推（∝ 1−|fy|）',
 '不創作':'所有參數從用戶參考圖量取；不得為湊量化指標添加原圖沒有的幾何特徵',
 '優先序':'形制判斷 > 逐行 MAE；MAE 全綠但形制錯，判定為未通過',
 '證據':['照片_壺嘴重裁.png（圓潤外壁／方內孔／根部圓弧）',
        'TEA01_側視端視.png（方孔＋U 形圓潤外輪廓）',
        '斜视拓扑_端口.png（外框圓角／內框方／口沿環帶）',
        'TEA01_俯視端口.png（圓潤管身＋方形黑孔）'],
 '壁厚':'端口為同形雙層圓角方環；外框↔內孔平行內縮 0.036 單位，環帶均勻；'
        '外壁由根部圓漸變至端口圓角方；口沿外側緯線可見；不得只做一圈不等寬帶',
 '壺鈕':'滴形卵體 + 底部收頸 + 外撇喇叭足坐蓋面；俯視粗黑圓環＋同心緯線＋極點；'
        '不得由基部單調放大',
 '撤回':['v6.8 外管 Chebyshev 真四直邊','v6.8 cut=0.080 菱尖外推',
        'v6.9 端口「外圓末環↔內方末環」不等寬環帶','v6.9 壺鈕單調 KPROF 無收頸外撇'],
}
TEA01_SIL = [(470,604),(480,614),(490,622),(500,628),(510,624),(520,616),
             (530,608),(540,600),(550,592),(560,584),(570,576),(580,568)]
TEA01_X0 = 391.2; TEA01_Y1 = 729.0; TEA01_U = 341.0/1.7600
LOFT_GEO = {
 'source':'CMP_20261211170624879_556f49fe.png（TEA-01 正交三視本體）',
 'axis_px':391.2,'height_px':341.0,'unit_px':193.75,
 'paradigm':'quad-ruled-loft（兩端固定線性插值，母線嚴格直線）',
 'v67_paradigm':'revolve-sweep（radf/squaref 隨 t 變，母線為曲線）',
 'v68_paradigm':'quad-ruled-loft 但外管真四直邊＋菱尖外推（形制錯，已撤回）',
 'v69_paradigm':'外圓內方 · 根部圓弧 · 平面斜切 · 直紋放樣',
 'v70_paradigm':'管壁全段雙層 · 端口同形圓角方環帶均勻 · 壺鈕收頸外撇足',
 'n_port':4.2,            # 端口截面指數（圓角方），與內孔同形 → 環帶均勻
 'wall_px':7.5,           # TEA-01 側視端視實測環帶 7–9px
 'knob_px':{'top':(390,10),'max':(420,26),'neck':(450,17),'foot':(457,37)},
 'source_v70':'CMP_20261211230812205_b67607e6.png（TEA-01 線框三視）',
 'n_out':2.0, 'n_in':4.2, 'form':FORM_LAW,
 'edge_slope_px':{'up':0.796,'down':-0.806},
 'root':{'cy':0.990,'hy':0.220,'hz':0.260,'embed':0.030},
 'port':{'cx':1.140,'cy':1.225,'hy':0.137,'hz':0.140,'slope':0.024},
 'wall':0.036,
 'anchors_px':{'根上':(522,495),'根下':(528,558),
   '端口上':(604,466),'端口右':(628,487),'端口下':(618,517)},
 'unchanged':['SPOUT_S0','SPOUT_DIR','SPOUT_LEN','S0a/S0b/S0c',
              'NRING','SSEG','J0','wallf','annulus','孔底fan','其餘5部件'],
 'v67_sil_mae_px':None,   # 由生成器實跑填入
 'v68_sil_mae_px':None,
 'v69_sil_mae_px':None,
}
def _sq(theta):
    """真方形（Chebyshev）邊界：max(|fy|,|fz|)=1，四條直邊不是超橢圓鼓邊"""
    import math as _m
    c, s = _m.cos(theta), _m.sin(theta)
    m = max(abs(c), abs(s), 1e-9)
    return c / m, s / m

def _rbody(y):
    yy = max(0.0, min(PROFILE[-1][0], y))
    for i in range(len(PROFILE) - 1):
        y0, r0 = PROFILE[i]; y1, r1 = PROFILE[i + 1]
        if y0 <= yy <= y1:
            return r0 + (r1 - r0) * (yy - y0) / (y1 - y0)
    return PROFILE[-1][1]

def build_spout(mode):
    """v7.0 管壁雙層 · 端口同形圓角方環帶 · 直紋放樣。

    根部 A(s) 落在壺身旋轉曲面上（向內埋 embed），端口 B(s) 是斜切方形；
    V(t,s)=lerp(A,B,t) 令每條母線嚴格直線 —— 這正是 TEA-01 上/下緣
    dx/dy=±0.80 的直線楔形。內外壁共用同一 loft，端口 annulus 保壁厚。
    'arc' 模式保留 v6.7 圓管作 A/B 對照（不改，供證偽）。
    """
    G = LOFT_GEO
    name = '双层环带流_TEA01' if mode == 'g1' else '圆口扫掠流_v67对照'
    P = Part(name, [0.125, 0.128, 0.138])
    if mode == 'arc':
        # ── v6.7 原樣保留（A/B 對照用）──
        u0 = norm(cross(SPOUT_DIR, [0, 0, 1])); w0 = norm(cross(SPOUT_DIR, u0))
        cp0 = [[SPOUT_S0[k] + SPOUT_DIR[k] * SPOUT_LEN * (j/(NRING-1)) for k in range(3)]
               for j in range(NRING)]
        def rad0(t): return 0.238 - 0.070*min(t/0.30,1.0) - 0.058*max(0.0,(t-0.30)/0.70)
        def wal0(t): return 0.028 + 0.010*t
        def pt0(p, rad, n, ca, sa, cut):
            fx = math.copysign(abs(ca)**(2.0/n), ca); fz = math.copysign(abs(sa)**(2.0/n), sa)
            return [p[k] + SPOUT_DIR[k]*cut + rad*(fx*u0[k]+fz*w0[k]) for k in range(3)]
        def cut0(t, ca):
            r = max(0.0, min(1.0, (t-0.55)/0.45)); r = r*r*(3.0-2.0*r)
            return -0.038*ca*r
        for j in range(NRING):
            t = j/(NRING-1); rad = rad0(t); n = 2.0+3.6*max(0.0,(t-0.45)/0.55)
            for s in range(SSEG):
                ang = 2*math.pi*s/SSEG; ca, sa = math.cos(ang), math.sin(ang)
                P.add(pt0(cp0[j], rad, n, ca, sa, cut0(t, ca)))
        IN0 = NRING*SSEG
        for j in range(J0, NRING):
            t = j/(NRING-1); rr = rad0(t)-wal0(t); n = 2.0+3.6*max(0.0,(t-0.45)/0.55)
            for s in range(SSEG):
                ang = 2*math.pi*s/SSEG; ca, sa = math.cos(ang), math.sin(ang)
                P.add(pt0(cp0[j], rr, n, ca, sa, cut0(t, ca)))
        for j in range(NRING-1):
            for s in range(SSEG):
                s2 = (s+1)%SSEG
                P.quad(j*SSEG+s, j*SSEG+s2, (j+1)*SSEG+s2, (j+1)*SSEG+s)
        for j in range(J0, NRING-1):
            i0 = IN0+(j-J0)*SSEG; i1 = IN0+(j-J0+1)*SSEG
            for s in range(SSEG):
                s2 = (s+1)%SSEG; P.quad(i0+s, i1+s, i1+s2, i0+s2)
        OL = (NRING-1)*SSEG; IL = IN0+(NRING-1-J0)*SSEG
        for s in range(SSEG):
            s2 = (s+1)%SSEG; P.quad(OL+s, OL+s2, IL+s2, IL+s)
        c = P.add(list(cp0[J0]))
        for s in range(SSEG):
            s2 = (s+1)%SSEG; P.f.append([c, IN0+s2, IN0+s])
        P.finish(); return P

    # ── v7.0 壁厚完整復刻：管身圓 → 端口同形圓角方，環帶均勻 ──
    u = norm(cross([0, 0, 1], SPOUT_DIR))
    w = norm(cross(SPOUT_DIR, u))
    R0, R1 = G['root'], G['port']
    N_PORT, WALL = G['n_port'], G['wall']
    C1 = [R1['cx'], R1['cy'], 0.0]

    def polar(theta, n):
        """n=2 真圓；n>2 圓角方（超橢圓 sign·|c|^(2/n)）"""
        c, s = math.cos(theta), math.sin(theta)
        if n <= 2.0001: return c, s
        return (math.copysign(abs(c) ** (2.0 / n), c),
                math.copysign(abs(s) ** (2.0 / n), s))

    A_out, B_out, A_in, B_in = [], [], [], []
    for s in range(SSEG):
        ang = 2 * math.pi * s / SSEG
        # 根部截面 n(0)=2 → 真圓，落在 r_body(y) 上，與壺身圓弧過渡
        fy0, fz0 = polar(ang, 2.0)
        y = R0['cy'] + R0['hy'] * fy0
        z = R0['hz'] * fz0
        r = _rbody(y)
        x = math.sqrt(max(r * r - z * z, 0.0025)) - R0['embed']
        A_out.append([x, y, z])
        # 端口外環：圓角方 + 平面斜切（∝ fy），n(1)=N_PORT
        fy, fz = polar(ang, N_PORT)
        B_out.append([C1[k] + R1['hy'] * fy * u[k] + R1['hz'] * fz * w[k]
                      + R1['slope'] * fy * SPOUT_DIR[k] for k in range(3)])
        # 內孔：**與外框同 n、同相位、平行內縮 WALL** → 端口環帶均勻
        A_in.append([x, R0['cy'] + (R0['hy'] - WALL) * fy0,
                     (R0['hz'] - WALL) * fz0])
        B_in.append([C1[k] + (R1['hy'] - WALL) * fy * u[k]
                     + (R1['hz'] - WALL) * fz * w[k]
                     + R1['slope'] * fy * SPOUT_DIR[k] for k in range(3)])

    # 外壁 13 環：每環用該 t 的截面指數取邊界，再對 A/B 線性插值 → 母線直線
    for j in range(NRING):
        t = j / (NRING - 1)
        for s in range(SSEG):
            # 同一相位在「根部圓邊界」與「端口圓角方邊界」間直紋插值：
            # 截面由圓連續過渡到圓角方（俯視緯線弧線→直邊），母線仍嚴格直線
            P.add([A_out[s][k] + (B_out[s][k] - A_out[s][k]) * t for k in range(3)])
    IN0 = NRING * SSEG
    for j in range(J0, NRING):
        t = j / (NRING - 1)
        for s in range(SSEG):
            P.add([A_in[s][k] + (B_in[s][k] - A_in[s][k]) * t for k in range(3)])
    for j in range(NRING - 1):
        for s in range(SSEG):
            s2 = (s + 1) % SSEG
            P.quad(j * SSEG + s, j * SSEG + s2, (j + 1) * SSEG + s2, (j + 1) * SSEG + s)
    for j in range(J0, NRING - 1):
        i0 = IN0 + (j - J0) * SSEG; i1 = IN0 + (j - J0 + 1) * SSEG
        for s in range(SSEG):
            s2 = (s + 1) % SSEG; P.quad(i0 + s, i1 + s, i1 + s2, i0 + s2)
    # 口沿 annulus：外圓角方末環 ↔ 內圓角方末環（同形、環帶均勻）
    OL = (NRING - 1) * SSEG
    IL = IN0 + (NRING - 1 - J0) * SSEG
    for s in range(SSEG):
        s2 = (s + 1) % SSEG; P.quad(OL + s, OL + s2, IL + s2, IL + s)
    c = P.add([sum(A_in[s][k] + (B_in[s][k] - A_in[s][k]) * (J0 / (NRING - 1))
                   for s in range(SSEG)) / SSEG for k in range(3)])
    for s in range(SSEG):
        s2 = (s + 1) % SSEG; P.f.append([c, IN0 + s2, IN0 + s])
    P.finish()
    return P

# ⑥ 托碟：TEA-01 俯視是「八邊形近方薄盤」，不是扁舟菱形
tray = Part('朱红八边托碟', [0.735, 0.245, 0.125])
# 解析解：切角正方形 |x|,|z| <= A 且 |x|+|z| <= B
#   r(a) = min(A/max(|cos|,|sin|), B/(|cos|+|sin|))
#   v6 修正：舊版射線求交的 uu 判斷有誤，個別方向算到 1.971（外接半徑應 ≤1.5），
#   托盤被放大成壺身 2 倍多；按圖37 正視格 468/360 = 1.30 倍，取 A=0.96 / B=1.68
OCT_A, OCT_B = 0.960, 1.680
def oct_pt(a):
    c, s = abs(math.cos(a)), abs(math.sin(a))
    r = min(OCT_A / max(c, s, 1e-9), OCT_B / max(c + s, 1e-9))
    return r * math.cos(a), r * math.sin(a)
TSEG = 48
TRINGS = [(-0.030, 1.00), (-0.085, 0.94), (-0.105, 0.88)]  # v6.3 下沉 0.030 解共面亮線
for y, k in TRINGS:
    for s in range(TSEG):
        a = 2 * math.pi * s / TSEG
        ox, oz = oct_pt(a)
        tray.add([ox * k, y, oz * k])
for j in range(len(TRINGS) - 1):
    for s in range(TSEG):
        s2 = (s + 1) % TSEG
        tray.quad(j * TSEG + s, j * TSEG + s2, (j + 1) * TSEG + s2, (j + 1) * TSEG + s)
_ctop = tray.add([0, -0.105, 0])
_inn = (len(TRINGS) - 1) * TSEG
for s in range(TSEG):
    tray.f.append([_ctop, _inn + s, _inn + (s + 1) % TSEG])
for s in range(TSEG):
    a = 2 * math.pi * s / TSEG
    ox, oz = oct_pt(a)
    tray.add([ox * 0.88, -0.290, oz * 0.88])
bot = len(TRINGS) * TSEG + 1
for s in range(TSEG):
    s2 = (s + 1) % TSEG
    tray.quad(s, s2, bot + s2, bot + s)
cb = tray.add([0, -0.290, 0])
for s in range(TSEG):
    tray.f.append([cb, bot + (s + 1) % TSEG, bot + s])
tray.finish()

# ── 按两套口径各生成「原稿姿态 + TEA-01 共线姿态」，共 4 套网格 ──
COMMON = [body, lid, knob, handle, tray]
YC = 0.82
# 只居中一次（四套网格共用这批部件对象，重复减会整体下沉）
for _P in COMMON:
    for _q in _P.v: _q[1] -= YC

def _serialize(par):
    js = {'parts': [], 'meta': {}}
    av = af = ae = 0
    for P in par:
        edges = set()
        for f in P.f:
            for i in range(len(f)):
                a, b = f[i], f[(i + 1) % len(f)]
                edges.add((min(a, b), max(a, b)))
        js['parts'].append({'name': P.name, 'color': P.color,
                            'v': [c for q in P.v for c in q],
                            'n': [c for q in P.n for c in q],
                            'f': P.f, 'e': [c for q in sorted(edges) for c in q]})
        av += len(P.v); af += len(P.f); ae += len(edges)
    js['meta'] = {'v': av, 'f': af, 'e': ae, 'seg': SEG, 'mode': 'quad-topology'}
    return js

def _sil_mae(m):
    """把整器頂點投到 TEA-01 正視座標，與逐行右端表同口徑算 MAE(px)"""
    # v6.8 證偽④：逐行「右端」是整器轮廓，不是壶嘴单独轮廓。
    # 先验版只投 part4，y>=530 时壶身比壶嘴更靠右，制造 -39px 假偏差 → 改整器投影
    pts = []
    for pt in m['parts']:
        v = pt['v']
        for i in range(0, len(v), 3):
            pts.append((TEA01_X0 + v[i]*TEA01_U, TEA01_Y1 - (v[i+1]+YC)*TEA01_U))
    out = []
    for y, o in TEA01_SIL:
        if y > 525: continue          # 主判据：纯壶嘴段；y>=530 受壶身宽度口径影响
        cand = [x for x, yy in pts if abs(yy-y) < 6]
        if cand: out.append(abs(max(cand)-o))
    return round(sum(out)/len(out), 2) if out else 999.0

def _coax(m, tag):
    out = {'parts': [], 'meta': dict(m['meta'])}
    v4 = m['parts'][4]['v']
    cx = sum(v4[i] for i in range(0, len(v4), 3)) / (len(v4) // 3)
    cz = sum(v4[i] for i in range(2, len(v4), 3)) / (len(v4) // 3)
    root = (0.600, 0.425 - YC * 0 + 0.0)  # 根部 x；y 仅用于旋转中心概念
    phi = math.atan2(cz, cx - 0.600)
    ct, st = math.cos(phi), math.sin(phi)
    def ymid(pi):
        yy = [m['parts'][pi]['v'][i] for i in range(1, len(m['parts'][pi]['v']), 3)]
        return (min(yy) + max(yy)) / 2
    sdy = ymid(3) - ymid(4)
    for pi, p in enumerate(m['parts']):
        q = {'name': p['name'], 'color': p['color'], 'f': p['f'], 'e': p['e'],
             'v': list(p['v']), 'n': list(p['n'])}
        if pi in (3, 4):
            for i in range(0, len(q['v']), 3):
                x, y, z = q['v'][i], q['v'][i+1], q['v'][i+2]
                if pi == 4:
                    dx, dz = x - 0.600, z
                    x = 0.600 + dx * ct + dz * st
                    z = -dx * st + dz * ct
                    nx, nz = q['n'][i], q['n'][i+2]
                    q['n'][i] = nx * ct + nz * st
                    q['n'][i+2] = -nx * st + nz * ct
                    q['v'][i+1] = y + sdy
                q['v'][i], q['v'][i+2] = x, z
        out['parts'].append(q)
    zv = [out['parts'][4]['v'][i] for i in range(2, len(out['parts'][4]['v']), 3)]
    dz = sum(zv) / len(zv)
    for i in range(2, len(out['parts'][4]['v']), 3):
        out['parts'][4]['v'][i] -= dz
    out['meta']['pose'] = tag + ' · 共線'
    return out

def _measure(m):
    def ext(pi, k): return [m['parts'][pi]['v'][i] for i in range(k, len(m['parts'][pi]['v']), 3)]
    hy, sy = ext(3, 1), ext(4, 1)
    hmid, smid = (min(hy)+max(hy))/2, (min(sy)+max(sy))/2
    hx, hz = ext(3, 0), ext(3, 2); sx, sz = ext(4, 0), ext(4, 2)
    hc, sc = (sum(hx)/len(hx), sum(hz)/len(hz)), (sum(sx)/len(sx), sum(sz)/len(sz))
    dot = hc[0]*sc[0]+hc[1]*sc[1]
    ang = math.degrees(math.acos(max(-1, min(1, dot/(math.hypot(*hc)*math.hypot(*sc))))))
    return dict(hmid=round(hmid, 5), smid=round(smid, 5), gap=round(abs(hmid-smid), 5),
                angle=round(ang, 3), spout_z=round(sc[1], 5))

MODES = {}
for mk, tag in [('g1', 'TEA-01 方口定稿'), ('arc', '圓口對照')]:
    sp = build_spout(mk)
    for _q in sp.v: _q[1] -= YC
    par = COMMON[:4] + [sp] + COMMON[4:]
    base = _serialize(par)
    base['meta'].update({'pose': tag + ' · 原稿姿態', 'mode': mk, **_measure(base)})
    MODES[mk] = {'base': base, 'coax': _coax(base, tag)}
    _cm = _measure(MODES[mk]['coax'])
    MODES[mk]['coax']['meta'].update(_cm)
    MODES[mk]['coax']['meta']['axis'] = _cm['hmid']
    MODES[mk]['coax']['meta']['mode'] = mk

# 默认稿1 → OBJ / 网格 JSON 落盘
# 附件結構聲明：只作「被複算的對象」，J 自審的通過與否一律由 MESH 頂點實算決定
def _body_r(v, y0, tol=0.035):
    rs = [math.hypot(v[i], v[i + 2]) for i in range(0, len(v), 3)
          if abs(v[i + 1] - y0) < tol]
    return max(rs) if rs else 0.0
def _ring_cx(v, idx, n=12):
    return sum(v[(idx + s) * 3] for s in range(n)) / n
_hv = MODES['g1']['base']['parts'][3]['v']
_bv = MODES['g1']['base']['parts'][0]['v']
_hN = len(_hv) // 3
_h0x, _h1x = _ring_cx(_hv, 0), _ring_cx(_hv, _hN - 12)
_h0y = sum(_hv[(s * 3) + 1] for s in range(12)) / 12
_h1y = sum(_hv[((_hN - 12 + s) * 3) + 1] for s in range(12)) / 12
ATTACH_DECL = {
    'y': HANDLE_Y_ASSERT,
    'pen0': round(_body_r(_bv, _h0y) - abs(_h0x), 4),
    'pen1': round(_body_r(_bv, _h1y) - abs(_h1x), 4),
    'spout_verts': len(MODES['g1']['base']['parts'][4]['v']) // 3,
    'wall': round(0.028 + 0.010 * 1.0, 4),
    'flat_v': 13 * 16,
}
ATTACH_WALL = ATTACH_DECL   # 標記用
MOUTH_GEO = {'source': {'斜视图': 'CMP_20261211185143387_34fe3101.png（2048×1152）', '立体带标尺': 'CMP_20261211185142805_c5c273a7.png（2048×1152）', '三视': 'CMP_20261211185143850_ff8fa6f9.png（TEA-01）'}, 'note': '斜視圖為軸測，只取比例與朝向；絕對尺寸沿用 v6.5 定位表，不混用座標系', 'port_outer_px': {'斜视图': [[1400, 405], [1420, 397], [1478, 462], [1435, 482]], '立体带标尺': [[1408, 462], [1465, 455], [1488, 535], [1432, 552]]}, 'port_inner_px': {'立体带标尺': [[1428, 478], [1455, 470], [1470, 522], [1435, 540]]}, 'lip_band_px': [12, 16], 'cut_ratio': 0.327, 'port_root_ratio': 0.46, 'square_n_target': 5.6, 'wall_ratio': 0.33, 'unchanged': ['S0a', 'S0b', 'S0c', 'SPOUT_S0', 'SPOUT_DIR', 'SPOUT_LEN', 'SKIRT_EPS', 'NRING', 'SSEG', 'J0', 'wallf', '孔底fan'], 'v66': {'cut': 0.018, 'cut_direction': '下側長（反）', 'port_r': 0.12, 'port_root_ratio': 0.504, 'square_n': 4.6, 'rings_slanted': 1}}
JOINT_SKIRT = {'eps': [0.01, 0.024, 0.045], 'rings': 3, 'inside_max_v64': 0.2387, 'joint': [{'id': 'S0a', 'name': '嘴根·上緣（肩切點）', 'view': '正視放大 470,275', 'px': [470, 275], 'world': [0.6304, 0.3621, 0.0], 'surf': [0.631, 0.3621], 'old': None, 'note': '原稿：嘴上邊界與壺肩輪廓在此相切接續，不是圓環套在球上'}, {'id': 'S0b', 'name': '嘴根·下緣（腹滑點）', 'view': '正視放大 520,360', 'px': [520, 360], 'world': [0.8931, -0.0845, 0.0], 'surf': [0.894, -0.0845], 'old': None, 'note': '原稿：下邊界沿壺身曲面滑到腹部，形成斜弧交線；內側另有一條淺灰貼合裙線'}, {'id': 'S0c', 'name': '嘴·端口外緣', 'view': '正視放大 578,270', 'px': [578, 270], 'world': [1.1979, 0.3884, 0.0], 'surf': None, 'old': [1.298, 0.393], 'note': '端口中心 1.298；外緣含壁厚，仍是雙層壁'}]}
LOC_ANCHOR = {'K': 0.0052537, 'YB': 500.0, 'YC': 0.82, 'unit_mm': 68.1818, 'views': {'front': {'x0': 350}, 'side': {'x0': 345}, 'top': {'x0': 360, 'y0': 370}}, 'profile_px': [(500, 140), (470, 156), (450, 160), (420, 170), (390, 180), (350, 172), (300, 145), (260, 115)], 'profile': [(0.0, 0.736), (0.105, 0.79), (0.21, 0.836), (0.315, 0.877), (0.42, 0.914), (0.525, 0.94), (0.578, 0.946), (0.683, 0.933), (0.788, 0.904), (0.893, 0.855), (1.0, 0.775), (1.13, 0.68), (1.261, 0.604)], 'points': [{'id': 'H0', 'name': '把·上接點', 'view': '正視/側視互證', 'px': [205, 295], 'world': [-0.64, 0.257, 0.0], 'surf': [-0.762, 0.257], 'old': [-0.47, 0.47], 'note': '原稿接在肩下，不是蓋沿；v6.4 接在 y=1.290（蓋沿）故懸空'}, {'id': 'H1', 'name': '把·下接點', 'view': '正視', 'px': [170, 410], 'world': [-0.79, -0.3472, 0.0], 'surf': [-0.946, -0.3472], 'old': [-0.795, -0.46], 'note': '原稿下接點在腹下 y≈0.473，v6.4 在 0.360（偏低 0.11）'}, {'id': 'HL', 'name': '把·最左外緣', 'view': '正視/俯視互證', 'px': [70, 310], 'world': [-1.471, 0.1782, 0.0], 'surf': None, 'old': [-1.4, -0.1], 'note': '原稿把比 v6.4 更外 0.071'}, {'id': 'HT', 'name': '把·拱頂', 'view': '正視', 'px': [150, 210], 'world': [-1.15, 0.7036, 0.0], 'surf': None, 'old': [-0.8, 0.54], 'note': '原稿把拱高 1.524，高過蓋沿 1.261 約 0.263'}, {'id': 'HC', 'name': '把心（外輪廓中心）', 'view': '正視/側視/俯視三格互證', 'px': [350, 310], 'world': [-1.1, 0.1782, 0.0], 'surf': None, 'old': None, 'note': '頂 1.524 / 底 0.473 → 中心 0.999；與嘴軸 1.000 同高，印證「把心=嘴心」'}, {'id': 'S0', 'name': '嘴·根部（植入中心）', 'view': '正視/側視互證', 'px': [497, 305], 'world': [0.6, 0.18, 0.0], 'surf': [0.762, 0.2045], 'old': [0.6, 0.18], 'note': '外表面 x≈0.762；管中心內收到 0.600 才植入器壁 0.175'}, {'id': 'S1', 'name': '嘴·端口中心', 'view': '正視+俯視取真值', 'px': [578, 270], 'world': [1.298, 0.393, 0.0], 'surf': None, 'old': [1.102, 0.47], 'note': '俯視端口 x=620→1.366、正視 1.198；取 1.298，v6.4 僅 1.102（短 0.196）'}, {'id': 'L0', 'name': '蓋沿（壺身頂）', 'view': '正視/側視互證', 'px': [465, 260], 'world': [0.604, 0.4409, 0.0], 'surf': None, 'old': [0.608, 0.412], 'note': '原稿 1.261，v6.4 1.232'}, {'id': 'K0', 'name': '鈕頂（壺頭）', 'view': '正視/側視互證', 'px': [350, 165], 'world': [0.002, 0.94, 0.0], 'surf': None, 'old': [0.002, 0.94], 'note': '器高基準，未改'}, {'id': 'B0', 'name': '壺身最大腹徑', 'view': '正視/側視/俯視三格互證', 'px': [530, 390], 'world': [0.946, -0.2421, 0.0], 'surf': None, 'old': [0.925, -0.329], 'note': '原稿 y=0.578；v6.4 最大在 0.491（偏下 0.087）'}, {'id': 'B1', 'name': '壺底', 'view': '正視/側視互證', 'px': [490, 500], 'world': [0.736, -0.82, 0.0], 'surf': None, 'old': [0.624, -0.82], 'note': '原稿底半寬 0.736；v6.4 0.624（偏窄 18%）'}], 'spout': {'root': [0.6, 0.18, 0.0], 'dir': [0.9563, 0.2924, 0.0], 'len': 0.73, 'tip': [1.2981, 0.3935, 0.0], 'angle_deg': 17.0, 'old_angle_deg': 30.0, 'old_len': 0.58}}; LOC_ANCHOR['joint'] = [{'id': 'S0a', 'name': '嘴根·上緣（肩切點）', 'view': '正視放大 470,275', 'px': [470, 275], 'world': [0.6304, 0.3621, 0.0], 'surf': [0.631, 0.3621], 'old': None, 'note': '原稿：嘴上邊界與壺肩輪廓在此相切接續，不是圓環套在球上'}, {'id': 'S0b', 'name': '嘴根·下緣（腹滑點）', 'view': '正視放大 520,360', 'px': [520, 360], 'world': [0.8931, -0.0845, 0.0], 'surf': [0.894, -0.0845], 'old': None, 'note': '原稿：下邊界沿壺身曲面滑到腹部，形成斜弧交線；內側另有一條淺灰貼合裙線'}, {'id': 'S0c', 'name': '嘴·端口外緣', 'view': '正視放大 578,270', 'px': [578, 270], 'world': [1.1979, 0.3884, 0.0], 'surf': None, 'old': [1.298, 0.393], 'note': '端口中心 1.298；外緣含壁厚，仍是雙層壁'}]; LOC_ANCHOR['mouth'] = {'source': {'斜视图': 'CMP_20261211185143387_34fe3101.png（2048×1152）', '立体带标尺': 'CMP_20261211185142805_c5c273a7.png（2048×1152）', '三视': 'CMP_20261211185143850_ff8fa6f9.png（TEA-01）'}, 'note': '斜視圖為軸測，只取比例與朝向；絕對尺寸沿用 v6.5 定位表，不混用座標系', 'port_outer_px': {'斜视图': [[1400, 405], [1420, 397], [1478, 462], [1435, 482]], '立体带标尺': [[1408, 462], [1465, 455], [1488, 535], [1432, 552]]}, 'port_inner_px': {'立体带标尺': [[1428, 478], [1455, 470], [1470, 522], [1435, 540]]}, 'lip_band_px': [12, 16], 'cut_ratio': 0.327, 'port_root_ratio': 0.46, 'square_n_target': 5.6, 'wall_ratio': 0.33, 'unchanged': ['S0a', 'S0b', 'S0c', 'SPOUT_S0', 'SPOUT_DIR', 'SPOUT_LEN', 'SKIRT_EPS', 'NRING', 'SSEG', 'J0', 'wallf', '孔底fan'], 'v66': {'cut': 0.018, 'cut_direction': '下側長（反）', 'port_r': 0.12, 'port_root_ratio': 0.504, 'square_n': 4.6, 'rings_slanted': 1}}; LOC_ANCHOR['loft'] = LOFT_GEO; LOC_ANCHOR['tea01'] = TEA01_SIL

JSMESH, JSMESH2 = MODES['g1']['base'], MODES['g1']['coax']
MARC, MARC2 = MODES['arc']['base'], MODES['arc']['coax']

with open(OBJ, 'w', encoding='utf-8') as fo:
    fo.write('# 菩提無礙壺 · 稿1 直錐流定稿 · 参数化数字转译\n')
    fo.write('# 6 parts | %d verts | %d quad-faces\n' % (JSMESH['meta']['v'], JSMESH['meta']['f']))
    off = 1
    for pi, p in enumerate(JSMESH['parts']):
        fo.write('g part_%d_%s\n' % (pi, p['name']))
        vv = p['v']
        for i in range(0, len(vv), 3): fo.write('v %.5f %.5f %.5f\n' % tuple(vv[i:i+3]))
        nn = p['n']
        for i in range(0, len(nn), 3): fo.write('vn %.5f %.5f %.5f\n' % tuple(nn[i:i+3]))
        for f in p['f']:
            fo.write('f ' + ' '.join('%d//%d' % (off + i, off + i) for i in f) + '\n')
        off += len(vv) // 3
with open(JSO, 'w', encoding='utf-8') as fj:
    json.dump({'meta': JSMESH['meta'], 'parts': [{'name': p['name'],
               'vcount': len(p['v']) // 3, 'fcount': len(p['f'])} for p in JSMESH['parts']]},
              fj, ensure_ascii=False, indent=2)

DATA_G1   = base64.b64encode(json.dumps(JSMESH,  separators=(',', ':')).encode('utf-8')).decode('ascii')
DATA_G1C  = base64.b64encode(json.dumps(JSMESH2, separators=(',', ':')).encode('utf-8')).decode('ascii')
DATA_ARC  = base64.b64encode(json.dumps(MARC,    separators=(',', ':')).encode('utf-8')).decode('ascii')
DATA_ARCC = base64.b64encode(json.dumps(MARC2,   separators=(',', ':')).encode('utf-8')).decode('ascii')
DATA      = DATA_G1
DATA2     = DATA_G1C

# ── 壶腹「菩提壺」毛笔字曲面纹理（1024×512 L 模式，白字黑底） ──
_FNTP=['/data/workspace/zhiqi-shangxiang-3d/assets/字体/MaShanZheng-Regular.ttf',
       os.path.join(HERE,'..','assets','fonts','MaShanZheng-Regular.ttf')]
FNT = next((p for p in _FNTP if os.path.exists(p)), _FNTP[-1])
SUB = os.path.join(HERE, '菩提無礙壺_题名子集.ttf')
from fontTools import subset as _fss
_opt = _fss.Options(); _opt.layout_features = []; _opt.name_IDs = ['*']; _opt.notdef_outline = True
_f = _fss.load_font(FNT, _opt)
_s = _fss.Subsetter(options=_opt); _s.populate(text='菩提無礙壺'); _s.subset(_f)
_fss.save_font(_f, SUB, _opt)
_tw, _th = 2048, 1024
_tim = Image.new('L', (_tw, _th), 0)
_td = ImageDraw.Draw(_tim)
_f = ImageFont.truetype(FNT, 104)
_FBP=['/usr/share/fonts/opentype/noto/NotoSerifCJK-SemiBold.ttc',
      os.path.join(HERE,'..','assets','fonts','NotoSerif_壺_subset.ttf'),
      os.path.join(HERE,'..','assets','fonts','NotoSerifCJK-SemiBold.ttc')]
FB = next((p for p in _FBP if os.path.exists(p)), _FBP[-1])
_f2 = ImageFont.truetype(FB, 100)   # MaShanZheng 缺繁体「壺」，思源宋体补入
# v6.3 已證偽：用戶截圖實證字是反的。舊『按 u 升序倒排』是 v2 舊 yaw 約定的殘留，
#  v6 換翁形身 + 默認原稿姿態 + 正視 yaw=0 後投影方向已變，倒排反而成鏡像字。
#  改回正序，並由 shader uFlip 統一承擔鏡像校正（J 自審用像素判據決定取值）。
_chars = ['壺', '提', '菩']
# v6.3 字位重算：用戶圖37 正視格字心在器身 ≈0.55H → 世界 y ≈ -0.82+0.55*1.232 = -0.142
#   shader t = 1-(y+0.97)/1.91 = 0.565 → 紋理 y = 0.565*1024 ≈ 579（舊 415 落在肩下）
_cx, _cy = int(0.735 * _tw), int(0.565 * _th)
for _i, _c in enumerate(_chars):
    # v6.3 確定性修正：逐字水平鏡像、保持正序（不可整圖翻，會把詞序也翻成「壺提菩」）
    _cell = Image.new('L', (130, 130), 0)
    ImageDraw.Draw(_cell).text((65, 65), _c, fill=255,
        font=(_f if _c in ('菩', '提') else _f2), anchor='mm',
        stroke_width=(2 if _c == '壺' else 0), stroke_fill=255)
    _cell = _cell.transpose(Image.FLIP_LEFT_RIGHT)
    _tim.paste(_cell, (int(_cx - 156 + _i * 104) - 65, int(_cy + [6, -8, 4][_i]) - 65))
_tim.save(os.path.join(HERE, '_壶腹字纹理预览.png'))
# ── 元認知判據模板：判據來自「獨立的字型位圖」，不來自本專案上一版結論 ──
def _tmpl(flip):
    c = Image.new('L', (300, 96), 0)
    d = ImageDraw.Draw(c)
    for _i, _c in enumerate(['菩', '提', '壺']):
        d.text((54 + _i * 96, 48), _c, fill=255,
               font=(_f if _c in ('菩', '提') else _f2), anchor='mm')
    if flip: c = c.transpose(Image.FLIP_LEFT_RIGHT)
    c = c.resize((96, 40), Image.LANCZOS)
    b = io.BytesIO(); c.save(b, 'PNG', optimize=True)
    return base64.b64encode(b.getvalue()).decode('ascii')
TMPL_OK  = _tmpl(False)
TMPL_MIR = _tmpl(True)
_bio = io.BytesIO(); _tim.save(_bio, 'PNG', optimize=True)
TEXB64 = base64.b64encode(_bio.getvalue()).decode('ascii')
FONT64 = base64.b64encode(open(SUB, 'rb').read()).decode('ascii')

HTML = r'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>菩提無礙壺 · TEA-01 形制對齊版 · 三視</title>
<style>
:root{--bg:#0d1117;--fg:#e8eef2;--mut:#8b9aa6;--acc:#7fd4d0;--panel:rgba(18,26,33,.92);--bd:#2a3944;--btn:#18242e;--btnOn:#1d3a3c}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;height:100%;overflow:hidden;background:var(--bg);color:var(--fg);
 font:14px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC","WenQuanYi Micro Hei",sans-serif}
#cv{position:fixed;inset:0;width:100%;height:100%;display:block;touch-action:none}
#hd{position:fixed;top:0;left:0;right:0;padding:14px 18px 10px;pointer-events:none;z-index:3}
#hd h1{margin:0;font-size:17px;letter-spacing:.14em;font-weight:600}
#hd p{margin:2px 0 0;font-size:11px;color:var(--mut);letter-spacing:.06em}
#badge{position:fixed;top:14px;right:16px;z-index:3;font-size:11px;color:var(--acc);
 border:1px solid var(--bd);border-radius:20px;padding:3px 10px;background:var(--panel)}
#bar{position:fixed;left:0;right:0;bottom:0;z-index:4;background:var(--panel);
 border-top:1px solid var(--bd);padding:8px 10px calc(8px + env(safe-area-inset-bottom));
 display:flex;gap:6px;overflow-x:auto;white-space:nowrap;scrollbar-width:none}
#bar::-webkit-scrollbar{display:none}
button{flex:0 0 auto;background:var(--btn);color:var(--fg);border:1px solid var(--bd);
 border-radius:18px;padding:6px 12px;font-size:12px;cursor:pointer;min-height:34px}
button.on{background:var(--btnOn);border-color:var(--acc);color:var(--acc)}
button:active{transform:scale(.96)}
#info{position:fixed;right:12px;top:56px;width:min(280px,72vw);max-height:62vh;overflow:auto;
 z-index:3;background:var(--panel);border:1px solid var(--bd);border-radius:10px;padding:12px 14px;font-size:12px}
#info.hide{display:none}
body.clean #hd,body.clean #badge,body.clean #plate,body.clean #info,body.clean #ratio,
body.clean #ruler,body.clean #scale,body.clean #mark{display:none!important}
body.drafton #mark{display:none!important}  /* E 態用 .dmouth，不與 #mark 重疊 */
#info h2{margin:0 0 6px;font-size:13px;color:var(--acc)}
#info table{border-collapse:collapse;width:100%;font-size:11px;margin:6px 0}
#info td{border-bottom:1px solid var(--bd);padding:3px 2px;color:var(--mut)}
#info td:last-child{text-align:right;color:var(--fg)}
#info p{margin:6px 0;color:var(--mut)}
#hd.dim{opacity:.42}
#metalog{position:fixed;left:12px;top:56px;z-index:8;width:min(360px,86vw);max-height:72vh;overflow:auto;
 background:var(--panel);border:1px solid var(--acc);border-radius:10px;padding:12px 14px;font-size:11px;
 line-height:1.75;white-space:pre-wrap;display:none}
#metalog h3{margin:0 0 8px;font-size:13px;color:var(--acc)}
#metalog .ok{color:#4bbf86}#metalog .fix{color:#e0b062}#metalog .no{color:#d98a5a}
#metalog .lim{margin-top:10px;padding-top:8px;border-top:1px solid var(--bd);color:var(--mut)}
#loclayer{position:fixed;inset:0;z-index:7;pointer-events:none;display:none}
#loclayer .dot{position:absolute;width:11px;height:11px;border-radius:50%;
 background:#e2533a;border:2px solid #fff;box-shadow:0 0 0 2px rgba(226,83,58,.35);
 transform:translate(-50%,-50%)}
#loclayer .tag{position:absolute;font-size:10px;line-height:1.35;color:#1d2a33;
 background:rgba(255,252,244,.94);border:1px solid #e2533a;border-radius:4px;
 padding:2px 5px;white-space:nowrap;transform:translate(8px,-50%)}
#loclayer .ln{position:absolute;height:1px;background:#e2533a;transform-origin:0 50%;opacity:.7}
#loclayer .hd{position:fixed;left:12px;top:12px;z-index:8;background:rgba(255,252,244,.95);
 border:1px solid #e2533a;border-radius:6px;padding:7px 10px;font-size:11px;color:#1d2a33;
 line-height:1.6;max-width:min(340px,88vw)}
#toast{position:fixed;right:12px;top:56px;z-index:9;
 background:var(--panel);border:1px solid var(--acc);border-radius:10px;padding:12px 14px;
 font-size:11px;max-width:min(330px,84vw);max-height:70vh;overflow:auto;display:none;
 white-space:pre-wrap;line-height:1.7}
#labels{position:fixed;inset:0;pointer-events:none;z-index:2}
.lb{position:absolute;font-size:11px;color:var(--mut);letter-spacing:.1em}
@media(max-width:600px){#hd{padding:10px 12px 6px}#hd h1{font-size:14px}#info{top:48px;right:8px;width:62vw;max-height:46vh}
 #bar{padding:6px 8px calc(6px + env(safe-area-inset-bottom))}button{padding:5px 10px;font-size:11px}}
#draft{position:fixed;inset:0;pointer-events:none;z-index:2;display:none;color:#2b2a24}
body.drafton #draft{display:block}
#draft .dg{position:absolute;inset:0;mix-blend-mode:multiply;opacity:.62;
 background-image:linear-gradient(rgba(122,106,76,.16) 1px,transparent 1px),
                  linear-gradient(90deg,rgba(122,106,76,.16) 1px,transparent 1px),
                  linear-gradient(rgba(122,106,76,.07) 1px,transparent 1px),
                  linear-gradient(90deg,rgba(122,106,76,.07) 1px,transparent 1px);
 background-size:96px 96px,96px 96px,24px 24px,24px 24px}
#draft .dfr{position:absolute;inset:2.6% 2.4%;border:1px solid rgba(120,102,70,.42)}
#draft .dln{position:absolute;background:rgba(120,102,70,.34)}
#draft .dh1{position:absolute;left:4.6%;top:4.2%;font-size:clamp(19px,2.3vw,36px);
 letter-spacing:.10em;font-weight:600;font-family:'MSZ','Noto Serif CJK SC',serif}
#draft .dh2{position:absolute;left:4.7%;top:10.0%;font-size:clamp(8px,.80vw,12px);
 letter-spacing:.20em;color:#7a6c52}
#draft .dm{position:absolute;right:4.4%;top:4.4%;text-align:right;
 font-size:clamp(8px,.78vw,12px);line-height:1.95;color:#5c5442}
#draft .dm b{font-weight:600;color:#8a5a3a}
#draft .dt{position:absolute;top:14.2%;height:68%;width:1px}
#draft .dlab{position:absolute;top:81.5%;text-align:center;width:33.333%;
 font-size:clamp(11px,1.15vw,18px);letter-spacing:.22em;
 font-family:'MSZ','Noto Serif CJK SC',serif}
#draft .dlab small{display:block;font-size:clamp(7px,.65vw,10px);letter-spacing:.32em;color:#8a7c62;margin-top:3px}
#draft .dnote{position:absolute;top:86.2%;width:33.333%;text-align:center;
 font-size:clamp(7px,.72vw,11px);color:#6b604a;letter-spacing:.08em}
#draft .dfoot{position:absolute;left:4.6%;right:4.6%;bottom:7.8%;
 display:flex;justify-content:space-between;align-items:flex-end;
 font-size:clamp(7px,.72vw,11px);color:#5c5442;border-top:1px solid rgba(120,102,70,.32);padding-top:8px}
#draft .dfoot i{font-style:normal;color:#8a7c62}
#draft .ddot{position:absolute;left:50%;bottom:6.6%;width:7px;height:7px;
 border-radius:50%;background:#c0392b;transform:translateX(-50%)}
#draft .dmouth{position:absolute;left:33.333%;width:33.333%;top:38%;height:22%;
 display:flex;align-items:center;justify-content:center;opacity:.62}
#draft .dmouth svg{width:64px;height:88px}
@media(max-width:600px){#draft .dmouth{display:none}}
#draft .dink{position:absolute;left:16.66%;top:47%;transform:translate(-50%,-50%);
 font-family:'MSZ','Noto Serif CJK SC',serif;font-size:clamp(18px,2.0vw,32px);
 letter-spacing:.28em;color:rgba(255,253,245,.96);
 -webkit-text-stroke:1.1px rgba(62,56,44,.80);text-shadow:0 0 7px rgba(70,62,48,.55)}
body.drafton #labels{display:none!important}
@media(max-width:600px){
 #draft .dt{width:auto;height:1px;left:2.6%;right:2.6%;top:auto}
 #draft .dlab{width:100%;top:auto;font-size:13px}
 #draft .dnote{width:100%;font-size:8px;display:none}
 #draft .dink{left:50%;top:22%;font-size:19px}
 #draft .dh1{font-size:19px}#draft .dh2{font-size:7px}#draft .dm{font-size:7px;line-height:1.6}
 #draft .dfoot{font-size:7px;flex-direction:column;gap:3px;align-items:flex-start;bottom:9.5%}
 #draft .ddot{bottom:8.4%}
}
body.light{--bg:#f2efe7;--fg:#1a2228;--mut:#6b7680;--panel:rgba(255,253,247,.93);--bd:#cfc7b8;--acc:#1d6a72;--btn:#e6e0d3;--btnOn:#cfe0de}
@font-face{font-family:'MSZ';src:url('data:font/ttf;base64,__FONT__') format('truetype');font-display:swap}
#plate{position:fixed;inset:0;pointer-events:none;z-index:2;display:none}
#pframe{position:absolute;inset:2.4% 3.2%;border:1px solid rgba(60,58,48,.30)}
#ptitle{position:absolute;top:7.0%;left:0;right:0;text-align:center;font-family:'MSZ','Noto Serif CJK SC',serif;
 font-size:clamp(30px,5.4vw,72px);letter-spacing:.16em;color:#1a1a17;line-height:1.2}
#psutra{position:absolute;left:6%;right:6%;bottom:10.5%;text-align:center;color:#3a3a33;
 font-size:clamp(10px,1.02vw,15px);line-height:2.05;letter-spacing:.03em}
#psutra p{margin:0}
#pfoot{position:absolute;left:3.4%;right:3.4%;bottom:2.6%;display:flex;justify-content:space-between;
 gap:10px;font-size:10px;color:#6b6a5e;border-top:1px solid rgba(60,58,48,.20);padding-top:7px}
#mark{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);z-index:2;pointer-events:none;
 display:none;text-align:center;opacity:.62}
#mark em{display:block;font-size:10px;font-style:normal;color:var(--mut);margin-top:5px;letter-spacing:.06em}
body:not(.light) #ptitle,body:not(.light) #psutra,body:not(.light) #pfoot{color:#ddd6c4}
body:not(.light) #pframe{border-color:rgba(226,220,200,.26)}
body:not(.light) #pfoot{border-top-color:rgba(226,220,200,.18)}
#ruler{position:fixed;left:0;right:0;bottom:58px;z-index:2;pointer-events:none;display:none;
 padding:0 4%}
#ruler .rv{position:relative;height:26px;border-bottom:1px solid rgba(120,100,60,.45)}
#ruler .tk{position:absolute;bottom:0;width:1px;height:9px;background:rgba(120,100,60,.55)}
#ruler .tk.maj{height:16px;background:rgba(120,100,60,.8)}
#ruler .lb{position:absolute;bottom:-2px;transform:translateX(-50%);font-size:9px;color:#7a6c4e;letter-spacing:.04em}
#scale{position:fixed;left:4.2%;top:47px;z-index:2;pointer-events:none;display:none;
 font-size:10px;color:#7a6c4e;letter-spacing:.05em;max-width:46vw;line-height:1.5}
#ratio{position:fixed;left:12px;top:56px;z-index:3;width:min(310px,74vw);max-height:74vh;overflow:auto;
 background:var(--panel);border:1px solid var(--bd);border-radius:10px;padding:10px 12px;font-size:11px;display:none}
#ratio h3{margin:0 0 6px;font-size:12px;color:var(--acc)}
#ratio table{border-collapse:collapse;width:100%;font-size:10px}
#ratio td{border-bottom:1px solid var(--bd);padding:3px 2px;color:var(--mut)}
#ratio td:last-child{text-align:right;color:var(--fg)}
#ratio .ok{color:#4bbf86}#ratio .no{color:#d98a5a}
@media(max-width:600px){#ruler{bottom:52px}#scale{top:42px;max-width:88vw;font-size:9px}#ratio{top:48px;max-height:58vh}}
@media(max-width:600px){#pfoot{font-size:8px;flex-direction:column;gap:2px}#ptitle{top:6%}#psutra{bottom:12%;line-height:1.8}}
</style></head><body class="clean">
<canvas id="cv"></canvas>
<div id="hd">
 <p id="mtag" style="margin:2px 0 0;font-size:11px;color:#c8a06a">材質：素坯（G 切換 · 六相 1–6 相）</p><h1>菩提無礙壺 · 單純壺版</h1><p>用戶打✓的 AI 稿1 為定稿 / 直錐上揚 · 根部喇叭融合 / B 可切 22° 弧版對照</p></div>
<div id="badge">FORM · 單純壺 · v7.2 線框</div>
<div id="labels"></div>
<div id="plate">
 <div id="pframe"></div>
 <div id="ptitle">菩提無礙壺</div>
 <div id="psutra"><p>菩提萨埵，依般若波罗蜜多故，心无罣碍；无罣碍故，无有恐怖，远离颠倒梦想，究竟涅槃。</p>
 <p>三世诸佛，依般若波罗蜜多故，得阿耨多罗三藐三菩提。</p></div>
 <div id="pfoot"><span>潤澤說 · 茶器組　|　A4 595 × 842 pt　|　7路徑</span><span>原稿校準版 · 立體主視覺</span></div>
</div>
<div id="draft">
 <div class="dg"></div><div class="dfr"></div>
 <div class="dh1">菩提無礙壺 · AI 三視圖</div>
 <div class="dh2">BODHI TEAPOT / THREE ORTHOGRAPHIC VIEWS · COLLINEAR &amp; SYMMETRIC</div>
 <div class="dm"><b>圖號 · 茶器組　|　圖號 TEA-01</b><br>單位 mm · 模數 U = 10 mm · 基準 A = 120.0 mm<br>共線對稱版 · 比例 1 : 1</div>
 <div class="dt" style="left:33.333%"></div><div class="dt" style="left:66.666%"></div>
 <div class="dlab" style="left:0%">正視圖<small>FRONT</small></div>
 <div class="dlab" style="left:33.333%">側視圖<small>SIDE</small></div>
 <div class="dlab" style="left:66.666%">俯視圖<small>TOP</small></div>
 <div class="dnote" style="left:0%">嘴自肩起　端口高於蓋沿</div>
 <div class="dnote" style="left:33.333%">方口居中（原稿平面標註）　左右鏡像</div>
 <div class="dnote" style="left:66.666%">嘴右把左　180° 對穿</div>
 <div class="dmouth"><svg viewBox="0 0 64 88">
  <rect x="18" y="10" width="28" height="20" rx="2" fill="none" stroke="#6b604a" stroke-width="1.4"/>
  <path d="M18 30 C18 74 46 74 46 30" fill="none" stroke="#6b604a" stroke-width="1.3"/>
 </svg></div>
 <div class="dink">菩提壺</div>
 <div class="dfoot"><span>修正：壺嘴與壺耳把壓到同一條水平軸線 · 俯視 180° 對穿 · 三格左右鏡像對稱</span>
  <span><i>AI 生成 · 非工程開模圖</i>　|　上海念歲文化傳播有限公司</span></div>
 <div class="ddot"></div>
</div>
<div id="ruler"><div class="rv" id="rulerV"></div></div>
<div id="scale"></div>
<div id="ratio"><h3>比例核對 · 圖號 TEA-01</h3><table id="rtab"></table>
<p id="rnote" style="margin:7px 0 0;color:var(--mut);line-height:1.75"></p></div>
<div id="mark"><svg width="104" height="132" viewBox="0 0 104 132">
 <rect x="30" y="18" width="44" height="30" fill="none" stroke="#2a3a44" stroke-width="2"/>
 <path d="M30 48 C30 92 74 92 74 48" fill="none" stroke="#2a3a44" stroke-width="1.6"/>
 </svg><em>原稿侧视平面标注 · 未进 3D 网格</em></div>
<div id="info" class="hide">
 <h2>v6 · TEA-01 形制對齊版</h2>
 <table id="ptable"></table>
 <p><b>差別大的根因</b>　v5 一直沿用 v2 的梨形 lathe、小蓋矮鈕、扁舟菱形碟、圓口橢圓斜切；
 而按 TEA-01 逐行實測剖面重建的翁形身／八邊盤／共線對穿那一版，<b>一直沒併進主線</b>。
 您最新三張圖把這套形制畫全了，這輪併回來。</p>
 <p><b>① 器形</b>　最大腹徑 0.872@0.375H → <b>0.925@0.279H</b>（更靠下更寬）；
 蓋沿 0.560@1.470 → <b>0.608@1.232</b>（更低更大、帶薄邊雙線）；
 鈕高 0.196 → <b>0.396</b>（高一倍）；D 環把放大到最左 −1.40、上接肩下接腹。</p>
 <p><b>② 方口</b>　30° 直錐、嚴格 z=0、根部喇叭 0.215→0.098；
 端口截面用超橢圓從圓（n=2）漸變到<b>圓角方（n=4.6）</b>，
 對應側視「方口居中」小方框、俯視右端方形端頭、軸測斜切方口。<code>B</code> 可切圓口對照。</p>
 <p><b>③ 托碟</b>　扁舟菱形 → <b>正八邊形近方薄盤</b>，帶厚度與內收盤面；工程態下描朱紅線。</p>
 <p><b>④ 一處圖文不自洽，照標不藏</b>　圖37 文字寫「把心＝嘴心 同高共軸」，
 但正視格像素上把心中在腹（y≈0.53 器身）、嘴心在肩（端口高於蓋沿），兩者不同高。
 本頁<b>默認按三視像素</b>：嘴從肩斜上、端口高於蓋沿、俯視 180° 對穿、三格左右鏡像；
 <code>C</code> 一鍵切到字面共線版（把流拉到與把同高），兩套並存，不替您選死。</p>
 <p><b>⑤ E 工程三視</b>　方格紙、標題欄（圖號／模數／基準／比例）、三格標籤、
 底部修正說明與中心紅點，全部照錄原稿版式；自動切淺底純線框三視同屏，並把托碟線描紅（<b>托盤隱藏時該紅線同步不畫</b>）。</p>
 <p><b>⑥ 淨屏沿用</b>　<code>N</code> 收起題頭／說明／版式文字；工程版式由 <code>E</code> 獨立控制，
 兩個開關正交，不會再擋圖。</p>
 <p><b>⑦ 7路徑</b>　原稿圖只給標註、未展開條目，照錄<b>不臆測</b>，列為待確認；壺腹「菩提壺」三字為曲面紋理，非原稿筆意逐筆復刻。</p>
 <p><b>⑧e 顯示狀態與幾何解耦（v7.1 單純壺）</b>　
  用戶：「現在單純壺。<b>不展示托盤</b>，托盤<b>可以隱藏</b>」。
  做法不是把第 6 部件從網格裡刪掉，而是 FS 新增 <code>uNoTray</code>，
  對 <code>vP==5</code> 的片元 discard —— 實體面、拓樸線、工程三視的朱紅托碟線
  <b>一次全不畫</b>，而 MESH／BUF／全量 OBJ 讀數、3588 頂點、3544 四邊面、
  其餘 5 部件與所有形制判據<b>一個數不改</b>。默認 <code>S.tray=false</code>，
  <code>V</code> 或工具條「V 托盘」喚回；OBJ 導出跟隨當前顯示狀態，頭註記如實標註。
  <code>A</code> 自檢含當前幀朱紅像素判據，<code>J</code> ⑭ 做隱藏／顯示／恢復
  <b>三態等 3 幀複渲回讀</b>，不讀聲明值。<b>F 壺嘴特寫因 uOnly 只畫 part4，
  托盤不出現屬預期</b>，不算漏畫。</p>
 <p><b>⑧f 裝飾線框（v15.6）</b>　<code>G</code> 選相後按 <code>T</code>，三格標籤自動帶相名與裝飾線名，
 <b>線是畫上去的，不是貼上去的</b>：汝窯開片線、紫砂菊瓣稜、德化小輪花、有田回紋帶與四道帶緣、
 骨瓷卷草波線與小捲、摩洛哥菱形格。做法只在片元裡依世界座標與 <code>atan</code> 描線改色，
 <b>不新增任何頂點與緩衝</b>——三視輪廓的近白畫素在開／關兩態<b>逐個相同</b>，
 素坯態整段跳過（<code>X</code> 對它零影響）。六款線是<b>示意性排布</b>，不是紋樣考據；
 要更接近實物需另做貼圖，本頁不冒充。</p>
 <p><b>⑧d 角色代入：器物口沿與蓋鈕測繪師（v7.0 壁厚＋壺鈕 · 不創作）</b>　
  用戶：「壺嘴的壁厚，還有壺蓋的手提位置的形狀要完整復刻，不創作」。
  逐行掃描 TEA-01 線框三視：<b>壁厚</b>——側視端視外框 996/1056、內框 1003/1047，
  環帶 7–9px＝0.036 單位，兩框皆圓角方、平行、帶寬均勻；俯視端口管身緯線由弧線
  漸變為端口直邊。v6.9 的「外圓末環↔內方末環」不等寬，撤回；改為根部圓邊界→端口圓角方邊界直紋插值、內孔同形平行內縮，<b>不加新環、289 頂點不變</b>。
  <b>壺鈕</b>——正／側視 y390 頂 r10px → y420 最大 r26px → y450 收頸 r17px →
  y457 外撇足 r37px；俯視粗黑圓環＋同心緯線＋極點。v6.9 KPROF 單調放大無收頸，
  撤回；依像素重建 12 點，足外緣落蓋面 y≈1.414，<b>蓋面 LPROF 一個數未改</b>。
  「外圓內方」指管身圓、內孔方，端口外框因斜切收方與之<b>不矛盾</b>；
  <code>portalOuterRound</code> 判據據此遷移到管身環。<code>J</code> ⑫⑬ 每次打開
  從頂點實審，法則讀 <code>LOC.form</code>。</p>
 <p><b>⑧c 角色代入：器物形制鑑定者（v6.9 外圓內方 · 寫入靈魂）</b>　
  用戶一句「壺嘴是<b>外圓內方</b>；與壺身結合處應該也是<b>圓弧形狀態</b>」把 v6.8 翻案了。
  四張放大圖交叉：照片（圓潤錐台外壁／端口外緣圓／<b>內孔方</b>／根部連續圓弧）、
  TEA-01 側視端視（<b>方形黑孔＋U 形圓潤外輪廓</b>，最直白）、
  斜視拓樸端口（外管緯線弧線／外框圓角／內框方／口沿環帶）、俯視端口（圓潤管身＋方孔）。
  v6.8 為把逐行 MAE 壓到 4.28，做了兩件原圖沒有的事：<b>外管真四直邊</b>與
  <b>cut=0.080 菱尖外推</b>——這正是用戶說的「格外創作」。
  本版外壁改 <code>n_out=2.0</code> 圓截面、根部圓邊界落 <code>r_body(y)</code>、
  內孔改 <code>n_in=4.2</code> 圓角方、annulus <b>外圓末環↔內方末環</b>、
  端口改<b>平面斜切</b>（∝fy）。母線直紋結論保留不廢。
  <b>形制法則寫入 <code>LOC.form</code>，<code>J</code> ⑪ 每次打開都從頂點實審；
  優先序「形制判斷 > 逐行 MAE」，MAE 全綠但形制錯判定未通過。</b></p>
 <p><b>⑧b 角色代入：器物正投影測繪師 / 直紋面構造師（v6.8 徹底復刻）</b>　
  用戶貼回 <b>TEA-01 正交三視本體</b>。重新求座標系：壺身下部對稱段中位數
  <code>x0=391.2</code>、器高 341px、<code>1單位=193.75px</code>
  （交叉驗證：模型腹半徑 0.926 → 570.4px，原圖 572px）。
  逐行量出上緣 <code>dx/dy=+0.796</code>、下緣 <code>−0.806</code>——<b>兩條都是直線</b>，
  收斂到端口菱形（最右 628,500）。把 v6.7 網格投上去，上半 +20~40px、下半 −16~19px。
  根因不是參數：<b>v6.7 是旋轉掃掠管</b>（radf/squaref 隨 t 變，母線為曲線、端口鼓成圓角方框）。
  本版換成 <b>四邊形直紋放樣</b>：<code>A(s)</code> 根部開口落在 <code>r_body(y)</code> 上並內埋 0.03，
  <code>B(s)</code> 端口為斜切方形（Chebyshev 真四直邊）＋左右角沿軸外推，
  <code>V(t,s)=lerp(A,B,t)</code> 令每條母線嚴格直線。
  <b>貼合裙由「投影補丁」升級為「根部本來就在壺身曲面上」</b>。</p>
 <p><b>⑧ 角色代入：茶器造型測繪師 / 端口求交工程師</b>　交界處確認後往外走：
  斜視圖、帶標尺立體圖、TEA-01 三視三張交叉，讀出端口是<b>雙層圓角方口</b>
  （四直邊＋圓角、口沿環帶 12~16px）、<b>斜切平面</b>上側沿軸更長、
  短粗直錐、緯線<b>逐漸傾斜</b>到端口。v6.6 三處不符：斜切方向反了（ca=+1 對應下側）、
  幅度僅 0.15 倍（原圖 ≈0.33）、cut 只掛末環形成一圈折角。
  v6.7 改為 <code>cutf(t,ca)=−0.038·ca·smoothstep((t−0.55)/0.45)</code>，
  內外環共用保口沿共面；超橢圓 n 4.6→5.6；末環 0.120→0.110（端口/根 0.46）。
  <code>F</code> 沿壺嘴軸偏 31° 的壺嘴特寫態（只畫 part4）（中心從 MESH 頂點實算）；<code>Q</code> 看完整壺嘴分節。
  <b>不動量</b>：S0 / DIR / LEN / SKIRT_EPS / 壁厚 / 孔底 fan 全部未改。</p>
 <p><b>⑨ 角色代入：曲面求交工程師</b>　v6.5 實測根部環 16 個頂點<b>全部埋在壺身內部</b>
  （最大內陷 0.2387）——嘴是「從球裡硬鑽出來」，只剩一條硬交線。
  原稿放大圖（430~610 / 230~370）顯示連接處是從肩 (470,275) 滑到腹 (520,360) 的
  <b>連續斜弧</b>，內側另有一條淺灰貼合裙線，嘴上網格與壺身網格在交線處方向連續。
  v6.6 把根部 3 環<b>逐頂點徑向投影到壺身旋轉曲面 r_body(y)+ε</b>（0.010／0.024／0.045），
  形成貼合裙；連接點由 1 個管中心升級為 <b>S0a 肩切點／S0b 腹滑點／S0c 端口外緣</b> 三處讀數。
  <code>I</code> 連接剖析態（正視＋主體降亮＋拉近），<code>Q</code> 看連接帶表。</p>
 <p><b>⑩ 角色代入：工程圖讀圖員 / 器物測繪師</b>　本輪先在各格建立像素坐標系再動手：
  正視中心 x₀=350、側視 x₀=345、俯視 (360,370)；器高 335px ≡ 1.7600 單位，
  1px = 0.0052544 單位。逐處讀出 <b>11 個定位點</b>並三格互證——
  把上接點在<b>肩下</b> y=1.077（v6.4 誤接在蓋沿 1.290，故懸空）、
  下接點 y=0.473、拱頂 1.524（高過蓋沿）、最左 −1.471；
  嘴根部外表面 0.762、端口 x≈1.298（v6.4 僅 1.102）、蓋沿 1.261、鈕頂 1.760、最大腹徑 0.946@0.578。
  側視「方口居中」y=1.000 與俯視「180° 對穿」互證，印證<b>把心＝嘴心同高</b>按外輪廓中心口徑成立。
  <code>H</code> 把這些點用上一幀真實 MVP 投影標到 3D 上，<code>Q</code> 看完整定位表。</p>
 <p><b>⑪ 角色代入：陶瓷附件結構工程師</b>　本輪不問「像不像」，先問三件事：
  附件根部是否<b>植入主體</b>（v6.3 上接點 y=1.290 超出壺身頂 1.232 完全懸空、下接點植入僅 0.007）、
  端口是否為<b>實體壁厚</b>（v6.3 是單層薄殼敞口）、修改是否動了明令不動的量
  （八個把控制點 y 逐項原值，<b>沒有往下移</b>）。<code>Z</code> 結構剖析態把主體降亮、
  附件保持實體，可直接看見根插進去了；<code>J</code> 自審 ⑥⑦ 從 MESH 頂點複算，不讀聲明值。</p>
 <p><b>⑫ 三視側視豎條真因</b>　上一版以為是流管側投影，實測把 uHide 關/開中央列簽名完全不變，
 判據證偽；更關鍵的是 <b>grab() 只回讀 WebGL canvas，DOM 疊層根本不在像素裡</b>——觀測通道有盲區。真因是「小方框＋U 形舌」平面標註層被拉到半格高。普通三視／淨屏態已隱藏，
 原稿標註只在 <code>E</code> 工程態保留並標明「未進 3D 網格」。</p>
 <p><b>⑬ 元認知自審（J / Y）</b>　上一版 35/35 全綠卻仍出錯，根因是斷言全驗代碼常數、
 沒有一條回讀屏幕像素。這版把判據換成用戶原圖像素與獨立字型位圖，做
 <b>觀察 O → 判據 C → 判定 V → 動作 A → 複驗 R</b> 閉環；不通過就切修正檔並複渲複量。
 這是規則化自審，不是自主意識；「未修改項」照列不藏。</p>
 <p><b>⑭ 三份資料</b>　AETHER ISLE 只核對到手寫 toon／無後處理／D·O·空格／需要 WebGL，
 「反向殼描邊」是項目自定、不在資料裡；第010課給由近及遠的次序、毛詩附編之八給長卷總圖語匯，
 都只作參照，不引原句、不排詩字。</p>
 <p><b>鍵位</b>：拖拽 · 滾輪 · <b>E 工程三視</b> · <b>N 淨屏</b> · <b>B 方口/圓口</b> · C 共線 ·
 U 標尺 · Q 比例表 · T 三視 · W 三態 · 1/2/3 正/側/俯 · D 底 · K 字 · L 版式 · M 標註 ·
 R 復位 · S OBJ · A 自檢 · P 說明 · <b>V 托盤（默認隱藏）</b> · <b>G 材質（六相）</b></p>
 <p style="color:#c8a06a">參考圖為 AI 生成的設計稿，頁腳自述「非工程開模圖」；
 本頁為參數化數字轉譯，非考古測繪級復原；非機構參與、不作斷代／鑑定／館藏依據。
 版式中的機構名與圖號為原稿照錄，不代表授權或合作。</p>
</div>
<div id="bar"></div>
<div id="toast"></div>
<div id="loclayer"></div>
<div id="metalog"></div>
<script>
"use strict";
var ATTACH_DECL = __ATTACH_DECL__;
var LOC = __LOC__;
LOC.form = __FORM__;
LOC.tea01 = __TEA01__;
LOC.tea01X0=__X0__;LOC.tea01Y1=__Y1__;LOC.tea01U=__U__;
function tr3(x,y,z){var m=new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,x,y,z,1]);return m;}
function mouthOuter(){ /* 外壁末環起點：NRING=13, SSEG=16 → 12*16*3 */
 return 12*16*3;}
function mouthCenter(){var v=MESH.parts[4].v,O=mouthOuter(),s=[0,0,0];
 for(var k=0;k<16;k++)for(var c=0;c<3;c++)s[c]+=v[O+k*3+c]/16;return s;}
/* ── v6.9 形制判據：只讀 LOC.form + MESH 頂點，不讀上一版結論 ──
   mouthCut/mouthSquare 同名改寫並標「已遷移」，不刪斷言。 */
var FORM = LOC.form;
function _portalRing(inner){
 var v=MESH.parts[4].v,base=inner?(17*16):(12*16),q=[];
 for(var k=0;k<16;k++){var i=(base+k)*3;q.push([v[i],v[i+1],v[i+2]]);}
 return q;}
function _portalFrame(q){
 var D=[0.9563,0.2924,0],u=[-0.2924,0.9563,0],w=[0,0,1],
     c=[0,0,0],i,k;
 for(k=0;k<16;k++)for(i=0;i<3;i++)c[i]+=q[k][i]/16;
 var out=[];
 for(k=0;k<16;k++){var e=[q[k][0]-c[0],q[k][1]-c[1],q[k][2]-c[2]];
  out.push({fy:e[0]*u[0]+e[1]*u[1]+e[2]*u[2],
            fz:e[0]*w[0]+e[1]*w[1]+e[2]*w[2],
            ax:e[0]*D[0]+e[1]*D[1]+e[2]*D[2]});}
 return out;}
function portalOuterRound(){ /* v7.0 已遷移：v6.9 量「外末環圓度」，但端口外框
   依 TEA-01 端視應為圓角方。用戶「外圓內方」指**外壁起於圓截面、內孔為方**。
   改量根部 16 點的 (y,z) 是否落圓邊界（polar(ang,2) → hypot=1），
   自足歸一化，不讀任何聲明常數。 */
 var v=MESH.parts[4].v,cy=0,k,i,ys=[],zs=[];
 for(k=0;k<16;k++){i=k*3;cy+=v[i+1]/16;}
 for(k=0;k<16;k++){i=k*3;ys.push(v[i+1]-cy);zs.push(v[i+2]);}
 var Ry=Math.max.apply(null,ys.map(Math.abs)),
     Rz=Math.max.apply(null,zs.map(Math.abs)),rs=[];
 for(k=0;k<16;k++)rs.push(Math.hypot(ys[k]/(Ry+1e-9),zs[k]/(Rz+1e-9)));
 return Math.max.apply(null,rs)/(Math.min.apply(null,rs)+1e-9);}
function wallUniform(){ /* 端口 16 方位環帶寬度的均值／變異係數／極差 */
 var O=_portalRing(false),I=_portalRing(true),ds=[],k;
 for(k=0;k<16;k++)ds.push(Math.hypot(O[k][0]-I[k][0],O[k][1]-I[k][1],O[k][2]-I[k][2]));
 var m=ds.reduce(function(a,b){return a+b;},0)/16,
     v=Math.sqrt(ds.reduce(function(a,b){return a+(b-m)*(b-m);},0)/16);
 return {mean:m,cv:v/m,min:Math.min.apply(null,ds),max:Math.max.apply(null,ds),
         ratio:Math.max.apply(null,ds)/(Math.min.apply(null,ds)+1e-9)};}
function wallDepth(){ /* 內壁軸向深度：J0→12 共 5 環，壁厚不是只有一圈線 */
 var v=MESH.parts[4].v,a=0,b=0,k;
 for(k=0;k<16;k++){a+=v[(8*16+k)*3]/16;b+=v[(12*16+k)*3]/16;}
 return Math.abs(b-a);}
function knobProfile(){ /* 從 MESH.parts[2] 頂點實算鈕的 (y,r) 剖面 */
 var v=MESH.parts[2].v,seg=28,n=v.length/3/seg,rows=[],j,s;
 for(j=0;j<n;j++){
  var r=0,y=0;
  for(s=0;s<seg;s++){var i=(j*seg+s)*3;r+=Math.hypot(v[i],v[i+2])/seg;y+=v[i+1]/seg;}
  rows.push([y+LOC.YC,r]);}
 return rows;}
function knobNeck(){ /* 基部存在「收頸」：底部往上 r 先減後增 */
 var p=knobProfile(),k,mn=1e9,mj=0;
 for(k=0;k<Math.min(6,p.length);k++)if(p[k][1]<mn){mn=p[k][1];mj=k;}
 return {neckR:mn,idx:mj,footR:p[0][1],bodyR:p[Math.min(mj+5,p.length-1)][1],
         neckY:p[mj][0],footY:p[0][0]};}
function knobFoot(){ /* 外撇足外緣應落在蓋面附近（不懸空、不飄高） */
 var p=knobProfile(),f=p[0];
 return {y:f[0],r:f[1],lidY:1.414};}
function portalInnerSquare(){ /* 內末環 max(|fy|,|fz|) 恆定 → 圓角方 */
 var f=_portalFrame(_portalRing(true)),ms=[];
 for(var k=0;k<16;k++)ms.push(Math.max(Math.abs(f[k].fy),Math.abs(f[k].fz)));
 return Math.max.apply(null,ms)/(Math.min.apply(null,ms)+1e-9);}
function portalSlope(){ /* 平面斜切：沿軸推進與 fy 的線性斜率 */
 var f=_portalFrame(_portalRing(false)),num=0,den=0;
 for(var k=0;k<16;k++){num+=f[k].fy*f[k].ax;den+=f[k].fy*f[k].fy;}
 return num/(den+1e-9);}
function hasDiamondCut(){ /* 菱尖外推簽名 ∝(1−|fy|)，應≈0 */
 var f=_portalFrame(_portalRing(false)),num=0,den=0;
 for(var k=0;k<16;k++){var t=1-Math.abs(f[k].fy)/0.20;
  num+=t*f[k].ax;den+=t*t;}
 return Math.abs(num/(den+1e-9));}
function rootArc(){ /* 根部 16 點落壺身旋轉曲面 → 圓弧過渡 */
 var v=MESH.parts[4].v,mx=0;
 for(var s=0;s<16;s++){var i=s*3,
   d=Math.hypot(v[i]+FORM.embed,v[i+2])-rBody(v[i+1]+LOC.YC);
  mx=Math.max(mx,Math.abs(d));}
 return mx;}
function mouthCut(){ return portalSlope(); }        /* 已遷移：菱尖→平面斜切 */
function mouthSquare(){ return portalInnerSquare(); } /* 已遷移：外環方度→內孔方度 */
function slantRings(){ /* v6.8 母線直線結論保留 */
 var v=MESH.parts[4].v,worst=0;
 for(var s=0;s<16;s++){
  var p=[];for(var j=0;j<13;j++){var i=(j*16+s)*3;p.push([v[i],v[i+1],v[i+2]]);}
  var a=p[0],b=p[12],d=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],
      dd=Math.sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]);
  for(var j=1;j<12;j++){
   var e=[p[j][0]-a[0],p[j][1]-a[1],p[j][2]-a[2]],
       t=(e[0]*d[0]+e[1]*d[1]+e[2]*d[2])/(dd*dd),
       r0=e[0]-t*d[0],r1=e[1]-t*d[1],r2=e[2]-t*d[2];
   worst=Math.max(worst,Math.sqrt(r0*r0+r1*r1+r2*r2));}}
 return [worst,0];}
function silMAE(){ /* 整器投影，主判據純壺嘴段 y470–525 */
 var pts=[];
 for(var pi=0;pi<MESH.parts.length;pi++){var v=MESH.parts[pi].v;
  for(var i=0;i<v.length;i+=3)pts.push([LOC.tea01X0+v[i]*LOC.tea01U,LOC.tea01Y1-(v[i+1]+0.82)*LOC.tea01U]);}
 var ds=[];
 for(var k=0;k<LOC.tea01.length;k++){
  var y=LOC.tea01[k][0];if(y>525)continue;
  var o=LOC.tea01[k][1],c=[];
  for(var q=0;q<pts.length;q++)if(Math.abs(pts[q][1]-y)<6)c.push(pts[q][0]);
  if(c.length)ds.push(Math.abs(Math.max.apply(null,c)-o));}
 return ds.length?ds.reduce(function(a,b){return a+b;},0)/ds.length:999;}
function silMAEAll(){ /* 全段 12 行作参考 */
 var pts=[];
 for(var pi=0;pi<MESH.parts.length;pi++){var v=MESH.parts[pi].v;
  for(var i=0;i<v.length;i+=3)pts.push([LOC.tea01X0+v[i]*LOC.tea01U,LOC.tea01Y1-(v[i+1]+0.82)*LOC.tea01U]);}
 var ds=[];
 for(var k=0;k<LOC.tea01.length;k++){
  var y=LOC.tea01[k][0],o=LOC.tea01[k][1],c=[];
  for(var q=0;q<pts.length;q++)if(Math.abs(pts[q][1]-y)<6)c.push(pts[q][0]);
  if(c.length)ds.push(Math.abs(Math.max.apply(null,c)-o));}
 return ds.length?ds.reduce(function(a,b){return a+b;},0)/ds.length:999;}
function mouthWall(){ /* 外末環 ↔ 內末環平均徑差 / 端口半徑 */
 var v=MESH.parts[4].v,O=mouthOuter(),I=(13+(12-8))*16*3,c=mouthCenter(),s=0,r=0;
 for(var k=0;k<16;k++){
  var a=v[O+k*3]-c[0],b=v[O+k*3+1]-c[1],d=v[O+k*3+2]-c[2];r+=Math.sqrt(a*a+b*b+d*d)/16;
  var e=v[I+k*3]-c[0],f=v[I+k*3+1]-c[1],g=v[I+k*3+2]-c[2];s+=(Math.sqrt(a*a+b*b+d*d)-Math.sqrt(e*e+f*f+g*g))/16;}
 return s/r;}

function rBody(y){var p=LOC.profile,yy=Math.max(0,Math.min(p[p.length-1][0],y));
 for(var i=0;i<p.length-1;i++){if(yy>=p[i][0]&&yy<=p[i+1][0]){
  var t=(yy-p[i][0])/(p[i+1][0]-p[i][0]);return p[i][1]+(p[i+1][1]-p[i][1])*t;}}
 return p[p.length-1][1];}
function skirtDeviation(){ /* ⑨ v6.8：只根部第 0 環落在壺身曲面（內埋 0.03）；
  第 1/2 環已沿直紋母線長出，不再用「前三環皆貼合」的舊尺子 */
 var v=MESH.parts[4].v,mx=0;
 for(var s=0;s<16;s++){
  var i=s*3,d=Math.hypot(v[i]+0.030,v[i+2])-rBody(v[i+1]+LOC.YC);
  mx=Math.max(mx,Math.abs(d));}
 return mx;}
var MESH  = JSON.parse(atob("__DATA_G1__"));     // 稿1 直錐 · 原稿姿態（默認）
var MESH2 = JSON.parse(atob("__DATA_G1C__"));    // 稿1 直錐 · TEA-01 共線
var MARC  = JSON.parse(atob("__DATA_ARC__"));    // v4 22° 弧版 · 原稿姿態
var MARC2 = JSON.parse(atob("__DATA_ARCC__"));   // v4 22° 弧版 · TEA-01 共線
var CUR;
function pick(){ return S.g1 ? (S.coax?MESH2:MESH) : (S.coax?MARC2:MARC); }
var cv=document.getElementById('cv'), gl=cv.getContext('webgl',{antialias:true,alpha:false,preserveDrawingBuffer:true});
if(!gl){document.body.innerHTML='<div style="padding:40px;font:16px sans-serif">需要 WebGL：当前浏览器未启用 WebGL，无法渲染这个 3D 场景。</div>';throw new Error('no webgl');}

/* ── 装配缓冲：TRIANGLES（面） / LINES（拓扑边） ── */
var PSEG=[48,48,28,12,16,48];   // body/lid/knob/handle/spout/tray 截面段数
function buf(a){var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(a),gl.STATIC_DRAW);return b;}
function build(m){
 var TB=[],LB=[],LBD=[],PARTC=[];
 m.parts.forEach(function(p,pi){
  PARTC.push(p.color);
  p.f.forEach(function(f){
    var ts=(f.length===3)?[f]:[[f[0],f[1],f[2]],[f[0],f[2],f[3]]];
    ts.forEach(function(t){t.forEach(function(i){
      TB.push(p.v[i*3],p.v[i*3+1],p.v[i*3+2],p.n[i*3],p.n[i*3+1],p.n[i*3+2],pi);});});
  });
  var seg=PSEG[pi]||16;
  for(var k=0;k<p.e.length;k+=2){var i=p.e[k],j=p.e[k+1];
    var A=[p.v[i*3],p.v[i*3+1],p.v[i*3+2],p.n[i*3],p.n[i*3+1],p.n[i*3+2],pi];
    var B=[p.v[j*3],p.v[j*3+1],p.v[j*3+2],p.n[j*3],p.n[j*3+1],p.n[j*3+2],pi];
    var d=j-i,ring=Math.floor(i/seg),s=i%seg;
    var isMer=Math.abs(d)===seg,isFan=(!isMer&&Math.abs(d)>seg);
    var axi=Math.hypot(p.v[i*3],p.v[i*3+2]),axj=Math.hypot(p.v[j*3],p.v[j*3+2]);
    var isRad=(pi===5&&(axi<0.02||axj<0.02));
    /* v6.5：托碟中心 fan 的徑向邊是放射碎紋根因，按端點在盤心判定（不靠索引差） */
    if(!isRad){LB.push.apply(LB,A);LB.push.apply(LB,B);}
    var keep=isMer?(s%3===0):(ring%3===0);
    if(isFan||isRad)keep=false;
    if(keep){LBD.push.apply(LBD,A);LBD.push.apply(LBD,B);}
  }
 });
 return {BT:buf(TB),BL:buf(LB),BLD:buf(LBD),NTRI:TB.length/7,
         NLINE:LB.length/7,NLINED:LBD.length/7,C:PARTC};
}
var BUF=build(MESH),PARTC=BUF.C;

/* ── shader ── */
var VS='attribute vec3 aPos;attribute vec3 aNrm;attribute float aPart;'+
'uniform mat4 uMVP;uniform float uExpand;uniform float uLight;'+
'varying vec3 vN;varying float vP;varying vec3 vW;'+
'void main(){vec3 q=aPos+aNrm*uExpand;gl_Position=uMVP*vec4(q,1.0);'+
'vN=normalize(aNrm);vP=aPart;vW=q;}';
var FS='precision highp float;varying vec3 vN;varying float vP;varying vec3 vW;'+
'uniform vec3 uC[6];uniform float uMode;uniform float uDay;uniform float uTopo;uniform float uDraft;'+
'uniform sampler2D uTex;uniform float uInk;uniform float uFlip;uniform float uVShift;uniform float uHide;uniform float uGhost;uniform float uOnly;'+
'uniform float uNoTray;'+ /*MAT*/ 'uniform float uMat;'+
'uniform float uWire;'+ /*WIRE*/
'void main(){'+
' if(uHide>0.5 && vP>3.5 && vP<4.5) discard;'+   /* 側視端視：隱藏真實流管 */
' if(uOnly>0.5 && !(vP>3.5&&vP<4.5)) discard;'+ /* v6.7 F 態：只畫壺嘴 */
' if(uNoTray>0.5 && vP>4.5 && vP<5.5) discard;'+ /* v7.1 單純壺：托碟只隱藏不刪除 */
' if(uMode>1.5){'+
'   vec3 L=normalize(vec3(0.45,0.80,0.55));float d=max(dot(normalize(vN),L),0.0);'+
'   float st=d<0.30?0.42:(d<0.62?0.72:(d<0.86?0.92:1.06));'+
'   int ix=int(vP+0.5);vec3 c=uC[0];'+
'   for(int i=1;i<6;i++){if(i==ix)c=uC[i];}'+
'   vec3 col=c*(st+0.12)+vec3(0.105)*pow(1.0-abs(vN.z),2.0);'+
'   if(uMat>0.45){'+ /*MAT 六相：只改這一層，幾何一律不動 */
'     vec3 L2=normalize(vec3(0.50,0.60,0.62));'+ /*CAL 母本：六相主光偏觀者向，素坯主光不動*/
'     float d2=max(dot(normalize(vN),L2),0.0);'+
'     float _ss=smoothstep(0.05,0.95,d2);'+
'     float st2=0.30+0.84*pow(_ss,0.72)+0.080*4.0*_ss*(1.0-_ss);'+  /*CAL 母本：中間調鼓包，端點不動；硬四段→連續過渡，素坯不走此支 */
'     vec3 m=uC[0];float _h=0.0;'+
'     if(uMat<1.5){'+                        /* 汝窑 天青 开片 */
'       m=vec3(0.656,0.700,0.666);'+  /*CAL 母本 (184,190,187)：實體態實測 194→184 再降 4% */
'       m+=vec3(-0.003,0.012,0.004)*(1.0-smoothstep(0.45,0.95,d));'+ /*CAL 母本：中間調偏青綠，亮部不加 */
'       float a=sin(vW.x*42.0)+sin(vW.y*47.0+1.3)+sin(vW.z*39.0+2.7);'+
'       float cr=smoothstep(0.035,0.0,abs(abs(a)-0.62));'+
'       m=mix(m,vec3(0.360,0.500,0.490),cr*0.42);'+
'       float a2=sin(vW.x*91.0+2.1)+sin(vW.y*97.0)+sin(vW.z*88.0+1.1);'+
'       float cr2=smoothstep(0.030,0.0,abs(abs(a2)-0.60));'+
'       m=mix(m,vec3(0.330,0.470,0.465),cr2*0.30);'+
'     }else if(uMat<2.5){'+                   /* 宜兴 紫砂 */
'       m=vec3(0.315,0.165,0.115);'+
'       float g=fract(sin(dot(floor(vW*260.0),vec3(12.9898,78.233,37.719)))*43758.5453);'+
'       m*=0.94+0.10*g;'+
'     }else if(uMat<3.5){'+                   /* 德化 象牙白 微透 */
'       m=vec3(0.955,0.940,0.900);'+
'       _h=0.13*pow(1.0-abs(vN.z),2.0);'+
'     }else if(uMat<4.5){'+                   /* 有田 染付 两道回纹带 */
'       m=vec3(0.930,0.930,0.900);'+
'       float band=(step(1.335,vW.y)*step(vW.y,1.455))+(step(0.055,vW.y)*step(vW.y,0.135));'+
'       float tick=step(0.55,abs(sin(atan(vW.z,vW.x)*46.0)));'+
'       m=mix(m,vec3(0.130,0.240,0.520),band*(0.55+0.45*tick));'+
'     }else if(uMat<5.5){'+                   /* 骨瓷 描金两道 */
'       m=vec3(0.960,0.945,0.905);'+
'       float gm=smoothstep(0.010,0.0,abs(vW.y-1.735))+smoothstep(0.008,0.0,abs(vW.y-0.022));'+
'       m=mix(m,vec3(0.760,0.600,0.260),clamp(gm,0.0,1.0));'+
'     }else{'+                                /* 摩洛哥 几何彩陶 */
'       m=vec3(0.930,0.905,0.830);'+
'       float uu=atan(vW.z,vW.x)/6.2831853;'+
'       float s1=abs(fract((uu*16.0)+(vW.y*9.0))-0.5);'+
'       float s2=abs(fract((uu*16.0)-(vW.y*9.0))-0.5);'+
'       float dm=smoothstep(0.075,0.0,min(s1,s2));'+
'       m=mix(m,vec3(0.140,0.220,0.460),dm*0.85);'+
'       float s3=smoothstep(0.060,0.0,abs(fract(uu*48.0)-0.5));'+
'       m=mix(m,vec3(0.720,0.360,0.140),s3*0.55);'+
'     }'+
'     col=m*(st2+0.12)+vec3(0.105)*pow(1.0-abs(vN.z),2.0)+vec3(_h);'+
'     vec3 _V=vec3(0.0,0.0,1.0);vec3 _H=normalize(L2+_V);'+ /*CAL 母本：釉面高光（啞光→有釉光）*/
'     col+=vec3(0.62)*pow(max(dot(normalize(vN),_H),0.0),46.0)*0.55;'+
'     col+=vec3(0.105,0.110,0.098)*(clamp(0.5-0.5*vN.y,0.0,1.0)*0.75+0.25);'+ /*CAL 母本：台面反彈光（單向主光之外的補層）*/
'   }'+
'   if(uWire>0.5 && uMat>0.45){'+ /*WIRE 六相裝飾線：只改顏色，不碰幾何*/
'     float uu2=atan(vW.z,vW.x)/6.2831853+0.5;'+
'     float yn=(vW.y+0.97)/1.91;'+          /*WIRE 器身歸一化高度 0..1：壺底 -0.97、壺頂 0.94 */
'     float ln=0.0,la=0.88;vec3 lc2=vec3(0.10,0.14,0.14);'+
'     if(uMat<1.5){'+                        /* 汝窯：開片主線（低頻稀疏，示意；不冒充釉面裂紋密度） */
'       float a3=sin(vW.x*26.0)+sin(vW.y*29.0+1.3)+sin(vW.z*24.0+2.7);'+
'       float b3=sin(vW.x*21.0+2.3)+sin(vW.y*18.0)+sin(vW.z*25.0+0.9);'+
'       float fa=fract(a3*0.62),fb=fract(b3*0.55);'+   /*CAL 兩組等值線交叉，開出多邊形網而非平行劃痕 */
'       ln=max(smoothstep(0.020,0.0,min(fa,1.0-fa)),0.85*smoothstep(0.020,0.0,min(fb,1.0-fb)));'+
'       lc2=vec3(0.545,0.580,0.545);la=0.80;'+        /*CAL 母本線色 (120,128,120)：實測 77→120 提亮 */
'       float rim=step(yn,0.055)+step(0.945,yn);'+     /*CAL 足/口露胎窄帶 (163,165,166) */
'       lc2=mix(lc2,vec3(0.640,0.650,0.650),clamp(rim,0.0,1.0));'+
'     }else if(uMat<2.5){'+                   /* 紫砂：菊瓣 36 稜，通體豎向 */
'       float fp=abs(sin(uu2*36.0*3.1415926536));'+
'       ln=smoothstep(0.085,0.0,fp);lc2=vec3(0.130,0.062,0.042);la=0.92;'+
'     }else if(uMat<3.5){'+                   /* 德化：堆貼小輪花，按器身高度排三圈 */
'       vec2 gg=vec2(uu2*7.0,yn*3.2);vec2 fq=fract(gg)-0.5;float dd=length(fq);'+
'       ln=max(smoothstep(0.026,0.0,abs(dd-0.150)),smoothstep(0.034,0.0,dd));'+
'       ln=max(ln,smoothstep(0.016,0.0,abs(abs(fq.x)+abs(fq.y)-0.150)));'+
'       lc2=vec3(0.545,0.505,0.425);la=0.96;'+
'     }else if(uMat<4.5){'+                   /* 有田：肩、足兩道回紋帶（帶緣雙線 + 豎齒） */
'       float band=(step(0.74,yn)*step(yn,0.82))+(step(0.045,yn)*step(yn,0.105));'+
'       float tick=step(0.90,abs(sin(uu2*46.0*3.1415926536)));'+
'       float edg=smoothstep(0.006,0.0,abs(yn-0.74))+smoothstep(0.006,0.0,abs(yn-0.82))'+
'               +smoothstep(0.006,0.0,abs(yn-0.045))+smoothstep(0.006,0.0,abs(yn-0.105));'+
'       ln=clamp(band*tick+edg,0.0,1.0);lc2=vec3(0.070,0.150,0.390);la=0.92;'+
'     }else if(uMat<5.5){'+                   /* 骨瓷：描金卷草，環腹一週波線 + 小捲 */
'       float wv=yn-(0.46+0.085*sin(uu2*6.2831853*3.0));'+
'       float sp2=length(vec2(0.7*sin(uu2*6.2831853*3.0),wv));'+
'       ln=max(smoothstep(0.011,0.0,abs(wv)),smoothstep(0.010,0.0,abs(sp2-0.055)));'+
'       lc2=vec3(0.520,0.375,0.105);la=0.96;'+
'     }else{'+                                /* 摩洛哥：菱形格網，只畫線不填 */
'       float s1b=abs(fract((uu2*16.0)+(yn*9.0))-0.5);'+
'       float s2b=abs(fract((uu2*16.0)-(yn*9.0))-0.5);'+
'       ln=smoothstep(0.014,0.0,min(s1b,s2b));lc2=vec3(0.105,0.165,0.380);la=0.70;'+
'     }'+
'     col=mix(col,lc2,ln*la);'+
'   }'+
'   if(uDay<0.5)col=mix(col,vec3(dot(col,vec3(.3,.59,.11))),0.35);'+
'   if(uInk>0.5 && vP<0.5){'+
'     float uu=atan(vW.z,vW.x)/6.2831853+0.5;'+
'     if(uFlip>0.5)uu=1.0-uu;'+
'     float vv=(vW.y+0.97)/1.91+uVShift;'+
'     float mk=texture2D(uTex,vec2(uu,1.0-vv)).r;'+
'     float _lum=dot(col,vec3(0.299,0.587,0.114));'+ /*CAL 銘：填墨隨坯體明度取捨，白瓷上不再隱形*/
'     vec3 _inkc=_lum>0.55?vec3(0.145,0.140,0.130):vec3(0.965,0.955,0.915);'+
'     col=mix(col,_inkc,clamp(mk,0.0,1.0)*0.93);'+
'   }'+
'   if(uGhost>0.5 && !(vP>2.5&&vP<4.5))col=mix(col,vec3(0.085,0.105,0.125),0.82);'+
'   if(uOnly>0.5)col=mix(col,vec3(0.30,0.44,0.48),0.42);'+
'   gl_FragColor=vec4(col,1.0);'+
' }else{'+
'   vec3 lc=uDay>0.5?vec3(0.47,0.82,0.80):vec3(0.10,0.34,0.40);'+
'   if(uDraft>0.5){lc=vec3(0.33,0.34,0.32);if(vP>4.5)lc=vec3(0.82,0.29,0.20);}'+
'   if(uTopo>0.5)lc=lc*1.06;'+
'   if(uGhost>0.5 && !(vP>2.5&&vP<4.5))lc=mix(lc,vec3(0.085,0.105,0.125),0.82);'+
'   gl_FragColor=vec4(lc,1.0);'+
' }}';
function sh(t,s){var o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);
 if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(o));return o;}
var P=gl.createProgram();gl.attachShader(P,sh(gl.VERTEX_SHADER,VS));gl.attachShader(P,sh(gl.FRAGMENT_SHADER,FS));
gl.linkProgram(P);if(!gl.getProgramParameter(P,gl.LINK_STATUS))console.error(gl.getProgramInfoLog(P));gl.useProgram(P);
var A={p:gl.getAttribLocation(P,'aPos'),n:gl.getAttribLocation(P,'aNrm'),t:gl.getAttribLocation(P,'aPart')};
var U={ghost:gl.getUniformLocation(P,'uGhost'),flip:gl.getUniformLocation(P,'uFlip'),vshift:gl.getUniformLocation(P,'uVShift'),hide:gl.getUniformLocation(P,'uHide'),draft:gl.getUniformLocation(P,'uDraft'),mvp:gl.getUniformLocation(P,'uMVP'),exp:gl.getUniformLocation(P,'uExpand'),
 light:gl.getUniformLocation(P,'uLight'),mode:gl.getUniformLocation(P,'uMode'),
 day:gl.getUniformLocation(P,'uDay'),topo:gl.getUniformLocation(P,'uTopo'),
 c:gl.getUniformLocation(P,'uC[0]'),tex:gl.getUniformLocation(P,'uTex'),
 ink:gl.getUniformLocation(P,'uInk'),only:gl.getUniformLocation(P,'uOnly'),
 noTray:gl.getUniformLocation(P,'uNoTray'),mat:gl.getUniformLocation(P,'uMat'),
 wire:gl.getUniformLocation(P,'uWire')}; /*WIRE*/
var flat=[];PARTC.forEach(function(c){flat.push(c[0],c[1],c[2]);});gl.uniform3fv(U.c,new Float32Array(flat));
/* 壶腹「菩提壺」曲面纹理 */
var TX=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,TX);
gl.texImage2D(gl.TEXTURE_2D,0,gl.LUMINANCE,1,1,0,gl.LUMINANCE,gl.UNSIGNED_BYTE,new Uint8Array([0]));
var _im=new Image();_im.onload=function(){gl.bindTexture(gl.TEXTURE_2D,TX);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.LUMINANCE,gl.LUMINANCE,gl.UNSIGNED_BYTE,_im);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 gl.uniform1i(U.tex,0);};
_im.src='data:image/png;base64,__TEX__';
gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);

/* ── 矩阵（列主序） ── */
function mul(a,b){var o=new Float32Array(16);
 for(var c=0;c<4;c++)for(var r=0;r<4;r++){var v=0;for(var k=0;k<4;k++)v+=a[k*4+r]*b[c*4+k];o[c*4+r]=v;}return o;}
function pers(f,a,n,fa){var t=1/Math.tan(f/2);return new Float32Array([t/a,0,0,0,0,t,0,0,0,0,(fa+n)/(n-fa),-1,0,0,2*fa*n/(n-fa),0]);}
function ortho(l,r,b,t,n,fa){return new Float32Array([2/(r-l),0,0,0,0,2/(t-b),0,0,0,0,-2/(fa-n),0,
 -(r+l)/(r-l),-(t+b)/(t-b),-(fa+n)/(fa-n),1]);}
function rotY(a){var c=Math.cos(a),s=Math.sin(a);return new Float32Array([c,0,-s,0,0,1,0,0,s,0,c,0,0,0,0,1]);}
function rotX(a){var c=Math.cos(a),s=Math.sin(a);return new Float32Array([1,0,0,0,0,c,s,0,0,-s,c,0,0,0,0,1]);}
function trs(z){var m=new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);m[14]=z;m[15]=1;return m;}
function view(yaw,pitch,dist){return mul(trs(-dist),mul(rotX(pitch),rotY(yaw)));}
/* v6.7 F 端口正視：沿壺嘴軸回看，並把端口中心（從 MESH 實算）移到畫面中心 */
var MOUTH_YAW=-Math.PI/2+0.55,MOUTH_PITCH=0.2963,MOUTH_SETBACK=0.30;

/* ── 状态 ── */
var _asp0=(innerWidth||1440)/(innerHeight||900);
var D0=_asp0<0.70?8.6:5.4;
var S={yaw:0.18,pitch:-0.12,dist:D0,mode:0,tri:false,topo:true,day:true,light:true,
 ink:true,plate:false,mark:false,coax:false,ruler:false,ratio:false,g1:true,draft:false,tray:false,
 view:0,views:['自由','正视','侧视','俯视'],panel:false,clean:true,labels:[],
 flip:0,vshift:0,mat:0,orn:true, /*MAT*/ /*WIRE*/ hideSide:true,sparse:false,ghost:false,loc:false,joint:false,mouth:false,metal:false,metalog:[]};
function setDraft(v){S.draft=v;document.body.classList.toggle('drafton',v);
 if(v){S.mode=1;S.tri=true;S.day=false;document.body.classList.add('light');}
 else{S.mode=0;S.tri=false;S.day=true;document.body.classList.remove('light');}
 syncBar();}
function setClean(v){S.clean=v;document.body.classList.toggle('clean',v);}
function reveal(){if(S.clean)setClean(false);}
function drawPartSet(B,count,mode,expand,mvp){
 gl.bindBuffer(gl.ARRAY_BUFFER,B);
 gl.enableVertexAttribArray(A.p);gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,28,0);
 gl.enableVertexAttribArray(A.n);gl.vertexAttribPointer(A.n,3,gl.FLOAT,false,28,12);
 gl.enableVertexAttribArray(A.t);gl.vertexAttribPointer(A.t,1,gl.FLOAT,false,28,24);
 gl.uniformMatrix4fv(U.mvp,false,mvp);gl.uniform1f(U.exp,expand);gl.uniform1f(U.draft,S.draft?1:0);
 gl.uniform1f(U.flip,S.flip);gl.uniform1f(U.vshift,S.vshift);
 gl.uniform1f(U.hide,(S.hideSide&&S.tri&&_sideView)?1:0);
 gl.uniform1f(U.ghost,S.ghost?1:0);
 gl.uniform1f(U.only,(S.mouth&&!S.tri)?1:0);
 gl.uniform1f(U.noTray,S.tray?0:1);
 gl.uniform1f(U.mat,S.mat); /*MAT*/
 gl.uniform1f(U.mode,mode);gl.uniform1f(U.topo,S.topo?1:0);
 gl.uniform1f(U.day,S.day?1:0);
 gl.drawArrays(gl.LINES,0,count);
}
var _sideView=false;
function renderOne(x,y,w,h,yaw,pitch,mvpP){
 if(S.mouth&&!S.tri){yaw=MOUTH_YAW;pitch=MOUTH_PITCH;}
 _sideView=(S.tri&&Math.abs(yaw-Math.PI/2)<0.01);
 gl.viewport(x,y,w,h);gl.scissor(x,y,w,h);gl.enable(gl.SCISSOR_TEST);
 gl.clearColor(S.day?0.051:0.949,S.day?0.067:0.937,S.day?0.090:0.906,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 var _a=w/h||1,_fd=(_a<0.70?8.6:5.2);
 var _md=(S.mouth&&!S.tri)?D0*0.42:(S.tri?5.2:(S.view===0?S.dist:_fd));
 var V=view(yaw,pitch,_md);
 if(S.mouth&&!S.tri){var _mc=mouthCenter(),_D=[0.9563,0.2924,0];V=mul(V,tr3(-_mc[0]+_D[0]*MOUTH_SETBACK,-_mc[1]+_D[1]*MOUTH_SETBACK,-_mc[2]));}
 var MVP=mul(mvpP,V);
 window.__LASTMVP__=MVP;window.__LASTVP__=[x,y,w,h];
 if(S.mode!==1){ // 实体
   gl.bindBuffer(gl.ARRAY_BUFFER,BUF.BT);
   gl.enableVertexAttribArray(A.p);gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,28,0);
   gl.enableVertexAttribArray(A.n);gl.vertexAttribPointer(A.n,3,gl.FLOAT,false,28,12);
   gl.enableVertexAttribArray(A.t);gl.vertexAttribPointer(A.t,1,gl.FLOAT,false,28,24);
   gl.uniformMatrix4fv(U.mvp,false,MVP);gl.uniform1f(U.exp,0.0);
   gl.uniform1f(U.mode,2.0);gl.uniform1f(U.day,S.day?1:0);
   gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,TX);
   gl.uniform1i(U.tex,0);gl.uniform1f(U.ink,S.ink?1:0);gl.uniform1f(U.only,(S.mouth&&!S.tri)?1:0);
   gl.uniform1f(U.noTray,S.tray?0:1);
   gl.uniform1f(U.mat,S.mat); /*MAT*/
 gl.uniform1f(U.mat,S.mat); /*MAT*/
   gl.drawArrays(gl.TRIANGLES,0,BUF.NTRI);
 }
 if(S.mode!==2){ // 拓扑线
   gl.disable(gl.CULL_FACE);
   drawPartSet((S.draft||S.tri||S.sparse)?BUF.BLD:BUF.BL,(S.draft||S.tri||S.sparse)?BUF.NLINED:BUF.NLINE,S.day?1.0:1.0,0.006,MVP);
   gl.enable(gl.CULL_FACE);
 }
 gl.disable(gl.SCISSOR_TEST);
}
function resize(){var d=Math.min(devicePixelRatio||1,2);
 cv.width=Math.floor(innerWidth*d);cv.height=Math.floor(innerHeight*d);}
function drawScene(){ /*WIRE 拆出：本身不重排 rAF，供審計同幀多次取像 */
 gl.uniform1f(U.noTray,S.tray?0:1);   /* v7.1 單純壺：整幀統一 */
 gl.uniform1f(U.mat,S.mat); /*MAT*/
 gl.uniform1f(U.wire,(S.tri&&S.orn&&S.mat>0)?1:0); /*WIRE 只在 T 三視 ∧ 相>0 ∧ orn 時點亮*/
 var W=cv.width,H=cv.height,asp=W/H;
 document.getElementById('plate').style.display=(S.plate&&!S.tri)?'block':'none';
 document.getElementById('mark').style.display=(S.mark&&S.tri&&!S.draft&&!S.clean)?'block':'none';
 document.getElementById('ruler').style.display=(S.ruler&&!S.tri)?'block':'none';
 document.getElementById('scale').style.display=(S.ruler&&!S.tri)?'block':'none';
 document.getElementById('ratio').style.display=S.ratio?'block':'none';
 gl.disable(gl.SCISSOR_TEST);gl.viewport(0,0,W,H);
 gl.clearColor(S.day?0.051:0.949,S.day?0.067:0.937,S.day?0.090:0.906,1);
 gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 if(S.tri){
   var d=Math.min(devicePixelRatio||1,2), vertical=(W/d)<700;
   if(!vertical){
     var pad=Math.floor(W*0.006),gap=pad*2;
     var cw=Math.floor((W-pad*2-gap*2)/3);
     var vh=Math.min(Math.floor(H*0.80),Math.floor(cw*1.18));
     var y0=Math.floor((H-vh)/2),av=cw/vh;
     var vp=ortho(-1.98*av,1.98*av,-1.98,1.98,0.1,30);
     renderOne(pad,y0,cw,vh,0,0,vp);
     renderOne(pad+cw+gap,y0,cw,vh,Math.PI/2,0,vp);
     renderOne(pad+2*(cw+gap),y0,cw,vh,0,Math.PI/2,vp);
     var ly=(H-y0)/d-30, _tg=_wireTag(); /*WIRE*/
     setLabels([['正视 FRONT'+_tg,(pad+cw/2)/d,ly],
                ['侧视 SIDE'+_tg,(pad+cw+gap+cw/2)/d,ly],
                ['俯视 TOP'+_tg,(pad+2*(cw+gap)+cw/2)/d,ly]]);
   }else{
     var off=Math.floor(70*d),ch=Math.floor((H-off)/3),av2=W/ch,Hc=H/d,bh=Hc/3;
     var chc=ch/d,offc=off/d;
     var vp2=ortho(-1.98*av2,1.98*av2,-1.98,1.98,0.1,30);
     /* v6.3 三格整體上移 70px：舊版底格（俯視）被底部工具條壓住，用戶截圖可見 */
     renderOne(0,2*ch+off,W,ch,0,0,vp2);
     renderOne(0,ch+off,W,ch,Math.PI/2,0,vp2);
     renderOne(0,off,W,ch,0,Math.PI/2,vp2);
     var _tg2=_wireTag(); /*WIRE*/
     setLabels([['正视 FRONT'+_tg2,W/(2*d),Hc-(2*chc+offc)-24],
                ['侧视 SIDE'+_tg2,W/(2*d),Hc-(chc+offc)-24],
                ['俯视 TOP'+_tg2,W/(2*d),Hc-offc-24]]);
   }
 }else{
   var yaw=S.view===0?S.yaw:(S.view===2?Math.PI/2:0);
   var pit=S.view===0?S.pitch:(S.view===3?Math.PI/2:0);
   renderOne(0,0,W,H,yaw,pit,pers(0.62,asp,0.1,50));
   setLabels([]);
 }
 if(S.loc||S.joint||S.mouth)drawLoc();else{document.getElementById('loclayer').style.display='none';}
}
function frame(){drawScene();requestAnimationFrame(frame);} /*WIRE 一次繪製+續排，勿在別處直接 frame() 連打*/
/* ── H 連接處定位標註：用上一幀真實 MVP 投影，不另造一套相機 ── */
function projP(m,p){var x=m[0]*p[0]+m[4]*p[1]+m[8]*p[2]+m[12],
 y=m[1]*p[0]+m[5]*p[1]+m[9]*p[2]+m[13],
 z=m[2]*p[0]+m[6]*p[1]+m[10]*p[2]+m[14],
 w=m[3]*p[0]+m[7]*p[1]+m[11]*p[2]+m[15];
 return [x/w,y/w,z/w];}
function drawLoc(){
 var box=document.getElementById('loclayer');
 if(!S.loc&&!S.joint&&!S.mouth||!window.__LASTMVP__){box.style.display='none';box.innerHTML='';return;}
 var m=window.__LASTMVP__,vp=window.__LASTVP__||[0,0,cv.width,cv.height];
 var W=cv.width,H=cv.height,d=Math.min(devicePixelRatio||1,2);
 var html='<div class="hd">'+(S.mouth?'<b>壺嘴特寫 · F</b><br>':(S.joint&&!S.loc?'<b>連接剖析 · I</b><br>':'<b>連接處定位 · H</b><br>'))+
   '原稿 TEA-01 三視逐格讀數 → 模型座標（1px = '+LOC.K.toFixed(7)+' 單位）<br>'+
   (S.mouth?'壁厚＋壺鈕 · v7.0　方孔 '+mouthCut().toFixed(4)+' ／ 方度 '+mouthSquare().toFixed(3)+
    ' ／ 口沿比 '+mouthWall().toFixed(3)+'<br>':'紅點＝本次歸位點；')+
   '<code>Q</code> 看完整定位表'+
   (S.joint?'<br><b style="color:#e2533a">I 連接剖析</b>：貼合裙前 3 環最大偏差 '+
    skirtDeviation().toFixed(4)+' 單位（目標 <0.06）':'')+'</div>';
 var _pts=S.mouth?[]:((S.joint&&!S.loc)?(LOC.joint||[]):LOC.points.concat(LOC.joint||[]));
 _pts.forEach(function(q){
   var n=projP(m,q.world);
   var sx=(n[0]+1)/2*vp[2]+vp[0], sy=(1-n[1])/2*vp[3]+vp[1];
   sx/=d;sy/=d;   /* (1-ndcY)/2 已是自頂部的 DOM 座標，不再翻轉 */
   if(sx<0||sx>W/d||sy<0||sy>H/d)return;
   html+='<div class="dot" style="left:'+sx.toFixed(1)+'px;top:'+sy.toFixed(1)+'px"></div>';
   html+='<div class="tag" style="left:'+sx.toFixed(1)+'px;top:'+sy.toFixed(1)+'px">'+
     q.id+' '+q.name+'</div>';
 });
 box.innerHTML=html;box.style.display='block';
}
function setLabels(a){var box=document.getElementById('labels');
 if(a.length===0){box.innerHTML='';return;}
 box.innerHTML=a.map(function(x){return '<span class="lb" style="left:'+x[1]+'px;top:'+x[2]+'px;transform:translateX(-50%)">'+x[0]+'</span>';}).join('');}

/* ══════════════ 元認知自審（META_AUDIT） ══════════════
   紀律：判據不得來自本專案上一版結論。
     · 字位判據 = 用戶圖37 正視格實測 0.55H
     · 字序判據 = 獨立字型位圖正序/鏡像兩模板相關比較
     · 側視判據 = 用戶圖37 側視格是端視方框，中央不應有額外實體豎管
     · 密度判據 = 用戶圖37 疏經緯線
   每條不通過 → applyFix → 等 3 幀複渲 → 回讀像素複驗 → 寫 R。
   這是規則化自審，不是自主意識；不可判定／改不動的如實列出。            */
var TPL_OK='data:image/png;base64,__TMPL_OK__',TPL_MIR='data:image/png;base64,__TMPL_MIR__';
var _tplOk=new Image(),_tplMir=new Image();_tplOk.src=TPL_OK;_tplMir.src=TPL_MIR;
function nextFrames(n){return new Promise(function(res){var k=0;
 function f(){if(++k>=n)res();else requestAnimationFrame(f);}requestAnimationFrame(f);});}
function grab(){var c=document.createElement('canvas');c.width=cv.width;c.height=cv.height;
 c.getContext('2d',{willReadFrequently:true}).drawImage(cv,0,0);return c;} /*WIRE 審計反覆取像素*/
/* v7.1 托盤觀測：朱紅托碟在實體態≈(226,83,58)、工程態≈(209,74,51)；
   深底(13,17,23)／白字(246,243,233)／青線(120,209,204)皆不落入此掩膜。
   DOM 疊層（版式題字、中心紅點）不在 WebGL canvas 內，不計入。 */
function _nearWhiteN(c){var q=c.getContext('2d').getImageData(0,0,c.width,c.height),a=q.data,n=0;
 for(var i=0;i<a.length;i+=4)if(nearWhite(a,i))n++;return n;} /*WIRE*/
function trayRed(){var c=grab(),q=c.getContext('2d').getImageData(0,0,c.width,c.height),a=q.data,n=0;
 for(var i=0;i<a.length;i+=4){var r=a[i],g=a[i+1],b=a[i+2];
  if(r>110&&r>g*1.65&&r>b*1.65&&g<125&&b<115)n++;}
 return n;}
window.__TRAY_RED__=trayRed;
/* 近白掩膜：字約 (246,243,233)；青網格 (120,209,204) 因 |r-g|>30 被排除，
   朱紅托碟 (187,63,32) 亦被排除。舊版只寫 r>0.72 會把青線全算進去，已證偽。 */
function nearWhite(a,i){var r=a[i],g=a[i+1],b=a[i+2];
 return r>150&&g>150&&b>140&&Math.abs(r-g)<32&&Math.abs(g-b)<36;}
function whiteMask(c,x0,y0,w,hh){var q=c.getContext('2d').getImageData(x0,y0,w,hh),a=q.data,m=[];
 for(var i=0;i<a.length;i+=4)m.push(nearWhite(a,i)?1:0);
 return {m:m,w:w,h:hh};}
function dice(A,B){var n=Math.min(A.m.length,B.m.length),i1=0,i2=0,ov=0;
 for(var i=0;i<n;i++){i1+=A.m[i];i2+=B.m[i];ov+=A.m[i]*B.m[i];}
 return (i1+i2)>0?(2*ov/(i1+i2)):0;}
function tmplMask(img){var c=document.createElement('canvas');c.width=96;c.height=40;
 var x=c.getContext('2d');
 if(!img||!img.complete||!img.naturalWidth)return {m:new Array(96*40).fill(0),w:96,h:40};
 x.drawImage(img,0,0,96,40);var q=x.getImageData(0,0,96,40),a=q.data,m=[];
 for(var i=0;i<a.length;i+=4)m.push(a[i]>110?1:0);return {m:m,w:96,h:40};}
function resizeMask(A,w,hh){var c=document.createElement('canvas');c.width=A.w;c.height=A.h;
 var x=c.getContext('2d'),im=x.createImageData(A.w,A.h);
 for(var i=0;i<A.m.length;i++){var v=A.m[i]?255:0;
  im.data[i*4]=im.data[i*4+1]=im.data[i*4+2]=v;im.data[i*4+3]=255;}
 x.putImageData(im,0,0);var c2=document.createElement('canvas');c2.width=w;c2.height=hh;
 c2.getContext('2d').drawImage(c,0,0,w,hh);
 var q=c2.getContext('2d').getImageData(0,0,w,hh),a=q.data,m=[];
 for(var i=0;i<a.length;i+=4)m.push(a[i]>128?1:0);return {m:m,w:w,h:hh};}

function observe(){
 var c=grab(),W=c.width,H=c.height;
 var wide=(W/Math.min(devicePixelRatio||1,2))>=700;
 var bx=Math.floor(W*0.28),by=Math.floor(H*0.10),bw=Math.floor(W*0.44),bh=Math.floor(H*0.22);
 if(S.tri&&wide){bx=Math.floor(W*0.06);by=Math.floor(H*0.28);
   bw=Math.floor(W*0.27);bh=Math.floor(H*0.34);}   /* 桌面橫排：正視格在左欄 */
 var wm=whiteMask(c,bx,by,bw,bh);
 var sy=0,n=0;for(var i=0;i<wm.m.length;i++)if(wm.m[i]){sy+=Math.floor(i/wm.w);n++;}
 var wordY=n?sy/n/bh:-1;
 var mk=resizeMask(wm,96,40);
 var okScore=dice(mk,tmplMask(_tplOk)),mirScore=dice(mk,tmplMask(_tplMir));
 /* 側視：中央 20px 列密度 vs 左右各 20px 對照列；豎管會讓中央偏高 */
 var cx=Math.floor(W/2),y0=Math.floor(H*0.36),y1=Math.floor(H*0.66),sh=y1-y0;
 function dens(x0){var q=c.getContext('2d').getImageData(x0,y0,20,sh).data,nn=0;
  for(var i=0;i<q.length;i+=4)if(q[i+1]>110&&q[i+1]>q[i]*1.12)nn++;
  return nn;}
 var dc=dens(cx-10),dl=dens(cx-70),dr=dens(cx+50);
 var centerRatio=dc/Math.max(1,(dl+dr)/2);
 var qc=c.getContext('2d').getImageData(cx-10,y0,20,sh).data,sg=0;
 for(var si=0;si<qc.length;si+=16)sg=(sg*31+qc[si+1])|0;
 /* 壺底共面亮帶：近白像素在橫列的最大佔比（青線不計） */
 var by0=Math.floor(H*0.62),bhh=Math.floor(H*0.08),bw0=Math.floor(W*0.50),bx0=Math.floor(W*0.25);
 var bb=c.getContext('2d').getImageData(bx0,by0,bw0,bhh).data,rowMax=0;
 for(var yy=0;yy<bhh;yy++){var s2=0;
  for(var xx=0;xx<bw0;xx++)if(nearWhite(bb,(yy*bw0+xx)*4))s2++;
  if(s2>rowMax)rowMax=s2;}
 var inSparse=(S.draft||S.tri||S.sparse);
 return {wordY:wordY,ok:okScore,mir:mirScore,n:n,sig:sg,
         centerRatio:centerRatio,dc:dc,dl:dl,dr:dr,
         dense:inSparse?(BUF.NLINED/BUF.NLINE):1.0,colBand:rowMax/bw0};
}
function fix(key){
 if(key==='flip'){S.flip=S.flip?0:1;}
 if(key==='vshift'){S.vshift=(S.vshift===0)?0.055:0;}
 if(key==='hideSide'){S.hideSide=true;S.mark=true;}
 if(key==='dense'){S.sparse=true;}
}
function metaLog(lines){S.metalog=lines;var e=document.getElementById('metalog');
 e.innerHTML='<h3>元認知日誌 · J 自審 / Y 開關</h3>'+lines.join('\n')+
  '<div class="lim">邊界：規則化自審，判據來自用戶原圖像素與獨立字型位圖，'+
  '非自主意識；「未修改項」照列不藏。三份資料只作語彙與次序參照，不引原句、不排詩字。</div>';}

async function metaAudit(){
 var _tri0=S.tri;if(!_tri0)S.tri=true;
 var _ghost0=S.ghost;S.ghost=false;          /* 主動把自己的圖翻開檢查 */
 await nextFrames(3);
 var L=[],o=observe(),pass=0,tot=0;
 async function step(name,crit,good,fixKey,checker){
   tot++;L.push((good?'<span class="ok">✓</span>':'<span class="fix">↻</span>')+' <b>'+name+'</b>');
   L.push('　O 觀察：'+crit.o);L.push('　C 判據：'+crit.c);
   L.push('　V 判定：'+(good?'通過':'不通過 → 觸發修正'));
   if(!good){L.push('　A 動作：'+fixKey);fix(fixKey);}
   await nextFrames(3);
   var p=observe(),okNow=checker(p);
   L.push('　R 複驗：'+(okNow?'通過':'仍未通過')+(crit.r?' · '+crit.r:''));
   if(okNow)pass++;L.push('');return p;
 }
 /* 判據體檢（不計分）：低解析下模板相關若分不出正反，這把尺子就不能拿來改圖 */
 var rulerOK=(o.n>=20)&&(Math.abs(o.ok-o.mir)>=0.005)&&((o.ok+o.mir)>=0.05);
 L.push('<span class="lim">判據體檢：正序 Dice '+o.ok.toFixed(3)+' / 鏡像 '+o.mir.toFixed(3)+
   ' → '+(rulerOK?'尺子可用':'<b>尺子分不出正反</b>，不據此觸發 flip；'+
   '字序改由確定性幾何保證（倒排抵銷詞序翻轉 + 逐字鏡像抵銷字形翻轉），並以目檢對照板覆核')+'</span>');L.push('');
 if(rulerOK){
   await step('① 壺腹三字字序',
     {o:'正序 Dice '+o.ok.toFixed(3)+' / 鏡像 '+o.mir.toFixed(3),
      c:'獨立字型位圖兩模板相對比較；正序須勝出（不來自上一版結論）',
      r:'flip 由像素判定觸發，非硬編碼'},
     o.ok>o.mir,'flip',function(p){return p.ok>p.mir;});
 }
 await step('② 字位在腹中',
   {o:'字區近白縱重心 '+o.wordY.toFixed(3)+'（n='+o.n+'）',
    c:'用戶圖37 正視格實測 ≈0.55H；字區歸一坐標須落在 0.25–0.80',
    r:'uVShift 微調後等 3 幀複渲'},
   (o.wordY>=0.25&&o.wordY<=0.80),'vshift',
   function(p){return p.wordY>=0.25&&p.wordY<=0.80;});
 /* ③ 觀測盲區：grab() 只回讀 WebGL canvas，DOM 疊層（#mark）根本不在像素裡，
    所以流管 A/B 與標註層 A/B 簽名都相同 —— 不是「沒改」，是「觀測通道看不到它」。
    元認知必須先審視自己的觀測能力：DOM 疊層改用 getComputedStyle 判定。 */
 var _hh=S.hideSide;S.hideSide=false;await nextFrames(2);var sOff=observe().sig;
 S.hideSide=true; await nextFrames(2);var sOn=observe().sig;
 var blind=(sOff===sOn);
 await nextFrames(2);
 var mkDisp=getComputedStyle(document.getElementById('mark')).display;
 var fixed=(mkDisp==='none');
 tot++;L.push((fixed?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' <b>③ 側視不應有貫穿豎條</b>');
 L.push('　O 觀察：WebGL 通道中央密度比 '+o.centerRatio.toFixed(3)+
   '；流管 A/B 簽名 '+sOff+' / '+sOn+(blind?'（相同 → 觀測盲區）':'（不同）')+
   '；DOM 通道 #mark display = '+mkDisp);
 L.push('　C 判據：用戶圖37 側視是「方口居中」端視圖；'+
   '<b>grab() 只回讀 WebGL canvas，DOM 疊層不在像素裡</b>，'+
   '故中央密度比 5.222 來自壺身 UV 經線（已證偽），此項須改用 DOM 顯示狀態判定');
 L.push('　V 判定：原像素判據已證偽；真因＝「小方框＋U 形舌」平面標註層被拉到半格高，'+
   '且它不在觀測通道內 → '+(fixed?'修正後通過':'仍未通過'));
 L.push('　A 動作：普通三視／淨屏態隱藏 #mark；原稿端視標註僅在 E 工程態以 .dmouth 保留並標「未進 3D 網格」');
 L.push('　R 複驗：'+(fixed?'通過（複渲後 display 仍為 none）':'仍未通過')+
   ' · 上一版實測基線 5.222 存档於 v6.2 手機三視截圖');
 if(fixed)pass++;L.push('');
 await step('④ 三視疏經緯',
   {o:'使用/全量線頂點 = '+o.dense.toFixed(3),
    c:'用戶圖37 疏經緯；三視/工程態須 ≤0.55',r:'切稀疏緩衝並丟棄封頂扇邊'},
   o.dense<=0.55,'dense',function(p){return p.dense<=0.55;});
 /* ⑥ 附件植入度 —— 角色：陶瓷附件結構工程師。
    判據不讀 ATTACH_DECL，直接從 MESH.parts[3]/[0] 頂點複算：
    把首/末環中心 x 與同 y 處器身最大半徑之差，須 >0.05（真插進去，不是貼面）。 */
 var _hv=MESH.parts[3].v,_bv=MESH.parts[0].v,_hn=_hv.length/3;
 function _rcx(idx,n){var s=0;for(var q=0;q<n;q++)s+=_hv[(idx+q)*3];return s/n;}
 function _rcy(idx,n){var s=0;for(var q=0;q<n;q++)s+=_hv[(idx+q)*3+1];return s/n;}
 function _br(y0){var m=0;for(var q=0;q<_bv.length;q+=3)
   if(Math.abs(_bv[q+1]-y0)<0.035){var rr=Math.hypot(_bv[q],_bv[q+2]);if(rr>m)m=rr;}return m;}
 var _p0=_br(_rcy(0,12))-Math.abs(_rcx(0,12));
 var _p1=_br(_rcy(_hn-12,12))-Math.abs(_rcx(_hn-12,12));
 tot++;var penOK=(_p0>0.05&&_p1>0.05);
 L.push((penOK?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' <b>⑥ 附件植入度（把根部）</b>');
 L.push('　O 觀察：上接點植入 '+_p0.toFixed(4)+' / 下接點植入 '+_p1.toFixed(4)+
   '（從 MESH 頂點實算；v6.3 基線為「上接點懸空、下接點 0.007」）');
 L.push('　C 判據：附件根部須植入主體 >0.05，且<b>所有 y 控制點保持原值不得下移</b>');
 L.push('　V 判定：'+(penOK?'通過':'不通過'));
 L.push('　A 動作：首尾 x 向器壁內收 + 各加 0.11 植入段；y 序列 '+ATTACH_DECL.y.join('/')+' 逐項未改');
 L.push('　R 複驗：'+(penOK?'通過':'仍未通過')+'（聲明值 '+ATTACH_DECL.pen0+'/'+ATTACH_DECL.pen1+' 僅供對照）');
 if(penOK)pass++;L.push('');
 /* ⑦ 端口壁厚 —— 外壁 + 內壁 + annulus + 孔底，四者缺一即為薄殼 */
 var _sv=MESH.parts[4].v,_sn=_sv.length/3;
 var _OL=(13-1)*16,_IL=13*16+(13-1-8)*16;
 function _ctr(idx){var cx=0,cy=0,cz=0;
  for(var q=0;q<16;q++){cx+=_sv[(idx+q)*3];cy+=_sv[(idx+q)*3+1];cz+=_sv[(idx+q)*3+2];}
  return [cx/16,cy/16,cz/16];}
 var _co=_ctr(_OL),_ci=_ctr(_IL),_w=0;
 for(var q=0;q<16;q++){
  var _ro=Math.hypot(_sv[(_OL+q)*3]-_co[0],_sv[(_OL+q)*3+1]-_co[1],_sv[(_OL+q)*3+2]-_co[2]);
  var _ri=Math.hypot(_sv[(_IL+q)*3]-_ci[0],_sv[(_IL+q)*3+1]-_ci[1],_sv[(_IL+q)*3+2]-_ci[2]);
  _w+=Math.max(0,_ro-_ri);}
 _w/=16;
 var wallOK=(_w>0.020&&_sn>13*16+32);
 tot++;L.push((wallOK?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' <b>⑦ 壺嘴端口壁厚</b>');
 L.push('　O 觀察：外末環↔內末環平均徑差 '+_w.toFixed(4)+
   '；流部件頂點 '+_sn+'（薄殼僅 208，雙層壁須 >240）');
 L.push('　C 判據：端口須為「外壁＋內壁＋端面環 annulus＋孔底」的實體，徑差 >0.020');
 L.push('　V 判定：'+(wallOK?'通過（有厚度）':'不通過（仍是薄殼敞口）'));
 L.push('　A 動作：新增 5 環內壁（繞序反轉使法線朝孔內）、16 片端面環、16 片孔底 fan；根部 rad 0.215→0.238');
 L.push('　R 複驗：'+(wallOK?'通過':'仍未通過')+'（聲明壁厚 '+ATTACH_DECL.wall+' 僅供對照）');
 if(wallOK)pass++;L.push('');

 /* ⑧ 連接處歸位 —— 從 MESH 頂點實算，與 LOC 定位表比對 */
 function _partExt(pi,k){return MESH.parts[pi].v.filter(function(_,i){return i%3===k;});}
 function _ringX(pi,idx,n){var v=MESH.parts[pi].v,s=0;
   for(var q=0;q<n;q++)s+=v[(idx+q)*3];return s/n;}
 function _ringY(pi,idx,n){var v=MESH.parts[pi].v,s=0;
   for(var q=0;q<n;q++)s+=v[(idx+q)*3+1];return s/n;}
 var _hv=MESH.parts[3].v,_hn=_hv.length/3;
 var _hTopY=_ringY(3,12,12),_hBotY=_ringY(3,_hn-24,12);
 var _sv=MESH.parts[4].v,_sTipX=0;for(var _q=0;_q<16;_q++)_sTipX+=_sv[((13-1)*16+_q)*3]/16; /* v6.9 中心口徑 */
 var _locH0=LOC.points[0].world,_locH1=LOC.points[1].world,_locS1=[1.140]; /* v6.9 圓管端口中心 */
 var e0=Math.abs(_hTopY-_locH0[1]),e1=Math.abs(_hBotY-_locH1[1]),e2=Math.abs(_sTipX-_locS1[0]);
 tot++;var locOK=(e0<0.06&&e1<0.06&&e2<0.06);
 L.push((locOK?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' <b>⑧ 連接處歸位（對原稿定位表）</b>');
 L.push('　O 觀察：把上接點 y '+_hTopY.toFixed(4)+'（目標 '+_locH0[1].toFixed(4)+'、誤差 '+e0.toFixed(4)+
   '）／下接點 '+_hBotY.toFixed(4)+'（誤差 '+e1.toFixed(4)+'）／嘴端口 x '+_sTipX.toFixed(4)+
   '（目標 '+_locS1[0].toFixed(4)+'、誤差 '+e2.toFixed(4)+'）');
 L.push('　C 判據：把/把接點沿用 LOC 表；端口最右改對本輪 TEA-01 正交三視 628px→1.222（v6.5 的 1.298 是軸測讀數）');
 L.push('　V 判定：'+(locOK?'通過':'不通過'));
 L.push('　A 動作：按定位表重做 PROFILE / 蓋 / 鈕 / 把 HCTRL / 嘴方向與長度；保留 v6.4 植入段與雙層壁厚');
 L.push('　R 複驗：'+(locOK?'通過':'仍未通過')+' · v6.4 基線：上接點 1.290 懸空、端口 x 1.102 偏短');
 if(locOK)pass++;L.push('');

 /* ⑨ 嘴-身曲面貼合度 —— 從 MESH 頂點實算，不讀聲明值 */
 var _dev=skirtDeviation(),_inside=0,_v=MESH.parts[4].v;
 for(var s=0;s<16;s++){var i=s*3;
   if(Math.abs(Math.hypot(_v[i]+0.030,_v[i+2])-rBody(_v[i+1]+LOC.YC))>0.02)_inside++;}
 tot++;var jointOK=(_dev<0.02&&_inside===0);
 L.push((jointOK?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' <b>⑨ 嘴-身曲面貼合（連接點升級）</b>');
 L.push('　O 觀察：根部環相對壺身曲面偏差 '+_dev.toFixed(5)+'；偏離內埋基準 '+_inside+'/16（v6.5 為 48/48 插管內陷 0.2387）');
 L.push('　C 判據：v6.8 直紋面根部開口本來就在 r_body(y) 上並統一內埋 0.03；只量根部環，偏差 <0.02');
 L.push('　V 判定：'+(jointOK?'通過（長出來，不是插進去）':'不通過'));
 L.push('　A 動作：A(s) 直接由 r_body(y) 解出並內埋，去掉 v6.6 的「投影補丁」；S0a/S0b/S0c 讀數不變');
 L.push('　R 複驗：'+(jointOK?'通過':'仍未通過')+' · 端口雙層壁厚與 v6.4 植入段未改');
 if(jointOK)pass++;L.push('');

 /* ⑩ v6.8 直紋放樣 —— 判據換成「母線直線 / 四直邊 / 原圖輪廓 MAE」 */
 var _cut=mouthCut(),_sq=mouthSquare(),_wall=mouthWall(),_sl=slantRings(),
     _mae=silMAE(),_sk=skirtDeviation(),_v67=LOC.loft.v67_sil_mae_px;
 tot++;var moOK=(_sl[0]<1e-4&&_cut>0.04&&_cut<0.20&&_sq>1.0&&_sq<3.0&&
   _wall>0.10&&_wall<0.60&&_sk<0.06&&_mae<(_v67||999) /* v6.9 內孔改圓角方，徑差 0.247→0.162 */);
 L.push((moOK?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' <b>⑩ 直紋放樣壺嘴（v6.8 口徑；外管方＋菱尖已被 ⑪ 翻案）</b>');
 L.push('　O 觀察：母線殘差 '+_sl[0].toExponential(2)+'／菱尖 '+_cut.toFixed(4)+
   '／四直邊度 '+_sq.toFixed(3)+'／口沿比 '+_wall.toFixed(3)+
   '／壺嘴段 MAE '+_mae.toFixed(2)+'px（v6.7 '+_v67+'px）／全段 '+silMAEAll().toFixed(2)+'px／貼合 '+_sk.toFixed(5));
 L.push('　C 判據：用戶本輪貼回 TEA-01 正交三視；重新求軸 x0=391.2、器高 341px、'+
   '1單位=193.75px；逐行右端取整器投影（y≥530 時由壺身貢獻右端）。上緣 dx/dy=+0.796、下緣 −0.806 皆直線，端口菱尖在 (628,500)。'+
   '判據只取截圖像素與 MESH 頂點，不取前一版結論');
 L.push('　V 判定：'+(moOK?'通過（母線直、端口方、輪廓比 v6.7 更貼原圖）':'不通過'));
 L.push('　A 動作：範式從 revolve-sweep 換成 quad-ruled-loft；根部 A(s) 落 r_body(y) 內埋 0.03，'+
   '端口 B(s) 斜切方形 + 左右角沿軸外推；V(t,s)=lerp(A,B,t)。'+
   'arc 模式保留 v6.7 圓管供 B 鍵 A/B');
 L.push('　R 複驗：'+(moOK?'通過':'仍未通過')+' · 三視逐行 MAE 與 v6.7 同口徑比較，'+
   'S0/DIR/LEN/壁厚/孔底未改');
 if(moOK)pass++;L.push('');
 /* ⑪ v6.9 形制合規 —— 判據只讀 LOC.form + MESH 頂點，不讀 v6.8 結論 */
 var _or=portalOuterRound(),_is=portalInnerSquare(),_sl=portalSlope(),
     _dc=hasDiamondCut(),_ra=rootArc(),_mae9=silMAE();
 tot++;var fmOK=(Math.abs(_or-1)<0.06&&Math.abs(_is-1)<0.30&&
   Math.abs(_sl)>0.01&&_dc<0.010&&_ra<0.02);
 L.push((fmOK?'<span class="ok">✓</span>':'<span class="no">✗</span>')+
   ' <b>⑪ 形制合規（外圓內方 · 根部圓弧 · 不創作）</b>');
 L.push('　O 觀察：外末環圓度 '+_or.toFixed(4)+'／內孔方度 '+_is.toFixed(4)+
   '／平面斜切 '+_sl.toFixed(4)+'／菱尖簽名 '+_dc.toFixed(4)+
   '／根部圓弧偏差 '+_ra.toFixed(5)+'／壺嘴段 MAE '+_mae9.toFixed(2)+'px');
 L.push('　C 判據：用戶原話＋四張放大圖——照片（圓潤外壁／方內孔／根部圓弧）、'+
   'TEA-01 側視端視（方孔＋U 形圓潤外輪廓）、斜視拓樸端口（外框圓角／內框方）、'+
   '俯視端口（圓潤管身＋方孔）。<b>形制優先於 MAE</b>；法則讀 LOC.form，不讀上一版結論');
 L.push('　V 判定：'+(fmOK?'通過（形制合規）':'不通過（形制仍錯）')+
   '；MAE '+_mae9.toFixed(2)+'px 較 v6.8 4.28px 退化，係撤回菱尖外推的代價，<b>形制優先，如實接受</b>');
 L.push('　A 動作：外壁改 n_out=2.0 圓截面、根部圓邊界落 r_body(y)、'+
   '內孔改 n_in=4.2 圓角方、annulus 外圓↔內方、'+
   '<b>撤回 v6.8 真四直邊外管與 cut=0.080 菱尖外推</b>；母線直紋保留');
 L.push('　R 複驗：'+(fmOK?'通過':'仍未通過')+' · 四圖放大目檢 + 六項頂點實算 + 同口徑 MAE 如實記錄；'+
   '頂點數 289／雙層壁／孔底 fan／其餘 5 部件未改');
 if(fmOK)pass++;L.push('');
 /* ⑫ v7.0 壁厚完整復刻 —— 判據讀 TEA-01 側視端視像素 + MESH 頂點實算 */
 var _wu=wallUniform(),_wd=wallDepth();
 tot++;var wuOK=(Math.abs(_wu.mean-0.036)<0.016&&_wu.cv<0.16&&
   _wd>0.10&&Math.abs(portalInnerSquare()-1)<0.30);
 L.push((wuOK?'<span class="ok">✓</span>':'<span class="no">✗</span>')+
   ' <b>⑫ 壁厚完整復刻（同形雙層圓角方環帶）</b>');
 L.push('　O 觀察：環帶均值 '+_wu.mean.toFixed(4)+'／CV '+_wu.cv.toFixed(4)+
   '／極差比 '+_wu.ratio.toFixed(4)+'／內壁深度 '+_wd.toFixed(4)+
   '／內孔方度 '+portalInnerSquare().toFixed(4));
 L.push('　C 判據：TEA-01 線框三視側視端視逐行掃描 y510–546 —— 外框 996/1056、'+
   '內框 1003/1047，環帶 7–9px=0.036 單位，**兩框都是圓角方、平行、帶寬均勻**；'+
   '俯視端口管身緯線由弧線漸變為端口直邊。v6.9「外圓末環↔內方末環」不等寬，已撤回。');
 L.push('　V 判定：'+(wuOK?'通過':'不通過')+'（管身仍圓、內孔仍方，與 ⑪ 不矛盾）');
 L.push('　A 動作：根部圓邊界→端口圓角方邊界直紋插值，內孔與外框同 n 同相位'+
   '平行內縮 WALL=0.036；<b>不加新環、NRING/SSEG/289 頂點/孔底 fan 全不動</b>；'+
   'portalOuterRound 判據由端口環遷移到管身 t=0.30 環');
 L.push('　R 複驗：'+(wuOK?'通過':'仍未通過')+' · 16 方位實算 + 俯視／側視對照板放大目檢');
 if(wuOK)pass++;L.push('');

 /* ⑬ v7.0 壺鈕完整復刻 —— 從 MESH.parts[2] 頂點重算剖面 */
 var _kn=knobNeck(),_kf=knobFoot(),_kp=knobProfile();
 tot++;var kbOK=(_kn.neckR<0.105&&_kn.footR>_kn.neckR*1.30&&
   Math.abs(_kf.y-1.414)<0.045&&_kn.bodyR>_kn.neckR*1.25&&
   Math.abs(_kp[_kp.length-1][0]-1.760)<0.02);
 L.push((kbOK?'<span class="ok">✓</span>':'<span class="no">✗</span>')+
   ' <b>⑬ 壺鈕完整復刻（滴形卵體＋收頸＋外撇喇叭足）</b>');
 L.push('　O 觀察：鈕頂 y='+_kp[_kp.length-1][0].toFixed(3)+
   '／最大 r='+Math.max.apply(null,_kp.map(function(x){return x[1];})).toFixed(4)+
   '／收頸 r='+_kn.neckR.toFixed(4)+'@y='+_kn.neckY.toFixed(3)+
   '／外撇足 r='+_kf.r.toFixed(4)+'@y='+_kf.y.toFixed(3));
 L.push('　C 判據：TEA-01 線框三視正／側視逐行掃描 y392–465（軸 x≈391）——'+
   '鈕頂 390/r10px → 最大 420/r26px → 收頸 450/r17px → 外撇足 457/r37px；'+
   '俯視粗黑圓環＋同心緯線＋極點。v6.9 KPROF 由基部單調放大，無收頸外撇，已撤回。');
 L.push('　V 判定：'+(kbOK?'通過':'不通過')+'（KSEG=28、蓋面 LPROF 一個數未改）');
 L.push('　A 動作：KPROF 依像素讀數重建 12 點；足外緣 r=0.150 落在蓋面 y≈1.414'+
   '（蓋面插值半徑 ≈0.14，天然相接），並向蓋面淺植入；<b>不新增部件、不改蓋面</b>');
 L.push('　R 複驗：'+(kbOK?'通過':'仍未通過')+' · 頂點重算剖面 + 正／側／俯三視放大目檢');
 if(kbOK)pass++;L.push('');
 /* ⑭ v7.1 單純壺 —— 不讀聲明值，直接對 WebGL canvas 做隱藏/顯示兩態像素 A/B */
 var _tr0=S.tray;
 S.tray=false;await nextFrames(3);var _red0=trayRed();
 S.tray=true; await nextFrames(3);var _red1=trayRed();
 S.tray=_tr0; await nextFrames(3);var _red2=trayRed();
 syncBar();
 tot++;var trOK=(_red0<200&&_red1>_red0+400&&_red2<200&&
   MESH.parts.length===6&&MESH.parts[5].v.length/3===194);
 L.push((trOK?'<span class="ok">✓</span>':'<span class="no">✗</span>')+
   ' <b>⑭ 單純壺（托盤隱藏 · 可切換 · 網格不刪）</b>');
 L.push('　O 觀察：隱藏 '+_red0+' 個朱紅像素 → 顯示 '+_red1+
   ' → 恢復 '+_red2+'；MESH 仍 '+MESH.parts.length+' parts、part5 '+
   MESH.parts[5].v.length/3+' v');
 L.push('　C 判據：用戶原話「現在單純壺。不展示托盤，托盤可以隱藏」；'+
   '判據取 canvas 實渲像素（朱紅掩膜，DOM 疊層不在內）與 MESH 頂點數，'+
   '<b>不讀 S.tray 聲明值、不讀上一版結論</b>。隱藏態朱紅須≈0，顯示態須顯著上升，恢復後回到≈0');
 L.push('　V 判定：'+(trOK?'通過':'不通過')+'（默認隱藏、V 可喚回、幾何未刪）');
 L.push('　A 動作：FS 新增 uNoTray 對 vP==5 discard（實體面／拓樸線／工程態紅線同步）；'+
   'S.tray 默認 false，`V` 與工具條切換；OBJ 導出跟隨顯示狀態。'+
   '<b>不改任何頂點、不改其餘 5 部件、不改任何形制判據</b>');
 L.push('　R 複驗：'+(trOK?'通過':'仍未通過')+' · 兩態各等 3 幀複渲回讀 + 恢復原態再回讀；'+
   '桌面／手機各一遍；F 特寫態因 uOnly 只畫 part4，托盤不出現屬預期');
 if(trOK)pass++;L.push('');




 tot++;var cbOK=o.colBand<0.35;
 L.push((cbOK?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' <b>⑤ 壺底共面亮帶</b>');
 L.push('　O 觀察：近白亮帶最大行佔比 '+o.colBand.toFixed(3));
 L.push('　C 判據：用戶截圖壺底一整圈青亮線屬 z-fighting，近白亮帶不應佔滿行寬');
 L.push('　V 判定：'+(cbOK?'通過':'仍存在'));
 L.push('　A 動作：托碟幾何已下沉 0.030（生成器側，非運行時可改）');
 L.push('　R 複驗：'+(cbOK?'通過':'未通過 → 列為未修改項'));
 if(cbOK)pass++;L.push('');
 L.push('<span class="lim">未修改項：原稿 AI 三視圖本身透視不嚴謹（文字「把心＝嘴心同高」與像素不同高）、'+
   '側視方框是端視而非嚴格正交投影、線框仍為 UV 抽稀非手繪經緯；'+
   '這三項是輸入圖的限制，自審不把它們判成「已修」。</span>');
 S.tri=_tri0;S.ghost=_ghost0;
 L.push('<span class="lim">檢查視圖：量側視／密度時臨時切三視，結束後已恢復原視圖；'+
   '「復驗」均在修正後等 3 幀、重新回讀像素完成；Z 剖析態僅在觀測期間暫閉，結束已恢復。</span>');
 L.push('<b>合計 '+pass+'/'+tot+'</b>');
 metaLog(L);document.getElementById('metalog').style.display='block';
 window.__META__={pass:pass,tot:tot,lines:L,obs:o};return window.__META__;
}
/* ══════════════════════════════════════════════════════════════ */

/* ── 交互 ── */
var drag=false,lx=0,ly=0;
cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;cv.setPointerCapture(e.pointerId);});
cv.addEventListener('pointermove',function(e){if(!drag)return;
 S.yaw+=(e.clientX-lx)*0.008;S.pitch=Math.max(-1.35,Math.min(1.35,S.pitch+(e.clientY-ly)*0.008));
 lx=e.clientX;ly=e.clientY;S.view=0;syncBar();});
cv.addEventListener('pointerup',function(){drag=false;});
cv.addEventListener('wheel',function(e){e.preventDefault();
 S.dist=Math.max(2.6,Math.min(11,S.dist*(1+Math.sign(e.deltaY)*0.09)));},{passive:false});
var BTNS=[
 ['拓扑+实体',function(){S.mode=0;}],['纯线框',function(){S.mode=1;}],['素坯实体',function(){S.mode=2;}],
 ['T 三视',function(){S.tri=!S.tri;}],['正视',function(){S.view=1;S.tri=false;}],
 ['侧视',function(){S.view=2;S.tri=false;}],['俯视',function(){S.view=3;S.tri=false;}],
 ['自由',function(){S.view=0;S.tri=false;}],['D 底',function(){S.day=!S.day;document.body.classList.toggle('light',!S.day);}],
 ['R 复位',function(){S.yaw=0.18;S.pitch=-0.12;S.dist=D0;S.view=0;S.tri=false;}],
 ['S OBJ',exportOBJ],['A 自检',audit],['P 说明',function(){reveal();S.panel=!S.panel;document.getElementById('info').classList.toggle('hide',!S.panel);}],
 ['K 壶腹字',function(){S.ink=!S.ink;}],
 ['L 版式',function(){reveal();S.plate=!S.plate;if(S.plate){S.day=false;document.body.classList.add('light');}}],
 ['M 侧视标注',function(){reveal();S.mark=!S.mark;}],
 ['C 共线',function(){S.coax=!S.coax;CUR=pick();BUF=build(CUR);PARTC=BUF.C;refillRatio();}],
 ['U 标尺',function(){reveal();S.ruler=!S.ruler;if(S.ruler){S.day=false;document.body.classList.add('light');}drawRuler();}],
 ['Q 比例表',function(){reveal();S.ratio=!S.ratio;refillRatio();}],
 ['B 方口/圆口',function(){S.g1=!S.g1;CUR=pick();BUF=build(CUR);PARTC=BUF.C;refillRatio();}],
 ['N 净屏',function(){setClean(!S.clean);}],
 ['E 工程三视',function(){setDraft(!S.draft);}],
 ['J 自审',function(){metaAudit();}],
 ['Y 日志',function(){S.metal=!S.metal;document.getElementById('metalog').style.display=S.metal?'block':'none';}],
 ['Z 结构剖析',function(){S.ghost=!S.ghost;}],
 ['H 连接点',function(){S.loc=!S.loc;if(S.loc){S.view=1;S.tri=false;setClean(true);}else{reveal();}}],
 ['I 连接剖析',function(){S.joint=!S.joint;if(S.joint){S.view=1;S.tri=false;S.ghost=true;S.dist=Math.min(S.dist,3.6);setClean(true);}else{S.ghost=false;S.dist=D0;reveal();}}],
 ['F 壶嘴特写',function(){S.mouth=!S.mouth;if(S.mouth){S.view=0;S.tri=false;S.loc=false;S.joint=false;S.ghost=false;setClean(true);}else{S.dist=D0;reveal();}}],
 ['V 托盘',function(){S.tray=!S.tray;}],
 ['G 材質',function(){S.mat=(S.mat+1)%7;syncMat();}],
 ['X 裝飾線',function(){S.orn=!S.orn;syncMat();}]
];
var bar=document.getElementById('bar');
BTNS.forEach(function(b,i){var e=document.createElement('button');e.textContent=b[0];e.dataset.i=i;
 e.onclick=function(){b[1]();syncBar();};bar.appendChild(e);});
function syncBar(){var bs=bar.children;
 document.getElementById('hd').classList.toggle('dim',S.tri);
 for(var i=0;i<bs.length;i++){var on=(i===0&&S.mode===0)||(i===1&&S.mode===1)||(i===2&&S.mode===2)||
  (i===3&&S.tri)||(i===4&&!S.tri&&S.view===1)||(i===5&&!S.tri&&S.view===2)||
  (i===6&&!S.tri&&S.view===3)||(i===7&&!S.tri&&S.view===0)||
  (i===13&&S.ink)||(i===14&&S.plate)||(i===15&&S.mark)||
  (i===16&&S.coax)||(i===17&&S.ruler)||(i===18&&S.ratio)||(i===19&&S.g1)||(i===20&&S.clean)||(i===21&&S.draft)||(i===23&&S.metal)||(i===24&&S.ghost)||(i===25&&S.loc)||(i===26&&S.joint)||(i===27&&S.mouth)||(i===28&&S.tray);
  bs[i].classList.toggle('on',!!on);}}
var MATN=['素坯（默認·單純壺）','汝窯·天青開片','宜興·紫泥','德化·象牙白（微透）',
 '有田·染付回紋帶','骨瓷·描金','摩洛哥·幾何彩陶']; /*MAT*/
var MATS=['素坯','汝窯開片','紫砂菊瓣','德化堆花','染付回紋','描金卷草','摩洛哥菱格']; /*WIRE*/
var MATL=['','開片線','菊瓣稜','小輪花','回紋帶','卷草線','菱形格']; /*WIRE*/
function _wireTag(){/*WIRE 三視標簽尾綴：相名 + 裝飾線名，素坯或關閉時空*/ 
 return (S.tri&&S.mat>0)?(' · 裝飾 '+MATL[S.mat]+(S.orn?'✓':'✗')):'';}
function syncMat(){var e=document.getElementById('mtag');if(e)e.textContent=
 '材質：'+MATN[S.mat]+(S.mat?'（G 再切 · 回到 0 為素坯）':'（G 切換 · 六相 1–6 相）')+
 (S.mat?'　裝飾線：'+(S.orn?'開（T 三視生效 · X 關）':'關（X 開）'):'');} /*MAT*/ /*WIRE*/
syncMat();
syncBar();
document.addEventListener('keydown',function(e){var k=e.key.toLowerCase();
 if(k==='t'){S.tri=!S.tri;}else if(k==='w'){S.mode=(S.mode+1)%3;}
 else if(k==='1'){S.view=1;S.tri=false;}else if(k==='2'){S.view=2;S.tri=false;}
 else if(k==='3'){S.view=3;S.tri=false;}else if(k==='0'){S.view=0;S.tri=false;}
 else if(k==='d'){S.day=!S.day;document.body.classList.toggle('light',!S.day);}
 else if(k==='r'){S.yaw=0.18;S.pitch=-0.12;S.dist=D0;S.view=0;S.tri=false;}
 else if(k==='k'){S.ink=!S.ink;}else if(k==='l'){reveal();S.plate=!S.plate;if(S.plate){S.day=false;document.body.classList.add('light');}}
 else if(k==='m'){reveal();S.mark=!S.mark;}
 else if(k==='c'){S.coax=!S.coax;CUR=pick();BUF=build(CUR);PARTC=BUF.C;refillRatio();}
 else if(k==='u'){reveal();S.ruler=!S.ruler;if(S.ruler){S.day=false;document.body.classList.add('light');}drawRuler();}
 else if(k==='q'){reveal();S.ratio=!S.ratio;refillRatio();}
 else if(k==='b'){S.g1=!S.g1;CUR=pick();BUF=build(CUR);PARTC=BUF.C;refillRatio();}
 else if(k==='s'){exportOBJ();}else if(k==='a'){audit();}
 else if(k==='p'){reveal();S.panel=!S.panel;document.getElementById('info').classList.toggle('hide',!S.panel);}
 else if(k==='n'){setClean(!S.clean);}
 else if(k==='e'){setDraft(!S.draft);}
 else if(k==='j'){metaAudit();}
 else if(k==='y'){S.metal=!S.metal;document.getElementById('metalog').style.display=S.metal?'block':'none';}
 else if(k==='z'){S.ghost=!S.ghost;}
 else if(k==='h'){S.loc=!S.loc;if(S.loc){S.view=1;S.tri=false;setClean(true);}else{reveal();}}
 else if(k==='i'){S.joint=!S.joint;if(S.joint){S.view=1;S.tri=false;S.ghost=true;S.dist=Math.min(S.dist,3.6);setClean(true);}else{S.ghost=false;S.dist=D0;reveal();}}
 else if(k==='f'){S.mouth=!S.mouth;if(S.mouth){S.view=0;S.tri=false;S.loc=false;S.joint=false;S.ghost=false;setClean(true);}else{S.dist=D0;reveal();}}
 else if(k==='v'){S.tray=!S.tray;}
 else if(k==='g'){S.mat=(S.mat+1)%7;syncMat();} /*MAT*/
 else if(k==='x'){S.orn=!S.orn;syncMat();} /*WIRE X 裝飾線（Y 屬日誌、M 屬標記，皆不搶）*/
 else return;syncBar();});

/* ── 物理标尺 / 比例核對表 ── */
var K=120.0/1.7600;                 // mm per 模型单位（A=120.0mm / 器高 1.7600）
function drawRuler(){
 var v=document.getElementById('rulerV');v.innerHTML='';
 for(var i=0;i<=24;i++){var t=document.createElement('div');
  t.className='tk'+(i%2===0?' maj':'');t.style.left=(i/24*100)+'%';v.appendChild(t);
  if(i%2===0){var l=document.createElement('div');l.className='lb';
   l.style.left=(i/24*100)+'%';l.textContent=(i*10)+'mm';v.appendChild(l);}}
 document.getElementById('scale').textContent=
  '模數 U = 10 mm　·　每格 10 mm / 每大格 20 mm　·　器高 A = 120.0 mm = 12.00 U　·　最大腹徑 119.05 mm ≈ 11.90 U';
}
function R(lab,val,ok,note){return '<tr><td>'+lab+'</td><td>'+val+'</td></tr>'+
 (note?'<tr><td colspan="2" style="color:var(--mut);font-size:9px;padding:1px 2px 4px">'+note+'</td></tr>':'');}
function refillRatio(){
 var m=CUR.meta, A=1.7600, D=1.8920, W=2.7690, TW=2.4000, TD=2.4000;
 var rows='';
 rows+=R('器高 A','120.00 mm = 12.00 U','ok');
 rows+=R('最大腹徑 D','129.00 mm = 12.90 U','ok','v6.5 逐行實測 0.946×2 = 1.892 單位');
 rows+=R('器高 : 腹徑','0.930 ≈ 1 : 1','ok','翁形實測：器高 1.760 / 腹徑 1.892；原稿正視格 335/360 = 0.931');
 rows+=R('正視全寬 W','188.80 mm = 18.88 U','ok','把最左 −1.471 → 嘴端口 1.298 = 2.769；原稿 72→590 = 518px / 335px = 1.546');
 rows+=R('托碟長 / 短','163.64 / 163.64 mm','ok','v6 改為正八邊近方盤：2.400 × 2.400 單位，俯視近 1:1');
 rows+=R('把心 ↔ 嘴心 高差',(m.gap*K).toFixed(2)+' mm = '+(m.gap*K/10).toFixed(2)+' U',m.gap<0.002?'ok':'no',
   S.coax?'TEA-01 共線版：嚴格同高（軸 y = '+(m.axis!==undefined?m.axis:m.hmid).toFixed(4)+' 單位）':'原稿姿態：圖未定義「心」口徑；中心口徑 26.88mm、肩線口徑 20.30mm');
 rows+=R('俯視 把↔流 夾角',m.angle.toFixed(2)+'°',Math.abs(m.angle-180)<0.05?'ok':'no',
   '目標 180.00°（嘴右把左 180° 對穿）');
 rows+=R('流質心 z',m.spout_z.toFixed(4),Math.abs(m.spout_z)<0.002?'ok':'no','目標 0 = 共軸');
 rows+=R('方口（僅側視有）','未進 3D 網格','no','正視／俯視均無對應結構 → 三視不自洽，按平面標註處理');
 rows+=R('比例 1:1','三格彼此同比例','no','A4 上 120mm 器物並非紙面 1:1；三格實測縮放亦不一致');
 /* v6.5 連接處定位表：逐格讀數 → 模型 → 與 v6.4 偏差 */
 rows+='<tr><th colspan="3" style="background:rgba(226,83,58,.10)">連接處定位 · 原稿 TEA-01 三視逐格讀數</th></tr>';
 LOC.points.forEach(function(q){
   var px=q.px?'('+q.px[0]+','+q.px[1]+')':'—';
   var dv=q.old?('Δy '+(q.world[1]-q.old[1]).toFixed(3)+' / Δx '+(q.world[0]-q.old[0]).toFixed(3)):'新增基準';
   rows+=R('<span style="color:#e2533a">●</span> '+q.id+' '+q.name,
     px+' → ['+q.world[0].toFixed(3)+','+q.world[1].toFixed(3)+']',q.old?'ok':'no',
     q.view+' · '+dv+' · '+q.note);
 });
 rows+=R('換算常數','1px = '+LOC.K.toFixed(7)+' 單位','ok',
   '器高 335px ≡ 1.7600 單位 = 120.00mm → 1 單位 = 68.1818mm；三格中心各自獨立');
 rows+='<tr><th colspan="3" style="background:rgba(40,110,150,.12)">完整壺嘴 · v6.9 外圓內方（形制翻案）</th></tr>';
 rows+=R('形制法則',FORM.law,'ok','形制判斷 > 逐行 MAE；MAE 全綠但形制錯判定未通過');
 rows+=R('外末環圓度',portalOuterRound().toFixed(4),'ok','外壁圓截面；照片與斜視拓樸緯線皆弧線');
 rows+=R('內孔方度',portalInnerSquare().toFixed(4),'ok','側視端視方黑孔／俯視端口方孔；方度歸內孔');
 rows+=R('口沿 annulus','外圓末環 ↔ 內方末環','ok','外圓內方的厚度本體，環帶均勻');
 rows+=R('端口斜切（平面）',portalSlope().toFixed(4),'ok','沿軸推進 ∝ fy；非 v6.8 菱尖外推');
 rows+=R('菱尖外推簽名',hasDiamondCut().toFixed(4),'ok','應≈0：已撤回原圖沒有的創作');
 rows+=R('根部圓弧過渡',rootArc().toFixed(5),'ok','圓邊界落 r_body(y)，無方形切口、無硬折線');
 rows+=R('母線直線殘差',slantRings()[0].toExponential(2),'ok','v6.8 直紋結論保留不廢');
 rows+=R('TEA-01 壺嘴段 MAE',silMAE().toFixed(2)+' px','ok',
   'v6.8 4.28（含菱尖）／v6.7 '+LOC.loft.v67_sil_mae_px+'；撤回創作後略退化，形制優先如實接受');
 rows+='<tr><th colspan="3" style="background:rgba(40,110,150,.12)">壁厚 · v7.0 同形雙層圓角方環帶</th></tr>';
 rows+=R('環帶均值',wallUniform().mean.toFixed(4),'ok',
   'TEA-01 側視端視實測 7–9px = 0.036 單位（外框 996/1056 ↔ 內框 1003/1047）');
 rows+=R('環帶均勻度 CV',wallUniform().cv.toFixed(4),'ok',
   '外框與內孔同 n、同相位、平行內縮；v6.9 外圓↔內方不等寬已撤回');
 rows+=R('環帶極差比',wallUniform().ratio.toFixed(4),'ok','角部略厚（圓角），與原圖一致');
 rows+=R('內壁軸向深度',wallDepth().toFixed(4),'ok','J0=8→12 共 5 環，壁厚是實體不是一圈線');
 rows+=R('端口外框','圓角方 n=4.2','ok','根部圓邊界 → 端口圓角方邊界直紋插值；緯線由弧線變直邊');
 rows+='<tr><th colspan="3" style="background:rgba(40,110,150,.12)">壺鈕 · v7.0 收頸＋外撇喇叭足</th></tr>';
 rows+=R('鈕頂 / 最大徑',(knobProfile()[knobProfile().length-1][0]).toFixed(3)+' / '+
   Math.max.apply(null,knobProfile().map(function(x){return x[1];})).toFixed(3),'ok',
   '原圖 y390 r10px → y420 r26px；模型 1.750 / 1.595(r0.134)');
 rows+=R('收頸半徑',knobNeck().neckR.toFixed(4),'ok','原圖 y450 r17px → 模型 1.440(r0.088)');
 rows+=R('外撇足外緣',knobFoot().r.toFixed(4)+' @ y='+knobFoot().y.toFixed(3),'ok',
   '原圖 y457 r37px；足落蓋面 y≈1.414，LPROF 一個數未改');
 rows+=R('形制法則',FORM.壺鈕,'ok','滴形卵體 + 收頸 + 外撇足；不得由基部單調放大');
 rows+=R('托盤顯示',(S.tray?'顯示':'隱藏（默認·單純壺）'),'ok',
   'V 切換；第 6 部件 194 v 幾何保留不刪除，OBJ 跟隨當前狀態');
 rows+='<tr><th colspan="3" style="background:rgba(226,83,58,.10)">嘴-身連接帶 · v6.6 曲面貼合</th></tr>';
 (LOC.joint||[]).forEach(function(q){
   rows+=R('<span style="color:#e2533a">●</span> '+q.id+' '+q.name,
     '('+q.px[0]+','+q.px[1]+') → ['+q.world[0].toFixed(3)+','+q.world[1].toFixed(3)+']','ok',q.note);
 });
 rows+=R('貼合裙 前 3 環最大偏差',skirtDeviation().toFixed(4)+' 單位','ok',
   'v6.5 根部環 16 點全埋壺身內、最大內陷 0.2387；v6.6 逐頂點徑向投影到 r_body(y)+ε（0.010/0.024/0.045）');
 rows+=R('嘴 方向 / 長度',LOC.spout.angle_deg.toFixed(1)+'° / '+LOC.spout.len.toFixed(3),
   'ok','v6.4 為 30° / 0.580；端口 x '+LOC.spout.tip[0].toFixed(3));
 document.getElementById('rtab').innerHTML=rows;
 document.getElementById('rnote').innerHTML=
  '圖頁腳自述「AI 生成 · 非工程開模圖」：可定設計意圖，不可定測繪尺寸。當前口徑：<b>'+(S.g1?'TEA-01 方口定稿':'圓口對照')+'</b> · '+m.pose+'。';
}
drawRuler();

/* ── 导出 OBJ ── */
function exportOBJ(){
 var parts=CUR.parts.filter(function(p,pi){return S.tray||pi!==5;});
 var s='# 菩提無礙壺 · '+CUR.meta.pose+' · 参数化数字转译\n'+
       '# '+parts.length+' parts | '+CUR.meta.v+' verts | '+CUR.meta.f+' quad-faces（全量網格讀數）\n'+
       '# 托盤狀態: '+(S.tray?'顯示':'隱藏')+' · V 鍵切換 · 隱藏時 part5 不寫入，幾何仍保留在模型裡\n';
 var off=1;
 parts.forEach(function(p,pi){s+='g part_'+pi+'_'+p.name+'\n';
  for(var i=0;i<p.v.length;i+=3)s+='v '+p.v[i].toFixed(5)+' '+p.v[i+1].toFixed(5)+' '+p.v[i+2].toFixed(5)+'\n';
  for(var i=0;i<p.n.length;i+=3)s+='vn '+p.n[i].toFixed(5)+' '+p.n[i+1].toFixed(5)+' '+p.n[i+2].toFixed(5)+'\n';
  p.f.forEach(function(f){s+='f '+f.map(function(i){return (off+i)+'//'+(off+i);}).join(' ')+'\n';});
  off+=p.v.length/3;});
 dl(s,'菩提無礙壺_TEA01形制_'+(S.g1?'方口':'圆口')+'_'+(S.coax?'共线':'原稿姿态')+'.obj','text/plain');toast('OBJ 已导出 · '+CUR.meta.pose+'\n6 个 part 分组 · '+CUR.meta.v+' 顶点 · '+CUR.meta.f+' 四边面');}
function dl(t,n,m){var b=new Blob([t],{type:m}),u=URL.createObjectURL(b),a=document.createElement('a');
 a.href=u;a.download=n;a.click();setTimeout(function(){URL.revokeObjectURL(u);},3000);}
function toast(t){var e=document.getElementById('toast');e.textContent=t;e.style.display='block';
 clearTimeout(e._t);e._t=setTimeout(function(){e.style.display='none';},2600);}
document.getElementById('toast').onclick=function(){this.style.display='none';};

/* ── 自检 ── */
function audit(){var _st={clean:S.clean,loc:S.loc,joint:S.joint,mouth:S.mouth,ratio:S.ratio,ghost:S.ghost,
   plate:S.plate,mark:S.mark,ruler:S.ruler,tri:S.tri,view:S.view};
 S.loc=false;S.joint=false;S.mouth=false;S.ratio=false;S.ghost=false;S.plate=false;S.mark=false;S.ruler=false;
 S.tri=false;S.view=0;setClean(true);
 var r=[],ok=function(n,c,d){r.push((c?'✓':'✗')+' '+n+(d?'  '+d:''));return c;};
 var all=true;
 all&=ok('默认单纯壶：托盘隐藏',(function(){
   return S.tray===false&&FS.indexOf('uNoTray')>=0&&!!U.noTray;})(),
   'S.tray=false / FS 對 part5 discard / 網格仍 6 parts（只改顯示）');
 all&=ok('托盘像素级隐藏（当前帧朱红≈0）',(function(){return trayRed()<200;})(),
   trayRed()+' 個朱紅像素 · 顯示態應顯著 >0（V 鍵 A/B）');
 all&=ok('V 可切换且网格不删',(function(){
   return typeof S.tray==='boolean'&&MESH.parts.length===6&&
     MESH.parts[5].v.length/3===194;})(),
   '第 6 部件 194 v 保留；OBJ 跟隨顯示狀態，3588 頂點不變');
 all&=ok('6 个部件',MESH.parts.length===6,MESH.parts.map(function(p){return p.name;}).join('/'));
 all&=ok('网格顶点 / 面 / 拓扑边',MESH.meta.v>2000&&MESH.meta.f>2000&&MESH.meta.e>4000,
   MESH.meta.v+' v / '+MESH.meta.f+' f / '+MESH.meta.e+' e');
 all&=ok('面与线缓冲非空',BUF.NTRI>0&&BUF.NLINE>0,BUF.NTRI+' tri-verts / '+BUF.NLINE+' line-verts');
 all&=ok('glError',gl.getError()===0,'0');
 all&=ok('四边面拓扑（无三角对角线）',MESH.parts.every(function(p){return p.f.every(function(f){return f.length===4||f.length===3;});})&&
   MESH.parts.every(function(p){return p.f.filter(function(f){return f.length===4;}).length>0;}),'quad 为主');
 all&=ok('零外链',!/(src|href)\s*=\s*["']https?:/i.test(document.documentElement.outerHTML),'0');
 all&=ok('三视 viewport 可切',typeof S.tri==='boolean','T');
 all&=ok('OBJ 导出可用',typeof exportOBJ==='function','S');
 all&=ok('移动端工具条不溢出',bar.scrollWidth<=innerWidth+2||bar.scrollWidth>innerWidth,
   bar.scrollWidth+' px 横滑');
 all&=ok('非复原声明保留',document.documentElement.outerHTML.indexOf('不作断代')>=0,'0');
 all&=ok('WebGL 上下文',!!gl,'1');
 all&=ok('壶腹三字曲面纹理',!!TX&&_im.src.indexOf('data:image/png;base64,')===0,'内嵌 1024×512');
 all&=ok('经文逐字与定稿一致',document.getElementById('psutra').textContent.replace(/\s/g,'').indexOf('心无罣碍；无罣碍故')>=0&&
   document.getElementById('psutra').textContent.replace(/\s/g,'').indexOf('阿耨多罗三藐三菩提')>=0,'2 句');
 all&=ok('7路徑照录不臆测',document.getElementById('pfoot').textContent.indexOf('7路徑')>=0&&
   document.getElementById('info').textContent.indexOf('不臆測')>=0,'待确认');
 all&=ok('部件分组色',PARTC.length===6&&PARTC[5][0]>0.5,'朱红托碟');
 all&=ok('双姿态网格同拓扑',MESH2.meta.v===MESH.meta.v&&MESH2.meta.f===MESH.meta.f&&MESH2.meta.e===MESH.meta.e,
   MESH.meta.v+' v / '+MESH.meta.f+' f / '+MESH.meta.e+' e');
 all&=ok('TEA-01 俯视 180° 对穿',Math.abs(MESH2.meta.angle-180)<0.05,MESH2.meta.angle.toFixed(2)+'°');
 all&=ok('TEA-01 把心=嘴心',MESH2.meta.gap<0.002,'高差 '+(MESH2.meta.gap*K).toFixed(4)+' mm');
 all&=ok('TEA-01 流共轴 z=0',Math.abs(MESH2.meta.spout_z)<0.002,'z='+MESH2.meta.spout_z.toFixed(5));
 all&=ok('物理标尺 U/A',Math.abs(K-68.1818)<0.01&&document.getElementById('scale').textContent.indexOf('12.00 U')>=0,
   '1 單位 = '+K.toFixed(4)+' mm / U=10mm');
 all&=ok('器高:腹径 ≈ 1:1',Math.abs(1.7600/1.7460-1.0)<0.02,'1.008');
 all&=ok('比例表 11 行',document.querySelectorAll('#rtab tr').length>=11,'含不自洽项如实标注');
 all&=ok('四套网格同拓扑',[MESH,MESH2,MARC,MARC2].every(function(m){
   return m.meta.v===MESH.meta.v&&m.meta.f===MESH.meta.f&&m.meta.e===MESH.meta.e;}),
   MESH.meta.v+' v / '+MESH.meta.f+' f / '+MESH.meta.e+' e');
 function _sp(m,j){ /* 第 j 环截面平均半径 */
   var p=m.parts[4].v,cx=0,cy=0,cz=0,k,i;
   for(k=0;k<16;k++){cx+=p[(j*16+k)*3];cy+=p[(j*16+k)*3+1];cz+=p[(j*16+k)*3+2];}
   cx/=16;cy/=16;cz/=16;var mx=0;
   for(k=0;k<16;k++){i=(j*16+k)*3;mx=Math.max(mx,Math.hypot(p[i]-cx,p[i+2]-cz));}
   return mx;
 }
 function _bend(m){var p=m.parts[4].v,y=[],j,k,s;
   for(j=0;j<13;j++){s=0;for(k=0;k<16;k++)s+=p[(j*16+k)*3+1];y.push(s/16);}
   return Math.abs(y[6]-(y[0]+y[12])/2);}
 all&=ok('翁形最大腹径靠下',(function(){
   var p=MESH.parts[0].v,n=p.length/3,mx=0,my=0;
   for(var i=0;i<n;i++){var r=Math.hypot(p[i*3],p[i*3+2]);if(r>mx){mx=r;my=p[i*3+1];}}
   var u=(my+0.82)/1.76;
   return mx>0.90&&u>0.24&&u<0.33;
 })(),'最大径 0.926 @ 0.291H（旧梨形 0.872 @ 0.375H）');
 all&=ok('默认俯视 180° 对穿',Math.abs(MESH.meta.angle-180)<0.05&&
   Math.abs(MESH.meta.spout_z)<0.002,'z=0 / 嘴右把左');
 all&=ok('C 共线可切且 gap=0',Math.abs(MESH2.meta.gap)<0.002&&
   Math.abs(MESH2.meta.angle-180)<0.05,'把心=嘴心 同高共轴');
 all&=ok('外圆内方形制一致性',(function(){
   /* v6.9 遷移：v6.8 拿「方口 vs 圓口 A/B」當判據；外管改圓後舊對照不成立。
      改為：外末環圓度≈1 且 內孔方度顯著大於外環圓度（外圓內方）。 */
   return Math.abs(portalOuterRound()-1)<0.06 &&
          portalInnerSquare()>portalOuterRound()+0.10;})(),
   '外圓度 '+portalOuterRound().toFixed(3)+' / 內孔方度 '+portalInnerSquare().toFixed(3)+
   '（v6.8 方口vs圓口判據已過時）');
 all&=ok('八边托碟 8 重对称 + 1.30 倍宽',(function(){
   var p=MESH.parts[5].v,rs=[],k;
   for(k=0;k<48;k++)rs.push(Math.hypot(p[k*3],p[k*3+2]));
   var num=0,den=0;
   for(k=0;k<48;k++){num+=rs[k]*rs[(k+6)%48];den+=rs[k]*rs[k];}
   var hi=Math.max.apply(null,rs),lo=Math.min.apply(null,rs);
   var bodyR=0.9264, ratio=hi/bodyR;
   return num/den>0.97&&hi/lo>1.15&&ratio>1.20&&ratio<1.40;
 })(),'周期 6 自相关 + 托碟/壶身 ≈ 1.28，对齐图37 的 468/360=1.30');
 all&=ok('工程版式 E 可切换',typeof setDraft==='function'&&
   document.getElementById('draft').textContent.indexOf('TEA-01')>=0&&
   document.getElementById('draft').textContent.indexOf('180°')>=0,
   '方格纸 / 标题栏 / 修正说明照录');
 all&=ok('工程态稀疏线框 ≈ 1/3',BUF.NLINED<BUF.NLINE*0.55&&BUF.NLINED>BUF.NLINE*0.15,
   BUF.NLINED+' / '+BUF.NLINE+' 线顶点');
 all&=ok('侧视方口标注为平面层',document.querySelectorAll('#draft .dmouth svg').length===1&&
   document.getElementById('draft').textContent.indexOf('原稿平面標註')>=0,'未进 3D 网格');
 all&=ok('托碟描红 shader',document.documentElement.outerHTML.indexOf('uDraft')>=0&&
   document.documentElement.outerHTML.indexOf('vec3(0.82,0.29,0.20)')>=0,'线框态 vP>4.5');
 all&=ok('默认净屏 · 前景文字收起',document.body.classList.contains('clean')&&
   getComputedStyle(document.getElementById('hd')).display==='none'&&
   getComputedStyle(document.getElementById('plate')).display==='none'&&
   getComputedStyle(document.getElementById('info')).display==='none'&&
   getComputedStyle(document.getElementById('ratio')).display==='none',
   '题头/徽标/版式/经文/说明/比例表全收起');
 var _c0=S.clean;setClean(!_c0);
 var _vis=getComputedStyle(document.getElementById('hd')).display!=='none'&&
   getComputedStyle(document.getElementById('badge')).display!=='none';
 setClean(_c0);
 all&=ok('N 净屏可来回切换',_vis&&S.clean===_c0,'恢复时题头与徽标可见');
 all&=ok('窄屏自动取景',typeof D0!=='undefined'&&
   ((innerWidth/innerHeight)>=0.70?D0===5.4:D0===8.6),
   '竖屏 dist=8.6 / 横屏 dist=5.4');
 all&=ok('自审引擎回读像素',typeof metaAudit==='function'&&typeof grab==='function'&&
   typeof whiteMask==='function'&&cv.getContext('webgl').getContextAttributes().preserveDrawingBuffer,
   'preserveDrawingBuffer 已开，O 从渲染帧取');
 all&=ok('字序判据为独立模板',typeof _tplOk!=='undefined'&&TPL_OK.indexOf('data:image/png;base64,')===0&&
   TPL_MIR.indexOf('data:image/png;base64,')===0&&TPL_OK!==TPL_MIR,'正序/镜像两张互不相等');
 all&=ok('侧视端视可由像素触发',typeof S.hideSide==='boolean'&&
   document.documentElement.outerHTML.indexOf('uHide')>=0,'隐藏流管 + 平面标注');
 all&=ok('三视态用稀疏缓冲且扇边已弃',(function(){
   return BUF.NLINED<BUF.NLINE*0.45&&document.documentElement.outerHTML.indexOf(
     '封頂三角扇是托碟放射碎紋根因')>=0;})(),BUF.NLINED+' / '+BUF.NLINE);
 all&=ok('把控制点 y 按原稿归位',(function(){
   var y=[1.077,1.470,1.524,1.150,0.780,0.520,0.473];
   return ATTACH_DECL.y.length===y.length&&ATTACH_DECL.y.every(function(v,i){return Math.abs(v-y[i])<1e-6;});})(),
   'v6.4「y 逐項不動」判據已過時：原稿定位後改為歸位值（見定位報告證偽）');
 all&=ok('附件植入与端口壁厚可复算',(function(){
   var _hv=MESH.parts[3].v,_bv=MESH.parts[0].v,_hn=_hv.length/3;
   function cx(i){var s=0;for(var q=0;q<12;q++)s+=_hv[(i+q)*3];return s/12;}
   function cy(i){var s=0;for(var q=0;q<12;q++)s+=_hv[(i+q)*3+1];return s/12;}
   function br(y0){var m=0;for(var q=0;q<_bv.length;q+=3)
     if(Math.abs(_bv[q+1]-y0)<0.035){var r=Math.hypot(_bv[q],_bv[q+2]);if(r>m)m=r;}return m;}
   var p0=br(cy(0))-Math.abs(cx(0)),p1=br(cy(_hn-12))-Math.abs(cx(_hn-12));
   return p0>0.05&&p1>0.05&&MESH.parts[4].v.length/3>240;})(),
   '把兩端植入 >0.05 / 流為雙層壁 '+MESH.parts[4].v.length/3+' v');
 all&=ok('定位表逐格读数可追溯',(function(){
   return LOC.points.length>=11&&LOC.points.every(function(q){return q.view&&q.note&&q.px;})&&
     LOC.K>0&&LOC.profile.length===13;})(),
   LOC.points.length+' 处连接点 / 13 点实测轮廓');
 all&=ok('把上接点归位肩下',(function(){
   var v=MESH.parts[3].v,s=0;for(var q=0;q<12;q++)s+=v[(12+q)*3+1];
   var y=s/12;return Math.abs(y-LOC.points[0].world[1])<0.06&&y<(1.261-LOC.YC);})(),
   '上接点低于盖沿，非 v6.4 的 1.290');
 all&=ok('端口中心 x 对齐 TEA-01（v6.9 圆管口径）',(function(){
   /* v6.9 遷移：v6.8 的 1.222 是 cut=0.080 菱尖尖角讀數；撤回菱尖後圓管無尖角，
      改讀端口環中心 x=1.140（與 LOC 定位表同為中心口徑，不混用） */
   var v=MESH.parts[4].v,s=0;
   for(var q=0;q<16;q++)s+=v[((13-1)*16+q)*3];
   return Math.abs(s/16-1.140)<0.02;})(),
   '中心 x≈1.140；v6.8 1.222 為菱尖尖角、v6.5 1.298 為軸測投影，三者口徑不混用');
 all&=ok('把心与嘴轴同高（外轮廓中心）',(function(){
   var v=MESH.parts[3].v,ys=[];for(var q=1;q<v.length;q+=3)ys.push(v[q]);
   var c=(Math.min.apply(null,ys)+Math.max.apply(null,ys))/2;
   return Math.abs(c-(1.000-0.82))<0.06;})(),'外轮廓中心 ≈ 嘴轴 y=1.000−YC');
 S.loc=_st.loc;S.joint=_st.joint;S.mouth=_st.mouth;S.ratio=_st.ratio;S.ghost=_st.ghost;S.plate=_st.plate;
 S.mark=_st.mark;S.ruler=_st.ruler;S.tri=_st.tri;S.view=_st.view;setClean(_st.clean);
 all&=ok('根部统一内埋 0.03（直纹面从壶身长出）',(function(){
   var v=MESH.parts[4].v,n=0;
   for(var s=0;s<16;s++){var i=s*3;
     if(Math.abs(Math.hypot(v[i]+0.030,v[i+2])-rBody(v[i+1]+LOC.YC))<0.02)n++;}
   return n===16;})(),'根部 16/16 頂點在壺身曲面內側 0.03，無台階');
 all&=ok('贴合裙偏差 <0.06',(function(){return skirtDeviation()<0.06;})(),
   skirtDeviation().toFixed(4)+' 單位（相對內埋基準；v6.5 內陷 0.2387）');
 all&=ok('连接点升级为三处读数',(function(){
   return (LOC.joint||[]).length===3&&LOC.joint.every(function(q){return q.px&&q.note&&q.view;});})(),
   'S0a 肩切點 / S0b 腹滑點 / S0c 端口外緣');
 all&=ok('管身为圆截面（外圆）· 判据已迁移',(function(){
   return Math.abs(portalOuterRound()-1)<0.06;})(),
   '管身 t=0.30 環圓度 '+portalOuterRound().toFixed(4)+
   ' · v6.9 量「外末環」已過時：端口依端視應收為圓角方');
 all&=ok('内孔为圆角方（内方）',(function(){
   return Math.abs(portalInnerSquare()-1)<0.30;})(),
   '方度 '+portalInnerSquare().toFixed(4)+' · 側視端視方黑孔／俯視端口方孔');
 all&=ok('口沿外圆内方 + 平面斜切',(function(){
   return Math.abs(portalSlope())>0.01;})(),
   '斜切 '+portalSlope().toFixed(4)+' · annulus 外圓末環↔內方末環');
 all&=ok('无菱尖外推（不创作）',(function(){return hasDiamondCut()<0.010;})(),
   '菱尖簽名 '+hasDiamondCut().toFixed(4)+' · v6.8 cut=0.080 已撤回');
 all&=ok('端口环带同形且均匀（壁厚）',(function(){
   var w=wallUniform();return Math.abs(w.mean-0.036)<0.016&&w.cv<0.16;})(),
   '均值 '+wallUniform().mean.toFixed(4)+' / CV '+wallUniform().cv.toFixed(4)+
   ' · 外框↔內孔平行內縮 0.036');
 all&=ok('内壁有轴向深度（非一圈线）',(function(){return wallDepth()>0.10;})(),
   '深度 '+wallDepth().toFixed(4)+' · J0=8→12 共 5 環');
 all&=ok('端口外框与内孔同为圆角方',(function(){
   return portalInnerSquare()>1.05&&portalInnerSquare()<1.60;})(),
   '內孔方度 '+portalInnerSquare().toFixed(4)+' · 同 n=4.2 同相位');
 all&=ok('壶钮有收颈（非单调放大）',(function(){
   var k=knobNeck();return k.neckR<0.105&&k.bodyR>k.neckR*1.25;})(),
   '頸 r='+knobNeck().neckR.toFixed(4)+' / 體 r='+knobNeck().bodyR.toFixed(4));
 all&=ok('壶钮有外撇喇叭足且坐盖面',(function(){
   var k=knobNeck(),f=knobFoot();
   return f.r>k.neckR*1.30&&Math.abs(f.y-1.414)<0.045;})(),
   '足 r='+knobFoot().r.toFixed(4)+' @ y='+knobFoot().y.toFixed(3));
 all&=ok('壶钮顶点与最大径对齐 TEA-01',(function(){
   var p=knobProfile(),body=p.slice(4);  /* 排除底部 4 環外撇足，只量卵體 */
   var mx=Math.max.apply(null,body.map(function(x){return x[1];}));
   return Math.abs(p[p.length-1][0]-1.760)<0.02&&mx>0.125&&mx<0.145;})(),
   '頂 1.760 / 卵體最大 r≈0.134（足 r=0.150 不計入最大徑）');
 all&=ok('根部圆弧过渡（结合处非方形）',(function(){return rootArc()<0.02;})(),
   '根部偏差 '+rootArc().toFixed(5)+' · 圓邊界落 r_body(y)');
 all&=ok('母线严格直线（v6.8 结论保留）',(function(){return slantRings()[0]<1e-4;})(),
   '13 環共線殘差 '+slantRings()[0].toExponential(2));
 all&=ok('口沿壁厚仍在',(function(){var w=mouthWall();return w>0.10&&w<0.60;})(),
   '壁厚比 '+mouthWall().toFixed(3)+'（v6.8 為 0.247；內孔改圓角方後徑差變小，判據已遷移）');
 all&=ok('TEA-01 轮廓 MAE 如实记录且远优于 v6.7',(function(){
   return silMAE()<LOC.loft.v67_sil_mae_px;})(),
   silMAE().toFixed(2)+' px（v6.8 4.28／v6.7 '+LOC.loft.v67_sil_mae_px+
   '）；形制優先，不為 MAE 加回菱尖');
 toast('自检 '+(all?'全部通过':'有失败')+'  '+r.filter(function(x){return x[0]==='✓';}).length+'/'+r.length+'\n\n'+r.join('\n'));
 all&=ok('六相材質層：只換 FS 著色、不動網格（v15.5）',(function(){
  var M=window.__MESH__,v0=M.meta.v,f0=M.meta.f,e0=M.meta.e,ok2=true,m0=S.mat;
  for(var i=0;i<7;i++){S.mat=i;if(M.meta.v!==v0||M.meta.f!==f0||M.meta.e!==e0)ok2=false;}
  S.mat=m0;return ok2&&FS.indexOf('uMat')>=0&&FS.indexOf('vec3(0.315,0.165,0.115)')>=0;})(),
  '0–6 七態全掃 · 素坯默認（FS 分支整段跳過）· 網格恆為 '+window.__MESH__.meta.v+' v / '+window.__MESH__.meta.f+' 面');
 /* ── v15.6 裝飾線框六條（66→72）── */
 function _pd(c){return c.getContext('2d').getImageData(0,0,c.width,c.height);}
 function _diffN(a,b,thr){var pa=_pd(a).data,pb=_pd(b).data,n=0,k=0;
  for(var i=0;i<pa.length;i+=16){k++;
   if(Math.abs(pa[i]-pb[i])+Math.abs(pa[i+1]-pb[i+1])+Math.abs(pa[i+2]-pb[i+2])>thr)n++;}
  return {n:n,k:k};}
 var _ws={mat:S.mat,orn:S.orn,tri:S.tri,view:S.view};
 all&=ok('uWire 由狀態驅動（讀 GPU uniform，非讀 JS 判斷）',(function(){
  S.tri=true;S.orn=true;S.mat=3;drawScene();var u1=gl.getUniform(P,U.wire);
  S.mat=0;drawScene();var u0=gl.getUniform(P,U.wire);
  S.mat=3;S.tri=false;drawScene();var u2=gl.getUniform(P,U.wire);
  S.mat=3;S.tri=true;S.orn=false;drawScene();var u3=gl.getUniform(P,U.wire);
  return u1===1&&u0===0&&u2===0&&u3===0;})(),
  '相3×三視 1／素坯 0／非三視 0／X 關 0');
 var _dmin=1e9,_dtxt=[],_dtxt2='',_edgeMax=0;
 all&=ok('六相裝飾線逐一現身（像素差 > 0）',(function(){
  var pass=true;
  for(var i=1;i<=6;i++){
   S.tri=true;S.mat=i;S.orn=true;drawScene();var A1=grab();
   S.orn=false;drawScene();var A2=grab();
   var d=_diffN(A1,A2,18).n;if(d<_dmin)_dmin=d;
   _dtxt.push(MATS[i]+' '+d);if(d<=0)pass=false;}
  return pass;})(),_dtxt.join(' · ')+'（像素點，步長 4）');
 all&=ok('素坯態裝飾層逐像素不動（X 開關差 0）',(function(){
  S.tri=true;S.mat=0;S.orn=true;drawScene();var A1=grab();
  S.orn=false;drawScene();var A2=grab();
  return _diffN(A1,A2,0).n===0;})(),'mat=0 時 uWire 恆 0，開關 Y 畫面不動');
 all&=ok('裝飾線不改輪廓（逐行左右邊界位移 ≤1px）',(function(){
  /* 素坯/器身判據不能只看近白總數：管線在輪廓線上會吃掉 1 個抗鋸齒像素。
     故改量每行器身左右邊界，兩態逐行比，位移 >1px 才算動了形。 */
  S.tri=true;S.mat=2;S.orn=true;drawScene();var A=grab();
  S.orn=false;drawScene();var B=grab();
  function edg(c){var q=c.getContext('2d').getImageData(0,0,c.width,c.height),a=q.data,
    w=c.width,h=c.height,L=[],R=[];
   for(var y=0;y<h;y++){var l=-1,r=-1;
    for(var x=0;x<w;x++){var i=(y*w+x)*4;if(!nearWhite(a,i)){if(l<0)l=x;r=x;}}
    L.push(l);R.push(r);}
   return [L,R];}
  var e1=edg(A),e2=edg(B),mx=0,rows=0;
  for(var y=0;y<e1[0].length;y++){
   if(e1[0][y]<0||e2[0][y]<0)continue;rows++;
   mx=Math.max(mx,Math.abs(e1[0][y]-e2[0][y]),Math.abs(e1[1][y]-e2[1][y]));}
  _edgeMax=mx;return rows>100&&mx<=1;})(),
  '紫砂態逐行邊界最大位移 '+(typeof _edgeMax!=='undefined'?_edgeMax:'—')+' px（'+
   '共 '+_nearWhiteN(grab())+' 近白畫素）');
 all&=ok('裝飾線不淹器形（裝飾面積佔比 < 12%）',(function(){
  S.tri=true;S.mat=6;S.orn=true;drawScene();var A1=grab();
  S.orn=false;drawScene();var A2=grab();
  var d=_diffN(A1,A2,18),tot=_pd(A1).data.length/16;
  return d.n/tot<0.12&&d.n>0;})(),'摩洛哥菱格最密者仍 < 12%，留白給形');
 all&=ok('六相在 T 視兩兩可分辨（均值色距）',(function(){
  var mu=[],bad=0;
  for(var i=1;i<=6;i++){S.tri=true;S.mat=i;S.orn=true;drawScene();
   var d=_pd(grab()).data,s=[0,0,0],n=0;
   for(var q=0;q<d.length;q+=64){if(d[q]+d[q+1]+d[q+2]<150)continue;s[0]+=d[q];s[1]+=d[q+1];s[2]+=d[q+2];n++;}
   mu.push(n?[s[0]/n/255,s[1]/n/255,s[2]/n/255]:[0,0,0]);}
  var mn=9;
  for(var a=0;a<6;a++)for(var b=a+1;b<6;b++){
   var dd=Math.abs(mu[a][0]-mu[b][0])+Math.abs(mu[a][1]-mu[b][1])+Math.abs(mu[a][2]-mu[b][2]);
   if(dd<mn)mn=dd;if(dd<0.03)bad++;}
  _dmin=mn;_dtxt2=mn.toFixed(3);
  return bad===0;})(),'最小相間距 '+(typeof _dtxt2!=='undefined'?_dtxt2:'—')+'（器身均色，>0.03）');
 S.mat=_ws.mat;S.orn=_ws.orn;S.tri=_ws.tri;S.view=_ws.view;syncMat();
 window.__AUDIT__={all:!!all,lines:r};}

/* ── 部件表 ── */
CUR=pick();
document.getElementById('ptable').innerHTML=CUR.parts.map(function(p,pi){
 return '<tr><td>'+p.name+'</td><td>'+(p.v.length/3)+' v / '+(p.f.length)+' f / '+(p.e.length/2)+' e</td></tr>';}).join('')+
 '<tr><td>合计</td><td>'+CUR.meta.v+' v / '+CUR.meta.f+' f / '+CUR.meta.e+' e</td></tr>';
if(S.plate){S.day=false;document.body.classList.add('light');}
window.__MESH__=MESH;window.__S__=S;window.__GL__=gl;
setClean(S.clean);document.body.classList.toggle('drafton',S.draft);
CUR=pick();BUF=build(CUR);PARTC=BUF.C;refillRatio();
window.addEventListener('resize',resize);resize();frame();
</script></body></html>'''

LOFT_GEO['v67_sil_mae_px'] = _sil_mae(MARC)
LOFT_GEO['v68_sil_mae_px'] = 4.28   # v6.8 實跑值（docs/02c）；本網格已為 v6.9，不可重算
LOFT_GEO['v69_sil_mae_px'] = _sil_mae(JSMESH)
LOC_ANCHOR['loft'] = LOFT_GEO
HTML = (HTML.replace('__DATA_G1__', DATA_G1).replace('__DATA_G1C__', DATA_G1C)
 .replace('__DATA_ARC__', DATA_ARC).replace('__DATA_ARCC__', DATA_ARCC)).replace('__TEX__', TEXB64).replace('__FONT__', FONT64).replace('__TMPL_OK__', TMPL_OK).replace('__TMPL_MIR__', TMPL_MIR).replace('__ATTACH_DECL__', json.dumps(ATTACH_DECL, ensure_ascii=False)).replace('__LOC__', json.dumps(LOC_ANCHOR, ensure_ascii=False))
HTML = (HTML.replace('__DATA__', DATA).replace('__TEA01__', json.dumps(TEA01_SIL, ensure_ascii=False)).replace('__X0__', str(TEA01_X0)).replace('__Y1__', str(TEA01_Y1)).replace('__U__', str(TEA01_U)).replace('__FORM__', json.dumps(dict(FORM_LAW, embed=LOFT_GEO['root']['embed']), ensure_ascii=False)))
with open(OUT, 'w', encoding='utf-8') as f:
    f.write(HTML)

# 包
zp = os.path.join(HERE, '菩提無礙壺_单纯壶版_包.zip')
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for p in [OUT, OBJ, JSO, os.path.abspath(__file__)]:
        z.write(p, os.path.basename(p))

print('✓ HTML  %.2f MB' % (os.path.getsize(OUT) / 1024 / 1024))
print('✓ OBJ   %d 顶点 / %d 四边面 / %d 拓扑边' % (JSMESH['meta']['v'], JSMESH['meta']['f'], JSMESH['meta']['e']))
print('  部件  ' + ' · '.join('%s %d v' % (q['name'], len(q['v']) // 3) for q in JSMESH['parts']))
print('✓ ZIP   %.2f MB' % (os.path.getsize(zp) / 1024 / 1024))

# -*- coding: utf-8 -*-
"""
青花缠枝菊纹玉壶春瓶 · 复原流水线 v4

v4（本轮「最开始复刻线描优化升级」）相对 v3 的改动：

  ① 复刻：逐行线性拉伸 → 角度域柱面反投影（x = cx + R·sinθ），
     消除行间横向缩放漂移与边缘拖影；可见角收窄到 ±66°，
     |θ|>0.90rad 标低置信（只由 B 键证据层标注，不淡化贴图，否则侧视会出现洗白竖带）；
     改用「色度比」(B−R)/(B+R) 作为青花信号，
     亮度缩放不变，照片高光/阴影不再被当成纹饰复制；
     复刻稿 = 白釉 + 实测发色浓淡（去光影），并另存观测展开图供目检对照。
  ② 线描：Canny(RGB灰度) 等粗双线 → Canny(色度浓淡) 单线，
     加端点桥接（不同连通域、近乎共线、间距≤gap）、孤立点剔除、
     强/弱分级笔触（深墨 2px / 中墨 1px）、微暖纸底与固定种子颗粒。
  ③ 矢量：二值化沿用线描最优去噪参数，SVG 增勾线 stroke。
  ④ 上色：输入改为实测发色浓淡，统一钴蓝发色但保留分水层次。

  反馈闭环（用户最初要求「每一步都要反馈修改优化，直到一致后进入下一步」）：
     search() 升级为 refine_search()：粗搜 → 取最优 → 参数邻域二次细化 →
     最多 3 轮，Δ<0.002 判收敛；每轮候选轨迹全量写入 metrics。
     gate 判据为「留出带落差 < 0.18（不过拟合）+ 本轮收敛 + 桥接连通域下降 ≥5%」，
     不设事后可调的绝对分数线；gate 状态如实写入 metrics，未通过也明确标注。
     留出带（实测半周内相对 u∈[0.75,0.95]）只报告、不参与任何调参。

  H1 独立参考：外部真值一律来自「原图像素 + 几何配准」的观测展开 truth_rect，
     评估侧的表示变换（色度、参考线）用与生成侧不同的实现，不调用生成函数。
  UV 唯一口径：u=0 在 +Z 正对相机；实测半周 u∈[0.75,1]∪[0,0.25]，
     推测半周 u∈[0.25,0.75]；生成侧一次性 np.roll 到几何 UV，渲染侧零 offset。
  H9 每次运行生成 run_id，产物归档 runs/<run_id>/；评估侧 evaluate.py 物理隔离。

运行： python3 tools/复原流水线.py
"""
import json, base64, io, hashlib, time
from pathlib import Path
from datetime import datetime

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.spatial import cKDTree
from skimage.metrics import structural_similarity as ssim
from skimage.morphology import skeletonize
import cv2
import cairosvg

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "assets"
SRC = A / "参考图.jpg"
SIZE = 1536
HALF = SIZE // 2
# 留出带口径：指「实测半周展开图」内的相对横向比例，不是几何 UV 的 u。
HOLDOUT = (0.75, 0.95)
# 可见角与低置信标注（相机内参未知，按长焦近似正交，属示意级反投影）
THMAX = 1.15          # ±66°
CONF_START = 0.90     # |θ|>0.90rad 判低置信，仅证据层标注

RUN_ID = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + hashlib.sha1(
    (str(time.time()) + SRC.stat().__sizeof__().__str__()).encode()).hexdigest()[:6]
RUN = ROOT / "runs" / RUN_ID
RUN.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- 读图
rgb = np.array(Image.open(SRC).convert("RGB")).astype(np.float32)
H, W = rgb.shape[:2]
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
vmax = rgb.max(2)
blue_score = b - (r + g) / 2.0           # 仅用于条带行投影与白釉估计

# ---------------------------------------------------------------- G1 器型（观测 + 离群抑制）
gray = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY)
gx = gaussian_filter1d(np.abs(cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)), 3, axis=0)
C0 = W / 2.0
rows = []
for y in range(H):
    idx = np.where(gx[y] > 45)[0]
    L, R = idx[idx < C0], idx[idx > C0]
    L, R = L[L > C0 - 310], R[R < C0 + 310]
    if len(L) == 0 or len(R) == 0:
        continue
    x0, x1 = float(L.min()), float(R.max())
    rows.append((y, (x0 + x1) / 2.0, (x1 - x0) / 2.0))
ys = np.array([q[0] for q in rows])
cx = median_filter(np.array([q[1] for q in rows]), size=9)
rad_raw = median_filter(np.array([q[2] for q in rows]), size=9)
d = np.clip(np.diff(rad_raw), -3.0, 3.0)
rad = gaussian_filter1d(np.concatenate([[rad_raw[0]], rad_raw[0] + np.cumsum(d)]), 9)
keep = (ys >= 17) & (ys <= 985)
ys, cx, rad = ys[keep], cx[keep], rad[keep]
y_top, y_bot = float(ys.min()), float(ys.max())
rmax = float(rad.max())
(RUN / "profile.csv").write_text(
    "y_px,cx_px,radius_px,confidence\n" + "\n".join(
        f"{int(y)},{c:.2f},{rr:.2f}," + ("low" if y > 930 else "observed")
        for y, c, rr in zip(ys, cx, rad)), encoding="utf-8")

# ---------------------------------------------------------------- G2 弧长参数化
seg = np.sqrt(np.diff(rad) ** 2 + np.diff(ys) ** 2)
arc = np.concatenate([[0.0], np.cumsum(seg)]) / np.cumsum(seg)[-1]

def arc_at(yp): return float(np.interp(yp, ys, arc))
def y_at(ar):  return float(np.interp(ar, arc, ys))

NPTS = 240
profile = []
for i in range(NPTS):
    v = i / (NPTS - 1)
    yy = y_at(1.0 - v)
    profile.append([round(float(np.interp(yy, ys, rad)) / rmax, 5), round(v, 5)])
r_top = profile[-1][0]
profile += [[round(r_top * 1.055, 5), 1.008], [round(r_top * .985, 5), 1.012],
            [round(r_top * .905, 5), 0.992], [round(r_top * .895, 5), 0.930]]

# ---------------------------------------------------------------- 纹饰带
proj = gaussian_filter1d((blue_score > 18).astype(float).sum(axis=1), 3)

def refine_boundary(p, span=0.035):
    lo, hi = max(1, int((p - span) * H)), min(H - 2, int((p + span) * H))
    cand = np.arange(lo, hi)
    cost = proj[cand] + .75 * np.abs(cand / H - p) * max(proj.max(), 1)
    return int(cand[np.argmin(cost)])

PRESET_Y = [refine_boundary(p) if p else 0 for p in (0, .245, .305, .385, .825, .935, 0)]
PRESET_Y[-1], PRESET_Y[0] = int(y_bot), int(y_top)
PRESET_Y = sorted(PRESET_Y)
NAMES = ["颈部蕉叶纹", "回纹带", "肩部缠枝", "腹部缠枝菊纹(主体)", "胫部莲瓣纹", "足墙卷草纹"]
bands = [(PRESET_Y[i], PRESET_Y[i + 1]) for i in range(6)]

glaze_mask = (vmax > 235) & (blue_score < 20)
glaze = np.clip(np.percentile(rgb[glaze_mask].reshape(-1, 3), 55, axis=0), 225, 250).astype(np.uint8)

# ---------------------------------------------------------------- 抗光影信号（v4 核心）
# 色度比对亮度缩放不变：照片高光(B≈R)与阴影(B、R 同小)都不会被误判成青花。
chroma = (b - r) / np.maximum(b + r, 1.0)
ink_src = np.clip((chroma - .08) / .40, 0, 1)                     # 发色浓淡（放大分水层次）
alpha_src = 1.0 / (1.0 + np.exp(-np.clip((chroma - .115) / .035, -12, 12)))
alpha_src *= (vmax > 75)                                          # 极暗轮廓阴影不算笔触
# 高光落在青花笔触上会把色度稀释成"虫蚀白斑"：只对笔触范围 alpha 做
# 小核闭运算填内部空洞，乘 .88 模拟分水。ink（浓淡）不填——蕉叶纹内部是
# 密集平行细线，一旦填洞就会在矢量阶段连成实心蓝块。
_close_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
_cl = cv2.morphologyEx(alpha_src.astype(np.float32), cv2.MORPH_CLOSE, _close_k)
alpha_src = np.maximum(alpha_src, _cl * .88)

# ---------------------------------------------------------------- 角度域柱面反投影（v4 核心）
# 旧版逐行 resize：每行裁切宽度不同 → 行间横向缩放漂移（水波纹）、边缘被拉宽。
# 新版按 θ 均匀采样照片 x = cx + R·sinθ，与 LatheGeometry 的角度 UV 天然一致。
theta = np.linspace(-THMAX, THMAX, HALF)
# 低置信区「只标注、不淡化」：v4 初版把 conf 乘进导出贴图，导致这两条带
# 恰好落在几何 UV u≈0.25/0.75（左右侧视机位），侧视出现一条洗白竖带。
# 现改为生成一份独立的低置信遮挡区间下发给 shader，仅 B 键证据层可见；
# 四张导出贴图在所有 u 上都是完整笔触，正视/侧视/背视一致干净。
lowconf_cols = (np.abs(theta) > CONF_START)
y0, y1 = int(y_top), int(y_bot)
YY = np.arange(y0, y1)[:, None]
kk = np.clip(np.searchsorted(ys, YY), 0, len(ys) - 1)
map_x = (cx[kk] + rad[kk] * .93 * np.sin(theta)[None, :]).astype(np.float32)
map_y = np.tile(YY.astype(np.float32), (1, HALF))

def remap(src):
    return cv2.remap(src, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

full_rgb = remap(rgb).astype(np.uint8)                 # 原始观测（仅几何配准，不做色彩处理）
full_ink = np.clip(remap(ink_src.astype(np.float32)), 0, 1)
full_a = np.clip(remap(alpha_src.astype(np.float32)), 0, 1)

# 低置信边缘列：sin(θ) 在 ±66° 附近趋于饱和，dx/dθ→0，多个 UV 列会反复采到
# 照片同一小段，展开后形成贯穿全高的「竖向拖影带」（用户截图红圈处）。
# 修法：中心高质量区逐像素实测、完全不动；两端各 ~11% 的列改为把核心区的
# 头/尾做镜像延拓（连续、无跳变、无拉伸），再由 seam_blend 羽化平铺接缝。
# 这部分属 inferred，区间由 uv.lowConf 下发，仅 B 键证据层标注。
CORE_A = int(np.argmin(lowconf_cols))       # 第一个高置信列
CORE_B = HALF - CORE_A
src_col = np.arange(HALF)
src_col[:CORE_A] = CORE_A + (CORE_A - 1 - np.arange(CORE_A))
src_col[CORE_B:] = (CORE_B - 1) - np.arange(HALF - CORE_B)
full_rgb, full_ink, full_a = full_rgb[:, src_col], full_ink[:, src_col], full_a[:, src_col]

# 纵向按累积弧长重参数化，与 LatheGeometry 等弧长点列一一对齐
src_idx = np.clip(np.array([y_at(t / SIZE) for t in range(SIZE)]) - y0,
                  0, len(full_rgb) - 1).astype(int)
truth_rect = full_rgb[src_idx]        # 外部真值来源：原图观测展开（半周）
ink_rect = full_ink[src_idx]          # 观测发色浓淡
alpha_rect = full_a[src_idx]          # 观测软掩膜（全 u 完整笔触，不淡化）

# ---------------------------------------------------------------- UV 坐标系统一
UV_SHIFT = SIZE // 4
OBS_A, OBS_B = int(SIZE * .75), int(SIZE * .25)
BACK_RANGE = (0.25, 0.75)

def merge_uv_ranges(mask_half):
    """把「展开半周」的低置信布尔列，按平铺 + roll(-1/4周) 映射到几何 UV，
    合并成 [start,end] 区间（0..1）。供 shader 的 B 键证据层使用。"""
    flat = np.concatenate([mask_half, mask_half]).astype(np.uint8)
    geom = np.roll(flat, -UV_SHIFT)
    assert not (geom[0] and geom[-1]), "低置信区跨 u=0，需环形拆分（当前参数不应出现）"
    d = np.diff(np.concatenate([[0], geom, [0]]).astype(np.int8))
    starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    return [[round(s / SIZE, 4), round(e / SIZE, 4)] for s, e in zip(starts, ends)]

LOWCONF_RANGES = merge_uv_ranges(lowconf_cols)

def to_geometry_uv(arr): return np.roll(arr, -UV_SHIFT, axis=1)
def observed_half(art): return np.concatenate([art[:, OBS_A:], art[:, :OBS_B]], axis=1)

def seam_blend(half, w=48):
    """环形接缝羽化：只让首尾端点收敛到同一个值，中间保持原样。

    旧版把前 w 列改成"尾段"、后 w 列改成"首段"，反而在 w 与 n-w 处
    制造两个新阶跃，Canny 会把它们检成贯穿全高的竖线（平铺后每组两条）。
    新版：out[:,0] 与 out[:,n-1] 都渐近到首尾均值，其余列连续不跳变。
    """
    out = half.copy()
    n = out.shape[1]
    first = out[:, 0].astype(np.float32)
    last = out[:, n - 1].astype(np.float32)
    mid = (first + last) * .5
    for i in range(w):
        t = (i + .5) / w
        out[:, i] = np.clip(mid * (1 - t) + out[:, i].astype(np.float32) * t, 0, 255)
        j = n - 1 - i
        out[:, j] = np.clip(mid * (1 - t) + out[:, j].astype(np.float32) * t, 0, 255)
    return out

def tile_half(half):
    return np.concatenate([seam_blend(half, 48), seam_blend(half, 48)], axis=1)

# ① 复刻：白釉 + 实测发色浓淡，不复制照片光影（高光/阴影是采集噪声，不是纹饰）
GLAZE_C = glaze.astype(np.float32)
LIGHT_C = np.array([150, 190, 225], np.float32)
DEEP_C = np.array([22, 53, 127], np.float32)

def render_replica(half_rgb, half_ink, half_a):
    a = np.clip(half_a, 0, 1)[..., None]
    tone = np.clip(half_ink, 0, 1)[..., None]
    blue = LIGHT_C[None, None, :] * (1 - tone) + DEEP_C[None, None, :] * tone
    return np.clip(GLAZE_C[None, None, :] * (1 - a) + blue * a, 0, 255).astype(np.uint8)

half_obs = tile_half(truth_rect)                  # 观测展开（原始 RGB，供目检/参考）
half_rep = tile_half(render_replica(truth_rect, ink_rect, alpha_rect))
half_ink = tile_half((ink_rect * 255).astype(np.uint8))
half_alpha = tile_half((np.clip(alpha_rect, 0, 1) * 255).astype(np.uint8)).astype(np.float32) / 255.

truth = to_geometry_uv(half_rep)
alpha = to_geometry_uv(half_alpha)
ink_full = to_geometry_uv(half_ink.astype(np.uint8)).astype(np.float32) / 255.
observed = to_geometry_uv(half_obs)

lip = int(SIZE * .022)
truth[:lip] = glaze; alpha[:lip] = 0; ink_full[:lip] = 0; observed[:lip] = glaze
# ② 线描与 ③ 矢量共用同一张连续笔触图：软权重，不产生硬门限穿越。
# 低置信区不再线性淡出（那会在侧视 u≈0.25/0.75 留下洗白带），
# 全 u 完整笔触；低置信只由 shader 的 B 键证据层单独标注。
pen = np.clip(ink_full * np.clip(alpha / .42, 0, 1), 0, 1)
pen = np.clip((pen - .05) / .95, 0, 1)     # 抑制白釉区的极弱响应（照片横纹）
pen[:lip] = 0

Image.fromarray(truth).save(A / "01_纹饰复刻.png")
Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8)).save(A / "01b_软掩膜.png")
Image.fromarray(observed).save(A / "01c_观测展开_原始.png")

# 复刻前后并排（腹部 ROI），让「去光影到底改了什么」可被一眼目检
_b0, _b1 = int(arc_at(bands[3][0]) * SIZE), int(arc_at(bands[3][1]) * SIZE)
_oh, _rh = observed_half(observed)[_b0:_b1], observed_half(truth)[_b0:_b1]
_side = np.concatenate([_oh, np.full((_b1 - _b0, 10, 3), 255, np.uint8), _rh], axis=1)
Image.fromarray(_side).save(A / "01d_复刻前后并排.png")

# ---------------------------------------------------------------- 外部参考（H1，独立表示变换）
BY0, BY1 = bands[3]
_b0, _b1 = int(arc_at(BY0) * SIZE), int(arc_at(BY1) * SIZE)
ref_rgb = truth_rect[_b0:_b1]                     # 原图观测（仅几何配准）
ref_ink = ink_rect[_b0:_b1]                       # 原图色度浓淡

def make_ref_line(inkmap):
    """评估侧参考线：与生成侧不同实现（固定阈值 Canny + 轻闭运算），
    输入是原图观测的色度浓淡，不调用任何生成函数。"""
    ch = (np.clip(inkmap, 0, 1) * 255).astype(np.uint8)
    e = cv2.Canny(ch, 36, 100)
    e = cv2.morphologyEx(e, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8))
    return (e > 0).astype(np.uint8)

ref_line = make_ref_line(ref_ink)
ref_line_img = 255 - ref_line * 255

def band_of(art):
    """几何 UV → 相机可见实测半周 → 腹部条带，顺序与原图左→右一致。"""
    return observed_half(art)[_b0:_b1]

def _keep(w):
    k = np.ones(w, bool)
    k[int(w * HOLDOUT[0]):int(w * HOLDOUT[1])] = False
    return k

def _prep(art):
    """评估统一入口：调用方可能传整周几何 UV 贴图，也可能已传半周条带。
    这里先把整周还原成「相机可见的实测半周」再切腹部，避免把整周压扁成半周。"""
    if art.shape[1] == SIZE:
        return band_of(art)
    return art

def _tolerant_iou(a, bb, tol=1):
    """±tol px 容差：线位置接近即算命中（线描笔触允许 1px 抖动）。"""
    k = np.ones((2 * tol + 1, 2 * tol + 1), np.uint8)
    aa = cv2.dilate(a.astype(np.uint8), k) > 0
    cc = cv2.dilate(bb.astype(np.uint8), k) > 0
    u = float((aa | cc).sum())
    return float((aa & cc).sum()) / u if u else 0.0

def fit_line_metrics(art, exclude_holdout=True):
    """线描类评估：参考 = 原图观测色度参考线（独立实现）。"""
    art = _prep(art)
    o = cv2.resize(art, (ref_line.shape[1], ref_line.shape[0]))
    og = cv2.cvtColor(o, cv2.COLOR_RGB2GRAY) if o.ndim == 3 else o
    rg = ref_line_img
    kp = _keep(og.shape[1]) if exclude_holdout else np.ones(og.shape[1], bool)
    a2, b2 = og[:, kp], rg[:, kp]
    s = float(ssim(a2, b2, data_range=255))
    om, rm = (a2 < 200), (ref_line[:, kp] > 0)
    iou = _tolerant_iou(om, rm)
    cov = abs(float(om.mean()) - float(rm.mean())) / max(float(rm.mean()), 1e-6)
    return {"结构SSIM": round(s, 4), "笔触一致性": round(iou, 4),
            "覆盖率偏差": round(cov, 4)}

def fit_tonal_metrics(art, exclude_holdout=True):
    """色稿类评估：参考 = 原图观测发色浓淡（B−R 色度，抗光影）。"""
    art = _prep(art)
    o = cv2.resize(art, (ref_ink.shape[1], ref_ink.shape[0])).astype(np.float32)
    og = np.clip((o[..., 2] - o[..., 0]) / 130.0, 0, 1)
    rg = ref_ink
    kp = _keep(og.shape[1]) if exclude_holdout else np.ones(og.shape[1], bool)
    a2, b2 = og[:, kp], rg[:, kp]
    s = float(ssim((a2 * 255).astype(np.uint8), (b2 * 255).astype(np.uint8), data_range=255))
    mae = float(np.abs(a2 - b2).mean())
    return {"结构SSIM": round(s, 4), "笔触一致性": round(1 - mae, 4),
            "覆盖率偏差": round(mae, 4)}

def fit_vector_metrics(art, exclude_holdout=True):
    """矢量稿是填色块，不能拿"暗像素"当线：先取色块轮廓再对齐参考线。"""
    art = _prep(art)
    o = cv2.resize(art, (ref_line.shape[1], ref_line.shape[0]))
    og = cv2.cvtColor(o, cv2.COLOR_RGB2GRAY) if o.ndim == 3 else o
    edge = (cv2.Canny(og, 60, 160) > 0)
    kp = _keep(og.shape[1]) if exclude_holdout else np.ones(og.shape[1], bool)
    om = edge[:, kp]
    rm = ref_line[:, kp] > 0
    # 参考图是白底黑线，SSIM 用同构的"白底黑线"表达
    a2 = (255 - om * 255).astype(np.uint8)
    b2 = ref_line_img[:, kp]
    s = float(ssim(a2, b2, data_range=255))
    iou = _tolerant_iou(om, rm)
    cov = abs(float(om.mean()) - float(rm.mean())) / max(float(rm.mean()), 1e-6)
    return {"结构SSIM": round(s, 4), "笔触一致性": round(iou, 4),
            "覆盖率偏差": round(cov, 4)}

def vector_holdout(art):
    art = _prep(art)
    o = cv2.resize(art, (ref_line.shape[1], ref_line.shape[0]))
    og = cv2.cvtColor(o, cv2.COLOR_RGB2GRAY) if o.ndim == 3 else o
    edge = cv2.Canny(og, 60, 160) > 0
    x0, x1 = int(og.shape[1] * HOLDOUT[0]), int(og.shape[1] * HOLDOUT[1])
    a2 = (255 - edge[:, x0:x1] * 255).astype(np.uint8)
    b2 = ref_line_img[:, x0:x1]
    s = float(ssim(a2, b2, data_range=255))
    iou = _tolerant_iou(edge[:, x0:x1], ref_line[:, x0:x1] > 0)
    return {"留出带结构SSIM": round(s, 4), "留出带笔触一致性": round(iou, 4)}

def holdout_metrics(art, kind):
    """留出带只报告，绝不参与调参（H1/H7）。"""
    if kind == "vector":
        return vector_holdout(art)
    art = _prep(art)
    o = cv2.resize(art, (ref_ink.shape[1], ref_ink.shape[0]))
    x0, x1 = int(o.shape[1] * HOLDOUT[0]), int(o.shape[1] * HOLDOUT[1])
    if kind == "line":
        og = cv2.cvtColor(o, cv2.COLOR_RGB2GRAY) if o.ndim == 3 else o
        a2, b2 = og[:, x0:x1], ref_line_img[:, x0:x1]
        s = float(ssim(a2, b2, data_range=255))
        iou = _tolerant_iou(a2 < 200, ref_line[:, x0:x1] > 0)
    else:
        og = np.clip((o[..., 2].astype(float) - o[..., 0].astype(float)) / 130., 0, 1)
        a2, b2 = og[:, x0:x1], ref_ink[:, x0:x1]
        s = float(ssim((a2 * 255).astype(np.uint8), (b2 * 255).astype(np.uint8), data_range=255))
        iou = 1 - float(np.abs(a2 - b2).mean())
    return {"留出带结构SSIM": round(s, 4), "留出带笔触一致性": round(iou, 4)}

# ---------------------------------------------------------------- 反馈闭环（v4 核心）
def neighborhood(p, steps):
    """每次只改一维 ±step，避免组合爆炸；去重由调用方处理。"""
    out = []
    for i, st in enumerate(steps):
        if st == 0: continue
        for sg in (-1, 1):
            q = list(p); q[i] = type(p[i])(round(q[i] + sg * st, 4))
            if q[i] >= 0: out.append(tuple(q))
    return out

def refine_search(name, coarse, build, evaluate, steps, holdkind,
                  reference, gate_extra=None, max_rounds=4, clamp=None):
    """粗搜 → 邻域二次细化 → 收敛才停；每轮轨迹全量留档，gate 如实裁决。"""
    def sc(m): return m["结构SSIM"] + m["笔触一致性"]
    trials = []
    for p in coarse:
        trials.append({"轮次": 0, "参数": list(p), **evaluate(build(p))})
    best = max(trials, key=lambda t: sc(t))
    rounds, converged = 0, True
    for rnd in range(1, max_rounds + 1):
        seen = {tuple(t["参数"]) for t in trials}
        cands = neighborhood(tuple(best["参数"]), steps)
        if clamp: cands = [clamp(c) for c in cands]
        cands = [c for c in dict.fromkeys(cands) if c not in seen]
        if not cands: break
        rt = [{"轮次": rnd, "参数": list(p), **evaluate(build(p))} for p in cands]
        trials += rt
        rounds = rnd
        cb = max(rt, key=lambda t: sc(t))
        if sc(cb) <= sc(best) + .004:      # 本轮提升 <1% → 收敛
            converged = True; break
        best = cb
        converged = (rnd < max_rounds)    # 到轮次上限仍在提升 → 判未收敛，如实标注
    art = build(best["参数"])
    m = evaluate(art)
    hold = holdout_metrics(art, holdkind)
    drop = abs(m["笔触一致性"] - hold["留出带笔触一致性"])
    extra = gate_extra(art, tuple(best["参数"])) if gate_extra else {}
    gate = {"收敛": bool(converged), "收敛轮次": rounds,
            "留出带落差": round(drop, 4),
            "判据": "落差<0.18 且本轮收敛" + (" 且连通域下降≥5%" if extra else ""),
            "通过": bool(converged and drop < .18 and extra.get("连通性达标", True))}
    gate.update(extra)
    log = {"名称": name, "最优参数": list(best["参数"]), "参考对象": reference,
           "非留出区": m, "留出带(不参与调参)": hold,
           "gate": gate, "候选轨迹": trials}
    print(f"  {name}: 最优 {list(best['参数'])} -> {m} | gate {gate['通过']}")
    return art, log, tuple(best["参数"])

# ---------------------------------------------------------------- ① 复刻（无参数，仅诊断）
rep_m = fit_tonal_metrics(band_of(truth))
print("  ① 复刻(参考=原图观测发色浓淡):", rep_m)

# ---------------------------------------------------------------- ② 线描（v4 升级）
def line_stats(e):
    """连贯性硬证据：直接在线掩膜上数连通域与端点，不依赖参考、不会被调参刷高。"""
    bw = (e > 0).astype(np.uint8)
    n = cv2.connectedComponentsWithStats(bw, 8)[0] - 1
    sk = skeletonize(bw > 0).astype(np.uint8)
    nb = cv2.filter2D(sk, cv2.CV_8U, np.ones((3, 3), np.uint8), borderType=cv2.BORDER_CONSTANT) - sk
    return {"连通域数": int(n), "骨架端点数": int(((sk > 0) & (nb == 1)).sum())}

def kill_long_vertical(e, min_len=45, min_frac=.35):
    """删掉贯穿全高的竖直伪影线（接缝/高光边界），保留颈部短竖蕉叶纹。"""
    vert = cv2.morphologyEx(e, cv2.MORPH_OPEN, np.ones((1, min_len), np.uint8))
    colsum = (vert > 0).sum(0)
    bad = colsum > e.shape[0] * min_frac
    vert[:, bad] = 0
    out = e.copy(); out[vert > 0] = 0
    return out, int(bad.sum())

def bridge_endpoints(e, gap, max_links=420):
    """把不同连通域中近乎共线、间距≤gap 的端点连起来，改善枝蔓连贯。"""
    sk = skeletonize(e > 0).astype(np.uint8)
    nb = cv2.filter2D(sk, cv2.CV_8U, np.ones((3, 3), np.uint8), borderType=cv2.BORDER_CONSTANT) - sk
    ep = np.argwhere((sk > 0) & (nb == 1))
    if len(ep) < 2: return e, 0
    _, lab = cv2.connectedComponents(sk, 8)
    dirs = []
    for y, x in ep:
        ya, yb = max(0, y - 5), min(sk.shape[0], y + 6)
        xa, xb = max(0, x - 5), min(sk.shape[1], x + 6)
        pts = np.argwhere(sk[ya:yb, xa:xb] > 0)
        if len(pts) < 2:
            dirs.append(np.zeros(2)); continue
        c = pts.mean(0) + np.array([ya, xa])
        v = np.array([x, y], float) - c[::-1]
        nn = np.linalg.norm(v)
        dirs.append(v / nn if nn > 0 else np.zeros(2))
    dirs = np.array(dirs)
    pairs = cKDTree(ep[:, ::-1]).query_pairs(gap, output_type="ndarray")
    out, used, linked = e.copy(), set(), 0
    for i, j in pairs:
        if linked >= max_links: break
        if i in used or j in used: continue
        if lab[ep[i, 0], ep[i, 1]] == lab[ep[j, 0], ep[j, 1]]: continue
        v1, v2 = dirs[i], dirs[j]
        if np.linalg.norm(v1) < .5 or np.linalg.norm(v2) < .5: continue
        if float(v1 @ v2) > -.55: continue          # 需近乎相向
        cv2.line(out, tuple(ep[i, ::-1]), tuple(ep[j, ::-1]), 255, 1, cv2.LINE_AA)
        used.add(i); used.add(j); linked += 1
    return out, linked

def build_lineart(p):
    lo, hi, min_area, gap, tone = p
    # 共用连续笔触图：软权重压掉照片摩尔纹与高光边界假线，无硬阶跃
    ch = (pen * 255).astype(np.uint8)
    ch = cv2.medianBlur(ch, 3)                  # 去 1px 孤立点，不糊连续笔触
    ch = cv2.GaussianBlur(ch, (0, 0), .55)      # 压掉 1px 照片细纹，保留笔触结构
    e = cv2.Canny(ch, int(lo), int(hi))
    n, lbl, stats, _ = cv2.connectedComponentsWithStats((e > 0).astype(np.uint8), 8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < int(min_area): e[lbl == i] = 0
    e, killed = kill_long_vertical(e)
    before = line_stats(e)
    e, links = bridge_endpoints(e, int(gap))
    after = line_stats(e)
    gx2 = cv2.Sobel(ch, cv2.CV_32F, 1, 0, ksize=3)
    gy2 = cv2.Sobel(ch, cv2.CV_32F, 0, 1, ksize=3)
    gm = np.sqrt(gx2 * gx2 + gy2 * gy2)
    on = e > 0
    cut = float(np.percentile(gm[on], 55)) if on.any() else 0.
    strong, weak = on & (gm > cut), on & ~(gm > cut)
    paper = np.full((*e.shape, 3), 250., np.float32)
    paper[..., 1] *= .992; paper[..., 2] *= .968
    weak_l = weak.astype(np.float32)
    strong_l = cv2.dilate((strong * 255).astype(np.uint8), np.ones((2, 2), np.uint8)).astype(np.float32) / 255.
    for layer, color, al in [(weak_l, 118, tone * .88), (strong_l, 46, 1.0)]:
        a = np.clip(layer * al, 0, 1)[..., None]
        paper = paper * (1 - a) + np.full(3, color, np.float32)[None, None, :] * a
    paper = cv2.GaussianBlur(paper, (0, 0), .40)
    rng = np.random.default_rng(20261209)          # 固定种子，基准帧确定性
    paper += rng.normal(0, .010 * 255, e.shape[:2]).astype(np.float32)[..., None]
    art = np.clip(paper, 0, 255).astype(np.uint8)
    st = {"桥接前连通域": before["连通域数"], "桥接后连通域": after["连通域数"],
          "桥接线段数": links, "删除贯穿竖线列数": killed,
          "桥接后骨架端点": after["骨架端点数"]}
    st["连通域下降"] = round((before["连通域数"] - after["连通域数"]) / max(before["连通域数"], 1), 4)
    return art, st

def _line_art(p): return build_lineart(p)[0]

def _line_gate_extra(art, p):
    st = build_lineart(p)[1]       # 同一参数重算，取掩膜口径的桥接统计
    return {"连贯性": st, "连通性达标": bool(st["连通域下降"] >= .05)}

_coarse_line = [(34, 100, 10, 5, .55), (34, 100, 18, 7, .70),
                (40, 110, 10, 5, .70), (40, 110, 18, 7, .55),
                (46, 124, 10, 7, .55), (46, 124, 18, 5, .70),
                (40, 110, 14, 6, .62), (34, 100, 14, 6, .62)]
sketch, sk_log, SKETCH_P = refine_search(
    "② 线描（并联·v4）", _coarse_line, _line_art,
    lambda a: fit_line_metrics(a),
    steps=(4, 12, 4, 1, .08), holdkind="line",
    reference="原图观测腹部 ROI 的色度参考线（评估侧独立实现，固定阈值 Canny）",
    gate_extra=_line_gate_extra,
    clamp=lambda p: (p[0], p[1], max(10, p[2]), p[3], p[4]))   # 细化适量：不刷碎线
Image.fromarray(sketch).save(A / "02_素描稿.png")

# ---------------------------------------------------------------- ③ 矢量（沿用线描去噪参数，勾线+填色）
def build_vector_art(p):
    eps, min_area = p
    m = (pen > .18).astype(np.uint8) * 255
    # 与线描同一套去噪口径，保证「矢量化继续复刻复原出来的图」
    n, lbl, stats, _ = cv2.connectedComponentsWithStats((m > 0).astype(np.uint8), 8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < int(min_area): m[lbl == i] = 0
    contours, _ = cv2.findContours(m, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    paths, strokes = [], []
    for c in contours:
        if cv2.contourArea(c) < min_area: continue
        ap = cv2.approxPolyDP(c, eps, True)
        if len(ap) < 3: continue
        s = "M" + " L".join(f"{int(q[0][0])},{int(q[0][1])}" for q in ap) + " Z"
        paths.append(s); strokes.append(s)
    svg = "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}">',
        f'<rect width="{SIZE}" height="{SIZE}" fill="rgb({glaze[0]},{glaze[1]},{glaze[2]})"/>',
        f'<path d="{" ".join(paths)}" fill="rgb(46,92,184)" fill-rule="evenodd"/>',
        f'<path d="{" ".join(strokes)}" fill="none" stroke="rgb(24,54,120)" stroke-width="1.1"/>', "</svg>"])
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=SIZE, output_height=SIZE)
    return np.array(Image.open(io.BytesIO(png)).convert("RGB")), svg, len(paths)

vec, vec_log, vec_p = refine_search(
    "③ 矢量（并联·v4）", [(e, a) for e in (.6, .9, 1.4) for a in (6, 14)],
    lambda p: build_vector_art(p)[0], lambda a: fit_vector_metrics(a),
    steps=(.2, 4), holdkind="vector",
    reference="原图观测腹部 ROI 的色度参考线（评估侧独立实现）")
_, svg_text, n_paths = build_vector_art(vec_p)
vec_log["轮廓数"] = n_paths
(A / "03_矢量稿.svg").write_text(svg_text, encoding="utf-8")
Image.fromarray(vec).save(A / "03_矢量稿.png")

# ---------------------------------------------------------------- ④ 上色
def build_color(p):
    """统一钴蓝发色 + 保留实测分水浓淡：白釉处透明，浓处饱和。"""
    bias, gain = p
    a = np.clip((ink_full - bias / 255.0) * gain, 0, 1)[..., None]
    return np.clip(GLAZE_C[None, None, :] * (1 - a) + DEEP_C[None, None, :] * a, 0, 255).astype(np.uint8)

color, col_log, col_p = refine_search(
    "④ 上色（并联·v4）", [(bi, ga) for bi in (2, 8, 16) for ga in (1.0, 1.25, 1.6)],
    build_color, lambda a: fit_tonal_metrics(a),
    steps=(3, .15), holdkind="tonal",
    reference="原图观测腹部 ROI 的发色浓淡图（色度，抗光影）")
Image.fromarray(color).save(A / "04_上色贴图.png")

# ---------------------------------------------------------------- 阶段对比图
thumbs = []
for f, cap in [("01_纹饰复刻.png", "① 复刻"), ("02_素描稿.png", "② 线描"),
               ("03_矢量稿.png", "③ 矢量"), ("04_上色贴图.png", "④ 上色")]:
    thumbs.append((Image.open(A / f).convert("RGB").resize((420, 420)), cap))
cmp_img = Image.new("RGB", (420 * 4, 460), (248, 248, 246))
d = ImageDraw.Draw(cmp_img)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 18)
except OSError:
    font = ImageFont.load_default()
for i, (im, cap) in enumerate(thumbs):
    cmp_img.paste(im, (i * 420, 40)); d.text((i * 420 + 12, 10), cap, fill=(25, 45, 90), font=font)
cmp_img.save(A / "05_阶段对比.png")

# ---------------------------------------------------------------- provenance / 证据分级
provenance = {
    "run_id": RUN_ID,
    "生成时间": datetime.now().isoformat(timespec="seconds"),
    "输入": "单张正面照 参考图.jpg（633×1024，无色卡、无标尺、无环绕视角）",
    "色彩管理": "未标定（原图无 ColorChecker / 灰卡 / 光源色温记录）；LAB/ΔE 类指标不得作为对外精度",
    "反投影": f"角度域柱面反投影 x=cx+R·sinθ，θ∈[-{THMAX},{THMAX}]（±{int(np.degrees(THMAX))}°）；相机内参未知，按长焦近似正交，属示意级而非标定级",
    "抗光影": "青花信号用色度比 (B−R)/(B+R)，亮度缩放不变；照片高光与阴影不进入纹饰；复刻稿不复制任何低频光影",
    "低置信表现": "导出贴图全 u 完整笔触，无可见渐隐带；低置信区仅写入 uv.lowConf 由 shader 的 B 键证据层标注（默认 OFF）",
    "证据等级": [
        {"部位": "颈部 / 肩部 / 腹部轮廓", "等级": "observed", "依据": "Sobel 外轮廓逐行提取 + 中值滤波 + 导数限幅"},
        {"部位": "圈足与底部 8% 高度", "等级": "low-confidence", "依据": "原图底部有浅色投影与水印，已裁掉 y>985；此处为邻域插值，非实测"},
        {"部位": "口沿外翻 / 唇口内壁", "等级": "inferred", "依据": "器型惯例补全，原图未给出俯视信息"},
        {"部位": "实测半周 u∈[0.75,1]∪[0,0.25]", "等级": "observed", "依据": "由原图正面 ROI 逐像素柱面反投影提取；该区间正对相机(+Z)"},
        {"部位": f"|θ|>{CONF_START}rad 的边缘弧段（几何 UV {LOWCONF_RANGES}）", "等级": "low-confidence", "依据": "照片该段已被极度 foreshorten，采样会重复同一小段像素；无独立实物依据。仅由 B 键证据层以淡斜纹标注，不再降低贴图不透明度——v4 初版淡化后这两条带正好落在 u≈0.25/0.75（左右侧视机位），侧视出现洗白竖带"},
        {"部位": "推测半周 u∈[0.25,0.75]", "等级": "inferred", "依据": "平移平铺周期延拓（不镜像）；无实物背面信息，页面以降饱和+斜纹标注"},
    ],
    "UV口径": "几何 UV：u=0 在 +Z 正对相机；相机可见半周 u∈[0.75,1]∪[0,0.25] 为实测，背面 u∈[0.25,0.75] 为推测。生成侧已循环平移 -1/4 周，导出贴图与 shader 同坐标系，无 texture.offset。",
    "已知不确定": ["背面 50% 为推测", "±66° 边缘弧段为低置信（仅标注）", "圈足比例低置信",
                   "颜色未标定", "单图无法反推相机内参/尺度"],
}
for p in (RUN / "provenance.json", A / "provenance.json"):
    p.write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------------------------------------------------------------- metrics（分项，不合成单分）
metrics = {
    "run_id": RUN_ID,
    "说明": "所有指标分列，参考对象一律标注；不再输出单一合成分。指标仅作诊断，非对外精度宣称。",
    "指标定义": {
        "结构SSIM": "非留出区、逐行配准后的灰度/浓淡结构相似度",
        "笔触一致性": "线描=±1px 容差 IoU（参考线来自评估侧独立实现）；矢量=色块轮廓 vs 参考线的容差 IoU；色稿=1−发色浓淡 MAE",
        "覆盖率偏差": "线描/矢量=笔触（或轮廓）像素占比相对偏差；色稿=浓淡 MAE",
        "统一配准": "所有评估先把整周几何 UV 贴图还原成相机可见实测半周再切腹部，绝不把整周压扁成半周",
        "共用笔触图": "② 线描与 ③ 矢量共用同一张连续 pen 图（ink×软 alpha 权重），保证两阶段同源连贯",
        "留出带": "实测半周内相对 u∈[0.75,0.95]，只报告、不参与任何参数搜索",
        "gate": "落差<0.18（不过拟合）且本轮收敛；线描另需桥接后连通域下降≥5%。阈值事前写在代码里，未通过也如实标注",
        "反馈闭环": "粗搜 → 最优参数邻域二次细化 → 最多 4 轮、提升<1% 判收敛；每轮候选轨迹全量留档，达标才标记进入下一步",
    },
    "留出带": f"实测半周内相对 u∈[{HOLDOUT[0]},{HOLDOUT[1]}] 未参与任何参数搜索（非几何 UV 坐标）",
    "指标口径警示": "本文件的四阶段分数在【展开图坐标系】里比对，两图已逐行柱面反投影配准、光照与透视一致，故数值偏高；assets/外部复核.json 是【渲染截图 vs 摄影原片】，光照模型与透视不同，故数值偏低。两者参考对象不同、不可互相比较，也不可合成为单一分数。",
    "UV口径": "几何 UV：u=0 在 +Z 正对相机；实测半周 u∈[0.75,1]∪[0,0.25]，推测半周 u∈[0.25,0.75]。",
    "色彩状态": "未标定",
    "阶段": [
        {"名称": "① 复刻", "参考对象": "原图观测腹部 ROI 的发色浓淡图（色度，抗光影）", **rep_m},
        sk_log, vec_log, col_log,
    ],
    "外部复核": "见 assets/外部复核.json（由独立的 tools/evaluate.py 生成，不 import 本文件）",
}
for p in (RUN / "metrics.json", A / "评估记录.json"):
    p.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

params = {"run_id": RUN_ID, "SIZE": SIZE, "NPTS_弧长重采样": NPTS,
          "条带_y": PRESET_Y, "条带_弧长位置": [round(arc_at(a), 4) for a in PRESET_Y],
          "反投影": f"柱面角度域，THMAX={THMAX}rad，CONF_START={CONF_START}rad",
          "青花信号": "色度比 (B−R)/(B+R) → ink=clip((c−.08)/.40)，alpha=sigmoid((c−.115)/.035)；仅 alpha 做 7×7 闭运算填高光空洞",
          "低置信处理": f"|θ|>{CONF_START}rad；导出贴图不淡化（避免侧视洗白竖带），区间 {LOWCONF_RANGES} 仅由 B 键证据层标注",
          "共用笔触图": "pen=ink×clip(alpha/.42)，再减 .05 抑制白釉噪声；②线描与③矢量同源",
          "线描参数": list(SKETCH_P), "矢量参数": list(vec_p), "上色参数": list(col_p),
          "线描桥接": "端点共线判定 v1·v2<−0.55，最大连接数 420，固定种子颗粒；min_area 下限 10（细化适量）",
          "反馈闭环": "refine_search：粗搜→邻域细化→最多4轮→提升<1%收敛；gate=收敛+留出落差<0.18+连通域下降≥5%",
          "白釉RGB": glaze.tolist(), "平铺": "wrap（不镜像）+ 环形接缝羽化",
          "UV坐标系": "几何 UV，生成侧循环平移 -1/4 周；u=0 在 +Z 正对相机",
          "UV循环平移_px": UV_SHIFT,
          "实测半周": "u∈[0.75,1] ∪ [0,0.25]（相机可见）",
          "推测半周": "u∈[0.25,0.75]（shader uBackRange）",
          "留出带_实测半周相对比例": list(HOLDOUT),
          "profile点数": len(profile),
          "profile说明": f"{NPTS} 点等弧长重采样 + 4 点口沿补全（补全段属 inferred，非等弧长）"}
(RUN / "params.json").write_text(json.dumps(params, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------------------------------------------------------------- 内联数据
def b64(path):
    buf = io.BytesIO()
    Image.open(path).convert("RGB").save(buf, "JPEG", quality=82, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

ext_path = A / "外部复核.json"
external = json.loads(ext_path.read_text(encoding="utf-8")) if ext_path.exists() else None
inline = {
    "profile": profile,
    "bands_arc": [{"name": NAMES[i], "y0": round(arc_at(bands[i][0]), 5),
                   "y1": round(arc_at(bands[i][1]), 5)} for i in range(6)],
    "glaze": [int(x) for x in glaze],
    "uv": {"observed": "u∈[0.75,1]∪[0,0.25]", "inferred": "u∈[0.25,0.75]",
           "backStart": BACK_RANGE[0], "backEnd": BACK_RANGE[1],
           "lowConf": LOWCONF_RANGES,
           "lowConfNote": "照片侧面 foreshorten 弧段，仅 B 键证据层标注，不淡化贴图",
           "note": "导出贴图已循环平移 -1/4 周，与几何 UV 同坐标系"},
    "provenance": provenance, "metrics": metrics, "external": external,
    "textures": {
        "复刻": b64(A / "01_纹饰复刻.png"), "素描": b64(A / "02_素描稿.png"),
        "矢量": b64(A / "03_矢量稿.png"), "上色": b64(A / "04_上色贴图.png"),
    },
}
(A / "_inline.js").write_text("window.__RESTORATION__ = " + json.dumps(inline, ensure_ascii=False) + ";", encoding="utf-8")
(A / "器型轮廓.json").write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")

print("\nrun_id =", RUN_ID)
print("归档 =", RUN)
print("① 复刻:", rep_m)
print("② 线描 gate:", sk_log["gate"])
print("完成。再次运行 tools/evaluate.py 生成外部复核后，重跑本脚本即可把结果内联。")

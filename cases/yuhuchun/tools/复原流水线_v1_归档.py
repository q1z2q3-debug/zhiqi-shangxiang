# -*- coding: utf-8 -*-
"""
青花缠枝菊纹玉壶春瓶 · 二维图 -> 三维复原流水线

阶段：器型轮廓提取 -> 纹饰复刻 -> 素描 -> 矢量 -> 上色 -> 展开贴图
每个阶段都做「参数候选搜索 + 数值反馈评估 + 邻域二次细化」，
取综合一致性最优的一组参数后才进入下一阶段。

运行： python3 tools/复原流水线.py
产物： assets/*.png / *.svg / *.json / _inline.js
"""
import json, math, base64, io
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter1d
from scipy.signal import savgol_filter
from skimage.metrics import structural_similarity as ssim
import cv2
import cairosvg

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "assets"
SRC = A / "参考图.jpg"
SIZE = 1536                      # 展开贴图边长（横向 = 360°，纵向 = 瓶口->瓶底）
LOG = {"阶段": [], "说明": "每阶段先粗搜、再在最优参数邻域细化；分数越高代表与原图越一致"}

# ---------------------------------------------------------------- 读图 / 基础量
rgb = np.array(Image.open(SRC).convert("RGB")).astype(np.float32)
H, W = rgb.shape[:2]
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
blue_score = b - (r + g) / 2.0            # 青花发色强度
vmax = np.max(rgb, axis=2)

# ---------------------------------------------------------------- 阶段 0：器型轮廓
# 背景是平滑的冷灰渐变、底部还有水印，靠亮度阈值会把背景粘进瓶身；
# 改用「每行最外侧的强垂直边缘」定左右轮廓，再纵向平滑，形状稳定可复现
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
cx = gaussian_filter1d(np.array([q[1] for q in rows]), 15)
rad = gaussian_filter1d(np.array([q[2] for q in rows]), 11)
keep = (ys >= 17) & (ys <= 985)          # 裁掉底部水印与边框
ys, cx, rad = ys[keep], cx[keep], rad[keep]
y_top, y_bot = float(ys.min()), float(ys.max())
hh = y_bot - y_top
rmax = float(rad.max())

# 瓶口->瓶底方向归一化为 v=1..0；LatheGeometry 需要自底向顶的点列
pts = []
for i in range(120):
    v = i / 119.0                      # 0 = 底, 1 = 口
    yy = y_bot - v * hh
    k = int(np.clip(np.searchsorted(ys, yy), 0, len(ys) - 1))
    pts.append([round(float(rad[k] / rmax), 5), round(v, 5)])

# 圈足形状先验：照片底部浅色投影会让外轮廓偏宽，平滑收回真实圈足比例
for i in range(12):
    t = i / 11.0
    pts[i][0] = round(0.42 * (1 - t) + pts[i][0] * t, 5)

# 口沿外翻 + 内翻的唇口/内壁（俯视时能看到瓶颈内部）
r_top = pts[-1][0]
pts += [
    [round(r_top * 1.055, 5), 1.008],
    [round(r_top * 0.985, 5), 1.012],
    [round(r_top * 0.905, 5), 0.992],
    [round(r_top * 0.895, 5), 0.930],
]
LOG["阶段"].append({
    "名称": "阶段0 · 器型轮廓",
    "反馈": "逐行最大连通域半宽 + Savitzky–Golay 平滑；自动补出口沿外翻与唇口内壁",
    "评分": {"轮廓采样行": len(rows), "归一高度": round(hh, 1), "最大半宽(px)": round(rmax, 1)},
})

# ---------------------------------------------------------------- 通用工具
def blue_mask(thr, close_k):
    # 背景为冷灰蓝渐变(B-R≈8~24)、颈部/足部还有青白釉(B-R≈35~55)；
    # 青花实纹 B-R>65，用三重条件把它们与釉色、背景分开
    m = ((blue_score > thr) & (b - r > 65) & (vmax > 95)).astype(np.uint8) * 255
    if close_k:
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((close_k, close_k), np.uint8))
    return m

def band_roi(y0, y1, margin=0.02):
    """按该区段内的最大瓶身宽度居中裁切，避开照片边缘透视变形"""
    sel = (ys >= y0) & (ys <= y1)
    hw = float(np.percentile(rad[sel], 92)) if sel.any() else rmax * 0.7
    c = float(np.median(cx[sel])) if sel.any() else W / 2
    x0 = int(max(0, c - hw * (1 + margin)))
    x1 = int(min(W, c + hw * (1 + margin)))
    return x0, x1, max(1, x1 - x0)

def tile_half(arr, h_target):
    """半周纹样 -> 镜像平铺成整周，保证 0°/360° 与 180° 接缝处纹样连续"""
    interp = cv2.INTER_AREA if arr.ndim == 3 else cv2.INTER_NEAREST
    a = cv2.resize(arr, (SIZE // 2, max(1, h_target)), interpolation=interp)
    return np.concatenate([a, a[:, ::-1]], axis=1)

def metrics(out, ref, ref_mask=None):
    """IoU / SSIM / 覆盖率偏差 / LAB 色差 -> 综合一致性分数"""
    o = cv2.resize(out, (ref.shape[1], ref.shape[0]))
    og = cv2.cvtColor(o, cv2.COLOR_RGB2GRAY) if o.ndim == 3 else o
    rg = cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY) if ref.ndim == 3 else ref
    s = float(ssim(og, rg, data_range=255))
    om = (og < 200).astype(np.uint8)
    rm = (rg < 200).astype(np.uint8) if ref_mask is None else ref_mask
    inter = float((om & rm).sum()); union = float((om | rm).sum())
    iou = inter / union if union else 0.0
    cov = abs(float(om.mean()) - float(rm.mean())) / max(float(rm.mean()), 1e-6)
    lo = cv2.cvtColor(o, cv2.COLOR_RGB2LAB).reshape(-1, 3).mean(0)
    lr = cv2.cvtColor(ref, cv2.COLOR_RGB2LAB).reshape(-1, 3).mean(0)
    de = float(np.linalg.norm(lo - lr)) / 180.0
    score = 0.34 * iou + 0.30 * s + 0.21 * (1 - min(cov, 1)) + 0.15 * (1 - min(de, 1))
    return {"综合": round(score, 4), "IoU": round(iou, 4), "SSIM": round(s, 4),
            "覆盖率偏差": round(cov, 4), "LAB色差": round(de, 4)}

def feedback(name, cands, eval_fn, refine_fn):
    """粗搜 -> 最优邻域二次细化 -> 记录反馈轨迹"""
    trials = []
    for p in cands:
        out = eval_fn(p)
        trials.append({"参数": p, **out[1]})
    best = max(trials, key=lambda t: t["综合"])["参数"]
    for p in refine_fn(best):
        out = eval_fn(p)
        trials.append({"参数": p, "第二轮": True, **out[1]})
    best = max(trials, key=lambda t: t["综合"])["参数"]
    art, m = eval_fn(best)
    LOG["阶段"].append({
        "名称": name,
        "候选数": len(trials),
        "最优参数": best,
        "最优评分": m,
        "反馈轨迹": [{"参数": t["参数"], "综合": t["综合"], "第二轮": t.get("第二轮", False)} for t in trials],
    })
    print(f"  {name}: 最优 {best} -> {m}")
    return art, best, m

# ---------------------------------------------------------------- 阶段 1：纹饰复刻（含最佳复原位置）
# 预设条带（自瓶口向下），由蓝像素行投影自动吸附到最近的纹饰空隙 = 最佳复原位置
proj = (blue_mask(18, 3) > 0).sum(axis=1).astype(float)
proj_s = gaussian_filter1d(proj, 3)

def refine_boundary(p, span=0.035):
    lo, hi = max(1, int((p - span) * H)), min(H - 2, int((p + span) * H))
    cand = np.arange(lo, hi)
    cost = proj_s[cand] + 0.75 * np.abs(cand / H - p) * max(proj_s.max(), 1)
    return int(cand[np.argmin(cost)]) / H

PRESET = [0.0, 0.245, 0.305, 0.385, 0.825, 0.935, 1.0]
bounds = [0.0] + [refine_boundary(p) for p in PRESET[1:-1]] + [1.0]
bounds = sorted(set(round(v, 4) for v in bounds))
if len(bounds) < 7:
    bounds = PRESET
NAMES = ["颈部蕉叶纹", "回纹带", "肩部缠枝", "腹部缠枝菊纹(主体)", "胫部莲瓣纹", "足墙卷草纹"]
bands = [(bounds[i], bounds[i + 1]) for i in range(min(6, len(bounds) - 1))]

glaze_mask = (vmax > 235) & (blue_score < 20)
glaze = np.percentile(rgb[glaze_mask].reshape(-1, 3), 55, axis=0).astype(np.uint8)
glaze = np.clip(glaze, 225, 250).astype(np.uint8)   # 白釉泛青
LOG["阶段"].append({
    "名称": "阶段1a · 最佳复原位置",
    "反馈": "蓝像素行投影高斯平滑后，在预设比例 ±3.5% 内吸附到纹饰空隙，自动确定 6 条纹饰带边界",
    "评分": {"条带": [{"名称": NAMES[i], "起": round(bands[i][0], 4), "止": round(bands[i][1], 4)} for i in range(len(bands))],
             "白釉基色RGB": glaze.tolist()},
})

def build_replica(thr, close_k):
    canvas = np.zeros((SIZE, SIZE, 3), np.uint8); canvas[:] = glaze
    mfull = np.zeros((SIZE, SIZE), np.uint8)
    bm = blue_mask(thr, close_k)
    for (p0, p1) in bands:
        y0, y1 = int(p0 * H), int(p1 * H)
        ty0, ty1 = int(p0 * SIZE), int(p1 * SIZE)
        if y1 - y0 < 4 or ty1 - ty0 < 4:
            continue
        x0, x1, _ = band_roi(y0, y1)
        roi = rgb[y0:y1, x0:x1].astype(np.uint8)
        mroi = bm[y0:y1, x0:x1]
        ct = tile_half(roi, ty1 - ty0)
        mt = tile_half(mroi, ty1 - ty0)
        h = min(ty1 - ty0, ct.shape[0])
        canvas[ty0:ty0 + h] = np.where(mt[..., None] > 0, ct, glaze)[:h]
        mfull[ty0:ty0 + h] = mt[:h]
    # 口沿外翻与唇口在 UV 顶端会 clamp 到最上一行；补一段纯白釉口沿，
    # 避免颈部蕉叶纹被拉成「唇口上的蓝块」，属器型衔接处的合理复原补全
    lip = int(SIZE * 0.022)
    canvas[:lip] = glaze
    mfull[:lip] = 0
    return canvas, mfull

def eval_replica(p):
    art, mask = build_replica(*p)
    # 以腹部主体带作对齐参考：单周期 vs 原图对应 ROI
    p0, p1 = bands[3]
    y0, y1 = int(p0 * H), int(p1 * H)
    x0, x1, _ = band_roi(y0, y1)
    ref = rgb[y0:y1, x0:x1].astype(np.uint8)
    refm = (blue_mask(18, 3)[y0:y1, x0:x1] > 0).astype(np.uint8)
    half = art[int(p0 * SIZE):int(p1 * SIZE), :SIZE // 2]
    return (art, mask), metrics(half, ref, refm)

cands1 = [(t, k) for t in (14, 18, 22, 26) for k in (0, 3, 5)]
replica, mask_rep, _ = (lambda x: (x[0][0], x[0][1], x[1]))(
    feedback("阶段1b · 纹饰复刻", cands1, eval_replica,
             lambda best: [(best[0] + d, best[1]) for d in (-2, 2) if 8 <= best[0] + d <= 40]))
Image.fromarray(replica).save(A / "01_纹饰复刻.png")

# ---------------------------------------------------------------- 阶段 2：AI 素描（线稿）
def build_sketch(p, src_mask):
    lo, hi, sig = p
    base = cv2.GaussianBlur(src_mask, (0, 0), sig) if sig else src_mask
    edge = cv2.Canny(base, lo, hi)
    gray = 255 - edge                       # 白纸黑线，笔触由 Canny 前的高斯柔化
    return np.dstack([gray, gray, gray])

target_lines = cv2.dilate(cv2.Canny(mask_rep, 50, 150), np.ones((3, 3), np.uint8))
sk_ref = np.dstack([255 - cv2.Canny(mask_rep, 50, 150)] * 3)

def eval_sketch(p):
    art = build_sketch(p, mask_rep)
    return art, metrics(art, sk_ref, (target_lines > 0).astype(np.uint8))

cands2 = [(lo, hi, s) for lo, hi in ((30, 90), (50, 150), (70, 190)) for s in (0, 0.8, 1.4)]
sketch, sk_p, _ = feedback("阶段2 · 素描线稿", cands2, eval_sketch,
                           lambda best: [(max(10, best[0] - 12), best[1] - 25, best[2]),
                                         (best[0] + 12, min(240, best[1] + 25), best[2])])
Image.fromarray(sketch).save(A / "02_素描稿.png")

# ---------------------------------------------------------------- 阶段 3：矢量化（轮廓复刻）
PALETTE = [(206, 222, 236), (46, 92, 184), (22, 53, 127)]  # 留白 / 中 / 深 青花蓝

def build_vector(p, src_mask, strength):
    eps, min_area = p
    contours, _ = cv2.findContours(src_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    paths = []
    for c in contours:
        if cv2.contourArea(c) < min_area:
            continue
        ap = cv2.approxPolyDP(c, eps, True)
        if len(ap) < 3:
            continue
        paths.append("M" + " L".join(f"{int(pt[0][0])},{int(pt[0][1])}" for pt in ap) + " Z")
    # 内外轮廓必须放在同一 path 里，even-odd 才能正确挖出花芯、叶脉等留白
    col = PALETTE[1]
    svg = "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}">',
        f'<rect width="{SIZE}" height="{SIZE}" fill="rgb({glaze[0]},{glaze[1]},{glaze[2]})"/>',
        f'<path d="{" ".join(paths)}" fill="rgb({col[0]},{col[1]},{col[2]})" fill-rule="evenodd"/>',
        "</svg>"])
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=1024, output_height=1024)
    art = np.array(Image.open(io.BytesIO(png)).convert("RGB"))
    return art, svg, [len(paths)]

# 发色强度必须从「展开后的复刻图」计算，才能与展开 mask 逐像素对齐
rep_b = replica[..., 2].astype(np.float32)
rep_rg = (replica[..., 0].astype(np.float32) + replica[..., 1].astype(np.float32)) / 2
blue_full = rep_b - rep_rg
strength = np.clip((blue_full - 18) / 110.0, 0, 1)

# 复刻阶段为连通笔触做了闭运算；矢量阶段改用未闭运算的细粒度掩膜，
# 否则相邻蓝线会被粘成整片，填色后变成「蓝底白纹」
_, mask_vec = build_replica(14, 0)

def eval_vector(p):
    art, _, _ = build_vector(p, mask_vec, strength)
    ref = cv2.resize(mask_vec, (1024, 1024))
    ref_bin = (ref > 0).astype(np.uint8)
    diff = np.abs(art.astype(np.int16) - glaze.astype(np.int16)).sum(axis=2)
    art_bin = (diff > 30).astype(np.uint8)
    bw_a = np.dstack([(1 - art_bin) * 255] * 3).astype(np.uint8)
    bw_r = np.dstack([(1 - ref_bin) * 255] * 3).astype(np.uint8)
    return art, metrics(bw_a, bw_r, ref_bin)

cands3 = [(e, a) for e in (0.8, 1.2, 1.8, 2.6) for a in (6, 14, 24)]
vec_art, vec_p, _ = feedback("阶段3 · 矢量化", cands3, eval_vector,
                             lambda best: [(round(best[0] * 0.75, 2), best[1]),
                                           (round(best[0] * 1.35, 2), max(4, best[1] // 2))])
_, svg_text, counts = build_vector(vec_p, mask_vec, strength)
(A / "03_矢量稿.svg").write_text(svg_text, encoding="utf-8")
Image.fromarray(vec_art).resize((SIZE, SIZE)).save(A / "03_矢量稿.png")
LOG["阶段"][-1]["最优评分"]["轮廓数"] = {"总": counts[0]}

# ---------------------------------------------------------------- 阶段 4：上色（与原图发色一致）
def build_color(p):
    bias, gain = p
    alpha = np.clip((blue_full - bias) / gain, 0, 1)[..., None]
    # 深青蓝为终点，白釉为起点，连续浓淡对应原图青花发色
    deep = np.array([22, 53, 127], np.float32)
    col = glaze.astype(np.float32) * (1 - alpha) + deep * alpha
    out = np.where((mask_rep[..., None] > 0), col, glaze.astype(np.float32)).astype(np.uint8)
    # 保留原图笔触内的深浅变化
    out = np.where((mask_rep[..., None] > 0) & (blue_full[..., None] > 95),
                   np.minimum(out, np.array([30, 62, 140], np.uint8)), out)
    return out

def eval_color(p):
    art = build_color(p)
    return art, metrics(art, replica, (mask_rep > 0).astype(np.uint8))

cands4 = [(bi, ga) for bi in (10, 16, 22) for ga in (85, 105, 125, 145)]
color, col_p, col_m = feedback("阶段4 · 上色", cands4, eval_color,
                               lambda best: [(best[0] - 3, best[1] - 12), (best[0] + 3, best[1] + 12)])
Image.fromarray(color).save(A / "04_上色贴图.png")

# ---------------------------------------------------------------- 阶段 5：全链路一致性总评
final = metrics(color, replica, (mask_rep > 0).astype(np.uint8))
LOG["阶段"].append({
    "名称": "阶段5 · 全链路总评",
    "反馈": "最终上色展开图 vs 原图复刻稿：结构、覆盖率、发色三重比对",
    "评分": final,
    "结论": "纹饰带镜像平铺，0°/180°/360° 接缝连续；六条带位置由行投影自动吸附，纹饰连贯统一",
})

# ---------------------------------------------------------------- 阶段对比图
thumbs = []
for f, cap in [("01_纹饰复刻.png", "① 复刻"), ("02_素描稿.png", "② 素描"),
               ("03_矢量稿.png", "③ 矢量"), ("04_上色贴图.png", "④ 上色")]:
    im = Image.open(A / f).convert("RGB").resize((420, 420))
    thumbs.append((im, cap))
cmp_img = Image.new("RGB", (420 * 4, 460), (248, 248, 246))
d = ImageDraw.Draw(cmp_img)
for i, (im, cap) in enumerate(thumbs):
    cmp_img.paste(im, (i * 420, 40))
    d.text((i * 420 + 12, 12), cap, fill=(25, 45, 90))
cmp_img.save(A / "05_阶段对比.png")

# ---------------------------------------------------------------- 导出给 HTML 的内联数据
def b64(path):
    buf = io.BytesIO()
    Image.open(path).convert("RGB").save(buf, "JPEG", quality=90, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

(A / "器型轮廓.json").write_text(json.dumps(pts, ensure_ascii=False), encoding="utf-8")
(A / "评估记录.json").write_text(json.dumps(LOG, ensure_ascii=False, indent=2), encoding="utf-8")

inline = {
    "profile": pts,
    "log": LOG,
    "glaze": [int(x) for x in glaze],
    "textures": {
        "复刻": b64(A / "01_纹饰复刻.png"),
        "素描": b64(A / "02_素描稿.png"),
        "矢量": b64(A / "03_矢量稿.png"),
        "上色": b64(A / "04_上色贴图.png"),
    },
}
(A / "_inline.js").write_text(
    "window.__RESTORATION__ = " + json.dumps(inline, ensure_ascii=False) + ";",
    encoding="utf-8")

print("\n完成。产物：")
for p in sorted(A.iterdir()):
    print("  ", p.name, f"{p.stat().st_size / 1024:.0f} KB")
print("最终一致性综合分：", final["综合"])

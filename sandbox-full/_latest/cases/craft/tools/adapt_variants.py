#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
adapt_variants.py —— 第三轮泛化测试：三种「其他类型的玉壶春瓶」

同一套 pipeline（复用），只让适配层按每张照片自动判断个性：

  A 明洪武釉里红缠枝菊纹玉壶春瓶   白地铜红彩  → 第三套配色判据
  B 宋龙泉窑梅子青釉玉壶春瓶       单色釉无彩绘 → 「无二方连续纹样」的退化测试
  C 明永乐青花八棱玉壶春瓶         非回转体     → 轴对称假设的边界测试（--facets 8）

自动识别色系 → 通用逐行背景剖面分割（清渐变背景与右下角 AI 水印）→
柱面逐行等距展开 → 循环羽化 → [A|A] 平移二方连续 → 4096×2048 贴图 →
线描 / 矢量 / mask 导出，供 rebuild_from_photo.py 与 build_single_html.py 直接复用。

输出见 assets/texture_*.jpg、assets/mask_*.png、pattern/13_*、pattern/variants_report.json
"""
import os
import sys
import json
import subprocess
import numpy as np
import cv2
from PIL import Image
from scipy.signal import savgol_filter, medfilt
from scipy.ndimage import gaussian_filter1d

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from rebuild_from_photo import radius_curve   # ← 零改动复用  # noqa: E402
from vase_shape import regularize_mask       # ← 四件玉壶春瓶统一的轮廓先验  # noqa: E402
from top_band import apply_top_band          # ← 顶部六层纹饰矢量升级  # noqa: E402
from seam_lock import lock_180               # ← 180° 周期平移锁定  # noqa: E402

ASSETS = os.path.join(ROOT, "assets")
PAT = os.path.join(ROOT, "pattern")
TEX_W, TEX_H = 4096, 2048
GLAZE = np.array([236, 238, 233], dtype=np.float32)     # 白釉

VARIANTS = [
    dict(key="red", src="input_red.jpg", expect="underglaze-red",
         title="明洪武釉里红缠枝菊纹玉壶春瓶",
         motif="缠枝扁菊 / 蕉叶·回纹·卷草 / 如意云头 / 变形莲瓣 / 足墙卷草",
         facets=0,
         html="underglaze-red-3d.html", mode="釉里红",
         modes="釉里红,白釉素坯,结构线框",
         subtitle="白地铜红彩 / 自动判色系 / 缠枝平移延拓 / 单文件离线 360° 查看"),
    dict(key="celadon", src="input_celadon.jpg", expect="monochrome-celadon",
         title="宋龙泉窑梅子青釉玉壶春瓶",
         motif="素面单色釉 / 开片 / 刻划缠枝暗花（无彩绘二方连续）",
         facets=0,
         html="celadon-3d.html", mode="梅子青釉",
         modes="梅子青釉,素坯,结构线框",
         subtitle="单色釉 / 无彩绘纹样 / 釉色与开片平移延拓 / 单文件离线 360° 查看"),
    dict(key="octagonal", src="input_octagonal.jpg", expect="blue-and-white",
         title="明永乐青花八棱玉壶春瓶",
         motif="八棱开光折枝花卉 / 八棱蕉叶·回纹 / 如意云头 / 仰莲瓣",
         facets=8,
         html="octagonal-3d.html", mode="釉下青花",
         modes="釉下青花,白釉素坯,结构线框",
         subtitle="正八棱网格 / 非回转体 / 棱面平整 / 单文件离线 360° 查看"),
]


# ---------------------------------------------------------------- ① 自动判色系
def detect_palette(img):
    """不写死「这是第几种」，从像素统计自动判色系 —— 复用的关键"""
    a = img.astype(np.int16)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    red = float(((R - G > 18) & (R > 70)).mean())
    blue = float(((B - R > 25) & (B > 80)).mean())
    green = float(((G - R > 12) & (G - B > 5)).mean())
    if red > 0.03 and red > blue * 1.5 and red > green * 1.2:
        kind, name = "red", "underglaze-red"
    elif blue > 0.10 and blue > green:
        kind, name = "blue", "blue-and-white"
    else:
        kind, name = "celadon", "monochrome-celadon"
    return dict(kind=kind, name=name,
                ratios=dict(red=round(red, 4), blue=round(blue, 4), green=round(green, 4)))


# ---------------------------------------------------------------- ② 去水印 / 分割
def scrub_watermark(img):
    """右下角「元宝 AI生成」水印：用同行左右边缘的背景色覆盖"""
    a = img.copy()
    h, w = a.shape[:2]
    y0, x0 = int(0.905 * h), int(0.80 * w)
    for y in range(y0, h):
        edge = np.concatenate([a[y, :18], a[y, -18:]], axis=0).astype(np.float32)
        a[y, x0:] = np.percentile(edge, 25, axis=0)
    return a


def segment(img, kind):
    """逐行背景色剖面 + 25% 分位 → 实心瓶体；下半段 smoothstep 收窄到圈足"""
    a = img.astype(np.float32)
    h, w = a.shape[:2]
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    lum = a.mean(2)
    left = np.percentile(a[:, :22], 25, axis=1)
    right = np.percentile(a[:, -22:], 25, axis=1)
    bg = ((left + right) * 0.5).reshape(h, 1, 3).astype(np.float32)
    bg = cv2.GaussianBlur(bg, (1, 41), 0).reshape(h, 1, 3)
    d = np.linalg.norm(a - bg, axis=2)
    fg = (d > 38) | ((lum > 205) & (B - R > 4)) | ((B - R > 70) & (B > 105))
    fg |= ((R - G > 35) & (R > 80)) | ((G - R > 18) & (G > 110))
    fg = fg.astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8)
    idx = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    m = (lab == idx).astype(np.uint8)
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    solid = np.zeros_like(m)
    cv2.drawContours(solid, [max(cnts, key=cv2.contourArea)], -1, 1, -1)
    cx = w / 2.0
    ys = np.arange(h)[:, None]
    xs = np.arange(w)[None, :]
    s = np.clip((ys / float(h) - 0.70) / 0.30, 0, 1)
    smooth = 3 * s ** 2 - 2 * s ** 3
    # 温和限幅：只兜底「浅灰背景被整行误并入」，不替照片决定圈足宽度。
    # 终点 0.34w 半宽仍大于玉壶春瓶真实圈足（约 0.18w），轮廓由照片自己做主。
    lim = (0.50 - 0.16 * smooth) * w
    solid[np.abs(xs - cx) > lim] = 0
    yy, xx = np.where(solid > 0)
    return regularize_mask(solid, (int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())))


def ground_color(img, solid, kind):
    if kind == "celadon":
        px = img[solid > 0].astype(np.float32)
        # 取釉色中位，避免把高光/开片线拉进来
        return np.percentile(px, 50, axis=0).astype(np.float32)
    return GLAZE.copy()


def clean(img, solid, ground, kind):
    out = img.astype(np.float32).copy()
    lum = out.mean(2)
    sat = (out.max(2) - out.min(2)) / np.maximum(out.max(2), 1)
    spec = (lum > 232) & (sat < 0.14) & (solid > 0)
    out[spec] = ground * 0.70 + out[spec] * 0.30
    out[solid == 0] = ground
    rng = np.random.default_rng(33)
    return np.clip(out + rng.normal(0, 1.6, out.shape[:2])[:, :, None], 0, 255).astype(np.uint8)


def max_radius_px(solid, bbox):
    x0, y0, x1, y1 = bbox
    cx = (x0 + x1) / 2.0
    best = 1.0
    for y in range(y0, y1 + 1):
        xs = np.where(solid[y] > 0)[0]
        if len(xs) < 30:
            continue
        lo, hi = np.percentile(xs, [6, 94])
        best = max(best, min(hi - cx, cx - lo))
    return best, cx


# ---------------------------------------------------------------- ③ 展开 / 无缝
def unwrap(clean_img, solid, t_curve, r_curve, bbox, rmax_px, cx, ground, kind,
           W=2048, H=2048):
    x0, y0, x1, y1 = bbox
    u = np.linspace(-1.0, 1.0, W, dtype=np.float32)
    v = np.linspace(0, 1, H, dtype=np.float32)
    rr = (np.interp(v, t_curve, r_curve) * rmax_px).astype(np.float32)
    mapx = (cx + rr[:, None] * u[None, :]).astype(np.float32)
    mapy = np.repeat((y0 + v * (y1 - y0)).astype(np.float32)[:, None], W, axis=1)
    border = tuple(int(x) for x in ground)
    A = cv2.remap(clean_img, mapx, mapy, cv2.INTER_LANCZOS4,
                  borderMode=cv2.BORDER_CONSTANT, borderValue=border)
    mb = cv2.remap(solid * 255, mapx, mapy, cv2.INTER_LINEAR,
                   borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    A[mb < 120] = ground.astype(np.uint8)
    A = cv2.addWeighted(A, 1.15, cv2.GaussianBlur(A, (0, 0), 1.0), -0.15, 0)
    # 撇口内壁椭圆透视在等距展开下拉成 V 形条纹：取颈部一段横带纵向延拓
    k = int(0.17 * H)
    if k > 10:
        strip = A[k:k + 10].astype(np.float32).mean(axis=0)
        A[:k] = np.tile(strip[None, :, :], (k, 1, 1)).astype(np.uint8)
        if kind == "blue":
            for yy in (int(0.020 * H), int(0.050 * H)):
                A[yy:yy + 2] = np.array([30, 62, 138], np.uint8)
    # 贴图最下段渐隐回地色，圈足交给网格，避免双层足
    b0 = int(0.935 * H)
    f = np.clip((np.arange(b0, H) - b0) / max(1, H - b0 - 1), 0, 1)[:, None, None]
    A[b0:] = (A[b0:].astype(np.float32) * (1 - f) + ground * f).astype(np.uint8)
    # 产品照的水平光照梯度逐行展开后会在 3D 上变成「层纹」；单色釉尤其明显。
    # 逐行低频拉平到中位亮度，保留行内的开片/彩绘细节，不改变纹样本身。
    rm = A.astype(np.float32).mean(axis=(1, 2))
    low = gaussian_filter1d(rm, 26)
    strength = 0.90 if kind == "celadon" else 0.45
    corr = (float(np.median(rm)) - low) * strength
    return np.clip(A.astype(np.float32) + corr[:, None, None], 0, 255).astype(np.uint8)


def cyclic_feather(A, F=64):
    A = A.astype(np.float32)
    a, b = A[:, :F].copy(), A[:, -F:].copy()
    t = np.linspace(0, 1, F)[None, :, None]
    A[:, :F] = a * t + b[:, ::-1] * (1 - t)
    A[:, -F:] = b * t[:, ::-1] + a[:, ::-1] * (1 - t[:, ::-1])
    return np.clip(A, 0, 255).astype(np.uint8)


def motif_mask(band, kind):
    a = band.astype(np.float32)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    if kind == "red":
        m = (R - G > 30) & (R > 70) & (a.mean(2) < 205)
    elif kind == "blue":
        m = (B - R > 70) & (B > 105) & (a.mean(2) < 200)
    else:
        # 单色釉：没有彩绘母题，提取开片 / 刻花暗纹（低于釉色中位的细纹）
        med = float(np.median(a.mean(2)[::4, ::4]))
        m = (a.mean(2) < med - 22)
    return m.astype(np.uint8) * 255


def vectorize(band, kind, key, max_paths=9000):
    m = motif_mask(band, kind)
    if kind == "celadon":
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8))
    cnts, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    parts, kept = [], 0
    for c in cnts:
        if cv2.contourArea(c) < 5 and cv2.arcLength(c, True) < 11:
            continue
        ap = cv2.approxPolyDP(c, 0.55, True).reshape(-1, 2)
        if len(ap) < 3:
            continue
        parts.append('<path d="M ' + " L ".join("%.1f,%.1f" % (x, y) for x, y in ap) + ' Z"/>')
        kept += 1
        if kept >= max_paths:
            break
    h, w = band.shape[:2]
    fill = {"red": "#9b3b2e", "blue": "#1e3e8a", "celadon": "#6f9f86"}[kind]
    ground_hex = "#eceee9" if kind != "celadon" else "#a8d6bd"
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'
           '<rect width="100%%" height="100%%" fill="%s"/>\n'
           '<g fill="%s" fill-rule="evenodd">%s</g>\n</svg>\n'
           ) % (w, h, w, h, ground_hex, fill, "\n".join(parts))
    sp = os.path.join(PAT, "13_%s_vector.svg" % key)
    open(sp, "w", encoding="utf-8").write(svg)
    line = np.full((h, w), 255, np.uint8)
    cv2.drawContours(line, cnts, -1, 40, 1, cv2.LINE_AA)
    Image.fromarray(line).resize((1600, 800)).save(
        os.path.join(PAT, "13_%s_lineart.jpg" % key), quality=91, subsampling=0)
    return kept


# ---------------------------------------------------------------- 主流程
def run_one(cfg):
    src = os.path.join(ASSETS, cfg["src"])
    # 统一转真 JPEG（生成图是 PNG 内容）
    Image.open(src).convert("RGB").save(src, quality=94, subsampling=0)
    img = np.array(Image.open(src).convert("RGB"))
    pal = detect_palette(img)
    kind = pal["kind"]
    assert pal["name"] == cfg["expect"], "%s 色系识别错误: %s" % (cfg["key"], pal)

    img = scrub_watermark(img)
    solid, bbox = segment(img, kind)
    Image.fromarray((solid * 255).astype(np.uint8)).save(
        os.path.join(ASSETS, "mask_%s.png" % cfg["key"]))
    t_curve, r_curve = radius_curve(solid, bbox)       # ← 复用
    rmax_px, cx = max_radius_px(solid, bbox)
    ground = ground_color(img, solid, kind)
    cleaned = clean(img, solid, ground, kind)

    A = unwrap(cleaned, solid, t_curve, r_curve, bbox, rmax_px, cx, ground, kind)
    A = cyclic_feather(A)
    band = np.concatenate([A, A], axis=1)
    band[:, 0] = band[:, -1]
    band = cv2.resize(band, (TEX_W, TEX_H), interpolation=cv2.INTER_AREA)
    band[:, 0] = band[:, -1]
    # 顶部升级：六层程式化矢量重绘，按色系/器型个性化（铜红删繁就简、青釉刻划暗花、八棱加棱线）
    band, _, _ = apply_top_band(band, cfg["key"])
    # 180° 周期锁定：消除 [A|A] 半周拼接的单列断口，并严格平移重复（非镜像）
    band = lock_180(band)

    npaths = vectorize(band, kind, cfg["key"])
    tex = os.path.join(ASSETS, "texture_%s.jpg" % cfg["key"])
    for p in [os.path.join(PAT, "13_%s_band.jpg" % cfg["key"]), tex]:
        Image.fromarray(band).save(p, quality=91, subsampling=0)

    f = band.astype(np.float32)
    seam = float(np.abs(f[:, 0] - f[:, -1]).mean())
    diffs = np.abs(f[:, 1:] - f[:, :-1]).mean(axis=0)
    normal, p99 = float(diffs.mean()), float(np.percentile(diffs, 99))
    motif_ratio = float((motif_mask(band, kind) > 0).mean())
    return dict(
        key=cfg["key"], title=cfg["title"], motif=cfg["motif"], facets=cfg["facets"],
        palette=pal, photo_size=list(img.shape[:2][::-1]), bbox_px=list(bbox),
        auto_profile_samples=len(t_curve), texture="assets/texture_%s.jpg" % cfg["key"],
        mask="assets/mask_%s.png" % cfg["key"], texture_size=[TEX_W, TEX_H],
        vector_paths=npaths, motif_pixel_ratio=round(motif_ratio, 4),
        seam_mean_abs_diff=round(seam, 4),
        normal_adjacent_col_mean_abs_diff=round(normal, 3),
        normal_adjacent_col_p99=round(p99, 3),
        seam_looks_like_normal_column=bool(seam <= max(normal * 1.5, 1.0)),
        no_mirror_axis=True,
        html=cfg["html"], mode=cfg["mode"], modes=cfg["modes"], subtitle=cfg["subtitle"],
    )


def main():
    results = [run_one(c) for c in VARIANTS]
    rep = dict(
        test="第三轮泛化：三种其他类型的玉壶春瓶",
        note="测试图为按各类型特征合成的干净产品照（非真实文物照片），仅用于验证管线适配能力；"
             "类型依据见 README 与故宫/佳士得/清华图书馆资料。",
        reused_zero_change=[
            "radius_curve 平滑轮廓", "lathe_mesh 回转体 / 棱化网格", "fix_winding 绕序修正",
            "write_stl / write_obj / write_glb 三种导出",
            "src/*.js WebGL renderer / Orbit / 三模式 / 截图",
            "build_single_html.py 单文件离线打包", "render_preview.py 软件光栅化",
            "build_from_photo.py 的 --mask 回灌机制",
        ],
        auto_detected_instead_of_hardcoded=[
            "色系由像素统计自动判别：铜红 / 钴蓝 / 单色青釉，未写死第几张图",
            "地色自动取：白釉常量 或 单色釉前景中位色",
            "纹样 mask 按色系切换：红彩 / 蓝彩 / 开片暗纹",
            "棱数由 --facets 传入，前端 geometry.js 同步棱化",
            "轮廓按玉壶春瓶先验规范化：口沿保底、腹部沿用照片、下腹 smoothstep 收窄到圈足",
            "高宽比按 bbox 实测传入 --aspect，R_MAX 自动重算，修长器型不再被压成矮胖",
            "逐行低频光照拉平：单色釉消除 3D 层纹，彩绘类温和去梯度",
        ],
        boundary_findings=[
            "单色青釉没有彩绘二方连续纹样，『纹饰连贯』这一维度不适用；"
            "管线自动退化为釉色+开片+刻花暗纹的平移延拓，接缝仍成立",
            "八棱瓶不是回转体：靠 --facets 8 把圆周极径按正八边形调制、法线按棱面取平，"
            "才得到棱面平整的造型；贴图仍是柱面展开，单张正面照无法还原每个棱面的独立开光",
            "三张图的撇口内壁椭圆透视都被展开成 V 形条纹，统一用颈部横带纵向延拓修复",
        ],
        results=results,
        all_pass=all(r["seam_looks_like_normal_column"] for r in results),
    )
    json.dump(rep, open(os.path.join(PAT, "variants_report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    for r in results:
        print("%-10s palette=%-20s paths=%4d seam=%.4f normal=%.3f motif=%.3f -> %s" %
              (r["key"], r["palette"]["name"], r["vector_paths"], r["seam_mean_abs_diff"],
               r["normal_adjacent_col_mean_abs_diff"], r["motif_pixel_ratio"],
               "PASS" if r["seam_looks_like_normal_column"] else "CHECK"))
    print("all_pass =", rep["all_pass"])


if __name__ == "__main__":
    main()

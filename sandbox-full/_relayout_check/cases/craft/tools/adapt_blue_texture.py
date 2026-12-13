#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
adapt_blue_texture.py —— 「复用与个性」测试的第二件器物：青花玉壶春瓶

同一套 pipeline 里，**只替换必须个性化的部分**：
  · 配色判定：自动识别「白地蓝花」（彩陶是黑地赭黄留白）
  · 分割判据：白釉 + 钴蓝纹样 → 实心瓶体掩膜（顺带清掉角落水印与渐变背景）
  · 纹样策略：缠枝花卉不是等距几何单元，不能套 v3 的「24 枚叶纹程序化重绘」；
              改用「照片半周平移延拓 + 循环羽化」，保持游目文章的通体连贯、无起笔处
  · 器型：撇口细颈垂腹圈足、无双耳（由 rebuild_from_photo.py 的 --handles off --base ring 承接）

复用（零改动）：radius_curve 平滑轮廓、lathe_mesh 回转体、GLB/STL/OBJ 导出、
              WebGL renderer/orbit/main、build_single_html 单文件打包。

输出：
  assets/texture_blue.jpg                 4096×2048 白地蓝花无缝环带
  pattern/12_blue_seamless_band.jpg      同上（留档）
  pattern/12_blue_lineart.jpg            蓝彩纹样轮廓线描
  pattern/12_blue_vector.svg             蓝彩纹样矢量稿
  pattern/reuse_report_blue.json         复用/个性清单 + 接缝数值验证
"""
import os
import sys
import json
import subprocess
import numpy as np
import cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from rebuild_from_photo import radius_curve  # ← 直接复用，不重写  # noqa: E402
from vase_shape import regularize_mask       # ← 四件玉壶春瓶统一的轮廓先验  # noqa: E402
from top_band import apply_top_band          # ← 顶部六层纹饰矢量升级  # noqa: E402
from seam_lock import lock_180               # ← 180° 周期平移锁定  # noqa: E402

PAT = os.path.join(ROOT, "pattern")
ASSETS = os.path.join(ROOT, "assets")
SRC = os.path.join(ASSETS, "input_blue.jpg")
TEX_W, TEX_H = 4096, 2048
GLAZE = np.array([236, 238, 233], dtype=np.float32)   # 白釉（略泛青）
BLUE = np.array([30, 62, 138], dtype=np.float32)      # 钴蓝


def segment_white_blue(img):
    """逐行背景色剖面 → 实心瓶体掩膜。

    产品照的背景是沿 y 渐变的灰，但每行左右边缘就是该行真实背景色。
    用「像素与同行背景色的色差」分割，比全局阈值稳得多；
    角落白字水印是孤立小块，取最大连通域外轮廓时自然被排除。
    """
    a = img.astype(np.float32)
    h, w = a.shape[:2]
    R, ch_b = a[:, :, 0], a[:, :, 2]
    lum = a.mean(2)
    # 用 25% 分位而非中位数：左右边缘的白色水印字不会把背景色拉亮
    left = np.percentile(a[:, :22], 25, axis=1)
    right = np.percentile(a[:, -22:], 25, axis=1)
    bg = ((left + right) * 0.5).reshape(h, 1, 3).astype(np.float32)
    bg = cv2.GaussianBlur(bg, (1, 41), 0).reshape(h, 1, 3)   # 沿 y 平滑
    d = np.linalg.norm(a - bg, axis=2)
    fg = ((d > 38) |
          ((lum > 205) & (ch_b - R > 4)) |
          ((ch_b - R > 70) & (ch_b > 105))).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8)
    idx = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    m = (lab == idx).astype(np.uint8)
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    solid = np.zeros_like(m)
    cv2.drawContours(solid, [max(cnts, key=cv2.contourArea)], -1, 1, -1)
    # 几何保险：玉壶春瓶自腹部最宽处向下单调收窄到圈足，
    # 按高度分段限幅，防止浅灰背景被误并进掩膜（也顺带排除水印带）
    cx = w / 2.0
    ys = np.arange(h)[:, None]
    xs = np.arange(w)[None, :]
    v = ys / float(h)
    s = np.clip((v - 0.70) / 0.30, 0, 1)
    smooth = 3 * s ** 2 - 2 * s ** 3
    lim = (0.50 - 0.28 * smooth) * w     # 0.50w → 0.22w 平滑单调收窄
    solid[np.abs(xs - cx) > lim] = 0
    ys2, xs2 = np.where(solid > 0)
    return solid, (int(xs2.min()), int(ys2.min()), int(xs2.max()), int(ys2.max()))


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


def clean_photo(img, solid):
    """掩膜外填白釉（去背景/水印），压掉镜面高光但保留青花浓淡"""
    out = img.astype(np.float32).copy()
    lum = out.mean(2)
    sat = (out.max(2) - out.min(2)) / np.maximum(out.max(2), 1)
    spec = (lum > 228) & (sat < 0.13) & (solid > 0)
    out[spec] = GLAZE * 0.72 + out[spec] * 0.28
    out[solid == 0] = GLAZE
    # 图库水印固定在最底部左右两角，强制釉白（不影响中央圈足）
    h, w = solid.shape
    y0 = int(0.95 * h)
    out[y0:, :int(0.31 * w)] = GLAZE
    out[y0:, int(0.69 * w):] = GLAZE
    rng = np.random.default_rng(28)
    return np.clip(out + rng.normal(0, 1.8, out.shape[:2])[:, :, None], 0, 255).astype(np.uint8)


def unwrap(clean, solid, t_curve, r_curve, bbox, rmax_px, cx, W=2048, H=2048):
    """逐行等距采样成正面半周 A（不做 sinθ 反投影，避免边缘拉伸畸变）"""
    x0, y0, x1, y1 = bbox
    u = np.linspace(-1.0, 1.0, W, dtype=np.float32)
    v = np.linspace(0, 1, H, dtype=np.float32)
    rr = (np.interp(v, t_curve, r_curve) * rmax_px).astype(np.float32)
    mapx = (cx + rr[:, None] * u[None, :]).astype(np.float32)
    mapy = np.repeat((y0 + v * (y1 - y0)).astype(np.float32)[:, None], W, axis=1)
    A = cv2.remap(clean, mapx, mapy, cv2.INTER_LANCZOS4,
                  borderMode=cv2.BORDER_CONSTANT, borderValue=tuple(int(x) for x in GLAZE))
    mb = cv2.remap(solid * 255, mapx, mapy, cv2.INTER_LINEAR,
                   borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    A[mb < 120] = GLAZE.astype(np.uint8)
    A = cv2.addWeighted(A, 1.18, cv2.GaussianBlur(A, (0, 0), 1.0), -0.18, 0)
    # 撇口内壁在单张正面照里是椭圆透视，等距展开会把内壁拉成 V 形密集条纹（伪影）。
    # 个性化修复：取颈部蕉叶段的一条横带纵向延拓，并补两道口沿弦线。
    k = int(0.18 * H)
    if k > 10:
        strip = A[k:k + 10].astype(np.float32).mean(axis=0)
        top = np.tile(strip[None, :, :], (k, 1, 1)).astype(np.uint8)
        for yy in (int(0.020 * H), int(0.052 * H)):
            top[yy:yy + 2] = np.array([30, 62, 138], np.uint8)
        A[:k] = top
    # 底部渐隐：照片里的圈足是椭圆透视，展开后会在 3D 几何圈足上再画一遍形成「双层足」。
    # 让贴图最下段平滑回到釉白，圈足交给网格承担，莲瓣纹仍完整保留。
    b0 = int(0.935 * H)
    k = np.clip((np.arange(b0, H) - b0) / max(1, H - b0 - 1), 0, 1)[:, None, None]
    A[b0:] = (A[b0:].astype(np.float32) * (1 - k) + GLAZE * k).astype(np.uint8)
    return A


def cyclic_feather(A, F=28):
    """让 A 的首尾列互为对方的延续 —— 平移重复后 u=0/u=1 与半周交界都无断层"""
    A = A.astype(np.float32)
    a, b = A[:, :F].copy(), A[:, -F:].copy()
    t = np.linspace(0, 1, F)[None, :, None]
    A[:, :F] = a * t + b[:, ::-1] * (1 - t)
    A[:, -F:] = b * t[:, ::-1] + a[:, ::-1] * (1 - t[:, ::-1])
    return np.clip(A, 0, 255).astype(np.uint8)


def blue_mask(band):
    a = band.astype(np.float32)
    return ((a[:, :, 2] - a[:, :, 0] > 70) & (a[:, :, 2] > 105) &
            (a.mean(2) < 200)).astype(np.uint8) * 255


def vectorize(band, out_svg, out_lineart, out_preview, max_paths=14000):
    m = blue_mask(band)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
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
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'
           '<rect width="100%%" height="100%%" fill="#eceee9"/>\n'
           '<g fill="#1e3e8a" fill-rule="evenodd">%s</g>\n</svg>\n'
           ) % (w, h, w, h, "\n".join(parts))
    open(out_svg, "w", encoding="utf-8").write(svg)

    # 线描稿：蓝彩轮廓，白底
    line = np.full((h, w), 255, np.uint8)
    cv2.drawContours(line, cnts, -1, 35, 1, cv2.LINE_AA)
    Image.fromarray(line).resize((1600, 800)).save(out_lineart, quality=92, subsampling=0)

    tmp = out_preview + ".tmp.png"
    try:
        import cairosvg
        cairosvg.svg2png(url=out_svg, write_to=tmp, output_width=2048, output_height=1024)
    except Exception:
        subprocess.check_call(["rsvg-convert", "-w", "2048", "-h", "1024", "-o", tmp, out_svg])
    Image.open(tmp).convert("RGB").save(out_preview, quality=91, subsampling=0)
    os.remove(tmp)
    return kept


def main():
    img = np.array(Image.open(SRC).convert("RGB"))
    solid, bbox = segment_white_blue(img)
    # 形制修复：单图底部分割会把浅灰桌面 / 水印缺口并进掩膜，使下腹半径反弹外凸，
    # 回转后出现一圈「托盘」把瓶子劈成上下两截。统一按玉壶春瓶先验从最大腹径单调收窄。
    solid, bbox = regularize_mask(solid, bbox)
    # 导出给 rebuild_from_photo.py --mask 复用：两处轮廓必须来自同一份个性化掩膜
    Image.fromarray((solid * 255).astype(np.uint8)).save(os.path.join(ASSETS, "mask_blue.png"))
    t_curve, r_curve = radius_curve(solid, bbox)      # ← 复用彩陶罐同一函数
    rmax_px, cx = max_radius_px(solid, bbox)
    clean = clean_photo(img, solid)

    A = unwrap(clean, solid, t_curve, r_curve, bbox, rmax_px, cx)
    A = cyclic_feather(A, F=64)
    band = np.concatenate([A, A], axis=1)             # 平移二方连续，非镜像
    band[:, 0] = band[:, -1]
    band = cv2.resize(band, (TEX_W, TEX_H), interpolation=cv2.INTER_AREA)
    band[:, 0] = band[:, -1]
    # 顶部升级：撇口椭圆透视不再纵向延拓，改按真实分层矢量重绘口沿/颈/肩
    band, _, _ = apply_top_band(band, "blue")
    # 180° 周期锁定：消除 [A|A] 半周拼接的单列断口，并严格平移重复（非镜像）
    band = lock_180(band)

    npaths = vectorize(band,
                       os.path.join(PAT, "12_blue_vector.svg"),
                       os.path.join(PAT, "12_blue_lineart.jpg"),
                       os.path.join(PAT, "12_blue_vector_preview.jpg"))
    for p in [os.path.join(PAT, "12_blue_seamless_band.jpg"),
              os.path.join(ASSETS, "texture_blue.jpg")]:
        Image.fromarray(band).save(p, quality=91, subsampling=0)

    f = band.astype(np.float32)
    seam = float(np.abs(f[:, 0] - f[:, -1]).mean())
    diffs = np.abs(f[:, 1:] - f[:, :-1]).mean(axis=0)
    normal, p99 = float(diffs.mean()), float(np.percentile(diffs, 99))
    blue_ratio = float((blue_mask(band) > 0).mean())
    rep = dict(
        object="青花缠枝花卉纹玉壶春瓶（明洪武风格：撇口 / 细颈 / 垂腹 / 圈足）",
        palette_auto_detected="white-ground blue-flower",
        reused_zero_change=[
            "radius_curve 平滑轮廓", "lathe_mesh 回转体网格", "fix_winding 绕序修正",
            "write_stl / write_obj / write_glb 三种模型导出",
            "src/*.js 的 WebGL renderer / Orbit / 三模式切换 / 截图",
            "build_single_html.py 单文件离线打包", "render_preview.py 软件光栅化预览",
            "assets/mask_blue.png 经 --mask 回灌轮廓重建，展开与建模同源",
        ],
        personalized=[
            "逐行背景色剖面 + 25% 分位分割，排除渐变背景与图库白字水印",
            "掩膜外填白釉；配色归一：釉白 #eceee9 / 钴蓝，不做黑地赭黄处理",
            "下半段按 smoothstep 平滑单调收窄到圈足，消除腹足台阶",
            "形制修复：四件玉壶春瓶统一走 tools/vase_shape.py 的轮廓先验——"
            "口沿保底、最大腹径以下严格单调收窄到约腹径 45% 的圈足，杜绝下腹局部外凸「分成两端」",
            "撇口内壁的椭圆透视伪影用颈部蕉叶段纵向延拓修复，并补两道口沿弦线",
            "纹样策略：缠枝花卉非等距几何单元 → 照片半周平移延拓 + 循环羽化，"
            "不套 v3 的 24 枚叶纹程序化重绘，也不产生镜像对称中心",
            "贴图最下段渐隐回釉白，圈足交给网格承担，避免双层足",
            "器型：--blend 1.0 纯自动轮廓（撇口/细颈/垂腹/圈足），--handles off，--base ring",
            "--all-textured：全部母线点用贴图，不露赭色素胎",
            "纹饰层次按本器：口沿卷草 / 颈部蕉叶·回纹·卷草 / 肩部如意云头 / 腹部缠枝花卉 / 近足莲瓣 / 足墙卷草",
        ],
        known_limits=[
            "单张正面照看不到背面，背面为正面半周的平移延拓（合理推断，非实物扫描）",
            "口沿与圈足的椭圆透视展开后仍有轻微弧线分层感",
            "图库水印已基本清除，最底部仍有极淡残留",
        ],
        differences_vs_painted=[
            "配色反转：白地蓝花 vs 黑地赭黄留白",
            "器型：撇口细长颈垂腹圈足 vs 短颈鼓腹双耳罐",
            "附件：无双耳 vs 对称环形双耳",
            "母题：缠枝花卉（藤蔓+花叶） vs 两排等距素面梭形留白叶纹",
            "周期：非等距散点连续 vs 24 枚按 2π/24 整除排布",
            "分层：颈部三层 + 肩 + 腹 + 近足 + 足墙，比彩陶更密",
        ],
        photo_size=list(img.shape[:2][::-1]), bbox_px=list(bbox),
        auto_profile_samples=len(t_curve), texture_size=[TEX_W, TEX_H],
        blue_pixel_ratio=round(blue_ratio, 4),
        vector_paths=npaths,
        seam_mean_abs_diff=round(seam, 4),
        normal_adjacent_col_mean_abs_diff=round(normal, 3),
        normal_adjacent_col_p99=round(p99, 3),
        seam_looks_like_normal_column=bool(seam <= max(normal * 1.5, 1.0)),
        no_mirror_axis=True,
        note="u=0/u=1 与半周交界均为同一相位；游目式二方连续，转一圈找不到起笔处。",
    )
    json.dump(rep, open(os.path.join(PAT, "reuse_report_blue.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("bbox", bbox, "profile samples", len(t_curve), "blue ratio", round(blue_ratio, 4))
    print("vector paths=%d  seam=%.4f  normal=%.3f  p99=%.3f  -> %s" %
          (npaths, seam, normal, p99, "PASS" if rep["seam_looks_like_normal_column"] else "CHECK"))
    print("done -> assets/texture_blue.jpg")


if __name__ == "__main__":
    main()

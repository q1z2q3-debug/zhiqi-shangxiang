#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
unified_band.py —— 通体线质统一 + 无竖缝（用户：「统一，而且不要有竖缝」）

上一版审核暴露：顶部六层是矢量重绘（干净锐利），腹部来自照片展开带
（笔触、光影、压缩噪声），Canny 反推的线描两者线质不统一；且 [A|A] 拼接
在 x=W/2 留有一道孤立高值列（34~48），是可见竖缝。

第一版修法把 ±90° 边界 alpha 渐隐到地色，逐列数值平了，但用户实拍发现：
自动旋转转到那一面时，这条纯地色带正对镜头 —— 青花是浅蓝竖带、彩陶是
纯黑竖缝，俯视时还贯穿罐口圆心。这一版彻底取消「淡出到任何颜色」：

  1. 无竖缝：periodize_level 把半周 A 做循环延拓后水平高斯、再四舍五入
     回 4 级色阶，使 A 的首尾互为邻居、纹样内容全程保留；三周期延展绘制
     后只裁中间段，轮廓自然跨过每个 180° 边界，不会被图像边缘硬闭合。
     整幅由同一份 A 平移重复，任意旋转角度都没有地色带、没有硬切。
  2. 线质统一：整张 4096×2048 贴图做 4 级色阶量化 → 轮廓矢量化 →
     用同一个 UnifiedPainter 重绘。彩色 = 纯色块 + 统一细描边；
     线描 = 白底 + 同一批轮廓、统一 2px 深色线；SVG = 同一批路径。
     顶部与腹部走完全相同的绘制管线，线质绝对统一。

形状仍来自当前落盘贴图（含照片实测母题、顶部六层矢量纹饰），
收敛掉的是照片光影/笔触/高光与随机斑驳噪点；色板由 k-means 自动取，
五件器物的配色个性不写死。

输出：
  pattern/16_<key>_source.jpg       统一前的源贴图存档（幂等，不覆盖）
  assets/texture_<key>.jpg          统一后的全矢量贴图（覆盖）
  pattern/16_<key>_unified.svg      整张矢量线稿（可无限放大）
  pattern/16_<key>_unified_lineart.png  4096×2048 统一线描（无损）
  pattern/16_full_lineart_all.png   五件通体统一线描汇总
  preview/unified_audit.jpg         统一前后 / 上色 / 线描 / 3D 审核总览
  pattern/unified_audit.json        量化报告
"""
import os
import sys
import json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
PAT = os.path.join(ROOT, "pattern")
PREVIEW = os.path.join(ROOT, "preview")
sys.path.insert(0, os.path.join(ROOT, "tools"))

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
if not os.path.exists(FONT):
    FONT = "/usr/share/fonts/truetype/misans/MiSans-Heavy.ttf"


def font(sz):
    return ImageFont.truetype(FONT, sz) if FONT else ImageFont.load_default()


ITEMS = [
    ("painted", "马家窑半山彩陶罐", "texture.jpg", "01_原图基准.jpg"),
    ("blue", "青花缠枝花卉纹玉壶春瓶", "texture_blue.jpg", "input_blue.jpg"),
    ("red", "釉里红缠枝菊纹玉壶春瓶", "texture_red.jpg", "input_red.jpg"),
    ("celadon", "龙泉窑梅子青釉玉壶春瓶", "texture_celadon.jpg", "input_celadon.jpg"),
    ("octagonal", "青花八棱玉壶春瓶", "texture_octagonal.jpg", "input_octagonal.jpg"),
]
BANDS = [("口沿带", 0.00, 0.10), ("颈肩带", 0.10, 0.34),
         ("主纹带", 0.34, 0.72), ("下腹带", 0.72, 0.90), ("素胎 / 圈足", 0.90, 1.00)]
EDGE = (36, 32, 26)           # 线描稿统一深色（五件完全一致，保证「统一」）
LINE_W = 2                     # 线描稿统一线宽
F = 48                         # 循环周期化的边界平滑带宽（不淡出到地色）


def ssim_gray(a, b):
    try:
        from skimage.metrics import structural_similarity as fn
        return float(fn(a, b, data_range=255))
    except Exception:
        a = a.astype(np.float64); b = b.astype(np.float64)
        ma, mb = a.mean(), b.mean()
        va, vb = a.var(), b.var()
        cov = ((a - ma) * (b - mb)).mean()
        c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
        return float(((2 * ma * mb + c1) * (2 * cov + c2)) /
                     ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2)))


def quantize(band, K=4):
    """k-means 自动取 4 级色板；最多的一类为地色，其余按到地色距离排序"""
    h, w = band.shape[:2]
    s = band[::6, ::6].reshape(-1, 3).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 24, 0.4)
    _, lab, cen = cv2.kmeans(s, K, None, crit, 4, cv2.KMEANS_PP_CENTERS)
    cen = cen.astype(np.float32)
    cnt = np.bincount(lab.ravel(), minlength=K)
    bg = int(cnt.argmax())
    rest = sorted([i for i in range(K) if i != bg],
                  key=lambda i: float(np.linalg.norm(cen[i] - cen[bg])))
    order = [bg] + rest                       # level 0 = 地色，1..3 由浅到浓
    colors = np.clip(cen[order], 0, 255).astype(np.uint8)

    # 32^3 查表，把整图 8M 像素归到最近色板级
    grid = np.zeros((32768, 3), np.float32)
    idx = np.arange(32768)
    grid[:, 0] = (idx // 1024) * 8 + 4
    grid[:, 1] = ((idx // 32) % 32) * 8 + 4
    grid[:, 2] = (idx % 32) * 8 + 4
    dist = ((grid[:, None, :] - colors[None, :, :].astype(np.float32)) ** 2).sum(2)
    lut = dist.argmin(1).astype(np.uint8)
    q = (band >> 3).astype(np.int32)
    code = q[..., 0] * 1024 + q[..., 1] * 32 + q[..., 2]
    level = lut[code]

    # 去孤立噪点（照片光影 / 随机斑驳），保留主体纹样
    core = cv2.morphologyEx((level >= 1).astype(np.uint8) * 255,
                            cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    level = np.where(core > 0, level, 0).astype(np.uint8)
    # 3×3 中值把 4 级色阶里的孤立跳变抹平，线描不再带照片的椒盐噪点
    level = cv2.medianBlur(level, 3)
    return level, colors


class UnifiedPainter:
    """同一批矢量路径，同时产出彩色贴图 / 统一线描 / SVG"""

    def __init__(self, W, H, colors):
        self.W, self.H = W, H
        self.colors = colors
        self.cim = Image.new("RGB", (W, H), tuple(int(v) for v in colors[0]))
        self.lim = Image.new("RGB", (W, H), (255, 255, 255))
        self.dc = ImageDraw.Draw(self.cim)
        self.dl = ImageDraw.Draw(self.lim)
        self.paths = []
        self.n = 0

    def poly(self, pts, fill, stroke=True):
        q = [(int(round(x)), int(round(y))) for x, y in pts]
        if len(q) < 3:
            return
        fc = tuple(int(v) for v in fill)
        self.dc.polygon(q, fill=fc)
        ec = tuple(int(v) for v in self.colors[3])
        if stroke:
            self.dc.line(q + [q[0]], fill=ec, width=1)
            self.dl.line(q + [q[0]], fill=EDGE, width=LINE_W)
        d = "M " + " L ".join("%.1f,%.1f" % (x, y) for x, y in pts) + " Z"
        sw = ' stroke="#%02x%02x%02x" stroke-width="1"' % ec if stroke else ""
        self.paths.append('<path d="%s" fill="#%02x%02x%02x"%s/>'
                          % (d, *fc, sw))
        self.n += 1

    def save_svg(self, path):
        """三周期连续矢量稿：轮廓跨过每个 180° 边界，可放大核查通体连贯"""
        c = self.colors[0]
        head = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
                'viewBox="0 0 %d %d">\n'
                '<rect width="100%%" height="100%%" fill="#%02x%02x%02x"/>\n%s\n</svg>\n'
                % (self.W, self.H, self.W, self.H,
                   *[int(v) for v in c], "\n".join(self.paths)))
        open(path, "w", encoding="utf-8").write(head)


def periodize_level(level, F=64, sigma=12):
    """让半周 A 成为**循环信号**：首尾在水平方向互为邻居，而不是淡出到地色。

    上一版把 ±90° 边界 alpha 渐隐到地色，逐列数值确实平了，但 3D 自动旋转
    转到那一面时，这条纯地色带就正对镜头 —— 青花是浅蓝竖带、彩陶是纯黑竖缝。
    这里改成循环延拓后做水平高斯、再四舍五入回 4 级色阶：
      · 边界两列因「循环相邻」自然接近，[A|A] 拼接处也连续；
      · 纹样内容全程保留，整圈任何角度都没有地色带、没有硬切；
      · 仍是 4 级纯色块，线质统一不被渐变破坏。
    """
    h = level.shape[1]
    ext = np.concatenate([level[:, -F:], level, level[:, :F]], axis=1).astype(np.float32)
    sm = cv2.GaussianBlur(ext, (0, 0), sigmaX=sigma)[:, F:F + h]
    out = level.astype(np.float32).copy()
    t = np.linspace(0, 1, F)[None, :]
    out[:, :F] = sm[:, :F] * (1 - t) + level[:, :F] * t
    out[:, -F:] = sm[:, -F:] * (1 - t[:, ::-1]) + level[:, -F:] * t[:, ::-1]
    return np.rint(np.clip(out, 0, 3)).astype(np.uint8)


def draw_unified(level, colors):
    H, W = level.shape
    P = UnifiedPainter(W, H, colors)
    # 由浅到浓逐层填充；RETR_CCOMP 的洞露出下一层色，后画层覆盖先画层
    for k in (1, 2, 3):
        m = (level >= k).astype(np.uint8) * 255
        cnts, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if hier is None:
            continue
        hier = hier[0]
        for i, c in enumerate(cnts):
            if cv2.contourArea(c) < 18:
                continue
            ap = cv2.approxPolyDP(c, 0.9, True).reshape(-1, 2)
            is_hole = hier[i][3] != -1
            fill = colors[k] if not is_hole else colors[k - 1]
            P.poly(ap, fill)
    return P


def metrics(band, line_png, level):
    H, W = band.shape[:2]
    a = band.astype(np.int16)
    d = np.abs(a[:, 1:] - a[:, :-1]).mean(axis=(0, 2))
    p99 = float(np.percentile(d, 99))
    bad = [int(i) for i in range(2, W - 3)
           if d[i] > max(3 * p99, 12) and
           d[i] > 2 * max(d[i - 2:i].max(), d[i + 1:i + 3].max())]
    h = W // 2
    lr = float(np.abs(a[:, :h] - a[:, h:]).mean())
    g = cv2.cvtColor(band, cv2.COLOR_RGB2GRAY)
    lg = cv2.cvtColor(np.array(line_png), cv2.COLOR_RGB2GRAY)
    p_color = ssim_gray(g[:, :h], g[:, h:])
    p_line = ssim_gray(lg[:, :h], lg[:, h:])
    seams = [round(float(np.abs(a[:, int(W * p) - 1] -
                               a[:, (int(W * p) + 1) % W]).mean()), 3)
             for p in (0.25, 0.50, 0.75)]
    wrap = round(float(np.abs(a[:, 0] - a[:, -1]).mean()), 3)
    edge = (lg < 160)
    cov = {name: round(float(edge[int(H * x):int(H * y)].mean()), 4)
           for name, x, y in BANDS}
    ok = (not bad and p_color >= 0.99 and p_line >= 0.99 and
          max(seams) <= 8.0 and wrap <= 3.0)
    return dict(adjacent_col_max=round(float(d.max()), 3),
                adjacent_col_p99=round(p99, 3),
                isolated_seam_columns=bad[:8], isolated_seam_count=len(bad),
                period_ssim_left_right_color=round(p_color, 4),
                period_ssim_left_right_line=round(p_line, 4),
                left_right_mean_abs_diff=round(lr, 4),
                seam_abs_diff_at_pm90_and_half=seams,
                wrap_seam_abs_diff=wrap,
                line_coverage_by_band=cov,
                pass_=bool(ok))


def main():
    os.makedirs(PAT, exist_ok=True)
    os.makedirs(PREVIEW, exist_ok=True)
    rep = dict(
        title="通体线质统一 + 无竖缝",
        method="4 级色阶量化 → 循环周期化 → 三周期延展绘制裁中间段 → "
               "同一份半周平移重复；不淡出到任何颜色，纹样自己跨边界连续",
        period="180° 平移重复（非镜像）；±90° 柱面压扁边界由循环平滑过渡，"
               "纹样内容保留、不硬造细节也不留地色竖带",
        line_style="五件共用白底 + 2px 统一深色描边；顶部与腹部同一绘制管线",
        preserved="纹样形状来自当前落盘贴图（含照片实测母题与顶部六层矢量纹饰）；"
                  "收敛掉照片光影/笔触/高光与随机斑驳噪点",
        results={})
    rows = []
    for key, name, tex, _ in ITEMS:
        tp = os.path.join(ASSETS, tex)
        srcp = os.path.join(PAT, "16_%s_source.jpg" % key)
        if not os.path.exists(srcp):
            Image.open(tp).convert("RGB").save(srcp, quality=93, subsampling=0)
        src = np.array(Image.open(srcp).convert("RGB"))
        H, W = src.shape[:2]

        # ① 线质统一 + ② 无竖缝：量化只在半周 A 上做，做循环周期化后整圈平移重复。
        #    不再有「渐隐到地色」的带子 —— 纹样自己跨 u=0 / 0.5 / 1 连续，
        #    自动旋转到任意角度都不会出现浅蓝 / 纯黑竖带。
        h = W // 2
        A = src[:, :h].astype(np.uint8)
        levelA, colors = quantize(A)
        levelA = periodize_level(levelA, F=F, sigma=12)
        # 三周期延展后统一绘制，只裁中间一段：
        # 若直接在半周/整幅上 findContours，轮廓会在图像左右边界被硬闭合，
        # 拼接处留下一道 68~100 的色块断口（3D 上就是一条竖带）。
        # 三份拼接让轮廓自然跨过每个 180° 边界，中间段两端都是连续纹样。
        ext = np.concatenate([levelA, levelA, levelA], axis=1)
        P = draw_unified(ext, colors)
        A_c = np.array(P.cim)[:, h:2 * h]
        A_l = np.array(P.lim)[:, h:2 * h]
        band = np.concatenate([A_c, A_c], axis=1)          # 严格 180° 平移重复
        line_png = Image.fromarray(np.concatenate([A_l, A_l], axis=1))

        Image.fromarray(band).save(tp, quality=95, subsampling=0)
        line_png.save(os.path.join(PAT, "16_%s_unified_lineart.png" % key))
        P.save_svg(os.path.join(PAT, "16_%s_unified.svg" % key))

        m = metrics(band, line_png, levelA)
        rep["results"][key] = dict(name=name, palette=[list(map(int, c)) for c in colors],
                                   svg_paths=P.n, **m)
        rows.append((name, np.array(Image.open(srcp).convert("RGB")), band,
                     np.array(line_png), m))
        print("%-10s 色板=%s 路径=%5d 相邻列max=%5.2f 孤立竖缝=%d 周期SSIM=%.4f -> %s" %
              (key, [list(map(int, c)) for c in colors], P.n,
               m["adjacent_col_max"], m["isolated_seam_count"],
               m["period_ssim_left_right_color"], "PASS" if m["pass_"] else "CHECK"))

    # 五件通体统一线描汇总
    LW, LH = 1600, 400
    allimg = Image.new("RGB", (LW, 5 * (LH + 34) + 70), (250, 248, 242))
    dd = ImageDraw.Draw(allimg)
    dd.text((12, 8), "五件器物 · 通体统一线描（全矢量重绘，白底 2px 统一线）",
            fill=(24, 22, 18), font=font(23))
    dd.text((12, 40), "顶部六层与腹部纹样走同一绘制管线 · 180° 周期平移 · 无拼接竖缝",
            fill=(95, 86, 70), font=font(13))
    for i, (name, _, _, lp, m) in enumerate(rows):
        y = 70 + i * (LH + 34)
        dd.text((12, y), "%s   |   矢量路径 %d   周期 SSIM %.4f   孤立竖缝 %d   %s" %
                (name, rep["results"][ITEMS[i][0]]["svg_paths"],
                 m["period_ssim_left_right_line"], m["isolated_seam_count"],
                 "PASS" if m["pass_"] else "CHECK"),
                fill=(24, 22, 18), font=font(15))
        allimg.paste(Image.fromarray(lp).resize((LW, LH), Image.LANCZOS), (0, y + 26))
    allimg.save(os.path.join(PAT, "16_full_lineart_all.png"))

    # 审核总览：统一前 / 统一后上色 / 统一线描 / 局部放大
    CW, CH, PAD, HEAD = 620, 310, 14, 96
    board = Image.new("RGB", (4 * CW + 5 * PAD, 5 * (CH + 52) + 4 * PAD + HEAD), (22, 20, 19))
    d = ImageDraw.Draw(board)
    d.text((PAD, 8), "通体线质统一 · 无竖缝 审核总览", fill=(245, 226, 190), font=font(25))
    d.text((PAD, 40), "① 统一前（照片笔触/噪点）   ② 统一后上色   ③ 统一线描（白底2px）   ④ 主纹带放大对照",
           fill=(178, 162, 138), font=font(13))
    d.text((PAD, 62), "形状保留自落盘贴图；色板 k-means 自动取；循环周期化让纹样跨 180° 边界连续，不淡出、不硬造细节",
           fill=(150, 138, 118), font=font(12))
    for i, (name, before, after, lp, m) in enumerate(rows):
        y = HEAD + i * (CH + 52 + PAD)
        d.text((PAD, y), "%s  ·  矢量路径 %d   相邻列max %.2f   孤立竖缝 %d   周期SSIM %.4f   %s" %
               (name, rep["results"][ITEMS[i][0]]["svg_paths"],
                m["adjacent_col_max"], m["isolated_seam_count"],
                m["period_ssim_left_right_color"], "PASS" if m["pass_"] else "CHECK"),
               fill=(214, 190, 150), font=font(14))
        # ④ 主纹带局部放大：上色前后各取一块，左右并排
        y0, y1 = int(H * .38), int(H * .60)
        x0, x1 = int(W * .10), int(W * .10 + 520)
        crop = np.concatenate([before[y0:y1, x0:x1], after[y0:y1, x0:x1]], axis=1)
        zoom = Image.fromarray(crop).resize((CW, CH), Image.LANCZOS)
        zoom = ImageEnhance.Contrast(zoom).enhance(1.15)
        for c, im in enumerate([Image.fromarray(before), Image.fromarray(after),
                                Image.fromarray(lp), zoom]):
            board.paste(im.resize((CW, CH), Image.LANCZOS),
                        (PAD + c * (CW + PAD), y + 24))
    board.save(os.path.join(PREVIEW, "unified_audit.jpg"), quality=92, subsampling=0)

    rep["all_pass"] = all(v["pass_"] for v in rep["results"].values())
    json.dump(rep, open(os.path.join(PAT, "unified_audit.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("all_pass =", rep["all_pass"])


if __name__ == "__main__":
    main()

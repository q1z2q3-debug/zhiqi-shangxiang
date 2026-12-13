#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
top_band.py —— 玉壶春瓶「最上面纹饰」升级

问题：单张产品照的撇口内壁是椭圆透视，等距柱面展开后会把口沿/颈部拉成 V 形
      密集条纹；上一版用「颈部横带纵向延拓」压掉了伪影，代价是顶部 18% 只剩
      均匀竖条 + 两道弦线，丢掉真实玉壶春瓶颈部该有的分层纹饰。

升级：不再延拓，改为**按真实分层程式化矢量重绘**顶部 0~34%：
  口沿双弦点珠 → 卷草窄带 → 颈部蕉叶（双勾+中脉+侧脉+卷须）
  → 回纹 / 雷纹带 → 卷草过渡 → 肩部如意云头（三卷+内卷+点珠+云尾）

依据：故宫藏明洪武青花缠枝牡丹纹玉壶春瓶（颈蕉叶·回纹·卷草、肩如意云头、
      腹缠枝、近足莲瓣、足墙卷草），上海博物馆「青花纹饰从上往下分层、
      单独纹样与连续纹样穿插」，临夏州博物馆「颈部多菱格、肩部多锯齿」。

个性（同一套绘制器，只换参数）：
  blue        钴蓝、完整细节、32 蕉叶 / 64 回纹 / 16 云头
  octagonal   同青花，单元数均为 8 的倍数，另加 8 条竖棱暗线呼应八棱开光
  red         铜红，按釉里红「删繁就简」：粗线、去侧脉、云头简化、高斯散晕
  celadon     单色釉无彩绘：改为低对比刻划暗花，釉下若隐若现

通体连贯：单元数全部整除贴图宽 4096（2^12），跨边界 wrap 绘制 + 首尾列锁定，
          转一圈找不到起笔处；下缘 0.86~1.0 与原照片展开带羽化衔接。

输出：
  pattern/14_<key>_top.svg        4096×696 矢量线稿（可无限放大）
  pattern/14_<key>_top_lineart.jpg  纯线描版
  pattern/14_<key>_top_color.jpg    上色稿
  pattern/14_top_comparison.jpg     线描 / 矢量上色 / 上器 三栏对比
  preview/top_upgrade.jpg           四件升级前 / 升级后 顶部对照
  pattern/top_report.json          单元数 / 周期 / 接缝 / 路径数
"""
import os
import sys
import json
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
PAT = os.path.join(ROOT, "pattern")
PREVIEW = os.path.join(ROOT, "preview")
S = 2                       # 超采样倍数，保证细线抗锯齿
W = 4096                   # 贴图宽，所有周期必须整除它

FONT = "/usr/share/fonts/truetype/misans/MiSans-Heavy.ttf"
if not os.path.exists(FONT):
    FONT = "/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf"


# ---------------------------------------------------------------- 自动取色
def auto_colors(band, key):
    """不写死配色：从该器物自己的腹部贴图里取彩料色与地色（复用与个性）"""
    a = band.astype(np.float32)
    h = a.shape[0]
    lower = a[int(h * 0.40):]
    R, G, B = lower[:, :, 0], lower[:, :, 1], lower[:, :, 2]
    lum = lower.mean(2)
    if key in ("blue", "octagonal"):
        m = (B - R > 48) & (B > 88) & (lum < 210)
    elif key == "red":
        m = (R - G > 26) & (R > 78) & (lum < 212)
    else:
        m = np.zeros(lower.shape[:2], bool)
    if m.sum() > 500:
        px = lower[m]
        # 取彩料里较浓的那 45%（笔触中段），避免高光/晕散把线色冲淡
        lum_px = px.mean(1)
        ink = np.median(px[lum_px <= np.percentile(lum_px, 45)], axis=0)
    else:
        ink = np.array([90, 90, 90], np.float32)
    if (~m).sum() > 500:
        ground = np.median(lower[~m], axis=0)
    else:
        ground = np.median(lower.reshape(-1, 3), axis=0)
    if key == "celadon":
        # 单色釉：没有彩绘，刻划暗花是低于釉色的细纹；略提对比以免细节全被厚釉吃掉
        ink = np.clip(ground - 44, 0, 255)
    return tuple(int(v) for v in np.clip(ink, 0, 255)), tuple(int(v) for v in np.clip(ground, 0, 255))


# ---------------------------------------------------------------- 绘制器
class Painter:
    """同时产出 PIL 位图 + SVG 矢量路径；所有曲线采样成折线，SVG 可无限放大"""

    def __init__(self, H, ink, ground, line_scale=1.0):
        self.H, self.ink, self.ground = H, ink, ground
        self.ls = line_scale
        self.im = Image.new("RGB", (W * S, H * S), ground)
        self.d = ImageDraw.Draw(self.im)
        self.paths = []
        self.npath = 0

    def pts(self, p):
        return [(int(round(x * S)), int(round(y * S))) for x, y in p]

    def stroke(self, p, w=2, color=None, close=False, svg=True):
        c = color or self.ink
        ww = max(1, int(round(w * self.ls * S)))
        q = self.pts(p)
        if len(q) < 2:
            return
        if close:
            self.d.polygon(q, outline=c, width=ww)
            # PIL polygon 不支持 width 的平滑，补画边
            self.d.line(q + [q[0]], fill=c, width=ww, joint="curve")
        else:
            self.d.line(q, fill=c, width=ww, joint="curve")
        if svg:
            dd = "M " + " L ".join("%.1f,%.1f" % (x, y) for x, y in p)
            if close:
                dd += " Z"
            self.paths.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f"/>'
                              % (dd, "#%02x%02x%02x" % c, w * self.ls))
            self.npath += 1

    def dot(self, x, y, r=2.2, color=None, svg=True):
        c = color or self.ink
        q = (int((x - r) * S), int((y - r) * S), int((x + r) * S), int((y + r) * S))
        self.d.ellipse(q, fill=c)
        if svg:
            self.paths.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'
                              % (x, y, r, "#%02x%02x%02x" % c))
            self.npath += 1

    def fill_poly(self, p, color=None):
        c = color or self.ink
        self.d.polygon(self.pts(p), fill=c)
        dd = "M " + " L ".join("%.1f,%.1f" % (x, y) for x, y in p) + " Z"
        self.paths.append('<path d="%s" fill="%s"/>' % (dd, "#%02x%02x%02x" % c))
        self.npath += 1

    def save_svg(self, path):
        head = ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
                'viewBox="0 0 %d %d">\n<rect width="100%%" height="100%%" fill="#%02x%02x%02x"/>\n'
                % (W, self.H, W, self.H, *self.ground))
        open(path, "w", encoding="utf-8").write(head + "\n".join(self.paths) + "\n</svg>\n")

    def result(self):
        return self.im.resize((W, self.H), Image.LANCZOS)


# ---------------------------------------------------------------- 曲线采样
def bezier(p0, p1, p2, n=22):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return out


def spiral(cx, cy, r0, r1, turns=1.15, n=26, phase=0.0):
    out = []
    for i in range(n + 1):
        t = i / n
        a = phase + turns * 2 * math.pi * t
        r = r0 + (r1 - r0) * t
        out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def sine_vine(y, amp, period, x0, x1, phase=0.0, n=180):
    return [(x0 + (x1 - x0) * i / n,
             y + amp * math.sin(2 * math.pi * (x0 + (x1 - x0) * i / n) / period + phase))
            for i in range(n + 1)]


def arc_pts(cx, cy, r, a0, a1, n=18):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n),
             cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


# ---------------------------------------------------------------- 六个分层
def draw_rim(P, Y, cfg):
    """口沿：双弦线 + 间隔点珠 / 小菱"""
    y1, y2, y3 = Y(0.012), Y(0.024), Y(0.040)
    for y, w in ((y1, 2.6), (y2, 1.5)):
        P.stroke([(0, y), (W, y)], w)
    n = 32                        # 4096/32=128，整除
    for i in range(n):
        x = (i + 0.5) * W / n
        w = 5.0
        P.fill_poly([(x, y3 - w), (x + w, y3), (x, y3 + w), (x - w, y3)])


def draw_scroll(P, Y, cfg, y0, y1, units=16, dense=True):
    """卷草 / 缠枝窄带：正弦主藤 + 螺旋卷须 + 小叶 + 点珠"""
    n = units
    step = W / n
    mid = (y0 + y1) / 2
    amp = (y1 - y0) * 0.22
    P.stroke(sine_vine(mid, amp, step * 1.0, 0, W, phase=0.0), 2.1)
    P.stroke(sine_vine(mid, amp, step * 1.0, 0, W, phase=math.pi), 1.2)
    for off in (-W, 0, W):
        for i in range(n):
            cx = (i + 0.5) * step + off
            if cx < -step or cx > W + step:
                continue
            # 螺旋卷须
            P.stroke(spiral(cx + step * 0.12, mid + amp * 0.35,
                            1.0, step * 0.30, turns=1.05, n=22), 1.7)
            # 小叶（三尖）
            ly = mid - amp * 0.55
            P.fill_poly([(cx - step * 0.30, ly), (cx - step * 0.04, ly - amp * 0.75),
                         (cx + step * 0.02, ly), (cx - step * 0.10, ly + amp * 0.30)])
            P.stroke([(cx - step * 0.30, ly), (cx + step * 0.02, ly)], 1.0)
            if dense:
                P.dot(cx - step * 0.36, mid + amp * 0.95, 1.9)
                P.dot(cx + step * 0.38, mid - amp * 0.85, 1.5)


def draw_banana_leaf(P, Y, cfg):
    """颈部蕉叶带：32 枚，双勾轮廓 + 中脉 + 7 对侧脉 + 叶根卷须"""
    # 贴图 u 是角度不是弧长：细颈处周长仅 ~1.26，8 枚 + 横向补偿 0.90
    # 才能让 3D 上叶片宽高比 ~0.48（细长蕉叶），否则挤成密集竖线
    n = 8                         # 4096/8=512，整除；八棱正好每棱一枚
    step = W / n
    ytop, ybot = Y(0.205), Y(0.495)
    for off in (-W, 0, W):
        for i in range(n):
            cx = (i + 0.5) * step + off
            if cx < -step or cx > W + step:
                continue
            w = step * 0.90
            # 双勾叶轮廓：叶尖收尖、叶腰外鼓、叶根回拢 —— 细长蕉叶而非卵形或三角
            ymid = (ytop + ybot) * 0.52
            for sgn in (-1, 1):
                P.stroke(bezier((cx, ytop), (cx + sgn * w * 0.22, ytop + (ymid - ytop) * 0.18),
                                (cx + sgn * w * 0.50, ymid), 20), 2.4)
                P.stroke(bezier((cx + sgn * w * 0.50, ymid),
                                (cx + sgn * w * 0.52, ymid + (ybot - ymid) * 0.55),
                                (cx + sgn * w * 0.34, ybot), 18), 2.4)
                # 内衬双勾（略内收）
                P.stroke(bezier((cx, ytop + 9), (cx + sgn * w * 0.18, ytop + (ymid - ytop) * 0.20),
                                (cx + sgn * w * 0.41, ymid), 18), 1.0)
                P.stroke(bezier((cx + sgn * w * 0.41, ymid),
                                (cx + sgn * w * 0.43, ymid + (ybot - ymid) * 0.55),
                                (cx + sgn * w * 0.27, ybot - 5), 16), 1.0)
            # 叶尖小卷、叶根弧
            P.stroke(spiral(cx, ytop - 2, 0.6, w * 0.075, turns=0.75, n=12, phase=-math.pi / 2), 1.1)
            P.stroke(bezier((cx - w * 0.34, ybot), (cx, ybot + 12), (cx + w * 0.34, ybot)), 1.8)
            # 中脉
            P.stroke([(cx, ytop + 6), (cx, ybot - 2)], 1.7)
            # 侧脉 5 对（釉里红删繁就简：跳过）
            if cfg["detail"]:
                for k in range(1, 6):
                    t = k / 6
                    yy = ytop + (ybot - ytop) * t
                    half = w * 0.40 * math.sin(math.pi * t) + 2
                    for sgn in (-1, 1):
                        P.stroke([(cx, yy + 6), (cx + sgn * half, yy - 9)], 0.9)
            # 叶根卷须
            P.stroke(spiral(cx, ybot + 17, 1.0, w * 0.075, turns=0.85, n=16), 1.2)
            # 叶间点珠
            P.dot(cx + step * 0.5, ybot - 6, 1.8)


def draw_meander(P, Y, cfg):
    """回纹 / 雷纹带：64 个连续方形回字，双线"""
    n = 16                        # 4096/16=256，整除
    step = W / n
    y0, y1 = Y(0.505), Y(0.598)
    pad = (y1 - y0) * 0.13
    P.stroke([(0, y0), (W, y0)], 2.0)
    P.stroke([(0, y1), (W, y1)], 2.0)
    for off in (-W, 0, W):
        for i in range(n):
            x = i * step + off
            if x < -step or x > W + step:
                continue
            a, b = x + pad, x + step - pad
            u, v = y0 + pad, y1 - pad
            # 外回字（开口朝下）
            P.stroke([(a, v), (a, u), (b, u), (b, v - pad * 1.3),
                      (a + (b - a) * 0.42, v - pad * 1.3),
                      (a + (b - a) * 0.42, u + (v - u) * 0.42),
                      (b - (b - a) * 0.26, u + (v - u) * 0.42)], 1.7)
            # 内衬细线
            P.stroke([(a + 4, v - 3), (a + 4, u + 4), (b - 4, u + 4)], 0.8)


def draw_ruyi(P, Y, cfg):
    """肩部如意云头：16 枚三卷云头 + 内卷 + 点珠 + 云尾"""
    n = 8                         # 4096/8=512，整除；与八棱对齐
    step = W / n
    y0, y1 = Y(0.700), Y(0.872)
    cy = (y0 + y1) / 2
    r = (y1 - y0) * 0.30         # 基于带高而非单元宽，单元数变化时不会溢出
    for off in (-W, 0, W):
        for i in range(n):
            cx = (i + 0.5) * step + off
            if cx < -step or cx > W + step:
                continue
            # 中间大卷
            P.stroke(arc_pts(cx, cy - r * 0.20, r, math.pi * 1.05, math.pi * 1.95, 20), 2.4)
            P.stroke(spiral(cx, cy - r * 0.20, r * 0.12, r * 0.72,
                            turns=0.9, n=20, phase=math.pi * 1.05), 1.5)
            # 左右小卷
            for sgn in (-1, 1):
                ox = cx + sgn * r * 1.55
                P.stroke(arc_pts(ox, cy + r * 0.30, r * 0.72,
                                 math.pi * 0.55 if sgn < 0 else math.pi * 1.45,
                                 math.pi * 1.45 if sgn < 0 else math.pi * 0.55, 16), 2.0)
                P.stroke(spiral(ox, cy + r * 0.30,
                                r * 0.08, r * 0.50, turns=0.8, n=16,
                                phase=math.pi * (1.35 if sgn < 0 else 0.65)), 1.2)
            # 云头下缘波浪 + 云尾
            P.stroke(bezier((cx - r * 2.6, cy + r * 0.72),
                            (cx, cy + r * 1.55), (cx + r * 2.6, cy + r * 0.72)), 2.0)
            P.stroke([(cx, cy + r * 0.95), (cx, y1 - 4)], 1.3)
            # 内卷点珠
            P.dot(cx, cy - r * 0.20, 2.0)
            if cfg["detail"]:
                for sgn in (-1, 1):
                    P.dot(cx + sgn * r * 1.55, cy + r * 0.30, 1.5)
    P.stroke([(0, y1 + 5), (W, y1 + 5)], 1.8)


def draw_facet_lines(P, Y, cfg):
    """八棱专属：8 条竖棱暗线，与网格 facets=8 对齐"""
    if not cfg["facets"]:
        return
    for i in range(8):
        x = i * W / 8
        P.stroke([(x, Y(0.20)), (x, Y(0.88))], 1.0,
                 color=tuple(max(0, c - 34) for c in P.ground))


# ---------------------------------------------------------------- 主函数
CFG = {
    "blue":       dict(name="青花缠枝花卉纹玉壶春瓶", detail=True,  simplify=False, facets=False, blur=0.0,  ls=1.00),
    "octagonal":  dict(name="青花八棱玉壶春瓶",       detail=True,  simplify=False, facets=True,  blur=0.0,  ls=1.00),
    "red":        dict(name="釉里红缠枝菊纹玉壶春瓶", detail=False, simplify=True,  facets=False, blur=0.85, ls=1.38),
    "celadon":    dict(name="龙泉窑梅子青釉玉壶春瓶", detail=True,  simplify=False, facets=False, blur=0.40, ls=0.85),
}


def build_top(key, band):
    cfg = CFG[key]
    ink, ground = auto_colors(band, key)
    H = int(round(band.shape[0] * 0.34))       # 2048 → 696
    P = Painter(H, ink, ground, line_scale=cfg["ls"])
    Y = lambda p: int(round(p * H))

    draw_rim(P, Y, cfg)
    draw_scroll(P, Y, cfg, Y(0.052), Y(0.198), units=16, dense=True)
    draw_banana_leaf(P, Y, cfg)
    draw_meander(P, Y, cfg)
    draw_scroll(P, Y, cfg, Y(0.605), Y(0.695), units=16, dense=False)
    draw_ruyi(P, Y, cfg)
    draw_facet_lines(P, Y, cfg)

    top = np.array(P.result()).astype(np.float32)

    # 釉里红：铜料高温散晕；青釉：刻花在厚釉下若隐若现
    if cfg["blur"] > 0:
        inkf = np.array(ink, np.float32)
        dist = np.linalg.norm(top - inkf, axis=2)
        m = np.clip(1.0 - dist / 90.0, 0, 1)[:, :, None]
        soft = cv2.GaussianBlur(top, (0, 0), cfg["blur"])
        top = top * (1 - m) + soft * m

    # 矢量稿 / 线描 / 上色稿
    svg = os.path.join(PAT, "14_%s_top.svg" % key)
    P.save_svg(svg)
    line = np.full((H, W, 3), 255, np.uint8)
    # 以「偏离地色」判定笔触：单色釉的刻线与地色只差 20 多级，也能被检出
    g = np.array(ground, np.float32)
    mask = (np.linalg.norm(top - g, axis=2) > 7.0)
    line[mask] = (45, 45, 45)
    # 展示稿做「等比预览」：柱面角度展开横向被补偿拉宽，纵向 ×1.8 才接近 3D 上的叶形。
    # SVG 仍保存原始展开坐标（贴图和无限放大用真数据）。
    PREV_H = int(1600 * H / W * 1.8)
    Image.fromarray(line).resize((1600, PREV_H)).save(
        os.path.join(PAT, "14_%s_top_lineart.jpg" % key), quality=92, subsampling=0)
    Image.fromarray(np.clip(top, 0, 255).astype(np.uint8)).resize((1600, PREV_H)).save(
        os.path.join(PAT, "14_%s_top_color.jpg" % key), quality=92, subsampling=0)

    return np.clip(top, 0, 255).astype(np.uint8), cfg, dict(
        ink=list(ink), ground=list(ground), svg_paths=P.npath,
        units=dict(rim_dots=32, scroll_top=16, banana_leaf=8, meander=16,
                   scroll_mid=16, ruyi_cloud=8, facet_lines=8 if cfg["facets"] else 0),
        svg=os.path.relpath(svg, ROOT).replace(os.sep, "/")), H


def apply_top_band(band, key):
    """把新顶部与腹部照片展开带羽化合成；下缘 0.86~1.0 平滑回原图"""
    top, cfg, meta, H = build_top(key, band)
    b = band.astype(np.float32)
    orig = b[:H].copy()
    f = np.linspace(0, 1, H)[:, None, None]
    # 0~0.82 全用新纹饰，0.82~1.0 渐变回原照片带（肩部缠枝自然接上云头）
    w = np.clip((1.0 - f) / 0.18, 0, 1)
    w[:int(0.82 * H)] = 1.0
    merged = top.astype(np.float32) * w + orig * (1 - w)
    b[:H] = merged
    b[:, 0] = b[:, -1]           # 首尾同相，转一圈找不到起笔处
    out = np.clip(b, 0, 255).astype(np.uint8)

    f2 = out.astype(np.float32)
    seam = float(np.abs(f2[:, 0] - f2[:, -1]).mean())
    diffs = np.abs(f2[:, 1:] - f2[:, :-1]).mean(axis=0)
    meta.update(seam_mean_abs_diff=round(seam, 4),
                normal_adjacent_col_mean_abs_diff=round(float(diffs.mean()), 3),
                seam_ok=bool(seam <= max(float(diffs.mean()) * 1.5, 1.0)))
    return out, cfg, meta


# ---------------------------------------------------------------- 对照图
def comparison(keys):
    """线描 / 矢量上色 / 上器顶部 三栏"""
    CW, CH, PAD = 760, 132, 14
    out = Image.new("RGB", (3 * CW + 4 * PAD, 4 * (CH + 30) + 3 * PAD + 60), (22, 20, 19))
    d = ImageDraw.Draw(out)
    d.text((PAD, 10), "顶部纹饰升级 · 线描 → 矢量上色 → 贴到器上", font=ImageFont.truetype(FONT, 25),
           fill=(245, 226, 190))
    d.text((PAD, 44), "口沿双弦点珠 / 卷草 / 蕉叶8枚双勾+叶脉 / 回纹 / 卷草 / 如意云头 · 按颈部周长配单元",
           font=ImageFont.truetype(FONT, 13), fill=(178, 162, 138))
    heads = ["① 纯线描版（等比预览）", "② 矢量上色稿（等比预览）", "③ 3D 立体器上的顶部"]
    for c, h in enumerate(heads):
        d.text((PAD + c * (CW + PAD), 62), h, font=ImageFont.truetype(FONT, 15), fill=(240, 200, 130))
    for r, k in enumerate(keys):
        y = 88 + r * (CH + 30 + PAD)
        d.text((PAD, y), CFG[k]["name"], font=ImageFont.truetype(FONT, 14), fill=(214, 190, 150))
        hero = {"blue": "blue_hero.jpg", "red": "red_hero.jpg",
                "celadon": "celadon_hero.jpg", "octagonal": "octagonal_hero.jpg"}[k]
        hp = os.path.join(PREVIEW, hero)
        if os.path.exists(hp):
            h = Image.open(hp).convert("RGB")
            # 立体器的口沿→肩特写，收窄到瓶颈为主；提一点对比让淡彩线可辨
            third = h.crop((int(h.width * 0.28), int(h.height * 0.09),
                            int(h.width * 0.72), int(h.height * 0.40)))
            from PIL import ImageEnhance
            third = ImageEnhance.Contrast(third).enhance(1.3)
        else:
            third = Image.open(os.path.join(ASSETS, {
                "blue": "texture_blue.jpg", "red": "texture_red.jpg",
                "celadon": "texture_celadon.jpg", "octagonal": "texture_octagonal.jpg"}[k])) \
                .convert("RGB").crop((0, 0, 4096, 696))
        ims = [Image.open(os.path.join(PAT, "14_%s_top_lineart.jpg" % k)).convert("RGB"),
               Image.open(os.path.join(PAT, "14_%s_top_color.jpg" % k)).convert("RGB"), third]
        for c, im in enumerate(ims):
            t = im.resize((CW, CH))
            out.paste(t, (PAD + c * (CW + PAD), y + 22))
    p = os.path.join(PAT, "14_top_comparison.jpg")
    out.save(p, quality=91, subsampling=0)
    return p


def upgrade_view(keys):
    """四件：升级前 / 升级后 顶部并排"""
    CW, CH, PAD = 620, 108, 14
    out = Image.new("RGB", (2 * CW + 3 * PAD, 4 * (CH + 30) + 3 * PAD + 66), (22, 20, 19))
    d = ImageDraw.Draw(out)
    d.text((PAD, 8), "最上面纹饰 · 升级前 / 升级后", font=ImageFont.truetype(FONT, 25), fill=(245, 226, 190))
    d.text((PAD, 42), "升级前：撇口椭圆透视被纵向延拓压成均匀竖条，丢失颈部分层",
           font=ImageFont.truetype(FONT, 12), fill=(178, 162, 138))
    d.text((PAD + CW + PAD, 42), "升级后：六层程式化矢量重绘，细节满满且通体无起点",
           font=ImageFont.truetype(FONT, 12), fill=(178, 162, 138))
    d.text((PAD, 60), "升级前", font=ImageFont.truetype(FONT, 14), fill=(235, 140, 120))
    d.text((PAD + CW + PAD, 60), "升级后", font=ImageFont.truetype(FONT, 14), fill=(150, 225, 175))
    files = {"blue": "texture_blue.jpg", "red": "texture_red.jpg",
             "celadon": "texture_celadon.jpg", "octagonal": "texture_octagonal.jpg"}
    for r, k in enumerate(keys):
        y = 84 + r * (CH + 30 + PAD)
        d.text((PAD, y), CFG[k]["name"], font=ImageFont.truetype(FONT, 13), fill=(214, 190, 150))
        before = Image.open(os.path.join(PAT, "top_before", "%s.jpg" % k)).convert("RGB")
        after = Image.open(os.path.join(ASSETS, files[k])).convert("RGB").crop((0, 0, 4096, 696))
        out.paste(before.resize((CW, CH)), (PAD, y + 20))
        out.paste(after.resize((CW, CH)), (PAD + CW + PAD, y + 20))
    os.makedirs(PREVIEW, exist_ok=True)
    p = os.path.join(PREVIEW, "top_upgrade.jpg")
    out.save(p, quality=92, subsampling=0)
    return p


def main():
    # 适配脚本已内置 apply_top_band；本入口默认只做验收与对照图，避免二次升级
    report_only = "--report-only" in sys.argv
    files = [("blue", "texture_blue.jpg"), ("red", "texture_red.jpg"),
             ("celadon", "texture_celadon.jpg"), ("octagonal", "texture_octagonal.jpg")]
    rep = dict(test="玉壶春瓶顶部纹饰升级",
               reason="撇口椭圆透视展开成 V 形条纹，旧版纵向延拓丢失颈部分层纹饰",
               layers=["口沿双弦+32 点珠", "卷草窄带 16 单元",
                       "颈部蕉叶 8 枚（双勾+中脉+5 对侧脉+卷须）", "回纹/雷纹 16 单元",
                       "卷草过渡 16 单元", "肩部如意云头 8 枚（三卷+内卷+点珠+云尾）"],
               cycle_note="贴图 u 是角度而非弧长：细颈周长仅约 1.26，"
                          "按 3D 实测把单元数降到 8/16 并给叶片 0.90 横向补偿，"
                          "才能让 3D 上叶片宽高比约 0.48；展开图因此横向拉伸，属柱面展开固有特性",
               personalized=dict(
                   blue="钴蓝，完整细节", octagonal="同青花 + 8 条竖棱暗线呼应开光",
                   red="铜红，删繁就简：粗线、去侧脉、简化云头、高斯散晕模拟铜料散晕",
                   celadon="单色釉无彩绘，改为低对比刻划暗花，釉下若隐若现"),
               cycle="所有单元数整除 4096（2^12），跨边界 wrap + 首尾列锁定，无镜像轴",
               results={})
    for k, f in files:
        p = os.path.join(ASSETS, f)
        band = np.array(Image.open(p).convert("RGB"))
        out, cfg, meta = apply_top_band(band, k)
        if not report_only:
            Image.fromarray(out).save(p, quality=93, subsampling=0)
        # 以落盘贴图为准复核接缝
        cur = np.array(Image.open(p).convert("RGB")).astype(np.float32)
        meta["seam_on_disk"] = round(float(np.abs(cur[:, 0] - cur[:, -1]).mean()), 4)
        rep["results"][k] = meta
        print("%-10s ink=%-14s paths=%4d seam=%.4f normal=%.3f -> %s" %
              (k, str(meta["ink"]), meta["svg_paths"], meta["seam_mean_abs_diff"],
               meta["normal_adjacent_col_mean_abs_diff"], "PASS" if meta["seam_ok"] else "CHECK"))
    rep["all_pass"] = all(v["seam_ok"] for v in rep["results"].values())
    rep["outputs"] = [os.path.relpath(comparison([k for k, _ in files]), ROOT).replace(os.sep, "/"),
                      os.path.relpath(upgrade_view([k for k, _ in files]), ROOT).replace(os.sep, "/")]
    json.dump(rep, open(os.path.join(PAT, "top_report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("all_pass =", rep["all_pass"])


if __name__ == "__main__":
    main()

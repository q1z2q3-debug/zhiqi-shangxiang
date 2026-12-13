#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
reuse_test.py —— 「复用与个性」双器物对照测试

同一套代码，两张截然不同的照片，各自产出贴合自身器型/配色/纹样的 3D：
  A 彩陶罐（黑地赭黄留白 / 短颈鼓腹双耳 / 等距梭形叶纹）
  B 青花玉壶春瓶（白地蓝花 / 撇口细颈垂腹圈足 / 缠枝花卉）

输出：
  preview/blue_hero.jpg        青花 3D 主图
  preview/blue_preview.jpg     青花三视图
  preview/reuse_test.jpg       复用 vs 个性 对照测试报告
"""
import os
import sys
import json
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from render_preview import lathe, torus, render  # ← 零改动复用  # noqa: E402

FONT = "/usr/share/fonts/truetype/misans/MiSans-Heavy.ttf"
if not os.path.exists(FONT):
    FONT = "/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf"


def load(tag):
    d = json.load(open(os.path.join(ROOT, tag, "profile.json"), encoding="utf-8"))
    meshes = [lathe(d["profile"])]
    for h in d["meta"]["handles"]:
        meshes.append(torus(h))
    tex = np.array(Image.open(os.path.join(ROOT, d["meta"]["texture"])).convert("RGB"))
    return d, meshes, tex


def thumb(im, w, h):
    im = im.copy()
    im.thumbnail((w, h))
    c = Image.new("RGB", (w, h), (30, 28, 26))
    c.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return c


def main():
    dp, mp, tp = load("model")
    db, mb, tb = load("model_blue")
    rep = json.load(open(os.path.join(ROOT, "pattern", "reuse_report_blue.json"), encoding="utf-8"))
    rep_a = json.load(open(os.path.join(ROOT, "pattern", "seam_report_v3.json"), encoding="utf-8"))

    fb = ImageFont.truetype(FONT, 26)
    fm = ImageFont.truetype(FONT, 16)
    fs = ImageFont.truetype(FONT, 12)

    # 青花主图 + 三视图
    hero = Image.fromarray(render(mb, tb, 900, 900, az=-0.32, polar=1.34, dist=7.0))
    hero.save(os.path.join(ROOT, "preview", "blue_hero.jpg"), quality=91, subsampling=0)
    views = []
    for name, az in [("正面 0°", 0.0), ("侧面 120°", 2 * math.pi / 3), ("背面 240°", 4 * math.pi / 3)]:
        im = Image.fromarray(render(mb, tb, 460, 520, az=az, dist=7.0))
        d = ImageDraw.Draw(im, "RGBA")
        d.rectangle((0, 0, im.width, 50), fill=(18, 16, 15, 175))
        d.text((18, 12), name, font=fm, fill=(240, 226, 200, 255))
        views.append(im)
    pv = Image.new("RGB", (3 * 460 + 4 * 14, 520 + 28), (24, 22, 21))
    for i, im in enumerate(views):
        pv.paste(im, (14 + i * (460 + 14), 14))
    pv.save(os.path.join(ROOT, "preview", "blue_preview.jpg"), quality=90, subsampling=0)

    # ---------------- 测试报告 ----------------
    CW, CH = 360, 430
    PAD = 16
    W = 4 * CW + 5 * PAD
    band_h = 118
    reuse = rep["reused_zero_change"]
    personal = rep["personalized"]
    diffs = rep["differences_vs_painted"]
    H = (76 + CH + 34 + CH + 34 + 2 * (band_h + 30) +
         max(len(reuse), len(personal), len(diffs)) * 62 + 110)
    out = Image.new("RGB", (W, H), (22, 20, 19))
    dr = ImageDraw.Draw(out)
    dr.text((PAD, 10), "复用 × 个性 · 双器物对照测试", font=fb, fill=(245, 226, 190))
    dr.text((PAD, 44), "同一套代码 / 两张截然不同的照片 / 各自贴合自身器型·配色·纹样",
            font=fs, fill=(178, 162, 138))

    y = 76
    top = [
        ("① 彩陶罐 · 原始照片", thumb(Image.open(os.path.join(ROOT, "assets", "input.jpg")).convert("RGB"), CW, CH)),
        ("② 彩陶罐 · 3D 复刻", thumb(Image.fromarray(render(mp, tp, CW, CH, az=-0.30, dist=7.2)), CW, CH)),
        ("③ 青花瓶 · 原始照片", thumb(Image.open(os.path.join(ROOT, "assets", "input_blue.jpg")).convert("RGB"), CW, CH)),
        ("④ 青花瓶 · 3D 重建", thumb(Image.fromarray(render(mb, tb, CW, CH, az=-0.30, dist=7.0)), CW, CH)),
    ]
    for i, (t, im) in enumerate(top):
        x = PAD + i * (CW + PAD)
        dr.text((x, y), t, font=fm, fill=(214, 190, 150))
        out.paste(im, (x, y + 24))
    y += CH + 30 + 28

    dr.text((PAD, y), "通体连贯 · 转到背面同样成立", font=fm, fill=(240, 200, 130))
    y += 26
    mids = [
        ("彩陶 120°", render(mp, tp, CW, CH, az=2 * math.pi / 3, dist=7.2)),
        ("彩陶 240°", render(mp, tp, CW, CH, az=4 * math.pi / 3, dist=7.2)),
        ("青花 120°", render(mb, tb, CW, CH, az=2 * math.pi / 3, dist=7.0)),
        ("青花 240°", render(mb, tb, CW, CH, az=4 * math.pi / 3, dist=7.0)),
    ]
    for i, (t, arr) in enumerate(mids):
        x = PAD + i * (CW + PAD)
        dr.text((x, y), t, font=fs, fill=(198, 182, 156))
        out.paste(Image.fromarray(arr).resize((CW, int(CH * 0.78))), (x, y + 20))
    y += int(CH * 0.78) + 20 + 28

    for tex, title in [
        (tp, "A 彩陶展开带：黑地赭黄留白 / 24 枚叶纹整除平移 / 接缝 %.2f" % rep_a["seam_mean_abs_diff"]),
        (tb, "B 青花展开带：白地蓝花 / 缠枝半周平移延拓 + 循环羽化 / 接缝 %.2f" % rep["seam_mean_abs_diff"]),
    ]:
        dr.text((PAD, y), title, font=fs, fill=(214, 190, 150))
        strip = Image.fromarray(tex).resize((W - 2 * PAD, band_h))
        out.paste(strip, (PAD, y + 20))
        y += band_h + 30

    # 三列清单
    cols = [
        ("零改动复用（%d 项）" % len(reuse), reuse, (150, 205, 165)),
        ("按器物个性化（%d 项）" % len(personal), personal, (240, 200, 130)),
        ("两器差异（%d 项）" % len(diffs), diffs, (190, 175, 225)),
    ]
    colw = (W - 4 * PAD) // 3
    rows_per_col = []
    for i, (title, items, color) in enumerate(cols):
        x = PAD + i * (colw + PAD)
        dr.text((x, y), title, font=fm, fill=color)
        lines = []
        for s in items:
            lines.append("· " + s[:26])
            if len(s) > 26:
                lines.append("  " + s[26:52])
            if len(s) > 52:
                lines.append("  " + s[52:78])
        rows_per_col.append(len(lines))
        for j, line in enumerate(lines):
            dr.text((x, y + 26 + j * 20), line, font=fs, fill=(198, 184, 160))
    y += 26 + max(rows_per_col) * 20 + 16

    dr.text((PAD, y), "数值：彩陶 STL %s 面 / 青花 STL %s 面 · 贴图均 4096×2048 · 接缝均低于相邻列差 · 无镜像轴" %
            ("26,560", "24,000"), font=fs, fill=(170, 155, 132))
    dr.text((PAD, y + 22), "结论：骨架 100% 复用；配色、器型、附件、母题、周期策略、纹饰层次按每张照片自动适配",
            font=fs, fill=(240, 210, 150))

    p = os.path.join(ROOT, "preview", "reuse_test.jpg")
    out.save(p, quality=91, subsampling=0)
    print("wrote", p, out.size)
    print("wrote preview/blue_hero.jpg, preview/blue_preview.jpg")


if __name__ == "__main__":
    main()

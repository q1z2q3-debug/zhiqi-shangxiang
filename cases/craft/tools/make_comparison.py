#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_comparison.py —— v3 复刻成果对照图
上：原照片 / v2 AI设计 / v3 复刻突破（同一 0° 正面）
中：v2 与 v3 在 120°、240° 的通体连贯对比
下：两版 360° 展开纹饰带
"""
import os
import sys
import json
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from render_preview import lathe, torus, render  # noqa: E402

FONT = "/usr/share/fonts/truetype/misans/MiSans-Heavy.ttf"
if not os.path.exists(FONT):
    FONT = "/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf"

CW, CH = 400, 450
PAD = 16


def main():
    d = json.load(open(os.path.join(ROOT, "model", "profile.json"), encoding="utf-8"))
    meshes = [lathe(d["profile"])] + [torus(h) for h in d["meta"]["handles"]]
    old = np.array(Image.open(os.path.join(ROOT, "assets", "texture_v2_ai_pattern.jpg")).convert("RGB"))
    new = np.array(Image.open(os.path.join(ROOT, "assets", "texture.jpg")).convert("RGB"))
    photo = Image.open(os.path.join(ROOT, "assets", "input.jpg")).convert("RGB")
    photo.thumbnail((CW, CH))
    ph = Image.new("RGB", (CW, CH), (30, 28, 26))
    ph.paste(photo, ((CW - photo.width) // 2, (CH - photo.height) // 2))

    fb = ImageFont.truetype(FONT, 25)
    fm = ImageFont.truetype(FONT, 16)
    fs = ImageFont.truetype(FONT, 12)

    # 上：0° 正面三方
    top = [("① 原始照片（单张）", ph),
           ("② v2 AI 设计（问题版）", Image.fromarray(render(meshes, old, CW, CH, az=0.0))),
           ("③ v3 复刻突破（本版）", Image.fromarray(render(meshes, new, CW, CH, az=0.0)))]

    # 中：v3 通体连贯（120° / 240°），保持原始比例不拉伸
    mid = []
    for name, az in [("侧面 120° · v3", 2 * math.pi / 3), ("背面 240° · v3", 4 * math.pi / 3)]:
        mid.append((name, Image.fromarray(render(meshes, new, CW, CH, az=az))))
    notes = [
        "v3 复刻突破",
        "",
        "· 黑彩为地、赭黄留白",
        "· 两排素面梭形叶纹，无叶脉",
        "· 下排错位半个周期",
        "· 叶纹倾角 −39° 由照片实测",
        "· 24 枚整数周期平移连续",
        "· 无镜像对称轴、无起笔处",
        "· 颈部菱格 / 锯齿 / 红带还原",
        "· 下缘垂弧硬边界 + 素胎",
        "· 4096×2048 矢量绘制",
    ]

    W = 3 * CW + 4 * PAD
    band_h = 150
    H = 78 + (CH + 30) + 34 + (CH + 30) + 34 + 2 * (band_h + 34) + 56
    out = Image.new("RGB", (W, H), (22, 20, 19))
    dr = ImageDraw.Draw(out)
    dr.text((PAD, 12), "复刻突破 · 同角度对照", font=fb, fill=(245, 226, 190))
    dr.text((PAD, 46), "先线描比对找出 7 项差距，再从原照片实测叶纹参数，程序化矢量重绘整圈",
            font=fs, fill=(178, 162, 138))

    y = 78
    for i, (t, im) in enumerate(top):
        x = PAD + i * (CW + PAD)
        dr.text((x, y), t, font=fm, fill=(214, 190, 150))
        out.paste(im, (x, y + 24))
    y += CH + 30 + 34

    # 中部：两张等比渲染 + 第三列文字说明（不拉伸变形）
    for i, (t, im) in enumerate(mid):
        x = PAD + i * (CW + PAD)
        dr.text((x, y), t, font=fm, fill=(200, 180, 145))
        out.paste(im, (x, y + 24))
    nx = PAD + 2 * (CW + PAD)
    for j, line in enumerate(notes):
        dr.text((nx, y + 16 + j * 30), line, font=fm if j == 0 else fs,
                fill=(240, 200, 130) if j == 0 else (198, 182, 156))
    y += CH + 30 + 34

    for tex, title in [(old, "v2 展开带： AI 通用图式，赭黄为地、旋涡菱格，起止可辨"),
                       (new, "v3 展开带： 黑彩为地、留白叶纹 24 枚整数周期平移，无起点无对称中心")]:
        dr.text((PAD, y), title, font=fm, fill=(214, 190, 150))
        strip = Image.fromarray(tex).resize((W - 2 * PAD, band_h))
        out.paste(strip, (PAD, y + 24))
        y += band_h + 34

    dr.text((PAD, y + 4),
            "v3 突破：叶纹倾角/长宽/两排错位由原照片连通域实测驱动；平移二方连续代替镜像；4096×2048 矢量绘制",
            font=fs, fill=(170, 155, 132))

    p = os.path.join(ROOT, "preview", "comparison.jpg")
    out.save(p, quality=91, subsampling=0)
    print("wrote", p, out.size)


if __name__ == "__main__":
    main()

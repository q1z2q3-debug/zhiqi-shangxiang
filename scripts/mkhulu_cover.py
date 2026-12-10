#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""葫芦「七子记」横条封面（1600×620）。

    python3 scripts/mkhulu_cover.py

左侧题款「七子记」压在纸色上，右侧接葫芦自己的展开长卷（01_展开贴图），
左缘用渐隐把它化进纸里。产物两用：`cases/hulu/07_七子记封面.webp`
（首页横条与页内首图共用）、以及一份等比缩略供卡片用。
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HULU = os.path.join(ROOT, 'cases', 'hulu')
W, H = 1600, 620
PAPER = (252, 250, 244)
INK = (18, 41, 74)
SUB = (107, 127, 150)
GOLD = (176, 138, 74)

FONT_B = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
FONT_R = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'


def font(path, size, idx=2):
    return ImageFont.truetype(path, size, index=idx)


def paper_bg():
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        c = (int(253 - 8 * k), int(251 - 11 * k), int(246 - 16 * k))
        d.line([(0, y), (W, y)], fill=c)
    return im


def band(width_needed):
    """取展开长卷，按目标高度缩，返回铺满右侧的条带。"""
    src = Image.open(os.path.join(HULU, '01_展开贴图.webp')).convert('RGB')
    scale = H / src.height
    bw = int(src.width * scale)
    im = src.resize((bw, H), Image.LANCZOS)
    if bw < width_needed:                      # 不够宽就横向平铺一次
        tile = Image.new('RGB', (bw * 2, H))
        tile.paste(im, (0, 0)); tile.paste(im, (bw, 0))
        im = tile
    return im.crop((im.width - width_needed, 0, im.width, H))


def main():
    im = paper_bg()
    bx = 640                                   # 长卷左缘
    strip = band(W - bx)
    im.paste(strip, (bx, 0))

    # 左缘渐隐：把纸色按横向 alpha 叠回去
    fade = Image.new('L', (260, H), 0)
    fd = ImageDraw.Draw(fade)
    for x in range(260):
        fd.line([(x, 0), (x, H)], fill=int(255 * (1 - x / 260) ** 1.4))
    paper_fill = Image.new('RGB', (260, H), PAPER)
    im.paste(paper_fill, (bx, 0), fade)

    d = ImageDraw.Draw(im)
    d.text((96, 150), '七子记', font=font(FONT_B, 104), fill=INK)
    d.line([(98, 300), (300, 300)], fill=GOLD, width=2)
    d.text((98, 330), '葫芦藤上的七个孩子', font=font(FONT_R, 30), fill=INK)
    d.text((98, 386), '一藤七瓜，一瓜一子 · 绕器七角度', font=font(FONT_R, 21), fill=SUB)
    d.text((98, 428), '每 52° 一帧，展开长卷绕身一周闭合', font=font(FONT_R, 21), fill=SUB)
    d.text((98, 528), '制器尚象 · 形（葫芦瓶）／工（青花＋釉里红）', font=font(FONT_R, 18), fill=SUB)

    out = os.path.join(HULU, '07_七子记封面.webp')
    im.save(out, 'WEBP', quality=90, method=6)
    im.resize((800, 310), Image.LANCZOS).save(
        os.path.join(HULU, '07_七子记封面_小.webp'), 'WEBP', quality=88, method=6)
    print('写出 %s  %.0f KB' % (out, os.path.getsize(out) / 1024))


if __name__ == '__main__':
    main()
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成_双色温四档.py —— 把 02_双色温釉.html 的四档色温排成一张对读图。

四档：2700K（暖／窑火）、4000K、5600K（中性）、7500K（冷／天光）。
只做截图与拼板，不改页面；读数取自 02_读数.txt 的同一次测量口径。
"""
import base64
import io
import os
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
CASE = HERE.parent
PAGE = CASE / '02_双色温釉.html'
OUT = CASE / '06_双色温四档.png'

STOPS = [(0.00, '2700K 窑火', '暖 · 釉偏灰黄'),
         (0.33, '4000K 晨窗', '偏暖 · 青未起'),
         (0.66, '5600K 中性', '基准 · 定标值'),
         (1.00, '7500K 天光', '冷 · 釉偏青')]

FONT_SERIF = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
FONT_SANS = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'

SW = ['--use-gl=angle', '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader', '--no-sandbox']


def shot():
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/local/bin/chromium', args=SW)
        pg = b.new_page(viewport={'width': 1400, 'height': 1000})
        pg.goto('file://' + str(PAGE.resolve()))
        pg.wait_for_timeout(1600)
        for t, name, sub in STOPS:
            pg.evaluate("(t)=>{S.day=true;S.clean=true;S.tri=false;S.mode=2;"
                        "S.view=1;S.zoom=1;window.__CCT__.t=t;}", t)
            pg.wait_for_timeout(260)
            d = pg.evaluate("()=>document.getElementById('cv').toDataURL('image/png')")
            im = Image.open(io.BytesIO(base64.b64decode(d.split(',')[1]))).convert('RGB')
            a = np.asarray(im).astype(int)
            bg = a[4:30, 4:30].reshape(-1, 3).mean(0)
            m = (np.abs(a - bg).max(2) > 14)
            ys, xs = np.where(m)
            y0, y1 = max(ys.min() - 24, 0), min(ys.max() + 24, a.shape[0])
            x0, x1 = max(xs.min() - 24, 0), min(xs.max() + 24, a.shape[1])
            out.append((im.crop((x0, y0, x1, y1)), name, sub))
        b.close()
    return out


def main():
    shots = shot()
    W, H = 700, 500
    pad, top, cap = 26, 74, 54
    cols = len(shots)
    cw = W + pad
    canvas = Image.new('RGB', (cw * cols + pad, top + H + cap + pad), (17, 19, 22))
    d = ImageDraw.Draw(canvas)
    f_t = ImageFont.truetype(FONT_SERIF, 30)
    f_s = ImageFont.truetype(FONT_SANS, 20)
    f_c = ImageFont.truetype(FONT_SERIF, 26)
    d.text((pad, 20), '舍利子空相水洗 · 双色温釉（同一页面按色温取四档）',
           font=f_t, fill=(232, 230, 224))
    for i, (im, name, sub) in enumerate(shots):
        x = pad + i * cw
        canvas.paste(im.resize((W, H), Image.LANCZOS), (x, top))
        d.rectangle([x - 1, top - 1, x + W, top + H], outline=(58, 64, 70))
        d.text((x, top + H + 10), name, font=f_c, fill=(225, 223, 216))
        d.text((x, top + H + 40), sub, font=f_s, fill=(140, 146, 150))
    canvas.save(OUT)
    print('wrote', OUT, canvas.size)


if __name__ == '__main__':
    main()
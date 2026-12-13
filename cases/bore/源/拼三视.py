# -*- coding: utf-8 -*-
"""出三视净图（去界面、去構造線）并拼成 06_三视对照.png。

用法：python3 cases/bore/源/拼三视.py
依赖：/usr/local/bin/chromium + playwright（与 scripts/case_audit.py 同一套 swiftshader 参数）。
"""
import base64
import io
import os
import pathlib

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
PAGE = pathlib.Path(CASE, '01_提梁方圓版.html')

SANS = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
SANS_R = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
SERIF = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
SW = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox']

W, H = 1400, 1000
HERO = (0, '12_主图.png', '三刻面 · 流在右前、提梁与缠绳同现')
VIEWS = [(1, '三视_正.png', '正視 · 流在右 · 提梁跨 8.60U'),
         (2, '三视_侧.png', '背視 · 對面一方 · 提梁跨 8.60U'),
         (3, '三视_俯.png', '俯視 · 口方足方 · 身最寬 10.68U（方中寓圓）')]

CLEAN_BODY = """S.grid=false; S.tri=false; S.plate=false; S.clean=true; S.day=true;
  ['hd','badgeTag','bar','toast','info','qtab','metalog','plate'].forEach(function(id){
    var e=document.getElementById(id); if(e) e.style.display='none';});"""


def shoot():
    shots = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/local/bin/chromium', args=SW)
        pg = b.new_page(viewport={'width': W, 'height': H})
        pg.goto('file://' + str(PAGE.resolve()))
        pg.wait_for_timeout(2200)
        hero = None
        for view, out, _ in [HERO] + VIEWS:
            if out == HERO[1]:
                pg.evaluate("()=>{%s S.view=0;S.yaw=-0.62;S.pitch=0.15;}" % CLEAN_BODY)
            else:
                if view == 2:
                    pg.evaluate("()=>{%s S.view=0;S.yaw=Math.PI;S.pitch=0.10;}" % CLEAN_BODY)
                else:
                    pg.evaluate("()=>{%s S.view=%d;}" % (CLEAN_BODY, view))
            pg.wait_for_timeout(620)
            data = pg.evaluate("()=>document.getElementById('cv').toDataURL('image/png')")
            im = Image.open(io.BytesIO(base64.b64decode(data.split(',')[1]))).convert('RGB')
            if out == HERO[1]:
                im.save(os.path.join(CASE, out))
                hero = im
                continue
            im.save(os.path.join(HERE, out))
            shots.append(im)
        b.close()
    return shots, hero


HEAD, FOOT = 132, 104
BG, FG, DIM = (16, 18, 22), (232, 226, 212), (150, 144, 130)


def compose(shots):
    canvas = Image.new('RGB', (W * 3, HEAD + H + FOOT), BG)
    d = ImageDraw.Draw(canvas)
    d.text((44, 34), '般若自在燒壺 · 提梁方圓版（TEA-02）三視',
           font=ImageFont.truetype(SERIF, 46), fill=FG)
    d.text((46, 96), '模數 U=10mm · 器高 7.88U=78.8mm（足底→纏繩頂）· 身最寬 10.68U · 含流總寬 12.50U · 腰截面 n=6.8 · 17472 頂點',
           font=ImageFont.truetype(SANS_R, 22), fill=DIM)
    for i, (im, (_, _, cap)) in enumerate(zip(shots, VIEWS)):
        canvas.paste(im.resize((W, H), Image.LANCZOS), (i * W, HEAD))
        if i:
            d.line([(i * W, HEAD), (i * W, HEAD + H)], fill=(58, 54, 46), width=2)
        d.text((i * W + 40, HEAD + H + 26), cap, font=ImageFont.truetype(SANS, 26), fill=FG)
    out = os.path.join(CASE, '06_三视对照.png')
    canvas.save(out, optimize=True)
    print('✓', out, canvas.size, os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__':
    shots, hero = shoot()
    compose(shots)
    print('✓ 主图 12_主图.png', hero.size)
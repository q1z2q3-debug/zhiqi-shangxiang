# -*- coding: utf-8 -*-
"""青花纹饰谱 · 图版生成（按配置动态卷数）。

输出：
  图版/全卷总图.jpg       N 卷 4 列总览
  图版/首批总图.jpg       前 10 卷 2 列（保留作演进对照）
  图版/三态对照.jpg       抽样 4 卷 × 3 态（AI 成品 / 线描 / 上色）
  缩略/NN.jpg             每卷一张 900×450 成品缩略，供单文件 HTML 内嵌
"""
import os, json, glob
from PIL import Image, ImageOps, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(D, '..'))
M = json.load(open(os.path.join(R, 'manifest.json'), encoding='utf-8'))
V = M['卷']
N = len(V)
F = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
FT = ImageFont.truetype(F, 20)
FS = ImageFont.truetype(F, 15)
os.makedirs(os.path.join(R, '图版'), exist_ok=True)
os.makedirs(os.path.join(R, '缩略'), exist_ok=True)


def total_board(paths, cols, title, cw, ch, out):
    pad, bar = 12, 30
    rows = (len(paths) + cols - 1) // cols
    board = Image.new('RGB', (cols * (cw + pad) + pad,
                              rows * (ch + bar + pad) + pad + 40), (247, 244, 236))
    d = ImageDraw.Draw(board)
    d.text((14, 10), title, fill=(47, 62, 88), font=FT)
    for i, p in enumerate(paths):
        im = ImageOps.fit(Image.open(p).convert('RGB'), (cw, ch), Image.LANCZOS)
        x = pad + (i % cols) * (cw + pad)
        y = 40 + pad + (i // cols) * (ch + bar + pad)
        board.paste(im, (x, y + bar))
        d.rectangle((x, y, x + cw, y + bar), fill=(28, 42, 62))
        d.text((x + 10, y + 5), '卷%02d  %s' % (V[i]['序'], V[i]['名']),
               fill=(255, 255, 255), font=FS)
    board.save(out, 'JPEG', quality=86, optimize=True)
    print(' ✓', os.path.basename(out), board.size)


LAN = [os.path.join(R, '展开长卷', v['展开长卷']) for v in V]
total_board(LAN, 4, '青花纹饰谱 · %d 卷展开长卷总图（AI 复刻母本 / 2048×1024）' % N,
            500, 250, os.path.join(R, '图版', '全卷总图.jpg'))
total_board(LAN[:10], 2, '青花纹饰谱 · 首批十卷总图（v1 演进对照）',
            680, 340, os.path.join(R, '图版', '首批总图.jpg'))

# 缩略：按序命名，供 HTML 内嵌
for v in V:
    im = Image.open(os.path.join(R, '展开长卷', v['展开长卷'])).convert('RGB').resize(
        (900, 450), Image.LANCZOS)
    im.save(os.path.join(R, '缩略', '%02d.jpg' % v['序']), 'JPEG',
            quality=72, optimize=True)
print(' ✓ 缩略 %d 张 | %.1f MB' % (N, sum(
    os.path.getsize(p) for p in glob.glob(os.path.join(R, '缩略', '*.jpg'))) / 1024 / 1024))

# 三态对照：抽样 4 卷，覆盖两批
sel = [2, 10, 15, 19] if N >= 20 else [2, 6, 8]
sel = [s for s in sel if s < N]
tw, th = 440, 220
cmpb = Image.new('RGB', (tw * 3 + 16 * 4, (th + 28 + 14) * len(sel) + 14 + 36),
                 (247, 244, 236))
d = ImageDraw.Draw(cmpb)
d.text((14, 8), '三态对照：AI 成品 / 线描矢量 / 五档分水上色', fill=(47, 62, 88), font=FT)
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, executable_path='/usr/local/bin/chromium',
                           args=['--no-sandbox', '--disable-gpu-sandbox'])
    for row, k in enumerate(sel):
        v = V[k]
        ims = [Image.open(os.path.join(R, '母本', v['母本'])).convert('RGB')]
        for kind, key in [('线描', '线描SVG'), ('上色', '上色SVG')]:
            pg = b.new_page(viewport={'width': 2048, 'height': 1024})
            pg.goto('file://' + os.path.join(R, 'svg', kind, v[key]))
            pg.wait_for_timeout(420)
            pg.screenshot(path=os.path.join(R, '图版', '_r.png'))
            ims.append(Image.open(os.path.join(R, '图版', '_r.png')).convert('RGB'))
            pg.close()
        for col, im in enumerate(ims):
            tile = ImageOps.fit(im, (tw, th), Image.LANCZOS)
            x = 16 + col * (tw + 16)
            y = 36 + 14 + row * (th + 28 + 14)
            cmpb.paste(tile, (x, y + 28))
            d.rectangle((x, y, x + tw, y + 28), fill=(28, 42, 62))
            d.text((x + 8, y + 4),
                   '卷%02d %s · %s' % (v['序'], v['名'],
                                    ['AI 成品', '线描矢量', '五档分水'][col]),
                   fill=(255, 255, 255), font=FS)
    b.close()
cmpb.save(os.path.join(R, '图版', '三态对照.jpg'), 'JPEG', quality=86, optimize=True)
os.remove(os.path.join(R, '图版', '_r.png'))
print(' ✓ 三态对照', cmpb.size, '| 抽样卷', [V[s]['序'] for s in sel])

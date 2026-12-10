#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 cases/qinghua/上器/spec.json 里的每一卷出一张卡片，生成谱系墙 cases/qinghua/上器/index.html。

    python3 scripts/mkwall.py

卡片图取该卷的 04_上器.png，居中裁竖直条、压成 JPEG 内嵌；不依赖外链。
"""
import base64, io, json, os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT = os.path.join(ROOT, 'cases', 'qinghua', '上器')

CSS = """
:root{--ink:#1b3a63;--line:#d8cfba;--sub:#6b7f96}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(130% 70% at 50% 0%,#fcfaf3,#f1ebdb 55%,#e6ddc8);
color:var(--ink);font-family:"Noto Serif CJK SC","Songti SC",serif;padding:40px 22px 80px}
.w{max-width:1320px;margin:0 auto}
h1{margin:0 0 8px;font-size:30px;letter-spacing:.16em;font-weight:600}
p.s{margin:0 0 10px;color:var(--sub);font-size:13.5px;line-height:1.95;max-width:900px}
h2{margin:34px 0 14px;font-size:16px;letter-spacing:.14em;font-weight:600;color:#3c5876;
   border-left:3px solid #c8bda4;padding-left:10px}
.grid{display:grid;gap:18px;grid-template-columns:repeat(auto-fill,minmax(220px,1fr))}
.c{background:#fffdf6;border:1px solid var(--line);border-radius:12px;overflow:hidden;
   display:flex;flex-direction:column}
.c img{display:block;width:100%;height:auto;background:#f7f3e8}
.m{padding:10px 12px 13px}
.m h3{margin:0 0 2px;font-size:14.5px;letter-spacing:.08em;font-weight:600}
.x{margin:0;font-size:11px;color:#8496a8;line-height:1.6}
.k{margin:5px 0 0;font-size:10.5px;color:#9aa7b4}
a{color:#1b3a63}
a.go{display:inline-block;margin-top:7px;font-size:11.5px;text-decoration:none;
     border-bottom:1px solid #c8bda4;padding-bottom:1px}
footer{margin-top:40px;font-size:12px;color:#8695a5;line-height:1.9}
"""


def thumb(path):
    im = Image.open(path)
    im = im.crop((int(im.width * 0.33), int(im.height * 0.075),
                  int(im.width * 0.67), int(im.height * 0.86)))
    im.thumbnail((520, 1400))
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=82)
    return base64.b64encode(b.getvalue()).decode()


def main():
    spec = json.load(open(os.path.join(PAT, 'spec.json'), encoding='utf-8'))
    met = json.load(open(os.path.join(PAT, '..', '..', 'patterns', 'metrics.json'),
                         encoding='utf-8'))
    ds = spec['designs']
    out = ['<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">',
           '<title>青花纹饰谱 · 三十卷谱系墙</title><style>%s</style></head><body><div class="w">' % CSS,
           '<h1>青花纹饰谱 · 谱系墙</h1>',
           '<p class="s">十卷一批，三批共三十卷。每一卷原是一张 2:1 的平面展开长卷，'
           '六层自口沿至圈足；绕成整圈贴上梅瓶，就落成元青花的经典层序 —— 边饰是长卷自己带的。'
           '画幅按梅瓶展开比 1.6462 取 1244，零畸变。</p>',
           '<p class="s">几何（等分、闭合、相位）交给程序，写意交给模型。</p>']
    for title, group in (('卷一 – 十 · 案头 → 花木 → 鸟兽 → 人 → 天地 → 抽象', ds[:10]),
                         ('卷十一 – 二十 · 密锦 → 水 → 宗教 → 人间 → 构图 → 礼制', ds[10:20]),
                         ('卷二十一 – 三十 · 法器 → 仙实 → 人物 → 羽人 → 星象 → 神祇', ds[20:30])):
        out.append('<h2>%s</h2><div class="grid">' % title)
        for d in group:
            shot = os.path.join(PAT, d['key'], '04_上器.png')
            m = met.get(d['key'], {})
            out.append(
                '<div class="c"><a href="%s/03_%s.html"><img alt="%s" src="data:image/jpeg;base64,%s"></a>'
                '<div class="m"><h3>%s</h3><p class="x">%s</p>'
                '<p class="k">接缝 %s ／ 覆盖 %s%%</p>'
                '<a class="go" href="%s/03_%s.html">三维 ↗</a></div></div>'
                % (d['key'], d['file'], d['title'], thumb(shot),
                   d['title'].replace(' · 上器', ''), d['sub'].split('／')[0].strip(),
                   m.get('seam_ratio', '—'), m.get('body_cover_min', '—'),
                   d['key'], d['file']))
        out.append('</div>')
    out.append('<footer>制器尚象 ｜ 母本→整圈闭合→单文件三维，脚本 <code>cases/patterns/gen.py</code>；'
               '本页由 <code>scripts/mkwall.py</code> 生成 ｜ 三十卷全部单文件零外链</footer>')
    out.append('</div></body></html>')
    p = os.path.join(PAT, 'index.html')
    open(p, 'w', encoding='utf-8').write(''.join(out))
    print('写出 %s  %.0f KB' % (p, os.path.getsize(p) / 1024))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""由 spec.json + metrics.json 生成 cases/patterns/index.html（纹饰谱目录页）。

    python3 scripts/mkpatterns.py

加一条纹饰只需改 spec.json，目录页不再手改。
"""
import base64, io, json, os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT = os.path.join(ROOT, 'cases', 'patterns')

CSS = """
:root{--ink:#1b3a63;--line:#d8cfba;--sub:#6b7f96}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(120% 80% at 50% 0%,#fbf8ef,#f2ecdd 55%,#e8e0cd);color:var(--ink);
 font-family:"Noto Serif CJK SC","Songti SC",serif;padding:38px 22px 70px}
header{max-width:1240px;margin:0 auto 26px}
h1{margin:0;font-size:30px;letter-spacing:.14em;font-weight:600}
header p{margin:10px 0 0;font-size:13.5px;line-height:1.95;color:var(--sub);max-width:940px}
.duo{display:grid;gap:22px;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));
 max-width:1240px;margin:6px auto 34px;font-size:13px;line-height:1.9;color:#4a5f76}
.duo div{background:#fffdf6;border:1px solid var(--line);border-radius:12px;padding:16px 18px}
.duo b{color:var(--ink);letter-spacing:.06em}
.grid{max-width:1240px;margin:0 auto;display:grid;gap:22px;grid-template-columns:repeat(auto-fill,minmax(330px,1fr))}
.c{background:#fffdf6;border:1px solid var(--line);border-radius:14px;overflow:hidden;display:flex;flex-direction:column}
.shot{display:block;background:#f6f2e6;overflow:hidden;max-height:520px}
.shot img{display:block;width:100%;height:auto}
.meta{padding:14px 16px 18px}
.meta h2{margin:0 0 4px;font-size:19px;letter-spacing:.10em}
.x{margin:0;font-size:12px;color:#7a8b9e}
.d{margin:8px 0 6px;font-size:12.5px;line-height:1.7;color:#4a5f76}
.k{margin:8px 0 0;font-size:11.5px;color:#7a8b9e;letter-spacing:.04em}
a.go{display:inline-block;margin-top:12px;font-size:12.5px;color:#1b3a63;text-decoration:none;
 border-bottom:1px solid #c8bda4;padding-bottom:1px}
footer{max-width:1240px;margin:44px auto 0;font-size:12px;color:#8695a5;line-height:1.9}
"""

HEAD = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>纹饰谱 · 制器尚象</title>
<style>__CSS__</style></head><body>
<header>
<h1>纹饰谱</h1>
<p>一只梅瓶，八种纹饰。母本由 AI 出，几何由程序算 —— 等分、对称、跨接缝的周期复制交给算法，
笔意交给模型。画幅按黄金比 φ=1.618 排（2048×1266），梅瓶真实展开比 2πr/H=1.6462，
两者差 1.7%，上器后几乎看不出拉伸。</p>
</header>
<div class="duo">
<div><b>回纹为什么不用 AI</b><br>回纹是方格螺旋，转角必须成直角、间距必须相等，AI 画十有八九会歪。这里由程序按带高反推间距，再按整宽回算单元数，保证绕器一周首尾闭合。</div>
<div><b>曼陀罗 · 三转</b><br>外 · 几何律动（回纹＋团花咬合）；中 · 八瓣放射（三朵团花铺开）；内 · 一心放射（花心与射线走釉里红）。三件同一骨法，由外向内收拢。</div>
</div>
<div class="grid">
"""


def thumb(path, w=760):
    im = Image.open(path)
    im = im.crop((int(im.width * 0.28), 0, int(im.width * 0.72), im.height))
    im.thumbnail((w, 2000))
    b = io.BytesIO(); im.save(b, 'JPEG', quality=82)
    return base64.b64encode(b.getvalue()).decode()


def main():
    spec = json.load(open(os.path.join(PAT, 'spec.json'), encoding='utf-8'))
    met = json.load(open(os.path.join(PAT, 'metrics.json'), encoding='utf-8'))
    out = [HEAD.replace('__CSS__', CSS)]
    for d in spec['designs']:
        k = d['key']
        shot = os.path.join(PAT, k, '04_上器.png')
        m = met.get(k, {})
        out.append('<div class="c"><a class="shot" href="%s/03_%s.html"><img alt="%s" src="data:image/jpeg;base64,%s"></a>'
                   '<div class="meta"><h2>%s</h2><p class="x">%s</p><p class="d">%s</p>'
                   '<p class="k">接缝比 %s ／ 器身覆盖 最低 %s%% 中位 %s%% ／ 贴图 %s</p>'
                   '<a class="go" href="%s/03_%s.html">看三维 ↗</a></div></div>'
                   % (k, d['file'], d['title'], thumb(shot), d['title'], d['sub'], d['note1'],
                      m.get('seam_ratio', '—'), m.get('body_cover_min', '—'),
                      m.get('body_cover_median', '—'), m.get('tex', '1828×1266'),
                      k, d['file']))
    out.append('</div><footer>制器尚象 · 纹饰谱 ｜ 生成器 <code>cases/patterns/gen.py</code>，目录页 <code>scripts/mkpatterns.py</code>'
               ' ｜ 校验 <code>make verify</code></footer></body></html>')
    p = os.path.join(PAT, 'index.html')
    open(p, 'w', encoding='utf-8').write(''.join(out))
    print('写出 %s  %.0f KB' % (p, os.path.getsize(p) / 1024))


if __name__ == '__main__':
    main()

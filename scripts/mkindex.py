# -*- coding: utf-8 -*-
"""为仓库里的内容目录生成最小索引页（GitHub Pages 不开目录浏览，无 index.html 就 404）。

    python3 scripts/mkindex.py

会为 demos / playbook / prompts / docs 及 docs 下各子目录写一份 index.html：
    .html  → 直接打开
    .md    → 走 ../md.html?f=… 渲染
    子目录 → 其 index.html
"""
import os
import html
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = ['demos', 'playbook', 'prompts', 'docs', 'assets', 'src',
        'cases/qinghua', 'cases/qinghua/母本', 'cases/qinghua/展开长卷', 'cases/qinghua/图版',
        'cases/qinghua/缩略', 'cases/qinghua/svg', 'cases/qinghua/svg/线描', 'cases/qinghua/svg/上色',
        'cases/qinghua/提示词', 'cases/qinghua/报告', 'cases/qinghua/工具代码',
        'docs/声律', 'docs/梅瓶', 'docs/玉壶春', 'docs/鸮尊',
        'cases/bodhi', 'cases/bodhi/报告', 'cases/bodhi/验收图', 'cases/bodhi/源',
        'playbook/菩提壶', 'prompts/菩提壶',
        'assets/母本', 'assets/成品', 'assets/矢量', 'assets/长卷母本',
        'assets/设计稿', 'assets/内容', 'assets/数据', 'assets/模型',
        'assets/字体', 'assets/references']

CSS = """
:root{--ink:#22354c;--sub:#6b7c8f;--line:#e2e8ee;--bg:#fbfaf6;--accent:#2f5d8a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
     font:16px/1.75 -apple-system,"PingFang SC","Noto Serif CJK SC",serif}
header{padding:26px 22px 10px;max-width:820px;margin:0 auto}
header a{color:var(--accent);text-decoration:none;font-size:14px}
h1{font-size:24px;margin:10px 0 4px;font-weight:600}
p.sub{color:var(--sub);font-size:14px;margin:0}
main{max-width:820px;margin:0 auto;padding:8px 22px 80px}
ul{list-style:none;padding:0;margin:18px 0}
li{border-bottom:1px solid var(--line)}
a.item{display:flex;justify-content:space-between;gap:14px;align-items:center;
       padding:11px 4px;text-decoration:none;color:var(--ink)}
a.item .n{margin-right:auto}
img.thumb{width:58px;height:58px;object-fit:cover;border-radius:6px;
          border:1px solid var(--line);background:#eef2f6;flex:0 0 58px}
a.item:hover{background:#f3f6fa}
a.item .n{font-size:16px}
a.item .m{color:var(--sub);font-size:12.5px;white-space:nowrap}
"""


def nice(name):
    return os.path.splitext(name)[0].replace('_', ' ')


def kb(p):
    n = os.path.getsize(p)
    return ('%.0f KB' % (n / 1024)) if n < 1048576 else ('%.1f MB' % (n / 1048576))


def build(d, rel_up):
    absd = os.path.join(ROOT, d)
    if not os.path.isdir(absd):
        return
    names = sorted(os.listdir(absd))
    items = []
    for dn in names:
        if dn.startswith('.') or dn == 'index.html':
            continue
        p = os.path.join(absd, dn)
        if os.path.isdir(p):
            items.append((dn, 'index.html', '目录', 0))
        elif dn.endswith('.html'):
            items.append((nice(dn), urllib.parse.quote(dn), kb(p), 1))
        elif dn.endswith('.md'):
            items.append((nice(dn), rel_up + 'md.html?f=' +
                          urllib.parse.quote(d + '/' + dn), 'Markdown · ' + kb(p), 2))
        elif dn.lower().endswith(('.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg')):
            items.append((nice(dn), urllib.parse.quote(dn),
                          dn.rsplit('.', 1)[-1].upper() + ' · ' + kb(p), 3, dn))
        elif dn.lower().endswith(('.json', '.obj', '.glb', '.gltf', '.csv', '.txt',
                                  '.py', '.js', '.html', '.zip', '.ttf', '.otf', '.woff2')):
            items.append((nice(dn), urllib.parse.quote(dn),
                          dn.rsplit('.', 1)[-1].upper() + ' · ' + kb(p), 4))
    items.sort(key=lambda x: (x[3], x[0]))
    rows = []
    for it in items:
        name, href, meta = it[0], it[1], it[2]
        thumb = it[4] if len(it) > 4 else None
        tgt = ' target="_blank" rel="noopener"' if href.endswith('.html') and 'md.html' not in href else ''
        pic = ('<img class="thumb" loading="lazy" src="%s" alt="">' % html.escape(thumb)) if thumb else ''
        rows.append('<li><a class="item" href="%s"%s>%s<span class="n">%s</span>'
                    '<span class="m">%s</span></a></li>'
                    % (html.escape(href), tgt, pic, html.escape(name), html.escape(str(meta))))
    title = d.replace('/', ' · ')
    page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>%s · 制器尚象</title><style>%s</style></head><body>'
            '<header><a href="%sindex.html">← 回首屏</a><h1>%s</h1>'
            '<p class="sub">%d 项 · 制器尚象 · 形／象／工</p></header>'
            '<main><ul>%s</ul></main></body></html>'
            % (title, CSS, rel_up, title, len(rows), ''.join(rows)))
    open(os.path.join(absd, 'index.html'), 'w', encoding='utf-8').write(page)
    print('index', d, len(rows))


if __name__ == '__main__':
    for d in DIRS:
        depth = d.count('/')
        build(d, '../' * (depth + 1))
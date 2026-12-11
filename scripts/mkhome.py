#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成总站首页 index.html（单文件、零外链、缩略图 base64 内嵌）。

    python3 scripts/mkhome.py

首页把四条线摆在一屏：纹饰谱（三十卷长卷 → 上器）、器型谱（梅瓶／葫芦／曼陀罗／
诗词题）、三条轨（引擎／案例／工序），再落到方法与边界。所有卡片链接都是仓内相对路径，
缩略图现取现压，不引用任何外部资源。
"""
import base64, glob, io, json, os, sys
from urllib.parse import quote, unquote
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT = os.path.join(ROOT, 'cases', 'qinghua', '上器')


def thumb(path, box=(560, 780), crop='vase'):
    """上器截图是带界面的整页，裁掉左上说明、右上按钮与底部切换条，只留器身。"""
    im = Image.open(path).convert('RGB')
    if crop == 'vase':
        im = im.crop((int(im.width * 0.20), int(im.height * 0.06),
                      int(im.width * 0.80), int(im.height * 0.90)))
    elif crop == 'none':
        pass                                  # 已是纯净渲染，别裁
    im.thumbnail(box)
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=80, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def wide(path, box=(1100, 420)):
    im = Image.open(path).convert('RGB')
    im.thumbnail(box)
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=82, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


def exists(*p):
    return os.path.exists(os.path.join(ROOT, *p))


CSS = """
:root{--ink:#1b3a63;--deep:#12294a;--sub:#6b7f96;--line:#dcd2bb;--line2:#ebe4d2;
      --paper:#fcfaf4;--gold:#b08a4a}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;color:var(--ink);background:
  radial-gradient(120% 60% at 50% 0%,#fdfbf6,#f6f1e4 55%,#efe8d6);
  font-family:"Noto Serif CJK SC","Songti SC",Georgia,serif;
  -webkit-font-smoothing:antialiased}
.w{max-width:1200px;margin:0 auto;padding:0 26px}
a{color:var(--ink);text-decoration:none}
/* hero */
header{padding:64px 0 30px;position:relative}
.epi{font-size:12.5px;color:var(--sub);letter-spacing:.24em;margin:0 0 18px}
h1{font-size:clamp(38px,6vw,66px);letter-spacing:.22em;margin:0 0 18px;font-weight:600;
   color:var(--deep)}
.lead{max-width:760px;font-size:15.5px;line-height:2.05;color:#33506f;margin:0}
.lead b{font-weight:600;color:var(--deep);border-bottom:1px solid var(--gold);padding-bottom:1px}
.stats{display:flex;flex-wrap:wrap;gap:34px;margin:34px 0 0;padding:20px 0;
  border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.stats div{min-width:96px}
.stats .n{font-size:26px;letter-spacing:.04em;color:var(--deep)}
.stats .t{font-size:11.5px;color:var(--sub);letter-spacing:.16em;margin-top:2px}
/* nav */
nav{position:sticky;top:0;z-index:9;background:rgba(252,250,244,.92);
  border-bottom:1px solid var(--line2);backdrop-filter:blur(6px)}
nav .w{display:flex;gap:26px;overflow-x:auto;padding:12px 26px;font-size:13px;
  letter-spacing:.1em;color:#456a90;white-space:nowrap}
nav a:hover{color:var(--gold)}
/* sections */
section{padding:56px 0 6px}
.sn{font-size:11.5px;color:var(--gold);letter-spacing:.3em;margin:0 0 10px}
h2{font-size:clamp(22px,3vw,28px);letter-spacing:.1em;margin:0 0 12px;font-weight:600;
   color:var(--deep)}
.note{max-width:820px;font-size:14px;line-height:2;color:#4a647f;margin:0 0 26px}
.note code{font-family:ui-monospace,Menlo,monospace;font-size:12.5px;color:#33506f;
  background:#f1ebdb;padding:1px 5px;border-radius:3px;overflow-wrap:anywhere}
/* feature */
.feat{display:grid;grid-template-columns:1.15fr 1fr;gap:30px;align-items:start}
.feat .big{border:1px solid var(--line);background:#fffdf7;border-radius:14px;
  overflow:hidden;display:block}
.feat .big img{display:block;width:100%;height:440px;object-fit:contain;object-position:50% 50%;background:#fffdf7;padding:10px}
.feat .big .cap{padding:14px 16px 16px;border-top:1px solid var(--line2)}
.feat .big h3{margin:0 0 4px;font-size:16px;letter-spacing:.08em}
.feat .big p{margin:0;font-size:12.5px;color:var(--sub);line-height:1.85}
.links{border:1px solid var(--line);background:#fffdf7;border-radius:14px;padding:6px 18px}
.links a{display:flex;justify-content:space-between;gap:12px;padding:13px 0;
  border-bottom:1px solid var(--line2);font-size:14.5px}
.links a:last-child{border-bottom:0}
.links a span.m{color:var(--sub);font-size:12px;white-space:nowrap}
.links a:hover{color:var(--gold)}
/* grid cards */
.grid{display:grid;gap:20px;grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
.c{background:#fffdf7;border:1px solid var(--line);border-radius:12px;overflow:hidden;
  display:flex;flex-direction:column;transition:.18s}
.c:hover{transform:translateY(-2px);border-color:#c9b995;box-shadow:0 8px 22px -14px #6b5a34}
.c img{display:block;width:100%;height:300px;object-fit:contain;background:#fffdf7;padding:10px}
.c .m{padding:12px 14px 15px}
.c h3{margin:0 0 3px;font-size:15px;letter-spacing:.06em}
.c p{margin:0;font-size:11.5px;color:var(--sub);line-height:1.75}
.c .k{margin-top:6px;font-size:10.5px;color:#95a3b2;letter-spacing:.02em}
.strip{display:block;margin-top:24px;border:1px solid var(--line);border-radius:14px;
  overflow:hidden;background:#fffdf7;position:relative}
.strip img{display:block;width:100%;height:auto}
.strip .t{display:flex;flex-wrap:wrap;align-items:baseline;gap:12px;padding:12px 16px 14px;
  border-top:1px solid var(--line2)}
.strip b{font-size:15px;letter-spacing:.12em}
.strip i{font-style:normal;font-size:11.5px;color:var(--sub)}
/* tracks */
.tracks{display:grid;gap:20px;grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
.tr{border:1px solid var(--line);border-radius:12px;background:#fffdf7;padding:20px 22px}
.tr h3{margin:0 0 6px;font-size:16px;letter-spacing:.08em}
.tr p{margin:0 0 12px;font-size:12.5px;color:var(--sub);line-height:1.85}
.tr a{display:block;font-size:13px;padding:7px 0;border-top:1px dashed var(--line2)}
.tr a:hover{color:var(--gold)}
/* rule table */
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}
.rule{border-collapse:collapse;width:100%;font-size:13px;margin:6px 0 0}
.rule td,.rule th{overflow-wrap:anywhere}
.rule td,.rule th{border-bottom:1px solid var(--line2);padding:9px 10px;text-align:left;
  vertical-align:top}
.rule th{color:var(--sub);font-weight:400;letter-spacing:.08em;font-size:12px}
footer{margin-top:64px;padding:26px 0 60px;border-top:1px solid var(--line);
  font-size:12px;color:var(--sub);line-height:2}
footer a{border-bottom:1px solid var(--line)}
@media (max-width:820px){
  .feat{grid-template-columns:1fr}
  h1{letter-spacing:.12em}
  .stats{gap:20px}
  .c img{height:240px}
}
"""


def card(href, title, meta, img, key=None, external_note=None):
    k = '<p class="k">%s</p>' % key if key else ''
    return ('<a class="c" href="%s"><img alt="%s" src="%s">'
            '<div class="m"><h3>%s</h3><p>%s</p>%s</div></a>'
            % (href, title, img, title, meta, k))


def main():
    spec = json.load(open(os.path.join(PAT, 'spec.json'), encoding='utf-8'))
    met = json.load(open(os.path.join(ROOT, 'cases', 'patterns', 'metrics.json'),
                         encoding='utf-8'))
    ds = spec['designs']
    ok = [d for d in ds if os.path.exists(os.path.join(ROOT, d['key'], '04_上器.png'))
          or os.path.exists(os.path.join(ROOT, d['key'], '04_上器.png'))]
    rules = [m['seam_ratio'] for m in met.values() if 'seam_ratio' in m]

    # 首屏：缠枝花卉上器（卷三）与三十卷谱系墙的对照
    hero_img = thumb(os.path.join(PAT, 'qh_zhezhi', '04_上器.png'), box=(620, 900), crop='vase')
    band = wide(os.path.join(ROOT, 'cases/qinghua/batch4/展开长卷/31_暗八仙.webp'))

    H = []
    H.append('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">')
    H.append('<meta name="viewport" content="width=device-width,initial-scale=1">')
    H.append('<title>制器尚象 · 青花纹饰谱与上器（形 · 象 · 工）</title>')
    H.append('<meta name="description" content="制器尚象：三十卷青花长卷绕上梅瓶的三维复原，'
             '加引擎轨、案例轨、工序轨三条线。单文件、零外链、离线可开。">')
    H.append('<style>%s</style></head><body>' % CSS)

    H.append('<header><div class="w">')
    H.append('<p class="epi">《周易·系辞上》 以制器者尚其象</p>')
    H.append('<h1>制器尚象</h1>')
    H.append('<p class="lead">把一张纹饰长卷，按器型反推回一只瓶。'
             '<b>三十卷</b>青花长卷自口沿至圈足六层叙事，绕成整圈贴上去，'
             '就落成元青花的层序 —— 边饰是长卷自己带的。<b>几何交给程序</b>（等分、闭合、相位），'
             '<b>写意交给模型</b>，接缝以「首末列差 ÷ 邻列中位差」实测为 1 附近才算闭合。</p>')
    H.append('<div class="stats">')
    pages = 0
    for p in glob.glob(os.path.join(ROOT, 'cases', '**', '*.html'), recursive=True):
        t = open(p, encoding='utf-8', errors='ignore').read()
        if 'THREE' in t or 'PerspectiveCamera' in t:
            pages += 1
    for n, t in ((str(len(ds)), '青花长卷'), (str(len(ds)), '上器成品'), ('6', '纹样六条'),
                 (str(pages), '单文件页'), ('0', '外部依赖')):
        H.append('<div><div class="n">%s</div><div class="t">%s</div></div>' % (n, t))
    H.append('</div></div></header>')

    H.append('<nav><div class="w">'
             '<a href="#patterns">纹饰谱</a><a href="#how">一器怎么成</a>'
             '<a href="#vessels">器型谱</a><a href="#tracks">三条轨</a>'
             '<a href="#method">方法与边界</a><a href="md.html?f=cases/qinghua/README.md">工单</a>'
             '</div></nav>')

    # 一 · 纹饰谱
    H.append('<section id="patterns"><div class="w">')
    H.append('<p class="sn">壹</p><h2>青花纹饰谱 · 三十卷</h2>')
    H.append('<p class="note">卷 01–10 案头花木鸟兽，11–20 密锦水波宗教人间，'
             '31–40 道教题材（暗八仙至三清朝元）；卷 21–30 属第三批，另存未并入本链。每卷一张 2:1 平面展开长卷，'
             '居中裁到梅瓶展开比 <code>1.6462</code> 后整圈闭合，高取 <code>1244</code> 零畸变。'
             '下面入口依次是：谱系墙（三十卷全景）、两批单文件浏览页（含矢量原稿）、单卷三维。</p>')
    H.append('<div class="feat">')
    H.append('<a class="big" href="cases/qinghua/上器/index.html"><img alt="谱系墙" src="%s">'
             '<div class="cap"><h3>三十卷谱系墙</h3>'
             '<p>一卷一卡，接缝比与器身覆盖逐卷标注；点卡进三维页。</p></div></a>' % hero_img)
    H.append('<div class="links">')
    nav_links = [
        ('cases/qinghua/上器/index.html', '谱系墙 · 三十卷并置', '点卡进 3D'),
        ('cases/qinghua/上器/dj_baxian/03_八仙过海上器.html', '单卷示例 · 八仙过海', '接缝比 1.19'),
        ('cases/qinghua/青花纹饰谱.html', '第一批浏览页 · 卷 01–10', '矢量原稿内嵌'),
        ('cases/qinghua/batch2/青花纹饰谱_第二批.html', '第二批浏览页 · 卷 11–20', '矢量原稿内嵌'),
        ('cases/qinghua/batch4/青花纹饰谱_道教纹饰.html', '第四批浏览页 · 卷 31–40 道教', '十卷 SVG'),
        ('cases/patterns/index.html', '纹样六条与曼陀罗三转', '回纹程序绘制'),
    ]
    for href, label, note in nav_links:
        H.append('<a href="%s"><span>%s</span><span class="m">%s</span></a>'
                 % (quote(href), label, note))
    H.append('</div></div></section>')

    # 二 · 一器怎么成
    H.append('<section id="how"><div class="w">')
    H.append('<p class="sn">贰</p><h2>一器怎么成</h2>')
    H.append('<p class="note">长卷本就是六层：口沿回纹、肩部蕉叶、如意云肩、腹部主纹、'
             '变形莲瓣、海水江崖足。绕器时先做整圈闭合（首尾交叉淡化，输出 2048−k 宽，'
             '<b>不再缩回原宽</b>，否则重采样会把严格闭合抹掉），再按剖面半径反算画幅高，'
             '最后才是贴图与出图。</p>')
    band_href = quote('cases/qinghua/batch4/青花纹饰谱_道教纹饰.html')
    H.append('<a class="big" href="%s" '
             'style="display:block;border:1px solid var(--line);border-radius:14px;'
             'overflow:hidden;background:#fffdf7">'
             '<img alt="展开长卷" src="%s" style="display:block;width:100%%;height:auto">'
             '<div class="cap" style="padding:14px 16px 16px;border-top:1px solid var(--line2)">'
             '<h3 style="margin:0 0 4px;font-size:16px">卷三十一 · 暗八仙（2048 × 1024 展开长卷）</h3>'
             '<p style="margin:0;font-size:12.5px;color:var(--sub);line-height:1.85">'
             '八件法器等距横排，各束飘带；页面里可看同一卷的线描与五档分水。</p>'
             '</div></a>' % (band_href, band))
    H.append('</div></section>')

    # 三 · 器型谱
    H.append('<section id="vessels"><div class="w">')
    H.append('<p class="sn">叁</p><h2>器型谱 · 梅瓶、葫芦与菩提壶</h2>')
    H.append('<p class="note">同一套内核换器型：梅瓶 35 点剖面、展开比 1.6462；'
             '葫芦 45 点、双鼓按 φ 反推、展开比 1.477，比 φ 窄 9%，故走 <code>fit</code> 而非等分。'
             '曼陀罗三转是同一链路上的纯几何母本，用来校回纹与放射。'
             '菩提壶不走展开贴图，走三视对齐与数字转译：读数、自检与审计全可复核。'
             '谱上每一格都由 <code>cases/registry.json</code> 生成。</p>')
    H.append('<div class="grid">')
    # 器型谱一律由 cases/registry.json 生成：加一件器物 = 加一条记录，不改本文件
    reg = json.load(open(os.path.join(ROOT, 'cases', 'registry.json'), encoding='utf-8'))
    # section 字段把谱分成两带：vessel（器形本体，默认）与 materials（同型异相）
    for c in reg['cases']:
        if c.get('section', 'vessel') != 'vessel':
            continue
        img = os.path.join(ROOT, c['thumb'])
        if not os.path.exists(img):
            continue
        box = tuple(c.get('box') or (520, 760))
        H.append(card(quote(c['entry']), c['title'], c['meta'],
                      thumb(img, box=box, crop=c.get('crop', 'vase')),
                      c.get('badge')))
    H.append('</div>')

    # 材质谱：同一器形换材质层，形不动、象全变
    mats = [c for c in reg['cases'] if c.get('section') == 'materials']
    if mats:
        H.append('<p class="sn" style="margin-top:42px">附 · 材质谱</p>'
                 '<h3 style="font-size:19px;letter-spacing:.1em;margin:0 0 10px;'
                 'color:var(--deep)">一型六相 · 同一件壶的六种出处</h3>'
                 '<p class="note" style="margin-bottom:20px">器形只解一次，材质另立一层：'
                 '单变量原则（只换材质与装饰，视角光线写死同一后缀）、锁定项逐条点名'
                 '（不说「壶型不变」）、唯一结构基准（六款线框共用同一张校正版三视图，'
                 '铭文只许叠加）。渲染图证「象」，线框图证「形没漂」，两层分开存。</p>')
        for c in mats:
            img = os.path.join(ROOT, c['thumb'])
            if not os.path.exists(img):
                continue
            box = tuple(c.get('box') or (1200, 460))
            H.append('<a class="strip" href="%s" style="margin-top:8px">'
                     '<img alt="%s" src="%s">'
                     '<span class="t" style="align-items:flex-start">'
                     '<b>%s</b><i>%s</i><i style="flex:1 1 100%%;line-height:1.9">%s</i>'
                     '</span></a>'
                     % (quote(c['entry']), c['title'],
                        wide(img, box=box), c['title'], c.get('badge'), c['meta']))
    # 并排仓：专题仓独立开发布，本站只挂入口，不搬它的历史证据
    twin = [c for c in reg['cases'] if c.get('site')]
    for c in twin:
        H.append('<p class="note" style="margin:16px 0 0">并排仓 · '
                 '<a href="%s" style="color:var(--accent)">%s 专题站</a>'
                 '（<a href="%s" style="color:var(--accent)">源码</a>）——'
                 '本站收其成品页、构建链与 %s 张方法卡；16 个历史成品、308 张逐版截图、'
                 '20 余份网格史留在专题仓查。两仓并排，不覆盖、不合并。</p>'
                 % (c['site'], c['title'], c.get('repo', c['site']), 11))
    cover = os.path.join(ROOT, 'cases/hulu/07_七子记封面_小.webp')
    if os.path.exists(cover):
        H.append('<a class="strip" href="%s">'
                 '<img alt="七子记 · 封面" src="%s">'
                 '<span class="t"><b>七子记</b>'
                 '<i>一藤七瓜，一瓜一子 · 绕器七角度 · 每 52° 一帧</i></span></a>'
                 % (quote('cases/hulu/06_七子记.html'),
                    wide(cover, box=(1400, 560))))
    H.append('</div></section>')

    # 四 · 三条轨
    H.append('<section id="tracks"><div class="w">')
    H.append('<p class="sn">肆</p><h2>三条轨</h2>')
    H.append('<p class="note">器形复原不止一条路：一条管任意器形的引擎，一件做到底的案例，'
             '一条按真实制瓷顺序讲清颜色与接缝的工序。</p>')
    H.append('<div class="tracks">')
    H.append('<div class="tr"><h3>引擎轨 · 器形适配器 V13</h3>'
             '<p>一张瓷器照 → 实测轮廓 → 展开长卷 → 弧长 UV → 单文件 3D。'
             '正多棱与异形靠「分段轮廓近似棱线」，四档棱线可切。</p>'
             '<a href="examples/八方梅瓶_突破版3D.html">八方梅瓶 · 19.4 MB 单文件</a>'
             '<a href="examples/六方瓶_突破版3D.html">六方瓶 · 21.7 MB 单文件</a></div>')
    yhc = quote('cases/yuhuchun/青花瓷瓶3D复原.html')
    H.append('<div class="tr"><h3>案例轨 · 玉壶春瓶 v4.1</h3>'
             '<p>四阶段复原：取证、判形、上纹、成器。每一步的裁决与证据都留在 '
             '<code>cases/yuhuchun/docs/</code>。</p>'
             '<a href="%s">青花缠枝菊纹玉壶春瓶 · 四阶段</a>'
             '<a href="cases/yuhuchun/">工程目录版（可改 shader 与贴图）</a></div>' % yhc)
    H.append('<div class="tr"><h3>工序轨 · 色系与彩陶</h3>'
             '<p>釉下青花、釉里红、龙泉青釉、马家窑彩陶：颜色不是贴图，'
             '是釉、火与坯的次序。</p>'
             '<a href="cases/craft/blue-and-white-3d.html">青花玉壶春</a>'
             '<a href="cases/craft/underglaze-red-3d.html">釉里红 / 龙泉青釉</a>'
             '<a href="cases/craft/ceramic-3d-statue.html">马家窑彩陶罐</a>'
             '<a href="cases/craft/index.html">工序轨全部页面</a></div>')
    H.append('</div></div></section>')

    # 五 · 方法与边界
    H.append('<section id="method"><div class="w">')
    H.append('<p class="sn">伍</p><h2>方法与边界</h2>')
    H.append('<div class="tw"><table class="rule">')
    H.append('<tr><th style="width:22%">判据</th><th>口径</th></tr>')
    H.append('<tr><td>接缝闭合</td><td>首末列差 ÷ 邻列中位差，实测 30 卷落在 '
             '%.2f–%.2f，1 附近即与普通相邻列无异，不靠肉眼。</td></tr>'
             % (min(rules), max(rules)))
    H.append('<tr><td>画幅</td><td>梅瓶零畸变 2048×1244，葫芦 2048×1387；'
             '先按 2πr 算高，再贴。</td></tr>')
    H.append('<tr><td>回纹</td><td>方格螺旋不交给模型，按带高反推间距、按整宽回算单元数；'
             '回纹不上颈部（圆周只有肩部六分之一，横压六倍会变竖条）。</td></tr>')
    H.append('<tr><td>交付</td><td>单文件、零外链、断网可开；三档视图（展开／线稿／三维）。</td></tr>')
    H.append('<tr><td>存疑</td><td>被否的稿不销毁：撤出正式文档，另库另存并标存疑。'
             '偏差如实写在卷说明里（如羽人带翼、三清为类佛坐像）。</td></tr>')
    H.append('<tr><td>冷存</td><td>GB 级母本与大页不进仓，挂 Releases：'
             '<a href="https://github.com/q1z2q3-debug/zhiqi-shangxiang/releases" '
             'style="border-bottom:1px solid var(--line)">v-coldstore-*</a>，包内保留原路径，解压即复原。</td></tr>')
    H.append('</table></div></div></section>')

    H.append('<footer><div class="w">')
    H.append('制器尚象 ｜ 本站由 <code>scripts/mkhome.py</code> 生成，谱系墙由 '
             '<code>scripts/mkwall.py</code> 生成，上器链路 <code>cases/patterns/gen.py</code>。<br>')
    H.append('仓库 <a href="https://github.com/q1z2q3-debug/zhiqi-shangxiang">q1z2q3-debug/zhiqi-shangxiang</a> ｜ '
             'MIT ｜ 纯器无字，纹饰皆有出处；推断与实测分开标注。')
    H.append('</div></footer></body></html>')

    out = ''.join(H)
    sys.path.insert(0, ROOT)
    from core.page import HOUSE_HOSTS, assert_offline
    assert_offline(out, allow_hosts=HOUSE_HOSTS)
    p = os.path.join(ROOT, 'index.html')
    open(p, 'w', encoding='utf-8').write(out)
    print('写出 %s  %.0f KB' % (p, os.path.getsize(p) / 1024))


if __name__ == '__main__':
    main()
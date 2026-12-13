# -*- coding: utf-8 -*-
"""通体青花线稿谱 · 浏览器验收（桌面 / 移动端 / reduced-motion）"""
from playwright.sync_api import sync_playwright
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)   # 验收产物统一落在脚本所在目录，不污染调用方 cwd
_DEMOS = os.path.normpath(os.path.join(HERE, '..', '..', 'demos', '制器尚象·通体青花线稿谱.html'))
PAGE = _DEMOS if os.path.exists(_DEMOS) else os.path.join(HERE, '制器尚象·通体青花线稿谱.html')
U = 'file://' + PAGE
exe = os.environ.get('CHROMIUM_PATH', '/usr/local/bin/chromium')
if not os.path.exists(exe): exe = None
ARGS = ['--no-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle',
        '--use-angle=swiftshader', '--disable-gpu-sandbox']


def open_page(br, vp, reduced=False):
    pg = br.new_page(viewport=vp, reduced_motion='reduce' if reduced else 'no-preference')
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)[:200]))
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text[:160])
          if m.type in ('error', 'warning') else None)
    pg.goto(U); pg.wait_for_timeout(6000)
    d = dict(ready=pg.evaluate('typeof window.__EMB_READY__'),
             glError=pg.evaluate("document.getElementById('gl').getContext('webgl').getError()"),
             forms=pg.evaluate('__EMB_FORMS__.length'),
             verts=pg.evaluate('__EMB_FORMS__.reduce((a,f)=>a+f.verts,0)'),
             texReady=pg.evaluate('__EMB_TEXREADY__()'),
             errs=errs[:3])
    return pg, d


def audit(pg):
    pg.evaluate('__EMB_AUDITFN__()'); pg.wait_for_timeout(400)
    A = pg.evaluate('__EMB_AUDIT__||[]')
    return '%d/%d' % (sum(1 for x in A if x[1]), len(A)), [x for x in A if not x[1]]


out = {}
with sync_playwright() as pw:
    br = pw.chromium.launch(headless=True, executable_path=exe, args=ARGS) if exe \
        else pw.chromium.launch(headless=True, args=ARGS)

    pg, d = open_page(br, {'width': 1440, 'height': 900})
    print('=== 桌面 1440×900 ==='); print(json.dumps(d, ensure_ascii=False))
    pg.keyboard.press('Escape')

    # 三态
    modes = []
    for m in (0, 1, 2):
        pg.evaluate('__EMB_SETMODE__(%d)' % m); pg.wait_for_timeout(850)
        modes.append((m, pg.evaluate('__EMB_STATE__.mode'), pg.evaluate('__EMB_TEXREADY__()')))
    print('三态', modes)
    pg.evaluate('__EMB_SETMODE__(1)'); pg.wait_for_timeout(700)

    # 三档密度
    dens = []
    for k in (0, 1, 2):
        pg.evaluate('__EMB_SETDENS__(%d)' % k); pg.wait_for_timeout(750)
        dens.append(pg.evaluate('__EMB_DENS__()'))
    print('三档密度', dens, '| path 数', pg.evaluate('__EMB_SINFO__.path'))
    pg.evaluate('__EMB_SETDENS__(1)'); pg.wait_for_timeout(600)

    # 逐层绘制（真实时间，720ms/层）
    pg.evaluate('__EMB_PLAY__()'); pg.wait_for_timeout(2500)
    mid = pg.evaluate('__EMB_STATE__.play')
    pg.screenshot(path='验收_通体_逐层.png')
    pg.wait_for_timeout(2600)
    print('逐层：2.5s 到第 %s 层，5.1s 后 playing=%s' %
          (mid, pg.evaluate('__EMB_STATE__.playing')))
    pg.evaluate('__EMB_SETMODE__(1)'); pg.wait_for_timeout(650)

    # 九形制
    names = []
    for i in range(pg.evaluate("__NF__")):
        pg.evaluate('__EMB_SETFORM__(%d)' % i); pg.wait_for_timeout(280)
        names.append(pg.evaluate('__EMB_FORMS__[%d].name' % i))
    print('全谱 %d 器'%len(names), names)
    pg.evaluate('__EMB_SETFORM__(0)'); pg.wait_for_timeout(400)
    pg.screenshot(path='验收_通体_01_线稿.png')

    pg.keyboard.press('g'); pg.wait_for_timeout(800)
    pg.screenshot(path='验收_通体_02_全器同屏.png')
    grid = pg.eval_on_selector_all('#gridLabels .gl', 'e=>e.length')
    pg.keyboard.press('g'); pg.keyboard.press('t'); pg.wait_for_timeout(700)
    pg.screenshot(path='验收_通体_03_三视.png')
    tri = pg.evaluate('__EMB_TRI__()'); pg.keyboard.press('t'); pg.wait_for_timeout(300)

    # 导出矢量 SVG
    svg = pg.evaluate("__EMB_SVG__.line['中']")
    print('导出 SVG：%d 字节 | path %d | <image> %d' %
          (len(svg), svg.count('<path'), svg.count('<image')))

    sc, fails = audit(pg)
    print('自检', sc, '| FAIL', fails[:3])
    print('glError 复检', pg.evaluate("document.getElementById('gl').getContext('webgl').getError()"))
    out['desktop'] = dict(d, audit=sc, modes=modes, dens=dens, gridLabels=grid,
                          tri=tri, svgBytes=len(svg), svgPaths=svg.count('<path'))
    pg.keyboard.press('Escape'); pg.close()

    # 移动端
    m, md = open_page(br, {'width': 390, 'height': 844})
    print('\n=== 移动端 390×844 ==='); print(json.dumps(md, ensure_ascii=False))
    overflow = m.evaluate("(function(){var b=document.getElementById('bar');"
                          "return b.scrollHeight>b.clientHeight+2;})()")
    msc, mfails = audit(m)
    print('工具条溢出', overflow, '| 自检', msc, '| FAIL', mfails[:3])
    m.keyboard.press('Escape'); m.keyboard.press('g'); m.wait_for_timeout(750)
    m.screenshot(path='验收_通体_04_移动端全器.png')
    out['mobile'] = dict(md, audit=msc, barOverflow=overflow)
    m.close()

    # reduced-motion
    r, rd = open_page(br, {'width': 1440, 'height': 900}, True)
    print('\n=== reduced-motion === 自转', r.evaluate('__EMB_STATE__.spin'), '| err', rd['errs'])
    out['reduced'] = dict(rd, spin=r.evaluate('__EMB_STATE__.spin'))
    r.close(); br.close()

json.dump(out, open(os.path.join(HERE, '验收_通体_结果.json'), 'w'),
          ensure_ascii=False, indent=2)
print('\n结果已写 验收_通体_结果.json')

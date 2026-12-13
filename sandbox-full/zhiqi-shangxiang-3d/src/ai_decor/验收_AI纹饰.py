# -*- coding: utf-8 -*-
"""AI 多元纹饰谱 · 浏览器验收（桌面 / 移动端 / reduced-motion）"""
from playwright.sync_api import sync_playwright
import os, json

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)   # 验收产物统一落在脚本所在目录，不污染调用方 cwd
_CANDS = [
    os.path.join(HERE, '..', '..', 'demos', '制器尚象·AI多元纹饰谱.html'),  # GitHub 仓库
    os.path.join(HERE, '..', '..', '..', 'demos', '制器尚象·AI多元纹饰谱.html'),  # aether 工作布局
    os.path.join(HERE, '制器尚象·AI多元纹饰谱.html'),
]
PAGE = next((os.path.normpath(x) for x in _CANDS if os.path.exists(x)),
            os.path.normpath(_CANDS[0]))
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
    pg.goto(U, wait_until='load'); pg.wait_for_timeout(9000)
    d = dict(ready=pg.evaluate('typeof window.__EMB_READY__'),
             glError=pg.evaluate("document.getElementById('gl').getContext('webgl').getError()"),
             forms=pg.evaluate('__EMB_FORMS__.length'),
             verts=pg.evaluate('__EMB_FORMS__.reduce((a,f)=>a+f.verts,0)'),
             texReady=pg.evaluate('__AI_TEXREADY__()'),
             vols=pg.evaluate('__AI_INFO__.卷.length'),
             states=pg.evaluate('__AI_INFO__.态.length'),
             seams=pg.evaluate('__AI_INFO__.跨缝比'),
             errs=errs[:4])
    return pg, d


def audit(pg):
    pg.evaluate('__EMB_AUDITFN__()'); pg.wait_for_timeout(450)
    A = pg.evaluate('__EMB_AUDIT__||[]')
    return '%d/%d' % (sum(1 for x in A if x[1]), len(A)), [x for x in A if not x[1]]


out = {}
with sync_playwright() as pw:
    br = pw.chromium.launch(headless=True, executable_path=exe, args=ARGS) if exe \
        else pw.chromium.launch(headless=True, args=ARGS)

    pg, d = open_page(br, {'width': 1440, 'height': 900})
    print('=== 桌面 1440×900 ==='); print(json.dumps(d, ensure_ascii=False))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)

    # 六卷
    vols = []
    for k in range(6):
        pg.evaluate('__AI_SETVOL__(%d)' % k); pg.wait_for_timeout(1100)
        vols.append((pg.evaluate('__AI_VOL__()'), pg.evaluate('__AI_TEXREADY__()')))
    print('六卷', vols)
    # 四态
    modes = []
    for m in range(4):
        pg.evaluate('__AI_SETMODE__(%d)' % m); pg.wait_for_timeout(1000)
        modes.append((m, pg.evaluate('__EMB_STATE__.mode'), pg.evaluate('__AI_TEXREADY__()')))
    print('四态', modes)
    pg.evaluate('__AI_SETVOL__(0)'); pg.evaluate('__AI_SETMODE__(1)'); pg.wait_for_timeout(1000)
    pg.screenshot(path='验收_AI_01_主视图.png')

    # 六卷六态总览截图
    for k in range(6):
        pg.evaluate('__AI_SETVOL__(%d)' % k); pg.wait_for_timeout(850)
        pg.screenshot(path='验收_AI_卷%02d.png' % (k + 1))
    pg.evaluate('__AI_SETMODE__(2)'); pg.wait_for_timeout(900)
    pg.screenshot(path='验收_AI_02_素描态.png')
    pg.evaluate('__AI_SETMODE__(3)'); pg.wait_for_timeout(900)
    pg.screenshot(path='验收_AI_03_分水态.png')
    pg.evaluate('__AI_SETMODE__(0)'); pg.wait_for_timeout(500)
    pg.screenshot(path='验收_AI_04_素坯态.png')
    pg.evaluate('__AI_SETMODE__(1)'); pg.evaluate('__AI_SETVOL__(0)'); pg.wait_for_timeout(900)

    # 巡览（真实时间）
    pg.evaluate('__AI_PLAY__()'); pg.wait_for_timeout(2900)
    print('巡览 2.9s 后到第 %d 卷' % (pg.evaluate('__AI_VOL__()') + 1))
    pg.evaluate('__AI_PLAY__()'); pg.evaluate('__AI_SETVOL__(0)'); pg.wait_for_timeout(900)

    # 九形制
    names = []
    for i in range(pg.evaluate("__NF__")):
        pg.evaluate('__EMB_SETFORM__(%d)' % i); pg.wait_for_timeout(300)
        names.append(pg.evaluate('__EMB_FORMS__[%d].name' % i))
    print('全谱 %d 器'%len(names), names)
    pg.evaluate('__EMB_SETFORM__(0)'); pg.wait_for_timeout(500)

    pg.keyboard.press('g'); pg.wait_for_timeout(1000)
    pg.screenshot(path='验收_AI_05_全器同屏.png')
    grid = pg.eval_on_selector_all('#gridLabels .gl', 'e=>e.length')
    pg.keyboard.press('g'); pg.keyboard.press('t'); pg.wait_for_timeout(900)
    pg.screenshot(path='验收_AI_06_三视.png')
    tri = pg.evaluate('__EMB_TRI__()'); pg.keyboard.press('t'); pg.wait_for_timeout(400)

    # 导出 JPG 数据完整性
    jpg = pg.evaluate("__AI_TEX__[__AI_INFO__.卷[0]]['成品']")
    print('导出 JPG：base64 %d 字符 | data URI %s' %
          (len(jpg), jpg.startswith('data:image/jpeg;base64,')))

    sc, fails = audit(pg)
    print('自检', sc, '| FAIL', fails[:4])
    print('glError 复检', pg.evaluate("document.getElementById('gl').getContext('webgl').getError()"))
    out['desktop'] = dict(d, audit=sc, vols=vols, modes=modes, gridLabels=grid,
                          tri=tri, jpgChars=len(jpg))
    pg.keyboard.press('Escape'); pg.close()

    # 移动端
    m, md = open_page(br, {'width': 390, 'height': 844})
    print('\n=== 移动端 390×844 ==='); print(json.dumps(md, ensure_ascii=False))
    overflow = m.evaluate("(function(){var b=document.getElementById('bar');"
                          "return b.scrollHeight>b.clientHeight+2;})()")
    msc, mfails = audit(m)
    print('工具条溢出', overflow, '| 自检', msc, '| FAIL', mfails[:3])
    m.keyboard.press('Escape'); m.wait_for_timeout(300)
    m.screenshot(path='验收_AI_07_移动端.png')
    out['mobile'] = dict(md, audit=msc, barOverflow=overflow)
    m.close()

    # reduced-motion
    r, rd = open_page(br, {'width': 1440, 'height': 900}, True)
    print('\n=== reduced-motion === 自转', r.evaluate('__EMB_STATE__.spin'), '| err', rd['errs'])
    out['reduced'] = dict(rd, spin=r.evaluate('__EMB_STATE__.spin'))
    r.close(); br.close()

json.dump(out, open(os.path.join(HERE, '验收_AI纹饰_结果.json'), 'w'),
          ensure_ascii=False, indent=2)
print('\n结果已写 验收_AI纹饰_结果.json')

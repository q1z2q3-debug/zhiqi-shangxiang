# -*- coding: utf-8 -*-
r"""
Playwright 无头浏览器终验（四档 × 桌面/移动端 + N 圆棱切换 + 五态 + reduced-motion）。

    python3 -m pip install playwright && playwright install chromium
    python3 tests/e2e_browser.py --html examples/八方梅瓶_突破版3D.html

结果同时写到 build/e2e_result.json（build/ 已被 .gitignore 忽略）。
"""
import os, sys, json, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ARGS = ['--no-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle',
        '--use-angle=swiftshader', '--disable-gpu-sandbox']


def launch(p, exe):
    kw = dict(headless=True, args=ARGS)
    if exe and os.path.exists(exe): kw['executable_path'] = exe
    return p.chromium.launch(**kw)


def audit(pg):
    pg.evaluate("document.getElementById('bAudit').click()")
    pg.wait_for_timeout(800)
    R = pg.evaluate('window.__VEC_AUDIT__||[]')
    pg.evaluate("document.getElementById('auditX').click()")
    return dict(total=len(R), passed=sum(1 for x in R if x[1]),
                failed=[(x[0], x[2]) for x in R if not x[1]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--html', default=os.path.join(REPO, 'examples', '八方梅瓶_突破版3D.html'))
    ap.add_argument('--chromium', default='/usr/local/bin/chromium')
    ap.add_argument('--quick', action='store_true', help='只跑桌面四档')
    a = ap.parse_args()
    url = 'file://' + os.path.abspath(a.html)
    if not os.path.exists(a.html):
        print('✗ 找不到成品:', a.html); return 1
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print('✗ 需要 playwright：pip install playwright && playwright install chromium')
        return 1

    res = dict(html=os.path.basename(a.html), desktop={}, facet={}, stages={},
               mobile={}, reduced=None, errors=[])
    with sync_playwright() as p:
        b = launch(p, a.chromium)
        pg = b.new_page(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
        pg.on('pageerror', lambda e: res['errors'].append('pageerror: ' + str(e)[:200]))
        pg.on('console', lambda m: res['errors'].append(m.type + ': ' + m.text[:140])
              if m.type in ('error', 'warning') else None)
        pg.goto(url); pg.wait_for_timeout(8500)
        res['title'] = pg.inner_text('#head .n')
        print('=== 桌面 ===', res['title'])
        for fm in (0, 1, 2, 3):
            pg.evaluate('__VEC_SETFORM__(%d)' % fm); pg.wait_for_timeout(1900)
            r = audit(pg)
            r['glError'] = pg.evaluate("document.getElementById('gl').getContext('webgl').getError()")
            res['desktop']['档%d' % fm] = r
            print('  档%d %s 自检 %d/%d | glError %d'
                  % (fm, pg.inner_text('#bForm .v'), r['passed'], r['total'], r['glError']))
        # N 圆/棱
        pg.evaluate('__VEC_SETFORM__(3)'); pg.wait_for_timeout(1300)
        pg.keyboard.press('n'); pg.wait_for_timeout(1600)
        r = audit(pg)
        res['facet'] = dict(FACET=pg.evaluate('__VEC_FACET__()'), audit=r)
        print('  N 切圆 FACET=%d 自检 %d/%d'
              % (res['facet']['FACET'], r['passed'], r['total']))
        pg.keyboard.press('n'); pg.wait_for_timeout(900)
        # 五态字层
        pg.evaluate('__VEC_SETFORM__(0)'); pg.wait_for_timeout(1300)
        zs = []
        for st in (0, 1, 2, 3, 4):
            pg.evaluate('__VEC_SETSTAGE__(%d)' % st); pg.wait_for_timeout(750)
            zs.append(pg.evaluate("""(function(){var c=__VEC_ZICANVAS__,
              d=c.getContext('2d').getImageData(0,0,c.width,c.height).data,n=0;
              for(var i=3;i<d.length;i+=4)if(d[i]>8)n++;return n;})()"""))
        res['stages']['字层'] = zs
        print('  五态字层', zs)
        # 交互
        pg.evaluate('__VEC_SETSTAGE__(4)'); pg.wait_for_timeout(500)
        pg.click('#bTri'); pg.wait_for_timeout(700)
        res['stages']['三视'] = pg.evaluate('__VEC_TRI__()')
        pg.click('#bTri'); pg.wait_for_timeout(250)
        for v in ['right', 'back', 'up', 'down']:
            pg.evaluate("__VEC_SETVIEW__('%s')" % v); pg.wait_for_timeout(350)
        pg.evaluate("__VEC_SETVIEW__('front')"); pg.wait_for_timeout(350)
        pg.click('#b360'); pg.wait_for_timeout(250)
        res['stages']['自转'] = pg.evaluate('__VEC_STATE__.spin')
        pg.click('#b360'); pg.click('#bReset')
        for k in ['x', 'x', 't', 't', 'r', 'd', 'd', 'o', 'o', 'a', 'p']:
            pg.keyboard.press(k); pg.wait_for_timeout(160)
        pg.evaluate("(function(){var e=document.getElementById('auditX');if(e)e.click();})()")
        b.close()

        if not a.quick:
            print('=== 移动端 390×844 ===')
            b = launch(p, a.chromium)
            m = b.new_page(viewport={'width': 390, 'height': 844})
            m.on('pageerror', lambda e: res['errors'].append('mobile: ' + str(e)[:180]))
            m.goto(url); m.wait_for_timeout(7500)
            res['mobile']['面板收起'] = m.evaluate('__VEC_PANEL__.hidden')
            for fm in (0, 3):
                m.evaluate('__VEC_SETFORM__(%d)' % fm); m.wait_for_timeout(1400)
                r = audit(m)
                res['mobile']['档%d' % fm] = '%d/%d' % (r['passed'], r['total'])
            print('  档0/档3', res['mobile']['档0'], res['mobile']['档3'])
            b.close()
            b = launch(p, a.chromium)
            rm = b.new_page(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
            rm.goto(url); rm.wait_for_timeout(5200)
            res['reduced'] = rm.evaluate('__VEC_REDUCED__()')
            print('  reduced-motion', res['reduced'])
            b.close()

    print('\n错误数', len(res['errors']), res['errors'][:4])
    os.makedirs(os.path.join(REPO, 'build'), exist_ok=True)
    out = os.path.join(REPO, 'build', 'e2e_result.json')
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('结果 →', out)
    ok = (all(v['passed'] == v['total'] == 10 and v['glError'] == 0
              for k, v in res['desktop'].items() if k.startswith('档')) and
          res['facet']['audit']['passed'] == 10 and
          res['stages']['字层'] == [0, 0, 0, 0, 0] and
          len(res['errors']) == 0)
    print('总判定:', 'PASS' if ok else 'CHECK')
    return 0 if ok else 2


if __name__ == '__main__':
    sys.exit(main())

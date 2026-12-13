# -*- coding: utf-8 -*-
"""v19 综合验收：器型全谱统一后，三个派生页都要读到同一份 21 器数据源。"""
from playwright.sync_api import sync_playwright
import os, json, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.environ.get('V19_OUT', os.path.join(ROOT, 'screenshots'))
os.makedirs(OUT, exist_ok=True)
exe = os.environ.get('CHROMIUM_PATH', '/usr/local/bin/chromium')
if not os.path.exists(exe): exe = None
ARGS = ['--no-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle',
        '--use-angle=swiftshader', '--disable-gpu-sandbox']

PAGES = [
 ('原胚形制谱', os.path.join(ROOT, 'demos', '制器尚象·原胚形制谱.html')),
 ('通体线稿谱', os.path.join(ROOT, 'demos', '制器尚象·通体青花线稿谱.html')),
 ('AI多元纹饰谱', os.path.join(ROOT, 'demos', '制器尚象·AI多元纹饰谱.html')),
]
NEW_IDS = ['yuhuchun','guanyin','bangchui','fengwei','shangping','jiangjun',
           'congshi','qinggutonggu','guaner','baoyue','qingjue','yuanding']


def audit(pg):
    pg.evaluate('__EMB_AUDITFN__()'); pg.wait_for_timeout(420)
    A = pg.evaluate('__EMB_AUDIT__||[]')
    return '%d/%d' % (sum(1 for x in A if x[1]), len(A)), [x[0] for x in A if not x[1]]

res = {}
with sync_playwright() as pw:
    br = pw.chromium.launch(headless=True, executable_path=exe, args=ARGS) if exe \
        else pw.chromium.launch(headless=True, args=ARGS)
    for label, path in PAGES:
        pg = br.new_page(viewport={'width': 1440, 'height': 900})
        errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)[:200]))
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text[:160])
              if m.type in ('error', 'warning') else None)
        pg.goto('file://' + path, wait_until='load'); pg.wait_for_timeout(8500)
        d = dict(
            NF=pg.evaluate('__NF__'),
            forms=pg.evaluate('__EMB_FORMS__.length'),
            verts=pg.evaluate('__EMB_FORMS__.reduce((a,f)=>a+f.verts,0)'),
            cols=pg.evaluate('window.__EMB_GCOLS__'), rows=pg.evaluate('window.__EMB_GROWS__'),
            groups=pg.evaluate('Array.from(new Set(__EMB_FORMS__.map(f=>f.group)))'),
            atlas=pg.evaluate('__EMB_FORMS__.filter(f=>f.atlas).length'),
            facets=pg.evaluate('__EMB_FORMS__.filter(f=>f.n>0).length'),
            glError=pg.evaluate("document.getElementById('gl').getContext('webgl').getError()"),
            errs=errs[:4])
        print('\n=== %s ===' % label); print(json.dumps(d, ensure_ascii=False))
        sc, fails = audit(pg); print(' 自检', sc, '| FAIL', fails[:4])

        # 器型总表 F
        pg.keyboard.press('f'); pg.wait_for_timeout(350)
        fl = pg.eval_on_selector_all('#formList .fi', 'e=>e.length')
        if fl == 0:
            pg.evaluate('__EMB_FORMLIST__()'); pg.wait_for_timeout(300)
            fl = pg.eval_on_selector_all('#formList .fi', 'e=>e.length')
        print(' 总表条目', fl, '| 开?', pg.eval_on_selector('#formList', 'e=>e.classList.contains("on")'))
        pg.screenshot(path=os.path.join(OUT, '_v19_%s_总表.png' % label))
        # 总表按谱系分组渲染，DOM 末项 = 末组末项；另验索引 20（圆鼎）可达
        pg.eval_on_selector_all('#formList .fi', 'e=>e[e.length-1].click()'); pg.wait_for_timeout(500)
        last = pg.evaluate('__EMB_STATE__.form')
        pg.evaluate("document.querySelector('#formList .fi[data-i=\"20\"]').click()")
        pg.wait_for_timeout(400)
        ding = pg.evaluate('__EMB_FORMS__[__EMB_STATE__.form].name')
        print(' 总表末项 → 索引', last, '| 点索引 20 →', ding)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)

        # 数字键 0 → 玉壶春；← → 遍历
        pg.keyboard.press('0'); pg.wait_for_timeout(350)
        zero = pg.evaluate('__EMB_STATE__.form')
        pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(250)
        nxt = pg.evaluate('__EMB_STATE__.form')
        print(' 键 0 →', zero, pg.evaluate('__EMB_FORMS__[%d].name' % zero),
              '| → →', nxt, pg.evaluate('__EMB_FORMS__[%d].name' % nxt))

        # 全器同屏
        pg.keyboard.press('g'); pg.wait_for_timeout(1200)
        gl = pg.eval_on_selector_all('#gridLabels .gl', 'e=>e.length')
        pg.screenshot(path=os.path.join(OUT, '_v19_%s_全器同屏.png' % label))
        pg.keyboard.press('g'); pg.wait_for_timeout(300)
        print(' 全器同屏标签', gl)

        # 12 个新增器逐器切，验 glError 与 OBJ
        rows = []
        for i, fid in enumerate(NEW_IDS):
            idx = pg.evaluate('__EMB_FORMS__.findIndex(f=>f.id==="%s")' % fid)
            pg.evaluate('__EMB_SETFORM__(%d)' % idx); pg.wait_for_timeout(260)
            g = pg.evaluate("document.getElementById('gl').getContext('webgl').getError()")
            obj = len(pg.evaluate('__EMB_OBJ__(%d)' % idx))
            rows.append(dict(idx=idx, id=fid, name=pg.evaluate('__EMB_FORMS__[%d].name' % idx),
                             group=pg.evaluate('__EMB_FORMS__[%d].group' % idx),
                             hw=pg.evaluate('__EMB_FORMS__[%d].H_over_W' % idx),
                             parts=pg.evaluate('__EMB_FORMS__[%d].parts.length' % idx),
                             glError=g, objKB=round(obj / 1024)))
        print(' 新增 12 器:', ' | '.join('%s %.3f/%d%s' %
              (r['name'], r['hw'], r['parts'], '✗' if r['glError'] else '') for r in rows))
        print(' glError 非 0:', [r['name'] for r in rows if r['glError']],
              '| OBJ 全 >1KB:', all(r['objKB'] > 1 for r in rows))

        # 原胚谱额外：逐器截图 12 张
        if label == '原胚形制谱':
            for r in rows:
                pg.evaluate('__EMB_SETFORM__(%d)' % r['idx']); pg.wait_for_timeout(320)
                pg.screenshot(path=os.path.join(OUT, '_v19_器_%02d_%s.png' % (r['idx'], r['name'])))
            pg.evaluate('__EMB_SETFORM__(0)'); pg.wait_for_timeout(400)
            pg.screenshot(path=os.path.join(OUT, '_v19_原胚_主视.png'))
        if label == 'AI多元纹饰谱':
            for idx in [9, 17, 19, 20]:
                pg.evaluate('__EMB_SETFORM__(%d)' % idx); pg.wait_for_timeout(650)
                pg.screenshot(path=os.path.join(OUT, '_v19_AI_器%02d.png' % idx))
        print(' glError 复检', pg.evaluate("document.getElementById('gl').getContext('webgl').getError()"),
              '| errs', errs[:3])
        res[label] = dict(d, audit=sc, formListItems=fl, gridLabels=gl,
                          key0=zero, keyNext=nxt, lastForm=last, dingName=ding, newForms=rows)
        pg.close()

        # 移动端
        m = br.new_page(viewport={'width': 390, 'height': 844})
        me = []
        m.on('pageerror', lambda e: me.append(str(e)[:200]))
        m.goto('file://' + path, wait_until='load'); m.wait_for_timeout(6500)
        ov = m.evaluate("(function(){var b=document.getElementById('bar');return b.scrollHeight>b.clientHeight+2;})()")
        msc, mf = audit(m)
        m.keyboard.press('f'); m.wait_for_timeout(300)
        m.screenshot(path=os.path.join(OUT, '_v19_%s_移动端.png' % label))
        print(' 移动端 390×844 | 工具条溢出', ov, '| 自检', msc, '| err', me[:2])
        res[label]['mobile'] = dict(audit=msc, barOverflow=ov, errs=me[:2])
        m.close()

    # reduced-motion
    r = br.new_page(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
    r.goto('file://' + PAGES[0][1]); r.wait_for_timeout(3500)
    print('\n=== reduced-motion === 自转', r.evaluate('__EMB_STATE__.spin'))
    r.close(); br.close()

json.dump(res, open(os.path.join(OUT, '_v19_验收结果.json'), 'w'), ensure_ascii=False, indent=2)
print('\n结果已写', os.path.join(OUT, '_v19_验收结果.json'))

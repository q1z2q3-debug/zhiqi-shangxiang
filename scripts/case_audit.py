#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""单案例全自动审计：把一个「数字转译」案例页的自检、读数、出图、导出一次跑完。

    python3 scripts/case_audit.py cases/bodhi            # 审计并就地刷新产物
    python3 scripts/case_audit.py cases/bodhi --shots off
    python3 scripts/case_audit.py cases/bodhi --page 01_单纯壶版.html

做四件事，全部落在案例目录里，产物名与既有约定一致：
    02_模型.obj    按页面的 S 键导出（跟随当前显示态，故默认可能是 5 parts）
    03/04/05_*.png 按 1/2/3 切正视、侧视、俯视
    06_连接点.png  按 0 回自由、再按 H 标出连接点
    07_比例表.png  再按 H 收起、按 Q 出比例表
    08_自检.txt    自检面板全文
    10_自审.txt    元认知自审面板全文（J，逐项重渲回读，故轮询等它跑完）
    09_审计.json   机器可读摘要：md5、自检 n/n、顶点/面、外链、零差错

闸门 scripts/gate.py 会读 09_审计.json 与 02_模型.obj，与 cases/registry.json 的
声明逐个比对——所以「页面自己说 65/65」不算数，得审计器跑出来才算。

依赖：playwright + 一个 chromium。仓库自带的 chrome-headless-shell 常缺失，
故默认走 /usr/local/bin/chromium；可用 --chromium 指定别处。
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SWIFT = ['--use-gl=angle', '--use-angle=swiftshader',
         '--enable-unsafe-swiftshader', '--no-sandbox']
# 按键序列 → 文件名。连按两个键的，前一个先复位上一屏的叠层，避免两张图串味
SHOTS = [(['1'], '03_正视.png'), (['2'], '04_侧视.png'), (['3'], '05_俯视.png'),
         (['0', 'h'], '06_连接点.png'), (['h', 'q'], '07_比例表.png')]


def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def pick_page(casedir, page):
    if page:
        return os.path.join(casedir, page)
    cand = sorted(glob.glob(os.path.join(casedir, '01_*.html')))
    if not cand:
        sys.exit('案例目录里找不到 01_*.html：%s' % casedir)
    return cand[0]


def external_count(html):
    sys.path.insert(0, ROOT)
    from core.page import external_refs
    return len(external_refs(html))


def parse_obj(path):
    """读导出头：'# 5 parts | 3588 verts | 3544 quad-faces'。"""
    v = f = parts = None
    with open(path, encoding='utf-8', errors='ignore') as fh:
        for i, line in enumerate(fh):
            if i > 8:
                break
            m = re.search(r'(\d+)\s+parts', line)
            if m:
                parts = int(m.group(1))
            m = re.search(r'(\d+)\s+verts', line)
            if m:
                v = int(m.group(1))
            m = re.search(r'(\d+)\s+(?:quad-)?faces', line)
            if m:
                f = int(m.group(1))
            if line.startswith('v '):
                break
    return parts, v, f


def audit(casedir, page, chromium, do_shots, zoom=0):
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chromium, args=SWIFT)
        ctx = b.new_context(viewport={'width': 1400, 'height': 1000},
                            accept_downloads=True)
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.on('console', lambda m: errs.append(m.text[:200])
              if m.type == 'error' else None)
        pg.goto('file://' + page)
        pg.wait_for_timeout(2800)

        # 一 · 自检：页面自己跑一遍，全文抄下来
        # 两代页面的输出方式不同：旧页把清单铺进面板；新页（v7.x 水洗）只弹一条 toast，
        # 逐条结果挂在 window.__AUDIT__ 上。两条都取，取到什么算什么。
        pg.keyboard.press('a')
        pg.wait_for_timeout(1400)
        ja = pg.evaluate('()=>window.__AUDIT__||null')
        if ja and ja.get('lines'):
            import html as _html
            lines = [_html.unescape(re.sub(r'<[^>]+>', '', x)).strip()
                     for x in ja['lines']]
            checks = [l for l in lines if l.startswith('✓')]
            fails = [l for l in lines if l.startswith('✗')]
            ok, total = len(checks), len(lines)
            panel = ('自检 %d/%d 通过（window.__AUDIT__）\n' % (ok, total)
                     + '\n'.join(lines) + '\n')
        else:
            text = pg.evaluate('()=>document.body.innerText')
            i = text.find('自检')
            panel = text[i:] if i >= 0 else text
            m = re.search(r'自检[^\n]*?(\d+)\s*/\s*(\d+)', panel)
            ok, total = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
            checks = [l for l in panel.split('\n') if l.strip().startswith('✓')]
            fails = [l for l in panel.split('\n') if l.strip().startswith('✗')]
        open(os.path.join(casedir, '08_自检.txt'), 'w', encoding='utf-8').write(panel)

        # 一·b 自审：J 是逐项重渲回读，慢，轮询到条数稳定
        j_ok = j_total = 0
        try:
            pg.keyboard.press('a')      # 先收起自检面板，免得两组 ✓ 混读
            pg.wait_for_timeout(400)
            pg.keyboard.press('j')
            lines = []
            for _ in range(16):
                pg.wait_for_timeout(800)
                jt = pg.evaluate('()=>document.body.innerText')
                panel_j = pg.evaluate(
                    "()=>{var e=document.getElementById('metalog');"
                    "return e&&e.style.display!=='none'?e.innerText:null;}")
                src = panel_j or jt
                lines = [l for l in src.split('\n') if l.strip().startswith(('✓', '✗'))]
                if 8 <= len(lines) <= 40:
                    jt = src
                    break
            k = jt.find('元認知日誌')
            if k < 0:
                k = jt.find('元认知日志')
            if k < 0:
                k = max(0, jt.rfind('J 自审'))
            open(os.path.join(casedir, '10_自审.txt'), 'w',
                 encoding='utf-8').write(jt[k:])
            j_ok = len([l for l in lines if l.strip().startswith('✓')])
            j_total = len(lines)
            pg.keyboard.press('j')      # 收起，别让面板压住后面的出图
            pg.wait_for_timeout(400)
        except Exception as e:
            selfcheck_note = str(e)[:80]

        # 二 · 导出 OBJ
        obj = os.path.join(casedir, '02_模型.obj')
        exp = {'ok': False}
        try:
            with pg.expect_download(timeout=20000) as dl:
                pg.keyboard.press('s')
            tmp = obj + '.part'
            dl.value.save_as(tmp)
            parts, v, f = parse_obj(tmp)
            if not v:
                raise ValueError('导出件头部没有顶点读数')
            os.replace(tmp, obj)
            exp = {'ok': True, 'bytes': os.path.getsize(obj),
                   'parts': parts, 'verts': v, 'faces': f}
        except Exception as e:      # 导出失败不覆盖既有 OBJ，只记录
            exp = {'ok': False, 'error': str(e)[:120]}

        # 三 · 出图
        shots = {}
        if do_shots:
            # 有的页面没有 H（连接点）或 Q（比例表），硬按键只会拍到同一张图；按页能力裁表
            _html = open(page, encoding='utf-8', errors='ignore').read()
            _seq = [x for x in SHOTS
                    if not (x[1].startswith('06') and "k==='h'" not in _html)
                    and not (x[1].startswith('07') and "k==='q'" not in _html)]
            # 先把叠层收干净：自检/自审/比例表/说明都可能压屏，自转会让每张图的角度都不一样
            pg.evaluate("()=>['metalog','qtab','info'].forEach(function(i){"
                        "var e=document.getElementById(i);if(e)e.style.display='none';})")
            pg.keyboard.press('r')          # 复位：清自转、回自由视角、退到 D0
            pg.wait_for_timeout(500)
            for keys, name in _seq:
                for k in keys:
                    pg.keyboard.press(k)
                    pg.wait_for_timeout(350)
                if zoom:                     # 默认 D0 是按上一个案例调的，器大就得退
                    pg.mouse.move(700, 500)
                    pg.mouse.wheel(0, zoom)
                    pg.wait_for_timeout(500)
                pg.wait_for_timeout(700)
                pg.screenshot(path=os.path.join(casedir, name))
                shots[name] = True
                if zoom:                     # 退距会累积，下一张前滚回去
                    pg.mouse.wheel(0, -zoom)
                    pg.wait_for_timeout(300)

        size = pg.evaluate('()=>[window.innerWidth,window.innerHeight]')
        btns = pg.evaluate("()=>document.querySelectorAll('button').length")
        b.close()

    html = picked = page
    out.update({
        'case': os.path.relpath(casedir, ROOT),
        'page': os.path.basename(html),
        'page_md5': md5(html),
        'page_bytes': os.path.getsize(html),
        'selfcheck': '%d/%d' % (ok, total),
        'selfcheck_j': '%d/%d' % (j_ok, j_total),
        'checks': len(checks),
        'fails': len(fails),
        'fail_lines': fails[:5],
        'export': exp,
        'shots': sorted(shots),
        'buttons': btns,
        'viewport': size,
        'external_refs': external_count(open(html, encoding='utf-8',
                                             errors='ignore').read()),
        'pageerrors': errs[:5],
    })
    out['clean'] = (ok == total and total > 0 and not fails and not errs
                    and out['external_refs'] == 0 and exp.get('ok'))
    with open(os.path.join(casedir, '09_审计.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('casedir', help='案例目录，如 cases/bodhi')
    ap.add_argument('--page', default=None, help='页面文件名，默认取 01_*.html')
    ap.add_argument('--chromium', default='/usr/local/bin/chromium')
    ap.add_argument('--shots', default='on', choices=['on', 'off'])
    ap.add_argument('--zoom', type=int, default=0,
                    help='出图前用滚轮退距的像素量（器大 D0 偏近时给 400~900）')
    a = ap.parse_args()
    casedir = a.casedir if os.path.isabs(a.casedir) else os.path.join(ROOT, a.casedir)
    page = pick_page(casedir, a.page)
    if not os.path.exists(a.chromium):
        sys.exit('找不到 chromium：%s（用 --chromium 指定）' % a.chromium)
    r = audit(casedir, page, a.chromium, a.shots == 'on', a.zoom)
    print('审计 %s' % r['page'])
    print('  自检 %s（%d 条 ✓ / %d 条 ✗）· 自审 %s'
          % (r['selfcheck'], r['checks'], r['fails'], r['selfcheck_j']))
    e = r['export']
    print('  OBJ %s' % ('%d 字节 · %s 部件 · %s v / %s f'
                        % (e.get('bytes'), e.get('parts'), e.get('verts'),
                           e.get('faces')) if e.get('ok') else '导出失败：' + str(e.get('error'))))
    print('  外链 %d · 标签按钮 %d · 页错 %d'
          % (r['external_refs'], r['buttons'], len(r['pageerrors'])))
    print('  %s  →  %s/09_审计.json' % ('干净' if r['clean'] else '有红项', a.casedir))
    return 0 if r['clean'] else 1


if __name__ == '__main__':
    sys.exit(main())
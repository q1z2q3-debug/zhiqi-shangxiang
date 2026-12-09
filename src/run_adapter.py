# -*- coding: utf-8 -*-
r"""
器形适配器 · 一键脚本
=====================
    python3 run_adapter.py                         # 用 参考图.jpg
    python3 run_adapter.py --ref 新照片.jpg        # 换图即适配
    python3 run_adapter.py --ref X.jpg --audit    # 再跑浏览器三档自检

链路：
  [1] adapt.py       自动分割/判型/展开/矢量/网格/三视线描稿
  [2] build_html.py  把 v12 引擎参数化为实测值 → 成品 HTML
  [3] --audit        无头浏览器 × 桌面/移动端 × 三档 10 项自检
"""
import os, sys, subprocess, argparse, time, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, 'build', 'baseline')
PY = sys.executable


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ref', default=os.path.join(REPO, 'assets', 'references', 'baseline_参考图.jpg'))
    ap.add_argument('--audit', action='store_true')
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args()

    if not os.path.exists(a.ref):
        print('✗ 找不到参考图:', a.ref); return 1
    # 参考图统一放到工程目录，adapt.py 默认读它
    if os.path.abspath(a.ref) != os.path.abspath(os.path.join(REPO, 'assets', 'references', 'baseline_参考图.jpg')):
        shutil.copyfile(a.ref, os.path.join(REPO, 'assets', 'references', 'baseline_参考图.jpg'))

    print('=' * 64)
    print('器形适配器 · 一键工作流')
    print('参考图:', a.ref)
    print('=' * 64)
    t0 = time.time()

    for title, script in [('[1/2] 自动测量与资产生成', 'adapt.py'),
                          ('[2/2] 参数化引擎并生成成品', 'build_html.py')]:
        print('\n▶', title, '→', script)
        r = subprocess.run([PY, script, '--out', a.out], cwd=HERE,
                           capture_output=True, text=True)
        for line in (r.stdout or '').strip().splitlines()[-14:]:
            print('   ', line)
        if r.returncode:
            print('✗ 失败', r.returncode); print((r.stderr or '')[-1500:]); return r.returncode
        print('   ✓ 完成')

    html = os.path.join(REPO, 'build', 'baseline', '梅瓶_适配器3D.html')
    print('\n成品:', html, '%.2f MB' % (os.path.getsize(html) / 1024 / 1024))

    if a.audit:
        print('\n▶ [3/3] 无头浏览器三档自检')
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print('   ! 未装 playwright，跳过（成品已生成）'); return 0
        exe = os.environ.get('CHROMIUM', '/usr/local/bin/chromium')
        args = ['--no-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle',
                '--use-angle=swiftshader', '--disable-gpu-sandbox']
        errs = []
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True, executable_path=exe, args=args)
            for w, h, tag in [(1440, 900, '桌面'), (390, 844, '移动端')]:
                pg = b.new_page(viewport={'width': w, 'height': h})
                pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                pg.on('console', lambda m: errs.append(m.type + ':' + m.text[:120])
                      if m.type in ('error', 'warning') else None)
                pg.goto('file://' + html); pg.wait_for_timeout(7000)
                for fm in (0, 1, 2):
                    pg.evaluate('__VEC_SETFORM__(%d)' % fm); pg.wait_for_timeout(1600)
                    pg.evaluate("document.getElementById('bAudit').click()")
                    pg.wait_for_timeout(800)
                    R = pg.evaluate('window.__VEC_AUDIT__||[]')
                    ge = pg.evaluate("document.getElementById('gl').getContext('webgl').getError()")
                    print('   %s 档%d 自检 %d/%d | glError %d' %
                          (tag, fm, sum(1 for x in R if x[1]), len(R), ge))
                    pg.evaluate("document.getElementById('auditX').click()")
                pg.close()
            b.close()
        print('   页面报错:', errs[:3] if errs else '0')
    else:
        print('\n（未加 --audit；页面内按 A 可随时自检）')

    print('\n✅ 完成 · 用时 %.1fs' % (time.time() - t0))
    print('   打开:', html)
    print('   V 五态 / C 协同 / X 三档 / T 三视 / A 自检 / D 昼夜 / O 描边 / R 复位')
    return 0


if __name__ == '__main__':
    sys.exit(main())

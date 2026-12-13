# -*- coding: utf-8 -*-
r"""
玉壶春纯器 3D · 一键工作流
===========================
用法（在工程目录内双击/执行即可）：

    python3 run_workflow.py            # 全链路（含第 0 步环面矢量化），生成成品 HTML
    python3 run_workflow.py --audit    # 生成后再用无头浏览器跑三档自检
    python3 run_workflow.py --vis      # 再加第 6–8 步：回渲闭环 + 视觉效果谱采样/注入

链路（4 步代码可重跑 + 1 步验收）：
    [1] 重建_v10资产.py   → 观感版网格 / OBJ / 素描稿 / 上色稿
    [2] 形纹突破.py       → 准形版网格 / OBJ / 原图展开母本 / 矢量稿
    [3] v12_页面生成.py   → 由 v11 生成器派生 v12 生成器（三档并存逻辑）
    [4] 页面生成_v12.py   → 矢量诗器_玉壶春·纯器三视3D.html（单文件零外链）
    [5] --audit           → 三档各 10 项自检 + glError + 零报错

只读源资产（不重跑，随包提供）：
    参考图.jpg / 母本_磁吸.jpg / 三视设计线稿.jpg / 矢量诗器_内容.json
    前两者分别来自用户实拍与 AI 生图后人工选定，属「设计输入」而非代码产物。
"""
import os, sys, subprocess, time, json

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
PY = sys.executable
AUDIT = '--audit' in sys.argv
VIS = '--vis' in sys.argv

STEPS = [
    ('[1/4] 观感版资产重建', '重建_v10资产.py',
     ['玉壶春_网格_v10.json', '玉壶春瓶_v10.obj', '素描_v10.svg', '上色_v10.svg']),
    ('[2/4] 准形版形纹突破', '形纹突破.py',
     ['玉壶春_网格.json', '玉壶春瓶_模型.obj', '母本_原图展开.jpg',
      '素描_缠枝菊.svg', '上色_缠枝菊.svg']),
    ('[3/4] 派生 v12 生成器', 'v12_页面生成.py', ['页面生成_v12.py']),
    ('[4/4] 生成成品 HTML', '页面生成_v12.py',
     [os.path.join(HERE, '矢量诗器_玉壶春·纯器三视3D.html')]),
]

VIS_STEPS = [
    ('[6/8] 回渲闭环比对', '回渲比对.py',
     ['回渲_量化.json', '回渲_轮廓叠加.png', '回渲_准形版_正面.png']),
    ('[7/8] 视觉效果谱采样', '视觉效果谱_采样.py',
     ['视觉效果_样本/谱.json', '视觉效果_样本/S00.jpg', '视觉效果_样本/S11.jpg']),
    ('[8/8] 视觉效果谱注入', '视觉效果谱_注入.py',
     ['矢量诗器_玉壶春·视觉效果谱.html']),
]

SRC_ASSETS = ['参考图.jpg', '母本_磁吸.jpg', '母本_原图展开.jpg', '三视设计线稿.jpg', '矢量诗器_内容.json']


def size(p):
    return '%.1f KB' % (os.path.getsize(p) / 1024) if os.path.exists(p) else '—'


def main():
    os.chdir(HERE)
    print('=' * 64)
    print('玉壶春纯器 3D · 一键工作流')
    print('工程目录:', HERE)
    print('=' * 64)

    missing = [x for x in SRC_ASSETS if not os.path.exists(x)]
    if missing:
        print('✗ 缺少只读源资产:', ', '.join(missing))
        print('  请把它们放在本脚本同目录后重跑。')
        return 1
    print('只读源资产齐备:', ', '.join('%s(%s)' % (x, size(x)) for x in SRC_ASSETS))
    print()

    t0 = time.time()
    # [0] 环面矢量化：生成 4 份 SVG + 接缝验收 json（页面生成器依赖它）
    print('▶ [0/8] 环面矢量化 · 素描态接缝 → 环面矢量化.py')
    _t = time.time()
    _r = subprocess.run([PY, '环面矢量化.py'], cwd=HERE, capture_output=True, text=True)
    for line in (_r.stdout or '').strip().splitlines()[-4:]:
        print('   ', line)
    if _r.returncode != 0:
        print('✗ 环面矢量化失败:', (_r.stderr or '')[-900:])
        return _r.returncode
    if not os.path.exists('接缝_矢量验收.json'):
        print('✗ 接缝验收 json 未生成')
        return 1
    print('   ✓ %.1fs\n' % (time.time() - _t))

    for title, script, products in STEPS:
        print('▶', title, '→', script)
        t = time.time()
        r = subprocess.run([PY, script], cwd=HERE, capture_output=True, text=True)
        tail = (r.stdout or '').strip().splitlines()[-4:]
        for line in tail:
            print('   ', line)
        if r.returncode != 0:
            print('✗ 失败，退出码', r.returncode)
            print((r.stderr or '')[-1200:])
            return r.returncode
        bad = [p for p in products if not os.path.exists(p)]
        if bad:
            print('✗ 产物缺失:', bad)
            return 1
        print('   ✓ %.1fs | 产物: %s' %
              (time.time() - t, ', '.join('%s(%s)' % (os.path.basename(p), size(p)) for p in products)))
        print()

    html = os.path.join(HERE, '矢量诗器_玉壶春·纯器三视3D.html')
    txt = open(html, encoding='utf-8').read()
    print('成品页:', os.path.basename(html), size(html),
          '| 真外链', txt.count('http://') + txt.count('https://'),
          '| 源码诗字', sum(txt.count(w) for w in ['孩儿立志', '茶对酒', '赋对诗', '半池红']))

    if VIS:
        print('\n▶ 视觉效果谱（第 6–8 步）')
        for title, script, products in VIS_STEPS:
            print('  ▶', title, '→', script)
            t = time.time()
            r = subprocess.run([PY, script], cwd=HERE, capture_output=True, text=True)
            for line in (r.stdout or '').strip().splitlines()[-3:]:
                print('     ', line)
            if r.returncode != 0:
                print('  ✗ 失败，退出码', r.returncode)
                print((r.stderr or '')[-1000:])
                return r.returncode
            bad = [q for q in products if not os.path.exists(os.path.join(HERE, q))]
            if bad:
                print('  ✗ 产物缺失:', bad)
                return 1
            print('     ✓ %.1fs' % (time.time() - t))
        print('\n  谱页:', size(os.path.join(HERE, '矢量诗器_玉壶春·视觉效果谱.html')),
              '| 内嵌 12 个视觉样本 + 谱自检 7 项')

    if AUDIT:
        print('\n▶ [5/5] 无头浏览器三档自检')
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print('   ! 未装 playwright，跳过浏览器验收（成品页已生成）')
            return 0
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
                pg.goto('file://' + html)
                pg.wait_for_timeout(7000)
                for fm in (0, 1, 2):
                    pg.evaluate('__VEC_SETFORM__(%d)' % fm)
                    pg.wait_for_timeout(1500)
                    pg.evaluate("document.getElementById('bAudit').click()")
                    pg.wait_for_timeout(650)
                    R = pg.evaluate('window.__VEC_AUDIT__||[]')
                    ge = pg.evaluate("document.getElementById('gl').getContext('webgl').getError()")
                    print('   %s 档%d 自检 %d/%d | glError %d' %
                          (tag, fm, sum(1 for x in R if x[1]), len(R), ge))
                    pg.evaluate("document.getElementById('auditX').click()")
                pg.close()
            b.close()
        print('   页面报错:', errs[:3] if errs else '0')
    else:
        print('\n（未加 --audit，跳过浏览器验收；页面内也可按 A 直接自检）')

    print('\n✅ 工作流完成 · 用时 %.1fs' % (time.time() - t0))
    final = os.path.join(HERE, '矢量诗器_玉壶春·视觉效果谱.html') if VIS else html
    print('   打开:', final)
    print('   页面内: V 五态 / C 协同演出 / X 三档 / T 三视 / E 视觉效果谱 / A 自检 / D 昼夜 / O 描边')
    return 0


if __name__ == '__main__':
    sys.exit(main())

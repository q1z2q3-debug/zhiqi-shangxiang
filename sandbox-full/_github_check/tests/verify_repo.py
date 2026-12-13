# -*- coding: utf-8 -*-
r"""
静态校验整个仓库，不依赖浏览器。CI 与 `make verify` 都跑它。

    python3 tests/verify_repo.py

检查：脚本语法 / JSON 可解析 / 成品 HTML 零外链与关键逻辑 /
实测数字一致性 / 网格顶点数 / 文档齐全 / MANIFEST 与文件树一致。
"""
import os, sys, json, re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OK, FAIL = [], []


def chk(cond, name, detail=''):
    (OK if cond else FAIL).append((name, detail))
    print(('  ✓ ' if cond else '  ✗ ') + name + ((' | ' + str(detail)) if detail else ''))


def rp(*p): return os.path.join(REPO, *p)


def rd(*p): return open(rp(*p), encoding='utf-8').read()


def main():
    print('=' * 68)
    print('静态校验 · 制器尚象 zhiqi-shangxiang')
    print('=' * 68)

    # 1) 文档与关键文件
    print('\n[1] 文件齐全')
    need = ['README.md', 'DISCUSSION.md', 'CHANGELOG.md', 'MANIFEST.json',
            'requirements.txt', 'Makefile', '.gitignore',
            '.github/workflows/verify.yml',
            'docs/00-v12基线实测报告.md', 'docs/01-复杂器形压力测试评估.md',
            'docs/02-V13突破升级报告.md', 'docs/03-验收记录.md',
            'docs/04-边界与后续路线.md',
            'src/adapt.py', 'src/adapt_v13.py', 'src/build_v13.py',
            'src/build_html.py', 'src/run_adapter.py', 'src/facet_proto.py',
            'src/board.py', 'src/make_board_v13.py',
            'engine/页面生成_v11.py', 'engine/v12_页面生成.py',
            'engine/矢量诗器_内容.json',
            'examples/八方梅瓶_突破版3D.html', 'examples/六方瓶_突破版3D.html',
            'examples/workspace/八方/适配实测.json',
            'examples/workspace/八方/适配器_网格_v13f.json',
            'figures/复杂器形_压力测试对照板.png',
            'figures/V13_突破升级_对照板.png',
            'tests/verify_repo.py', 'tests/e2e_browser.py']
    miss = [f for f in need if not os.path.exists(rp(f))]
    chk(not miss, '关键文件 %d 项' % len(need), '缺失: %s' % miss if miss else '齐全')

    # 2) 脚本语法
    print('\n[2] Python 语法')
    for f in sorted(os.listdir(rp('src'))):
        if f.endswith('.py'):
            try:
                compile(rd('src', f), f, 'exec'); chk(True, 'src/' + f)
            except SyntaxError as e:
                chk(False, 'src/' + f, str(e))
    for f in ['verify_repo.py', 'e2e_browser.py']:
        try:
            compile(rd('tests', f), f, 'exec'); chk(True, 'tests/' + f)
        except SyntaxError as e:
            chk(False, 'tests/' + f, str(e))

    # 3) JSON
    print('\n[3] JSON 可解析')
    js = []
    for dp, dns, fns in os.walk(REPO):
        dns[:] = [d for d in dns if d not in ('__pycache__', '.git', 'build')]
        for f in fns:
            if f.endswith('.json'): js.append(os.path.relpath(os.path.join(dp, f), REPO))
    bad = []
    for f in js:
        try: json.loads(rd(f))
        except Exception as e: bad.append((f, str(e)[:80]))
    chk(not bad, '%d 个 JSON' % len(js), '损坏: %s' % bad if bad else '全部可解析')

    # 4) 成品 HTML
    print('\n[4] 成品页')
    for f in ['examples/八方梅瓶_突破版3D.html', 'examples/六方瓶_突破版3D.html']:
        s = rd(f)
        ext = s.count('http://') + s.count('https://')
        pat = re.findall(r'(?:src|href)\s*=\s*["\']https?://|url\(\s*["\']?https?://', s)
        chk(ext == 0 and not pat, f + ' 零外链',
            'http 字面 %d / 外链模式 %d' % (ext, len(pat)))
        ph = [x for x in ['__FACETN__', '__FACETCONF__', '__FACETSRC__',
                          '__MESHES__', '__SRC__', '__TITLE__', '__BOOKS__'] if x in s]
        chk(not ph, f + ' 无占位残留', ph)
        keys = ['BF.v13f=mkBF', 'function toggleFacet', 'FORM=(FORM+1)%4',
                'var FACET_N=', '端点无缝 · REPEAT', '正面区无竖带切痕',
                '④ 棱角·正']
        lack = [k for k in keys if k not in s]
        chk(not lack, f + ' 四档与棱角逻辑', '缺: %s' % lack if lack else '齐全')
        chk(len(s) > 10 * 1024 * 1024, f + ' 体积',
            '%.2f MB' % (os.path.getsize(rp(f)) / 1024 / 1024))

    # 4b) 落地页（平面↔立体）
    print('\n[4b] 落地页 index.html')
    hp = rd('index.html')
    chk(hp.count('data:image/') >= 6, '落地页内嵌资产 ≥6 张', hp.count('data:image/'))
    chk('var RT=[' in hp and len(hp.split('var RT=[')[1].split(']')[0].split(',')) == 48,
        '落地页实测轮廓 48 点')
    chk(all(k in hp for k in ['wrapRange', 'function geom(', 'function ortho(',
                              'srcPhoto', 'srcAI', 'data-entry', 'bAudit']),
        '卷绕 / 正交摊平 / 双来源 / 三入口 / 自检 逻辑齐全')
    import re as _re
    res = _re.findall(r'(?:script|img|link)[^>]*?(?:src|href)\s*=\s*["\']https?://', hp)
    chk(not res and '__PHOTO__' not in hp, '落地页零外部资源依赖、无占位', len(res))

    # 5) 实测数字一致性
    print('\n[5] 实测数字一致性')
    d8 = json.loads(rd('data', 'v13', '八方.json'))
    d6 = json.loads(rd('data', 'v13', '六方.json'))
    dg = json.loads(rd('data', 'v13', '葫芦.json'))
    chk(d8['diag']['sample_pts'] == 48, '八方 48 采样', d8['diag']['sample_pts'])
    chk(d8['facet']['n'] == 8 and d8['facet']['source'] == 'manual(--n)',
        '八方 正8棱 / 来源人工', (d8['facet']['n'], d8['facet']['source']))
    chk(d6['facet']['n'] == 6, '六方 正6棱', d6['facet']['n'])
    chk(dg['diag']['multi_peak'] and '多鼓器' in dg['diag']['kind_cn'],
        '葫芦 判多鼓器', (dg['diag']['multi_peak'], dg['diag']['kind_cn']))
    q = json.loads(rd('data', 'pressure', '棱角量化.json'))
    chk(abs(q['n8']['radius_overestimate'] - 7.61) < 0.01 and
        abs(q['n6']['radius_overestimate'] - 13.40) < 0.01,
        '误差量化 7.61% / 13.40%',
        (q['n8']['radius_overestimate'], q['n6']['radius_overestimate']))
    for f, want in [('data/meshes/八方_棱角.obj', 13536),
                    ('data/meshes/六方_棱角.obj', 13536),
                    ('data/meshes/棱角网格_n8.obj', 7200),
                    ('data/meshes/棱角网格_n6.obj', 7200)]:
        n = rd(f).count('\nv ')
        chk(n == want, f + ' 顶点', '%d / 期望 %d' % (n, want))
    for f, want in [('data/meshes/八方_棱角网格.json', 8),
                    ('data/meshes/六方_棱角网格.json', 6)]:
        g = json.loads(rd(f))['meiping']
        chk(g.get('n') == want and len(g['pos']) // 3 == 13536,
            f + ' 棱数与顶点', (g.get('n'), len(g['pos']) // 3))
    pfiles = sorted(os.listdir(rp('data', 'pressure')))
    for i in range(1, 7):
        chk(any(x.startswith('P%d_' % i) and x.endswith('.json') for x in pfiles),
            '压力测试 P%d 实测 JSON' % i)

    # 6) MANIFEST
    print('\n[6] MANIFEST')
    man = json.loads(rd('MANIFEST.json'))
    actual = []
    for dp, dns, fns in os.walk(REPO):
        dns[:] = [d for d in dns if d not in ('__pycache__', '.git', 'build')]
        for f in fns:
            if f.endswith('.pyc'): continue
            actual.append(os.path.relpath(os.path.join(dp, f), REPO))
    listed = set(x['path'] for x in man['items'])
    chk(len(listed - set(actual)) == 0 and len(set(actual) - listed) == 0,
        'MANIFEST 与文件树一致',
        '清单 %d / 实际 %d' % (len(listed), len(actual)))

    print('\n' + '=' * 68)
    print('PASS %d · FAIL %d' % (len(OK), len(FAIL)))
    if FAIL:
        for n, d in FAIL: print('  ✗', n, d)
        return 1
    print('全部通过 ✓')
    return 0


if __name__ == '__main__':
    sys.exit(main())

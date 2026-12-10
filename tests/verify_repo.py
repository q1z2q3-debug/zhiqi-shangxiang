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

    # 6) 三轨：案例轨与工序轨
    print('\n[6] 三轨文件与零外链')
    track_need = [
        'cases/yuhuchun/青花瓷瓶3D复原.html', 'cases/yuhuchun/assets/_inline.js',
        'cases/yuhuchun/vendor/three.min.js', 'cases/yuhuchun/tools/ci_check.py',
        'cases/yuhuchun/docs/修订与再评估.md', 'cases/yuhuchun/NOTICE.md',
        'cases/craft/ceramic-3d-statue.html', 'cases/craft/blue-and-white-3d.html',
        'cases/craft/underglaze-red-3d.html', 'cases/craft/celadon-3d.html',
        'cases/craft/octagonal-3d.html', 'cases/craft/craft-blue-unfired-3d.html',
        'cases/craft/craft-blue-fired-3d.html', 'cases/craft/CRAFT.md',
        'cases/craft/pattern/seam_report_v3.json', 'cases/craft/pattern/craft_report.json',
        'docs/05-三轨合一.md',
        'docs/06-平面与立体.md', 'src/input_diag.py',
        'figures/平面立体_三类映射.svg', 'figures/平面立体_三类映射.png',
    ]
    missing = [f for f in track_need if not os.path.exists(rp(f))]
    chk(not missing, '案例轨 / 工序轨关键文件 %d 项' % len(track_need),
        '缺失: %s' % missing if missing else '齐全')

    # 单文件页面：外链属性必须为零（base64 / data: 不算外链）
    pages = [f for f in track_need if f.endswith('.html')]
    pages += ['examples/八方梅瓶_突破版3D.html', 'examples/六方瓶_突破版3D.html']
    bad = {}
    for f in pages:
        s = rd(f)
        ext = re.findall(r'(?:src|href)="(?!data:|#)([^"]+)"', s)
        ext = [u for u in ext if u.startswith(('http://', 'https://', '//'))]
        if ext: bad[f] = ext[:3]
    chk(not bad, '单文件零外链（%d 页）' % len(pages), bad if bad else '全部零外链')

    # 工序轨：实测叶纹与接缝，接缝差须低于普通相邻列
    seam = json.loads(rd('cases/craft/pattern/seam_report_v3.json'))
    m = seam['measured']
    chk(m['detected'] == 18 and abs(m['aspect'] - 3.09) < 0.01,
        '工序轨叶纹实测 18 枚 / 长宽比 3.09', (m['detected'], m['aspect']))
    chk(abs(m['upper_median_angle'] + 39.0) < 0.1, '工序轨上排倾角 −39°', m['upper_median_angle'])
    chk(seam['leaves_per_360'] == 24, '工序轨 24 枚平移二方连续', seam['leaves_per_360'])
    sm, adj = seam['seam_mean_abs_diff'], seam['normal_adjacent_col_mean_abs_diff']
    chk(sm < adj, '工序轨接缝差低于普通相邻列', '%s < %s' % (sm, adj))

    # 案例轨：四项外部复核与文档数字一致
    ext4 = json.loads(rd('cases/yuhuchun/assets/外部复核.json'))
    want4 = [('正面纹理SSIM', 0.1827), ('结构SSIM', 0.2237),
             ('边界IoU', 0.3861), ('青花覆盖率偏差', 0.342)]
    chk(all(abs(float(ext4[k]) - v) < 5e-4 for k, v in want4),
        '案例轨外部复核四项一致', [ext4[k] for k, _ in want4])

    # 7) MANIFEST
    print('\n[7] MANIFEST')
    man = json.loads(rd('MANIFEST.json'))
    import subprocess
    try:
        actual = [x for x in subprocess.run(['git', 'ls-files', '-z'], cwd=REPO,
                  capture_output=True, check=True).stdout.decode().split('\0') if x]
        actual = [a for a in actual if a != 'MANIFEST.json']
    except Exception:
        actual = []
        for dp, dns, fns in os.walk(REPO):
            dns[:] = [d for d in dns if d not in ('__pycache__', '.git', 'build')]
            for f in fns:
                if f.endswith('.pyc') or f == 'MANIFEST.json': continue
                actual.append(os.path.relpath(os.path.join(dp, f), REPO))
    listed = set(x['path'] for x in man['items'])
    chk(len(listed - set(actual)) == 0 and len(set(actual) - listed) == 0,
        'MANIFEST 与文件树一致',
        '清单 %d / 实际 %d' % (len(listed), len(actual)))

    # 8) 内核整合
    print('\n[8] core 内核整合')
    sys.path.insert(0, REPO)
    try:
        from core import profile as CP, tex as CT, svgpath as CS, page as CG, paths as CPa
        chk(True, 'core 五模块可导入', CP.__name__)
    except Exception as e:                                    # pragma: no cover
        chk(False, 'core 五模块可导入', repr(e))
        CP = CT = CS = CG = CPa = None
    if CP:
        mp = CP.get('梅瓶', H=1000.0)
        chk(abs(mp.r(0.0) - 41.0) < 1e-6 and abs(mp.r(1.0) - 130.0) < 1e-6,
            '梅瓶剖面端点 41 / 130', (round(mp.r(0.0), 2), round(mp.r(1.0), 2)))
        chk(abs(mp.r(0.358) - 262.0) < 1e-6, '最大腹径 262', round(mp.r(0.358), 2))
        chk(mp.bulge() == 1, '梅瓶判单鼓器（圈足微撇不算鼓）', mp.bulge())
        chk(CPa.REPO == REPO, 'core.paths 找对仓库根', CPa.REPO.split('/')[-1])
        chk(CPa.find_asset('ai_band_2', near=rp('cases', 'yonge')) is not None,
            '母本按名解析（jpg 亦认）')

    # 三轨的入口脚本必须能在仓库原位 import（旧版路径错位，cases/yonge 跑不起来）
    import importlib.util
    for mod, path in [('yonge_build', 'cases/yonge/build.py'),
                      ('yonge_build_ai', 'cases/yonge/build_ai.py')]:
        try:
            spec = importlib.util.spec_from_file_location(mod, rp(path))
            m = importlib.util.module_from_spec(spec)
            sys.path.insert(0, rp('cases', 'yonge'))
            spec.loader.exec_module(m)
            chk(True, '%s 可在仓库原位导入' % path)
        except Exception as e:                                # pragma: no cover
            chk(False, '%s 可在仓库原位导入' % path, repr(e)[:70])

    # 重复实现必须已被替换成转发层，而不是又抄一份
    geo_src = rd('cases/yonge/geo.py')
    chk(len(geo_src.splitlines()) < 30 and 'core.svgpath' in geo_src,
        'cases/yonge/geo.py 只剩转发层', len(geo_src.splitlines()))
    ai_src = rd('cases/yonge/build_ai.py')
    chk('def wrap_blend' in ai_src and 'core.tex' in ai_src,
        'build_ai 的贴图内核已指向 core.tex')

    # 引擎轨三份车削实现必须是薄封装：一旦有人把函数体抄回来，这里立刻红
    for f, fns in [('src/adapt.py', ['lathe']),
                   ('src/adapt_v13.py', ['lathe', 'lathe_facet']),
                   ('src/facet_proto.py', ['lathe_facet'])]:
        src = rd(f)
        thin = True
        for fn in fns:
            i = src.find('def %s(' % fn)
            if i < 0:
                thin = False
                break
            ends = [k for k in (src.find('\ndef ', i + 5),
                                src.find('\n# ', i + 5),
                                src.find('\n\n\n', i + 5)) if k > 0]
            j = min(ends) if ends else len(src)
            body = src[i:j]
            if 'CORE_MESH' not in body or len(body.splitlines()) > 6:
                thin = False
                break
        chk(thin, '%s 车削只剩薄封装' % f, fns)
    chk(rd('core/mesh.py').count('def ') >= 6, 'core.mesh 提供六件（含 OBJ 导出）')

    # 青料反投影：两份 wrapper 都只该转发，函数体不许再出现采样循环
    for f, fns in [('src/adapt.py', ['ink_to_rgb', 'unwrap']),
                   ('src/adapt_v13.py', ['ink_to_rgb', 'unwrap', 'unwrap_facet'])]:
        src = rd(f)
        thin = True
        for fn in fns:
            i = src.find('def %s(' % fn)
            if i < 0:
                thin = False
                break
            ends = [k for k in (src.find('\ndef ', i + 5),
                                src.find('\n# ', i + 5)) if k > 0]
            body = src[i:min(ends) if ends else len(src)]
            if 'CORE_INK' not in body or 'for ' in body or 'np.' in body:
                thin = False
                break
        chk(thin, '%s 反投影只剩转发' % f, fns)
    chk(rd('core/ink.py').count('def ') >= 6, 'core.ink 提供调色板 + 两档展开')

    print('\n' + '=' * 68)
    print('PASS %d · FAIL %d' % (len(OK), len(FAIL)))
    if FAIL:
        for n, d in FAIL: print('  ✗', n, d)
        return 1
    print('全部通过 ✓')
    return 0


if __name__ == '__main__':
    sys.exit(main())

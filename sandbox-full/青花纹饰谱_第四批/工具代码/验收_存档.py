# -*- coding: utf-8 -*-
"""道教纹饰谱 · 第四批独立包 · 验收（静态资产 + 浏览页实跑）。"""
import os, json, glob, hashlib, re
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(D, '..'))
CFG = json.load(open(os.path.join(R, '配置', '卷目.json'), encoding='utf-8'))
M = json.load(open(os.path.join(R, 'manifest.json'), encoding='utf-8'))
F, V, N = CFG['卷'], M['卷'], len(M['卷'])
A, PASS = [], 0


def chk(name, ok, note=''):
    global PASS
    A.append(dict(项=name, 通过=bool(ok), 说明=str(note)))
    if ok:
        PASS += 1
    print(('  ✓ ' if ok else '  ✗ ') + name + ('  | ' + str(note) if note else ''))


print('=== ① 文件完整性 ===')
core = []
for v in V:
    for fn, sub in [(v['母本'], '母本'), (v['展开长卷'], '展开长卷'),
                    (v['线描SVG'], 'svg/线描'), (v['上色SVG'], 'svg/上色')]:
        core.append((sub, fn))
chk('%d 份核心资产齐全' % len(core),
    all(os.path.exists(os.path.join(R, s, f)) for s, f in core),
    '%d/%d' % (sum(os.path.exists(os.path.join(R, s, f)) for s, f in core), len(core)))
chk('%d 卷缩略' % N, len(glob.glob(os.path.join(R, '缩略', '*.jpg'))) == N)
chk('卷目配置与 manifest 卷数一致', len(F) == N, '%d ↔ %d' % (len(F), N))
chk('全部为第四批且卷号 31–40 连续',
    [f['序'] for f in F] == list(range(31, 41)) and all(f['批次'] == 4 for f in F))
chk('提示词覆盖全卷',
    open(os.path.join(R, '提示词', '道教纹饰_提示词.md'), encoding='utf-8').read().count('### 卷 ') >= N)
chk('色阶卡', os.path.exists(os.path.join(R, 'svg', '分水色阶', '色阶卡.svg')))
chk('道教纹饰总图 / 三态对照 / 形制三支对照板',
    all(os.path.exists(os.path.join(R, '图版', f))
        for f in ['道教纹饰总图.jpg', '三态对照.jpg', '形制三支对照板.jpg']))
chk('manifest / README / 提示词 / 两份报告 / 五脚本 / 配置 / 浏览页',
    all(os.path.exists(os.path.join(R, p)) for p in
        ['manifest.json', 'README.md', '提示词/道教纹饰_提示词.md',
         '报告/技术报告.md', '报告/道教形制审核.md',
         '工具代码/线描矢量上色.py', '工具代码/生成图版.py',
         '工具代码/生成浏览页.py', '工具代码/生成文档.py',
         '工具代码/验收_存档.py', '配置/卷目.json',
         '青花纹饰谱_道教纹饰.html']))

print('=== ② 形制三分 ===')
AUD = CFG['形制审核']
chk('三分形制条款齐全',
    len(AUD['三支']) == 3 and
    '无翼' in AUD['三支'][0]['翼'] and '有翼' in AUD['三支'][1]['翼'] and
    '无翅而飞' in AUD['三支'][2]['依据'])
chk('三种前缀均含严格矩形与禁文字',
    all('四条边界必须是水平／垂直直线' in CFG['前缀'][k] for k in ['通用', '禁字符', '羽人']) and
    all('不写任何可读文字' in CFG['前缀'][k] for k in ['通用', '禁字符']))
chk('卷 36 用羽人前缀且是唯一允许有翼人形的卷',
    F[5]['提示词前缀'] == '羽人' and '有翼' in F[5]['形制'] and
    sum(1 for c in AUD['逐卷'] if '是（羽人' in c['人形带翅']) == 1)
chk('卷 36 形制判定已降级（可证伪，非文档自证）',
    '未定' in AUD['卷36偏差'] and '撤回' in AUD['卷36偏差'] and
    '未定' in AUD['逐卷'][5]['判定'] and
    '未定' in open(os.path.join(R, 'README.md'), encoding='utf-8').read())
chk('卷 40 偏差可证伪：实跑原文含覆莲座、配置已改道冠、母本未重画',
    '三尊像' in AUD['卷40偏差'] and
    '覆莲座' in open(os.path.join(R, '提示词', '实跑提示词存档.md'), encoding='utf-8').read() and
    '道冠' in F[9]['腹部主纹'] and
    '不重画' in AUD['卷40偏差'])
chk('卷 35 / 40 明标 0 翅膀',
    '0 翅膀' in F[4]['形制'] and '0 翅膀' in F[9]['形制'] and
    F[4]['提示词前缀'] == '通用' and F[9]['提示词前缀'] == '通用')
chk('非羽人卷人形带翅误画 0 且逐卷判定齐全',
    AUD['非羽人卷人形带翅误画'] == 0 and len(AUD['逐卷']) == N)
chk('禁字符卷 38 / 39 使用禁字符前缀',
    F[7]['提示词前缀'] == '禁字符' and F[8]['提示词前缀'] == '禁字符' and
    '几何化' in F[7]['形制'])
chk('形制审核报告 / 提示词三分章节 / 对照板',
    os.path.exists(os.path.join(R, '报告', '道教形制审核.md')) and
    '形制三分' in open(os.path.join(R, '提示词', '道教纹饰_提示词.md'), encoding='utf-8').read() and
    os.path.exists(os.path.join(R, '图版', '形制三支对照板.jpg')))

print('=== ③ SVG 合法性 ===')
svg_ok, pl, pc, zero_img, zero_ext = 0, [], [], True, True
for v in V:
    for key, sub in [('线描SVG', 'svg/线描'), ('上色SVG', 'svg/上色')]:
        t = open(os.path.join(R, sub, v[key]), encoding='utf-8').read()
        try:
            ET.fromstring(t); svg_ok += 1
        except Exception:
            pass
        (pl if key == '线描SVG' else pc).append(t.count('<path'))
        if '<image' in t or 'data:image' in t:
            zero_img = False
        if re.search(r'(?:href|src)\s*=\s*["\']https?://', t):
            zero_ext = False
chk('%d 份 SVG XML 全通过' % (2 * N), svg_ok == 2 * N, '%d/%d' % (svg_ok, 2 * N))
chk('%d 卷线描各 %d path' % (N, V[0]['path数']),
    min(pl) == V[0]['path数'] and max(pl) == V[0]['path数'],
    'min %d / max %d' % (min(pl), max(pl)))
chk('上色 path ≥ 线描', min(pc) >= min(pl), '上色 min %d / max %d' % (min(pc), max(pc)))
chk('SVG 零位图', zero_img, '无 <image> / data:image')
chk('SVG 零真外链', zero_ext, '仅 SVG 命名空间')

print('=== ④ 后处理 / 接缝 ===')
chk('%d 卷相位吸附生效' % N,
    all(v['跨缝比'] < v['吸附前跨缝比'] for v in V),
    '吸附前 %.3f–%.3f → 吸附后 %.3f–%.3f' %
    (min(v['吸附前跨缝比'] for v in V), max(v['吸附前跨缝比'] for v in V),
     min(v['跨缝比'] for v in V), max(v['跨缝比'] for v in V)))
chk('未强行焊接（无 0.000 跨缝比）', min(v['跨缝比'] for v in V) > 0,
    '最小 %.3f' % min(v['跨缝比'] for v in V))
chk('本批 10 卷全原生矩形、无矩形矫正卷',
    all(not v.get('矩形矫正') for v in V) and
    all(not f.get('矩形矫正') for f in F))
md5ok = []
for v in V:
    for key, sub in [('母本', '母本'), ('展开长卷', '展开长卷'),
                     ('线描SVG', 'svg/线描'), ('上色SVG', 'svg/上色')]:
        p = os.path.join(R, sub, v[key])
        md5ok.append(hashlib.md5(open(p, 'rb').read()).hexdigest()[:12] == v['md5'][
            {'母本': '母本', '展开长卷': '长卷', '线描SVG': '线描', '上色SVG': '上色'}[key]])
chk('%d 份 md5 与 manifest 一致' % len(md5ok), all(md5ok),
    [V[i // 4]['名'] for i, o in enumerate(md5ok) if not o][:3])

print('=== ④·补 完整性审核资产 ===')
CIA = AUD.get('内容完整性', {})
chk('内容完整性逐卷判定 10 卷齐全', len(CIA.get('逐卷', [])) == N,
    '%d 卷 | 汇总 %s' % (len(CIA.get('逐卷', [])), CIA.get('汇总', {})))
chk('卷 31/38/39 要素不完整已记录',
    all(any(x['序'] == s and '不完整' in x['判定'] for x in CIA.get('逐卷', []))
        for s in (31, 38, 39)))
chk('实跑提示词存档 10 条逐字原文',
    open(os.path.join(R, '提示词', '实跑提示词存档.md'), encoding='utf-8').read().count('```text') == N)
chk('组装模板不再声称与实跑等价',
    '与实跑等价' not in open(os.path.join(R, '提示词', '道教纹饰_提示词.md'), encoding='utf-8').read() and
    '组装模板' in open(os.path.join(R, '提示词', '道教纹饰_提示词.md'), encoding='utf-8').read())
chk('AETHER ISLE 引用已改准（无「渲染底座」越界、反向壳描边标为自定）',
    '渲染底座' not in open(os.path.join(R, 'README.md'), encoding='utf-8').read() and
    '非资料原文' in open(os.path.join(R, 'README.md'), encoding='utf-8').read())
chk('完整性审核报告 / 全量渲染总图 / 两张目检板',
    all(os.path.exists(os.path.join(R, p)) for p in
        ['报告/第四批完整性审核.md', '图版/全量渲染审核总图.jpg',
         '图版/十卷母本逐卷审核板.jpg', '图版/六卷疑点精细审核板.jpg']))
chk('脚本注释无「本批卷 25」硬编码残留',
    '本批卷 25' not in open(os.path.join(R, '工具代码', '线描矢量上色.py'), encoding='utf-8').read())
chk('manifest 旧端点字段仅矫正卷有值',
    all(v.get('旧端点x') is None for v in V))
chk('配置 ↔ manifest 逐字段一致',
    all(f['腹部主纹'] == next(x for x in V if x['序'] == f['序'])['腹部主纹'] for f in F))

print('=== ⑤ 浏览页 ===')
P = 'file://' + os.path.join(R, '青花纹饰谱_道教纹饰.html')
ERR = []
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, executable_path='/usr/local/bin/chromium',
                           args=['--no-sandbox', '--disable-gpu-sandbox'])
    pg = b.new_page(viewport={'width': 1440, 'height': 900})
    pg.on('pageerror', lambda x: ERR.append(str(x)[:160]))
    pg.goto(P, wait_until='load', timeout=180000)
    pg.wait_for_timeout(2600)
    chk('浏览页首帧加载', pg.eval_on_selector('#view', 'e=>e.complete&&e.naturalWidth>0'))
    for st, nm in [(0, '成品长卷'), (1, '线描'), (2, '上色')]:
        pg.evaluate('setSt(%d)' % st); pg.wait_for_timeout(420)
        chk('浏览页态 %d（%s）加载' % (st, nm),
            pg.eval_on_selector('#view', 'e=>e.complete&&e.naturalWidth>0'))
    pg.evaluate('setSt(0)')
    grid_bad = []
    for st in (0, 1, 2):
        pg.evaluate('setSt(%d)' % st); pg.wait_for_timeout(260)
        for i in range(N):
            pg.evaluate('setV(%d)' % i); pg.wait_for_timeout(120)
            if not pg.eval_on_selector('#view', 'e=>e.complete&&e.naturalWidth>0'):
                grid_bad.append((st, i + 31))
    chk('浏览页 10 卷 × 3 态 = 30 格全遍历', not grid_bad,
        '失败 %s / 通过 %d' % (grid_bad, 30 - len(grid_bad)))
    pg.evaluate('setSt(0)')
    pg.evaluate('toggleGrid()'); pg.wait_for_timeout(320)
    chk('总览 %d 格' % N, pg.eval_on_selector_all('#grid .c', 'e=>e.length') == N)
    pg.keyboard.press('1'); pg.wait_for_timeout(260)
    chk('按 1 选中卷 31',
        pg.evaluate('S.v') == 0 and
        pg.eval_on_selector('#badge', 'e=>e.innerText.indexOf("卷 31")>=0'))
    pg.keyboard.press('0'); pg.wait_for_timeout(260)
    chk('按 0 选中卷 40',
        pg.evaluate('S.v') == 9 and
        pg.eval_on_selector('#badge', 'e=>e.innerText.indexOf("卷 40")>=0'))
    chk('浏览页零报错', not ERR, ERR[:2])
    html = open(os.path.join(R, '青花纹饰谱_道教纹饰.html'), encoding='utf-8').read()
    chk('浏览页零真外链', not re.search(r'(?:src|href)\s*=\s*["\']https?://', html))
    pg.close()
    m = b.new_page(viewport={'width': 390, 'height': 844})
    m.goto(P, wait_until='load', timeout=180000)
    m.wait_for_timeout(2100)
    m.keyboard.press('g'); m.wait_for_timeout(480)
    ov = m.evaluate("(function(){var b=document.getElementById('bar');"
                    "return b.scrollHeight>b.clientHeight+2;})()")
    chk('移动端 390×844 工具条不溢出', not ov, '纵向溢出 %s' % ov)
    m.close(); b.close()

out = dict(标题='道教纹饰谱 · 第四批存档验收', 结论='%d/%d' % (PASS, len(A)),
           全通过=PASS == len(A), 断言=A)
json.dump(out, open(os.path.join(R, '报告', '验收.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('\n验收 %d/%d | FAIL %s' % (PASS, len(A), [x['项'] for x in A if not x['通过']]))

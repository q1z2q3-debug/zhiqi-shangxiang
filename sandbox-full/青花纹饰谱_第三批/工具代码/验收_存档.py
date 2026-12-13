# -*- coding: utf-8 -*-
"""佛教纹饰谱 · 第三批独立包 · 验收（静态资产 + 浏览页实跑）。"""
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


# ① 文件完整性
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
chk('全部为第三批且卷号 21–30 连续',
    [f['序'] for f in F] == list(range(21, 31)) and all(f['批次'] == 3 for f in F))
chk('提示词覆盖全卷',
    open(os.path.join(R, '提示词', '佛教纹饰_提示词.md'), encoding='utf-8').read().count('### 卷 ') >= N)
chk('色阶卡', os.path.exists(os.path.join(R, 'svg', '分水色阶', '色阶卡.svg')))
chk('佛教纹饰总图 / 三态对照',
    all(os.path.exists(os.path.join(R, '图版', f))
        for f in ['佛教纹饰总图.jpg', '三态对照.jpg']))
chk('manifest / README / 提示词 / 两份报告 / 五脚本 / 配置 / 浏览页',
    all(os.path.exists(os.path.join(R, p)) for p in
        ['manifest.json', 'README.md', '提示词/佛教纹饰_提示词.md',
         '报告/技术报告.md', '报告/佛教形制审核.md',
         '工具代码/线描矢量上色.py', '工具代码/生成图版.py',
         '工具代码/生成浏览页.py', '工具代码/生成文档.py',
         '工具代码/验收_存档.py', '配置/卷目.json',
         '青花纹饰谱_佛教纹饰.html']))

# ② 形制审核
print('=== ② 形制审核 ===')
AUD = CFG['形制审核']
chk('三种前缀均含无翼而飞硬约束',
    all('无翼而飞' in CFG['前缀'][k] for k in ['通用', '禁字符', '飞天人物']) and
    '不得在人形肩背嫁接任何翅膀' in CFG['前缀']['通用'] and
    '绝不出现人首鸟身形象' in CFG['前缀']['飞天人物'])
chk('卷 28 用飞天人物前缀且明标 0 翅膀',
    F[7]['提示词前缀'] == '飞天人物' and '0 翅膀' in F[7]['形制'])
chk('卷 27 迦陵频伽归属瑞兽而非飞天',
    '迦陵频伽' in F[6]['腹部主纹'] and '瑞兽' in F[6]['形制'] and
    '不是飞天' in AUD['边界'][1])
chk('人形带翅误画 0 且逐卷判定齐全',
    AUD['人形带翅误画'] == 0 and len(AUD['逐卷']) == N)
chk('形制审核报告 / 提示词边界章节',
    os.path.exists(os.path.join(R, '报告', '佛教形制审核.md')) and
    '形制边界' in open(os.path.join(R, '提示词', '佛教纹饰_提示词.md'), encoding='utf-8').read())

# ③ SVG 合法性 / 零位图 / 零外链
print('=== ③ SVG 合法性 ===')
svg_ok, pl, pc, zero_img, zero_ext = 0, [], [], True, True
for v in V:
    for key, sub in [('线描SVG', 'svg/线描'), ('上色SVG', 'svg/上色')]:
        p = os.path.join(R, sub, v[key])
        t = open(p, encoding='utf-8').read()
        try:
            ET.fromstring(t)
            svg_ok += 1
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
chk('上色 path ≥ 线描', min(pc) >= min(pl),
    '上色 min %d / max %d' % (min(pc), max(pc)))
chk('SVG 零位图', zero_img, '无 <image> / data:image')
chk('SVG 零真外链', zero_ext, '仅 SVG 命名空间')

# ④ 后处理 / 接缝 / 矩形矫正
print('=== ④ 后处理 ===')
chk('%d 卷相位吸附生效' % N,
    all(v['跨缝比'] < v['吸附前跨缝比'] for v in V),
    '吸附前 %.3f–%.3f → 吸附后 %.3f–%.3f' %
    (min(v['吸附前跨缝比'] for v in V), max(v['吸附前跨缝比'] for v in V),
     min(v['跨缝比'] for v in V), max(v['跨缝比'] for v in V)))
chk('未强行焊接（无 0.000 跨缝比）',
    min(v['跨缝比'] for v in V) > 0, '最小 %.3f' % min(v['跨缝比'] for v in V))
chk('矩形矫正仅标记卷 25，其余 9 卷不变',
    [v['序'] for v in V if v.get('矩形矫正')] == [25] and
    [f['序'] for f in F if f.get('矩形矫正')] == [25])
md5ok = []
for v in V:
    for key, sub in [('母本', '母本'), ('展开长卷', '展开长卷'),
                     ('线描SVG', 'svg/线描'), ('上色SVG', 'svg/上色')]:
        p = os.path.join(R, sub, v[key])
        md5ok.append(hashlib.md5(open(p, 'rb').read()).hexdigest()[:12] == v['md5'][
            {'母本': '母本', '展开长卷': '长卷', '线描SVG': '线描', '上色SVG': '上色'}[key]])
chk('%d 份 md5 与 manifest 一致' % len(md5ok), all(md5ok),
    [V[i // 4]['名'] for i, o in enumerate(md5ok) if not o][:3])

# ⑤ 浏览页实跑
print('=== ⑤ 浏览页 ===')
P = 'file://' + os.path.join(R, '青花纹饰谱_佛教纹饰.html')
ERR = []
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True, executable_path='/usr/local/bin/chromium',
                           args=['--no-sandbox', '--disable-gpu-sandbox'])
    pg = b.new_page(viewport={'width': 1440, 'height': 900})
    pg.on('pageerror', lambda x: ERR.append(str(x)[:160]))
    pg.goto(P, wait_until='load', timeout=180000)
    pg.wait_for_timeout(2600)
    chk('浏览页首帧加载', pg.eval_on_selector('#view', 'e=>e.complete&&e.naturalWidth>0'))
    for st, nm in [(0, 'AI 成品'), (1, '线描'), (2, '上色')]:
        pg.evaluate('setSt(%d)' % st)
        pg.wait_for_timeout(420)
        chk('浏览页态 %d（%s）加载' % (st, nm),
            pg.eval_on_selector('#view', 'e=>e.complete&&e.naturalWidth>0'))
    pg.evaluate('setSt(0)')
    loads = []
    for i in range(N):
        pg.evaluate('setV(%d)' % i)
        pg.wait_for_timeout(160)
        loads.append(pg.eval_on_selector('#view', 'e=>e.complete&&e.naturalWidth>0'))
    chk('浏览页 %d 卷切换全加载' % N, all(loads), [i + 21 for i, o in enumerate(loads) if not o])
    pg.evaluate('toggleGrid()')
    pg.wait_for_timeout(320)
    chk('总览 %d 格' % N, pg.eval_on_selector_all('#grid .c', 'e=>e.length') == N)
    pg.keyboard.press('1')
    pg.wait_for_timeout(260)
    chk('按 1 选中卷 21',
        pg.evaluate('S.v') == 0 and
        pg.eval_on_selector('#badge', 'e=>e.innerText.indexOf("卷 21")>=0'))
    pg.keyboard.press('0')
    pg.wait_for_timeout(260)
    chk('按 0 选中卷 30',
        pg.evaluate('S.v') == 9 and
        pg.eval_on_selector('#badge', 'e=>e.innerText.indexOf("卷 30")>=0'))
    chk('浏览页零报错', not ERR, ERR[:2])
    html = open(os.path.join(R, '青花纹饰谱_佛教纹饰.html'), encoding='utf-8').read()
    chk('浏览页零真外链',
        not re.search(r'(?:src|href)\s*=\s*["\']https?://', html))
    pg.close()
    m = b.new_page(viewport={'width': 390, 'height': 844})
    m.goto(P, wait_until='load', timeout=180000)
    m.wait_for_timeout(2100)
    m.keyboard.press('g')
    m.wait_for_timeout(480)
    ov = m.evaluate("(function(){var b=document.getElementById('bar');"
                    "return b.scrollHeight>b.clientHeight+2;})()")
    chk('移动端 390×844 工具条不溢出', not ov, '纵向溢出 %s' % ov)
    m.close()
    b.close()

out = dict(标题='佛教纹饰谱 · 第三批存档验收', 结论='%d/%d' % (PASS, len(A)),
           全通过=PASS == len(A), 断言=A)
json.dump(out, open(os.path.join(R, '报告', '验收.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('\n验收 %d/%d | FAIL %s' % (PASS, len(A), [x['项'] for x in A if not x['通过']]))

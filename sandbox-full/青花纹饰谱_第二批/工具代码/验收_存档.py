# -*- coding: utf-8 -*-
"""青花纹饰谱 · 存档验收：资产完整性 / SVG 合法性 / 零位图 / 渲染目检 / 浏览页实跑。"""
import os, json, glob, hashlib
import xml.etree.ElementTree as ET

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(D, '..'))
M = json.load(open(os.path.join(R, 'manifest.json'), encoding='utf-8'))
N = len(M['卷'])
NS = '{http://www.w3.org/2000/svg}'
A = []


def chk(name, ok, note=''):
    A.append(dict(项=name, 通过=bool(ok), 说明=note))


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()[:12]


# ① 资产完整性
files = []
for v in M['卷']:
    for k, sub in [('母本', '母本'), ('展开长卷', '展开长卷'),
                   ('线描SVG', 'svg/线描'), ('上色SVG', 'svg/上色')]:
        p = os.path.join(R, sub, v[k])
        files.append((v['序'], k, p, os.path.exists(p)))
chk('%d 份核心资产齐全' % (4 * N), all(x[3] for x in files),
    '%d/%d' % (sum(1 for x in files if x[3]), 4 * N))
chk('%d 卷缩略' % N, len(glob.glob(os.path.join(R, '缩略', '*.jpg'))) == N)
CFG = json.load(open(os.path.join(R, '配置', '卷目.json'), encoding='utf-8'))
chk('卷目配置与 manifest 卷数一致', len(CFG['卷']) == N, '%d ↔ %d' % (len(CFG['卷']), N))
chk('全部为第二批且卷号 11–20 连续',
    [f['序'] for f in CFG['卷']] == list(range(11, 21)) and
    all(f['批次'] == 2 for f in CFG['卷']))
chk('提示词覆盖全卷',
    open(os.path.join(R, '提示词', '第二批AI提示词.md'), encoding='utf-8').read().count('## 卷') >= N)
AUD = CFG.get('形制审核', {})
chk('飞天无翼形制条款存在',
    '飞天人物' in CFG['前缀'] and '无翼而飞' in CFG['前缀']['飞天人物'] and
    '不得在人形肩背嫁接任何翅膀' in CFG['前缀']['飞天人物'])
chk('形制审核报告与证据板',
    all(os.path.exists(os.path.join(R, p)) for p in
        ['报告/飞天形制审核.md', '图版/飞天形制审核_证据板.jpg']))
chk('资产目检 0 处人形带翅误画',
    AUD.get('资产目检', {}).get('人形带翅误画', -1) == 0 and
    len(AUD.get('资产目检', {}).get('第二批逐卷', [])) == N,
    '人形带翅 %s / 逐卷 %d' % (AUD.get('资产目检', {}).get('人形带翅误画', -1),
                          len(AUD.get('资产目检', {}).get('第二批逐卷', []))))
chk('色阶卡', os.path.exists(os.path.join(R, 'svg', '分水色阶', '色阶卡.svg')))
chk('第二批总图 / 三态对照',
    all(os.path.exists(os.path.join(R, '图版', f))
        for f in ['第二批总图.jpg', '三态对照.jpg']))
chk('manifest / README / 提示词 / 技术报告',
    all(os.path.exists(os.path.join(R, p)) for p in
        ['manifest.json', 'README.md', '提示词/第二批AI提示词.md', '报告/技术报告.md',
         '工具代码/线描矢量上色.py', '工具代码/生成图版.py',
         '工具代码/生成浏览页.py', '工具代码/生成文档.py',
         '配置/卷目.json', '青花纹饰谱_第二批.html']))

# ② SVG 合法性 / 零位图 / 零外链
svg_ok, path_line, path_color, zero_img, zero_ext = 0, [], [], True, True
for v in M['卷']:
    for kind, key, bucket in [('线描', '线描SVG', path_line), ('上色', '上色SVG', path_color)]:
        p = os.path.join(R, 'svg', kind, v[key])
        try:
            root = ET.parse(p).getroot()
            n = len(root.findall('.//' + NS + 'path'))
            bucket.append(n)
            svg_ok += 1
            t = open(p, encoding='utf-8').read()
            if '<image' in t or 'data:image/' in t:
                zero_img = False
            import re
            if re.search(r'(?:src|href)\s*=\s*["\']https?://|url\(\s*https?://', t):
                zero_ext = False
        except Exception as e:
            A.append(dict(项='SVG 解析 %s/%s' % (kind, v['名']), 通过=False, 说明=str(e)[:100]))
chk('%d 份 SVG XML 全通过' % (2 * N), svg_ok == 2 * N, '%d/%d' % (svg_ok, 2 * N))
chk('%d 卷线描各 2400 path' % N, all(n == 2400 for n in path_line),
    'min %d / max %d' % (min(path_line), max(path_line)))
chk('%d 卷上色 path ≥ 线描' % N, all(c >= 2400 for c in path_color),
    '上色 min %d / max %d' % (min(path_color), max(path_color)))
chk('SVG 零位图', zero_img, '无 <image> / data:image')
chk('SVG 零真外链', zero_ext, '仅 SVG 命名空间')

# ③ 跨缝（自然连续，不强制相等）
ratios = [v['跨缝比'] for v in M['卷']]
pre = [v['吸附前跨缝比'] for v in M['卷']]
chk('%d 卷相位吸附生效' % N, all(r < p for r, p in zip(ratios, pre)),
    '吸附前 %.3f–%.3f → 吸附后 %.3f–%.3f' % (min(pre), max(pre), min(ratios), max(ratios)))
chk('未强行焊接（无 0.000 跨缝比）', all(r > 0.01 for r in ratios),
    '最小 %.3f' % min(ratios))

# ④ md5 与 manifest 一致
mism = []
for v in M['卷']:
    for k, sub in [('母本', '母本'), ('展开长卷', '展开长卷'),
                   ('线描', 'svg/线描'), ('上色', 'svg/上色')]:
        fn = v[{'母本': '母本', '展开长卷': '展开长卷',
                '线描': '线描SVG', '上色': '上色SVG'}[k]]
        md5key = {'母本': '母本', '展开长卷': '长卷',
                  '线描': '线描', '上色': '上色'}[k]
        if md5(os.path.join(R, sub, fn)) != v['md5'][md5key]:
            mism.append('%s/%s' % (v['名'], k))
chk('%d 份 md5 与 manifest 一致' % (4 * N), not mism, str(mism[:3]))

# ⑤ 浏览页实跑
try:
    from playwright.sync_api import sync_playwright
    P = 'file://' + os.path.join(R, '青花纹饰谱_第二批.html')
    args = ['--no-sandbox', '--disable-gpu-sandbox']
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True, executable_path='/usr/local/bin/chromium', args=args)
        pg = b.new_page(viewport={'width': 1440, 'height': 900}); e = []
        pg.on('pageerror', lambda x: e.append(str(x)[:160]))
        pg.goto(P, wait_until='load', timeout=120000); pg.wait_for_timeout(2600)
        chk('浏览页首帧加载', pg.eval_on_selector('#view', 'e=>e.complete&&e.naturalWidth>0'))
        for k in range(3):
            pg.evaluate('setSt(%d)' % k); pg.wait_for_timeout(700)
            chk('浏览页态 %d 加载' % k,
                pg.eval_on_selector('#view', 'e=>e.complete&&e.naturalWidth>0'))
        bad = []
        for v in range(N):
            pg.evaluate('setV(%d)' % v); pg.wait_for_timeout(150)
            if not pg.eval_on_selector('#view', 'e=>e.complete&&e.naturalWidth>0'):
                bad.append(v + 1)
        chk('浏览页 %d 卷切换全加载' % N, not bad, str(bad))
        pg.evaluate('toggleGrid()'); pg.wait_for_timeout(300)
        chk('总览 %d 格' % N, pg.eval_on_selector_all('#grid .c', 'e=>e.length') == N)
        pg.keyboard.press('1'); pg.wait_for_timeout(250)
        chk('按 1 选中卷 11', pg.evaluate('S.v') == 0 and
            pg.eval_on_selector('#badge', 'e=>e.innerText.indexOf("卷 11")>=0'))
        pg.keyboard.press('0'); pg.wait_for_timeout(250)
        chk('按 0 选中卷 20', pg.evaluate('S.v') == 9 and
            pg.eval_on_selector('#badge', 'e=>e.innerText.indexOf("卷 20")>=0'))
        chk('浏览页零报错', not e, str(e[:2]))
        chk('浏览页零真外链',
            pg.evaluate("(document.documentElement.outerHTML.match(/(?:src|href)\\s*=\\s*[\"']https?:\\/\\//g)||[]).length") == 0)
        pg.close()
        m = b.new_page(viewport={'width': 390, 'height': 844}); me = []
        m.on('pageerror', lambda x: me.append(str(x)[:160]))
        m.goto(P, wait_until='load', timeout=120000); m.wait_for_timeout(2200)
        ov = m.evaluate("(function(){var b=document.getElementById('bar');return b.scrollHeight>b.clientHeight+2;})()")
        chk('移动端 390×844',
            m.eval_on_selector('#view', 'e=>e.complete&&e.naturalWidth>0') and not ov and not me,
            '工具条纵向溢出 %s' % ov)
        m.close(); b.close()
except Exception as ex:
    chk('浏览页实跑', False, str(ex)[:160])

passn = sum(1 for x in A if x['通过'])
out = dict(标题='青花纹饰谱 · 存档验收', 结论='%d/%d' % (passn, len(A)),
           全通过=passn == len(A), 断言=A)
json.dump(out, open(os.path.join(R, '报告', '验收.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('验收 %d/%d | FAIL %s' % (passn, len(A), [x['项'] for x in A if not x['通过']][:5]))

# -*- coding: utf-8 -*-
"""矢量诗器 · 毛笔书法矢量字层
用户判语：「字部分，仅就用诗词的字，并毛笔书法来书写。其他字不要。还是矢量字体。」

硬约束：
  1. 字层里每一个字都出自诗词正文（仅汉字，去标点）。
     删掉：章名「其一」、题名「出乡关」、朱印「润」、「妇好」铭文、
           「有虔秉钺」独立题句、「钺者军权之象征」等全部非诗字。
  2. 字体：Ma Shan Zheng（马善政毛笔楷书，Google Fonts / OFL），
     极少数 GB2312 外生僻字以宋体轮廓书法化补入 —— 仍是纯 SVG path。
  3. 矢量：字形从字体轮廓提取为 <path>，页面不依赖运行时字体。
  4. 鸮尊第八格只留青铜钺纹饰，不题一字。

输出（四张纯矢量字层）：
  书法字_梅瓶_毛诗.svg / 书法字_梅瓶_四支.svg
  书法字_鸮尊_长发.svg / 书法字_鸮尊_长发_亮.svg（青铜成品态浅铜锈色）
"""
import os, re, json, math, random
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

D = '/data/workspace/aether/矢量诗器'
FD = os.path.join(D, '书法字体')
BRUSH = os.path.join(FD, 'MaShanZheng-Regular.ttf')
FALLBACK = '/usr/share/fonts/opentype/source-han-serif/SourceHanSerifSC-Regular.otf'

MAOSHI = ['孩儿立志出乡关', '学不成名誓不还', '埋骨何须桑梓地', '人生无处不青山']
SIZHI = [['茶对酒', '赋对诗'], ['燕子对莺儿', '栽花对种竹'],
         ['半池红菡萏', '一架白荼蘼'], ['几阵秋风能应候', '一犁春雨甚知时']]
CHANGFA = [
 ['浚哲维商', '长发其祥', '洪水芒芒', '禹敷下土方', '外大国是疆', '幅陨既长', '有娀方将', '帝立子生商'],
 ['玄王桓拨', '受小国是达', '受大国是达', '率履不越', '遂视既发', '相土烈烈', '海外有截'],
 ['帝命不违', '至于汤齐', '汤降不迟', '圣敬日跻', '昭假迟迟', '上帝是祗', '帝命式于九围'],
 ['受小球大球', '为下国缀旒', '何天之休', '不竞不絿', '不刚不柔', '敷政优优', '百禄是遒'],
 ['受小共大共', '为下国骏厖', '何天之龙', '敷奏其勇', '不震不动', '不戁不竦', '百禄是总'],
 ['武王载旆', '有虔秉钺', '如火烈烈', '则莫我敢曷', '苞有三蘖', '莫遂莫达', '九有有截', '韦顾既伐', '昆吾夏桀'],
 ['昔在中叶', '有震且业', '允也天子', '降予卿士', '实维阿衡', '实左右商王']
]

def only_han(s):
    return re.sub(r'[^\u4e00-\u9fff]', '', s)

# ---------- 字形轮廓 ----------
def load_font(path):
    f = TTFont(path)
    return f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm

GS, CM, UPM = load_font(BRUSH)
GS_F, CM_F, UPM_F = load_font(FALLBACK)
assert UPM == 1000 and UPM_F == 1000

def brushify(d, amp=2.2):
    """给轮廓点加低频抖动 + 双轮廓叠墨，模拟毛笔边缘（仅用于补字）。"""
    def shift(m):
        x, y = float(m.group(1)), float(m.group(2))
        dx = (3.0*math.sin(y*0.017) + 1.8*math.cos(x*0.011))*amp
        dy = (2.6*math.cos(x*0.015) + 1.6*math.sin(y*0.009))*amp
        return '%.1f %.1f' % (x+dx, y+dy)
    d1 = re.sub(r'(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)', shift, d)
    def shift2(m):
        x, y = float(m.group(1)), float(m.group(2))
        return '%.1f %.1f' % (x+3.0, y-2.0)
    d2 = re.sub(r'(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)', shift2, d1)
    return d1 + ' ' + d2

_cache = {}
BRUSH_MISS = []
def glyph_d(ch):
    if ch in _cache: return _cache[ch]
    code = ord(ch)
    if code in CM:
        pen = SVGPathPen(GS)
        try: GS[CM[code]].draw(pen)
        except Exception: pen = SVGPathPen(GS)
        d = pen.getCommands() or 'M0 0 L0 0 Z'
        src = 'MaShanZheng 毛笔楷书'
        fb = False
    else:
        BRUSH_MISS.append(ch)
        gn = CM_F.get(code) or '.notdef'
        pen = SVGPathPen(GS_F)
        try: GS_F[gn].draw(pen)
        except Exception: pen = SVGPathPen(GS_F)
        d = brushify(pen.getCommands() or 'M0 0 L0 0 Z')
        src = '宋体轮廓书法化补'
        fb = True
    _cache[ch] = (d, src, fb)
    return _cache[ch]

def defs_for(chars):
    o = ['<defs>']
    for ch in sorted(set(chars)):
        d, _, fb = glyph_d(ch)
        extra = ' class="bu"' if fb else ''
        o.append('<path id="c_%d"%s d="%s"/>' % (ord(ch), extra, d))
    o.append('</defs>')
    return ''.join(o)

CSS_DARK = ('.zi{fill:#12305F;stroke:#12305F;stroke-width:5;'
            'stroke-linejoin:round;stroke-linecap:round;paint-order:stroke}'
           '.bu{stroke-width:22;stroke-linejoin:round}')
CSS_LIGHT = ('.zi{fill:#F2F5E8;stroke:#0E2A26;stroke-width:14;'
             'stroke-linejoin:round;stroke-linecap:round;paint-order:stroke}'
            '.bu{stroke-width:24;stroke-linejoin:round}')

def svg_head(defs, css):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 1024" '
            'width="2048" height="1024">' + defs +
            '<style><![CDATA[' + css + ']]></style>')

def zi(ch, x, y, size, rot=0.0):
    """一个毛笔字：纯矢量 <use>；补字额外倾斜收窄，尽量并入行气。"""
    if glyph_d(ch)[2]:
        rot -= 1.8
        size *= 0.92
    t = 'translate(%.2f,%.2f) rotate(%.2f) scale(%.5f,-%.5f)' % (x, y, rot, size/1000, size/1000)
    return '<g transform="%s"><use href="#c_%d" class="zi"/></g>' % (t, ord(ch))

random.seed(20261209)
def wobble(i):
    return (random.uniform(-1.7, 1.7), random.uniform(-2.2, 2.2))

# ---------- 梅瓶：四段竖排书法，一列到底，无题头无小注无朱印 ----------
def meiping_zi(lines, name, css):
    allchars = ''.join(only_han(''.join(x) if isinstance(x, list) else x) for x in lines)
    o = [svg_head(defs_for(allchars), css)]
    for k, seg in enumerate(lines):
        s = only_han(''.join(seg) if isinstance(seg, list) else seg)
        n = len(s)
        if n <= 8:   size, gap = 46, 54
        elif n <= 10: size, gap = 40, 46
        else:         size, gap = 32, 38
        bx = k*512
        for i, ch in enumerate(s):
            dx, rot = wobble(k*20+i)
            o.append(zi(ch, bx+390+dx, 452+i*gap, size, rot))
    o.append('</svg>\n')
    p = os.path.join(D, name)
    open(p, 'w', encoding='utf-8').write(''.join(o))
    return p, len(allchars), len(set(allchars))

# ---------- 鸮尊：七章格内横排书法，第八格不题一字 ----------
def xiaozun_zi(lines, name, css):
    allchars = ''.join(only_han(''.join(ch)) for ch in lines)
    o = [svg_head(defs_for(allchars), css)]
    for k, chapter in enumerate(lines):
        s = only_han(''.join(chapter))
        col, row = k % 4, k // 4
        bx, by = 40 + col*500, 196 + row*350
        ncol, size = 10, 40
        for i, ch in enumerate(s):
            dx, rot = wobble(k*40+i)
            x = bx + 16 + (i % ncol)*size*1.16 + dx
            y = by + 88 + (i // ncol)*size*1.52
            o.append(zi(ch, x, y, size, rot))
    o.append('</svg>\n')
    p = os.path.join(D, name)
    open(p, 'w', encoding='utf-8').write(''.join(o))
    return p, len(allchars), len(set(allchars))

out = []
out.append(meiping_zi(MAOSHI, '书法字_梅瓶_毛诗.svg', CSS_DARK))
out.append(meiping_zi(SIZHI, '书法字_梅瓶_四支.svg', CSS_DARK))
out.append(xiaozun_zi(CHANGFA, '书法字_鸮尊_长发.svg', CSS_DARK))
out.append(xiaozun_zi(CHANGFA, '书法字_鸮尊_长发_亮.svg', CSS_LIGHT))
for p, n, u in out:
    print(os.path.basename(p), '| 诗字', n, '个 | 唯一', u, '|', os.path.getsize(p)//1024, 'KB')

miss = sorted(set(BRUSH_MISS))
stat = {
 'font': 'MaShanZheng-Regular.ttf (Google Fonts / SIL OFL 1.1)',
 'font_cn': '马善政毛笔楷书',
 'fallback': 'SourceHanSerifSC-Regular 轮廓 + 书法化（仅 %d 字）' % len(miss),
 'fallback_chars': ''.join(miss),
 'rules': '仅诗词正文汉字；无标点、无章名、无题头、无朱印、无铭文、无独立题句；鸮尊第八格不题字',
 'layers': [os.path.basename(p) for p, _, _ in out],
}
json.dump(stat, open(os.path.join(D, '书法字层统计.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('毛笔字体缺字（宋体轮廓书法化补）:', ''.join(miss))
print('完成')

# -*- coding: utf-8 -*-
"""矢量诗器 · 资产生成器
产出（全部为矢量 / 三维源资产，无位图）：
  梅瓶_矢量长卷.svg      一整幅连续诗画长卷（纯 SVG path + 矢量字轮廓）
  鸮尊_矢量纹饰.svg      云雷地纹 + 三层花主纹 + 七章《长发》矢量字
  梅瓶_模型.obj          48 段 lathe 真三维模型
  妇好鸮尊_模型.obj      参数化拼体真三维模型
  矢量诗器_网格.json     两件器物的 WebGL 顶点数据（pos/nrm/uv/part）
  矢量诗器_内容.json     两部书全文、章句、来源
"""
import json, os, math, base64, html
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

D = '/data/workspace/aether/矢量诗器'
os.makedirs(D, exist_ok=True)
FONT = '/usr/share/fonts/opentype/source-han-serif/SourceHanSerifSC-Regular.otf'
FONT_BOLD = '/usr/share/fonts/opentype/source-han-serif/SourceHanSerifSC-Bold.otf'

# ============================================================
# 0. 真矢量汉字：从字体轮廓提取 SVG path，不依赖运行时字体
# ============================================================
_f = TTFont(FONT)
_fb = TTFont(FONT_BOLD)
_cmap = _f.getBestCmap(); _gs = _f.getGlyphSet(); _upm = _f['head'].unitsPerEm
_cmapb = _fb.getBestCmap(); _gsb = _fb.getGlyphSet(); _upmb = _fb['head'].unitsPerEm
_cache = {}

def glyph_d(ch, bold=False):
    key = (ch, bold)
    if key in _cache: return _cache[key]
    g = (_gsb if bold else _gs)
    cm = (_cmapb if bold else _cmap)
    gn = cm.get(ord(ch)) or '.notdef'
    try:
        pen = SVGPathPen(g)
        g[gn].draw(pen)
        d = pen.getCommands()
    except Exception:
        d = 'M0 0 L0 0 Z'
    _cache[key] = d
    return d

def text_paths(txt, x, y, size, color, bold=False, vertical=False, gap=1.06,
               anchor='start', opacity=1.0, idprefix='t'):
    """把一段文字排成 <use> 引用；字形本体放进 defs，整页只存一份轮廓。"""
    upm = (_upmb if bold else _upm)
    sc = size / upm
    n = len(txt)
    total = n * size * gap
    out = []
    for i, ch in enumerate(txt):
        if vertical:
            cx, cy = x, y + (i if anchor == 'start' else i - n) * size * gap
        else:
            cx, cy = x + (i if anchor == 'start' else i - n) * size * gap, y
        out.append('<use href="#%s_%d" x="%.2f" y="%.2f" fill="%s" opacity="%.3f"/>'
                   % (idprefix, ord(ch), cx, cy, color, opacity))
    return ''.join(out)

def glyph_defs(chars, bold=False):
    """返回 <defs> 里每个字的单位轮廓 path（用 <g> 承载缩放与 y 翻转）。"""
    out = []
    for ch in sorted(set(chars)):
        d = glyph_d(ch, bold)
        gid = ('b' if bold else 'r') + '_%d' % ord(ch)
        out.append('<path id="%s" d="%s"/>' % (gid, d))
    return ''.join(out)

# 内容（来源已核：维基文库《诗经/长发》章句、《毛诗》传本；国博/河南博物院鸮尊著录）
MAOSHI = {
 'tag':'毛 诗 · 卷 一 第 一 章',
 'title':'七绝 · 改诗赠父亲',
 'yr':'一九一〇年秋　｜　矢量长卷，绕瓶四幅',
 'marks':['其一','其二','其三','其四'],
 'names':['出乡关','立志','埋骨','青山'],
 'lines':[['孩儿立志出乡关'],['学不成名誓不还'],['埋骨何须桑梓地'],['人生无处不青山']],
 'note':'provisional（临时本）· 依通行本录入，待站内定本校勘。全书目录只列「章／注音／书幅」入口名，未暴露章页路径，站内定本原文本次未取到。'
}
CHANGFA = {
 'tag':'诗 经 · 商 颂 · 长 发',
 'title':'商颂 · 长发（七章）',
 'yr':'《毛诗》七章：一章八句 · 四章章七句 · 一章九句 · 一章六句',
 'marks':['一章','二章','三章','四章','五章','六章','七章'],
 'names':['发祥','玄王','汤齐','缀旒','骏厖','秉钺','阿衡'],
 'lines':[
   ['浚哲维商，长发其祥。','洪水芒芒，禹敷下土方。','外大国是疆，幅陨既长。','有娀方将，帝立子生商。'],
   ['玄王桓拨，受小国是达，','受大国是达。率履不越，','遂视既发。相土烈烈，海外有截。'],
   ['帝命不违，至于汤齐。','汤降不迟，圣敬日跻。','昭假迟迟，上帝是祗，帝命式于九围。'],
   ['受小球大球，为下国缀旒，何天之休。','不竞不絿，不刚不柔。敷政优优，百禄是遒。'],
   ['受小共大共，为下国骏厖，何天之龙。','敷奏其勇，不震不动，不戁不竦，百禄是总。'],
   ['武王载旆，有虔秉钺。','如火烈烈，则莫我敢曷。','苞有三蘖，莫遂莫达。','九有有截，韦顾既伐，昆吾夏桀。'],
   ['昔在中叶，有震且业。','允也天子，降予卿士。','实维阿衡，实左右商王。']
 ],
 'note':'「有虔秉钺」在第六章。毛传：武王，汤也；旆，旗也。钺为军权象征——妇好墓同出四件青铜钺，两件重逾十千克，铸「妇好」铭，与「秉钺」互为映照。底本：维基文库《诗经/长发》七章句数本；校以南京博物院《十三经·诗经》、武汉教育云、澎湃诵读本。',
 'key':'有虔秉钺'
}
ALL_TEXT = ''.join(sum(MAOSHI['lines'],[]) + sum(CHANGFA['lines'],[]) +
                   list(MAOSHI['title']+MAOSHI['tag']+CHANGFA['title']+CHANGFA['tag']+CHANGFA['key']) +
                   list('矢量诗器梅瓶鸮尊妇好长发商颂润泽说道可道其一二三四五六七章'))

with open(os.path.join(D,'矢量诗器_内容.json'),'w',encoding='utf-8') as f:
    json.dump({'maoshi':MAOSHI,'changfa':CHANGFA}, f, ensure_ascii=False, indent=2)
print('内容 JSON ok | 待提取字符集', len(set(ALL_TEXT)), '字')

# ============================================================
# 1. SVG 基础件：三态样式、矢量纹样函数
# ============================================================
SVG_HEAD = '''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 2048 1024" width="2048" height="1024">
<defs>
%s
<style><![CDATA[
 .bg{fill:#F7FAF8}
 .ink{fill:#12305F} .ink2{fill:#2A5490} .mid{fill:#4C79AB} .pale{fill:#85A9C9} .wash{fill:#B8D0DE}
 .red{fill:#B33B2E} .rust{fill:#8C5A3C}
 .ln{fill:none;stroke:#12305F;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}
 .ln2{fill:none;stroke:#2A5490;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
 .lnp{fill:none;stroke:#85A9C9;stroke-width:1.4;stroke-linecap:round}
 .lnj{fill:none;stroke:#8C5A3C;stroke-width:1.3;stroke-linecap:round}
 .lnpp{fill:none;stroke:#DCE9EF;stroke-width:1.1;stroke-linecap:round}
 /* 三态：同一套 path，只换填色规则——矢量的本钱 */
 .s1 .ink,.s1 .ink2,.s1 .mid,.s1 .pale,.s1 .wash,.s1 .red,.s1 .rust{fill:none}
 .s1 .ink,.s1 .ink2,.s1 .mid{stroke:#5A6B78;stroke-width:2.2}
 .s1 .ln{stroke:#5A6B78;stroke-width:2.2} .s1 .ln2{stroke:#8496A2;stroke-width:1.6}
 .s2 .ink{fill:#12305F} .s2 .ink2{fill:#2A5490} .s2 .mid{fill:#4C79AB}
 .s2 .pale{fill:#85A9C9} .s2 .wash{fill:#C9DCE6}
 .s2 .ln,.s2 .ln2,.s2 .lnp{stroke:none}
 .s2 .red{fill:#12305F} .s2 .rust{fill:#2A5490}
]]></style>
</defs>
'''

def spiral(cx, cy, r0, turns, ang0=0, cls='ln2', seg=160):
    """阿基米德螺旋：马家窑旋心 / 云雷纹共用骨法，纯矢量 path。"""
    pts = []
    for i in range(seg+1):
        t = i/seg; a = ang0 + turns*2*math.pi*t
        r = r0*(1-0.80*t)
        pts.append((cx+r*math.cos(a), cy+r*math.sin(a)))
    d = 'M%.1f %.1f ' % pts[0] + ' '.join('L%.1f %.1f' % p for p in pts[1:])
    return '<path class="%s" d="%s"/>' % (cls, d)

def leiwen(cx, cy, s, cls='ln2'):
    """回字形云雷纹单元（方折螺旋），商代地纹基本件。"""
    h = s/2
    d = ('M%.1f %.1f h%.1f v%.1f h-%.1f v-%.1f h%.1f v%.1f h-%.1f v-%.1f'
         % (cx-h,cy-h, s, s*0.75, s*0.75, s*0.5, s*0.5, s*0.5, s*0.25, s*0.25))
    return '<path class="%s" d="%s"/>' % (cls, d)

def mountain(x0, y0, w, h, peaks=3, cls='ln', fill=None):
    """折线远山（级进山脊），可加淡青分水填。"""
    pts = [(x0, y0)]
    n = peaks*2
    for i in range(n+1):
        t = i/n
        y = y0 - h*(0.28 + 0.72*abs(math.sin(t*math.pi*peaks + 0.6)))*(1-0.35*t)
        pts.append((x0+w*t, y))
    pts.append((x0+w, y0))
    d = 'M%.1f %.1f ' % pts[0] + ' '.join('L%.1f %.1f' % p for p in pts[1:]) + 'Z'
    f = '<path class="%s" d="%s"/>' % ('wash', d) if fill else ''
    return f + '<path class="%s" d="%s"/>' % (cls, d)

def branch(x0, y0, x1, y1, cls='ln2', leaves=5):
    """缠枝茎 + 弧线三角卷叶，庙底沟骨法。"""
    cx = (x0+x1)/2 + (y1-y0)*0.18
    cy = (y0+y1)/2 - (x1-x0)*0.10
    d = 'M%.1f %.1f Q%.1f %.1f %.1f %.1f' % (x0,y0,cx,cy,x1,y1)
    out = ['<path class="%s" d="%s"/>' % (cls,d)]
    for i in range(leaves):
        t = (i+0.5)/leaves
        px = (1-t)**2*x0 + 2*(1-t)*t*cx + t*t*x1
        py = (1-t)**2*y0 + 2*(1-t)*t*cy + t*t*y1
        s = 13 + 5*math.sin(i*2.1)
        sg = 1 if i%2 else -1
        out.append('<path class="%s" d="M%.1f %.1f q%.1f %.1f %.1f %.1f q%.1f %.1f %.1f %.1fZ"/>'
                   % (cls, px,py, sg*s,-s*0.7, sg*s*1.7,-s*0.1, -sg*s*0.55,-s*1.0, -sg*s*1.7,s*0.1))
    return ''.join(out)

def scallop(cx, cy, r, cls='ln2'):
    """如意云肩 / 莲瓣：一段圆弧 + 双侧卷须。"""
    d = ('M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f'
         % (cx-r,cy, cx-r*0.6,cy-r*0.9, cx+r*0.6,cy-r*0.9, cx+r,cy,
            cx+r*0.5,cy+r*0.35, cx-r*0.5,cy+r*0.35, cx-r,cy))
    return '<path class="%s" d="%s"/>' % (cls,d)

# ------------------------------------------------------------
# 1a'. 梅瓶：纹饰层 / 字层 分离，两张都是纯矢量
#   字区净空：生成云雷地纹时跳过字列矩形，只留极淡旋纹在外圈穿行
# ------------------------------------------------------------
SVG_HEAD_ZI = '''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 2048 1024" width="2048" height="1024">
<defs>
%s
<style><![CDATA[
 .zi{fill:#12305F} .zi2{fill:#2A5490} .zi3{fill:#4C79AB} .ziR{fill:#B33B2E}
 .halo{fill:none;stroke:#F7FAF8;stroke-width:5;stroke-linejoin:round;paint-order:stroke}
]]></style>
</defs>
'''
def zi_g(ch, x, y, size, color='zi', bold=False, halo=False):
    """一个矢量汉字：<use> 引用单位轮廓 + 缩放/翻转。
    不叠加 halo：字区已在纹饰层留净空，无需白描边；也避免重复 class 属性。"""
    pfx = 'b' if bold else 'r'
    return ('<g transform="translate(%.2f,%.2f) scale(%.5f,-%.5f)">'
            '<use href="#%s_%d" class="%s"/></g>'
            % (x,y,size/1000,size/1000,pfx,ord(ch),color))

def in_word_zone(x, y, zones, pad=0):
    for (x0,y0,x1,y1) in zones:
        if x0-pad<=x<=x1+pad and y0-pad<=y<=y1+pad: return True
    return False

def meiping_svg():
    W,H = 2048,1024
    # 圆柱 UV：v=1 对应瓶口（SVG y=0），v=0 对应圈足（SVG y=1024）。
    # 最大腹径约在 v=0.71 → SVG y≈297，故把图景与题字都压在 y 140..740，
    # 让四段诗出现在瓶腹主视区，而不是被收分到胫部。
    Z=[]
    for k in range(4):
        bx=k*512
        Z.append((bx+318,432,bx+474,748))   # 主句列
        Z.append((bx+86,432,bx+176,704))    # 小注列
    o=['<rect class="bg" width="2048" height="1024"/>','<g class="s3">']
    # 上沿 / 下沿 回纹带
    for y in (30,986):
        for i in range(64):
            if in_word_zone(16+i*32,y,Z,0): continue
            o.append(leiwen(16+i*32,y,26,'lnp'))
    o.append('<path class="lnp" d="M0 62 Q256 44 512 62 T1024 62 T1536 62 T2048 62"/>')
    o.append('<path class="lnp" d="M0 962 Q256 980 512 962 T1024 962 T1536 962 T2048 962"/>')
    for i in range(16):
        o.append(scallop(64+i*128,118,44,'lnp'))
        o.append(scallop(64+i*128,880,38,'lnp'))
    # 云雷地纹：只铺图景区与下腹，字区完全净空；先铺地纹后画图景
    for row in range(7):
        y=150+row*42
        for col in range(32):
            x=col*64+(row%2)*32
            if y>420 or in_word_zone(x,y,Z,24): continue
            o.append(leiwen(x,y,44,'lnp'))
    for row in range(5):
        y=760+row*42
        for col in range(32):
            x=col*64+(row%2)*32
            if in_word_zone(x,y,Z,24): continue
            o.append(leiwen(x,y,44,'lnp'))
    # 缠枝主茎 + 四段旋心（图景区 y 150..420）
    for k in range(4):
        bx=k*512
        o.append(branch(bx-30,320,bx+530,300,'ln2',9))
        o.append(spiral(bx+250,245,150,1.70,k*0.7,'ln2',240))
        o.append(spiral(bx+90,392,70,1.30,k*1.1+1.2,'lnp',130))
        o.append(spiral(bx+430,396,66,1.25,k*0.9+0.4,'lnp',130))
        # 字区外圈极淡旋纹：枝绕字而不穿字
        o.append('<path class="lnp" d="M%.1f 440 q56 34 0 78 M%.1f 610 q-56 34 0 78"/>'
                 % (bx+300,bx+470))
    # 四段图景（山、日轮、桑梓、青山）
    o += [
      mountain(0,410,512,190,3,'ln'),
      '<path class="ln2" d="M50 410 Q170 356 250 402 T460 374"/>',
      '<path class="ink2" d="M350 374 q20-40 40 0Z"/>',
      '<path class="lnp" d="M370 374 v-34"/>',
      '<circle class="pale" cx="770" cy="196" r="62"/>',
      '<circle class="ln2" cx="770" cy="196" r="62" fill="none"/>',
      '<path class="ln2" d="M530 356 q120-56 240 0 t240 0"/>',
      '<path class="lnp" d="M530 396 q120-56 240 0 t240 0"/>',
      '<path class="ln" d="M1080 410 v-190 M1080 278 q-80-40 -116-104 M1080 310 q80-48 136-108"/>',
      '<path class="ln" d="M1400 410 v-176 M1400 288 q-72-40 -110-96 M1400 320 q72-42 128-104"/>',
      mountain(1536,410,512,196,4,'ln'),
    ]
    # 字区不空白：铺极淡影淡雷纹（lnpp），枝绕字而不穿字、又不回白贴片
    for row in range(8):
        y=440+row*40
        for col in range(24):
            x=col*88+(row%2)*44
            if in_word_zone(x,y,Z,0): o.append(leiwen(x,y,36,'lnpp'))
    # 云气隔带（图景与字区之间）
    o.append('<path class="lnp" d="M0 424 Q256 404 512 424 T1024 424 T1536 424 T2048 424"/>')
    o.append('<path class="lnp" d="M0 440 Q256 420 512 440 T1024 440 T1536 440 T2048 440"/>')
    o.append('</g>')
    return SVG_HEAD % glyph_defs(ALL_TEXT) + ''.join(o) + '\n</svg>\n'

def meiping_zi_svg():
    o=[]
    for k,ln in enumerate(MAOSHI['lines']):
        bx=k*512
        # 题头（矢量两字）
        for i,ch in enumerate(MAOSHI['marks'][k]):
            o.append(zi_g(ch,bx+400+i*36,152,30,'zi2'))
        # 主句竖排：7 字 × 36，落在 y 470..686（瓶腹主视区）
        s=''.join(ln)
        for i,ch in enumerate(s):
            o.append(zi_g(ch,bx+390,470+i*37,32,'zi'))
        # 章名小注
        for i,ch in enumerate(MAOSHI['names'][k]):
            o.append(zi_g(ch,bx+120,470+i*33,27,'zi3'))
        # 极小朱印
        o.append('<rect fill="#B33B2E" x="%.1f" y="712" width="30" height="30" rx="3"/>'%(bx+430))
        o.append(zi_g('润',bx+434,738,19,'ziR',bold=True))
    return SVG_HEAD_ZI % (glyph_defs(ALL_TEXT)+glyph_defs(ALL_TEXT,True)) + ''.join(o) + '\n</svg>\n'


mp_svg=meiping_svg(); mp_zi=meiping_zi_svg()
open(os.path.join(D,'梅瓶_矢量长卷.svg'),'w',encoding='utf-8').write(mp_svg)
open(os.path.join(D,'梅瓶_矢量诗字.svg'),'w',encoding='utf-8').write(mp_zi)
print('梅瓶 纹饰SVG',len(mp_svg)//1024,'KB | 字层SVG',len(mp_zi)//1024,'KB',
      '| path',mp_svg.count('<path'),'| 字 use',mp_zi.count('<use'))

# ------------------------------------------------------------
# 1b'. 妇好鸮尊：云雷地纹 + 三层花主纹 与 七章《长发》字层分离
# ------------------------------------------------------------
def taotie(cx,cy,s,cls='ln'):
    o=['<path class="%s" d="M%.1f %.1f Q%.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1f"/>'
       %(cls,cx-s,cy-s*0.2,cx-s*0.85,cy-s*0.85,cx-s*0.35,cy-s*0.6,cx-s*0.8,cy-s*1.15,cx-s*0.08,cy-s*0.8),
       '<path class="%s" d="M%.1f %.1f Q%.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1f"/>'
       %(cls,cx+s,cy-s*0.2,cx+s*0.85,cy-s*0.85,cx+s*0.35,cy-s*0.6,cx+s*0.8,cy-s*1.15,cx+s*0.08,cy-s*0.8)]
    for sg in (-1,1):
        ex,ey=cx+sg*s*0.46,cy-s*0.05
        o.append('<path class="%s" d="M%.1f %.1f h%.1f v%.1f h%.1f Z"/>'
                 %(cls,ex-s*0.20,ey-s*0.11,s*0.40,s*0.22,-s*0.40))
        o.append('<circle class="ink" cx="%.1f" cy="%.1f" r="%.1f"/>'%(ex,ey,s*0.075))
    o.append('<path class="%s" d="M%.1f %.1f v%.1f"/>'%(cls,cx,cy-s*0.75,s*1.35))
    o.append('<path class="%s" d="M%.1f %.1f q%.1f %.1f %.1f %.1f q%.1f %.1f %.1f %.1f"/>'
             %(cls,cx-s*0.42,cy+s*0.38,s*0.42,s*0.42,s*0.42,0,s*0.42,-s*0.42,s*0.42,0))
    return ''.join(o)

def cicada(cx,cy,s,cls='ln2'):
    d=('M%.1f %.1f Q%.1f %.1f %.1f %.1f Q%.1f %.1f %.1f %.1fZ'
       %(cx,cy-s,cx-s*0.55,cy-s*0.5,cx-s*0.5,cy+s*0.6,cx,cy+s,cx+s*0.5,cy+s*0.6))
    return ('<path class="%s" d="%s"/>'%(cls,d)+
            '<path class="%s" d="M%.1f %.1f v%.1f"/>'%(cls,cx,cy-s*0.7,s*1.5)+
            '<path class="%s" d="M%.1f %.1f q%.1f %.1f %.1f %.1f"/>'%(cls,cx-s*0.4,cy-s*0.2,s*0.4,s*0.3,s*0.4,-s*0.3))

def kui(cx,cy,s,cls='ln2'):
    d=('M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f'
       %(cx-s,cy,cx-s*0.5,cy-s*0.8,cx+s*0.5,cy+s*0.8,cx+s,cy,
         cx+s*0.7,cy-s*0.5,cx+s*0.3,cy-s*0.8,cx+s*0.15,cy-s*0.55))
    return '<path class="%s" d="%s"/>'%(cls,d)+spiral(cx-s,cy,s*0.35,1.1,0.6,cls,90)

def snake(cx,cy,s,cls='ln'):
    o=[spiral(cx,cy,s,1.85,0.3,cls,230)]
    for i in range(7):
        a=0.3+1.85*2*math.pi*(i/7);r=s*(1-0.8*(i/7))
        x,y=cx+r*math.cos(a),cy+r*math.sin(a)
        o.append('<path class="lnp" d="M%.1f %.1f l12 -9 l12 9 l-12 9Z"/>'%(x-12,y))
    return ''.join(o)

def yue(cx,cy,s,cls='ln'):
    d=('M%.1f %.1f L%.1f %.1f Q%.1f %.1f %.1f %.1f L%.1f %.1f Q%.1f %.1f %.1f %.1fZ'
       %(cx-s*0.45,cy-s,cx+s*0.45,cy-s,cx+s*0.95,cy,cx+s*0.62,cy+s*0.85,
         cx-s*0.62,cy+s*0.85,cx-s*0.95,cy,cx-s*0.45,cy-s))
    return ('<path class="%s" d="%s"/>'%(cls,d)+
            '<circle class="ink2" cx="%.1f" cy="%.1f" r="%.1f"/>'%(cx,cy-s*0.42,s*0.16)+
            '<path class="ln2" d="M%.1f %.1f v%.1f"/>'%(cx,cy-s*0.95,s*0.55))

def xiaozun_svg():
    W,H=2048,1024
    # 八格：七章《长发》 + 第八格「秉钺 · 妇好」专属图
    Z=[]
    for k in range(8):
        col,row=k%4,k//4
        bx,by=40+col*500,196+row*350
        Z.append((bx+12,by+44,bx+488,by+282))
    o=['<rect class="bg" width="2048" height="1024"/>','<g class="s3">']
    # ① 云雷地纹满铺 —— 字区严格净空（枝绕字而不穿字）
    for row in range(19):
        y=22+row*54
        for col in range(46):
            x=col*46+(row%2)*23
            if y>1000 or in_word_zone(x,y,Z,18): continue
            o.append(leiwen(x,y,40,'lnp'))
    # ② 三层花主纹：上沿饕餮 / 中隔带蝉夔 / 下沿盘蛇，均不压字
    o.append('<path class="ln2" d="M0 112 H2048 M0 470 H2048 M0 540 H2048 M0 896 H2048"/>')
    for i in range(4): o.append(taotie(256+i*512,58,50))
    for i in range(8):
        x=128+i*256
        o.append(cicada(x,506,24) if i%2==0 else kui(x,506,32))
    for i in range(2): o.append(snake(512+i*1024,952,80,'ln2'))
    # 第八格：青铜钺（呼应「有虔秉钺」与妇好墓四件铜钺）
    o.append(yue(1790,676,96))
    o.append('<circle class="lnp" cx="1790" cy="676" r="128" fill="none"/>')
    # 扉棱：面中 / 胸中各一条
    o.append('<path class="ln" d="M1024 118 V896" stroke-width="4"/>')
    o.append('</g>')
    return SVG_HEAD % glyph_defs(ALL_TEXT) + ''.join(o) + '\n</svg>\n'

def wrap_ju(lines, ncol=13):
    """按句读折行：遇「。」或满 ncol 字换行，避免标点孤行。"""
    out=[]
    for ln in lines:
        buf=''
        for ch in ln:
            buf+=ch
            if ch=='。' or len(buf)>=ncol:
                out.append(buf);buf=''
        if buf:out.append(buf)
    return out

def xiaozun_zi_svg():
    o=[]
    for k,lines in enumerate(CHANGFA['lines']):
        col,row=k%4,k//4
        bx,by=40+col*500,196+row*350
        hilite=(k==5)
        # 章名（矢量加粗字）
        for i,ch in enumerate(CHANGFA['names'][k]):
            o.append(zi_g(ch,bx+16+i*38,by+34,30,'ziR' if hilite else 'zi2',bold=True))
        # 章句：按句折行，矢量逐字
        fs=26
        for r,line in enumerate(wrap_ju(lines)):
            for i,ch in enumerate(line):
                xx=bx+16+i*fs*1.14
                yy=by+84+r*fs*1.48
                o.append(zi_g(ch,xx,yy,fs,'zi' if hilite else 'zi2',bold=hilite))
    # 第八格：钺与铭（与纹饰层的钺同格，铭文落在钺内）
    bx,by=1540,546
    for i,ch in enumerate('有虔秉钺'):
        o.append(zi_g(ch,bx+16+i*36,by+34,28,'ziR',bold=True))
    for i,ch in enumerate('妇好'):
        o.append(zi_g(ch,bx+206+i*46,by+150,40,'zi',bold=True))
    # 下沿「妇好」铭 + 题句
    for i,ch in enumerate('妇好'):
        o.append(zi_g(ch,1836+i*54,978,44,'zi',bold=True))
    for i,ch in enumerate(CHANGFA['key']):
        o.append(zi_g(ch,110+i*38,978,30,'ziR',bold=True))
    return SVG_HEAD_ZI % (glyph_defs(ALL_TEXT)+glyph_defs('秉钺之器钺者军权之象征'+ALL_TEXT,True)) + ''.join(o) + '\n</svg>\n'

xz_svg=xiaozun_svg(); xz_zi=xiaozun_zi_svg()
open(os.path.join(D,'鸮尊_矢量纹饰.svg'),'w',encoding='utf-8').write(xz_svg)
open(os.path.join(D,'鸮尊_矢量诗字.svg'),'w',encoding='utf-8').write(xz_zi)
print('鸮尊 纹饰SVG',len(xz_svg)//1024,'KB | 字层SVG',len(xz_zi)//1024,'KB',
      '| path',xz_svg.count('<path'),'| 字 use',xz_zi.count('<use'))


# ============================================================
# 2. 三维建模：OBJ + WebGL 网格
# ============================================================
def Mesh():
    return {'v':[], 'n':[], 'vt':[], 'f':[], 'tri':[], 'part':[]}

def add_quad(M, p00,p10,p11,p01, n, uv00,uv10,uv11,uv01, part):
    """把四边形拆两三角，同时写 OBJ 面与 WebGL flat 数组。"""
    b = len(M['v'])//3
    for p,u in [(p00,uv00),(p10,uv10),(p11,uv11),(p01,uv01)]:
        M['v'] += [round(float(p[0]),5),round(float(p[1]),5),round(float(p[2]),5)]
        M['n'] += [round(float(n[0]),4),round(float(n[1]),4),round(float(n[2]),4)]
        M['vt'] += [round(float(u[0]),5),round(float(u[1]),5)]
    M['f'].append((b+1,b+2,b+3)); M['f'].append((b+1,b+3,b+4))
    tris = [(p00,p10,p11),(p00,p11,p01)]
    for t in tris:
        for p in t:
            M['tri'] += [round(float(p[0]),5),round(float(p[1]),5),round(float(p[2]),5)]
            M['n'] += []  # 占位不用
        M['part'].append(part)

def add_tri(M, p0,p1,p2, part, uv0=(0,0),uv1=(1,0),uv2=(0,1)):
    b = len(M['v'])//3
    u = sum((p1[i]-p0[i])*(p2[i]-p0[i]) for i in range(3))
    e1 = [p1[i]-p0[i] for i in range(3)]; e2=[p2[i]-p0[i] for i in range(3)]
    nn = [e1[1]*e2[2]-e1[2]*e2[1], e1[2]*e2[0]-e1[0]*e2[2], e1[0]*e2[1]-e1[1]*e2[0]]
    L = math.sqrt(sum(x*x for x in nn)) or 1
    nn = [x/L for x in nn]
    for p,uv in [(p0,uv0),(p1,uv1),(p2,uv2)]:
        M['v'] += [round(float(p[0]),5),round(float(p[1]),5),round(float(p[2]),5)]
        M['n'] += [round(float(nn[0]),4),round(float(nn[1]),4),round(float(nn[2]),4)]
        M['vt'] += [round(float(uv[0]),5),round(float(uv[1]),5)]
    M['f'].append((b+1,b+2,b+3))
    for p in (p0,p1,p2):
        M['tri'] += [round(float(p[0]),5),round(float(p[1]),5),round(float(p[2]),5)]
    for p in (p0,p1,p2):
        M['tri_n'] = None
    M['part'].append(part); M['part'].append(part); M['part'].append(part)

def norm(v):
    L = math.sqrt(sum(x*x for x in v)) or 1
    return [x/L for x in v]

def ellipsoid(M, cx,cy,cz, rx,ry,rz, part, NU=32, NV=20, uv_u=(0,1), uv_v=(0,1)):
    """参数化椭球；UV 按经纬展开，可直接贴矢量纹饰。"""
    for j in range(NV):
        v0 = math.pi*j/NV; v1 = math.pi*(j+1)/NV
        for i in range(NU):
            u0 = 2*math.pi*i/NU; u1 = 2*math.pi*(i+1)/NU
            def P(u,v):
                return (cx+rx*math.sin(v)*math.cos(u), cy+ry*math.cos(v), cz+rz*math.sin(v)*math.sin(u))
            p00,p10,p11,p01 = P(u0,v0),P(u1,v0),P(u1,v1),P(u0,v1)
            a,b,c,d = uv_u[0]+(uv_u[1]-uv_u[0])*i/NU, uv_u[0]+(uv_u[1]-uv_u[0])*(i+1)/NU, None, None
            A=uv_v[0]+(uv_v[1]-uv_v[0])*(1-j/NV); B=uv_v[0]+(uv_v[1]-uv_v[0])*(1-(j+1)/NV)
            def N(p): return norm([(p[0]-cx)/(rx*rx),(p[1]-cy)/(ry*ry),(p[2]-cz)/(rz*rz)])
            # 直接写 flat 三角，法线用椭球解析法线
            for (p,u) in [(p00,(a,A)),(p10,(b,A)),(p11,(b,B)),(p01,(a,B))]:
                pass
            def flat(p0,p1,p2,uu0,uu1,uu2):
                for p,uu in [(p0,uu0),(p1,uu1),(p2,uu2)]:
                    n=N(p)
                    M['tri'] += [round(p[0],5),round(p[1],5),round(p[2],5)]
                    M['triN'] += [round(n[0],4),round(n[1],4),round(n[2],4)]
                    M['triUV'] += [round(uu[0],5),round(uu[1],5)]
                    M['triPart'].append(part)
                b0=len(M['v'])//3+1
                for p,uu in [(p0,uu0),(p1,uu1),(p2,uu2)]:
                    M['v'] += [round(p[0],5),round(p[1],5),round(p[2],5)]
                    M['n'] += [round(x,4) for x in N(p)]
                    M['vt'] += [round(uu[0],5),round(uu[1],5)]
                M['f'].append((b0,b0+1,b0+2))
            flat(p00,p10,p11,(a,A),(b,A),(b,B))
            flat(p00,p11,p01,(a,A),(b,B),(a,B))

def cone(M, base, tip, r0, r1, part, NU=20, rings=6):
    """圆台/锥：喙、冠、足、趾。"""
    axis = norm([tip[i]-base[i] for i in range(3)])
    up = [0,1,0] if abs(axis[1])<0.9 else [1,0,0]
    e1 = norm([axis[1]*up[2]-axis[2]*up[1], axis[2]*up[0]-axis[0]*up[2], axis[0]*up[1]-axis[1]*up[0]])
    e2 = [axis[1]*e1[2]-axis[2]*e1[1], axis[2]*e1[0]-axis[0]*e1[2], axis[0]*e1[1]-axis[1]*e1[0]]
    for j in range(rings):
        t0,t1 = j/rings,(j+1)/rings
        rA = r0+(r1-r0)*t0; rB = r0+(r1-r0)*t1
        cA = [base[i]+(tip[i]-base[i])*t0 for i in range(3)]
        cB = [base[i]+(tip[i]-base[i])*t1 for i in range(3)]
        for i in range(NU):
            a0,a1 = 2*math.pi*i/NU, 2*math.pi*(i+1)/NU
            def P(c,r,a): return [c[k]+r*(math.cos(a)*e1[k]+math.sin(a)*e2[k]) for k in range(3)]
            p00,p10,p11,p01=P(cA,rA,a0),P(cA,rA,a1),P(cB,rB,a1),P(cB,rB,a0)
            for p0,p1,p2 in [(p00,p10,p11),(p00,p11,p01)]:
                b0=len(M['v'])//3+1
                for p in (p0,p1,p2):
                    M['v'] += [round(p[0],5),round(p[1],5),round(p[2],5)]
                    M['n'] += [round(x,4) for x in norm([p[k]-cA[k] for k in range(3)])]
                    M['vt'] += [round(a0/(2*math.pi),5),round(t0,5)]
                M['f'].append((b0,b0+1,b0+2))
                for p in (p0,p1,p2):
                    M['tri'] += [round(p[0],5),round(p[1],5),round(p[2],5)]
                    M['triN'] += [round(x,4) for x in norm([p[k]-cA[k] for k in range(3)])]
                    M['triUV'] += [round(a0/(2*math.pi),5),round(t0,5)]
                    M['triPart'].append(part)

def patch(M, fn, NU, NV, part, uv_u=(0,1), uv_v=(0,1)):
    """一般参数曲面片：翅、尾、扉棱。"""
    for j in range(NV):
        for i in range(NU):
            u0,u1=i/NU,(i+1)/NU; v0,v1=j/NV,(j+1)/NV
            p00,p10,p11,p01=fn(u0,v0),fn(u1,v0),fn(u1,v1),fn(u0,v1)
            def U(u,v): return (uv_u[0]+(uv_u[1]-uv_u[0])*u, uv_v[0]+(uv_v[1]-uv_v[0])*v)
            for p0,p1,p2,uu in [(p00,p10,p11,(U(u0,v0),U(u1,v0),U(u1,v1))),
                                 (p00,p11,p01,(U(u0,v0),U(u1,v1),U(u0,v1)))]:
                b0=len(M['v'])//3+1
                for p,u in zip((p0,p1,p2),uu):
                    M['v'] += [round(p[0],5),round(p[1],5),round(p[2],5)]
                    M['n'] += [0,1,0]; M['vt'] += [round(u[0],5),round(u[1],5)]
                M['f'].append((b0,b0+1,b0+2))
                e1=[p1[k]-p0[k] for k in range(3)];e2=[p2[k]-p0[k] for k in range(3)]
                nn=norm([e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2],e1[0]*e2[1]-e1[1]*e2[0]])
                for p,u in zip((p0,p1,p2),uu):
                    M['tri'] += [round(p[0],5),round(p[1],5),round(p[2],5)]
                    M['triN'] += [round(x,4) for x in nn]
                    M['triUV'] += [round(u[0],5),round(u[1],5)]
                    M['triPart'].append(part)
                # 修正 OBJ 法线
                for q in range(3): M['n'][(b0-1+q)*3:(b0-1+q)*3+3] = [round(x,4) for x in nn]

def newMesh():
    return {'v':[],'n':[],'vt':[],'f':[],'tri':[],'triN':[],'triUV':[],'triPart':[]}


# ------------------------------------------------------------
# v7 模型细节基元：通用四边形写入 / 扫掠圆管 / 有厚度薄壳
# ------------------------------------------------------------
def _q(M, p00,p10,p11,p01, part, u00,u10,u11,u01):
    """写两三角 + flat 数组；法线由几何叉积给出。"""
    for p0,p1,p2,us in [(p00,p10,p11,(u00,u10,u11)),(p00,p11,p01,(u00,u11,u01))]:
        e1=[p1[k]-p0[k] for k in range(3)]; e2=[p2[k]-p0[k] for k in range(3)]
        nn=norm([e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2],e1[0]*e2[1]-e1[1]*e2[0]])
        b0=len(M['v'])//3+1
        for p,u in zip((p0,p1,p2),us):
            M['v'] += [round(float(p[0]),5),round(float(p[1]),5),round(float(p[2]),5)]
            M['n'] += [round(x,4) for x in nn]
            M['vt'] += [round(float(u[0]),5),round(float(u[1]),5)]
        M['f'].append((b0,b0+1,b0+2))
        for p,u in zip((p0,p1,p2),us):
            M['tri'] += [round(float(p[0]),5),round(float(p[1]),5),round(float(p[2]),5)]
            M['triN'] += [round(x,4) for x in nn]
            M['triUV'] += [round(float(u[0]),5),round(float(u[1]),5)]
            M['triPart'].append(part)

def tube(M, pts, radii, part, NU=7, uv_u=(0.06,0.18), uv_v=(0.44,0.60)):
    """沿折线路径扫掠圆管：夔龙、盘蛇、龙卷尾、冠羽、四趾。"""
    n=len(pts); frames=[]
    for i in range(n):
        a,b=pts[max(0,i-1)],pts[min(n-1,i+1)]
        t=norm([b[k]-a[k] for k in range(3)])
        up=[0,1,0] if abs(t[1])<0.9 else [1,0,0]
        e1=norm([t[1]*up[2]-t[2]*up[1],t[2]*up[0]-t[0]*up[2],t[0]*up[1]-t[1]*up[0]])
        e2=[t[1]*e1[2]-t[2]*e1[1],t[2]*e1[0]-t[0]*e1[2],t[0]*e1[1]-t[1]*e1[0]]
        frames.append((t,e1,e2))
    def ring(i,a):
        c,e1,e2,r=pts[i],frames[i][1],frames[i][2],radii[i]
        return [c[k]+r*(math.cos(a)*e1[k]+math.sin(a)*e2[k]) for k in range(3)]
    for i in range(n-1):
        for j in range(NU):
            a0,a1=2*math.pi*j/NU,2*math.pi*(j+1)/NU
            p00,p10,p11,p01=ring(i,a0),ring(i,a1),ring(i+1,a1),ring(i+1,a0)
            uu0,uu1=uv_u[0]+(uv_u[1]-uv_u[0])*j/NU,uv_u[0]+(uv_u[1]-uv_u[0])*(j+1)/NU
            vv0,vv1=uv_v[0]+(uv_v[1]-uv_v[0])*i/(n-1),uv_v[0]+(uv_v[1]-uv_v[0])*(i+1)/(n-1)
            _q(M,p00,p10,p11,p01,part,(uu0,vv0),(uu1,vv0),(uu1,vv1),(uu0,vv1))

def shell(M, fn, NU, NV, part, thick=0.030, uv_u=(0,1), uv_v=(0,1)):
    """把单面参数片变成有厚度的薄壳：正反两层 + 四边封口，消除侧看平板。"""
    def NRM(u,v):
        h=1e-3
        du=[fn(min(1,u+h),v)[k]-fn(max(0,u-h),v)[k] for k in range(3)]
        dv=[fn(u,min(1,v+h))[k]-fn(u,max(0,v-h))[k] for k in range(3)]
        return norm([du[1]*dv[2]-du[2]*dv[1],du[2]*dv[0]-du[0]*dv[2],du[0]*dv[1]-du[1]*dv[0]])
    def F(u,v,s):
        p=fn(u,v);n=NRM(u,v)
        return [p[k]-s*thick*n[k] for k in range(3)]
    def U(u,v): return (uv_u[0]+(uv_u[1]-uv_u[0])*u, uv_v[0]+(uv_v[1]-uv_v[0])*v)
    for j in range(NV):
        for i in range(NU):
            u0,u1=i/NU,(i+1)/NU; v0,v1=j/NV,(j+1)/NV
            _q(M,fn(u0,v0),fn(u1,v0),fn(u1,v1),fn(u0,v1),part,
               U(u0,v0),U(u1,v0),U(u1,v1),U(u0,v1))
            # 背面绕序反转，法线自动取反
            _q(M,F(u0,v1,1),F(u1,v1,1),F(u1,v0,1),F(u0,v0,1),part,
               U(u0,v1),U(u1,v1),U(u1,v0),U(u0,v0))
    D=(0.05,0.12)
    for i in range(NU):
        u0,u1=i/NU,(i+1)/NU
        _q(M,fn(u0,0),fn(u1,0),F(u1,0,1),F(u0,0,1),part,D,D,D,D)
        _q(M,F(u0,1,1),F(u1,1,1),fn(u1,1),fn(u0,1),part,D,D,D,D)
    for j in range(NV):
        v0,v1=j/NV,(j+1)/NV
        _q(M,fn(0,v0),fn(0,v1),F(0,v1,1),F(0,v0,1),part,D,D,D,D)
        _q(M,F(1,v0,1),F(1,v1,1),fn(1,v1),fn(1,v0),part,D,D,D,D)

def write_obj(M, path, name):
    L = ['# %s · 矢量诗器参数化三维模型'%name,
         '# 生成：矢量诗器_资产生成.py ｜ 单位：归一化建模坐标','o %s'%name]
    for i in range(0,len(M['v']),3):
        L.append('v %.5f %.5f %.5f'%(M['v'][i],M['v'][i+1],M['v'][i+2]))
    for i in range(0,len(M['n']),3):
        L.append('vn %.4f %.4f %.4f'%(M['n'][i],M['n'][i+1],M['n'][i+2]))
    for i in range(0,len(M['vt']),2):
        L.append('vt %.5f %.5f'%(M['vt'][i],M['vt'][i+1]))
    # v7：按 part 写 g 分组，Blender 里可逐部件选择/赋材质
    fp=[M['triPart'][i*3] for i in range(len(M['f']))]
    order=sorted(range(len(M['f'])),key=lambda i:fp[i])
    last=None
    for i in order:
        if fp[i]!=last:
            L.append('g part_%02d'%fp[i]); last=fp[i]
        a,b,c=M['f'][i]
        L.append('f %d/%d/%d %d/%d/%d %d/%d/%d'%(a,a,a,b,b,b,c,c,c))
    open(path,'w',encoding='utf-8').write('\n'.join(L)+'\n')
    return len(M['v'])//3, len(M['f'])

# --- 2a 梅瓶：lathe 48 段 × PROFILE ---
PROFILE=[[-2.34,0.58],[-2.26,0.66],[-2.16,0.67],[-1.96,0.70],[-1.60,0.78],
 [-1.20,0.92],[-0.80,1.10],[-0.40,1.28],[0.00,1.42],[0.30,1.49],
 [0.50,1.47],[0.68,1.38],[0.84,1.16],[0.96,0.86],[1.04,0.55],
 [1.12,0.43],[1.24,0.41],[1.30,0.47],[1.35,0.50],[1.38,0.44]]
def R(y):
    if y<=PROFILE[0][0]:return PROFILE[0][1]
    if y>=PROFILE[-1][0]:return PROFILE[-1][1]
    for a,b in zip(PROFILE,PROFILE[1:]):
        if a[0]<=y<=b[0]:
            t=(y-a[0])/(b[0]-a[0]);return a[1]+(b[1]-a[1])*t
    return 1.0
M1=newMesh(); SEG=48
Y_BOT,Y_TOP=PROFILE[0][0],PROFILE[-1][0];YS=Y_TOP-Y_BOT
for j,(a,b) in enumerate(zip(PROFILE,PROFILE[1:])):
    y0,y1=a[0],b[0];v0=(y0-Y_BOT)/YS;v1=(y1-Y_BOT)/YS
    dr=(b[1]-a[1])/(y1-y0) if y1!=y0 else 0
    for i in range(SEG):
        t0,t1=2*math.pi*i/SEG,2*math.pi*(i+1)/SEG
        u0,u1=i/SEG,(i+1)/SEG
        def P(t,y): return (R(y)*math.sin(t),y,R(y)*math.cos(t))
        p00,p10,p11,p01=P(t0,y0),P(t1,y0),P(t1,y1),P(t0,y1)
        for p0,p1,p2,uu in [(p00,p10,p11,((u0,v0),(u1,v0),(u1,v1))),
                             (p00,p11,p01,((u0,v0),(u1,v1),(u0,v1)))]:
            b0=len(M1['v'])//3+1
            for p,u in zip((p0,p1,p2),uu):
                n=norm([math.sin((p[0] and math.atan2(p[0],p[2])) or 0), -dr, math.cos((math.atan2(p[0],p[2]) or 0))])
                # 用径向法线更稳
                rad=math.sqrt(p[0]**2+p[2]**2) or 1
                n=norm([p[0]/rad, -dr, p[2]/rad])
                M1['v'] += [round(p[0],5),round(p[1],5),round(p[2],5)]
                M1['n'] += [round(x,4) for x in n]; M1['vt'] += [round(u[0],5),round(u[1],5)]
            M1['f'].append((b0,b0+1,b0+2))
            for p,u in zip((p0,p1,p2),uu):
                rad=math.sqrt(p[0]**2+p[2]**2) or 1
                nn=norm([p[0]/rad,-dr,p[2]/rad])
                M1['tri'] += [round(p[0],5),round(p[1],5),round(p[2],5)]
                M1['triN'] += [round(x,4) for x in nn]
                M1['triUV'] += [round(u[0],5),round(u[1],5)]
                M1['triPart'].append(0)
# 口盖与底盖
for y,r,part in [(Y_TOP,R(Y_TOP),0),(Y_BOT,R(Y_BOT),0)]:
    for i in range(SEG):
        t0,t1=2*math.pi*i/SEG,2*math.pi*(i+1)/SEG
        p0=(0,y,0);p1=(r*math.sin(t1),y,r*math.cos(t1));p2=(r*math.sin(t0),y,r*math.cos(t0))
        b0=len(M1['v'])//3+1
        for p in (p0,p1,p2):
            M1['v'] += [round(p[0],5),round(p[1],5),round(p[2],5)]
            M1['n'] += [0,1 if y>0 else -1,0]; M1['vt'] += [0,0]
            M1['tri'] += [round(p[0],5),round(p[1],5),round(p[2],5)]
            M1['triN'] += [0,1 if y>0 else -1,0]; M1['triUV'] += [0,0]; M1['triPart'].append(0)
        M1['f'].append((b0,b0+1,b0+2))
v1,f1=write_obj(M1,os.path.join(D,'梅瓶_模型.obj'),'梅瓶_lathe48')
print('梅瓶 OBJ',v1,'顶点',f1,'面 | tri',len(M1['tri'])//9)

# --- 2b 妇好鸮尊：参数化拼体（v7 模型细节精进，据国博/河南博物院著录） ---
M2=newMesh()

# ── A. 躯干与过渡：补颈部、胸略凸前 ──────────────────────────────
ellipsoid(M2, 0,0.12,0, 0.64,0.94,0.70, 0, NU=36,NV=22)          # 深腹躯干
ellipsoid(M2, 0,0.62,0.02, 0.44,0.34,0.43, 0, NU=24,NV=12)        # 颈过渡（原来头/身直接相交）
ellipsoid(M2, 0,0.34,0.30, 0.42,0.42,0.20, 0, NU=24,NV=12)        # 胸略凸前
# 头（微扬）
ellipsoid(M2, 0,1.02,0.10, 0.50,0.44,0.46, 1, NU=32,NV=20)

# ── B. 歧冠高耸：主冠 + 分叉羽翎（part10） ────────────────────────
for sg in (-1,1):
    cone(M2, [sg*0.26,1.34,0.06], [sg*0.40,1.92,0.02], 0.14,0.015, 1, NU=16,rings=6)
    for k in range(2):                                            # 冠面外侧羽翎纹（收敛，不做刺猬）
        y0=1.44+k*0.18
        pts=[[sg*(0.27+0.02*k),y0,0.05],
             [sg*(0.32+0.02*k),y0+0.08,0.02],
             [sg*(0.37+0.01*k),y0+0.16,-0.01],
             [sg*(0.39+0.01*k),y0+0.21,-0.03]]
        tube(M2,pts,[0.013,0.012,0.009,0.003],10,NU=6)

# ── C. 鸮首五官：小耳(9) / 臣字目眶(11) / 钩喙 / 蝉纹(12) ─────────
for sg in (-1,1):
    cone(M2,[sg*0.42,1.22,0.04],[sg*0.50,1.40,-0.02],0.072,0.010,9,NU=12,rings=4)  # 小耳
    # 臣字目：矩形眶 + 圆瞳（著录「臣」字状目）
    ex,ez=sg*0.27,0.45
    frame=[[ex-0.15,1.10-0.11,ez],[ex+0.15,1.10-0.11,ez],
           [ex+0.15,1.10+0.11,ez],[ex-0.15,1.10+0.11,ez],[ex-0.15,1.10-0.11,ez]]
    tube(M2,frame,[0.022]*5,11,NU=6)
    tube(M2,[[ex-0.15,1.10,ez],[ex+0.15,1.10,ez]],[0.014,0.014],11,NU=6)  # 臣字中横
    ellipsoid(M2, sg*0.27,1.10,0.42, 0.15,0.13,0.05, 2, NU=20,NV=12)
    ellipsoid(M2, sg*0.27,1.10,0.47, 0.065,0.065,0.03, 3, NU=16,NV=10)
# 钩喙（尖喙内钩）
cone(M2, [0,0.94,0.52],[0,0.80,0.86], 0.20,0.02, 2, NU=18,rings=6)
# 喙表蝉纹 + 胸前大蝉（浅浮雕，暗金错光）
for (cz,cy,s) in [(0.62,0.90,0.10),(0.66,0.32,0.20)]:
    tube(M2,[[0,cy+s,cz],[ -s*0.55,cy+s*0.4,cz],[ -s*0.48,cy-s*0.7,cz],
             [0,cy-s,cz],[ s*0.48,cy-s*0.7,cz],[ s*0.55,cy+s*0.4,cz],[0,cy+s,cz]],
         [0.016,0.016,0.016,0.016,0.016,0.016,0.016],12,NU=6)
    tube(M2,[[0,cy+s*0.8,cz],[0,cy-s*0.8,cz]],[0.013,0.013],12,NU=6)

# ── D. 颈两侧一身两头怪夔（part13） ────────────────────────────────
for sg in (-1,1):
    pts=[[sg*0.34,0.86,0.26],[sg*0.42,0.74,0.34],[sg*0.46,0.58,0.38],
         [sg*0.43,0.44,0.36],[sg*0.36,0.36,0.30]]
    tube(M2,pts,[0.030,0.034,0.032,0.026,0.012],13,NU=7)

# ── E. 双翅并拢：改为有厚度薄壳，前端盘曲长蛇(14) + 菱形纹 ─────────
for sg in (-1,1):
    def wing(u,v,sg=sg):
        x = sg*(0.50 + 0.13*math.sin(math.pi*u) - 0.03*v)
        y = 0.72 - 1.28*v
        z = -0.36 + 0.78*u
        return (x,y,z)
    shell(M2, wing, 14, 16, 4, thick=0.030, uv_u=(0.08,0.42), uv_v=(0.30,0.86))
    # 翼前端盘蛇：三角头 + 螺旋身
    cx,cy,cz = sg*0.49, 0.44, 0.10
    sp=[]
    for i in range(13):
        t=i/12; ang=0.25+2.15*2*math.pi*t; r=0.150*(1-0.72*t)
        sp.append([cx+sg*r*math.cos(ang), cy+r*math.sin(ang)*0.85, cz+0.055*t])
    tube(M2,sp,[0.042]+[0.034*(1-0.55*i/12) for i in range(1,13)],14,NU=7)
    # 蛇身菱形纹不再用平面片（侧面会飘），改由贴图承担；几何只保留盘曲蛇身

# ── F. 宽尾下垂（第三支点）：薄壳 + 尾部飞翔鸱鸮(17) ────────────────
def tail(u,v): return ((u-0.5)*0.72*(1-0.32*v), -0.62-0.74*v, -0.58-0.16*v)
shell(M2, tail, 16, 12, 5, thick=0.032, uv_u=(0.55,0.95), uv_v=(0.05,0.30))
ellipsoid(M2,0,-1.02,-0.70,0.13,0.10,0.07,17,NU=16,NV=10)      # 鸱鸮身
for sg in (-1,1):                                                  # 两翼平展
    def owlwing(u,v,sg=sg): return (sg*(0.10+0.22*u), -1.00-0.03*v, -0.70+0.09*v-0.05*u)
    shell(M2,owlwing,5,3,17,thick=0.008)

# ── G. 两足粗壮 + 四趾抓地（弯曲趾，part6） ─────────────────────────
for sg in (-1,1):
    x=sg*0.30
    cone(M2,[x,-0.62,0.12],[x,-1.38,0.12], 0.19,0.20, 6, NU=18,rings=8)
    ellipsoid(M2,x,-1.38,0.12,0.21,0.10,0.21,6,NU=16,NV=8)     # 踝关节
    for k in range(4):                                            # 四趾弯曲抓地、带爪尖
        a=-0.55+k*0.36
        dx,dz=0.26*math.cos(a),0.30*math.sin(a)
        tube(M2,[[x,-1.40,0.12],[x+dx*0.50,-1.46,0.12+dz*0.50],
                 [x+dx,-1.50,0.12+dz],[x+dx*1.05,-1.535,0.12+dz*1.10]],
             [0.082,0.062,0.040,0.012],6,NU=8)

# ── H. 颈后半环形兽首鋬(7) + 鋬端兽首(15) ──────────────────────────
for i in range(24):
    a0=-0.15+math.pi*1.25*i/24; a1=-0.15+math.pi*1.25*(i+1)/24
    r=0.40
    def AP(a,t):
        return (r*math.sin(a)*(1+0.10*t), 0.78+r*math.cos(a)*0.55, -0.62-0.16*math.cos(a))
    p00,p10,p11,p01=AP(a0,0),AP(a1,0),AP(a1,1),AP(a0,1)
    # v7：给鋬一个落在母本云雷暗区的连续 UV，不再全 0 采样到贴图角
    def AU(a,t): return (0.06+0.10*(a+0.15)/(math.pi*1.25), 0.46+0.10*t)
    _q(M2,p00,p10,p11,p01,7,AU(a0,0),AU(a1,0),AU(a1,1),AU(a0,1))
ellipsoid(M2,0,0.60,-0.79,0.13,0.12,0.11,15,NU=16,NV=10)        # 兽首
for sg in (-1,1):
    cone(M2,[sg*0.08,0.68,-0.80],[sg*0.13,0.84,-0.84],0.045,0.006,15,NU=10,rings=3)

# ── I. 脑后四分之一圆盖 + 立鸟（歧冠） + 龙（拱身卷尾，16） ─────────
ellipsoid(M2,0,1.40,-0.30,0.40,0.20,0.30,1,NU=22,NV=12)
cone(M2,[0,1.56,-0.30],[0,1.86,-0.30],0.10,0.03,2,NU=12,rings=4)   # 立鸟身
cone(M2,[0,1.84,-0.22],[0,1.80,-0.06],0.045,0.008,2,NU=10,rings=3) # 尖喙
for sg in (-1,1):                                                     # 立鸟歧冠
    tube(M2,[[sg*0.03,1.86,-0.30],[sg*0.07,1.93,-0.32],[sg*0.09,1.98,-0.33]],
         [0.020,0.014,0.004],16,NU=6)
cone(M2,[0,1.56,-0.52],[0,1.80,-0.62],0.09,0.02,1,NU=12,rings=5)   # 龙拱身
sp2=[]                                                                # 龙卷尾
for i in range(10):
    t=i/9; ang=2.6*math.pi*t; rr=0.13*(1-0.65*t)
    sp2.append([0.08+rr*math.cos(ang), 1.78+0.10*t, -0.62+rr*math.sin(ang)])
tube(M2,sp2,[0.036*(1-0.55*i/9) for i in range(10)],16,NU=6)

# ── J. 面中与胸前扉棱（part8，两段） ───────────────────────────────
for z0 in (0.48,0.62):
    patch(M2, lambda u,v,z0=z0: ((u-0.5)*0.055, 1.36-1.9*v, z0+0.02*math.sin(math.pi*v)),
          3, 18, 8, (0.46,0.54),(0.15,0.88))

v2,f2=write_obj(M2,os.path.join(D,'妇好鸮尊_模型.obj'),'妇好鸮尊_参数化拼体')
print('鸮尊 OBJ',v2,'顶点',f2,'面 | tri',len(M2['tri'])//9)

# WebGL 网格数据（扁平数组，按 part 分组上色）
def pack(M):
    return {'pos':[round(x,4) for x in M['tri']],
            'nrm':[round(x,4) for x in M['triN']],
            'uv':[round(x,4) for x in M['triUV']],
            'part':M['triPart'],
            'verts':len(M['tri'])//9*3,
            'faces':len(M['f'])}
grid={'meiping':pack(M1),'xiaozun':pack(M2)}
open(os.path.join(D,'矢量诗器_网格.json'),'w',encoding='utf-8').write(json.dumps(grid,separators=(',',':')))
print('网格 JSON MB',round(os.path.getsize(os.path.join(D,'矢量诗器_网格.json'))/1024/1024,2))
print('全部资产生成完毕 →',D)

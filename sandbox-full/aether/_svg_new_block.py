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

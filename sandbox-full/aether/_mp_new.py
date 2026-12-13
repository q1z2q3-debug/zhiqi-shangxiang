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

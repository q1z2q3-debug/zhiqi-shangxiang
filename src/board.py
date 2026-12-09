# -*- coding: utf-8 -*-
import os, glob, json
from PIL import Image, ImageDraw, ImageFont, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DATA = os.path.join(REPO, 'data', 'pressure')
FIG = os.path.join(REPO, 'figures')
FP = '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
def ft(s):
    try: return ImageFont.truetype(FP, s)
    except Exception: return ImageFont.load_default()
BG, INK, BLUE, RED, GREEN = '#EDE7D6', '#2B2620', '#2A5490', '#B33B2E', '#4B7A3A'
f30, f18, f14, f13 = ft(30), ft(18), ft(14), ft(13)

cards = [
 ('P1_八方梅瓶','八方梅瓶 · 多棱角','判「梅瓶」：形比例对，8 个棱面全失','#B33B2E'),
 ('P2_六方瓶','六方瓶 · 多棱角','判「未归类型」f_max 0.520','#B33B2E'),
 ('P3_六方瓶2','六方瓶 · 多棱角','判「未归类型」f_max 0.600','#B33B2E'),
 ('P4_葫芦瓶','葫芦瓶 · 双鼓曲线','误判「玉壶春式」，但 r(f) 双鼓保住了','#B8860B'),
 ('P5_葫芦瓶2','葫芦瓶 · 双鼓曲线','判「未归类型」f_max 0.760','#B8860B'),
 ('P6_展柜瓶','展柜实拍 · 背景复杂','判「未归类型」f_max 0.680','#4B7A3A'),
]
W, H = 1560, 1290
c = Image.new('RGB',(W,H),BG); d = ImageDraw.Draw(c)
d.text((24,6),'复杂器形压力测试 · 六张全跑通，但结果分层',font=f30,fill=INK)
d.text((24,48),'同一套适配器，只换参考图：5 组 GrabCut 打分 → 自动判型 → r(f) → 展开 → 网格 → 三视线描稿',font=f14,fill=RED)
d.line((24,76,1536,76),fill=BLUE,width=2)

CW, CH, ROW = 500, 300, 372
for idx,(key,lab,note,col) in enumerate(cards):
    col_i, row_i = idx%3, idx//3
    x = 24 + col_i*512; y = 86 + row_i*ROW
    p = os.path.join(FIG,'diagnostics',key+'.jpg')
    if os.path.exists(p):
        im = ImageOps.contain(Image.open(p).convert('RGB'),(CW,CH),Image.LANCZOS)
        c.paste(im,(x+(CW-im.width)//2,y+(CH-im.height)//2))
    d.rectangle((x,y,x+CW-1,y+CH-1),outline='#9A8F79',width=1)
    d.text((x+2,y+CH+6),lab,font=f18,fill=col)
    num = ''
    jp = os.path.join(DATA,key+'.json')
    if os.path.exists(jp):
        dg = json.load(open(jp,encoding='utf-8'))['diag']
        num = '  f %.3f · H/宽 %.3f · 得分 %.2f' % (dg['fmax'],dg['H_over_W'],dg['score'])
    d.text((x+2,y+CH+30),note+num,font=f13,fill=INK)
d.line((24,830,1536,830),fill='#BBB09A',width=1)

# 结论区：左文字 / 右横截面缩略
d.text((24,838),'结论分三类',font=f30,fill=INK)
rows = [
 ('A 旋转体 · 复杂曲线','表现较好','r(f) 是单值函数，26 点就能保住葫芦的双鼓与收腰（P4 曲线可见两峰），弧长 UV 贴合，网格不退化。'
  '短板：判型器只有单峰规则 → P4 误判玉壶春；打分先验偏 f≈0.36，极端器形得分掉到 6.9。属可修。',GREEN),
 ('B 多棱角 · 非旋转体','结构性失效','纵向母线 r(f) 仍近似正确，错的是横截面：逐行左右边界只给「外接半径」，8 个平面、棱线、折角全失 → 圆瓶；俯视画成同心圆；'
  '径向连续法线使 cel 光照下没有整片同亮度棱面。外接圆在棱面中心高估 7.61%（八棱）/ 13.40%（六棱），'
  '纹样按圆柱 sin 反投影在棱附近压缩同样比例。',RED),
 ('C 带附件（耳/系/流/把/盖）','不在表达域','lathe 只能表示旋转体，附件直接丢失；带盖器会把盖算进口部，使 r_mouth 异常。'
  '需放弃 lathe，改多视图广义曲面重建并把附件单独建模。',RED),
 ('跨器形通病','白竖带','镜像补全把「侧缘渐隐」复制两次，在满铺海水纹、深青腰带上会显出一条白色竖带（P1/P4 展开图中间）。'
  '第一张缠枝莲不明显，只因原图本就留白。',BLUE),
]
y = 880
for a,b,bb,col in rows:
    d.text((24,y),'· '+a,font=f18,fill=col)
    d.text((250,y),b,font=f18,fill=RED if col==RED else col)
    # 自动折行
    txt = bb; line=''; yy = y+26
    for ch in txt:
        line += ch
        if len(line) >= 62:
            d.text((24,yy),line,font=f13,fill=INK); yy += 19; line=''
    if line: d.text((24,yy),line,font=f13,fill=INK); yy += 19
    y = yy + 12

sec = Image.open(os.path.join(FIG,'棱角原型_横截面对比.png')).convert('RGB')
sec = ImageOps.contain(sec,(620,250),Image.LANCZOS)
c.paste(sec,(920,880))
d.text((920,858),'棱角原型已验证几何层：正 n 边形横截面 / 面恒定法线 / UV 按面分区',font=f13,fill=BLUE)
d.text((24,1232),'如实边界：单张正面照无法可靠推断棱数 n，原型里的 n 是人工给定；棱数自动检测需俯视图或棱线先验。全部为数字转译，不作断代依据。',font=f13,fill=RED)
out = os.path.join(FIG,'复杂器形_压力测试对照板.png')
c.save(out); print('对照板',os.path.getsize(out)//1024,'KB',out)

# -*- coding: utf-8 -*-
"""第 30 韵「十五咸」——按系列总目原话「配图走 Pillow 分层作画」做的精确版样板。
与本套前 29 张 AI 气韵稿不同源：这一张文字、朱点、印章全部按像素定位，可直接内嵌课页。
"""
from PIL import Image, ImageDraw, ImageFont
import random, math, os

random.seed(1503)
W,H = 1328,1776
PAPER=(245,241,230); INK=(43,38,32); RED=(179,59,46); FADE=(120,112,98)
FP='/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
f_seal=ImageFont.truetype(FP,34)
f_lab =ImageFont.truetype(FP,25)
f_note=ImageFont.truetype(FP,21)

img=Image.new('RGB',(W,H),PAPER)
d=ImageDraw.Draw(img)
# 纸纹：极淡噪点 + 四边微毛
for _ in range(26000):
    x=random.randrange(W); y=random.randrange(H)
    if random.random()<0.55:
        img.putpixel((x,y),(238,233,219))
for _ in range(1600):
    x=random.choice([random.randrange(0,10),random.randrange(W-10,W)])
    y=random.randrange(H); img.putpixel((x,y),(226,218,200))
d=ImageDraw.Draw(img)

def inkline(pts,width=3,color=INK,jitter=0.7):
    p=[]
    for (x,y) in pts:
        p.append((x+random.uniform(-jitter,jitter),y+random.uniform(-jitter,jitter)))
    d.line(p,fill=color,width=width,joint='curve')

def wash(cx,cy,rx,ry,n=90,alpha=0.10):
    """淡墨晕染：散点"""
    for _ in range(n):
        a=random.uniform(0,2*math.pi); rr=math.sqrt(random.random())
        x=cx+math.cos(a)*rx*rr; y=cy+math.sin(a)*ry*rr
        if 0<=x<W and 0<=y<H:
            c=img.getpixel((int(x),int(y)))
            img.putpixel((int(x),int(y)),tuple(int(c[i]*(1-alpha)+FADE[i]*alpha) for i in range(3)))

def cup(cx,cy,scale,muddy=False):
    s=scale
    inkline([(cx-38*s,cy-26*s),(cx+38*s,cy-26*s),(cx+30*s,cy+30*s),(cx-30*s,cy+30*s),(cx-38*s,cy-26*s)],3)
    inkline([(cx-30*s,cy-4*s),(cx+30*s,cy-4*s)],2)
    if muddy:
        for _ in range(16):
            x=cx+random.uniform(-26*s,26*s); y=cy+random.uniform(-2*s,26*s)
            d.ellipse((x-1.5,y-1.5,x+1.5,y+1.5),fill=FADE)
    else:
        inkline([(cx-26*s,cy+14*s),(cx+26*s,cy+14*s)],2,color=(150,143,128))

def dish(cx,cy,s,marks):
    inkline([(cx-40*s,cy+12*s),(cx+40*s,cy+12*s),(cx+30*s,cy+26*s),(cx-30*s,cy+26*s),(cx-40*s,cy+12*s)],3)
    for i in range(marks):
        x=cx-24*s+i*16*s
        inkline([(x,cy-6*s),(x,cy+8*s)],2)

def hat(cx,cy,s):
    inkline([(cx-52*s,cy+16*s),(cx,cy-34*s),(cx+52*s,cy+16*s),(cx-52*s,cy+16*s)],3)
    inkline([(cx,cy-34*s),(cx,cy-46*s)],2)

def straw_cloak(cx,cy,s):
    inkline([(cx-34*s,cy-30*s),(cx+34*s,cy-30*s),(cx+46*s,cy+40*s),(cx-46*s,cy+40*s),(cx-34*s,cy-30*s)],3)
    for i in range(9):
        x=cx-40*s+i*10*s
        inkline([(x,cy-24*s),(x+random.uniform(-6,6)*s,cy+38*s)],1,color=FADE)

def moon(cx,cy,r):
    d.arc((cx-r,cy-r,cx+r,cy+r),35,315,fill=INK,width=3)
    d.arc((cx-r+8,cy-r,cx+r-8,cy+r),35,315,fill=(150,143,128),width=2)

def sail(cx,cy,s):
    inkline([(cx,cy-58*s),(cx,cy+34*s),(cx+42*s,cy+34*s),(cx,cy-58*s)],3)
    inkline([(cx-30*s,cy+40*s),(cx+52*s,cy+40*s)],3)

def bird(cx,cy,s,kind='yan'):
    if kind=='ying':
        inkline([(cx-30*s,cy),(cx-6*s,cy-14*s),(cx+16*s,cy-8*s),(cx+32*s,cy+2*s)],3)
        inkline([(cx-4*s,cy-10*s),(cx+2*s,cy+12*s)],2)
        d.ellipse((cx+10*s,cy-12*s,cx+13*s,cy-9*s),fill=INK)
    else:
        inkline([(cx-34*s,cy-16*s),(cx,cy),(cx+34*s,cy-16*s)],3)
        inkline([(cx,cy),(cx,cy+20*s)],2)
        inkline([(cx,cy+20*s),(cx-10*s,cy+30*s)],2)
        inkline([(cx,cy+20*s),(cx+10*s,cy+30*s)],2)

def willow(cx,cy,s):
    inkline([(cx,cy-52*s),(cx,cy+44*s)],3)
    for i in range(6):
        ex=cx+(i-2.5)*16*s
        inkline([(cx,cy-40*s),(ex,cy-6*s),(ex+random.uniform(-6,6)*s,cy+40*s)],2)

def pine(cx,cy,s):
    inkline([(cx,cy-54*s),(cx,cy+46*s)],3)
    for i in range(5):
        yy=cy-40*s+i*18*s
        inkline([(cx,yy),(cx-26*s,yy-10*s)],2)
        inkline([(cx,yy),(cx+26*s,yy-10*s)],2)
        for k in range(3):
            inkline([(cx-26*s+k*9*s,yy-10*s),(cx-22*s+k*9*s,yy-16*s)],1,color=FADE)

def fan(cx,cy,s):
    d.arc((cx-46*s,cy-46*s,cx+46*s,cy+46*s),200,340,fill=INK,width=3)
    for i in range(6):
        a=math.radians(200+i*28)
        inkline([(cx,cy+36*s),(cx+46*s*math.cos(a),cy+36*s+46*s*math.sin(a))],1,color=FADE)

def robe(cx,cy,s):
    inkline([(cx-22*s,cy-44*s),(cx+22*s,cy-44*s),(cx+40*s,cy-24*s),
             (cx+34*s,cy+42*s),(cx-34*s,cy+42*s),(cx-40*s,cy-24*s),(cx-22*s,cy-44*s)],3)
    inkline([(cx,cy-44*s),(cx,cy+30*s)],2,color=FADE)

def water(cx,cy,w):
    for k in range(3):
        inkline([(cx-w,cy+k*11),(cx-w*0.4,cy+k*11-4),(cx+w*0.2,cy+k*11+3),(cx+w,cy+k*11)],2,color=(150,143,128))

# ---------- 版式骨架 ----------
M=86                       # 页边
ROW_TOP=[250,760,1270]
ROW_H=430
COL_C=[M+ (W-2*M)*0.26, M+(W-2*M)*0.74]
COL_W=(W-2*M)//2 - 30

# 右上朱印
sx,sy=W-M-118,96
d.rectangle((sx,sy,sx+104,sy+104),outline=RED,width=4)
d.rectangle((sx+7,sy+7,sx+97,sy+97),outline=RED,width=1)
d.text((sx+13,sy+14),'十',font=f_seal,fill=RED)
d.text((sx+55,sy+14),'五',font=f_seal,fill=RED)
d.text((sx+34,sy+56),'咸',font=f_seal,fill=RED)
# 题头
d.text((M,104),'声 律 启 蒙 · 下 平 声',font=f_lab,fill=INK)
d.text((M,146),'一 图 三 排 · 中 缝 朱 点 即「对」',font=f_note,fill=FADE)
d.line((M,196,W-M,196),fill=RED,width=2)

# 三排分隔淡线
for i in range(1,3):
    y=ROW_TOP[i]-46
    inkline([(M,y),(W-M,y)],1,color=(214,204,184))

# 中缝朱点（每排一枚）
for y0 in ROW_TOP:
    cy=y0+ROW_H//2
    d.ellipse((W//2-11,cy-11,W//2+11,cy+11),fill=RED)

# ---------- 上排 ----------
y0=ROW_TOP[0]; cy=y0+150
# 左：清对浊 / 苦对咸
cup(COL_C[0]-110,cy,1.15,False); cup(COL_C[0]+110,cy,1.15,True)
wash(COL_C[0]+110,cy+10,70,40,70)
dish(COL_C[0]-110,cy+150,0.8,2); dish(COL_C[0]+110,cy+150,0.8,4)
d.text((M,y0+ROW_H-34),'清 对 浊　·　苦 对 咸',font=f_lab,fill=INK)
# 右：烟蓑对雨笠 / 月榜对风帆
straw_cloak(COL_C[1]-130,cy+10,0.85); hat(COL_C[1]+60,cy-30,0.95)
moon(COL_C[1]-120,cy+170,34); sail(COL_C[1]+110,cy+160,0.85)
d.text((COL_C[0]+COL_W//2,y0+ROW_H-34),'烟 蓑 对 雨 笠　·　月 榜 对 风 帆',font=f_lab,fill=INK)

# ---------- 中排 ----------
y0=ROW_TOP[1]; cy=y0+150
bird(COL_C[0]-140,cy,1.15,'ying'); bird(COL_C[0]+120,cy+30,1.05,'yan')
d.text((M,y0+ROW_H-34),'莺 睍 睆　·　燕 呢 喃',font=f_lab,fill=INK)
willow(COL_C[1]-120,cy+10,1.05); pine(COL_C[1]+120,cy+10,1.0)
d.text((COL_C[0]+COL_W//2,y0+ROW_H-34),'柳 杞 对 松 杉',font=f_lab,fill=INK)

# ---------- 下排 ----------
y0=ROW_TOP[2]; cy=y0+150
fan(COL_C[0]-120,cy+20,1.0); robe(COL_C[0]+120,cy+10,0.9)
d.text((M,y0+ROW_H-96),'情 深 悲 素 扇　·　泪 痛 湿 青 衫',font=f_lab,fill=INK)
water(COL_C[1],cy+60,150); sail(COL_C[1]+90,cy-30,0.72)
d.text((COL_C[0]+COL_W//2,y0+ROW_H-96),'一 启 对 三 缄　·　江 浦 认 归 帆',font=f_lab,fill=INK)

# 页脚
d.text((M,H-52),'润 泽 说 · 道 可 道 之 声 律 启 蒙　｜　Pillow 分 层 作 画 样 板',font=f_note,fill=FADE)

out='/data/workspace/声律终韵/30_十五咸_站内式代码稿.png'
os.makedirs('/data/workspace/声律终韵',exist_ok=True)
img.save(out)
print('saved',out,img.size,os.path.getsize(out)//1024,'KB')

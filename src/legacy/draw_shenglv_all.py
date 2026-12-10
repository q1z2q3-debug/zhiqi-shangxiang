# -*- coding: utf-8 -*-
"""《声律启蒙》三十韵 · Pillow 分层作画精确版（整套）
以第 30 张「十五咸」站内式代码稿为母版扩成 30 韵。
版式：一图三排，左为上句、右为下句，中缝朱点即「对」；
文字、朱点、印章、纸纹全部按像素定位，无水印，可直接内嵌 HTML 课页。
"""
from PIL import Image, ImageDraw, ImageFont
import random, math, os, base64, html

random.seed(4102)
W, H = 1328, 1776
PAPER=(245,241,230); INK=(43,38,32); RED=(179,59,46)
FADE=(120,112,98); SOFT=(150,143,128); LIGHT=(214,204,184)
FP='/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
f_lab =ImageFont.truetype(FP,25)
f_lab2=ImageFont.truetype(FP,21)
f_head=ImageFont.truetype(FP,24)
f_note=ImageFont.truetype(FP,20)
f_seal=ImageFont.truetype(FP,38)
f_seal3=ImageFont.truetype(FP,31)

M=86
ROW_TOP=[250,760,1270]; ROW_H=430
COL_W=(W-2*M)//2-30
COL_C=[M+(W-2*M)*0.26, M+(W-2*M)*0.74]

# ---------------- 图元库（简笔线描，墨黑/朱红/淡墨） ----------------
def mk(img):
    d=ImageDraw.Draw(img)
    def line(pts,width=3,color=INK,j=0.7):
        p=[(x+random.uniform(-j,j),y+random.uniform(-j,j)) for x,y in pts]
        d.line(p,fill=color,width=width,joint='curve')
    def wash(cx,cy,rx,ry,n=70,a=0.10):
        for _ in range(n):
            t=random.uniform(0,2*math.pi); r=math.sqrt(random.random())
            x=cx+math.cos(t)*rx*r; y=cy+math.sin(t)*ry*r
            if 0<=x<W and 0<=y<H:
                c=img.getpixel((int(x),int(y)))
                img.putpixel((int(x),int(y)),tuple(int(c[i]*(1-a)+FADE[i]*a) for i in range(3)))
    return d,line,wash

def G_cup(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-38*s,y-26*s),(x+38*s,y-26*s),(x+30*s,y+30*s),(x-30*s,y+30*s),(x-38*s,y-26*s)],3)
    L([(x-30*s,y-4*s),(x+30*s,y-4*s)],2)
    if '浊' in k:
        for _ in range(16):
            px=x+random.uniform(-26*s,26*s); py=y+random.uniform(0,26*s)
            d.ellipse((px-1.5,py-1.5,px+1.5,py+1.5),fill=FADE)
        w(x,y+10,50*s,30*s,50)
    else: L([(x-26*s,y+14*s),(x+26*s,y+14*s)],2,color=SOFT)

def G_pot(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-30*s,y-10*s),(x+30*s,y-10*s),(x+38*s,y+18*s),(x+24*s,y+44*s),(x-24*s,y+44*s),(x-38*s,y+18*s),(x-30*s,y-10*s)],3)
    L([(x-30*s,y-10*s),(x-16*s,y-30*s)],2); L([(x+30*s,y-10*s),(x+44*s,y-26*s)],2)
    L([(x-10*s,y-10*s),(x+10*s,y-10*s)],2,color=SOFT)
    w(x,y+18,44*s,38*s,45)

def G_scroll(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-52*s,y-22*s),(x+52*s,y-22*s),(x+52*s,y+22*s),(x-52*s,y+22*s),(x-52*s,y-22*s)],3)
    L([(x-52*s,y-22*s),(x-60*s,y-30*s),(x-60*s,y+30*s),(x-52*s,y+22*s)],2)
    L([(x+52*s,y-22*s),(x+60*s,y-30*s),(x+60*s,y+30*s),(x+52*s,y+22*s)],2)
    for i in range(3): L([(x-36*s,y-10*s+i*11*s),(x+36*s,y-10*s+i*11*s)],1,color=SOFT)

def G_book(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-44*s,y-28*s),(x+44*s,y-28*s),(x+44*s,y+28*s),(x-44*s,y+28*s),(x-44*s,y-28*s)],3)
    L([(x,y-28*s),(x,y+28*s)],2)
    for i in range(3):
        L([(x-36*s,y-16*s+i*14*s),(x-8*s,y-16*s+i*14*s)],1,color=SOFT)
        L([(x+8*s,y-16*s+i*14*s),(x+36*s,y-16*s+i*14*s)],1,color=SOFT)

def G_brush(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-4*s,y-54*s),(x+4*s,y-54*s),(x+4*s,y+18*s),(x-4*s,y+18*s),(x-4*s,y-54*s)],2)
    L([(x-4*s,y+18*s),(x,y+50*s),(x+4*s,y+18*s)],3)

def G_flower(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    col=RED if ('红' in k or '杏' in k) else INK
    L([(x,y+46*s),(x,y-14*s)],2)
    n=6 if '荷' in k else 5
    for i in range(n):
        a=2*math.pi*i/n
        px=x+math.cos(a)*22*s; py=y-14*s+math.sin(a)*22*s
        L([(x,y-14*s),(px,py)],2,color=col)
        d.ellipse((px-3,py-3,px+3,py+3),fill=col)
    d.ellipse((x-5,y-19*s,x+5,y-9*s),fill=col)
    if '荷' in k:
        L([(x-40*s,y+44*s),(x+40*s,y+44*s)],2,color=SOFT)

def G_bamboo(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x,y-56*s),(x,y+50*s)],3)
    for i in range(3):
        yy=y-40*s+i*32*s
        L([(x,yy),(x+2*s,yy-6*s)],2)
        L([(x,yy),(x-24*s,yy-12*s)],2); L([(x,yy),(x+24*s,yy-14*s)],2)
    w(x,y,26*s,60*s,36,0.06)

def G_willow(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x,y-56*s),(x,y+30*s)],3)
    for i in range(6):
        ex=x+(i-2.5)*17*s
        L([(x,y-44*s),(ex,y-4*s),(ex+random.uniform(-7,7)*s,y+44*s)],2)

def G_pine(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x,y-56*s),(x,y+50*s)],3)
    for i in range(5):
        yy=y-42*s+i*19*s
        L([(x,yy),(x-26*s,yy-11*s)],2); L([(x,yy),(x+26*s,yy-11*s)],2)
        for q in range(3):
            L([(x-26*s+q*9*s,yy-11*s),(x-22*s+q*9*s,yy-17*s)],1,color=SOFT)
    w(x,y-20,40*s,44*s,40,0.07)

def G_tree(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x,y+50*s),(x,y-30*s)],3)
    bare = '空' in k or '枯' in k
    for i in range(5):
        a=math.pi*(0.15+0.7*i/4)
        ex=x+math.cos(a)*34*s*(-1 if i%2 else 1); ey=y-30*s-math.sin(a)*26*s
        L([(x,y-24*s),(ex,ey)],2)
        if not bare:
            d.ellipse((ex-4,ey-4,ex+4,ey+4),fill=INK if '绿' not in k else SOFT)

def G_leaf(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    if '絮' in k:
        for _ in range(9):
            px=x+random.uniform(-34*s,34*s); py=y+random.uniform(-30*s,30*s)
            d.ellipse((px-2,py-2,px+2,py+2),fill=SOFT)
        L([(x-30*s,y-30*s),(x+26*s,y+26*s)],1,color=LIGHT)
    else:
        L([(x-18*s,y+12*s),(x,y-18*s),(x+18*s,y+12*s),(x,y+18*s),(x-18*s,y+12*s)],2)
        L([(x,y-18*s),(x,y+18*s)],1,color=SOFT)

def G_bird(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    long=('鹭' in k or '鹤' in k or '雁' in k)
    wing=L if long else L
    L([(x-34*s,y-14*s),(x,y),(x+34*s,y-14*s)],3)
    L([(x,y),(x,y+8*s)],2)
    if long:
        L([(x-8*s,y+8*s),(x-12*s,y+38*s)],2); L([(x+8*s,y+8*s),(x+12*s,y+38*s)],2)
        L([(x+34*s,y-14*s),(x+46*s,y-10*s)],2)
    else:
        L([(x,y+8*s),(x-10*s,y+18*s)],2); L([(x,y+8*s),(x+10*s,y+18*s)],2)
    d.ellipse((x+28*s,y-18*s,x+31*s,y-15*s),fill=INK)

def G_fish(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-34*s,y),(x-10*s,y-18*s),(x+20*s,y),(x-10*s,y+18*s),(x-34*s,y)],2)
    L([(x+20*s,y),(x+38*s,y-16*s),(x+38*s,y+16*s),(x+20*s,y)],2)
    d.ellipse((x-20*s,y-4*s,x-17*s,y-1*s),fill=INK)
    L([(x-4*s,y-8*s),(x+6*s,y+8*s)],1,color=SOFT)

def G_insect(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    if '蛛' in k:
        for i in range(6):
            a=2*math.pi*i/6
            L([(x,y),(x+math.cos(a)*30*s,y+math.sin(a)*30*s)],1,color=SOFT)
        for r in (10,20,30):
            pts=[(x+math.cos(2*math.pi*i/6)*r*s,y+math.sin(2*math.pi*i/6)*r*s) for i in range(7)]
            L(pts,1,color=LIGHT)
    else:
        L([(x-2*s,y-16*s),(x-2*s,y+16*s)],2)
        for sx in (-1,1):
            for dy in (-1,1):
                L([(x,y),(x+sx*28*s,y+dy*20*s),(x+sx*34*s,y+dy*6*s),(x,y)],2)
        if '蜂' in k or '蝉' in k: L([(x-2*s,y+16*s),(x-2*s,y+26*s)],1,color=SOFT)

def G_beast(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-40*s,y-8*s),(x-28*s,y-26*s),(x+26*s,y-26*s),(x+40*s,y-8*s),(x+34*s,y+16*s),(x-34*s,y+16*s),(x-40*s,y-8*s)],2)
    for dx in (-26,-6,20,32):
        L([(x+dx*s,y+16*s),(x+dx*s,y+38*s)],2)
    L([(x+40*s,y-8*s),(x+52*s,y-24*s)],2)
    if '龙' in k:
        L([(x-40*s,y-8*s),(x-62*s,y-30*s),(x-72*s,y-14*s)],2)
        for i in range(4): L([(x-20*s+i*14*s,y-26*s),(x-16*s+i*14*s,y-38*s)],1,color=SOFT)
    if '麟' in k or '角' in k:
        L([(x+26*s,y-26*s),(x+32*s,y-44*s)],2)
    if '象' in k:
        L([(x+40*s,y-8*s),(x+58*s,y+6*s),(x+54*s,y+26*s)],2)
    if '虎' in k:
        for i in range(3): L([(x-22*s+i*18*s,y-22*s),(x-18*s+i*18*s,y+10*s)],1,color=SOFT)

def G_mountain(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-70*s,y+40*s),(x-30*s,y-30*s),(x-6*s,y+4*s),(x+22*s,y-46*s),(x+70*s,y+40*s)],3)
    L([(x-70*s,y+40*s),(x+70*s,y+40*s)],2,color=SOFT)
    if '层' in k:
        L([(x-60*s,y+52*s),(x-20*s,y+6*s),(x+16*s,y+30*s),(x+60*s,y+52*s)],2,color=SOFT)
    w(x,y+10,66*s,34*s,55,0.07)

def G_water(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    for q in range(3):
        yy=y+(q-1)*12*s
        L([(x-64*s,yy),(x-26*s,yy-5*s),(x+12*s,yy+4*s),(x+64*s,yy)],2,color=SOFT)

def G_cloud(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    for q in range(2):
        yy=y+(q-0.5)*22*s
        L([(x-58*s,yy),(x-34*s,yy-12*s),(x-8*s,yy-6*s),(x+16*s,yy-16*s),(x+42*s,yy-6*s),(x+58*s,yy)],2)
    w(x,y,58*s,20*s,40,0.06)

def G_moon(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    r=30*s
    d.arc((x-r,y-r,x+r,y+r),35,315,fill=INK,width=3)
    d.arc((x-r+8*s,y-r,x+r-8*s,y+r),35,315,fill=SOFT,width=2)

def G_sun(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    r=26*s; d.ellipse((x-r,y-r,x+r,y+r),outline=RED,width=3)
    for i in range(8):
        a=2*math.pi*i/8
        L([(x+math.cos(a)*34*s,y+math.sin(a)*34*s),(x+math.cos(a)*44*s,y+math.sin(a)*44*s)],2,color=RED)

def G_star(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    for i in range(5):
        px=x+(i-2)*18*s; py=y+((i%2)-0.5)*16*s
        L([(px-4,py),(px+4,py)],2); L([(px,py-4),(px,py+4)],2)

def G_rain(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    for i in range(6):
        px=x+(i-2.5)*20*s
        L([(px,y-34*s),(px-8*s,y+30*s)],2,color=SOFT)

def G_snow(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    for i in range(7):
        px=x+(i-3)*18*s; py=y+((i%3)-1)*22*s
        L([(px-6,py),(px+6,py)],1,color=SOFT); L([(px,py-6),(px,py+6)],1,color=SOFT)

def G_wind(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    for q in range(3):
        yy=y+(q-1)*20*s
        L([(x-60*s,yy),(x-10*s,yy-8*s),(x+30*s,yy+4*s),(x+60*s,yy-2*s)],2,color=SOFT)

def G_boat(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-48*s,y+18*s),(x+48*s,y+18*s),(x+34*s,y+38*s),(x-34*s,y+38*s),(x-48*s,y+18*s)],3)
    if '帆' in k:
        L([(x,y+16*s),(x,y-52*s),(x+34*s,y-6*s),(x,y-52*s)],3)
    else:
        L([(x,y+16*s),(x,y-30*s)],2)
    G_water(x,y+50*s,0.7*k if False else 0.7)

def G_pavilion(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-54*s,y+36*s),(x+54*s,y+36*s)],3)
    L([(x-40*s,y+36*s),(x-40*s,y-6*s)],2); L([(x+40*s,y+36*s),(x+40*s,y-6*s)],2)
    L([(x-58*s,y-6*s),(x,y-34*s),(x+58*s,y-6*s)],3)
    L([(x-58*s,y-6*s),(x+58*s,y-6*s)],2)
    if '楼' in k or '阁' in k:
        L([(x-44*s,y-6*s),(x,y-28*s),(x+44*s,y-6*s)],2,color=SOFT)

def G_window(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-40*s,y-40*s),(x+40*s,y-40*s),(x+40*s,y+40*s),(x-40*s,y+40*s),(x-40*s,y-40*s)],3)
    L([(x,y-40*s),(x,y+40*s)],2); L([(x-40*s,y),(x+40*s,y)],2)

def G_stele(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-20*s,y-52*s),(x+20*s,y-52*s),(x+20*s,y+42*s),(x-20*s,y+42*s),(x-20*s,y-52*s)],3)
    L([(x-30*s,y+42*s),(x+30*s,y+42*s)],2)
    for q in range(3): L([(x-10*s,y-30*s+q*18*s),(x+10*s,y-30*s+q*18*s)],1,color=SOFT)

def G_sword(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x,y-56*s),(x+7*s,y+22*s),(x,y+30*s),(x-7*s,y+22*s),(x,y-56*s)],3)
    L([(x-20*s,y+22*s),(x+20*s,y+22*s)],3)
    L([(x,y+30*s),(x,y+48*s)],3)

def G_bow(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    d.arc((x-26*s,y-48*s,x+26*s,y+48*s),-80,80,fill=INK,width=3)
    L([(x+24*s,y-46*s),(x+24*s,y+46*s)],1,color=SOFT)

def G_qin(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-52*s,y-14*s),(x+52*s,y-14*s),(x+48*s,y+16*s),(x-48*s,y+16*s),(x-52*s,y-14*s)],3)
    for q in range(5): L([(x-40*s+q*20*s,y-14*s),(x-38*s+q*20*s,y+16*s)],1,color=SOFT)

def G_bell(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-26*s,y+26*s),(x+26*s,y+26*s),(x+30*s,y+40*s),(x-30*s,y+40*s),(x-26*s,y+26*s)],2)
    L([(x-26*s,y+26*s),(x-20*s,y-24*s),(x,y-38*s),(x+20*s,y-24*s),(x+26*s,y+26*s)],3)
    L([(x,y-38*s),(x,y-48*s)],2)

def G_flute(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-46*s,y-7*s),(x+46*s,y-7*s),(x+46*s,y+7*s),(x-46*s,y+7*s),(x-46*s,y-7*s)],2)
    for q in range(5): d.ellipse((x-30*s+q*15*s-2,y-2,x-30*s+q*15*s+2,y+2),fill=INK)

def G_mirror(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    d.ellipse((x-30*s,y-30*s,x+30*s,y+30*s),outline=INK,width=3)
    d.arc((x-24*s,y-24*s,x+24*s,y+24*s),200,320,fill=SOFT,width=2)
    L([(x,y+30*s),(x,y+48*s)],2)

def G_lamp(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-20*s,y+30*s),(x+20*s,y+30*s),(x+14*s,y+42*s),(x-14*s,y+42*s),(x-20*s,y+30*s)],2)
    L([(x,y+30*s),(x,y-6*s)],2)
    d.ellipse((x-10*s,y-22*s,x+10*s,y-2*s),outline=RED,width=2)
    L([(x-6*s,y-12*s),(x,y-30*s),(x+6*s,y-12*s)],1,color=RED)

def G_fan(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    d.arc((x-44*s,y-44*s,x+44*s,y+44*s),200,340,fill=INK,width=3)
    for i in range(6):
        a=math.radians(200+i*28)
        L([(x,y+34*s),(x+44*s*math.cos(a),y+34*s+44*s*math.sin(a))],1,color=SOFT)

def G_hat(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-52*s,y+16*s),(x,y-34*s),(x+52*s,y+16*s),(x-52*s,y+16*s)],3)
    L([(x,y-34*s),(x,y-46*s)],2)

def G_cloak(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-34*s,y-30*s),(x+34*s,y-30*s),(x+46*s,y+40*s),(x-46*s,y+40*s),(x-34*s,y-30*s)],3)
    for i in range(9):
        xx=x-40*s+i*10*s
        L([(xx,y-24*s),(xx+random.uniform(-6,6)*s,y+38*s)],1,color=SOFT)

def G_net(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-40*s,y-40*s),(x+40*s,y-40*s),(x+40*s,y+40*s),(x-40*s,y+40*s),(x-40*s,y-40*s)],1,color=SOFT)
    for q in range(1,5):
        L([(x-40*s+q*16*s,y-40*s),(x-40*s+q*16*s,y+40*s)],1,color=LIGHT)
        L([(x-40*s,y-40*s+q*16*s),(x+40*s,y-40*s+q*16*s)],1,color=LIGHT)

def G_basket(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-36*s,y-20*s),(x+36*s,y-20*s),(x+28*s,y+34*s),(x-28*s,y+34*s),(x-36*s,y-20*s)],3)
    d.arc((x-36*s,y-42*s,x+36*s,y+2*s),180,360,fill=INK,width=2)
    for q in range(3): L([(x-24*s+q*24*s,y-20*s),(x-20*s+q*20*s,y+34*s)],1,color=SOFT)

def G_dish(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-40*s,y+12*s),(x+40*s,y+12*s),(x+30*s,y+26*s),(x-30*s,y+26*s),(x-40*s,y+12*s)],3)
    n=2 if '苦' in k else 4
    for q in range(n):
        xx=x-24*s+q*16*s
        L([(xx,y-6*s),(xx,y+8*s)],2)

def G_stone(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-34*s,y+18*s),(x-22*s,y-22*s),(x+8*s,y-34*s),(x+34*s,y-10*s),(x+28*s,y+22*s),(x-34*s,y+18*s)],2)
    w(x,y,36*s,26*s,40,0.08)

def G_seal(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-22*s,y-22*s),(x+22*s,y-22*s),(x+22*s,y+22*s),(x-22*s,y+22*s),(x-22*s,y-22*s)],3,color=RED)
    L([(x-14*s,y-14*s),(x+14*s,y-14*s),(x+14*s,y+14*s),(x-14*s,y+14*s),(x-14*s,y-14*s)],1,color=RED)
    L([(x,y-22*s),(x,y-34*s)],2,color=RED)

def G_flame(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-18*s,y+28*s),(x-24*s,y-4*s),(x-4*s,y-24*s),(x+4*s,y-4*s),(x+22*s,y-30*s),(x+14*s,y+18*s),(x+18*s,y+28*s)],2,color=RED)

def G_ice(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    L([(x-50*s,y-18*s),(x+50*s,y-18*s)],2)
    for q in range(3):
        L([(x-50*s,y+q*12*s),(x-20*s,y+q*12*s-6*s),(x+20*s,y+q*12*s+4*s),(x+50*s,y+q*12*s)],1,color=SOFT)

def G_line(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    if '高' in k:
        L([(x-50*s,y+30*s),(x-50*s,y-40*s)],3); L([(x-50*s,y+30*s),(x+50*s,y+30*s)],1,color=LIGHT)
    elif '深' in k:
        L([(x-46*s,y-30*s),(x+46*s,y-30*s)],1,color=LIGHT)
        L([(x-24*s,y-30*s),(x-24*s,y+34*s)],2,color=SOFT)
    elif '曲' in k:
        pts=[(x-50*s+10*q*s,y+math.sin(q*0.9)*22*s) for q in range(11)]
        L(pts,2)
    else:
        L([(x-50*s,y),(x+50*s,y)],3); L([(x-24*s,y-16*s),(x-24*s,y+16*s)],1,color=SOFT)

def G_dot(x,y,s,k=''):
    d,L,w=mk(CUR['img'])
    col=RED if '朱' in k else INK
    d.ellipse((x-9*s,y-9*s,x+9*s,y+9*s),fill=col)

def G_person(x,y,s,k=''):
    """只给背影/侧影，不画正脸五官（站内规矩）"""
    d,L,w=mk(CUR['img'])
    L([(x-20*s,y-44*s),(x+20*s,y-44*s),(x+34*s,y-22*s),(x+28*s,y+40*s),(x-28*s,y+40*s),(x-34*s,y-22*s),(x-20*s,y-44*s)],3)
    d.ellipse((x-13*s,y-62*s,x+13*s,y-38*s),outline=INK,width=2)
    if '钓' in k:
        L([(x+34*s,y-16*s),(x+70*s,y+30*s)],1,color=SOFT)
        G_water(x+60*s,y+46*s,0.5)
    if '牧' in k or '骑' in k:
        G_beast(x-4*s,y+58*s,0.62)
    if '笠' in k:
        G_hat(x,y-58*s,0.7)
    if '舟' in k:
        G_boat(x,y+52*s,0.8)

GLYPHS={n[2:]:v for n,v in list(globals().items()) if n.startswith('G_')}
CUR={'img':None}

def parse_glyphs(spec):
    out=[]
    for tok in spec.split():
        if not tok: continue
        bits=tok.split(':')
        name=bits[0]
        pr=bits[1].split(',') if len(bits)>1 and bits[1] else []
        dx=float(pr[0]) if len(pr)>0 else 0
        dy=float(pr[1]) if len(pr)>1 else 0
        sc=float(pr[2]) if len(pr)>2 else 1
        kind=bits[2] if len(bits)>2 else ''
        out.append((name,dx,dy,sc,kind))
    return out

def draw_glyphs(spec,cx,cy):
    for name,dx,dy,sc,kind in parse_glyphs(spec):
        fn=GLYPHS.get(name)
        if fn is None: continue
        # 让 kind 参数通过全局 k 传递
        CUR['k']=kind
        fn(cx+dx,cy+dy,sc,kind)

# ---------------- 三十韵数据 ----------------
# 每韵: (韵名, 卷别, 起句, [3排])；每排: (左句, 右句, 左图元, 右图元)
POEMS=[
('一东','上平声','云 对 雨，雪 对 风',[
 ('云 对 雨','雪 对 风','cloud:-70,-20,0.9 rain:70,-10,0.8','snow:-60,0,0.9 wind:70,0,0.9'),
 ('三 尺 剑，六 钧 弓','岭 北 对 江 东','sword:-80,0,0.85 bow:80,0,0.85','mountain:-70,0,0.8 water:70,0,0.9'),
 ('两岸晓烟杨柳绿','一园春雨杏花红','willow:-70,0,0.8 water:60,30,0.6','flower:0,0,1.1,杏 rain:-80,-10,0.7'),
]),
('二冬','上平声','春 对 夏，秋 对 冬',[
 ('春 对 夏','秋 对 冬','flower:-70,0,0.8,杏 tree:70,0,0.7,空','leaf:-70,0,0.9 snow:70,0,0.8'),
 ('暮 鼓 对 晨 钟','观 山 对 玩 水','bell:-70,0,0.8 bell:70,0,0.8','mountain:-70,0,0.8 water:70,0,0.9'),
 ('绿 竹 对 苍 松','舞 蝶 对 鸣 蛩','bamboo:-70,0,0.8 pine:70,0,0.8','insect:-70,0,0.9 insect:70,0,0.9,蜂'),
]),
('三江','上平声','楼 对 阁，户 对 窗',[
 ('楼 对 阁','户 对 窗','pavilion:-70,0,0.8,楼 pavilion:70,0,0.8,阁','window:-70,0,0.8 window:70,0,0.8'),
 ('巨 海 对 长 江','蓉 裳 对 蕙 帐','water:-60,0,1.1 water:60,0,1.0','flower:-70,0,0.8,荷 cloud:70,0,0.9'),
 ('秋雨黄花都满径','春风绿竹正盈窗','rain:-70,-10,0.8 flower:60,10,0.8,菊','willow:-70,0,0.8 window:70,0,0.8'),
]),
('四支','上平声','茶 对 酒，赋 对 诗',[
 ('茶 对 酒','赋 对 诗','cup:-70,0,0.9 pot:70,0,0.8','scroll:-70,0,0.9 brush:70,0,0.8'),
 ('栽 花 对 种 竹','落 絮 对 游 丝','flower:-70,0,0.8 bamboo:70,0,0.8','leaf:-70,0,0.9,絮 insect:70,0,0.8,蛛'),
 ('半池红菡萏','一架白荼蘼','flower:-60,0,1.0,荷 water:60,40,0.6','flower:0,0,1.1 basket:70,20,0.6'),
]),
('五微','上平声','来 对 往，密 对 稀',[
 ('来 对 往','密 对 稀','line:-70,0,0.9 line:70,0,0.9','tree:-70,0,0.8 tree:70,0,0.8,空'),
 ('燕 舞 对 莺 飞','风 清 对 月 朗','bird:-70,0,0.9 bird:70,0,0.9','wind:-70,0,0.9 moon:70,0,0.9'),
 ('霜 菊 瘦','雨 梅 肥','flower:-70,0,0.8,菊 snow:70,-20,0.6','rain:-70,-10,0.7 flower:60,10,0.9,梅'),
]),
('六鱼','上平声','无 对 有，实 对 虚',[
 ('绿 窗 对 朱 户','宝 马 对 香 车','window:-70,0,0.8 window:70,0,0.8','beast:-70,0,0.8 beast:70,0,0.7'),
 ('作 赋 对 观 书','弋 雁 对 求 鱼','scroll:-70,0,0.9 book:70,0,0.8','bird:-70,0,0.9 fish:70,0,0.9'),
 ('伯 乐 马','浩 然 驴','beast:0,0,1.0','beast:0,0,0.85 boat:60,40,0.5'),
]),
('七虞','上平声','金 对 玉，宝 对 珠',[
 ('金 对 玉','宝 对 珠','stone:-70,0,0.8 dot:70,0,0.7,朱','dot:-70,0,0.7,朱 dot:70,0,0.7,朱'),
 ('玉 兔 对 金 乌','孤 舟 对 短 棹','moon:-70,0,0.8 sun:70,0,0.8','boat:-40,0,0.9 water:60,30,0.6'),
 ('一 雁 对 双 凫','日 暖 园 林 花','bird:-70,0,0.9 bird:40,10,0.8 bird:80,-10,0.8','sun:-70,0,0.7 flower:60,10,0.9'),
]),
('八齐','上平声','岩 对 岫，涧 对 溪',[
 ('岩 对 岫','涧 对 溪','mountain:-70,0,0.8 stone:70,0,0.7','water:-60,0,0.9 water:60,0,0.9'),
 ('鹤 长 对 凫 短','水 雁 对 山 鸡','bird:-70,0,1.0 bird:70,0,0.7','bird:-70,0,0.9 bird:70,0,0.8'),
 ('星 拱 北','月 流 西','star:0,0,1.0','moon:0,0,1.0 cloud:60,-20,0.7'),
]),
('九佳','上平声','河 对 海，汉 对 淮',[
 ('河 对 海','汉 对 淮','water:-70,0,1.0 water:70,0,1.0','water:-70,0,0.9 water:70,0,0.9'),
 ('鹭 飞 对 鱼 跃','草 履 对 芒 鞋','bird:-70,0,0.9 fish:70,0,0.9','hat:-70,0,0.7 hat:70,0,0.7'),
 ('缓 抚 琴 弦','斜 排 筝 柱','qin:0,0,1.0','qin:0,0,1.0 bird:70,-30,0.6'),
]),
('十灰','上平声','增 对 损，闭 对 开',[
 ('增 对 损','闭 对 开','book:-70,0,0.7 book:70,0,0.9','window:-70,0,0.8,闭 window:70,0,0.8'),
 ('书 签 对 笔 架','两 曜 对 三 台','scroll:-70,0,0.8 brush:70,0,0.8','sun:-70,0,0.7 moon:0,0,0.7 star:70,0,0.8'),
 ('薰 风 生 殿 阁','皓 月 照 楼 台','pavilion:0,0,0.9 wind:70,0,0.7','moon:-60,0,0.9 pavilion:60,0,0.7'),
]),
('十一真','上平声','邪 对 正，假 对 真',[
 ('邪 对 正','假 对 真','line:-70,0,0.9,曲 line:70,0,0.9','mirror:-70,0,0.8 seal:70,0,0.8'),
 ('獬 豸 对 麒 麟','韩 卢 对 苏 雁','beast:-70,0,0.8,角 beast:70,0,0.8,麟','beast:-70,0,0.7 bird:70,0,0.9'),
 ('蝉 鸣 哀 暮 夏','莺 啭 怨 残 春','insect:-70,0,0.9,蝉 tree:70,0,0.7','bird:-70,0,0.9 flower:70,0,0.7'),
]),
('十二文','上平声','家 对 国，武 对 文',[
 ('家 对 国','武 对 文','pavilion:-70,0,0.7 pavilion:70,0,0.9','sword:-70,0,0.8 book:70,0,0.8'),
 ('九 经 对 三 史','菊 馥 对 兰 芬','book:-70,0,0.8 book:70,0,0.8','flower:-70,0,0.8,菊 flower:70,0,0.8'),
 ('歌 北 鄙','咏 南 薰','wind:-70,0,0.9 scroll:70,0,0.7','wind:70,0,0.9 flower:-70,0,0.7'),
]),
('十三元','上平声','幽 对 显，寂 对 喧',[
 ('幽 对 显','寂 对 喧','mountain:-70,0,0.7 pavilion:70,0,0.8','moon:-70,0,0.8 bird:70,0,0.8'),
 ('柳 岸 对 桃 源','鱼 跃 沼','willow:-70,0,0.8 water:70,30,0.7','fish:0,0,1.0 water:0,50,0.8'),
 ('莺 朋 对 燕 友','早 暮 对 寒 暄','bird:-70,0,0.9 bird:70,0,0.9','sun:-70,0,0.7 moon:70,0,0.8'),
]),
('十四寒','上平声','多 对 少，易 对 难',[
 ('多 对 少','易 对 难','basket:-70,0,0.8 dish:70,0,0.8','line:-70,0,0.9 mountain:70,0,0.8'),
 ('虎 踞 对 龙 蟠','白 鹤 对 青 鸾','beast:-70,0,0.8,虎 beast:70,0,0.8,龙','bird:-70,0,0.9 bird:70,0,0.9'),
 ('鱼 游 荷 叶 沼','鹭 立 蓼 花 滩','fish:-60,0,0.9 flower:70,10,0.7,荷','bird:-60,0,0.9 water:60,40,0.6'),
]),
('十五删','上平声','兴 对 废，附 对 攀',[
 ('兴 对 废','附 对 攀','pavilion:-70,0,0.8 stone:70,0,0.8','tree:0,0,0.9 bamboo:70,0,0.6'),
 ('山 垒 垒','水 潺 潺','mountain:0,0,1.0,层','water:0,0,1.1 water:0,40,0.9'),
 ('奉 璧 对 探 镮','诗 本 仲 尼 删','dot:-70,0,0.8,朱 dot:70,0,0.8','scroll:0,0,1.0 brush:80,0,0.6'),
]),
('一先','下平声','晴 对 雨，地 对 天',[
 ('晴 对 雨','地 对 天','sun:-70,0,0.8 rain:70,0,0.8','line:-70,0,0.9 cloud:70,0,0.9'),
 ('山 川 对 草 木','赤 壁 对 青 田','mountain:-70,0,0.8 water:70,0,0.7','stone:-70,0,0.8 flower:70,0,0.7'),
 ('金 城 三 月 柳','玉 井 九 秋 莲','willow:0,0,1.0','flower:0,0,1.0,荷 water:0,50,0.7'),
]),
('二萧','下平声','恭 对 慢，吝 对 骄',[
 ('恭 对 慢','吝 对 骄','person:-70,0,0.7 person:70,0,0.7','basket:-70,0,0.7 hat:70,0,0.7'),
 ('水 远 对 山 遥','松 轩 对 竹 槛','water:-70,0,0.8 mountain:70,0,0.8','pine:-70,0,0.8 bamboo:70,0,0.8'),
 ('雪 赋 对 风 谣','烛 灭 对 香 消','scroll:-70,0,0.8 wind:70,0,0.8','lamp:-70,0,0.7 cloud:70,0,0.8'),
]),
('三肴','下平声','风 对 雅，象 对 爻',[
 ('风 对 雅','象 对 爻','scroll:-70,0,0.8 scroll:70,0,0.8','line:-70,0,0.9 line:70,0,0.9'),
 ('巨 蟒 对 长 蛟','天 文 对 地 理','beast:-70,0,0.8,龙 beast:70,0,0.8,龙','star:-70,0,0.8 mountain:70,0,0.8'),
 ('牛 对 马','犬 对 猫','beast:-70,0,0.8 beast:70,0,0.8','beast:-70,0,0.6 beast:70,0,0.6'),
]),
('四豪','下平声','琴 对 瑟，剑 对 刀',[
 ('琴 对 瑟','剑 对 刀','qin:-70,0,0.8 qin:70,0,0.8','sword:-70,0,0.8 sword:70,0,0.8'),
 ('峨 冠 对 博 带','紫 绶 对 绯 袍','hat:-70,0,0.7 scroll:70,0,0.7','scroll:-70,0,0.7 hat:70,0,0.7'),
 ('秋雨一川淇澳竹','春风两岸武陵桃','bamboo:0,0,1.0 rain:-80,-20,0.6','flower:0,0,1.0,桃 wind:80,-10,0.7'),
]),
('五歌','下平声','山 对 水，海 对 河',[
 ('山 对 水','海 对 河','mountain:-70,0,0.8 water:70,0,0.9','water:-70,0,1.0 water:70,0,1.0'),
 ('雪 竹 对 烟 萝','新 欢 对 旧 恨','bamboo:-70,0,0.8 cloud:70,0,0.8','flower:-70,0,0.8 leaf:70,0,0.9'),
 ('琴 再 抚','剑 重 磨','qin:0,0,1.0','sword:0,0,1.0 stone:70,30,0.5'),
]),
('六麻','下平声','松 对 柏，缕 对 麻',[
 ('松 对 柏','缕 对 麻','pine:-70,0,0.8 pine:70,0,0.8','line:-70,0,0.9 basket:70,0,0.7'),
 ('蚁 阵 对 蜂 衙','赪 鳞 对 白 鹭','insect:-70,0,0.6 insect:70,0,0.7,蜂','fish:-70,0,0.9 bird:70,0,0.9'),
 ('秋凉梧堕叶','春暖杏开花','leaf:-70,0,0.9 tree:70,0,0.7','flower:0,0,1.0,杏 sun:-80,-20,0.6'),
]),
('七阳','下平声','高 对 下，短 对 长',[
 ('高 对 下','短 对 长','line:-70,0,0.9,高 line:70,0,0.9','line:-70,0,0.9 line:70,0,1.1'),
 ('柳 影 对 花 香','词 人 对 赋 客','willow:-70,0,0.8 flower:70,0,0.8','person:-70,0,0.7 person:70,0,0.7'),
 ('一堤杨柳绿','三径菊花黄','willow:0,0,1.0 water:0,50,0.7','flower:0,0,1.0,菊'),
]),
('八庚','下平声','深 对 浅，重 对 轻',[
 ('深 对 浅','重 对 轻','line:-70,0,0.9,深 line:70,0,0.9','stone:-70,0,0.8 leaf:70,0,0.9'),
 ('蜂 腰 对 蝶 翅','有 影 对 无 声','insect:-70,0,0.8,蜂 insect:70,0,0.9','stone:-70,0,0.7 cloud:70,0,0.8'),
 ('寒 冰 三 尺 厚','秋 月 十 分 明','ice:0,0,1.0','moon:0,0,1.0 star:70,-20,0.6'),
]),
('九青','下平声','红 对 紫，白 对 青',[
 ('红 对 紫','白 对 青','flower:-70,0,0.8,红 flower:70,0,0.8','dot:-70,0,0.8 dot:70,0,0.8'),
 ('渔 火 对 禅 灯','唐 诗 对 汉 史','lamp:-70,0,0.8 lamp:70,0,0.8','book:-70,0,0.8 book:70,0,0.8'),
 ('龟 曳 尾','鹤 梳 翎','stone:0,0,0.9 water:0,50,0.6','bird:0,0,1.1'),
]),
('十蒸','下平声','新 对 旧，降 对 升',[
 ('新 对 旧','降 对 升','scroll:-70,0,0.9 scroll:70,0,0.9','line:-70,0,0.9 line:70,0,0.9,高'),
 ('白 犬 对 苍 鹰','葛 巾 对 藜 杖','beast:-70,0,0.7 bird:70,0,0.9','hat:-70,0,0.7 brush:70,0,0.8'),
 ('炉中煎药火','窗下读书灯','flame:0,0,1.0','lamp:0,0,1.0 book:70,10,0.6'),
]),
('十一尤','下平声','荣 对 辱，喜 对 忧',[
 ('荣 对 辱','喜 对 忧','flower:-70,0,0.9 tree:70,0,0.8,空','cup:-70,0,0.8 pot:70,0,0.8'),
 ('夜 宴 对 春 游','燕 关 对 楚 水','dish:-70,0,0.8 willow:70,0,0.7','pavilion:-70,0,0.7 water:70,0,0.9'),
 ('马迁修史记','孔子作春秋','book:0,0,1.0','scroll:0,0,1.0 brush:80,0,0.6'),
]),
('十二侵','下平声','眉 对 目，口 对 心',[
 ('锦 瑟 对 瑶 琴','眉 样 玉 心 形 佩','qin:-70,0,0.8 qin:70,0,0.8','stone:-70,0,0.7 dot:70,0,0.8,朱'),
 ('晓 耕 对 寒 钓','晚 笛 对 秋 砧','person:-70,0,0.7 person:70,0,0.7,钓','flute:-70,0,0.8 stone:70,0,0.7'),
 ('松 郁 郁','竹 森 森','pine:0,0,1.0','bamboo:0,0,1.0'),
]),
('十三覃','下平声','千 对 百，两 对 三',[
 ('千 对 百','两 对 三','star:-70,0,0.8 star:70,0,0.8','line:-70,0,0.9 line:70,0,0.9'),
 ('地 北 对 天 南','佛 堂 对 仙 洞','mountain:-70,0,0.8 cloud:70,0,0.8','pavilion:-70,0,0.8 mountain:70,0,0.8'),
 ('山 泼 黛','水 浮 蓝','mountain:0,0,1.0 snow:70,-20,0.5','water:0,0,1.1 cloud:70,-20,0.7'),
]),
('十四盐','下平声','悲 对 乐，爱 对 嫌',[
 ('玉 兔 对 银 蟾','悲 墨 对 乐 线','moon:-70,0,0.8 moon:70,0,0.8','line:-70,0,0.9 dot:70,0,0.8,朱'),
 ('李 苦 对 瓜 甜','风 飁 飁 对 雨 绵 绵','dish:-70,0,0.8,苦 dish:70,0,0.8','wind:-70,0,0.9 rain:70,0,0.9'),
 ('日 东 生','月 西 出','sun:-60,0,0.9','moon:60,0,0.9'),
]),
('十五咸','下平声','清 对 浊，苦 对 咸',[
 ('清 对 浊','苦 对 咸','cup:-70,0,0.9 cup:70,0,0.9,浊','dish:-70,0,0.8,苦 dish:70,0,0.8'),
 ('烟 蓑 对 雨 笠','月 榜 对 风 帆','cloak:-70,0,0.8 hat:70,0,0.8','moon:-70,0,0.8 boat:70,0,0.8,帆'),
 ('柳 杞 对 松 杉','一 启 对 三 缄','willow:-70,0,0.8 pine:70,0,0.8','dot:-70,0,0.8,朱 seal:70,0,0.8'),
]),
]

# ---------------- 绘制 ----------------
def draw_one(name,juan,head,rows,out):
    img=Image.new('RGB',(W,H),PAPER)
    CUR['img']=img
    # 纸纹
    for _ in range(22000):
        x=random.randrange(W); y=random.randrange(H)
        if random.random()<0.5: img.putpixel((x,y),(238,233,219))
    for _ in range(1400):
        x=random.choice([random.randrange(0,10),random.randrange(W-10,W)])
        y=random.randrange(H); img.putpixel((x,y),(226,218,200))
    d,line,wash=mk(img)
    # 题头
    d.text((M,102),f'声 律 启 蒙 · {juan}',font=f_head,fill=INK)
    d.text((M,142),f'{name}　·　{head}',font=f_note,fill=FADE)
    line([(M,190),(W-M,190)],2,color=RED)
    # 朱印
    sx,sy=W-M-116,92
    d.rectangle((sx,sy,sx+104,sy+104),outline=RED,width=4)
    d.rectangle((sx+7,sy+7,sx+97,sy+97),outline=RED,width=1)
    ch=list(name)
    if len(ch)==2:
        d.text((sx+16,sy+28),ch[0],font=f_seal,fill=RED)
        d.text((sx+56,sy+28),ch[1],font=f_seal,fill=RED)
    elif len(ch)==3:
        d.text((sx+14,sy+12),ch[0],font=f_seal3,fill=RED)
        d.text((sx+56,sy+12),ch[1],font=f_seal3,fill=RED)
        d.text((sx+34,sy+56),ch[2],font=f_seal3,fill=RED)
    else:
        for q,c in enumerate(ch[:4]):
            d.text((sx+14+(q%2)*44,sy+12+(q//2)*44),c,font=f_seal3,fill=RED)
    # 排分隔线
    for i in (1,2):
        y=ROW_TOP[i]-44
        line([(M,y),(W-M,y)],1,color=LIGHT)
    # 三排
    for ri,(lt,rt,lg,rg) in enumerate(rows):
        y0=ROW_TOP[ri]
        for ci,(spec,lab) in enumerate(((lg,lt),(rg,rt))):
            cx=COL_C[ci]; cy=y0+158
            draw_glyphs(spec,cx,cy)
            f=f_lab if len(lab.replace(' ',''))<=9 else f_lab2
            d.text((cx-COL_W//2+8,y0+ROW_H-92),lab,font=f,fill=INK)
        # 中缝朱点
        cy=y0+ROW_H//2
        d.ellipse((W//2-11,cy-11,W//2+11,cy+11),fill=RED)
    d.text((M,H-54),'润 泽 说 · 道 可 道 之 声 律 启 蒙　｜　Pillow 分 层 作 画 · 精 确 版',font=f_note,fill=FADE)
    img.save(out)

OUT='/data/workspace/声律三十韵_精确版'
os.makedirs(OUT,exist_ok=True)
for i,(name,juan,head,rows) in enumerate(POEMS,1):
    p=f'{OUT}/{i:02d}_{name}.png'
    draw_one(name,juan,head,rows,p)
print('精确版单图',len(POEMS),'张')

# ---------------- 整卷总览 ----------------
def overview(fs,out,title,note,cols=5,CW=300,CH=401):
    LAB=64; GAP=16; PAD=40; TOP=148; BOT=64
    rows=(len(fs)+cols-1)//cols
    Wd=PAD*2+CW*cols+GAP*(cols-1)
    Hd=TOP+(CH+LAB)*rows+GAP*(rows-1)+BOT
    c=Image.new('RGB',(Wd,Hd),PAPER); d=ImageDraw.Draw(c)
    ft=ImageFont.truetype(FP,50); fs2=ImageFont.truetype(FP,21)
    fn=ImageFont.truetype(FP,24); fu=ImageFont.truetype(FP,18)
    d.text((PAD,28),title,font=ft,fill=INK)
    d.text((PAD,92),note,font=fs2,fill=FADE)
    d.line((PAD,134,Wd-PAD,134),fill=RED,width=2)
    for i,f in enumerate(fs):
        r,cc=divmod(i,cols); x=PAD+cc*(CW+GAP); y=TOP+r*(CH+LAB+GAP)
        im=Image.open(f).convert('RGB').resize((CW,CH),Image.LANCZOS)
        c.paste(im,(x,y)); d.rectangle((x,y,x+CW-1,y+CH-1),outline=LIGHT,width=1)
        nm=POEMS[i][0]; hd=POEMS[i][2]; jn=POEMS[i][1]
        d.text((x+4,y+CH+5),f'{i+1:02d} {nm}',font=fn,fill=RED)
        d.text((x+4,y+CH+34),f'{jn} · {hd}',font=fu,fill=INK)
        if i==15:
            ly=y-8; d.line((PAD,ly,Wd-PAD,ly),fill=RED,width=2)  # 第16格起下平声
    c.save(out); print('总览',out,c.size)

allfs=[f'{OUT}/{i:02d}_{p[0]}.png' for i,p in enumerate(POEMS,1)]
overview(allfs,'/data/workspace/声律三十韵_精确版总览.png',
 '声律启蒙 · 三十韵配图精确版整卷',
 'Pillow 分层作画 · 文字 / 朱点 / 印章按像素定位 · 无水印 · 可直接内嵌课页 · 第16格起为下平声')

# ---------------- 四支（上）末联专图 ----------------
# 讲义 lesson010：「末联是全段的重心……报答有两种：一种以命，一种以泪」
# 三排正图容不下十一字长联，依讲义全文另出一张专图。
MO_LIAN=[
 ('几 阵 秋 风 能 应 候','一 犁 春 雨 甚 知 时',
  'wind:-70,0,0.9 leaf:70,10,0.8','rain:-70,-10,0.8 flower:60,20,0.7'),
 ('智 伯 恩 深','国 士 吞 变 形 之 炭',
  'cup:-70,0,0.8 scroll:70,0,0.7','flame:0,0,1.0 stone:70,30,0.5'),
 ('羊 公 德 大','邑 人 竖 堕 泪 之 碑',
  'mountain:-70,0,0.7 person:70,0,0.7','stele:0,0,1.0 person:-70,20,0.7'),
]
draw_one('四支','上平声','末 联 专 图 · 恩 与 德',MO_LIAN,
         f'{OUT}/04b_四支_末联专图.png')
print('末联专图 done')
print('done')

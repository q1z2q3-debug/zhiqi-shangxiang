# -*- coding: utf-8 -*-
r"""
棱角原型 · facet_proto.py
验证「多棱角器形」需要什么改动，以及现有圆瓶近似的误差有多大。

现有 lathe：横截面恒为圆 r(y)，48 段均分，法线径向 → 无棱面。
本原型：横截面改为正 n 边形，半径按角度调制，法线按「面」恒定，
        UV 按面分区（每面 1/n），导出与适配器同格式网格 JSON。
"""
import os, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DATA = os.path.join(REPO, 'data')
FIG = os.path.join(REPO, 'figures')
FP = '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
def ft(s):
    try: return ImageFont.truetype(FP, s)
    except Exception: return ImageFont.load_default()

SEG = 48
Y_BOT, Y_TOP = -2.34, 1.38
HM = Y_TOP - Y_BOT

meta = json.load(open(os.path.join(DATA, 'pressure', 'P1_八方梅瓶.json'), encoding='utf-8'))
fs = np.array(meta['diag']['fs']); rh = np.array(meta['diag']['rh'])
prof = [(Y_TOP - float(f) * HM, float(r) * HM) for f, r in zip(fs, rh)]
cum = [0.0]
for a, b in zip(prof, prof[1:]):
    cum.append(cum[-1] + math.hypot(b[0]-a[0], b[1]-a[1]))
TOT = cum[-1]
ymax, ymin = prof[0][0], prof[-1][0]

def R_at(y):
    if y >= ymax: return prof[0][1]
    if y <= ymin: return prof[-1][1]
    for a, b in zip(prof, prof[1:]):
        lo, hi = min(a[0], b[0]), max(a[0], b[0])
        if lo <= y <= hi:
            t = (y - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t
    return 1.0

def lathe_facet(n):
    """正 n 边形横截面；SEG=48 对 n=8/6 均整除，棱正好落在段边界"""
    sector = 2 * math.pi / n
    half = math.pi / n
    pos, nrm, uv, part = [], [], [], []
    for j, (a, b) in enumerate(zip(prof, prof[1:])):
        v0, v1 = cum[j]/TOT, cum[j+1]/TOT
        for i in range(SEG):
            t0, t1 = 2*math.pi*i/SEG, 2*math.pi*(i+1)/SEG
            tm = (t0 + t1) * 0.5
            k = math.floor((tm + half) / sector)
            # 面法线：同一面内恒定，不随角度变 → 平面明暗
            nx, nz = math.sin(k*sector), math.cos(k*sector)
            L = math.sqrt(nx*nx + 0.45*0.45 + nz*nz)
            NN = [nx/L, 0.45/L, nz/L]
            def P(t, y):
                phi = t - k*sector
                rr = R_at(y) * math.cos(half) / max(math.cos(phi), 1e-6)
                return (rr*math.sin(t), y, rr*math.cos(t))
            def U(t):
                return ((k % n) + (t - k*sector + half)/sector) / n
            p00, p10 = P(t0, a[0]), P(t1, a[0])
            p11, p01 = P(t1, b[0]), P(t0, b[0])
            u0, u1 = U(t0), U(t1)
            # 绕序与引擎反向壳描边一致
            for px, pu in [(p00,(u0,v0)),(p11,(u1,v1)),(p10,(u1,v0)),
                           (p00,(u0,v0)),(p01,(u0,v1)),(p11,(u1,v1))]:
                pos.extend(px); nrm.extend(NN); uv.extend(pu); part.append(0)
    return dict(pos=pos, nrm=nrm, uv=uv, part=part,
                verts=len(pos)//3, faces=len(pos)//9, n=n)

def write_obj(G, path, name):
    L = ['# 棱角原型 · ' + name, 'o ' + name]
    for i in range(0, len(G['pos']), 3):
        L.append('v %.5f %.5f %.5f' % tuple(G['pos'][i:i+3]))
    for i in range(0, len(G['nrm']), 3):
        L.append('vn %.5f %.5f %.5f' % tuple(G['nrm'][i:i+3]))
    for i in range(0, len(G['uv']), 2):
        L.append('vt %.5f %.5f' % tuple(G['uv'][i:i+2]))
    open(path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')

def main():
    out = {}
    for n in (8, 6, 0):
        if n:
            G = lathe_facet(n)
            json.dump({'meiping': G}, open(os.path.join(DATA, 'meshes', '棱角网格_n%d.json' % n), 'w'))
            write_obj(G, os.path.join(DATA, 'meshes', '棱角网格_n%d.obj' % n), '正%d棱' % n)
            # 误差量化：棱面中心真半径 = R cos(pi/n)，圆瓶用 R
            e = 1 - math.cos(math.pi/n)
            out['n%d' % n] = dict(verts=G['verts'], faces=G['faces'],
                radius_overestimate=round(e*100, 2),
                pattern_compression=round((1-math.cos(math.pi/n))*100, 2),
                sector_deg=round(360/n, 2))
            print('n=%d 顶点 %d | 外接圆高估 %.2f%% | 纹样压缩 %.2f%% | 每棱面 %.1f°'
                  % (n, G['verts'], e*100, e*100, 360/n))
        else:
            out['n0_圆瓶'] = dict(radius_overestimate=0.0, pattern_compression=0.0)
    json.dump(out, open(os.path.join(DATA, 'pressure', '棱角量化.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)

    # ── 横截面对比图 ──
    W, H = 1200, 480
    c = Image.new('RGB', (W, H), '#EDE7D6'); d = ImageDraw.Draw(c)
    f26, f16, f13 = ft(26), ft(16), ft(13)
    d.text((20, 8), '棱角原型 · 横截面对比（同一条实测母线 r(f)）', font=f26, fill='#2B2620')
    d.line((20, 46, W-20, 46), fill='#2A5490', width=2)
    R = 165
    for idx, (cx, n, lab, col) in enumerate([
            (200, 0, '现有适配器：圆', '#2A5490'),
            (600, 8, '正八棱（八方梅瓶）', '#B33B2E'),
            (1000, 6, '正六棱（六方瓶）', '#4B7A3A')]):
        cy = 250
        pts = []
        for i in range(361):
            t = math.radians(i)
            if n == 0:
                rr = R
            else:
                sector = 2*math.pi/n; half = math.pi/n
                k = math.floor((t + half)/sector)
                rr = R*math.cos(half)/max(math.cos(t-k*sector), 1e-6)
            pts.append((cx + rr*math.sin(t), cy - rr*math.cos(t)))
        d.line(pts + [pts[0]], fill=col, width=3)
        # 外接圆虚线参照
        if n:
            box = (cx-R, cy-R, cx+R, cy+R)
            for a in range(0, 360, 10):
                t = math.radians(a); t2 = math.radians(a+5)
                d.line([(cx+R*math.sin(t), cy-R*math.cos(t)),
                        (cx+R*math.sin(t2), cy-R*math.cos(t2))], fill='#9AA8BC', width=1)
            d.ellipse(box, outline='#9AA8BC', width=1)
            # 标注高估区
            e = 1-math.cos(math.pi/n)
            d.line([(cx, cy), (cx, cy-R*math.cos(math.pi/n))], fill=col, width=2)
            d.text((cx+8, cy-R*math.cos(math.pi/n)-14), '真半径 R·cos(π/n)', font=f13, fill=col)
            d.line([(cx, cy), (cx, cy-R)], fill='#9AA8BC', width=2)
            d.text((cx+8, cy-R+4), '圆瓶 R', font=f13, fill='#6B7280')
        d.text((cx-110, 42), lab, font=f16, fill=col)
        sub = ('连续径向法线 · 无棱面' if n == 0 else
               '每面恒定法线 · 硬棱 · 外接圆高估 %.2f%%' % ((1-math.cos(math.pi/n))*100))
        d.text((cx-130, 420), sub, font=f13, fill='#2B2620')
    d.text((20, 452), '公式：r(θ)=R·cos(π/n)/cos(θ−k·2π/n)；SEG=48 对 n=8/6 整除，棱正好落在段边界，法线不混面',
           font=f13, fill='#B33B2E')
    c.save(os.path.join(FIG, '棱角原型_横截面对比.png'))
    print('横截面对比图已出')

    # ── 俯视线描：同心圆 vs 多边形 ──
    W2, H2 = 1200, 440
    c2 = Image.new('RGB', (W2, H2), '#FFFDF7'); d2 = ImageDraw.Draw(c2)
    d2.text((20, 8), '俯视设定稿 · 适配器现在画的是同心圆', font=f26, fill='#2B2620')
    for idx, (cx, n, lab, col) in enumerate([
            (200, 0, '适配器输出：同心圆', '#2A5490'),
            (600, 8, '应为正八边形', '#B33B2E'),
            (1000, 6, '应为正六边形', '#4B7A3A')]):
        cy = 240
        for rr, wd in [(150, 3), (110, 2), (48, 2)]:
            if n == 0:
                d2.ellipse((cx-rr, cy-rr, cx+rr, cy+rr), outline=col, width=wd)
            else:
                pts = []
                for kk in range(n):
                    t = 2*math.pi*kk/n + math.pi/n
                    pts.append((cx + rr*math.sin(t), cy - rr*math.cos(t)))
                d2.line(pts + [pts[0]], fill=col, width=wd)
        d2.text((cx-115, 400), lab, font=f16, fill=col)
    c2.save(os.path.join(FIG, '棱角原型_俯视线描.png'))
    print('俯视线描已出')

if __name__ == '__main__':
    main()

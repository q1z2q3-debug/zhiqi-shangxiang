# -*- coding: utf-8 -*-
"""
玉壶春式瓶 · 青花缠枝菊纹复刻 —— 资产层
沿用「矢量诗器」五态工作流：AI 设计稿 → 纹饰母本 → 矢量描摹 → 分水上色 → 上器
本脚本只产出资产，不碰页面引擎。
"""
import os, re, math, json, cv2, io
import numpy as np
from PIL import Image
import cairosvg

D = '/data/workspace/aether/玉壶春复刻'
Q = '/data/workspace/aether/矢量诗器'
W, H = 2048, 1024

def log(*a): print(*a)

# ────────────────────────────────────────────────────────────────
# 0. 三视设计线稿：彻底去右下角生成水印 + 纸底暖化
# ────────────────────────────────────────────────────────────────
p = os.path.join(D, '_三视_raw.jpg')
a = cv2.imread(p).astype(np.float32)
h, w = a.shape[:2]
a = cv2.resize(a, (2048, 1152), interpolation=cv2.INTER_LANCZOS4)
# 水印实测区：x 1880–2048 / y 1010–1152，用左侧同高干净纸底平移覆盖
x0, y0, x1, y1 = 1850, 1000, 2048, 1152
bw, bh = x1-x0, y1-y0
patch = a[y0:y1, x0-420:x0-420+bw].copy()
yy, xx = np.mgrid[0:bh, 0:bw]
edge = np.minimum.reduce([xx/14, (bw-1-xx)/14, yy/14, (bh-1-yy)/14])
al = np.clip(edge, 0, 1)[..., None]
a[y0:y1, x0:x1] = a[y0:y1, x0:x1]*(1-al) + patch*al
# 淡蓝工程纸 → 浅米工程纸（只作用于高亮纸底）
lum = a.mean(axis=2); paper = lum > 170
a[paper] = a[paper]*np.array([0.90, 0.985, 1.075], dtype=np.float32) + np.array([0, 2, 12], dtype=np.float32)
cv2.imwrite(os.path.join(D, '三视设计线稿.jpg'), np.uint8(np.clip(a, 0, 255)),
            [int(cv2.IMWRITE_JPEG_QUALITY), 93])
log('三视设计线稿 去印+暖化 OK')

# ────────────────────────────────────────────────────────────────
# 1. 青花母本：左右无缝循环
# ────────────────────────────────────────────────────────────────
base = cv2.imread(os.path.join(D, '母本_青花缠枝菊.jpg')).astype(np.float32)
assert base.shape[:2] == (H, W), base.shape
B = 128
cyc = base.copy()
for i in range(B):
    t = (i+1)/B
    cyc[:, W-B+i] = base[:, W-B+i]*(1-t) + base[:, i]*t
cyc[:, -1] = base[:, 0]
cv2.imwrite(os.path.join(D, '母本_循环.jpg'), np.uint8(np.clip(cyc, 0, 255)),
            [int(cv2.IMWRITE_JPEG_QUALITY), 93])
d0 = np.abs(base[:, -1].astype(float)-base[:, 0].astype(float)).mean()
d1 = np.abs(cyc[:, -1].astype(float)-cyc[:, 0].astype(float)).mean()
log('母本接缝列差分 %.3f → %.3f' % (d0, d1))

# ────────────────────────────────────────────────────────────────
# 2. 成品底图：字周只压高频（不涂白、不铺层，避免白贴片）
# ────────────────────────────────────────────────────────────────
def word_positions(fn):
    s = open(fn, encoding='utf-8').read()
    out = []
    for x, y in re.findall(r'translate\(([\d.]+),([\d.]+)\)', s):
        out.append((float(x), float(y)))
    return out

# 关键：净空蒙版不再用「每字一个大椭圆」（会留下一圈圈淡圆晕），
# 而是把两本书的书法字层栅格化，取真实字形 alpha，只推开笔画底下的枝蔓。
def glyph_alpha(fn):
    svg = open(os.path.join(D, fn), 'rb').read()
    png = cairosvg.svg2png(bytestring=svg, output_width=W, output_height=H)
    im = np.array(Image.open(io.BytesIO(png)).convert('RGBA'))
    return im[:, :, 3].astype(np.float32)/255.0

alpha = np.maximum(glyph_alpha('书法字_毛诗.svg'), glyph_alpha('书法字_四支.svg'))
# 白釉细描边本身已在 alpha 内；再向外轻扩 3px 作羽化过渡
alpha = cv2.dilate(alpha, np.ones((7, 7), np.uint8), iterations=1)
mask = cv2.GaussianBlur(alpha, (0, 0), 3.2)
mask = np.clip(mask, 0, 1)[..., None]
log('字形蒙版 覆盖像素占比 %.4f（椭圆版约 0.12）' % (mask > 0.15).mean())

lum = cyc.mean(axis=2)
dark = np.clip((226-lum)/132, 0, 1)[..., None]   # 白釉≈0 / 深钴蓝≈1
k = 0.88*mask*dark                            # 只提亮笔画底下的青料
fin = cyc + (255-cyc)*k                       # 字外纹样原样保留、无圆晕、无模糊
cv2.imwrite(os.path.join(D, '成品_缠枝菊.jpg'), np.uint8(np.clip(fin, 0, 255)),
            [int(cv2.IMWRITE_JPEG_QUALITY), 93])
log('成品底图 OK | 真实字形净空，字外纹样不动')

# ────────────────────────────────────────────────────────────────
# 3. 矢量描摹 / 分水上色（纯 SVG path + 半透明色块）
# ────────────────────────────────────────────────────────────────
gray = cv2.cvtColor(np.uint8(np.clip(cyc, 0, 255)), cv2.COLOR_BGR2GRAY)
ed = cv2.Canny(gray, 46, 132)
ed = cv2.dilate(ed, np.ones((2, 2), np.uint8), iterations=1)
cnts, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
paths = []
for c in cnts:
    if cv2.arcLength(c, True) < 34: continue
    ap = cv2.approxPolyDP(c, 1.7, True).reshape(-1, 2)
    if len(ap) < 3: continue
    d = 'M' + ' L'.join('%d %d' % (int(x), int(y)) for x, y in ap) + ' Z'
    paths.append('<path d="%s"/>' % d)
    if len(paths) >= 1900: break
log('矢量骨法 path', len(paths))

HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 1024" '
        'width="2048" height="1024">')
sk = (HEAD + '<rect width="2048" height="1024" fill="#F7FAF8"/>'
      '<g fill="none" stroke="#1B3E7A" stroke-width="2.1" '
      'stroke-linejoin="round" stroke-linecap="round" opacity="0.92">'
      + ''.join(paths) + '</g></svg>')
open(os.path.join(D, '素描_缠枝菊.svg'), 'w', encoding='utf-8').write(sk)

# 分水色块：按 26×13 网格采样母本青料浓度，生成矢量半透明块
# 分水：不用硬边矩形网格（会变马赛克），改为「白釉渐层底 + 柔化分水晕」
# 深料团中心从母本采样，用 radialGradient 羽化，无硬边、不刷灰颈肩
DEFS = ('<defs>'
 '<linearGradient id="glaze" x1="0" y1="0" x2="0" y2="1">'
 '<stop offset="0" stop-color="#EDF3F6"/><stop offset="0.16" stop-color="#F7FAF8"/>'
 '<stop offset="0.80" stop-color="#F7FAF8"/><stop offset="1" stop-color="#E9F1F4"/>'
 '</linearGradient>'
 '<radialGradient id="fen">'
 '<stop offset="0" stop-color="#2E5FA8" stop-opacity="0.26"/>'
 '<stop offset="0.55" stop-color="#5B86C4" stop-opacity="0.10"/>'
 '<stop offset="1" stop-color="#5B86C4" stop-opacity="0"/>'
 '</radialGradient></defs>')

fen = []
GX, GY = 16, 8
for r in range(GY):
    for c in range(GX):
        x0, x1 = c*W//GX, (c+1)*W//GX
        y0, y1 = r*H//GY, (r+1)*H//GY
        lum = cyc[y0:y1, x0:x1].mean(axis=2)
        deep = float((lum < 150).mean())
        if deep < 0.16: continue
        cx, cy = (x0+x1)//2, (y0+y1)//2
        rx, ry = int(70+90*deep), int(52+70*deep)
        fen.append('<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="url(#fen)"/>'
                   % (cx, cy, rx, ry))

co = (HEAD + DEFS + '<rect width="2048" height="1024" fill="url(#glaze)"/>'
      '<g>' + ''.join(fen) + '</g>'
      '<g fill="none" stroke="#122F63" stroke-width="2.4" '
      'stroke-linejoin="round" stroke-linecap="round" opacity="0.95">'
      + ''.join(paths) + '</g></svg>')
open(os.path.join(D, '上色_缠枝菊.svg'), 'w', encoding='utf-8').write(co)
log('矢量分水晕', len(fen), '处 | 白釉渐层 + 羽化径向，无硬边')

# ────────────────────────────────────────────────────────────────
# 4. 玉壶春式轮廓：撇口 / 细长颈 / 溜肩 / 垂腹 / 圈足外撇
#    UV 的 v 改用「轮廓累积弧长」而非线性 y，腹部纹样不被拉长
# ────────────────────────────────────────────────────────────────
PROFILE = [
 [-2.34, 0.60], [-2.28, 0.68], [-2.18, 0.58], [-2.02, 0.58],
 [-1.75, 0.80], [-1.40, 1.08], [-1.00, 1.33], [-0.65, 1.46],
 [-0.35, 1.44], [-0.05, 1.34], [ 0.18, 1.14], [ 0.35, 0.88],
 [ 0.48, 0.62], [ 0.56, 0.46], [ 0.75, 0.40], [ 0.95, 0.38],
 [ 1.15, 0.39], [ 1.28, 0.42], [ 1.34, 0.51], [ 1.38, 0.60],
]
SEG = 48
cum = [0.0]
for i in range(1, len(PROFILE)):
    dy = PROFILE[i][0]-PROFILE[i-1][0]
    dr = PROFILE[i][1]-PROFILE[i-1][1]
    cum.append(cum[-1]+math.hypot(dy, dr))
TOT = cum[-1]

def norm(v):
    L = math.sqrt(sum(x*x for x in v)) or 1
    return [x/L for x in v]

M = {'v': [], 'n': [], 'vt': [], 'f': [], 'tri': [], 'triN': [], 'triUV': [], 'triPart': []}
Y_BOT, Y_TOP = PROFILE[0][0], PROFILE[-1][0]

def R(y):
    if y <= PROFILE[0][0]: return PROFILE[0][1]
    if y >= PROFILE[-1][0]: return PROFILE[-1][1]
    for a, b in zip(PROFILE, PROFILE[1:]):
        if a[0] <= y <= b[0]:
            t = (y-a[0])/(b[0]-a[0])
            return a[1]+(b[1]-a[1])*t
    return 1.0

for j, (aa, bb) in enumerate(zip(PROFILE, PROFILE[1:])):
    y0, y1 = aa[0], bb[0]
    v0, v1 = cum[j]/TOT, cum[j+1]/TOT
    dr = (bb[1]-aa[1])/(y1-y0) if y1 != y0 else 0
    for i in range(SEG):
        t0, t1 = 2*math.pi*i/SEG, 2*math.pi*(i+1)/SEG
        u0, u1 = i/SEG, (i+1)/SEG
        def P(t, y): return (R(y)*math.sin(t), y, R(y)*math.cos(t))
        p00, p10, p11, p01 = P(t0, y0), P(t1, y0), P(t1, y1), P(t0, y1)
        for p0, p1, p2, uu in [(p00, p10, p11, ((u0, v0), (u1, v0), (u1, v1))),
                               (p00, p11, p01, ((u0, v0), (u1, v1), (u0, v1)))]:
            b0 = len(M['v'])//3+1
            for p, u in zip((p0, p1, p2), uu):
                rad = math.sqrt(p[0]**2+p[2]**2) or 1
                n = norm([p[0]/rad, -dr, p[2]/rad])
                M['v'] += [round(p[0], 5), round(p[1], 5), round(p[2], 5)]
                M['n'] += [round(x, 4) for x in n]
                M['vt'] += [round(u[0], 5), round(u[1], 5)]
            M['f'].append((b0, b0+1, b0+2))
            for p, u in zip((p0, p1, p2), uu):
                rad = math.sqrt(p[0]**2+p[2]**2) or 1
                nn = norm([p[0]/rad, -dr, p[2]/rad])
                M['tri'] += [round(p[0], 5), round(p[1], 5), round(p[2], 5)]
                M['triN'] += [round(x, 4) for x in nn]
                M['triUV'] += [round(u[0], 5), round(u[1], 5)]
                M['triPart'].append(0)
# 找母本里最干净的一块白釉，供口盖采样（瓶口内壁本就是素白釉）
bu, bv, best = 0.5, 0.5, -1e9
for rr in range(16):
    for cc in range(32):
        y0, y1 = rr*H//16, (rr+1)*H//16
        x0, x1 = cc*W//32, (cc+1)*W//32
        t = cyc[y0:y1, x0:x1]
        sc = t.mean()-0.65*t.std()
        if sc > best: best, bu, bv = sc, (cc+0.5)/32, 1-(rr+0.5)/16  # 纹理 v 与图像行反向
log('口盖白釉 UV', round(bu, 3), round(bv, 3))

# 口盖 / 底盖：顶盖绕序反转，俯视不再是一块黑圆
for y, r in [(Y_TOP, R(Y_TOP)), (Y_BOT, R(Y_BOT))]:
    for i in range(SEG):
        t0, t1 = 2*math.pi*i/SEG, 2*math.pi*(i+1)/SEG
        c = (0, y, 0); q1 = (r*math.sin(t1), y, r*math.cos(t1)); q2 = (r*math.sin(t0), y, r*math.cos(t0))
        p0, p1, p2 = (c, q2, q1) if y > 0 else (c, q1, q2)
        uv = (bu, bv) if y > 0 else (0, 0)
        b0 = len(M['v'])//3+1
        for p in (p0, p1, p2):
            M['v'] += [round(p[0], 5), round(p[1], 5), round(p[2], 5)]
            M['n'] += [0, 1 if y > 0 else -1, 0]; M['vt'] += [round(uv[0], 5), round(uv[1], 5)]
            M['tri'] += [round(p[0], 5), round(p[1], 5), round(p[2], 5)]
            M['triN'] += [0, 1 if y > 0 else -1, 0]
            M['triUV'] += [round(uv[0], 5), round(uv[1], 5)]; M['triPart'].append(0)
        M['f'].append((b0, b0+1, b0+2))

# OBJ
L = ['# 玉壶春式瓶 · 青花缠枝菊纹复刻 · lathe48 弧长UV',
     '# 生成：复刻_资产生成.py ｜ 单位：归一化建模坐标', 'o 玉壶春式瓶']
for i in range(0, len(M['v']), 3):
    L.append('v %.5f %.5f %.5f' % tuple(M['v'][i:i+3]))
for i in range(0, len(M['n']), 3):
    L.append('vn %.4f %.4f %.4f' % tuple(M['n'][i:i+3]))
for i in range(0, len(M['vt']), 2):
    L.append('vt %.5f %.5f' % tuple(M['vt'][i:i+2]))
for aa, bb, cc in M['f']:
    L.append('f %d/%d/%d %d/%d/%d %d/%d/%d' % (aa, aa, aa, bb, bb, bb, cc, cc, cc))
open(os.path.join(D, '玉壶春瓶_模型.obj'), 'w', encoding='utf-8').write('\n'.join(L)+'\n')

grid = {'meiping': {'pos': [round(x, 4) for x in M['tri']],
                    'nrm': [round(x, 4) for x in M['triN']],
                    'uv': [round(x, 4) for x in M['triUV']],
                    'part': M['triPart'],
                    'verts': len(M['tri'])//9*3, 'faces': len(M['f'])}}
json.dump(grid, open(os.path.join(D, '玉壶春_网格.json'), 'w', encoding='utf-8'),
          separators=(',', ':'))
log('玉壶春 OBJ/网格', len(M['v'])//3, '顶点 /', len(M['f']), '面 | 弧长UV总长 %.3f' % TOT)

# 5. 复制书法字层与设计稿引用
import shutil
for fn, dst in [('书法字_梅瓶_毛诗.svg', '书法字_毛诗.svg'),
                ('书法字_梅瓶_四支.svg', '书法字_四支.svg')]:
    t = open(os.path.join(Q, fn), encoding='utf-8').read()
    # 白釉细描边先画（paint-order:stroke），字身仍是深钴蓝，不是白底贴片
    t = t.replace('.zi{fill:#12305F;stroke:#12305F;stroke-width:5;',
                  '.zi{fill:#12305F;stroke:#F7FAF8;stroke-width:38;')
    open(os.path.join(D, dst), 'w', encoding='utf-8').write(t)
log('书法字层 已就位（白釉细描边） | 全部资产生成完毕 →', D)

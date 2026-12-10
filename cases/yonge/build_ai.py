# -*- coding: utf-8 -*-
"""咏鹅梅瓶 · AI 母本版

链路：AI 母本（白描长卷 / 青花上色）→ ① 平面线稿版面 → ② 矢量立体线稿（描摹投影）
      → ③ 上色（逆映射＋着色）→ ④ 单文件 3D

    python3 src/build_ai.py flat
    python3 src/build_ai.py solid
    python3 src/build_ai.py color
    python3 src/build_ai.py html
"""
import os
import sys
import math
import base64
import io

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B          # 器型 PROFILE / r_of / 线段工具 / svg_doc

ROOT = B.ROOT
OUT = B.OUT
REF = os.path.join(ROOT, 'ref')

# 母本
LINE_PNG = os.path.join(REF, 'ai_band_2.png')
COLOR_PNG = os.path.join(REF, 'ai_color_2.png')

# 母本各带在展开图中的位置（上起）→ 器身各段的目标位置
# 母本：口沿弦 0.03｜蕉叶 0.055-0.245｜云肩 0.28-0.43｜主景 0.45-0.72｜莲瓣 0.745-0.965
SRC = [0.000, 0.030, 0.050, 0.245, 0.272, 0.282, 0.430, 0.442, 0.452, 0.720,
       0.732, 0.748, 0.965, 1.000]
DST = [0.000, 0.028, 0.048, 0.196, 0.222, 0.232, 0.398, 0.412, 0.422, 0.712,
       0.726, 0.742, 0.962, 1.000]

OW, OH = 1300, 1420
CX, TOP, HPX = OW / 2, 96.0, 1180.0


# ------------------------------------------------------------------ 基础
# 母本四周有白边（左 24、右 21 px），直贴会在器身留一道白缝。
# 裁到两侧的纯白列（x=20 与 x=2162），让接缝落在空白处，缝内只余笔画断口。
CROP = (18, 1070, 20, 2162)      # top, bottom, left, right
WRAP = 150                       # 接缝交叉淡入的宽度（px）


def wrap_blend(a, k=WRAP):
    """把首尾 k 列交叉淡化再裁掉尾部 k 列 —— 拼成真正闭合的环，接缝只剩图样自身的连续性。"""
    a = a.astype(np.float32)
    H, W = a.shape[:2]
    k = min(k, W // 6)
    t = np.linspace(0, 1, k, dtype=np.float32)[None, :, None]
    out = a[:, :W - k].copy()
    out[:, :k] = a[:, :k] * t + a[:, W - k:] * (1 - t)
    return out


def load_tex(path, w=2172):
    im = Image.open(path).convert('RGB')
    if im.width != w:
        im = im.resize((w, int(round(w * im.height / im.width))), Image.LANCZOS)
    im = im.crop((CROP[2], CROP[0], CROP[3], CROP[1]))
    return wrap_blend(np.asarray(im)) / 255.0


def _bilinear(ta, fx, fy):
    TH, TW = ta.shape[:2]
    fx = np.clip(fx, 0, TW - 1.001)
    fy = np.clip(fy, 0, TH - 1.001)
    x0, y0 = np.floor(fx).astype(np.int32), np.floor(fy).astype(np.int32)
    wx, wy = (fx - x0)[..., None], (fy - y0)[..., None]
    return (ta[y0, x0] * (1 - wx) * (1 - wy) + ta[y0, x0 + 1] * wx * (1 - wy) +
            ta[y0 + 1, x0] * (1 - wx) * wy + ta[y0 + 1, x0 + 1] * wx * wy)


def field():
    """返回 (mask, u, v, nx, ny, nz)——一次算好，两种贴图共用。"""
    yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
    v = (yy - TOP) / HPX
    vv = np.clip(v, 0, 1)
    prof = np.array([B.r_of(t) for t in np.linspace(0, 1, 600)], dtype=np.float32)
    r = np.interp(vv, np.linspace(0, 1, 600), prof) * (HPX / B.H)
    dx = xx - CX
    sinp = np.clip(dx / np.maximum(r, 1e-3), -1, 1)
    mask = (v >= 0) & (v <= 1) & (np.abs(dx) <= r)
    u = (np.pi + np.arcsin(sinp)) / (2 * np.pi)
    dr = np.gradient(prof, 1.0 / 599)
    rp = np.interp(vv, np.linspace(0, 1, 600), dr)
    th = np.pi + np.arcsin(sinp)
    nx, ny, nz = np.sin(th), -rp, np.cos(th)
    return mask, u, vv, nx, ny, nz


def project(tex, mask, u, vv, shade=True, nx=0, ny=0, nz=0):
    """把展开纹理逆映射回器身。"""
    TH, TW = tex.shape[:2]
    vt = np.interp(vv, DST, SRC)          # 按带重排：带归其段
    col = _bilinear(tex, u * TW - 0.5, vt * TH - 0.5)
    if shade:
        L = np.array([-0.42, -0.50, 0.76], dtype=np.float32)
        L = L / np.linalg.norm(L)
        nl = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) + 1e-6
        lam = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / nl, 0, 1)
        Hv = (L + np.array([0, 0, 1], dtype=np.float32)); Hv = Hv / np.linalg.norm(Hv)
        spec = np.clip((nx * Hv[0] + ny * Hv[1] + nz * Hv[2]) / nl, 0, 1) ** 34
        rim = (1 - np.abs(nz / nl)) ** 3.4
        col = col * (0.90 + 0.20 * lam)[..., None]
        col = col + spec[..., None] * 0.16
        col = col + rim[..., None] * 0.05 * np.array([0.80, 0.86, 1.0], dtype=np.float32)
    col = np.clip(col, 0, 1)
    rgba = np.dstack([col, mask.astype(np.float32)])
    img = Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA')
    page = Image.new('RGBA', (OW, OH), (253, 251, 244, 255))
    page.alpha_composite(img)
    return page


def finish(page):
    """补口沿与足底。"""
    from PIL import ImageDraw
    d = ImageDraw.Draw(page, 'RGBA')
    rr = B.r_of(0.0) * (HPX / B.H)
    d.ellipse([CX - rr, TOP - rr * 0.26, CX + rr, TOP + rr * 0.26],
              fill=(132, 147, 170, 255), outline=(38, 60, 92, 255), width=3)
    d.ellipse([CX - rr + 7, TOP - rr * 0.26 + 4, CX + rr - 7, TOP + rr * 0.26 - 4],
              fill=(86, 101, 126, 255))
    rr2 = B.r_of(1.0) * (HPX / B.H)
    d.ellipse([CX - rr2, TOP + HPX - rr2 * 0.13, CX + rr2, TOP + HPX + rr2 * 0.13],
              fill=(250, 247, 240, 255), outline=(38, 60, 92, 255), width=2)
    return page


# ------------------------------------------------------------------ ① 平面线稿版面
def cmd_flat():
    k = 0.80
    pad = 70
    bw = 2172 * k
    sheet_w = 300 + pad * 3 + bw
    sheet_h = 1086 * k + pad * 2 + 150

    im = Image.open(LINE_PNG).convert('RGB')
    im = im.resize((1560, int(round(1560 * im.height / im.width))), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=88)
    b64 = base64.b64encode(buf.getvalue()).decode()
    prof = []
    for i in range(121):
        v = i / 120
        prof.append((160 + B.r_of(v) * 0.60, 118 + v * 1086 * k))
    for i in range(120, -1, -1):
        v = i / 120
        prof.append((160 - B.r_of(v) * 0.60, 118 + v * 1086 * k))

    x0 = 160 + B.RMAX * 0.6 + pad
    parts = [
        '<text x="%.0f" y="48" font-size="25" fill="#26405c">'
        '咏鹅梅瓶 · 平面展开线稿（母本：AI 白描长卷 · 上为口沿，下为足）</text>' % pad,
        '<image x="%.1f" y="118" width="%.1f" height="%.1f" '
        'href="data:image/png;base64,%s"/>' % (x0, bw, 1086 * k, b64),
        '<rect x="%.1f" y="118" width="%.1f" height="%.1f" fill="none" stroke="#c9d3dc"/>'
        % (x0, bw, 1086 * k),
        '<path d="%s" fill="none" stroke="#26405c" stroke-width="1.6"/>' % B.P(prof),
        '<line x1="160" y1="106" x2="160" y2="%.0f" stroke="#9aa6b2" stroke-width="0.8" '
        'stroke-dasharray="6 6"/>' % (118 + 1086 * k + 16),
        '<text x="160" y="%.0f" text-anchor="middle" font-size="15" fill="#6b7c8f">剖面</text>'
        % (118 + 1086 * k + 46),
    ]
    for xx, lab in ((x0, 'u=0'), (x0 + bw, 'u=1')):
        parts.append('<line x1="%.1f" y1="96" x2="%.1f" y2="%.1f" stroke="#b4472f" '
                     'stroke-width="1" stroke-dasharray="5 5"/>' % (xx, xx, 118 + 1086 * k + 8))
        parts.append('<text x="%.1f" y="88" text-anchor="middle" font-size="13" '
                     'fill="#b4472f">%s</text>' % (xx, lab))
    parts.append('<text x="%.1f" y="%.0f" font-size="13" fill="#6b7c8f">'
                 '接缝：u=0 与 u=1 同一条缝，落在器背。展开为等角展开（1 格 u = 1/360 周长），'
                 '故颈、胫的蕉叶与莲瓣在图中被横向拉宽，上器后按 r(v) 缩回。</text>'
                 % (x0, 118 + 1086 * k + 46))
    svg = B.svg_doc(sheet_w, sheet_h, ''.join(parts), '#fdfbf4')
    p = os.path.join(OUT, '01_平面线稿.svg')
    open(p, 'w', encoding='utf-8').write(svg)
    import cairosvg
    cairosvg.svg2png(url=p, write_to=os.path.join(OUT, '01_平面线稿.png'),
                     output_width=1900, background_color='#fdfbf4')
    print('flat ok')


# ------------------------------------------------------------------ ② 矢量立体线稿
def _trace(png_path, ink='#1b3a63', eps=0.9, min_area=6.0, scale=1.0, thr=214, gain=2.1):
    """描摹成 SVG 路径（外廓 + 孔洞，evenodd 填充）。"""
    import cv2
    g = cv2.imread(png_path, cv2.IMREAD_GRAYSCALE).astype(np.float32)
    g = 255 - np.clip((255 - g) * gain, 0, 255)          # 加粗提黑
    g = np.clip(g, 0, 255).astype(np.uint8)
    bw = (g < thr).astype(np.uint8) * 255
    cs, _ = cv2.findContours(bw, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    d = []
    n = 0
    for c in cs:
        if cv2.contourArea(c) < min_area:
            continue
        ap = cv2.approxPolyDP(c, eps, True).reshape(-1, 2)
        if len(ap) < 3:
            continue
        d.append('M' + ' '.join('%.1f %.1f' % (x * scale, y * scale) for x, y in ap) + 'Z')
        n += len(ap)
    return '<path d="%s" fill="%s" fill-rule="evenodd" fill-opacity="1"/>' % (' '.join(d), ink), n


def cmd_solid():
    tex = load_tex(LINE_PNG)
    mask, u, vv, nx, ny, nz = field()
    page = finish(project(tex, mask, u, vv, shade=False))
    raw = os.path.join(OUT, '_solid_raster.png')
    page.convert('RGB').save(raw)

    path, npts = _trace(raw, ink='#1b3a63', eps=1.0, min_area=4.0)
    # 轮廓单独用矢量重描，保证边缘干净
    sil = []
    for i in range(121):
        v = i / 120
        sil.append((CX + B.r_of(v) * (HPX / B.H), TOP + v * HPX))
    for i in range(120, -1, -1):
        v = i / 120
        sil.append((CX - B.r_of(v) * (HPX / B.H), TOP + v * HPX))
    head = ('<text x="42" y="46" font-size="24" fill="#26405c">'
            '咏鹅梅瓶 · 矢量立体线稿（母本描摹 → 正交柱面投影）</text>')
    body = (path +
            '<path d="%s" fill="none" stroke="#1b3a63" stroke-width="2.2"/>' % B.P(sil))
    svg = B.svg_doc(OW, OH, head + body, '#fdfbf4')
    p = os.path.join(OUT, '02_立体线稿.svg')
    open(p, 'w', encoding='utf-8').write(svg)
    import cairosvg
    cairosvg.svg2png(url=p, write_to=os.path.join(OUT, '02_立体线稿.png'),
                     output_width=1200, background_color='#fdfbf4')
    print('solid ok', npts, 'pts', round(os.path.getsize(p) / 1024), 'KB')


# ------------------------------------------------------------------ ③ 上色
def cmd_color():
    tex = load_tex(COLOR_PNG)
    mask, u, vv, nx, ny, nz = field()
    page = finish(project(tex, mask, u, vv, shade=True, nx=nx, ny=ny, nz=nz))
    page.convert('RGB').save(os.path.join(OUT, '03_上色.png'))
    Image.open(COLOR_PNG).convert('RGB').resize((2048, 1024), Image.LANCZOS).save(
        os.path.join(OUT, '03_展开贴图.png'))
    print('color ok')


# ------------------------------------------------------------------ ④ 单文件 3D
def _b64(path, w=1536):
    im = Image.open(path).convert('RGB')
    im = im.resize((w, int(round(w * im.height / im.width))), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=88)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def cmd_html():
    three = open('/home/user/Doubao/chats/38459344203890434/zhiqi-shangxiang/'
                 'cases/yuhuchun/vendor/three.min.js', encoding='utf-8').read()
    tex_line = _b64(LINE_PNG, 1400)
    tex_col = _b64(COLOR_PNG, 1800)

    flat_svg = open(os.path.join(OUT, '01_平面线稿.svg'), encoding='utf-8').read()
    solid_svg = open(os.path.join(OUT, '02_立体线稿.svg'), encoding='utf-8').read()
    for tag in ('<?xml version="1.0" encoding="UTF-8"?>',):
        flat_svg = flat_svg.replace(tag, ''); solid_svg = solid_svg.replace(tag, '')
    prof = [[round(B.r_of(i / 160.0), 2), round((1 - i / 160.0) * B.H, 2)] for i in range(161)]
    tpl = open(os.path.join(B.HERE, 'template.html'), encoding='utf-8').read()
    col_b64 = base64.b64encode(open(os.path.join(OUT, '03_上色.png'), 'rb').read()).decode()
    html = (tpl.replace('__THREE__', three).replace('__TEX_LINE__', tex_line)
               .replace('__TEX_COL__', tex_col).replace('__PROF__', repr(prof))
               .replace('__FLAT__', flat_svg).replace('__SOLID__', solid_svg)
               .replace('__COLOR_PNG__', col_b64))
    p = os.path.join(OUT, '04_咏鹅梅瓶.html')
    open(p, 'w', encoding='utf-8').write(html)
    print('html ok', round(os.path.getsize(p) / 1048576, 2), 'MB')



# ------------------------------------------------------------------ ⑤ 拓扑 / 浮绘版
def _ink_alpha(w=1500):
    """把白描母本转成「墨线=亮」的灰度图，给 alphaMap 用。"""
    im = Image.open(LINE_PNG).convert('L').crop((CROP[2], CROP[0], CROP[3], CROP[1]))
    im = im.resize((w, int(round(w * im.height / im.width))), Image.LANCZOS)
    a = 255.0 - np.asarray(im).astype(np.float32)
    a = wrap_blend(a[..., None])[..., 0]
    a = np.clip((a - 26) * 2.0, 0, 255).astype(np.uint8)
    out = Image.fromarray(a, 'L')
    buf = io.BytesIO(); out.save(buf, 'JPEG', quality=92)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def cmd_html_topo():
    three = open('/home/user/Doubao/chats/38459344203890434/zhiqi-shangxiang/'
                 'cases/yuhuchun/vendor/three.min.js', encoding='utf-8').read()
    flat_svg = open(os.path.join(OUT, '01_平面线稿.svg'), encoding='utf-8').read().replace(
        '<?xml version="1.0" encoding="UTF-8"?>', '')
    solid_svg = open(os.path.join(OUT, '02_立体线稿.svg'), encoding='utf-8').read().replace(
        '<?xml version="1.0" encoding="UTF-8"?>', '')
    prof = [[round(B.r_of(i / 160.0), 2), round((1 - i / 160.0) * B.H, 2)] for i in range(161)]
    col_b64 = base64.b64encode(open(os.path.join(OUT, '03_上色.png'), 'rb').read()).decode()
    tpl = open(os.path.join(B.HERE, 'template_topo.html'), encoding='utf-8').read()
    html = (tpl.replace('__THREE__', three)
               .replace('__TEX_COL__', _b64(COLOR_PNG, 1600))
               .replace('__TEX_LINE__', _b64(LINE_PNG, 800))
               .replace('__TEX_ALPHA__', _ink_alpha(1500))
               .replace('__PROF__', repr(prof))
               .replace('__FLAT__', flat_svg).replace('__SOLID__', solid_svg)
               .replace('__COLOR_PNG__', col_b64))
    p = os.path.join(OUT, '05_咏鹅梅瓶_拓扑浮绘.html')
    open(p, 'w', encoding='utf-8').write(html)
    print('html_topo ok', round(os.path.getsize(p) / 1048576, 2), 'MB')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'flat'
    {'flat': cmd_flat, 'solid': cmd_solid, 'color': cmd_color, 'html': cmd_html, 'html2': cmd_html_topo}[cmd]()
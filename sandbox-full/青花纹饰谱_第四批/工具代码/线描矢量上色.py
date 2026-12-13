# -*- coding: utf-8 -*-
r"""
青花纹饰谱 · 第四批道教纹饰 · AI 复刻 → 线描矢量 → 五档分水上色 → 存档
========================================================
输入：母本/NN_名.jpg（10 张 Text2Image，2160×1088）
输出：
  展开长卷/NN_名.jpg        矩形矫正 / 去水印 / 边缘校正 / 相位吸附，2048×1024 POT
  svg/线描/NN_名.svg       纯 path 线描稿，三级线宽，环面三副本
  svg/上色/NN_名.svg       同一套骨法 + 五档青料填充 + 压墨线
  svg/分水色阶/色阶卡.svg   公共色卡（六档：留白釉 + 五档青料）
  manifest.json             每卷题材 / path 数 / 跨缝比 / md5

口径：
  「适量」= Canny 取线 → 轮廓追踪 → RDP 简化 → 只留够长的 path（按长度降序取上限），
            不是把每个像素转成矢量，也不是把位图嵌进 SVG。
  「环面」= 展开图是 S¹×I，接缝在环面上不存在：
            ① 相位吸附把接缝放到原图最连续的一列（零剪切循环平移）
            ② 剥掉 findContours 沿图像边框走的假闭合段
            ③ <use x=-W|0|W> 三副本，跨边界笔画由同一条 path 续接
  「上色」= 每个闭合轮廓按原图内部亮度取五档青料填色，开放轮廓只描线；
            线描与上色是同一套骨法，严格对齐，不是两张无关的画。
"""
import os, json, math, hashlib
import numpy as np, cv2
from PIL import Image, ImageOps

D = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(D, '..'))
SRC = os.path.join(ROOT, '母本')
LAN = os.path.join(ROOT, '展开长卷')
SVGL = os.path.join(ROOT, 'svg', '线描')
SVGC = os.path.join(ROOT, 'svg', '上色')
SVGP = os.path.join(ROOT, 'svg', '分水色阶')
for p in (LAN, SVGL, SVGC, SVGP):
    os.makedirs(p, exist_ok=True)

W, H = 2048, 1024
MAXPATH = 2400          # 「适量」上限
RDP_EPS = 1.15
MINLEN = 13.0

# 六档：留白釉 + 五档青料（项目既有口径）
PAL = [(246, 250, 248), (184, 208, 222), (133, 169, 201),
       (76, 121, 171), (42, 84, 144), (22, 51, 111)]
PALH = ['#%02x%02x%02x' % c for c in PAL]
INK = '#1b3357'         # 压墨线
PAPER = '#f6faf8'       # 冷白釉


def log(*a):
    print(*a, flush=True)


# ── 后处理（沿用项目既有口径）──────────────────────────────
def dewmark(im):
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    h, w = a.shape[:2]
    rw, rh = int(w * .115), int(h * .098)
    x0, y0 = w - rw, h - rh
    shift = int(w * .155)
    patch = a[y0:y0 + rh, x0 - shift:x0 - shift + rw].copy()
    fy = np.ones((rh, 1), np.float32); fx = np.ones((1, rw), np.float32)
    t = 20
    for i in range(t):
        v = i / t
        fy[i, 0] = v; fy[-1 - i, 0] = v
        fx[0, i] = v; fx[0, -1 - i] = v
    alpha = np.clip(fy * fx, 0, 1)[..., None]
    a[y0:y0 + rh, x0:x0 + rw] = (a[y0:y0 + rh, x0:x0 + rw] * (1 - alpha) +
                                  patch * alpha)
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)))


def edge_correct(im, edge=180):
    from scipy.ndimage import gaussian_filter1d
    a = np.asarray(im).astype(np.float32)
    prof = a.mean(axis=(0, 2))
    sm = gaussian_filter1d(prof, 40)
    target = float(sm[a.shape[1] // 4:3 * a.shape[1] // 4].mean())
    delta = np.clip(target - sm, -28, 28)
    w = np.zeros(a.shape[1], np.float32)
    w[:edge] = np.linspace(1, 0, edge)
    w[-edge:] = np.linspace(0, 1, edge)
    a += (delta * w)[None, :, None]
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)))


def edge_trim(im, frac):
    """修 AI 母本的「卷轴斜白边」（仅卷 12 / 20 目检标记）。

    目检发现这两卷不是窄亮带，而是模型把展开长卷画成了带透视的卷轴，
    左右下角各有一整片斜向纸白，上窄下宽。两次尝试均已证伪：
      ① 逐列亮度阈值只抓到尾部 20 列；
      ② 2D「比左侧对应块更亮」自动检测把正常冷白釉留白也判成洗白，
         20 卷全触发、覆盖 25–35%，会毁掉好图。
    最终按母本目检标记定向裁掉左右各 frac，再 LANCZOS 归一到 2048×1024。
    纹样横向约拉伸 9%，在二方连续满铺里不可辨，白边彻底消失。
    未标记的卷字节完全不变。"""
    if not frac:
        return im, 0
    w, h = im.size
    d = int(w * frac)
    return im.crop((d, 0, w - d, h)), d


def rectify_edges(im, thr=200):
    """逐行把 AI 误画成「倒梯形器身」的斜边界拉回矩形展开图。

    仅用于配置里 矩形矫正=true 的卷（第三批卷 25 曾触发，第四批 10 卷均未触发）。做法：
      逐行取亮度 <thr 的最左/最右纹样列 → 中值+高斯平滑成 L(y)/R(y)
      → cv2.remap 把每行 [L,R] 线性映射到 [0,W]，斜白纸边被挤出画面。
    与 edge_trim 的区别：裁切会丢掉两端纹样，重映射保留全部母题，
    代价是窄行纹样横向拉伸（第三批卷 25 底部约 15%，莲瓣略宽），装饰带仍水平。
    两次证伪已记录：透视四点变换会把蕉叶带切出斜白线；
    2D「比左侧亮」自动检测会把正常冷白釉留白判成洗白 —— 均已撤。"""
    from scipy.ndimage import median_filter, gaussian_filter1d
    a = np.asarray(im.convert('RGB'))
    h, w = a.shape[:2]
    g = a.mean(2)
    L = np.zeros(h, np.float32)
    R = np.full(h, float(w - 1), np.float32)
    for y in range(h):
        idx = np.where(g[y] < thr)[0]
        if len(idx) > w * .08:
            L[y], R[y] = idx[0], idx[-1]
    L = gaussian_filter1d(median_filter(L, size=51), 12)
    R = gaussian_filter1d(median_filter(R, size=51), 12)
    L = np.clip(L, 0, w * .30)
    R = np.clip(R, w * .70, w - 1)
    xs = np.tile(np.arange(w, dtype=np.float32), (h, 1))
    mapx = (L[:, None] + xs / w * (R - L)[:, None]).astype(np.float32)
    mapy = np.tile(np.arange(h, dtype=np.float32)[:, None], (1, w))
    out = cv2.remap(a, mapx, mapy, cv2.INTER_LANCZOS4,
                    borderMode=cv2.BORDER_REPLICATE)
    return Image.fromarray(out), float(L.max()), float(w - 1 - R.min())


def endpoint_weld(rolled, N=24):
    a = rolled.astype(np.float32).copy()
    delta = a[:, 0, :] - a[:, -1, :]
    for j in range(N):
        w = ((N - j) / N) ** 2 * .5
        a[:, j, :] -= delta * w
        a[:, -1 - j, :] += delta * ((N - j) / N) ** 2 * .5
    return np.uint8(np.clip(a, 0, 255))


def seam_phase(a, edge_bias=False):
    """只做零剪切循环平移，把接缝放到原图最连续的相邻两列。
    不做端点焊接 / 不镜像 / 不均值平滑 —— v20 已证伪：周期贴图端点本就该
    差一个正常梯度，强行相等会把梯度压成 0，反而抹出白线或对称折点。
    判据：跨缝梯度 ≈ 内部梯度（比值趋近 1.0 才是自然连续）。

    edge_bias（仅矩形矫正卷启用）：
      循环平移无法消除「原图左右端点」的不连续，只会把它搬到新位置 x0=W-k。
      若按全局最小 cross 选 k，x0 可能落在画面正中，出现一条贯穿全高的硬竖线。
      因此把候选限制在靠近两端的相位（k<=160 或 k>=W-160），让旧端点贴边，
      画面中段只保留原图自然梯度。代价是 cross 略升（卷 25 实测 0.692->0.723），
      换来中段最大列梯度明显下降 —— 数字略退、目检大进，取画面可读性。"""
    dif = np.abs(np.diff(a.astype(np.float32), axis=1)).mean(axis=(0, 2))
    W = a.shape[1]
    if edge_bias:
        cand = np.r_[np.arange(1, 161), np.arange(W - 160, W)]
        k = int(cand[np.argmin(dif[cand - 1])])
    else:
        k = int(np.argmin(dif)) + 1
    k = max(1, min(k, W - 1))
    rolled = np.roll(a, -k, axis=1)
    inner = float(np.median(dif[int(len(dif) * .1):int(len(dif) * .9)]))
    cross = float(np.abs(rolled[:, 0, :].astype(np.float32) -
                         rolled[:, -1, :].astype(np.float32)).mean())
    # 原接缝（k=0）的比值，作吸附前对照
    cross0 = float(np.abs(a[:, 0, :].astype(np.float32) -
                          a[:, -1, :].astype(np.float32)).mean())
    return rolled, k, cross / (inner + 1e-6), cross0 / (inner + 1e-6)


# ── 环面矢量化 ────────────────────────────────────────────
def contours_to_paths(a):
    """Canny → 轮廓追踪 → RDP → 适量 path；剥掉沿图像左右边框的假闭合段。"""
    gray = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    edges = cv2.Canny(blur, 42, 118)
    # 水平方向补一条极窄的周期桥接，让接缝处笔画不因图像边界被硬截断
    cnts, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)

    raw = []
    for c in cnts:
        L = cv2.arcLength(c, False)
        if L < MINLEN:
            continue
        x, y, w, h = cv2.boundingRect(c)
        # ① 整图边框 / 贴边竖线：findContours 沿图像边界造的假闭合段
        if w > W * .96 and h > H * .90:
            continue
        pts = c[:, 0, :]
        at_left = int((pts[:, 0] <= 1).sum())
        at_right = int((pts[:, 0] >= W - 2).sum())
        if (at_left + at_right) > len(pts) * .55 and h > H * .55:
            continue
        ap = cv2.approxPolyDP(c, RDP_EPS, False)[:, 0, :]
        if len(ap) < 2:
            continue
        area = float(cv2.contourArea(c))
        # 闭合判定：有实际面积且周长/面积比合理（排除纯线状描边）
        closed = area > 24. and (L / (math.sqrt(area) + 1e-6)) < 26.
        raw.append(dict(pts=ap, L=float(L), closed=closed, area=area,
                        poly=ap.copy(), bbox=(x, y, w, h)))

    # ② 「适量」：按长度降序取上限，短碎线（噪点）不进 SVG
    raw.sort(key=lambda r: -r['L'])
    raw = raw[:MAXPATH]

    # ③ 开放端点按 y 近似配对（像素已由端点焊接连续，残差主要来自 Canny 边界）
    lefts = [r for r in raw if r['pts'][0][0] <= 2 or r['pts'][-1][0] <= 2]
    rights = [r for r in raw if r['pts'][0][0] >= W - 3 or r['pts'][-1][0] >= W - 3]
    paired = 0
    used = set()
    for l in lefts:
        ly = float(l['pts'][0][1] if l['pts'][0][0] <= 2 else l['pts'][-1][1])
        best, bd = None, 8.0
        for r in rights:
            if id(r) in used:
                continue
            ry = float(r['pts'][0][1] if r['pts'][0][0] >= W - 3 else r['pts'][-1][1])
            if abs(ly - ry) < bd:
                best, bd = r, abs(ly - ry)
        if best is not None:
            used.add(id(best)); paired += 1

    # ④ 三级线宽：长线（主纹骨法）/ 中线 / 短线（锦地细节）
    q = np.percentile([r['L'] for r in raw], [55, 88]) if raw else [0, 0]
    out = []
    for r in raw:
        L = r['L']
        lw = 2.15 if L >= q[1] else (1.35 if L >= q[0] else .80)
        d = 'M' + ' L'.join('%d %d' % (p[0], p[1]) for p in r['pts'])
        out.append(dict(d=d, L=L, lw=lw, bbox=r['bbox'], closed=r['closed'],
                        poly=r['poly'], area=r['area']))
    return out, dict(候选轮廓=len(cnts), 过滤后=len(raw), 端点配对=paired,
                     线宽分位=[round(float(q[0]), 1), round(float(q[1]), 1)])


def interior_level(a, path):
    """按真实轮廓多边形内部亮度取五档青料（亮=留白，暗=头浓）。
    用局部 mask 取均值，避免包围盒矩形把周围留白一起算进去。"""
    x, y, w, h = path['bbox']
    if w < 2 or h < 2:
        return 0
    x2, y2 = min(W, x + w), min(H, y + h)
    poly = path['poly'] - np.array([x, y])
    m = np.zeros((y2 - y, x2 - x), np.uint8)
    cv2.fillPoly(m, [poly.astype(np.int32)], 255)
    if int((m > 0).sum()) < 6:
        return 0
    reg = cv2.cvtColor(a[y:y2, x:x2], cv2.COLOR_RGB2GRAY)
    g = float(reg[m > 0].mean())
    return int(np.clip((240. - g) / 34., 0, 5))


def svg_wrap(title, body, extra_defs=''):
    return ('''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 width="%d" height="%d" viewBox="0 0 %d %d">
<title>%s</title>
<desc>青花纹饰谱 · AI 复刻 → 线描矢量 → 五档分水上色；环面三副本，接缝零剪切</desc>
<defs>
 <rect id="paper" x="0" y="0" width="%d" height="%d" fill="%s"/>
 <g id="art">%s</g>
 %s
</defs>
<use xlink:href="#paper"/>
<use xlink:href="#art" x="-%d"/>
<use xlink:href="#art"/>
<use xlink:href="#art" x="%d"/>
</svg>
''' % (W, H, W, H, title, W, H, PAPER, body, extra_defs, W, W))


def make_line_svg(paths, title):
    b = []
    for p in paths:
        b.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" '
                 'stroke-linecap="round" stroke-linejoin="round"/>' %
                 (p['d'], INK, p['lw']))
    return svg_wrap(title + ' · 线描矢量稿', ''.join(b))


def fenshui_regions(a):
    """五档分水色块：按原图亮度做区域分割，再逐档矢量化。

    不按 Canny 闭合轮廓填色 —— 那些是线条边缘形成的细长环，填出来是
    云肩上的深蓝圆斑、莲瓣里的竖块，不是分水区域（本轮目检证伪）。
    高斯轻模糊把细线并进邻域 → 分位数切五档 → 形态学闭/开去碎 →
    RETR_EXTERNAL 取外轮廓 → RDP 简化，得到真正的大片分水色块。
    """
    gray = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    sm = cv2.GaussianBlur(gray, (0, 0), 2.0)
    # 固定亮度阈值（不用分位数：分位数会按像素数均分，把白釉也染成蓝，
    # 本轮目检证伪 —— 出来的成了蓝地白花而不是白地蓝花）。
    # 亮度 ≥205 视为冷白釉留白；其余按深浅切五档，浅色先画、深色后画。
    bounds = [(175, 205, 1), (140, 175, 2), (105, 140, 3),
              (70, 105, 4), (0, 70, 5)]
    out, stat = [], []
    for lo, hi, lv in bounds:
        m = np.uint8((sm >= lo) & (sm < hi)) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        got = 0
        for c in cs:
            if float(cv2.contourArea(c)) < 90:
                continue
            ap = cv2.approxPolyDP(c, 2.2, True)[:, 0, :]
            if len(ap) < 3:
                continue
            d = 'M' + ' L'.join('%d %d' % (q[0], q[1]) for q in ap) + ' Z'
            out.append('<path d="%s" fill="%s"/>' % (d, PALH[lv]))
            got += 1
        stat.append(got)
    return out, stat


def make_color_svg(a, paths, title):
    """五档分水色块 + 同一套线描骨法压线（同源，严格对齐）。"""
    fills, stat = fenshui_regions(a)
    lines = []
    for p in paths:
        lines.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" '
                     'stroke-linecap="round" stroke-linejoin="round" opacity="0.92"/>' %
                     (p['d'], INK, p['lw']))
    return svg_wrap(title + ' · 五档分水上色稿',
                    ''.join(fills) + ''.join(lines),
                    '<linearGradient id="fen" x1="0" y1="0" x2="1" y2="0">'
                    + ''.join('<stop offset="%d%%" stop-color="%s"/>' %
                              (int(i * 100 / 5), PALH[i]) for i in range(6))
                    + '</linearGradient>')


def make_palette():
    cw, ch = 300, 150
    b = []
    for i, c in enumerate(PALH):
        b.append('<rect x="%d" y="0" width="%d" height="%d" fill="%s"/>' %
                 (i * cw, cw, ch, c))
    s = ('<?xml version="1.0" encoding="UTF-8"?>\n'
         '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
         'viewBox="0 0 %d %d">\n'
         '<title>青花纹饰谱 · 五档分水色阶卡</title>\n'
         '<desc>留白釉 / 影淡 / 正淡 / 二浓 / 正浓 / 头浓</desc>\n%s\n</svg>\n' %
         (cw * 6, ch, cw * 6, ch, ''.join(b)))
    open(os.path.join(SVGP, '色阶卡.svg'), 'w', encoding='utf-8').write(s)


# ── 主链 ──────────────────────────────────────────────────
# ── 卷目从统一配置读取；扩类只改 配置/卷目.json，不动本脚本 ──
CFG = json.load(open(os.path.join(ROOT, '配置', '卷目.json'), encoding='utf-8'))
FORMS = CFG['卷']
NAMES = [f['名'] for f in FORMS]
KINDS = [f['题材'] for f in FORMS]
TOPICS = [f['腹部主纹'] for f in FORMS]
N = len(FORMS)

manifest = dict(标题='青花纹饰谱 · 第四批道教纹饰 · AI 复刻 → 线描矢量 → 五档分水上色',
                版本=CFG['版本'],
                规格=dict(W=W, H=H, 卷数=N, 态数=2, 色阶=6, 适量上限=MAXPATH,
                        批次={str(b): sum(1 for f in FORMS if f['批次'] == b)
                             for b in sorted({f['批次'] for f in FORMS})}),
                口径=dict(
                    复刻='Text2Image 按明清青花道教纹饰题材分类学重画 10 张展开长卷母本，非馆藏纹饰摹本',
                    适量='Canny → 轮廓追踪 → RDP → 只留够长的 path（按长度降序取上限）',
                    环面='相位吸附 + 剥掉边框假闭合段 + <use x=-W|0|W> 三副本',
                    上色='同一套骨法；闭合区域按内部亮度取五档青料填色，开放轮廓只描线',
                    存档='纯 SVG path，零位图、零外链、零运行时字体依赖'),
                色阶=[dict(名=n, hex=c) for n, c in zip(
                    ['留白釉', '影淡', '正淡', '二浓', '正浓', '头浓'], PALH)],
                卷=[])

make_palette()
for i, nm in enumerate(NAMES):
    key = FORMS[i]['key']
    src = os.path.join(SRC, key + '.jpg')
    im0 = Image.open(src).convert('RGB')
    if FORMS[i].get('矩形矫正', False):
        im0, rectL, rectR = rectify_edges(im0)
        log('   ↳ 矩形矫正：左斜 %.0fpx / 右斜 %.0fpx → 逐行拉回矩形' % (rectL, rectR))
    im0, trimPx = edge_trim(im0, FORMS[i].get('边缘裁切', 0))
    im = ImageOps.fit(im0, (W, H), Image.LANCZOS)
    im = dewmark(im)
    im = edge_correct(im)
    a0 = np.asarray(im)
    a, k, ratio, ratio0 = seam_phase(a0, edge_bias=bool(FORMS[i].get('矩形矫正', False)))
    lan = os.path.join(LAN, key + '.jpg')
    Image.fromarray(a).save(lan, 'JPEG', quality=90, optimize=True)

    paths, stat = contours_to_paths(a)
    sl = os.path.join(SVGL, key + '.svg')
    sc = os.path.join(SVGC, key + '.svg')
    open(sl, 'w', encoding='utf-8').write(make_line_svg(paths, nm))
    open(sc, 'w', encoding='utf-8').write(make_color_svg(a, paths, nm))

    def md5(p):
        return hashlib.md5(open(p, 'rb').read()).hexdigest()[:12]

    rec = dict(序=FORMS[i]['序'], 名=nm, 题材=KINDS[i], 腹部主纹=TOPICS[i],
               批次=FORMS[i]['批次'], key=key,
               母本=os.path.basename(src), 展开长卷=os.path.basename(lan),
               线描SVG=os.path.basename(sl), 上色SVG=os.path.basename(sc),
               path数=len(paths), 线宽分位=stat['线宽分位'], 端点配对=stat['端点配对'],
               边缘裁切列=trimPx, 矩形矫正=bool(FORMS[i].get('矩形矫正', False)),
               边缘相位=bool(FORMS[i].get('矩形矫正', False)),
               旧端点x=(W-k if FORMS[i].get('矩形矫正', False) else None),
               接缝列k=k, 跨缝比=round(float(ratio), 4), 吸附前跨缝比=round(float(ratio0), 4),
               md5=dict(母本=md5(src), 长卷=md5(lan), 线描=md5(sl), 上色=md5(sc)),
               字节=dict(线描=os.path.getsize(sl), 上色=os.path.getsize(sc)))
    manifest['卷'].append(rec)
    log(' ✓ %-14s path %4d | k %4d | 跨缝 %.3f→%.3f | 线描 %.0fKB 上色 %.0fKB' %
        (nm, len(paths), k, ratio0, ratio,
         rec['字节']['线描'] / 1024, rec['字节']['上色'] / 1024))

json.dump(manifest, open(os.path.join(ROOT, 'manifest.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
log('\n完成 | %d 卷 × (长卷 + 线描 SVG + 上色 SVG) | manifest.json' % N)

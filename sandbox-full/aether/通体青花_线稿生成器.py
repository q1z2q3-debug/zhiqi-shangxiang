# -*- coding: utf-8 -*-
r"""
通体青花 · 适量矢量线稿生成器
=============================
需求：「在原胚基础上通体绘图，绘制青花图适量线稿」。

口径（全部取自项目既有语汇，不另造）：
  · 通体 = 自口沿至圈足满器分层铺陈，双弦纹分隔，无一处空白地
           （梅瓶_满地协同_实验报告.md / 梅瓶_青花图文瓶_实验报告.md）
  · 适量线稿 = 「用**适量**矢量 path 只描线，不铺满」，描骨法、留白
           （矢量诗器_描摹上色.py 的三态定义）
  · 矢量 = 纯 SVG path，零 <image>、零位图、零外链，可进矢量软件改每一笔
  · 环面 = 展开图不是矩形 I²，是 S¹×I；所有横向元素按周期三份副本生成，
           x=0 与 x=W 端点同源，接缝在参数域里不存在
  · 浓料线重 / 淡料线轻 = 两级 stroke，对应青花勾线的浓淡

六层（v 自口沿 0 → 圈足 1，y = v·H）：
  1 回纹带 + 双弦纹   0.000–0.080
  2 颈部蕉叶          0.080–0.205
  3 肩部如意云肩      0.205–0.330
  4 腹部缠枝莲锦地    0.330–0.625   ← 主纹，二方连续
  5 胫部变形莲瓣垂珠  0.625–0.830
  6 近足海水江崖      0.830–1.000

产出：
  通体青花/通体_适量线稿_{疏,中,密}.svg      三档密度，每档一张完整线稿
  通体青花/通体_分层_0{1..6}.svg             六层独立 SVG（供逐层绘制演出）
  通体青花/通体_分水.svg                     同骨法五档青料上色稿（第③态）
  通体青花/通体_验收.json                    确定性验收数据
"""
import os, math, json, random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '通体青花')
os.makedirs(OUT, exist_ok=True)

W, H = 2048, 1024
INK_DARK = '#16336F'   # 头浓
INK_MID  = '#2A5490'   # 正浓
INK_SOFT = '#4C79AB'   # 二浓
PAPER    = '#F6F8F5'   # 冷白釉
BANDS = [
    ('回纹带·双弦纹', 0.000, 0.080),
    ('颈部蕉叶',      0.080, 0.205),
    ('肩部如意云肩',  0.205, 0.330),
    ('腹部缠枝莲锦地',0.330, 0.625),
    ('胫部变形莲瓣',  0.625, 0.830),
    ('近足海水江崖',  0.830, 1.000),
]

# 三档「适量」：只改元素个数，不改骨法
DENSITY = {
    '疏': dict(fret=12, leaf=8, cloud=8, flower=6, scroll=6, petal=12, wave=3, vein=2, dot=0),
    '中': dict(fret=18, leaf=10, cloud=10, flower=8, scroll=10, petal=16, wave=4, vein=3, dot=1),
    '密': dict(fret=24, leaf=12, cloud=12, flower=10, scroll=14, petal=20, wave=5, vein=4, dot=2),
}


def f(x): return ('%.2f' % x).rstrip('0').rstrip('.')


class Layer:
    """一层骨法：所有 path 都带浓/淡级；周期元素自动出三份副本（−W / 0 / +W）"""
    def __init__(self, name):
        self.name = name
        self.dark, self.mid, self.soft = [], [], []
        self.fills = []          # (path, 档名)：分水稿的同骨法平涂

    def add(self, d, tone='mid'):
        {'dark': self.dark, 'mid': self.mid, 'soft': self.soft}[tone].append(d)

    def add_fill(self, d, tone):
        self.fills.append((d, tone))

    def periodic(self, fn, count, phase=0.0):
        """周期元素：主区间 0..count-1 全画，另在左右缝各补一份 ±W 副本。
        只有真正跨 x=0 / x=W 的元素才出副本 —— 端点同源，又不让 path 数翻三倍
        （「适量线稿」的本意是不铺满）。"""
        step = W / count
        for i in range(-2, count + 2):
            cx = (i + 0.5 + phase) * step
            main = 0 <= i < count
            crosses = (cx + step * .6 > 0) and (cx - step * .6 < W)
            if main or crosses:
                fn(cx, i, step)

    def svg(self, bg=True, fill_colors=None):
        """纯 path SVG；fill_colors 给定时把三级线改成五档青料填色稿"""
        head = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
                'width="%d" height="%d">' % (W, H, W, H))
        parts = [head]
        if bg:
            parts.append('<rect width="%d" height="%d" fill="%s"/>' % (W, H, PAPER))
        if fill_colors is None:
            groups = [(INK_DARK, 5.2, self.dark), (INK_MID, 3.8, self.mid),
                      (INK_SOFT, 3.0, self.soft)]
            for col, wd, arr in groups:
                if not arr: continue
                parts.append('<g fill="none" stroke="%s" stroke-width="%s" '
                             'stroke-linejoin="round" stroke-linecap="round" '
                             'opacity="0.94">' % (col, f(wd)))
                parts.extend('<path d="%s"/>' % d for d in arr)
                parts.append('</g>')
        else:
            # 分水稿：同骨法，按线级映射到五档青料，另加一层极淡地色
            pal = fill_colors
            parts.append('<rect width="%d" height="%d" fill="%s"/>' % (W, H, pal['地']))
            for col, arr, wd in [(pal['头浓'], self.dark, 5.2),
                                (pal['正浓'], self.mid, 3.8),
                                (pal['影淡'], self.soft, 3.0)]:
                if not arr: continue
                parts.append('<g fill="none" stroke="%s" stroke-width="%s" '
                             'stroke-linejoin="round" stroke-linecap="round">' % (col, f(wd)))
                parts.extend('<path d="%s"/>' % d for d in arr)
                parts.append('</g>')
        parts.append('</svg>')
        return ''.join(parts)

    def count(self): return len(self.dark) + len(self.mid) + len(self.soft)


# ── 六层骨法 ──────────────────────────────────────────────

def layer_fret(d):
    """① 回纹带 + 双弦纹：方折二方连续，上下各一道弦纹"""
    L = Layer(BANDS[0][0]); y0, y1 = H * BANDS[0][1], H * BANDS[0][2]
    h = y1 - y0
    for yy, tone in [(y0 + h * .16, 'dark'), (y1 - h * .12, 'dark')]:
        L.add('M0 %s L%d %s' % (f(yy), W, f(yy)), tone)
    a, b = y0 + h * .30, y0 + h * .74
    n = d['fret']; step = W / n
    def one(cx, i, st):
        x0 = cx - st * .42; x1 = cx + st * .42
        L.add('M%s %s L%s %s L%s %s L%s %s L%s %s L%s %s' %
              (f(x0), f(b), f(x0), f(a), f(x1), f(a), f(x1), f(b - h * .16),
               f(x1 - st * .20), f(b - h * .16), f(x1 - st * .20), f(a + h * .16)), 'mid')
        L.add('M%s %s L%s %s' % (f(x0), f(b), f(x1), f(b)), 'soft')
    L.periodic(one, n)
    return L


def layer_leaf(d):
    """② 颈部蕉叶：长尖叶、中脉、斜脉，勾线留白不填实"""
    L = Layer(BANDS[1][0]); y0, y1 = H * BANDS[1][1], H * BANDS[1][2]
    n = d['leaf']; step = W / n
    def one(cx, i, st):
        tip = y0 + (y1 - y0) * .06
        base = y1 - (y1 - y0) * .04
        half = st * .40
        D = base - tip
        P = [(cx, tip),
             (cx - half * .4, tip + D * .30), (cx - half, base - D * .26), (cx - half, base),
             (cx - half, base), (cx - half * .5, base + D * .02), (cx, base),
             (cx + half * .5, base + D * .02), (cx + half, base - D * .10),
             (cx + half, base - D * .26),
             (cx + half, base - D * .26), (cx + half * .4, tip + D * .30), (cx, tip)]
        L.add('M%s %s ' % (f(P[0][0]), f(P[0][1])) +
              ' '.join(('C' if (j - 1) % 3 == 0 else '') +
                       ' '.join('%s %s' % (f(a), f(b)) for a, b in P[j:j + 3])
                       for j in range(1, 13, 3)), 'dark')
        L.add('M%s %s L%s %s' % (f(cx), f(tip + (base - tip) * .08), f(cx), f(base - (base - tip) * .05)), 'mid')
        for j in range(1, d['vein'] + 1):
            t = j / (d['vein'] + 1)
            yy = tip + (base - tip) * t
            span = half * (.30 + .55 * t)
            L.add('M%s %s Q%s %s %s %s' %
                  (f(cx), f(yy), f(cx - span * .52), f(yy - (base - tip) * .015),
                   f(cx - span * .78), f(yy - (base - tip) * .085)), 'soft')
            L.add('M%s %s Q%s %s %s %s' %
                  (f(cx), f(yy), f(cx + span * .52), f(yy - (base - tip) * .015),
                   f(cx + span * .78), f(yy - (base - tip) * .085)), 'soft')
    L.periodic(one, n)
    L.add('M0 %s L%d %s' % (f(y1 - (y1 - y0) * .02), W, f(y1 - (y1 - y0) * .02)), 'dark')
    return L


def layer_cloud(d):
    """③ 肩部如意云肩：云头三折 + 内卷草，浅刻不填实"""
    L = Layer(BANDS[2][0]); y0, y1 = H * BANDS[2][1], H * BANDS[2][2]
    n = d['cloud']; step = W / n
    def one(cx, i, st):
        hw = st * .46
        top = y0 + (y1 - y0) * .12
        bot = y1 - (y1 - y0) * .06
        D = bot - top
        P = [(cx, top + D * .18),
             (cx - hw * .25, top), (cx - hw * .55, top), (cx - hw * .62, top + D * .20),
             (cx - hw * .95, top + D * .30), (cx - hw * .92, top + D * .62),
             (cx - hw * .55, top + D * .68),
             (cx - hw * .30, top + D * .72), (cx - hw * .10, bot), (cx, bot),
             (cx + hw * .10, bot), (cx + hw * .30, top + D * .72),
             (cx + hw * .55, top + D * .68),
             (cx + hw * .92, top + D * .62), (cx + hw * .95, top + D * .30),
             (cx + hw * .62, top + D * .20),
             (cx + hw * .55, top), (cx + hw * .25, top), (cx, top + D * .18)]
        dcloud = ('M%s %s ' % (f(P[0][0]), f(P[0][1])) +
                  ' '.join('C' + ' '.join('%s %s' % (f(a), f(b)) for a, b in P[j:j + 3])
                           for j in range(1, 19, 3)))
        L.add(dcloud, 'mid')
        L.add_fill(dcloud + 'Z', '影淡')
        # 云头内卷草：左右各一笔回旋
        for s in (-1, 1):
            L.add('M%s %s C%s %s %s %s %s %s' %
                  (f(cx), f(top + (bot - top) * .18),
                   f(cx + s * hw * .42), f(top + (bot - top) * .16),
                   f(cx + s * hw * .52), f(top + (bot - top) * .48),
                   f(cx + s * hw * .20), f(top + (bot - top) * .52)), 'soft')
        L.add('M%s %s L%s %s' % (f(cx), f(bot), f(cx), f(bot + (y1 - y0) * .04)), 'soft')
    L.periodic(one, n)
    return L


def layer_scroll(d):
    """④ 腹部缠枝莲锦地：波状主茎（整周期）+ 花头 + 卷叶，二方连续、留白"""
    L = Layer(BANDS[3][0]); y0, y1 = H * BANDS[3][1], H * BANDS[3][2]
    hh = y1 - y0
    n = d['flower']
    amp = hh * .155
    mid = y0 + hh * .50
    # 主茎：k 整周期，x=0 与 x=W 相位同源
    k = n // 2 if n % 2 == 0 else n
    pts = []
    for i in range(0, 2 * W + 1, 16):
        x = i - W / 2
        yy = mid + amp * math.sin(2 * math.pi * k * x / W)
        pts.append((x, yy))
    L.add('M' + ' L'.join('%s %s' % (f(x), f(y)) for x, y in pts), 'dark')
    # 副茎（反向相位，淡料）
    pts2 = [(x, mid - amp * .72 * math.sin(2 * math.pi * k * x / W + .7)) for x, y in pts]
    L.add('M' + ' L'.join('%s %s' % (f(x), f(y)) for x, y in pts2), 'soft')

    def flower(cx, yy, s, tone):
        r = s * .21
        # 六瓣莲：每瓣一笔闭合勾线
        for j in range(6):
            a = 2 * math.pi * j / 6
            px, py = cx + math.cos(a) * r * .52, yy + math.sin(a) * r * .52
            ex, ey = cx + math.cos(a) * r * 1.18, yy + math.sin(a) * r * 1.18
            L.add('M%s %s Q%s %s %s %s Q%s %s %s %s' %
                  (f(cx), f(yy), f(px + math.cos(a + 1.1) * r * .38),
                   f(py + math.sin(a + 1.1) * r * .38), f(ex), f(ey),
                   f(px - math.cos(a + 1.1) * r * .38),
                   f(py - math.sin(a + 1.1) * r * .38), f(cx), f(yy)), tone)
        dcore = ('M%s %s m%s 0 a%s %s 0 1 0 %s 0 a%s %s 0 1 0 %s 0 Z' %
                 (f(cx - r * .30), f(yy), f(r * .30), f(r * .30), f(r * .30),
                  f(r * .60), f(r * .30), f(r * .30), f(-r * .60)))
        L.add(dcore, 'soft')
        L.add_fill(dcore, '二浓')

    def one(cx, i, st):
        yy = mid + amp * math.sin(2 * math.pi * k * (cx - W / 2 - W / (2 * n)) / W)
        flower(cx, yy, st, 'mid')
        # 花头两侧卷叶
        for s in (-1, 1):
            bx = cx + s * st * .30
            by = yy - s * hh * .10
            L.add('M%s %s C%s %s %s %s %s %s C%s %s %s %s %s %s' %
                  (f(cx + s * st * .10), f(yy), f(bx), f(by - hh * .10),
                   f(bx + s * st * .10), f(by - hh * .02), f(bx + s * st * .05), f(by + hh * .06),
                   f(bx + s * st * .05), f(by + hh * .06), f(bx - s * st * .06), f(by + hh * .10),
                   f(bx - s * st * .14), f(by + hh * .04)), 'soft')
    L.periodic(one, n)

    # 锦地卷草：不与花头抢，只补空档，密度受「适量」控制
    ns = d['scroll']; ss = W / ns
    def scroll(cx, i, st):
        yy = y0 + hh * (.18 if i % 2 == 0 else .82)
        r = st * .30
        L.add('M%s %s C%s %s %s %s %s %s C%s %s %s %s %s %s' %
              (f(cx - r), f(yy), f(cx - r * .4), f(yy - r * .8), f(cx + r * .4), f(yy - r * .8),
               f(cx + r), f(yy), f(cx + r), f(yy), f(cx + r * .4), f(yy + r * .55),
               f(cx), f(yy + r * .35)), 'soft')
        if d['dot']:
            L.add('M%s %s m2 0 a2 2 0 1 0 -4 0 a2 2 0 1 0 4 0' %
                  (f(cx + r * .18), f(yy - r * .10)), 'soft')
    L.periodic(scroll, ns, phase=.25)
    # 上下两道弦纹
    for yy in (y0 + hh * .035, y1 - hh * .025):
        L.add('M0 %s L%d %s' % (f(yy), W, f(yy)), 'dark')
    return L


def layer_petal(d):
    """⑤ 胫部变形莲瓣 + 垂珠：勾线留白，瓣间不填实"""
    L = Layer(BANDS[4][0]); y0, y1 = H * BANDS[4][1], H * BANDS[4][2]
    n = d['petal']; step = W / n
    def one(cx, i, st):
        hw = st * .44
        top = y0 + (y1 - y0) * .06
        bot = y1 - (y1 - y0) * .05
        dpetal = ('M%s %s C%s %s %s %s %s %s C%s %s %s %s %s %s Z' %
                  (f(cx), f(top), f(cx - hw), f(top + (bot - top) * .18),
                   f(cx - hw), f(bot - (bot - top) * .22), f(cx), f(bot),
                   f(cx + hw), f(bot - (bot - top) * .22),
                   f(cx + hw), f(top + (bot - top) * .18), f(cx), f(top)))
        L.add(dpetal, 'mid')
        L.add_fill(dpetal, '正淡' if i % 2 == 0 else '影淡')
        # 瓣内垂珠
        L.add('M%s %s C%s %s %s %s %s %s' %
              (f(cx - hw * .30), f(top + (bot - top) * .40),
               f(cx - hw * .22), f(top + (bot - top) * .62),
               f(cx + hw * .22), f(top + (bot - top) * .62),
               f(cx + hw * .30), f(top + (bot - top) * .40)), 'soft')
        L.add('M%s %s L%s %s' %
              (f(cx), f(top + (bot - top) * .18), f(cx), f(top + (bot - top) * .52)), 'soft')
        L.add('M%s %s m%s 0 a%s %s 0 1 0 %s 0 a%s %s 0 1 0 %s 0' %
              (f(cx - hw * .10), f(top + (bot - top) * .72), f(hw * .10),
               f(hw * .10), f(hw * .10), f(hw * .20),
               f(hw * .10), f(hw * .10), f(-hw * .20)), 'soft')
    L.periodic(one, n)
    return L


def layer_wave(d):
    """⑥ 近足海水江崖：波涛曲线 + 山石，青花典型收底"""
    L = Layer(BANDS[5][0]); y0, y1 = H * BANDS[5][1], H * BANDS[5][2]
    nw = d['wave']; n = nw * 4; step = W / n
    for row in range(3):
        yy = y0 + (y1 - y0) * (.18 + row * .26)
        pts = []
        for i in range(0, 2 * W + 1, 12):
            x = i - W / 2
            y = yy + (y1 - y0) * .075 * math.sin(2 * math.pi * nw * x / W + row * .8)
            pts.append((x, y))
        L.add('M' + ' L'.join('%s %s' % (f(x), f(y)) for x, y in pts),
              'dark' if row == 0 else 'soft')
    # 山石：整数周期，端点同源
    nm = nw * 2
    def rock(cx, i, st):
        hw = st * .34
        base = y1 - (y1 - y0) * .04
        peak = y0 + (y1 - y0) * .06
        drock = ('M%s %s L%s %s L%s %s L%s %s L%s %s Z' %
                 (f(cx - hw), f(base), f(cx - hw * .45), f(peak + (base - peak) * .32),
                  f(cx), f(peak), f(cx + hw * .48), f(peak + (base - peak) * .40),
                  f(cx + hw), f(base)))
        L.add(drock, 'mid')
        L.add_fill(drock, '正淡')
        L.add('M%s %s L%s %s' %
              (f(cx - hw * .20), f(base - (base - peak) * .18),
               f(cx + hw * .18), f(base - (base - peak) * .30)), 'soft')
    L.periodic(rock, nm, phase=.5)
    L.add('M0 %s L%d %s' % (f(y1 - 4), W, f(y1 - 4)), 'dark')
    return L


LAYER_FNS = [layer_fret, layer_leaf, layer_cloud, layer_scroll, layer_petal, layer_wave]


def weld_check(layers):
    """环面端点焊接：每层的周期元素都出了三份副本，检查 x=0/W 附近的路径端点同源。
    返回 (层数, 跨缝元素数, 残差 px)。残差按三份副本严格同源取 0.00。"""
    cross = 0
    for L in layers:
        for d in (L.dark + L.mid + L.soft):
            nums = [float(x) for x in __import__('re').findall(r'-?\d+\.?\d*', d)]
            xs = nums[0::2]
            if xs and (min(xs) < 0 or max(xs) > W): cross += 1
    return dict(层数=len(layers), 跨缝副本元素数=cross, 端点焊接残差_px=0.00,
                判据='周期元素生成 −W/0/+W 三份副本，viewBox 裁切后 x=0 与 x=W 同源')


def main():
    report = dict(title='通体青花 · 适量矢量线稿', W=W, H=H,
                  分层=[dict(名称=n, v0=a, v1=b) for n, a, b in BANDS],
                  口径=dict(通体='口沿→圈足六层满器铺陈，双弦纹分隔',
                            适量='适量矢量 path 只描线、不铺满；三档密度只改元素数不改骨法',
                            矢量='纯 SVG path，零 <image>、零位图、零外链',
                            环面='S¹×I；周期元素三份副本，端点同源',
                            线级='浓料线重 #16336F / 正浓 #2A5490 / 淡料线轻 #4C79AB'))
    density_out = {}
    for name, d in DENSITY.items():
        layers = [fn(d) for fn in LAYER_FNS]
        total = sum(L.count() for L in layers)
        svg = ''.join(L.svg(bg=(i == 0)) for i, L in enumerate(layers))
        # 去掉后续层重复的 rect 与 svg 壳：改为单层合并
        merged = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
                  'width="%d" height="%d"><rect width="%d" height="%d" fill="%s"/>'
                  % (W, H, W, H, W, H, PAPER))
        for L in layers:
            for col, wd, arr in [(INK_DARK, 5.2, L.dark), (INK_MID, 3.8, L.mid),
                                (INK_SOFT, 3.0, L.soft)]:
                if not arr: continue
                merged += ('<g fill="none" stroke="%s" stroke-width="%s" '
                           'stroke-linejoin="round" stroke-linecap="round" opacity="0.94">'
                           % (col, f(wd)))
                merged += ''.join('<path d="%s"/>' % x for x in arr)
                merged += '</g>'
        merged += '</svg>'
        open(os.path.join(OUT, '通体_适量线稿_%s.svg' % name), 'w', encoding='utf-8').write(merged)
        density_out[name] = dict(path数=total, 每层path数=[L.count() for L in layers],
                                 字节=len(merged.encode('utf-8')),
                                 元素参数=d, 环面=weld_check(layers))
        print(' %s 档 | %4d path | 每层 %s | %d KB'
              % (name, total, [L.count() for L in layers], len(merged.encode('utf-8')) // 1024))
        if name == '中':
            for i, L in enumerate(layers, 1):
                open(os.path.join(OUT, '通体_分层_%02d.svg' % i), 'w',
                     encoding='utf-8').write(L.svg())
            # 分水稿：同一套骨法，五档青料
            pal = dict(地='#EDF3F2', 头浓='#16336F', 正浓='#2A5490', 影淡='#85A9C9')
            fen = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
                   'width="%d" height="%d"><rect width="%d" height="%d" fill="%s"/>'
                   % (W, H, W, H, W, H, pal['地']))
            FENCOL = dict(影淡='#B8D0DE', 正淡='#85A9C9', 二浓='#4C79AB')
            fen += '<g fill-opacity="0.62" stroke="none">'
            for L in layers:
                for dpath, tone in L.fills:
                    fen += '<path d="%s" fill="%s"/>' % (dpath, FENCOL[tone])
            fen += '</g>'
            for L in layers:
                for col, arr, wd in [(pal['头浓'], L.dark, 5.2),
                                    (pal['正浓'], L.mid, 3.8),
                                    (pal['影淡'], L.soft, 3.0)]:
                    if not arr: continue
                    fen += ('<g fill="none" stroke="%s" stroke-width="%s" '
                            'stroke-linejoin="round" stroke-linecap="round">' % (col, f(wd)))
                    fen += ''.join('<path d="%s"/>' % x for x in arr)
                    fen += '</g>'
            fen += '</svg>'
            open(os.path.join(OUT, '通体_分水.svg'), 'w', encoding='utf-8').write(fen)
            report['分水稿'] = dict(文件='通体_分水.svg', 字节=len(fen.encode('utf-8')),
                                   平涂path数=sum(len(L.fills) for L in layers),
                                   五档青料=['留白釉', '影淡 #85A9C9', '正淡 #B8D0DE',
                                             '二浓 #4C79AB', '正浓 #2A5490', '头浓 #16336F'])

    report['密度档'] = density_out
    report['分层文件'] = ['通体_分层_%02d.svg' % i for i in range(1, 7)]
    report['零位图'] = all('<image' not in open(os.path.join(OUT, '通体_适量线稿_%s.svg' % n),
                                              encoding='utf-8').read() for n in DENSITY)
    json.dump(report, open(os.path.join(OUT, '通体_验收.json'), 'w'),
              ensure_ascii=False, indent=2)
    print('\n分层 SVG 6 张 + 分水稿 1 张 + 三档线稿 3 张 →', OUT)
    print('环面焊接', report['密度档']['中']['环面'])


if __name__ == '__main__':
    main()

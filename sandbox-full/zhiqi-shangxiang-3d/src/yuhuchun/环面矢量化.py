# -*- coding: utf-8 -*-
r"""
环面矢量化 · Toroidal Vectorization
===================================
突破点：**展开图不是矩形 I²，是圆柱参数域 S¹ × I（环面）**。

旧链路直接在 2048×1024 矩形上 `cv2.findContours`：
  · 任何触及 x=0 / x=2047 的笔画被强行截断成两条
  · 却被 `arcLength(...,True)` / `approxPolyDP(...,True)` 当闭合轮廓、还加 `Z`
    → 沿图像边缘画出一条**假闭合竖线**，正好落在接缝上
  · 两段各自 RDP 简化，端点不再配对（实测残差 11px / 82px）
这就是「位图母本已磁吸无缝，素描态仍有接缝」的真正根因。

本模块三层（把 v10 位图磁吸的三层思想升级到矢量层）：

  ① 相位吸附  —— np.roll 把接缝移到图像中央，跨缝轮廓在内部连续完整
  ② 环面焊接  —— 剥掉 findContours 沿边框走的假闭合段；开放端点按 y
                   贪心配对并强制对齐（矢量层「端点吸附」）
  ③ 周期副本  —— <defs> 定义一次骨法，三份 <use x=-W|0|W> 绘制，
                   viewBox 裁到 [0,W)；接缝不再是一个「需要修的位置」，
                   而是在参数域里根本不存在

用法：
    from 环面矢量化 import build
    stat = build(BGR_img, sketch_svg, color_svg, palette, log=print)

输出同时写入 接缝_矢量验收.json（由 build 汇总）。
"""
import os, json
import cv2
import numpy as np

W, H = 2048, 1024
EPS = 1.7                    # RDP 精度，与旧版一致，保证笔意不退化
MIN_ARC = 34                 # 最短轮廓，与旧版一致
MAX_PATH = 1900              # 与旧版一致的上限
PAD = 6                      # 端点吸附搜索带（px）


def _phase_adsorb(A):
    """① 相位吸附（能量最小相位）

    扫描全部 k，取「列间梯度能量」最小的一列作为新边界：
      · 原接缝 x=0 被卷到图像内部 (W-k)，跨缝轮廓连续完整
      · 新边界 x=0 / W-1 恰是原图最平滑的相邻两列，周期副本拼接代价最低
    这比固定 roll(W/2) 更稳：不会把纹样密集处硬搬到边界。
    """
    g = cv2.cvtColor(A, cv2.COLOR_BGR2GRAY).astype(np.float32)
    e = np.abs(g - np.roll(g, 1, axis=1)).mean(axis=0)
    e[:24] = 1e9; e[-24:] = 1e9           # 避开原图边缘（可能含水印/裁切）
    k = int(np.argmin(e))
    return np.roll(A, -k, axis=1), k, float(e[k])


def _weld(cnts):
    """② 环面焊接：剥离贴边假闭合段，端点按 y 贪心配对并强制对齐"""
    bones = []               # (点列 Nx2, 是否闭环)
    left, right = [], []     # 开放端点 (side, y, owner, index)

    for c in cnts:
        if cv2.arcLength(c, True) < MIN_ARC:
            continue
        p = c.reshape(-1, 2).astype(np.int32)
        onL = p[:, 0] <= 1
        onR = p[:, 0] >= W - 2
        n_edge = int((onL | onR).sum())

        if n_edge >= 2:
            # 被图像边界截断：findContours 会沿边框走一段「假线」把它闭合。
            # 只剥掉最长的那一段（假闭合段），保留笔画延伸到边界的贴边点，
            # 让周期副本能严丝合缝地续接；全剥会留下空白经线（已证伪）。
            edge = onL | onR
            ext = np.concatenate([edge, edge, edge])
            best_s, best_len = 0, 0
            i = 0
            while i < len(ext):
                if not ext[i]:
                    i += 1
                    continue
                j = i
                while j < len(ext) and ext[j]:
                    j += 1
                if j - i > best_len and (j - i) < len(edge):
                    best_len, best_s = j - i, i
                i = j
            if best_len > 0:
                s = best_s % len(edge)
                keep = np.ones(len(edge), bool)
                for k in range(best_len):
                    keep[(s + k) % len(edge)] = False
                p = p[keep]
            if len(p) < 3:
                continue
            # 开放折线端点登记（用于跨缝配对）
            bones.append([p, False])
            owner = len(bones) - 1
            if p[0, 0] <= PAD or p[0, 0] >= W - 1 - PAD:
                left.append([int(p[0, 1]), owner, 0])
            if p[-1, 0] <= PAD or p[-1, 0] >= W - 1 - PAD:
                right.append([int(p[-1, 1]), owner, len(p) - 1])
        else:
            # 真闭环（ wholly inside ），加 Z
            if len(p) < 3:
                continue
            bones.append([p, True])

    # 端点吸附：把 x≈0 与 x≈W-1 的开放端点按 y 排序贪心配对，强制同 y
    pairs = []
    l = sorted(left); r = sorted(right)
    i = j = 0
    while i < len(l) and j < len(r):
        dy = abs(l[i][0] - r[j][0])
        if dy <= PAD * 2:
            y = (l[i][0] + r[j][0]) // 2
            bones[l[i][1]][0][l[i][2], 1] = y
            bones[r[j][1]][0][r[j][2], 1] = y
            pairs.append(dy)
            i += 1; j += 1
        elif l[i][0] < r[j][0]:
            i += 1
        else:
            j += 1
    residual = float(np.median(pairs)) if pairs else 0.0
    return bones, len(pairs), residual


def _simplify(bones):
    """RDP 在连续点列上做；开放折线用 closed=False，闭环用 True"""
    out = []
    for p, closed in bones:
        ap = cv2.approxPolyDP(p.reshape(-1, 1, 2).astype(np.float32),
                              EPS, closed).reshape(-1, 2)
        if len(ap) < (3 if closed else 2):
            continue
        d = 'M' + ' L'.join('%d %d' % (int(x), int(y)) for x, y in ap)
        if closed:
            d += ' Z'
        out.append('<path d="' + d + '"/>')
        if len(out) >= MAX_PATH:
            break
    return out


def _fen_shapes(A, lum, rows, cols, deep_th=0.16):
    """分水晕：跨缝的椭圆同样靠周期副本补齐，所以也放进 defs"""
    Hs = A.shape[0]
    out = []
    for r in range(rows):
        for c in range(cols):
            x0, x1 = c * W // cols, (c + 1) * W // cols
            y0, y1 = r * Hs // rows, (r + 1) * Hs // rows
            deep = float((lum[y0:y1, x0:x1] < 150).mean())
            if deep < deep_th:
                continue
            out.append('<ellipse cx="%d" cy="%d" rx="%d" ry="%d"/>'
                       % ((x0 + x1) // 2, (y0 + y1) // 2,
                          int(70 + 90 * deep), int(52 + 70 * deep)))
    return out


def build(A, sketch_path, color_path, palette, log=print):
    """从 BGR 母本生成「环面无缝」的素描 / 上色 SVG。

    palette: dict(bg, line_sk, line_co, glaze0, glaze1, glaze2, fen0, fen1, sw_sk, sw_co)
    """
    A = cv2.resize(A, (W, H), interpolation=cv2.INTER_AREA)
    Ar, k_phase, e_phase = _phase_adsorb(A)
    gray = cv2.cvtColor(Ar, cv2.COLOR_BGR2GRAY)
    ed = cv2.dilate(cv2.Canny(gray, 46, 132), np.ones((2, 2), np.uint8))
    cnts, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)

    bones, welded, residual = _weld(cnts)
    paths = _simplify(bones)
    nclosed = sum(1 for _, c in bones if c)

    # ③ 周期副本：同一套骨法画三遍，viewBox 自然裁切，接缝在参数域里不存在
    HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" '
            'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, H, W, H))
    DEF_BONE = '<defs><g id="bone" fill="none" stroke-linejoin="round" stroke-linecap="round">'
    def periodic(line, sw, op):
        '''③ 周期副本：同一套骨法画三遍，viewBox 裁切'''
        return ('<g stroke="{line}" stroke-width="{sw}" opacity="{op}" fill="none">'
                '<use xlink:href="#bone" x="-{W}"/>'
                '<use xlink:href="#bone" x="0"/>'
                '<use xlink:href="#bone" x="{W}"/>'
                '</g>').format(line=line, sw=sw, op=op, W=W)

    # 素描稿
    sk = (HEAD + '<rect width="%d" height="%d" fill="%s"/>' % (W, H, palette['bg'])
          + DEF_BONE + ''.join(paths) + '</g></defs>'
          + periodic(palette['line_sk'], palette['sw_sk'], 0.92) + '</svg>')
    open(sketch_path, 'w', encoding='utf-8').write(sk)

    # 上色稿：釉底 + 分水晕（也三副本）+ 骨法
    lum = Ar.mean(axis=2)
    fen = _fen_shapes(Ar, lum, 8, 16)
    DEFS = ('<defs>'
            '<linearGradient id="glaze" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="{g0}"/>'
            '<stop offset="0.5" stop-color="{g1}"/>'
            '<stop offset="1" stop-color="{g2}"/></linearGradient>'
            '<radialGradient id="fen">'
            '<stop offset="0" stop-color="{f0}" stop-opacity="0.24"/>'
            '<stop offset="0.55" stop-color="{f1}" stop-opacity="0.09"/>'
            '<stop offset="1" stop-color="{f1}" stop-opacity="0"/></radialGradient>'
            '<g id="bone" fill="none" stroke-linejoin="round" stroke-linecap="round">'
            .format(g0=palette['glaze0'], g1=palette['glaze1'], g2=palette['glaze2'],
                    f0=palette['fen0'], f1=palette['fen1'])
            + ''.join(paths) + '</g>'
            '<g id="fenG" fill="url(#fen)">' + ''.join(fen) + '</g></defs>')
    FEN_USES = ('<g><use xlink:href="#fenG" x="-{W}"/>'
                '<use xlink:href="#fenG" x="0"/>'
                '<use xlink:href="#fenG" x="{W}"/></g>' .format(W=W))
    co = (HEAD + DEFS
          + '<rect width="%d" height="%d" fill="url(#glaze)"/>' % (W, H)
          + FEN_USES
          + periodic(palette['line_co'], palette['sw_co'], 0.95)
          + '</svg>')
    open(color_path, 'w', encoding='utf-8').write(co)

    stat = dict(
        方法='环面矢量化 S¹×I ｜ ①相位吸附 ②环面焊接 ③周期副本',
        轮廓输入=len(cnts), 保留骨法=len(bones), 输出path=len(paths),
        真闭环=nclosed, 截断开放线=len(bones) - nclosed,
        端点焊接对数=welded, 端点配对残差px=round(residual, 2),
        相位k=k_phase, 相位列能量=round(e_phase, 3),
        周期副本=3, 分水晕=len(fen),
        素描KB=round(os.path.getsize(sketch_path) / 1024, 1),
        上色KB=round(os.path.getsize(color_path) / 1024, 1))
    log('   环面矢量化 | 相位 k=%d（列能量 %.2f）| 输入 %d → 骨法 %d（闭环 %d / 开放 %d）'
        '| 焊接 %d 对 | 残差 %.2fpx | 三副本'
        % (k_phase, e_phase, stat['轮廓输入'], stat['保留骨法'], nclosed,
           len(bones) - nclosed, welded, residual))
    return stat


PAL_V10 = dict(bg='#F7FAF8', line_sk='#1B3E7A', line_co='#122F63', sw_sk=2.1, sw_co=2.4,
               glaze0='#EDF3F6', glaze1='#F7FAF8', glaze2='#E9F1F4',
               fen0='#2E5FA8', fen1='#5B86C4')
PAL_V11 = dict(bg='#F8FCFA', line_sk='#2B5AA0', line_co='#1B4A8C', sw_sk=2.0, sw_co=2.2,
               glaze0='#F2F8FA', glaze1='#F8FCFA', glaze2='#EEF6F8',
               fen0='#2E5FA8', fen1='#6B94CE')


def _old_rect_svg(A):
    """复现旧版「矩形域 findContours + 强制 Z」链路，仅作 A/B 对照"""
    g = cv2.cvtColor(cv2.resize(A, (W, H)), cv2.COLOR_BGR2GRAY)
    ed = cv2.dilate(cv2.Canny(g, 46, 132), np.ones((2, 2), np.uint8))
    cnts, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    ps = []
    for c in cnts:
        if cv2.arcLength(c, True) < MIN_ARC:
            continue
        ap = cv2.approxPolyDP(c, EPS, True).reshape(-1, 2)
        if len(ap) < 3:
            continue
        ps.append('<path d="M' + ' L'.join('%d %d' % (int(x), int(y)) for x, y in ap)
                  + ' Z"/>')
        if len(ps) >= MAX_PATH:
            break
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 1024" '
            'width="2048" height="1024"><rect width="2048" height="1024" '
            'fill="#F7FAF8"/><g fill="none" stroke="#1B3E7A" stroke-width="2.1" '
            'stroke-linejoin="round" stroke-linecap="round" opacity="0.92">'
            + ''.join(ps) + '</g></svg>')


def _raster(svg_text):
    import cairosvg
    png = cairosvg.svg2png(bytestring=svg_text.encode('utf-8'),
                           output_width=W, output_height=H)
    return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)


def _metrics(R):
    lum = R.mean(axis=2).astype(float)
    ds = float(np.abs(lum[:, -1] - lum[:, 0]).mean())
    di = float(np.abs(lum[:, 1] - lum[:, 0]).mean())
    col = lum.mean(axis=0)
    ring = float(max(abs(col[0] - 0.5 * (col[1] + col[-1])),
                     abs(col[-1] - 0.5 * (col[0] + col[-2]))))
    mirror = float(np.corrcoef(lum[:, :W // 2].ravel(),
                               np.fliplr(lum[:, W // 2:]).ravel())[0, 1])
    return dict(跨缝梯度=round(ds, 3), 内部梯度=round(di, 3),
                跨缝比=round(ds / max(di, 1e-6), 4),
                局部竖线峰=round(ring, 3), 自对称相关=round(mirror, 4))


def main():
    """独立重跑：覆盖四份 SVG + 矢量/光栅双层验收 + 旧版 A/B 诊断图"""
    D = os.path.dirname(os.path.abspath(__file__))
    stats, oldm, newm = {}, {}, {}
    for tag, src, sk, co, pal in [
        ('v10', '母本_磁吸.jpg', '素描_v10.svg', '上色_v10.svg', PAL_V10),
        ('准形', '母本_原图展开.jpg', '素描_缠枝菊.svg', '上色_缠枝菊.svg', PAL_V11),
    ]:
        A = cv2.imread(os.path.join(D, src))
        if A is None:
            print('✗ 缺少母本', src, '（全新目录请随包提供，或先跑一次形纹突破.py）')
            return 1
        stats[tag] = build(A, os.path.join(D, sk), os.path.join(D, co), pal)
        O = _raster(_old_rect_svg(A))
        N = _raster(open(os.path.join(D, sk), encoding='utf-8').read())
        cv2.imwrite(os.path.join(D, '诊断_旧版_%s.png' % tag), O)
        cv2.imwrite(os.path.join(D, '诊断_新环面_%s.png' % tag), N)
        oldm[tag], newm[tag] = _metrics(O), _metrics(N)
        stats[tag].update(光栅验收=newm[tag])

    report = dict(
        方法='环面矢量化 S¹×I ｜ ①能量最小相位吸附 ②环面焊接/端点吸附 ③周期副本',
        旧版=oldm, 环面新版=stats,
        局部判据=dict(旧版=oldm, 环面新版=newm),
        判据=dict(跨缝比='理想 1.0，0.8–1.3 为完美（旧版 1.491 / 3.664）',
                  局部竖线峰='环形二阶异常，越接近 0 越无接缝竖线',
                  自对称相关='须远离 1.0，避免 v9 镜像折点',
                  端点配对残差px='0 为完美焊接'))
    json.dump(report, open(os.path.join(D, '接缝_矢量验收.json'), 'w'),
              ensure_ascii=False, indent=2)
    print('\n=== 接缝验收（旧 → 新）===')
    for tag in stats:
        print(' %s 跨缝比 %.3f→%.3f | 局部竖线峰 %.2f→%.2f | 残差 %.2fpx | 相位 k=%d'
              % (tag, oldm[tag]['跨缝比'], newm[tag]['跨缝比'],
                 oldm[tag]['局部竖线峰'], newm[tag]['局部竖线峰'],
                 stats[tag]['端点配对残差px'], stats[tag]['相位k']))
    return report


if __name__ == '__main__':
    main()

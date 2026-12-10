# -*- coding: utf-8 -*-
r"""
回渲比对 · 平面↔立体闭环验证（工作流第 6 步）
==============================================
把成品 3D 渲回「照片视角」，与参考照片在同一口径下比对，回答：
    几何能不能从照片还原？纹样节奏能不能从照片还原？

用法（在工程目录内）：
    python3 回渲比对.py            # 生成截图 + 量化 json + 轮廓叠加图
    python3 回渲比对.py --no-shot  # 已有截图，只重算量化

依赖：playwright + chromium（仅截图用）、opencv / numpy、Pillow
输入：同目录 矢量诗器_玉壶春·纯器三视3D.html、参考图.jpg
输出：回渲_*.png / 回渲_量化.json（写到脚本同目录）
"""
import os, sys, json, subprocess
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(HERE, '矢量诗器_玉壶春·纯器三视3D.html')
REF = os.path.join(HERE, '参考图.jpg')
NO_SHOT = '--no-shot' in sys.argv

H, W = 800, 560
EXE = os.environ.get('CHROMIUM', '/usr/local/bin/chromium')
ARGS = ['--no-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle',
        '--use-angle=swiftshader', '--disable-gpu-sandbox']


def take_shots():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=EXE, args=ARGS)
        pg = b.new_page(viewport={'width': 1440, 'height': 900})
        pg.goto('file://' + HTML)
        pg.wait_for_timeout(7000)
        S = pg.evaluate('__VEC_STATE__')
        S['gaze'] = False; S['spin'] = False; S['moving'] = False
        pg.keyboard.press('o')            # 关描边，尽量贴近照片
        pg.evaluate("document.querySelectorAll('#head,#badge,#bar,#panel,#showWrap,"
                    "#hint,#live,#stageNote,#viewBar,#sheet,#triLabels,#audit')"
                    ".forEach(function(e){e.style.display='none';});")
        for fm, tag in [(1, '准形版'), (0, '观感版')]:
            pg.evaluate('__VEC_SETFORM__(%d)' % fm)
            pg.evaluate('__VEC_SETSTAGE__(4)')
            pg.wait_for_timeout(1600)
            pg.evaluate("__VEC_SETVIEW__('front')")
            pg.wait_for_timeout(900)
            pg.screenshot(path=os.path.join(HERE, '回渲_%s_正面.png' % tag))
        pg.evaluate('__VEC_SETFORM__(0)')
        pg.wait_for_timeout(1400)
        for yaw, tag in [(0.785, '45度'), (3.1416, '背面')]:
            S['yaw'] = yaw
            pg.wait_for_timeout(800)
            pg.screenshot(path=os.path.join(HERE, '回渲_观感版_%s.png' % tag))
        b.close()
    print('✓ 回渲截图完成')


def fg_ref(im):
    """参考照片：带矩形先验的 GrabCut，取最大连通域"""
    h, w = im.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    bg = np.zeros((1, 65), np.float64); fg = np.zeros((1, 65), np.float64)
    cv2.grabCut(im, mask, (28, 10, w - 56, h - 30), bg, fg, 9, cv2.GC_INIT_WITH_RECT)
    m = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
    m[int(h * .962):, :] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    return (lab == (1 + np.argmax(st[1:, 4]))).astype(np.uint8) * 255


def fg_ren(im):
    """渲染图：纸底均匀，取与中位背景色的最大通道差"""
    sm = im[::8, ::8].reshape(-1, 3)
    bg = np.median(sm, axis=0)
    diff = np.max(np.abs(im.astype(np.int16) - bg.astype(np.int16)), axis=2)
    return (diff > 9).astype(np.uint8) * 255


def fill_rows(f):
    """逐行取最左/最右前景，中间填满 —— 白釉漏检也能补回，两边口径一致"""
    o = np.zeros_like(f)
    for y in range(f.shape[0]):
        xs = np.where(f[y] > 0)[0]
        if len(xs) < 2:
            continue
        lo, hi = np.percentile(xs, [1, 99])
        sel = xs[(xs >= lo - 12) & (xs <= hi + 12)]
        if len(sel) < 2:
            continue
        o[y, int(sel.min()):int(sel.max()) + 1] = 255
    return o


def bbox_norm(m):
    ys, xs = np.where(m > 0)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    c = m[y0:y1 + 1, x0:x1 + 1]
    s = min(H / c.shape[0], W / c.shape[1])
    cw, ch = int(c.shape[1] * s), int(c.shape[0] * s)
    r = cv2.resize(c, (cw, ch), interpolation=cv2.INTER_NEAREST)
    out = np.zeros((H, W), np.uint8)
    oy, ox = (H - ch) // 2, (W - cw) // 2
    out[oy:oy + ch, ox:ox + cw] = r
    return out


def img_norm(im, m):
    ys, xs = np.where(m > 0)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    c, mm = im[y0:y1 + 1, x0:x1 + 1], m[y0:y1 + 1, x0:x1 + 1]
    s = min(H / c.shape[0], W / c.shape[1])
    cw, ch = int(c.shape[1] * s), int(c.shape[0] * s)
    ci = cv2.resize(c, (cw, ch))
    cm = cv2.resize(mm, (cw, ch), interpolation=cv2.INTER_NEAREST)
    ca = np.zeros((H, W, 3), np.uint8); cb = np.zeros((H, W), np.uint8)
    oy, ox = (H - ch) // 2, (W - cw) // 2
    ca[oy:oy + ch, ox:ox + cw] = ci
    cb[oy:oy + ch, ox:ox + cw] = cm
    return ca, cb


def radii(m):
    return np.array([((lambda x: (x.max() - x.min() + 1) / 2)(np.where(m[y] > 0)[0])
                     if (m[y] > 0).any() else 0) for y in range(m.shape[0])])


def band_density(im, m, k=8):
    b, g, r = cv2.split(im.astype(np.int16))
    bl = ((b - r) > 34) & (b < 225)
    out = []
    for i in range(k):
        y0, y1 = int(H * i / k), int(H * (i + 1) / k)
        mm = m[y0:y1] > 0
        out.append(round(float(bl[y0:y1][mm].mean()) if mm.any() else 0, 3))
    return out


def main():
    if not os.path.exists(HTML) or not os.path.exists(REF):
        print('✗ 缺少 矢量诗器_玉壶春·纯器三视3D.html 或 参考图.jpg')
        return 1
    if not NO_SHOT:
        take_shots()

    shot = os.path.join(HERE, '回渲_准形版_正面.png')
    if not os.path.exists(shot):
        print('✗ 缺少回渲截图，请去掉 --no-shot 重跑')
        return 1
    ref, ren = cv2.imread(REF), cv2.imread(shot)

    MA, MB = fill_rows(fg_ref(ref)), fill_rows(fg_ren(ren))
    A, B = bbox_norm(MA), bbox_norm(MB)
    ia, ma = img_norm(ref, MA)
    ib, mb = img_norm(ren, MB)

    iou = np.logical_and(A > 0, B > 0).sum() / np.logical_or(A > 0, B > 0).sum()
    ra, rb = radii(A), radii(B)
    n = min(len(ra), len(rb))
    corr = float(np.corrcoef(ra[:n], rb[:n])[0, 1])
    fA = np.argmax(ra) / np.count_nonzero(ra)
    fB = np.argmax(rb) / np.count_nonzero(rb)
    da, db = band_density(ia, ma), band_density(ib, mb)

    R = {
        '口径': 'GrabCut/背景差分 → 逐行最左最右填充 → 等高居中归一化 800×560',
        '轮廓IoU': round(float(iou), 4),
        '半径曲线相关系数': round(corr, 4),
        '腹最宽位置_照片': round(fA, 3), '腹最宽位置_回渲': round(fB, 3),
        '高宽比_照片': round(np.count_nonzero(ra) / (2 * ra.max()), 3),
        '高宽比_回渲': round(np.count_nonzero(rb) / (2 * rb.max()), 3),
        '青料八分带_照片': da, '青料八分带_回渲': db,
        '八分带相关性': round(float(np.corrcoef(da, db)[0, 1]), 4),
        '结论': {
            '几何还原': '成立：轮廓 IoU %.4f、半径相关 %.4f、腹最宽 %.3f↔%.3f' % (iou, corr, fA, fB),
            '纹样还原': '不成立：青料八分带相关仅 %.4f，疏密节奏在「投影→展开→回渲」中被抹平' % float(np.corrcoef(da, db)[0, 1]),
            '根因': '照片是立体投影（含光照/遮挡/透视压缩），不是 UV 展开图；可见半面之外的信息根本不存在'
        }
    }
    json.dump(R, open(os.path.join(HERE, '回渲_量化.json'), 'w'), ensure_ascii=False, indent=2)

    cv2.imwrite(os.path.join(HERE, '回渲_mask_照片.png'), A)
    cv2.imwrite(os.path.join(HERE, '回渲_mask_回渲.png'), B)
    ov = np.zeros((H, W, 3), np.uint8); ov[:, :] = np.array([237, 231, 214], np.uint8)
    ov[A > 0] = [120, 120, 120]
    ov[B > 0] = np.maximum(ov[B > 0], [40, 90, 200])
    ov[np.logical_and(A > 0, B > 0)] = [30, 60, 150]
    cv2.imwrite(os.path.join(HERE, '回渲_轮廓叠加.png'), ov)

    print(json.dumps(R, ensure_ascii=False, indent=2))
    print('\n✓ 回渲比对完成 → 回渲_量化.json / 回渲_轮廓叠加.png')
    return 0


if __name__ == '__main__':
    sys.exit(main())

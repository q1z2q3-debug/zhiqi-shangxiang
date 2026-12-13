# -*- coding: utf-8 -*-
r"""
视觉效果谱 · 采样（工作流第 7 步 / 上）
========================================
核心命题：照片 = 立体本体在「某一视角 × 某一光照 × 某一描边 × 某一档位」下的
          一次视觉效果，不是本体本身，也不是唯一真值。

本脚本从同一个 3D 本体按四元组 (form, yaw, pitch, day, outline) 采 12 张平面图，
与参考照片并列，用同一口径量化每张与照片的差异，实证「一体多面」。

输出（写到脚本同目录）：
    视觉效果_样本/*.jpg        12 张缩略
    视觉效果_样本/raw/*.png    12 张原截图（量化用）
    视觉效果_样本/谱.json      每张的状态 + IoU + 八分带相关
"""
import os, json, math, cv2
import numpy as np
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(HERE, '矢量诗器_玉壶春·纯器三视3D.html')
REF = os.path.join(HERE, '参考图.jpg')
OUT = os.path.join(HERE, '视觉效果_样本')
RAW = os.path.join(OUT, 'raw')
os.makedirs(RAW, exist_ok=True)

Y0 = math.pi / 4          # 引擎正视基准
H, W = 800, 560           # 量化归一化尺寸
THUMB = (360, 520)

EXE = os.environ.get('CHROMIUM', '/usr/local/bin/chromium')
ARGS = ['--no-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle',
        '--use-angle=swiftshader', '--disable-gpu-sandbox']

# (id, 标签, 说明, form, yaw, pitch, dayT, outline)
SAMPLES = [
    ('S00', '参考照片', '立体本体的一次视觉效果（正视 · 日光 · 无描边）', None, None, None, 1, False, 9.0),
    ('S01', '观感版 · 正视 · 白昼', '同一本体，换档位', 0, Y0,         0.06,  1, False, 9.0),
    ('S02', '观感版 · 45° · 白昼', '只转绕轴角：旋转体侧影几乎不变', 0, Y0+math.pi/4, 0.06, 1, False, 9.0),
    ('S03', '观感版 · 近景放大', '只改景别 radius 9.0→4.6', 0, Y0,    0.06,  1, False, 4.6),
    ('S04', '观感版 · DAY 关 · 冷调', '只换光照 + 开描边', 0, Y0,      0.06,  0, True,  9.0),
    ('S05', '准形版 · 正视 · 白昼', '按照片实测器形 + 反投影展开', 1, Y0,   0.06,  1, False, 9.0),
    ('S06', '准形版 · 45° · 白昼', '只转绕轴角：IoU 差 < 0.003', 1, Y0+math.pi/4, 0.06, 1, False, 9.0),
    ('S07', '准形版 · 描边 ON', '只开反向壳描边', 1, Y0,           0.06,  1, True,  9.0),
    ('S08', '准形版 · DAY 关 · 冷调', '只换光照（青料检测口径失效）', 1, Y0, 0.06, 0, True, 9.0),
    ('S09', '折中版 · 正视 · 白昼', '实测器形 × 饱满纹样', 2, Y0,      0.06,  1, False, 9.0),
    ('S10', '折中版 · 俯视', '只换俯仰：轮廓 IoU 掉到 0.54', 2, Y0,  1.35,  1, False, 9.0),
    ('S11', '折中版 · 仰视', '只换俯仰：第三张「照片」', 2, Y0,      -1.15, 1, False, 9.0),
]


# ── 量化口径：与 回渲比对.py 完全一致 ──
def fg_ref(im):
    h, w = im.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    bg = np.zeros((1, 65), np.float64); fg = np.zeros((1, 65), np.float64)
    cv2.grabCut(im, mask, (28, 10, w - 56, h - 30), bg, fg, 9, cv2.GC_INIT_WITH_RECT)
    m = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
    m[int(h * .962):, :] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    return (lab == (1 + np.argmax(st[1:, 4]))).astype(np.uint8) * 255


def fg_ren(im):
    sm = im[::8, ::8].reshape(-1, 3)
    bg = np.median(sm, axis=0)
    diff = np.max(np.abs(im.astype(np.int16) - bg.astype(np.int16)), axis=2)
    return (diff > 9).astype(np.uint8) * 255


def fill_rows(f):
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


def norm_pair(m):
    ys, xs = np.where(m > 0)
    if not len(xs):
        return np.zeros((H, W), np.uint8)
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
    if not len(xs):
        return np.zeros((H, W, 3), np.uint8), np.zeros((H, W), np.uint8)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    c, mm = im[y0:y1 + 1, x0:x1 + 1], m[y0:y1 + 1, x0:x1 + 1]
    s = min(H / c.shape[0], W / c.shape[1])
    cw, ch = int(c.shape[1] * s), int(c.shape[0] * s)
    ci = cv2.resize(c, (cw, ch)); cm = cv2.resize(mm, (cw, ch), interpolation=cv2.INTER_NEAREST)
    ca = np.zeros((H, W, 3), np.uint8); cb = np.zeros((H, W), np.uint8)
    oy, ox = (H - ch) // 2, (W - cw) // 2
    ca[oy:oy + ch, ox:ox + cw] = ci; cb[oy:oy + ch, ox:ox + cw] = cm
    return ca, cb


def band(im, m, k=8):
    b, g, r = cv2.split(im.astype(np.int16))
    bl = ((b - r) > 34) & (b < 225)
    out = []
    for i in range(k):
        y0, y1 = int(H * i / k), int(H * (i + 1) / k)
        mm = m[y0:y1] > 0
        out.append(round(float(bl[y0:y1][mm].mean()) if mm.any() else 0, 3))
    return out


def score(ref_im, shot_im):
    MA, MB = fill_rows(fg_ref(ref_im)), fill_rows(fg_ren(shot_im))
    A, B = norm_pair(MA), norm_pair(MB)
    ia, ma = img_norm(ref_im, MA); ib, mb = img_norm(shot_im, MB)
    inter = np.logical_and(A > 0, B > 0).sum()
    union = np.logical_or(A > 0, B > 0).sum()
    iou = float(inter / union) if union else 0.0
    da, db = band(ia, ma), band(ib, mb)
    try:
        bc = float(np.corrcoef(da, db)[0, 1])
    except Exception:
        bc = 0.0
    if np.isnan(bc):
        bc = 0.0
    return round(iou, 4), round(bc, 4), da, db


def thumb_from(path, is_ref=False):
    im = Image.open(path).convert('RGB')
    if is_ref:
        w, h = im.size
        im = im.crop((0, 0, w, int(h * .958)))     # 去水印行
        return ImageOps.contain(im, THUMB, Image.LANCZOS)
    w, h = im.size
    im = im.crop((int(w * .28), int(h * .10), int(w * .72), int(h * .94)))
    return ImageOps.contain(im, THUMB, Image.LANCZOS)


def shoot():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=EXE, args=ARGS)
        pg = b.new_page(viewport={'width': 1440, 'height': 900})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.goto('file://' + HTML); pg.wait_for_timeout(7000)
        pg.evaluate("document.querySelectorAll('#head,#badge,#bar,#panel,#showWrap,#hint,"
                    "#live,#stageNote,#viewBar,#sheet,#triLabels,#audit,#visPanel,#visBtn')"
                    ".forEach(function(e){e.style.display='none';});")
        for sid, lab, desc, fm, yaw, pitch, day, ol, rad in SAMPLES:
            if fm is None:
                continue
            pg.evaluate('__VEC_SETFORM__(%d)' % fm)
            pg.evaluate('__VEC_SETSTAGE__(4)')
            pg.evaluate("""(function(y,p,d,o,r){var S=__VEC_STATE__;
                S.gaze=false;S.spin=false;S.moving=false;S.dragging=false;S.triview=false;
                S.yaw=y;S.target=y;S.pitch=p;S.dayT=d;S.day=d;S.outline=o;S.radius=r;})(%r,%r,%d,%s,%r)"""
                        % (yaw, pitch, day, 'true' if ol else 'false', rad))
            pg.wait_for_timeout(1700)
            pg.screenshot(path=os.path.join(RAW, sid + '.png'))
            print('  ✓', sid, lab)
        b.close()
        if errs:
            print('  ! pageerror', errs[:2])
    print('✓ 12 张视觉样本已采')


def main():
    if not os.path.exists(HTML) or not os.path.exists(REF):
        print('✗ 缺少成品 HTML 或 参考图.jpg'); return 1
    shoot()
    ref = cv2.imread(REF)
    rows = []
    # 参考照片缩略
    t = thumb_from(REF, True)
    t.save(os.path.join(OUT, 'S00.jpg'), 'JPEG', quality=86, optimize=True)
    for sid, lab, desc, fm, yaw, pitch, day, ol, rad in SAMPLES:
        jpg = os.path.join(OUT, sid + '.jpg')
        if sid == 'S00':
            rows.append(dict(id=sid, label=lab, desc=desc, state=None,
                             iou=1.0, band=1.0, note='基准 · 照片本身'))
            continue
        raw = os.path.join(RAW, sid + '.png')
        thumb_from(raw).save(jpg, 'JPEG', quality=84, optimize=True)
        iou, bc, da, db = score(ref, cv2.imread(raw))
        rows.append(dict(id=sid, label=lab, desc=desc,
                         state=dict(form=fm, yaw=round(yaw, 4), pitch=pitch, day=day, outline=ol, radius=rad),
                         iou=iou, band=bc, band_ref=da, band_shot=db, note=''))
    # 统计：同一本体不同视觉效果的离散度
    ious = [r['iou'] for r in rows if r['state']]
    bands = [r['band'] for r in rows if r['state']]
    meta = dict(
        thesis='照片是立体本体的视觉效果之一：(视角 × 光照 × 描边 × 档位) 的一次采样',
        n=len(rows),
        iou_range=[round(min(ious), 4), round(max(ious), 4)],
        iou_spread=round(max(ious) - min(ious), 4),
        band_range=[round(min(bands), 4), round(max(bands), 4)],
        band_spread=round(max(bands) - min(bands), 4),
        geometry='几何可从照片逆渲染还原：轮廓 IoU 0.9012、半径相关 0.978',
        rhythm='纹样疏密节奏不可直接还原：八分带相关仅 0.2899',
        rows=rows)
    json.dump(meta, open(os.path.join(OUT, '谱.json'), 'w'), ensure_ascii=False, indent=2)
    print('\n谱.json：')
    print('  IoU 区间', meta['iou_range'], '离散', meta['iou_spread'])
    print('  节奏相关区间', meta['band_range'], '离散', meta['band_spread'])
    for r in rows:
        print('  %s %-24s IoU %.4f | 节奏 %+.4f' % (r['id'], r['label'], r['iou'], r['band']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

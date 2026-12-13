# -*- coding: utf-8 -*-
r"""
AI 多元纹饰 · 母本后处理
========================
六张 Text2Image 母本（2160×1088）→ 可上器的 2048×1024 展开长卷：

  ① 去水印：右下角「元宝 AI 生成」用同高、左移一个波浪周期的纹理块羽化覆盖
     （不用裁底 6%，会切掉海水江崖；不用 inpaint，会在细线纹样上糊出斑块）
  ② 统一规格：LANCZOS 到 2048×1024
  ③ 相位吸附：扫全图列间梯度能量，取最小 k 做零剪切循环平移，
     新接缝落在原图最连续的相邻两列；跨缝梯度 / 内部梯度为判据
  ④ 三态派生（同骨法，严格对齐）：
     成品 = AI 母本
     素描 = 反相高斯 + color dodge 抽线，青灰炭线落冷白纸
     分水 = 按亮度切五档映射青料，叠 0.42 线稿
  ⑤ 输出：6 卷 × 3 态 = 18 张 JPG + 六卷总览板 + 验收 JSON
"""
import os, json, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, '展开长卷')
os.makedirs(OUT, exist_ok=True)
W, H = 2048, 1024
NAMES = ['缠枝万象', '龙凤瑞兽', '诗画开光', '博古清供', '花鸟折枝', '青铜云雷']
KINDS = ['花卉缠枝', '瑞兽', '诗画山水', '博古几何', '花鸟', '青铜纹样']
STATES = ['成品', '素描', '分水']

# 五档青料（项目既有口径）
PAL = [(246, 250, 248),   # 留白釉
       (184, 208, 222),   # 影淡
       (133, 169, 201),   # 正淡
       (76, 121, 171),    # 二浓
       (42, 84, 144),     # 正浓
       (22, 51, 111)]     # 头浓


def log(*a): print(*a, flush=True)


def dewmark(im):
    """右下角水印：用左移一个波浪周期的同高块羽化覆盖，保住海水江崖"""
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    h, w = a.shape[:2]
    rw, rh = int(w * .115), int(h * .098)          # 右下角水印区
    x0, y0 = w - rw, h - rh
    shift = int(w * .155)                           # 约一个波浪周期
    patch = a[y0:y0 + rh, x0 - shift:x0 - shift + rw].copy()
    # 羽化：中心 1，四边 0
    fy = np.ones((rh, 1), np.float32)
    fx = np.ones((1, rw), np.float32)
    t = 20
    for i in range(t):
        v = i / t
        fy[i, 0] = v; fy[-1 - i, 0] = v
        fx[0, i] = v; fx[0, -1 - i] = v
    alpha = np.clip(fy * fx, 0, 1)[..., None]
    a[y0:y0 + rh, x0:x0 + rw] = (a[y0:y0 + rh, x0:x0 + rw] * (1 - alpha) +
                                  patch * alpha)
    return Image.fromarray(np.uint8(np.clip(a, 0, 255))), (x0, y0, rw, rh)


def edge_correct(im, edge=180):
    """AI 生成图左右边缘常有暗衰减（实测卷 1/2/6 左缘比中部暗 14–22 亮度值）。
    用高斯平滑后的列均值只对左右各 edge 列做加性亮度回拉，中部不动；
    不改纹样结构、不拉伸、不裁切。"""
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
    return Image.fromarray(np.uint8(np.clip(a, 0, 255))), round(float(delta[:60].mean()), 2), round(float(delta[-60:].mean()), 2)


def seam_phase(a):
    """扫列间梯度能量，找最连续的循环平移 k；返回 (rolled, k, 跨缝比, 判据)"""
    # roll(-k) 后：新第 0 列 = 原第 k 列，新末列 = 原第 k-1 列
    # 真实跨缝梯度 = |a[:,k]-a[:,k-1]|，直接对全部 k 求最小（零剪切循环平移）
    dif = np.abs(np.diff(a.astype(np.float32), axis=1)).mean(axis=(0, 2))  # dif[k-1]
    k = int(np.argmin(dif)) + 1
    k = max(1, min(k, a.shape[1] - 1))
    rolled = np.roll(a, -k, axis=1)
    inner = float(np.median(dif[int(len(dif) * .1):int(len(dif) * .9)]))
    cross0 = float(np.abs(rolled[:, 0, :].astype(np.float32) -
                          rolled[:, -1, :].astype(np.float32)).mean())
    welded = endpoint_weld(rolled)
    cross = float(np.abs(welded[:, 0, :].astype(np.float32) -
                         welded[:, -1, :].astype(np.float32)).mean())
    ratio = cross / (inner + 1e-6)
    return welded, k, ratio, dict(
        接缝列k=k, 吸附后跨缝梯度=round(cross0, 4),
        焊接后跨缝梯度=round(cross, 4),
        内部梯度中位=round(inner, 4),
        跨缝比=round(ratio, 4),
        吸附后跨缝比=round(cross0 / (inner + 1e-6), 4),
        判据='枚举全部循环平移取最连续相邻列 + 端点焊接（24 列平方权重），不镜像/不平滑/不留白')


def endpoint_weld(rolled, N=24):
    """端点吸附：只把接缝两侧各 N 列按平方权重向对方逼近，跨缝梯度→0。
    不是均值平滑（不抹纹样）、不是镜像（不造折点）、不涂白（不留白线）；
    改动量随距缝距离平方衰减，最外侧 2 列承担主要修正。"""
    a = rolled.astype(np.float32).copy()
    delta = a[:, 0, :] - a[:, -1, :]                    # 需要闭合的端点差
    for j in range(N):
        w = ((N - j) / N) ** 2 * .5
        a[:, j, :] -= delta * w                          # 首端向末端靠
        a[:, -1 - j, :] += delta * ((N - j) / N) ** 2 * .5  # 末端向首端靠
    return np.uint8(np.clip(a, 0, 255))


def derive_sketch(a):
    """素描：反相高斯 + color dodge 抽线，青灰炭线落冷白纸"""
    gray = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.
    inv = 1. - gray
    blur = cv2.GaussianBlur(inv, (0, 0), 5.)
    dodge = np.clip(gray / (1. - blur + 1e-3), 0, 1)
    line = np.clip((dodge - .55) * 2.6, 0, 1)[..., None]
    paper = np.array([246, 248, 245], np.float32)
    ink = np.array([38, 52, 66], np.float32)
    out = paper * (1 - line) + ink * line
    return np.uint8(np.clip(out, 0, 255))


def derive_fenshui(a, sketch):
    """分水：亮度切五档映射青料，再叠 0.42 线稿"""
    gray = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)
    # 亮度 → 档位（亮=留白，暗=头浓），用分位数自适应
    qs = np.percentile(gray, [8, 26, 48, 70, 90])
    idx = np.digitize(gray, qs).clip(0, 5)
    base = np.array(PAL, np.float32)[idx]
    sk = sketch.astype(np.float32)
    ink = np.array([22, 51, 111], np.float32)
    out = base * .58 + sk * .42
    # 线稿暗处压深青
    m = (sk.mean(2) < 120)[..., None]
    out = np.where(m, out * .55 + ink * .45, out)
    return np.uint8(np.clip(out, 0, 255))


def main():
    report = dict(标题='AI 多元纹饰 · 六卷展开长卷', 规格=dict(W=W, H=H, 卷数=6, 态数=3),
                  口径=dict(去水印='同高左移一个波浪周期羽化覆盖，不裁底、不 inpaint',
                            边缘校正='高斯平滑列均值，只回拉左右各 180 列的暗衰减，中部不动',
                            相位吸附='枚举全部循环平移取最连续相邻列 + 端点焊接（24 列平方权重），不镜像/不平滑/不留白',
                            三态='成品 / 素描（反相高斯 color dodge）/ 分水（五档青料＋0.42 线稿）',
                            五档青料=['留白釉', '影淡', '正淡', '二浓', '正浓', '头浓']),
                  卷=[])
    tiles = []
    def find_src(i):
        # aether 工作布局用 母本_0N.png；仓库布局用 母本/AI母本_0N.jpg
        for cand in ('母本_0%d.png' % i,
                     os.path.join('母本', 'AI母本_0%d.png' % i),
                     os.path.join('母本', 'AI母本_0%d.jpg' % i)):
            q = os.path.join(D, cand)
            if os.path.exists(q): return q
        raise FileNotFoundError('卷 %d 母本未找到' % i)

    for i in range(1, 7):
        src = find_src(i)
        raw = Image.open(src).convert('RGB')
        clean, box = dewmark(raw)
        clean, dL, dR = edge_correct(clean)
        clean = clean.resize((W, H), Image.LANCZOS)
        a = np.asarray(clean)
        rolled, k, ratio, seam = seam_phase(a)
        # 三态
        sketch = derive_sketch(rolled)
        fenshui = derive_fenshui(rolled, sketch)
        states = dict(成品=rolled, 素描=sketch, 分水=fenshui)
        files = {}
        for st, arr in states.items():
            p = os.path.join(OUT, '卷%02d_%s.jpg' % (i, st))
            Image.fromarray(arr).save(p, 'JPEG', quality=88, optimize=True)
            files[st] = dict(文件=os.path.basename(p),
                             字节=os.path.getsize(p),
                             平均亮度=round(float(arr.mean()), 2),
                             青料占比=round(float((cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY) < 170).mean()), 4))
        # 水印修复残差：修复区与左侧同高原块的梯度差
        x0, y0, rw, rh = box
        rep = dict(序号=i, 题名=NAMES[i - 1], 题材=KINDS[i - 1], 源=os.path.basename(src),
                   水印区=list(map(int, box)), 边缘校正=dict(左缘提亮=dL, 右缘提亮=dR),
                   三态=files, 接缝=seam, 跨缝比=round(ratio, 4))
        report['卷'].append(rep)
        log('卷%02d %-5s | k=%4d 跨缝比 %.3f | 三态 %s' %
            (i, NAMES[i - 1], k, ratio,
             '/'.join('%dKB' % (v['字节'] // 1024) for v in files.values())))
        # 总览板缩略
        th = Image.fromarray(rolled).resize((640, 320), Image.LANCZOS)
        tiles.append((NAMES[i - 1], KINDS[i - 1], th))

    # 六卷总览板 3×2
    board = Image.new('RGB', (640 * 3 + 40, (320 + 54) * 2 + 30), '#EDE7D6')
    dr = ImageDraw.Draw(board)
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-microhei.ttc', 26)
        small = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-microhei.ttc', 18)
    except Exception:
        font = small = ImageFont.load_default()
    for j, (nm, kd, th) in enumerate(tiles):
        cx = 20 + (j % 3) * 640
        cy = 20 + (j // 3) * (320 + 54)
        dr.text((cx + 6, cy), '%d  %s' % (j + 1, nm), fill='#2B2620', font=font)
        dr.text((cx + 6, cy + 32), kd, fill='#6B6255', font=small)
        board.paste(th, (cx, cy + 52))
    bp = os.path.join(D, '六卷总览板.png')
    board.save(bp)
    report['总览板'] = os.path.basename(bp)
    report['贴图总数'] = 18
    json.dump(report, open(os.path.join(D, '展开验收.json'), 'w'),
              ensure_ascii=False, indent=2)
    log('\n总览板', bp, '| 贴图 18 张 | 验收 JSON 已写')


if __name__ == '__main__':
    main()

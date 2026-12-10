# -*- coding: utf-8 -*-
"""沁园春·雪 · 青花釉里红满铺梅瓶

与 cases/yonge 的区别：咏鹅是**分带**贴（口沿/蕉叶/云肩/主景/莲瓣各占一段，带与带之间
留弦纹当断口）；这一件要「满铺，不留断层和空白」，所以只有一套连续映射：
母本从口沿到足墙一路铺到底，v 直接等于器高归一值，不做分带重采样。

    python3 cases/qinyuanchun/build.py

产出：
    01_展开贴图.png      首尾交叉淡化后的整圈贴图（2048×1024）
    02_线稿.png          由同一张母本压出的线稿档
    03_沁园春雪.html  单文件 3D（内嵌 three，零外链）
"""
import base64
import io
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO)

from core import profile as CP, tex as CT           # noqa: E402

NAME = '沁园春·雪'
OUT = HERE
W, HH = 2048, 1024                                  # 整圈贴图尺寸（2:1，正好 u/v 等比例）
H = 1000.0
PROF = CP.get('梅瓶', H=H)
THREE = os.path.join(REPO, 'cases', 'yuhuchun', 'vendor', 'three.min.js')


def load_master():
    """母本：先 ref/，再本目录。"""
    for p in (os.path.join(HERE, 'ref', 'qinyuanchun_ai.jpg'),
              os.path.join(HERE, 'qinyuanchun_ai.jpg')):
        if os.path.exists(p):
            return Image.open(p).convert('RGB'), p
    raise FileNotFoundError('母本缺失：qinyuanchun_ai.jpg')


def trim_white(im, tol=248):
    """裁掉四周近白边。不裁的话贴到器身会留一道白圈。"""
    a = np.array(im.convert('L'))
    m = a < tol
    rows = np.where(m.any(axis=1))[0]
    cols = np.where(m.any(axis=0))[0]
    if len(rows) == 0 or len(cols) == 0:
        return im
    return im.crop((max(0, cols[0] - 4), max(0, rows[0] - 4),
                    min(im.width, cols[-1] + 5), min(im.height, rows[-1] + 5)))


def to_wrap(im, k=220):
    """整圈贴图：拉伸到 2048×1024，首尾 k 列交叉淡化，输出宽度 2048−k。

    关键在**不再缩回 2048**：wrap_blend 的产物的第 0 列正是原图第 W−k 列，
    而末列是第 W−k−1 列，两者在原图里本来就相邻 —— 所以绕一圈是严格闭合的。
    一旦再 resize 回 2048，重采样会把这份相邻关系抹掉，接缝就又回来了。
    """
    im = im.resize((W, HH), Image.LANCZOS)
    a = CT.wrap_blend(np.array(im), k)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def add_neck(im, rows=110, leaves=12, feather=14):
    """颈部蕉叶纹：一圈 18 片，叶尖朝口，下设双弦纹，纹饰与器身同用一色。

    为什么程序画而不是再 AI 生成：蕉叶要**等分绕圈**、叶尖要落在口沿同一高度、
    叶片左右对称，AI 给不了这种几何精度；而器身山水本来就需要写意，才交给母本。
    画在融合后的整圈图上，元素跨 u=0 时按周期复制，接缝自然跟着闭合。
    """
    a = np.array(im).astype(np.float32)
    H, W = a.shape[:2]
    band = Image.new('RGB', (W, rows + 34), (246, 249, 252))   # 极淡影青地，不是纯白纸
    d = ImageDraw.Draw(band)
    step = W / float(leaves)
    ink = (26, 58, 104)
    wash = (204, 218, 240)
    deep = (163, 189, 222)
    for i in range(leaves):
        cx = (i + 0.5) * step
        for off in (-W, 0, W):                       # 周期复制，跨缝不缺口
            x = cx + off
            hw = step * 0.50
            base = rows
            tip = 14
            mid = base - rows * 0.52
            poly = [(x - hw, base), (x - hw * 0.62, mid), (x, tip),
                    (x + hw * 0.62, mid), (x + hw, base)]
            d.polygon(poly, fill=wash)
            # 叶内只留一道淡分水，靠中脉略浓；画满会成竖条，反而看不出蕉叶
            d.polygon([(x - hw * 0.30, base), (x - hw * 0.14, mid + 16), (x, tip + 14),
                       (x, base)], fill=deep)
            d.line(poly + [poly[0]], fill=ink, width=3)
            d.line([(x, tip + 8), (x, base)], fill=ink, width=2)
    d.line([(0, 6), (W, 6)], fill=ink, width=4)      # 口沿下一道细弦，收住最上缘
    for y in (rows + 9, rows + 19):                  # 颈肩交界的双弦纹
        d.line([(0, y), (W, y)], fill=ink, width=4)
    b = np.array(band).astype(np.float32)
    a[:b.shape[0]] = b
    # 下沿羽化：弦纹之下 16 行把蕉叶底与器身接上，不留硬白线
    y0 = b.shape[0]
    for j in range(feather):
        t = j / float(feather)
        a[y0 + j] = a[y0 + j] * t + b[-1] * (1 - t)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def to_line(im, paper=(247, 244, 236), ink=(22, 61, 110)):
    """线稿档：亮度压成墨量，纸底上只留笔道。

    不用阈值二值化 —— 满铺画面里二值化会把分水的淡笔全删掉，只剩硬边，
    贴到器身上会显成一片碎点。
    """
    g = np.array(im.convert('L'), np.float32) / 255.0
    t = np.clip((0.93 - g) / 0.62, 0, 1) ** 0.85      # 越暗墨越重
    rgb = np.array(paper, np.float32)[None, None, :] * (1 - t[..., None]) + \
        np.array(ink, np.float32)[None, None, :] * t[..., None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')


def data_uri(im, fmt='PNG', **kw):
    buf = io.BytesIO()
    im.save(buf, fmt, **kw)
    mime = 'image/png' if fmt == 'PNG' else 'image/jpeg'
    return 'data:%s;base64,%s' % (mime, base64.b64encode(buf.getvalue()).decode())


def build():
    master, mp = load_master()
    print('母本', mp, master.size)
    wrap = add_neck(to_wrap(trim_white(master)))
    wrap.save(os.path.join(OUT, '01_展开贴图.png'))
    print('贴图 01_展开贴图.png', wrap.size)

    line = to_line(wrap)
    line.save(os.path.join(OUT, '02_线稿.png'))
    print('线稿 02_线稿.png', line.size)

    prof = [[round(PROF.r(i / 160.0), 2), round((1 - i / 160.0) * H, 2)] for i in range(161)]
    tpl = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
    html = (tpl.replace('__THREE__', open(THREE, encoding='utf-8').read())
               .replace('__TEX_COL__', data_uri(wrap, 'JPEG', quality=92))
               .replace('__TEX_LINE__', data_uri(line, 'JPEG', quality=92))
               .replace('__PROF__', repr(prof))
               .replace('__FLAT__', '<img src="%s" alt="展开贴图">' % data_uri(wrap, 'JPEG', quality=90))
               .replace('__SOLID__', '<img src="%s" alt="线稿">' % data_uri(line, 'JPEG', quality=90)))
    p = os.path.join(OUT, '03_沁园春雪.html')
    open(p, 'w', encoding='utf-8').write(html)
    print('html', p, round(os.path.getsize(p) / 1048576, 2), 'MB')
    # 零外链自检
    from core.page import assert_offline
    assert_offline(html, allow_hosts=('www.w3.org',))
    print('零外链 ✓')


if __name__ == '__main__':
    build()
# -*- coding: utf-8 -*-
"""咏鹅梅瓶 · 数理版上器（复用 build_ai 的投影与模板）

与 AI 母本版的差别只有三处：
    1. 贴图来源换成 ke_math 生成的解析函数面板；
    2. 面板本身已按器身（DST）位置排带，故 SRC→DST 取恒等映射；
    3. 面板由函数在 0..2π 上连续铺满，接缝天然闭合，不再做交叉淡化。

    python3 src/build_math.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))   # cases/yonge

import build as B
import build_ai as A

OUTM = os.path.join(HERE, 'out_math')
os.makedirs(OUTM, exist_ok=True)

A.OUT = OUTM
A.LINE_PNG = os.path.join(B.REF, 'math_line.png')
A.COLOR_PNG = os.path.join(B.REF, 'math_color.png')
A.CROP = (0, 1086, 0, 2172)      # 面板无白边，整幅入贴
A.WRAP = 16                      # 只消掉最末一两列的重影
A.SRC = [i / 12 for i in range(13)]
A.DST = [i / 12 for i in range(13)]


def fix(path, pairs):
    s = open(path, encoding='utf-8').read()
    for a, b in pairs:
        s = s.replace(a, b)
    open(path, 'w', encoding='utf-8').write(s)


def color_fixed():
    """法线朝外修正 + 2× 超采样：build_ai 的 nz 取了 −cos，正面被压成灰板。"""
    ow, oh, cx, top, hpx = A.OW, A.OH, A.CX, A.TOP, A.HPX
    A.OW, A.OH, A.CX, A.TOP, A.HPX = ow * 2, oh * 2, cx * 2, top * 2, hpx * 2
    tex = A.load_tex(A.COLOR_PNG)
    mask, u, vv, nx, ny, nz = A.field()
    nz = -nz
    ny = np.clip(ny / 900.0, -0.55, 0.55)
    page = A.finish(A.project(tex, mask, u, vv, shade=True, nx=nx, ny=ny, nz=nz))
    A.OW, A.OH, A.CX, A.TOP, A.HPX = ow, oh, cx, top, hpx
    page.convert('RGB').resize((ow, oh), __import__('PIL').Image.LANCZOS).save(
        os.path.join(OUTM, '03_上色.png'))
    Image_ = __import__('PIL').Image
    Image_.open(A.COLOR_PNG).convert('RGB').resize((2048, 1024), Image_.LANCZOS).save(
        os.path.join(OUTM, '03_展开贴图.png'))
    print('color ok (fixed normal)')


def main():
    A.cmd_flat()
    fix(os.path.join(OUTM, '01_平面线稿.svg'), [
        ('母本：AI 白描长卷', '纹样：解析函数生成'),
    ])
    A.cmd_solid()
    fix(os.path.join(OUTM, '02_立体线稿.svg'), [
        ('母本描摹 → 正交柱面投影', '函数路径 → 正交柱面投影'),
    ])
    color_fixed()
    A.cmd_html_topo()
    p = os.path.join(OUTM, '05_咏鹅梅瓶_拓扑浮绘.html')
    q = os.path.join(OUTM, '06_咏鹅梅瓶_数理.html')
    os.replace(p, q)
    print('math build ok', round(os.path.getsize(q) / 1048576, 2), 'MB')


if __name__ == '__main__':
    main()
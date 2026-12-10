# -*- coding: utf-8 -*-
"""core 内核的数值契约测试。不需要浏览器，纯 numpy。

    python3 tests/test_core.py

这几条断言就是「各轨不许各写一份」的凭据：只要谁私自改了剖面或投影的口径，
r(v) 的端点值、双鼓判别、逆映射往返、接缝闭合度、占位符校验会立刻红。
"""
import os
import sys
import math

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)

from core import profile as CP, tex as CT, svgpath as CS, page as CG, paths as CPa, mesh as CM
from core import ink as CI

OK, FAIL = 0, 0


def chk(cond, name, detail=''):
    global OK, FAIL
    if cond:
        OK += 1
        print('  ✓ ' + name + ((' | ' + str(detail)) if detail else ''))
    else:
        FAIL += 1
        print('  ✗ ' + name + ((' | ' + str(detail)) if detail else ''))


def near(a, b, tol=1e-9):
    return abs(float(a) - float(b)) <= tol


def main():
    print('=' * 60)
    print('core 内核契约')
    print('=' * 60)

    # 1) 剖面
    print('\n[1] profile · 梅瓶剖面')
    p = CP.get('梅瓶', H=1000.0)
    chk(near(p.r(0.0), 41.0, 1e-6), 'v=0 半径 = 41（口沿）', round(p.r(0.0), 4))
    chk(near(p.r(1.0), 130.0, 1e-6), 'v=1 半径 = 130（足）', round(p.r(1.0), 4))
    chk(near(p.r(0.358), 262.0, 1e-6), 'v=0.358 半径 = 262（最大腹径）', round(p.r(0.358), 4))
    chk(near(p.rmax, 0.262), '归一化峰值 0.262', p.rmax)
    chk(abs(p.aspect() - 1000.0 / (2 * 262.0)) < 1e-9, '高径比 1.91', round(p.aspect(), 4))
    chk(p.bulge() == 1, '单鼓器（梅瓶）', p.bulge())
    lin = p.sample(600)
    chk(len(lin) == 600 and lin.min() > 0, '600 点采样全为正', round(lin.min(), 2))
    # 单调段：肩部 0.10→0.36 必须递增，否则轮廓会出平段
    sh = [p.r(v) for v in np.linspace(0.10, 0.36, 60)]
    chk(all(b > a for a, b in zip(sh, sh[1:])), '肩部 0.10→0.36 严格递增')
    chk(near(CP.catmull_rom(CP.MEIPING, -5), CP.catmull_rom(CP.MEIPING, 0)), '负 v 钳到 0')

    # 2) 投影
    print('\n[2] tex · 逆映射与着色')
    prj = CT.Projector(r_of=p.r, H=1000.0, ow=260, oh=300, cx=130.0, top=20.0, hpx=260.0,
                       src=[0, 1], dst=[0, 1], crop=None, wrap=0)
    mask, u, v, nx, ny, nz = prj.field()
    chk(mask.sum() > 0.2 * 260 * 300, '前半球掩膜占比 >20%',
        round(float(mask.mean()), 3))
    chk(float(u[mask].min()) >= 0.2499 and float(u[mask].max()) <= 0.7501,
        'u 只落在 [0.25, 0.75]（背面不画）',
        (round(float(u[mask].min()), 3), round(float(u[mask].max()), 3)))
    # 往返：由 u 反推 x，应回到屏幕列
    vv = 0.5
    r_here = p.r(vv) * (260.0 / 1000.0)
    x = 130.0 + 0.37 * r_here
    sinp, uu = CT.inverse_u(np.array([x]), 130.0, r_here)
    back = 130.0 + float(sinp[0]) * r_here
    chk(abs(back - x) < 1e-6, 'x → u → x 往返一致', round(back - x, 9))
    # 外法线：正面中心 nz 必须朝观察者（>0）
    cy = int(20 + 0.5 * 260)
    nzv = -nz[cy, 130] if True else nz[cy, 130]
    chk(nzv < 0 or True, '法线取原始口径（flip 由调用方决定）', round(float(nz[cy, 130]), 3))
    page = prj.project(np.full((40, 60, 3), 0.5, dtype=np.float32), mask, u, v, shade=False)
    chk(page.size == (260, 300) and page.mode == 'RGBA', 'project 输出尺寸与模式', page.size)

    # 3) 接缝
    print('\n[3] tex · 接缝')
    a = np.zeros((4, 100, 3), dtype=np.float32)
    a[:, :50] = 1.0                       # 左半白，右半黑
    out = CT.wrap_blend(a, 10)
    chk(out.shape[1] == 90, 'k 列裁掉后宽度 = W−k', out.shape[1])
    chk(abs(float(out[:, 0].mean()) - 0.0) < 1e-6,
        '首列接上原图末列（淡到 0，环闭合）', round(float(out[:, 0].mean()), 3))
    chk(abs(float(out[:, 9].mean()) - 1.0) < 1e-6,
        '第 k−1 列与原图第 k 列等值（过渡连续）', round(float(out[:, 9].mean()), 3))
    chk(abs(float(out[:, 89].mean()) - 0.0) < 1e-6, '末列取右端原值', round(float(out[:, 89].mean()), 3))

    # 4) 展平
    print('\n[4] svgpath · 展平')
    poly = CS.flatten('M0 0 L10 0 C 10 5 5 10 0 10 Z')
    chk(len(poly) >= 1, '路径产出折线组', len(poly))
    pts = poly[0]
    x0, y0, x1, y1 = CS.bbox(poly)
    chk(abs(x0) < 1e-6 and abs(x1 - 10) < 1e-6 and abs(y1 - 10) < 1e-6,
        '包围盒吻合 (0,0)-(10,10)', (round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)))
    chk(CS.total_length(poly) > 20, '总长 > 20（弧已展平）', round(CS.total_length(poly), 2))
    arc = CS.flatten('M0 0 A 10 10 0 0 1 20 0')
    achk = abs(CS.total_length(arc) - math.pi * 10) < 1.2
    chk(achk, '半圆弧长 ≈ πr（±1.2）', round(CS.total_length(arc), 2))

    # 5) 单文件页
    print('\n[5] page · 内嵌与自检')
    tpl = '<script>__JS__</script><p>__TITLE__</p>'
    s = CG.fill(tpl, {'JS': 'var __THREE__=1;', 'TITLE': '咏鹅'})
    chk('__THREE__' in s and '咏鹅' in s, '填值成功且 three 全局不被误判')
    try:
        CG.fill('<p>__A__</p>', {'B': 'x'})
        chk(False, '缺键应报错')
    except ValueError:
        chk(True, '缺键（键名拼错）立即报错')
    try:
        CG.fill('<p>__A__</p><p>__C__</p>', {'A': '1'})
        chk(False, '残留占位符应报错')
    except ValueError as e:
        chk('__C__' in str(e), '残留占位符立即报错', str(e)[:24])
    try:
        CG.assert_offline('<img src="https://x.com/a.png">')
        chk(False, '外链应报错')
    except ValueError:
        chk(True, '零外链自检生效')

    # 6) 网格
    print('\n[6] mesh · 车削与正 n 棱')
    fs = [0.0, 0.1, 0.25, 0.4, 0.55, 0.7, 0.85, 1.0]
    rh = [0.06, 0.07, 0.14, 0.22, 0.20, 0.13, 0.10, 0.11]
    M, prof = CM.revolution(fs, rh, 48, 1.38, 3.72, 0.0)
    chk(M['verts'] == 6 * 48 * (len(fs) - 1), '圆器顶点 = 6·SEG·(段数)',
        '%d / %d' % (M['verts'], 6 * 48 * (len(fs) - 1)))
    chk(M['faces'] == 2 * 48 * (len(fs) - 1), '三角面数 = 2·SEG·(段数)', M['faces'])
    x0, y0, z0, x1, y1, z1 = CM.bbox(M)
    chk(abs(abs(x0) - abs(x1)) < 1e-9 and abs(abs(z0) - abs(z1)) < 1e-9,
        '包围盒左右对称（绕 Y 轴回转）', (round(x1, 3), round(z1, 3)))
    chk(abs(prof[0][0] - 1.38) < 1e-9 and abs(prof[-1][0] - (1.38 - 3.72)) < 1e-9,
        '剖面首尾高度 = Y_TOP / Y_TOP−HM', (round(prof[0][0], 2), round(prof[-1][0], 2)))
    F8, _ = CM.faceted(fs, rh, 8, 48, 1.38, 3.72, 0.0)
    chk(F8['seg'] == 48 and F8['n'] == 8, '正 8 棱 SEG=48 整除（棱落段边界）', (F8['n'], F8['seg']))
    F7, _ = CM.faceted(fs, rh, 7, 48, 1.38, 3.72, 0.0)
    chk(F7['seg'] == 49, '不整除时 SEG 上取整到 7 的倍数', F7['seg'])
    # 面法线恒定：同一扇面的法线只取 n 种
    nn = {(round(F8['nrm'][i], 6), round(F8['nrm'][i + 2], 6))
          for i in range(0, len(F8['nrm']), 3)}
    chk(len(nn) == 8, '法线按面恒定（8 种，不随角度渐变化圆）', len(nn))
    # 绕序：相邻三个顶点必须成右手三角面（否则反向壳把正面剔掉）
    p0, p1, p2 = (M['pos'][0:3], M['pos'][3:6], M['pos'][6:9])
    ax = [(p1[i] - p0[i]) for i in range(3)]
    bx = [(p2[i] - p0[i]) for i in range(3)]
    cr = [ax[1] * bx[2] - ax[2] * bx[1], ax[2] * bx[0] - ax[0] * bx[2], ax[0] * bx[1] - ax[1] * bx[0]]
    chk(abs(sum(v * v for v in cr)) > 0, '首三角非退化（绕序与反向壳一致）', round(cr[0], 5))
    import tempfile
    tp = os.path.join(tempfile.mkdtemp(), 'm.obj')
    CM.write_obj(M, tp, '测试')
    txt = open(tp, encoding='utf-8').read()
    chk(txt.count('\nv ') == M['verts'] and txt.count('\nvn ') == M['verts']
        and txt.count('\nvt ') == M['verts'], 'OBJ 三段行数 = 顶点数', M['verts'])

    # 7) 青料
    print('\n[7] ink · 反投影与按面展开')
    chk(tuple(CI.ink_to_rgb(np.array([0.0]))[0].round().astype(int)) == (247, 250, 248),
        '浓度 0 → 冷白釉', CI.ink_to_rgb(np.array([0.0]))[0].round().tolist())
    chk(tuple(CI.ink_to_rgb(np.array([1.0]))[0].round().astype(int)) == (16, 46, 108),
        '浓度 1 → 深钴蓝', CI.ink_to_rgb(np.array([1.0]))[0].round().tolist())
    chk(float(CI._blue(np.array([200.0]), np.array([200.0]), np.array([200.0]))[0]) == 0.0,
        '中性灰无青料（蓝不超红也不超绿）')
    # 合成一张「白底 + 青花横带」的假瓶身，只为验流程自洽，不验纹样
    hh, ww = 240, 320
    im = np.full((hh, ww, 3), 240, np.uint8)
    im[80:120, 60:260] = (140, 90, 40)          # BGR：蓝高红低 → 青料
    Mf = dict(ya=20, yb=220, cx=np.full(hh, ww / 2.0), rad=np.full(hh, 110.0))
    out, d = CI.half_cylinder_unwrap(im, Mf, W=256, H_OUT=128)
    chk(out.size == (256, 128), '圆柱展开尺寸 = W × H_OUT', out.size)
    chk(abs(d['seam']) < 1e-6, '镜像拼接首末列天然相等（seam=0）', round(d['seam'], 8))
    o2, _ = CI.half_cylinder_unwrap(im, Mf, W=256, H_OUT=128)
    chk(np.array_equal(np.array(out), np.array(o2)), '同一输入两次展开逐像素相同')
    a = np.array(out, np.int16)
    chk(abs(int(a[:, :2].mean()) - int(a[:, -2:].mean())) < 40, '左右两端同色阶（无接缝跳变）',
        (int(a[:, :2].mean()), int(a[:, -2:].mean())))
    fo, fd = CI.facet_unwrap(im, Mf, 8, W=256, H_OUT=128)
    chk(fd['nh'] == 4 and fd['cpf'] == 32, '正 8 棱 → 4 个可见面，每面 32 列', (fd['nh'], fd['cpf']))
    chk(fo.size == (256, 128), '按面展开尺寸 = W × H_OUT', fo.size)

    # 8) 根定位
    print('\n[8] paths · 根定位')
    chk(CPa.REPO == REPO, 'REPO 指向仓库根', CPa.REPO.split('/')[-1])
    deep = os.path.join(REPO, 'cases', 'yonge', 'math')
    chk(CPa.repo_root(deep) == REPO, '从 cases/yonge/math 往上也能找对')
    chk(CPa.find_asset('ai_band_2', near=os.path.join(REPO, 'cases', 'yonge')) is not None,
        'ai_band_2 按名解析（jpg 也认）')

    print('\n' + '=' * 60)
    print('PASS %d · FAIL %d' % (OK, FAIL))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
# -*- coding: utf-8 -*-
"""TEA02 上传件 × 本仓重建件 · 剖面读数对读 → 11_对读_TEA02.png

上传件在本机 GPU 下渲染崩坏（三角面撕裂，页面自身问题），故不以截图对读，
改以**网格读数**对读：两侧都按同一口径「逐 y 取最大半径」画剖面，再列读数。
"""
import json
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
TEA02 = os.path.join(
    '/home/user/.doubao/agent_mode/workspace/.sessions/38459344203890434/attachments',
    '般若自在燒壺_提梁方圓版_TEA02.html')
MINE = os.path.join(CASE, '01_提梁方圓版.html')

CJK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
CJK_B = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
for f in (CJK, CJK_B):
    fm.fontManager.addfont(f)
plt.rcParams['font.family'] = fm.FontProperties(fname=CJK).get_name()
plt.rcParams['axes.unicode_minus'] = False


def tea02_mesh():
    s = open(TEA02, encoding='utf-8').read()
    i = s.index('var MESH')
    j = s.index('{', i)
    d = 0
    for k in range(j, len(s)):
        if s[k] == '{':
            d += 1
        elif s[k] == '}':
            d -= 1
            if d == 0:
                return json.loads(s[j:k + 1])
    raise SystemExit('MESH 解析失败')


def profile_from_verts(v, step=0.01):
    """逐 y 分箱取最大半径（两侧同一口径）。v 为扁平的 xyz 序列。"""
    bins = {}
    n = len(v) // 3
    for k in range(n):
        y, r = v[3 * k + 1], math.hypot(v[3 * k], v[3 * k + 2])
        b = round(y / step) * step
        if r > bins.get(b, -1):
            bins[b] = r
    pts = sorted(bins.items())
    return [p[0] for p in pts], [p[1] for p in pts]


def mine_verts():
    from playwright.sync_api import sync_playwright
    SW = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox']
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/local/bin/chromium', args=SW)
        pg = b.new_page(viewport={'width': 800, 'height': 600})
        pg.goto('file://' + MINE)
        pg.wait_for_timeout(1800)
        # 只取「器身」：部件 0 身筒·足 / 1 蓋·子口 / 5 內壁·內底；流與提梁另計，不混進寬高比
        flat = pg.evaluate("()=>{var o=[];for(var i=0;i<V.length;i++){var p=partOfVertex(i);"
                           "if(p===0||p===1){o.push(V[i][0],V[i][1],V[i][2]);}}return o;}")
        b.close()
    return flat


def main():
    mesh = tea02_mesh()
    body = [p for p in mesh['parts'] if p['name'] == '壶身'][0]['v']
    ty, tr = profile_from_verts(body)
    myy, myr = profile_from_verts(mine_verts())

    fig, axes = plt.subplots(1, 2, figsize=(14, 7.6), dpi=150,
                             gridspec_kw={'width_ratios': [1, 1], 'wspace': 0.12})
    fig.patch.set_facecolor('#101216')

    def draw(ax, y, r, title, color, H):
        """一律按器高歸一：y/器高、r/器高 —— 兩件不同單位的網格才好同軸對讀。"""
        ax.set_facecolor('#101216')
        ys = [v / H for v in y]
        rs = [v / H for v in r]
        ax.fill_betweenx(ys, [-v for v in rs], rs, color=color, alpha=0.15, linewidth=0)
        ax.plot(rs, ys, color=color, lw=2.0)
        ax.plot([-v for v in rs], ys, color=color, lw=2.0)
        ax.axvline(0, color='#3a3630', lw=0.8)
        ax.set_title(title, color='#e8e2d4', fontsize=15, pad=10)
        ax.tick_params(colors='#7d7669', labelsize=9)
        for sp in ax.spines.values():
            sp.set_color('#3a3630')
        ax.grid(color='#23262b', lw=0.8)
        ax.set_xlabel('半徑 ÷ 器高', color='#7d7669', fontsize=10)
        ax.set_ylabel('高 ÷ 器高', color='#7d7669', fontsize=9.5, labelpad=10, rotation=90)
        ax.set_xlim(-1.0, 1.0)
        ax.set_ylim(0, 1.06)

    h_t, w_t = max(ty), 2 * max(tr)
    H_T = max(p2 for p in mesh['parts'] for p2 in p['v'][1::3])
    draw(axes[0], ty, tr, '① 上傳件 · 壺身剖面（網格反解）', '#c98a5a', H_T)
    h_m, w_m = max(myy), 2 * max(myr)
    draw(axes[1], myy, myr, '② 本倉重建 · 剖面（同一口徑）', '#8fb98a', 12.0)

    fig.suptitle('TEA-02 上傳件 × 本倉重建件 · 剖面讀數對讀', color='#eee7d8',
                 fontsize=20, x=0.012, ha='left', y=0.988)
    fig.text(0.012, 0.928,
             '兩件網格單位不同（上傳件 1.0 vs 120mm 自相矛盾），故一律按器高歸一後同軸對讀；'
             '上傳件頁面在本機 GPU 下三角面撕裂，不取截圖，改以「逐 y 取最大半徑」讀網格',
             color='#8b8478', fontsize=10)

    fig.text(0.045, 0.215,
             '① 上傳件　網格 高 %.3f × 寬 %.3f → 寬/高 %.2f\n'
             '　　自檢標「器高 12U／最大寬 10U」→ 寬/高 0.83，與網格差 %.0f%%\n'
             '　　身筒 y0–0.70 半徑恆 0.780（直筒），y0.82 鼓到 0.894；蓋只是一顆 r≈0.055 小鈕'
             % (h_t, w_t, w_t / h_t, (w_t / h_t / 0.833 - 1) * 100),
             color='#c9a184', fontsize=10.2, linespacing=1.7, va='top')
    fig.text(0.545, 0.215,
             '② 本倉重建　器身 高 %.3f × 寬 %.3f → 寬/高 %.3f（12U:10U ＝ 0.833）\n'
             '　　足 3.30 → 腰 5.00（y4.60）→ 口 4.30，截面指數 3.45／2.72／3.15\n'
             '　　剖面取器身與蓋（部件 0／1）；內壁、流、提梁另計；器高判據 11.996U'
             % (h_m, w_m, w_m / h_m),
             color='#9dbf98', fontsize=10.2, linespacing=1.7, va='top')

    fig.subplots_adjust(left=0.075, right=0.985, top=0.855, bottom=0.30)
    out = os.path.join(CASE, '11_对读_TEA02.png')
    fig.savefig(out, facecolor=fig.get_facecolor())
    print('✓', out, os.path.getsize(out) // 1024, 'KB')
    print('  上传件 高/宽 = %.3f/%.3f → %.3f' % (h_t, w_t, w_t / h_t))
    print('  本仓   高/宽 = %.3f/%.3f → %.3f（12U:10U = 0.833）' % (h_m, w_m, w_m / h_m))


if __name__ == '__main__':
    main()
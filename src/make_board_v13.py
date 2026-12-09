# -*- coding: utf-8 -*-
r"""
重生成 V13 突破对照板（六项升级 / 三个真 bug / 一条诚实边界）。

    python3 src/make_board_v13.py
    python3 src/make_board_v13.py --out build/board_test.png

只读仓库内已有的图与实测 JSON，不依赖原始工作目录。
"""
import os, json, argparse
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIG = os.path.join(REPO, 'figures')
FP = '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'


def ft(s):
    try: return ImageFont.truetype(FP, s)
    except Exception: return ImageFont.load_default()


def fit(p, box):
    im = Image.open(p).convert('RGB')
    return ImageOps.contain(im, box, Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(FIG, 'V13_突破升级_对照板.png'))
    a = ap.parse_args()
    BG, INK, BLUE, RED = '#EDE7D6', '#2B2620', '#2A5490', '#B33B2E'
    f30, f18, f14, f13 = ft(30), ft(18), ft(14), ft(13)
    c = Image.new('RGB', (1560, 1300), BG); d = ImageDraw.Draw(c)
    d.text((24, 6), 'V13 突破升级 · 多棱角 / 复杂曲线 / 判型 / 展开 全链路落地', font=f30, fill=INK)
    d.text((24, 48), '同一套适配器，只换参考图：48 采样 → 多峰判型 → 正 n 棱网格 → 按面平面展开 → 四档 + N 圆/棱对照',
           font=f14, fill=RED)
    d.line((24, 76, 1536, 76), fill=BLUE, width=2)

    P = lambda *x: os.path.join(REPO, *x)
    cols = [
        (P('assets', 'references', 'P1_八方梅瓶.jpg'), '① 参考图', '元青花海水白龙纹八方梅瓶'),
        (P('figures', 'acceptance', '验收_档0.jpg'), '② V13 · 圆瓶档', '仍是 lathe 圆截面，8 个棱面全失'),
        (P('figures', 'acceptance', '验收_档3.jpg'), '③ V13 · 正八棱', '面恒定法线 / UV 按面分区 / 肩与足见折角'),
        (P('figures', 'acceptance', '验收_档3_圆.jpg'), '④ 按 N 切回圆', '同一页面内直接对照，网格贴图一次全换'),
    ]
    CW, CH = 370, 560
    for k, (p, lab, sub) in enumerate(cols):
        x, y = 24 + k * 385, 88
        im = fit(p, (CW, CH))
        c.paste(im, (x + (CW - im.width) // 2, y + (CH - im.height) // 2))
        d.rectangle((x, y, x + CW - 1, y + CH - 1), outline='#9A8F79', width=1)
        d.text((x + 2, y + CH + 6), lab, font=f18, fill=BLUE if k >= 2 else (RED if k == 0 else INK))
        d.text((x + 2, y + CH + 30), sub, font=f13, fill=INK)
    d.line((24, 690, 1536, 690), fill='#BBB09A', width=1)

    small = [
        (P('examples', 'workspace', '八方', '三视设计线稿.jpg'), '俯视线描 → 正八边形', '不再是同心圆'),
        (P('figures', 'acceptance', '目检_六方_棱.jpg'), '六方瓶 · 正六棱', '同一脚本 --n 6 重跑'),
        (P('figures', 'diagnostics', 'V13_葫芦.jpg'), '葫芦瓶 · 判型修复', '多峰检测 → 多鼓器，不再误判玉壶春'),
        (P('figures', '棱角原型_横截面对比.png'), '横截面误差量化', '八棱 7.61% / 六棱 13.40%'),
    ]
    for k, (p, lab, sub) in enumerate(small):
        x, y = 24 + k * 385, 698
        im = fit(p, (370, 245))
        c.paste(im, (x + (370 - im.width) // 2, y + (245 - im.height) // 2))
        d.rectangle((x, y, x + 369, y + 244), outline='#9A8F79', width=1)
        d.text((x + 2, y + 250), lab, font=f14, fill=BLUE)
        d.text((x + 2, y + 270), sub, font=f13, fill=INK)
    d.line((24, 990, 1536, 990), fill='#BBB09A', width=1)
    d.text((24, 998), '六项升级 · 三个真 bug · 一条诚实边界', font=f18, fill=INK)

    rows = [
        ('① 采样 26→48', '轮廓更细，葫芦双鼓、六方肩折都保住；网格 7200→13536 顶点'),
        ('② 多峰判型', 'r(f) 双峰 + 谷深判据 → 葫芦/蒜头判「多鼓器」；八方仍判「梅瓶」'),
        ('③ 棱角网格', 'r(θ)=R·cos(π/n)/cos(θ−k·2π/n)；每面恒定法线；UV 各占 1/n；SEG=48 对 6/8 整除'),
        ('④ 按面平面展开', 's∈[−tan(π/n),+tan(π/n)]，x=cx+R·sin(tc)+R·cos(π/n)·s；不再按圆柱 sin 压缩'),
        ('⑤ 俯视线描', '由实测轮廓直出正 n 边形；圆瓶档另出同心圆版，两档各用各的'),
        ('⑥ 四档 + N', '①观感·圆 ②准形·圆 ③折中·圆 ④棱角；按 N 切圆/棱，网格/贴图/面板/自检同步换'),
        ('真 bug 1', 'cv2.resize((1,512)) 宽高写反，列剖面被压成常数 → 棱线检测全失效；改 (512,1) 后恢复'),
        ('真 bug 2', 'BF 缓冲只注册 v10/v11，切第四档报 undefined.p；补 BF.v13f=mkBF(GRIDS.v13f)'),
        ('真 bug 3', '按面展开漏面中心横向偏移，四个可见面都采样同一段 → 纹样整圈重复；补 R·sin(tc)'),
        ('诚实边界', '自动判 n 仍不可靠（八方→6、六方→8、葫芦→4）；实际 n 由 --n / 著录指定'),
    ]
    y = 1024
    for aa, bb in rows:
        col = RED if aa.startswith('真 bug') or aa.startswith('诚实') else BLUE
        d.text((24, y), aa, font=f13, fill=col)
        d.text((168, y), bb, font=f13, fill=INK)
        y += 25
    d.text((24, 1280),
           '终验：两页 × 四档 × 桌面/移动端 自检各 10/10 · glError 0 · 零报错 · 零外链 · 五态字层 [0,0,0,0,0]',
           font=f13, fill=RED)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    c.save(a.out)
    print('对照板 →', a.out, round(os.path.getsize(a.out) / 1024, 1), 'KB')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

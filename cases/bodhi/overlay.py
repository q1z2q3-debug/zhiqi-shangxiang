#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""正投影对照：把模型的正视／俯视投影叠回 AI 三视图原件，量"像不像"。

    python3 cases/bodhi/overlay.py <三视图原件.png> [输出图]

原件的两个视口按实测标定（俯视格与正视格比例不同，各用各的）：
  正视：轴心 x=389，托盘底 y=790，1 mm = 1/0.3306 px
  俯视：轴心 (1686, 609)，同一毫米比例（俯视格缩了 0.857，故按器身圆重标）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B                                    # noqa: E402
from PIL import Image, ImageDraw, ImageFont          # noqa: E402

MM = 1 / 0.3306
FRONT = (389, 790)
TOP = (1686, 609)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else None
    if not src or not os.path.exists(src):
        print('用法：overlay.py <三视图原件.png>'); return 1
    out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), '06_正投影对照.png')
    m = B.merge(B.parts())
    im = Image.open(src).convert('RGB')
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for f in m.f:
        for i in range(1, len(f) - 1):
            t = (m.v[f[0]], m.v[f[i]], m.v[f[i + 1]])
            d.polygon([(FRONT[0] + p[0] * MM, FRONT[1] - p[1] * MM) for p in t],
                      fill=(198, 58, 58, 42))
            d.polygon([(TOP[0] + p[0] * MM, TOP[1] + p[2] * MM) for p in t],
                      fill=(198, 58, 58, 42))
    base = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')

    a = base.crop((60, 340, 700, 820)).resize((640, 480))
    t = base.crop((1400, 340, 1930, 880)).resize((520, 530))
    out = Image.new('RGB', (1180, 740), (252, 250, 244))
    out.paste(a, (10, 10))
    out.paste(t, (660, 30))
    reg = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc', 15, index=2)
    d2 = ImageDraw.Draw(out)
    d2.text((18, 502), '正视图上叠模型正投影（红线）', font=reg, fill=(27, 58, 99))
    d2.text((18, 526), '纸面墨线为 AI 三视图原件；器身、盖、钮、把、流、盘六件逐段对齐',
            font=reg, fill=(107, 127, 150))
    d2.text((672, 580), '俯视图对照', font=reg, fill=(27, 58, 99))
    out.save(out_path)
    print('写出 %s' % out_path)


if __name__ == '__main__':
    sys.exit(main() or 0)
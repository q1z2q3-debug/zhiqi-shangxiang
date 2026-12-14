#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读壶嘴：从参考三视里把「般若自在燒壺」的流量成可施工的尺寸。

输出 源/读数_壶嘴.png  —— 三格：正视放大标注 / 俯视放大标注 / 纵剖示意
单位 U = 体宽/10 = 47.6 px（正视）    俯视另标其自身比例
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REF = "/home/user/.doubao/agent_mode/workspace/.sessions/38459344203890434/attachments/attachment_1797121533_0"
FB = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
FR = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
U = 47.6


def f(sz, bold=True):
    return ImageFont.truetype(FB if bold else FR, sz)


RED = (196, 56, 44)
BLU = (28, 72, 128)
GRY = (110, 112, 108)


def arrow(d, p, q, col, w=2, head=10):
    d.line([p, q], fill=col, width=w)
    vx, vy = q[0] - p[0], q[1] - p[1]
    L = max((vx * vx + vy * vy) ** .5, 1e-6)
    vx, vy = vx / L, vy / L
    for s in (1, -1):
        d.line([q, (q[0] - head * (vx * .97 - s * vy * .34), q[1] - head * (vy * .97 + s * vx * .34))],
               fill=col, width=w)


def dline(d, p, q, col, w=2, dash=9, gap=6):
    vx, vy = q[0] - p[0], q[1] - p[1]
    L = max((vx * vx + vy * vy) ** .5, 1e-6)
    n = int(L // (dash + gap)) + 1
    for i in range(n):
        a = i * (dash + gap) / L
        b = min((i * (dash + gap) + dash) / L, 1)
        d.line([(p[0] + vx * a, p[1] + vy * a), (p[0] + vx * b, p[1] + vy * b)], fill=col, width=w)


def tag(d, pos, txt, fnt, col=BLU, pad=6, bg=(255, 255, 255)):
    bb = d.textbbox((0, 0), txt, font=fnt)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    x, y = pos
    d.rectangle([x - pad, y - 3, x + w + pad, y + h + 5], fill=bg)
    d.text((x, y), txt, font=fnt, fill=col)


def note(d, anchor, text, fnt, at, col=BLU):
    bb = d.textbbox((0, 0), text, font=fnt)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    x, y = at
    d.rectangle([x - 5, y - 3, x + w + 5, y + h + 5], fill=(255, 255, 255))
    d.text((x, y), text, font=fnt, fill=col)
    d.line([anchor, (x - 6, y + h * .55)], fill=col, width=2)
    d.ellipse([anchor[0] - 3, anchor[1] - 3, anchor[0] + 3, anchor[1] + 3], fill=col)


def main():
    src = Image.open(REF).convert("RGB")
    W, H = 2060, 1420
    cv = Image.new("RGB", (W, H), (250, 250, 247))
    d = ImageDraw.Draw(cv)
    f34, f26, f22, f20 = f(34), f(26), f(22), f(20)

    # ---------- A 正视 ×5 ----------
    A0, SA, AX, AY = (556, 336), 5, 30, 96
    pa = src.crop((A0[0], A0[1], A0[0] + 200, A0[1] + 200)).resize((1000, 1000), Image.LANCZOS)
    cv.paste(pa, (AX, AY))
    def A(x, y):
        return (AX + (x - A0[0]) * SA, AY + (y - A0[1]) * SA)
    d.text((AX, 40), "A 正视 ×5 —— 流：根裙 / 锥身 / 斜切口", font=f34, fill=(30, 30, 30))

    dline(d, A(556, 390), A(720, 390), GRY, 2)
    note(d, A(640, 390), "肩线 y6.18（流上缘相切）", f20, (A(632, 390)[0] + 8, A(632, 390)[1] - 52), GRY)

    dline(d, A(620, 452), A(686, 388), RED, 2, 14, 8)
    arrow(d, A(640, 434), A(682, 392), RED, 3)
    note(d, A(660, 420), "轴 44.0°  露长 1.70U", f22, (A(566, 470)[0] + 16, A(566, 470)[1]), RED)

    # 根（垂直量，含裙）
    arrow(d, A(614, 396), A(614, 508), RED, 2)
    d.line([A(610, 396), A(618, 396)], fill=RED, width=2)
    d.line([A(610, 508), A(618, 508)], fill=RED, width=2)
    note(d, A(614, 452), "根 φ2.35（竖直量，含裙）", f22, (A(556, 452)[0] + 10, A(556, 452)[1] + 40), RED)

    # 口
    arrow(d, A(708, 367), A(708, 412), BLU, 2)
    d.line([A(704, 367), A(712, 367)], fill=BLU, width=2)
    d.line([A(704, 412), A(712, 412)], fill=BLU, width=2)
    note(d, A(708, 390), "口 φ0.95", f22, (A(708, 390)[0] + 16, A(708, 390)[1] - 70), BLU)
    # 孔
    arrow(d, A(694, 378), A(694, 404), BLU, 2)
    note(d, A(694, 391), "孔 φ0.58", f22, (A(694, 391)[0] + 16, A(694, 391)[1] + 34), BLU)

    note(d, A(628, 506), "根下缘以 R0.4 裙面抹进腹壁，切线长约 1.6", f20, (A(560, 528)[0] + 4, A(560, 528)[1] + 20), GRY)

    # ---------- B 俯视 ×4 ----------
    B0, SB, BX, BY = (992, 1082), 4.0, 1100, 130
    pb = src.crop((B0[0], B0[1], B0[0] + 110, B0[1] + 110)).resize((440, 440), Image.LANCZOS)
    cv.paste(pb, (BX, BY))
    def B(x, y):
        return (BX + (x - B0[0]) * SB, BY + (y - B0[1]) * SB)
    d.text((BX, 74), "B 俯视 ×4 —— 平面投影与口孔", font=f34, fill=(30, 30, 30))
    d.ellipse([B(1028, 1110), B(1062, 1144)], outline=RED, width=2)
    note(d, B(1046, 1146), "口孔 φ0.58", f20, (B(1046, 1146)[0] - 30, B(1046, 1146)[1] + 14), RED)
    arrow(d, B(1000, 1078), B(1064, 1078), BLU, 2)
    note(d, B(1030, 1078), "出挑 1.30", f20, (B(1030, 1078)[0] - 40, B(1030, 1078)[1] + 40), BLU)
    arrow(d, B(1014, 1102), B(1014, 1160), BLU, 2)
    note(d, B(1014, 1130), "根宽 1.14", f20, (B(1014, 1130)[0] - 130, B(1014, 1130)[1] - 10), BLU)
    d.text((BX, BY + 470), "平面宽 1.14 < 立面 1.57 → 截面略扁（竖:横 ≈ 1:0.78）", font=f22, fill=GRY)

    # ---------- 六条 ----------
    TX = 1600
    d.text((TX, 74), "可施工的六条", font=f26, fill=(30, 30, 30))
    rows = [
        "轴 44.0°（拟合 x631→690 的截面中线），露长 1.70U",
        "垂直于轴的口径：根 1.57 → 口 0.95，线性收，半锥角 11.6°",
        "口面垂直于轴平切；卷唇 R0.07，唇厚 0.185",
        "内孔 φ0.58 贯通至内壁，与内腔相接处不再收口",
        "截面竖:横 ≈ 1:0.78（俯视 1.14 对 立面 1.57）",
        "根位：轴心 y4.87、壁面 x5.00；下缘 R0.4 裙面抹入腹壁，上缘与肩线相切",
    ]
    yy = 130
    for i, t in enumerate(rows):
        d.ellipse([TX, yy + 3, TX + 24, yy + 27], outline=RED, width=2)
        d.text((TX + 6, yy + 4), str(i + 1), font=f20, fill=RED)
        line, yy2 = "", yy
        for ch in t:
            if d.textlength(line + ch, font=f20) > 400:
                d.text((TX + 34, yy2), line, font=f20, fill=(40, 40, 40))
                line, yy2 = ch, yy2 + 27
            else:
                line += ch
        d.text((TX + 34, yy2), line, font=f20, fill=(40, 40, 40))
        yy = yy2 + 46

    # ---------- C 纵剖 ----------
    CX, CY, S = 1150, 1150, 110
    import math
    def C(x, y):
        return (CX + x * S, CY - y * S)
    d.text((1080, 650), "C 纵剖示意 —— 壁 / 孔 / 口 / 裙", font=f34, fill=(30, 30, 30))

    ang = math.radians(44)
    ca, sa = math.cos(ang), math.sin(ang)
    L, R0, R1 = 1.70, 0.79, 0.475
    nx, ny = -sa, ca
    def P(t, r, sgn=1):
        return (L * ca * t + sgn * nx * r, L * sa * t + sgn * ny * r)

    # 椎体两条侧影（负 x 稍后由壁覆盖）
    up = [C(*P(i / 24, R0 + (R1 - R0) * (i / 24), +1)) for i in range(25)]
    dn = [C(*P(i / 24, R0 + (R1 - R0) * (i / 24), -1)) for i in range(25)]
    d.line(up, fill=(34, 34, 34), width=3)
    d.line(dn, fill=(34, 34, 34), width=3)
    d.line([up[-1], dn[-1]], fill=(34, 34, 34), width=3)          # 口面（垂直于轴）
    # 裙：下缘抹回壁面
    p0 = dn[6]
    p1_ = C(*P(0.30, R0 + (R1 - R0) * 0.30, -1))
    d.line([p0, ((p0[0] + C(0, -1.52)[0]) / 2 + 12, (p0[1] + C(0, -1.52)[1]) / 2 - 6), C(0, -1.52)],
           fill=(34, 34, 34), width=3, joint="curve")
    # 内孔（虚线）
    iu = [C(*P(i / 24, 0.29, +1)) for i in range(25)]
    idn = [C(*P(i / 24, 0.29, -1)) for i in range(25)]
    d.line(iu, fill=BLU, width=2)
    d.line(idn, fill=BLU, width=2)
    d.line([iu[-1], idn[-1]], fill=BLU, width=2)
    # 轴（点划）
    d.line([C(-0.42, -0.39), C(L * ca + 0.22, L * sa + 0.21)], fill=RED, width=2)
    # 壁：盖在上面，切掉 x<0 的一切
    b0, b1 = C(-0.44, -1.9), C(0, 1.45)
    d.rectangle([min(b0[0], b1[0]), min(b0[1], b1[1]), max(b0[0], b1[0]), max(b0[1], b1[1])],
                fill=(232, 228, 218), outline=(150, 146, 136))
    dline(d, C(-0.44, 1.31), C(1.42, 1.31), GRY, 2, 12, 7)
    note(d, C(1.10, 1.31), "肩线 y6.18", f20, (C(1.10, 1.31)[0] + 8, C(1.10, 1.31)[1] - 36), GRY)

    # 标注
    arrow(d, C(0.06, 0.93), C(0.06, -1.52), RED, 2)
    note(d, C(0.06, -0.30), "壁上落脚 2.35", f20, (C(0.06, -0.30)[0] + 96, C(0.06, -0.30)[1] + 6), RED)
    arrow(d, C(0.58, 0.60), C(0.58, -0.55), RED, 2)
    note(d, C(0.58, 0.02), "根 φ1.57（垂直于轴）", f20, (C(0.58, 0.02)[0] + 40, C(0.58, 0.02)[1] - 70), RED)
    note(d, C(*P(1.0, 0.475, +1)), "口 φ0.95", f20, (C(*P(1.0, 0.475, +1))[0] + 18, C(*P(1.0, 0.475, +1))[1] - 34), BLU)
    note(d, C(*P(1.0, 0.29, -1)), "孔 φ0.58", f20, (C(*P(1.0, 0.29, -1))[0] + 46, C(*P(1.0, 0.29, -1))[1] + 44), BLU)
    note(d, C(0, -1.52), "裙缘 R0.4", f20, (C(0, -1.52)[0] + 12, C(0, -1.52)[1] + 34), GRY)
    note(d, C(L * ca * 0.62, L * sa * 0.62), "轴 44°", f20, (C(L * ca * 0.62, L * sa * 0.62)[0] - 96, C(L * ca * 0.62, L * sa * 0.62)[1] - 34), RED)

    cv.save(os.path.join(HERE, "读数_壶嘴.png"))
    print("saved", cv.size)


if __name__ == "__main__":
    main()
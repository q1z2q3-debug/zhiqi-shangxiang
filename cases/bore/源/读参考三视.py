#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读参考三视：把用户给的三视图量成「形制规格」，并把我 v4 的轮廓叠上去对照。

输出
  源/读数_参考三视.png   正视/俯视逐项标注（单位 U，体宽=10.00）
  源/对照_v4vs参考.png   v4 轮廓（蓝）与参考轮廓（红）同体宽归一叠合
用法  python3 源/读参考三视.py
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
ATT = "/home/user/.doubao/agent_mode/workspace/.sessions/38459344203890434/attachments"
REF = os.path.join(ATT, "attachment_1797121533_0")   # 实体三视图 1440x1472

F_B = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
F_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def font(sz, bold=True):
    return ImageFont.truetype(F_B if bold else F_R, sz)


# ---------- 读数（原图像素） ----------
FR = dict(
    x0=144, x1=620,                 # 体左右缘
    y_top=325,                      # 顶面平台
    y_shoulder=390,                 # 肩线（屋面起坡处，最宽）
    y_bot=684,                      # 底
    plateau=(255, 505),             # 顶面平台横跨
    lid=(300, 505),                 # 盖板横跨
    ball=(395, 250, 37),            # 球钮 cx,cy,r
    yaw=35,                         # 提梁顶点
    bail=(136, 638),                # 提梁两端（钩环外缘）
    bail_r=12,                      # 梁杆半径
    rope=(230, 540, 15),            # 缠绳段 起,止,半径
    lug_l=(136, 215), lug_r=(557, 638),
    y_lug=(300, 405),
    sp_root=(620, 452), sp_tip=(700, 386), sp_r0=56,
    seal=(250, 300, 430, 580),      # 印 椭圆外框
)
W_PX = FR["x1"] - FR["x0"]
U = W_PX / 10.0     # 1U = 47.6 px


def u(px):
    return px / U


# ---------- 俯视图 ----------
def top_mask():
    a = np.asarray(Image.open(REF).convert("RGB")).astype(int)
    lum = a.mean(2)
    reg = np.zeros_like(lum, bool)
    reg[830:1440, 300:1300] = True
    m = reg & (lum < 232) & (lum > 40)
    m = ndimage.binary_opening(m, np.ones((4, 4)))
    lab, n = ndimage.label(m)
    sz = ndimage.sum(m, lab, range(1, n + 1))
    m = ndimage.binary_fill_holes(lab == (np.argmax(sz) + 1))
    ys, xs = np.nonzero(m)
    return m, (xs.min(), xs.max(), ys.min(), ys.max())


def front_mask():
    a = np.asarray(Image.open(REF).convert("RGB")).astype(int)
    lum = a.mean(2)
    reg = np.zeros_like(lum, bool)
    reg[8:688, 120:790] = True
    m = reg & (lum < 232) & (lum > 40)
    m = ndimage.binary_opening(m, np.ones((4, 4)))
    lab, n = ndimage.label(m)
    sz = ndimage.sum(m, lab, range(1, n + 1))
    return ndimage.binary_fill_holes(lab == (np.argmax(sz) + 1))


# ---------- 绘图小件 ----------
def arrow(d, p, q, col, w=2, head=9):
    d.line([p, q], fill=col, width=w)
    vx, vy = q[0] - p[0], q[1] - p[1]
    L = max((vx * vx + vy * vy) ** 0.5, 1e-6)
    vx, vy = vx / L, vy / L
    for s in (+1, -1):
        d.line([q, (q[0] - head * (vx * 0.97 - s * vy * 0.35),
                   q[1] - head * (vy * 0.97 + s * vx * 0.35))], fill=col, width=w)


def dim_h(d, x1, x2, y, label, f, col=(198, 60, 48), tx=None, ty=None, size=26):
    arrow(d, (x1, y), (x2, y), col)
    d.line([(x1, y - 10), (x1, y + 10)], fill=col, width=2)
    d.line([(x2, y - 10), (x2, y + 10)], fill=col, width=2)
    bb = d.textbbox((0, 0), label, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    cx = (x1 + x2) / 2 if tx is None else tx
    cy = y - th - 12 if ty is None else ty
    d.rectangle([cx - tw / 2 - 6, cy - 4, cx + tw / 2 + 6, cy + th + 6], fill=(255, 255, 255))
    d.text((cx - tw / 2, cy), label, font=f, fill=col)


def dim_v(d, y1, y2, x, label, f, col=(198, 60, 48), tx=None, ty=None):
    arrow(d, (x, y1), (x, y2), col)
    d.line([(x - 10, y1), (x + 10, y1)], fill=col, width=2)
    d.line([(x - 10, y2), (x + 10, y2)], fill=col, width=2)
    bb = d.textbbox((0, 0), label, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    cx = x + 14 if tx is None else tx
    cy = (y1 + y2) / 2 - th / 2 if ty is None else ty
    d.rectangle([cx - 5, cy - 4, cx + tw + 5, cy + th + 6], fill=(255, 255, 255))
    d.text((cx, cy), label, font=f, fill=col)


def callout(d, anchor, text, f, col=(30, 60, 110), at=None, size=None):
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx, ty = at if at else (anchor[0] + 40, anchor[1] - 30)
    d.line([anchor, (tx - 8, ty + th * 0.55)], fill=col, width=2)
    d.ellipse([anchor[0] - 4, anchor[1] - 4, anchor[0] + 4, anchor[1] + 4], fill=col)
    d.rectangle([tx - 6, ty - 4, tx + tw + 6, ty + th + 6], fill=(255, 255, 255))
    d.text((tx, ty), text, font=f, fill=col)


# ---------- 图一：读数 ----------
def fig_read():
    S = 1.55
    OX, OY = 250, 60
    src = Image.open(REF).convert("RGB")
    fr = src.crop((90, 0, 770, 720)).resize((int(680 * S), int(720 * S)), Image.LANCZOS)
    tb = src.crop((470, 880, 1245, 1420)).resize((int(775 * 1.16), int(540 * 1.16)), Image.LANCZOS)

    Wc = int(680 * S + 775 * 1.16 + 250 + 70)
    Hc = max(fr.height + OY + 90, tb.height + 220)
    cv = Image.new("RGB", (Wc, Hc), (250, 250, 248))
    cv.paste(fr, (OX, OY))
    cv.paste(tb, (OX + fr.width + 40, 150))
    d = ImageDraw.Draw(cv)

    f28, f24, f20 = font(28), font(24), font(20)
    f26, f22 = font(26), font(22, False)

    def T(p, k=1.0):
        return ((p[0] - 90) * S + OX, p[1] * S + OY)

    # 体宽 / 体高 / 总高
    y_bot = T((0, FR["y_bot"]))[1]
    dim_h(d, T((FR["x0"], 0))[0], T((FR["x1"], 0))[0], y_bot + 56, "体宽 10.00U", f26,
          tx=T((382, 0))[0], ty=y_bot + 32)
    dim_v(d, T((0, FR["y_bot"]))[1], T((0, FR["y_top"]))[1], T((96, 0))[0],
          "体高 7.54U", f24, tx=OX - 236, ty=T((0, 470))[1])
    dim_v(d, T((0, FR["y_bot"]))[1], T((0, FR["yaw"]))[1], T((742, 0))[0],
          "含梁总高\n13.64U", f24, tx=T((742, 0))[0] + 12, ty=T((0, 250))[1])

    # 屋面
    callout(d, T((190, 360)), "① 屋面 30°：肩线→平台，每侧内收 2.37U", f24, at=T((150, 300)))
    callout(d, T((400, 325)), "② 顶面平台 宽 5.25U（体宽 0.53）", f24, at=T((430, 290)))
    callout(d, T((418, 232)), "③ 球钮 φ1.55U，心高 9.12U", f24, at=T((470, 175)))
    callout(d, T((178, 370)), "④ 挂钩环 中心 ±4.4U，下垂至 8.0U", f24, at=T((20, 430)))
    callout(d, T((385, 60)), "⑤ 提梁顶点 13.64U（高出顶面 6.10U）", f24, at=T((420, 30)))
    callout(d, T((300, 88)), "⑥ 缠绳仅上段 6.5U，两端留光杆", f24, at=T((120, 120)))
    callout(d, T((672, 408)), "⑦ 短锥流：根 φ2.35U、仰角 39.5°、露长 2.2U", f24, at=T((430, 545)))
    callout(d, T((275, 500)), "⑧ 印「般若自在燒壺」", f24, at=T((105, 585)))

    # 俯视
    tx0 = OX + fr.width + 40
    d.text((tx0, 60), "俯视读数：平面 10.00 × 9.40（深/宽 0.94），切角方 n≈3.0", font=f28, fill=(30, 30, 30))
    d.text((tx0, 100), "四角大切角（平边仅占 0.52 宽）· 圆盖 · 左右挂钩环 · 右侧楔形流", font=f22, fill=(90, 90, 90))
    d.line([(tx0 + 30, 700), (tx0 + 250, 640)], fill=(198, 60, 48), width=2)
    d.text((tx0 + 258, 615), "切角 ≈0.22W", font=f22, fill=(198, 60, 48))
    return cv


# ---------- 图二：v4 vs 参考 ----------
def fig_overlay():
    R = front_mask()
    a = np.asarray(Image.open(os.path.join(CASE, "03_正视.png")).convert("RGB")).astype(int)
    m = a.mean(2) > 90
    m[:130, :] = False
    m[-95:, :] = False
    m = ndimage.binary_closing(m, np.ones((5, 5)))
    lab, n = ndimage.label(m)
    sz = ndimage.sum(m, lab, range(1, n + 1))
    M = lab == (np.argmax(sz) + 1)

    rl, rr = 144, 620
    ys, _ = np.nonzero(M)
    y0, y1 = ys.min(), ys.max()
    mrow = int(y1 - 0.12 * (y1 - y0))
    xs = np.nonzero(M[mrow])[0]
    ml, mr = xs.min(), xs.max()
    s = (rr - rl) / (mr - ml)

    S = 1.00
    OX, OY = 60, 150
    Wc, Hc = 1040, 950
    BY = 760
    cv = Image.new("RGB", (Wc, Hc), (16, 19, 24))
    d = ImageDraw.Draw(cv)

    # 参考：只描外缘
    edgeR = R ^ ndimage.binary_erosion(R, np.ones((5, 5)))
    ysr, xsr = np.nonzero(edgeR)
    for y, x in zip(ysr, xsr):
        X = int((x - 382) * S + Wc / 2)
        Y = int((y - FR["y_bot"]) * S + BY)
        if 0 <= X < Wc and 0 <= Y < Hc:
            d.ellipse([X - 2, Y - 2, X + 2, Y + 2], fill=(214, 92, 72))

    # v4：只描外缘
    edgeM = M ^ ndimage.binary_erosion(M, np.ones((5, 5)))
    ysm, xsm = np.nonzero(edgeM)
    cx = (ml + mr) / 2
    for y, x in zip(ysm, xsm):
        X = int(((x - cx) * s) * S + Wc / 2)
        Y = int((y - y1) * s * S + BY)
        if 0 <= X < Wc and 0 <= Y < Hc:
            d.point((X, Y), fill=(96, 208, 255))

    # 参考形态在 v4 坐标里的 IoU
    H2, W2 = M.shape
    yy, xx = np.mgrid[0:700, 0:800]
    X = ((xx - 382) / s + cx)
    Y = ((yy - FR["y_bot"]) / s + y1)
    Xi = np.round(X).astype(int)
    Yi = np.round(Y).astype(int)
    ok = (Xi >= 0) & (Xi < W2) & (Yi >= 0) & (Yi < H2)
    Mb = np.zeros((700, 800), bool)
    Mb[ok] = M[Yi[ok], Xi[ok]]
    Rb = R[0:700, 0:800]
    iou = (Mb & Rb).sum() / max((Mb | Rb).sum(), 1)

    f34, f24, f21 = font(32), font(23), font(21)
    d.text((OX, 34), "v4（青）与参考件（朱）同体宽、同底高叠合", font=f34, fill=(238, 238, 238))
    d.text((OX, 88), "两线离得越远越说明形制越错；交叠率 IoU = %.2f" % iou, font=f24, fill=(150, 158, 168))
    d.text((OX, BY + 20), "错处逐条：", font=f24, fill=(255, 176, 120))
    txt = ["① 顶做成覆满全口的大平盖——参考件是「屋面斜肩 + 中央圆盖」，屋面根本不是盖",
           "② 提梁贴着口沿——参考件梁顶到顶面还有 6.10U（0.61 个器宽）",
           "③ 流是细长 S 弯——参考件是肩部短粗锥流，仰角 39.5°、露长仅 2.2U",
           "④ 缺挂钩环、肩部铆钉、正面椭圆印；⑤ 平面切角不够（v4 近圆，参考是切角方 n≈3）"]
    for i, t in enumerate(txt):
        d.text((OX, BY + 52 + i * 21), t, font=f21, fill=(206, 212, 220))
    return cv


if __name__ == "__main__":
    a = fig_read()
    a.save(os.path.join(HERE, "读数_参考三视.png"))
    b = fig_overlay()
    b.save(os.path.join(HERE, "对照_v4vs参考.png"))
    print("W/U =", W_PX, " 1U =", round(U, 3), "px")
    print("体高 U", round(u(FR["y_bot"] - FR["y_top"]), 2),
          "肩高", round(u(FR["y_bot"] - FR["y_shoulder"]), 2),
          "总高", round(u(FR["y_bot"] - FR["yaw"]), 2))
    print("平台宽", round(u(FR["plateau"][1] - FR["plateau"][0]), 2),
          "球钮φ", round(u(FR["ball"][2] * 2), 2))
    print("ok")
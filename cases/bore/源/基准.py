#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基准：把参考三视变成机器可比的「基准包」。

产出（均落 cases/bore/源/）
  ref_基准.json      —— landmark、比例、梁弧拟合、容差
  ref_剪影_正.png     —— 正视剪影（二值，原分辨率，附 bbox/scale）
  ref_剪影_俯.png     —— 俯视剪影
  ref_剪影_侧.png     —— 侧视剪影
用法  python3 源/基准.py
"""
import os
import json
import math
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
REF = "/home/user/.doubao/agent_mode/workspace/.sessions/38459344203890434/attachments/attachment_1797121533_0"

# 正视主尺（像素）
PX = dict(x0=144, x1=620, y_bot=684, y_shoulder=390, y_plateau=325,
          plateau=(255, 505), lid=(300, 505), ball=(395, 250, 37),
          y_apex=35, y_rope_top=35, rope=(230, 540), bail=(136, 638),
          lug_l=173, lug_r=591, lug_w=36, lug_top=321,
          seal=(252, 302, 432, 578), sp_tip=(700, 386), sp_root=(620, 452))
W_PX = PX["x1"] - PX["x0"]
U = W_PX / 10.0


def u(v):
    return round(v / U, 3)


def mask_front(lum):
    reg = np.zeros_like(lum, bool)
    reg[8:688, 120:790] = True
    m = reg & (lum < 232) & (lum > 40)
    m = ndimage.binary_opening(m, np.ones((4, 4)))
    lab, n = ndimage.label(m)
    sz = ndimage.sum(m, lab, range(1, n + 1))
    return ndimage.binary_fill_holes(lab == (np.argmax(sz) + 1))


def mask_top(lum):
    reg = np.zeros_like(lum, bool)
    reg[890:1400, 460:1120] = True
    m = reg & (lum < 205) & (lum > 40)
    m = ndimage.binary_opening(m, np.ones((4, 4)))
    lab, n = ndimage.label(m)
    sz = ndimage.sum(m, lab, range(1, n + 1))
    return ndimage.binary_fill_holes(lab == (np.argmax(sz) + 1))


def mask_side(lum):
    reg = np.zeros_like(lum, bool)
    reg[8:700, 980:1400] = True
    m = reg & (lum < 232) & (lum > 40)
    m = ndimage.binary_opening(m, np.ones((4, 4)))
    lab, n = ndimage.label(m)
    sz = ndimage.sum(m, lab, range(1, n + 1))
    return ndimage.binary_fill_holes(lab == (np.argmax(sz) + 1))


def fit_bail(lum):
    """在 y20..320 区间取最上一段的中心，拟合梁中线圆。"""
    pts = []
    for x in range(240, 528, 8):
        col = lum[20:325, x]
        idx = np.nonzero(col < 235)[0]
        if len(idx) < 5:
            continue
        yc = (idx.min() + idx[idx <= idx.min() + 6].max()) / 2
        pts.append((x, yc + 20))
    pts = np.array(pts, float)
    # 圆拟合（代数法）
    A = np.c_[2 * pts[:, 0], 2 * pts[:, 1], np.ones(len(pts))]
    b = (pts ** 2).sum(1)
    cx, cy, c = np.linalg.lstsq(A, b, rcond=None)[0]
    R = math.sqrt(c + cx * cx + cy * cy)
    res = np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - R)
    return dict(cx=float(cx), cy=float(cy), R=float(R), rms=float(res.std()), n=len(pts))


def main():
    a = np.asarray(Image.open(REF).convert("RGB")).astype(int)
    lum = a.mean(2)
    mf, mt, ms = mask_front(lum), mask_top(lum), mask_side(lum)
    for nm, m in (("正", mf), ("俯", mt), ("侧", ms)):
        Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(HERE, "ref_剪影_%s.png" % nm))

    bf = fit_bail(lum)
    ys, xs = np.nonzero(mf)
    top_ys, top_xs = np.nonzero(mt)
    side_ys, side_xs = np.nonzero(ms)

    # landmark（全部换成 U，y 自底起算）
    L = {}
    L["体宽"] = 10.0
    L["体高_肩线"] = u(PX["y_bot"] - PX["y_shoulder"])
    L["体高_平台"] = u(PX["y_bot"] - PX["y_plateau"])
    L["总高_含梁"] = u(PX["y_bot"] - PX["y_apex"])
    L["平台宽"] = u(PX["plateau"][1] - PX["plateau"][0])
    L["盖宽"] = u(PX["lid"][1] - PX["lid"][0])
    L["球钮φ"] = u(PX["ball"][2] * 2)
    L["球钮心高"] = u(PX["y_bot"] - PX["ball"][1])
    L["梁弧R"] = round(bf["R"] / U, 3)
    L["梁弧心高"] = u(PX["y_bot"] - bf["cy"])
    L["梁弧心x"] = round((bf["cx"] - 382) / U, 3)
    L["梁弧拟合rms"] = round(bf["rms"] / U, 3)
    L["梁顶点高"] = u(PX["y_bot"] - bf["cy"] + bf["R"])
    L["梁端点x"] = round((PX["bail"][1] - 382) / U, 3)
    L["绳段长"] = u(PX["rope"][1] - PX["rope"][0])
    L["绳带外径"] = round(53 / U, 3)
    L["绳径"] = round((53 - 24) / 2 / U, 3)
    L["耳心x"] = round((PX["lug_r"] - 382) / U, 3)
    L["耳顶高"] = u(PX["y_bot"] - PX["lug_top"])
    L["耳宽"] = u(PX["lug_w"])
    L["印宽"] = u(PX["seal"][1] - PX["seal"][0])
    L["印高"] = u(PX["seal"][3] - PX["seal"][2])
    L["印心x"] = round(((PX["seal"][0] + PX["seal"][1]) / 2 - 382) / U, 3)
    L["印心高"] = u(PX["y_bot"] - (PX["seal"][2] + PX["seal"][3]) / 2)
    L["流轴角"] = 44.0
    L["流露长"] = 1.70
    L["流口φ"] = 0.95
    L["流孔φ"] = 0.58
    L["流根φ_垂直轴"] = 1.57
    L["流壁上落脚"] = u(508 - 396)
    L["流尖x"] = round((PX["sp_tip"][0] - 382) / U, 3)
    L["流尖高"] = u(PX["y_bot"] - PX["sp_tip"][1])
    # 平面：掩膜在「流的楔形」与「落地柔影」处不可靠（影 lum≈184..222 与器身下缘 110 只差一档），
    # 故按逐行/逐列像素探针手校过的盒子取值：x 498..1003、y 905..1365
    pw, pd = 1003 - 498, 1365 - 905
    L["平面宽"] = 10.0                       # 归一（俯视自比 1.06 于正视）
    L["平面深"] = round(10.0 * pd / pw, 3)
    L["平面深宽比"] = round(pd / pw, 3)
    L["俯视比例"] = round(pw / W_PX, 3)

    meta = dict(
        ref=REF, W_PX=W_PX, U_px=round(U, 4),
        front_bbox=[int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())],
        top_bbox=[int(top_xs.min()), int(top_xs.max()), int(top_ys.min()), int(top_ys.max())],
        side_bbox=[int(side_xs.min()), int(side_xs.max()), int(side_ys.min()), int(side_ys.max())],
        landmark=L,
        bail_fit=bf,
        tol=dict(iou_front=0.97, iou_top=0.96, iou_side=0.95, land_U=0.05, feat_rel=0.05),
    )
    with open(os.path.join(HERE, "ref_基准.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(json.dumps(L, ensure_ascii=False, indent=1))
    print("bail fit", {k: round(v, 2) for k, v in bf.items()})
    print("侧视 bbox", meta["side_bbox"], "俯视 bbox", meta["top_bbox"])


if __name__ == "__main__":
    main()
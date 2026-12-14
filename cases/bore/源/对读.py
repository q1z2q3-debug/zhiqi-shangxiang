#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对读：把某一版的三视渲染与参考基准逐项比对，打分并出差值图。

用法
  python3 源/对读.py                 # 比 v4 现成图（03/04/05）
  python3 源/对读.py --geo 源/geo.json   # 另加 landmark 逐项比

判据（见 形制规格_v5.md §0）
  正视 IoU ≥0.96 / 俯视 ≥0.95 / 侧视 ≥0.93；landmark 偏差 ≤0.05U
输出
  源/对读报告.json  源/对读_正.png  源/对读_俯.png
"""
import os
import sys
import json
import argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
FB = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"


def mask_of(path, inset_top=0, inset_bot=0):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    m = a.mean(2) > 85
    H = m.shape[0]
    m[:inset_top] = False
    if inset_bot:
        m[-inset_bot:] = False
    m = ndimage.binary_closing(m, np.ones((5, 5)))
    lab, n = ndimage.label(m)
    if n == 0:
        return None
    sz = ndimage.sum(m, lab, range(1, n + 1))
    return lab == (np.argmax(sz) + 1)


def body_width(m, f=0.12):
    ys, _ = np.nonzero(m)
    y0, y1 = ys.min(), ys.max()
    row = int(y1 - f * (y1 - y0))
    xs = np.nonzero(m[row])[0]
    return xs.min(), xs.max(), y1


def norm_to(m, w_px, x_c, y_b, W, H):
    """把 m 平移到 (x_c,y_b)、按体宽 w_px 缩放，落到 W×H 画布。"""
    ys, xs = np.nonzero(m)
    out = np.zeros((H, W), bool)
    s = 1.0
    for y, x in zip(ys, xs):
        X = int(round((x - x_c) * s + W / 2))
        Y = int(round((y - y_b) * s + H - 40))
        if 0 <= X < W and 0 <= Y < H:
            out[Y, X] = True
    return out


def iou(a, b):
    return float((a & b).sum()) / max((a | b).sum(), 1)


def bands_iou(a, b, H, base_y, U_px):
    """按参考件的高度切三段：身 0–6.18U / 肩屋 6.18–7.54U / 梁钮 7.54–13.63U。"""
    def ry(u):
        return int(round(base_y - u * U_px))
    out = {}
    for nm, (u0, u1) in {"身": (0.0, 6.18), "肩屋": (6.18, 7.54), "梁钮": (7.54, 13.63)}.items():
        r1, r0 = ry(u0), ry(u1)
        r0 = max(0, r0); r1 = min(H, r1)
        out[nm] = iou(a[r0:r1], b[r0:r1])
    return out


def draw_pair(ref, got, W, H, path, title):
    cv = Image.new("RGB", (W * 2 + 30, H + 90), (250, 250, 247))
    d = ImageDraw.Draw(cv)
    f = ImageFont.truetype(FB, 30)
    for i, (m, t) in enumerate(((ref, "参考"), (got, "本版"))):
        img = Image.new("RGB", (W, H), (16, 19, 24))
        e = m ^ ndimage.binary_erosion(m, np.ones((3, 3)))
        a = np.asarray(img).copy()
        a[e] = (240, 120, 90) if i == 0 else (110, 210, 255)
        cv.paste(Image.fromarray(a), (i * (W + 30), 70))
        d.text((i * (W + 30) + 10, 16), t, font=f, fill=(40, 40, 40))
    d.text((W * 2 - 260, 16), title, font=f, fill=(40, 40, 40))
    cv.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--geo", default=os.path.join(HERE, "geo.json"))
    ap.add_argument("--tag", default="v4")
    A = ap.parse_args()

    base = json.load(open(os.path.join(HERE, "ref_基准.json"), encoding="utf-8"))
    reps = {}

    # ---------- 正视 ----------
    ref = np.asarray(Image.open(os.path.join(HERE, "ref_剪影_正.png")).convert("L")) > 127
    rl, rr, rb = 144, 620, 684
    W, H = 760, 900
    REF = norm_to(ref, 0, (rl + rr) / 2, rb, W, H)
    p03 = os.path.join(CASE, "03_正视.png")
    m = mask_of(p03, inset_top=130, inset_bot=95)
    if m is not None:
        gl, gr, gb = body_width(m)
        s = (rr - rl) / (gr - gl)
        ys, xs = np.nonzero(m)
        y0s, y1s, x0s, x1s = ys.min(), ys.max(), xs.min(), xs.max()
        sub = m[y0s:y1s + 1, x0s:x1s + 1]
        nw, nh = int(round(sub.shape[1] * s)), int(round(sub.shape[0] * s))
        sub = np.asarray(Image.fromarray((sub * 255).astype(np.uint8)).resize((nw, nh), Image.NEAREST)) > 127
        cx = (gl + gr) / 2
        X = int(round((x0s - cx) * s + W / 2))
        Y = int(round((y0s - gb) * s + H - 40))
        out = np.zeros((H, W), bool)
        a0, b0 = max(0, X), max(0, Y)
        a1, b1 = min(W, X + nw), min(H, Y + nh)
        out[b0:b1, a0:a1] = sub[b0 - Y:b1 - Y, a0 - X:a1 - X]
        reps["正视"] = dict(IoU=round(iou(REF, out), 4), 分段={k: round(v, 4) for k, v in bands_iou(REF, out, H, H - 40, float(rr - rl) / 10.0).items()},
                            体宽px=int(gr - gl), 缩放=round(s, 4))
        draw_pair(REF, out, W, H, os.path.join(HERE, "对读_正.png"), "%s 正视 IoU %.3f" % (A.tag, iou(REF, out)))

    # ---------- 俯视 ----------
    p05 = os.path.join(CASE, "05_俯视.png")
    if os.path.exists(p05):
        m = mask_of(p05, inset_top=130, inset_bot=95)
        if m is not None:
            W2, H2 = 640, 640
            ys, xs = np.nonzero(m)
            gw, gd = xs.max() - xs.min(), ys.max() - ys.min()
            refw, refd = 505, 460          # 手校盒
            sx, sy = refw / gw, refd / gd
            sub = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            sub = np.asarray(Image.fromarray((sub * 255).astype(np.uint8)).resize(
                (int(round(refw)), int(round(refd))), Image.NEAREST)) > 127
            out = np.zeros((H2, W2), bool)
            X = int((W2 - refw) / 2)
            Y = int((H2 - refd) / 2)
            out[Y:Y + sub.shape[0], X:X + sub.shape[1]] = sub
            rtop = np.asarray(Image.open(os.path.join(HERE, "ref_剪影_俯.png")).convert("L")) > 127
            rtop = rtop[905:1366, 498:1004]
            REF2 = np.zeros_like(out)
            hh, ww = rtop.shape
            REF2[(H2 - hh) // 2:(H2 - hh) // 2 + hh, (W2 - ww) // 2:(W2 - ww) // 2 + ww] = rtop
            reps["俯视"] = dict(IoU=round(iou(REF2, out), 4))
            draw_pair(REF2, out, W2, H2, os.path.join(HERE, "对读_俯.png"), "%s 俯视 IoU %.3f" % (A.tag, iou(REF2, out)))

    # ---------- landmark ----------
    if os.path.exists(A.geo):
        geo = json.load(open(A.geo, encoding="utf-8"))
        L = base["landmark"]
        rows = []
        for k, v in L.items():
            if k not in geo:
                continue
            dv = float(geo[k]) - float(v)
            rows.append((k, v, geo[k], round(dv, 3), abs(dv) <= base["tol"]["land_U"]))
        reps["landmark"] = rows

    print(json.dumps(reps, ensure_ascii=False, indent=1))
    json.dump(reps, open(os.path.join(HERE, "对读报告.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
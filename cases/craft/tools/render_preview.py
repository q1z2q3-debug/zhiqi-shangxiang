#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_preview.py
零依赖软件光栅化器：把生成的 3D 网格 + 环带贴图渲染成多角度预览图。
不调用 Blender / OpenGL / AI，纯 numpy + OpenCV 实现（透视校正 z-buffer）。

输出：
  preview/hero.png     单视角主图
  preview/preview.png  正面 / 侧面 / 背面 三视图，证明 360° 可看
"""
import os
import json
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "/usr/share/fonts/truetype/misans/MiSans-Heavy.ttf"
if not os.path.exists(FONT):
    FONT = "/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf"


# ---------------------------------------------------------------- 几何
def lathe(profile, segments=64, stride=2, facets=0):
    P = np.array([[p[0], p[1]] for p in profile[::stride]], dtype=np.float64)
    M = np.array([p[2] for p in profile[::stride]], dtype=np.float64)
    dr, dy = np.gradient(P[:, 0]), np.gradient(P[:, 1])
    nr = np.stack([dy, -dr], axis=1)
    ln = np.linalg.norm(nr, axis=1)
    ln[ln < 1e-9] = 1
    nr /= ln[:, None]
    step = 2 * math.pi / facets if facets else 0.0
    pos, nor, uv, mix = [], [], [], []
    for i, (r, y) in enumerate(P):
        for j in range(segments + 1):
            a = 2 * math.pi * j / segments
            c, s = math.cos(a), math.sin(a)
            if facets:
                d = ((a + step / 2) % step) - step / 2
                re = r * math.cos(math.pi / facets) / math.cos(d)
                fa = math.floor((a + step / 2) / step) * step
                nc, ns = math.cos(fa), math.sin(fa)
            else:
                re, nc, ns = r, c, s
            pos.append((re * c, y, re * s))
            nor.append((nr[i, 0] * nc, nr[i, 1], nr[i, 0] * ns))
            uv.append((j / segments, (3.0 - y) / 3.0))
            mix.append(M[i])
    idx = []
    for i in range(len(P) - 1):
        for j in range(segments):
            a = i * (segments + 1) + j
            b = a + segments + 1
            if P[i, 0] > 1e-7:
                idx.append((a, b, a + 1))
            if P[i + 1, 0] > 1e-7:
                idx.append((b, b + 1, a + 1))
    return pack(pos, nor, uv, mix, idx)


def torus(h, nu=28, nv=12):
    pos, nor, uv, idx = [], [], [], []
    cx, cy, cz, R, r = h["x"], h["y"], h["z"], h["R"], h["r"]
    for i in range(nu + 1):
        u = 2 * math.pi * i / nu
        cu, su = math.cos(u), math.sin(u)
        for j in range(nv + 1):
            v = 2 * math.pi * j / nv
            cv, sv = math.cos(v), math.sin(v)
            pos.append((cx + (R + r * cv) * cu, cy + (R + r * cv) * su, cz + r * sv))
            nor.append((cv * cu, cv * su, sv))
            uv.append((i / nu, j / nv))
    stride = nv + 1
    for i in range(nu):
        for j in range(nv):
            a = i * stride + j
            b = a + stride
            idx += [(a, b, a + 1), (b, b + 1, a + 1)]
    return pack(pos, nor, uv, np.zeros(len(pos)), idx)


def pack(pos, nor, uv, mix, idx):
    return {
        "p": np.array(pos, dtype=np.float64),
        "n": np.array(nor, dtype=np.float64),
        "uv": np.array(uv, dtype=np.float64),
        "mix": np.array(mix, dtype=np.float64),
        "f": np.array(idx, dtype=np.int64).reshape(-1, 3),
    }


# ---------------------------------------------------------------- 相机
def look_at(eye, target, up=(0, 1, 0)):
    eye, target, up = map(lambda x: np.array(x, dtype=np.float64), (eye, target, up))
    f = target - eye
    f /= np.linalg.norm(f)
    s = np.cross(f, up)
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    return np.array([
        [s[0], s[1], s[2], -s.dot(eye)],
        [u[0], u[1], u[2], -u.dot(eye)],
        [-f[0], -f[1], -f[2], f.dot(eye)],
        [0, 0, 0, 1],
    ])


def perspective(fovy, aspect, near, far):
    f = 1.0 / math.tan(fovy / 2)
    return np.array([
        [f / aspect, 0, 0, 0],
        [0, f, 0, 0],
        [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)],
        [0, 0, -1, 0],
    ])


# ---------------------------------------------------------------- 渲染
def background(W, H):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W * 0.5) / (W * 0.62)) ** 2 + ((yy - H * 0.40) / (H * 0.78)) ** 2)
    base = np.clip(0.205 - 0.135 * r, 0.055, 0.22)
    shadow = np.exp(-(((xx - W * 0.5) / (W * 0.26)) ** 2 + ((yy - H * 0.865) / (H * 0.048)) ** 2) * 2.0)
    base -= 0.085 * shadow
    bg = np.stack([base * 1.06, base * 1.00, base * 0.96], axis=2)
    return np.clip(bg, 0, 1)


def render(meshes, tex, W, H, az, polar=1.30, dist=7.6):
    target = np.array([0.0, 1.43, 0.0])
    eye = target + dist * np.array([
        math.sin(polar) * math.sin(az), math.cos(polar), math.sin(polar) * math.cos(az)
    ])
    VP = perspective(math.radians(34), W / H, 0.1, 60) @ look_at(eye, target)
    frame = background(W, H)
    zbuf = np.full((H, W), -1e9, dtype=np.float64)
    TH, TW = tex.shape[:2]
    tex = tex.astype(np.float32) / 255.0
    clay = np.array([0.55, 0.34, 0.19], dtype=np.float32)
    handle_col = np.array([0.25, 0.16, 0.10], dtype=np.float32)
    L1 = np.array([0.55, 0.82, 0.95]); L1 /= np.linalg.norm(L1)
    L2 = np.array([-0.75, 0.35, -0.5]); L2 /= np.linalg.norm(L2)
    V = (eye - target); V /= np.linalg.norm(V)
    Hv = L1 + V; Hv /= np.linalg.norm(Hv)

    for mi, m in enumerate(meshes):
        p, nor, uv, mix, f = m["p"], m["n"], m["uv"], m["mix"], m["f"]
        hom = np.c_[p, np.ones(len(p))]
        clip = (VP @ hom.T).T
        w = clip[:, 3]
        okw = w > 1e-6
        sx = (clip[:, 0] / np.maximum(w, 1e-6) * 0.5 + 0.5) * W
        sy = (1 - (clip[:, 1] / np.maximum(w, 1e-6) * 0.5 + 0.5)) * H
        invw = 1.0 / np.maximum(w, 1e-6)

        # 不做背面剔除：解析法线用于光照，可见性完全交给透视校正 z-buffer
        vis = okw[f].all(axis=1)
        tris = f[vis]

        for a, b, c in tris:
            x0, x1, x2 = sx[a], sx[b], sx[c]
            y0, y1, y2 = sy[a], sy[b], sy[c]
            minx = max(0, int(math.floor(min(x0, x1, x2))))
            maxx = min(W - 1, int(math.ceil(max(x0, x1, x2))))
            miny = max(0, int(math.floor(min(y0, y1, y2))))
            maxy = min(H - 1, int(math.ceil(max(y0, y1, y2))))
            if minx > maxx or miny > maxy:
                continue
            X, Y = np.meshgrid(np.arange(minx, maxx + 1), np.arange(miny, maxy + 1))
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-9:
                continue
            l0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den
            l1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den
            l2 = 1.0 - l0 - l1
            inside = (l0 >= -1e-7) & (l1 >= -1e-7) & (l2 >= -1e-7)
            if not inside.any():
                continue
            iw = l0 * invw[a] + l1 * invw[b] + l2 * invw[c]
            yi, xi = Y[inside], X[inside]
            keep = iw[inside] > zbuf[yi, xi]
            if not keep.any():
                continue
            yi, xi = yi[keep], xi[keep]
            L0, L1b, L2b = l0[inside][keep], l1[inside][keep], l2[inside][keep]
            IW = iw[inside][keep]
            zbuf[yi, xi] = IW

            def interp(arr):
                return (L0[:, None] * arr[a] * invw[a] + L1b[:, None] * arr[b] * invw[b]
                        + L2b[:, None] * arr[c] * invw[c]) / IW[:, None]

            N = interp(nor)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-8)
            U = interp(uv)
            MX = np.clip(interp(mix[:, None]).ravel(), 0, 1)
            if mi == 0:
                mapx = (np.mod(U[:, 0], 1.0) * (TW - 1)).astype(np.float32).reshape(-1, 1)
                mapy = (np.clip(U[:, 1], 0, 1) * (TH - 1)).astype(np.float32).reshape(-1, 1)
                sampled = cv2.remap(tex, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)[:, 0, :]
                base = sampled * MX[:, None] + clay * (1 - MX[:, None])
            else:
                base = np.tile(handle_col, (len(yi), 1))
            d1 = np.maximum(N @ L1, 0)
            d2 = np.maximum(N @ L2, 0)
            spec = np.maximum(N @ Hv, 0) ** 26
            fres = (1.0 - np.maximum(N @ V, 0)) ** 3
            shade = 0.30 + 0.78 * d1 + 0.20 * d2
            col = base * shade[:, None] + (0.16 * spec + 0.10 * fres)[:, None]
            frame[yi, xi] = np.clip(col, 0, 1)
    return (np.clip(frame, 0, 1) * 255).astype(np.uint8)


def label(img, text, sub, font_big, font_small, dark=True):
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, img.width, 64), fill=(18, 16, 15, 165))
    d.text((24, 12), text, font=font_big, fill=(245, 226, 190, 255))
    d.text((24, 40), sub, font=font_small, fill=(190, 175, 155, 255))
    return img


def main():
    data = json.load(open(os.path.join(ROOT, "model", "profile.json"), encoding="utf-8"))
    tex = np.array(Image.open(os.path.join(ROOT, "assets", "texture.jpg")).convert("RGB"))
    meshes = [lathe(data["profile"])]
    for h in data["meta"]["handles"]:
        meshes.append(torus(h))
    fb = ImageFont.truetype(FONT, 26)
    fs = ImageFont.truetype(FONT, 15)

    # 主图
    hero = Image.fromarray(render(meshes, tex, 900, 900, az=-0.38, polar=1.34, dist=7.4))
    hero = label(hero, "彩陶罐 · 立体雕像", "单张照片重建 / 可 360° 旋转 / GLB·STL·OBJ", fb, fs)
    hero.save(os.path.join(ROOT, "preview", "hero.png"))

    # 三视图
    views = [("正面  0°", 0.0), ("侧面  120°", 2 * math.pi / 3), ("背面  240°", 4 * math.pi / 3)]
    panels = []
    for name, az in views:
        im = Image.fromarray(render(meshes, tex, 460, 520, az=az))
        im = label(im, name, "同一模型 · 不同方位", fb, fs)
        panels.append(im)
    out = Image.new("RGB", (3 * 460 + 4 * 16, 520 + 32), (24, 22, 21))
    for i, im in enumerate(panels):
        out.paste(im, (16 + i * (460 + 16), 16))
    out.save(os.path.join(ROOT, "preview", "preview.png"))
    print("preview/hero.png & preview/preview.png written")


if __name__ == "__main__":
    main()

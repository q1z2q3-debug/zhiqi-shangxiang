# -*- coding: utf-8 -*-
"""展开贴图 ⇄ 器身。

把一张柱面展开图（u 横向绕一圈、v 纵向自口沿至足）贴到回转体上，需要三件事：

1. 接缝：展开图左右两端本应重合。`wrap_blend` 把首尾 k 列交叉淡化再裁掉尾部 k 列，
   拼成真正闭合的环 —— 接缝只剩图样自身的连续性，不会出现一条竖直亮缝。
2. 逆映射：给定屏幕像素 (x, y)，先定 v，再由半径 r(v) 得 sinθ = (x−cx)/r，
   于是 u = (π + arcsin(sinθ)) / 2π。只取前半球，背面天然不画。
3. 着色：法线 N ∝ (sinθ, −dr/dv, cosθ)。注意 cosθ 在 θ = π+arcsin 时恒为负，
   直接拿去点乘会把正面压成灰板（咏鹅梅瓶第一版就是这个 bug），所以这里显式取外法线。
"""
import numpy as np
from PIL import Image, ImageDraw


def wrap_blend(a, k):
    """首尾 k 列交叉淡化，再裁掉尾部 k 列。a 为 HxWx3 或 HxWx4 数组。"""
    a = a.astype(np.float32)
    H, W = a.shape[:2]
    k = int(min(k, W // 6))
    if k <= 1:
        return a
    t = np.linspace(0, 1, k, dtype=np.float32)[None, :, None]
    out = a[:, :W - k].copy()
    out[:, :k] = a[:, :k] * t + a[:, W - k:] * (1 - t)
    return out


def bilinear(ta, fx, fy):
    """按浮点坐标双线性采样，越界钳到边缘。"""
    TH, TW = ta.shape[:2]
    fx = np.clip(fx, 0, TW - 1.001)
    fy = np.clip(fy, 0, TH - 1.001)
    x0, y0 = np.floor(fx).astype(np.int32), np.floor(fy).astype(np.int32)
    wx, wy = (fx - x0)[..., None], (fy - y0)[..., None]
    return (ta[y0, x0] * (1 - wx) * (1 - wy) + ta[y0, x0 + 1] * wx * (1 - wy) +
            ta[y0 + 1, x0] * (1 - wx) * wy + ta[y0 + 1, x0 + 1] * wx * wy)


def inverse_u(x, cx, r):
    """屏幕 x → 展开图 u（0..1）。背面返回 NaN 由 mask 处理。"""
    sinp = np.clip((x - cx) / np.maximum(r, 1e-3), -1, 1)
    return sinp, (np.pi + np.arcsin(sinp)) / (2 * np.pi)


class Projector(object):
    """一张展开图 + 一条剖面 = 一件上器预览。

        prj = Projector(r_of=lambda v: prof.r(v), H=1000.0,
                        ow=1300, oh=1420, cx=650, top=96, hpx=1180,
                        src=SRC, dst=DST, crop=(18,1070,20,2162), wrap=150)
        tex  = prj.load_tex('展开.png')
        m,u,v,nx,ny,nz = prj.field()
        page = prj.project(tex, m, u, v)
    """

    def __init__(self, r_of, H, ow=1300, oh=1420, cx=None, top=96.0, hpx=1180.0,
                 src=None, dst=None, crop=None, wrap=150,
                 bg=(253, 251, 244, 255), ring=600):
        self.r_of = r_of
        self.H = float(H)
        self.ow, self.oh = int(ow), int(oh)
        self.cx = self.ow / 2.0 if cx is None else float(cx)
        self.top, self.hpx = float(top), float(hpx)
        self.src = list(src) if src else None
        self.dst = list(dst) if dst else self.src
        self.crop = crop
        self.wrap = int(wrap)
        self.bg = bg
        self.ring = int(ring)

    # ---------------------------------------------------------------- 贴图
    def load_tex(self, path_or_img, w=2172):
        im = path_or_img
        if not isinstance(im, Image.Image):
            im = Image.open(im)
        im = im.convert('RGB')
        if im.width != w:
            im = im.resize((w, int(round(w * im.height / im.width))), Image.LANCZOS)
        if self.crop:
            im = im.crop((self.crop[2], self.crop[0], self.crop[3], self.crop[1]))
        return wrap_blend(np.asarray(im), self.wrap) / 255.0

    # ---------------------------------------------------------------- 场
    def field(self):
        """返回 (mask, u, v, nx, ny, nz)。一次算好，线稿与上色共用。"""
        yy, xx = np.mgrid[0:self.oh, 0:self.ow].astype(np.float32)
        v = (yy - self.top) / self.hpx
        vv = np.clip(v, 0, 1)
        lin = np.linspace(0, 1, self.ring)
        prof = np.array([self.r_of(t) for t in lin], dtype=np.float32)
        r = np.interp(vv, lin, prof) * (self.hpx / self.H)
        dx = xx - self.cx
        sinp = np.clip(dx / np.maximum(r, 1e-3), -1, 1)
        mask = (v >= 0) & (v <= 1) & (np.abs(dx) <= r)
        u = (np.pi + np.arcsin(sinp)) / (2 * np.pi)
        dr = np.gradient(prof, 1.0 / (self.ring - 1))
        rp = np.interp(vv, lin, dr)
        th = np.pi + np.arcsin(sinp)
        nx, ny, nz = np.sin(th), -rp, np.cos(th)
        return mask, u, vv, nx, ny, nz

    # ---------------------------------------------------------------- 合成
    def project(self, tex, mask, u, vv, shade=True, nx=0, ny=0, nz=0,
                light=(-0.42, -0.50, 0.76), ambient=0.90, diffuse=0.20,
                spec_k=0.16, rim_k=0.05, flip_nz=True):
        TH, TW = tex.shape[:2]
        vt = np.interp(vv, self.dst, self.src) if self.src else vv
        col = bilinear(tex, u * TW - 0.5, vt * TH - 0.5)
        if shade:
            L = np.array(light, dtype=np.float32)
            L = L / np.linalg.norm(L)
            nz = -nz if flip_nz else nz
            nl = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) + 1e-6
            lam = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / nl, 0, 1)
            Hv = L + np.array([0, 0, 1], dtype=np.float32)
            Hv = Hv / np.linalg.norm(Hv)
            spec = np.clip((nx * Hv[0] + ny * Hv[1] + nz * Hv[2]) / nl, 0, 1) ** 34
            rim = (1 - np.abs(nz / nl)) ** 3.4
            col = col * (ambient + diffuse * lam)[..., None]
            col = col + spec[..., None] * spec_k
            col = col + rim[..., None] * rim_k * np.array([0.80, 0.86, 1.0], dtype=np.float32)
        col = np.clip(col, 0, 1)
        rgba = np.dstack([col, mask.astype(np.float32)])
        img = Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA')
        page = Image.new('RGBA', (self.ow, self.oh), self.bg)
        page.alpha_composite(img)
        return page

    # ---------------------------------------------------------------- 口足
    def finish(self, page, rim_fill=(132, 147, 170, 255), rim_line=(38, 60, 92, 255),
               foot_fill=(250, 247, 240, 255)):
        """补口沿与足底：正交投影下这两处被压成一条线，必须另画椭圆。"""
        d = ImageDraw.Draw(page, 'RGBA')
        rr = self.r_of(0.0) * (self.hpx / self.H)
        d.ellipse([self.cx - rr, self.top - rr * 0.26,
                   self.cx + rr, self.top + rr * 0.26],
                  fill=rim_fill, outline=rim_line, width=3)
        d.ellipse([self.cx - rr + 7, self.top - rr * 0.26 + 4,
                   self.cx + rr - 7, self.top + rr * 0.26 - 4],
                  fill=(86, 101, 126, 255))
        rr2 = self.r_of(1.0) * (self.hpx / self.H)
        d.ellipse([self.cx - rr2, self.top + self.hpx - rr2 * 0.13,
                   self.cx + rr2, self.top + self.hpx + rr2 * 0.13],
                  fill=foot_fill, outline=rim_line, width=2)
        return page
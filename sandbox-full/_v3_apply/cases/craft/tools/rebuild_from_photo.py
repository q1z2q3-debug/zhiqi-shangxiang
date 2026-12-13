#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rebuild_from_photo.py
单张彩陶罐照片 -> 可旋转 3D 立体雕像（零 AI 权重、零 GPU）

流程：
  1. 背景分割，逐行提取罐体左右边界，得到半径曲线 r(y)
  2. 与照片标定锚点融合、平滑，生成轴对称回转母线（含底座 / 口沿 / 内壁）
  3. 逐行把照片上的彩陶纹样镜像平铺，生成 360° 环带展开贴图
  4. 导出 profile.json / texture.jpg / ceramic.glb / *.stl / *.obj / *.mtl

用法： python3 tools/rebuild_from_photo.py
依赖： numpy, Pillow, opencv-python, scipy
"""
import os
import json
import math
import struct
import argparse
import numpy as np
from PIL import Image
import cv2
from scipy.signal import savgol_filter, medfilt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
MODEL = os.path.join(ROOT, "model")
INPUT = os.path.join(ASSETS, "input.jpg")
TEXTURE = os.path.join(ASSETS, "texture.jpg")

# ---------------------------------------------------------------- 参数
H = 3.0                 # 罐体高度（模型单位）
R_MAX = 1.38            # 最大腹半径
N_OUTER = 96            # 外壁母线采样数
SEGMENTS = 96           # 圆周分段数
BASE_R = 0.62 * R_MAX   # 摆件底座半径（贴近原器小平底，不抢戏）
BASE_BOTTOM = -0.075    # 底座底面
BASE_TOP = -0.025       # 底座顶面
INNER_BOTTOM = 0.70 * H # 内腔底高度
TEX_W, TEX_H = 4096, 2048

# 照片标定锚点：(从罐口算起的归一化高度 t, 相对最大半径)
# 依据 1080x1080 原图人工测量，用于约束自动分割结果
ANCHORS = [
    (0.00, 0.35), (0.03, 0.35), (0.16, 0.34), (0.20, 0.39),
    (0.30, 0.66), (0.42, 0.92), (0.52, 1.00), (0.62, 0.96),
    (0.74, 0.75), (0.86, 0.52), (0.96, 0.32), (1.00, 0.30),
]


# ---------------------------------------------------------------- 分割
def segment_object(img):
    h, w, _ = img.shape
    border = np.concatenate([
        img[:6].reshape(-1, 3), img[-6:].reshape(-1, 3),
        img[:, :6].reshape(-1, 3), img[:, -6:].reshape(-1, 3),
    ]).astype(np.float32)
    bg = np.median(border, axis=0)
    dist = np.linalg.norm(img.astype(np.float32) - bg, axis=2)
    mask = (dist > 26).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    if n <= 1:
        raise RuntimeError("背景分割失败：未找到主体")
    idx = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    mask = (lab == idx).astype(np.uint8)
    ys, xs = np.where(mask > 0)
    return mask, (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def radius_curve(mask, bbox):
    """逐行取 6%/94% 分位边界，排除双耳突起；中值+SG 平滑"""
    x0, y0, x1, y1 = bbox
    cx = (x0 + x1) / 2.0
    rows, radii = [], []
    for y in range(y0, y1 + 1):
        xs = np.where(mask[y] > 0)[0]
        if len(xs) < 30:
            continue
        lo, hi = np.percentile(xs, [6, 94])
        r = min(hi - cx, cx - lo)          # 取较近一侧，双耳不会撑大轮廓
        if r <= 0:
            continue
        rows.append((y - y0) / max(1, y1 - y0))
        radii.append(r)
    t = np.array(rows)
    r = np.array(radii, dtype=np.float64)
    r = medfilt(r, 31)
    r = savgol_filter(r, 41, 3)
    r = np.clip(r, 1, None)
    r /= r.max()
    return t, r


def radius_at(t):
    """t: 0=罐口, 1=罐底，返回相对最大半径 (0..1)"""
    ta = np.array([a[0] for a in ANCHORS])
    ra = np.array([a[1] for a in ANCHORS])
    anchor = np.interp(t, ta, ra)
    return float(anchor)


# ---------------------------------------------------------------- 母线
def build_profile(auto_t, auto_r, blend=0.45, base="disc", all_textured=False):
    """返回 [(radius, y, tex_mix), ...]，母线自下而上，两端落在旋转轴上。

    base: disc  彩陶罐的一体摆件圆盘
          ring  玉壶春瓶的圈足（半径跟随自动轮廓，不额外造底座）
    all_textured: 青花模式——所有母线点都用贴图，不露赭色素胎
    """
    pts = []

    def auto_radius(t):
        return float(np.interp(t, auto_t, auto_r))

    def outer_radius(t):
        a = auto_radius(t)
        b = radius_at(t)
        return (blend * a + (1 - blend) * b) * R_MAX

    if base == "ring":
        # 圈足：足底半径跟随自动轮廓收窄，外撇 3% 后接外壁，不凭空加圆盘
        r_foot = outer_radius(1.0)
        pts.append((0.0, BASE_BOTTOM, 0.0))
        pts.append((r_foot * 0.96, BASE_BOTTOM, 0.0))
        pts.append((r_foot * 0.99, BASE_BOTTOM + 0.030, 0.0))
        pts.append((r_foot, BASE_TOP, 0.0))
    else:
        # 底座（实心圆盘，与罐体一体成型，可直接 3D 打印成摆件）
        pts.append((0.0, BASE_BOTTOM, 0.0))
        pts.append((BASE_R, BASE_BOTTOM, 0.0))
        pts.append((BASE_R, BASE_BOTTOM + 0.07, 0.0))
        pts.append((0.72 * R_MAX, BASE_TOP, 0.0))

    # 外壁：从罐底 y=0 上行到罐口 y=H
    for t in np.linspace(1.0, 0.0, N_OUTER):
        y = (1.0 - t) * H
        pts.append((outer_radius(float(t)), y, 1.0))

    r_mouth = outer_radius(0.0)
    r_inner = r_mouth * 0.70
    # 口沿顶面（水平段）
    pts.append((r_inner, H, 0.0))
    # 内壁下行至内腔底
    for y in np.linspace(H, INNER_BOTTOM, 26)[1:]:
        k = (y - INNER_BOTTOM) / (H - INNER_BOTTOM)
        pts.append((r_inner * (0.90 + 0.10 * k), y, 0.0))
    # 内腔底面封口
    pts.append((0.0, INNER_BOTTOM, 0.0))
    if all_textured:
        pts = [(r, y, 1.0) for r, y, _ in pts]
    return pts


# ---------------------------------------------------------------- 网格
def lathe_mesh(profile, segments=SEGMENTS, facets=0):
    """回转体：返回 positions / normals / uvs / texmix / indices (三角形)

    facets=0  光滑回转体（彩陶罐 / 常规玉壶春瓶）
    facets=8  正八棱：把圆周半径按多边形极径调制，法线按「棱面中心角」取平，
              得到棱面平整、转折锐利的八棱瓶 —— 用于测试轴对称假设的边界。
    """
    P = np.array([[p[0], p[1]] for p in profile], dtype=np.float64)
    M = np.array([p[2] for p in profile], dtype=np.float64)
    n = len(P)
    step = 2 * math.pi / facets if facets else 0.0
    # 数值法线：母线切线 (dr, dy) 的径向外法线 (dy, -dr)
    dr = np.gradient(P[:, 0])
    dy = np.gradient(P[:, 1])
    nr = np.zeros_like(P)
    nr[:, 0] = dy
    nr[:, 1] = -dr
    ln = np.linalg.norm(nr, axis=1)
    ln[ln < 1e-9] = 1.0
    nr /= ln[:, None]

    pos, nor, uv, mix = [], [], [], []
    for i in range(n):
        r, y = P[i]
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
            uv.append((j / segments, (H - y) / H))
            mix.append(M[i])
    idx = []
    for i in range(n - 1):
        r0, r1 = P[i, 0], P[i + 1, 0]
        for j in range(segments):
            a = i * (segments + 1) + j
            b = a + segments + 1
            # 落在旋转轴上的环会退化成点，只保留非退化三角形，保证 watertight
            if r0 > 1e-7:
                idx.append((a, b, a + 1))
            if r1 > 1e-7:
                idx.append((b, b + 1, a + 1))
    return {
        "name": "ceramic_body",
        "positions": np.array(pos, dtype=np.float32),
        "normals": np.array(nor, dtype=np.float32),
        "uvs": np.array(uv, dtype=np.float32),
        "texmix": np.array(mix, dtype=np.float32),
        "indices": np.array(idx, dtype=np.uint32).ravel(),
        "material": 0,
    }


def torus_mesh(cx, cy, cz, R, r, nu=40, nv=16):
    """环平面 XY（正面可见圆孔），用于还原照片里的双耳"""
    pos, nor, uv, idx = [], [], [], []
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
            # 保证外向绕序
            idx += [(a, b, a + 1), (b, b + 1, a + 1)]
    return {
        "name": "handles",
        "positions": np.array(pos, dtype=np.float32),
        "normals": np.array(nor, dtype=np.float32),
        "uvs": np.array(uv, dtype=np.float32),
        "texmix": np.zeros(len(pos), dtype=np.float32),
        "indices": np.array(idx, dtype=np.uint32).ravel(),
        "material": 2,
    }


def fix_winding(mesh):
    """按面法线与解析法线的一致性翻转三角形"""
    p = mesh["positions"]
    n = mesh["normals"]
    f = mesh["indices"].reshape(-1, 3)
    v0, v1, v2 = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    dot = (fn * n[f[:, 0]]).sum(axis=1)
    flip = dot < 0
    f[flip] = f[flip][:, [0, 2, 1]]
    mesh["indices"] = f.ravel().astype(np.uint32)
    return mesh


# ---------------------------------------------------------------- 贴图
def build_texture(img, mask, bbox, texture_path=None):
    """优先复用已生成的 4096×2048 无缝环带（由外部适配脚本按器物个性生成）；
    若不存在则回退到「照片逐行取色镜像平铺」的 v1 方案。

    texture_path 由调用方传入 —— 同一份代码可服务彩陶罐 / 青花瓶等不同器物。
    """
    texture_path = texture_path or TEXTURE
    src = os.path.join(os.path.dirname(texture_path), "texture_source.jpg")
    if not os.path.exists(src) and os.path.exists(texture_path):
        # 无缝贴图已就位：直接复用，不覆盖、不回退到照片逐行取色
        if Image.open(texture_path).size == (TEX_W, TEX_H):
            return texture_path
    if os.path.exists(src):
        s = np.array(Image.open(src).convert("RGB"))
        tex = cv2.resize(s, (TEX_W, TEX_H), interpolation=cv2.INTER_AREA)
        Image.fromarray(tex).save(texture_path, quality=90, subsampling=0)
        return texture_path
    x0, y0, x1, y1 = bbox
    cx = (x0 + x1) / 2
    rows = []
    for y in range(y0, y1 + 1):
        rowmask = mask[y] > 0
        xs = np.where(rowmask)[0]
        if len(xs) < 30:
            continue
        lo, hi = np.percentile(xs, [6, 94])
        a, b = int(max(0, lo)), int(min(img.shape[1], hi))
        seg = img[y, a:b].astype(np.float32)
        valid = rowmask[a:b].astype(np.float32)
        # 用左右有效像素线性插值填补行内空洞（如把手孔）
        if valid.sum() < len(valid):
            xi = np.arange(len(valid))
            good = np.where(valid > 0)[0]
            if len(good) > 2:
                for c in range(3):
                    seg[:, c] = np.interp(xi, good, seg[good, c])
        # 重采样到固定半周宽度，保证镜像环带首尾严格无缝
        xo = np.linspace(0.0, 1.0, len(seg))
        xn = np.linspace(0.0, 1.0, TEX_W // 4)
        seg512 = np.stack([np.interp(xn, xo, seg[:, c]) for c in range(3)], axis=1)
        # 轻度去横向光照梯度（保留彩陶纹样，抹掉正面高光）
        lum = seg512.mean(axis=1)
        light = cv2.GaussianBlur(lum.reshape(1, -1), (0, 0), 60).ravel()
        factor = light.mean() / np.maximum(light, 1.0)
        seg512 = np.clip(seg512 * (1.0 + 0.35 * (factor - 1.0))[:, None], 0, 255)
        # [正, 反, 正, 反] = 2 个完整周期，u=0 与 u=1 像素完全相同
        tile = np.concatenate([seg512, seg512[::-1], seg512, seg512[::-1]], axis=0)
        rows.append(tile)
    arr = np.array(rows, dtype=np.float32)
    tex = cv2.resize(arr, (TEX_W, TEX_H), interpolation=cv2.INTER_AREA)
    tex = np.clip(tex, 0, 255).astype(np.uint8)
    Image.fromarray(tex).save(texture_path, quality=92, subsampling=0)
    return texture_path


# ---------------------------------------------------------------- 导出器
def write_stl(meshes, path):
    faces = []
    for m in meshes:
        p, f = m["positions"], m["indices"].reshape(-1, 3)
        v0, v1, v2 = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]
        fn = np.cross(v1 - v0, v2 - v0)
        ln = np.linalg.norm(fn, axis=1)
        ln[ln < 1e-12] = 1.0
        fn /= ln[:, None]
        tri = np.zeros((len(f), 12), dtype=np.float32)
        tri[:, 0:3] = fn
        tri[:, 3:6] = v0
        tri[:, 6:9] = v1
        tri[:, 9:12] = v2
        faces.append(tri)
    allf = np.concatenate(faces, axis=0)
    with open(path, "wb") as fp:
        fp.write(b"ceramic-statue single-photo reconstruction".ljust(80, b" "))
        fp.write(struct.pack("<I", len(allf)))
        for t in allf:
            fp.write(struct.pack("<12fH", *t, 0))
    return len(allf)


def write_obj(meshes, path, mtl_path, texture_ref="../assets/texture.jpg"):
    lines = ["# ceramic 3D statue - generated from one photo", "mtllib " + os.path.basename(mtl_path)]
    offset = 1
    for mi, m in enumerate(meshes):
        lines.append("g %s" % m["name"])
        lines.append("usemtl %s" % ("painted" if mi == 0 else "handle"))
        for x, y, z in m["positions"]:
            lines.append("v %.6f %.6f %.6f" % (x, y, z))
        for nx, ny, nz in m["normals"]:
            lines.append("vn %.6f %.6f %.6f" % (nx, ny, nz))
        for u, v in m["uvs"]:
            # OBJ 常见约定 (0,0)=图像左下角，而 WebGL/glTF 用 (0,0)=左上角，这里翻转 v
            lines.append("vt %.6f %.6f" % (u, 1.0 - v))
        f = m["indices"].reshape(-1, 3)
        for a, b, c in f:
            A, B, C = a + offset, b + offset, c + offset
            lines.append("f %d/%d/%d %d/%d/%d %d/%d/%d" % (A, A, A, B, B, B, C, C, C))
        offset += len(m["positions"])
    with open(path, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines) + "\n")
    with open(mtl_path, "w", encoding="utf-8") as fp:
        fp.write("newmtl painted\nKa 0.25 0.20 0.16\nKd 1 1 1\nKs 0.12 0.12 0.12\nNs 18\n"
                 "map_Kd " + texture_ref + "\n\n"
                 "newmtl handle\nKa 0.16 0.10 0.06\nKd 0.25 0.16 0.10\nKs 0.08 0.08 0.08\nNs 12\n")
    return len(lines)


def write_glb(meshes, tex_bytes, path):
    """手写 GLB 2.0（JSON chunk + BIN chunk），无需三方库"""
    blob = bytearray()
    bvs, accs = [], []

    def add_view(data, target=None):
        off = len(blob)
        blob.extend(data)
        while len(blob) % 4:
            blob.append(0)
        bv = {"buffer": 0, "byteOffset": off, "byteLength": len(data)}
        if target:
            bv["target"] = target
        bvs.append(bv)
        return len(bvs) - 1

    def add_accessor(arr, ctype, atype, target=None):
        cnt = len(arr)
        v = add_view(arr.tobytes(), target)
        a = {"bufferView": v, "componentType": ctype, "count": cnt, "type": atype}
        flat = arr.reshape(cnt, -1)
        a["min"] = flat.min(axis=0).tolist()
        a["max"] = flat.max(axis=0).tolist()
        accs.append(a)
        return len(accs) - 1

    prims = []
    for m in meshes:
        attrs = {
            "POSITION": add_accessor(m["positions"], 5126, "VEC3", 34962),
            "NORMAL": add_accessor(m["normals"], 5126, "VEC3", 34962),
            "TEXCOORD_0": add_accessor(m["uvs"], 5126, "VEC2", 34962),
        }
        ia = add_accessor(m["indices"], 5125, "SCALAR", 34963)
        prims.append({"attributes": attrs, "indices": ia, "material": m["material"], "mode": 4})

    img_view = add_view(tex_bytes)
    gltf = {
        "asset": {"version": "2.0", "generator": "one-photo-ceramic-rebuilder"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(prims)))}],
        "nodes": [{"mesh": i, "name": m["name"]} for i, m in enumerate(meshes)],
        "meshes": [{"primitives": [p]} for p in prims],
        "materials": [
            {"name": "painted_clay", "pbrMetallicRoughness": {
                "baseColorTexture": {"index": 0}, "metallicFactor": 0.0, "roughnessFactor": 0.86}},
            {"name": "clay", "pbrMetallicRoughness": {
                "baseColorFactor": [0.55, 0.34, 0.19, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.9}},
            {"name": "handle", "pbrMetallicRoughness": {
                "baseColorFactor": [0.25, 0.16, 0.10, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.88}},
        ],
        "textures": [{"sampler": 0, "source": 0}],
        "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 33071}],
        "images": [{"bufferView": img_view, "mimeType": "image/jpeg"}],
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": bvs,
        "accessors": accs,
    }
    js = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    js += b" " * ((-len(js)) % 4)
    total = 12 + 8 + len(js) + 8 + len(blob)
    with open(path, "wb") as fp:
        fp.write(struct.pack("<4sII", b"glTF", 2, total))
        fp.write(struct.pack("<I4s", len(js), b"JSON"))
        fp.write(js)
        fp.write(struct.pack("<I4s", len(blob), b"BIN\x00"))
        fp.write(blob)
    return total


# ---------------------------------------------------------------- 主流程
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", type=float, default=0.45, help="自动分割轮廓的混合权重 0..1（1=纯自动，适配新器型）")
    ap.add_argument("--input", default=INPUT, help="输入照片")
    ap.add_argument("--texture", default=TEXTURE, help="环带贴图路径（由适配脚本按器物个性生成）")
    ap.add_argument("--model-dir", default=MODEL, help="模型输出目录")
    ap.add_argument("--name", default="ceramic", help="输出文件名前缀")
    ap.add_argument("--handles", choices=["on", "off"], default="on", help="是否有双耳（玉壶春瓶选 off）")
    ap.add_argument("--base", choices=["disc", "ring"], default="disc", help="disc 摆件圆盘 / ring 圈足")
    ap.add_argument("--all-textured", action="store_true", help="全部母线点使用贴图（青花白釉模式）")
    ap.add_argument("--mask", default="", help="外部掩膜 PNG（个性化分割结果），非空则跳过内置分割")
    ap.add_argument("--facets", type=int, default=0, help="棱数：0=光滑回转体，8=正八棱（测轴对称假设的边界）")
    ap.add_argument("--aspect", type=float, default=0,
                    help="照片实测的 高/最大直径；>0 时按此自动设 R_MAX，0=沿用固定 R_MAX（旧器物回归安全）")
    args = ap.parse_args()

    global R_MAX
    if args.aspect > 0:
        R_MAX = H / (2.0 * args.aspect)      # 高/直径 = aspect，修长器型不再被压成矮胖
    model_dir = args.model_dir
    texture_path = os.path.abspath(args.texture)
    os.makedirs(model_dir, exist_ok=True)
    os.makedirs(os.path.dirname(texture_path), exist_ok=True)

    img = np.array(Image.open(args.input).convert("RGB"))
    if args.mask:
        mask = (np.array(Image.open(args.mask).convert("L")) > 127).astype(np.uint8)
        ys, xs = np.where(mask > 0)
        bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    else:
        mask, bbox = segment_object(img)
    auto_t, auto_r = radius_curve(mask, bbox)
    profile = build_profile(auto_t, auto_r, blend=args.blend,
                            base=args.base, all_textured=args.all_textured)

    r_max = max(p[0] for p in profile)
    body = fix_winding(lathe_mesh(profile, facets=args.facets))
    meshes = [body]
    handles_meta = []
    if args.handles == "on":
        handle_y = (1.0 - 0.63) * H
        hx = r_max * 0.99 + 0.02
        handles = [
            torus_mesh(+hx, handle_y, 0.0, 0.18, 0.052),
            torus_mesh(-hx, handle_y, 0.0, 0.18, 0.052),
        ]
        hmerged = {
            "name": "handles",
            "positions": np.concatenate([h["positions"] for h in handles]),
            "normals": np.concatenate([h["normals"] for h in handles]),
            "uvs": np.concatenate([h["uvs"] for h in handles]),
            "texmix": np.concatenate([h["texmix"] for h in handles]),
            "indices": np.concatenate([handles[0]["indices"],
                                       handles[1]["indices"] + len(handles[0]["positions"])]),
            "material": 2,
        }
        meshes.append(fix_winding(hmerged))
        handles_meta = [
            {"x": round(+hx, 6), "y": handle_y, "z": 0.0, "R": 0.18, "r": 0.052, "nu": 40, "nv": 16},
            {"x": round(-hx, 6), "y": handle_y, "z": 0.0, "R": 0.18, "r": 0.052, "nu": 40, "nv": 16},
        ]

    tex_path = build_texture(img, mask, bbox, texture_path)
    tex_bytes = open(tex_path, "rb").read()
    tex_ref = os.path.relpath(texture_path, model_dir).replace(os.sep, "/")

    meta = {
        "height": H, "radius_max": R_MAX, "segments": SEGMENTS,
        "texture": os.path.relpath(texture_path, ROOT).replace(os.sep, "/"),
        "texture_size": [TEX_W, TEX_H],
        "handles": handles_meta,
        "handle_color": [0.25, 0.16, 0.10], "clay_color": [0.55, 0.34, 0.19],
        "bbox_px": list(bbox),
        "auto_samples": len(auto_t),
        "photo_blend": args.blend,
        "base": args.base, "all_textured": args.all_textured, "facets": args.facets,
        "aspect_from_photo": args.aspect,
        "note": "profile 每项 = [radius, y, tex_mix]；tex_mix=1 使用照片环带贴图，0 用素胎色",
    }
    data = {"meta": meta, "profile": [[round(a, 6), round(b, 6), c] for a, b, c in profile]}
    with open(os.path.join(model_dir, "profile.json"), "w", encoding="utf-8") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2)

    stl_n = write_stl(meshes, os.path.join(model_dir, args.name + "_statue.stl"))
    write_obj(meshes, os.path.join(model_dir, args.name + "_statue.obj"),
              os.path.join(model_dir, args.name + "_statue.mtl"), tex_ref)
    glb_n = write_glb(meshes, tex_bytes, os.path.join(model_dir, args.name + ".glb"))

    print("input:", os.path.basename(args.input), " bbox(px):", bbox, " auto samples:", len(auto_t))
    print("profile points:", len(profile), " max radius:", round(r_max, 4),
          " handles:", len(handles_meta), " base:", args.base)
    print("triangles STL:", stl_n, " GLB bytes:", glb_n, " texture bytes:", len(tex_bytes))
    print("done ->", model_dir)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""菩提無礙壺 · 参数化建模（真源：正视图 + 俯视图）。

    python3 cases/bodhi/build.py

六件：器身（回转体，大肚—束腰—撇口）、盖、卵形钮、耳把（贝塞尔路径扫掠）、
方口流（圆根方口的锥管）、八边形托盘。改 P 里任一数字重跑即得另一只器。
尺度：图上「基準 A = 120.0 mm」取作口沿外径；其余按正视图像素比 0.3306 mm/px 换算，
给定／推断两栏见 README。
"""
import json
import math
import os
import struct

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, 'cases', 'bodhi')

P = dict(
    H=132.5,            # 通高（钮顶到托盘底）
    A=120.0,            # 基準 A：口沿外径
    body_d=120.0,       # 器身最大直径（腹部，与口沿同宽）
    body_h0=19.8,       # 器身起于托盘面
    mouth_h=100.0,      # 口沿高
    mouth_r=59.0,       # 口沿半径（撇口）
    waist_h=92.0,       # 束腰高
    waist_r=44.6,       # 束腰半径
    foot_r=38.4,        # 器足半径
    lid_r=59.5,         # 盖沿半径
    lid_h=105.0,        # 盖沿高
    lid_top=112.0,      # 盖顶（钮座）高
    knob_base=111.2,
    knob_top=132.5,
    knob_r=8.2,
    spout_h=70.0,       # 流根部高
    spout_tip=(78.0, 104.5),   # 方口中心 (x, h)
    spout_r0=16.0,
    spout_w=14.0,
    handle_x=86.5,
    handle_h=(58.0, 99.0),
    handle_t=13.0,
    plate_top_d=150.0,  # 八边形对角（俯视实测：对边 139、对角 150）
    plate_bot_d=112.0,
    plate_h=19.8,
    seg=96,
)

# 器身剖面 (h, r)：逐行量自正视图左缘，右缘校核对称（h = (790−y)×0.3306）
BODY = [
    (19.8, 38.4), (23.0, 43.6), (30.0, 48.9), (36.0, 53.2), (43.0, 56.5),
    (48.0, 59.6), (54.0, 60.0), (60.0, 59.7), (66.0, 58.4), (69.4, 57.2),
    (73.0, 55.5), (76.0, 53.9), (79.0, 51.9), (83.0, 50.0), (86.0, 47.1),
    (89.0, 44.8), (92.0, 44.6), (95.0, 46.4), (97.0, 50.4), (99.0, 55.6),
    (100.0, 59.0), (101.0, 59.6),
]


def lerp_r(prof, h):
    if h <= prof[0][0]:
        return prof[0][1]
    if h >= prof[-1][0]:
        return prof[-1][1]
    for a, b in zip(prof, prof[1:]):
        if a[0] <= h <= b[0]:
            return a[1] + (b[1] - a[1]) * ((h - a[0]) / (b[0] - a[0]))
    return prof[-1][1]


# ── 网格基元 ────────────────────────────────────────────────────────
class Mesh:
    def __init__(self):
        self.v, self.f = [], []

    def add(self, verts, faces):
        o = len(self.v)
        self.v.extend(verts)
        self.f.extend([[i + o for i in t] for t in faces])

    def extend(self, other):
        self.add(other.v, other.f)


def lathe(prof, seg=96, close_bottom=True, close_top=False):
    """剖面绕 Y 轴旋转；prof=[(h,r), …] 自下而上，r=0 处收成极点。"""
    m = Mesh()
    rings = []
    for h, r in prof:
        if r <= 1e-6:
            rings.append([len(m.v)])
            m.v.append([0.0, h, 0.0])
            continue
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ring.append(len(m.v))
            m.v.append([r * math.cos(a), h, r * math.sin(a)])
        rings.append(ring)
    for A_, B_ in zip(rings, rings[1:]):
        if len(A_) == 1:
            for i in range(seg):
                m.f.append([A_[0], B_[i], B_[(i + 1) % seg]])
        elif len(B_) == 1:
            for i in range(seg):
                m.f.append([A_[i], B_[0], A_[(i + 1) % seg]])
        else:
            for i in range(seg):
                j = (i + 1) % seg
                m.f.append([A_[i], B_[i], B_[j], A_[j]])
    if close_bottom and len(rings[0]) > 1:
        c = len(m.v)
        m.v.append([0.0, prof[0][0], 0.0])
        for i in range(seg):
            m.f.append([c, rings[0][(i + 1) % seg], rings[0][i]])
    if close_top and len(rings[-1]) > 1:
        c = len(m.v)
        m.v.append([0.0, prof[-1][0], 0.0])
        for i in range(seg):
            m.f.append([c, rings[-1][i], rings[-1][(i + 1) % seg]])
    return m


def sweep(path, half, sides=8, up=(0.0, 1.0, 0.0)):
    """沿 path 扫掠正 sides 边形截面；half 为标量或逐点半宽。"""
    import numpy as np
    Q = np.array(path, float)
    n = len(Q)
    out = Mesh()
    rings = []
    for i in range(n):
        t = Q[1] - Q[0] if i == 0 else (Q[-1] - Q[-2] if i == n - 1 else Q[i + 1] - Q[i - 1])
        t = t / (np.linalg.norm(t) or 1.0)
        u = np.array(up, float)
        u = u - t * np.dot(u, t)
        u = u / (np.linalg.norm(u) or 1.0)
        v = np.cross(t, u)
        s = half[i] if hasattr(half, '__len__') else half
        ring = []
        for k in range(sides):
            a = 2 * math.pi * (k + 0.5) / sides
            ring.append(len(out.v))
            out.v.append([*(Q[i] + u * s * math.cos(a) + v * s * math.sin(a))])
        rings.append(ring)
    for A_, B_ in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            out.f.append([A_[i], B_[i], B_[j], A_[j]])
    out.f.append(list(reversed(rings[0])))
    out.f.append(list(rings[-1]))
    return out


def bez(p0, p1, p2, p3, n=16):
    out = []
    for i in range(n + 1):
        t = i / n
        s = 1 - t
        out.append(tuple(s * s * s * p0[k] + 3 * s * s * t * p1[k] + 3 * s * t * t * p2[k]
                         + t * t * t * p3[k] for k in range(2)))
    return out


def catmull(pts, n=40):
    """闭合前的开放 Catmull-Rom 采样，用于把的耳形。"""
    P_ = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(len(P_) - 3):
        p0, p1, p2, p3 = P_[i], P_[i + 1], P_[i + 2], P_[i + 3]
        seg = n // (len(P_) - 3)
        for k in range(seg):
            t = k / seg
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t +
                                    (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t +
                                    (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3)
                             for j in range(2)))
    out.append(tuple(pts[-1]))
    return out


def octplate(top_d, bot_d, h0, h1):
    """八边形托盘：底略小、上沿外撇，与俯视图一致。"""
    m = Mesh()
    rings = []
    for h, d in ((h0, bot_d / 2), (h0 + (h1 - h0) * 0.72, bot_d / 2 + 2), (h1, top_d / 2)):
        ring = []
        for i in range(8):
            a = 2 * math.pi * i / 8      # 俯视时一条平边朝前，与原件一致
            ring.append(len(m.v))
            m.v.append([d * math.cos(a), h, d * math.sin(a)])
        rings.append(ring)
    for A_, B_ in zip(rings, rings[1:]):
        for i in range(8):
            j = (i + 1) % 8
            m.f.append([A_[i], B_[i], B_[j], A_[j]])
    m.f.append(list(reversed(rings[0])))
    m.f.append(list(rings[-1]))
    return m


# ── 六件 ────────────────────────────────────────────────────────────
def parts():
    out = {}
    out['器身'] = lathe(BODY, P['seg'], close_bottom=True, close_top=True)

    lid = [(P['mouth_h'] - 6.0, 45.0), (P['mouth_h'] - 0.6, 57.0), (P['mouth_h'], 59.2),
           (P['lid_h'], P['lid_r']), (106.2, 58.4), (107.6, 54.0),
           (109.0, 46.0), (110.0, 34.0), (111.2, 20.0), (111.7, 11.0), (112.0, 0.0)]
    out['盖'] = lathe(lid, P['seg'], close_bottom=True)

    knob = []
    for i in range(17):
        t = i / 16
        knob.append((P['knob_base'] + (P['knob_top'] - P['knob_base']) * t,
                     P['knob_r'] * (math.sin(math.pi * min(max(t, 0.03), 0.995)) ** 0.62)))
    knob.append((P['knob_top'], 0.0))
    out['钮'] = lathe(knob, 48)

    # 耳把：上端贴撇口下肩、下端贴腹，贝塞尔外撇成耳
    hb, ht = P['handle_h']
    R = P['handle_x']
    path2 = catmull([(-52.0, ht), (-R * 0.88, ht + 11), (-R, ht - 10),
                     (-R, hb + 10), (-R * 0.88, hb - 6), (-52.0, hb)], n=88)
    out['把'] = sweep([(x, h, 0.0) for x, h in path2], P['handle_t'] / 2, sides=8, up=(0, 0, 1))

    # 方口流：根部贴肩，沿 35° 上挑，口部为方
    sx0 = lerp_r(BODY, P['spout_h']) - 6.0
    tx, th = P['spout_tip']
    path, half = [], []
    for i in range(20):
        t = i / 19
        path.append((sx0 + (tx - sx0) * t,
                     P['spout_h'] + (th - P['spout_h']) * t ** 1.15, 0.0))
        half.append(P['spout_r0'] * (1 - t) ** 0.85 + P['spout_w'] / 2.0 * (1 - (1 - t) ** 0.85))
    out['流'] = sweep(path, half, sides=4, up=(0, 0, 1))

    out['托盘'] = octplate(P['plate_top_d'], P['plate_bot_d'], 0.0, P['plate_h'])
    return out


def merge(ps):
    m = Mesh()
    for v in ps.values():
        m.extend(v)
    return m


# ── 导出 ────────────────────────────────────────────────────────────
def write_stl(m, path):
    tris = []
    for f in m.f:
        for i in range(1, len(f) - 1):
            tris.append((f[0], f[i], f[i + 1]))
    with open(path, 'wb') as fh:
        fh.write('菩提無礙壺 param'.encode('utf-8').ljust(80, b' '))
        fh.write(struct.pack('<I', len(tris)))
        for a, b, c in tris:
            va, vb, vc = m.v[a], m.v[b], m.v[c]
            u = [vb[i] - va[i] for i in range(3)]
            w = [vc[i] - va[i] for i in range(3)]
            n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            ln = math.sqrt(sum(x * x for x in n)) or 1.0
            fh.write(struct.pack('<3f', *[x / ln for x in n]))
            for v in (va, vb, vc):
                fh.write(struct.pack('<3f', *v))
            fh.write(b'\0\0')
    return len(tris)


def write_obj(m, path):
    with open(path, 'w') as fh:
        fh.write('# 菩提無礙壺 参数化模型 单位 mm\n')
        for v in m.v:
            fh.write('v %.3f %.3f %.3f\n' % tuple(v))
        for f in m.f:
            fh.write('f ' + ' '.join(str(i + 1) for i in f) + '\n')


# ── 三视图（由网格投影，保证与模型同源）─────────────────────────────
SS = 3          # 超采样倍数


def _views_png(ps, path):
    """三视图：画家算法填充 → 掩膜腐蚀取外形线。填充保证遮挡正确，腐蚀保证内腔
    （耳把的孔）也画得出来，不用自己求布尔运算。"""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
    W, Hh = 1240, 700
    S, CX, BASE = 2.55, 300, 612
    TX, TY = 920, 330
    paper, ink, gold, grid = (252, 250, 244), (27, 58, 99), (176, 138, 74), (236, 229, 211)
    k = SS
    img = Image.new('RGB', (W * k, Hh * k), paper)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 40):
        d.line([(x * k, 0), (x * k, Hh * k)], fill=grid, width=k)
    for y in range(0, Hh, 40):
        d.line([(0, y * k), (W * k, y * k)], fill=grid, width=k)

    tris = {key: [(v.v[f[0]], v.v[f[i]], v.v[f[i + 1]])
                  for f in v.f for i in range(1, len(f) - 1)] for key, v in ps.items()}
    allt = [t for v in tris.values() for t in v]

    def front(p):
        return ((CX + p[0] * S) * k, (BASE - p[1] * S) * k)

    def top(p):
        return ((TX + p[0] * S) * k, (TY + p[2] * S) * k)

    views = []
    for proj, depth in ((front, lambda t: (t[0][2] + t[1][2] + t[2][2]) / 3.0),
                        (top, lambda t: (t[0][1] + t[1][1] + t[2][1]) / 3.0)):
        mask = Image.new('L', (W * k, Hh * k), 0)
        md = ImageDraw.Draw(mask)
        for t in sorted(allt, key=depth):
            md.polygon([proj(p) for p in t], fill=255)
        # 掩膜内填纸色，掩膜边界描墨线
        er = mask.filter(ImageFilter.MinFilter(2 * k + 1))
        edge = Image.new('L', mask.size, 0)
        ed = ImageDraw.Draw(edge)
        ed.bitmap((0, 0), mask.point(lambda v: 255 - v), fill=255)   # 反相
        boundary = ImageChops.subtract(mask, er)
        img.paste(Image.new('RGB', mask.size, (246, 241, 227)), (0, 0), er)
        img.paste(Image.new('RGB', mask.size, ink), (0, 0), boundary)
        views.append((mask, er))

    # 俯视：器身、盖、钮三圈（轮廓线只留最外，内部靠这三圈读出层次）
    for r_, w_ in ((60.0, 1), (59.5, 1), (8.2, 1)):
        d.ellipse([((TX - r_ * S) * k, (TY - r_ * S) * k),
                   ((TX + r_ * S) * k, (TY + r_ * S) * k)], outline=ink, width=w_ * k)
    # 正视：口沿与盘面两条横线，只画在器身宽度内
    for h_, half in ((P['mouth_h'], 59.0), (P['plate_h'], 40.0)):
        d.line([((CX - half * S) * k, (BASE - h_ * S) * k),
                ((CX + half * S) * k, (BASE - h_ * S) * k)], fill=ink, width=k)

    # 中心线
    for (x0, y0, x1, y1) in ((CX, BASE - P['H'] * S - 26, CX, BASE + 24),
                             (TX - 84 * S, TY, TX + 84 * S, TY)):
        for i in range(0, int(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5 * S * 2), 16):
            pass
    d.line([(CX * k, (BASE + 24) * k), (CX * k, (BASE - P['H'] * S - 26) * k)],
           fill=gold, width=k)
    d.line([((TX - 84 * S) * k, TY * k), ((TX + 84 * S) * k, TY * k)], fill=gold, width=k)

    # 通高标注
    dx, tick = 50, 8
    d.line([(dx * k, BASE * k), (dx * k, (BASE - P['H'] * S) * k)], fill=ink, width=k)
    for yy in (BASE, BASE - P['H'] * S):
        d.line([((dx - tick) * k, yy * k), ((dx + tick) * k, yy * k)], fill=ink, width=k)

    def font(sz, bold=False):
        f = ('/usr/share/fonts/opentype/noto/NotoSerifCJK-%s.ttc'
             % ('Bold' if bold else 'Regular'))
        return ImageFont.truetype(f, sz * k, index=2)

    d.text((52 * k, 46 * k), '菩提無礙壺 · 三視圖（模型投影）', font=font(19, True), fill=ink)
    d.text((54 * k, 80 * k),
           '口沿 Ø%d · 通高 %.1f · 方口 %d mm　比例 %.2f:1　由 cases/bodhi/build.py 投影，非目测描图'
           % (P['body_d'], P['H'], P['spout_w'], S), font=font(11), fill=(107, 127, 150))
    d.text((CX * k, 646 * k), '正 视 front', font=font(12), fill=ink, anchor='mm')
    d.text((TX * k, (TY + 84 * S + 34) * k), '俯 视 top', font=font(12), fill=ink, anchor='mm')
    vt = Image.new('RGB', (200 * k, 28 * k), paper)
    ImageDraw.Draw(vt).text((100 * k, 14 * k), '通高 %.1f' % P['H'], font=font(11), fill=ink, anchor='mm')
    vt = vt.rotate(90, expand=True)
    img.paste(vt, (int(10 * k), int((BASE - P['H'] * S / 2 - 100) * k)))

    img.resize((W, Hh), Image.LANCZOS).save(path)
    return path


HTML = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>菩提無礙壺 · 参数化模型</title>
<style>html,body{margin:0;height:100%%;background:radial-gradient(120%% 80%% at 50%% 0%%,#fdfbf6,#efe8d6);
overflow:hidden;font:13px/1.7 "Noto Serif CJK SC",serif;color:#1b3a63}
canvas{display:block}
#hud{position:fixed;left:26px;top:20px;letter-spacing:.16em}
#hud b{font-size:18px;display:block;margin-bottom:5px}
#hud span{color:#6b7f96;font-size:11.5px;letter-spacing:.06em}
#tip{position:fixed;right:22px;bottom:18px;color:#8a9aab;font-size:11.5px}
</style></head><body>
<div id="hud"><b>菩提無礙壺</b><span>口沿 Ø%(d)s · 通高 %(h)s mm · 方口 %(w)s mm · %(n)s 面</span></div>
<div id="tip">拖拽旋转 · 滚轮缩放</div>
<script>%(three)s</script>
<script>
const MESH = %(mesh)s;
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(30, innerWidth/innerHeight, 1, 3000);
const rnd = new THREE.WebGLRenderer({antialias:true, alpha:true});
rnd.setPixelRatio(1); rnd.setSize(innerWidth, innerHeight);
rnd.toneMapping = THREE.ACESFilmicToneMapping; rnd.toneMappingExposure = 1.02;
document.body.appendChild(rnd.domElement);
scene.add(new THREE.HemisphereLight(0xf3efe4, 0xc9bda3, 0.62));
const key = new THREE.DirectionalLight(0xfff6e6, 1.55); key.position.set(150, 250, 180); scene.add(key);
const fill = new THREE.DirectionalLight(0xa9c2de, 0.6); fill.position.set(-180, 60, -140); scene.add(fill);
const rim = new THREE.DirectionalLight(0xffffff, 0.45); rim.position.set(20, -60, 220); scene.add(rim);
const g = new THREE.Group(); scene.add(g);
const mat = new THREE.MeshPhysicalMaterial({color:0xf2ece0, roughness:.42, metalness:0,
  clearcoat:.55, clearcoatRoughness:.35, side:THREE.DoubleSide});
const pos = [], idx = [];
MESH.v.forEach(v => pos.push(v[0], v[1]-%(cy)s, v[2]));
MESH.f.forEach(f => { for (let i=1;i<f.length-1;i++) idx.push(f[0], f[i], f[i+1]); });
const geo = new THREE.BufferGeometry();
geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
geo.setIndex(idx); geo.computeVertexNormals();
g.add(new THREE.Mesh(geo, mat));
g.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo, 26),
  new THREE.LineBasicMaterial({color:0x33547c, transparent:true, opacity:.34})));
let ry=-0.42, rx=0.13, dist=560, drag=false, px=0, py=0;
const q=new URLSearchParams(location.search);
if(q.get('a')) ry=parseFloat(q.get('a'))*Math.PI/180;
if(q.get('t')) rx=parseFloat(q.get('t'))*Math.PI/180;
if(q.get('d')) dist=parseFloat(q.get('d'));
const FLAT = q.get('v');   // v=top 俯视 / v=front 正视
addEventListener('pointerdown',e=>{drag=true;px=e.clientX;py=e.clientY;});
addEventListener('pointermove',e=>{if(!drag)return;
  ry+=(e.clientX-px)*0.008; rx=Math.max(-0.8,Math.min(0.9,rx+(e.clientY-py)*0.006));
  px=e.clientX;py=e.clientY;});
addEventListener('pointerup',()=>{drag=false;});
addEventListener('wheel',e=>{dist=Math.max(240,Math.min(1200,dist+e.deltaY*0.5));e.preventDefault();},{passive:false});
addEventListener('resize',()=>{cam.aspect=innerWidth/innerHeight;cam.updateProjectionMatrix();
  rnd.setSize(innerWidth,innerHeight);});
(function loop(){requestAnimationFrame(loop);
  g.rotation.set((FLAT==='top'||FLAT==='front')?0:rx, ry, 0);
  if(FLAT==='top'){ cam.position.set(0.01, dist, 0.01); }
  else { cam.position.set(0, (FLAT==='front')?4:40, dist); }
  cam.lookAt(0, 4, 0);
  rnd.render(scene, cam);})();
</script></body></html>"""


def main():
    os.makedirs(OUT, exist_ok=True)
    ps = parts()
    m = merge(ps)
    stl = os.path.join(OUT, '02_模型.stl')
    tris = write_stl(m, stl)
    write_obj(m, os.path.join(OUT, '02_模型.obj'))
    _views_png(ps, os.path.join(OUT, '01_三视图.png'))
    three = open(os.path.join(REPO, 'cases/yuhuchun/vendor/three.min.js'), encoding='utf-8').read()
    html = HTML % dict(three=three,
                       mesh=json.dumps({'v': [[round(c, 2) for c in p] for p in m.v], 'f': m.f},
                                       separators=(',', ':')),
                       d=int(P['A']), h=('%.1f' % P['H']), w=P['spout_w'], n=len(m.f),
                       cy=P['H'] / 2 - 4)
    p = os.path.join(OUT, '03_菩提壶.html')
    open(p, 'w', encoding='utf-8').write(html)
    for k, v in ps.items():
        print('  %-4s 顶点 %4d 面 %4d' % (k, len(v.v), len(v.f)))
    print('合计 顶点 %d · 面 %d · 三角 %d' % (len(m.v), len(m.f), tris))
    print('%-22s %6.0f KB' % ('02_模型.stl', os.path.getsize(stl) / 1024))
    print('%-22s %6.0f KB' % ('03_菩提壶.html', os.path.getsize(p) / 1024))


if __name__ == '__main__':
    main()
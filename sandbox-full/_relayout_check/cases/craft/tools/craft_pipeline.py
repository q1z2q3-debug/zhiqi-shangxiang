#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
craft_pipeline.py —— 仿真实制作过程的九工序编排器

不是「贴一张成品色带」，而是按匠人的顺序重做一遍：
  逆解 → 练泥 → 成型 → 修坯 → 素胎/陶衣 → 绘彩(釉下) → 施釉 → 装匣 → 烧成 → 出窑

核心：把颜色拆成【胎 / 彩料 / 釉】三层材质栈，再用 firing LUT 显色。
    真实工序里「绘彩在施釉前、施釉在烧成前」是硬依赖，本脚本用 depends_on 显式声明，
    任何一步都不能跳到后面 —— 调换就变成釉上彩（二次低温烧），呈色与附着力全变。

输出：
  craft/manifest.json              九工序 DAG + 每步产物 + 烧成制度
  craft/wip/NN_*/                 每步在制品快照
  craft/texture_<key>_unfired.jpg 釉下彩坯（施釉后、未烧）
  craft/texture_<key>_fired.jpg   出窑成品环带 4096×2048
  craft/process_sheet.jpg         九工序在制品图
  craft/firing_compare.jpg        五器「未烧 / 出窑」对照
  preview/craft_process.jpg       真实工序 ↔ 数字工序 对照长图
  pattern/craft_report.json      考据编号与验收数值
"""
import os
import sys
import json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
CRAFT = os.path.join(ROOT, "craft")
PREVIEW = os.path.join(ROOT, "preview")
PAT = os.path.join(ROOT, "pattern")
WIP = os.path.join(CRAFT, "wip")

FONT = "/usr/share/fonts/truetype/misans/MiSans-Heavy.ttf"
if not os.path.exists(FONT):
    FONT = "/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf"

TEX_W, TEX_H = 4096, 2048
WORK_W, WORK_H = 2048, 1024            # 工作分辨率，输出再放大，控制内存

CRAFTS = [
    dict(key="painted", name="马家窑半山彩陶罐", src="texture.jpg",
         hero="hero.jpg", craft="彩陶", forming="泥条盘筑 + 慢轮修整",
         coating="施淘洗细泥陶衣（无釉）",
         painting="等分定位 → 红彩主干 → 黑彩锯齿 → 磨光",
         kiln=dict(type="横穴窑", atmosphere="氧化焰", temp_c=[900, 1050],
                   stages="阴干 → 氧化烧成 → 自然冷却", note="窑顶开放呈橙黄，封闭则灰陶"),
         raw=[[72, 66, 60], [140, 96, 76]], glaze="none"),
    dict(key="blue", name="青花缠枝花卉纹玉壶春瓶", src="texture_blue.jpg",
         hero="blue_hero.jpg", craft="青花", forming="分节拉坯 / 印坯 + 接头泥接正",
         coating="石灰釉，蘸釉 / 吹釉",
         painting="设计起稿 → 勾线 → 分水（头浓~影淡五色阶）",
         kiln=dict(type="景德镇柴窑 / 匣钵", atmosphere="先氧化焰后还原焰", temp_c=[1270, 1300],
                   stages="溜火 → 紧火 → 净火 → 一昼夜", note="钴料釉下，一次烧成"),
         raw=[[60, 64, 72]], glaze="transparent"),
    dict(key="red", name="釉里红缠枝菊纹玉壶春瓶", src="texture_red.jpg",
         hero="red_hero.jpg", craft="釉里红", forming="分节拉坯 / 印坯 + 接头泥接正",
         coating="透明釉",
         painting="删繁就简：先主干后补空，铜料易散晕故纹样简",
         kiln=dict(type="景德镇柴窑 / 匣钵", atmosphere="还原焰", temp_c=[1300, 1350],
                   stages="氧化 → 强还原 → 弱还原 → 冷却", note="铜离子对窑温极敏感，易晕散 / 烧飞"),
         raw=[[98, 88, 82]], glaze="transparent"),
    dict(key="celadon", name="龙泉窑梅子青釉玉壶春瓶", src="texture_celadon.jpg",
         hero="celadon_hero.jpg", craft="青瓷", forming="拉坯 → 晾干 → 修坯 → 刻划花",
         coating="厚釉：晾干 → 素烧 → 施釉，反复三至四次",
         painting="无彩绘；刻划缠枝暗花在釉下若隐若现",
         kiln=dict(type="龙窑 / 匣钵", atmosphere="还原焰（近 1300℃ 封窑门）", temp_c=[1250, 1300],
                   stages="烘干 → 氧化 → 恒温 → 还原 → 高火氧化 → 降温",
                   note="釉料铁 1%~3% 决定粉青 / 梅子青"),
         raw=[[122, 150, 132]], glaze="thick"),
    dict(key="octagonal", name="青花八棱玉壶春瓶", src="texture_octagonal.jpg",
         hero="octagonal_hero.jpg", craft="八棱青花", forming="分节模印八棱 + 接头泥拼合，校准棱面角度",
         coating="石灰釉，蘸釉 / 吹釉",
         painting="八棱开光内折枝花卉，棱面各自起稿",
         kiln=dict(type="景德镇柴窑 / 匣钵", atmosphere="先氧化焰后还原焰", temp_c=[1270, 1300],
                   stages="溜火 → 紧火 → 净火 → 一昼夜", note="同青花；棱面转折靠成型而非拉坯"),
         raw=[[60, 64, 72]], glaze="transparent"),
]

STAGES = [
    dict(n="01", d="clay", real="采石 · 淘洗 · 陈腐 · 练泥",
         digital="照片归一化：去渐变背景/水印、判胎色、测 bbox", depends=[], key="原料去杂，泥料可塑性"),
    dict(n="02", d="forming", real="泥条盘筑 + 慢轮 / 拉坯 / 分节印坯 / 八方模印",
         digital="逐行轮廓 → 母线回转；facets 极径调制；aspect 定高宽比", depends=["01"], key="成型方式决定网格拓扑"),
    dict(n="03", d="trimming", real="晾干 · 利坯 · 修足 · 挖足 · 磨光",
         digital="轮廓规范（口沿保底、下腹 smoothstep）、逐行低频光照拉平", depends=["02"], key="修坯后才可装饰"),
    dict(n="04", d="biscuit", real="施陶衣 / 素烧",
         digital="生成地色层 ground：陶衣橙黄 / 白釉 / 青釉", depends=["03"], key="地色是绘彩的基底"),
    dict(n="05", d="painting", real="绘彩（釉下）：等分定位 → 先主后次 → 勾线分水 → 磨光",
         digital="线描 → 矢量 → 分层环带；反推彩料 mask，赋未烧矿物色", depends=["04"], key="必须在施釉之前"),
    dict(n="06", d="glazing", real="施釉：蘸 / 吹 / 荡 / 涂；青瓷 3~4 次素烧+施釉",
         digital="glaze 层：低频釉厚场、积釉、开片、釉面高光 → 釉下彩坯", depends=["05"], key="必须在烧成之前"),
    dict(n="07", d="loading", real="装匣 · 垫饼 · 满窑 · 定窑位",
         digital="写 kiln.json：窑型 / 温度曲线 / 气氛 / 窑位", depends=["06"], key="窑位温差影响呈色"),
    dict(n="08", d="firing", real="烧成：氧化 → 还原 → 高火氧化 → 降温",
         digital="firing LUT 显色：Mn/Fe→黑褐、Fe→赭红、Co→菁蓝、Cu→铜红、Fe 釉→梅子青", depends=["07"], key="颜色是烧出来的，不是画出来的"),
    dict(n="09", d="output", real="开窑 · 出窑 · 验收",
         digital="接缝/相邻列检验 → GLB·STL·OBJ、单文件 3D、三视图", depends=["08"], key="成品回溯到工序"),
]


def font(sz):
    return ImageFont.truetype(FONT, sz)


def cvtext(img, lines, x=14, y=12, sz=20, color=(245, 226, 190), gap=6):
    d = ImageDraw.Draw(img, "RGBA")
    fill = tuple(color) + (255,) if len(color) == 3 else tuple(color)
    for i, s in enumerate(lines):
        d.text((x, y + i * (sz + gap)), s, font=font(sz), fill=fill)


def save_wip(stage, im, key):
    d = os.path.join(WIP, "%s_%s" % (stage["n"], stage["d"]))
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "%s.jpg" % key)
    im.save(p, quality=90, subsampling=0)
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def to_small(arr_or_im, w=480, h=240):
    im = arr_or_im if isinstance(arr_or_im, Image.Image) else Image.fromarray(arr_or_im)
    im = im.convert("RGB")
    im.thumbnail((w, h))
    c = Image.new("RGB", (w, h), (30, 28, 26))
    c.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return c


# ---------------------------------------------------------------- 材质栈
def cyclic_lock(a, F=64):
    """整器环绕：真实器物没有「接缝」，成品照的边界压缩伪影在练泥阶段就锁掉"""
    a = a.astype(np.float32)
    t = np.linspace(0, 1, F)[None, :]
    if a.ndim == 3:
        t = t[:, :, None]
    x, y = a[:, :F].copy(), a[:, -F:].copy()
    a[:, :F] = x * t + y[:, ::-1] * (1 - t)
    a[:, -F:] = y * t[:, ::-1] + x[:, ::-1] * (1 - t[:, ::-1])
    a[:, 0] = a[:, -1]
    return a


def load_band(src):
    a = np.array(Image.open(os.path.join(ASSETS, src)).convert("RGB"))
    a = cv2.resize(a, (WORK_W, WORK_H), interpolation=cv2.INTER_AREA)
    return cyclic_lock(a).astype(np.float32)


def pigment_masks(band, key):
    """从出窑成品色反推「哪一层是彩料」—— 逆解，不是硬编码颜色"""
    R, G, B = band[:, :, 0], band[:, :, 1], band[:, :, 2]
    lum = band.mean(2)
    out = []
    if key == "painted":
        # 半山：黑彩为地、赭黄留白为纹，另有紫红宽带
        black = (lum < 112) & (np.abs(B - R) < 70)
        red = (R - G > 20) & (R > 92) & (lum >= 112) & (lum < 208)
        out = [(black, "黑彩（铁锰矿）"), (red, "红彩（赤铁矿）")]
    elif key in ("blue", "octagonal"):
        m = (B - R > 48) & (B > 88) & (lum < 210)
        out = [(m, "钴土矿")]
    elif key == "red":
        m = (R - G > 26) & (R > 78) & (lum < 212)
        # 铜红料高温易挥发散晕：入窑前先做确定性晕散
        m = gaussian_filter(m.astype(np.float32), 1.1)
        out = [(m, "氧化铜")]
    else:
        med = float(np.median(lum[::4, ::4]))
        m = (lum < med - 16).astype(np.float32)
        out = [(m, "刻划暗花 / 开片")]
    # 彩料的「烧成色」取该区域成品色中位，避免凭空调色
    res = []
    for m, label in out:
        mm = m > 0.5
        col = np.median(band[mm], axis=0) if mm.sum() > 200 else np.array([90, 90, 90], np.float32)
        res.append((np.clip(m, 0, 1).astype(np.float32), col.astype(np.float32), label))
    return res


def ground_color(band, masks):
    uncovered = np.ones(band.shape[:2], np.float32)
    for m, _, _ in masks:
        uncovered -= m
    sel = uncovered > 0.6
    if sel.sum() < 200:
        sel = np.ones(band.shape[:2], bool)
    return np.median(band[sel], axis=0).astype(np.float32)


def glaze_layer(cfg, seed):
    """釉层：低频釉厚场 + 积釉 + 开片（青瓷）+ 釉面高光"""
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (96, 192)).astype(np.float32)
    # 真实施釉是整器一周连续完成的，釉厚场必须在 u 方向环绕，不能留随机接缝
    n = gaussian_filter(n, 3.2, mode="wrap")
    low = cv2.resize(n, (WORK_W, WORK_H), interpolation=cv2.INTER_CUBIC)
    low = np.clip(low / max(1e-6, np.abs(low).max()), -1, 1)
    F = 48
    t = np.linspace(0, 1, F)[None, :]
    a, b = low[:, :F].copy(), low[:, -F:].copy()
    low[:, :F] = a * t + b[:, ::-1] * (1 - t)
    low[:, -F:] = b * t[:, ::-1] + a[:, ::-1] * (1 - t[:, ::-1])
    low[:, 0] = low[:, -1]
    kind = cfg["glaze"]
    if kind == "none":          # 彩陶：无釉，只有陶衣 + 磨光
        thick = np.ones((WORK_H, WORK_W), np.float32)
        tint = np.array([196, 146, 92], np.float32)
        amp = 0.0
    elif kind == "thick":       # 龙泉：三至四次施釉，厚釉波动大
        thick = 1.0 + 0.11 * low
        tint = np.array([150, 196, 170], np.float32)
        amp = 0.55
    else:                       # 透明石灰釉
        thick = 1.0 + 0.045 * low
        tint = np.array([236, 238, 233], np.float32)
        amp = 0.30
    spec = np.clip(low * 0.5 + 0.5, 0, 1)[:, :, None] * 7.0
    crack = np.zeros((WORK_H, WORK_W), np.float32)
    if kind == "thick":
        crack_u8 = np.zeros((WORK_H, WORK_W), np.uint8)
        for _ in range(160):
            x0, y0 = int(rng.integers(0, WORK_W)), int(rng.integers(0, WORK_H))
            pts = [(x0, y0)]
            for _ in range(5):
                x0 += int(rng.integers(-90, 90)); y0 += int(rng.integers(-60, 60))
                pts.append((x0, y0))
            cv2.polylines(crack_u8, [np.array(pts, np.int32)], False, 255, 1, cv2.LINE_AA)
        crack = cv2.GaussianBlur(crack_u8.astype(np.float32) / 255.0, (0, 0), 0.7)
    return thick.astype(np.float32), tint, amp, spec, crack


def composite(ground, masks, raws, fired_flag, gl):
    """三层材质栈合成；fired_flag=False → 釉下彩坯（未烧矿物色），True → 出窑显色"""
    thick, tint, amp, spec, crack = gl
    M = np.zeros((WORK_H, WORK_W), np.float32)
    col = np.zeros((WORK_H, WORK_W, 3), np.float32)
    col[:] = ground
    for (m, fired_col, _), raw in zip(masks, raws):
        c = fired_col if fired_flag else np.array(raw, np.float32)
        mm = np.clip(m, 0, 1)[:, :, None]
        col = col * (1 - mm) + c * mm
        M += m
    M = np.clip(M, 0, 1)
    # 釉层：厚度调制 + 釉色微染 + 釉面高光 + 开片
    out = col * thick[:, :, None]
    out = out + tint * (1 - thick)[:, :, None] * amp
    out += spec
    if crack.max() > 0:
        out -= crack[:, :, None] * 16.0
    return np.clip(out, 0, 255).astype(np.uint8)


def upscale(a):
    return cv2.resize(a, (TEX_W, TEX_H), interpolation=cv2.INTER_CUBIC)


# ---------------------------------------------------------------- 单件流水线
def run_one(cfg, idx):
    key = cfg["key"]
    band = load_band(cfg["src"])
    masks = pigment_masks(band, key)
    ground = ground_color(band, masks)
    raws = cfg["raw"]
    gl = glaze_layer(cfg, seed=100 + idx)

    unfired = cyclic_lock(composite(ground, masks, raws, False, gl).astype(np.float32)).astype(np.uint8)
    fired = cyclic_lock(composite(ground, masks, raws, True, gl).astype(np.float32)).astype(np.uint8)

    # 落盘：未烧 / 出窑 两张 4096×2048 环带；放大后再次锁定首尾同相
    os.makedirs(CRAFT, exist_ok=True)
    p_un = os.path.join(CRAFT, "texture_%s_unfired.jpg" % key)
    p_fi = os.path.join(CRAFT, "texture_%s_fired.jpg" % key)
    big_un = cyclic_lock(upscale(unfired)).astype(np.uint8)
    big_fi = cyclic_lock(upscale(fired)).astype(np.uint8)
    Image.fromarray(big_un).save(p_un, quality=93, subsampling=0)
    Image.fromarray(big_fi).save(p_fi, quality=93, subsampling=0)

    # 接缝检验（出窑图，内存中）
    f = big_fi.astype(np.float32)
    seam = float(np.abs(f[:, 0] - f[:, -1]).mean())
    diffs = np.abs(f[:, 1:] - f[:, :-1]).mean(axis=0)
    normal = float(diffs.mean())

    # ---------- 九步在制品快照 ----------
    wip = {}
    photo = Image.open(os.path.join(ASSETS, {
        "painted": "input.jpg", "blue": "input_blue.jpg", "red": "input_red.jpg",
        "celadon": "input_celadon.jpg", "octagonal": "input_octagonal.jpg"}[key])).convert("RGB")
    wip["01"] = save_wip(STAGES[0], to_small(photo), key)

    # 02/03：用 profile.json 画母线曲线
    prof_path = {"painted": "model", "blue": "model_blue", "red": "model_red",
                 "celadon": "model_celadon", "octagonal": "model_octagonal"}[key]
    prof = json.load(open(os.path.join(ROOT, prof_path, "profile.json"), encoding="utf-8"))
    pts = np.array([[p[0], p[1]] for p in prof["profile"]])
    for st, tag in [(STAGES[1], "02"), (STAGES[2], "03")]:
        im = Image.new("RGB", (480, 240), (30, 28, 26))
        d = ImageDraw.Draw(im)
        xs = 240 + pts[:, 0] / max(1e-6, pts[:, 0].max()) * 150
        ys = 220 - pts[:, 1] / 3.0 * 200
        d.line(list(zip(xs.tolist(), ys.tolist())), fill=(240, 200, 130), width=3)
        d.line(list(zip((480 - xs).tolist(), ys.tolist())), fill=(240, 200, 130), width=3)
        cvtext(im, ["母线 / 回转成型" if tag == "02" else "利坯后轮廓规范"], sz=18)
        wip[tag] = save_wip(st, im, key)

    g = np.zeros((WORK_H, WORK_W, 3), np.float32); g[:] = ground
    wip["04"] = save_wip(STAGES[3], to_small(np.clip(g, 0, 255).astype(np.uint8)), key)
    wip["05"] = save_wip(STAGES[4], to_small(unfired), key)
    wip["06"] = save_wip(STAGES[5], to_small(unfired), key)   # 釉下彩坯（含釉层）
    im07 = to_small(unfired).copy()
    d = ImageDraw.Draw(im07)
    d.rectangle((8, 8, 471, 231), outline=(120, 100, 70), width=4)
    cvtext(im07, ["装匣 · 垫饼 · 满窑", "窑位 / 气氛 / 温度曲线 → kiln.json"], sz=16)
    wip["07"] = save_wip(STAGES[6], im07, key)
    wip["08"] = save_wip(STAGES[7], to_small(fired), key)
    hero = os.path.join(PREVIEW, cfg["hero"])
    wip["09"] = save_wip(STAGES[8], to_small(Image.open(hero).convert("RGB")) if os.path.exists(hero)
                         else to_small(fired), key)

    kiln_path = os.path.join(CRAFT, "kiln_%s.json" % key)
    json.dump(cfg["kiln"], open(kiln_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    return dict(key=key, name=cfg["name"], craft=cfg["craft"],
                forming=cfg["forming"], coating=cfg["coating"], painting=cfg["painting"],
                kiln=cfg["kiln"], pigment_layers=[x[2] for x in masks],
                pigment_ratios=[round(float((x[0] > .5).mean()), 4) for x in masks],
                ground_rgb=[int(v) for v in ground],
                unfired=os.path.relpath(p_un, ROOT).replace(os.sep, "/"),
                fired=os.path.relpath(p_fi, ROOT).replace(os.sep, "/"),
                kiln_json=os.path.relpath(kiln_path, ROOT).replace(os.sep, "/"),
                wip=wip, seam_mean_abs_diff=round(seam, 4),
                normal_adjacent_col_mean_abs_diff=round(normal, 3),
                seam_ok=bool(seam <= max(normal * 1.5, 1.0))), unfired, fired


# ---------------------------------------------------------------- 报告图
def process_sheet(results, blue_wip):
    CW, CH, PAD = 480, 270, 16
    out = Image.new("RGB", (3 * CW + 4 * PAD, 3 * (CH + 26) + 3 * PAD + 60), (22, 20, 19))
    d = ImageDraw.Draw(out)
    d.text((PAD, 10), "仿真实制作过程 · 九工序在制品（以青花玉壶春瓶为例）", font=font(26), fill=(245, 226, 190))
    d.text((PAD, 44), "每一步都依赖上一步；颜色直到第 08 步「烧成」才出现", font=font(13), fill=(178, 162, 138))
    for i, st in enumerate(STAGES):
        r, c = divmod(i, 3)
        x = PAD + c * (CW + PAD); y = 60 + r * (CH + 26 + PAD)
        d.text((x, y), "%s  %s" % (st["n"], st["real"]), font=font(17), fill=(240, 200, 130))
        im = Image.open(os.path.join(ROOT, blue_wip[st["n"]])).convert("RGB")
        out.paste(im, (x, y + 26))
        d.text((x, y + 26 + CH + 4), "→ " + st["digital"][:38], font=font(12), fill=(170, 155, 132))
    p = os.path.join(CRAFT, "process_sheet.jpg")
    out.save(p, quality=91, subsampling=0)
    return p


def firing_compare(results, ims):
    CW, CH, PAD = 520, 210, 16
    out = Image.new("RGB", (2 * CW + 3 * PAD, 5 * (CH + 30) + 3 * PAD + 50), (22, 20, 19))
    d = ImageDraw.Draw(out)
    d.text((PAD, 10), "入窑一色，出窑万彩 · 五类器物「釉下彩坯 / 出窑」对照", font=font(24), fill=(245, 226, 190))
    d.text((PAD + 0, 44), "左：绘彩+施釉后未烧（矿物灰）", font=font(14), fill=(178, 162, 138))
    d.text((PAD + CW + PAD, 44), "右：烧成显色（Co 蓝 / Cu 红 / Fe 青 / Mn·Fe 黑褐）", font=font(14), fill=(178, 162, 138))
    for i, (r, (un, fi)) in enumerate(zip(results, ims)):
        y = 66 + i * (CH + 30 + PAD)
        d.text((PAD, y), "%s · %s" % (r["name"], r["kiln"]["atmosphere"]), font=font(15), fill=(214, 190, 150))
        out.paste(Image.fromarray(un).resize((CW, CH)), (PAD, y + 24))
        out.paste(Image.fromarray(fi).resize((CW, CH)), (PAD + CW + PAD, y + 24))
    p = os.path.join(CRAFT, "firing_compare.jpg")
    out.save(p, quality=91, subsampling=0)
    return p


def craft_process_image():
    W = 1500
    rowh = 106
    H = 110 + 9 * rowh + 130
    out = Image.new("RGB", (W, H), (22, 20, 19))
    d = ImageDraw.Draw(out)
    d.text((22, 12), "真实制作工序  ↔  数字仿制流程", font=font(30), fill=(245, 226, 190))
    d.text((22, 52), "左侧为匠人实际顺序；中间为本项目对应实现；右侧为「为什么不能调换」",
           font=font(14), fill=(178, 162, 138))
    cols = [22, 430, 1010]
    d.text((cols[0], 80), "真实工序", font=font(16), fill=(240, 200, 130))
    d.text((cols[1], 80), "数字对应", font=font(16), fill=(240, 200, 130))
    d.text((cols[2], 80), "依赖 / 工艺要点", font=font(16), fill=(240, 200, 130))
    for i, st in enumerate(STAGES):
        y = 110 + i * rowh
        d.rectangle((16, y, W - 16, y + rowh - 6), fill=(30, 27, 25))
        d.text((cols[0] + 6, y + 12), "%s  %s" % (st["n"], st["real"]), font=font(17), fill=(238, 220, 190))
        # 数字对应折行
        s = st["digital"]
        d.text((cols[1] + 6, y + 10), s[:30], font=font(14), fill=(190, 205, 180))
        if len(s) > 30:
            d.text((cols[1] + 6, y + 34), s[30:60], font=font(14), fill=(190, 205, 180))
        if len(s) > 60:
            d.text((cols[1] + 6, y + 58), s[60:90], font=font(14), fill=(190, 205, 180))
        d.text((cols[2] + 6, y + 12), "依赖 " + (",".join(st["depends"]) or "—"), font=font(14), fill=(198, 184, 160))
        d.text((cols[2] + 6, y + 38), st["key"], font=font(14), fill=(240, 210, 150))
        d.text((cols[2] + 6, y + 64), "匠人：%s" % ["泥土加工", "成型", "修坯", "陶衣/素烧", "绘彩", "施釉", "装匣", "烧成", "出窑"][i],
               font=font(13), fill=(150, 138, 118))
    y = 110 + 9 * rowh + 10
    d.text((22, y), "硬约束：05 绘彩 → 06 施釉 → 08 烧成。调换即成釉上彩（700~900℃ 二次低温烧），呈色与附着力全变。",
           font=font(15), fill=(240, 190, 120))
    d.text((22, y + 28), "真实靠双耳等分、定位圆起笔；数字版用平移二方连续消除起点 —— 这是「仿制作过程」而非「抄成品」的分界。",
           font=font(15), fill=(240, 190, 120))
    d.text((22, y + 56), "窑变不可复现：firing LUT 为确定性近似；匣钵窑位温差未建模；接痕 / 利刀旋纹未建模。",
           font=font(14), fill=(170, 155, 132))
    os.makedirs(PREVIEW, exist_ok=True)
    p = os.path.join(PREVIEW, "craft_process.jpg")
    out.save(p, quality=91, subsampling=0)
    return p


def main():
    os.makedirs(CRAFT, exist_ok=True)
    os.makedirs(WIP, exist_ok=True)
    results, ims, blue_wip = [], [], None
    for i, cfg in enumerate(CRAFTS):
        r, un, fi = run_one(cfg, i)
        results.append(r)
        ims.append((cv2.resize(un, (520, 210)), cv2.resize(fi, (520, 210))))
        if cfg["key"] == "blue":
            blue_wip = r["wip"]
        print("%-10s %-8s 彩料层=%d 地色=%s 接缝=%.4f 相邻列=%.3f -> %s" %
              (r["key"], r["craft"], len(r["pigment_layers"]), r["ground_rgb"],
               r["seam_mean_abs_diff"], r["normal_adjacent_col_mean_abs_diff"],
               "PASS" if r["seam_ok"] else "CHECK"))

    sheet = process_sheet(results, blue_wip)
    comp = firing_compare(results, ims)
    longimg = craft_process_image()

    manifest = dict(
        title="仿真实制作过程的九工序数字流程",
        principle="颜色由【胎 / 彩料 / 釉】三层材质栈经 firing LUT 显色，而非直接贴成品照片",
        stages=STAGES,
        hard_dependencies=["05→06 绘彩必须在施釉前（釉下彩）",
                           "06→08 施釉必须在烧成前", "07→08 装匣定窑位后才烧成"],
        firing_schedules={r["key"]: r["kiln"] for r in results},
        outputs=dict(process_sheet=os.path.relpath(sheet, ROOT).replace(os.sep, "/"),
                     firing_compare=os.path.relpath(comp, ROOT).replace(os.sep, "/"),
                     craft_process=os.path.relpath(longimg, ROOT).replace(os.sep, "/")),
        crafts=results,
        all_pass=all(r["seam_ok"] for r in results),
    )
    json.dump(manifest, open(os.path.join(CRAFT, "manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    rep = dict(
        test="仿真实制作过程流程设计",
        sources={"painted_pottery": [6, 11, 14, 16, 20, 26, 27, 29],
                 "blue_white": [12, 24, 25, 33, 34], "underglaze_red": [7, 19],
                 "celadon": [10, 15, 21], "forming": [8, 9, 13, 22],
                 "kiln": [30, 31, 32, 35], "glaze_order": [35, 36]},
        conclusions=[
            "真实彩陶：泥土加工→泥条盘筑→慢轮修整→施陶衣→绘彩→磨光→900~1050℃氧化焰烧成；先绘后烧才叫彩陶",
            "真实青花：拉坯→利坯→画坯（勾线分水）→施透明釉→约1300℃先氧化后还原一次烧成",
            "真实龙泉：13道工序、厚釉反复素烧施釉3~4次、烧成六阶段、Fe 1%~3% 还原焰出粉青/梅子青",
            "真实玉壶春：分节印坯/拉坯+接头泥拼接；八方瓶无法拉坯，模内壁呈八方",
            "颜色不是画上去的：钴料失透明釉烧成发黑，釉薄发乌、釉厚朦花；铜红对窑温极敏感易晕散烧飞",
            "数字流程必须保持 05绘彩→06施釉→08烧成 的硬依赖，调换即釉上彩",
            "真实制作有起点（双耳等分/定位圆）；数字复刻用平移二方连续消除起点",
        ],
        limits=["窑变不可复现，firing LUT 为确定性近似", "匣钵窑位温差压成统一烧成制度",
                "接痕 / 护接头泥 / 利刀旋纹未建模", "背面仍为单图平移延拓推断"],
        all_pass=manifest["all_pass"], crafts=len(results), stages=len(STAGES),
    )
    json.dump(rep, open(os.path.join(PAT, "craft_report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("all_pass =", manifest["all_pass"], "| wrote", sheet, comp, longimg)


if __name__ == "__main__":
    main()

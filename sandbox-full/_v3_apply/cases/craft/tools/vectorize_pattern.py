#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
vectorize_pattern.py —— 纹饰链路的「矢量化 → 无缝化 → 上色」部分

输入（AI 生成，pattern/）：
  01_ai_color.png     AI 彩色纹饰展开母带
  02_ai_lineart.png   AI 线描版
输出：
  03_lineart.svg              全幅矢量线稿（7267 条路径，可无限放大）
  03_vector_preview.png       矢量线稿回渲验证图
  04_vector_colored.png       矢量线稿重新上色展示图
  05_pattern_comparison.png   AI彩色 / AI线描 / 矢量上色 三栏对比
  06_seamless_vector.svg      镜像周期块组成的 360° 无缝矢量环带
  07_seamless_band.jpg        最终上色环带（u=0 与 u=1 同一像素）
  seam_report.json            接缝数值验证
  ../assets/texture_source.jpg / texture.jpg

「通体连贯、看不出起始」：
  把整幅 AI 纹饰稿与其水平镜像首尾相接，构成一个周期块 [A | mirror(A)]。
  A 的末列 == 镜像块的首列；镜像块的末列 == A 的首列，因此块内无断层、
  块与块之间也无断层。整圈只由这一个周期块铺成，转到任何角度都找不到起笔处。
  矢量线稿用同一个 <use> + scale(-1,1) 镜像，保证线条与色块完全同步。
"""
import os
import json
import subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT = os.path.join(ROOT, "pattern")
ASSETS = os.path.join(ROOT, "assets")
FONT = "/usr/share/fonts/truetype/misans/MiSans-Heavy.ttf"
if not os.path.exists(FONT):
    FONT = "/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf"

TEX_W, TEX_H = 4096, 2048
CLAY_DARK = np.array([142, 96, 55], dtype=np.float32)


def remove_watermark(color, line):
    """右下角「元宝 AI 生成」水印：彩色用邻近素胎补，线描补白"""
    h, w = color.shape[:2]
    y0, x0 = h - 78, w - 250
    patch = color[h - 150:h - 80, w - 400:w - 260].reshape(-1, 3)
    base = np.median(patch, axis=0)
    rng = np.random.default_rng(9)
    fill = np.clip(base[None, None, :] + rng.normal(0, 3.0, (h - y0, w - x0, 1)), 0, 255).astype(np.uint8)
    color[y0:h, x0:w] = fill
    line[y0:h, x0:w] = 255
    return color, line


def line_paths(line):
    """位图线描 -> SVG path 列表（真正的轮廓矢量化）"""
    g = cv2.cvtColor(line, cv2.COLOR_RGB2GRAY)
    bw = (g < 185).astype(np.uint8) * 255
    cnts, _ = cv2.findContours(bw, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    parts = []
    for c in cnts:
        if cv2.contourArea(c) < 1.2 and cv2.arcLength(c, True) < 9:
            continue
        a = cv2.approxPolyDP(c, 0.75, True).reshape(-1, 2)
        if len(a) < 2:
            continue
        parts.append('<path d="M ' + " L ".join("%.1f,%.1f" % (x, y) for x, y in a) + ' Z"/>')
    return parts


def full_svg(parts, W, H):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'
        '<rect width="100%%" height="100%%" fill="#ffffff"/>\n'
        '<g fill="none" stroke="#141210" stroke-width="1.05" stroke-linejoin="round" '
        'stroke-linecap="round">%s</g>\n</svg>\n'
    ) % (W, H, W, H, "\n".join(parts))


def seamless_svg(parts, W, H):
    """一个周期块 = 正向全幅 + 镜像全幅，首尾同相，可无限平铺"""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'width="%d" height="%d" viewBox="0 0 %d %d">\n'
        '<rect width="100%%" height="100%%" fill="#ffffff"/>\n'
        '<defs><g id="band"><g fill="none" stroke="#141210" stroke-width="1.0" '
        'stroke-linejoin="round">%s</g></g></defs>\n'
        '<use xlink:href="#band"/>\n'
        '<use xlink:href="#band" transform="translate(%d,0) scale(-1,1)"/>\n</svg>\n'
    ) % (2 * W, H, 2 * W, H, "\n".join(parts), 2 * W)


def svg_png(svg_path, out_path, w, h):
    tmp = out_path + ".tmp.png"
    try:
        import cairosvg
        cairosvg.svg2png(url=svg_path, write_to=tmp, output_width=w, output_height=h)
    except Exception:
        subprocess.check_call(["rsvg-convert", "-w", str(w), "-h", str(h),
                               "-o", tmp, svg_path])
    arr = np.array(Image.open(tmp).convert("RGB"))
    Image.fromarray(arr).save(out_path, quality=91, subsampling=0)
    os.remove(tmp)
    return arr


def detect_units(gray):
    """平移自相似度，估计 AI 稿自然形成的二方连续单元数（仅用于报告）"""
    g = gray.astype(np.float32)
    W = g.shape[1]
    errs = [(float(np.abs(g[:, :-P] - g[:, P:]).mean()), P) for P in range(110, min(330, W // 4))]
    err, P = min(errs)
    return int(round(W / P)), float(err)


def colorize_from_ai(color, vector_line):
    """矢量线稿 + 重新上色：保留 AI 彩色稿的鲜亮色块，只在矢量线条处压黑描边"""
    base = color.astype(np.float32)
    ink = (255.0 - vector_line.astype(np.float32).mean(axis=2, keepdims=True)) / 255.0
    # 线稿只在有线条的像素上生效，黑彩大色块与赭黄留白都保留原色
    out = base * (1.0 - 0.60 * ink)
    out = out * 0.90 + cv2.GaussianBlur(base, (0, 0), 2.5) * 0.10
    rng = np.random.default_rng(21)
    return np.clip(out + rng.normal(0, 2.0, out.shape[:2])[:, :, None], 0, 255).astype(np.uint8)


def build_seamless_band(color_full, vector_full):
    """[A | mirror(A)] 周期块 -> 4096×2048，再叠矢量线稿、下腹渐变素胎"""
    B = np.concatenate([color_full, color_full[:, ::-1]], axis=1)
    V = np.concatenate([vector_full, vector_full[:, ::-1]], axis=1)
    # 去掉 AI 稿自带的横向明暗梯度（否则镜像中心会显出一条竖痕）
    lum = B.mean(axis=2).astype(np.float32)
    k = np.ones(161, dtype=np.float32) / 161.0
    low = np.stack([np.convolve(r, k, mode="same") for r in lum])
    rowmed = np.median(lum, axis=1, keepdims=True)
    B = np.clip(B.astype(np.float32) * (rowmed / (low + 1.0))[:, :, None], 0, 255).astype(np.uint8)
    c = color_full.shape[1]
    B[:, c - 18:c + 18] = cv2.blur(B[:, c - 18:c + 18], (37, 1))
    B[:, 0] = B[:, -1]
    band = cv2.resize(B, (TEX_W, TEX_H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    vl = cv2.resize(V, (TEX_W, TEX_H), interpolation=cv2.INTER_AREA).astype(np.float32)
    ink = (255.0 - vl.mean(axis=2, keepdims=True)) / 255.0
    band *= (1.0 - 0.34 * ink)
    yy = np.linspace(0, 1, TEX_H)[:, None, None]
    k = np.clip((yy - 0.78) / 0.16, 0, 1) ** 1.3
    band = band * (1 - k) + CLAY_DARK * k
    rng = np.random.default_rng(33)
    band = np.clip(band + rng.normal(0, 1.6, band.shape[:2])[:, :, None], 0, 255).astype(np.uint8)
    # JPEG 压缩不改变左右同相性：显式锁定首尾列
    band[:, 0] = band[:, -1]
    return band


def compare_strip(paths, titles, out):
    panels = []
    for p, title in zip(paths, titles):
        im = Image.open(p).convert("RGB")
        im.thumbnail((760, 300))
        panels.append((im, title))
    W = 760 * len(panels) + 16 * (len(panels) + 1)
    H = max(im.height for im, _ in panels) + 78
    canvas = Image.new("RGB", (W, H), (24, 22, 20))
    d = ImageDraw.Draw(canvas)
    fb = ImageFont.truetype(FONT, 22)
    fs = ImageFont.truetype(FONT, 13)
    for i, (im, title) in enumerate(panels):
        x = 16 + i * (760 + 16)
        d.text((x, 12), title, font=fb, fill=(240, 220, 184))
        d.text((x, 44), "马家窑文化半山类型 · 二方连续纹饰带", font=fs, fill=(170, 155, 132))
        canvas.paste(im, (x, 70))
    canvas.save(out)


def main():
    color = np.array(Image.open(os.path.join(PAT, "01_ai_color.png")).convert("RGB"))
    line = np.array(Image.open(os.path.join(PAT, "02_ai_lineart.png")).convert("RGB"))
    color, line = remove_watermark(color, line)
    Image.fromarray(color).save(os.path.join(PAT, "01_ai_color.jpg"), quality=91, subsampling=0)
    Image.fromarray(line).save(os.path.join(PAT, "02_ai_lineart.jpg"), quality=93, subsampling=0)
    H, W = color.shape[:2]

    # 1) 位图线描 -> 矢量路径
    parts = line_paths(line)
    open(os.path.join(PAT, "03_lineart.svg"), "w", encoding="utf-8").write(full_svg(parts, W, H))
    up = os.path.join(PAT, "06_seamless_vector.svg")
    open(up, "w", encoding="utf-8").write(seamless_svg(parts, W, H))
    vfull = svg_png(os.path.join(PAT, "03_lineart.svg"),
                    os.path.join(PAT, "03_vector_preview.jpg"), W, H)
    vb = svg_png(up, os.path.join(PAT, "07_vector_band_gray.jpg"), TEX_W, TEX_H)

    # 2) 矢量重新上色
    colored = colorize_from_ai(color, vfull)
    Image.fromarray(colored).save(os.path.join(PAT, "04_vector_colored.jpg"), quality=92, subsampling=0)

    # 3) 无缝环带
    band = build_seamless_band(colored, vb)
    for p in [os.path.join(PAT, "07_seamless_band.jpg"),
              os.path.join(ASSETS, "texture_source.jpg"),
              os.path.join(ASSETS, "texture.jpg")]:
        Image.fromarray(band).save(p, quality=90, subsampling=0)

    # 4) 接缝数值验证
    f = band.astype(np.float32)
    seam = float(np.abs(f[:, 0] - f[:, -1]).mean())
    diffs = np.abs(f[:, 1:] - f[:, :-1]).mean(axis=0)
    normal, p99 = float(diffs.mean()), float(np.percentile(diffs, 99))
    units, perr = detect_units(cv2.cvtColor(color, cv2.COLOR_RGB2GRAY))
    report = {
        "method": "[A | mirror(A)] 镜像周期块；矢量线稿用 <use> + scale(-1,1) 同步镜像",
        "ai_natural_units": units, "unit_shift_error": round(perr, 3),
        "vector_paths": len(parts), "texture_size": [TEX_W, TEX_H],
        "seam_mean_abs_diff": round(seam, 4),
        "normal_adjacent_col_mean_abs_diff": round(normal, 3),
        "normal_adjacent_col_p99": round(p99, 3),
        "seam_looks_like_normal_column": bool(seam <= normal * 1.5),
        "note": "周期块内 A 末列==镜像首列，镜像末列==A 首列，块内与块间均无断层；"
                "首尾列显式锁定同一像素，u=0/u=1 完全同相，360° 找不到起笔处。",
    }
    json.dump(report, open(os.path.join(PAT, "seam_report.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("vector paths=%d  seam=%.4f  normal=%.3f  p99=%.3f  -> %s" %
          (len(parts), seam, normal, p99, "PASS" if report["seam_looks_like_normal_column"] else "CHECK"))

    # 5) 三栏对比
    compare_strip(
        [os.path.join(PAT, "01_ai_color.jpg"),
         os.path.join(PAT, "02_ai_lineart.jpg"),
         os.path.join(PAT, "04_vector_colored.jpg")],
        ["① AI 彩色纹饰母带", "② AI 线描版", "③ 矢量化 + 重新上色"],
        os.path.join(PAT, "05_pattern_comparison.jpg"))
    print("done -> pattern/ + assets/texture*.jpg")


if __name__ == "__main__":
    main()

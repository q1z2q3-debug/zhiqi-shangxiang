#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_single_html.py —— 同一份打包器，可服务多件器物（复用性验证）

把 src/*.js、CSS、轮廓数据、4096×2048 贴图全部内联，
生成双击即可 360° 旋转、离线零请求的单文件 HTML。

默认（不带参数）生成彩陶罐 ceramic-3d-statue.html，行为与旧版一致。
带参数可生成青花瓶等其它器物，如：

  python3 tools/build_single_html.py \
      --profile model_blue/profile.json --texture assets/texture_blue.jpg \
      --out blue-and-white-3d.html --title "青花缠枝花卉纹玉壶春瓶" \
      --mode-label "釉下青花" --modes 釉下青花,白釉素坯,结构线框
"""
import os
import re
import json
import base64
import argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ceramic-3d-statue.html")
JS_FILES = ["math.js", "geometry.js", "renderer.js", "orbit.js", "main.js"]


def build(args):
    html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    profile = json.load(open(args.profile, encoding="utf-8"))
    tex_b64 = base64.b64encode(open(args.texture, "rb").read()).decode()

    chunks = ["window.__CERAMIC_INLINE__ = true;",
              "window.__CERAMIC_PROFILE__ = " + json.dumps(profile, separators=(",", ":")) + ";",
              'window.__CERAMIC_TEXTURE__ = "data:image/jpeg;base64,' + tex_b64 + '";']
    if args.modes:
        chunks.append("window.__CERAMIC_MODES__ = " + json.dumps(args.modes.split(","), ensure_ascii=False) + ";")
    for f in JS_FILES:
        s = open(os.path.join(ROOT, "src", f), encoding="utf-8").read()
        s = re.sub(r"^import .*?;\s*$", "", s, flags=re.M)   # 去掉 ESM import
        s = re.sub(r"^export ", "", s, flags=re.M)            # 去掉 ESM export
        chunks.append("/* ---- %s ---- */\n%s" % (f, s))
    inline_js = "\n".join(chunks)

    # 单文件里没有外置模型可下载：隐藏三个下载按钮，保留截图
    html = re.sub(r'\s*<button id="btn-(?:stl|glb|obj)"[^>]*>.*?</button>', "", html)
    html = html.replace('<script type="module" src="./src/main.js"></script>',
                        "<script>\n" + inline_js + "\n</script>")
    # 器物个性文案
    html = re.sub(r"<title>.*?</title>", "<title>%s · 360° 立体雕像（单文件离线版）</title>" % args.title, html, count=1)
    html = re.sub(r"<h1>.*?</h1>", "<h1>%s · 立体雕像</h1>" % args.title, html, count=1)
    html = re.sub(r'(<h1>[^<]*</h1>\s*)<p>.*?</p>',
                  lambda m: m.group(1) + "<p>%s</p>" % args.subtitle, html, count=1)
    html = re.sub(r'(<button id="btn-mode">).*?(</button>)',
                  lambda m: m.group(1) + args.mode_label + m.group(2), html, count=1)
    html = re.sub(r'(<div class="hint">).*?(</div>)',
                  lambda m: m.group(1) + args.hint + m.group(2), html, count=1)
    html = re.sub(r'(<div id="loading">).*?(</div>)',
                  lambda m: m.group(1) + args.loading + m.group(2), html, count=1)

    open(args.out, "w", encoding="utf-8").write(html)
    print("wrote", args.out, "%.2f MB" % (os.path.getsize(args.out) / 1048576))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default=os.path.join(ROOT, "model", "profile.json"))
    ap.add_argument("--texture", default=os.path.join(ROOT, "assets", "texture.jpg"))
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--title", default="彩陶罐")
    ap.add_argument("--subtitle", default="线描比对 → 实测复刻 → 矢量通体 / 单文件离线 360° 查看")
    ap.add_argument("--mode-label", default="贴图彩陶")
    ap.add_argument("--modes", default="", help="逗号分隔的三个模式名，可选")
    ap.add_argument("--hint", default="拖拽旋转 · 滚轮 / 双指缩放 · 方向键微调 · 双击复位 · 完整源码见项目包")
    ap.add_argument("--loading", default="正在装配 3D 网格与纹饰…")
    args = ap.parse_args()
    for k in ("profile", "texture", "out"):
        setattr(args, k, os.path.abspath(getattr(args, k)))
    build(args)


if __name__ == "__main__":
    main()

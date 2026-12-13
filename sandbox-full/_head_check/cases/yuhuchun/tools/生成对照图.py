# -*- coding: utf-8 -*-
"""生成 docs/侧视穿帮修复对照.png：用户反馈 → 修复后实拍。

输入（全部在项目内，不依赖临时文件 / 外部路径）：
  assets/用户反馈_侧视格.png   用户手机截图里 02 / SIDE 侧视格的裁图（含红圈）
  shots/06_三视图.png          正式实拍的三视图（取右上 02 格里的瓶子）
  shots/03b_侧视图.png         正式实拍的独立侧视（本轮新增的常驻目检项）

由 tools/一键复现.py 在最终验证之后调用；也可单独运行。
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "侧视穿帮修复对照.png"

try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 20)
    small = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 14)
    tiny = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 13)
except OSError:
    font = small = tiny = ImageFont.load_default()

CW, CH, HEAD, PAD = 470, 720, 62, 14
BG = (243, 244, 247)


def fit(im, w, h):
    im = im.convert("RGB")
    s = min(w / im.width, h / im.height)
    nw, nh = max(1, int(im.width * s)), max(1, int(im.height * s))
    im = im.resize((nw, nh), Image.LANCZOS)
    c = Image.new("RGB", (w, h), (232, 236, 242))
    c.paste(im, ((w - nw) // 2, (h - nh) // 2))
    return c


def tile(title, sub, im):
    c = Image.new("RGB", (CW, CH + HEAD), (252, 251, 249))
    c.paste(fit(im, CW, CH), (0, HEAD))
    d = ImageDraw.Draw(c)
    d.text((12, 7), title, fill=(22, 42, 88), font=font)
    d.text((12, 33), sub, fill=(120, 126, 140), font=small)
    d.line([(0, HEAD - 1), (CW, HEAD - 1)], fill=(214, 218, 226), width=1)
    return c


before = Image.open(ROOT / "assets" / "用户反馈_侧视格.png")
tri = Image.open(ROOT / "shots" / "06_三视图.png")
# 只取 02 格里的瓶子（桌面 1440×900 右上格），放大后才看得清纹饰
tri_side = tri.crop((930, 25, 1230, 420))
side = Image.open(ROOT / "shots" / "03b_侧视图.png").crop((420, 90, 1030, 830))

items = [
    ("① 修复前 · 用户截图 02 侧视", "洗白竖带 + 拖影 + 碎石穿帮", before),
    ("② 修复后 · 三视图 02 格", "无竖带 / 舞台收起 / HUD 让位", tri_side),
    ("③ 修复后 · 独立侧视", "全 u 完整笔触，正视侧视一致", side),
]

W = 3 * CW + 4 * PAD
H = CH + HEAD + 2 * PAD + 92
sheet = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(sheet)
d.text((PAD + 4, 8), "v4.1 全面检查 · 侧视穿帮 → 修复对照", fill=(22, 42, 88), font=font)
d.text((PAD + 4, 34),
       "根因：低置信渐隐带落在几何 UV u≈0.25/0.75（正是左右侧视机位）；sin(θ) 在 ±66° 饱和，多个 UV 列重复采同一小段照片。",
       fill=(105, 112, 128), font=tiny)
d.text((PAD + 4, 54),
       "修法：导出贴图全 u 完整笔触，边缘列改为高质量区镜像延拓；低置信只由 B 键证据层标注；三视图收起舞台、HUD 让位。",
       fill=(105, 112, 128), font=tiny)

for i, (t, s, im) in enumerate(items):
    sheet.paste(tile(t, s, im), (PAD + i * (CW + PAD), 92))

OUT.parent.mkdir(parents=True, exist_ok=True)
sheet.save(OUT)
print("已生成", OUT, sheet.size)

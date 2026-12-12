#!/usr/bin/env python3
# 六相 · 六格实体态对照板（2 行 × 3 列）
# 用法：python3 生成_六格实体.py   → ../14_六相六格_实体.png
import io, base64, pathlib
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
PAGE = HERE.parent / "13_六相材质层.html"
FONT = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
NAMES = ["汝窯·天青開片", "紫砂·菊瓣稜", "德化·小輪花", "有田·染付回紋帶", "骨瓷·卷草線", "摩洛哥·菱形格"]
SW = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/local/bin/chromium", args=SW)
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    pg.goto("file://" + str(PAGE)); pg.wait_for_timeout(1400)
    tiles = []
    for i in range(1, 7):
        pg.evaluate("()=>{S.day=true;S.clean=true;S.tri=false;S.view=1;S.mode=2;S.mat=%d;frame();}" % i)
        pg.wait_for_timeout(320)
        d = pg.evaluate("()=>document.querySelector('canvas').toDataURL('image/png')")
        tiles.append(Image.open(io.BytesIO(base64.b64decode(d.split(",")[1]))).convert("RGB").crop((120, 130, 1280, 950)))
    b.close()

f = ImageFont.truetype(FONT, 27); f2 = ImageFont.truetype(FONT, 21)
TW, TH = 460, 460
board = Image.new("RGB", (3 * TW + 40, 2 * (TH + 52) + 62), (14, 17, 22)); dr = ImageDraw.Draw(board)
dr.text((22, 14), "六相材质 · 实体态六格（母本色准后）", font=f, fill=(214, 196, 160))
for n, t in enumerate(tiles):
    cx = 10 + (n % 3) * (TW + 10); cy = 58 + (n // 3) * (TH + 52)
    board.paste(t.resize((TW, TH)), (cx, cy))
    dr.text((cx + 4, cy + TH + 6), NAMES[n], font=f2, fill=(200, 190, 160))
board.save(HERE.parent / "14_六相六格_实体.png"); print(board.size)
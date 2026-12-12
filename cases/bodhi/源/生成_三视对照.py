#!/usr/bin/env python3
# 六相装饰线 · 三视对照板生成器
# 用法：python3 生成_三视对照.py            # 出 16_六相线框三视.png
#      python3 生成_三视对照.py 4          # 单相大图 → 17_线框三视_有田.png
# 依赖：playwright + chromium(/usr/local/bin/chromium, swiftshader)、Pillow、NotoSerifCJK
import sys, io, base64, pathlib
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
PAGE = HERE.parent / "15_六相线框层.html"
FONT = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
NAMES = ["素坯", "汝窯·天青開片", "紫砂·菊瓣稜", "德化·小輪花", "有田·染付回紋帶", "骨瓷·卷草線", "摩洛哥·菱形格"]
SW = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"]


def grab(mat, view):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/local/bin/chromium", args=SW)
        pg = b.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file://" + str(PAGE)); pg.wait_for_timeout(1400)
        pg.evaluate("()=>{S.day=true;S.clean=true;S.orn=true;S.tri=false;S.mode=2;%s;S.mat=%d;S.view=%d;drawScene();}"
                    % ("", mat, view)); pg.wait_for_timeout(320)
        d = pg.evaluate("()=>document.querySelector('canvas').toDataURL('image/png')")
        b.close()
    return Image.open(io.BytesIO(base64.b64decode(d.split(",")[1]))).convert("RGB")


def crop(im, view):
    # 正视/侧视取全幅；俯视居中收一点
    return im.crop((0, 150, 1400, 900)) if view != 3 else im.crop((250, 60, 1150, 960))


def main():
    f = ImageFont.truetype(FONT, 26)
    f2 = ImageFont.truetype(FONT, 20)
    if len(sys.argv) > 1:
        i = int(sys.argv[1])
        board = Image.new("RGB", (1400, 1250), (14, 17, 22)); dr = ImageDraw.Draw(board)
        dr.text((30, 18), NAMES[i] + "　正视 / 侧视 / 俯视", font=f, fill=(214, 196, 160))
        x = 10
        for v in (1, 2, 3):
            im = crop(grab(i, v), v).resize((450, 450)); board.paste(im, (x, 70)); x += 466
        dr.text((30, 540), "15_六相线框层.html　G 切相 · 1/2/3 换视 · T 三视 · X 关装饰", font=f2, fill=(180, 172, 150))
        out = HERE.parent / "17_线框三视_有田.png"
        board.crop((0, 0, 1400, 590)).save(out); print(out)
        return
    rows = []
    for i in range(1,7):
        rows.append([crop(grab(i, v), v) for v in (1, 2, 3)])
    RW, H = 440, 400
    board = Image.new("RGB", (1400, 76 + 6 * (H + 44)), (14, 17, 22)); dr = ImageDraw.Draw(board)
    dr.text((28, 16), "六相装饰线 · 三视对照（六款·母本色准后）　素坯态见 14 图", font=f, fill=(214, 196, 160))
    y = 76
    for i, row in enumerate(rows):
        dr.text((28, y), NAMES[i+1], font=f2, fill=(200, 190, 160)); y += 26
        x = 20
        for im in row:
            board.paste(im.resize((RW, H)), (x, y)); x += RW + 15
        y += H + 18
    out = HERE.parent / "16_六相线框三视.png"
    board.save(out); print(out, board.size)


if __name__ == "__main__":
    main()
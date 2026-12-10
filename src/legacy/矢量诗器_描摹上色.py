# -*- coding: utf-8 -*-
"""矢量诗器 · 成品图回归 + 矢量素描 / 上色
用户判语：「图呢？之前那么好看的图去哪里了？素描采用矢量来画，然后上色出图。」

三态重新定义为一条可见的上色流水线：
  ① 矢量素描 —— 从成品长卷描摹骨法，用**适量**矢量 path 只描线，不铺满
  ② 矢量上色 —— 同一套骨法按钴蓝五级明度 / 青铜铜锈分层填色，再压墨线
  ③ 成品出图 —— 恢复升级版 6 张 AI 长卷里最好看的成品稿（+ 字周净空）

输出：
  成品_毛诗.jpg / 成品_四支.jpg / 成品_鸮尊.jpg
  素描_毛诗.svg / 上色_毛诗.svg / 素描_四支.svg / 上色_四支.svg
  素描_鸮尊.svg / 上色_鸮尊.svg
"""
import os, math, json, base64, re
import numpy as np, cv2
from PIL import Image, ImageDraw
from scipy import ndimage

D = '/data/workspace/aether/矢量诗器'
MB = os.path.join(D, '长卷母本')
OUT = D
W, H = 2048, 1024

# ============================================================
# 1. 字周净空（复刻升级版 P0-①，离线烘焙进成品图，不涂白不铺层）
# ============================================================
def clearance(img, zones, strength=0.62):
    """按字位局部压高频：只在每个毛笔字周围收敛青料，不涂白、不铺层、不洗大片。"""
    a = np.asarray(img.convert('RGB')).astype(np.float32)
    mask = np.zeros((H, W), np.float32)
    for (cx, cy, rx, ry, st) in zones:
        # 只算 ±2.2σ 局部，避免整幅广播
        x0, x1 = max(0, int(cx-2.2*rx)), min(W, int(cx+2.2*rx+1))
        y0, y1 = max(0, int(cy-2.2*ry)), min(H, int(cy+2.2*ry+1))
        if x1 <= x0 or y1 <= y0: continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        m = np.exp(-1.9*(((xx-cx)/rx)**2 + ((yy-cy)/ry)**2)) * st
        np.maximum(mask[y0:y1, x0:x1], m, out=mask[y0:y1, x0:x1])
    for c, g in enumerate((247, 250, 248)):
        a[..., c] += (g - a[..., c]) * mask
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)))

# 梅瓶：仅四列书法诗字（毛诗 7 字 / 四支 6·10·10·14 字），按真实字位生成净空
def meiping_zones():
    MAO = ['孩儿立志出乡关','学不成名誓不还','埋骨何须桑梓地','人生无处不青山']
    SZ = [['茶对酒','赋对诗'],['燕子对莺儿','栽花对种竹'],
          ['半池红菡萏','一架白荼蘼'],['几阵秋风能应候','一犁春雨甚知时']]
    Z = []
    for book in (MAO, SZ):
        for k, seg in enumerate(book):
            s = ''.join(seg) if isinstance(seg, list) else seg
            n = len(s)
            if n <= 8:   size, gap = 46, 54
            elif n <= 10: size, gap = 40, 46
            else:         size, gap = 32, 38
            bx = k*512
            for i in range(n):
                Z.append((bx+390, 452+i*gap-size*0.28,
                          max(64, size*1.55), max(62, size*1.45), 0.58))
    return Z

# ============================================================
# 2. 成品图：毛诗 / 四支（AI 长卷成品稿）+ 鸮尊（青铜着色渲染）
# ============================================================
def bake_meiping(src, dst, zones):
    im = Image.open(src).convert('RGB').resize((W, H), Image.LANCZOS)
    im = clearance(im, zones)
    im.save(dst, 'JPEG', quality=90, optimize=True)
    print('成品', os.path.basename(dst), os.path.getsize(dst)//1024, 'KB')

bake_meiping(os.path.join(MB, '0_2.jpg'), os.path.join(OUT, '成品_毛诗.jpg'), meiping_zones())
bake_meiping(os.path.join(MB, '1_2.jpg'), os.path.join(OUT, '成品_四支.jpg'), meiping_zones())

# 鸮尊成品：把矢量纹饰与字层渲染成图，再叠青铜铜锈与斜光，出一张有质感的成品
def bake_xiaozun():
    """鸮尊走与梅瓶完全同一条流水线：
       AI 绘图母本 → 去水印/裁成 2048×1024 UV → 左右无缝循环
       → 字周柔化（只去高频、不涂色块）→ 成品底图。
       不再用程序化矢量纹饰着色当成品。"""
    src = Image.open(os.path.join(D, 'AI母本', '候选B_鸮尊.jpg')).convert('RGB')
    a = np.asarray(src).astype(np.float32)
    h, w = a.shape[:2]

    # ① 去右下角「元宝 AI生成」水印：取左侧同宽纹样水平翻转后羽化移植
    x0, y0, x1, y1 = 1990, 978, w, h
    bw = x1-x0
    patch = a[y0:y1, x0-bw:x0][:, ::-1, :].copy()
    # 羽化蒙版：中间全替换、四边渐隐，避免硬接缝
    bh, bw2 = y1-y0, x1-x0
    yy, xx = np.mgrid[0:bh, 0:bw2]
    edge = np.minimum.reduce([xx/bw2*3, (bw2-1-xx)/bw2*3,
                              yy/bh*3, (bh-1-yy)/bh*3])
    alpha = np.clip(edge, 0, 1)[..., None]
    a[y0:y1, x0:x1] = a[y0:y1, x0:x1]*(1-alpha) + patch*alpha

    # ② 裁成严格 2:1 再降采样到 UV 尺寸（等比，无拉伸）
    ch = w//2                       # 2160//2 = 1080
    a = a[:ch, :, :]
    im = Image.fromarray(np.uint8(np.clip(a, 0, 255))).resize((W, H), Image.LANCZOS)
    mother = np.asarray(im).astype(np.float32)

    # ③ 左右无缝循环：右端 48px 渐变为左端 48px，UV 接缝藏在过渡里
    K = 48
    for x in range(W-K, W):
        t = (x-(W-K))/float(K)
        mother[:, x, :] = mother[:, x, :]*(1-t) + mother[:, x-W+K, :]*t
    Image.fromarray(np.uint8(np.clip(mother, 0, 255))).save(
        os.path.join(D, 'AI母本_鸮尊.jpg'), 'JPEG', quality=92, optimize=True)
    print('AI母本 鸮尊', os.path.getsize(os.path.join(D, 'AI母本_鸮尊.jpg'))//1024, 'KB（未题字）')

    # ④ 字周柔化：按七章毛笔字真实字位生成小椭圆，只压高频 + 轻微压暗，
    #    让浅铜锈色矢量字浮出来；AI 纹样本身不涂白、不铺层、不量化。
    CHANGFA = [
     ['浚哲维商','长发其祥','洪水芒芒','禹敷下土方','外大国是疆','幅陨既长','有娀方将','帝立子生商'],
     ['玄王桓拨','受小国是达','受大国是达','率履不越','遂视既发','相土烈烈','海外有截'],
     ['帝命不违','至于汤齐','汤降不迟','圣敬日跻','昭假迟迟','上帝是祗','帝命式于九围'],
     ['受小球大球','为下国缀旒','何天之休','不竞不絿','不刚不柔','敷政优优','百禄是遒'],
     ['受小共大共','为下国骏厖','何天之龙','敷奏其勇','不震不动','不戁不竦','百禄是总'],
     ['武王载旆','有虔秉钺','如火烈烈','则莫我敢曷','苞有三蘖','莫遂莫达','九有有截','韦顾既伐','昆吾夏桀'],
     ['昔在中叶','有震且业','允也天子','降予卿士','实维阿衡','实左右商王']]
    mask = np.zeros((H, W), np.float32)
    size, ncol = 40, 10
    for k, chapter in enumerate(CHANGFA):
        t = ''.join(chapter)
        col, row = k % 4, k // 4
        bx, by = 40 + col*500, 196 + row*350
        for i in range(len(t)):
            cx = bx + 16 + (i % ncol)*size*1.16
            cy = by + 88 + (i // ncol)*size*1.52 - size*0.42
            rx, ry = size*0.92, size*0.86
            xa, xb = max(0, int(cx-2.2*rx)), min(W, int(cx+2.2*rx+1))
            ya, yb = max(0, int(cy-2.2*ry)), min(H, int(cy+2.2*ry+1))
            if xb <= xa or yb <= ya: continue
            Y, X = np.mgrid[ya:yb, xa:xb]
            m = np.exp(-1.9*(((X-cx)/rx)**2 + ((Y-cy)/ry)**2))*0.62
            np.maximum(mask[ya:yb, xa:xb], m, out=mask[ya:yb, xa:xb])
    blur = cv2.GaussianBlur(mother, (0, 0), 5.0)
    m = mask[..., None]
    out = mother*(1-m*0.72) + blur*(m*0.72)      # 去高频，纹样还在
    out *= (1 - m*0.16)                          # 轻微压暗，浅色字更清楚
    # 上器质感：极轻的斜向铜光，让成品比 AI 原画更像照在器表，不量化、不覆盖画面
    Y2, X2 = np.mgrid[0:H, 0:W]
    sheen = np.clip(1.0 - abs((X2*0.55 + Y2*0.35) % 520 - 260)/260.0, 0, 1)
    out += (sheen[..., None]-0.5) * np.array([9, 13, 6], np.float32)
    Image.fromarray(np.uint8(np.clip(out, 0, 255))).save(
        os.path.join(OUT, '成品_鸮尊.jpg'), 'JPEG', quality=91, optimize=True)
    print('成品 鸮尊（AI 母本上器）', os.path.getsize(os.path.join(OUT, '成品_鸮尊.jpg'))//1024, 'KB')

if os.path.exists(os.path.join(D, 'AI母本_鸮尊_v6.jpg')):
    print('鸮尊母本/成品由「矢量诗器_专家精进.py」提供（v6），跳过重复烘焙')
else:
    bake_xiaozun()

# ============================================================
# 3. 矢量描摹：从成品图提取「适量」骨法轮廓 → 素描 SVG / 上色 SVG
# ============================================================
SVG_HEAD = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 1024" width="2048" height="1024">
<defs>
 <linearGradient id="wash" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#F7FAF8"/><stop offset="0.52" stop-color="#EAF1F4"/>
  <stop offset="1" stop-color="#DCE9EF"/>
 </linearGradient>
 <linearGradient id="bw" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#E5E9DA"/><stop offset="1" stop-color="#C6D2C2"/>
 </linearGradient>
</defs>
<style><![CDATA[
 .bg{fill:#F7FAF8}
 .sk{fill:none;stroke:#2A5490;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;opacity:.92}
 .sk2{fill:none;stroke:#85A9C9;stroke-width:1.1;stroke-linecap:round;opacity:.65}
 /* 三层花：高浮雕主纹 / 浅浮雕 / 阴线地纹（国博、河南博物院著录） */
 .bskA{fill:none;stroke:#264242;stroke-width:2.5;stroke-linecap:round;stroke-linejoin:round;opacity:.94}
 .bskB{fill:none;stroke:#365A52;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round;opacity:.86}
 .bskC{fill:none;stroke:#76968A;stroke-width:0.9;stroke-linecap:round;opacity:.66}
 .bsk{fill:none;stroke:#264242;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;opacity:.92}
 .bsk2{fill:none;stroke:#76968A;stroke-width:1.1;stroke-linecap:round;opacity:.68}
 .c0{fill:#E6F0F4;opacity:.85} .c1{fill:#C8DDE8;opacity:.85}
 .c2{fill:#A8C6D9;opacity:.82} .c3{fill:#7FA5C4;opacity:.80}
 .bronze0{fill:#E2E7D6;opacity:.85} .bronze1{fill:#C6D2BE;opacity:.85}
 .bronze2{fill:#A2BBA9;opacity:.82} .bronze3{fill:#7C9A8B;opacity:.80}
]]></style>
'''

def contour_paths(img_path, bronze=False, max_paths=1400):
    bgr = cv2.imread(img_path)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    # ① 骨法线：Canny + 轮廓追踪 + RDP 简化（「适量」= 只留够长的线，不铺满）
    edges = cv2.Canny(gray, 48, 132)
    cnts, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    sk = []
    for c in cnts:
        L = cv2.arcLength(c, False)
        if L < 46: continue
        ap = cv2.approxPolyDP(c, 2.2, False)
        if len(ap) < 3: continue
        pts = ap.reshape(-1, 2)
        d = 'M%d %d ' % (pts[0][0], pts[0][1]) + ' '.join('L%d %d' % (x, y) for x, y in pts[1:])
        if len(ap) > 12 and cv2.contourArea(ap) > 300: d += 'Z'
        sk.append((L, d))
    sk.sort(key=lambda x: -x[0])
    sk = sk[:max_paths]

    # ② 分水色块：只取**小面积**闭合区，大片留给渐层底，避免整块深蓝盖死画面
    #    「上色」是素描往成品过渡的淡分水，不是把成品重画一遍
    fill = []
    for lv in range(4):
        lo, hi = int(255*(lv+1)/5), int(255*lv/5)
        mask = ((gray >= hi) & (gray < lo)).astype(np.uint8)*255
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        got = []
        for c in cs:
            area = cv2.contourArea(c)
            lo_area = 120 if bronze else 220
            if area < lo_area or area > 5200: continue      # 适量：不铺满、不盖整片
            ap = cv2.approxPolyDP(c, 2.6, True)
            if len(ap) < 3: continue
            pts = ap.reshape(-1, 2)
            d = 'M%d %d ' % (pts[0][0], pts[0][1]) + ' '.join('L%d %d' % (x, y) for x, y in pts[1:]) + 'Z'
            got.append((area, d))
        got.sort(key=lambda x: -x[0])
        fill.append((lv, got[:260]))
    return sk, fill

def build_svgs(img_path, name, bronze=False):
    sk, fill = contour_paths(img_path, bronze)
    cls = 'bronze' if bronze else 'c'
    # 素描：纯矢量线稿，不填色
    s = [SVG_HEAD, '<rect class="bg" width="2048" height="1024"/>', '<g>']
    for i, (L, d) in enumerate(sk):
        if bronze: cl = 'bskA' if L>260 else ('bskB' if L>110 else 'bskC')
        else:      cl = 'sk' if i % 3 else 'sk2'
        s.append('<path class="%s" d="%s"/>' % (cl, d))
    s.append('</g></svg>\n')
    open(os.path.join(OUT, '素描_%s.svg' % name), 'w', encoding='utf-8').write(''.join(s))
    # 上色：矢量渐层打底 + 同一套骨法上的淡分水块 + 压墨线
    c = [SVG_HEAD, '<rect class="bg" width="2048" height="1024"/>',
         '<rect width="2048" height="1024" fill="url(#%s)"/>' % ('bw' if bronze else 'wash'), '<g>']
    for lv, got in fill:
        for area, d in got:
            c.append('<path class="%s%d" d="%s"/>' % (cls, lv, d))
    c.append('</g><g>')
    for i, (L, d) in enumerate(sk):
        if bronze: cl = 'bskA' if L>260 else ('bskB' if L>110 else 'bskC')
        else:      cl = 'sk' if i % 3 else 'sk2'
        c.append('<path class="%s" d="%s"/>' % (cl, d))
    c.append('</g></svg>\n')
    open(os.path.join(OUT, '上色_%s.svg' % name), 'w', encoding='utf-8').write(''.join(c))
    n_sk = len(sk); n_fill = sum(len(g) for _, g in fill)
    print('描摹 %s | 矢量骨法 %d 条 | 上色块 %d | 素描 %d KB / 上色 %d KB'
          % (name, n_sk, n_fill,
             os.path.getsize(os.path.join(OUT, '素描_%s.svg' % name))//1024,
             os.path.getsize(os.path.join(OUT, '上色_%s.svg' % name))//1024))
    return n_sk, n_fill

stats = {}
stats['毛诗'] = build_svgs(os.path.join(OUT, '成品_毛诗.jpg'), '毛诗')
stats['四支'] = build_svgs(os.path.join(OUT, '成品_四支.jpg'), '四支')
stats['鸮尊'] = build_svgs(os.path.join(OUT, '成品_鸮尊.jpg'), '鸮尊', bronze=True)

json.dump(stats, open(os.path.join(OUT, '描摹统计.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('全部完成')

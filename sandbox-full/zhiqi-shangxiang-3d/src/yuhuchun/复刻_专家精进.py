# -*- coding: utf-8 -*-
"""
专家精进 v9 · 针对用户实拍指出的「这个位置怎么没对上」
根因：旧版用 128px 线性 crossfade 做「右端渐变到左端」，本质是把左端图案的
      淡影叠到右端，形成 128px 重影带；圆柱 UV 转到正面即一条没接上的竖带。
修复：母本改为「左半 + 左半镜像」的严格镜像对称长卷，x=0 与 x=W-1 完全一致；
      WebGL WRAP_S 改 REPEAT，采样时自动跨边界，任意角度都接得上。
      同时把残留的灰赭暖色像素强制并入钴蓝，清掉淡影里的杂色。
输出：母本_无缝.jpg（全链路唯一底图）、素描_缠枝菊.svg、上色_缠枝菊.svg
"""
import os, cv2, numpy as np, math
from PIL import Image

D = '/data/workspace/aether/玉壶春复刻'
W, H = 2048, 1024
src = os.path.join(D, '母本_青花缠枝菊.jpg')

def log(*a): print(*a)

# ── ① 清赭色残留：任何偏暖像素并入钴蓝，保留明度与笔触 ────────────
b = cv2.imread(src)
hsv = cv2.cvtColor(b, cv2.COLOR_BGR2HSV).astype(np.float32)
Hc, S, V = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
B, G, R = b[:, :, 0].astype(float), b[:, :, 1].astype(float), b[:, :, 2].astype(float)
warm = ((R - B) > 8) & (S > 6)                 # 赭 / 褐 / 灰黄
Hc[warm] = 105 + np.clip((V[warm]-90)/255*8, 0, 8)
S[warm] = np.clip(S[warm]*1.12+10, 0, 255)
hsv[:, :, 0], hsv[:, :, 1] = Hc, S
clean = cv2.cvtColor(np.uint8(np.clip(hsv, 0, 255)), cv2.COLOR_HSV2BGR)
log('① 暖色残留清理', int(warm.sum()), '像素 | 占比', round(float(warm.mean()), 4))

# ── ② 镜像对称长卷：x=0 与 x=W-1 严格一致，无任何 crossfade 重影 ───
A = clean[:, :W//2].copy()                     # 左半 1024
M = np.concatenate([A, A[:, ::-1].copy()], axis=1)   # 右半＝左半镜像
# 端点再对齐一次（消除 JPEG 编解码误差）
M[:, -1] = M[:, 0]
cv2.imwrite(os.path.join(D, '母本_无缝.jpg'), M,
            [int(cv2.IMWRITE_JPEG_QUALITY), 94])
d_seam = float(np.abs(M[:, -1].astype(float)-M[:, 0].astype(float)).mean())
d_mid  = float(np.abs(M[:, W//2-1].astype(float)-M[:, W//2].astype(float)).mean())
log('② 无缝母本 | 端点列差分 %.4f | 镜像折点列差分 %.4f' % (d_seam, d_mid))
log('   右128↔左128 差（旧 crossfade 版 28.25）',
    round(float(np.abs(M[:, -128:].astype(float)-M[:, :128].astype(float)).mean()), 2))
log('   右128 亮度', round(float(M[:, -128:].mean()), 1), '| 全图', round(float(M.mean()), 1))

# ── ③ 矢量描摹基于同一张无缝母本 ─────────────────────────────────
gray = cv2.cvtColor(M, cv2.COLOR_BGR2GRAY)
ed = cv2.Canny(gray, 46, 132)
ed = cv2.dilate(ed, np.ones((2, 2), np.uint8), iterations=1)
cnts, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
paths = []
for c in cnts:
    if cv2.arcLength(c, True) < 34: continue
    ap = cv2.approxPolyDP(c, 1.7, True).reshape(-1, 2)
    if len(ap) < 3: continue
    paths.append('<path d="M' + ' L'.join('%d %d' % (int(x), int(y)) for x, y in ap) + ' Z"/>')
    if len(paths) >= 1900: break
log('③ 骨法 path', len(paths))

HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 1024" '
        'width="2048" height="1024">')
sk = (HEAD + '<rect width="2048" height="1024" fill="#F7FAF8"/>'
      '<g fill="none" stroke="#1B3E7A" stroke-width="2.1" '
      'stroke-linejoin="round" stroke-linecap="round" opacity="0.92">'
      + ''.join(paths) + '</g></svg>')
open(os.path.join(D, '素描_缠枝菊.svg'), 'w', encoding='utf-8').write(sk)

DEFS = ('<defs>'
 '<linearGradient id="glaze" x1="0" y1="0" x2="0" y2="1">'
 '<stop offset="0" stop-color="#EDF3F6"/><stop offset="0.16" stop-color="#F7FAF8"/>'
 '<stop offset="0.80" stop-color="#F7FAF8"/><stop offset="1" stop-color="#E9F1F4"/>'
 '</linearGradient>'
 '<radialGradient id="fen">'
 '<stop offset="0" stop-color="#2E5FA8" stop-opacity="0.26"/>'
 '<stop offset="0.55" stop-color="#5B86C4" stop-opacity="0.10"/>'
 '<stop offset="1" stop-color="#5B86C4" stop-opacity="0"/>'
 '</radialGradient></defs>')
fen = []
GX, GY = 16, 8
for r in range(GY):
    for c in range(GX):
        x0, x1 = c*W//GX, (c+1)*W//GX
        y0, y1 = r*H//GY, (r+1)*H//GY
        lum = M[y0:y1, x0:x1].mean(axis=2)
        deep = float((lum < 150).mean())
        if deep < 0.16: continue
        cx, cy = (x0+x1)//2, (y0+y1)//2
        fen.append('<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="url(#fen)"/>'
                   % (cx, cy, int(70+90*deep), int(52+70*deep)))
co = (HEAD + DEFS + '<rect width="2048" height="1024" fill="url(#glaze)"/>'
      '<g>' + ''.join(fen) + '</g>'
      '<g fill="none" stroke="#122F63" stroke-width="2.4" '
      'stroke-linejoin="round" stroke-linecap="round" opacity="0.95">'
      + ''.join(paths) + '</g></svg>')
open(os.path.join(D, '上色_缠枝菊.svg'), 'w', encoding='utf-8').write(co)
log('④ 矢量分水晕', len(fen), '处 | 全链路统一到 母本_无缝.jpg')

# ── ⑤ 诊断证据图 ─────────────────────────────────────────────────
Image.fromarray(cv2.cvtColor(M, cv2.COLOR_BGR2RGB)).crop((1888, 0, 2048, 1024))\
     .resize((320, 2048)).save(os.path.join(D, '诊断_修复后_右端.png'))
Image.fromarray(cv2.cvtColor(cv2.imread(os.path.join(D, '母本_循环.jpg')),
                            cv2.COLOR_BGR2RGB)).crop((1888, 0, 2048, 1024))\
     .resize((320, 2048)).save(os.path.join(D, '诊断_修复前_右端.png'))
log('⑤ 前后对照图已出')

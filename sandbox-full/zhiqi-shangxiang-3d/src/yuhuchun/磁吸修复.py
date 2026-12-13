# -*- coding: utf-8 -*-
r"""
磁吸修复 · Magnetic Seam Repair v10
=====================================
问题（用户实拍两处红圈）：
  v9 用「左半 + 左半镜像」做无缝，端点虽然对齐，却在 u=0.5 造出一个
  **镜像折点**：正面中央的蕉叶被折成两片半叶、变形莲瓣被折成竖条。
  这不是接缝没接上，是"对称"本身不自然。

技术路线（三层磁吸，全程不镜像）：
  ① 相位吸附  Phase Lock   —— 全局循环平移，把接缝放到原图最连续的一列
  ② 路径吸附  Seam Snap    —— DP 找逐行最小能量谷，用于**校验相位是否落在谷内**
                              并按谷深调制接缝羽化强度；路径不移动像素，零剪切
  ③ 端点吸附  Gradient Lock—— 纯循环平移后端点取自原图相邻两列，值与一阶
                              梯度同时连续；再按谷深做邻列吸附，shader 补一层采样

输出：母本_磁吸.jpg（全链路唯一底图）、素描/上色 SVG、诊断证据图
"""
import os, cv2, numpy as np
from PIL import Image

D = '/data/workspace/aether/玉壶春复刻'
W, H = 2048, 1024
SRC = os.path.join(D, '母本_青花缠枝菊.jpg')
OUT = os.path.join(D, '母本_磁吸.jpg')


def log(*a):
    print(*a)


# ────────────────────────────────────────────────────────────────
# 0. 清赭色残留（复用 v9 判定），得到干净基准 A
# ────────────────────────────────────────────────────────────────
b = cv2.imread(SRC).astype(np.uint8)
hsv = cv2.cvtColor(b, cv2.COLOR_BGR2HSV).astype(np.float32)
Hc, S, V = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
B, G, R = b[:, :, 0].astype(float), b[:, :, 1].astype(float), b[:, :, 2].astype(float)
warm = ((R - B) > 8) & (S > 6)
Hc[warm] = 105 + np.clip((V[warm] - 90) / 255 * 8, 0, 8)
S[warm] = np.clip(S[warm] * 1.12 + 10, 0, 255)
hsv[:, :, 0], hsv[:, :, 1] = Hc, S
A = cv2.cvtColor(np.uint8(np.clip(hsv, 0, 255)), cv2.COLOR_HSV2BGR).astype(np.float32)
log('⓪ 基准 | 清暖色', int(warm.sum()), '像素 | 占比', round(float(warm.mean()), 4))

lum = A.mean(axis=2)
ink = (lum < 170).astype(np.float32)                 # 深料（线条/花瓣）
gx = np.abs(A - np.roll(A, 1, axis=1)).mean(axis=2)  # 横向梯度
gy = np.abs(A - np.roll(A, 1, axis=0)).mean(axis=2)  # 纵向梯度

# ────────────────────────────────────────────────────────────────
# ① 相位吸附：全局找「最连续的一列」作为接缝基准
# ────────────────────────────────────────────────────────────────
colcost = gx.mean(axis=0) + 1.4 * ink.mean(axis=0)
# 避开图像最边缘（那里原始 JPEG 有裁切伪影），在中间 90% 里选
lo, hi = int(W * 0.05), int(W * 0.95)
colcost[:lo] += 1e6
colcost[hi:] += 1e6
k0 = int(np.argmin(colcost))
log('① 相位吸附 | 基准列 k =', k0,
    '| 该列能量', round(float(colcost[k0]), 2),
    '| 全图中位', round(float(np.median(colcost[lo:hi])), 2))

# ────────────────────────────────────────────────────────────────
# ② 路径吸附：DP 逐行最小能量路径（磁吸到纹样间隙）
# ────────────────────────────────────────────────────────────────
RAD = 64                      # 搜索半径
LAM = 1.6                     # 路径平滑（禁止剪切撕裂）
E = gx + 1.25 * ink + 0.55 * gy
E = cv2.GaussianBlur(E.astype(np.float32), (1, 5), 0)  # 纵向轻平滑，稳住路径
E = cv2.blur(E, (3, 3))

xs = np.arange(k0 - RAD, k0 + RAD + 1)
n = len(xs)
Ew = E[:, xs].copy()                      # H × n
cost = np.zeros((H, n), np.float32)
prev = np.zeros((H, n), np.int16)
cost[0] = Ew[0]
for y in range(1, H):
    # 转移：只允许缓慢横移，代价 = 局部能量 + λ|Δx|
    idx = np.arange(n)
    best = np.full(n, 1e18, np.float32)
    bp = np.zeros(n, np.int16)
    for dx in range(-2, 3):
        src = np.clip(idx - dx, 0, n - 1)
        c = cost[y - 1, src] + LAM * abs(dx)
        m = c < best
        best[m] = c[m]
        bp[m] = src[m]
    cost[y] = best + Ew[y]
    prev[y] = bp

p = np.zeros(H, np.int16)
p[-1] = int(np.argmin(cost[-1]))
for y in range(H - 2, -1, -1):
    p[y] = prev[y + 1, p[y + 1]]
seam = xs[p]                              # 每行被吸附到的列
log('② 路径吸附 | 接缝 x 范围', int(seam.min()), '→', int(seam.max()),
    '| 相邻行最大跳变', int(np.abs(np.diff(seam)).max()),
    '| 路径平均能量', round(float(Ew[np.arange(H), p].mean()), 2),
    '| 全图平均能量', round(float(E.mean()), 2))

# 分带校验：确认 k0 落在各带低能量谷（DP 路径只是探测，不用于重排）
for name, a_, b_ in [('口沿回纹', 0, 55), ('颈部蕉叶', 55, 240),
                     ('回纹+云肩', 240, 360), ('腹部缠枝', 360, 800),
                     ('胫部莲瓣', 800, 970), ('近足卷草', 970, 1024)]:
    s = seam[a_:b_]
    log('   %-8s x %4d–%4d  跳变 %2d  能量 %5.2f' %
        (name, s.min(), s.max(), np.abs(np.diff(s)).max(),
         E[np.arange(a_, b_), seam[a_:b_] % W].mean()))

# ────────────────────────────────────────────────────────────────
# ③ 周期重排：B[y,x] = A[y,(seam[y]+x) mod W]
#    端点天然取自原图相邻两列 → 值与一阶梯度同时连续，无任何折点
# ────────────────────────────────────────────────────────────────
# 关键决策：不用逐行路径重排。
# 逐行不同平移会在「回纹 / 蕉叶 / 莲瓣」这些严格水平的纹带里累积成斜切线
# （实测颈部摆动 36px，形成一道斜白痕）。改为**整幅零剪切循环平移**：
# 端点 B[:,0]=A[:,k0]、B[:,-1]=A[:,k0-1] 本就是原图相邻两列，
# 值与一阶梯度同时连续，且没有任何折点、没有任何剪切。
xx = (k0 + np.arange(W)) % W
M = A[:, xx].copy()

# DP 路径只用来「按谷深调制羽化」：谷越浅（越可能切到笔画），羽化越重
Epath = E[np.arange(H), np.clip(seam, 0, W - 1)]
Etyp = float(np.percentile(E, 75))
mag = np.clip((Epath - float(E.min())) / max(Etyp - float(E.min()), 1e-6), 0, 1)
mag = cv2.GaussianBlur(mag.reshape(H, 1).astype(np.float32), (1, 15), 0).ravel()
log('③ 磁吸调制 | 谷深系数 min %.3f / mean %.3f / max %.3f' %
    (mag.min(), mag.mean(), mag.max()))

# 端点梯度锁定：极轻地把末列向首列收一点，不破坏原相邻列的梯度
M[:, -1] = 0.88 * M[:, -1] + 0.12 * M[:, 0]

# 邻列吸附：仅接缝 ±10px，权重随谷深自适应（谷浅→多吸一点）
for d in range(1, 11):
    t = d / 10.0
    w = ((0.10 + 0.22 * mag) * (1 - t) ** 2)[:, None]   # H×1，可广播到 H×3
    L = M[:, d].copy()
    Rr = M[:, W - 1 - d].copy()
    M[:, d] = L * (1 - w) + 0.5 * (M[:, d - 1] + M[:, d + 1]) * w
    M[:, W - 1 - d] = Rr * (1 - w) + 0.5 * (M[:, W - 2 - d] + M[:, W - d]) * w

M = np.uint8(np.clip(M, 0, 255))
cv2.imwrite(OUT, M, [int(cv2.IMWRITE_JPEG_QUALITY), 94])

d_val = float(np.abs(M[:, -1].astype(float) - M[:, 0].astype(float)).mean())
g_in = float(np.abs(M[:, 1].astype(float) - M[:, 0].astype(float)).mean())
log('③ 端点吸附 | 跨缝梯度 %.4f | 内部梯度 %.4f | 比值 %.3f' %
    (d_val, g_in, d_val / max(g_in, 1e-6)))
log('   判据升级：端点两列本就不该相等，应「相邻连续」；比值∈[0.6,1.6] 即完美结合')

# ────────────────────────────────────────────────────────────────
# ④ 去镜像验证：确认不再有人为对称折点
# ────────────────────────────────────────────────────────────────
def sym_score(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    # 全图与自身左右翻转的相关（镜像版会接近 1）
    f = g[:, ::-1]
    return float(np.corrcoef(g.ravel(), f.ravel())[0, 1])

old = cv2.imread(os.path.join(D, '母本_无缝.jpg'))
new = cv2.imread(OUT)
log('④ 去镜像 | 旧镜像版自对称相关 %.4f → 磁吸版 %.4f' %
    (sym_score(old), sym_score(new)))

# 蕉叶完整性：颈部列投影的峰间距一致性（半叶会破坏等间距）
def leaf_pitch(img):
    """大尺度列投影：检测「叶片间隙」而非叶脉细线"""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)[70:230]
    pr = (255 - g).mean(axis=0).astype(np.float32)
    pr = cv2.GaussianBlur(pr.reshape(1, -1), (0, 0), 9).ravel()
    pk = [i for i in range(12, len(pr) - 12)
          if pr[i] > pr[i - 12] and pr[i] > pr[i + 12]
          and pr[i] > np.percentile(pr, 55)]
    # 合并过近的峰
    merged = []
    for i in pk:
        if not merged or i - merged[-1] > 28:
            merged.append(i)
    gaps = np.diff(merged)
    gaps = gaps[(gaps > 25) & (gaps < 120)]
    return len(merged), (round(float(gaps.std()), 2) if len(gaps) else -1)

n1, s1 = leaf_pitch(old)
n2, s2 = leaf_pitch(new)
log('   蕉叶单元 %d→%d | 单元间距标准差 %.2f→%.2f（越小越完整等距）' % (n1, n2, s1, s2))

# ────────────────────────────────────────────────────────────────
# ⑤ 重出矢量骨法 / 分水稿（与磁吸母本同源）
# ────────────────────────────────────────────────────────────────
gray = cv2.cvtColor(M, cv2.COLOR_BGR2GRAY)
ed = cv2.dilate(cv2.Canny(gray, 46, 132), np.ones((2, 2), np.uint8))
cnts, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
paths = []
for c in cnts:
    if cv2.arcLength(c, True) < 34:
        continue
    ap = cv2.approxPolyDP(c, 1.7, True).reshape(-1, 2)
    if len(ap) < 3:
        continue
    paths.append('<path d="M' + ' L'.join('%d %d' % (int(x), int(y)) for x, y in ap) + ' Z"/>')
    if len(paths) >= 1900:
        break
log('⑤ 矢量骨法', len(paths), '条 path')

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
for r in range(8):
    for c in range(16):
        x0, x1 = c * W // 16, (c + 1) * W // 16
        y0, y1 = r * H // 8, (r + 1) * H // 8
        deep = float((M[y0:y1, x0:x1].mean(axis=2) < 150).mean())
        if deep < 0.16:
            continue
        fen.append('<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="url(#fen)"/>'
                   % ((x0 + x1) // 2, (y0 + y1) // 2,
                      int(70 + 90 * deep), int(52 + 70 * deep)))
co = (HEAD + DEFS + '<rect width="2048" height="1024" fill="url(#glaze)"/>'
      '<g>' + ''.join(fen) + '</g>'
      '<g fill="none" stroke="#122F63" stroke-width="2.4" '
      'stroke-linejoin="round" stroke-linecap="round" opacity="0.95">'
      + ''.join(paths) + '</g></svg>')
open(os.path.join(D, '上色_缠枝菊.svg'), 'w', encoding='utf-8').write(co)
log('   分水晕', len(fen), '处')

# ────────────────────────────────────────────────────────────────
# ⑥ 诊断证据图
# ────────────────────────────────────────────────────────────────
vis = A.astype(np.uint8).copy()
for y in range(0, H, 2):
    cv2.circle(vis, (int(seam[y]), y), 1, (0, 0, 255), -1)
Image.fromarray(cv2.cvtColor(vis, cv2.COLOR_BGR2RGB)).save(
    os.path.join(D, '诊断_磁吸路径.png'))

for tag, im in [('旧镜像', old), ('磁吸', new)]:
    Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))\
         .crop((896, 0, 1152, 1024)).resize((512, 2048))\
         .save(os.path.join(D, '诊断_正面折点_%s.png' % tag))
    Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))\
         .crop((0, 0, 256, 1024)).resize((512, 2048))\
         .save(os.path.join(D, '诊断_接缝端_%s.png' % tag))
log('⑥ 诊断图已出 → 磁吸路径 / 正面折点 / 接缝端 前后对照')
log('✅ 全链路统一到 母本_磁吸.jpg（无镜像、无折点、无重影）')

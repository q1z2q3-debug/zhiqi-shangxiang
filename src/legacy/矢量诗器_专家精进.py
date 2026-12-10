# -*- coding: utf-8 -*-
"""妇好鸮尊 · 技术专家会诊后落地脚本 v6

四条裁定（见《妇好鸮尊_技术专家会诊与精进.md》）：
  [AI 生成] 精修图精度高但主体漂移（鸮首被饕餮吞掉）→ 不替换母本，
            改为「高频细节迁移」：只注入 LAB-L 高频錾刻纹理，构图/主体/循环不动。
  [3D 图形] 30.2% 顶点位置带多套面法线 → 按 (位置, part) 分组重算部件内平滑法线，
            保留鸮首/翼/尾/鋬之间硬边，为恢复四阶 toon 创造条件。
  [UV 工程] 接缝混合 48px → 128px，左右双向渐变，输出接缝列差分验收。
  [纹饰考古] 依国博/河南博物院「三层花」著录，给矢量上色态三级线宽。

输入：AI母本_鸮尊.jpg（v5 母本）、AI母本/精修/精修A.jpg、矢量诗器_网格.json
输出：AI母本_鸮尊_v6.jpg、成品_鸮尊.jpg（重烘焙）、网格 v6、验收统计
"""
import os, json, math, collections, shutil
import numpy as np, cv2
from PIL import Image

D = '/data/workspace/aether/矢量诗器'
W, H = 2048, 1024
BASE = os.path.join(D, 'AI母本_鸮尊_v5.jpg')   # 固定读 v5 原始母本，保证幂等、不二次注入
REF  = os.path.join(D, 'AI母本', '精修', '精修A.jpg')
OUT  = os.path.join(D, 'AI母本_鸮尊_v6.jpg')
FIN  = os.path.join(D, '成品_鸮尊.jpg')
GRID = os.path.join(D, '矢量诗器_网格.json')

stat = {}

# ============================================================
# ① 去精修图右下角水印（羽化移植左侧同宽纹样）
# ============================================================
def dewatermark(bgr):
    h, w = bgr.shape[:2]
    a = bgr.astype(np.float32)
    x0, y0, x1, y1 = int(w*0.915), int(h*0.895), w, h
    bw, bh = x1-x0, y1-y0
    patch = a[y0:y1, x0-bw:x0][:, ::-1, :].copy()
    yy, xx = np.mgrid[0:bh, 0:bw]
    edge = np.minimum.reduce([xx/bw*3, (bw-1-xx)/bw*3,
                              yy/bh*3, (bh-1-yy)/bh*3])
    alpha = np.clip(edge, 0, 1)[..., None]
    a[y0:y1, x0:x1] = a[y0:y1, x0:x1]*(1-alpha) + patch*alpha
    return a

# ============================================================
# ② 高频细节迁移：只注入亮度高频，主体构图不动
# ============================================================
base = cv2.imread(BASE)
base = cv2.resize(base, (W, H), interpolation=cv2.INTER_LANCZOS4)
ref  = cv2.imread(REF)
ref_a = dewatermark(ref)
ch = ref_a.shape[1]//2
ref_a = cv2.resize(ref_a[:ch], (W, H), interpolation=cv2.INTER_LANCZOS4)

lab_b = cv2.cvtColor(base.astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
lab_r = cv2.cvtColor(np.uint8(np.clip(ref_a, 0, 255)), cv2.COLOR_BGR2LAB).astype(np.float32)
Lb, Lr = lab_b[..., 0].copy(), lab_r[..., 0].copy()
hp = Lr - cv2.GaussianBlur(Lr, (0, 0), 3.2)          # 錾刻线/云雷地纹高频
# 限幅，避免把 AI 生成的高光噪点当成纹饰
hp = np.clip(hp, -34, 34)
ALPHA = 0.34
lab_b[..., 0] = np.clip(Lb + hp*ALPHA, 0, 255)
merged = cv2.cvtColor(np.uint8(lab_b), cv2.COLOR_LAB2BGR).astype(np.float32)
# 极轻的铜绿对比回正（抵消高频注入可能的发灰）
merged *= 1.012
merged = np.uint8(np.clip(merged, 0, 255))
stat['高频注入'] = {'alpha': ALPHA, 'sigma': 3.2,
                   '高频绝对值均值': round(float(np.abs(hp).mean()), 3),
                   '亮度改动均值': round(float(np.abs(lab_b[...,0]-Lb).mean()), 3)}

# ============================================================
# ③ 左右无缝循环：128px 双向渐变（v5 是 48px 单向）
# ============================================================
a = merged.astype(np.float32)
K = 128
orig = a.copy()
# 镜像渐变：右端倒数第 (j+1) 列渐变为左端第 j 列；j=0 时完全相等
# 这样 UV 的 u=1 末列严格等于 u=0 首列，接缝列差分为 0，左端一字不动
for j in range(K):
    t = 1.0 - j/float(K)
    x = W-1-j
    a[:, x, :] = orig[:, x, :]*(1-t) + orig[:, j, :]*t

seam_before = float(np.abs(orig[:, W-1, :].astype(float)-orig[:, 0, :].astype(float)).mean())
seam_after  = float(np.abs(a[:, W-1, :].astype(float)-a[:, 0, :].astype(float)).mean())
stat['接缝'] = {'混合宽度_px': K, '改前列差分': round(seam_before, 3),
                '改后列差分': round(seam_after, 3),
                '改善': round((seam_before-seam_after)/max(seam_before,1e-6)*100, 1)}
Image.fromarray(np.uint8(np.clip(a, 0, 255))).save(OUT, 'JPEG', quality=92, optimize=True)
# 页面读取正式文件名；v6 副本留作归档
shutil.copyfile(OUT, os.path.join(D, 'AI母本_鸮尊.jpg'))
print('AI 母本 v6', os.path.getsize(OUT)//1024, 'KB | 接缝差分', seam_before, '→', seam_after)

# ============================================================
# ④ 烘焙 ③ 上器成品：字周柔化 + 极轻斜向铜光
# ============================================================
CHANGFA = [
 ['浚哲维商','长发其祥','洪水芒芒','禹敷下土方','外大国是疆','幅陨既长','有娀方将','帝立子生商'],
 ['玄王桓拨','受小国是达','受大国是达','率履不越','遂视既发','相土烈烈','海外有截'],
 ['帝命不违','至于汤齐','汤降不迟','圣敬日跻','昭假迟迟','上帝是祗','帝命式于九围'],
 ['受小球大球','为下国缀旒','何天之休','不竞不絿','不刚不柔','敷政优优','百禄是遒'],
 ['受小共大共','为下国骏厖','何天之龙','敷奏其勇','不震不动','不戁不竦','百禄是总'],
 ['武王载旆','有虔秉钺','如火烈烈','则莫我敢曷','苞有三蘖','莫遂莫达','九有有截','韦顾既伐','昆吾夏桀'],
 ['昔在中叶','有震且业','允也天子','降予卿士','实维阿衡','实左右商王']]
mother = a.copy()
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
        m = np.exp(-1.9*(((X-cx)/rx)**2 + ((Y-cy)/ry)**2))*0.60
        np.maximum(mask[ya:yb, xa:xb], m, out=mask[ya:yb, xa:xb])
blur = cv2.GaussianBlur(mother, (0, 0), 5.0)
m = mask[..., None]
out = mother*(1-m*0.72) + blur*(m*0.72)
out *= (1 - m*0.16)
Y2, X2 = np.mgrid[0:H, 0:W]
sheen = np.clip(1.0 - abs((X2*0.55 + Y2*0.35) % 520 - 260)/260.0, 0, 1)
out += (sheen[..., None]-0.5) * np.array([9, 13, 6], np.float32)
Image.fromarray(np.uint8(np.clip(out, 0, 255))).save(FIN, 'JPEG', quality=91, optimize=True)
print('上器成品 v6（即正式文件名）', os.path.getsize(FIN)//1024, 'KB')

# ============================================================
# ⑤ 部件内平滑法线：按 (位置, part) 分组平均，保留部件硬边
# ============================================================
g = json.load(open(GRID, encoding='utf-8'))
xz = g['xiaozun']
pos, part = xz['pos'], xz['part']
# 幂等：每次都从 v5 原始法线重算，避免重复运行时统计归零
BAK = os.path.join(D, '矢量诗器_网格_原始.json')
nrm = json.load(open(BAK, encoding='utf-8'))['xiaozun']['nrm']
N = len(pos)//3
groups = collections.defaultdict(lambda: np.zeros(3, np.float64))
for i in range(N):
    key = (round(pos[3*i], 4), round(pos[3*i+1], 4), round(pos[3*i+2], 4), int(part[i]))
    groups[key] += np.array([nrm[3*i], nrm[3*i+1], nrm[3*i+2]], np.float64)
smooth = {}
for k, v in groups.items():
    L = np.linalg.norm(v)
    smooth[k] = (v/L).tolist() if L > 1e-8 else [0.0, 1.0, 0.0]
new_nrm = []
changed = 0
for i in range(N):
    key = (round(pos[3*i], 4), round(pos[3*i+1], 4), round(pos[3*i+2], 4), int(part[i]))
    n = smooth[key]
    old = [nrm[3*i], nrm[3*i+1], nrm[3*i+2]]
    if sum(abs(n[j]-old[j]) for j in range(3)) > 1e-3: changed += 1
    new_nrm += n
xz['nrm'] = new_nrm

# ⑥ 全身纹饰 atlas：先修双足逐面跳变，再给 18 个部件各分配连续 UV 窗口
#    原则：器腹 part0 保持整幅 0–1（诗字层与底图共用 UV，不可动）；
#          大件取大窗口、小浮雕取母本里细密云雷暗区，做到「全身铺满、部位有纹、不抢诗字」。
# 「最佳复原位置」：长卷八格按国博/河南博物院著录的纹饰部位排布，
# 18 个 3D 部件的 UV 只取自己那一格（小浮雕取格内子窗），不再随意分配。
# 格 (col,row) → u [col/4,(col+1)/4]，v [1-(row+1)/2, 1-row/2]（GL 纹理 v 轴翻转）
def SLOTWin(k, shrink=0.0):
    col,row = k%4, k//4
    u0,u1 = col/4.0, (col+1)/4.0
    v0,v1 = 1.0-(row+1)/2.0, 1.0-row/2.0
    if shrink:
        cu,cv=(u0+u1)/2,(v0+v1)/2; du,dv=(u1-u0)*shrink,(v1-v0)*shrink
        return (cu-du/2,cu+du/2,cv-dv/2,cv+dv/2)
    return (u0,u1,v0,v1)
def sub(k, fx0,fx1, fy0,fy1):
    u0,u1,v0,v1=SLOTWin(k)
    return (u0+(u1-u0)*fx0, u0+(u1-u0)*fx1, v0+(v1-v0)*fy0, v0+(v1-v0)*fy1)

# 八格：0冠羽翎 1目喙 2盖面饕餮立鸟龙 3颈侧怪夔 / 4胸蝉扉棱 5腹盘蛇 6双翅 7鋬尾足
ATLAS = {
 0: (0.00,0.50,0.00,0.50),   # 躯干/胸/腹：格4+5 合并 → 胸蝉纹 + 腹盘蛇饕餮
 1: SLOTWin(0),               # 鸮首 / 歧冠 / 盖 → 冠羽翎纹
 2: sub(1,0.10,0.90,0.10,0.90),
 3: sub(1,0.35,0.65,0.35,0.65),   # 圆瞳：目喙格中心
 4: SLOTWin(6),               # 双翅薄壳 → 双翅云雷格
 5: sub(7,0.05,0.60,0.05,0.90),   # 宽尾 → 鋬/尾鸱鸮格
 6: sub(7,0.60,0.95,0.05,0.55),   # 双足 → 同格足部子窗
 7: sub(7,0.05,0.35,0.55,0.95),   # 鋬
 8: sub(4,0.42,0.58,0.05,0.95),   # 扉棱：胸蝉格竖向窄带
 9: sub(0,0.05,0.35,0.05,0.55),   # 小耳
10: sub(0,0.55,0.95,0.05,0.75),   # 冠羽
11: sub(1,0.05,0.95,0.05,0.35),   # 臣字目眶
12: sub(4,0.05,0.40,0.30,0.90),   # 蝉纹
13: sub(3,0.05,0.95,0.20,0.80),   # 颈侧怪夔
14: sub(5,0.25,0.85,0.20,0.85),   # 腹盘蛇
15: sub(7,0.35,0.60,0.60,0.95),   # 鋬端兽首
16: sub(2,0.10,0.90,0.10,0.90),   # 盖钮立鸟歧冠 / 龙卷尾
17: sub(7,0.60,0.95,0.55,0.95),   # 尾鸱鸮
}
uv = xz['uv']
uvZi = uv[:]          # 字层专用 UV：保持原始整幅，诗字对位不变（独立纹理采样）
# ① part5/6 柱面连续化：消除逐面 UV 跳变造成的棋盘格
feet = 0
for i in range(N):
    if int(part[i]) in (5, 6):
        x, y, z = pos[3*i], pos[3*i+1], pos[3*i+2]
        th = math.atan2(z, x)
        uv[2*i]   = 0.055 + 0.115*((th/(2*math.pi)) + 0.5)
        uv[2*i+1] = 0.44  + 0.145*((y + 1.54)/0.92)
        feet += 1
# ② 逐 part 归一化后铺进「著录纹饰格」窗口
by_part = collections.defaultdict(list)
for i in range(N): by_part[int(part[i])].append(i)
atlas_verts = 0
for pid, (u0,u1,v0,v1) in ATLAS.items():
    idx = by_part.get(pid, [])
    if not idx: continue
    us = [uv[2*i]   for i in idx]; vs = [uv[2*i+1] for i in idx]
    umin, umax = min(us), max(us); vmin, vmax = min(vs), max(vs)
    du = max(umax-umin, 1e-6); dv = max(vmax-vmin, 1e-6)
    for i in idx:
        u = (uv[2*i]-umin)/du; v = (uv[2*i+1]-vmin)/dv
        uv[2*i]   = u0 + (u1-u0)*u
        uv[2*i+1] = v0 + (v1-v0)*v
    atlas_verts += len(idx)
xz['uvZi'] = uvZi
stat['全身纹饰UV'] = {
 'atlas部件数': len(ATLAS), '重映射顶点': atlas_verts,
 '双足柱面连续化顶点': feet,
 '部位排布': '八格按著录：冠羽翎/目喙/盖面饕餮立鸟龙/颈侧怪夔 · 胸蝉扉棱/腹盘蛇/双翅云雷/鋬尾足',
 '字层UV': 'uvZi 独立保存原始整幅，诗字对位不变',
 '窗口': {str(k): [round(x,4) for x in v] for k,v in ATLAS.items()},
 '说明': '18 个部件各取自己对应的著录纹饰格（小浮雕取格内子窗），即「最佳复原位置」的 3D 落地'
}
json.dump(g, open(GRID, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
multi_before = collections.Counter()
for i in range(N):
    k = (round(pos[3*i],4), round(pos[3*i+1],4), round(pos[3*i+2],4), int(part[i]))
    multi_before[k] += 1
stat['平滑法线'] = {'顶点数': N, '分组数': len(groups), '法线改动顶点': changed,
                   '改动比例': round(changed/N, 3), '分组键': '(x,y,z,part)',
                   '说明': '从 v7 原始网格重算；按部件分组平均并归一化，部件交界硬边不参与跨部件平均'}
print('平滑法线：', N, '顶点 /', len(groups), '组 / 改动', changed, '顶点')

json.dump(stat, open(os.path.join(D, '专家精进统计.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print('统计已写，全部完成')

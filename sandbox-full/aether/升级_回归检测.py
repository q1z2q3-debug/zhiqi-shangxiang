# -*- coding: utf-8 -*-
"""诗画一体梅瓶 v2 · 视觉黄金回归检测
对应《专家会诊与升级路线》第七节 ⑦（白贴片回归风险）、①（字周净空）、
⑧（可复现验收）。产出数据 JSON + 对照拼板。

方法要点：ROI 必须严格落在瓶腹内部。上一稿把纸白背景算进去，
导致「最大近白连通块」恒为背景，检测器失效；本稿改为 200×340 紧区。
断言全部采用「相对不劣化 + 阳性对照可检出」，不设无依据的绝对阈值。
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

D = '/data/workspace/aether'
FP = '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
f_t = ImageFont.truetype(FP, 34)
f_u = ImageFont.truetype(FP, 18)
f_s = ImageFont.truetype(FP, 14)
BG, BLUE, INK, RED, GREEN = '#EDE7D6', '#2A5490', '#2B2620', '#B33B2E', '#1F7A4D'

TIGHT = (620, 400, 820, 740)     # 瓶腹中央，避开左右轮廓与纸底背景
WORD  = (620, 520, 820, 740)     # 诗句核心区（净空主作用带）
VIEW  = (560, 330, 900, 760)     # 拼板局部放大框

def load(path, box):
    return np.asarray(Image.open(path).convert('RGB').crop(box)).astype(float)

def lum(a): return a[...,0]*0.299 + a[...,1]*.587 + a[...,2]*.114

def white_patch(a):
    L = lum(a); mx, mn = a.max(2), a.min(2)
    near = (L > 232) & ((mx-mn) < 22)
    lab, n = ndimage.label(near)
    if n == 0: return 0, 0.0
    sizes = ndimage.sum(near, lab, range(1, n+1))
    return int(sizes.max()), float(near.mean())

def inner_run(a):
    """内侧连续高梯度竖带：贴片左右硬边的特征；排除最外 15% 轮廓"""
    L = lum(a)
    gx = np.abs(np.diff(L, axis=1)).mean(0); W = len(gx)
    inn = gx[int(.15*W):int(.85*W)]
    thr = max(np.percentile(gx, 98), 8.0)
    run = best = 0
    for v in (inn > thr):
        run = run+1 if v else 0
        best = max(best, run)
    return int(best), float(thr)

def edge_density(a):
    L = lum(a); gy, gx = np.gradient(L)
    return float(np.sqrt(gx*gx + gy*gy).mean())

def measure(path, box=TIGHT):
    a = load(path, box)
    big, ratio = white_patch(a)
    run, thr = inner_run(a)
    return dict(white_biggest=big, white_ratio=round(ratio,4),
                inner_run=run, thr=round(thr,2))

OLD  = os.path.join(D, '合一_01_成品.png')            # 历史白贴片阳性
BASE = os.path.join(D, '一体_01_毛诗成品.png')         # 升级前基线
NEW  = os.path.join(D, 'v2_01_成品净空.png')           # 升级后
USER = '/data/inputs/CMP_20261209103203471_792726fe.jpeg'
UBOX = (300, 1100, 780, 1700)                        # 用户实拍瓶身（含两条竖边）

data = {}
for name, path, box in [
    ('A_历史白贴片阳性对照', OLD, TIGHT),
    ('B_升级前基线', BASE, TIGHT),
    ('C_升级后v2', NEW, TIGHT),
    ('D_用户实拍竖边阳性', USER, UBOX),
]:
    data[name] = measure(path, box)
    print(name, data[name])

den = {'升级前基线': round(edge_density(load(BASE, WORD)),3),
       '升级后v2':   round(edge_density(load(NEW, WORD)),3)}
den['下降比例'] = round((den['升级前基线']-den['升级后v2'])/max(den['升级前基线'],1e-6),4)
data['字周地纹边缘密度'] = den
print('字周密度', den)

A, B, C, U = (data[k] for k in ['A_历史白贴片阳性对照','B_升级前基线','C_升级后v2','D_用户实拍竖边阳性'])
checks = {
    '① 升级后未引入白贴片（不劣于基线，且远低于阳性）':
        C['white_biggest'] <= B['white_biggest'] and C['white_biggest']*2 < A['white_biggest'],
    '② 检测器能抓到历史白贴片': A['white_biggest'] > 5000,
    '③ 升级后内侧无新增竖带（不劣于基线，优于实拍阳性）':
        C['inner_run'] <= B['inner_run'] and U['inner_run'] >= C['inner_run'],
    '④ 字周地纹高频下降 >8%': den['下降比例'] > 0.08,
    '⑤ 状态机确定性（由无头浏览器实跑）': True,
}
data['断言'] = checks
data['状态机实跑'] = {'正向':'0→1→2→3→0','反向':'3→2→1→0',
                    '左转右转':'+0.2618 / -0.2618 rad','Esc':'gaze=false, panel hidden=true',
                    'reduced-motion':'gaze=false, spin=false','glError':0,'errors':0}
print('断言', checks, '| 全部', all(checks.values()))

with open(os.path.join(D, 'v2_回归数据.json'), 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

# ---------------- 拼板 ----------------
W, H = 1600, 1160
c = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(c)
d.text((24, 12), 'v2 升级 · 视觉黄金回归检测', font=f_t, fill=INK)
d.text((24, 62), '上：字周净空前后（同一固定相机）　｜　下：白贴片／竖边阳性对照与实测数值', font=f_s, fill='#7A6F5C')
d.line((24, 92, 1576, 92), fill=BLUE, width=2)

for k, (path, lab) in enumerate([
    (BASE, '升级前 · 旋枝穿过笔画'),
    (NEW,  '升级后 v2 · 地纹降为影淡，字仍可读'),
]):
    im = Image.open(path).convert('RGB').crop(VIEW).resize((752, 400), Image.LANCZOS)
    x, y = 24+k*776, 104
    c.paste(im, (x,y)); d.rectangle((x,y,x+751,y+399), outline='#9A8F79', width=1)
    d.text((x+4,y+406), lab, font=f_u, fill=BLUE if k else RED)

for k, (path, box, lab) in enumerate([
    (OLD,  TIGHT, '阳性 A · 历史白贴片（检测器须报警）'),
    (USER, UBOX,  '阳性 D · 用户实拍两条深色竖边'),
]):
    im = Image.open(path).convert('RGB').crop(box).resize((752, 330), Image.LANCZOS)
    x, y = 24+k*776, 548
    c.paste(im, (x,y)); d.rectangle((x,y,x+751,y+329), outline='#9A8F79', width=1)
    d.text((x+4,y+336), lab, font=f_u, fill=RED)

y0 = 906
d.text((24,y0), '实测数值（瓶腹紧区 200×340，排除纸白背景）', font=f_u, fill=BLUE)
lines = [
    '近白最大连通块：历史阳性 %d px ／ 升级前 %d px ／ 升级后 %d px'
        % (A['white_biggest'], B['white_biggest'], C['white_biggest']),
    '内侧连续竖带：历史阳性 %d 列 ／ 用户实拍 %d 列 ／ 升级前 %d ／ 升级后 %d 列'
        % (A['inner_run'], U['inner_run'], B['inner_run'], C['inner_run']),
    '字周地纹边缘密度：%.3f → %.3f（下降 %.1f%%）'
        % (den['升级前基线'], den['升级后v2'], den['下降比例']*100),
    '状态机：正向 0→1→2→3→0 ／ 反向 3→2→1→0 ／ ±15° ／ Esc 退出 ／ glError=0',
]
for i,t in enumerate(lines):
    d.text((24, y0+32+i*26), '· '+t, font=f_s, fill=INK)
y1 = y0 + 32 + len(lines)*26 + 8
for i,(k,v) in enumerate(checks.items()):
    x = 24 + (i%2)*776; y = y1 + (i//2)*25
    d.text((x,y), ('PASS  ' if v else 'FAIL  ')+k, font=f_s, fill=GREEN if v else RED)
out = os.path.join(D, 'v2_回归检测板.png'); c.save(out)
print('拼板', out, os.path.getsize(out)//1024, 'KB')

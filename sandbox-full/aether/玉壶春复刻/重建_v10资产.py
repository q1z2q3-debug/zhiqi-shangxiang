# -*- coding: utf-8 -*-
"""重建 v10 观感版资产（v11 曾覆盖同名文件）：旧器形网格 + 矢量稿"""
import os, math, json, cv2, numpy as np
D = os.path.dirname(os.path.abspath(__file__))

# v10 旧 PROFILE（20 点，短颈鼓腹，腹最宽 f=0.454）
PROFILE = [
 [-2.34, 0.60], [-2.28, 0.68], [-2.18, 0.58], [-2.02, 0.58],
 [-1.75, 0.80], [-1.40, 1.08], [-1.00, 1.33], [-0.65, 1.46],
 [-0.35, 1.44], [-0.05, 1.34], [ 0.18, 1.14], [ 0.35, 0.88],
 [ 0.48, 0.62], [ 0.56, 0.46], [ 0.75, 0.40], [ 0.95, 0.38],
 [ 1.15, 0.39], [ 1.28, 0.42], [ 1.34, 0.51], [ 1.38, 0.60],
]
SEG = 48
cum = [0.0]
for i in range(1, len(PROFILE)):
    dy = PROFILE[i][0] - PROFILE[i-1][0]
    dr = PROFILE[i][1] - PROFILE[i-1][1]
    cum.append(cum[-1] + math.hypot(dy, dr))
TOT = cum[-1]

def R_at(y):
    if y <= PROFILE[0][0]: return PROFILE[0][1]
    if y >= PROFILE[-1][0]: return PROFILE[-1][1]
    for a, b in zip(PROFILE, PROFILE[1:]):
        if a[0] <= y <= b[0]:
            t = (y-a[0])/(b[0]-a[0])
            return a[1]+(b[1]-a[1])*t
    return 1.0

M = {'pos': [], 'nrm': [], 'uv': [], 'part': [], 'verts': 0, 'faces': 0}
VN = 0
for j, (aa, bb) in enumerate(zip(PROFILE, PROFILE[1:])):
    y0, y1 = aa[0], bb[0]
    v0, v1 = cum[j]/TOT, cum[j+1]/TOT
    for i in range(SEG):
        t0, t1 = 2*math.pi*i/SEG, 2*math.pi*(i+1)/SEG
        u0, u1 = i/SEG, (i+1)/SEG
        def P(t, y): return (R_at(y)*math.sin(t), y, R_at(y)*math.cos(t))
        p00, p10, p11, p01 = P(t0, y0), P(t1, y0), P(t1, y1), P(t0, y1)
        for px, pu in [(p00,(u0,v0)),(p10,(u1,v0)),(p11,(u1,v1)),
                       (p00,(u0,v0)),(p11,(u1,v1)),(p01,(u0,v1))]:
            n = [px[0], 0.0, px[2]]
            L = math.sqrt(n[0]**2+n[2]**2) or 1.0
            n = [n[0]/L, 0.45, n[2]/L]
            L2 = math.sqrt(sum(x*x for x in n)) or 1.0
            n = [x/L2 for x in n]
            M['pos'].extend(px); M['nrm'].extend(n)
            M['uv'].extend(pu); M['part'].append(0); VN += 1
M['verts'] = VN; M['faces'] = VN//3
json.dump({'meiping': M}, open(D+'/玉壶春_网格_v10.json','w'))
pos = np.array(M['pos']).reshape(-1,3)
r = np.sqrt(pos[:,0]**2+pos[:,2]**2)
ym = pos[r.argmax(),1]
f = (1.38-ym)/3.72
print('v10 网格', VN, '顶点 | 最大半径 %.4f' % r.max(),
      '| 腹最宽 f %.3f | H/宽 %.3f' % (f, 3.72/(2*r.max())))

L = ['# v10 观感版 · 旧器形', 'o 玉壶春瓶_v10.obj']
for i in range(0,len(M['pos']),3): L.append('v %.5f %.5f %.5f'%tuple(M['pos'][i:i+3]))
for i in range(0,len(M['nrm']),3): L.append('vn %.4f %.4f %.4f'%tuple(M['nrm'][i:i+3]))
for i in range(0,len(M['uv']),2): L.append('vt %.5f %.5f'%tuple(M['uv'][i:i+2]))
open(D+'/玉壶春瓶_v10.obj','w').write('\n'.join(L)+'\n')

# v10 母本 → 素描 / 上色矢量稿（环面矢量化：接缝在参数域里消失）
import sys as _sys
_sys.path.insert(0, D)
from 环面矢量化 import build as _toroid_build, PAL_V10 as _PAL_V10
_img = cv2.imread(D+'/母本_磁吸.jpg')
_st = _toroid_build(_img, D+'/素描_v10.svg', D+'/上色_v10.svg', _PAL_V10)
print('v10 矢量稿', _st['输出path'], '条 path |', _st['分水晕'], '处分水晕',
      '| 环面焊接', _st['端点焊接对数'], '对 | 残差', _st['端点配对残差px'], 'px')
print('✅ v10 资产重建完成')

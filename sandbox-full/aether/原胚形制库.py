# -*- coding: utf-8 -*-
r"""
原胚形制库 · 九器同胚
=====================
用户：「除了玉壶春瓶之外，还有其他形制的（器），你都把原胚 3D 做出来」

本库把项目里出现过的**除玉壶春以外**的全部形制，统一做成「原胚」：
  · 原胚 = 素坯白模，**零纹饰、零上色、零字层**，只有结构分色与结构线
  · 统一口径：同一套 lathe / 正 n 棱横截面 / 累积弧长 UV / 6 段 part 分色
  · 妇好鸮尊属非旋转体、带附件，直接复用既有 18 部件网格（项目内资产）

形制清单（全部取证于本仓库既有报告与网格资产）：

  #  名称        类别        关键参数
  1  梅瓶        圆·旋转体   小口短颈丰肩，f_max 0.32
  2  胆瓶        圆·旋转体   细长颈垂腹，f_max 0.70
  3  天球瓶      圆·旋转体   直口长颈大圆腹，f_max 0.52
  4  蒜头瓶      圆·旋转体   口部蒜头凸起 + 细颈
  5  葫芦瓶      圆·多峰     双鼓收腰（峰 0.22 / 0.62）
  6  四方瓶      正四棱      n=4，横截面正四边形
  7  六方瓶      正六棱      n=6，f_max 0.52
  8  八方梅瓶    正八棱      n=8，f_max 0.32
  9  妇好鸮尊    拼体·带附件  18 部件，非 lathe

产出：
  原胚_形制/原胚_合并.bin     交错 Float32：pos3 / nrm3 / uv2 / part1
  原胚_形制/原胚_形制.json   每个形制的 first/count/meta
  原胚_形制/*.obj             九个可进 Blender 的 OBJ（带 vn/vt/g part_N）
  原胚_形制/原胚_验收.json   确定性验收数据
"""
import os, math, json, struct
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '原胚_形制')
os.makedirs(OUT, exist_ok=True)

SEG = 24          # 4 / 6 / 8 的最小公倍数，棱正好落在段边界
Y_TOP, Y_BOT = 1.38, -2.34
HM = Y_TOP - Y_BOT
ROWS = 48         # 母线采样行，足够表达葫芦双鼓与肩折

# ── 母线控制点：(f=自口沿向下的归一化高度, r=相对 HM 的半径) ──
PROFILES = {
 '梅瓶':      [(0,.100),(.035,.105),(.12,.112),(.20,.255),(.32,.340),(.50,.305),(.70,.225),(.88,.165),(.96,.155),(1,.190)],
 '胆瓶':      [(0,.088),(.05,.090),(.30,.095),(.42,.112),(.55,.180),(.70,.262),(.84,.235),(.95,.175),(1,.168)],
 '天球瓶':    [(0,.085),(.04,.088),(.26,.098),(.33,.155),(.44,.315),(.56,.360),(.70,.340),(.86,.245),(.96,.200),(1,.205)],
 '蒜头瓶':    [(0,.145),(.035,.172),(.075,.135),(.105,.092),(.32,.092),(.44,.125),(.60,.235),(.74,.282),(.89,.225),(.96,.170),(1,.175)],
 '葫芦瓶':    [(0,.088),(.06,.120),(.16,.185),(.225,.205),(.30,.150),(.355,.102),(.44,.140),(.56,.270),(.635,.305),(.76,.265),(.89,.185),(.96,.150),(1,.180)],
 '六方瓶':    [(0,.115),(.05,.118),(.28,.125),(.40,.205),(.52,.320),(.68,.295),(.84,.205),(.95,.170),(1,.205)],
}
# 棱角形制复用对应圆瓶母线
PROFILES['四方瓶']   = PROFILES['梅瓶']
PROFILES['八方梅瓶'] = PROFILES['梅瓶']

FORMS = [
 dict(id='meiping',   name='梅瓶',     short='梅', prof='梅瓶',   n=0, hw=1.850, cat='圆 · 旋转体',
      note='小口、短颈、丰肩、敛腹、圈足。项目里诗画一体与四幅游目法的原器。', src='梅瓶_模型.obj / 矢量诗器_网格.json'),
 dict(id='danping',   name='胆瓶',     short='胆', prof='胆瓶',   n=0, hw=2.100, cat='圆 · 旋转体',
      note='细长颈、垂腹，腹最宽偏下如悬胆。见于梅瓶系列实验报告的形制比对。', src='形制比对'),
 dict(id='tianqiu',   name='天球瓶',   short='球', prof='天球瓶', n=0, hw=1.750, cat='圆 · 旋转体',
      note='直口、长颈、大圆腹如天球。见于青花图文瓶与满地协同报告的形制比对。', src='形制比对'),
 dict(id='suantou',   name='蒜头瓶',   short='蒜', prof='蒜头瓶', n=0, hw=2.000, cat='圆 · 旋转体',
      note='口部作蒜头状凸起，下接细长颈。V13 多峰判型器把它列为需区分的形制。', src='adapt_v13.py / build_v13.py'),
 dict(id='hulu',      name='葫芦瓶',   short='葫', prof='葫芦瓶', n=0, hw=2.051, cat='圆 · 多峰',
      note='上下双鼓、中段收腰。V13 实测峰位 0.277 / 0.638，旧单峰判型器曾把它误判为玉壶春。', src='V13_突破升级报告.md'),
 dict(id='sifang',    name='四方瓶',   short='四', prof='梅瓶',   n=4, hw=1.900, cat='正四棱',
      note='横截面正四边形，每面恒定法线。项目复杂度评估把「四方 / 琮式 / 棱口」列为圆瓶近似的结构性失效项。', src='复杂度评估.md'),
 dict(id='liufang',   name='六方瓶',   short='六', prof='六方瓶', n=6, hw=2.043, cat='正六棱',
      note='横截面正六边形，实测 f_max 0.520、H/宽 2.043；棱面半径高估 13.40%。', src='棱角网格_n6.json / 六方瓶_突破版3D.html'),
 dict(id='bafang',    name='八方梅瓶', short='八', prof='梅瓶',   n=8, hw=2.110, cat='正八棱',
      note='横截面正八边形，实测 f_max 0.320、H/宽 2.110；棱面半径高估 7.61%。', src='棱角网格_n8.json / 八方梅瓶_突破版3D.html'),
]

PART_BANDS = [(0,.03,'口沿'),(.03,.30,'颈'),(.30,.42,'肩'),(.42,.80,'腹'),(.80,.94,'胫'),(.94,1.001,'足')]


def sample_profile(name):
    """把控制点插值成 ROWS 行 (y, r)，并返回累积弧长 v"""
    pts = [(Y_TOP - f*HM, r*HM) for f, r in PROFILES[name]]
    fs = np.linspace(0, 1, ROWS)
    yy, rr = [], []
    for f in fs:
        y = Y_TOP - f*HM
        for (a, b) in zip(pts, pts[1:]):
            lo, hi = min(a[0], b[0]), max(a[0], b[0])
            if lo <= y <= hi:
                t = (y-a[0])/(b[0]-a[0]) if b[0] != a[0] else 0
                rr.append(a[1] + (b[1]-a[1])*t); yy.append(y); break
        else:
            rr.append(pts[-1][1] if y <= pts[-1][0] else pts[0][1]); yy.append(y)
    cum = [0.0]
    for a, b in zip(zip(yy, rr), list(zip(yy, rr))[1:]):
        cum.append(cum[-1] + math.hypot(b[0]-a[0], b[1]-a[1]))
    return list(zip(yy, rr)), [c/cum[-1] for c in cum], fs


def build_lathe(prof_name, n, hw=None):
    """旋转体 / 正 n 棱原胚；n=0 为圆截面。
    hw 为目标 H/宽（取自项目实测报告），按当前母线自动缩放半径。"""
    prof, vv, fs = sample_profile(prof_name)
    if hw:
        cur = HM/(2*max(r for _, r in prof))
        s = cur/hw
        prof = [(y, r*s) for y, r in prof]
    sector = 2*math.pi/n if n else 0
    half = math.pi/n if n else 0
    pos, nrm, uv, part = [], [], [], []

    def part_of(f):
        for i, (a, b, _) in enumerate(PART_BANDS):
            if a <= f < b: return i
        return len(PART_BANDS)-1

    for j, (a, b) in enumerate(zip(prof, prof[1:])):
        v0, v1 = vv[j], vv[j+1]
        fmid = (fs[j]+fs[j+1])/2
        pi = part_of(fmid)
        # 采样相位偏移 half，使正 n 边形的棱恰好落在段边界：
        # 否则一个三角形会跨两个面、混面法线，且横截面外接半径被高估。
        base = half if n else 0.0
        for i in range(SEG):
            t0, t1 = base+2*math.pi*i/SEG, base+2*math.pi*(i+1)/SEG
            tm = (t0+t1)/2
            if n:
                k = math.floor((tm+half)/sector)
                nx, nz = math.sin(k*sector), math.cos(k*sector)
                L = math.sqrt(nx*nx+0.45*0.45+nz*nz)
                NN = [nx/L, 0.45/L, nz/L]
            def P(t, y, k):
                if n:
                    phi = t - k*sector
                    r = (a[1] if y == a[0] else b[1])*math.cos(half)/max(math.cos(phi), 1e-6)
                else:
                    r = a[1] if y == a[0] else b[1]
                return (r*math.sin(t), y, r*math.cos(t))
            def U(t, k):
                return ((k % n)+(t-k*sector+half)/sector)/n if n else t/(2*math.pi)
            if n:
                k0 = math.floor((tm+half)/sector)
                p00, p10 = P(t0,a[0],k0), P(t1,a[0],k0)
                p11, p01 = P(t1,b[0],k0), P(t0,b[0],k0)
                u0, u1 = U(t0,k0), U(t1,k0)
                NN = [math.sin(k0*sector)/1, 0, math.cos(k0*sector)/1]
                L = math.sqrt(NN[0]**2+0.45**2+NN[2]**2)
                NN = [NN[0]/L, .45/L, NN[2]/L]
            else:
                p00, p10 = P(t0,a[0],0), P(t1,a[0],0)
                p11, p01 = P(t1,b[0],0), P(t0,b[0],0)
                u0, u1 = (t0-base)/(2*math.pi), (t1-base)/(2*math.pi)
                # 径向法线 + 纵向斜率修正
                dr = b[1]-a[1]; dy = b[0]-a[0]
                slope = -dr/max(abs(dy),1e-6)
                NN = None
            for px, pu, tt in [(p00,(u0,v0),t0),(p11,(u1,v1),t1),(p10,(u1,v0),t1),
                               (p00,(u0,v0),t0),(p01,(u0,v1),t0),(p11,(u1,v1),t1)]:
                pos.extend(px)
                if n:
                    nrm.extend(NN)
                else:
                    L = math.sqrt(px[0]**2+(slope*0.45)**2+px[2]**2)
                    nrm.extend([px[0]/L, slope*0.45/L, px[2]/L])
                uv.extend(pu); part.append(pi)
    return dict(pos=pos,nrm=nrm,uv=uv,part=part)


def load_xiaozun():
    """参数化重建妇好鸮尊**原胚**（非旋转体 · 18 部件 · 零纹饰）。

    不复用成品网格：成品网格含大量阴线 / 云雷地纹细条，在素坯态会表现为
    足部与翼面的密集噪点（面积过滤也去不干净）。原胚只保留结构块。
    """
    pos, nrm, uv, part = [], [], [], []

    def tri(p0,p1,p2,n0,n1,n2,t0,t1,t2,pid):
        for p,n,u in [(p0,n0,t0),(p1,n1,t1),(p2,n2,t2)]:
            pos.extend(p); nrm.extend(n); uv.extend(u); part.append(pid)

    def norm(v):
        L=math.sqrt(sum(x*x for x in v)) or 1.0
        return [x/L for x in v]

    def faceN(p0,p1,p2):
        a=[p1[i]-p0[i] for i in range(3)]; b=[p2[i]-p0[i] for i in range(3)]
        return norm([a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]])

    def ellipsoid(c,r,pid,nu=18,nv=12):
        cx,cy,cz=c; rx,ry,rz=r
        # 极点留极小缺口：v=0/1 时 sin(ph)=0 会生成面积 0 的退化三角，
        # 在 toon 渲染下表现为密集噪点（小椭球尤其明显）。
        EPSP = 0.015
        def P(u,v):
            th=2*math.pi*u; ph=math.pi*(EPSP+(1-2*EPSP)*v)
            return (cx+rx*math.sin(ph)*math.cos(th), cy+ry*math.cos(ph), cz+rz*math.sin(ph)*math.sin(th))
        def N(u,v):
            th=2*math.pi*u; ph=math.pi*(EPSP+(1-2*EPSP)*v)
            return norm([math.sin(ph)*math.cos(th)/rx, math.cos(ph)/ry, math.sin(ph)*math.sin(th)/rz])
        for j in range(nv):
            for i in range(nu):
                u0,u1=i/nu,(i+1)/nu; v0,v1=j/nv,(j+1)/nv
                q=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
                pp=[P(*x) for x in q]; nn=[N(*x) for x in q]
                tri(pp[0],pp[2],pp[1],nn[0],nn[2],nn[1],q[0],q[2],q[1],pid)
                tri(pp[0],pp[3],pp[2],nn[0],nn[3],nn[2],q[0],q[3],q[2],pid)

    def box(c,s,pid):
        cx,cy,cz=c; sx,sy,sz=[x/2 for x in s]
        V=[(cx+dx*sx,cy+dy*sy,cz+dz*sz) for dz in (-1,1) for dy in (-1,1) for dx in (-1,1)]
        F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        for q in F:
            a,b,c2,d=[V[i] for i in q]; n=faceN(a,b,c2)
            fc=[(a[i]+b[i]+c2[i]+d[i])/4 for i in range(3)]
            out=[fc[i]-c[i] for i in range(3)]
            inward=sum(n[i]*out[i] for i in range(3))<0
            if inward:n=[-x for x in n]
            q0=(a,c2,b) if inward else (a,b,c2)
            q1=(a,d,c2) if inward else (a,c2,d)
            for x,y,z in [q0,q1]:
                tri(x,y,z,n,n,n,(0,0),(1,0),(1,1),pid)

    def cyl(c,r,h,pid,n=14):
        cx,cy,cz=c
        for i in range(n):
            t0,t1=2*math.pi*i/n,2*math.pi*(i+1)/n
            p0=(cx+r*math.cos(t0),cy-h/2,cz+r*math.sin(t0))
            p1=(cx+r*math.cos(t1),cy-h/2,cz+r*math.sin(t1))
            p2=(cx+r*math.cos(t1),cy+h/2,cz+r*math.sin(t1))
            p3=(cx+r*math.cos(t0),cy+h/2,cz+r*math.sin(t0))
            nn=faceN(p0,p2,p1)
            tri(p0,p2,p1,nn,nn,nn,(0,0),(1,1),(1,0),pid)
            tri(p0,p3,p2,nn,nn,nn,(0,0),(0,1),(1,1),pid)
            # 上下盖
            nt=(0,1,0); nb=(0,-1,0)
            tri((cx,cy+h/2,cz),p3,p2,nt,nt,nt,(.5,.5),(0,1),(1,1),pid)
            tri((cx,cy-h/2,cz),p1,p0,nb,nb,nb,(.5,.5),(1,0),(0,0),pid)

    def cone(c,r,h,pid,n=12):
        cx,cy,cz=c
        for i in range(n):
            t0,t1=2*math.pi*i/n,2*math.pi*(i+1)/n
            a=(cx+r*math.cos(t0),cy-h/2,cz+r*math.sin(t0))
            b=(cx+r*math.cos(t1),cy-h/2,cz+r*math.sin(t1))
            apex=(cx,cy+h/2,cz)
            nn=faceN(a,apex,b)
            tri(a,apex,b,nn,nn,nn,(0,0),(.5,1),(1,0),pid)

    # 18 部件：身 / 头 / 歧冠双羽 / 臣字目 / 喙 / 双翅 / 宽尾 / 双足 / 鋬 / 盖钮 / 扉棱 / 双耳 / 盖
    ellipsoid((0, 0.15, 0), (0.78, 1.12, 0.66), 0)                 # 0 鸮身
    ellipsoid((0, 1.16, 0.10), (0.52, 0.52, 0.48), 1)               # 1 头
    ellipsoid((-0.27, 1.76, 0.06), (0.11, 0.34, 0.11), 2)            # 2 歧冠左
    ellipsoid((0.27, 1.76, 0.06), (0.11, 0.34, 0.11), 3)             # 3 歧冠右
    box((-0.27, 1.20, 0.64), (0.26, 0.24, 0.07), 4)                 # 4 臣字目左（移到头表面外）
    box((0.27, 1.20, 0.64), (0.26, 0.24, 0.07), 5)                  # 5 臣字目右（移到头表面外）
    ellipsoid((-0.76, 0.12, 0.02), (0.20, 0.92, 0.34), 7)           # 7 左翅
    ellipsoid((0.76, 0.12, 0.02), (0.20, 0.92, 0.34), 8)            # 8 右翅
    box((0, -0.98, -0.46), (1.06, 1.02, 0.16), 9)                    # 9 下垂宽尾
    cyl((-0.34, -1.28, 0.16), 0.20, 0.86, 10)                        # 10 左足
    cyl((0.34, -1.28, 0.16), 0.20, 0.86, 11)                         # 11 右足
    ellipsoid((0.92, 0.42, -0.30), (0.20, 0.30, 0.20), 12)           # 12 兽首鋬
    ellipsoid((0, 1.98, -0.28), (0.18, 0.18, 0.18), 13)              # 13 盖钮立鸟（移出脑后盖）
    box((0, 0.34, 0.74), (0.10, 0.92, 0.08), 14)                     # 14 胸前扉棱（移出身表面）
    box((-0.62, 1.40, 0.06), (0.16, 0.24, 0.16), 15)                 # 15 小耳左（移出头表面）
    box((0.62, 1.40, 0.06), (0.16, 0.24, 0.16), 16)                  # 16 小耳右（移出头表面）
    _s=len(part)
    ellipsoid((0, 1.54, -0.18), (0.46, 0.16, 0.40), 17)              # 17 脑后盖
    # part 6 复用到脑后盖后半：钩喙并入头部前突，不再用独立面片
    # （独立面片在 toon 阶梯边界会产生精度噪点，已用 discard 逐部件证伪）
    for _i in range(_s+(len(part)-_s)//2, len(part)): part[_i]=6
    print('   鸮尊参数化原胚：%d 顶点 / %d 部件（零纹饰细条）'
          % (len(pos)//3, len(set(part))))
    return dict(pos=pos, nrm=nrm, uv=uv, part=part)


def write_obj(G, path, name):
    L = ['# 制器尚象 · 原胚形制谱 · '+name, 'o '+name.replace(' ','_')]
    pa = G['part']
    for i in range(0, len(G['pos']), 3):
        L.append('v %.5f %.5f %.5f' % tuple(G['pos'][i:i+3]))
    for i in range(0, len(G['nrm']), 3):
        L.append('vn %.5f %.5f %.5f' % tuple(G['nrm'][i:i+3]))
    for i in range(0, len(G['uv']), 2):
        L.append('vt %.5f %.5f' % tuple(G['uv'][i:i+2]))
    # part 分组（faces 为连续三角形）
    nface = len(G['pos'])//9
    L.append('g part_0')
    cur = None
    for f in range(nface):
        pv = pa[f*3]
        if pv != cur:
            L.append('g part_%d' % pv); cur = pv
        b = f*3+1
        L.append('f %d/%d/%d %d/%d/%d %d/%d/%d' % (b,b,b,b+1,b+1,b+1,b+2,b+2,b+2))
    open(path,'w',encoding='utf-8').write('\n'.join(L)+'\n')


def main():
    forms, blobs, offset = [], [], 0
    for f in FORMS:
        G = build_lathe(f['prof'], f['n'], f.get('hw'))
        nv = len(G['pos'])//3
        arr = np.zeros((nv,9), dtype=np.float32)
        arr[:,0:3] = np.array(G['pos'],dtype=np.float32).reshape(-1,3)
        arr[:,3:6] = np.array(G['nrm'],dtype=np.float32).reshape(-1,3)
        arr[:,6:8] = np.array(G['uv'],dtype=np.float32).reshape(-1,2)
        arr[:,8]   = np.array(G['part'],dtype=np.float32)
        blobs.append(arr)
        pos = np.array(G['pos']).reshape(-1,3)
        rr = np.sqrt(pos[:,0]**2+pos[:,2]**2)
        fmax = (Y_TOP-pos[rr.argmax(),1])/HM
        meta = dict(first=offset, count=nv, verts=nv, faces=nv//3,
                    H_over_W=round(HM/(2*rr.max()),3), f_max=round(float(fmax),3),
                    n=f['n'], hw_target=f.get('hw'), parts=sorted(set(G['part'])), cat=f['cat'],
                    note=f['note'], src=f['src'], id=f['id'], name=f['name'], short=f['short'])
        forms.append(meta); offset += nv
        write_obj(G, os.path.join(OUT, '原胚_%s.obj'%f['id']), f['name'])
        print(' %-6s %s | %5d 顶点 | H/宽 %.3f | f_max %.3f | part %s'
              % (f['name'], f['cat'], nv, meta['H_over_W'], meta['f_max'], len(meta['parts'])))

    # ⑨ 妇好鸮尊：既有 18 部件网格
    X = load_xiaozun()
    nv = len(X['pos'])//3
    arr = np.zeros((nv,9), dtype=np.float32)
    arr[:,0:3] = np.array(X['pos'],dtype=np.float32).reshape(-1,3)
    arr[:,3:6] = np.array(X['nrm'],dtype=np.float32).reshape(-1,3)
    arr[:,6:8] = np.array(X['uv'],dtype=np.float32).reshape(-1,2)
    arr[:,8]   = np.array(X['part'],dtype=np.float32)
    blobs.append(arr)
    pos = np.array(X['pos']).reshape(-1,3)
    meta = dict(first=offset, count=nv, verts=nv, faces=nv//3,
                H_over_W=round(float((pos[:,1].max()-pos[:,1].min())/(2*np.sqrt(pos[:,0]**2+pos[:,2]**2).max())),3),
                f_max=None, n=0, parts=sorted(set(X['part'])), cat='拼体 · 带附件',
                note='非旋转体：歧冠、臣字目、双翅、下垂宽尾与双足成三支点、兽首鋬、盖钮立鸟、脑后盖，共 18 部件；钩喙并入头部前突。原胚为参数化结构块重建，零纹饰、零阴线细条。',
                src='参数化重建（部件清单依 妇好鸮尊_模型细节设计会诊_v7.md）', id='xiaozun', name='妇好鸮尊', short='鸮')
    forms.append(meta); offset += nv
    write_obj(X, os.path.join(OUT,'原胚_xiaozun.obj'), '妇好鸮尊')
    print(' %-6s %s | %5d 顶点 | part %d 部件' % ('妇好鸮尊', meta['cat'], nv, len(meta['parts'])))

    ALL = np.concatenate(blobs, axis=0).astype('<f4')
    open(os.path.join(OUT,'原胚_合并.bin'),'wb').write(ALL.tobytes())
    doc = dict(title='制器尚象 · 原胚形制谱', count=len(forms), stride=9,
               total_verts=int(offset), bytes=int(ALL.nbytes),
               part_bands=[dict(a=a,b=b,name=nm) for a,b,nm in PART_BANDS],
               seg=SEG, rows=ROWS, forms=forms)
    json.dump(doc, open(os.path.join(OUT,'原胚_形制.json'),'w'), ensure_ascii=False, indent=2)

    # 确定性验收
    audit = dict(
      形制数=len(forms), 总顶点=int(offset),
      每形制顶点=[m['verts'] for m in forms],
      每形制part段数=[len(m['parts']) for m in forms],
      棱角形制=[dict(name=m['name'],n=m['n']) for m in forms if m['n']],
      妇好鸮尊部件数=len(meta['parts']),
      零纹饰贴图=True, 零字层=True,
      二进制字节=int(ALL.nbytes),
      判据=dict(形制数='须为 9', 棱数='4/6/8，SEG=24 均可整除，棱落在段边界',
                法线='棱角形制每面恒定法线；圆瓶径向法线带纵向斜率修正',
                UV='累积弧长 v；棱角按面各占 1/n；原胚态不采样任何贴图'))
    json.dump(audit, open(os.path.join(OUT,'原胚_验收.json'),'w'), ensure_ascii=False, indent=2)
    print('\n合并 %d 顶点 | %.2f MB 二进制 | 9 个 OBJ 已出' % (offset, ALL.nbytes/1024/1024))
    return doc

if __name__ == '__main__':
    main()

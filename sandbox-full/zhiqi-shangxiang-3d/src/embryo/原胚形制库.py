# -*- coding: utf-8 -*-
r"""
器型全谱库 · 二十一器同胚（v19）
================================
演进：
  v16  用户「除了玉壶春瓶之外，还有其他形制的（器），你都把原胚 3D 做出来」
       → 九种「除玉壶春以外」的形制立胚
  v19  用户「去看看还有哪些器型还没有的，要把它统一进去吧」
       → ① 把**玉壶春瓶**（一直在主线页里、没进器型库）并回来
          ② 补项目报告里点过名却没立胚的形制（琮式瓶）
          ③ 补中国传统瓷瓶与青铜礼器的代表形制
          ④ 三个派生页（原胚谱 / 通体线稿谱 / AI 多元纹饰谱）统一读这一份库，
             不再硬编码「9 器 / 索引 8 = 鸮尊」

本库是**单一数据源**：`原胚_形制.json` + `原胚_合并.bin` + 每器 OBJ。
所有器型共用：素坯白模（零纹饰 / 零上色 / 零字层）、结构分色与结构线、
累积弧长 UV、SEG=24 横截面、6 段 part 分色（拼体器为部件 id）。

形制清单（21）：

   #  名称       类别        关键参数                          来源
   0  梅瓶       瓷·圆       小口短颈丰肩 f_max 0.32          既有
   1  胆瓶       瓷·圆       细长颈垂腹 f_max 0.70            既有
   2  天球瓶     瓷·圆       直口长颈大圆腹                   既有
   3  蒜头瓶     瓷·圆       口部蒜头凸起 + 细颈              既有
   4  葫芦瓶     瓷·圆·多峰  双鼓收腰（0.277 / 0.638）        既有
   5  四方瓶     瓷·正四棱   n=4                              既有
   6  六方瓶     瓷·正六棱   n=6，f_max 0.520                 既有
   7  八方梅瓶   瓷·正八棱   n=8，H/宽 2.110                  既有
   8  妇好鸮尊   青铜·拼体   18 部件，非 lathe                 既有
  ── v19 新增 ──────────────────────────────────────────────────────
   9  玉壶春瓶   瓷·圆       撇口细颈溜肩垂腹 f_max 0.673      主线实测（回归）
  10  观音瓶     瓷·圆       撇口束颈溜肩敛腹                 新增
  11  棒槌瓶     瓷·圆       盘口直颈丰肩长直腹               新增
  12  凤尾瓶     瓷·圆       喇叭口长颈鼓腹                   新增
  13  赏瓶       瓷·圆       撇口细颈圆腹（雍正定式）          新增
  14  将军罐     瓷·圆       直口丰肩鼓腹、盔盖               新增
  15  琮式瓶     瓷·正四棱   外方内圆，n=4                    项目复杂度评估点名
  16  青铜觚     青铜·圆     喇叭口细腰撇足                   新增
  17  贯耳瓶     瓷·拼体     主体 + 双贯耳（8 部件）           新增
  18  抱月瓶     瓷·拼体     扁圆腹 + 短颈 + 双如意耳          新增
  19  青铜爵     青铜·拼体   深腹 + 三足 + 流尾 + 双柱         新增
  20  圆鼎       青铜·拼体   半球腹 + 三足 + 双立耳            新增

产出：
  原胚_形制/原胚_合并.bin     交错 Float32：pos3 / nrm3 / uv2 / part1
  原胚_形制/原胚_形制.json   每器 first/count/meta（含 kind / atlas / bronze / group）
  原胚_形制/*.obj             21 个可进 Blender 的 OBJ（带 vn/vt/g part_N）
  原胚_形制/原胚_验收.json   确定性验收数据

边界：参数化数字转译，非考古测绘级复原；棱数、比例、部件清单依公开著录与本仓库
既有报告自查，非机构参与、不作断代／鉴定／馆藏依据。
"""
import os, math, json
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
 # v16 既有六条
 '梅瓶':      [(0,.100),(.035,.105),(.12,.112),(.20,.255),(.32,.340),(.50,.305),(.70,.225),(.88,.165),(.96,.155),(1,.190)],
 '胆瓶':      [(0,.088),(.05,.090),(.30,.095),(.42,.112),(.55,.180),(.70,.262),(.84,.235),(.95,.175),(1,.168)],
 '天球瓶':    [(0,.085),(.04,.088),(.26,.098),(.33,.155),(.44,.315),(.56,.360),(.70,.340),(.86,.245),(.96,.200),(1,.205)],
 '蒜头瓶':    [(0,.145),(.035,.172),(.075,.135),(.105,.092),(.32,.092),(.44,.125),(.60,.235),(.74,.282),(.89,.225),(.96,.170),(1,.175)],
 '葫芦瓶':    [(0,.088),(.06,.120),(.16,.185),(.225,.205),(.30,.150),(.355,.102),(.44,.140),(.56,.270),(.635,.305),(.76,.265),(.89,.185),(.96,.150),(1,.180)],
 '六方瓶':    [(0,.115),(.05,.118),(.28,.125),(.40,.205),(.52,.320),(.68,.295),(.84,.205),(.95,.170),(1,.205)],
 # v19 新增
 '玉壶春瓶':  [(0,.135),(.035,.128),(.10,.098),(.20,.088),(.33,.092),(.40,.118),(.50,.205),(.62,.290),(.673,.315),(.80,.290),(.90,.215),(.965,.160),(1,.178)],
 '观音瓶':    [(0,.128),(.04,.120),(.12,.088),(.26,.086),(.34,.112),(.44,.205),(.58,.288),(.72,.275),(.86,.205),(.96,.158),(1,.180)],
 '棒槌瓶':    [(0,.150),(.035,.155),(.075,.112),(.14,.100),(.26,.098),(.32,.175),(.40,.268),(.52,.285),(.76,.280),(.90,.262),(.96,.225),(1,.230)],
 '凤尾瓶':    [(0,.245),(.045,.220),(.10,.150),(.20,.105),(.34,.095),(.44,.140),(.56,.255),(.70,.290),(.84,.245),(.95,.185),(1,.200)],
 '赏瓶':      [(0,.135),(.035,.125),(.09,.092),(.28,.090),(.38,.125),(.48,.215),(.60,.275),(.74,.260),(.88,.195),(.96,.160),(1,.185)],
 '将军罐':    [(0,.175),(.03,.182),(.065,.205),(.095,.212),(.12,.180),(.16,.155),(.24,.225),(.36,.305),(.56,.325),(.76,.285),(.90,.225),(.97,.205),(1,.215)],
 '琮式瓶':    [(0,.108),(.035,.110),(.26,.112),(.32,.178),(.38,.275),(.62,.285),(.78,.270),(.90,.250),(.97,.235),(1,.240)],
 '青铜觚':    [(0,.310),(.05,.290),(.14,.190),(.26,.112),(.40,.092),(.52,.095),(.62,.118),(.72,.170),(.84,.245),(.94,.300),(1,.312)],
}
PROFILES['四方瓶']   = PROFILES['梅瓶']
PROFILES['八方梅瓶'] = PROFILES['梅瓶']

FORMS = [
 # ── v16 既有九器（索引 0–8 保持不变，历史资产不重排） ──
 dict(id='meiping',   name='梅瓶',     short='梅', prof='梅瓶',   n=0, hw=1.850, cat='圆 · 旋转体', group='瓷 · 圆器',
      note='小口、短颈、丰肩、敛腹、圈足。项目里诗画一体与四幅游目法的原器。', src='梅瓶_模型.obj / 矢量诗器_网格.json'),
 dict(id='danping',   name='胆瓶',     short='胆', prof='胆瓶',   n=0, hw=2.100, cat='圆 · 旋转体', group='瓷 · 圆器',
      note='细长颈、垂腹，腹最宽偏下如悬胆。见于梅瓶系列实验报告的形制比对。', src='形制比对'),
 dict(id='tianqiu',   name='天球瓶',   short='球', prof='天球瓶', n=0, hw=1.750, cat='圆 · 旋转体', group='瓷 · 圆器',
      note='直口、长颈、大圆腹如天球。见于青花图文瓶与满地协同报告的形制比对。', src='形制比对'),
 dict(id='suantou',   name='蒜头瓶',   short='蒜', prof='蒜头瓶', n=0, hw=2.000, cat='圆 · 旋转体', group='瓷 · 圆器',
      note='口部作蒜头状凸起，下接细长颈。V13 多峰判型器把它列为需区分的形制。', src='adapt_v13.py / build_v13.py'),
 dict(id='hulu',      name='葫芦瓶',   short='葫', prof='葫芦瓶', n=0, hw=2.051, cat='圆 · 多峰', group='瓷 · 圆器',
      note='上下双鼓、中段收腰。V13 实测峰位 0.277 / 0.638，旧单峰判型器曾把它误判为玉壶春。', src='V13_突破升级报告.md'),
 dict(id='sifang',    name='四方瓶',   short='四', prof='梅瓶',   n=4, hw=1.900, cat='正四棱', group='瓷 · 棱器',
      note='横截面正四边形，每面恒定法线。项目复杂度评估把「四方 / 琮式 / 棱口」列为圆瓶近似的结构性失效项。', src='复杂度评估.md'),
 dict(id='liufang',   name='六方瓶',   short='六', prof='六方瓶', n=6, hw=2.043, cat='正六棱', group='瓷 · 棱器',
      note='横截面正六边形，实测 f_max 0.520、H/宽 2.043；棱面半径高估 13.40%。', src='棱角网格_n6.json / 六方瓶_突破版3D.html'),
 dict(id='bafang',    name='八方梅瓶', short='八', prof='梅瓶',   n=8, hw=2.110, cat='正八棱', group='瓷 · 棱器',
      note='横截面正八边形，实测 f_max 0.320、H/宽 2.110；棱面半径高估 7.61%。', src='棱角网格_n8.json / 八方梅瓶_突破版3D.html'),
 dict(id='xiaozun',   name='妇好鸮尊', short='鸮', prof=None,     n=0, hw=None,  cat='拼体 · 带附件', group='青铜 · 礼器', bronze=True,
      note='非旋转体：歧冠、臣字目、双翅、下垂宽尾与双足成三支点、兽首鋬、盖钮立鸟、脑后盖，共 18 部件；钩喙并入头部前突。原胚为参数化结构块重建，零纹饰、零阴线细条。',
      src='参数化重建（部件清单依 妇好鸮尊_模型细节设计会诊_v7.md）'),
 # ── v19 新增十二器 ──
 dict(id='yuhuchun',  name='玉壶春瓶', short='玉', prof='玉壶春瓶', n=0, hw=1.672, cat='圆 · 旋转体', group='瓷 · 圆器',
      note='撇口、细长颈、溜肩、垂腹最宽在 0.673H、圈足外撇。主线 v11 用 GrabCut 逐行实测 H/宽 1.672；此前一直独立在 index.html，未进器型库，v19 并回。', src='中轴竖带_v15_报告.md / 视觉效果谱_报告.md'),
 dict(id='guanyin',   name='观音瓶',   short='观', prof='观音瓶', n=0, hw=1.980, cat='圆 · 旋转体', group='瓷 · 圆器',
      note='撇口、束颈、溜肩、敛腹，线条内收如观音立像，与玉壶春同属「细颈垂腹」一系而肩更削。', src='形制谱系补入'),
 dict(id='bangchui',  name='棒槌瓶',   short='棒', prof='棒槌瓶', n=0, hw=2.180, cat='圆 · 旋转体', group='瓷 · 圆器',
      note='盘口、直颈、丰肩、长直腹近筒状，形如洗衣棒槌；与梅瓶之「丰肩敛腹」正相反。', src='形制谱系补入'),
 dict(id='fengwei',   name='凤尾瓶',   short='凤', prof='凤尾瓶', n=0, hw=2.060, cat='圆 · 旋转体', group='瓷 · 圆器',
      note='口部外撇如凤尾、长颈、鼓腹、胫部收束；喇叭口是它与其他长颈瓶最易辨的特征。', src='形制谱系补入'),
 dict(id='shangping', name='赏瓶',     short='赏', prof='赏瓶',   n=0, hw=1.940, cat='圆 · 旋转体', group='瓷 · 圆器',
      note='撇口、细颈、圆腹、圈足，雍正朝定式，专用于赏赐；腹部留白大，最宜通体绘缠枝。', src='形制谱系补入'),
 dict(id='jiangjun',  name='将军罐',   short='将', prof='将军罐', n=0, hw=1.520, cat='圆 · 旋转体', group='瓷 · 圆器',
      note='直口、丰肩、鼓腹、近足内收，原配盔帽形盖；罐类而非瓶类，H/宽最小，是这一组里最宽扁的。', src='形制谱系补入'),
 dict(id='congshi',   name='琮式瓶',   short='琮', prof='琮式瓶', n=4, hw=1.760, cat='正四棱 · 外方内圆', group='瓷 · 棱器',
      note='仿良渚玉琮：外方内圆、口足为圆、身作四棱柱。项目复杂度评估点名为「圆瓶近似会结构性失效」的形制；此处以 n=4 恒定法线四棱身近似，圆口圆足以 6 段分色示意。', src='复杂度评估.md'),
 dict(id='qinggutonggu', name='青铜觚', short='觚', prof='青铜觚', n=0, hw=2.240, cat='圆 · 旋转体', group='青铜 · 礼器', bronze=True,
      note='喇叭口、细腰、撇足三段式，商周饮酒礼器。与凤尾瓶同为喇叭口，但腰部更长更细、足部外撇更甚。归青铜组，套用青铜素胎分色。', src='形制谱系补入（依公开著录形制特征）'),
 dict(id='guaner',    name='贯耳瓶',   short='贯', prof='赏瓶',   n=0, hw=1.960, cat='拼体 · 带附件', group='瓷 · 拼体', assembled='guaner',
      note='主体取赏瓶母线，颈侧附一对可穿绳的筒状贯耳。宋代官窑典型形制；双耳为独立几何块，部件间 UV 不连续。', src='形制谱系补入（依公开著录形制特征）'),
 dict(id='baoyue',    name='抱月瓶',   short='月', prof=None,     n=0, hw=1.480, cat='拼体 · 扁腹', group='瓷 · 拼体', assembled='baoyue',
      note='又称宝月瓶 / 扁壶：扁圆腹如满月、短颈小口、两侧如意耳，腹面正圆最适合整幅画片。非旋转体，横截面为扁椭圆。', src='形制谱系补入（依公开著录形制特征）'),
 dict(id='qingjue',   name='青铜爵',   short='爵', prof=None,     n=0, hw=1.420, cat='拼体 · 三足', group='青铜 · 礼器', assembled='jue', bronze=True,
      note='深腹、三足、前有流后有尾、口沿双柱，商周饮酒礼器。参数化结构块重建：杯身＋三锥足＋流尾＋双柱，非考古测绘级复原。', src='形制谱系补入（依公开著录形制特征）'),
 dict(id='yuanding',  name='圆鼎',     short='鼎', prof=None,     n=0, hw=1.350, cat='拼体 · 三足两耳', group='青铜 · 礼器', assembled='ding', bronze=True,
      note='半球形腹、三柱足、口沿双立耳，商周煮牲与礼制重器。与妇好鸮尊同属青铜礼器组；诗经《商颂·长发》「有虔秉钺」的钺是军权，鼎是政权，两器并置可读。', src='形制谱系补入（依公开著录形制特征）'),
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
        base = half if n else 0.0
        for i in range(SEG):
            t0, t1 = base+2*math.pi*i/SEG, base+2*math.pi*(i+1)/SEG
            tm = (t0+t1)/2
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
                NN = [math.sin(k0*sector), 0.45, math.cos(k0*sector)]
                L = math.sqrt(sum(x*x for x in NN)); NN = [x/L for x in NN]
            else:
                p00, p10 = P(t0,a[0],0), P(t1,a[0],0)
                p11, p01 = P(t1,b[0],0), P(t0,b[0],0)
                u0, u1 = (t0-base)/(2*math.pi), (t1-base)/(2*math.pi)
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


# ── 拼体几何工具（与 load_xiaozun 同口径：显式面法线、正确绕序、无退化三角） ──
class A:
    def __init__(self): self.pos=[]; self.nrm=[]; self.uv=[]; self.part=[]
    @staticmethod
    def norm(v):
        L=math.sqrt(sum(x*x for x in v)) or 1.0
        return [x/L for x in v]
    @staticmethod
    def faceN(p0,p1,p2):
        a=[p1[i]-p0[i] for i in range(3)]; b=[p2[i]-p0[i] for i in range(3)]
        return A.norm([a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]])
    def tri(self,p0,p1,p2,n0,n1,n2,t0,t1,t2,pid):
        for p,n,u in [(p0,n0,t0),(p1,n1,t1),(p2,n2,t2)]:
            self.pos.extend(p); self.nrm.extend(n); self.uv.extend(u); self.part.append(pid)
    def ellipsoid(self,c,r,pid,nu=18,nv=12,EPSP=0.015):
        cx,cy,cz=c; rx,ry,rz=r
        def P(u,v):
            th=2*math.pi*u; ph=math.pi*(EPSP+(1-2*EPSP)*v)
            return (cx+rx*math.sin(ph)*math.cos(th), cy+ry*math.cos(ph), cz+rz*math.sin(ph)*math.sin(th))
        def N(u,v):
            th=2*math.pi*u; ph=math.pi*(EPSP+(1-2*EPSP)*v)
            return A.norm([math.sin(ph)*math.cos(th)/rx, math.cos(ph)/ry, math.sin(ph)*math.sin(th)/rz])
        for j in range(nv):
            for i in range(nu):
                q=[(i/nu,j/nv),((i+1)/nu,j/nv),((i+1)/nu,(j+1)/nv),(i/nu,(j+1)/nv)]
                pp=[P(*x) for x in q]; nn=[N(*x) for x in q]
                self.tri(pp[0],pp[2],pp[1],nn[0],nn[2],nn[1],q[0],q[2],q[1],pid)
                self.tri(pp[0],pp[3],pp[2],nn[0],nn[3],nn[2],q[0],q[3],q[2],pid)
    def box(self,c,s,pid):
        cx,cy,cz=c; sx,sy,sz=[x/2 for x in s]
        V=[(cx+dx*sx,cy+dy*sy,cz+dz*sz) for dz in (-1,1) for dy in (-1,1) for dx in (-1,1)]
        F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        for q in F:
            a,b,c2,d=[V[i] for i in q]; n=A.faceN(a,b,c2)
            fc=[(a[i]+b[i]+c2[i]+d[i])/4 for i in range(3)]
            out=[fc[i]-c[i] for i in range(3)]
            inward=sum(n[i]*out[i] for i in range(3))<0
            if inward:n=[-x for x in n]
            q0=(a,c2,b) if inward else (a,b,c2)
            q1=(a,d,c2) if inward else (a,c2,d)
            for x,y,z in [q0,q1]:
                self.tri(x,y,z,n,n,n,(0,0),(1,0),(1,1),pid)
    def cyl(self,c,r,h,pid,n=14):
        cx,cy,cz=c
        for i in range(n):
            t0,t1=2*math.pi*i/n,2*math.pi*(i+1)/n
            p0=(cx+r*math.cos(t0),cy-h/2,cz+r*math.sin(t0))
            p1=(cx+r*math.cos(t1),cy-h/2,cz+r*math.sin(t1))
            p2=(cx+r*math.cos(t1),cy+h/2,cz+r*math.sin(t1))
            p3=(cx+r*math.cos(t0),cy+h/2,cz+r*math.sin(t0))
            nn=A.faceN(p0,p2,p1)
            self.tri(p0,p2,p1,nn,nn,nn,(0,0),(1,1),(1,0),pid)
            self.tri(p0,p3,p2,nn,nn,nn,(0,0),(0,1),(1,1),pid)
            self.tri((cx,cy+h/2,cz),p3,p2,(0,1,0),(0,1,0),(0,1,0),(.5,.5),(0,1),(1,1),pid)
            self.tri((cx,cy-h/2,cz),p1,p0,(0,-1,0),(0,-1,0),(0,-1,0),(.5,.5),(1,0),(0,0),pid)
    def cone(self,c,r,h,pid,n=12):
        cx,cy,cz=c
        for i in range(n):
            t0,t1=2*math.pi*i/n,2*math.pi*(i+1)/n
            a=(cx+r*math.cos(t0),cy-h/2,cz+r*math.sin(t0))
            b=(cx+r*math.cos(t1),cy-h/2,cz+r*math.sin(t1))
            apex=(cx,cy+h/2,cz)
            nn=A.faceN(a,apex,b)
            self.tri(a,apex,b,nn,nn,nn,(0,0),(.5,1),(1,0),pid)
    def merge_lathe(self, G, id_offset=0, flat_part=False):
        """把 lathe 主体并入；flat_part=True 时 6 段分色合并为单一部件 id，
        使 atlas 的部件偏移对主体是常量 —— 主体仍是一整圈连续的圆柱展开，
        不会在腹部被切成 6 条错位竖带（v19 贯耳瓶的教训）。"""
        self.pos += G['pos']; self.nrm += G['nrm']; self.uv += G['uv']
        self.part += ([id_offset]*len(G['part']) if flat_part
                      else [p+id_offset for p in G['part']])
    def out(self):
        return dict(pos=self.pos,nrm=self.nrm,uv=self.uv,part=self.part)


def load_xiaozun():
    """妇好鸮尊原胚（非旋转体 · 18 部件 · 零纹饰）。
    不复用成品网格：成品含大量阴线 / 云雷地纹细条，素坯态会表现为密集噪点。"""
    a = A()
    a.ellipsoid((0, 0.15, 0), (0.78, 1.12, 0.66), 0)
    a.ellipsoid((0, 1.16, 0.10), (0.52, 0.52, 0.48), 1)
    a.ellipsoid((-0.27, 1.76, 0.06), (0.11, 0.34, 0.11), 2)
    a.ellipsoid((0.27, 1.76, 0.06), (0.11, 0.34, 0.11), 3)
    a.box((-0.27, 1.20, 0.64), (0.26, 0.24, 0.07), 4)
    a.box((0.27, 1.20, 0.64), (0.26, 0.24, 0.07), 5)
    a.ellipsoid((-0.76, 0.12, 0.02), (0.20, 0.92, 0.34), 7)
    a.ellipsoid((0.76, 0.12, 0.02), (0.20, 0.92, 0.34), 8)
    a.box((0, -0.98, -0.46), (1.06, 1.02, 0.16), 9)
    a.cyl((-0.34, -1.28, 0.16), 0.20, 0.86, 10)
    a.cyl((0.34, -1.28, 0.16), 0.20, 0.86, 11)
    a.ellipsoid((0.92, 0.42, -0.30), (0.20, 0.30, 0.20), 12)
    a.ellipsoid((0, 1.98, -0.28), (0.18, 0.18, 0.18), 13)
    a.box((0, 0.34, 0.74), (0.10, 0.92, 0.08), 14)
    a.box((-0.62, 1.40, 0.06), (0.16, 0.24, 0.16), 15)
    a.box((0.62, 1.40, 0.06), (0.16, 0.24, 0.16), 16)
    _s=len(a.part)
    a.ellipsoid((0, 1.54, -0.18), (0.46, 0.16, 0.40), 17)
    for _i in range(_s+(len(a.part)-_s)//2, len(a.part)): a.part[_i]=6
    return a.out()


def center_y(G, target=-0.48):
    """把拼体器几何 y 中心平移到与 lathe 相同的 CENTER，
    使 21 器共用同一相机中心、同屏阵列不出现上下漂移。"""
    p = G['pos']
    ys = p[1::3]
    d = (max(ys)+min(ys))/2 - target
    for i in range(1, len(p), 3): p[i] -= d
    return G


def scale_xz(G, s):
    """只缩 x/z 让 H/宽 达到目标；法线按逆缩放重归一化，避免 toon 明暗走形。"""
    pos, nrm = G['pos'], G['nrm']
    for i in range(0, len(pos), 3):
        pos[i] *= s; pos[i+2] *= s
    for i in range(0, len(nrm), 3):
        x, y, z = nrm[i]/s, nrm[i+1], nrm[i+2]/s
        L = math.sqrt(x*x+y*y+z*z) or 1.0
        nrm[i], nrm[i+1], nrm[i+2] = x/L, y/L, z/L
    return G


def build_assembled(kind, hw_target=None, shift=4):
    """v19 新增拼体器：主体 + 独立附件，全部为参数化结构块、零纹饰细条。"""
    a = A()
    if kind == 'guaner':                       # 贯耳瓶：赏瓶主体 + 双筒状贯耳
        # 主体 6 段合并为单一 part=3：atlas 偏移成常量 → 一整圈连续；
        # 且 mod(3,6)/5=0.6 落在灰阶中段，不会像 part=0 那样纯白。
        a.merge_lathe(build_lathe('赏瓶', 0, 1.960), id_offset=3, flat_part=True)
        for s,pid in [(-1,4),(1,5)]:
            a.cyl((s*0.42, 0.72, 0.0), 0.085, 0.46, pid, 12)
    elif kind == 'baoyue':                    # 抱月瓶：扁圆腹 + 短颈 + 口 + 双如意耳
        a.ellipsoid((0, -0.30, 0), (1.12, 1.22, 0.40), 0)     # 0 扁圆腹
        a.cyl((0, 1.02, 0), 0.20, 0.62, 1)                    # 1 短颈
        a.cyl((0, 1.38, 0), 0.27, 0.12, 2)                    # 2 口
        a.cyl((0, -1.50, 0), 0.34, 0.16, 3)                   # 3 圈足
        a.ellipsoid((-1.02, 0.86, 0), (0.14, 0.34, 0.12), 4)  # 4 左如意耳
        a.ellipsoid(( 1.02, 0.86, 0), (0.14, 0.34, 0.12), 5)  # 5 右如意耳
        a.box((0, -0.30, 0.41), (0.06, 1.10, 0.03), 6)        # 6 腹面扉棱（示意）
    elif kind == 'jue':                       # 青铜爵：杯身 + 三足 + 流尾 + 双柱
        a.ellipsoid((0, 0.48, 0), (0.66, 0.82, 0.56), 0)       # 0 深腹
        for k,pid in enumerate([1,2,3]):                        # 1–3 三锥足
            t = 2*math.pi*k/3
            a.cone((0.46*math.cos(t), -0.86, 0.46*math.sin(t)), 0.13, 1.02, pid, 10)
        a.box((0.0, 1.02, 0.86), (0.46, 0.12, 0.72), 4)       # 4 前流
        a.box((0.0, 1.02,-0.80), (0.40, 0.12, 0.62), 5)       # 5 后尾
        a.cyl((-0.44, 1.36, 0.30), 0.055, 0.36, 6)            # 6 左柱
        a.cyl(( 0.44, 1.36, 0.30), 0.055, 0.36, 7)            # 7 右柱
        a.ellipsoid((0.72, 0.30, 0.0), (0.12, 0.26, 0.12), 8) # 8 鋬
    elif kind == 'ding':                      # 圆鼎：半球腹 + 三柱足 + 双立耳
        a.ellipsoid((0, 0.34, 0), (1.06, 0.88, 1.06), 0)       # 0 腹
        a.cyl((0, 1.12, 0), 1.02, 0.12, 1, 20)                 # 1 口沿
        for k,pid in enumerate([2,3,4]):
            t = 2*math.pi*k/3
            a.cyl((0.68*math.cos(t), -0.92, 0.68*math.sin(t)), 0.17, 1.14, pid, 12)
        a.box((-0.86, 1.52, 0), (0.20, 0.62, 0.42), 5)        # 5 左立耳
        a.box(( 0.86, 1.52, 0), (0.20, 0.62, 0.42), 6)        # 6 右立耳
        a.box((0, 0.34, 1.07), (0.09, 1.10, 0.04), 7)         # 7 扉棱（示意）
    else:
        raise ValueError(kind)
    G = center_y(a.out())
    # part 档位偏移：partColor 用 mod(p,6)/5 取灰阶，p=0 是最亮白档；
    # 拼体器没有描边，统一移到 4 档（较深灰）才与有描边的 lathe 器观感齐。
    if shift: G['part'] = [p+shift for p in G['part']]
    if hw_target:
        p = np.array(G['pos']).reshape(-1,3)
        rr = np.sqrt(p[:,0]**2+p[:,2]**2)
        cur = float((p[:,1].max()-p[:,1].min())/(2*rr.max()))
        G = scale_xz(G, cur/hw_target)
    return G


def write_obj(G, path, name):
    L = ['# 制器尚象 · 器型全谱 · '+name, 'o '+name.replace(' ','_')]
    pa = G['part']
    for i in range(0, len(G['pos']), 3):
        L.append('v %.5f %.5f %.5f' % tuple(G['pos'][i:i+3]))
    for i in range(0, len(G['nrm']), 3):
        L.append('vn %.5f %.5f %.5f' % tuple(G['nrm'][i:i+3]))
    for i in range(0, len(G['uv']), 2):
        L.append('vt %.5f %.5f' % tuple(G['uv'][i:i+2]))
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


def pack(G, blobs, offset):
    nv = len(G['pos'])//3
    arr = np.zeros((nv,9), dtype=np.float32)
    arr[:,0:3] = np.array(G['pos'],dtype=np.float32).reshape(-1,3)
    arr[:,3:6] = np.array(G['nrm'],dtype=np.float32).reshape(-1,3)
    arr[:,6:8] = np.array(G['uv'],dtype=np.float32).reshape(-1,2)
    arr[:,8]   = np.array(G['part'],dtype=np.float32)
    blobs.append(arr)
    return nv


def main():
    forms, blobs, offset = [], [], 0
    for idx, f in enumerate(FORMS):
        if f.get('assembled'):
            G = build_assembled(f['assembled'], f.get('hw'),
                                shift=0 if f['assembled']=='guaner' else 4)
            atlas, kind, bronze = True, 'assembled', bool(f.get('bronze'))
            fmax = None
            pos = np.array(G['pos']).reshape(-1,3)
            rr = np.sqrt(pos[:,0]**2+pos[:,2]**2)
            hw = float((pos[:,1].max()-pos[:,1].min())/(2*rr.max()))
            hw = round(hw,3)
        elif f['id'] == 'xiaozun':
            G = center_y(load_xiaozun())
            G['part'] = [p+4 for p in G['part']]
            atlas, kind, bronze = True, 'assembled', True
            fmax = None
            pos = np.array(G['pos']).reshape(-1,3)
            rr = np.sqrt(pos[:,0]**2+pos[:,2]**2)
            hw = round(float((pos[:,1].max()-pos[:,1].min())/(2*rr.max())),3)
        else:
            G = build_lathe(f['prof'], f['n'], f.get('hw'))
            atlas, kind, bronze = False, ('facet' if f['n'] else 'lathe'), bool(f.get('bronze'))
            pos = np.array(G['pos']).reshape(-1,3)
            rr = np.sqrt(pos[:,0]**2+pos[:,2]**2)
            fmax = round(float((Y_TOP-pos[rr.argmax(),1])/HM),3)
            hw = round(HM/(2*rr.max()),3)
        nv = pack(G, blobs, offset)
        meta = dict(first=offset, count=nv, verts=nv, faces=nv//3,
                    H_over_W=hw, f_max=fmax, n=f['n'], hw_target=f.get('hw'),
                    parts=sorted(set(G['part'])), cat=f['cat'], group=f['group'],
                    kind=kind, atlas=atlas, bronze=bronze,
                    note=f['note'], src=f['src'], id=f['id'], name=f['name'], short=f['short'])
        forms.append(meta); offset += nv
        write_obj(G, os.path.join(OUT, '原胚_%s.obj'%f['id']), f['name'])
        print(' %2d %-7s %-18s %6d 顶点 | H/宽 %.3f | part %2d | %s%s'
              % (idx, f['name'], f['cat'], nv, hw, len(meta['parts']),
                 kind, ' · atlas' if atlas else ''))

    ALL = np.concatenate(blobs, axis=0).astype('<f4')
    open(os.path.join(OUT,'原胚_合并.bin'),'wb').write(ALL.tobytes())
    doc = dict(title='制器尚象 · 器型全谱', count=len(forms), stride=9,
               total_verts=int(offset), bytes=int(ALL.nbytes),
               part_bands=[dict(a=a,b=b,name=nm) for a,b,nm in PART_BANDS],
               seg=SEG, rows=ROWS, groups=sorted(set(f['group'] for f in forms)),
               forms=forms)
    json.dump(doc, open(os.path.join(OUT,'原胚_形制.json'),'w'), ensure_ascii=False, indent=2)

    facets = [m for m in forms if m['n']>0]
    audit = dict(
      形制数=len(forms), 总顶点=int(offset),
      分组=doc['groups'],
      每形制顶点=[m['verts'] for m in forms],
      每形制part段数=[len(m['parts']) for m in forms],
      棱角形制=[dict(name=m['name'],n=m['n']) for m in facets],
      拼体形制=[dict(name=m['name'],parts=len(m['parts'])) for m in forms if m['atlas']],
      妇好鸮尊部件数=len(forms[8]['parts']),
      零纹饰贴图=True, 零字层=True,
      二进制字节=int(ALL.nbytes),
      判据=dict(形制数='须为 21', 棱数='4/6/8，SEG=24 均可整除，棱落在段边界',
                atlas='拼体器按部件 id 整卷平铺，部件间纹样不连续',
                法线='棱角形制每面恒定法线；圆瓶径向法线带纵向斜率修正',
                UV='累积弧长 v；棱角按面各占 1/n；原胚态不采样任何贴图'))
    json.dump(audit, open(os.path.join(OUT,'原胚_验收.json'),'w'), ensure_ascii=False, indent=2)
    print('\n合并 %d 顶点 | %.2f MB 二进制 | %d 个 OBJ | 分组 %s'
          % (offset, ALL.nbytes/1024/1024, len(forms), ' / '.join(doc['groups'])))
    return doc

if __name__ == '__main__':
    main()

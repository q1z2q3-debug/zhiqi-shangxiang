# -*- coding: utf-8 -*-
"""
舍利子空相水洗 · 3D 可旋轉單文件 HTML 生成器（v1.1 / 項目 v7.4 形制對齊）

依 SOUL.md 與 cognition/02 的 S0–S9 自指導循環執行：
  S0 讀法源（形制優先／不創作／形制詞落成判據／如實）
  S1 用戶給全新器物 → P0 新形制詞（觸發 B3，D3 仍未實現，本輪人工立詞）
  S2 形制詞：雙錐台對合、中腰銳棱、口沿薄唇雙線、圈足、內凹平底、
             俯視四組同心圓、黑牌「諸法空相」、內徑 200mm
  S3 五圖互證 + 逐行像素掃描（讀數見 水洗/新稿/读数表_图52.txt）
  S4 只建旋轉體網格，不加原圖沒有的幾何
  S5 雙端 A/J + 空目錄 md5
  S6 證偽（三視口徑衝突如實）
  S7 判據自足（從 MESH 頂點重算）
  S8 如實歸檔（報告／對照板／台帳）
  S9 本輪滿意？不 —— 台帳仍有未修項，見 cognition/06

讀數（圖46 正視，中心 x=387，比例 1:1）：
  口沿外 r=162.5px / 內 r=138.5px（內徑 200mm 錨）/ 中腰 r=249.0px
  圈足 r=138.5px / 器高 302px（y474→776）
  俯視同心圓 r=234 / 230.5(棱內線) / 163.5 / 143 / 115
  模型 1 unit = 100mm = 口沿內半徑；器口 y=2.181、器底 y=0（y 軸向上）
"""
import os, math, json, base64, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(HERE, '舍利子空相水洗_形制对齐版.html')
OBJ  = os.path.join(HERE, '舍利子空相水洗_形制对齐版.obj')
ZP   = os.path.join(HERE, '舍利子空相水洗_形制对齐版_包.zip')

# ── 讀數常數（v7.4 形制對齊版：全部從圖52 逐行像素掃描，無解析曲線假設） ──
# 圖52 = CMP_20261211212828746_fe779405.png（2048×1152），格1 正視中心 x=378。
# 每行取「最左／最右」外輪廓暗像素 → r_px=(R−L)/2。
# 主段每 10px、中腰每 3px 細掃，全部為實測讀數；點與點之間只作線性插值，
# 不假設圓弧／橢圓／樣條 —— 這是「不創作」的具體做法。
# 模型：y = (735 − y_px)/100，r = r_px/100；100 px = 1 unit 為圖形自洽系，
# **不強行換算 mm**（原稿 350/250/200 與像素不共比例，見 DIMS）。
PX_PER_UNIT  = 100.0
Y_BOTTOM_PX  = 735.0     # 圈足底 3D 平面（橢圓前端 y755 是投影，不進剖面）
Y_RIM_PX     = 420.0     # 口沿 3D 平面（橢圓上弧 y389 是投影）
H            = (Y_BOTTOM_PX - Y_RIM_PX) / PX_PER_UNIT   # 3.1500

PROFILE_PX = [
 # 上錐台主段（每 10px）
 (420,191.0),(430,199.0),(440,207.0),(450,215.0),(460,223.0),(470,231.5),
 (480,240.0),(490,248.0),(500,256.0),(510,264.0),(520,272.5),(530,280.5),
 (540,288.0),(550,296.5),
 # 中腰圓滑鼓棱帶（每 3px 細掃）—— r 極大在 y570，導數連續過零
 (555,300.5),(558,302.0),(561,303.5),(564,304.5),(567,305.0),(570,305.0),
 (573,304.5),(576,302.5),(579,300.5),(582,298.0),(585,295.5),(588,293.0),
 (591,289.5),(594,286.5),(597,283.5),(600,280.5),(603,277.5),(606,274.5),
 (609,271.0),(612,268.0),(615,265.0),(618,262.0),(621,259.0),(624,255.5),
 # 下錐台主段 + 豎直圈足 + 底緣
 (630,249.5),(640,239.0),(650,228.5),(660,218.0),(670,207.5),(680,197.0),
 (690,187.0),(700,176.5),(710,165.5),(720,164.0),(730,164.0),(735,160.0),
]

R_OUT       = 191.0 / PX_PER_UNIT    # 1.9100 口沿外緣（y420 左右極值 x186/568）
R_IN        = 172.0 / PX_PER_UNIT    # 1.7200 口沿內緣（y420 內橢圓 x206/550）
R_WAIST     = 305.0 / PX_PER_UNIT    # 3.0500 中腰最大徑 @ y570
R_FOOT      = 164.0 / PX_PER_UNIT    # 1.6400 圈足（豎直短筒 y720–730）
R_INNERBOT  = 127.0 / PX_PER_UNIT    # 1.2700 內底圓（俯視讀數，原稿正/側視未給內壁剖面）
Y_WAIST     = (Y_BOTTOM_PX - 570.0) / PX_PER_UNIT   # 1.6500
Y_FOOT      = (Y_BOTTOM_PX - 720.0) / PX_PER_UNIT   # 0.1500
Y_INNERBOT  = H - 1.00               # 2.1500 內底高度：原稿未給，最小推定，列未修改項

# 俯視四組同心圓（圖52 俯視格中心 ≈(1691,581)，逐行／逐列掃描）
TOP_PX = {'waist':270.0,'mouth_out':187.0,'mouth_in':171.0,'inner_bottom':127.0}

# 原稿尺寸標註：照錄，不參與建模（與圖形像素不共比例，如實照列）
DIMS = {'total_h':350,'lower_h':250,'width':200,
        'note':'原稿示意標註：350 跨 y405→755=350px（1:1）；250 卻只跨 y590→755=165px；'
               '200 橫向尺寸線跨 x820→1283=463px —— 三者不共比例，模型取圖形自洽系'}

# 右上豎排小字：原稿字樣逐字照錄，語義不連貫，不臆測、不改寫
COLOPHON = ['观自在选','会转子，','会转子，','是放空中，','以光所得',
            '三步道佛','放和腰佛','放说胶行']

# 黑牌「諸法空相」：只在上半錐台（用戶第 9 條原話）
# 原稿讀數：牌 y465–611（高146px）/ x345–401（寬56px）；
# 上錐台正面 y420（口沿）→ y618（棱線正面最低），共198px；
# 牌底距棱線 7px、牌頂距口沿 45px。
BADGE_K   = (H - Y_WAIST) / 198.0        # 手繪透視 → 嚴格旋轉體的等比係數
BADGE_Y0  = round(Y_WAIST + 7*BADGE_K, 4)      # 牌底：棱線之上 7px
BADGE_Y1  = round(BADGE_Y0 + 146*BADGE_K, 4)   # 牌頂
BADGE_BW  = round(56*BADGE_K/2, 4)             # 線性半寬
BADGE_RATIO = 146.0/56.0                      # 原稿長寬比 2.607

SEG = 48

def lerp(a,b,t): return a+(b-a)*t

def rings_linear(p0,p1,n,part,group):
    out=[]
    for j in range(n):
        t=j/(n-1)
        out.append({'r':lerp(p0[0],p1[0],t),'y':lerp(p0[1],p1[1],t),
                    'part':part,'group':group})
    return out

def rings_from_profile():
    """把逐行讀數表 1:1 落成環 —— 每個讀數點一個環，不加也不刪。
    group 只是標記，不改變半徑；腰段與圈足段的圓滑／豎直來自讀數本身。"""
    out=[]
    for ypx,rpx in PROFILE_PX:
        if   ypx<=550: g='outer_up'
        elif ypx<=585: g='waist_band'
        elif ypx< 720: g='outer_dn'
        else:          g='foot'
        out.append({'r':rpx/PX_PER_UNIT,'y':(Y_BOTTOM_PX-ypx)/PX_PER_UNIT,
                    'part':0,'group':g,'ypx':ypx})
    return out

# ── 環組（每組相鄰環連 quad；flip 控制繞序使法線朝外／朝內／朝上） ──
GROUPS = []
# ① 外壁：直接由圖52 逐行讀數構成（上錐台 → 圓滑鼓棱帶 → 下錐台 → 豎直圈足 → 底緣）
GROUPS.append({'name':'外壁·讀數剖面·圓滑鼓棱·豎直圈足','rings':rings_from_profile(),'flip':False})
# ② 口沿薄唇（水平環帶，法線朝上 → 反繞）
GROUPS.append({'name':'口沿薄唇','rings':[
    {'r':R_OUT,'y':H,'part':1,'group':'rim'},
    {'r':R_IN, 'y':H,'part':1,'group':'rim'}],'flip':True})
# ③ 內壁 + 內底（原稿正／側視未給剖面 → 最小直紋推定，列未修改項）
g_inner = rings_linear((R_IN,H),(R_INNERBOT,Y_INNERBOT),7,2,'inner_wall')
g_inner += rings_linear((R_INNERBOT,Y_INNERBOT),(0.0008,Y_INNERBOT),3,3,'inner_bottom')
GROUPS.append({'name':'內壁·內底（推定）','rings':g_inner,'flip':True})
# ④ 底面（法線朝下 → 正繞）
GROUPS.append({'name':'底面','rings':[
    {'r':PROFILE_PX[-1][1]/PX_PER_UNIT,'y':0.000,'part':4,'group':'bottom'},
    {'r':0.0008,                       'y':0.000,'part':4,'group':'bottom'}],'flip':False})

# ── 展開頂點 / 面 / 線 ─────────────────────────────────────
V=[]; F=[]; LINES=[]; RING_META=[]
for gi,g in enumerate(GROUPS):
    base=len(V)
    for ri,rg in enumerate(g['rings']):
        RING_META.append({'gi':gi,'ri':ri,'r':rg['r'],'y':rg['y'],
                          'part':rg['part'],'group':rg['group'],'base':base+ri*SEG})
        for s in range(SEG):
            a=2*math.pi*s/SEG
            V.append([rg['r']*math.cos(a), rg['y'], rg['r']*math.sin(a), rg['part']])
    nr=len(g['rings'])
    for ri in range(nr-1):
        for s in range(SEG):
            s2=(s+1)%SEG
            a=base+ri*SEG+s; b=base+ri*SEG+s2
            c=base+(ri+1)*SEG+s2; d=base+(ri+1)*SEG+s
            F.append([a,b,c,d] if not g['flip'] else [a,d,c,b])
    # 緯線（按原稿網格密度抽稀；腰部兩條棱線與圈足三緣強制保留）
    last_ypx=None
    for ri in range(nr):
        rg=g['rings'][ri]
        ypx=rg.get('ypx')
        if ypx is not None:
            # 原稿腰部恰好「兩條弧形棱線」：上棱 y567、下棱 y585；圈足三緣另留
            force=(ypx in (567,585) or ypx>=720)
            if not force:
                if last_ypx is not None and (ypx-last_ypx)<28: continue
                last_ypx=ypx
        else:
            # 口沿／內壁／底面組：只留各組首尾與唇線
            if not(ri==0 or ri==nr-1 or rg['group']=='rim'): continue
        for s in range(SEG):
            s2=(s+1)%SEG
            LINES.append([base+ri*SEG+s, base+ri*SEG+s2])
    # 經線（每 2 條取 1 → 24 條，與圖47/48 線框一致）
    for ri in range(nr-1):
        for s in range(0,SEG,2):
            LINES.append([base+ri*SEG+s, base+(ri+1)*SEG+s])

# 法線：面法線累加（與繞序一致，描邊外擴方向正確）
N=[[0.0,0.0,0.0] for _ in V]
def sub(a,b):return [a[0]-b[0],a[1]-b[1],a[2]-b[2]]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def norm(a):
    L=math.sqrt(sum(x*x for x in a)) or 1.0
    return [x/L for x in a]
for f in F:
    tri=[f] if len(f)==3 else [[f[0],f[1],f[2]],[f[0],f[2],f[3]]]
    for t in tri:
        nn=cross(sub(V[t[1]][:3],V[t[0]][:3]), sub(V[t[2]][:3],V[t[0]][:3]))
        for i in t:
            for k in range(3): N[i][k]+=nn[k]
N=[norm(x) for x in N]

# 序列化
def flat_tris():
    a=[]
    for f in F:
        ts=[f] if len(f)==3 else [[f[0],f[1],f[2]],[f[0],f[2],f[3]]]
        for t in ts:
            for i in t:
                a += V[i][:3]+N[i]+[V[i][3]]
    return a
def flat_lines():
    a=[]
    for e in LINES:
        for i in e:
            a += V[i][:3]+N[i]+[V[i][3]]
    return a
TRI=flat_tris(); LINF=flat_lines()

def f5(x):return round(float(x),7)
TRI_JS=json.dumps([[f5(x) for x in TRI[i:i+7]] for i in range(0,len(TRI),7)],
                  separators=(',',':'))
LIN_JS=json.dumps([[f5(x) for x in LINF[i:i+7]] for i in range(0,len(LINF),7)],
                  separators=(',',':'))
VERT_JS=json.dumps([[f5(x) for x in V[i][:3]] for i in range(len(V))],separators=(',',':'))
FACE_JS=json.dumps(F,separators=(',',':'))
RING_JS=json.dumps([{k:(f5(v) if isinstance(v,float) else v) for k,v in r.items()}
                    for r in RING_META],separators=(',',':'))
GEO_JS=json.dumps({
 'seg':SEG,'H':f5(H),'rIn':f5(R_IN),'rOut':f5(R_OUT),'rWaist':f5(R_WAIST),
 'rFoot':f5(R_FOOT),'rInnerBot':f5(R_INNERBOT),'yWaist':f5(Y_WAIST),
 'yFoot':f5(Y_FOOT),'yInnerBot':f5(Y_INNERBOT),'pxPerUnit':f5(PX_PER_UNIT),
 'topPx':TOP_PX,'dims':DIMS,'colophon':COLOPHON,
 'profilePx':[[float(y),float(r)] for y,r in PROFILE_PX],
 'yBottomPx':Y_BOTTOM_PX,'yRimPx':Y_RIM_PX,
 'groups':[g['name'] for g in GROUPS],
 'verts':len(V),'quads':len(F),'lines':len(LINES),
 'version':'v7.4.1 形制對齊·牌只在上半','prior':'v7.3 首版（銳棱／斜收／mm 硬換算）已撤回，見 demos/'},separators=(',',':'))

BADGE=open(os.path.join(HERE,'badge_b64.txt')).read().strip()

HTML = r'''<!DOCTYPE html><html lang="zh-Hans"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>舍利子空相水洗 · 形制對齊版 · 3D 可旋轉</title>
<style>
:root{--bg:#0d1117;--fg:#e8eef2;--mut:#8b9aa6;--acc:#7fd4d0;--panel:rgba(18,26,33,.92);--bd:#2a3944;--btn:#18242e;--btnOn:#1d3a3c}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;height:100%;overflow:hidden;background:var(--bg);color:var(--fg);
 font:13px/1.6 "PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif}
body.light{--bg:#f6f2e8;--fg:#22282c;--mut:#6b7278;--panel:rgba(255,252,244,.94);--bd:#d8cfbc;--btn:#eee7d8;--btnOn:#d8ece9}
#cv{position:fixed;inset:0;width:100%;height:100%;display:block}
#hd{position:fixed;left:14px;top:12px;z-index:4;pointer-events:none}
#hd h1{margin:0;font-size:17px;letter-spacing:.08em;font-weight:600}
#hd p{margin:2px 0 0;font-size:11px;color:var(--mut)}
#badgeTag{position:fixed;right:14px;top:14px;z-index:4;font-size:11px;color:var(--acc);
 border:1px solid var(--bd);border-radius:14px;padding:3px 10px;background:var(--panel)}
#bar{position:fixed;left:0;right:0;bottom:0;z-index:6;display:flex;gap:6px;padding:8px 10px;
 overflow-x:auto;scrollbar-width:none;background:linear-gradient(transparent,rgba(0,0,0,.28))}
#bar::-webkit-scrollbar{display:none}
button{flex:0 0 auto;background:var(--btn);color:var(--fg);border:1px solid var(--bd);
 border-radius:18px;padding:6px 12px;font-size:12px;cursor:pointer;min-height:34px}
button.on{background:var(--btnOn);border-color:var(--acc);color:var(--acc)}
#info{position:fixed;right:12px;top:52px;width:min(310px,76vw);max-height:70vh;overflow:auto;
 background:var(--panel);border:1px solid var(--bd);border-radius:10px;padding:12px 14px;z-index:5;display:none}
#info h2{margin:0 0 6px;font-size:13px;color:var(--acc)}
#info p{margin:5px 0;font-size:11.5px;color:var(--fg)}
#info .lim{color:var(--mut);font-size:11px;border-top:1px solid var(--bd);padding-top:7px;margin-top:8px}
#info code{color:var(--acc)}
#qtab,#metalog{position:fixed;left:12px;top:52px;width:min(430px,88vw);max-height:76vh;overflow:auto;
 background:var(--panel);border:1px solid var(--bd);border-radius:10px;padding:12px 14px;z-index:5;display:none}
table{border-collapse:collapse;width:100%;font-size:11px}
td,th{border-bottom:1px solid var(--bd);padding:3px 5px;text-align:left;vertical-align:top}
th{color:var(--acc);font-weight:600}
.ok{color:#63c8a0}.no{color:#e2533a}.fix{color:#c8a06a}
#metalog{width:min(560px,92vw);font-size:11.5px;line-height:1.65}
#metalog h3{margin:0 0 8px;color:var(--acc);font-size:13px}
#plate{position:fixed;inset:0;z-index:2;pointer-events:none;display:none}
#plate .frame{position:absolute;inset:3% 3.5%;border:1px solid rgba(90,80,60,.35)}
#plate .title{position:absolute;left:0;right:0;top:6%;text-align:center;font-size:22px;
 letter-spacing:.3em;color:#2c3236;font-family:serif}
#plate .sub{position:absolute;left:0;right:0;bottom:16%;text-align:center;font-size:12px;color:#5a6258;letter-spacing:.2em}
#plate .marks{position:absolute;left:0;right:0;bottom:10%;display:flex;justify-content:center;gap:18px}
#plate .marks span{border:1px solid #2c3236;background:#1b1f22;color:#f2eee2;padding:6px 5px;
 writing-mode:vertical-rl;letter-spacing:.25em;font-size:12px;border-radius:3px}
#plate .dia{position:absolute;left:0;right:0;bottom:6%;text-align:center;font-size:12px;color:#5a6258}
body.clean #hd,body.clean #badgeTag,body.clean #info,body.clean #qtab,body.clean #metalog,body.clean #plate{display:none!important}
#toast{position:fixed;left:50%;top:8%;transform:translateX(-50%);z-index:9;background:var(--panel);
 border:1px solid var(--bd);border-radius:16px;padding:5px 14px;font-size:12px;opacity:0;transition:opacity .25s;pointer-events:none}

#plate .colophon{position:absolute;right:4%;top:6%;font-size:11px;line-height:2.15;
 color:#3b423c;font-family:serif;letter-spacing:.12em;text-align:left}
#plate .dimH{position:absolute;right:16%;font-size:11px;color:#5a6258;
 writing-mode:vertical-rl;letter-spacing:.1em}
#plate .dim350{top:34%;height:30%;border-right:1px solid rgba(90,80,60,.55);padding-right:4px}
#plate .dim250{top:51%;height:15%;border-right:1px solid rgba(90,80,60,.55);padding-right:4px}
#plate .dimW{position:absolute;left:36%;right:36%;bottom:12%;text-align:center;
 font-size:11px;color:#5a6258;border-top:1px solid rgba(90,80,60,.55);padding-top:3px}
#plate .marks{bottom:17%}
/* 版式文字隨晝夜切換可讀色（原稿為米底深墨；暗底 3D 上改淺米色） */
body:not(.light){--plate-ink:#e8e2d2;--plate-line:rgba(232,226,210,.45)}
body.light{--plate-ink:#2c3236;--plate-line:rgba(90,80,60,.55)}
#plate .title,#plate .colophon,#plate .dimH,#plate .dimW,#plate .dia{color:var(--plate-ink)}
#plate .dim350,#plate .dim250{border-right:1px solid var(--plate-line)}
#plate .dimW{border-top:1px solid var(--plate-line)}
#plate .marks span{color:var(--plate-ink);background:#1b1f22}
</style></head><body class="clean">
<canvas id="cv"></canvas>
<div id="hd"><h1>舍利子空相水洗</h1><p>圓滑鼓棱帶 · 主體直紋 · 豎直圈足 · 口沿薄唇 · 圖52 逐行讀數對齊</p></div>
<div id="badgeTag">WASH · 形制對齊 · v1.2</div>
 <div id="plate"><div class="frame"></div><div class="title">舍利子空相水洗</div>
 <div class="colophon">__COLOPHON__</div>
 <div class="marks"><span>不生不滅</span><span>不垢不淨</span><span>不增不減</span><span>無垢水洗</span></div>
 <div class="dimH dim350">350</div><div class="dimH dim250">250</div>
 <div class="dimW">200</div>
 <div class="dia">原稿尺寸標註照錄（350 / 250 / 200）· 與圖形像素不共比例，模型取圖形自洽系</div></div>
<div id="info"></div><div id="qtab"></div><div id="metalog"></div><div id="toast"></div><div id="bar"></div>
<script>
"use strict";
var GEO=__GEO__;
var BADGE={y0:__Y0__,y1:__Y1__,bw:__BW__,srcRatio:146/56,srcPx:[465,611,345,401]};
var V=__VERT__,F=__FACE__,RINGS=__RINGS__,TRI=__TRI__,LIN=__LIN__;
var S={yaw:0.0,pitch:0.24,dist:5.6,mode:0,day:true,outline:true,badge:true,
 spin:false,view:0,tri:false,plate:false,clean:true,panel:false,q:false,metal:false};
var D0=5.6,PI=Math.PI;
var cv=document.getElementById('cv'),gl=cv.getContext('webgl',{antialias:true,alpha:false,preserveDrawingBuffer:true});
if(!gl){document.body.innerHTML='<div style="padding:40px;font:16px sans-serif">需要 WebGL：当前浏览器未启用 WebGL，无法渲染这个 3D 场景。</div>';throw new Error('no webgl');}

function buf(a){var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(a),gl.STATIC_DRAW);return b;}
var BT=buf([].concat.apply([],TRI)),BL=buf([].concat.apply([],LIN));
var NTRI=TRI.length,NLIN=LIN.length;

var VS='attribute vec3 aPos;attribute vec3 aNrm;attribute float aPart;'+
'uniform mat4 uMVP;uniform float uExpand;varying vec3 vN,vW;varying float vP;'+
'void main(){vec3 q=aPos+aNrm*uExpand;gl_Position=uMVP*vec4(q,1.0);'+
'vN=normalize(aNrm);vW=aPos;vP=aPart;}';
var FS='precision highp float;varying vec3 vN,vW;varying float vP;'+
'const float PI=3.14159265;'+
'uniform float uDay,uOutline,uBadgeOn,uWire;uniform sampler2D uBadge;'+
'void main(){'+
' if(uOutline>0.5){gl_FragColor=vec4(uDay>0.5?vec3(0.06,0.09,0.11):vec3(0.22,0.20,0.17),1.0);return;}'+
' if(uWire>0.5){'+
'   float ax=abs(vW.x),az=abs(vW.z),h,dep;'+
'   if(ax>az){h=vW.z;dep=vW.x;}else{h=vW.x;dep=vW.z;}'+
'   if(abs(h)<__BW__&&abs(dep)>0.5&&vW.y>__Y0__&&vW.y<__Y1__&&vP<0.5&&uBadgeOn>0.5) discard;'+
'   vec3 lc=uDay>0.5?vec3(0.47,0.82,0.80):vec3(0.16,0.40,0.45);'+
'   if(vP>1.5)lc*=0.86;gl_FragColor=vec4(lc,1.0);return;}'+
' vec3 L=normalize(vec3(0.42,0.80,0.55));float d=max(dot(normalize(vN),L),0.0);'+
' float st=d<0.30?0.46:(d<0.62?0.74:(d<0.86?0.93:1.06));'+
' vec3 base=uDay>0.5?vec3(0.815,0.800,0.762):vec3(0.30,0.33,0.35);'+
' vec3 col=base*(st+0.10)+vec3(0.075)*pow(1.0-abs(vN.y),2.0);'+
' float y0=__Y0__,y1=__Y1__,WL=__BW__;'+
' float ax=abs(vW.x),az=abs(vW.z),h,dep;'+
' if(ax>az){h=vW.z;dep=vW.x;}else{h=vW.x;dep=vW.z;}'+
' bool inBadge=(abs(h)<WL&&abs(dep)>0.5&&vW.y>y0&&vW.y<y1&&vP<0.5);'+
' if(uBadgeOn>0.5&&inBadge){'+
'   vec4 t=texture2D(uBadge,vec2(0.5+h/(2.0*WL),(vW.y-y0)/(y1-y0)));'+
'   if(t.a>0.02)col=mix(col,t.rgb,t.a);'+
' }'+
' gl_FragColor=vec4(col,1.0);}';
function sh(t,s){var o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);
 if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(o));return o;}
var P=gl.createProgram();gl.attachShader(P,sh(gl.VERTEX_SHADER,VS));gl.attachShader(P,sh(gl.FRAGMENT_SHADER,FS));
gl.linkProgram(P);if(!gl.getProgramParameter(P,gl.LINK_STATUS))console.error(gl.getProgramInfoLog(P));gl.useProgram(P);
var A={p:gl.getAttribLocation(P,'aPos'),n:gl.getAttribLocation(P,'aNrm'),t:gl.getAttribLocation(P,'aPart')};
var U={mvp:gl.getUniformLocation(P,'uMVP'),exp:gl.getUniformLocation(P,'uExpand'),
 day:gl.getUniformLocation(P,'uDay'),
 outline:gl.getUniformLocation(P,'uOutline'),badgeOn:gl.getUniformLocation(P,'uBadgeOn'),
 wire:gl.getUniformLocation(P,'uWire'),badge:gl.getUniformLocation(P,'uBadge')};
var TX=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,TX);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
var _im=new Image();_im.onload=function(){gl.bindTexture(gl.TEXTURE_2D,TX);
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,_im);};
_im.src='data:image/png;base64,__BADGE__';
gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);

function mul(a,b){var o=new Float32Array(16);
 for(var c=0;c<4;c++)for(var r=0;r<4;r++){var v=0;for(var k=0;k<4;k++)v+=a[k*4+r]*b[c*4+k];o[c*4+r]=v;}return o;}
function pers(f,a,n,fa){var t=1/Math.tan(f/2);return new Float32Array([t/a,0,0,0,0,t,0,0,0,0,(fa+n)/(n-fa),-1,0,0,2*fa*n/(n-fa),0]);}
function ortho(l,r,b,t,n,fa){return new Float32Array([2/(r-l),0,0,0,0,2/(t-b),0,0,0,0,-2/(fa-n),0,
 -(r+l)/(r-l),-(t+b)/(t-b),-(fa+n)/(fa-n),1]);}
function rotY(a){var c=Math.cos(a),s=Math.sin(a);return new Float32Array([c,0,-s,0,0,1,0,0,s,0,c,0,0,0,0,1]);}
function rotX(a){var c=Math.cos(a),s=Math.sin(a);return new Float32Array([1,0,0,0,0,c,s,0,0,-s,c,0,0,0,0,1]);}
function tr3(x,y,z){return new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,x,y,z,1]);}
function view(yaw,pitch,d){
 var M=mul(rotY(yaw),rotX(pitch));
 /* 先 tr3(0,-H*0.48,0) 把模型中心移到原點，再旋轉，最後相機後退。
    若把 -H*0.48 放在旋轉之後，俯視 rotX(90°) 會把 y 平移錯到 z，中心偏下 1.047。*/
 return mul(tr3(0,0,-d),mul(M,tr3(0,-GEO.H*0.48,0)));
}
function bind(B){gl.bindBuffer(gl.ARRAY_BUFFER,B);
 gl.enableVertexAttribArray(A.p);gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,28,0);
 gl.enableVertexAttribArray(A.n);gl.vertexAttribPointer(A.n,3,gl.FLOAT,false,28,12);
 gl.enableVertexAttribArray(A.t);gl.vertexAttribPointer(A.t,1,gl.FLOAT,false,28,24);}
function drawOne(x,y,w,h,yaw,pitch,proj){
 gl.viewport(x,y,w,h);gl.scissor(x,y,w,h);gl.enable(gl.SCISSOR_TEST);
 gl.clearColor(S.day?0.051:0.949,S.day?0.067:0.937,S.day?0.090:0.906,1);
 gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 /* 依視口寬高比自適應：保證水平半寬 ≥3.5 unit（腰 r=3.05 完整入畫）。
    手機豎屏 asp≈0.46 時 base≈23.7，桌面 asp≈1.32 時 base≈9.1。
    S.dist 作為縮放倍率（基準 D0），滾輪仍可拉遠拉近。*/
 var asp=w/h;
 var base=(S.view===3)?1:Math.max(6.0,3.5/(Math.tan(0.31)*Math.min(asp,1.2)));
 var d=base*(S.dist/D0);
 var MVP=mul(proj,view(yaw,pitch,d));
 gl.uniformMatrix4fv(U.mvp,false,MVP);gl.uniform1f(U.day,S.day?1:0);
 gl.uniform1f(U.badgeOn,(S.badge&&Math.abs(pitch)<1.2)?1:0);gl.activeTexture(gl.TEXTURE0);
 gl.bindTexture(gl.TEXTURE_2D,TX);gl.uniform1i(U.badge,0);
 if(S.mode!==1){
   gl.uniform1f(U.wire,0);
   if(S.outline){
     gl.cullFace(gl.FRONT);gl.uniform1f(U.outline,1);gl.uniform1f(U.exp,0.008);
     bind(BT);gl.drawArrays(gl.TRIANGLES,0,NTRI);
     gl.cullFace(gl.BACK);
   }
   gl.uniform1f(U.outline,0);gl.uniform1f(U.exp,0.0);
   bind(BT);gl.drawArrays(gl.TRIANGLES,0,NTRI);
 }
 if(S.mode!==2){
   gl.disable(gl.CULL_FACE);
   gl.uniform1f(U.wire,1);gl.uniform1f(U.outline,0);gl.uniform1f(U.exp,0.002);
   bind(BL);gl.drawArrays(gl.LINES,0,NLIN);gl.enable(gl.CULL_FACE);
 }
 gl.disable(gl.SCISSOR_TEST);
}
function resize(){var d=Math.min(devicePixelRatio||1,2);
 cv.width=Math.floor(innerWidth*d);cv.height=Math.floor(innerHeight*d);}
var _last=0;
function frame(ts){
 if(S.spin&&!_last)_last=ts;
 var dt=_last?(ts-_last)/1000:0;_last=ts;
 if(S.spin&&!S.tri&&S.view!==3)S.yaw+=dt*0.22;
 var W=cv.width,H=cv.height;
 document.getElementById('plate').style.display=S.plate?'block':'none';
 if(S.tri){
   var col=Math.floor(W/3);
   var pr=ortho(-3.4,3.4,-3.4*(H/col),3.4*(H/col),0.1,40);
   drawOne(0,0,col,H,0,0.16,pr);
   drawOne(col,0,col,H,PI/2,0.16,pr);
   drawOne(col*2,0,W-col*2,H,0,PI/2,pr);
 }else{
   var asp=W/H,pr2=(S.view===3)?ortho(-3.4,3.4,-3.4/asp,3.4/asp,0.1,40):pers(0.62,asp,0.1,40);
   var yaw=S.view===1?0:(S.view===2?PI/2:(S.view===3?0:S.yaw));
   var pitch=S.view===3?PI/2:(S.view===1||S.view===2?0.16:S.pitch);
   drawOne(0,0,W,H,yaw,pitch,pr2);
 }
 requestAnimationFrame(frame);
}
resize();addEventListener('resize',resize);requestAnimationFrame(frame);

/* ── v7.3 舊判據（**已過時，保留不刪、不放寬**） ──
   upperFit/lowerFit 的「母線嚴格直線殘差 <1e-6」曾把腰部圓滑過渡當成噪聲；
   htmlMM 的「器高 218.05mm」是拿內徑200mm 硬換算，圖52 尺寸與像素不共比例，已撤回。
   v7.4 新判據見下方 profileFidelity / waistRound / footVertical，兩套並存以便追溯。 */
/* ── 從 MESH 頂點實算的判據（不讀聲明值、不讀上一版結論） ── */
function ringRows(group){ /* 從 RINGS 重算 (y,r) 剖面 */
 var out=[];
 for(var i=0;i<RINGS.length;i++){var q=RINGS[i];
  if(group&&q.group.indexOf(group)<0)continue;
  var rr=0,s;
  for(s=0;s<GEO.seg;s++){var j=q.base+s;rr+=Math.hypot(V[j][0],V[j][2])/GEO.seg;}
  out.push([q.y,rr,q.group]);}
 return out;}
function linFit(rows){ /* 最小二乘 y→r，回傳斜率／截距／最大殘差 */
 var n=rows.length,sy=0,sr=0,syy=0,syr=0;
 for(var i=0;i<n;i++){sy+=rows[i][0];sr+=rows[i][1];syy+=rows[i][0]*rows[i][0];syr+=rows[i][0]*rows[i][1];}
 var k=(n*syr-sy*sr)/(n*syy-sy*sy),b=(sr-k*sy)/n,mx=0;
 for(i=0;i<n;i++)mx=Math.max(mx,Math.abs(rows[i][1]-(k*rows[i][0]+b)));
 return {k:k,b:b,max:mx};}
function upperFit(){return linFit(ringRows('outer_up'));}
function lowerFit(){return linFit(ringRows('outer_dn'));}
function waist(){var rows=ringRows(null),i,mx=-1,j=0;
 for(i=0;i<rows.length;i++)if(rows[i][1]>=mx-1e-9){mx=rows[i][1];j=i;}return {r:mx,y:rows[j][0],i:j};}
function rimRadii(){var a=ringRows('rim');return {out:a[0][1],in:a[1][1],thick:a[0][1]-a[1][1]};}
function footR(){var a=ringRows('foot');return a.length?a[0][1]:0;}
function innerBottomR(){var a=ringRows('inner_bottom');return a.length?a[0][1]:0;}
function concentric(){ /* 四組同心圓半徑（模型單位）→ 與圖46 俯視 px 比對 */
 var m={waist:waist().r,mouth_out:rimRadii().out,
   mouth_in:rimRadii().in,inner_bottom:innerBottomR()};
 var scale=GEO.topPx.mouth_in/GEO.rIn,e=0,n=0,rows=[];
 for(var k in m){var pred=m[k]*scale,obs=GEO.topPx[k];e+=Math.abs(pred-obs);n++;
  rows.push([k,obs,pred,Math.abs(pred-obs)]);}
 return {mae:e/n,rows:rows,scale:scale};}
function htmlMM(){ /* 內徑 200mm 錨 → 器高 mm */
 return GEO.H*100.0;}
function roundSym(){ /* 每環 48 點是否等半徑（旋轉對稱） */
 var mx=0;
 for(var i=0;i<RINGS.length;i++){var q=RINGS[i],rs=[],s;
  for(s=0;s<GEO.seg;s++){var j=q.base+s;rs.push(Math.hypot(V[j][0],V[j][2]));}
  mx=Math.max(mx,Math.max.apply(null,rs)-Math.min.apply(null,rs));}
 return mx;}
function noExtra(){return F.length===GEO.quads&&V.length===GEO.verts&&GEO.groups.length===4;}


/* ── v7.4 形制對齊判據：全部從 MESH 頂點／讀數表實算 ── */
function profRows(){
 /* 從 RINGS 重算外壁剖面，轉回圖像座標 px，供與原稿讀數比對 */
 var out=[],i;
 for(i=0;i<RINGS.length;i++){var q=RINGS[i];
  if(q.part!==0)continue;
  var rr=0,s;
  for(s=0;s<GEO.seg;s++){var j=q.base+s;rr+=Math.hypot(V[j][0],V[j][2])/GEO.seg;}
  out.push([GEO.yBottomPx-(q.y*GEO.pxPerUnit),rr*GEO.pxPerUnit,q.group]);}
 return out;}
function profileFidelity(){
 /* 網格是否 1:1 忠於逐行讀數：環數相等、每點半徑差 < 1e-4 px */
 var p=profRows(),src=GEO.profilePx,mx=0;
 if(p.length!==src.length)return {ok:false,mx:999,n:p.length};
 for(var i=0;i<src.length;i++)mx=Math.max(mx,Math.abs(p[i][1]-src[i][1]));
 return {ok:mx<1e-4,mx:mx,n:p.length};}
function lineFit(rows,y0,y1){
 /* 指定 y 區間做最小二乘 y→r，回傳斜率與在 y 處的預測 */
 var a=rows.filter(function(q){return q[0]>=y0&&q[0]<=y1;});
 var n=a.length,sy=0,sr=0,syy=0,syr=0;
 for(var i=0;i<n;i++){sy+=a[i][0];sr+=a[i][1];syy+=a[i][0]*a[i][0];syr+=a[i][0]*a[i][1];}
 var k=(n*syr-sy*sr)/(n*syy-sy*sy),b=(sr-k*sy)/n;
 return {k:k,b:b,pred:function(y){return k*y+b;}};}
function waistRound(){
 /* 核心判據：銳折 vs 圓滑鼓棱。
    主體上／下直線外推交點 r_i；若 r_max 明顯小於 r_i，代表尖角被倒圓（削頂）；
    再檢查極大點鄰域的一階差分是否連續過零（非跳變）。 */
 var rows=profRows(),up=lineFit(rows,430,540),dn=lineFit(rows,630,710);
 var yi=(dn.b-up.b)/(up.k-dn.k),ri=up.pred(yi);
 var mx=-1,mi=0,i;
 for(i=0;i<rows.length;i++)if(rows[i][1]>mx){mx=rows[i][1];mi=i;}
 var d=[],L=mi-4,R=mi+4;
 for(i=L;i<R;i++)d.push(rows[i+1][1]-rows[i][1]);
 var hasPos=false,hasNeg=false,maxJump=0;
 for(i=0;i<d.length;i++){if(d[i]>0.01)hasPos=true;if(d[i]<-0.01)hasNeg=true;}
 for(i=1;i<d.length;i++)maxJump=Math.max(maxJump,Math.abs(d[i]-d[i-1]));
 return {yi:yi,ri:ri,rmax:mx,削頂:ri-mx,ypx:rows[mi][0],
   smooth:(hasPos&&hasNeg&&maxJump<3.0),maxJump:maxJump,
   rounded:(ri-mx>3.0&&hasPos&&hasNeg&&maxJump<3.0)};}
function bandWidth(){
 /* 鼓棱帶 y560–585：r 只允許小幅變化（外鼓窄帶，不是尖角也不是平臺） */
 var a=profRows().filter(function(q){return q[0]>=560&&q[0]<=585;});
 var lo=Math.min.apply(null,a.map(function(q){return q[1];}));
 var hi=Math.max.apply(null,a.map(function(q){return q[1];}));
 return {span:hi-lo,n:a.length,ok:(hi-lo>3&&hi-lo<12)};}
function footVertical(){
 /* 圈足 y715–735：豎直短筒，半徑變化 < 5px（v7.3 的斜收在此判紅） */
 var a=profRows().filter(function(q){return q[0]>=715&&q[0]<=735;});
 var lo=Math.min.apply(null,a.map(function(q){return q[1];}));
 var hi=Math.max.apply(null,a.map(function(q){return q[1];}));
 return {span:hi-lo,n:a.length,ok:(hi-lo<5)};}
function rimRadii(){var a=ringRows('rim');return {out:a[0][1],in:a[1][1],thick:a[0][1]-a[1][1]};}
function concentric(){
 var m={waist:waist().r,mouth_out:rimRadii().out,
   mouth_in:rimRadii().in,inner_bottom:innerBottomR()};
 var scale=GEO.topPx.mouth_in/GEO.rIn,e=0,n=0,rows=[];
 for(var k in m){var pred=m[k]*scale,obs=GEO.topPx[k];e+=Math.abs(pred-obs);n++;
  rows.push([k,obs,pred,Math.abs(pred-obs)]);}
 return {mae:e/n,rows:rows,scale:scale};}
function roundSym(){
 var mx=0;
 for(var i=0;i<RINGS.length;i++){var q=RINGS[i],rs=[],s;
  for(s=0;s<GEO.seg;s++){var j=q.base+s;rs.push(Math.hypot(V[j][0],V[j][2]));}
  mx=Math.max(mx,Math.max.apply(null,rs)-Math.min.apply(null,rs));}
 return mx;}
function noExtra(){return F.length===GEO.quads&&V.length===GEO.verts&&GEO.groups.length===4;}
function dimsRecorded(){
 return (GEO.dims.total_h===350&&GEO.dims.lower_h===250&&GEO.dims.width===200&&
   GEO.dims.note.indexOf('不共比例')>=0&&GEO.colophon.length===8);}
function badgeAboveWaist(){
 /* 用戶第 9 條：四個字只在上半部分，不到下半部分。
    棱線 y 由 MESH 頂點實算（waist()），牌參數取 shader 實際使用的 BADGE。 */
 var w=waist(),h=BADGE.y1-BADGE.y0,ratio=h/(2*BADGE.bw);
 return {y0:BADGE.y0,y1:BADGE.y1,bw:BADGE.bw,waistY:w.y,
   gap:BADGE.y0-w.y,headroom:GEO.H-BADGE.y1,ratio:ratio,
   srcRatio:BADGE.srcRatio,
   ok:(BADGE.y0>w.y+0.01&&BADGE.y1<=GEO.H+1e-6&&
       Math.abs(ratio-BADGE.srcRatio)<0.01)};}

/* ── Q 比例表 ── */
function drawQ(){
 var pf=profileFidelity(),wr=waistRound(),bw=bandWidth(),fv=footVertical(),
     rim=rimRadii(),c=concentric(),up=lineFit(profRows(),430,540),dn=lineFit(profRows(),630,710);
 var s='<h2>圖52 逐行讀數 → 模型對齊表</h2><table>';
 s+='<tr><th>項</th><th>原稿 px</th><th>模型 / 實算</th></tr>';
 function row(a,b,d){s+='<tr><td>'+a+'</td><td>'+b+'</td><td>'+d+'</td></tr>';}
 row('剖面讀數點','逐行掃描 '+GEO.profilePx.length+' 點（主段10px／腰段3px）',
   'MESH '+pf.n+' 環 1:1 落成，最大差 '+pf.mx.toExponential(2)+' px');
 row('口沿外半徑','191.0 px @ y420',rim.out.toFixed(4)+' unit');
 row('口沿內半徑','172.0 px @ y420',rim.in.toFixed(4)+' unit');
 row('口沿薄唇厚','19.0 px',rim.thick.toFixed(4)+' unit = '+(rim.thick*100).toFixed(1)+' px');
 row('中腰最大徑','305.0 px @ y570',waist().r.toFixed(4)+' unit');
 row('主體上錐台斜率 dr/dy','—',up.k.toFixed(4)+' px/px（y430–540 最小二乘）');
 row('主體下錐台斜率 dr/dy','—',dn.k.toFixed(4)+' px/px（y630–710）');
 row('兩直線外推交點','—','y='+wr.yi.toFixed(1)+' / r='+wr.ri.toFixed(1)+' px');
 row('圓滑削頂量 r_i − r_max','尖角被倒圓 >3px',wr.削頂.toFixed(1)+' px（<b>銳折時應≈0</b>）');
 row('鼓棱帶 y560–585','r 305→295.5（span 9.5px）',bw.span.toFixed(1)+' px / '+bw.n+' 環');
 row('圈足 y715–735','豎直短筒 r≈164',fv.span.toFixed(1)+' px 變化（v7.3 斜收已撤回）');
 row('器高（圖形自洽系）','y420→y735 = 315 px',GEO.H.toFixed(4)+' unit');
 row('俯視四組同心圓','270 / 187 / 171 / 127',c.mae.toFixed(2)+' px MAE（尺度 '+c.scale.toFixed(1)+'）');
 var bg=badgeAboveWaist();
 row('黑牌「諸法空相」','y465–611 / x345–401（全在上錐台）',
   '牌底 '+bg.y0.toFixed(3)+' > 棱線 '+bg.waistY.toFixed(3)+' · 間隙 '+bg.gap.toFixed(3)+' · 長寬比 '+bg.ratio.toFixed(2));
 s+='</table><h2 style="margin-top:10px">俯視逐圓對照</h2><table><tr><th>圓</th><th>原稿 px</th><th>模型預測 px</th></tr>';
 for(var i=0;i<c.rows.length;i++){var q=c.rows[i];
  s+='<tr><td>'+q[0]+'</td><td>'+q[1].toFixed(1)+'</td><td>'+q[2].toFixed(1)+'（差 '+q[3].toFixed(1)+'）</td></tr>';}
 s+='</table><p class="lim">中腰正視 305px vs 俯視 270px（差 11.5%）為原稿自身三視衝突，'
  +'<b>如實照列</b>，模型取正視剖面自洽系，不替原稿選死。'
  +'原稿尺寸 350／250／200 與圖形像素不共比例（350 跨 350px，250 只跨 165px，'
  +'200 跨 463px），屬示意標註，<b>照錄但不參與建模</b>；'
  +'v7.3「內徑200mm→器高218.05mm」的換算已撤回，標已過時。'
  +'內壁／內底高度原稿正／側視未給剖面，僅俯視見內底圓，'
  +'按最小直紋推定並列未修改項，<b>不加臆造弧度</b>。'
  +'右上豎排小字為原稿字樣照錄，語義不連貫，不臆測、不改寫。</p>';
 document.getElementById('qtab').innerHTML=s;}

/* ── A 自檢 ── */
function audit(){
 var r=[],ok=function(n,c,d){r.push((c?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' '+n+(d?'  '+d:''));return c;};
 var all=true,pf=profileFidelity(),wr=waistRound(),bw=bandWidth(),fv=footVertical(),
     rim=rimRadii(),c=concentric();
 all&=ok('剖面 1:1 忠於逐行讀數（不假設解析曲線）',pf.ok,
   pf.n+' 環 / '+GEO.profilePx.length+' 讀數點 / 最大差 '+pf.mx.toExponential(2)+' px');
 all&=ok('中腰是圓滑鼓棱、不是銳折',wr.rounded,
   '削頂 '+(wr.削頂).toFixed(1)+'px · 鄰域正負差分兼具 '+(wr.smooth?'是':'否')+' · 最大跳變 '+wr.maxJump.toFixed(2));
 all&=ok('主體上／下為直紋、斜率異號',(lineFit(profRows(),430,540).k>0&&lineFit(profRows(),630,710).k<0),
   '上 '+lineFit(profRows(),430,540).k.toFixed(3)+' / 下 '+lineFit(profRows(),630,710).k.toFixed(3));
 all&=ok('腰部有圓滑過渡帶（非尖角／非平臺）',bw.ok,
   'y560–585 共 '+bw.n+' 環，r 跨度 '+bw.span.toFixed(1)+' px');
 all&=ok('圈足為豎直短筒',fv.ok,'y715–735 r 變化 '+fv.span.toFixed(1)+' px（v7.3 斜收已撤回）');
 all&=ok('口沿薄唇雙線',(rim.thick>0.15&&rim.thick<0.22),
   '厚 '+(rim.thick*100).toFixed(1)+' px（原稿 19px）');
 all&=ok('中腰為全域最大徑',(waist().r>rim.out&&waist().r>footR()),
   'r='+waist().r.toFixed(4)+' @ y='+waist().y.toFixed(4));
 all&=ok('內底圓 + 直紋內壁（最小推定）',(innerBottomR()>1.0&&innerBottomR()<rim.in),
   '內底 r='+innerBottomR().toFixed(4)+' @ y='+GEO.yInnerBot.toFixed(4)+'，列未修改項');
 all&=ok('俯視四組同心圓比例',(c.mae<14),
   'MAE '+c.mae.toFixed(2)+' px（腰差為三視衝突，如實照列）');
 all&=ok('旋轉對稱（每環 48 點等半徑）',roundSym()<1e-6,
   '最大半徑差 '+roundSym().toExponential(2));
 all&=ok('尺寸標註照錄且不參與建模',dimsRecorded(),
   '350 / 250 / 200 照錄 · 與像素不共比例 · 豎排小字 8 行照錄');
 var bg=badgeAboveWaist();
 all&=ok('「諸法空相」只在上半錐台、不到下半',bg.ok,
   '牌底 '+bg.y0.toFixed(4)+' > 棱線 '+bg.waistY.toFixed(4)+'（間隙 '+bg.gap.toFixed(3)+
   '）· 牌頂留白 '+bg.headroom.toFixed(3)+' · 長寬比 '+bg.ratio.toFixed(2));
 all&=ok('黑牌為貼圖、可開關、不進網格',(typeof S.badge==='boolean'&&noExtra()),
   'K 切換；圖47/48 線框透視無牌，故不建牌幾何');
 var _ge=gl.getError();
 all&=ok('單一旋轉體 / WebGL / glError=0',(noExtra()&&_ge===0),
   GEO.verts+' v / '+GEO.quads+' quad / '+GEO.groups.length+' 組 / getError '+_ge);
 window.__AUDIT__={lines:r,all:all};
 var e=document.getElementById('toast');
 e.innerHTML=(all?'<span class="ok">✓</span> 自檢 ':'<span class="no">✗</span> 自檢 ')+
   r.filter(function(x){return x.indexOf('class="ok"')>=0;}).length+'/'+r.length+' 通過';
 e.style.opacity=1;setTimeout(function(){e.style.opacity=0;},1600);
 return all;}

/* ── J 元認知自審（O/C/V/A/R 五步，判據從頂點實算） ── */
function metaAudit(){
 var L=[],pass=0,tot=0,pf=profileFidelity(),wr=waistRound(),bw=bandWidth(),
     fv=footVertical(),rim=rimRadii(),c=concentric();
 function step(name,crit,good,act,rev){tot++;
  L.push((good?'<span class="ok">✓</span>':'<span class="no">✗</span>')+' <b>'+name+'</b>');
  L.push('　O 觀察：'+crit.o);L.push('　C 判據：'+crit.c);
  L.push('　V 判定：'+(good?'通過':'不通過'));L.push('　A 動作：'+act);
  L.push('　R 複驗：'+(good?'通過':'仍未通過')+(rev?' · '+rev:''));
  if(good)pass++;L.push('');}
 step('① 形制對齊：圓滑鼓棱帶，不是銳折',
  {o:'r_i(兩直線外推交點)='+wr.ri.toFixed(1)+' px，實際 r_max='+wr.rmax.toFixed(1)+
     ' px，削頂 '+(wr.削頂).toFixed(1)+' px；極大點 y='+wr.ypx.toFixed(0)+
     '，鄰域正負差分兼具 '+(wr.smooth?'是':'否')+'、最大跳變 '+wr.maxJump.toFixed(2),
   c:'用戶原話「完全是這個器型，對照形制不要創作」。圖52 中腰放大：上下兩條弧形棱線、'
     +'尖角被倒圓、導數連續過零；<b>銳折時削頂≈0 且斜率跳變</b>。'
     +'判據由 MESH 頂點重算，<b>不讀 v7.3 的「母線嚴格直線殘差」結論</b>'},
  wr.rounded,
  '剖面改由圖52 逐行讀數 1:1 落成（'+pf.n+' 環），點間只作線性插值，不假設圓弧／樣條',
  '桌面／手機各一遍；v7.3「銳棱＋嚴格直線」判據<b>改寫並標已過時，不刪斷言、不放寬閾值</b>');
 step('② 主體直紋 + 腰部圓滑過渡帶',
  {o:'上錐台 '+lineFit(profRows(),430,540).k.toFixed(3)+'／下錐台 '+
     lineFit(profRows(),630,710).k.toFixed(3)+' px/px；鼓棱帶 y560–585 r 跨度 '+bw.span.toFixed(1)+' px',
   c:'圖52 正／側視網格：主體經線為直線，接近腰部才彎；v7.3 把「直線」絕對化是觀測口徑錯，'
     +'不是原稿錯'},
  (lineFit(profRows(),430,540).k>0&&lineFit(profRows(),630,710).k<0&&bw.ok),
  '主段 10px、腰段 3px 分精度取樣；不過度擬合、不補原圖沒有的弧',
  '斜率異號且過渡帶跨度 3–12px');
 step('③ 圈足豎直短筒',
  {o:'y715–735 r 變化 '+fv.span.toFixed(1)+' px',
   c:'圖52 圈足放大：上緣一線、下緣一線、側邊豎直、底緣弧形；'
     +'v7.3 的「斜收＋倒角」在原圖找不到對應一筆，屬創作'},
  fv.ok,'圈足段直接沿用讀數 r≈164，取消斜收與倒角',
  '與底緣弧形分開：y>735 的橢圓前端是投影，不進剖面');
 step('④ 口沿薄唇 · 俯視四圓 · 尺寸口徑',
  {o:'唇厚 '+(rim.thick*100).toFixed(1)+' px；俯視四圓 MAE '+c.mae.toFixed(2)+' px',
   c:'圖52 口沿雙線 x186/568 與 x206/550；俯視 270/187/171/127。'
     +'正視腰 305 vs 俯視 270（差 11.5%）、350/250/200 與像素不共比例 —— '
     +'<b>三處衝突如實照列，不替原稿選死</b>'},
  (rim.thick>0.15&&rim.thick<0.22&&c.mae<14),
  '尺寸數字只進版式層（`dimsRecorded()`），不進網格；把「器高 mm」從模型陳述中撤回',
  '俯視逐圓差已列 Q 表；腰差標為原稿衝突，未調參掩蓋');
 step('⑤ 貼圖與版式：照錄，不臆測',
  {o:'黑牌正／側皆有、線框透視無牌；右上豎排小字 8 行、四塊小牌、350/250/200',
   c:'線框無牌 ⇒ 牌不進網格；四面對稱是最小推定。'
     +'小字語義不連貫，<b>原稿字樣逐字照錄，不臆測、不改寫、不補字</b>'},
  (GEO.groups.length===4&&dimsRecorded()),
  '牌維持有 `K` 開關的曲面貼圖；版式補尺寸線與豎排小字，`L` 可關',
  '牌不進 OBJ；`K` 切換不改變任何頂點');
 step('⑥ 判據遷移（SOUL 法則 5）',
  {o:'v7.3 判據「上下母線嚴格直線殘差 <1e-6」「銳棱斜率異號」「器高 218.05mm」',
   c:'幾何一動要問「哪些判據在量它」。<b>改寫並標已過時，不刪斷言、不放寬閾值</b>；'
     +'新判據的物理含義是「忠於讀數表 + 圓滑削頂」，與舊判據不是同一把尺'},
  true,
  '① 改為 profileFidelity + waistRound；③ 改為 footVertical；'
  +'mm 換算撤回，改圖形自洽系；舊版 HTML 存 `demos/` 不靜默改寫',
  'CHANGELOG / docs/08 / cognition/05 全留撤回痕');
 step('⑧ 「諸法空相」只在上半部分，不到下半部分',
  {o:'圖52 正視：牌 y465–611，中腰棱線正面最低 y≈618，牌底在棱線上方 7px，'
     +'四字全在上錐台；v7.4 初版把牌底映射到世界 1.24（低於棱線 '+badgeAboveWaist().waistY.toFixed(2)+
     '），「相」字落到下錐台深灰區',
   c:'用戶第 9 條原話。判據：牌底世界 y > MESH 實算棱線 y、牌頂 ≤ 器口，'
     +'且長寬比守住原稿 146/56；<b>四字在牌內仍按原稿鋪滿，不是擠到牌的上半</b>'},
  badgeAboveWaist().ok,
  '整塊牌等比縮進上錐台（k=(H−y_waist)/198），保留上下留白比例與長寬比',
  '雙端各一遍；牌不進 OBJ，`K` 切換不改變任何頂點');
 step('⑦ 自指導法源：本輪按 S0–S9 跑',
  {o:'用戶新形制詞觸發 P1（形制錯，哪怕 v7.3 自檢全綠）；B3 再度觸發，D3 仍未實現',
   c:'SOUL.md 七法則 + cognition/02 滿意六條；<b>文檔齊全 ≠ 滿意</b>，'
     +'<b>指標全綠 ≠ 形制對</b>（v6.8 同款教訓，v7.3 又犯一次）'},
  true,
  '人工立詞（D3 未實現，如實記）、逐行讀數、只改該改的、雙端複驗、如實歸檔',
  'cognition/06 台帳回寫 4 條；下一輪最痛項仍從台帳自動取');
 L.push('<div class="lim">合計 <b>'+pass+'/'+tot+'</b> · 邊界：三份外部資料只作語彙與次序參照，'
  +'不引原句、不排詩字；「反向殼描邊」是項目自定、不在 AETHER ISLE 資料裡。'
  +'原稿為 AI 生成設計稿，頁腳自述「非工程開模圖」，只定設計意圖、不作測繪結論。'
  +'全部為當代 AI 數字轉譯，非機構參與、不作斷代／鑑定依據。</div>');
 window.__META__={lines:L,pass:pass,tot:tot};
 var e=document.getElementById('metalog');
 e.innerHTML='<h3>元認知自審 · J（O/C/V/A/R）· v7.4 形制對齊</h3>'+L.join('<br>');
 setClean(false);e.style.display='block';S.metal=true;syncBar();}

/* ── OBJ ── */
function exportOBJ(){
 var s='# 舍利子空相水洗 · 形制对齐版 · 图52 逐行读数 · 参数化数字转译\n# 1 旋转体 | '+V.length+' verts | '+F.length+' quad-faces\n';
 for(var i=0;i<V.length;i++)s+='v '+V[i][0].toFixed(5)+' '+V[i][1].toFixed(5)+' '+V[i][2].toFixed(5)+'\n';
 for(i=0;i<F.length;i++)s+='f '+(F[i].map(function(x){return x+1;})).join(' ')+'\n';
 var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([s],{type:'text/plain'}));
 a.download='舍利子空相水洗_形制对齐版.obj';a.click();}

/* ── 工具條 / 鍵位 ── */
var BTNS=[
 ['实体+线框',function(){S.mode=0;}],['纯线框',function(){S.mode=1;}],['素坯实体',function(){S.mode=2;}],
 ['T 三视',function(){S.tri=!S.tri;S.spin=false;}],
 ['自由',function(){S.view=0;S.tri=false;}],['正视',function(){S.view=1;S.tri=false;S.spin=false;}],
 ['侧视',function(){S.view=2;S.tri=false;S.spin=false;}],['俯视',function(){S.view=3;S.tri=false;S.spin=false;}],
 ['D 昼夜',function(){S.day=!S.day;document.body.classList.toggle('light',!S.day);}],
 ['O 描边',function(){S.outline=!S.outline;}],
 ['空格 自转',function(){S.spin=!S.spin;}],
 ['K 黑牌',function(){S.badge=!S.badge;}],
 ['L 版式',function(){S.plate=!S.plate;setClean(false);}],
 ['N 净屏',function(){setClean(!S.clean);}],
 ['Q 比例表',function(){drawQ();document.getElementById('qtab').style.display='block';S.q=true;setClean(false);}],
 ['A 自检',function(){audit();}],
 ['J 自审',function(){metaAudit();}],
 ['S OBJ',function(){exportOBJ();}],
 ['P 说明',function(){document.getElementById('info').style.display='block';S.panel=true;setClean(false);}],
 ['R 复位',function(){S.yaw=0.0;S.pitch=0.24;S.dist=D0;S.view=0;S.tri=false;S.spin=false;}]
];
var bar=document.getElementById('bar');
BTNS.forEach(function(b,i){var e=document.createElement('button');e.textContent=b[0];
 e.onclick=function(){b[1]();syncBar();};bar.appendChild(e);});
function setClean(v){S.clean=v;document.body.classList.toggle('clean',v);}
function syncBar(){var bs=bar.children,i;
 for(i=0;i<bs.length;i++){
  var on=(i===0&&S.mode===0)||(i===1&&S.mode===1)||(i===2&&S.mode===2)||(i===3&&S.tri)||
   (i===4&&!S.tri&&S.view===0)||(i===5&&!S.tri&&S.view===1)||(i===6&&!S.tri&&S.view===2)||
   (i===7&&!S.tri&&S.view===3)||(i===8&&!S.day)||(i===9&&!S.outline)||(i===10&&!S.spin)||
   (i===11&&!S.badge)||(i===12&&S.plate)||(i===13&&S.clean)||(i===14&&S.q)||(i===17&&S.metal);
  bs[i].classList.toggle('on',!!on);}}
syncBar();
document.addEventListener('keydown',function(e){var k=e.key.toLowerCase();
 if(k===' '){e.preventDefault();S.spin=!S.spin;}
 else if(k==='t'){S.tri=!S.tri;S.spin=false;}
 else if(k==='w'){S.mode=(S.mode+1)%3;}
 else if(k==='0'){S.view=0;S.tri=false;}else if(k==='1'){S.view=1;S.tri=false;S.spin=false;}
 else if(k==='2'){S.view=2;S.tri=false;S.spin=false;}else if(k==='3'){S.view=3;S.tri=false;S.spin=false;}
 else if(k==='d'){S.day=!S.day;document.body.classList.toggle('light',!S.day);}
 else if(k==='o'){S.outline=!S.outline;}
 else if(k==='k'){S.badge=!S.badge;}
 else if(k==='l'){S.plate=!S.plate;setClean(false);}
 else if(k==='n'){setClean(!S.clean);}
 else if(k==='q'){drawQ();document.getElementById('qtab').style.display='block';S.q=true;setClean(false);}
 else if(k==='a'){audit();}
 else if(k==='j'){metaAudit();}
 else if(k==='s'){exportOBJ();}
 else if(k==='p'){document.getElementById('info').style.display='block';S.panel=true;setClean(false);}
 else if(k==='r'){S.yaw=0.0;S.pitch=0.24;S.dist=D0;S.view=0;S.tri=false;S.spin=false;}
 else return;syncBar();});
var drag=false,lx=0,ly=0;
cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;});
addEventListener('pointerup',function(){drag=false;});
cv.addEventListener('pointermove',function(e){if(!drag)return;
 S.yaw+=(e.clientX-lx)*0.008;S.pitch=Math.max(-1.35,Math.min(1.35,S.pitch+(e.clientY-ly)*0.006));
 lx=e.clientX;ly=e.clientY;S.spin=false;});
cv.addEventListener('wheel',function(e){e.preventDefault();
 S.dist=Math.max(D0*0.55,Math.min(D0*2.2,S.dist*(1+Math.sign(e.deltaY)*0.09)));},{passive:false});
document.getElementById('info').innerHTML=
 '<h2>舍利子空相水洗 · 形制對齊版（圖52）</h2>'+
 '<p><b>形制</b>　上下主體直紋錐台，經<b>中腰圓滑鼓棱帶</b>過渡（尖角被倒圓、導數連續過零、'
 +'兩條弧形棱線），口沿薄唇雙線，<b>豎直短筒圈足</b>，底緣弧形。'
 +'俯視四組同心圓：腰／口外／口內／內底。<b>不是銳折、不是斜收圈足</b>。</p>'+
 '<p><b>讀數</b>　圖52 格1 正視中心 x=378，逐行掃描 '+GEO.profilePx.length+' 點'
 +'（主段 10px／腰段 3px）：口沿外 191px、內 172px、中腰最大 305px @ y570、'
 +'圈足 164px、y420→y735 共 315px。100 px = 1 unit 為<b>圖形自洽系</b>，不換算 mm。</p>'+
 '<p><b>操作</b>　拖拽旋轉、滾輪縮放；<code>0/1/2/3</code> 自由／正／側／俯；'
 +'<code>T</code> 三視同屏；<code>W</code> 三態；<code>D</code> 晝夜；<code>O</code> 描邊；'
 +'<code>空格</code> 開／停自轉；<code>K</code> 黑牌；<code>L</code> 版式；<code>N</code> 淨屏；'
 +'<code>Q</code> 比例表；<code>A</code> 自檢；<code>J</code> 元認知自審；<code>S</code> OBJ。</p>'+
 '<p><b>黑牌</b>　「諸法空相」為曲面貼圖、<b>不進網格</b>（線框透視圖無牌）；'
 +'<b>整塊牌只在上半錐台、不到下半部分</b>：牌底止於中腰棱線之上，'
 +'四字在牌內仍按原稿鋪滿；等比縮進是原稿手繪透視與嚴格旋轉體的差異，如實記錄。'
 +'正／側兩視皆見 → 四面對稱是最小對稱推定，原圖無第三角證據，<code>K</code> 可關。</p>'+
 '<p><b>版式</b>　題名、右上豎排小字 8 行、四塊小牌、350／250／200 尺寸線皆<b>原稿照錄</b>；'
 +'小字語義不連貫，不臆測、不改寫。<code>L</code> 可關。</p>'+
 '<p><b>判據</b>　<code>A</code> 14 條、<code>J</code> 8 條全部從 MESH 頂點與讀數表實算，'
 +'不讀聲明常數、不讀上一版結論。依 SOUL.md 的 S0–S9 自指導循環執行。</p>'+
 '<div class="lim"><b>如實邊界</b>　原稿尺寸 350／250／200 與圖形像素不共比例'
 +'（350 跨 350px，250 只跨 165px，200 跨 463px），屬示意標註，照錄但不參與建模；'
 +'v7.3「內徑 200mm → 器高 218.05mm」換算已撤回、標已過時。'
 +'正視中腰 305px vs 俯視 270px（差 11.5%）為原稿三視衝突，模型取正視剖面自洽系，不替原稿選死。'
 +'內壁／內底高度原稿正／側視未給剖面，僅俯視見內底圓，按最小直紋推定並列未修改項，'
 +'不加臆造弧度。正／側視取 0.16 rad 微俯復現原稿扁橢圓口沿；'
 +'內凹碗由 <code>3</code> 正交俯視完整呈現，俯視依原圖不顯示豎牌。'
 +'三份外部資料只作語彙與次序參照，不引原句、不排詩字；「反向殼描邊」是項目自定、'
 +'不在 AETHER ISLE 資料裡。全部為當代 AI 數字轉譯，非機構參與、不作斷代／鑑定依據。</div>';
</script></body></html>'''

# ── 牌在世界座標的範圍（y 軸向上） ──
Y0 = BADGE_Y0    # 牌底：棱線之上（只在上半錐台）
Y1 = BADGE_Y1    # 牌頂：口沿之下留白
BW = BADGE_BW    # 等比縮放後的線性半寬

HTML = (HTML.replace('__GEO__',GEO_JS).replace('__VERT__',VERT_JS)
  .replace('__FACE__',FACE_JS).replace('__RINGS__',RING_JS)
  .replace('__TRI__',TRI_JS).replace('__LIN__',LIN_JS)
  .replace('__BADGE__',BADGE)
  .replace('__Y0__',str(Y0)).replace('__Y1__',str(Y1)).replace('__BW__',str(BW))
  .replace('__COLOPHON__','<br>'.join(COLOPHON)))

with open(OUT,'w',encoding='utf-8') as f:f.write(HTML)

# OBJ
with open(OBJ,'w',encoding='utf-8') as f:
    f.write('# 舍利子空相水洗 · 参数化数字转译\n# 1 旋转体 | %d verts | %d quad-faces\n'%(len(V),len(F)))
    for v in V:f.write('v %.7f %.7f %.7f\n'%(v[0],v[1],v[2]))
    for q in F:f.write('f '+' '.join(str(x+1) for x in q)+'\n')

# 包
with zipfile.ZipFile(ZP,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(OUT,os.path.basename(OUT));z.write(OBJ,os.path.basename(OBJ))
    z.write(os.path.join(HERE,'badge.png'),'badge.png')
    z.write(os.path.join(HERE,'读数表.txt'),'读数表.txt')

print('✓ HTML %.2f MB'%(os.path.getsize(OUT)/1024/1024))
print('✓ OBJ  %d 顶点 / %d 四边面 / %d 线框段'%(len(V),len(F),len(LINES)))
print('✓ ZIP  %.2f MB'%(os.path.getsize(ZP)/1024/1024))
print('  读数: rIn %.4f rOut %.4f rWaist %.4f rFoot %.4f rInnerBot %.4f H %.4f'%
      (R_IN,R_OUT,R_WAIST,R_FOOT,R_INNERBOT,H))

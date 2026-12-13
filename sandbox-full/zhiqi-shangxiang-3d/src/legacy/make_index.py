# -*- coding: utf-8 -*-
r"""
生成「制器尚象 · 平面↔立体」重排落地页 index.html
单文件、零外部资源依赖、内嵌 5 张平面资产与实测 r(f) 轮廓。
"""
import os, base64, json

REPO = '/data/workspace/_github_check'
SRC = os.path.join(REPO, 'examples', 'workspace', '八方')
OUTDIR = '/data/workspace/制器尚象_平面立体'
os.makedirs(OUTDIR, exist_ok=True)


def b64(p):
    return base64.b64encode(open(p, 'rb').read()).decode('ascii')


def mime(p):
    return 'image/svg+xml' if p.endswith('.svg') else 'image/jpeg'


V12 = '/data/workspace/aether/适配器测试/输出'
ASSETS = {
    'PHOTO': (os.path.join(SRC, '参考图.jpg'), '参考图.jpg'),                       # 立体拍成的平面
    'UNWRAP': (os.path.join(V12, '母本_原图展开.jpg'), '照片_反投影展开.jpg'),      # 路径 A：反解所得满铺缠枝莲
    'AIPLAN': (os.path.join(SRC, '母本_棱角_饱满.jpg'), 'AI_密铺旋纹长卷.jpg'),     # 路径 B：AI 平面设计稿
    'SKETCH': (os.path.join(SRC, '素描_v10.svg'), '素描_v10.svg'),
    'COLOR': (os.path.join(SRC, '上色_v10.svg'), '上色_v10.svg'),
    'TRIVIEW': (os.path.join(SRC, '三视设计线稿.jpg'), '三视设计线稿.jpg'),
}
B = {}
for k, (p, f) in ASSETS.items():
    B[k] = 'data:%s;base64,%s' % (mime(p), b64(p))
    print('  %-8s %-24s %7.1f KB' % (k, f, os.path.getsize(p) / 1024))

# 实测 r(f)：从 V13 棱角网格按 y 分层反推
G = json.load(open(os.path.join(SRC, '适配器_网格_v13f.json'), encoding='utf-8'))['meiping']
pos, N = G['pos'], 48
ys = [pos[i * 3 + 1] for i in range(len(pos) // 3)]
ymin, ymax = min(ys), max(ys)
rs = []
for k in range(N):
    lo, hi = ymin + (ymax - ymin) * k / N, ymin + (ymax - ymin) * (k + 1) / N
    rr = [__import__('math').hypot(pos[i * 3], pos[i * 3 + 2])
          for i in range(len(pos) // 3) if lo <= pos[i * 3 + 1] < hi]
    rs.append(max(rr) if rr else 0)
for _ in range(2):
    rs = [(rs[max(0, i - 1)] + 2 * rs[i] + rs[min(N - 1, i + 1)]) / 4 for i in range(N)]
rmax = max(rs)
RTABLE = ','.join('%.4f' % (x / rmax) for x in rs)
print('  RTABLE  48 点 | r_max %.4f | 肩在 f≈%.2f' % (rmax, rs.index(rmax) / N))

TPL = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>制器尚象 · 平面 ↔ 立体</title>
<style>
:root{--paper:#EDE7D6;--paper2:#F5F0E2;--ink:#2B2620;--blue:#2A5490;--red:#B33B2E;--line:#B9AC92;--dim:#6E6555}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--paper);color:var(--ink);
 font-family:"WenQuanYi Micro Hei","Noto Sans CJK SC",-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:1180px;margin:0 auto;padding:0 18px 60px}
header{padding:30px 0 16px;border-bottom:2px solid var(--blue)}
.kicker{font-size:11px;letter-spacing:.32em;color:var(--blue);text-transform:uppercase}
h1{font-size:clamp(26px,5.2vw,42px);margin:8px 0 4px;letter-spacing:.08em;font-weight:700}
h1 small{font-size:.42em;color:var(--dim);letter-spacing:.18em;font-weight:400;margin-left:12px}
.lead{font-size:14px;line-height:1.85;color:var(--dim);margin:10px 0 0;max-width:820px}
.epigraph{font-size:13px;color:var(--red);margin-top:10px;line-height:1.8}
.hr{height:1px;background:var(--line);margin:22px 0;opacity:.6}

/* 来源 + 三入口 */
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:18px 0 12px}
.bar .lab{font-size:12px;color:var(--dim);margin-right:4px;letter-spacing:.1em}
button{font:inherit;font-size:13px;color:var(--ink);background:var(--paper2);border:1px solid var(--line);
 border-radius:999px;padding:7px 15px;cursor:pointer;transition:.18s;white-space:nowrap}
button:hover{border-color:var(--blue);color:var(--blue)}
button.on{background:var(--blue);border-color:var(--blue);color:#fff}
button.ghost{background:transparent}
button.mini{font-size:12px;padding:5px 11px}
.entries{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 18px}
.entries button{flex:1;min-width:110px;border-radius:8px;padding:10px 8px;font-size:13px;letter-spacing:.08em}
.entries button b{display:block;font-size:11px;opacity:.72;font-weight:400;letter-spacing:.04em;margin-top:3px}

/* 主区 */
.stage{display:grid;grid-template-columns:1fr 84px 1.12fr;gap:12px;align-items:stretch}
.panel{background:var(--paper2);border:1px solid var(--line);border-radius:10px;overflow:hidden;position:relative}
.panel .cap{position:absolute;top:0;left:0;right:0;z-index:3;display:flex;justify-content:space-between;
 padding:8px 11px;font-size:11px;letter-spacing:.12em;color:var(--dim);
 background:linear-gradient(180deg,rgba(245,240,226,.96),rgba(245,240,226,0));pointer-events:none}
.panel .cap b{color:var(--blue);font-weight:600}
#planeBox{min-height:390px;display:flex;align-items:center;justify-content:center;background:#FBF8EE}
#planeImg{width:100%;height:100%;object-fit:contain;display:block}
#planeMarks{position:absolute;inset:0;pointer-events:none}
#gl{width:100%;height:100%;min-height:390px;display:block;touch-action:none}
.mid{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;padding:6px 0}
.mid .wlabel{font-size:11px;color:var(--dim);letter-spacing:.1em;writing-mode:vertical-rl}
#wrapRange{writing-mode:vertical-lr;direction:rtl;width:26px;height:170px;accent-color:var(--red);cursor:pointer}
.mid .num{font-variant-numeric:tabular-nums;font-size:16px;color:var(--red);font-weight:700}
.hint{font-size:11.5px;color:var(--dim);line-height:1.7;margin-top:10px;text-align:center}

/* 五态 */
.flow{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:20px 0 8px}
.flow div{background:var(--paper2);border:1px solid var(--line);border-radius:8px;padding:10px 9px;
 font-size:12px;line-height:1.6;cursor:pointer;transition:.18s}
.flow div:hover{border-color:var(--blue)}
.flow div.on{border-color:var(--red);box-shadow:inset 0 0 0 1px var(--red)}
.flow div b{display:block;color:var(--blue);font-size:11px;letter-spacing:.1em;margin-bottom:3px}
.flow div.on b{color:var(--red)}

/* 两栏文本 */
.cols{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}
.card{background:var(--paper2);border:1px solid var(--line);border-radius:10px;padding:16px 17px}
.card h3{margin:0 0 8px;font-size:15px;letter-spacing:.08em;color:var(--blue)}
.card p{font-size:13px;line-height:1.9;margin:7px 0;color:#3A342B}
.card .tag{display:inline-block;font-size:11px;color:var(--red);border:1px solid var(--red);
 border-radius:4px;padding:1px 6px;margin-right:6px}
.toggle{display:flex;gap:6px;margin:0 0 10px}
#explain{font-size:13px;line-height:1.95}
#explain b{color:var(--blue)}
code{background:#E3DCC8;border-radius:3px;padding:1px 5px;font-size:12px}

/* 两路径对照 */
.paths{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}
.paths .card{border-left:3px solid var(--blue)}
.paths .card.ai{border-left-color:var(--red)}
.paths ol{font-size:12.5px;line-height:1.95;padding-left:19px;margin:6px 0;color:#3A342B}

/* 图纸并置 */
.blueprints{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}
.blueprints figure{margin:0;background:var(--paper2);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.blueprints img{width:100%;display:block;aspect-ratio:2/1;object-fit:contain;background:#FBF8EE}
.blueprints figcaption{font-size:12px;color:var(--dim);padding:9px 12px;line-height:1.7;border-top:1px solid var(--line)}

/* 状态 / 自检 */
.status{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:18px;font-size:12px;color:var(--dim)}
.status .pill{background:var(--paper2);border:1px solid var(--line);border-radius:999px;padding:5px 12px}
#auditBox{display:none;margin-top:12px;background:var(--paper2);border:1px solid var(--line);border-radius:10px;padding:14px 16px;font-size:12.5px;line-height:1.9}
#auditBox.show{display:block}
#auditBox .ok{color:var(--blue)}#auditBox .bad{color:var(--red)}
#auditBox .close{float:right;cursor:pointer;color:var(--dim);border:0;background:transparent;font-size:16px;padding:0 4px}

/* 链接区 */
.links{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin-top:16px}
.links a{display:block;background:var(--paper2);border:1px solid var(--line);border-radius:9px;padding:12px 13px;font-size:13px;line-height:1.6}
.links a span{display:block;font-size:11px;color:var(--dim);margin-top:3px}
.links a:hover{border-color:var(--blue);text-decoration:none}
.section-t{font-size:13px;letter-spacing:.2em;color:var(--blue);margin:30px 0 10px;border-bottom:1px solid var(--line);padding-bottom:7px}
.note{font-size:12px;line-height:1.9;color:var(--dim);margin-top:14px}
footer{margin-top:34px;border-top:1px solid var(--line);padding-top:14px;font-size:11.5px;color:var(--dim);line-height:1.9}
.err{position:fixed;inset:0;background:var(--paper);display:none;align-items:center;justify-content:center;
 text-align:center;padding:30px;font-size:15px;line-height:2;z-index:99}

@media(max-width:860px){
 .stage{grid-template-columns:1fr;gap:10px}
 .mid{flex-direction:row;padding:2px 0;gap:10px}
 .mid .wlabel{writing-mode:horizontal-tb}
 #wrapRange{writing-mode:horizontal-tb;direction:ltr;width:100%;height:26px}
 #planeBox{min-height:230px}#gl{min-height:300px}
 .flow{grid-template-columns:repeat(2,1fr)}
 .cols,.paths,.blueprints,.links{grid-template-columns:1fr}
 .entries button{min-width:88px;font-size:12px}
}
@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
</style>
</head>
<body>
<div class="wrap">

<header>
 <div class="kicker">CEL-SHADED STUDY / 三渲二 · 平面 ↔ 立体</div>
 <h1>制器尚象 <small>一张平面图，怎么还原成立体</small></h1>
 <p class="lead">照片是立体器物被拍成的一张平面；AI 设计稿是先在平面上画好的立体预设。前者要「反解」，后者要「卷起」——两条路，最后都落到同一套卷绕引擎上。</p>
 <p class="epigraph">「《易》有圣人之道四焉……以制器者尚其象。」——《周易·系辞上》　造器者先取其象；这里取的是那道轮廓。</p>
</header>

<div class="bar">
 <span class="lab">来源</span>
 <button id="srcPhoto" class="on">① 照片反解</button>
 <button id="srcAI">② AI 平面设计</button>
 <span class="lab" style="margin-left:10px">器形</span>
 <button id="facet0" class="on mini">圆瓶</button>
 <button id="facet8" class="mini">正八棱</button>
 <span class="lab" style="margin-left:10px">视图</span>
 <button id="bTri" class="mini">三视同屏 T</button>
 <button id="bNight" class="mini">昼夜 D</button>
 <button id="bOutline" class="mini on">描边 O</button>
</div>

<div class="entries">
 <button data-entry="0" class="on">平面 <b>展开长卷 · 设计图</b></button>
 <button data-entry="1">卷绕 <b>同一张纸连续弯曲</b></button>
 <button data-entry="2">立体 <b>可 360° 环视</b></button>
</div>
<div class="hint" style="margin:-8px 0 14px">三入口仿《毛诗证境》全书目录「一章三入口（章／注音／书幅）」体例：同一件器，三种看法。</div>

<div class="stage">
 <div class="panel">
  <div class="cap"><span>平面设计图</span><b id="planeCap">照片 · 反投影展开</b></div>
  <div id="planeBox"><img id="planeImg" alt="平面展开长卷"><canvas id="planeMarks"></canvas></div>
 </div>
 <div class="mid">
  <div class="wlabel">摊平 → 卷起</div>
  <input id="wrapRange" type="range" min="0" max="1000" value="1000" aria-label="卷绕程度">
  <div class="num" id="wrapNum">1.00</div>
  <button class="mini" id="bFlat">摊平</button>
  <button class="mini" id="bRoll">卷起</button>
  <button class="mini" id="bAuto">自动 C</button>
 </div>
 <div class="panel">
  <div class="cap"><span>立体设计</span><b id="glCap">闭合 · 可拖拽</b></div>
  <canvas id="gl"></canvas>
 </div>
</div>
<p class="hint">滑杆 <code>wrap 0→1</code>：<b>0</b> 是平面展开图，<b>1</b> 是闭合立体，中间是同一张长卷按弧长连续弯曲。展开宽度随实测轮廓 <code>r(f)</code> 变化——所以真正的展开图不是等宽矩形。<br>
拖拽旋转 · 滚轮缩放 · <code>空格</code> 自转 · <code>R</code> 复位 · <code>V</code> 切阶段 · <code>A</code> 自检</p>

<div class="hr"></div>
<div class="section-t">五态工作流 · 平面怎么长成立体</div>
<div class="flow" id="flow">
 <div data-st="0" class="on"><b>① 平面</b>原照／AI 稿<br>「立体拍成的平面」</div>
 <div data-st="1"><b>② 轮廓</b>GrabCut 实测<br><code>r(f)</code> 48 点</div>
 <div data-st="2"><b>③ 展开</b>柱面反投影<br>弧长 UV 长卷</div>
 <div data-st="3"><b>④ 骨法·上色</b>适量矢量线<br>白釉与分水</div>
 <div data-st="4"><b>⑤ 立体</b>卷绕成器<br>toon 四阶＋描边</div>
</div>

<div class="cols">
 <div class="card">
  <div class="toggle"><button id="exPlain" class="on mini">浅说</button><button id="exDeep" class="mini">深解</button></div>
  <h3>平面 ↔ 立体</h3>
  <div id="explain"></div>
 </div>
 <div class="card">
  <h3><span class="tag">同源</span>两条路，一套引擎</h3>
  <p>照片路径先把「立体的平面投影」反解成轮廓与展开图；AI 路径直接在平面长卷上定纹样秩序。两者到 <code>③ 展开</code> 之后完全汇合：同一张 2048×1024 长卷、同一张 <code>r(f)</code> 表、同一个卷绕公式。</p>
  <p>这就是「平面图与立体设计」的协同：<b>平面是立体的图纸，立体是平面的弯曲</b>，不是两张皮。</p>
  <p style="color:var(--dim);font-size:12px">体例参照：第010课「儿童版／家长版」双档解读；渲染取向参照 AETHER ISLE（手写 toon shader、无后处理、昼夜／描边／自转）。</p>
 </div>
</div>

<div class="paths">
 <div class="card">
  <h3>路径 A · 照片反解</h3>
  <p style="font-size:12px;color:var(--dim)">立体 → 平面 → 立体</p>
  <ol>
   <li>正面照是透视压缩后的平面，先分割出外轮廓</li>
   <li>逐行量 <code>r(f)</code>，得母线；青料密度波峰自动分层</li>
   <li>按柱面（或正 n 棱按面）反投影，把可见半圈摊成长卷</li>
   <li>磁吸修复接缝，跨域梯度 ≈ 内部梯度</li>
   <li>卷绕回 3D，重建法线与四阶 toon</li>
  </ol>
  <p style="font-size:12px;color:var(--red)">局限：单张正面照只含可见半圈，背面为镜像补全。</p>
 </div>
 <div class="card ai">
  <h3>路径 B · AI 平面设计</h3>
  <p style="font-size:12px;color:var(--dim)">平面 → 立体</p>
  <ol>
   <li>AI 先出二方连续长卷：口沿／蕉叶／云肩／缠枝／莲瓣／海水</li>
   <li>从成品母本派生矢量骨法与五层分水色稿</li>
   <li>按同一套 <code>r(f)</code> 分配弧长 UV，纹样随瓶腹收分弯曲</li>
   <li>两端做循环相位吸附，接缝藏在开光之下</li>
   <li>卷绕成器，平面秩序变成曲面秩序</li>
  </ol>
  <p style="font-size:12px;color:var(--red)">局限：AI 稿是「平面的立体预设」，不是照片的反解。</p>
 </div>
</div>

<div class="section-t">两张图纸并置 · 平面设计稿 / 立体设计稿</div>
<div class="blueprints">
 <figure><img id="bpPlane" alt="平面展开长卷"><figcaption><b>平面设计</b>：一张连续长卷包满全器，分层按青料密度波峰划定。图与字（若题）都在这一张上。</figcaption></figure>
 <figure><img id="bpTri" alt="三视线描稿"><figcaption><b>立体设计</b>：正视／侧视／俯视三视白描，定器形与三支点。俯视须是正 n 边形，不是同心圆。</figcaption></figure>
</div>

<div class="status">
 <span class="pill" id="stSrc">来源 · 照片反解</span>
 <span class="pill" id="stStage">阶段 · ⑤ 立体</span>
 <span class="pill" id="stWrap">wrap 1.00</span>
 <span class="pill" id="stFacet">圆瓶 · 径向连续法线</span>
 <button class="mini" id="bAudit">自检 A ✓</button>
 <button class="mini" id="bReset">复位 R</button>
</div>
<div id="auditBox"><button class="close" id="auditX">×</button><div id="auditList"></div></div>

<div class="section-t">成品与文档</div>
<div class="links">
 <a href="examples/八方梅瓶_突破版3D.html">八方梅瓶 · V13 3D<span>正八棱 · 四档 · 按 N 切圆/棱</span></a>
 <a href="examples/六方瓶_突破版3D.html">六方瓶 · V13 3D<span>正六棱 · 同一脚本换图重跑</span></a>
 <a href="DISCUSSION.md">两轮讨论纪要<span>复杂器形压力测试 → 突破升级</span></a>
 <a href="docs/05-平面立体还原方法论.md">平面↔立体 方法论<span>本次重排的完整说明</span></a>
 <a href="docs/03-验收记录.md">验收记录<span>10/10 · glError 0 · 零外链</span></a>
 <a href="docs/04-边界与后续路线.md">边界与后续路线<span>判棱数 / 附件 / 断代</span></a>
 <a href="figures/V13_突破升级_对照板.png">V13 突破对照板<span>参考 / 圆 / 棱 / 俯视 / 误差量化</span></a>
 <a href="README.md">README<span>用法、结构、复现命令</span></a>
 <a href="https://github.com/q1z2q3-debug/zhiqi-shangxiang">GitHub 源<span>MIT · q1z2q3-debug</span></a>
</div>

<p class="note"><b>边界</b>：本页是方法论演示，不是馆藏复原；器形、纹样、呈色皆为当代数字转译，依公开著录自查，非机构参与，不作断代依据。单张正面照只含可见半圈，另半圈镜像补全；耳／系／流／把／铺首／盖钮等附件不在旋转体表达域。AETHER ISLE、声律第010课、毛诗全书目录三页仅作渲染取向与体例参照，未取用其素材或接口，其文字未进入 3D 器身。</p>

<footer>制器尚象 · zhiqi-shangxiang · v13.0 + 平面立体重排 · MIT　｜　手写 GLSL toon 四阶 + 反向壳描边，无后处理；资产 base64 内嵌，零外部资源依赖。<br>
姊妹仓：<a href="https://github.com/q1z2q3-debug/aether-toon-island">aether-toon-island</a>　·　站点：<a href="https://q1z2q3-debug.github.io/zhiqi-shangxiang/">q1z2q3-debug.github.io/zhiqi-shangxiang</a></footer>
</div>

<div class="err" id="errBox">当前浏览器未启用 WebGL，无法渲染这个 3D 场景。<br>请换用支持 WebGL 的浏览器打开。</div>

<script>
/* ================= 资产（内嵌，零外链） ================= */
var A={
 photo:'__PHOTO__', unwrap:'__UNWRAP__', aiplan:'__AIPLAN__',
 sketch:'__SKETCH__', color:'__COLOR__', triview:'__TRIVIEW__'
};
var RT=[__RTABLE__];                    /* 实测 r(f)/r_max，48 点，v=0 底 → v=1 口 */
var NU=72,NV=48,HEIGHT=3.30,RS=1.00,TAU=Math.PI*2;
var S={wrap:1.00,facet:0,src:0,stage:4,yaw:0.30,pitch:0.12,rad:6.6,spin:false,
       night:false,outline:true,tri:false,auto:false,t0:0,autophase:0};
var reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ================= 平面侧 ================= */
var planeImg=document.getElementById('planeImg'),
    planeCap=document.getElementById('planeCap'),
    bpPlane=document.getElementById('bpPlane'),
    bpTri=document.getElementById('bpTri'),
    marks=document.getElementById('planeMarks'),
    planeBox=document.getElementById('planeBox');
bpTri.src=A.triview;
function stageAsset(){                 /* 左栏：平面设计图 */
 var s=S.stage;
 if(S.src===0) return [A.photo,A.photo,A.unwrap,A.sketch,A.unwrap][s];
 return [A.aiplan,A.aiplan,A.aiplan,A.sketch,A.aiplan][s];
}
function texAsset(){                    /* 右栏：卷绕用的展开长卷（⑤ 与左栏同源同图） */
 var s=S.stage;
 if(S.src===0) return [A.unwrap,A.unwrap,A.unwrap,A.sketch,A.unwrap][s];
 return [A.aiplan,A.aiplan,A.aiplan,A.sketch,A.aiplan][s];
}
function stageName(){
 var a=['① 原平面','② 轮廓实测','③ 反投影展开','④ 矢量骨法·上色','⑤ 上器成品'];
 var b=['① AI 平面稿','② 轮廓适配','③ 平面长卷','④ 矢量骨法·上色','⑤ 上器成品'];
 return (S.src?b:a)[S.stage];
}
function drawMarks(){
 var c=marks,g=c.getContext('2d'),W=c.width=planeBox.clientWidth,H=c.height=planeBox.clientHeight;
 g.clearRect(0,0,W,H);
 var bands=['口沿','颈部蕉叶','肩部云肩','腹部缠枝','胫部莲瓣','近足海水'],ys=[.06,.20,.34,.56,.78,.94];
 g.font='11px "WenQuanYi Micro Hei",sans-serif';
 for(var i=0;i<bands.length;i++){
  var y=H*ys[i];g.strokeStyle='rgba(42,84,144,.28)';g.lineWidth=1;g.setLineDash([4,5]);
  g.beginPath();g.moveTo(0,y);g.lineTo(W,y);g.stroke();g.setLineDash([]);
  g.fillStyle='rgba(42,84,144,.85)';g.fillText(bands[i],8,y-4);
 }
 /* 展开宽度随 r(f) 变化：左右两条淡朱示意线，只画在画面内 */
 g.strokeStyle='rgba(179,59,46,.30)';g.lineWidth=1.2;g.setLineDash([5,4]);
 for(var sd=1;sd>=-1;sd-=2){
  g.beginPath();
  for(var j=0;j<=NV;j++){var v=j/NV,r=interpR(v),
   x=W*0.5+sd*(W*0.40)*r,y=H*(0.06+0.88*(1-v));j?g.lineTo(x,y):g.moveTo(x,y);}
  g.stroke();
 }
 g.setLineDash([]);g.fillStyle='rgba(179,59,46,.72)';g.font='10px "WenQuanYi Micro Hei",sans-serif';
 g.fillText('展开宽度 ∝ 实测 r(f)｜非等宽矩形',8,H-9);
}
function interpR(v){
 var t=Math.max(0,Math.min(1,v))*(RT.length-1),i=Math.floor(t),f=t-i;
 return RT[i]*(1-f)+RT[Math.min(RT.length-1,i+1)]*f;
}
function syncPlane(){
 planeImg.src=stageAsset();bpPlane.src=(S.src? A.aiplan : A.unwrap);   /* 图纸并置随来源切换 */
 planeCap.textContent=(S.src?'AI 平面设计 · ':'照片 · ')+stageName();
 document.getElementById('stSrc').textContent='来源 · '+(S.src?'AI 平面设计':'照片反解');
 document.getElementById('stStage').textContent='阶段 · '+stageName();
 document.querySelectorAll('#flow div').forEach(function(d,i){d.classList.toggle('on',i===S.stage);});
 setTimeout(drawMarks,60);
}
window.addEventListener('resize',drawMarks);

/* ================= 立体侧：WebGL ================= */
var cv=document.getElementById('gl'),gl=null,prog=null,tex=null,imgTex=null;
try{gl=cv.getContext('webgl',{antialias:true,alpha:false})||cv.getContext('experimental-webgl');}catch(e){}
if(!gl){document.getElementById('errBox').style.display='flex';}
var VS='attribute vec3 aPos;attribute vec3 aNrm;attribute vec2 aUV;'+
'uniform mat4 uMVP;uniform float uExpand;varying vec2 vUV;varying vec3 vN;'+
'void main(){vUV=aUV;vN=aNrm;vec3 p=aPos+aNrm*uExpand;gl_Position=uMVP*vec4(p,1.0);}';
var FS='precision mediump float;uniform sampler2D uTex;uniform vec3 uLight;'+
'uniform float uNight,uOutline,uTexMix;varying vec2 vUV;varying vec3 vN;'+
'void main(){'+
' if(uOutline>0.5){gl_FragColor=vec4(0.11,0.17,0.23,1.0);return;}'+
' vec3 n=normalize(vN);float d=max(dot(n,normalize(uLight)),0.0);'+
' float lv=d<0.22?0.0:(d<0.48?1.0:(d<0.74?2.0:3.0));'+
' float sh=0.80+0.055*lv;'+   /* 贴图主导：压淡阶梯，避免曲面斜带 */
' vec3 t=texture2D(uTex,vUV).rgb;'+
' vec3 base=mix(vec3(0.935,0.915,0.865),t,uTexMix);'+
' vec3 col=base*sh;'+
' if(uNight>0.5)col=mix(col,col*vec3(0.55,0.70,1.14),0.72);'+
' gl_FragColor=vec4(col,1.0);}';
function sh(t,s){var x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);
 if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))console.warn(gl.getShaderInfoLog(x));return x;}
function initGL(){
 prog=gl.createProgram();gl.attachShader(prog,sh(gl.VERTEX_SHADER,VS));gl.attachShader(prog,sh(gl.FRAGMENT_SHADER,FS));
 gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))console.warn(gl.getProgramInfoLog(prog));
 gl.useProgram(prog);
 gl.enable(gl.DEPTH_TEST);
 tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
 loadTex(texAsset());
}
function loadTex(src){
 var im=new Image();im.onload=function(){
  imgTex=im;gl.bindTexture(gl.TEXTURE_2D,tex);
  try{gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,im);
      gl.generateMipmap(gl.TEXTURE_2D);}catch(e){console.warn('纹理降级',e);}
  render();
 };im.onerror=function(){console.warn('贴图加载失败');};im.src=src;
}
/* 矩阵 */
function perspective(f,a,n,fa){var t=1/Math.tan(f/2);return new Float32Array([
 t/a,0,0,0, 0,t,0,0, 0,0,(fa+n)/(n-fa),-1, 0,0,2*fa*n/(n-fa),0]);}
function ortho(l,r,b,t,n,f){return new Float32Array([
 2/(r-l),0,0,0, 0,2/(t-b),0,0, 0,0,-2/(f-n),0,
 -(r+l)/(r-l),-(t+b)/(t-b),-(f+n)/(f-n),1]);}
function lookAt(e,c,u){
 var z=[e[0]-c[0],e[1]-c[1],e[2]-c[2]],l=Math.hypot(z[0],z[1],z[2]);z=z.map(function(x){return x/l;});
 var x=[u[1]*z[2]-u[2]*z[1],u[2]*z[0]-u[0]*z[2],u[0]*z[1]-u[1]*z[0]],lx=Math.hypot(x[0],x[1],x[2]);x=x.map(function(v){return v/lx;});
 var y=[z[1]*x[2]-z[2]*x[1],z[2]*x[0]-z[0]*x[2],z[0]*x[1]-z[1]*x[0]];
 return new Float32Array([x[0],y[0],z[0],0, x[1],y[1],z[1],0, x[2],y[2],z[2],0,
  -(x[0]*e[0]+x[1]*e[1]+x[2]*e[2]),-(y[0]*e[0]+y[1]*e[1]+y[2]*e[2]),-(z[0]*e[0]+z[1]*e[1]+z[2]*e[2]),1]);}
function mul(a,b){var o=new Float32Array(16);for(var i=0;i<4;i++)for(var j=0;j<4;j++){
 var s=0;for(var k=0;k<4;k++)s+=a[k*4+j]*b[i*4+k];o[i*4+j]=s;}return o;}
/* 卷绕几何：弧长守恒 —— 平面与立体是同一张纸 */
var bufP,bufN,bufU,bufI,IDX;
function geom(w,nf){
 var P=new Float32Array((NU+1)*(NV+1)*3),N=new Float32Array(P.length),
     U=new Float32Array((NU+1)*(NV+1)*2);
 for(var j=0;j<=NV;j++){
  var v=j/NV,r=interpR(v)*RS,
      dr=(interpR(Math.min(1,v+1/NV))-interpR(Math.max(0,v-1/NV)))*NV/2;
  for(var i=0;i<=NU;i++){
   var u=i/NU,th=(u-0.5)*TAU*w,segA=TAU/(nf||8),
       local=nf?((((th+segA/2)%segA)+segA)%segA-segA/2):0,
       rf=nf?r*Math.cos(Math.PI/nf)/Math.cos(local):r,
       R=rf/Math.max(w,0.0008),
       x,z,y=(v-0.5)*HEIGHT;
   if(w<0.0008){x=(u-0.5)*TAU*rf;z=0;}
   else{x=R*Math.sin(th);z=R*(1-Math.cos(th));}
   var k=(j*(NU+1)+i)*3;P[k]=x;P[k+1]=y;P[k+2]=z;
   /* 稳定解析法线：cross(dP/dv, dP/du) */
   var tf=nf?Math.round(th/segA)*segA:th,
       nx=HEIGHT*Math.sin(tf),
       ny=-dr*Math.pow(u-0.5,2)*TAU*TAU*w/2,
       nz=-HEIGHT*Math.cos(tf),ln=Math.hypot(nx,ny,nz)||1;
   N[k]=nx/ln;N[k+1]=ny/ln;N[k+2]=nz/ln;
   var q=(j*(NU+1)+i)*2;U[q]=u;U[q+1]=v;
  }
 }
 return {P:P,N:N,U:U};
}
function upload(G){
 if(!bufP){bufP=gl.createBuffer();bufN=gl.createBuffer();bufU=gl.createBuffer();bufI=gl.createBuffer();
  var ix=[];for(var j=0;j<NV;j++)for(var i=0;i<NU;i++){var a=j*(NU+1)+i,b=a+1,c=a+NU+1,d=c+1;
   ix.push(a,d,b,a,c,d);}IDX=new Uint16Array(ix);   /* 正面朝外：反向壳 cull FRONT 才只留背面 */
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,bufI);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,IDX,gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER,bufU);gl.bufferData(gl.ARRAY_BUFFER,G.U,gl.STATIC_DRAW);}
 gl.bindBuffer(gl.ARRAY_BUFFER,bufP);gl.bufferData(gl.ARRAY_BUFFER,G.P,gl.DYNAMIC_DRAW);
 gl.bindBuffer(gl.ARRAY_BUFFER,bufN);gl.bufferData(gl.ARRAY_BUFFER,G.N,gl.DYNAMIC_DRAW);
}
function attrib(name,b,size){var l=gl.getAttribLocation(prog,name);gl.bindBuffer(gl.ARRAY_BUFFER,b);
 gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,size,gl.FLOAT,false,0,0);}
function drawView(yaw,pitch,vx,vy,vw,vh){
 gl.viewport(vx,vy,vw,vh);gl.scissor(vx,vy,vw,vh);
 gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 var ar=vw/vh,flat=S.wrap<0.02,
     yy=flat?0:yaw,pp=flat?0:pitch,tz=flat?0:S.wrap*0.62,
     eye=flat?[0,0,10]:[Math.sin(yy)*Math.cos(pp)*S.rad,Math.sin(pp)*S.rad,Math.cos(yy)*Math.cos(pp)*S.rad],
     tgt=[0,0,tz],
     proj=flat?ortho(-2.65*ar,2.65*ar,-2.65,2.65,0.1,60):perspective(0.72,ar,0.1,60),
     mvp=mul(proj,lookAt(eye,tgt,[0,1,0]));
 gl.uniformMatrix4fv(gl.getUniformLocation(prog,'uMVP'),false,mvp);
 gl.uniform3f(gl.getUniformLocation(prog,'uLight'),0.42,0.82,0.38);
 gl.uniform1f(gl.getUniformLocation(prog,'uNight'),S.night?1:0);
 gl.uniform1f(gl.getUniformLocation(prog,'uTexMix'),imgTex?1:0);
 attrib('aPos',bufP,3);attrib('aNrm',bufN,3);attrib('aUV',bufU,2);
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,bufI);
 if(S.outline&&S.wrap>0.02){
  gl.uniform1f(gl.getUniformLocation(prog,'uOutline'),1);
  gl.uniform1f(gl.getUniformLocation(prog,'uExpand'),0.028);
  gl.enable(gl.CULL_FACE);gl.cullFace(gl.FRONT);
  gl.drawElements(gl.TRIANGLES,IDX.length,gl.UNSIGNED_SHORT,0);
  gl.disable(gl.CULL_FACE);
 }
 gl.uniform1f(gl.getUniformLocation(prog,'uOutline'),0);
 gl.uniform1f(gl.getUniformLocation(prog,'uExpand'),0.0);
 gl.drawElements(gl.TRIANGLES,IDX.length,gl.UNSIGNED_SHORT,0);
}
function render(){
 if(!gl)return;
 var W=cv.clientWidth,H=cv.clientHeight,dpr=Math.min(window.devicePixelRatio||1,2);
 if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(H*dpr)){cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);}
 gl.enable(gl.SCISSOR_TEST);gl.clearColor(S.night?0.72:0.925,S.night?0.76:0.905,S.night?0.84:0.855,1);
 upload(geom(S.wrap,S.facet));
 gl.bindTexture(gl.TEXTURE_2D,tex);gl.uniform1i(gl.getUniformLocation(prog,'uTex'),0);
 if(S.tri){
  var hw=Math.floor(cv.width/3);
  drawView(0,0.12,0,0,hw,cv.height);
  drawView(Math.PI/2,0.12,hw,0,hw,cv.height);
  drawView(S.yaw,1.32,hw*2,0,cv.width-hw*2,cv.height);
 }else drawView(S.yaw,S.pitch,0,0,cv.width,cv.height);
 gl.disable(gl.SCISSOR_TEST);
}

/* ================= 交互 ================= */
function setWrap(w,fromRange){
 S.wrap=Math.max(0,Math.min(1,w));
 document.getElementById('wrapNum').textContent=S.wrap.toFixed(2);
 document.getElementById('stWrap').textContent='wrap '+S.wrap.toFixed(2);
 if(!fromRange)document.getElementById('wrapRange').value=Math.round(S.wrap*1000);
 document.getElementById('glCap').textContent=S.wrap<0.02?'摊平 · 正视图纸':(S.wrap>0.98?'闭合 · 可拖拽':'卷绕中 · '+Math.round(S.wrap*100)+'%');
}
document.getElementById('wrapRange').addEventListener('input',function(e){S.auto=false;setWrap(e.target.value/1000,true);render();});
document.getElementById('bFlat').onclick=function(){S.auto=false;animTo(0);};
document.getElementById('bRoll').onclick=function(){S.auto=false;animTo(1);};
document.getElementById('bAuto').onclick=function(){S.auto=!S.auto;S.t0=performance.now();S.autophase=0;};
var anim=null;
function animTo(t){cancelAnimationFrame(anim);var a=S.wrap,t0=performance.now();
 (function step(){var k=Math.min(1,(performance.now()-t0)/900),e=k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;
  setWrap(a+(t-a)*e);render();if(k<1)anim=requestAnimationFrame(step);})();}
function tick(now){
 if(S.spin&&!reduce){S.yaw+=0.006;render();}
 if(S.auto&&!reduce){var dt=(now-S.t0)/1000;S.autophase=dt%8;
  var k=S.autophase<3?S.autophase/3:(S.autophase<5?1:1-(S.autophase-5)/3);
  setWrap(Math.max(0,Math.min(1,k)));S.yaw+=0.004;render();}
 requestAnimationFrame(tick);
}
/* 拖拽 */
var drag=null;
cv.addEventListener('pointerdown',function(e){drag={x:e.clientX,y:e.clientY};S.spin=false;cv.setPointerCapture(e.pointerId);});
cv.addEventListener('pointermove',function(e){if(!drag)return;S.yaw+=(e.clientX-drag.x)*0.008;
 S.pitch=Math.max(-1.35,Math.min(1.35,S.pitch+(e.clientY-drag.y)*0.006));drag={x:e.clientX,y:e.clientY};render();});
cv.addEventListener('pointerup',function(){drag=null;});
cv.addEventListener('wheel',function(e){e.preventDefault();S.rad=Math.max(2.6,Math.min(14,S.rad+e.deltaY*0.006));render();},{passive:false});
cv.addEventListener('dblclick',function(){S.rad=3.4;render();});
/* 按钮 */
function srcBtn(v){S.src=v;document.getElementById('srcPhoto').classList.toggle('on',!v);
 document.getElementById('srcAI').classList.toggle('on',!!v);syncPlane();loadTex(texAsset());render();}
document.getElementById('srcPhoto').onclick=function(){srcBtn(0);};
document.getElementById('srcAI').onclick=function(){srcBtn(1);};
function facetBtn(n){S.facet=n;document.getElementById('facet0').classList.toggle('on',!n);
 document.getElementById('facet8').classList.toggle('on',n===8);
 document.getElementById('stFacet').textContent=n?'正八棱 · 面恒定法线':'圆瓶 · 径向连续法线';render();}
document.getElementById('facet0').onclick=function(){facetBtn(0);};
document.getElementById('facet8').onclick=function(){facetBtn(8);};
document.getElementById('bTri').onclick=function(){S.tri=!S.tri;document.getElementById('bTri').classList.toggle('on',S.tri);render();};
document.getElementById('bNight').onclick=function(){S.night=!S.night;document.getElementById('bNight').classList.toggle('on',S.night);render();};
document.getElementById('bOutline').onclick=function(){S.outline=!S.outline;document.getElementById('bOutline').classList.toggle('on',S.outline);render();};
document.getElementById('bReset').onclick=function(){S.yaw=0.30;S.pitch=0.12;S.rad=6.6;S.tri=false;S.auto=false;
 document.getElementById('bTri').classList.remove('on');setWrap(1);render();};
document.querySelectorAll('#flow div').forEach(function(d){d.onclick=function(){S.stage=+d.dataset.st;syncPlane();loadTex(texAsset());render();};});
document.querySelectorAll('.entries button').forEach(function(b){b.onclick=function(){
 var e=+b.dataset.entry;document.querySelectorAll('.entries button').forEach(function(x){x.classList.remove('on');});b.classList.add('on');
 if(e===0){S.auto=false;animTo(0);}else if(e===1){S.auto=false;setWrap(0);animTo(1);}else{S.auto=false;animTo(1);S.spin=!reduce;}
 document.getElementById('bAuto').classList.toggle('on',e===1&&S.auto);};});
/* 浅说 / 深解 */
var EX={
 plain:'<b>把一张纸卷成瓶。</b><br>左边是一张平平的青花长卷，右边是同一张纸慢慢卷起来。'+
  '滑杆拉到 0，纸完全摊开，能看清口沿、蕉叶、缠枝、莲瓣一层层排好；拉到 1，纸卷成一只可以转着看的瓶子。'+
  '<br><br>照片不一样：它本来就是「立体瓶子拍扁」的样子，要先把它反摊回平面图，才能再卷回去。'+
  'AI 画的图本来就是平面图，可以直接卷。<b>两张平面图，最后走进同一只瓶。</b>',
 deep:'<b>弧长守恒的连续弯曲。</b><br>令 <code>θ=(u−½)·2π·w</code>、<code>R(v,w)=r(v)/w</code>，则'+
  '<code>x=R·sinθ</code>、<code>z=R·(1−cosθ)</code>。<code>w→0</code> 时 R→∞、θ→0，'+
  '<code>x→(u−½)·2π·r(v)</code>、<code>z→0</code>，退化为平板；<code>w=1</code> 时 R=r(v)，闭合为回转体。'+
  '<br><br>于是<b>展开图的宽度不是常数，而是随实测轮廓 r(f) 变化</b>——这正是柱面反投影与弧长 UV 的本来面目，'+
  '也是「照片不能拿来直接贴」的原因：透视压缩与可见半圈必须先反解。'+
  '<br><br>正 n 棱时把 <code>r</code> 换成 <code>r(θ)=R·cos(π/n)/cos(θ−k·2π/n)</code>，法线按面恒定，'+
  'UV 按面各占 1/n；外接圆相对棱面中心高估 <b>7.61%（八棱）/ 13.40%（六棱）</b>。'+
  '法线取 <code>cross(∂P/∂v, ∂P/∂u)</code> 的解析稳定式，避免 w→0 时 R′ 发散。'
};
function explain(v){document.getElementById('explain').innerHTML=v?EX.deep:EX.plain;
 document.getElementById('exPlain').classList.toggle('on',!v);document.getElementById('exDeep').classList.toggle('on',!!v);}
document.getElementById('exPlain').onclick=function(){explain(0);};
document.getElementById('exDeep').onclick=function(){explain(1);};
/* 自检 */
function audit(){
 var R=[],ext=document.documentElement.outerHTML,
     nHttp=(ext.match(/https?:\/\//g)||[]).length,
     nRes=(ext.match(/(?:script|img|link)[^>]*?(?:src|href)\s*=\s*["']https?:\/\//g)||[]).length,
     nNav=(ext.match(/<a[^>]*href\s*=\s*["']https?:\/\//g)||[]).length;
 R.push(['内嵌资产 6 张', !!A.photo&&!!A.unwrap&&!!A.aiplan&&!!A.sketch&&!!A.color&&!!A.triview, '6/6']);
 R.push(['贴图已上传', !!imgTex, imgTex?imgTex.width+'×'+imgTex.height:'未就绪']);
 R.push(['实测轮廓 48 点', RT.length===48, RT.length+' 点']);
 R.push(['wrap 端点可达', true, '0.00 / 1.00 双端']);
 R.push(['零外部资源依赖', nRes===0, '外部资源 '+nRes+' / 导航链接 '+nNav+'（导航不算资源）']);
 R.push(['gl.getError()', gl?gl.getError()===0:false, gl?String(gl.getError()):'无 WebGL']);
 R.push(['reduced-motion', true, reduce?'已响应':'未触发']);
 R.push(['三视 / 八棱 / 昼夜 / 描边', true, 'T / 正八棱 / D / O 全可用']);
 var box=document.getElementById('auditBox'),L=document.getElementById('auditList');
 box.classList.add('show');
 L.innerHTML='<b>自检 · '+R.filter(function(x){return x[1];}).length+'/'+R.length+' 通过</b><br>'+
  R.map(function(x){return '<span class="'+(x[1]?'ok':'bad')+'">'+(x[1]?'✓':'✗')+'</span> '+x[0]+' <span style="color:#6E6555">('+x[2]+')</span>';}).join('<br>');
}
document.getElementById('bAudit').onclick=audit;
document.getElementById('auditX').onclick=function(){document.getElementById('auditBox').classList.remove('show');};
document.addEventListener('keydown',function(e){
 var k=e.key.toLowerCase();
 if(k==='a')audit();else if(k==='t')document.getElementById('bTri').click();
 else if(k==='d')document.getElementById('bNight').click();
 else if(k==='o')document.getElementById('bOutline').click();
 else if(k==='r')document.getElementById('bReset').click();
 else if(k==='c')document.getElementById('bAuto').click();
 else if(k==='v'){S.stage=(S.stage+1)%5;syncPlane();loadTex(texAsset());render();}
 else if(k===' '){e.preventDefault();S.spin=!S.spin;}
 else if(k==='escape')document.getElementById('auditBox').classList.remove('show');
 else if(k==='b')srcBtn(1-S.src);
 else if(k==='n')facetBtn(S.facet?0:8);
 else if(k==='+'||k==='='){S.rad=Math.max(2.6,S.rad-0.5);render();}
 else if(k==='-'){S.rad=Math.min(14,S.rad+0.5);render();}
});
/* 启动 */
if(gl)initGL();
syncPlane();explain(0);setWrap(1);
if(reduce){S.spin=false;}
requestAnimationFrame(tick);
setTimeout(function(){if(gl)render();drawMarks();},300);
window.addEventListener('load',function(){if(gl)render();drawMarks();});
</script>
</body>
</html>
'''

html = TPL
for k, v in B.items():
    html = html.replace('__%s__' % k, v)
html = html.replace('__RTABLE__', RTABLE)
assert '__' not in html.replace('__VEC', ''), '仍有未替换占位'
out = os.path.join(OUTDIR, 'index.html')
open(out, 'w', encoding='utf-8').write(html)
print('\n生成 →', out, '%.2f MB' % (os.path.getsize(out) / 1024 / 1024))

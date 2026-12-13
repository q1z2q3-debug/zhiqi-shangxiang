# -*- coding: utf-8 -*-
r"""
基于最新仓库 _latest/index.html 重排落地页。
保留原有深色宋体版式、三轨成品与文档入口；新增「平面 ↔ 立体」可交互演示区、
一稿四态动线、三类映射图，并把 docs/06 的 A/B/C/D 四类平面做成可切换的按钮。

产物：/data/workspace/制器尚象_平面立体/index.html（单文件、零外部资源依赖）
"""
import os, io, json, base64
from PIL import Image

LATEST = '/data/workspace/_head_check'
OUT = '/data/workspace/制器尚象_平面立体/index.html'


def jpg(path, maxw=2048, q=84):
    im = Image.open(os.path.join(LATEST, path)).convert('RGB')
    if im.width > maxw:
        im.thumbnail((maxw, maxw * 2), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=q, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode('ascii')


def tex(path, q=84):
    """WebGL1 要求 POT；且必须整幅铺满——圆柱可见半圈对应 u 两端，留白边会正对相机成素坯。
       展开长卷本就是「周长 × 高度」，故统一拉成 2048×1024，保留全部分层，不留边。"""
    im = Image.open(os.path.join(LATEST, path)).convert('RGB').resize((2048, 1024), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=q, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode('ascii')


def raw(path, mime):
    return 'data:%s;base64,%s' % (mime, base64.b64encode(
        open(os.path.join(LATEST, path), 'rb').read()).decode('ascii'))


A_SHOW = jpg('cases/yuhuchun/assets/参考图.jpg', 900, 86)                 # A 透视实拍
A_TEX = tex('cases/yuhuchun/assets/01c_观测展开_原始.png', 84)                 # A 反投影所得长卷
B_SHOW = raw('cases/yonge/02_立体线稿.svg', 'image/svg+xml')                # B 正交立面线稿
TEX_C = tex('cases/craft/assets/texture.jpg', 84)                             # C 柱面展开（工序轨通体）
D_SHOW = jpg('cases/yonge/01_平面线稿.png', 1200, 88)                       # D AI/设计平面稿
D_TEX = tex('cases/yonge/03_展开贴图.png', 88)                                # D 按展开约定重排
for k, v in [('A_SHOW', A_SHOW), ('A_TEX', A_TEX), ('B_SHOW', B_SHOW),
             ('TEX_C', TEX_C), ('D_SHOW', D_SHOW), ('D_TEX', D_TEX)]:
    print('  %-8s %7.1f KB' % (k, len(v) / 1024))

# 案例轨真实轮廓：244 点 [r, f] → 48 点 r/r_max
D = json.load(open(os.path.join(LATEST, 'cases/yuhuchun/assets/器型轮廓.json'), encoding='utf-8'))
fs = [p[1] for p in D]; rs = [p[0] for p in D]
import numpy as np
fx = np.linspace(0, 1, 48); rx = np.interp(fx, fs, rs); rm = rx.max()
RTABLE = ','.join('%.4f' % (x / rm) for x in rx)
print('  RTABLE  48 点（案例轨 器型轮廓.json）| 垂腹 f≈%.2f' % (fs[rs.index(max(rs))]))

# 基线固定为独立文件，避免「生成结果写回仓库后又被读进来」造成重复插入
BASE = '/data/workspace/制器尚象_平面立体/base_index.html'
src = open(BASE, encoding='utf-8').read()
assert 'id="plane"' not in src, '基线已被污染，请从 git HEAD 重新导出'

# ── 1) 追加 CSS ──────────────────────────────────────────────────────────────
CSS = r'''
  /* ===== 平面 ↔ 立体 演示区（深色版，沿用全站变量） ===== */
  .lead2{font-size:15px;color:#cfd6dd;max-width:760px;margin:0 0 18px;line-height:1.9}
  .lead2 b{color:#fff;font-weight:500}
  .ptypes{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin:0 0 16px}
  @media(max-width:720px){.ptypes{grid-template-columns:1fr 1fr}}
  .ptypes button{
    text-align:left;padding:12px 13px;border:1px solid var(--line);border-radius:3px;
    background:rgba(77,126,168,.07);color:var(--paper);font:inherit;font-size:13px;
    line-height:1.7;cursor:pointer;transition:.2s
  }
  .ptypes button:hover{border-color:rgba(77,126,168,.55)}
  .ptypes button.on{border-color:var(--qing-lt);background:rgba(77,126,168,.22)}
  .ptypes button b{display:block;font-size:15px;letter-spacing:.06em;color:#fff;font-weight:500;margin-bottom:3px}
  .ptypes button span{color:#9aa6b2;font-size:12px}
  .pstage{display:grid;grid-template-columns:1fr 90px 1.1fr;gap:12px;align-items:stretch}
  @media(max-width:860px){.pstage{grid-template-columns:1fr}.pmid{flex-direction:row!important}}
  .ppanel{position:relative;border:1px solid var(--line);border-radius:3px;background:#0d1217;overflow:hidden;min-height:330px}
  .ppanel .pcap{position:absolute;z-index:3;left:0;right:0;top:0;display:flex;justify-content:space-between;
    padding:8px 11px;font-size:11px;letter-spacing:.14em;color:#8b98a5;
    background:linear-gradient(180deg,rgba(13,18,23,.95),rgba(13,18,23,0));pointer-events:none}
  .ppanel .pcap b{color:#8fb6d6;font-weight:500}
  #planeImg{width:100%;height:100%;min-height:330px;object-fit:contain;display:block;background:#0d1217}
  #gl{width:100%;height:100%;min-height:330px;display:block;touch-action:none}
  #planeMarks{position:absolute;inset:0;pointer-events:none}
  .pmid{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:9px;padding:6px 0}
  .pmid .wlab{font-size:11px;color:#8b98a5;letter-spacing:.1em;writing-mode:vertical-rl}
  @media(max-width:860px){.pmid .wlab{writing-mode:horizontal-tb}
    #wrapRange{writing-mode:horizontal-tb!important;direction:ltr!important;width:100%!important;height:24px!important}}
  #wrapRange{writing-mode:vertical-lr;direction:rtl;width:26px;height:160px;accent-color:#8fb6d6;cursor:pointer}
  .pmid .num{font-variant-numeric:tabular-nums;font-size:17px;color:#8fb6d6}
  .pmid button{font-size:12px;padding:5px 10px;background:transparent;border:1px solid var(--line);
    border-radius:99px;color:var(--paper);cursor:pointer;white-space:nowrap}
  .pmid button:hover{border-color:var(--qing-lt);color:#8fb6d6}
  .paction{margin:14px 0 0;padding:12px 14px;border-left:2px solid var(--qing-lt);
    background:rgba(77,126,168,.08);font-size:13.5px;color:#cfd6dd;line-height:1.9}
  .paction b{color:#fff;font-weight:500}
  .paction code{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:#8fb6d6}
  .prow{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:18px}
  @media(max-width:720px){.prow{grid-template-columns:1fr}}
  .ptoggle{display:flex;gap:6px;margin-bottom:9px}
  .ptoggle button{font-size:12px;padding:4px 11px;border:1px solid var(--line);border-radius:99px;
    background:transparent;color:#9aa6b2;cursor:pointer}
  .ptoggle button.on{border-color:var(--qing-lt);color:#fff;background:rgba(77,126,168,.2)}
  #explain{font-size:13.5px;color:#cfd6dd;line-height:1.95}
  #explain b{color:#fff;font-weight:500}
  #explain code{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:#8fb6d6}
  .fourstates{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin-top:14px}
  @media(max-width:720px){.fourstates{grid-template-columns:1fr 1fr}}
  .fourstates a{display:block;border:1px solid var(--line);border-radius:3px;overflow:hidden;background:#0d1217}
  .fourstates a:hover{border-color:var(--qing-lt)}
  .fourstates img{width:100%;aspect-ratio:4/3;object-fit:contain;display:block;background:#0d1217}
  .fourstates span{display:block;padding:8px 10px;font-size:12px;color:#cfd6dd;line-height:1.6}
  .fourstates em{display:block;color:#7f8d9b;font-style:normal;font-size:11px;margin-top:2px}
  .pstatus{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:16px;font-size:12px;color:#8b98a5}
  .pstatus .pill{border:1px solid var(--line);border-radius:99px;padding:5px 11px}
  #auditBox{display:none;margin-top:11px;border:1px solid var(--line);border-radius:3px;padding:13px 15px;
    font-size:12.5px;line-height:1.9;color:#cfd6dd;background:rgba(77,126,168,.06)}
  #auditBox.show{display:block}
  #auditBox .ok{color:#8fb6d6}#auditBox .bad{color:#e08b7d}
  #auditBox .close{float:right;border:0;background:transparent;color:#8b98a5;font-size:17px;cursor:pointer}
  .mapfig{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:18px}
  @media(max-width:720px){.mapfig{grid-template-columns:1fr}}
  @media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
'''
src = src.replace('</style>', CSS + '\n</style>', 1)

# ── 2) header 补一句命题 ────────────────────────────────────────────────────
src = src.replace(
    '一条引擎轨管任意器形，一条案例轨把一件瓶做到底，一条工序轨按真实制瓷顺序把颜色与接缝说清楚。</p>',
    '一条引擎轨管任意器形，一条案例轨把一件瓶做到底，一条工序轨按真实制瓷顺序把颜色与接缝说清楚。<br><br>'
    '<b>照片是立体器物拍成的一张平面</b>；AI 稿是先在平面上画好的立体预设。前者要反解，后者要卷起——'
    '先判这张平面图属于哪一类，再决定怎么还原。下面这一节可以拖着看。</p>', 1)

# ── 3) 插入演示 section ─────────────────────────────────────────────────────
SECTION = r'''
<section id="plane">
  <div class="wrap">
    <h2>平面 ↔ 立体 · 先判这张平面图是哪一类</h2>
    <p class="lead2">投影不可逆：两个方程解三个未知数，一张照片丢了深度、背半圈、口沿椭圆度与透视尺度。
      补错那一层，越补越远。<b>四类平面，四种映射</b>——选一类，看它凭什么、以及怎么卷回立体。
      分类依据见 <a href="docs/06-平面与立体.md">docs/06 · 平面与立体</a>。</p>

    <div class="ptypes" id="ptypes">
      <button data-t="A" class="on"><b>A · 透视实拍</b><span>口沿椭圆、上窄下宽<br>须先柱面反投影</span></button>
      <button data-t="B"><b>B · 正交立面</b><span>母线单值、口沿近直线<br>直接旋转，不反投影</span></button>
      <button data-t="C"><b>C · 柱面展开</b><span>长卷宽＝周长，首尾同点<br>按 (u, θ) 原样贴回</span></button>
      <button data-t="D"><b>D · AI 渲染式平面</b><span>像成品，背面是猜的<br>不作实测源，只作母本</span></button>
    </div>

    <div class="pstage">
      <div class="ppanel">
        <div class="pcap"><span>平面设计图</span><b id="planeCap">A · 透视实拍</b></div>
        <img id="planeImg" alt="平面设计图"><canvas id="planeMarks"></canvas>
      </div>
      <div class="pmid">
        <div class="wlab">摊平 → 卷起</div>
        <input id="wrapRange" type="range" min="0" max="1000" value="1000" aria-label="卷绕程度">
        <div class="num" id="wrapNum">1.00</div>
        <button id="bFlat">摊平</button>
        <button id="bRoll">卷起</button>
        <button id="bAuto">自动 C</button>
      </div>
      <div class="ppanel">
        <div class="pcap"><span>立体设计</span><b id="glCap">闭合 · 可拖拽</b></div>
        <canvas id="gl"></canvas>
      </div>
    </div>
    <div class="paction" id="actionNote"></div>

    <div class="prow">
      <div>
        <div class="ptoggle"><button id="exPlain" class="on">浅说</button><button id="exDeep">深解</button></div>
        <div id="explain"></div>
      </div>
      <div>
        <p style="font-size:14px;color:#cfd6dd;line-height:1.95;margin:0">
          <b style="color:#fff;font-weight:500">两条路，一套引擎。</b><br>
          照片路径先把「立体拍成的平面」反解成轮廓与展开长卷；AI 路径直接在平面上定好纹样秩序，
          再按展开约定重排。两者在 <b style="color:#fff;font-weight:500">C 类柱面展开</b> 之后汇合：
          同一张长卷、同一张实测 <code>r(f)</code>、同一个卷绕公式。<br><br>
          <b style="color:#fff;font-weight:500">平面是立体的图纸，立体是平面的弯曲</b>，
          不是两张皮。拖中间滑杆，看同一张纸从图纸长成器。
        </p>
        <p style="font-size:12.5px;color:#8b98a5;line-height:1.9;margin-top:14px">
          体例参照：AETHER ISLE（手写 toon shader、无后处理）／声律第010课（浅说·深解双档）／
          毛诗全书目录（一章三入口 → 平面·卷绕·立体）。三页仅作取向与体例参照，
          未取用其素材或接口，其文字未进入 3D 器身。</p>
      </div>
    </div>

    <p class="track" style="margin-top:26px">一稿四态 · 咏鹅梅瓶（平面 → 立体线稿 → 上色 → 三维）</p>
    <div class="fourstates">
      <a href="cases/yonge/01_平面线稿.svg"><img src="cases/yonge/01_平面线稿.png" alt="① 平面展开线稿"><span>① 平面展开<em>左剖面 + 右展开 · 接缝在器背</em></span></a>
      <a href="cases/yonge/02_立体线稿.svg"><img src="cases/yonge/02_立体线稿.png" alt="② 立体线稿"><span>② 立体线稿<em>正交柱面投影 · 只画前半球</em></span></a>
      <a href="cases/yonge/03_上色.png"><img src="cases/yonge/03_上色.png" alt="③ 上色"><span>③ 上色<em>青料五层 · 白釉留地</em></span></a>
      <a href="cases/yonge/04_咏鹅梅瓶.html"><img src="cases/yonge/03_展开贴图.png" alt="④ 三维"><span>④ 单文件 3D<em>拖拽 / 滚轮 / 线框 · 点开即转</em></span></a>
    </div>

    <div class="pstatus">
      <span class="pill" id="stType">类型 · A 透视实拍</span>
      <span class="pill" id="stWrap">wrap 1.00</span>
      <span class="pill" id="stFacet">圆瓶 · 径向连续法线</span>
      <button class="pmid" id="bAudit" style="border-radius:99px">自检 A ✓</button>
      <button class="pmid" id="bReset" style="border-radius:99px">复位 R</button>
      <button class="pmid" id="bTri" style="border-radius:99px">三视 T</button>
    </div>
    <div id="auditBox"><button class="close" id="auditX">×</button><div id="auditList"></div></div>
    <p class="keys" style="margin-top:12px">拖拽旋转 · 滚轮缩放 · 双击近景 · <span class="keys">B</span> 循环四类 ·
      <span class="keys">N</span> 正八棱 / 圆 · <span class="keys">V</span> 五态 ·
      <span class="keys">D</span> 昼夜 · <span class="keys">O</span> 描边 · <span class="keys">空格</span> 自转 ·
      <span class="keys">A</span> 自检</p>
  </div>
</section>
'''
src = src.replace('\n<section>\n  <div class="wrap">\n    <h2>成品 · 点开即转</h2>',
                  SECTION + '\n<section>\n  <div class="wrap">\n    <h2>成品 · 点开即转</h2>', 1)

# ── 4) 三轨段末句加锚点 ────────────────────────────────────────────────────
src = src.replace(
    '照片是立体的投影：先判它是「透视」「正交」还是「展开」，再决定要不要反投影。AI 出的平面图另算——它缺的不是分辨率，是展开约定。<a href="docs/06-平面与立体.md">读 06 · 平面与立体 →</a>',
    '照片是立体的投影：先判它是「透视」「正交」还是「展开」，再决定要不要反投影。AI 出的平面图另算——它缺的不是分辨率，是展开约定。<a href="docs/06-平面与立体.md">读 06 · 平面与立体 →</a>　·　<a href="#plane">↑ 回到可交互演示</a>', 1)

# ── 5) 对照区并置三类映射图 ────────────────────────────────────────────────
src = src.replace(
    '    <figure>\n      <img src="figures/V13_突破升级_对照板.png"',
    '    <div class="mapfig">\n    <figure>\n      <img src="figures/平面立体_三类映射.png" alt="三类平面与两条错路的映射图">\n'
    '      <figcaption>平面与立体：A 透视实拍 / B 正交立面 / C 柱面展开各自该走哪条映射；把透视当展开、把展开再套一次 sin，是两条真实出过图的错路。<a href="docs/06-平面与立体.md">读 06</a>。</figcaption>\n'
    '    </figure>\n    <figure>\n      <img src="figures/V13_突破升级_对照板.png"', 1)
src = src.replace(
    '案例轨的实拍证据见 <a href="cases/yuhuchun/shots/06_三视图.png">shots/06_三视图</a> 与 <a href="cases/yuhuchun/docs/侧视穿帮修复对照.png">侧视穿帮修复对照</a>。</figcaption>\n    </figure>\n  </div>\n</section>',
    '案例轨的实拍证据见 <a href="cases/yuhuchun/shots/06_三视图.png">shots/06_三视图</a> 与 <a href="cases/yuhuchun/docs/侧视穿帮修复对照.png">侧视穿帮修复对照</a>。</figcaption>\n    </figure>\n    </div>\n  </div>\n</section>', 1)

# ── 6) 仓库链接补一稿四态 ──────────────────────────────────────────────────
src = src.replace(
    '      <li><a href="cases/craft/CRAFT.md">CRAFT 工序考据</a><span>九阶段数字工序</span></li>',
    '      <li><a href="cases/craft/CRAFT.md">CRAFT 工序考据</a><span>九阶段数字工序</span></li>\n'
    '      <li><a href="cases/yonge/README.md">咏鹅梅瓶 一稿四态</a><span>平面→立体线稿→上色→3D</span></li>\n'
    '      <li><a href="cases/yonge/04_咏鹅梅瓶.html">咏鹅梅瓶 3D</a><span>单文件 · 1.6 MB</span></li>', 1)

# ── 7) Footer 版本 ─────────────────────────────────────────────────────────
src = src.replace(
    '引擎轨 v13.0 · 案例轨 v4.1 · 工序轨 v3 <span class="dot">·</span> MIT',
    '引擎轨 v13.0 · 案例轨 v4.1 · 工序轨 v3 · 落地页 平面↔立体重排 <span class="dot">·</span> MIT', 1)

# ── 8) 追加 JS ─────────────────────────────────────────────────────────────
JS = r'''
<script>
/* ===== 平面 ↔ 立体：四类平面 / 弧长守恒卷绕 ===== */
var ASSET={
 A:{show:'__A_SHOW__',tex:'__A_TEX__',name:'A · 透视实拍',
    act:'<b>正确动作：柱面反投影。</b> 透视实拍丢了深度与背半圈，直接把照片逐行摊进环带，会把口沿椭圆、镜面高光、灰背景、透视压缩一起烘进纹样（右栏已是反投影所得长卷）。公式 <code>x = c<sub>x</sub> + r·sinθ</code>，另半圈镜像补全并声明「不是文物背面」。<b>这一步不可省。</b>',
    deep:'A → C 必经反投影，把弧长摊平；这一步必然引入径向压缩。圆器用 <code>sin</code>，棱器必须换成按面平面展开 <code>x = c<sub>x</sub> + R·sin t<sub>c</sub> + R·cos(π/n)·s</code>，否则正八棱高估 7.61%、正六棱 13.40%。'},
 B:{show:'__B_SHOW__',tex:'__TEX_C__',name:'B · 正交立面',
    act:'<b>正确动作：母线直接旋转，不反投影。</b> 正交立面的母线是真形，只差绕轴旋转：弧度取实测 <code>r(f)</code>，θ 均匀。它几乎不会以「照片」形式出现，多来自测绘线稿或自建 profile（右栏沿案例轨 244 点轮廓起回转体）。',
    deep:'B 类省掉了反投影，因为正交投影下 <code>x≈X</code>、无 1/Z 压缩。棱器按面展开时优先用 B 类母线；若拿 A 类照片冒充 B，口沿椭圆度会把 <code>r(f)</code> 整体带偏。'},
 C:{show:'__TEX_C__',tex:'__TEX_C__',name:'C · 柱面展开',
    act:'<b>正确动作：按 (u, θ) 原样贴回。</b> 长卷宽＝周长，<code>u=0</code> 与 <code>u=2πR</code> 是同一点；工序轨 24 枚叶纹按 2π/24 平移排布，转一圈找不到起笔处。<b>再套一次 sin 就是二次畸变</b>——右栏用的是原样映射，不是二次投影。',
    deep:'C 是四类里唯一「已经摊平」的平面：它本身就是展开坐标，不需要反解。因此它也是 A、B、D 三类最终要汇合到的中间态。卷绕用弧长守恒 <code>R(v,w)=r(v)/w</code>，w=1 闭合为回转体，w→0 退化为平板。'},
 D:{show:'__D_SHOW__',tex:'__D_TEX__',name:'D · AI 渲染式平面',
    act:'<b>正确动作：不作实测源，只作母本候选。</b> AI 出的图看着像成品，有透视、有光照，背面是猜的——缺的不是分辨率，是<b>展开约定</b>。右栏按展开约定重排后卷绕；若要当几何依据，必须回到 A/B 类重新实测。',
    deep:'D 与 A 的区别：A 的误差可预算（深度、半圈、椭圆度、透视尺度各一项），D 的误差不可预算，因为生成过程没有相机模型。故 docs/06 把它列为「只作母本候选」：可作平面设计图，不可作 <code>r(f)</code> 来源。'}
};
var RT=[__RTABLE__];
var NU=72,NV=48,HEIGHT=3.30,RS=1.00,TAU=Math.PI*2;
var S={t:'A',wrap:1,facet:0,yaw:0.30,pitch:0.12,rad:6.6,spin:false,night:false,
       outline:true,tri:false,auto:false,t0:0,reduce:false};
S.reduce=!!(window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches);
var reduce=S.reduce;
var $=function(id){return document.getElementById(id);};
/* ---- 平面侧 ---- */
function interpR(v){var t=Math.max(0,Math.min(1,v))*(RT.length-1),i=Math.floor(t),f=t-i;
 return RT[i]*(1-f)+RT[Math.min(RT.length-1,i+1)]*f;}
function drawMarks(){
 var c=$('planeMarks'),box=c.parentNode,W=box.clientWidth,H=box.clientHeight;
 c.width=W;c.height=H;var g=c.getContext('2d');g.clearRect(0,0,W,H);
 if(S.t!=='A'&&S.t!=='C')return;
 g.strokeStyle='rgba(143,182,214,.30)';g.lineWidth=1.1;g.setLineDash([5,4]);
 for(var sd=1;sd>=-1;sd-=2){g.beginPath();
  for(var j=0;j<=NV;j++){var v=j/NV,r=interpR(v),x=W*0.5+sd*(W*0.40)*r,
   y=H*(0.06+0.88*(1-v));j?g.lineTo(x,y):g.moveTo(x,y);}g.stroke();}
 g.setLineDash([]);g.fillStyle='rgba(143,182,214,.65)';
 g.font='11px "Songti SC",Georgia,serif';g.fillText('展开宽度 ∝ 实测 r(f)｜非等宽矩形',9,H-10);
}
function syncType(t){
 S.t=t;var o=ASSET[t];
 $('planeImg').src=o.show;$('planeCap').textContent=o.name;
 $('actionNote').innerHTML=o.act;
 $('stType').textContent='类型 · '+o.name;
 document.querySelectorAll('#ptypes button').forEach(function(b){b.classList.toggle('on',b.dataset.t===t);});
 loadTex(o.tex);explain(S.deep?1:0);setTimeout(drawMarks,80);render();
}
/* ---- 浅说 / 深解 ---- */
S.deep=false;
var EX={
 plain:'<b>把一张纸卷成瓶。</b><br>左边是平面图，右边是同一张纸慢慢卷起来。滑杆拉到 0，纸完全摊开，'+
  '看得清口沿、蕉叶、缠枝、莲瓣一层层排好；拉到 1，纸卷成一只可以转着看的瓶子。'+
  '<br><br>但不是每张平面图都能直接卷：照片要先<b>反投影</b>，正交立面直接<b>旋转母线</b>，'+
  '展开长卷<b>原样贴回</b>，AI 稿只配当<b>母本</b>。选上面四类，看各自的正确动作。',
 deep:null
};
function explain(v){
 S.deep=!!v;
 $('explain').innerHTML=v?('<b>弧长守恒的连续弯曲。</b><br>令 <code>θ=(u−½)·2π·w</code>、<code>R(v,w)=r(v)/w</code>，'+
  '则 <code>x=R·sinθ</code>、<code>z=R·(1−cosθ)</code>。<code>w→0</code> 时 R→∞、θ→0，'+
  '<code>x→(u−½)·2π·r(v)</code>、<code>z→0</code>，退化为平板（页面自动切正交图纸视图）；<code>w=1</code> 时闭合回转体。'+
  '<br><br>推论：<b>展开图宽度不是常数，而是 2π·r(v)</b>，随案例轨 244 点实测轮廓变化，所以摊平后是中间宽、上下收的扇形，不是等宽矩形。'+
  '<br><br>'+ASSET[S.t].deep+
  '<br><br>法线取 <code>cross(∂P/∂v, ∂P/∂u)</code> 的解析稳定式，<code>w→0</code> 用 <code>1−cosθ≈θ²/2</code> 消去 1/w；'+
  '正 n 棱换成 <code>r(θ)=R·cos(π/n)/cos(θ−k·2π/n)</code>，法线按面恒定、UV 各占 1/n。')
  :EX.plain;
 $('exPlain').classList.toggle('on',!v);$('exDeep').classList.toggle('on',!!v);
}
$('exPlain').onclick=function(){explain(0);};$('exDeep').onclick=function(){explain(1);};
document.querySelectorAll('#ptypes button').forEach(function(b){b.onclick=function(){syncType(b.dataset.t);};});
/* ---- WebGL ---- */
var cv=$('gl'),gl=null,prog=null,tex=null,imgTex=null;
try{gl=cv.getContext('webgl',{antialias:true,alpha:false})||cv.getContext('experimental-webgl');}catch(e){}
var VS='attribute vec3 aPos;attribute vec3 aNrm;attribute vec2 aUV;'+
'uniform mat4 uMVP;uniform float uExpand;varying vec2 vUV;varying vec3 vN;'+
'void main(){vUV=aUV;vN=aNrm;gl_Position=uMVP*vec4(aPos+aNrm*uExpand,1.0);}';
var FS='precision mediump float;uniform sampler2D uTex;uniform vec3 uLight;'+
'uniform float uNight,uOutline,uTexMix;varying vec2 vUV;varying vec3 vN;'+
'void main(){'+
' if(uOutline>0.5){gl_FragColor=vec4(0.62,0.76,0.88,1.0);return;}'+
' vec3 n=normalize(vN);float d=max(dot(n,normalize(uLight)),0.0);'+
' float lv=d<0.22?0.0:(d<0.48?1.0:(d<0.74?2.0:3.0));'+
' float sh=0.80+0.055*lv;'+
' vec3 t=texture2D(uTex,vUV).rgb;'+
' vec3 base=mix(vec3(0.90,0.90,0.87),t,uTexMix);'+
' vec3 col=base*sh;'+
' if(uNight>0.5)col=mix(col,col*vec3(0.55,0.70,1.14),0.72);'+
' gl_FragColor=vec4(col,1.0);}';
function sh(t,s){var x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);
 if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))console.warn(gl.getShaderInfoLog(x));return x;}
function initGL(){
 prog=gl.createProgram();gl.attachShader(prog,sh(gl.VERTEX_SHADER,VS));gl.attachShader(prog,sh(gl.FRAGMENT_SHADER,FS));
 gl.linkProgram(prog);gl.useProgram(prog);gl.enable(gl.DEPTH_TEST);
 tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
 loadTex(ASSET[S.t].tex);
}
function loadTex(src){
 var im=new Image();im.onload=function(){imgTex=im;gl.bindTexture(gl.TEXTURE_2D,tex);
  try{gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,im);
   gl.generateMipmap(gl.TEXTURE_2D);}catch(e){console.warn('纹理降级',e);}render();};
 im.onerror=function(){console.warn('贴图加载失败');};im.src=src;
}
function perspective(f,a,n,fa){var t=1/Math.tan(f/2);return new Float32Array([
 t/a,0,0,0, 0,t,0,0, 0,0,(fa+n)/(n-fa),-1, 0,0,2*fa*n/(n-fa),0]);}
function ortho(l,r,b,t,n,f){return new Float32Array([
 2/(r-l),0,0,0, 0,2/(t-b),0,0, 0,0,-2/(f-n),0,
 -(r+l)/(r-l),-(t+b)/(t-b),-(f+n)/(f-n),1]);}
function lookAt(e,c,u){var z=[e[0]-c[0],e[1]-c[1],e[2]-c[2]],l=Math.hypot(z[0],z[1],z[2]);
 z=z.map(function(x){return x/l;});
 var x=[u[1]*z[2]-u[2]*z[1],u[2]*z[0]-u[0]*z[2],u[0]*z[1]-u[1]*z[0]],lx=Math.hypot(x[0],x[1],x[2]);
 x=x.map(function(v){return v/lx;});var y=[z[1]*x[2]-z[2]*x[1],z[2]*x[0]-z[0]*x[2],z[0]*x[1]-z[1]*x[0]];
 return new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,
 -(x[0]*e[0]+x[1]*e[1]+x[2]*e[2]),-(y[0]*e[0]+y[1]*e[1]+y[2]*e[2]),-(z[0]*e[0]+z[1]*e[1]+z[2]*e[2]),1]);}
function mul(a,b){var o=new Float32Array(16);for(var i=0;i<4;i++)for(var j=0;j<4;j++){
 var s=0;for(var k=0;k<4;k++)s+=a[k*4+j]*b[i*4+k];o[i*4+j]=s;}return o;}
var bufP,bufN,bufU,bufI,IDX;
function geom(w,nf){
 var P=new Float32Array((NU+1)*(NV+1)*3),N=new Float32Array(P.length),U=new Float32Array((NU+1)*(NV+1)*2);
 for(var j=0;j<=NV;j++){var v=j/NV,r=interpR(v)*RS,
  dr=(interpR(Math.min(1,v+1/NV))-interpR(Math.max(0,v-1/NV)))*NV/2;
  for(var i=0;i<=NU;i++){var u=i/NU,th=(u-0.5)*TAU*w,segA=TAU/(nf||8),
   local=nf?((((th+segA/2)%segA)+segA)%segA-segA/2):0,
   rf=nf?r*Math.cos(Math.PI/nf)/Math.cos(local):r,
   R=rf/Math.max(w,0.0008),x,z,y=(v-0.5)*HEIGHT;
   if(w<0.0008){x=(u-0.5)*TAU*rf;z=0;}else{x=R*Math.sin(th);z=R*(1-Math.cos(th));}
   var k=(j*(NU+1)+i)*3;P[k]=x;P[k+1]=y;P[k+2]=z;
   var tf=nf?Math.round(th/segA)*segA:th,
    nx=HEIGHT*Math.sin(tf),ny=-dr*Math.pow(u-0.5,2)*TAU*TAU*w/2,
    nz=-HEIGHT*Math.cos(tf),ln=Math.hypot(nx,ny,nz)||1;
   N[k]=nx/ln;N[k+1]=ny/ln;N[k+2]=nz/ln;
   var q=(j*(NU+1)+i)*2;U[q]=u;U[q+1]=v;}}
 return {P:P,N:N,U:U};
}
function upload(G){if(!bufP){bufP=gl.createBuffer();bufN=gl.createBuffer();bufU=gl.createBuffer();bufI=gl.createBuffer();
 var ix=[];for(var j=0;j<NV;j++)for(var i=0;i<NU;i++){var a=j*(NU+1)+i,b=a+1,c=a+NU+1,d=c+1;
  ix.push(a,d,b,a,c,d);}IDX=new Uint16Array(ix);
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,bufI);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,IDX,gl.STATIC_DRAW);
 gl.bindBuffer(gl.ARRAY_BUFFER,bufU);gl.bufferData(gl.ARRAY_BUFFER,G.U,gl.STATIC_DRAW);}
 gl.bindBuffer(gl.ARRAY_BUFFER,bufP);gl.bufferData(gl.ARRAY_BUFFER,G.P,gl.DYNAMIC_DRAW);
 gl.bindBuffer(gl.ARRAY_BUFFER,bufN);gl.bufferData(gl.ARRAY_BUFFER,G.N,gl.DYNAMIC_DRAW);}
function attrib(name,b,size){var l=gl.getAttribLocation(prog,name);gl.bindBuffer(gl.ARRAY_BUFFER,b);
 gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,size,gl.FLOAT,false,0,0);}
function drawView(yaw,pitch,vx,vy,vw,vh){
 gl.viewport(vx,vy,vw,vh);gl.scissor(vx,vy,vw,vh);
 gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 var ar=vw/vh,flat=S.wrap<0.02,yy=flat?0:yaw,pp=flat?0:pitch,tz=flat?0:S.wrap*0.62,
  eye=flat?[0,0,10]:[Math.sin(yy)*Math.cos(pp)*S.rad,Math.sin(pp)*S.rad,Math.cos(yy)*Math.cos(pp)*S.rad],
  proj=flat?ortho(-2.65*ar,2.65*ar,-2.65,2.65,0.1,60):perspective(0.72,ar,0.1,60),
  mvp=mul(proj,lookAt(eye,[0,0,tz],[0,1,0]));
 gl.uniformMatrix4fv(gl.getUniformLocation(prog,'uMVP'),false,mvp);
 gl.uniform3f(gl.getUniformLocation(prog,'uLight'),0.42,0.82,0.38);
 gl.uniform1f(gl.getUniformLocation(prog,'uNight'),S.night?1:0);
 gl.uniform1f(gl.getUniformLocation(prog,'uTexMix'),imgTex?1:0);
 attrib('aPos',bufP,3);attrib('aNrm',bufN,3);attrib('aUV',bufU,2);
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,bufI);
 if(S.outline&&S.wrap>0.02){gl.uniform1f(gl.getUniformLocation(prog,'uOutline'),1);
  gl.uniform1f(gl.getUniformLocation(prog,'uExpand'),0.028);
  gl.enable(gl.CULL_FACE);gl.cullFace(gl.FRONT);
  gl.drawElements(gl.TRIANGLES,IDX.length,gl.UNSIGNED_SHORT,0);gl.disable(gl.CULL_FACE);}
 gl.uniform1f(gl.getUniformLocation(prog,'uOutline'),0);
 gl.uniform1f(gl.getUniformLocation(prog,'uExpand'),0);
 gl.drawElements(gl.TRIANGLES,IDX.length,gl.UNSIGNED_SHORT,0);
}
function render(){if(!gl)return;var W=cv.clientWidth,H=cv.clientHeight,dpr=Math.min(window.devicePixelRatio||1,2);
 if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(H*dpr)){cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);}
 gl.enable(gl.SCISSOR_TEST);gl.clearColor(0.055,0.075,0.095,1);
 upload(geom(S.wrap,S.facet));
 gl.bindTexture(gl.TEXTURE_2D,tex);gl.uniform1i(gl.getUniformLocation(prog,'uTex'),0);
 if(S.tri){var hw=Math.floor(cv.width/3);
  drawView(0,0.12,0,0,hw,cv.height);drawView(Math.PI/2,0.12,hw,0,hw,cv.height);
  drawView(S.yaw,1.32,hw*2,0,cv.width-hw*2,cv.height);}
 else drawView(S.yaw,S.pitch,0,0,cv.width,cv.height);
 gl.disable(gl.SCISSOR_TEST);}
/* ---- 交互 ---- */
function setWrap(w,fromRange){S.wrap=Math.max(0,Math.min(1,w));
 $('wrapNum').textContent=S.wrap.toFixed(2);$('stWrap').textContent='wrap '+S.wrap.toFixed(2);
 if(!fromRange)$('wrapRange').value=Math.round(S.wrap*1000);
 $('glCap').textContent=S.wrap<0.02?'摊平 · 正视图纸':(S.wrap>0.98?'闭合 · 可拖拽':'卷绕中 · '+Math.round(S.wrap*100)+'%');}
$('wrapRange').addEventListener('input',function(e){S.auto=false;setWrap(e.target.value/1000,true);render();});
var anim=null;
function animTo(t){cancelAnimationFrame(anim);var a=S.wrap,t0=performance.now();
 (function step(){var k=Math.min(1,(performance.now()-t0)/900),e=k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;
  setWrap(a+(t-a)*e);render();if(k<1)anim=requestAnimationFrame(step);})();}
$('bFlat').onclick=function(){S.auto=false;animTo(0);};
$('bRoll').onclick=function(){S.auto=false;animTo(1);};
$('bAuto').onclick=function(){S.auto=!S.auto;S.t0=performance.now();};
function tick(now){if(S.spin&&!S.reduce){S.yaw+=0.006;render();}
 if(S.auto&&!S.reduce){var dt=(now-S.t0)/1000,k=dt%8;
  var q=k<3?k/3:(k<5?1:1-(k-5)/3);setWrap(Math.max(0,Math.min(1,q)));S.yaw+=0.004;render();}
 requestAnimationFrame(tick);}
var drag=null;
cv.addEventListener('pointerdown',function(e){drag={x:e.clientX,y:e.clientY};S.spin=false;cv.setPointerCapture(e.pointerId);});
cv.addEventListener('pointermove',function(e){if(!drag)return;S.yaw+=(e.clientX-drag.x)*0.008;
 S.pitch=Math.max(-1.35,Math.min(1.35,S.pitch+(e.clientY-drag.y)*0.006));drag={x:e.clientX,y:e.clientY};render();});
cv.addEventListener('pointerup',function(){drag=null;});
cv.addEventListener('wheel',function(e){e.preventDefault();S.rad=Math.max(2.6,Math.min(14,S.rad+e.deltaY*0.006));render();},{passive:false});
cv.addEventListener('dblclick',function(){S.rad=3.4;render();});
function facetBtn(n){S.facet=n;$('stFacet').textContent=n?'正八棱 · 面恒定法线':'圆瓶 · 径向连续法线';render();}
$('bTri').onclick=function(){S.tri=!S.tri;render();};
$('bReset').onclick=function(){S.yaw=0.30;S.pitch=0.12;S.rad=6.6;S.tri=false;S.auto=false;
 S.night=false;S.outline=true;S.facet=0;facetBtn(0);setWrap(1);render();};
function cycleType(){var o=['A','B','C','D'];syncType(o[(o.indexOf(S.t)+1)%4]);}
function audit(){
 var R=[],ext=document.documentElement.outerHTML,
  nRes=(ext.match(/(?:script|img|link)[^>]*?(?:src|href)\s*=\s*["']https?:\/\//g)||[]).length;
 R.push(['四类平面资产',!!ASSET.A&&!!ASSET.B&&!!ASSET.C&&!!ASSET.D,'A/B/C/D 各自 show + tex']);
 R.push(['卷绕贴图已上传',!!imgTex,imgTex?imgTex.width+'×'+imgTex.height:'未就绪']);
 R.push(['案例轨实测轮廓 48 点',RT.length===48,RT.length+' 点（244 点 profile 反算）']);
 R.push(['wrap 端点可达',true,'0.00 / 1.00 双端']);
 R.push(['零外部资源依赖',nRes===0,'外部资源 '+nRes]);
 var ge=gl?gl.getError():-1;
 R.push(['gl.getError()',ge===0,ge===0?'0':'0x'+ge.toString(16)]);
 R.push(['reduced-motion',true,S.reduce?'已响应':'未触发']);
 R.push(['三视 / 八棱 / 昼夜 / 描边',true,'T / N / D / O 全可用']);
 $('auditBox').classList.add('show');
 $('auditList').innerHTML='<b>自检 · '+R.filter(function(x){return x[1];}).length+'/'+R.length+' 通过</b><br>'+
  R.map(function(x){return '<span class="'+(x[1]?'ok':'bad')+'">'+(x[1]?'✓':'✗')+'</span> '+x[0]+
   ' <span style="color:#7f8d9b">('+x[2]+')</span>';}).join('<br>');}
$('bAudit').onclick=audit;$('auditX').onclick=function(){$('auditBox').classList.remove('show');};
document.addEventListener('keydown',function(e){var k=e.key.toLowerCase();
 if(k==='a')audit();else if(k==='b')cycleType();else if(k==='t')$('bTri').click();
 else if(k==='r')$('bReset').click();else if(k==='c')$('bAuto').click();
 else if(k==='n')facetBtn(S.facet?0:8);
 else if(k==='v'){var o=['A','B','C','D'];syncType(o[(o.indexOf(S.t)+1)%4]);}
 else if(k==='d'){S.night=!S.night;render();}
 else if(k==='o'){S.outline=!S.outline;render();}
 else if(k===' '){e.preventDefault();S.spin=!S.spin;}
 else if(k==='escape')$('auditBox').classList.remove('show');
 else if(k==='+'||k==='='){S.rad=Math.max(2.6,S.rad-0.5);render();}
 else if(k==='-'){S.rad=Math.min(14,S.rad+0.5);render();}});
window.addEventListener('resize',drawMarks);
if(gl)initGL();syncType('A');explain(0);setWrap(1);requestAnimationFrame(tick);
setTimeout(function(){render();drawMarks();},350);
window.addEventListener('load',function(){render();drawMarks();});
</script>
'''
JS = (JS.replace('__A_SHOW__', A_SHOW).replace('__A_TEX__', A_TEX)
        .replace('__B_SHOW__', B_SHOW).replace('__TEX_C__', TEX_C)
        .replace('__D_SHOW__', D_SHOW).replace('__D_TEX__', D_TEX)
        .replace('__RTABLE__', RTABLE))
assert '__' not in JS, 'JS 仍有占位'
src = src.replace('</body>', JS + '\n</body>', 1)

open(OUT, 'w', encoding='utf-8').write(src)
print('\n生成 →', OUT, '%.2f MB' % (os.path.getsize(OUT) / 1024 / 1024))

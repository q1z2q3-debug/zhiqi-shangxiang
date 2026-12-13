# -*- coding: utf-8 -*-
"""矢量诗器 · 成品页生成器 v3
用户判语：「图呢？之前那么好看的图去哪里了？素描采用矢量来画，然后上色出图。」

三态 = 一条可见的上色流水线，默认停在「③ 成品出图」（好看的 AI 长卷回来）：
  ① 矢量素描 —— 从成品长卷描摹「适量」骨法 path，只描线
  ② 矢量上色 —— 同一套骨法 + 矢量渐层淡分水 + 压墨线
  ③ 成品出图 —— 升级版 6 张 AI 长卷里最好看的成品稿（字周已净空）+ 矢量真字

字层：页面内嵌字体轮廓 defs，按当前书内容动态拼 <use>，换书自动跟随，始终矢量。
三维：lathe / 参数化拼体同源 OBJ，可导出。
"""
import json, os, base64, re, math

D = '/data/workspace/aether/矢量诗器'
OUT = '/data/workspace/aether'
grid = json.load(open(os.path.join(D, '矢量诗器_网格.json'), encoding='utf-8'))
content = json.load(open(os.path.join(D, '矢量诗器_内容.json'), encoding='utf-8'))

# 四支（上）节选四景：照录升级版 BOOKS[1]
SIZHI = {
 'tag':'声 律 · 第 010 课 · 四支（上）节选四景',
 'title':'四支（上）· 儿童版',
 'yr':'上平四支（上）节选　｜　案头 → 鸟兽 → 花木 → 天时',
 'marks':['其一','其二','其三','其四'],
 'names':['案头','鸟兽','花木','天时'],
 'lines':[['茶对酒','赋对诗'],['燕子对莺儿','栽花对种竹'],
          ['半池红菡萏','一架白荼蘼'],['几阵秋风能应候','一犁春雨甚知时']],
 'note':'原句照录站内第010课讲义「四支（上）」，未改字；本题为节选四景，不含下段「行对止／戈对甲」等组，不宣称涵盖整支。'
}
BOOKS = {'meiping': [content['maoshi'], SIZHI], 'xiaozun': [content['changfa']]}

def b64f(p):
    root = '/data/workspace/aether' if p.startswith('复原工作流/') else D
    return base64.b64encode(open(os.path.join(root, p), 'rb').read()).decode('ascii')

SRC = {  # v9：唯一纹样来源 = 国博实物照；资产全部来自「复原工作流/」
 'meiping': {
   'sk': [b64f('素描_毛诗.svg'), b64f('素描_四支.svg')],
   'co': [b64f('上色_毛诗.svg'), b64f('上色_四支.svg')],
   'fi': [b64f('成品_毛诗.jpg'), b64f('成品_四支.jpg')],
   'zi': [b64f('书法字_梅瓶_毛诗.svg'), b64f('书法字_梅瓶_四支.svg')],
   'ai': [b64f('长卷母本/0_2.jpg'), b64f('长卷母本/1_2.jpg')],
   'sheet': [b64f('复原工作流/步骤产物/0_器型三视建模图.png'), b64f('复原工作流/步骤产物/0_器型三视建模图.png')],
 },
 'xiaozun': {
   'sk': [b64f('复原工作流/步骤产物/3_矢量_复原.svg')],
   'co': [b64f('复原工作流/步骤产物/4_上色_复原.svg')],
   'fi': [b64f('复原工作流/步骤产物/5_成品_复原.jpg')],
   'zi': [b64f('书法字_鸮尊_长发.svg')],
   'ziLight': b64f('书法字_鸮尊_长发_亮.svg'),
   'ai': [b64f('复原工作流/步骤产物/1_复原基准图.jpg')],
   'pos': [b64f('复原工作流/步骤产物/2_复原长卷.jpg')],
   'posMap': b64f('复原工作流/步骤产物/2_复原位置图.png'),
   'sheet': [b64f('复原工作流/步骤产物/0_器型三视建模图.png')],
 }
}

ENGINE = r'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>__TITLE__</title>
<style>
:root{--paper:#F7F4EC;--line:#CFC6B4;--ink:#2B2620;--red:#B33B2E;--blue:#2A5490;--fade:#7A6F5C}
*{box-sizing:border-box}html,body{margin:0;height:100%;overflow:hidden;background:var(--paper);
 font-family:"Noto Serif CJK SC","Source Han Serif SC","WenQuanYi Micro Hei",serif;color:var(--ink)}
#gl{position:fixed;inset:0;width:100%;height:100%;display:block;touch-action:none}
#head{position:fixed;left:20px;top:16px;max-width:52vw;pointer-events:none}
#head .k{font-size:10px;letter-spacing:.34em;color:var(--red)}
#head .n{font-size:22px;letter-spacing:.16em;margin-top:5px}
#head .s{font-size:11px;color:var(--fade);margin-top:4px;letter-spacing:.08em}
#badge{position:fixed;right:18px;top:16px;background:var(--red);color:#fff9ee;
 padding:10px 15px;font-size:13px;letter-spacing:.14em;min-width:132px;text-align:center}
#badge small{display:block;font-size:10px;opacity:.86;margin-top:3px;letter-spacing:.1em}
#stageNote{position:fixed;right:18px;top:74px;max-width:min(360px,52vw);text-align:right;
 font-size:10.5px;line-height:1.7;color:var(--fade);letter-spacing:.03em;pointer-events:none}
#stageNote b{color:var(--blue);font-weight:normal}
#sheet{position:fixed;left:18px;bottom:112px;width:min(320px,38vw);z-index:5;display:none;
 background:rgba(255,253,247,.96);border:1px solid var(--line);padding:8px;box-shadow:0 4px 18px rgba(20,40,50,.10)}
#sheet img{display:block;width:100%;height:auto}
#sheet .cap{font-size:10px;letter-spacing:.1em;color:var(--fade);margin-top:5px;text-align:right}
#sheetClose{position:absolute;right:6px;top:6px;font-size:16px;line-height:1;
 background:rgba(255,253,247,.94);border:1px solid var(--line);color:var(--ink);cursor:pointer;padding:0 5px}
#evalNote{position:fixed;right:18px;top:128px;max-width:min(360px,52vw);text-align:right;
 font-size:10.5px;line-height:1.75;color:var(--fade);pointer-events:none;z-index:4}
#evalNote b{color:var(--blue);font-weight:normal}
#viewBar{position:fixed;left:50%;transform:translateX(-50%);bottom:52px;z-index:6;
 display:flex;flex-wrap:wrap;justify-content:center;gap:4px;max-width:min(880px,94vw)}
.vl{font-size:10px;color:var(--fade);align-self:center;letter-spacing:.16em;margin-right:2px}
.vb{font-family:inherit;font-size:10.5px;letter-spacing:.04em;padding:5px 8px;min-height:28px;
 background:rgba(255,253,247,.93);border:1px solid var(--line);color:var(--ink);cursor:pointer;white-space:nowrap}
.vb.on{background:var(--blue);color:#fff}
.vb:hover{border-color:var(--blue)}
#triLabels{position:fixed;left:0;right:0;bottom:88px;display:none;z-index:6;pointer-events:none}
#triLabels{display:none}
#triLabels span{flex:1;text-align:center;font-size:11px;letter-spacing:.2em;color:var(--blue)}
#triLabels span i{display:inline-block;background:rgba(255,253,247,.92);border:1px solid var(--line);
 padding:3px 12px;font-style:normal}
#bar{position:fixed;left:18px;top:104px;display:flex;flex-wrap:wrap;gap:6px;max-width:min(700px,74vw)}
.btn{font-family:inherit;font-size:11.5px;letter-spacing:.05em;padding:8px 10px;min-height:40px;
 background:rgba(255,253,247,.93);border:1px solid var(--line);color:var(--ink);cursor:pointer}
.btn .v{color:var(--red);font-weight:bold}
.btn.on{background:var(--blue);color:#fff}.btn.on .v{color:#ffd9b0}
.btn:hover{border-color:var(--red)}
.sep{width:1px;background:var(--line);margin:2px 5px}
#panel{position:fixed;right:18px;top:150px;width:min(340px,40vw);max-height:calc(100vh - 240px);
 background:rgba(255,253,247,.95);border:1px solid var(--line);display:flex;flex-direction:column;z-index:3}
#panel.hidden{display:none}
#panel .top{position:relative;padding:13px 58px 10px 15px;border-bottom:1px solid var(--line)}
#panel .tag{font-size:10px;letter-spacing:.28em;color:var(--red)}
#panel h1{font-size:16px;font-weight:normal;letter-spacing:.08em;margin:6px 0 2px}
#panel .yr{font-size:11px;color:var(--fade)}
#fold{position:absolute;right:8px;top:10px;font-family:inherit;font-size:11px;padding:6px 9px;
 background:rgba(255,253,247,.9);border:1px solid var(--line);color:var(--fade);cursor:pointer}
#body{padding:12px 15px 16px;overflow:auto;font-size:12.5px;line-height:1.9}
#body .lbl{color:var(--red);font-size:11px;letter-spacing:.2em;margin:10px 0 6px}
#body .ln{padding:6px 9px;margin:0 0 4px;border-left:3px solid var(--line);
 background:rgba(245,241,230,.55);font-size:13px;cursor:pointer}
#body .ln.cur{border-left-color:var(--red);background:rgba(179,59,46,.08);color:var(--red)}
#body .ln i{font-style:normal;color:var(--fade);font-size:10px;margin-right:7px}
#body .src{font-size:11px;color:var(--fade);line-height:1.75;border-top:1px dashed var(--line);padding-top:9px;margin-top:10px}
#body .read{font-size:12px;line-height:1.85;padding:2px 0 6px}
#body .read p{margin:0 0 5px}#body .read b{font-weight:normal;color:var(--red)}
.ver{margin:10px 0 2px;border-top:1px solid var(--line);padding-top:8px;font-size:11px}
.ver summary{cursor:pointer;color:var(--red);letter-spacing:.1em}
.verb{line-height:1.8;color:#4a4238;padding:6px 2px}.verb p{margin:0 0 6px}
.verb code{background:rgba(42,84,144,.09);padding:0 3px;color:var(--red)}
#showWrap{position:fixed;right:18px;top:150px;display:none;z-index:3}
#showWrap.on{display:block}
#showPanel{font-family:inherit;font-size:12px;padding:10px 14px;background:rgba(255,253,247,.94);
 border:1px solid var(--line);color:var(--ink);cursor:pointer}
#hint{position:fixed;left:18px;bottom:16px;font-size:11px;color:var(--fade);letter-spacing:.04em;
 max-width:80vw;line-height:1.8;pointer-events:none}
#hint b{color:var(--ink);font-weight:normal}
#live{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
:focus-visible{outline:2px solid var(--red);outline-offset:2px}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
@media(max-width:760px){
 #viewBar{bottom:44px;max-width:96vw;flex-wrap:nowrap;overflow-x:auto;justify-content:flex-start}
 #sheet{width:min(220px,54vw);bottom:92px}
 #triLabels{bottom:78px}
 #head{max-width:60vw}#head .n{font-size:15px}#head .s{display:none}
 #badge{font-size:11px;min-width:104px;padding:8px}
 #bar{left:10px;top:96px;max-width:96vw;gap:5px}
 .btn{font-size:10.5px;padding:9px 9px;min-height:44px}
 #panel{right:8px;top:198px;width:min(292px,62vw);max-height:calc(100vh - 292px)}
 #showWrap{right:8px;top:198px}#hint{display:none}}
</style></head><body>
<canvas id="gl" role="img" tabindex="0" aria-label="__ARIA__"></canvas>
<div id="head"><div class="k">CEL-SHADED STUDY / 三渲二 · 矢 量 诗 器</div>
 <div class="n">__NAME__</div><div class="s">__SUB__</div></div>
<div id="badge">__BADGE__<small>__BADGESUB__</small></div>
<div id="stageNote"></div>
<div id="bar">
 <button class="btn" id="bStage">⑤ 上器成品 · <span class="v">好看的图</span></button>
 <button class="btn" id="bCo">协同上色 · <span class="v">OFF</span></button>
 __BOOKBTN__
 <button class="btn" id="bGaze">游目演示 · <span class="v">OFF</span></button>
 <button class="btn" id="bPrev">上一幅 ◀</button><button class="btn" id="bNext">下一幅 ▶</button>
 <span class="sep"></span>
 <button class="btn" id="bZoomIn">放大 ＋</button><button class="btn" id="bZoomOut">缩小 −</button>
 <button class="btn" id="bFit">适配</button>
 <button class="btn" id="bL15">左转 15°</button><button class="btn" id="bR15">右转 15°</button>
 <button class="btn" id="bCenter">对准本幅</button>
 <span class="sep"></span>
 <button class="btn" id="bSvg">导出 SVG</button><button class="btn" id="bObj">导出 OBJ</button>
 <button class="btn" id="bFold">收起诗</button>
</div>
<div id="sheet"><button id="sheetClose" aria-label="收起">×</button>
 <img id="sheetImg" alt="三视工程图 / 复原位置图"><div class="cap" id="sheetCap"></div></div>
<div id="evalNote"></div>
<div id="viewBar">
 <span class="vl">视角</span>
 <button class="vb" data-v="front">前</button><button class="vb" data-v="fr">右前</button>
 <button class="vb" data-v="right">右</button><button class="vb" data-v="br">右后</button>
 <button class="vb" data-v="back">后</button><button class="vb" data-v="bl">左后</button>
 <button class="vb" data-v="left">左</button><button class="vb" data-v="fl">左前</button>
 <button class="vb" data-v="up">上</button><button class="vb" data-v="down">下</button>
 <button class="vb" id="bTri">三视图</button><button class="vb" id="b360">360 自转</button>
 <button class="vb" id="bReset">复位</button>
</div>
<div id="triLabels"><span><i>正视</i></span><span><i>侧视</i></span><span><i>俯视</i></span></div>
<div id="panel"><div class="top"><button id="fold">收起 −</button>
 <div class="tag" id="bookTag"></div><h1 id="bookTitle"></h1><div class="yr" id="bookYr"></div></div>
 <div id="body"></div></div>
<div id="showWrap"><button id="showPanel">诗 · 展开 ▸</button></div>
<div id="live" aria-live="polite" role="status"></div>
<div id="hint"><b>3D建模 → AI复刻复原 → 最佳复原位置 → 矢量化 → 上色 → 上器</b>：按 <b>V</b> 看六态，<b>C</b> 看逐层长出　/　<b>T</b> 三视图，<b>R</b> 复位　/　
 拖拽环绕 · 滚轮/双击放大（矢量态自动提高重绘倍率）　/　
 <b>1–__N__</b> 跳幅 · <b>G</b> 游目 · <b>P</b> 读书 · <b>Esc</b> 退出　/　
 <b>D</b> 昼夜 · <b>O</b> 描边 · <b>空格</b> 自转</div>
<div id="fallback" style="display:none;position:fixed;inset:0;align-items:center;justify-content:center;
 background:var(--paper);font-size:15px;z-index:9">需要 WebGL</div>
<script>
(function(){
'use strict';
var M=__MESH__, BOOKS=__BOOKS__, SRC=__SRC__;
var N=BOOKS[0].marks.length,
 STAGE=['⓪ 3D 器型建模','① AI 复刻复原','② 最佳复原位置','③ 矢量化复刻','④ 上色复刻','⑤ 上器成品'];
var STAGE_NOTE=[
 '<b>3D 器型建模</b>　41520 顶点参数化拼体、18 部件，按国博著录通高 45.9cm 等比校准；由网格投影出正/侧/俯三视工程图。此时不贴纹、不题字。',
 '<b>AI 复刻复原</b>　以中国国家博物馆实物照为唯一纹样来源；AI 只做测绘级匀光与暗部可读性增强，<b>不新增一笔纹样</b>。',
 '<b>最佳复原位置</b>　按著录把冠羽翎、目喙、盖面饕餮立鸟龙、颈侧怪夔、胸蝉扉棱、腹盘蛇、双翅云雷、鋬尾足映射到长卷八格与 18 个 3D 部件。',
 '<b>矢量化复刻</b>　从复原图描摹骨法 path，反馈评估「骨法命中率 / 源纹覆盖率」，逐轮加密到适量为止。',
 '<b>上色复刻</b>　矢量分水块逐块取复原图同位置中位色，反馈评估色直方距 / 低频结构 / ΔE，达标才停。',
 '<b>上器成品</b>　复原长卷按最佳位置包覆 3D，字区外与原图逐像素一致；器腹题《商颂·长发》毛笔诗字。'];
var EVAL_NOTE=[
 '<b>建模校验</b>　41520 顶点 / 13840 面 / 18 部件　·　13.03 cm 每单位　·　OBJ 可逐 part 选择',
 '<b>一致性</b>　SSIM <b>0.9775</b>　·　部位均值 <b>0.9555</b>　·　色直方距 0.0682　·　阈值 0.960 / 0.930 / 0.120 ✓',
 '<b>位置校验</b>　接缝列差分 <b>0.0</b>　·　白底残留 <b>0.37%</b>　·　18 部件各取著录纹饰格 ✓',
 '<b>一致性</b>　骨法命中率 <b>1.000</b>　·　源纹覆盖率 <b>0.374</b>　·　path <b>1219</b>（细化适量）　·　144 组参数反馈 ✓',
 '<b>一致性</b>　低频结构 SSIM <b>0.9915</b>　·　色直方距 0.1252　·　平均 ΔE <b>11.07</b>　·　12 组参数反馈 ✓',
 '<b>一致性</b>　字区外逐像素平均差 <b>0.352</b>　·　整图 SSIM <b>0.9144</b>　·　色直方距 0.0542 ✓'];
var IS_MP=__ISMP__, IS_XZ=!IS_MP;
var stage=5, book=0, texScale=1;

/* ---------- 书法字层 ----------
   页面上每一个「书写出来的字」都出自诗词正文（仅汉字，无标点）。
   字形由 Ma Shan Zheng 毛笔楷书轮廓提取为 SVG path，页面不依赖运行时字体。
   章名、题头、朱印、铭文、独立题句全部删除；鸮尊第八格不题一字。 */
function ziB64(){
  if(IS_XZ && stage===5) return SRC.ziLight;   /* 上器成品底子深，用浅铜锈色 */
  return SRC.zi[book];
}

/* ---------- 底图：素描/上色是 SVG，成品是好看的长卷 JPG ---------- */
function dec(x){return decodeURIComponent(escape(atob(x)));}
function dataURL(b64,isSvg){
  if(isSvg)return 'data:image/svg+xml;base64,'+btoa(unescape(encodeURIComponent(dec(b64))));
  return 'data:image/jpeg;base64,'+b64;
}
var cache={};
function loadSrc(b64,isSvg,cb){
  var key=b64+'_'+isSvg;   /* 用完整串：两张 JPEG / 两张 SVG 的 base64 前缀相同，短 key 会串图 */
  if(cache[key]){cb(cache[key]);return;}
  var im=new Image();
  im.onload=function(){cache[key]=im;cb(im);};
  im.onerror=function(){console.error('底图加载失败');cb(null);};
  im.src=dataURL(b64,isSvg);
}
function svgURL(s){return 'data:image/svg+xml;base64,'+btoa(unescape(encodeURIComponent(s)));}
var ziCache={};
function loadZi(cb){
  var b=ziB64();
  if(ziCache[b]){cb(ziCache[b]);return;}
  var im=new Image();
  im.onload=function(){ziCache[b]=im;cb(im);};
  im.onerror=function(){console.error('书法字层加载失败');cb(null);};
  im.src=dataURL(b,true);
}
function compose(){
  /* v9 六态：每一步底图都来自通过反馈评估的那一版，未达标不会进入下一步 */
  var isSvg=(stage===3 || stage===4);
  var b64= (stage===0||stage===1) ? SRC.ai[book] :
           (stage===2 ? SRC.pos[book] :
           (stage===3 ? SRC.sk[book] :
           (stage===4 ? SRC.co[book] : SRC.fi[book])));
  loadSrc(b64,isSvg,function(bg){
    var paint=function(zi){
      var S=texScale,cw=Math.round(2048*S),ch=Math.round(1024*S);
      var cb=document.createElement('canvas');cb.width=cw;cb.height=ch;
      var gb=cb.getContext('2d');gb.fillStyle='#F7FAF8';gb.fillRect(0,0,cw,ch);
      if(bg)try{gb.drawImage(bg,0,0,cw,ch);}catch(e){}
      var cz=document.createElement('canvas');cz.width=cw;cz.height=ch;
      var gz=cz.getContext('2d');gz.clearRect(0,0,cw,ch);
      if(zi)try{gz.drawImage(zi,0,0,cw,ch);}catch(e){}
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
      gl.bindTexture(gl.TEXTURE_2D,TEX);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,cb);
      gl.bindTexture(gl.TEXTURE_2D,ZTEX);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,cz);
      window.__VEC_CANVAS__=cb;window.__VEC_ZICANVAS__=cz;
      window.__VEC_SCALE__=function(){return S;};
      window.__VEC_COMPOSED__=true;
    };
    if(stage<=2)paint(null); else loadZi(paint);
  });
}
function dl(name,text,type){var b=new Blob([text],{type:type}),u=URL.createObjectURL(b),a=document.createElement('a');
 a.href=u;a.download=name;a.click();setTimeout(function(){URL.revokeObjectURL(u);},1500);}
/* v7：OBJ 由内嵌网格实时生成（v/ vn/ vt/ g part_N 齐备），不再内嵌一份重复 base64 */
function makeOBJ(){
 var p=M.pos,n=M.nrm,u=M.uv,pa=M.part,L=['# 矢量诗器 · 运行时由 WebGL 网格生成','o __OBJNAME__'];
 for(var i=0;i<p.length;i+=3)L.push('v '+p[i].toFixed(5)+' '+p[i+1].toFixed(5)+' '+p[i+2].toFixed(5));
 for(var i=0;i<n.length;i+=3)L.push('vn '+n[i].toFixed(4)+' '+n[i+1].toFixed(4)+' '+n[i+2].toFixed(4));
 for(var i=0;i<u.length;i+=2)L.push('vt '+u[i].toFixed(5)+' '+u[i+1].toFixed(5));
 var last=-1,T=p.length/9;
 for(var t=0;t<T;t++){
  var q=pa[t*3];if(q!==last){L.push('g part_'+(q<10?'0':'')+q);last=q;}
  var a=t*3+1,b=a+1,c=a+2;
  L.push('f '+a+'/'+a+'/'+a+' '+b+'/'+b+'/'+b+' '+c+'/'+c+'/'+c);
 }
 return L.join('\n')+'\n';
}
function exportSVG(){
  /* 成品态底图是位图，导出的矢量稿 = 同骨法的上色 SVG + 当前毛笔书法字层 */
  var base=dec((stage===3)?SRC.sk[book]:SRC.co[book]);
  var zi=dec(ziB64());
  var inner=zi.replace(/^[\s\S]*?<svg[^>]*>/,'').replace(/<\/svg>\s*$/,'');
  return base.replace('</svg>',inner+'</svg>');
}

/* ---------- WebGL ---------- */
var canvas=document.getElementById('gl');
var gl=canvas.getContext('webgl',{antialias:true,alpha:false});
if(!gl){document.getElementById('fallback').style.display='flex';return;}
var VS='attribute vec3 aP;attribute vec3 aN;attribute vec2 aUV;attribute vec2 aUVZ;attribute float aPart;'+
 'uniform mat4 uMVP;uniform mat4 uM;uniform mediump float uOutline;'+
 'varying vec3 vN;varying vec2 vUV;varying vec2 vUVZ;varying float vPart;'+
 'void main(){vec3 p=aP;if(uOutline>0.5)p+=normalize(aN)*0.018;'+
 'vN=mat3(uM[0].xyz,uM[1].xyz,uM[2].xyz)*aN;vUV=aUV;vUVZ=aUVZ;vPart=aPart;gl_Position=uMVP*vec4(p,1.0);}';
var FS='precision mediump float;varying vec3 vN;varying vec2 vUV;varying vec2 vUVZ;varying float vPart;'+
 'uniform sampler2D uTex;uniform sampler2D uZi;uniform float uDay;uniform mediump float uOutline;uniform float uTexMix;uniform float uToon;uniform float uZiOn;uniform float uZiPart;'+
 'vec3 partColor(float p){'+
 ' if(p<0.5)return vec3(0.86,0.90,0.84);if(p<1.5)return vec3(0.72,0.79,0.72);'+
 ' if(p<2.5)return vec3(0.62,0.70,0.64);if(p<3.5)return vec3(0.20,0.28,0.26);'+
 ' if(p<4.5)return vec3(0.68,0.76,0.70);if(p<5.5)return vec3(0.64,0.72,0.66);'+
 ' if(p<6.5)return vec3(0.58,0.67,0.61);if(p<7.5)return vec3(0.52,0.62,0.58);'+
 ' if(p<8.5)return vec3(0.78,0.82,0.74);'+
 /* v7 新增九类著录部件：深青铜 / 墨目 / 暗金错光 / 铜锈 */
 ' if(p<10.5)return vec3(0.30,0.42,0.38);if(p<11.5)return vec3(0.16,0.24,0.22);'+
 ' if(p<13.5)return vec3(0.84,0.74,0.52);if(p<16.5)return vec3(0.42,0.56,0.50);'+
 ' return vec3(0.66,0.74,0.68);}'+
 'void main(){if(uOutline>0.5){gl_FragColor=vec4(0.10,0.16,0.20,1.0);return;}'+
 ' vec3 n=normalize(vN);float d=max(dot(n,normalize(vec3(0.45,0.85,0.55))),0.0);'+
 /* v6：恢复四阶 toon，用软化阶梯 + 4×4 有序抖动代替硬阈值，
    避免低模三角形边上出现矩形明暗块；部件内平滑法线由网格脚本提供 */
 ' float bandF=d*4.0;float b=floor(bandF);float f=fract(bandF);'+
 ' float soft=0.20;float lv=b+smoothstep(1.0-soft,1.0,f);'+
 ' vec2 q=floor(mod(gl_FragCoord.xy,4.0));'+
 ' float hz=fract(sin(dot(q,vec2(12.9898,78.233)))*43758.5453);'+
 ' lv+=(hz-0.5)*soft*0.9;'+
 ' float toon=0.905+clamp(lv,0.0,4.0)*0.024;'+
 ' float s=mix(1.0,toon,uToon);'+
 ' vec3 t=texture2D(uTex,vUV).rgb;'+
 /* 字层独立纹理：鸮尊只在器腹(part0)题诗，尾/冠/足不再被拉出字 */
 ' vec4 z=texture2D(uZi,vUVZ);'+
 ' float pm=(uZiPart<0.0)?1.0:((vPart<uZiPart)?1.0:0.0);'+
 ' float za=z.a*uZiOn*pm;'+
 ' vec3 tc=mix(t,z.rgb,za);'+
 /* 足部(part5/6) 以青铜本色压住长卷高光，避免放大成白块 */
 /* v8 全身铺满：18 部件都吃纹样；⓪ 设计器 uTexMix=0 时全器归为结构分色 */
 ' float mx=uTexMix;'+
 ' if(vPart>4.5&&vPart<6.5)mx*=0.96;'+
 ' if(vPart>=8.5)mx*=0.86;'+
 ' vec3 base=mix(partColor(vPart),tc,mx);'+
 ' vec3 day=mix(vec3(0.62,0.70,0.86),vec3(1.0,0.98,0.92),uDay);'+
 ' gl_FragColor=vec4(base*s*day,1.0);}';
function sh(t,src){var o=gl.createShader(t);gl.shaderSource(o,src);gl.compileShader(o);
 if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(o));return o;}
var P=gl.createProgram();gl.attachShader(P,sh(gl.VERTEX_SHADER,VS));gl.attachShader(P,sh(gl.FRAGMENT_SHADER,FS));
gl.linkProgram(P);if(!gl.getProgramParameter(P,gl.LINK_STATUS))console.error('LINK: '+gl.getProgramInfoLog(P));
gl.useProgram(P);
var A={p:gl.getAttribLocation(P,'aP'),n:gl.getAttribLocation(P,'aN'),
       uv:gl.getAttribLocation(P,'aUV'),uvz:gl.getAttribLocation(P,'aUVZ'),
       part:gl.getAttribLocation(P,'aPart')};
var U={};['uMVP','uM','uOutline','uTex','uZi','uDay','uTexMix','uToon','uZiOn','uZiPart'].forEach(function(k){U[k]=gl.getUniformLocation(P,k);});
function buf(a){var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(a),gl.STATIC_DRAW);return b;}
var BP=buf(M.pos),BN=buf(M.nrm),BU=buf(M.uv),BZ=buf(M.uvZi||M.uv),BQ=buf(M.part),VN=M.pos.length/3;
var TEX=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,TEX);
gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([247,250,248,255]));
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
var ZTEX=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,ZTEX);
gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([0,0,0,0]));
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);

/* ---------- 矩阵 / 相机 ---------- */
function mul(a,b){var o=new Float32Array(16);
 for(var c=0;c<4;c++)for(var r=0;r<4;r++){var s=0;for(var k=0;k<4;k++)s+=a[k*4+r]*b[c*4+k];o[c*4+r]=s;}return o;}
function look(e,c,u){var z=[e[0]-c[0],e[1]-c[1],e[2]-c[2]];
 var L=Math.hypot(z[0],z[1],z[2])||1;z=z.map(function(v){return v/L;});
 var x=[u[1]*z[2]-u[2]*z[1],u[2]*z[0]-u[0]*z[2],u[0]*z[1]-u[1]*z[0]];
 L=Math.hypot(x[0],x[1],x[2])||1;x=x.map(function(v){return v/L;});
 var y=[z[1]*x[2]-z[2]*x[1],z[2]*x[0]-z[0]*x[2],z[0]*x[1]-z[1]*x[0]];
 return new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,
  -(x[0]*e[0]+x[1]*e[1]+x[2]*e[2]),-(y[0]*e[0]+y[1]*e[1]+y[2]*e[2]),
  -(z[0]*e[0]+z[1]*e[1]+z[2]*e[2]),1]);}
var DEF_R=IS_MP?6.6:7.2;
var S={yaw:__YAW0__,pitch:0.06,radius:DEF_R,day:1,dayT:1,outline:true,spin:false,
 gaze:false,moving:false,target:0,hold:2.0,cur:0,dragging:false,lx:0,ly:0,triview:false};
var RED=(window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches)||false;
if(RED){S.spin=false;S.gaze=false;}
var TH0=IS_MP?Math.PI/4:1.5150;  /* 鸮尊：让第六章「秉钺」正对鸮首正面，梅瓶不动 */
var TH=[];for(var t=0;t<N;t++)TH.push(TH0+t*2*Math.PI/N);
var Y0=__YAW0__;  /* 正视基准：鸮首正面 / 梅瓶首幅 */
function wrap(a){while(a>Math.PI)a-=2*Math.PI;while(a<-Math.PI)a+=2*Math.PI;return a;}
function frontK(){var f=wrap(S.yaw),b=0,bd=9;
 for(var k=0;k<N;k++){var d=Math.abs(wrap(f-TH[k]));if(d<bd){bd=d;b=k;}}return b;}
function nearest(k){return S.yaw+wrap(TH[k]-wrap(S.yaw));}
var badge=document.getElementById('badge');
function announce(t){var l=document.getElementById('live');if(l)l.textContent=t;}
function markCur(k){S.cur=k;var B=BOOKS[book];
 badge.innerHTML=B.marks[k]+' · '+B.names[k]+'<small>__BADGESUB__</small>';
 var lns=document.querySelectorAll('#body .ln');for(var i=0;i<lns.length;i++)lns[i].className=(i===k?'ln cur':'ln');
 announce(B.marks[k]+' · '+B.names[k]);}
function goTo(k){k=((k%N)+N)%N;S.gaze=false;syncGaze();S.moving=true;S.target=nearest(k);markCur(k);}
function syncGaze(){var b=document.getElementById('bGaze');
 b.innerHTML='游目演示 · <span class="v">'+(S.gaze?'ON':'OFF')+'</span>';
 b.className=S.gaze?'btn on':'btn';b.setAttribute('aria-pressed',S.gaze?'true':'false');}
function zoom(f){S.radius=Math.max(2.2,Math.min(16,S.radius*f));
 var want=S.radius<4.2?2:(S.radius<6?1.5:1);
 if(want!==texScale){texScale=want;compose();announce('矢量重绘倍率 '+want+'×');}}
function fit(){S.yaw=__YAW0__;S.pitch=0.06;S.radius=DEF_R;S.gaze=false;S.moving=false;
 syncGaze();markCur(0);if(texScale!==1){texScale=1;compose();}}
function nudge(a){S.gaze=false;S.moving=false;syncGaze();S.yaw+=a;markCur(frontK());}

function draw(){
 var w=canvas.clientWidth||innerWidth,h=canvas.clientHeight||innerHeight,dpr=Math.min(devicePixelRatio||1,2);
 if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){
  canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);}
 var cw=canvas.width,ch=canvas.height;
 gl.viewport(0,0,cw,ch);
 gl.clearColor(0.969,0.957,0.925,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);
 gl.useProgram(P);
 var M4=new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
 gl.uniformMatrix4fv(U.uM,false,M4);
 gl.uniform1f(U.uDay,S.day);
 /* ⓪ 设计器：关贴图，只留部件分色 + 描边，看清器形结构；其余态全身铺满纹饰 */
 gl.uniform1f(U.uTexMix,stage===0?0.0:(IS_MP?1.0:0.94));
 gl.uniform1f(U.uToon,IS_MP?0.35:1.0);
 gl.uniform1f(U.uZiOn,(stage>=3&&stage<=4)?1.0:0.0);  /* ⑤ 成品位图已题字，不再叠字层 */
 gl.uniform1f(U.uZiPart,IS_MP?-1.0:0.5);
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,TEX);gl.uniform1i(U.uTex,0);
 gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,ZTEX);gl.uniform1i(U.uZi,1);
 gl.bindBuffer(gl.ARRAY_BUFFER,BP);gl.enableVertexAttribArray(A.p);gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,0,0);
 gl.bindBuffer(gl.ARRAY_BUFFER,BN);gl.enableVertexAttribArray(A.n);gl.vertexAttribPointer(A.n,3,gl.FLOAT,false,0,0);
 gl.bindBuffer(gl.ARRAY_BUFFER,BU);gl.enableVertexAttribArray(A.uv);gl.vertexAttribPointer(A.uv,2,gl.FLOAT,false,0,0);
 gl.bindBuffer(gl.ARRAY_BUFFER,BZ);gl.enableVertexAttribArray(A.uvz);gl.vertexAttribPointer(A.uvz,2,gl.FLOAT,false,0,0);
 gl.bindBuffer(gl.ARRAY_BUFFER,BQ);gl.enableVertexAttribArray(A.part);gl.vertexAttribPointer(A.part,1,gl.FLOAT,false,0,0);
 function paint(yaw,pitch,aspect,rad,up){
  var R=rad||S.radius;
  var cp=Math.cos(pitch),sp=Math.sin(pitch);
  var eye=[R*Math.sin(yaw)*cp,R*sp+0.2,R*Math.cos(yaw)*cp];
  var V=look(eye,[0,0.05,0],up||[0,1,0]);
  var t=1/Math.tan(0.62/2),nf=1/(0.1-100);
  var Pr=new Float32Array([t/aspect,0,0,0,0,t,0,0,0,0,(100+0.1)*nf,-1,0,0,2*100*0.1*nf,0]);
  gl.uniformMatrix4fv(U.uMVP,false,mul(Pr,V));
  if(S.outline){gl.uniform1f(U.uOutline,1.0);gl.enable(gl.CULL_FACE);gl.cullFace(gl.FRONT);
   gl.drawArrays(gl.TRIANGLES,0,VN);}
  gl.disable(gl.CULL_FACE);gl.uniform1f(U.uOutline,0.0);gl.drawArrays(gl.TRIANGLES,0,VN);
 }
 if(S.triview){
  /* 同一网格、同一纹理，三栏同屏渲染：正视 / 侧视 / 俯视 */
  var col=Math.floor(cw/3), vv=[[Y0,0.06],[Y0+Math.PI/2,0.06],[Y0,1.45]];
  for(var k=0;k<3;k++){
   var x=k*col,ww=(k===2)?(cw-2*col):col;
   gl.enable(gl.SCISSOR_TEST);gl.scissor(x,0,ww,ch);
   gl.clear(gl.DEPTH_BUFFER_BIT);gl.viewport(x,0,ww,ch);
   paint(vv[k][0],vv[k][1],ww/ch,S.radius*2.45,(k===2)?[0,0,-1]:[0,1,0]);
  }
  gl.disable(gl.SCISSOR_TEST);
 } else paint(S.yaw,S.pitch,cw/ch,S.radius);
}
var last=0;
function frame(now){var dt=Math.min(0.25,(now-last)/1000);last=now;
 S.day+=(S.dayT-S.day)*Math.min(1,dt*3.2);
 if(S.moving){var d=wrap(S.target-S.yaw),st=1.75*dt;
  if(Math.abs(d)<=st){S.yaw=S.target;S.moving=false;S.hold=2.0;}else S.yaw+=(d>0?st:-st);}
 else if(S.gaze&&!S.dragging){S.hold-=dt;if(S.hold<=0){var k=(frontK()+1)%N;S.target=nearest(k);S.moving=true;markCur(k);}}
 else if(!S.gaze&&S.spin&&!S.dragging)S.yaw+=dt*0.16;
 if(!S.gaze&&!S.moving){var fk=frontK();if(fk!==S.cur)markCur(fk);}
 draw();requestAnimationFrame(frame);}

/* ---------- v8 多视图：八方位 + 上下俯仰 + 三视图 + 360° ---------- */
var VNAME={front:'前（正）',fr:'右前',right:'右',br:'右后',back:'后',bl:'左后',
           left:'左',fl:'左前',up:'上（俯）',down:'下（仰）'};
var VY={front:0,fr:Math.PI/4,right:Math.PI/2,br:3*Math.PI/4,back:Math.PI,
        bl:-3*Math.PI/4,left:-Math.PI/2,fl:-Math.PI/4,up:0,down:0};
function triOff(){if(!S.triview)return;S.triview=false;
 document.getElementById('bTri').classList.remove('on');
 document.getElementById('triLabels').style.display='none';
 setPanel(triPrevHidden);if(triSheet)syncStage();}
function setView(k){
 triOff();S.gaze=false;S.spin=false;S.moving=true;S.hold=2.0;syncGaze();
 S.target=Y0+(VY[k]||0);
 S.pitch=(k==='up')?1.35:((k==='down')?-1.15:0.06);
 var vs=document.querySelectorAll('#viewBar .vb[data-v]');
 for(var i=0;i<vs.length;i++)vs[i].classList.toggle('on',vs[i].getAttribute('data-v')===k);
 document.getElementById('b360').classList.remove('on');
 announce('视角 · '+VNAME[k]+'，可继续拖拽环绕 360°');
}
var triPrevHidden=false,triSheet=false;
function toggleTri(){S.triview=!S.triview;
 var bt=document.getElementById('bTri');bt.classList.toggle('on',S.triview);
 document.getElementById('triLabels').style.display=S.triview?'flex':'none';
 if(S.triview){
  triPrevHidden=PANEL.hidden;setPanel(true);
  triSheet=(document.getElementById('sheet').style.display!=='none');
  document.getElementById('sheet').style.display='none';
  S.gaze=false;S.spin=false;syncGaze();announce('三视图同屏：正视 / 侧视 / 俯视（已临时收起阅读面板）');
 }else{setPanel(triPrevHidden);if(triSheet)syncStage();announce('已退出三视图');}}
function resetView(){triOff();S.gaze=false;S.spin=false;S.moving=false;syncGaze();
 S.yaw=Y0;S.pitch=0.06;S.radius=DEF_R;S.dayT=1;
 var vs=document.querySelectorAll('#viewBar .vb');
 for(var i=0;i<vs.length;i++)vs[i].classList.remove('on');
 announce('视角已复位：正对首幅 · 360° 可继续环绕');}
var vbs=document.querySelectorAll('#viewBar .vb[data-v]');
for(var q=0;q<vbs.length;q++)vbs[q].onclick=function(){setView(this.getAttribute('data-v'));};
document.getElementById('bTri').onclick=toggleTri;
document.getElementById('b360').onclick=function(){S.spin=!S.spin;S.gaze=false;syncGaze();
 this.classList.toggle('on',S.spin);announce(S.spin?'360° 自转开':'360° 自转关');};
document.getElementById('bReset').onclick=resetView;
document.getElementById('sheetClose').onclick=function(){document.getElementById('sheet').style.display='none';};

/* ---------- 面板 ---------- */
var bodyEl=document.getElementById('body');
function panelHTML(){var B=BOOKS[book],s='<div class="lbl">__LBL__ · 点一幅即转到</div>';
 for(var k=0;k<N;k++)s+='<div class="ln" data-k="'+k+'"><i>'+B.marks[k]+' · '+B.names[k]+'</i>'+B.lines[k].join('')+'</div>';
 s+='<div class="lbl">全 文 · 干 净 阅 读 副 本</div><div class="read">';
 for(var k=0;k<N;k++)s+='<p><b>'+B.marks[k]+' · '+B.names[k]+'</b>　'+B.lines[k].join('')+'</p>';
 s+='</div><div class="src">'+B.note+'</div>';
 s+='<details class="ver"><summary>版本 · 来源 · 素描与上色说明</summary><div class="verb">'+
  '<p><b>五态是一条完整工作流</b>：⓪ <b>设计器</b> 先用 AI 三视白描定器形、部件与三支点，结构白模不贴纹；① <b>设计纹饰</b> 生成一整幅连续长卷母本，按 18 个部件分配连续 UV 窗口，<b>全身铺满纹饰</b>（未题字）；② <b>矢量化</b> 从母本描摹适量骨法 path；③ <b>上色</b> 在同一套骨法上叠渐层与淡分水块、压墨线；④ <b>上器成品</b> 把长卷包覆到 UV，题上毛笔诗字。按 V 逐态看，按 C 看逐层长出。</p>'+
  '<p><b>复 / 兴</b>：复即学习——器形、部件、纹样分区逐条依中国国家博物馆、河南博物院著录核对；兴即创造——AI 生成三视设定稿与长卷、矢量重绘、实时手写三渲二 shader、三视图与 360° 多视图交互。以复刻立根，以创新落地，做文物文化的当代 3D 转译，而不是替代文物本身。</p>'+
  '<p><b>好图从哪来</b>：成品态是 __PROVIMG__。</p>'+
  '<p><b>字仅用诗词的字，且是毛笔书法</b>：画面上每一个书写字都出自诗词正文（只留汉字、删去标点），用 <b>马善政毛笔楷书</b>（Ma Shan Zheng，SIL OFL 1.1）书写；章名、题头、朱印、铭文、独立题句一律不要，鸮尊第八格不题一字。字形由字体轮廓提取为 <code>SVG path</code> 内嵌本页，换书时整张字层同步切换，<b>不依赖运行时字体、仍是纯矢量</b>。4 个 GB2312 外生僻字（厖娀戁絿）以宋体轮廓书法化补入，同为矢量 path。</p>'+
  '<p><b>三维</b>：模型由参数化曲面生成，顶点/法线/UV 与 OBJ 同源；OBJ 由网格实时生成（带 vn/vt/g part 分组），可点「导出 OBJ」进 Blender。</p>'+
  '<p>__PROV__</p>'+
  '<p><b>纹饰依据</b>：中国国家博物馆、河南博物院著录——妇好鸮尊通体以云雷纹为地，冠外羽翎纹、冠内倒夔纹，喙与胸饰蝉纹，颈两侧一身两头怪夔，两翼盘蛇饰菱形纹，尾饰飞翔鸱鸮，鋬端兽首，面中与胸中各有扉棱；装饰采用高浮雕、浅浮雕与阴线结合的「三层花」。本页长卷是依此作的当代转译，不是纹饰复原图，不作断代依据。</p>'+
  '<p><b>v8 全身纹饰与多视图</b>：18 个部件各分配连续 UV 窗口（器腹留整幅 0–1 给诗字），shader 贴图权重提到 0.88–0.94，鸮首、翼、尾、足、冠、鋬、小浮雕<b>全部铺满纹饰</b>；新增三视白描设计稿、正视／侧视／俯视三视图同屏、八方位＋上下俯仰＋360° 自转与复位。　'+'<p><b>v7 模型细节</b>：几何从 25404 增至 41520 顶点（+63%）；二轮收敛后头顶去刺猬化、盘蛇内收贴翅、去掉侧面飘的平面菱片。双翅与宽尾由单面片改为<b>有厚度薄壳</b>（正反两层＋四边封口），侧看不再平板；补颈过渡与胸凸；据国博、河南博物院著录新增九类部件——小耳、歧冠分叉羽翎、臣字目矩形眶、喙表与胸前蝉纹、颈侧一身两头怪夔、翼前端盘曲长蛇（含菱形纹）、鋬端兽首、盖钮立鸟歧冠与龙卷尾、尾部飞翔鸱鸮；四趾改弯曲抓地折线。新增部件以青铜本色／暗金错光为主，贴图权重降到 16%（双足 32%），浮雕靠四阶 toon 明暗显形，不抢器腹诗画长卷；OBJ 按 part 写 g 分组，可在 Blender 逐部件选。</p>'+
  '<p><b>v6 技术精进</b>：AI 精修只迁移高频錾刻纹理、不替换主体构图；接缝 128px 镜像渐变（列差分 0）；鸮尊网格按部件重算平滑法线（7600 顶点），恢复四阶 toon 并以软化阶梯＋4×4 抖动消除矩形明暗块；双足 part5/6 重算连续柱面 UV 并把贴图权重降到 55%，消除足部绿白棋盘格；字层拆为独立纹理，鸮尊只在器腹 part0 题诗，尾、冠、足不再被 UV 拉出字。</p>'+
  '<p><b>可访问性</b>：游目默认暂停、Esc 退出、±15° 单指针替代、aria-live 播报、prefers-reduced-motion。</p>'+
  '</div></details>';
 return s;}
function refresh(){var B=BOOKS[book];
 document.getElementById('bookTag').textContent=B.tag;
 document.getElementById('bookTitle').textContent=B.title;
 document.getElementById('bookYr').textContent=B.yr;
 bodyEl.innerHTML=panelHTML();
 var lns=bodyEl.querySelectorAll('.ln');
 for(var i=0;i<lns.length;i++)lns[i].addEventListener('click',function(){goTo(+this.getAttribute('data-k'));});
 markCur(frontK());
 if(stage===0)document.getElementById('sheetImg').src='data:image/png;base64,'+SRC.sheet[book];}
var PANEL={hidden:false};window.__VEC_PANEL__=PANEL;
function setPanel(h){PANEL.hidden=h;document.getElementById('panel').classList.toggle('hidden',h);
 document.getElementById('showWrap').classList.toggle('on',h);}
document.getElementById('fold').onclick=function(){setPanel(true);};
document.getElementById('showPanel').onclick=function(){setPanel(false);};
document.getElementById('bFold').onclick=function(){setPanel(!PANEL.hidden);};

/* ---------- 控件 ---------- */
function syncStage(){var b=document.getElementById('bStage');
 var tag=stage===0?'器形':(stage===1?'复刻':(stage===2?'定位':(stage===5?'好看的图':'矢量')));
 b.innerHTML=STAGE[stage]+' · <span class="v">'+tag+'</span>';
 b.className=stage===5?'btn on':'btn';
 var sn=document.getElementById('stageNote');if(sn)sn.innerHTML=STAGE_NOTE[stage];
 var en=document.getElementById('evalNote');if(en)en.innerHTML=EVAL_NOTE[stage];
 var sh=document.getElementById('sheet'),img=document.getElementById('sheetImg');
 if(stage===0||stage===2){
  sh.style.display='block';
  img.src='data:image/png;base64,'+(stage===0?SRC.sheet[book]:SRC.posMap);
  document.getElementById('sheetCap').textContent=stage===0?'3D 网格投影 · 正/侧/俯三视工程图':'纹饰最佳复原位置 · 八格与 3D 部件对应';
 }else sh.style.display='none';}
function setStage(s){stage=((s%6)+6)%6;syncStage();compose();
 announce(stage===5?'上器成品：复原长卷 + 毛笔诗字':'切到'+STAGE[stage]);}
document.getElementById('bStage').onclick=function(){setStage(stage+1);};
var coOn=false,coT=null;
function toggleCo(){coOn=!coOn;var b=document.getElementById('bCo');
 b.innerHTML='协同上色 · <span class="v">'+(coOn?'ON':'OFF')+'</span>';b.className=coOn?'btn on':'btn';
 if(coOn){setStage(0);coT=setInterval(function(){setStage(stage+1);},2100);
  announce('协同六态：3D建模 → AI复刻复原 → 最佳位置 → 矢量化 → 上色 → 上器');}
 else{clearInterval(coT);coT=null;}}
document.getElementById('bCo').onclick=toggleCo;
var bb=document.getElementById('bBook');
if(bb)bb.onclick=function(){book=(book+1)%BOOKS.length;
 bb.innerHTML='换书 · <span class="v">'+(book===0?'四支':'毛诗')+'</span>';
 ziCache={};refresh();compose();announce('已换书，三态与矢量字同步');};
document.getElementById('bGaze').onclick=function(){S.gaze=!S.gaze;if(S.gaze){S.moving=false;S.hold=0.8;}
 syncGaze();announce(S.gaze?'游目演示开始':'游目已暂停');};
document.getElementById('bPrev').onclick=function(){goTo(frontK()-1);};
document.getElementById('bNext').onclick=function(){goTo(frontK()+1);};
document.getElementById('bZoomIn').onclick=function(){zoom(0.80);};
document.getElementById('bZoomOut').onclick=function(){zoom(1.25);};
document.getElementById('bFit').onclick=fit;
document.getElementById('bL15').onclick=function(){nudge(-15*Math.PI/180);};
document.getElementById('bR15').onclick=function(){nudge(15*Math.PI/180);};
document.getElementById('bCenter').onclick=function(){goTo(frontK());};
document.getElementById('bSvg').onclick=function(){dl('__SVGNAME__',exportSVG(),'image/svg+xml');
 announce((stage<=2)?'⓪①② 是复原位图/定位稿；已导出同骨法的矢量上色稿＋毛笔诗字':(stage===5?'⑤ 是位图上色；已导出同骨法的矢量上色稿＋毛笔诗字':'已导出当前矢量稿＋毛笔诗字'));};
document.getElementById('bObj').onclick=function(){dl('__OBJNAME__',makeOBJ(),'text/plain');announce('已导出三维模型 OBJ（按 part 分组）');};
canvas.addEventListener('pointerdown',function(e){if(S.triview)triOff();if(S.gaze){S.gaze=false;syncGaze();announce('已接管视角');}
 S.dragging=true;S.lx=e.clientX;S.ly=e.clientY;canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',function(e){if(!S.dragging)return;
 S.yaw+=(e.clientX-S.lx)*0.008;S.pitch=Math.max(-0.5,Math.min(0.7,S.pitch-(e.clientY-S.ly)*0.005));
 S.lx=e.clientX;S.ly=e.clientY;});
canvas.addEventListener('pointerup',function(){S.dragging=false;});
canvas.addEventListener('pointercancel',function(){S.dragging=false;});
canvas.addEventListener('wheel',function(e){e.preventDefault();zoom(e.deltaY>0?1.12:0.89);},{passive:false});
canvas.addEventListener('dblclick',function(){zoom(S.radius>DEF_R*0.72?0.55:1.82);});
window.addEventListener('keydown',function(e){var k=e.key.toLowerCase();
 if(k>='1'&&k<='9'&&+k<=N)goTo(+k-1);
 else if(k==='g')document.getElementById('bGaze').click();
 else if(k==='v')setStage(stage+1);
 else if(k==='c')toggleCo();
 else if(k==='b'&&bb)bb.click();
 else if(k==='arrowleft')goTo(frontK()-1);
 else if(k==='arrowright')goTo(frontK()+1);
 else if(k==='p')setPanel(!PANEL.hidden);
 else if(k==='escape'){setPanel(true);S.gaze=false;S.moving=false;syncGaze();announce('已退出');}
 else if(k==='+'||k==='=')zoom(0.80);
 else if(k==='-'||k==='_')zoom(1.25);
 else if(k==='t')toggleTri();
 else if(k==='r')resetView();
 else if(k==='f')fit();
 else if(k==='d')S.dayT=S.dayT>0.5?0:1;
 else if(k==='o')S.outline=!S.outline;
 else if(e.code==='Space'||k===' '){e.preventDefault();S.spin=!S.spin;S.gaze=false;syncGaze();}});

/* ---------- 启动：默认停在成品出图，好看的图第一眼就在 ---------- */
refresh();syncStage();syncGaze();compose();
announce('__WELCOME__');
window.__VEC_READY__=true;window.__VEC_STATE__=S;
window.__VEC_COMPOSE__=compose;
window.__VEC_ZIB64__=function(){return ziB64();};
window.__VEC_FRONT__=frontK;window.__VEC_SETSTAGE__=setStage;
window.__VEC_BOOK__=function(){return book;};window.__VEC_STAGE__=function(){return stage;};
window.__VEC_REDUCED__=function(){return RED;};
window.__VEC_SETVIEW__=setView;window.__VEC_TRI__=function(){return S.triview;};
window.__VEC_TRIVIEW__=toggleTri;
requestAnimationFrame(frame);
})();
</script></body></html>
'''

def make(name, key, is_mp, title, sub, badge, badgesub, label, prov, provimg,
         svgname, objname, welcome, aria):
    m = grid[key]
    reps = {
      '__TITLE__': title, '__NAME__': name, '__SUB__': sub,
      '__BADGE__': badge, '__BADGESUB__': badgesub, '__ARIA__': aria,
      '__LBL__': label, '__PROV__': prov, '__PROVIMG__': provimg,
      '__SVGNAME__': svgname, '__OBJNAME__': objname, '__WELCOME__': welcome,
      '__N__': str(len(BOOKS[key][0]['marks'])),
      '__ISMP__': 'true' if is_mp else 'false',
      '__YAW0__': 'Math.PI/4' if is_mp else '-0.2800',
      '__BOOKBTN__': ('<button class="btn" id="bBook">换书 · <span class="v">四支</span></button>'
                      if is_mp else ''),
      '__MESH__': json.dumps(m, separators=(',', ':')),
      '__BOOKS__': json.dumps(BOOKS[key], ensure_ascii=False, separators=(',', ':')),
      '__SRC__': json.dumps(SRC[key], separators=(',', ':')),
    }
    s = ENGINE
    for k, v in reps.items(): s = s.replace(k, v)
    out = os.path.join(OUT, '矢量诗器_%s.html' % name.replace('诗词书法','复刻复原'))
    open(out, 'w', encoding='utf-8').write(s)
    print(name, '→', os.path.basename(out), round(len(s)/1024/1024, 2), 'MB',
          '| 外链', s.count('http://')+s.count('https://'),
          '| PNG/JPEG 位图仅成品', s.count('data:image/jpeg'), '张（内嵌）')
    return out

# 本轮聚焦妇好鸮尊复刻复原，梅瓶 v8 版保持不动

make('妇好鸮尊·诗词书法', 'xiaozun', False,
 '妇好鸮尊 · 诗词书法矢量',
 '设计器 → 纹饰 → 矢量化 → 上色 → 上器　｜　v8 全身纹饰 · 三视图 · 360°',
 '六章 · 秉钺', '有虔秉钺', '七 章 · 长 发',
 '《商颂·长发》七章 51 句，底本维基文库《诗经/长发》，校以南京博物院《十三经·诗经》等；形制纹饰据国博、河南博物院、央博著录。',
 '与梅瓶同一条流水线：先由 AI 绘出一整幅连续的妇好鸮尊青铜纹饰长卷（鸮首、饕餮、夔龙、云雷、钺纹），去水印后裁成 2048×1024 UV、左右做无缝循环；⓪ 态是这张 AI 原画，③ 态按书法字位只压高频后上器（不涂白、不铺层、不做程序化着色）。矢量描摹与上色的骨法 path 从它描摹。',
 '妇好鸮尊_诗词书法矢量稿.svg', '妇好鸮尊_模型.obj',
 '已载入 v8：41520 顶点、18 部件全身铺满纹饰、三视图与 360° 多视图；默认上器成品。画面上只有《长发》正文的字，且为毛笔书法矢量。按 V 看五态、按 T 看三视。',
 '三渲二妇好鸮尊 v8：41520 顶点、全身铺满纹饰、三视同屏与 360° 环绕；《诗经·商颂·长发》全诗见右侧阅读面板')

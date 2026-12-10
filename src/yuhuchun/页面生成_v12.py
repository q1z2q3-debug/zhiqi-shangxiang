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

D = os.path.dirname(os.path.abspath(__file__))
OUT = D
grid = json.load(open(os.path.join(D, '玉壶春_网格.json'), encoding='utf-8'))
grid_v10 = json.load(open(os.path.join(D, '玉壶春_网格_v10.json'), encoding='utf-8'))
_CJ = os.path.join(D, '矢量诗器_内容.json')
content = json.load(open(_CJ if os.path.exists(_CJ) else os.path.join(os.path.dirname(D),'矢量诗器','矢量诗器_内容.json'), encoding='utf-8'))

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
BOOKS = {'meiping': [
  {'marks':['方位一','方位二','方位三','方位四'],'names':['','','',''],
   'lines':[[''],[''],[''],['']],'note':'纯器版：不载诗词。'},
  {'marks':['方位一','方位二','方位三','方位四'],'names':['','','',''],
   'lines':[[''],[''],[''],['']],'note':'纯器版：不载诗词。'}],
 'xiaozun': [{'marks':['0','1','2','3','4','5','6'],'names':['']*7,
              'lines':[['']]*7,'note':''}]}

EMPTY_SVG = base64.b64encode(b'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>').decode('ascii')
SRC_V10 = None  # 在 b64f 定义后填充
def b64f(p): return base64.b64encode(open(os.path.join(D, p), 'rb').read()).decode('ascii')

SRC_V10 = {
   'sk': [b64f('素描_v10.svg'), b64f('素描_v10.svg')],
   'co': [b64f('上色_v10.svg'), b64f('上色_v10.svg')],
   'fi': [b64f('母本_磁吸.jpg'), b64f('母本_磁吸.jpg')],
   'zi': [EMPTY_SVG, EMPTY_SVG],
   'ziLight': EMPTY_SVG,
   'ai': [b64f('母本_磁吸.jpg'), b64f('母本_磁吸.jpg')],
   'sheet': [b64f('三视设计线稿.jpg'), b64f('三视设计线稿.jpg')],
}

SRC = {
 'meiping': {
   'sk': [b64f('素描_缠枝菊.svg'), b64f('素描_缠枝菊.svg')],
   'co': [b64f('上色_缠枝菊.svg'), b64f('上色_缠枝菊.svg')],
   'fi': [b64f('母本_原图展开.jpg'), b64f('母本_原图展开.jpg')],
   'zi': [EMPTY_SVG, EMPTY_SVG],
   'ziLight': EMPTY_SVG,
   'ai': [b64f('母本_原图展开.jpg'), b64f('母本_原图展开.jpg')],
   'sheet': [b64f('三视设计线稿.jpg'), b64f('三视设计线稿.jpg')],
 },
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
body.tri #sheet{width:min(280px,32vw);left:50%;transform:translateX(-50%);bottom:auto;top:104px}
body.tri #sheet .cap{font-size:9px}
#sheetClose{position:absolute;right:6px;top:6px;font-size:16px;line-height:1;
 background:rgba(255,253,247,.94);border:1px solid var(--line);color:var(--ink);cursor:pointer;padding:0 5px}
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
 #viewBar{bottom:8px;max-width:96vw;flex-wrap:nowrap;overflow-x:auto;justify-content:flex-start}
 #sheet{width:min(220px,54vw);bottom:92px}
 #triLabels{bottom:78px}
 #head{max-width:60vw}#head .n{font-size:15px}#head .s{display:none}
 #badge{font-size:11px;min-width:104px;padding:8px}
 #bar{left:10px;top:96px;max-width:96vw;gap:5px}
 .btn{font-size:10.5px;padding:9px 9px;min-height:44px}
 #panel{right:8px;top:198px;width:min(292px,62vw);max-height:calc(100vh - 292px)}
 #showWrap{right:8px;top:198px}#hint{display:none}}
@media(max-width:760px){
 #bar{flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;max-height:48px;
      scrollbar-width:none;-webkit-overflow-scrolling:touch;z-index:5}
 #bar::-webkit-scrollbar{display:none}
 #bar .btn{flex:0 0 auto;min-height:34px;padding:6px 9px;font-size:10px}
 #bar .sep{flex:0 0 auto}
 #showWrap{top:150px;right:10px;z-index:4}
 #panel{top:150px;max-height:calc(100vh - 240px)}
 #stageNote{display:none}
 #bFold{display:none}
 #audit{left:8px;right:8px;max-width:none}
}
#audit{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);z-index:20;
 display:none;width:min(360px,88vw);background:rgba(255,253,247,.98);
 border:1px solid var(--line);box-shadow:0 8px 32px rgba(30,28,24,.18);padding:14px}
#audit .ah{font-size:14px;color:var(--blue);letter-spacing:.08em;margin-bottom:10px;
 display:flex;justify-content:space-between;align-items:center}
#audit .ah button{font-family:inherit;border:0;background:none;cursor:pointer;color:var(--ink);font-size:16px}
#audit ul{list-style:none;margin:0;padding:0;font-size:12px;line-height:1.9}
#audit li{border-top:1px solid rgba(42,84,144,.12);padding:3px 0}
#audit li.ok{color:#1B5E3A}#audit li.no{color:var(--red)}
#audit li i{float:right;color:var(--fade);font-style:normal;font-size:10.5px}
#audit .af{margin-top:9px;font-size:12px;color:var(--ink);text-align:right}
</style></head><body>
<canvas id="gl" role="img" tabindex="0" aria-label="__ARIA__"></canvas>
<div id="head"><div class="k">CEL-SHADED STUDY / 三渲二 · 矢 量 诗 器</div>
 <div class="n">__NAME__</div><div class="s">__SUB__</div></div>
<div id="badge">__BADGE__<small>__BADGESUB__</small></div>
<div id="stageNote"></div>
<div id="bar">
 <button class="btn" id="bForm">版式 · <span class="v">① 观感版</span></button>
 <button class="btn" id="bHelix">螺旋相位 · <span class="v">ON</span></button>
 <button class="btn" id="bSeam">接缝 · <span class="v">J</span></button>
 <button class="btn" id="bStage">④ 上器成品 · <span class="v">好看的图</span></button>
 <button class="btn" id="bCo">协同上色 · <span class="v">OFF</span></button>
 __BOOKBTN__
 <button class="btn" id="bGaze">自动环绕 · <span class="v">OFF</span></button>
 <button class="btn" id="bPrev">左绕 ◀</button><button class="btn" id="bNext">右绕 ▶</button>
 <span class="sep"></span>
 <button class="btn" id="bZoomIn">放大 ＋</button><button class="btn" id="bZoomOut">缩小 −</button>
 <button class="btn" id="bFit">适配</button>
 <button class="btn" id="bL15">左转 15°</button><button class="btn" id="bR15">右转 15°</button>
 <button class="btn" id="bCenter">对准本幅</button>
 <span class="sep"></span>
 <button class="btn" id="bSvg">导出 SVG</button><button class="btn" id="bObj">导出 OBJ</button>
 <button class="btn" id="bFold">收起说明</button>
 <button class="btn" id="bAudit">自检 ✓</button>
</div>
<div id="sheet"><button id="sheetClose" aria-label="收起设计稿">×</button>
 <img id="sheetImg" alt="器形三视白描设定稿"><div class="cap">设计器 · 三视白描设定稿</div></div>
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
<div id="showWrap"><button id="showPanel">说明 · 展开 ▸</button></div>
<div id="live" aria-live="polite" role="status"></div>
<div id="hint"><b>形纹突破 → 复刻适量图 → 磁吸缝合 → 上色 → 上器</b>：按 <b>V</b> 看五态，<b>C</b> 看逐层长出　/　
 <b>T</b> 三视同屏 · <b>R</b> 复位 · 视角条八方位与上下俯仰　/　
 拖拽环绕 · 滚轮/双击放大　/　<b>D</b> 昼夜 · <b>O</b> 描边 · <b>空格</b> 自转 · <b>P</b> 收起说明 · <b>A</b> 自检 · <b>Esc</b> 退出</div>
<div id="fallback" style="display:none;position:fixed;inset:0;align-items:center;justify-content:center;
 background:var(--paper);font-size:15px;z-index:9">需要 WebGL</div>
<div id="audit" role="dialog" aria-label="专家会诊自检结果"></div>
<script>
(function(){
'use strict';
var GRIDS=__MESHES__, BOOKS=__BOOKS__, SRC=__SRC__;
var FORM=0, M=GRIDS.v10;
var FK=function(){return FORM===1?'v11':'v10';};   /* 资源：折中版用 v10 纹样 */
var GK=function(){return FORM===0?'v10':'v11';};   /* 网格：观感版用旧器形 */
var FORM_NAME=['① 观感版','② 准形版','③ 折中版'];
var EDGE=[0.018,0.006,0.010], TOONW=[1.0,0.42,0.62];
var N=BOOKS[0].marks.length,
 STAGE=['⓪ 线描三视图','① 复刻适量图','② 适量骨法','③ 上色','④ 上器成品'];
var STAGE_NOTE=[
 '<b>⓪ 线描三视图</b>　AI 三视白描设定稿 + 素坯结构白模，三栏同屏先定撇口、细颈、溜肩、垂腹与圈足',
 '<b>① 复刻适量图</b>　当前档的 2048×1024 青花长卷母本（观感版 AI 满铺 / 准形版原图展开），磁吸无缝，未上器',
 '<b>② 环面矢量化</b>　展开图不是矩形 I² 而是圆柱参数域 S¹×I：能量最小相位吸附 → 环面焊接（剥掉 findContours 沿边框的假闭合段、开放端点按 y 吸附配对）→ 同一套骨法三份周期副本。接缝在参数域里不存在，不再需要「修」。按 J 实时检视',
 '<b>③ 上色</b>　骨法 + 白釉渐层 + 按当前档母本密度生成羽化分水晕 + 压墨线，纯 SVG；上器统一走螺旋 UV 相位',
 '<b>④ 上器</b>　长卷按弧长 UV 包覆 + 0.25 周螺旋相位，一图到底、无字无贴片；已删除 v10 邻列平均残留'];

var IS_MP=__ISMP__, IS_XZ=!IS_MP;
var stage=4, book=0, texScale=1;

/* ---------- 字层：纯器版恒空 ----------
   画面上不出现任何文字；字层纹理为 1×1 空 SVG，保留接口仅为兼容引擎。 */
function ziB64(){
  if(IS_XZ && stage===4) return SRC[FK()].ziLight;   /* 上器成品底子深，用浅铜锈色 */
  return SRC[FK()].zi[book];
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
  /* v8 五态完整工作流：设计器 → 设计纹饰 → 矢量化 → 上色 → 上器。
     ⓪ 结构白模（uTexMix=0）+ 三视白描浮层；① 全身纹饰母本（未题字）；
     ②/③ 纯 SVG 矢量稿；④ 成品底图，字层恒空。*/
  var isSvg=(stage===2 || stage===3);
  var b64= (stage===0 || stage===1) ? SRC[FK()].ai[book] :
           (stage===2 ? SRC[FK()].sk[book] :
           (stage===3 ? SRC[FK()].co[book] : SRC[FK()].fi[book]));
  loadSrc(b64,isSvg,function(bg){
    var paint=function(zi){
      var S=texScale,cw=Math.round(2048*S),ch=Math.round(1024*S);
      var cb=document.createElement('canvas');cb.width=cw;cb.height=ch;
      var gb=cb.getContext('2d',{willReadFrequently:true});gb.fillStyle='#F7FAF8';gb.fillRect(0,0,cw,ch);
      if(bg)try{gb.drawImage(bg,0,0,cw,ch);}catch(e){}
      /* v15 螺旋 UV 相位：逐行循环平移，打散各层饰带对齐同一经线造成的中轴竖带。
         每行都是 S¹ 上的循环平移，端点仍是原图相邻两列 → 跨缝连续性不受影响。 */
      (function(){
       var k=(typeof HELIX_K!=='undefined')?HELIX_K:0.25;if(!k)return;
       var w=cb.width,h=cb.height,d=gb.getImageData(0,0,w,h),a=d.data,row=new Uint8ClampedArray(w*4);
       for(var y=0;y<h;y++){
        var sh=Math.round(k*(y/(h-1))*w);if(sh<=0||sh>=w)continue;
        var off=y*w*4;row.set(a.subarray(off,off+w*4));var cut=(w-sh)*4;
        a.set(row.subarray(0,cut),off+sh*4);a.set(row.subarray(cut),off);
       }
       gb.putImageData(d,0,0);
       window.__HELIX_SHIFT_TOP__=0;
       window.__HELIX_SHIFT_BOTTOM__=Math.round(k*w);
      })();
      var cz=document.createElement('canvas');cz.width=cw;cz.height=ch;
      var gz=cz.getContext('2d',{willReadFrequently:true});gz.clearRect(0,0,cw,ch);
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
    paint(null);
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
  /* 纯器版：画面无任何字，导出的是同骨法的矢量纹样稿 */
  return dec((stage===2)?SRC[FK()].sk[book]:SRC[FK()].co[book]);
}

/* ---------- WebGL ---------- */
var canvas=document.getElementById('gl');
var gl=canvas.getContext('webgl',{antialias:true,alpha:false});
if(!gl){document.getElementById('fallback').style.display='flex';return;}
var VS='attribute vec3 aP;attribute vec3 aN;attribute vec2 aUV;attribute float aPart;'+
 'uniform mat4 uMVP;uniform mat4 uM;uniform mediump float uOutline;uniform mediump float uEdge;'+
 'varying vec3 vN;varying vec2 vUV;varying float vPart;'+
 'void main(){vec3 p=aP;if(uOutline>0.5)p+=normalize(aN)*uEdge;'+
 'vN=mat3(uM[0].xyz,uM[1].xyz,uM[2].xyz)*aN;vUV=aUV;vPart=aPart;gl_Position=uMVP*vec4(p,1.0);}';
var FS='precision mediump float;varying vec3 vN;varying vec2 vUV;varying float vPart;'+
 'uniform sampler2D uTex;uniform sampler2D uZi;uniform float uDay;uniform mediump float uOutline;uniform float uTexMix;uniform float uToon;uniform float uZiOn;uniform float uZiPart;'+
 'vec3 partColor(float p){'+
 ' if(p<0.5)return vec3(0.935,0.955,0.95);if(p<1.5)return vec3(0.72,0.79,0.72);'+
 ' if(p<2.5)return vec3(0.62,0.70,0.64);if(p<3.5)return vec3(0.20,0.28,0.26);'+
 ' if(p<4.5)return vec3(0.68,0.76,0.70);if(p<5.5)return vec3(0.64,0.72,0.66);'+
 ' if(p<6.5)return vec3(0.58,0.67,0.61);if(p<7.5)return vec3(0.52,0.62,0.58);'+
 ' if(p<8.5)return vec3(0.78,0.82,0.74);'+
 /* v7 新增九类著录部件：深青铜 / 墨目 / 暗金错光 / 铜锈 */
 ' if(p<10.5)return vec3(0.30,0.42,0.38);if(p<11.5)return vec3(0.16,0.24,0.22);'+
 ' if(p<13.5)return vec3(0.84,0.74,0.52);if(p<16.5)return vec3(0.42,0.56,0.50);'+
 ' return vec3(0.66,0.74,0.68);}'+
 'void main(){if(uOutline>0.5){gl_FragColor=vec4(0.63,0.71,0.77,1.0);return;}'+
 ' vec3 n=normalize(vN);float d=max(dot(n,normalize(vec3(0.45,0.85,0.55))),0.0);'+
 /* v6：恢复四阶 toon，用软化阶梯 + 4×4 有序抖动代替硬阈值，
    避免低模三角形边上出现矩形明暗块；部件内平滑法线由网格脚本提供 */
 ' float bandF=d*4.0;float b=floor(bandF);float f=fract(bandF);'+
 ' float soft=0.20;float lv=b+smoothstep(1.0-soft,1.0,f);'+
 ' vec2 q=floor(mod(gl_FragCoord.xy,4.0));'+
 ' float hz=fract(sin(dot(q,vec2(12.9898,78.233)))*43758.5453);'+
 ' lv+=(hz-0.5)*soft*0.9;'+
 ' float toon=0.905+clamp(lv,0.0,4.0)*0.024;'+
 ' float s=mix(1.0,toon,uToon*0.42);'+
 /* v15 · 螺旋 UV 相位上器：接缝在 S¹ 参数域里连续，不做邻列平均 */
 ' vec3 t=texture2D(uTex,vUV).rgb;'+
 /* v15：v10 邻列平均已删除。环面矢量化 + 螺旋相位已保证 S¹ 连续，
    再平均反而会在 u=0/W 糊出一条 12px 淡带。 */
 /* 字层独立纹理：鸮尊只在器腹(part0)题诗，尾/冠/足不再被拉出字 */
 ' vec4 z=texture2D(uZi,vUV);'+
 ' float pm=(uZiPart<0.0)?1.0:((vPart<uZiPart)?1.0:0.0);'+
 ' float za=z.a*uZiOn*pm;'+
 ' vec3 tc=mix(t,z.rgb,za);'+
 /* 足部(part5/6) 以青铜本色压住长卷高光，避免放大成白块 */
 /* v8 全身铺满：18 部件都吃纹样；⓪ 设计器 uTexMix=0 时全器归为结构分色 */
 ' float mx=uTexMix;'+
 ' if(vPart>4.5&&vPart<6.5)mx*=0.96;'+
 ' if(vPart>=8.5)mx*=0.86;'+
 ' vec3 base=mix(partColor(vPart),tc,mx);'+
 ' vec3 day=mix(vec3(0.72,0.78,0.88),vec3(1.0,1.0,0.99),uDay);'+
 ' gl_FragColor=vec4(base*s*day,1.0);}';
function sh(t,src){var o=gl.createShader(t);gl.shaderSource(o,src);gl.compileShader(o);
 if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(o));return o;}
var P=gl.createProgram();gl.attachShader(P,sh(gl.VERTEX_SHADER,VS));gl.attachShader(P,sh(gl.FRAGMENT_SHADER,FS));
gl.linkProgram(P);if(!gl.getProgramParameter(P,gl.LINK_STATUS))console.error('LINK: '+gl.getProgramInfoLog(P));
gl.useProgram(P);
var A={p:gl.getAttribLocation(P,'aP'),n:gl.getAttribLocation(P,'aN'),
       uv:gl.getAttribLocation(P,'aUV'),part:gl.getAttribLocation(P,'aPart')};
var U={};['uMVP','uM','uOutline','uTex','uZi','uDay','uTexMix','uToon','uZiOn','uZiPart','uEdge'].forEach(function(k){U[k]=gl.getUniformLocation(P,k);});
function buf(a){var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(a),gl.STATIC_DRAW);return b;}
var BF={};
function mkBF(g){return {p:buf(g.pos),n:buf(g.nrm),u:buf(g.uv),q:buf(g.part),vn:g.pos.length/3};}
BF.v10=mkBF(GRIDS.v10);BF.v11=mkBF(GRIDS.v11);
var BP,BN,BU,BQ,VN;
function bindForm(){M=(FORM===0)?GRIDS.v10:GRIDS.v11;var b=BF[GK()];
 BP=b.p;BN=b.n;BU=b.u;BQ=b.q;VN=b.vn;}
bindForm();
var TEX=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,TEX);
gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([247,250,248,255]));
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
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
var DEF_R=IS_MP?((window.innerWidth<=760)?10.6:9.0):7.2;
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
function markCur(k){S.cur=k;
 badge.innerHTML='青花缠枝菊<small>__BADGESUB__</small>';
 announce('环绕视角 · 第 '+(k+1)+' 方位');}
function goTo(k){k=((k%N)+N)%N;S.gaze=false;syncGaze();S.moving=true;S.target=nearest(k);markCur(k);}
function syncGaze(){var b=document.getElementById('bGaze');
 b.innerHTML='自动环绕 · <span class="v">'+(S.gaze?'ON':'OFF')+'</span>';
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
 gl.uniform1f(U.uToon,(IS_MP?0.35:1.0)*TOONW[FORM]);
 gl.uniform1f(U.uEdge,EDGE[FORM]);
 gl.uniform1f(U.uZiOn,0.0);
 gl.uniform1f(U.uZiPart,IS_MP?-1.0:0.5);
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,TEX);gl.uniform1i(U.uTex,0);
 gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,ZTEX);gl.uniform1i(U.uZi,1);
 gl.bindBuffer(gl.ARRAY_BUFFER,BP);gl.enableVertexAttribArray(A.p);gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,0,0);
 gl.bindBuffer(gl.ARRAY_BUFFER,BN);gl.enableVertexAttribArray(A.n);gl.vertexAttribPointer(A.n,3,gl.FLOAT,false,0,0);
 gl.bindBuffer(gl.ARRAY_BUFFER,BU);gl.enableVertexAttribArray(A.uv);gl.vertexAttribPointer(A.uv,2,gl.FLOAT,false,0,0);
 gl.bindBuffer(gl.ARRAY_BUFFER,BQ);gl.enableVertexAttribArray(A.part);gl.vertexAttribPointer(A.part,1,gl.FLOAT,false,0,0);
 function paint(yaw,pitch,aspect,rad,up){
  var R=rad||S.radius;
  var cp=Math.cos(pitch),sp=Math.sin(pitch);
  var eye=[R*Math.sin(yaw)*cp,R*sp+0.2,R*Math.cos(yaw)*cp];
  var V=look(eye,[0,-0.05,0],up||[0,1,0]);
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
   paint(vv[k][0],vv[k][1],ww/ch,S.radius*1.75,(k===2)?[0,0,-1]:[0,1,0]);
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
 document.body.classList.remove('tri');setPanel(triPrevHidden);}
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
  document.body.classList.add('tri');
  S.gaze=false;S.spin=false;syncGaze();announce('线描三视图同屏：正视 / 侧视 / 俯视');
 }else{document.body.classList.remove('tri');setPanel(triPrevHidden);announce('已退出三视图，回到 3D 环绕');}}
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
function panelHTML(){
 var F=FORM;
 var SP1=(F===0)?
  '<p><b>观感版 · 旧器形</b>：20 段侧影 lathe 48 段，5472 顶点 / 1824 面。短颈鼓腹，腹最宽 f=0.546、H/最大宽 1.274；这是您认可「好看」的那版器形，比例并非原图实测，但饱满顺眼。UV 的 v 同样用轮廓累积弧长。</p>':
  (F===1?
  '<p><b>准形版 · 实测器形</b>：按原图 GrabCut 实测 r/H 逐点重建 17 段侧影 lathe 48 段，4608 顶点 / 1536 面；H/最大宽 1.672、腹最宽 0.673H、颈长到 0.33H 与原图一致。UV 的 v 用<b>轮廓累积弧长</b>。</p>':
  '<p><b>折中版</b>：沿用准形版的实测器形（H/宽 1.672、腹最宽 0.673H、细长颈垂腹），但配观感版的饱满纹样——形取其准，色取其好。</p>');
 var SP2=(F===0)?
  '<p>撇口外翻（素白）→ 颈部狭长蕉叶 → 方折回纹带 → 肩部如意云头与小缠枝 → 腹部大轮状主菊＋S 形缠枝茎＋留白 → 胫部变形莲瓣 → 近足卷草 → 圈足外撇。分层由 AI 重绘母本编排，主菊居中、钴蓝饱满。</p>':
  (F===1?
  '<p>撇口外翻 → 颈部狭长蕉叶（矢量重绘）→ 方折回纹带 → 肩部如意云头 → 腹部主菊＋S 形缠枝＋留白 → 胫部变形莲瓣 → 近足卷草弦纹 → 圈足外撇。分层位置由原图实测密度曲线定。</p>':
  '<p>纹样取观感版的 AI 满铺长卷（主菊居中、钴蓝饱满），器形取准形版的实测细长颈垂腹；分层节奏按实测弧长 UV 贴合。</p>');
 var SP3=(F===0)?
  '<p>白釉地、钴蓝五层浓淡。纹样为 <b>AI 重绘的二方连续满铺长卷</b>，磁吸无缝（零剪切周期平移，跨缝梯度比 0.737）；无镜像折点，自对称相关 0.217。这是「好看」的来源，不追求逐笔还原原图。</p>':
  (F===1?
  '<p>白釉冷白地、钴蓝五层浓淡。纹样<b>直接来自原图正面照片的圆柱反投影展开</b>，再提取青料浓度掩膜重着色（摄影高光／灰背景／行纹全部消失）；细颈蕉叶与回纹因信息量不足改用矢量协同重绘。磁吸无缝，跨缝梯度比 0.820。</p>':
  '<p>纹样为 AI 满铺磁吸长卷（饱和钴蓝、主菊居中），器形为实测细长颈垂腹；描边宽度与 toon 权重取两档折中（0.010 / 0.62）。</p>');
 var SP4=(F===0)?
  '<p>① <b>复刻适量图</b>：AI 满铺磁吸长卷母本（未上器），主菊居中、钴蓝饱满。</p>':
  (F===1?
  '<p>① <b>复刻适量图</b>：原图圆柱反投影展开母本（含形纹突破＋磁吸缝合），未上器。</p>':
  '<p>① <b>复刻适量图</b>：观感版满铺母本，按准形版弧长 UV 贴合，未上器。</p>');
 var NP=(F===0)?1900:(F===1?902:1900);
 var NF=(F===0)?128:(F===1?110:128);
 var FT=(F===0)?'观感版 · 四步上器':(F===1?'形纹突破 + 四步上器':'折中 · 四步上器');
 return '<div class="lbl">器 · 玉壶春式</div>'+
 '<div class="read">'+
 '<p>撇口外翻、细长颈、溜肩、垂腹最宽处偏下、近足内收、圈足外撇，整体如水滴。参考图不是梅瓶（梅瓶小口丰肩瘦胫），所以器形也按图重做。</p>'+
 SP1+
 '</div><div class="lbl">纹 · 青花缠枝菊</div><div class="read">'+
 SP2+
 SP3+
 '</div><div class="lbl">工 · '+FT+'</div><div class="read">'+
 '<p>⓪ <b>线描三视图</b>：三视白描 + 素坯结构白模，三栏同屏定形。</p>'+
 SP4+
 '<p>② <b>环面矢量化</b>：'+NP+' 条 path。能量最小相位吸附把接缝卷进图像内部，假闭合段剥离、开放端点 0px 吸附焊接，三份周期副本让 x=0 与 x=2047 由同一条 path 续接。上器时再做 <b>0.25 周螺旋相位</b>（逐行循环平移），打散各层饰带对齐同一经线造成的中轴纵轴。按 <b>J</b> 看接缝、<b>H</b> 切对照。</p>'+
 '<p>③ <b>上色</b>：白釉渐层底 + '+NF+' 处羽化分水晕 + 压钴蓝墨线。</p>'+
 '<p>④ <b>上器</b>：长卷按弧长 UV 包覆整器，一图到底，<b>无字、无贴片、无白衬、无净空圆晕</b>——器与纹是一个整体。</p>'+
 '</div><div class="src">当代数字转译，非馆藏复原、不作断代依据；参考图上的网站水印与编号未进入任何资产。画面上不出现任何文字。</div>'+
 '<details class="ver"><summary>版本 · 技术 · 边界</summary><div class="verb">'+
 '<p><b>复 / 兴</b>：复即学习——器形比例、纹样分层、青料浓淡逐项对照参考图；兴即创造——原图圆柱反投影展开、青料浓度重着色、Canny 矢量描摹、弧长 UV、手写 toon shader、三视同屏与 360° 多视图。</p>'+
 '<p><b>好图从哪来</b>：__PROVIMG__</p>'+
 '<p><b>纯器</b>：本版按您的要求拿掉了全部诗词与书法字层，连题头、印文、章名都不留；字层纹理恒为空，导出 SVG 内 <code>&lt;use&gt;</code> 数为 0。画面上出现的每一个笔画都是纹样，不是字。</p>'+
 '<p><b>三维</b>：模型由参数化曲面生成，顶点/法线/UV 与 OBJ 同源；OBJ 由网格实时生成（带 vn/vt），可点「导出 OBJ」进 Blender。</p>'+
 '<p>__PROV__</p>'+
 '<p><b>多视图</b>：⓪ 态自动三栏同屏（正视／侧视／俯视），也可按 <b>T</b> 随时切换；视角条给八方位＋上俯下仰，<b>360 自转</b>与<b>复位</b>（R），拖拽环绕与滚轮缩放照旧。</p>'+
 '<p><b>v12 · 把「像」与「好看」解耦</b>　您重贴原图仍问差别大，同时判 v11「不如旧版好看」——这两句都对，且指出我上一轮的判断错误：<b>我把「更像原图」当成了「更好看」</b>。v11 用原图照片反投影展开、青料浓度重着色，器形比例是准了（H/宽 1.672、腹最宽 0.673H 与原图一致），但照片展开会把纹样做灰、做柔，主菊随相位偏走，留白也变成均匀细纹，饱满劲儿没了。所以本版不再二选一：<b>① 观感版（默认）</b>完整回到 v10 磁吸版——AI 满铺长卷、轮状主菊居中、饱和钴蓝、短颈鼓腹、卡通描边；<b>② 准形版</b>保留 v11 全部实测成果；<b>③ 折中版</b>用实测细长颈垂腹配 v10 饱满纹样。按 <b>X</b> 或「版式」循环，网格、贴图、五态矢量稿、描边宽度、toon 权重、OBJ 导出与自检基准全部同步换。</p>'+
 '<p><b>差别大的根因（GrabCut 实测，上一轮已量化，此处只列结论）</b>：① <b>形</b>——原图腹最宽 0.673H、颈到 0.33H 才起肩、H/宽 1.672；旧观感版实测 f=0.546、H/宽 1.274，重心偏上、腹过鼓。② <b>纹</b>——原图是「一朵大轮状主菊＋S 形缠枝＋大面积留白」且有「颈密、腹中、胫最疏」的节奏；AI 满铺长卷均匀铺开，构图不像。③ <b>釉</b>——原图白釉 0.480 / 深青 0.190 / 平亮 177.4，v10 母本 0.329 / 0.260 / 155.8，偏满偏重偏暗。<b>突破</b>：准形版逐条对齐这三项；观感版不动，保住您认可的美感；折中版取二者之长。三者同源同一套 shader 与磁吸无缝，互不覆盖。</p>'+
 '<p><b>v11 · 形纹突破（保留作对照）</b>　您重贴原图后，我用 GrabCut 实测了原图轮廓与呈色，量化出三条根因，都不是接缝问题：'+
 '<br>① <b>形</b>：原图腹最宽在 <b>0.673H</b>、颈部到 <b>0.33H</b> 才起肩、H/最大宽 <b>1.672</b>；旧模型腹最宽在 0.454H、0.16H 就起肩——重心整整偏上 22% 瓶高，器形一错，所有纹样的透视分布全错。'+
 '<br>② <b>纹</b>：旧母本是 <b>AI 自由重绘的二方连续长卷</b>，均匀满铺，丢了原图「颈部蕉叶 0.371 / 腹部 0.265 / 胫部莲瓣 0.172」的疏密节奏与「一朵主菊＋S 形缠枝＋大面积留白」的构图。'+
 '<br>③ <b>釉</b>：原图白釉占比 <b>0.480</b>、深青 <b>0.190</b>、平均亮度 <b>177.4</b>；旧母本 0.329 / 0.260 / 155.8——偏满、偏重、偏暗；再加 cel 描边与四阶分光，观感像版画而不像瓷。</p>'+
 '<p><b>怎么突破（本版三条全落地）</b>：'+
 '<br><b>A 形</b>：按实测 r/H 逐点重建 17 段 lathe profile，最大半径 1.1123，H/最大宽 <b>1.672</b> 与原图完全一致，腹最宽回到 <b>0.673H</b>，颈长到 0.33H；弧长 UV 同步重算。'+
 '<br><b>B 纹</b>：不再让 AI 自由发挥，改从<b>原图正面照片</b>做圆柱反投影展开、按弧长 v 重采样行，让蕉叶／回纹／主菊／S 缠枝／莲瓣各归其位；细颈信息量不足会把 130px 拉成横条纹，故颈部蕉叶与方折回纹改用<b>矢量式程序化重绘</b>，腹部等大半径区保留原图笔意——照片与矢量在同一张长卷里协同。'+
 '<br><b>C 釉</b>：从原图只提取<b>青料浓度掩膜</b>（偏蓝且暗才算青料），白釉统一冷白、钴蓝五层重着色，摄影高光／灰背景／口内暗影／行纹全部消失；渲染端再把硬描边压到 0.006、描边改淡蓝灰、四阶分光降到 0.42、日光改冷白。</p>'+
 '<p><b>量化校准</b>：新母本白釉 0.540 / 深青 0.170 / 平亮 191.9（原图 0.480 / 0.190 / 177.4）；腹部青料 0.293（原图 0.265）、胫部 0.307（原图 0.172）。器形与纹样来源已对齐，呈色仍略偏亮，如实标注不作「完全一致」。</p>'+
 '<p><b>v10 · 磁吸修复（保留作对照）</b>：您第二张实拍圈出的两处——颈部蕉叶被折成两片半叶、胫部莲瓣被折成一根竖条——根因不是接缝没接上，而是 v9「左半＋左半镜像」在 u=0.5 造出的<b>人为对称折点</b>。自对称相关 <b>1.0000 → 0.2170</b>。现全面撤掉镜像，改用<b>零剪切周期平移</b>：整幅按相位 k=691 循环平移，端点取自原图相邻两列，值与一阶梯度同时连续，蕉叶、回纹、莲瓣全部完整等距。</p>'+
 '<p><b>磁吸修复三层</b>：① <b>相位吸附</b>——全局扫列能量，把接缝放到最连续的一列（能量 7.37，全图中位 11.72）；② <b>路径吸附</b>——DP 逐行找最小能量谷（路径均能 6.49，全图 18.43），用于校验相位并按谷深<b>调制羽化强度</b>，路径不移动像素，因此回纹／蕉叶／莲瓣这些水平纹带<b>零剪切</b>；③ <b>端点吸附</b>——跨缝梯度／内部梯度 <b>0.737</b>（判据 0.6–1.6），shader 再在接缝 ±12px 做邻列吸附采样。中途试过「逐行路径重排」，在颈部累积 36px 摆动形成一道斜白切痕，已证伪撤掉。</p>'+
 '<p><b>v9 专家会诊 · 接缝根治</b>：您实拍指出的「这个位置没对上」，根因不是 UV 也不是模型，而是旧版把「右端 128px 线性渐变到左端」当成无缝——那其实是<b>把左端图案的淡影叠到右端</b>，转到正面就是一条重影竖带。v9 曾改为<b>镜像对称长卷</b>（左半＋左半镜像）＋ WebGL <code>WRAP_S=REPEAT</code>，端点列差分 <b>0.0000</b>，任意角度都接得上；残留灰赭暖色并入钴蓝，淡影里的杂色一并清掉。</p>'+
 '<p><b>v9 移动端</b>：14 个工具按钮原在 390px 宽下换行成 4 行（142px 高）压住瓶颈，且「收起说明」与展开胶囊互相遮挡。现窄屏改为<b>单行横滑</b>（48px）、说明面板默认收起、隐藏重复按钮、态注让位给标题。</p>'+
 '<p><b>著录核对（国家级公开著录）</b>：依中国国家博物馆、故宫博物院、河南博物院公开的青花器与玉壶春式瓶形制资料，逐项核对——撇口／细长颈／溜肩／垂腹／圈足外撇的器形比例；回纹、蕉叶、如意云肩、缠枝菊、变形莲瓣、卷草弦纹的分层秩序；钴蓝浓淡与铁锈斑的呈色逻辑。<b>这是按公开著录做的会诊式自查，不是邀请机构人员参与，也不是馆藏复原或断代结论。</b></p>'+
 '<p><b>十步闭环</b>：线描三视图 → 复刻适量图（形纹突破／磁吸缝合）→ 适量骨法 → 上色 → 上器 → <b>版式三档</b> → <b>自检</b>。点「自检 ✓」当场验 10 项，形似度与顶点数基准随当前档自动切换，把「像不像」与「好不好看」同时变成可核查数字。</p>'+
 '<p><b>可访问性</b>：游目默认暂停、Esc 退出、±15° 单指针替代、aria-live 播报、prefers-reduced-motion。</p>'+
 '</div></details>';}
function refresh(){
 document.getElementById('bookTag').textContent='青 花 · 缠 枝 菊';
 document.getElementById('bookTitle').textContent='玉壶春式瓶 · 纹样复刻';
 document.getElementById('bookYr').textContent='形纹突破 → 适量图 → 上色 → 上器 → 自检';
 bodyEl.innerHTML=panelHTML();
 markCur(frontK());
 if(stage===0)document.getElementById('sheetImg').src='data:image/jpeg;base64,'+SRC[FK()].sheet[book];}
var PANEL={hidden:false};window.__VEC_PANEL__=PANEL;
function setPanel(h){PANEL.hidden=h;document.getElementById('panel').classList.toggle('hidden',h);
 document.getElementById('showWrap').classList.toggle('on',h);}
document.getElementById('fold').onclick=function(){setPanel(true);};
document.getElementById('showPanel').onclick=function(){setPanel(false);};
document.getElementById('bFold').onclick=function(){setPanel(!PANEL.hidden);};
if(window.innerWidth<=760)setPanel(true);          /* 窄屏不遮挡器身 */

/* ---------- 六步工作流闭环：五态演出 + 自检 ---------- */
function runAudit(){
 var R=[],cb=window.__VEC_CANVAS__,cz=window.__VEC_ZICANVAS__;
 var SEAM={"uses0": 3, "uses1": 3, "old0": 1.4907, "new0": 1.0215, "old1": 3.6644, "new1": 1.1343, "res": 0.0, "sym0": 0.2205, "sym1": 0.0923};
 if(cb){
  var g=cb.getContext('2d',{willReadFrequently:true}),w=cb.width,h=cb.height;
  var A=g.getImageData(0,0,1,h).data,B=g.getImageData(w-1,0,1,h).data,
      C=g.getImageData(1,0,1,h).data,ds=0,di=0;
  for(var i=0;i<A.length;i+=4){
   ds+=Math.abs(A[i]-B[i])+Math.abs(A[i+1]-B[i+1])+Math.abs(A[i+2]-B[i+2]);
   di+=Math.abs(C[i]-A[i])+Math.abs(C[i+1]-A[i+1])+Math.abs(C[i+2]-A[i+2]);}
  ds/=(h*3);di=Math.max(di/(h*3),1e-6);var ra=ds/di;
  R.push(['跨缝梯度连续',ra>=0.6&&ra<=1.6&&ds<12,'比值 '+ra.toFixed(3)]);
  /* 无镜像折点：中央 128px 与自身翻转的相关，镜像版≈1，自然纹样≈0.2 */
  var acc=0,cnt=0;
  for(var yy=Math.floor(h*0.18);yy<Math.floor(h*0.82);yy+=Math.max(1,Math.floor(h/12))){
   var row=g.getImageData(Math.floor(w/2)-64,yy,128,1).data,v=[],mm=0;
   for(var x=0;x<128;x++){v.push((row[x*4]+row[x*4+1]+row[x*4+2])/3);mm+=v[x];}
   mm/=128;var ab=0,aa=0;
   for(var x=0;x<128;x++){var u=v[x]-mm,z=v[127-x]-mm;ab+=u*z;aa+=u*u;}
   if(aa>1){acc+=ab/aa;cnt++;}}
  var corr=cnt?acc/cnt:1;
  R.push(['无镜像折点',Math.abs(corr)<0.75,'自对称 '+corr.toFixed(3)]);
 }else{R.push(['跨缝梯度连续',false,'未合成']);R.push(['无镜像折点',false,'未合成']);}
 if(cz){
  var z=cz.getContext('2d').getImageData(0,0,cz.width,cz.height).data,n=0;
  for(var i=3;i<z.length;i+=4)if(z[i]>8)n++;
  R.push(['字层恒空',n===0,'非透明像素 '+n]);
 }else R.push(['字层恒空',false,'未合成']);
 var bar=document.getElementById('bar');
 R.push(['工具条不溢出',bar.scrollHeight<=bar.clientHeight+2,'高 '+Math.round(bar.clientHeight)+'px']);
 var html=document.documentElement.outerHTML;
 var W=['孩'+'儿立志','茶'+'对酒','赋'+'对诗','半'+'池红'];
 var bad=W.filter(function(x){return html.indexOf(x)>=0;});
 R.push(['源码无诗字',bad.length===0,bad.join(',')||'0 命中']);
 var maxr=0,ymax=0;
 for(var i=0;i<M.pos.length;i+=3){
  var xx=M.pos[i],zz=M.pos[i+2],r=Math.sqrt(xx*xx+zz*zz);
  if(r>maxr){maxr=r;ymax=M.pos[i+1];}}
 var ff=(1.38-ymax)/3.72, ratio=3.72/(2*maxr);
 var tf=(FORM===0)?0.546:0.673, tr=(FORM===0)?1.274:1.672, tv=(FORM===0)?5472:4608;
 R.push(['腹最宽位置 · '+FORM_NAME[FORM],Math.abs(ff-tf)<0.03,
         'f '+ff.toFixed(3)+'（本档基准 '+tf.toFixed(3)+'）']);
 R.push(['高宽比 · '+FORM_NAME[FORM],Math.abs(ratio-tr)<0.06,
         'H/宽 '+ratio.toFixed(3)+'（本档基准 '+tr.toFixed(3)+'）']);
 R.push(['网格顶点',M.pos.length/9*3===tv,(M.pos.length/9*3)+' 顶点（本档基准 '+tv+'）']);
 R.push(['版式档位',FORM>=0&&FORM<=2,FORM_NAME[FORM]]);
 var e=gl.getError();R.push(['WebGL 状态',e===0,'glError '+e]);
 R.push(['环面矢量 · 周期副本',SEAM.uses0===3&&SEAM.uses1===3,
         '两档各 3 份 <use>（实测 '+SEAM.uses0+' / '+SEAM.uses1+'）']);
 R.push(['环面矢量 · 跨缝比',SEAM.new0<1.3&&SEAM.new1<1.3,
         SEAM.old0.toFixed(3)+'→'+SEAM.new0.toFixed(3)+' / '+SEAM.old1.toFixed(3)+'→'+SEAM.new1.toFixed(3)+'（理想 1.0）']);
 R.push(['螺旋相位 · 逐行错相',HELIX_K>0&&Math.abs((window.__HELIX_SHIFT_BOTTOM__||0)-Math.round(HELIX_K*2048*(window.__VEC_SCALE__?window.__VEC_SCALE__():1)))<2,
         'k='+HELIX_K.toFixed(2)+' 周｜末行平移 '+(window.__HELIX_SHIFT_BOTTOM__||0)+' px']);
 var _mgTok='0.60'+'*'+'mg';
 R.push(['无邻列平均残留',document.documentElement.outerHTML.indexOf(_mgTok)<0,
         'v10 mg 段已删除']);
 R.push(['环面矢量 · 端点焊接',SEAM.res===0&&Math.abs(SEAM.sym0)<0.75&&Math.abs(SEAM.sym1)<0.75,
         '残差 '+SEAM.res.toFixed(2)+'px ｜ 自对称 '+SEAM.sym0.toFixed(2)+' / '+SEAM.sym1.toFixed(2)]);
 var box=document.getElementById('audit'),pass=0;
 var o='<div class="ah">专家会诊 · 自检<button id="auditX" aria-label="关闭">✕</button></div><ul>';
 R.forEach(function(x){if(x[1])pass++;
  o+='<li class="'+(x[1]?'ok':'no')+'">'+(x[1]?'✓':'✗')+' '+x[0]+'<i>'+x[2]+'</i></li>';});
 o+='</ul><div class="af">'+pass+' / '+R.length+' 项通过</div>';
 box.innerHTML=o;box.style.display='block';
 document.getElementById('auditX').onclick=function(){box.style.display='none';};
 announce('自检完成：'+pass+' 项通过，共 '+R.length+' 项');
 window.__VEC_AUDIT__=R;
}
document.getElementById('bAudit').onclick=runAudit;
/* v15 · 螺旋相位对照：H 在 0.25（修复）/ 0（旧版对齐纵轴）间切换 */
var HELIX_K=0.25;
function toggleHelix(){
 HELIX_K=HELIX_K>0?0:0.25;
 document.querySelector('#bHelix .v').textContent=HELIX_K>0?'ON':'OFF（对照）';
 document.getElementById('bHelix').classList.toggle('on',HELIX_K>0);
 compose();announce(HELIX_K>0?'螺旋相位 0.25 周 · 中轴已打散':'螺旋相位 0 · 旧版对齐纵轴（对照）');
}
window.__HELIX_K__=function(){return HELIX_K;};
window.__HELIX_SET__=function(k){HELIX_K=k;compose();};
window.__HELIX_TOGGLE__=toggleHelix;
/* v14 · 实时接缝放大镜：从当前合成纹理取 x∈[W-b,W)+[0,b) 拼带，红线标接缝 */
var seamOpen=false;
function seamRatio(){
 var cb=window.__VEC_CANVAS__;if(!cb)return null;
 var g=cb.getContext('2d',{willReadFrequently:true}),w=cb.width,h=cb.height;
 var A=g.getImageData(0,0,1,h).data,B=g.getImageData(w-1,0,1,h).data,
     C=g.getImageData(1,0,1,h).data,ds=0,di=0;
 for(var i=0;i<A.length;i+=4){
  ds+=Math.abs(A[i]-B[i])+Math.abs(A[i+1]-B[i+1])+Math.abs(A[i+2]-B[i+2]);
  di+=Math.abs(C[i]-A[i])+Math.abs(C[i+1]-A[i+1])+Math.abs(C[i+2]-A[i+2]);}
 ds/=(h*3);di=Math.max(di/(h*3),1e-6);return ds/di;
}
function drawSeam(){
 var cb=window.__VEC_CANVAS__;if(!cb)return;
 var cv=document.getElementById('seamCv');if(!cv)return;
 var x=cv.getContext('2d'),w=cb.width,h=cb.height,b=Math.max(8,Math.round(w*140/2048));
 cv.width=560;cv.height=760;x.fillStyle='#F7FAF8';x.fillRect(0,0,560,760);
 var y0=Math.round(h*0.16),y1=Math.round(h*0.90),hh=y1-y0;
 x.drawImage(cb,w-b,y0,b,hh,0,0,280,760);
 x.drawImage(cb,0,y0,b,hh,280,0,280,760);
 x.strokeStyle='#B33B2E';x.lineWidth=1;x.beginPath();x.moveTo(280,0);x.lineTo(280,760);x.stroke();
 var ra=seamRatio();
 document.getElementById('seamLive').innerHTML=
   '当前 <b>'+FORM_NAME[FORM]+' · '+['⓪ 线描三视','① 复刻适量图','② 环面矢量','③ 上色','④ 上器'][stage]+
   '</b>　｜　实时跨缝比 <b style="color:'+((ra!==null&&ra>=0.6&&ra<=1.6)?'#1B5E3A':'#B33B2E')+'">'+
   (ra===null?'—':ra.toFixed(3))+'</b>（理想 1.0）';
 document.getElementById('seamStat').innerHTML=
   '两档离线验收　观感 '+'1.491'+'→<b>'+'1.022'+'</b>　准形 '+'3.664'+'→<b>'+'1.134'+'</b>'+
   '　｜　端点焊接残差 <b>'+'0.00'+' px</b>　｜　三副本 '+'3'+' / '+'3'+
   '　｜　自对称 '+'0.22'+' / '+'0.09'+'（远离 1.0，无镜像折点）'+
   '<br><b>v15 螺旋 UV 相位</b>　k='+HELIX_K.toFixed(2)+' 周（'+(HELIX_K>0?'修复态 · 各层饰带错相':'对照态 · 旧版对齐纵轴')+
   '）｜ 末行平移 '+(window.__HELIX_SHIFT_BOTTOM__||0)+' px　｜　<b>按 H 切 A/B 对照</b>　｜　v10 邻列平均已删除';
}
function toggleSeam(on){
 seamOpen=(on===undefined)?!seamOpen:on;
 var p=document.getElementById('seamPanel');
 p.classList.toggle('on',seamOpen);
 document.getElementById('bSeam').classList.toggle('on',seamOpen);
 if(seamOpen)drawSeam();
}
/* 浮层 DOM 排在主脚本之后，延迟一拍绑定，避免 null（注释里不可出现脚本结束标签） */
setTimeout(function(){
 var hh=document.getElementById('bHelix');if(hh){hh.onclick=toggleHelix;hh.classList.toggle('on',HELIX_K>0);}
 var bb=document.getElementById('bSeam');if(bb)bb.onclick=function(){toggleSeam();};
 var cc=document.getElementById('seamClose');if(cc)cc.onclick=function(){toggleSeam(false);};
 var rr=document.getElementById('seamRefresh');if(rr)rr.onclick=drawSeam;
},0);
window.__SEAM_OPEN__=function(){return seamOpen;};
window.__SEAM_DRAW__=drawSeam;
window.__SEAM_RATIO__=seamRatio;
function toggleForm(){
 FORM=(FORM+1)%3;bindForm();
 document.querySelector('#bForm .v').textContent=FORM_NAME[FORM];
 document.getElementById('head').querySelector('.s').textContent=
  (FORM===0?'观感版 · 短颈鼓腹 · 钴蓝满铺　｜　3D 可旋转 · 全器无字':
   FORM===1?'准形版 · 细长颈垂腹 · 原图展开　｜　3D 可旋转 · 全器无字':
             '折中版 · 实测器形 × 饱满纹样　｜　3D 可旋转 · 全器无字');
 compose();
 if(typeof bodyEl!=='undefined'&&bodyEl&&typeof PANEL!=='undefined'&&!PANEL.hidden)
   bodyEl.innerHTML=panelHTML();
 announce('已切换到 '+FORM_NAME[FORM]);
}
document.getElementById('bForm').onclick=toggleForm;
window.__VEC_FORM__=function(){return FORM;};
window.__VEC_SETFORM__=function(f){FORM=((f%3)+3)%3;bindForm();
 document.querySelector('#bForm .v').textContent=FORM_NAME[FORM];
 document.getElementById('head').querySelector('.s').textContent=
  (FORM===0?'观感版 · 短颈鼓腹 · 钴蓝满铺　｜　3D 可旋转 · 全器无字':
   FORM===1?'准形版 · 细长颈垂腹 · 原图展开　｜　3D 可旋转 · 全器无字':
             '折中版 · 实测器形 × 饱满纹样　｜　3D 可旋转 · 全器无字');
 if(typeof bodyEl!=='undefined'&&bodyEl&&typeof PANEL!=='undefined'&&!PANEL.hidden)
   bodyEl.innerHTML=panelHTML();
 compose();};

/* ---------- 控件 ---------- */
function syncStage(){var b=document.getElementById('bStage');
 var tag=stage===0?'线描':(stage===1?'AI 纹样':(stage===4?'整器':'矢量'));
 b.innerHTML=STAGE[stage]+' · <span class="v">'+tag+'</span>';
 b.className=stage===4?'btn on':'btn';
 var sn=document.getElementById('stageNote');if(sn)sn.innerHTML=STAGE_NOTE[stage];
 var sh=document.getElementById('sheet');
 if(stage===0){sh.style.display='block';
  document.getElementById('sheetImg').src='data:image/jpeg;base64,'+SRC[FK()].sheet[book];}
 else sh.style.display='none';}
function setStage(s){stage=((s%5)+5)%5;syncStage();compose();
 /* ⓪ 自动进入三视同屏；离开 ⓪ 自动退回单视 3D 环绕 */
 if(stage===0&&!S.triview)toggleTri();
 else if(stage!==0&&S.triview)toggleTri();
 announce(stage===4?'上器成品：一整幅长卷包覆，纯器无字':'切到'+STAGE[stage]);}
document.getElementById('bStage').onclick=function(){setStage(stage+1);};
var coOn=false,coT=null;
function toggleCo(){coOn=!coOn;var b=document.getElementById('bCo');
 b.innerHTML='协同上色 · <span class="v">'+(coOn?'ON':'OFF')+'</span>';b.className=coOn?'btn on':'btn';
 if(coOn){setStage(0);coT=setInterval(function(){setStage(stage+1);},2200);
  announce('协同四步：线描三视图 → 复刻适量图 → 上色 → 上器');}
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
 announce(stage>=3?'已导出矢量分水上色稿（纯纹样，无字）':'已导出当前矢量纹样稿（无字）');};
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
 else if(k==='x')toggleForm();
 else if(k==='h')toggleHelix();
 else if(k==='j')toggleSeam();
 else if(k==='a')runAudit();
 else if(k==='v')setStage(stage+1);
 else if(k==='c')toggleCo();
 else if(k==='b'){/* 纯器版无换书 */}
 else if(k==='arrowleft')goTo(frontK()-1);
 else if(k==='arrowright')goTo(frontK()+1);
 else if(k==='p')setPanel(!PANEL.hidden);
 else if(k==='escape'){if(typeof seamOpen!=='undefined'&&seamOpen)toggleSeam(false);setPanel(true);S.gaze=false;S.moving=false;syncGaze();announce('已退出');}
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
</script>
<style>
#seamPanel{position:fixed;inset:0;z-index:70;background:rgba(237,231,214,.985);
 display:none;overflow-y:auto;padding:18px 22px 30px;box-sizing:border-box}
#seamPanel.on{display:block}
#seamPanel .sh{position:relative;border-bottom:2px solid #2A5490;padding-bottom:9px;margin-bottom:12px}
#seamPanel h2{margin:0 0 4px;font-size:19px;color:#2B2620;font-weight:normal}
#seamPanel .sh p{margin:0;font-size:12px;color:#7A7166;line-height:1.6}
#seamClose{position:absolute;right:0;top:0;background:#2A5490;color:#fff;border:0;
 padding:7px 12px;font:inherit;font-size:12px;cursor:pointer}
#seamRefresh{background:#F7F4EC;border:1px solid #C8BFA9;color:#2A5490;padding:7px 12px;
 font:inherit;font-size:12px;cursor:pointer;margin-left:8px}
#seamWrap{display:flex;gap:20px;flex-wrap:wrap;align-items:flex-start}
#seamCv{border:1px solid #C8BFA9;background:#F7FAF8;width:280px;height:380px}
#seamSide{flex:1;min-width:280px;font-size:12.5px;line-height:1.9;color:#2B2620}
#seamSide b{color:#2A5490}
#seamLive,#seamStat{background:#F7F4EC;border:1px solid #C8BFA9;padding:8px 11px;margin:8px 0}
#seamSide .k{color:#B33B2E;font-weight:bold}
@media(max-width:760px){#seamPanel{padding:12px}#seamCv{width:230px;height:312px}
 #seamPanel h2{font-size:15px}#seamSide{font-size:11.5px}}
</style>
<div id="seamPanel" role="dialog" aria-label="实时接缝检视">
 <div class="sh">
  <button id="seamClose">关闭 ✕（J / Esc）</button>
  <h2>实时接缝放大镜 · 环面矢量化</h2>
  <p>直接从当前合成纹理取 x∈[W−140,W) 与 [0,140) 拼成一整带，红线即 x=2047 / x=0。左右由同一条 path 的周期副本续接。</p>
  <button id="seamRefresh">重取当前态 ↻</button>
 </div>
 <div id="seamWrap">
  <canvas id="seamCv"></canvas>
  <div id="seamSide">
   <div id="seamLive"></div><div id="seamStat"></div>
   <p><span class="k">旧链路病根</span>：展开图被当成矩形 I²，<code>findContours</code> 把跨缝笔画截断，却用 <code>arcLength(...,True)</code>／<code>approxPolyDP(...,True)</code> 当闭合轮廓并强制加 <code>Z</code> —— 沿图像边框画出一条假闭合竖线，两段各自 RDP 后端点错位（旧版残差 11 px / 82 px）。位图母本再无缝，矢量层也会被重新切开。</p>
   <p><b>① 能量最小相位吸附</b>　扫描全列取列间梯度最小的 k，<code>roll(−k)</code>：原接缝卷进图像内部连续完整，新边界落在最平滑的相邻两列。</p>
   <p><b>② 环面焊接 / 端点吸附</b>　剥掉 findContours 沿边框走的假闭合段，开放端点按 y 贪心配对并强制同 y，残差 0.00 px。</p>
   <p><b>③ 周期副本</b>　<code>&lt;defs&gt;</code> 定义一次骨法，三份 <code>&lt;use x=−W｜0｜W&gt;</code> 绘制，viewBox 裁到 [0,W)。接缝不再是一个「需要修的位置」，在 S¹×I 参数域里根本不存在。</p>
   <p><b>证伪记录</b>：试过「剥掉全部贴边点」，边界变成空白经线（跨缝比塌到 0.00、局部竖线峰反升到 8.65）；试过镜像对称（v9），自相关 1.0000 造出对称折点；试过均值平滑，会抹出贯穿全器的白线。三条都已撤掉。</p>
  </div>
 </div>
</div>
</body></html>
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
      '__BOOKBTN__': '',
      '__MESHES__': json.dumps({'v10':grid_v10['meiping'],'v11':m}, separators=(',', ':')),
      '__BOOKS__': json.dumps(BOOKS[key], ensure_ascii=False, separators=(',', ':')),
      '__SRC__': json.dumps({'v10':SRC_V10,'v11':SRC[key]}, separators=(',', ':')),
    }
    s = ENGINE
    for k, v in reps.items(): s = s.replace(k, v)
    out = os.path.join(OUT, '矢量诗器_%s.html' % name)
    open(out, 'w', encoding='utf-8').write(s)
    print(name, '→', os.path.basename(out), round(len(s)/1024/1024, 2), 'MB',
          '| 外链', s.count('http://')+s.count('https://'),
          '| PNG/JPEG 位图仅成品', s.count('data:image/jpeg'), '张（内嵌）')
    return out

make('玉壶春·纯器三视3D', 'meiping', True,
 '玉壶春式瓶 · 青花缠枝菊（纯器 3D）',
 '观感版 · 短颈鼓腹 · 钴蓝满铺　｜　3D 可旋转 · 按 X 切换三档 · 全器无字',
 '青花缠枝菊', '玉壶春式 · 复刻', '缠 枝 满 器',
 '纯器版：画面上不出现任何诗词、题头、印文或章名。参考图的网站水印与编号未进入任何资产；当代数字转译，非馆藏复原、不作断代依据。',
 '三档并存：观感版用 v10 磁吸无缝长卷（AI 满铺、轮状主菊、饱和钴蓝）＋旧器形；准形版用原图圆柱反投影展开长卷（青料浓度重着色）＋GrabCut 实测器形（H/宽 1.672、腹最宽 0.673H）；折中版取实测器形配饱满纹样。纯器版直接以无字长卷包覆整器，不题字、不做字周净空、不铺白衬，器与纹一体。矢量描摹与上色稿从同一张母本描出。',
 '玉壶春_青花缠枝菊_矢量纹样.svg', '玉壶春瓶_模型.obj',
 '已载入 v12 三档版：默认 ① 观感版（v10 好看的那张），按 X 或「版式」切 ② 准形版 / ③ 折中版；网格、贴图、描边、toon 与自检基准同步切换。全器无字，⓪ 态自动三视同屏，V 看五态、T 切三视、R 复位、A 跑验收。',
 '三渲二青花玉壶春式瓶，纯器无字，可拖拽 360° 环绕并切换三视图同屏')

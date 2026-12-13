# -*- coding: utf-8 -*-
"""矢量诗器 · 页面生成器
把资产生成器产出的【矢量 SVG + 三维网格 + OBJ + 内容】注入通用 WebGL 引擎，
生成两个单文件、零外链、双击即开的成品页。
硬约束：页面里没有任何位图贴图；纹饰与诗字均为 SVG 矢量，运行时按缩放/DPR 重绘。
"""
import json, os, base64, re

D = '/data/workspace/aether/矢量诗器'
OUT = '/data/workspace/aether'
grid = json.load(open(os.path.join(D,'矢量诗器_网格.json'),encoding='utf-8'))
content = json.load(open(os.path.join(D,'矢量诗器_内容.json'),encoding='utf-8'))

def read(p): return open(os.path.join(D,p),encoding='utf-8').read()
def b64(s): return base64.b64encode(s.encode('utf-8')).decode('ascii')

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
#bar{position:fixed;left:18px;top:104px;display:flex;flex-wrap:wrap;gap:6px;max-width:min(660px,72vw)}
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
 max-width:78vw;line-height:1.8;pointer-events:none}
#hint b{color:var(--ink);font-weight:normal}
#live{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
:focus-visible{outline:2px solid var(--red);outline-offset:2px}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
@media(max-width:760px){
 #head{max-width:60vw}#head .n{font-size:15px}#head .s{display:none}
 #badge{font-size:11px;min-width:104px;padding:8px}
 #bar{left:10px;top:96px;max-width:96vw;gap:5px}
 .btn{font-size:10.5px;padding:9px 9px;min-height:44px}
 #panel{right:8px;top:194px;width:min(292px,62vw);max-height:calc(100vh - 290px)}
 #showWrap{right:8px;top:194px}#hint{display:none}}
</style></head><body>
<canvas id="gl" role="img" tabindex="0" aria-label="__ARIA__"></canvas>
<div id="head"><div class="k">CEL-SHADED STUDY / 三渲二 · 矢 量 诗 器</div>
 <div class="n">__NAME__</div>
 <div class="s">__SUB__</div></div>
<div id="badge">__BADGE__<small>__BADGESUB__</small></div>
<div id="bar">
 <button class="btn" id="bGaze">游目演示 · <span class="v">OFF</span></button>
 <button class="btn" id="bPrev">上一幅 ◀</button><button class="btn" id="bNext">下一幅 ▶</button>
 <button class="btn" id="bStage">矢量 · <span class="v">成品</span></button>
 <button class="btn" id="bCo">协同 · <span class="v">OFF</span></button>
 <span class="sep"></span>
 <button class="btn" id="bZoomIn">放大 ＋</button><button class="btn" id="bZoomOut">缩小 −</button>
 <button class="btn" id="bFit">适配</button>
 <button class="btn" id="bL15">左转 15°</button><button class="btn" id="bR15">右转 15°</button>
 <button class="btn" id="bCenter">对准本幅</button>
 <span class="sep"></span>
 <button class="btn" id="bSvg">导出 SVG</button><button class="btn" id="bObj">导出 OBJ</button>
 <button class="btn" id="bFold">收起诗</button>
</div>
<div id="panel"><div class="top"><button id="fold">收起 −</button>
 <div class="tag" id="bookTag"></div><h1 id="bookTitle"></h1><div class="yr" id="bookYr"></div></div>
 <div id="body"></div></div>
<div id="showWrap"><button id="showPanel">诗 · 展开 ▸</button></div>
<div id="live" aria-live="polite" role="status"></div>
<div id="hint"><b>矢量源 · 三维模型</b>：拖拽环绕 · 滚轮/双击放大（放大自动提高矢量重绘倍率）　/　
 <b>1–__N__</b> 跳幅 · <b>G</b> 游目 · <b>V</b> 三态 · <b>C</b> 协同 · <b>P</b> 读书 · <b>Esc</b> 退出　/　
 <b>D</b> 昼夜 · <b>O</b> 描边 · <b>空格</b> 自转</div>
<div id="fallback" style="display:none;position:fixed;inset:0;align-items:center;justify-content:center;
 background:var(--paper);font-size:15px;z-index:9">需要 WebGL</div>
<script>
/* ================= 矢量诗器引擎 =================
   • 图与字都是 SVG 矢量源，页面内无任何位图贴图
   • 运行时按缩放倍率重新光栅化（放大不糊）
   • 三维模型由 Python 参数化生成，OBJ 同源导出
   • 手写 toon shader / 反向壳描边 / 零后处理
============================================== */
(function(){
'use strict';
var M=__MESH__, C=__CONTENT__, OBJ=__OBJ__;
var SVGB=__SVGB__, SVGZ=__SVGZ__;
var N=__N__, STAGE=['线稿','五级明度','成品'];
var IS_MP=__ISMP__;

/* ---------- SVG 解码与矢量重绘 ---------- */
function dec(x){return decodeURIComponent(escape(atob(x)));}
var svgBase=dec(SVGB), svgZi=dec(SVGZ);
function svgURL(s){return 'data:image/svg+xml;base64,'+btoa(unescape(encodeURIComponent(s)));}
function toStage(s,n){return s.replace(/class="s[123]"/g,'class="s'+n+'"');}
var imgB=new Image(),imgZ=new Image(),loaded=0;
function svgLoad(){
  imgB=new Image();imgZ=new Image();loaded=0;
  imgB.onload=function(){loaded++;if(loaded===2)buildTexture();};
  imgZ.onload=function(){loaded++;if(loaded===2)buildTexture();};
  imgB.onerror=function(){console.error('纹饰 SVG 加载失败');buildTexture();};
  imgZ.onerror=function(){console.error('字层 SVG 加载失败');buildTexture();};
  imgB.src=svgURL(toStage(svgBase,stage+1));
  imgZ.src=svgURL(svgZi);
  buildTexture();   /* 先建底纹，SVG 到位后自动覆盖重绘 */
}
var stage=2,texScale=1;
function svgExport(){
  return svgBase.replace('</svg>',svgZi.replace(/^[\s\S]*?<svg[^>]*>/,'').replace('</svg>','')+'</svg>');
}
function dl(name,text,type){
  var b=new Blob([text],{type:type}),u=URL.createObjectURL(b),a=document.createElement('a');
  a.href=u;a.download=name;a.click();setTimeout(function(){URL.revokeObjectURL(u);},1500);
}

/* ---------- WebGL ---------- */
var canvas=document.getElementById('gl');
var gl=canvas.getContext('webgl',{antialias:true,alpha:false});
if(!gl){document.getElementById('fallback').style.display='flex';return;}
var VS='attribute vec3 aP;attribute vec3 aN;attribute vec2 aUV;attribute float aPart;'+
 'uniform mat4 uMVP;uniform mat4 uM;uniform mediump float uOutline;'+
 'varying vec3 vN;varying vec2 vUV;varying vec3 vW;varying float vPart;'+
 'void main(){vec3 p=aP;if(uOutline>0.5)p+=normalize(aN)*0.018;'+
 'vec4 w=uM*vec4(p,1.0);vW=w.xyz;'+
 'vN=mat3(uM[0].xyz,uM[1].xyz,uM[2].xyz)*aN;vUV=aUV;vPart=aPart;'+
 'gl_Position=uMVP*vec4(p,1.0);}';
var FS='precision mediump float;'+
 'varying vec3 vN;varying vec2 vUV;varying vec3 vW;varying float vPart;'+
 'uniform sampler2D uTex;uniform float uDay;uniform float uOutline;uniform int uUseTex;'+
 'uniform float uTexMix;uniform float uCur;'+
 'vec3 partColor(float p){'+
 ' if(p<0.5)return vec3(0.86,0.90,0.84);'+
 ' if(p<1.5)return vec3(0.72,0.79,0.72);'+
 ' if(p<2.5)return vec3(0.62,0.70,0.64);'+
 ' if(p<3.5)return vec3(0.20,0.28,0.26);'+
 ' if(p<4.5)return vec3(0.68,0.76,0.70);'+
 ' if(p<5.5)return vec3(0.64,0.72,0.66);'+
 ' if(p<6.5)return vec3(0.58,0.67,0.61);'+
 ' if(p<7.5)return vec3(0.52,0.62,0.58);'+
 ' return vec3(0.78,0.82,0.74);}'+
 'void main(){'+
 ' if(uOutline>0.5){gl_FragColor=vec4(0.10,0.16,0.20,1.0);return;}'+
 ' vec3 n=normalize(vN);float d=max(dot(n,normalize(vec3(0.45,0.85,0.55))),0.0);'+
 ' float band=d<0.22?0.0:(d<0.50?1.0:(d<0.78?2.0:3.0));'+
 ' float s=0.84+band*0.055;'+
 ' vec3 base=partColor(vPart);'+
 ' if(uUseTex==1){vec3 t=texture2D(uTex,vUV).rgb;base=mix(base,t,uTexMix);}'+
 ' vec3 day=mix(vec3(0.62,0.70,0.86),vec3(1.0,0.98,0.92),uDay);'+
 ' vec3 c=base*s*day*mix(0.90,1.0,uCur);'+
 ' gl_FragColor=vec4(c,1.0);}';
function sh(t,src){var o=gl.createShader(t);gl.shaderSource(o,src);gl.compileShader(o);
 if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(o));return o;}
var P=gl.createProgram();gl.attachShader(P,sh(gl.VERTEX_SHADER,VS));gl.attachShader(P,sh(gl.FRAGMENT_SHADER,FS));
gl.linkProgram(P);
if(!gl.getProgramParameter(P,gl.LINK_STATUS))console.error('LINK: '+gl.getProgramInfoLog(P));
gl.useProgram(P);
var A={p:gl.getAttribLocation(P,'aP'),n:gl.getAttribLocation(P,'aN'),
       uv:gl.getAttribLocation(P,'aUV'),part:gl.getAttribLocation(P,'aPart')};
var U={};['uMVP','uM','uOutline','uTex','uDay','uUseTex','uTexMix','uCur'].forEach(function(k){U[k]=gl.getUniformLocation(P,k);});

function buf(a){var b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(a),gl.STATIC_DRAW);return b;}
var BP=buf(M.pos),BN=buf(M.nrm),BU=buf(M.uv),BQ=buf(M.part);
var VN=M.pos.length/3;
var TEX=gl.createTexture();
gl.bindTexture(gl.TEXTURE_2D,TEX);
gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([247,250,248,255]));
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
function buildTexture(){
  var S=texScale,c=document.createElement('canvas');
  c.width=Math.round(2048*S);c.height=Math.round(1024*S);
  var g=c.getContext('2d');
  g.fillStyle='#F7FAF8';g.fillRect(0,0,c.width,c.height);
  try{g.drawImage(imgB,0,0,c.width,c.height);}catch(e){}
  try{g.drawImage(imgZ,0,0,c.width,c.height);}catch(e){}
  gl.bindTexture(gl.TEXTURE_2D,TEX);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,c);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  window.__VEC_SCALE__=function(){return S;};
}

/* ---------- 矩阵 / 相机 ---------- */
function mul(a,b){var o=new Float32Array(16);
 for(var c=0;c<4;c++)for(var r=0;r<4;r++){var s=0;
  for(var k=0;k<4;k++)s+=a[k*4+r]*b[c*4+k];o[c*4+r]=s;}return o;}
function persp(f,asp,n,fa){var t=1/Math.tan(f/2),nf=1/(n-fa);
 return new Float32Array([t/asp,0,0,0,0,t,0,0,0,0,(fa+n)*nf,-1,0,0,2*fa*na:0]);}
function perspective(f,asp,n,fa){var t=1/Math.tan(f/2),nf=1/(n-fa);
 return new Float32Array([t/asp,0,0,0, 0,t,0,0, 0,0,(fa+n)*nf,-1, 0,0,2*fa*nnf(),0]);}
function nnf(){return 0;}
function persp2(f,asp,n,fa){var t=1/Math.tan(f/2),nf=1/(n-fa);
 return new Float32Array([t/asp,0,0,0, 0,t,0,0, 0,0,(fa+n)*nf,-1, 0,0,2*fa*nnf2(n,fa),0]);}
function nnf2(n,fa){return n*fa/(n-fa)*2;}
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
 gaze:false,moving:false,target:0,hold:2.0,cur:0,dragging:false,lx:0,ly:0};
var RED=(window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches)||false;
if(RED){S.spin=false;S.gaze=false;}
var TH=[];for(var t=0;t<N;t++)TH.push(Math.PI/4+t*2*Math.PI/N);
function wrap(a){while(a>Math.PI)a-=2*Math.PI;while(a<-Math.PI)a+=2*Math.PI;return a;}
function frontK(){var f=wrap(-S.yaw),b=0,bd=9;
 for(var k=0;k<N;k++){var d=Math.abs(wrap(f-TH[k]));if(d<bd){bd=d;b=k;}}return b;}
function nearest(k){var f=wrap(-S.yaw),d=wrap(TH[k]-f);return S.yaw-d;}
var badge=document.getElementById('badge');
function announce(t){var l=document.getElementById('live');if(l)l.textContent=t;}
function markCur(k){S.cur=k;badge.innerHTML=C.marks[k]+' · '+C.names[k]+'<small>__BADGESUB__</small>';
 var lns=document.querySelectorAll('#body .ln');for(var i=0;i<lns.length;i++)lns[i].className=(i===k?'ln cur':'ln');
 announce(C.marks[k]+' · '+C.names[k]);}
function goTo(k){k=((k%N)+N)%N;S.gaze=false;syncGaze();S.moving=true;S.target=nearest(k);markCur(k);}
function syncGaze(){var b=document.getElementById('bGaze');
 b.innerHTML='游目演示 · <span class="v">'+(S.gaze?'ON':'OFF')+'</span>';
 b.className=S.gaze?'btn on':'btn';b.setAttribute('aria-pressed',S.gaze?'true':'false');}
function zoom(f){S.radius=Math.max(2.2,Math.min(16,S.radius*f));
 var want=S.radius<4.2?2:(S.radius<6?1.5:1);
 if(want!==texScale){texScale=want;buildTexture();announce('矢量重绘倍率 '+want+'×');}}
function fit(){S.yaw=__YAW0__;S.pitch=0.06;S.radius=DEF_R;S.gaze=false;S.moving=false;
 syncGaze();markCur(0);if(texScale!==1){texScale=1;buildTexture();}}
function nudge(a){S.gaze=false;S.moving=false;syncGaze();S.yaw+=a;markCur(frontK());}

/* ---------- 绘制 ---------- */
function draw(){
 var w=canvas.clientWidth||innerWidth,h=canvas.clientHeight||innerHeight;
 var dpr=Math.min(devicePixelRatio||1,2);
 if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){
  canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);}
 gl.viewport(0,0,canvas.width,canvas.height);
 gl.clearColor(0.969,0.957,0.925,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 gl.enable(gl.DEPTH_TEST);
 var cp=Math.cos(S.pitch),sp=Math.sin(S.pitch);
 var eye=[S.radius*Math.sin(S.yaw)*cp,S.radius*sp+0.2,S.radius*Math.cos(S.yaw)*cp];
 var V=look(eye,[0,0.05,0],[0,1,0]);
 var t=1/Math.tan(0.62/2),nf=1/(0.1-100);
 var Pr=new Float32Array([t/(canvas.width/canvas.height),0,0,0,0,t,0,0,0,0,(100+0.1)*nf,-1,0,0,2*100*0.1*nf,0]);
 var MVP=mul(Pr,V);
 var M4=new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);
 gl.useProgram(P);gl.uniformMatrix4fv(U.uMVP,false,MVP);gl.uniformMatrix4fv(U.uM,false,M4);
 gl.uniform1f(U.uDay,S.day);gl.uniform1f(U.uTexMix,IS_MP?1.0:0.62);gl.uniform1f(U.uCur,1.0);
 gl.uniform1i(U.uUseTex,1);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,TEX);gl.uniform1i(U.uTex,0);
 function bind(){gl.bindBuffer(gl.ARRAY_BUFFER,BP);gl.enableVertexAttribArray(A.p);gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,0,0);
  gl.bindBuffer(gl.ARRAY_BUFFER,BN);gl.enableVertexAttribArray(A.n);gl.vertexAttribPointer(A.n,3,gl.FLOAT,false,0,0);
  gl.bindBuffer(gl.ARRAY_BUFFER,BU);gl.enableVertexAttribArray(A.uv);gl.vertexAttribPointer(A.uv,2,gl.FLOAT,false,0,0);
  gl.bindBuffer(gl.ARRAY_BUFFER,BQ);gl.enableVertexAttribArray(A.part);gl.vertexAttribPointer(A.part,1,gl.FLOAT,false,0,0);}
 bind();
 if(S.outline){gl.uniform1f(U.uOutline,1.0);
  gl.enable(gl.CULL_FACE);gl.cullFace(gl.FRONT);gl.drawArrays(gl.TRIANGLES,0,VN);}
 gl.disable(gl.CULL_FACE);
 gl.uniform1f(U.uOutline,0.0);
 gl.drawArrays(gl.TRIANGLES,0,VN);
 gl.disable(gl.CULL_FACE);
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

/* ---------- 面板 ---------- */
var bodyEl=document.getElementById('body');
function panelHTML(){var s='<div class="lbl">__LBL__ · 点一幅即转到</div>';
 for(var k=0;k<N;k++)s+='<div class="ln" data-k="'+k+'"><i>'+C.marks[k]+' · '+C.names[k]+'</i>'+C.lines[k].join('')+'</div>';
 s+='<div class="lbl">全 文 · 干 净 阅 读 副 本</div><div class="read">';
 for(var k=0;k<N;k++)s+='<p><b>'+C.marks[k]+' · '+C.names[k]+'</b>　'+C.lines[k].join('')+'</p>';
 s+='</div><div class="src">'+C.note+'</div>';
 s+='<details class="ver"><summary>版本 · 来源 · 矢量与建模说明</summary><div class="verb">'+
  '<p><b>矢量化</b>：器身纹饰与诗字均为 <b>SVG 路径</b>，页面内 <b>零位图贴图</b>。汉字由字体轮廓提取为 path，不依赖运行时字体；放大时按 <code>__SCALE__</code> 倍率重新光栅化，笔画不糊。</p>'+
  '<p><b>三维建模</b>：模型由参数化曲面生成（梅瓶 lathe 48 段 / 鸮尊椭球·锥·曲面片拼体），顶点、法线、UV 与 OBJ 同源。可点「导出 OBJ」进 Blender。</p>'+
  '<p><b>层次</b>：纹饰层与字层分离，字区在纹饰生成时留净空——枝绕字而不穿字，不铺白底、不回矩形贴片。</p>'+
  '<p>__PROV__</p>'+
  '<p><b>三态</b>：线稿 / 五级明度 / 成品，同一套矢量 path 只换填色规则；称「明度」不称「分水工艺」。</p>'+
  '<p><b>可访问性</b>：游目默认暂停、Esc 退出、±15° 单指针替代、aria-live 播报、prefers-reduced-motion。</p>'+
  '</div></details>';
 return s;}
function refresh(){document.getElementById('bookTag').textContent=C.tag;
 document.getElementById('bookTitle').textContent=C.title;
 document.getElementById('bookYr').textContent=C.yr;
 bodyEl.innerHTML=panelHTML();
 var lns=bodyEl.querySelectorAll('.ln');
 for(var i=0;i<lns.length;i++)lns[i].addEventListener('click',function(){goTo(+this.getAttribute('data-k'));});
 markCur(frontK());}
var PANEL={hidden:false};window.__VEC_PANEL__=PANEL;
function setPanel(h){PANEL.hidden=h;document.getElementById('panel').classList.toggle('hidden',h);
 document.getElementById('showWrap').classList.toggle('on',h);}
document.getElementById('fold').onclick=function(){setPanel(true);};
document.getElementById('showPanel').onclick=function(){setPanel(false);};
document.getElementById('bFold').onclick=function(){setPanel(!PANEL.hidden);};

/* ---------- 控件 ---------- */
document.getElementById('bGaze').onclick=function(){S.gaze=!S.gaze;if(S.gaze){S.moving=false;S.hold=0.8;}syncGaze();announce(S.gaze?'游目演示开始':'游目已暂停');};
document.getElementById('bPrev').onclick=function(){goTo(frontK()-1);};
document.getElementById('bNext').onclick=function(){goTo(frontK()+1);};
document.getElementById('bStage').onclick=function(){setStage(stage+1);};
function syncStage(){document.getElementById('bStage').innerHTML='矢量 · <span class="v">'+STAGE[stage]+'</span>';}
function setStage(s){stage=((s%3)+3)%3;syncStage();svgLoad();announce('矢量切到'+STAGE[stage]);}
var coOn=false,coT=null;
function toggleCo(){coOn=!coOn;var b=document.getElementById('bCo');
 b.innerHTML='协同 · <span class="v">'+(coOn?'ON':'OFF')+'</span>';b.className=coOn?'btn on':'btn';
 if(coOn){setStage(0);coT=setInterval(function(){setStage(stage+1);},2600);}
 else{clearInterval(coT);coT=null;}}
document.getElementById('bCo').onclick=toggleCo;
document.getElementById('bZoomIn').onclick=function(){zoom(0.80);};
document.getElementById('bZoomOut').onclick=function(){zoom(1.25);};
document.getElementById('bFit').onclick=fit;
document.getElementById('bL15').onclick=function(){nudge(-15*Math.PI/180);};
document.getElementById('bR15').onclick=function(){nudge(15*Math.PI/180);};
document.getElementById('bCenter').onclick=function(){goTo(frontK());};
document.getElementById('bSvg').onclick=function(){dl('__SVGNAME__',svgExport(),'image/svg+xml');announce('已导出合成 SVG');};
document.getElementById('bObj').onclick=function(){dl('__OBJNAME__',dec(OBJ),'text/plain');announce('已导出三维模型 OBJ');};
canvas.addEventListener('pointerdown',function(e){if(S.gaze){S.gaze=false;syncGaze();announce('已接管视角');}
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
 else if(k==='arrowleft')goTo(frontK()-1);
 else if(k==='arrowright')goTo(frontK()+1);
 else if(k==='p')setPanel(!PANEL.hidden);
 else if(k==='escape'){setPanel(true);S.gaze=false;S.moving=false;syncGaze();announce('已退出');}
 else if(k==='+'||k==='=')zoom(0.80);
 else if(k==='-'||k==='_')zoom(1.25);
 else if(k==='f')fit();
 else if(k==='d')S.dayT=S.dayT>0.5?0:1;
 else if(k==='o')S.outline=!S.outline;
 else if(e.code==='Space'||k===' '){e.preventDefault();S.spin=!S.spin;S.gaze=false;syncGaze();}});

/* ---------- 启动 ---------- */
refresh();syncStage();syncGaze();svgLoad();
announce('__WELCOME__');
window.__VEC_READY__=true;
window.__VEC_STATE__=S;
window.__VEC_FRONT__=frontK;
window.__VEC_SETSTAGE__=setStage;
window.__VEC_REDUCED__=function(){return RED;};
window.__VEC_SVGCOUNT__=function(){return [svgBase.match(/<path/g).length,svgZi.match(/<use/g).length];};
requestAnimationFrame(frame);
})();
</script></body></html>
'''

# 修掉引擎里几个笔误（persp 系列函数未使用，直接删除）
ENGINE = re.sub(r'function persp\(f,asp,n,fa\)\{[\s\S]*?function nnf2\(n,fa\)\{return n\*fa/\(n-fa\)\*2;\}\n','',ENGINE,count=1)


def make(name, key, content_key, is_mp, title, sub, badge, badgesub, label, prov, svgname, objname, welcome, aria):
    m = grid[key]
    svg_b = b64(read('梅瓶_矢量长卷.svg' if is_mp else '鸮尊_矢量纹饰.svg'))
    svg_z = b64(read('梅瓶_矢量诗字.svg' if is_mp else '鸮尊_矢量诗字.svg'))
    obj = b64(read('梅瓶_模型.obj' if is_mp else '妇好鸮尊_模型.obj'))
    s = ENGINE
    reps = {
      '__TITLE__':title,'__NAME__':name,'__SUB__':sub,'__BADGE__':badge,'__BADGESUB__':badgesub,
      '__ARIA__':aria,'__LBL__':label,'__PROV__':prov,'__SVGNAME__':svgname,'__OBJNAME__':objname,
      '__WELCOME__':welcome,'__N__':str(len(content[content_key]['marks'])),
      '__ISMP__':'true' if is_mp else 'false',
      '__YAW0__':'-Math.PI/4' if is_mp else '1.0101',
      '__MESH__':json.dumps(m,separators=(',',':')),
      '__CONTENT__':json.dumps(content[content_key],ensure_ascii=False,separators=(',',':')),
      '__SVGB__':json.dumps(svg_b),'__SVGZ__':json.dumps(svg_z),'__OBJ__':json.dumps(obj),
      '__SCALE__':'2×'
    }
    for k,v in reps.items(): s=s.replace(k,v)
    out=os.path.join(OUT,'矢量诗器_%s.html'%name)
    open(out,'w',encoding='utf-8').write(s)
    print(name,'→',os.path.basename(out),round(len(s)/1024/1024,2),'MB',
          '| 外链',s.count('http://')+s.count('https://'),
          '| 位图 base64',s.count('data:image/png')+s.count('data:image/jpeg'))
    return out

make('梅瓶·矢量诗画一体','meiping','maoshi',True,
 '梅瓶 · 矢量诗画一体',
 '图与字皆 SVG 矢量 · 三维 lathe 建模 · 放大按倍率重绘不糊',
 '游目 · 其一','出乡关',
 '绕 瓶 四 幅',
 '毛诗卷一第一章 <code>provisional</code>：依通行本录入，待站内定本校勘（全书目录只给「章／注音／书幅」入口名）。',
 '梅瓶_矢量诗画长卷.svg','梅瓶_模型.obj',
 '已载入矢量诗器：梅瓶。纹饰与诗字均为 SVG，三维模型 48 段 lathe。游目默认暂停。',
 '三渲二青花梅瓶，可拖拽环绕观看；诗句与来源见右侧阅读面板'),

make('妇好鸮尊·商颂长发','xiaozun','changfa',False,
 '妇好鸮尊 · 商颂长发',
 '商代鸟形尊参数化建模 · 云雷三层花 · 七章《长发》矢量全诗',
 '六章 · 秉钺','有虔秉钺',
 '七 章 · 长 发',
 '《商颂·长发》七章：一章八句、四章章七句、一章九句、一章六句。底本维基文库《诗经/长发》，校以南京博物院《十三经·诗经》、武汉教育云、澎湃诵读本。形制与纹饰据中国国家博物馆、河南博物院、央博著录。',
 '妇好鸮尊_矢量纹饰与长发全诗.svg','妇好鸮尊_模型.obj',
 '已载入矢量诗器：妇好鸮尊。《商颂·长发》七章全诗在右侧面板，第六章「有虔秉钺」为默认。',
 '三渲二妇好鸮尊，可拖拽环绕观看；《诗经·商颂·长发》全诗见右侧阅读面板')

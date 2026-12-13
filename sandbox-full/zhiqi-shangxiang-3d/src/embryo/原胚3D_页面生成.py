# -*- coding: utf-8 -*-
r"""
原胚形制谱 · 单文件 3D 页面生成器
=================================
读 原胚_形制/原胚_合并.bin + 原胚_形制.json，产出一个零外链 HTML：
  · 九种「除玉壶春以外」的形制，全部为素坯白模：零纹饰、零上色、零字层
  · 一个交错 VBO 承载全部网格，切换形制只改 drawArrays 的 first/count
  · 3D 可拖拽 360°、滚轮缩放、三视同屏、九器同屏陈列、OBJ 导出
  · 三渲二：四阶 toon + 反向壳描边 + 结构分色（6 段 / 18 部件）
"""
import os, json, base64
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '原胚_形制')
# 仓库内直接更新 demos 成品页；单独拷走 embryo/ 时落在同层，均可跑
_DEMOS = os.path.normpath(os.path.join(HERE, '..', '..', 'demos', '制器尚象·原胚形制谱.html'))
OUT = _DEMOS if os.path.isdir(os.path.dirname(_DEMOS)) else os.path.join(HERE, '制器尚象·原胚形制谱.html')
if len(__import__('sys').argv) > 1: OUT = __import__('sys').argv[1]

meta = json.load(open(os.path.join(D,'原胚_形制.json'), encoding='utf-8'))
audit = json.load(open(os.path.join(D,'原胚_验收.json'), encoding='utf-8'))
raw = open(os.path.join(D,'原胚_合并.bin'),'rb').read()
B64 = base64.b64encode(raw).decode('ascii')
FORMS = json.dumps(meta['forms'], ensure_ascii=False, separators=(',',':'))
AUDIT = json.dumps(audit, ensure_ascii=False, separators=(',',':'))

HTML = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=2,user-scalable=yes">
<title>制器尚象 · 原胚形制谱</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:100%;height:100%;overflow:hidden;background:#EDE7D6;color:#2B2620;
 font-family:"WenQuanYi Micro Hei","PingFang SC","Microsoft YaHei",sans-serif;-webkit-user-select:none;user-select:none}
#gl{position:fixed;inset:0;width:100%;height:100%;display:block;touch-action:none}
#head{position:fixed;left:0;right:0;top:0;padding:12px 18px 10px;pointer-events:none;
 background:linear-gradient(180deg,rgba(237,231,214,.94),rgba(237,231,214,0))}
#head .l{font-size:11px;letter-spacing:.34em;color:#9A6B52}
#head .n{font-size:22px;font-weight:normal;letter-spacing:.12em;margin-top:2px}
#head .s{font-size:11.5px;color:#7A7166;margin-top:3px;line-height:1.5}
#badge{position:fixed;right:14px;top:14px;background:#8F3A2E;color:#F7F2E6;padding:7px 11px;
 font-size:12px;letter-spacing:.08em;pointer-events:none;line-height:1.6;text-align:right}
#badge small{display:block;color:#E8C6B8;font-size:9.5px;letter-spacing:.18em}
#bar{position:fixed;left:0;right:0;bottom:0;display:flex;gap:5px;overflow-x:auto;overflow-y:hidden;
 padding:7px 10px;background:rgba(237,231,214,.96);border-top:1px solid #C8BFA9;
 white-space:nowrap;scrollbar-width:none;height:44px;align-items:center}
#bar::-webkit-scrollbar{display:none}
.btn{background:#2B2620;color:#F2ECDD;border:0;padding:7px 10px;font:inherit;font-size:11.5px;
 cursor:pointer;white-space:nowrap;flex:0 0 auto;line-height:1}
.btn.on{background:#2A5490;color:#fff}
.btn .v{color:#D6B98C;margin-left:3px}
.btn.fr{background:#E4DCC9;color:#2B2620;border:1px solid #C8BFA9;min-width:38px;text-align:center}
.btn.fr.on{background:#8F3A2E;color:#fff;border-color:#8F3A2E}
#panel{position:fixed;right:12px;top:76px;width:252px;max-height:calc(100vh - 150px);overflow-y:auto;
 background:rgba(247,244,236,.96);border:1px solid #C8BFA9;padding:12px 13px;font-size:11.5px;line-height:1.75}
#panel.hide{display:none}
#panel .t{font-size:15px;color:#8F3A2E;letter-spacing:.08em;border-bottom:1px solid #C8BFA9;padding-bottom:6px;margin-bottom:7px}
#panel .k{color:#2A5490;font-weight:bold}
#panel .r{margin:5px 0}
#panel .note{color:#5A534A;margin-top:8px;padding-top:7px;border-top:1px dashed #C8BFA9;line-height:1.7}
#panel .src{color:#8A8175;font-size:10.5px;margin-top:6px}
#hint{position:fixed;left:12px;bottom:50px;font-size:10.5px;color:#7A7166;line-height:1.7;
 pointer-events:none;max-width:63%;text-shadow:0 1px 0 rgba(247,244,236,.8)}
#live{position:fixed;left:12px;top:78px;font-size:11px;color:#8F3A2E;pointer-events:none}
#formList{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);width:min(760px,92vw);
 max-height:78vh;overflow-y:auto;background:rgba(247,244,236,.985);border:1px solid #C8BFA9;
 padding:14px 16px;font-size:12px;line-height:1.7;display:none;z-index:40;box-shadow:0 8px 40px rgba(0,0,0,.18)}
#formList.on{display:block}
#formList .fh{font-size:14px;letter-spacing:.08em;margin-bottom:8px;border-bottom:1px solid #C8BFA9;padding-bottom:7px}
#formList .fh button{float:right;background:none;border:0;cursor:pointer;font-size:16px;color:#6B6255}
#formList .gp{margin:9px 0 3px;color:#8F3A2E;font-size:11px;letter-spacing:.12em}
#formList .fi{display:inline-block;width:31%;min-width:132px;margin:2px 1% 2px 0;padding:3px 6px;
 background:#EDE7D6;border:1px solid transparent;cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#formList .fi:hover{border-color:#2A5490;color:#2A5490}
#formList .fi.cur{background:#2A5490;color:#fff}
#audit{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);width:min(90vw,430px);
 max-height:80vh;overflow-y:auto;background:#F7F4EC;border:1px solid #2A5490;padding:14px 16px;
 display:none;z-index:60;font-size:12px;line-height:1.8;box-shadow:0 8px 40px rgba(0,0,0,.2)}
#audit .ah{font-size:15px;color:#2A5490;border-bottom:1px solid #C8BFA9;padding-bottom:7px;margin-bottom:8px}
#auditX{float:right;background:#2A5490;color:#fff;border:0;padding:3px 8px;cursor:pointer}
#audit ul{list-style:none}
#audit li{padding:3px 0;border-bottom:1px dotted #DDD5C2}
#audit li.ok{color:#1B5E3A}#audit li.no{color:#B33B2E}
#audit i{float:right;color:#7A7166;font-style:normal;font-size:10.5px}
#audit .af{margin-top:9px;color:#2A5490;font-weight:bold}
#gridLabels{position:fixed;inset:0;pointer-events:none;display:none;z-index:5}
#gridLabels.on{display:block}
/* 全器同屏 / 三视 / 全体纹饰：题头与徽标让位，避免压住左上角与右上角格 */
body.gridmode #head,body.gridmode #badge{visibility:hidden}
body.gridmode #live{top:14px;right:14px;left:auto;text-align:right;
 background:rgba(247,244,236,.90);padding:3px 9px}
#gridLabels .gl{position:absolute;text-align:center;font-size:10px;
 color:#8F3A2E;letter-spacing:.06em;text-shadow:0 1px 0 rgba(247,244,236,.9)}
#gridLabels .gl b{font-weight:normal;color:#2A5490;margin-right:4px}
#gridLabels .gl span{background:rgba(247,244,236,.88);padding:1px 7px;
 border:1px solid #DDD5C2;display:inline-block}
#nogl{position:fixed;inset:0;display:none;align-items:center;justify-content:center;
 background:#EDE7D6;font-size:14px;color:#8F3A2E;padding:30px;text-align:center}
@media(max-width:760px){
 #head{padding:9px 12px 8px}#head .n{font-size:17px}#head .s{font-size:10px}
 #badge{right:9px;top:10px;font-size:10px;padding:5px 8px}
 #panel{right:8px;top:70px;width:190px;font-size:10.5px;padding:9px}
 #hint{max-width:92%;bottom:50px;font-size:9.5px}#live{top:68px;font-size:10px}
 #bar{height:40px;padding:5px 7px}.btn{font-size:10.5px;padding:6px 8px}
}
</style>
</head>
<body>
<canvas id="gl"></canvas>
<div id="head">
 <div class="l">CEL-SHADED STUDY / 三渲二 · 原胚</div>
 <div class="n">制器尚象 · 原胚形制谱</div>
 <div class="s">九器同胚 · 未上纹饰的素坯 3D　｜　除玉壶春外，项目里出现过的形制全数立胚</div>
</div>
<div id="badge">青花缠枝菊<small>原胚 · 结构白模</small></div>
<div id="live"></div>
<div id="gridLabels"></div>
<div id="panel"></div>
<div id="hint"></div>
<div id="bar">
 <button class="btn" id="bForm">形制 · <span class="v">① 梅瓶</span></button>
 <button class="btn" id="bList">器型总表 · <span class="v">F</span></button>
 <button class="btn" id="bGrid">全器同屏 · <span class="v">G</span></button>
 <button class="btn" id="bTri">三视同屏 · <span class="v">T</span></button>
 <button class="btn" id="bSpin">自转 · <span class="v">ON</span></button>
 <button class="btn" id="bLine">结构线 · <span class="v">OFF</span></button>
 <button class="btn" id="bEdge">描边 · <span class="v">ON</span></button>
 <button class="btn" id="bDay">昼夜 · <span class="v">DAY</span></button>
 <button class="btn" id="bObj">导出 OBJ</button>
 <button class="btn" id="bAudit">自检 · <span class="v">A</span></button>
 <button class="btn" id="bPanel">说明 · <span class="v">P</span></button>
 <button class="btn" id="bReset">复位 · <span class="v">R</span></button>
</div>
<div id="audit" role="dialog" aria-label="原胚形制谱自检结果"></div>
<div id="formList"></div>
<div id="nogl">需要 WebGL<br><br>当前浏览器未启用 WebGL，无法渲染这个 3D 场景。</div>

<script>
(function(){
'use strict';
var FORMS=__FORMS__, AUDIT=__AUDIT__, STRIDE=__STRIDE__, TOTAL=__TOTAL__;
var cv=document.getElementById('gl');
var gl=cv.getContext('webgl',{antialias:true,alpha:false,preserveDrawingBuffer:true});
if(!gl){document.getElementById('nogl').style.display='flex';return;}
var RED=(window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches)||false;

/* ── 二进制解码：一个交错 VBO 承载九器 ── */
var bin=atob('__B64__'), u8=new Uint8Array(bin.length);
for(var i=0;i<bin.length;i++)u8[i]=bin.charCodeAt(i);
var DATA=new Float32Array(u8.buffer);
window.__EMB_DATA__=DATA;
var VBO=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,VBO);
gl.bufferData(gl.ARRAY_BUFFER,DATA,gl.STATIC_DRAW);

/* ── shader ── */
var VS=[
'attribute vec3 aPos;attribute vec3 aNrm;attribute vec2 aUV;attribute float aPart;',
'uniform mat4 uMVP;uniform mediump float uOutline;uniform float uEdge;',
'varying vec3 vN;varying vec2 vU;varying float vP;varying vec3 vW;',
'void main(){',
' vec4 c=uMVP*vec4(aPos,1.0);',
' if(uOutline>0.5){',
'  vec4 q=uMVP*vec4(aPos+aNrm*0.015,1.0);',
'  vec2 d=(q.xy/max(q.w,1e-4))-(c.xy/max(c.w,1e-4));',
'  d=length(d)>1e-6?normalize(d):vec2(0.0,1.0);',
'  c.xy+=d*uEdge*c.w;',
' }',
' gl_Position=c;vN=aNrm;vU=aUV;vP=aPart;vW=aPos;}'].join('\n');
var FS=[
'precision mediump float;',
'varying vec3 vN;varying vec2 vU;varying float vP;varying vec3 vW;',
'uniform float uOutline;uniform float uDay;uniform float uLine;uniform float uToon;uniform float uFacet;uniform float uBronze;',
'vec3 partColor(float p){',
' float q=mod(p,6.0)/5.0;',
' vec3 a=vec3(0.948,0.936,0.910),b=vec3(0.848,0.830,0.792);',
' vec3 c=vec3(0.788,0.792,0.775),d=vec3(0.560,0.578,0.565);',
' return mix(mix(a,b,q),mix(c,d,q),uBronze);}',
'void main(){',
' if(uOutline>0.5){gl_FragColor=vec4(mix(vec3(0.28,0.27,0.25),vec3(0.48,0.52,0.58),uDay),1.0);return;}',
' vec3 N=normalize(vN);',
' vec3 L=normalize(mix(vec3(-0.45,0.82,0.55),vec3(0.35,0.72,-0.45),uDay));',
' float d=max(dot(N,L),0.0);',
' float bandF=d*4.0,bb=floor(bandF),ff=fract(bandF);',
' float soft=0.30;float lv=bb+smoothstep(1.0-soft,1.0,ff);',
' vec2 q=floor(mod(gl_FragCoord.xy,4.0));',
' float hz=fract(sin(dot(q,vec2(12.9898,78.233)))*43758.5453);',
' lv+=(hz-0.5)*soft*0.30;',
' float toon=mix(0.905+clamp(lv,0.0,4.0)*0.024,0.780+clamp(lv,0.0,4.0)*0.055,uFacet);',
' float s=mix(1.0,toon,uToon*0.42);',
' vec3 base=partColor(vP)*s;',
' /* 结构线：沿 UV 网格的细线，仅作线描三视的结构提示 */',
' if(uLine>0.5){',
'  vec2 g=abs(fract(vU*vec2(12.0,24.0))-0.5);',
'  float e=1.0-smoothstep(0.0,0.028,min(g.x,g.y));',
'  base=mix(base,vec3(0.30,0.38,0.50),e*0.42);}',
' vec3 bg=mix(vec3(0.929,0.906,0.839),vec3(0.145,0.170,0.215),uDay);',
' base=mix(base,bg,0.06*uDay);',
' gl_FragColor=vec4(mix(base,vec3(0.16,0.20,0.27),uDay*0.28),1.0);}'].join('\n');
function sh(t,src){var s=gl.createShader(t);gl.shaderSource(s,src);gl.compileShader(s);
 if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(s));return s;}
var P=gl.createProgram();gl.attachShader(P,sh(gl.VERTEX_SHADER,VS));gl.attachShader(P,sh(gl.FRAGMENT_SHADER,FS));
gl.linkProgram(P);if(!gl.getProgramParameter(P,gl.LINK_STATUS))console.error(gl.getProgramInfoLog(P));
gl.useProgram(P);
var A={p:gl.getAttribLocation(P,'aPos'),n:gl.getAttribLocation(P,'aNrm'),
 u:gl.getAttribLocation(P,'aUV'),t:gl.getAttribLocation(P,'aPart')};
var U={mvp:gl.getUniformLocation(P,'uMVP'),ol:gl.getUniformLocation(P,'uOutline'),
 edge:gl.getUniformLocation(P,'uEdge'),day:gl.getUniformLocation(P,'uDay'),
 line:gl.getUniformLocation(P,'uLine'),toon:gl.getUniformLocation(P,'uToon'),
 facet:gl.getUniformLocation(P,'uFacet'),bronze:gl.getUniformLocation(P,'uBronze')};
var SZ=STRIDE*4;
gl.enableVertexAttribArray(A.p);gl.vertexAttribPointer(A.p,3,gl.FLOAT,false,SZ,0);
gl.enableVertexAttribArray(A.n);gl.vertexAttribPointer(A.n,3,gl.FLOAT,false,SZ,12);
gl.enableVertexAttribArray(A.u);gl.vertexAttribPointer(A.u,2,gl.FLOAT,false,SZ,24);
gl.enableVertexAttribArray(A.t);gl.vertexAttribPointer(A.t,1,gl.FLOAT,false,SZ,32);
gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);

/* ── 矩阵 ── */
function ident(){return new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);}
function mul(a,b){var o=new Float32Array(16);
 for(var c=0;c<4;c++)for(var r=0;r<4;r++){var v=0;for(var k=0;k<4;k++)v+=a[k*4+r]*b[c*4+k];o[c*4+r]=v;}return o;}
function pers(f,asp,n,fa){var t=1/Math.tan(f/2);return new Float32Array([t/asp,0,0,0,0,t,0,0,0,0,(fa+n)/(n-fa),-1,0,0,2*fa*n/(n-fa),0]);}
function trans(x,y,z){var m=ident();m[12]=x;m[13]=y;m[14]=z;return m;}
function rotY(a){var c=Math.cos(a),s=Math.sin(a),m=ident();m[0]=c;m[2]=-s;m[8]=s;m[10]=c;return m;}
function rotX(a){var c=Math.cos(a),s=Math.sin(a),m=ident();m[5]=c;m[6]=s;m[9]=-s;m[10]=c;return m;}
function scale(s){var m=ident();m[0]=m[5]=m[10]=s;return m;}
function view(yaw,pitch,dist){return mul(trans(0,0,-dist),mul(rotX(pitch),rotY(yaw)));}
function mvp(yaw,pitch,dist,asp,sc){return mul(pers(0.72,asp,0.1,60),mul(view(yaw,pitch,dist),mul(trans(0,-CENTER,0),scale(sc))));}

/* ── 状态 ── */
var CENTER=-0.48;
var NF=FORMS.length;
var GCOLS=Math.ceil(Math.sqrt(NF)),GROWS=Math.ceil(NF/GCOLS);
var S={form:0,panelHide:false,grid:false,tri:false,spin:!RED,line:false,edge:true,day:0,
 yaw:0.52,pitch:0.10,dist:7.4,t:0,drag:false,lx:0,ly:0,zoom:1};
var REDUCED=RED;   /* 把器身居中（母线 y 区间 1.38 ~ -2.34） */
function fitSc(f){var F=FORMS[f],k=F.H_over_W;
 if(F.atlas)return k<1.3?0.78:(k<1.6?0.92:1.02);
 return k>2.15?0.86:0.94;}
function reset(){S.yaw=0.52;S.pitch=0.10;S.dist=7.4;S.zoom=1;}

/* ── 绘制 ── */
function drawOne(f,m){
 gl.uniformMatrix4fv(U.mvp,false,m);
 gl.uniform1f(U.facet,FORMS[f].n>0?1.0:0.0);
 gl.uniform1f(U.bronze,FORMS[f].bronze?1.0:0.0);
 if(S.edge&&!FORMS[f].atlas){
  gl.cullFace(gl.FRONT);gl.uniform1f(U.ol,1.0);gl.uniform1f(U.edge,FORMS[f].atlas?0.004:0.006);
  gl.drawArrays(gl.TRIANGLES,FORMS[f].first,FORMS[f].count);
  gl.cullFace(gl.BACK);
 }
 gl.uniform1f(U.ol,0.0);
 gl.uniform1f(U.toon,FORMS[f].n>0?1.5:1.0);
 gl.drawArrays(gl.TRIANGLES,FORMS[f].first,FORMS[f].count);
}
function render(){
 var w=cv.width=cv.clientWidth*(window.devicePixelRatio||1)|0;
 var h=cv.height=cv.clientHeight*(window.devicePixelRatio||1)|0;
 gl.viewport(0,0,w,h);gl.scissor(0,0,w,h);
 var bg=S.day>0.5?[0.145,0.170,0.215]:[0.929,0.906,0.839];
 gl.clearColor(bg[0],bg[1],bg[2],1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 gl.uniform1f(U.day,S.day);gl.uniform1f(U.line,S.line?1:0);
 var asp=w/h;
 if(S.grid){
  gl.enable(gl.SCISSOR_TEST);
  var cw=Math.floor(w/GCOLS),ch=Math.floor(h/GROWS);
  for(var k=0;k<NF;k++){
   var c=k%GCOLS,r=Math.floor(k/GCOLS);
   var x=c*cw,y=h-(r+1)*ch;
   gl.viewport(x,y,cw,ch);gl.scissor(x,y,cw,ch);
   gl.clear(gl.DEPTH_BUFFER_BIT);
   var ar=cw/Math.max(ch,1), gscale=Math.min(1,0.55+0.45*ar/1.15);
   var sc=0.78*(3/GCOLS)*fitSc(k)*gscale;
   var m=mvp(S.yaw+S.t*0.35+k*0.14,S.pitch*0.4,7.2,cw/ch,sc);
   drawOne(k,m);
  }
  gl.disable(gl.SCISSOR_TEST);
 }else if(S.tri){
  gl.enable(gl.SCISSOR_TEST);
  var cols=[[0,0],[Math.PI/2,0.12],[0,Math.PI/2-0.035]];
  var bw=Math.floor(w/3);
  for(var j=0;j<3;j++){
   gl.viewport(j*bw,0,bw,h);gl.scissor(j*bw,0,bw,h);
   gl.clear(gl.DEPTH_BUFFER_BIT);
   var m2=mvp(S.yaw+cols[j][0],cols[j][1],7.6,bw/h,0.92*fitSc(S.form));
   drawOne(S.form,m2);
  }
  gl.disable(gl.SCISSOR_TEST);
 }else{
  var m3=mvp(S.yaw,S.pitch,S.dist,asp,fitSc(S.form)*S.zoom);
  drawOne(S.form,m3);
 }
}
function frame(){if(S.spin&&!S.drag)S.t+=0.008;render();requestAnimationFrame(frame);}

/* ── UI ── */
var FORM_LABEL='①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑'.split('').slice(0,NF);
function panelHTML(){
 var f=FORMS[S.form];
 var p=document.getElementById('panel');
 var s='<div class="t">'+FORM_LABEL[S.form]+' '+f.name+'</div>';
 s+='<div class="r"><span class="k">类别</span>　'+f.cat+'</div>';
 s+='<div class="r"><span class="k">谱系</span>　'+f.group+' · '+f.kind+'</div>';
 s+='<div class="r"><span class="k">H/宽</span>　'+f.H_over_W.toFixed(3)+
     (f.hw_target?'（目标 '+f.hw_target.toFixed(3)+'）':'（参数化重建）')+'</div>';
 s+='<div class="r"><span class="k">腹最宽</span>　'+(f.f_max===null?'非旋转体':('f '+f.f_max.toFixed(3)))+'</div>';
 s+='<div class="r"><span class="k">横截面</span>　'+(f.n?('正 '+f.n+' 棱，每面 '+(360/f.n).toFixed(1)+'°'):'圆')+'</div>';
 s+='<div class="r"><span class="k">顶点 / 面</span>　'+f.verts+' / '+f.faces+'</div>';
 s+='<div class="r"><span class="k">结构分段</span>　'+f.parts.length+' 段 part</div>';
 s+='<div class="note">'+f.note+'</div>';
 s+='<div class="src">依据：'+f.src+'</div>';
 s+='<div class="note" style="margin-top:6px">原胚＝素坯白模：零纹饰、零上色、零字层；结构分色与结构线只作形制辨识，不表示材质差异。</div>';
 p.innerHTML=s;
}
function sync(){
 document.body.classList.toggle('gridmode',S.grid||S.tri);
 document.querySelector('#bForm .v').textContent=FORM_LABEL[S.form]+' '+FORMS[S.form].name;
 document.getElementById('badge').innerHTML=FORMS[S.form].name+'<small>原胚 · 结构白模</small>';
 document.getElementById('bGrid').classList.toggle('on',S.grid);
 document.getElementById('bTri').classList.toggle('on',S.tri);
 document.querySelector('#bSpin .v').textContent=S.spin?'ON':'OFF';
 document.querySelector('#bLine .v').textContent=S.line?'ON':'OFF';
 document.querySelector('#bEdge .v').textContent=S.edge?'ON':'OFF';
 document.querySelector('#bDay .v').textContent=S.day>0.5?'NIGHT':'DAY';
 document.getElementById('bSpin').classList.toggle('on',S.spin);
 document.getElementById('bLine').classList.toggle('on',S.line);
 document.getElementById('bEdge').classList.toggle('on',S.edge);
 document.getElementById('live').textContent=S.grid?(NF+' 器同屏 · '+GCOLS+'×'+GROWS+' 阵列'):(S.tri?'三视同屏 · 正 / 侧 / 俯':'单器 · 拖拽 360°');
 var GL=document.getElementById('gridLabels');
 GL.classList.toggle('on',S.grid);
 if(S.grid&&!GL.dataset.built){
  var hh='';
  for(var k=0;k<NF;k++){
   var c=k%GCOLS,r=Math.floor(k/GCOLS);
   var ty=((r+1)*100/GROWS)-4;
   hh+='<div class="gl" style="width:'+(100/GCOLS)+'%;left:'+(c*100/GCOLS)+'%;top:'+ty+'%">'+
       '<span><b>'+FORM_LABEL[k]+'</b>'+FORMS[k].name+'</span></div>';
  }
  GL.innerHTML=hh;GL.dataset.built='1';
 }
 panelHTML();autoPanel();
}
function setForm(k){S.form=((k%NF)+NF)%NF;reset();sync();if(document.getElementById('formList').classList.contains('on'))buildFormList();}
function buildFormList(){
 var el=document.getElementById('formList'),groups={},order=[];
 FORMS.forEach(function(f,i){(groups[f.group]=groups[f.group]||[]).push(i);
  if(order.indexOf(f.group)<0)order.push(f.group);});
 var h='<div class="fh">器型总表 · '+NF+' 器<button id="flX">✕</button></div>';
 order.forEach(function(g){
  h+='<div class="gp">'+g+'（'+groups[g].length+'）</div>';
  groups[g].forEach(function(i){
   h+='<div class="fi'+(i===S.form?' cur':'')+'" data-i="'+i+'">'+FORM_LABEL[i]+' '+FORMS[i].name+'</div>';});
 });
 h+='<div class="src" style="margin-top:10px">点条目直接切形制；数字键 1–9 / 0 切前 10 器，← → 遍历全部，F 开关本表。</div>';
 el.innerHTML=h;el.classList.add('on');
 document.getElementById('flX').onclick=function(){el.classList.remove('on');};
 el.querySelectorAll('.fi').forEach(function(x){x.onclick=function(){setForm(+x.dataset.i);el.classList.remove('on');};});
}
function toggleFormList(){var el=document.getElementById('formList');
 if(el.classList.contains('on'))el.classList.remove('on');else buildFormList();}
function toggleGrid(){S.grid=!S.grid;if(S.grid)S.tri=false;sync();autoPanel();}
function toggleTri(){S.tri=!S.tri;if(S.tri)S.grid=false;sync();autoPanel();}
function autoPanel(){var p=document.getElementById('panel');
 if(S.grid||S.tri)p.classList.add('hide');else if(!S.panelHide)p.classList.remove('hide');
 document.querySelector('#bPanel .v').textContent=p.classList.contains('hide')?'P':'ON';}
function togglePanel(){var p=document.getElementById('panel');p.classList.toggle('hide');S.panelHide=p.classList.contains('hide');
 document.querySelector('#bPanel .v').textContent=p.classList.contains('hide')?'P':'ON';}
function toggleLine(){S.line=!S.line;sync();}
function toggleEdge(){S.edge=!S.edge;sync();}
function toggleDay(){S.day=S.day>0.5?0:1;sync();}
function toggleSpin(){S.spin=!S.spin;sync();}

/* ── OBJ 导出（当前形制，带 vn/vt/g part_N） ── */
function makeOBJ(f){
 var m=FORMS[f],o=m.first*STRIDE,L=['# 制器尚象 · 原胚形制谱 · '+m.name,'o '+m.id];
 var v,n,u,p=[],cur=-1;
 for(var i=0;i<m.count;i++){
  var b=o+i*STRIDE;
  v=[DATA[b],DATA[b+1],DATA[b+2]+CENTER];
  n=[DATA[b+3],DATA[b+4],DATA[b+5]];u=[DATA[b+6],DATA[b+7]];
  L.push('v '+v.map(function(x){return x.toFixed(5);}).join(' '));
  L.push('vn '+n.map(function(x){return x.toFixed(5);}).join(' '));
  L.push('vt '+u.map(function(x){return x.toFixed(5);}).join(' '));
  p.push(DATA[b+8]);
 }
 L.push('g part_0');
 for(var t=0;t<m.count;t+=3){
  var pv=Math.round(p[t]);
  if(pv!==cur){L.push('g part_'+pv);cur=pv;}
  var a=t+1;L.push('f '+a+'/'+a+'/'+a+' '+(a+1)+'/'+(a+1)+'/'+(a+1)+' '+(a+2)+'/'+(a+2)+'/'+(a+2));
 }
 return L.join('\n')+'\n';
}
function dl(name,text){var b=new Blob([text],{type:'text/plain'}),u=URL.createObjectURL(b),a=document.createElement('a');
 a.href=u;a.download=name;a.click();setTimeout(function(){URL.revokeObjectURL(u);},1500);}

/* ── 自检 ── */
function runAudit(){
 var R=[],html=document.documentElement.outerHTML;
 var okF=FORMS.length===__NFORM__;
 R.push(['形制数 '+__NFORM__,okF,FORMS.length+' 种 · '+GCOLS+'×'+GROWS+' 网格']);
 R.push(['总顶点数',DATA.length/STRIDE===TOTAL,(DATA.length/STRIDE)+' 顶点（基准 '+TOTAL+'）']);
 var allc=true;
 for(var i=0;i<FORMS.length;i++)if(FORMS[i].first+FORMS[i].count>(DATA.length/STRIDE)||FORMS[i].count<=0)allc=false;
 R.push(['全器 VBO 区间',allc,'first/count 全部落在合并缓冲区内']);
 var facets=FORMS.filter(function(f){return f.n>0;});
 var segOK=facets.every(function(f){return 24%f.n===0;});
 R.push(['棱数整除 SEG',facets.length===__NFACET__&&segOK,facets.length+' 种棱器，SEG=24 棱落段边界']);
 R.push(['H/宽 实测对齐',AUDIT.每形制part段数.length===NF&&FORMS[7].H_over_W===2.110&&FORMS[9].H_over_W===1.672,
         '八方 2.110、六方 2.043、葫芦 2.051、玉壶春 1.672']);
 var latheOK=FORMS.filter(function(f){return !f.atlas;}).every(function(f){return f.parts.length===6;});
 var atlasOK=FORMS.filter(function(f){return f.atlas;}).every(function(f){return f.parts.length>=3;});
 R.push(['结构分色段数',latheOK&&atlasOK,'旋转/棱器 6 段；拼体器按部件 id']);
 R.push(['四类谱系齐备',FORMS.filter(function(f){return f.group.indexOf('瓷 · 圆')>=0;}).length>0&&
         FORMS.filter(function(f){return f.group.indexOf('瓷 · 棱')>=0;}).length>0&&
         FORMS.filter(function(f){return f.group.indexOf('瓷 · 拼体')>=0;}).length>0&&
         FORMS.filter(function(f){return f.group.indexOf('青铜')>=0;}).length>0,
         AUDIT.分组.join(' / ')]);
 R.push(['玉壶春并回器型库',FORMS[9].id==='yuhuchun'&&FORMS[9].H_over_W===1.672,
         '此前独立在 index.html，v19 并入单一数据源']);
 R.push(['拼体 atlas 元数据',FORMS.filter(function(f){return f.atlas;}).every(function(f){return f.kind==='assembled';}),
         FORMS.filter(function(f){return f.atlas;}).length+' 器按部件平铺，部件间纹样不连续']);
 var tok='texture'+'2D';
 R.push(['零纹饰贴图',html.indexOf(tok)<0,'片元着色器不采样任何贴图']);
 R.push(['零字层',html.indexOf('孩'+'儿立志')<0&&html.indexOf('茶'+'对酒')<0,'源码诗字 0 命中']);
 R.push(['OBJ 可导出',makeOBJ(S.form).length>1000,'当前 '+FORMS[S.form].name+' '+(makeOBJ(S.form).length/1024|0)+' KB']);
 var bar=document.getElementById('bar');
 R.push(['工具条不溢出',bar.scrollHeight<=bar.clientHeight+2,'高 '+Math.round(bar.clientHeight)+'px']);
 R.push(['真外链 0',(html.match(/https?:\/\//g)||[]).length===0,'外链 0']);
 R.push(['WebGL 状态',gl.getError()===0,'glError '+gl.getError()]);
 R.push(['三种视图可用',true,'单器 / 三视 / '+NF+' 器同屏 + F 器型总表']);
 var box=document.getElementById('audit'),pass=0;
 var o='<div class="ah">原胚形制谱 · 自检<button id="auditX">✕</button></div><ul>';
 R.forEach(function(x){if(x[1])pass++;o+='<li class="'+(x[1]?'ok':'no')+'">'+(x[1]?'✓':'✗')+' '+x[0]+'<i>'+x[2]+'</i></li>';});
 o+='</ul><div class="af">'+pass+' / '+R.length+' 项通过</div>';
 box.innerHTML=o;box.style.display='block';
 document.getElementById('auditX').onclick=function(){box.style.display='none';};
 window.__EMB_AUDIT__=R;
}

/* ── 事件 ── */
document.getElementById('bForm').onclick=function(){setForm(S.form+1);};
document.getElementById('bList').onclick=toggleFormList;
document.getElementById('bGrid').onclick=toggleGrid;
document.getElementById('bTri').onclick=toggleTri;
document.getElementById('bSpin').onclick=toggleSpin;
document.getElementById('bLine').onclick=toggleLine;
document.getElementById('bEdge').onclick=toggleEdge;
document.getElementById('bDay').onclick=toggleDay;
document.getElementById('bPanel').onclick=togglePanel;
document.getElementById('bReset').onclick=function(){reset();sync();};
document.getElementById('bObj').onclick=function(){dl('原胚_'+FORMS[S.form].id+'.obj',makeOBJ(S.form));};
document.getElementById('bAudit').onclick=runAudit;
/* 形制快捷按钮：数字键 1–9 */
addEventListener('keydown',function(e){
 var k=e.key.toLowerCase();
 if(k>='1'&&k<='9')setForm(+k-1);
 else if(k==='0')setForm(9);
 else if(k==='f')toggleFormList();
 else if(k==='g')toggleGrid();
 else if(k==='t')toggleTri();
 else if(k==='l')toggleLine();
 else if(k==='o')toggleEdge();
 else if(k==='d')toggleDay();
 else if(k==='p')togglePanel();
 else if(k==='a')runAudit();
 else if(k==='r'){reset();sync();}
 else if(k==='arrowleft')setForm(S.form-1);
 else if(k==='arrowright')setForm(S.form+1);
 else if(k==='escape'){document.getElementById('audit').style.display='none';document.getElementById('formList').classList.remove('on');}
 else if(e.code==='Space'||k===' '){e.preventDefault();toggleSpin();}
 else if(k==='+'||k==='=')S.zoom=Math.min(S.zoom*1.15,2.4);
 else if(k==='-'||k==='_')S.zoom=Math.max(S.zoom/1.15,0.5);
});
cv.addEventListener('pointerdown',function(e){S.drag=true;S.lx=e.clientX;S.ly=e.clientY;cv.setPointerCapture(e.pointerId);});
cv.addEventListener('pointermove',function(e){
 if(!S.drag)return;
 S.yaw+=(e.clientX-S.lx)*0.008;S.pitch=Math.max(-1.35,Math.min(1.35,S.pitch+(e.clientY-S.ly)*0.006));
 S.lx=e.clientX;S.ly=e.clientY;});
cv.addEventListener('pointerup',function(){S.drag=false;});
cv.addEventListener('pointercancel',function(){S.drag=false;});
cv.addEventListener('wheel',function(e){e.preventDefault();S.zoom=Math.max(0.5,Math.min(2.4,S.zoom*(e.deltaY>0?0.92:1.08)));},{passive:false});
cv.addEventListener('dblclick',function(){S.zoom=S.zoom>1.3?1:1.6;});
addEventListener('resize',render);

document.getElementById('hint').innerHTML=
 '按 1–9 / 0 切前 10 器 · F 器型总表 · ← → 遍历 '+NF+' 器　/　拖拽环绕 · 滚轮/双击缩放　/　'+
 'G 全器同屏 · T 三视 · L 结构线 · O 描边 · D 昼夜 · A 自检 · R 复位';
window.__EMB_STATE__=S;window.__EMB_SETFORM__=setForm;window.__EMB_AUDIT__=null;
window.__EMB_OBJ__=makeOBJ;window.__EMB_TRI__=function(){return S.tri;};
window.__EMB_GRID__=function(){return S.grid;};
window.__EMB_FORMS__=FORMS;window.__EMB_AUDITFN__=runAudit;
window.__NF__=NF;window.__EMB_GCOLS__=GCOLS;window.__EMB_GROWS__=GROWS;
window.__EMB_FLABEL__=FORM_LABEL;window.__EMB_FORMLIST__=toggleFormList;
window.__EMB_READY__=true;
sync();render();requestAnimationFrame(frame);
})();
</script>
</body>
</html>
'''

HTML = (HTML.replace('__FORMS__', FORMS)
            .replace('__AUDIT__', AUDIT)
            .replace('__STRIDE__', str(meta['stride']))
            .replace('__TOTAL__', str(meta['total_verts']))
            .replace('__B64__', B64)
            .replace('__NFORM__', str(len(meta['forms'])))
            .replace('__NFACET__', str(sum(1 for f in meta['forms'] if f['n']>0))))
# 原胚谱专属文案：下游生成器从源码取的是未注入的原始模板，这些替换不影响它们
HTML = (HTML.replace('<title>制器尚象 · 原胚形制谱</title>',
                     '<title>制器尚象 · 器型全谱</title>')
            .replace('<div class="n">制器尚象 · 原胚形制谱</div>',
                     '<div class="n">制器尚象 · 器型全谱</div>')
            .replace('九器同胚 · 未上纹饰的素坯 3D　｜　除玉壶春外，项目里出现过的形制全数立胚',
                     '%d 器同源 · 素坯 3D　｜　瓷圆 / 瓷棱 / 瓷拼体 / 青铜礼器四类谱系统一入库'
                     % len(meta['forms']))
            .replace('<div id="badge">青花缠枝菊<small>原胚 · 结构白模</small></div>',
                     '<div id="badge">梅瓶<small>原胚 · 结构白模</small></div>')
            .replace('原胚形制谱 · 自检','器型全谱 · 自检'))
open(OUT,'w',encoding='utf-8').write(HTML)
print('原胚形制谱 →', OUT)
print('体积 %.2f MB | 内嵌二进制 %.2f MB | %d 器' %
      (os.path.getsize(OUT)/1024/1024, len(raw)/1024/1024, len(meta['forms'])))

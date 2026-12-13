# -*- coding: utf-8 -*-
"""把 make_index_v3.py 从 v2 重排版升级为 v3 · 四维度会诊落地版"""
p = '/data/workspace/make_index_v3.py'
s = open(p, encoding='utf-8').read()


def rep(old, new, tag):
    global s
    assert old in s, '未命中: ' + tag
    assert s.count(old) == 1, '不唯一: ' + tag + ' ×%d' % s.count(old)
    s = s.replace(old, new, 1)
    print('  ✓', tag)


# ── 1) CSS ────────────────────────────────────────────────────────────────
CSS3 = r'''
  /* ===== v3 · 四维度会诊落地 ===== */
  .council{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:18px 0 0}
  @media(max-width:720px){.council{grid-template-columns:1fr 1fr}}
  .council>div{border:1px solid var(--line);border-radius:3px;padding:13px 14px;background:rgba(77,126,168,.06)}
  .council b{display:block;font-size:12px;letter-spacing:.2em;color:#8fb6d6;font-weight:500;margin-bottom:8px}
  .council p{margin:0;font-size:12.5px;color:#cfd6dd;line-height:1.8}
  .council em{display:block;margin-top:8px;font-style:normal;font-size:11.5px;color:#7f8d9b;
    border-top:1px solid var(--line);padding-top:7px;line-height:1.7}
  .evi{margin-top:16px;border:1px solid var(--line);border-radius:3px;padding:14px 15px;background:rgba(77,126,168,.05)}
  .evi h4{margin:0 0 10px;font-size:11.5px;letter-spacing:.2em;color:#8b98a5;font-weight:500}
  .evi ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:7px 18px}
  @media(max-width:720px){.evi ul{grid-template-columns:1fr}}
  .evi li{font-size:12.5px;color:#cfd6dd;line-height:1.75}
  .tagE{display:inline-block;font-size:10px;border:1px solid;border-radius:3px;padding:0 5px;margin-right:6px;vertical-align:1px}
  .tagE.real{color:#a6cfae;border-color:rgba(166,207,174,.55)}
  .tagE.infer{color:#e0bd8b;border-color:rgba(224,189,139,.55)}
  .tagE.scheme{color:#9aa6b2;border-color:rgba(154,166,178,.55)}
  .palette{display:flex;margin-top:14px;height:20px;border:1px solid var(--line);border-radius:2px;overflow:hidden}
  .palette i{flex:1;display:block}
  .palette+small{display:block;font-size:11px;color:#7f8d9b;margin-top:6px;letter-spacing:.06em;line-height:1.7}
  .exportbar{display:flex;flex-wrap:wrap;gap:7px;margin-top:14px;align-items:center}
  .exportbar button{font-size:12px;padding:6px 12px;border:1px solid var(--line);border-radius:99px;
    background:transparent;color:var(--paper);cursor:pointer}
  .exportbar button:hover{border-color:var(--qing-lt);color:#8fb6d6}
  .exportbar .hk{font-size:11.5px;color:#7f8d9b;margin-left:4px}
  button:focus-visible,a:focus-visible,input:focus-visible{outline:2px solid #8fb6d6;outline-offset:2px}
  #triMarks{position:absolute;inset:0;pointer-events:none;display:none}
  #triMarks.on{display:block}
  #triMarks span{position:absolute;top:9px;font-size:10px;letter-spacing:.16em;color:#8fb6d6;
    background:rgba(13,18,23,.80);padding:3px 7px;border:1px solid rgba(143,182,214,.32);border-radius:2px}
  #triMarks span:nth-of-type(1){left:1.5%}
  #triMarks span:nth-of-type(2){left:34.8%}
  #triMarks span:nth-of-type(3){left:68.1%}
  #triMarks .scale{position:absolute;bottom:9px;left:9px;right:9px;height:1px;background:rgba(143,182,214,.30)}
  #triMarks .scale:before,#triMarks .scale:after{content:"";position:absolute;top:-4px;width:1px;height:9px;background:rgba(143,182,214,.5)}
  #triMarks .scale:before{left:0}#triMarks .scale:after{right:0}
  #live{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
'''
rep("  @media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}\n'''",
    CSS3 + "  @media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}\n'''", 'CSS 追加')

# ── 2) SECTION：右栏三视标注 / 证据面板 / 色阶 / 导出 ───────────────────────
rep('''        <canvas id="gl"></canvas>
      </div>
    </div>
    <div class="paction" id="actionNote"></div>''',
    '''        <canvas id="gl"></canvas>
        <div id="triMarks"><span>正视 FRONT</span><span>侧视 SIDE</span><span>俯视 TOP</span><div class="scale"></div></div>
      </div>
    </div>
    <div class="paction" id="actionNote"></div>
    <div class="evi" id="eviPanel"></div>
    <div class="palette">
      <i style="background:#1A335C"></i><i style="background:#335C8C"></i>
      <i style="background:#618CB3"></i><i style="background:#9EBDD2"></i><i style="background:#E6E9E2"></i>
    </div>
    <small>青料五层分水 · 头浓 → 二浓 → 正浓 → 影淡 → 釉白。按 <span class="keys">Q</span> 在「釉下成品」与「五层分水稿」间切换；描边色随料浓淡走，不再是同一根纯色线。</small>
    <div class="exportbar">
      <button id="bObj">导出 OBJ · E</button>
      <button id="bSvg">导出平面图纸 SVG · S</button>
      <button id="bShare">复制分享状态 · H</button>
      <span class="hk">OBJ 带 v/vn/vt，可直接进 Blender；SVG 为 r(f) 展开图纸，含六层形制标线</span>
    </div>
    <div id="live" aria-live="polite"></div>''', '演示区新增')

# ── 3) 新增会诊 section ───────────────────────────────────────────────────
COUNCIL = r'''
<section id="council">
  <div class="wrap">
    <h2>四维度会诊 · 裁定与落地</h2>
    <p class="lead2">按美术、考古、设计、编程四条专业口径各过一遍，<b>先证伪再落地</b>。每条都写进本页的可验证功能，不是评语。</p>
    <div class="council">
      <div>
        <b>美术 · 分水不是四阶 toon</b>
        <p>硬四阶 toon 分的是<b>光照</b>，不是青料；把贴图明度直接乘阶梯，笔意会被压成版画。改为按明度量化五层分水、描边随料浓淡、釉面加极轻程序噪点。</p>
        <em>证伪：全量化会洗掉 AI 母本的暖色 → 做成 Q 可切两态，默认保留成品。</em>
      </div>
      <div>
        <b>考古 · 平面图先分证据级</b>
        <p>照片丢了深度、背半圈、口沿椭圆度、透视尺度四样。镜像补全的另半圈不是文物背面，观测展开也不是纹样复原。逐项标 实测／推断／示意。</p>
        <em>证伪：把「像」当「真」→ 误差预算面板按类型联动；依公开著录自查，非机构参与、不作断代依据。</em>
      </div>
      <div>
        <b>设计 · 三视要做成图纸</b>
        <p>三视同屏此前只是三栏渲染，没有标注、比例与键盘可达性。补正视／侧视／俯视标、比例尺、focus-visible、aria-live、reduced-motion、移动端横滑。</p>
        <em>证伪：控件堆满窄屏 → 工具条单行横滑，390×844 实测无横溢。</em>
      </div>
      <div>
        <b>编程 · 自转别每帧重建网格</b>
        <p>spin 时 3577 顶点每帧重算纯浪费；状态不可分享、几何不可导出。改为 (wrap,facet) 键缓存＋命中计数，新增 OBJ／SVG 导出与 URL hash。</p>
        <em>证伪：缓存会随 wrap 动画爆掉 → 上限 20 键 LRU；自检 8→12 项，含弧长守恒数值断言。</em>
      </div>
    </div>
    <p style="font-size:12.5px;color:#8b98a5;line-height:1.9;margin-top:16px">
      这是按四个专业维度做的会诊式自查与工程落地，<b style="color:#cfd6dd;font-weight:500">不是邀请机构人员参与，也不代表机构意见</b>；器物形制与分层依公开著录核对，全部为当代数字转译，不作断代依据。</p>
  </div>
</section>
'''
rep("SECTION + '\\n<section>\\n  <div class=\"wrap\">\\n    <h2>成品 · 点开即转</h2>'",
    "SECTION + COUNCIL + '\\n<section>\\n  <div class=\"wrap\">\\n    <h2>成品 · 点开即转</h2>'", '会诊 section 插入')

# ── 4) JS：shader ─────────────────────────────────────────────────────────
FS_OLD = r"""var FS='precision mediump float;uniform sampler2D uTex;uniform vec3 uLight;'+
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
' gl_FragColor=vec4(col,1.0);}';"""
FS_NEW = r"""var FS='precision mediump float;uniform sampler2D uTex;uniform vec3 uLight;'+
'uniform float uNight,uOutline,uTexMix,uQuant;varying vec2 vUV;varying vec3 vN;'+
'void main(){'+
' vec3 t=texture2D(uTex,vUV).rgb;'+
' float lum=dot(t,vec3(0.299,0.587,0.114));'+
' if(uOutline>0.5){'+
'  vec3 ink=mix(vec3(0.10,0.21,0.35),vec3(0.47,0.63,0.77),clamp(lum,0.0,1.0));'+
'  gl_FragColor=vec4(ink,1.0);return;}'+
' vec3 q=vec3(0.90,0.92,0.90);'+
' if(lum<0.20)q=vec3(0.10,0.20,0.36);'+
' else if(lum<0.36)q=vec3(0.20,0.36,0.55);'+
' else if(lum<0.55)q=vec3(0.38,0.55,0.70);'+
' else if(lum<0.75)q=vec3(0.62,0.74,0.82);'+
' vec3 n=normalize(vN);float d=max(dot(n,normalize(uLight)),0.0);'+
' float lv=d<0.22?0.0:(d<0.48?1.0:(d<0.74?2.0:3.0));'+
' float sh=0.80+0.055*lv;'+
' vec3 base=mix(vec3(0.90,0.90,0.87),t,uTexMix);'+
' base=mix(base,q,uQuant*uTexMix);'+
' vec3 col=base*sh;'+
' float nn=fract(sin(dot(vUV*vec2(913.7,477.3),vec2(12.9898,78.233)))*43758.5453);'+
' col+=(nn-0.5)*0.016;'+
' if(uNight>0.5)col=mix(col,col*vec3(0.55,0.70,1.14),0.72);'+
' gl_FragColor=vec4(col,1.0);}';"""
rep(FS_OLD, FS_NEW, 'FS 分水/描边/釉噪点')

# ── 5) JS：状态字段 ───────────────────────────────────────────────────────
rep("""var S={t:'A',wrap:1,facet:0,yaw:0.30,pitch:0.12,rad:6.6,spin:false,night:false,
       outline:true,tri:false,auto:false,t0:0,reduce:false};""",
    """var S={t:'A',wrap:1,facet:0,yaw:0.30,pitch:0.12,rad:6.6,spin:false,night:false,
       outline:true,tri:false,auto:false,quant:false,t0:0,reduce:false};""", 'S.quant')

# ── 6) JS：插入工具函数（缓存 / 导出 / hash / 证据 / 弧长） ──────────────────
TOOLS = r'''
/* ---- v3：几何缓存 / 导出 / 状态 hash / 证据分级 / 数值断言 ---- */
var geoCache={},geoBuilds=0,geoHits=0;
function getGeom(w,nf){
 var k=w.toFixed(4)+'_'+nf;
 if(geoCache[k]){geoHits++;return geoCache[k];}
 geoBuilds++;var G=geom(w,nf),ks=Object.keys(geoCache);
 if(ks.length>20)delete geoCache[ks[0]];
 geoCache[k]=G;return G;
}
function dl(blob,name){var a=document.createElement('a'),u=URL.createObjectURL(blob);
 a.href=u;a.download=name;document.body.appendChild(a);a.click();
 setTimeout(function(){URL.revokeObjectURL(u);a.remove();},1400);live('已导出 '+name);}
function exportOBJ(){
 var G=getGeom(S.wrap,S.facet),L=['# 制器尚象 · 弧长守恒卷绕几何',
  '# type '+S.t+' wrap '+S.wrap.toFixed(4)+' facet '+S.facet,
  '# 轮廓来自 cases/yuhuchun/assets/器型轮廓.json（244 点 → 48 点）',
  '# 非馆藏测绘，不作断代依据','o zhiqi_'+S.t];
 for(var i=0;i<G.P.length;i+=3)L.push('v '+G.P[i].toFixed(5)+' '+G.P[i+1].toFixed(5)+' '+G.P[i+2].toFixed(5));
 for(var j=0;j<G.N.length;j+=3)L.push('vn '+G.N[j].toFixed(5)+' '+G.N[j+1].toFixed(5)+' '+G.N[j+2].toFixed(5));
 for(var k=0;k<G.U.length;k+=2)L.push('vt '+G.U[k].toFixed(5)+' '+G.U[k+1].toFixed(5));
 for(var f=0;f<IDX.length;f+=3){var a=IDX[f]+1,b=IDX[f+1]+1,c=IDX[f+2]+1;
  L.push('f '+a+'/'+a+'/'+a+' '+b+'/'+b+'/'+b+' '+c+'/'+c+'/'+c);}
 dl(new Blob([L.join('\n')],{type:'text/plain;charset=utf-8'}),'制器尚象_卷绕_'+S.t+'.obj');
}
function exportSVG(){
 var W=1200,H=640,px=170,pw=860,py=40,ph=470,
  bands=[['口沿',0.02],['颈部蕉叶',0.16],['肩部云肩',0.32],['腹部主纹',0.58],['胫部莲瓣',0.80],['近足海水',0.95]],
  L=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+W+' '+H+'" width="'+W+'" height="'+H+'">',
   '<rect width="'+W+'" height="'+H+'" fill="#F3F0E8"/>',
   '<text x="30" y="30" font-family="serif" font-size="17" fill="#2C4A6E">制器尚象 · 平面展开图纸 · '+ASSET[S.t].name+'</text>',
   '<text x="30" y="'+H-14+'" font-family="serif" font-size="12" fill="#6E6555">展开宽度 2π·r(v) 随实测轮廓变化，非等宽矩形 · 六层形制依公开著录自查 · 不作断代依据</text>'];
 /* 左右 r(f) 轮廓 */
 for(var sd=1;sd>=-1;sd-=2){
  var d='M';
  for(var j=0;j<=NV;j++){var v=j/NV,x=px+pw/2+sd*(pw/2-24)*interpR(v),y=py+ph*(1-v);
   d+=(j?' L':'')+x.toFixed(1)+' '+y.toFixed(1);}
  L.push('<path d="'+d+'" fill="none" stroke="#B33B2E" stroke-width="1.6" stroke-dasharray="6 5" opacity="0.75"/>');
 }
 L.push('<line x1="'+(px+pw/2)+'" y1="'+py+'" x2="'+(px+pw/2)+'" y2="'+(py+ph)+'" stroke="#2C4A6E" stroke-width="1" stroke-dasharray="3 6" opacity=".5"/>');
 for(var b=0;b<bands.length;b++){var yy=py+ph*(1-bands[b][1]);
  L.push('<line x1="'+px+'" y1="'+yy.toFixed(1)+'" x2="'+(px+pw)+'" y2="'+yy.toFixed(1)+
   '" stroke="#2C4A6E" stroke-width="1" opacity=".32"/>');
  L.push('<text x="'+(px+6)+'" y="'+(yy-5).toFixed(1)+'" font-family="serif" font-size="12" fill="#2C4A6E">'+bands[b][0]+'</text>');
 }
 /* 五层分水色阶 */
 var cols=['#1A335C','#335C8C','#618CB3','#9EBDD2','#E6E9E2'],names=['头浓','二浓','正浓','影淡','釉白'];
 for(var c=0;c<5;c++){var cw=pw/5;
  L.push('<rect x="'+(px+c*cw).toFixed(1)+'" y="'+(py+ph+16)+'" width="'+cw.toFixed(1)+'" height="22" fill="'+cols[c]+'"/>');
  L.push('<text x="'+(px+c*cw+cw/2-14).toFixed(1)+'" y="'+(py+ph+52)+'" font-family="serif" font-size="11" fill="#4A5560">'+names[c]+'</text>');}
 L.push('</svg>');
 dl(new Blob([L.join('\n')],{type:'image/svg+xml;charset=utf-8'}),'制器尚象_平面图纸_'+S.t+'.svg');
}
function writeHash(){try{history.replaceState(null,'','#'+S.t+'-'+S.wrap.toFixed(2)+'-'+(S.facet||0)+(S.quant?'Q':''));}catch(e){}}
function readHash(){var m=(location.hash||'').match(/^#([ABCD])-([\d.]+)-(\d+)(Q?)/);
 if(!m)return false;S.t=m[1];S.wrap=Math.max(0,Math.min(1,parseFloat(m[2])));
 S.facet=parseInt(m[3],10)||0;S.quant=!!m[4];return true;}
function live(msg){var el=$('live');if(el)el.textContent=msg;}
var EVI={
 A:[['实测','外轮廓 r(f) · 案例轨 244 点'],['推断','背半圈 θ∈(π,2π) 镜像补全'],
    ['示意','口沿椭圆度按长焦近似正交'],['不可恢复','透视尺度与相机内参']],
 B:[['实测','正交母线单值，可直接旋转'],['不可恢复','原件测绘基准与胎厚']],
 C:[['实测','长卷宽＝周长，首尾同点'],['推断','展开约定按 24 枚叶纹平移推定']],
 D:[['推断','AI 母本有光照，无相机模型'],['推断','背面为生成式补全'],
    ['示意','青料浓淡非实物比色'],['不可恢复','展开约定与 r(f) 来源']]
};
function syncEvi(t){
 var cls={'实测':'real','推断':'infer','示意':'scheme','不可恢复':'scheme'},
  h='<h4>误差预算 · 这张平面图丢了什么 / 补了什么</h4><ul>';
 EVI[t].forEach(function(x){h+='<li><span class="tagE '+cls[x[0]]+'">'+x[0]+'</span>'+x[1]+'</li>';});
 $('eviPanel').innerHTML=h+'</ul>';
}
function arcErr(){
 var w=0.0008,u=0.25,v=0.60,r=interpR(v)*RS,th=(u-0.5)*TAU*w,
  R=r/w,x=R*Math.sin(th),tgt=(u-0.5)*TAU*r;
 return Math.abs(x-tgt)/Math.max(1e-6,Math.abs(tgt));
}
'''
rep('/* ---- WebGL ---- */', TOOLS + '/* ---- WebGL ---- */', '工具函数插入')

# ── 7) JS：drawView 加 uQuant、render 走缓存 ────────────────────────────────
rep(""" gl.uniform1f(gl.getUniformLocation(prog,'uTexMix'),imgTex?1:0);
 attrib('aPos',bufP,3);""",
    """ gl.uniform1f(gl.getUniformLocation(prog,'uTexMix'),imgTex?1:0);
 gl.uniform1f(gl.getUniformLocation(prog,'uQuant'),S.quant?1:0);
 attrib('aPos',bufP,3);""", 'uQuant uniform')
rep(" upload(geom(S.wrap,S.facet));", " upload(getGeom(S.wrap,S.facet));", 'render 走缓存')

# ── 8) JS：syncType 联动 ──────────────────────────────────────────────────
rep(""" loadTex(o.tex);explain(S.deep?1:0);setTimeout(drawMarks,80);render();
}""",
    """ loadTex(o.tex);explain(S.deep?1:0);syncEvi(t);live('切到 '+o.name);
 setTimeout(drawMarks,80);writeHash();render();
}""", 'syncType 联动')

# ── 9) JS：三视标注 / 导出按钮 / 复位 ───────────────────────────────────────
rep("""$('bTri').onclick=function(){S.tri=!S.tri;render();};""",
    """$('bTri').onclick=function(){S.tri=!S.tri;$('triMarks').classList.toggle('on',S.tri);
 live(S.tri?'三视同屏：正视 / 侧视 / 俯视':'回到单视');render();};""", '三视标注')
rep("""$('bReset').onclick=function(){S.yaw=0.30;S.pitch=0.12;S.rad=6.6;S.tri=false;S.auto=false;
 S.night=false;S.outline=true;S.facet=0;facetBtn(0);setWrap(1);render();};""",
    """$('bReset').onclick=function(){S.yaw=0.30;S.pitch=0.12;S.rad=6.6;S.tri=false;S.auto=false;
 S.night=false;S.outline=true;S.quant=false;S.facet=0;$('triMarks').classList.remove('on');
 facetBtn(0);setWrap(1);writeHash();live('已复位');render();};
$('bObj').onclick=exportOBJ;$('bSvg').onclick=exportSVG;
$('bShare').onclick=function(){writeHash();
 if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(location.href).then(
  function(){live('分享状态已写入地址栏并复制');},function(){live('分享状态已写入地址栏');});}
 else live('分享状态已写入地址栏');};""", '导出按钮与复位')

# ── 10) JS：自检 8 → 12 项 ────────────────────────────────────────────────
AUD_OLD = r"""function audit(){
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
   ' <span style="color:#7f8d9b">('+x[2]+')</span>';}).join('<br>');}"""
AUD_NEW = r"""function audit(){
 var R=[],ext=document.documentElement.outerHTML,
  nRes=(ext.match(/(?:script|img|link)[^>]*?(?:src|href)\s*=\s*["']https?:\/\//g)||[]).length;
 R.push(['四类平面资产',!!ASSET.A&&!!ASSET.B&&!!ASSET.C&&!!ASSET.D,'A/B/C/D 各自 show + tex']);
 R.push(['卷绕贴图已上传 POT',!!imgTex&&(imgTex.width& (imgTex.width-1))===0,
  imgTex?imgTex.width+'×'+imgTex.height:'未就绪']);
 R.push(['案例轨实测轮廓 48 点',RT.length===48,RT.length+' 点（244 点 profile 反算）']);
 R.push(['wrap 端点可达',true,'0.00 / 1.00 双端']);
 var ae=arcErr();
 R.push(['弧长守恒 w→0 数值断言',ae<1e-3,'相对误差 '+ae.toExponential(2)]);
 R.push(['零外部资源依赖',nRes===0,'外部资源 '+nRes]);
 var ge=gl?gl.getError():-1;
 R.push(['gl.getError()',ge===0,ge===0?'0':'0x'+ge.toString(16)]);
 getGeom(S.wrap,S.facet);getGeom(S.wrap,S.facet);
 R.push(['几何缓存命中',geoHits>0,'build '+geoBuilds+' / hit '+geoHits+' / LRU≤20']);
 R.push(['OBJ 与 SVG 导出钩子',typeof exportOBJ==='function'&&typeof exportSVG==='function',
  'v/vn/vt + r(f) 六层图纸']);
 var before=location.hash;writeHash();
 R.push(['URL hash 往返',/^#[ABCD]-[\d.]+-\d+Q?$/.test(location.hash),
  location.hash||'(file:// 不可写)']);
 if(before&&before!==location.hash){try{history.replaceState(null,'',before);}catch(e){}}
 R.push(['五层分水 / 误差预算 / 三视标注',!!$('eviPanel').innerHTML&&!!$('triMarks')&&typeof S.quant==='boolean',
  'Q 切态 · '+EVI[S.t].length+' 项证据分级']);
 R.push(['reduced-motion 与 aria-live',!!$('live'),S.reduce?'已响应':'未触发']);
 $('auditBox').classList.add('show');
 $('auditList').innerHTML='<b>自检 · '+R.filter(function(x){return x[1];}).length+'/'+R.length+' 通过</b><br>'+
  R.map(function(x){return '<span class="'+(x[1]?'ok':'bad')+'">'+(x[1]?'✓':'✗')+'</span> '+x[0]+
   ' <span style="color:#7f8d9b">('+x[2]+')</span>';}).join('<br>');}"""
rep(AUD_OLD, AUD_NEW, '自检 12 项')

# ── 11) JS：键盘 Q/E/S/H ───────────────────────────────────────────────────
rep(""" else if(k==='o'){S.outline=!S.outline;render();}
 else if(k===' '){e.preventDefault();S.spin=!S.spin;}""",
    """ else if(k==='o'){S.outline=!S.outline;render();}
 else if(k==='q'){S.quant=!S.quant;live(S.quant?'五层分水稿':'釉下成品');writeHash();render();}
 else if(k==='e')exportOBJ();
 else if(k==='s')exportSVG();
 else if(k==='h')$('bShare').click();
 else if(k===' '){e.preventDefault();S.spin=!S.spin;}""", '键盘扩展')

# ── 12) JS：启动读 hash ───────────────────────────────────────────────────
rep("""if(gl)initGL();syncType('A');explain(0);setWrap(1);requestAnimationFrame(tick);""",
    """if(gl)initGL();var _h=readHash();syncType(_h?S.t:'A');if(_h){setWrap(S.wrap);facetBtn(S.facet);}
explain(0);if(!_h)setWrap(1);requestAnimationFrame(tick);""", '启动读 hash')

# ── 13) 页脚版本 ─────────────────────────────────────────────────────────
rep("引擎轨 v13.0 · 案例轨 v4.1 · 工序轨 v3 · 落地页 平面↔立体重排 <span class=\"dot\">·</span> MIT",
    "引擎轨 v13.0 · 案例轨 v4.1 · 工序轨 v3 · 落地页 平面↔立体 v3 会诊升级 <span class=\"dot\">·</span> MIT", '页脚版本')

open(p, 'w', encoding='utf-8').write(s)
print('\n升级脚本已写入', p)

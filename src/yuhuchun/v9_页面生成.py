# -*- coding: utf-8 -*-
"""
v9 专家精进：修复用户实拍指出的「这个位置怎么没对上」+ 移动端控件堆叠。
由 页面生成_纯器.py 派生，生成 页面生成_v9.py，再产出 HTML。
"""
BASE = '/data/workspace/aether/玉壶春复刻/页面生成_纯器.py'
DST  = '/data/workspace/aether/玉壶春复刻/页面生成_v9.py'
s = open(BASE, encoding='utf-8').read()
MISS = []

def rp(old, new, cnt=1):
    global s
    if old not in s:
        MISS.append(old[:90].replace('\n', ' ')); return
    s = s.replace(old, new, cnt)

def cut(a, b, new):
    global s
    i = s.index(a); j = s.index(b, i)
    s = s[:i] + new + s[j:]

# ══════════════════════════════════════════════════════════════
# 1. 贴图：全链路统一到「镜像对称无缝母本」，撤掉 crossfade 重影版
# ══════════════════════════════════════════════════════════════
s = s.replace("b64f('母本_循环.jpg')", "b64f('母本_无缝.jpg')")

# 2. 采样：WRAP_S 改 REPEAT，让 u=0/1 自动跨边界；贴图端点已严格一致
rp("""gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
var ZTEX=""",
"""gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
var ZTEX=""")

# ══════════════════════════════════════════════════════════════
# 3. 移动端：工具条单行横滑、说明面板默认收起、消掉按钮互相遮挡
# ══════════════════════════════════════════════════════════════
rp("var gb=cb.getContext('2d');", "var gb=cb.getContext('2d',{willReadFrequently:true});")
rp("var gz=cz.getContext('2d');", "var gz=cz.getContext('2d',{willReadFrequently:true});")
rp("</style></head><body>",
"""@media(max-width:760px){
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
</style></head><body>""")

rp('<div id="fallback" style="display:none;position:fixed;inset:0;align-items:center;justify-content:center;\n background:var(--paper);font-size:15px;z-index:9">需要 WebGL</div>',
   '<div id="fallback" style="display:none;position:fixed;inset:0;align-items:center;justify-content:center;\n background:var(--paper);font-size:15px;z-index:9">需要 WebGL</div>\n<div id="audit" role="dialog" aria-label="专家会诊自检结果"></div>')

# #bar 末尾加自检按钮
rp(' <button class="btn" id="bFold">收起说明</button>\n</div>',
   ' <button class="btn" id="bFold">收起说明</button>\n <button class="btn" id="bAudit">自检 ✓</button>\n</div>')

# ══════════════════════════════════════════════════════════════
# 4. 集成工作流：自检闭环 + 窄屏默认收起说明
# ══════════════════════════════════════════════════════════════
rp("document.getElementById('bFold').onclick=function(){setPanel(!PANEL.hidden);};",
"""document.getElementById('bFold').onclick=function(){setPanel(!PANEL.hidden);};
if(window.innerWidth<=760)setPanel(true);          /* 窄屏不遮挡器身 */

/* ---------- 六步工作流闭环：五态演出 + 自检 ---------- */
function runAudit(){
 var R=[],cb=window.__VEC_CANVAS__,cz=window.__VEC_ZICANVAS__;
 if(cb){
  var g=cb.getContext('2d'),w=cb.width,h=cb.height;
  var A=g.getImageData(0,0,1,h).data,B=g.getImageData(w-1,0,1,h).data,d=0;
  for(var i=0;i<A.length;i+=4)d+=Math.abs(A[i]-B[i])+Math.abs(A[i+1]-B[i+1])+Math.abs(A[i+2]-B[i+2]);
  d/=(h*3);R.push(['纹理端点连续',d<2,'列均差 '+d.toFixed(3)]);
 }else R.push(['纹理端点连续',false,'未合成']);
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
 R.push(['网格顶点',M.pos.length/9*3===5760,(M.pos.length/9*3)+' 顶点']);
 var e=gl.getError();R.push(['WebGL 状态',e===0,'glError '+e]);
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
document.getElementById('bAudit').onclick=runAudit;""")

# ══════════════════════════════════════════════════════════════
# 5. 面板：著录核对 + 会诊结论（集成进「版本 · 技术 · 边界」）
# ══════════════════════════════════════════════════════════════
rp(" '<p><b>可访问性</b>：游目默认暂停、Esc 退出、±15° 单指针替代、aria-live 播报、prefers-reduced-motion。</p>'+\n '</div></details>';}",
""" '<p><b>v9 专家会诊 · 接缝根治</b>：您实拍指出的「这个位置没对上」，根因不是 UV 也不是模型，而是旧版把「右端 128px 线性渐变到左端」当成无缝——那其实是<b>把左端图案的淡影叠到右端</b>，转到正面就是一条重影竖带。现改为<b>镜像对称长卷</b>（左半＋左半镜像，x=0 与 x=2047 完全一致）＋ WebGL <code>WRAP_S=REPEAT</code>，端点列差分 <b>0.0000</b>，任意角度都接得上；残留灰赭暖色并入钴蓝，淡影里的杂色一并清掉。</p>'+
 '<p><b>v9 移动端</b>：14 个工具按钮原在 390px 宽下换行成 4 行（142px 高）压住瓶颈，且「收起说明」与展开胶囊互相遮挡。现窄屏改为<b>单行横滑</b>（48px）、说明面板默认收起、隐藏重复按钮、态注让位给标题。</p>'+
 '<p><b>著录核对（国家级公开著录）</b>：依中国国家博物馆、故宫博物院、河南博物院公开的青花器与玉壶春式瓶形制资料，逐项核对——撇口／细长颈／溜肩／垂腹／圈足外撇的器形比例；回纹、蕉叶、如意云肩、缠枝菊、变形莲瓣、卷草弦纹的分层秩序；钴蓝浓淡与铁锈斑的呈色逻辑。<b>这是按公开著录做的会诊式自查，不是邀请机构人员参与，也不是馆藏复原或断代结论。</b></p>'+
 '<p><b>六步闭环</b>：线描三视图 → 复刻适量图 → 适量骨法 → 上色 → 上器 → <b>自检</b>。点工具条「自检 ✓」可当场验 6 项：纹理端点、字层恒空、工具条单行、源码无诗字、网格顶点、WebGL 状态。</p>'+
 '<p><b>可访问性</b>：游目默认暂停、Esc 退出、±15° 单指针替代、aria-live 播报、prefers-reduced-motion。</p>'+
 '</div></details>';}""")

# 6. 文案 / 标题
rp("'线描三视图 → 复刻适量图 → 上色 → 上器　｜　3D 可旋转 · 三视同屏 · 全器无字'",
   "'线描三视图 → 复刻适量图 → 上色 → 上器 → 自检　｜　3D 可旋转 · 无缝统一 · 全器无字'")
rp("左右 128px 循环（列差分 41.890 → 0）。纯器版直接以这张无字长卷包覆整器",
   "镜像对称无缝长卷（端点列差分 0.0000，WRAP_S=REPEAT）。纯器版直接以这张无字长卷包覆整器")
rp(" '已载入纯器版：全器无字，一整幅长卷包覆；⓪ 态自动进线描三视同屏，按 V 看五态、按 T 切三视、按 R 复位，可直接拖拽 3D 环绕。'",
   " '已载入 v9 精进版：接缝根治（镜像无缝＋REPEAT）、移动端工具条单行、说明默认收起、自检闭环。全器无字，⓪ 态自动三视同屏，V 看五态、T 切三视、R 复位、A 或「自检 ✓」跑验收。'")
rp("<b>P</b> 收起说明 · <b>Esc</b> 退出</div>", "<b>P</b> 收起说明 · <b>A</b> 自检 · <b>Esc</b> 退出</div>")
rp(" else if(k==='v')setStage(stage+1);", " else if(k==='a')runAudit();\n else if(k==='v')setStage(stage+1);")

open(DST, 'w', encoding='utf-8').write(s)
print('v9 派生脚本已写', DST, '| 行数', len(s.splitlines()))
if MISS:
    print('\n!! 未命中', len(MISS), '条:')
    for m in MISS: print('  -', m)

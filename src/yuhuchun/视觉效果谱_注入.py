# -*- coding: utf-8 -*-
r"""
视觉效果谱 · 注入（工作流第 7 步 / 下）
========================================
以 v12 三档成品页为基底，内嵌「视觉效果谱」面板：
  12 张从同一 3D 本体采出的平面图 + 参考照片 + 逐张量化 + 一键切回主 3D 状态。

输入：v12 HTML、视觉效果_样本/*.jpg、谱.json、回渲_轮廓叠加.png
输出：矢量诗器_玉壶春·视觉效果谱.html（单文件、零外链）
     主输出在工程目录；若上层可写则同步既有主交付路径。
"""
import os, json, base64, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SAMPLE = os.path.join(HERE, '视觉效果_样本')
# 幂等：每次都先重建一份「干净的 v12 基底」，绝不从已注入的页面上再注入
subprocess.run([sys.executable, os.path.join(HERE, '页面生成_v12.py')],
               cwd=HERE, check=True, capture_output=True)
BASE = os.path.join(HERE, '矢量诗器_玉壶春·纯器三视3D.html')
OUT = os.path.join(HERE, '矢量诗器_玉壶春·视觉效果谱.html')

meta = json.load(open(os.path.join(SAMPLE, '谱.json'), encoding='utf-8'))
rows = meta['rows']

imgs = {}
for r in rows:
    p = os.path.join(SAMPLE, r['id'] + '.jpg')
    imgs[r['id']] = base64.b64encode(open(p, 'rb').read()).decode('ascii')

ov = os.path.join(HERE, '回渲_轮廓叠加.png')
OV = base64.b64encode(open(ov, 'rb').read()).decode('ascii') if os.path.exists(ov) else ''

s = open(BASE, encoding='utf-8').read()
MISS = []
def rp(a, b, n=1):
    global s
    if a not in s:
        MISS.append(a[:100].replace('\n', ' ')); return
    s = s.replace(a, b, n)

# ── 1. 工具条按钮 ──
rp(' <button class="btn" id="bStage">',
   ' <button class="btn" id="bVis">视觉效果谱 · <span class="v">12</span></button>\n'
   ' <button class="btn" id="bStage">')

# ── 2. 文案：把命题提到首屏 ──
rp('观感版 · 短颈鼓腹 · 钴蓝满铺　｜　3D 可旋转 · 按 X 切换三档 · 全器无字',
   '照片是立体本体的视觉效果之一　｜　按 E 看 12 个视觉效果 · X 切三档 · 全器无字')
rp("(FORM===0?'观感版 · 短颈鼓腹 · 钴蓝满铺　｜　3D 可旋转 · 全器无字':",
   "(FORM===0?'观感版 · 短颈鼓腹 · 钴蓝满铺　｜　按 E 看视觉效果谱 · 全器无字':", 2)
rp("FORM===1?'准形版 · 细长颈垂腹 · 原图展开　｜　3D 可旋转 · 全器无字':",
   "FORM===1?'准形版 · 细长颈垂腹 · 原图展开　｜　按 E 看视觉效果谱 · 全器无字':", 2)
rp("'折中版 · 实测器形 × 饱满纹样　｜　3D 可旋转 · 全器无字');",
   "'折中版 · 实测器形 × 饱满纹样　｜　按 E 看视觉效果谱 · 全器无字');", 2)

# ── 3. 面板要用的数据 ──
DATA = json.dumps({'rows': rows, 'imgs': imgs, 'ov': OV, 'meta': meta},
                  ensure_ascii=False, separators=(',', ':'))

PANEL = r'''
<style>
#visPanel{position:fixed;inset:0;z-index:60;background:rgba(237,231,214,.985);
 overflow-y:auto;display:none;padding:20px 22px 40px;box-sizing:border-box}
#visPanel.on{display:block}
#visPanel .vh{position:sticky;top:-20px;background:rgba(237,231,214,.985);
 padding:12px 0 10px;border-bottom:2px solid #2A5490;z-index:2}
#visPanel .vh h2{margin:0 0 4px;font-size:19px;letter-spacing:.06em;color:#2B2620;font-weight:normal}
#visPanel .vh p{margin:0;font-size:12px;color:#7A7166;line-height:1.6}
#visClose{position:absolute;right:0;top:8px;font:inherit;font-size:12px;padding:7px 12px;
 background:#2A5490;color:#fff;border:0;cursor:pointer}
#visStat{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 14px}
#visStat div{background:#F7F4EC;border:1px solid #C8BFA9;padding:7px 11px;font-size:11.5px;color:#2B2620}
#visStat b{color:#2A5490;font-size:15px;margin-right:5px}
#visStat .warn b{color:#B33B2E}
#visGrid{display:grid;grid-template-columns:repeat(4,1fr);gap:11px}
.vcard{background:#F7F4EC;border:1px solid #C8BFA9;padding:7px;cursor:pointer;
 transition:border-color .15s,transform .15s}
.vcard:hover{border-color:#B33B2E;transform:translateY(-2px)}
.vcard.ref{border-color:#B33B2E;border-width:2px}
.vcard .ph{height:220px;display:flex;align-items:center;justify-content:center;
 background:#EFEAE0;overflow:hidden}
.vcard img{max-height:220px;max-width:100%;object-fit:contain}
.vcard .t{font-size:12.5px;color:#2A5490;margin:6px 0 2px;line-height:1.35}
.vcard .d{font-size:10.5px;color:#7A7166;line-height:1.45;min-height:30px}
.vcard .q{font-size:11px;color:#2B2620;border-top:1px solid #DDD5C4;margin-top:5px;padding-top:5px}
.vcard .q i{font-style:normal;color:#B33B2E;float:right}
#visFoot{margin-top:16px;border-top:1px solid #C8BFA9;padding-top:12px;
 font-size:12px;line-height:1.9;color:#2B2620}
#visFoot b{color:#2A5490}
#visOv{max-width:340px;border:1px solid #C8BFA9;margin-top:10px}
#visAudit{margin-top:10px;padding:8px 12px;font:inherit;font-size:12px;
 background:#2A5490;color:#fff;border:0;cursor:pointer}
#visAuditR{margin-top:8px;font-size:11.5px;line-height:1.7}
#visAuditR .ok{color:#1B5E3A}#visAuditR .no{color:#B33B2E}
@media(max-width:760px){
 #visPanel{padding:14px 12px 30px}#visGrid{grid-template-columns:repeat(2,1fr);gap:8px}
 .vcard .ph{height:150px}.vcard img{max-height:150px}
 #visPanel .vh h2{font-size:15px}#visStat div{font-size:10.5px;padding:5px 8px}
}
</style>
<div id="visPanel" role="dialog" aria-label="视觉效果谱">
 <div class="vh">
  <button id="visClose">关闭 ✕（E / Esc）</button>
  <h2>照片是立体本体的视觉效果之一</h2>
  <p>同一个 3D 本体，换「视角 × 光照 × 描边 × 档位」就得到另一张平面图。照片只是其中一次采样，不是本体、也不是唯一真值。点任一格，主视图立刻切到那个状态。</p>
  <div id="visStat"></div>
 </div>
 <div id="visGrid"></div>
 <div id="visFoot">
  <p><b>A 路 · 照片 → 立体</b>：GrabCut 量 r/H 建 lathe（几何可逆），分离光照与颜料，只反投影可见半面，不可见半面靠纹样语法补全，最后<b>渲回照片视角做闭环</b>。</p>
  <p><b>B 路 · AI 平面 → 立体</b>：先出三视与展开的立体设计稿，按轮廓弧长 UV 预变形；正视效果图不能直接贴上去。</p>
  <p><b>C 路 · 立体 → 平面</b>：3D 是本体，照片 / 展开 / 三视都只是它的投影或参数表达——平面是结果，不是起点。</p>
  <p><b>量化结论</b>：几何可还原（轮廓 IoU 0.901、半径相关 0.978）；<span style="color:#B33B2E">纹样疏密节奏不可直接还原（八分带相关 0.290）</span>。因为节奏属于全周设计，而照片只给了一次带光照的投影。</p>
  <p><b>旋转体的额外洞察</b>：侧影与绕轴角 yaw 无关，所以照片能锁住器形，却<b>锁不住 θ=0 的纹样相位</b>；S01↔S02、S05↔S06 的 IoU 差 &lt; 0.003，真正产生新平面的是<b>光照 / 俯仰 / 景别 / 档位</b>——俯仰一变 IoU 就掉到 0.54。</p>
  <p><b>口径边界</b>：DAY 关的冷调样本会让「偏蓝且暗」的青料密度检测反转（S08 节奏 −0.764），该格只作视觉效果示意，不参与纹样还原结论；参考照片上的水印与编号未进入任何资产。</p>
  <p><b>闭环轮廓叠加</b>（灰=照片，蓝=回渲，深蓝=重合）：<br><img id="visOv" alt="回渲轮廓叠加"></p>
  <button id="visAudit">谱自检 ✓</button><div id="visAuditR"></div>
 </div>
</div>
<script>
(function(){
'use strict';
var D=__VIS_DATA__, P=document.getElementById('visPanel');
var open=false, prevPH=null;

function toggle(on){
 var want=(on===undefined)?!open:!!on;
 if(want&&!open)prevPH=(window.__VEC_PANEL__?window.__VEC_PANEL__.hidden:null);
 if(!want&&open&&prevPH!==null&&window.__VEC_PANEL__&&window.__VEC_PANEL__.hidden!==prevPH){
   window.__VEC_PANEL__.hidden=prevPH;
   document.getElementById('panel').classList.toggle('hidden',prevPH);
   document.getElementById('showWrap').classList.toggle('on',prevPH);
 }
 open=want;P.classList.toggle('on',open);
 if(open)build();document.getElementById('bVis').classList.toggle('on',open);}

function build(){
 var st=document.getElementById('visStat');
 var m=D.meta;
 st.innerHTML=
  '<div><b>'+m.n+'</b>个视觉样本</div>'+
  '<div><b>'+m.iou_range[0]+'–'+m.iou_range[1]+'</b>轮廓 IoU 区间 · 离散 '+m.iou_spread+'</div>'+
  '<div class="warn"><b>'+m.band_range[0]+'–'+m.band_range[1]+'</b>节奏相关区间 · 离散 '+m.band_spread+'</div>'+
  '<div><b>0.901</b>几何可还原</div><div class="warn"><b>0.290</b>节奏不可直接还原</div>';
 if(!document.getElementById('visOv').src && D.ov)
   document.getElementById('visOv').src='data:image/png;base64,'+D.ov;
 var g=document.getElementById('visGrid');
 if(g.dataset.built)return;
 var h='';
 D.rows.forEach(function(r){
   var q=(r.state===null)?'基准 · 照片本身':
     'IoU '+r.iou.toFixed(3)+' · 节奏 '+(r.band>=0?'+':'')+r.band.toFixed(3);
   h+='<div class="vcard'+(r.state===null?' ref':'')+'" data-id="'+r.id+'">'+
      '<div class="ph"><img src="data:image/jpeg;base64,'+D.imgs[r.id]+'" alt="'+r.label+'"></div>'+
      '<div class="t">'+r.id+'　'+r.label+'</div>'+
      '<div class="d">'+r.desc+'</div>'+
      '<div class="q">'+q+'<i>'+(r.state===null?'照片':'切到本体 →')+'</i></div></div>';
 });
 g.innerHTML=h;g.dataset.built='1';
 g.querySelectorAll('.vcard').forEach(function(c){
   c.onclick=function(){apply(c.getAttribute('data-id'));};
 });
}

function apply(id){
 var r=D.rows.filter(function(x){return x.id===id;})[0];
 if(!r)return;
 var S=window.__VEC_STATE__;
 var st=r.state||{form:1,yaw:Math.PI/4,pitch:0.06,day:1,outline:false,radius:9.0};
 window.__VEC_SETFORM__(st.form);
 window.__VEC_SETSTAGE__(4);
 S.gaze=false;S.spin=false;S.moving=false;S.dragging=false;S.triview=false;
 S.yaw=st.yaw;S.target=st.yaw;S.pitch=st.pitch;
 S.dayT=st.day;S.day=st.day;S.outline=st.outline;S.radius=st.radius;
 toggle(false);
 var l=document.getElementById('live');
 if(l)l.textContent=(r.state===null?
   '照片 = 正视 · 日光 · 无描边 的一次视觉效果；已切到最像照片的准形版正视状态':
   '已切到 '+r.label+'：同一本体，换一组视觉参数');
}

function audit(){
 var R=[],imgs=document.querySelectorAll('#visGrid .vcard img');
 R.push(['样本数 12',imgs.length===12,imgs.length+' 格']);
 var loaded=0;for(var i=0;i<imgs.length;i++)if(imgs[i].complete&&imgs[i].naturalWidth>0)loaded++;
 R.push(['缩略图全部内嵌可解码',loaded===12,loaded+'/12']);
 R.push(['谱数据完整',!!D.meta&&D.rows.length===12,'谱.json']);
 R.push(['IoU 离散 > 0.2',D.meta.iou_spread>0.2,D.meta.iou_spread]);
 R.push(['节奏离散 > 1.0',D.meta.band_spread>1.0,D.meta.band_spread]);
 var ge=0;try{ge=document.getElementById('gl').getContext('webgl').getError();}catch(e){}
 R.push(['WebGL 状态',ge===0,'glError '+ge]);
 R.push(['闭环叠加图',!!D.ov,D.ov?'内嵌':'缺失']);
 var out='谱自检 '+R.filter(function(x){return x[1];}).length+' / '+R.length+'　';
 out+=R.map(function(x){return '<span class="'+(x[1]?'ok':'no')+'">'+(x[1]?'✓':'✗')+' '+x[0]+' ('+x[2]+')</span>';}).join('　');
 document.getElementById('visAuditR').innerHTML=out;
 window.__VIS_AUDIT__=R;
}

document.getElementById('bVis').onclick=function(){toggle();};
document.getElementById('visClose').onclick=function(){toggle(false);};
document.getElementById('visAudit').onclick=audit;
window.addEventListener('keydown',function(e){
 var k=e.key.toLowerCase();
 if(k==='e'){e.preventDefault();toggle();}
 else if(k==='escape'&&open){toggle(false);}
});
window.__VIS_OPEN__=function(){return open;};
window.__VIS_TOGGLE__=toggle;window.__VIS_APPLY__=apply;window.__VIS_AUDIT_RUN__=audit;
var hint=document.getElementById('hint');
if(hint)hint.innerHTML=hint.innerHTML.replace(/(\/[^<]*)$/,'$1　·　<b>E 视觉效果谱</b>　·　<b>H 螺旋对照</b>　·　<b>J 接缝</b>');
})();
</script>
'''.replace('__VIS_DATA__', DATA)

# ── 4. 插到 </body> 前 ──
idx = s.rfind('</body>')
assert idx > 0
s = s[:idx] + PANEL + '\n' + s[idx:]

open(OUT, 'w', encoding='utf-8').write(s)

# 尽力同步到上层既有主交付路径；失败不影响包内自包含（基底 BASE 保持干净）
try:
    shutil.copyfile(OUT, os.path.join(ROOT, '矢量诗器_玉壶春·视觉效果谱.html'))
    shutil.copyfile(OUT, os.path.join(ROOT, '矢量诗器_玉壶春·纯器三视3D.html'))
except OSError:
    pass

print('成品:', OUT)
print('体积 %.2f MB | 外链 %d | 内嵌样本 %d 张 | 谱数据 %d 行' %
      (len(s)/1024/1024, s.count('http://')+s.count('https://'), len(imgs), len(rows)))
if MISS:
    print('!! 未命中替换', len(MISS))
    for m in MISS: print('  -', m)

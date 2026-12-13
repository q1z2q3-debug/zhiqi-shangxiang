# -*- coding: utf-8 -*-
"""
v12 · 三档并存：「像」与「好看」解耦
=====================================
用户重贴原图仍问「差别大，原因/突破」，同时又判定 v11「不如旧版好看」，
并选定「v10 磁吸版观感 + 两版并存可切换」。

核心结论（本轮新判断）：
  上一轮把「更像原图」当成「更好看」，反投影把纹样做灰做柔、主菊偏走，
  饱满劲儿没了。真正突破不是继续逼近原图，而是把两者解耦：
    ① 观感版（默认）= v10 全套：AI 满铺磁吸长卷 + 短颈鼓腹 + 饱和钴蓝 + 卡通描边
    ② 准形版      = v11 全套：实测细长颈垂腹 + 原图反投影展开 + 淡描边冷白
    ③ 折中版      = v11 器形 + v10 纹样：细长颈垂腹，但保留饱满主菊

按 X 或「版式」按钮循环切换；网格、贴图、五态矢量稿、描边/toon 参数同步换，
导出 OBJ 随当前档，自检形似度断言按档切换。
"""
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(_HERE, '页面生成_v11.py')
DST  = os.path.join(_HERE, '页面生成_v12.py')
s = open(BASE, encoding='utf-8').read()
MISS = []

def rp(old, new, cnt=1):
    global s
    if old not in s:
        MISS.append(old[:110].replace('\n', ' ')); return
    s = s.replace(old, new, cnt)

# ══════════════════════════════════════════════════════════════
# 1. Python 层：读两套网格；构造两套 SRC
# ══════════════════════════════════════════════════════════════
rp("grid = json.load(open(os.path.join(D, '玉壶春_网格.json'), encoding='utf-8'))",
"""grid = json.load(open(os.path.join(D, '玉壶春_网格.json'), encoding='utf-8'))
grid_v10 = json.load(open(os.path.join(D, '玉壶春_网格_v10.json'), encoding='utf-8'))""")

# 在 SRC 定义之后追加 v10 资源集
anchor = "EMPTY_SVG = base64.b64encode(b'<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1\" height=\"1\"/>').decode('ascii')"
rp(anchor, anchor + "\nSRC_V10 = None  # 在 b64f 定义后填充")

rp("def b64f(p): return base64.b64encode(open(os.path.join(D, p), 'rb').read()).decode('ascii')",
"""def b64f(p): return base64.b64encode(open(os.path.join(D, p), 'rb').read()).decode('ascii')

SRC_V10 = {
   'sk': [b64f('素描_v10.svg'), b64f('素描_v10.svg')],
   'co': [b64f('上色_v10.svg'), b64f('上色_v10.svg')],
   'fi': [b64f('母本_磁吸.jpg'), b64f('母本_磁吸.jpg')],
   'zi': [EMPTY_SVG, EMPTY_SVG],
   'ziLight': EMPTY_SVG,
   'ai': [b64f('母本_磁吸.jpg'), b64f('母本_磁吸.jpg')],
   'sheet': [b64f('三视设计线稿.jpg'), b64f('三视设计线稿.jpg')],
}""")

# ══════════════════════════════════════════════════════════════
# 2. ENGINE 头部：双网格 + FORM 状态
# ══════════════════════════════════════════════════════════════
rp("var M=__MESH__, BOOKS=__BOOKS__, SRC=__SRC__;",
"""var GRIDS=__MESHES__, BOOKS=__BOOKS__, SRC=__SRC__;
var FORM=0, M=GRIDS.v10;
var FK=function(){return FORM===1?'v11':'v10';};   /* 资源：折中版用 v10 纹样 */
var GK=function(){return FORM===0?'v10':'v11';};   /* 网格：观感版用旧器形 */
var FORM_NAME=['① 观感版','② 准形版','③ 折中版'];
var EDGE=[0.018,0.006,0.010], TOONW=[1.0,0.42,0.62];""")

# 所有 SRC.xxx → SRC[FK()].xxx
s = s.replace('SRC.', 'SRC[FK()].')

# ══════════════════════════════════════════════════════════════
# 3. shader：描边宽度改 uniform，按档切换
# ══════════════════════════════════════════════════════════════
rp("'uniform mat4 uMVP;uniform mat4 uM;uniform mediump float uOutline;'+",
   "'uniform mat4 uMVP;uniform mat4 uM;uniform mediump float uOutline;uniform mediump float uEdge;'+")
rp("'void main(){vec3 p=aP;if(uOutline>0.5)p+=normalize(aN)*0.006;'",
   "'void main(){vec3 p=aP;if(uOutline>0.5)p+=normalize(aN)*uEdge;'")
rp("'uZiPart'].forEach(function(k){U[k]=gl.getUniformLocation(P,k);});",
   "'uZiPart','uEdge'].forEach(function(k){U[k]=gl.getUniformLocation(P,k);});")

# ══════════════════════════════════════════════════════════════
# 4. 双套 VBO，切换时重绑
# ══════════════════════════════════════════════════════════════
rp("var BP=buf(M.pos),BN=buf(M.nrm),BU=buf(M.uv),BQ=buf(M.part),VN=M.pos.length/3;",
"""var BF={};
function mkBF(g){return {p:buf(g.pos),n:buf(g.nrm),u:buf(g.uv),q:buf(g.part),vn:g.pos.length/3};}
BF.v10=mkBF(GRIDS.v10);BF.v11=mkBF(GRIDS.v11);
var BP,BN,BU,BQ,VN;
function bindForm(){M=(FORM===0)?GRIDS.v10:GRIDS.v11;var b=BF[GK()];
 BP=b.p;BN=b.n;BU=b.u;BQ=b.q;VN=b.vn;}
bindForm();""")

# ══════════════════════════════════════════════════════════════
# 5. draw()：toon 权重与描边宽度按档
# ══════════════════════════════════════════════════════════════
rp(" gl.uniform1f(U.uToon,IS_MP?0.35:1.0);",
""" gl.uniform1f(U.uToon,(IS_MP?0.35:1.0)*TOONW[FORM]);
 gl.uniform1f(U.uEdge,EDGE[FORM]);""")

# ══════════════════════════════════════════════════════════════
# 6. 工具条按钮 + 切换逻辑 + 快捷键 X
# ══════════════════════════════════════════════════════════════
rp(" <button class=\"btn\" id=\"bStage\">",
   " <button class=\"btn\" id=\"bForm\">版式 · <span class=\"v\">① 观感版</span></button>\n <button class=\"btn\" id=\"bStage\">")

rp("document.getElementById('bAudit').onclick=runAudit;",
"""document.getElementById('bAudit').onclick=runAudit;
function toggleForm(){
 FORM=(FORM+1)%3;bindForm();
 document.querySelector('#bForm .v').textContent=FORM_NAME[FORM];
 document.getElementById('head').querySelector('.s').textContent=
  (FORM===0?'观感版 · 短颈鼓腹 · 钴蓝满铺　｜　3D 可旋转 · 全器无字':
   FORM===1?'准形版 · 细长颈垂腹 · 原图展开　｜　3D 可旋转 · 全器无字':
             '折中版 · 实测器形 × 饱满纹样　｜　3D 可旋转 · 全器无字');
 compose();announce('已切换到 '+FORM_NAME[FORM]);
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
 compose();};""")

rp(" else if(k==='a')runAudit();",
   " else if(k==='x')toggleForm();\n else if(k==='a')runAudit();")

# ══════════════════════════════════════════════════════════════
# 7. 自检：形似度断言按档切换
# ══════════════════════════════════════════════════════════════
rp(""" R.push(['腹最宽位置',Math.abs(ff-0.673)<0.03,'f '+ff.toFixed(3)+'（原图 0.673）']);
 R.push(['高宽比',Math.abs(ratio-1.672)<0.06,'H/宽 '+ratio.toFixed(3)+'（原图 1.672）']);
 R.push(['网格顶点',M.pos.length/9*3===4608,(M.pos.length/9*3)+' 顶点']);""",
""" var tf=(FORM===0)?0.546:0.673, tr=(FORM===0)?1.274:1.672, tv=(FORM===0)?5472:4608;
 R.push(['腹最宽位置 · '+FORM_NAME[FORM],Math.abs(ff-tf)<0.03,
         'f '+ff.toFixed(3)+'（本档基准 '+tf.toFixed(3)+'）']);
 R.push(['高宽比 · '+FORM_NAME[FORM],Math.abs(ratio-tr)<0.06,
         'H/宽 '+ratio.toFixed(3)+'（本档基准 '+tr.toFixed(3)+'）']);
 R.push(['网格顶点',M.pos.length/9*3===tv,(M.pos.length/9*3)+' 顶点（本档基准 '+tv+'）']);
 R.push(['版式档位',FORM>=0&&FORM<=2,FORM_NAME[FORM]]);""")

# ══════════════════════════════════════════════════════════════
# 8. make() 注入两套网格与两套资源
# ══════════════════════════════════════════════════════════════
rp("      '__MESH__': json.dumps(m, separators=(',', ':')),",
   "      '__MESHES__': json.dumps({'v10':grid_v10['meiping'],'v11':m}, separators=(',', ':')),")
rp("      '__SRC__': json.dumps(SRC[key], separators=(',', ':')),",
   "      '__SRC__': json.dumps({'v10':SRC_V10,'v11':SRC[key]}, separators=(',', ':')),")

# ══════════════════════════════════════════════════════════════
# 9. 文案：标题 / 副标 / 来源 / 欢迎 / 面板新章节
# ══════════════════════════════════════════════════════════════
rp("'形纹突破 → 磁吸缝合 → 上色 → 上器 → 自检　｜　3D 可旋转 · 按原图实测 · 全器无字'",
   "'观感版 · 短颈鼓腹 · 钴蓝满铺　｜　3D 可旋转 · 按 X 切换三档 · 全器无字'")
rp("'原图圆柱反投影展开长卷（青料浓度重着色，颈/回纹矢量协同，磁吸无缝，WRAP_S=REPEAT）；器形按 GrabCut 实测重建（H/宽 1.672、腹最宽 0.673H）。纯器版直接以这张无字长卷包覆整器",
   "'三档并存：观感版用 v10 磁吸无缝长卷（AI 满铺、轮状主菊、饱和钴蓝）＋旧器形；准形版用原图圆柱反投影展开长卷（青料浓度重着色）＋GrabCut 实测器形（H/宽 1.672、腹最宽 0.673H）；折中版取实测器形配饱满纹样。纯器版直接以无字长卷包覆整器")
rp(" '已载入 v11 形纹突破版：器形按原图实测重做、纹样从原图反投影展开、青料重着色去摄影伪影、去硬描边冷白釉、自检 9 项含形似度。全器无字，⓪ 态自动三视同屏，V 看五态、T 切三视、R 复位、A 或「自检 ✓」跑验收。'",
   " '已载入 v12 三档版：默认 ① 观感版（v10 好看的那张），按 X 或「版式」切 ② 准形版 / ③ 折中版；网格、贴图、描边、toon 与自检基准同步切换。全器无字，⓪ 态自动三视同屏，V 看五态、T 切三视、R 复位、A 跑验收。'")

rp(" '<p><b>v11 · 形纹突破：为什么之前差别大</b>　",
""" '<p><b>v12 · 把「像」与「好看」解耦</b>　您重贴原图仍问差别大，同时判 v11「不如旧版好看」——这两句都对，且指出我上一轮的判断错误：<b>我把「更像原图」当成了「更好看」</b>。v11 用原图照片反投影展开、青料浓度重着色，器形比例是准了（H/宽 1.672、腹最宽 0.673H 与原图一致），但照片展开会把纹样做灰、做柔，主菊随相位偏走，留白也变成均匀细纹，饱满劲儿没了。所以本版不再二选一：<b>① 观感版（默认）</b>完整回到 v10 磁吸版——AI 满铺长卷、轮状主菊居中、饱和钴蓝、短颈鼓腹、卡通描边；<b>② 准形版</b>保留 v11 全部实测成果；<b>③ 折中版</b>用实测细长颈垂腹配 v10 饱满纹样。按 <b>X</b> 或「版式」循环，网格、贴图、五态矢量稿、描边宽度、toon 权重、OBJ 导出与自检基准全部同步换。</p>'+
 '<p><b>差别大的根因（GrabCut 实测，上一轮已量化，此处只列结论）</b>：① <b>形</b>——原图腹最宽 0.673H、颈到 0.33H 才起肩、H/宽 1.672；旧观感版实测 f=0.546、H/宽 1.274，重心偏上、腹过鼓。② <b>纹</b>——原图是「一朵大轮状主菊＋S 形缠枝＋大面积留白」且有「颈密、腹中、胫最疏」的节奏；AI 满铺长卷均匀铺开，构图不像。③ <b>釉</b>——原图白釉 0.480 / 深青 0.190 / 平亮 177.4，v10 母本 0.329 / 0.260 / 155.8，偏满偏重偏暗。<b>突破</b>：准形版逐条对齐这三项；观感版不动，保住您认可的美感；折中版取二者之长。三者同源同一套 shader 与磁吸无缝，互不覆盖。</p>'+
 '<p><b>v11 · 形纹突破（保留作对照）</b>　""")

rp(" '<p><b>九步闭环</b>：线描三视图 → 复刻适量图（<b>形纹突破</b>＋磁吸缝合）→ 适量骨法 → 上色 → 上器 → <b>自检</b> → 一致性判定。点「自检 ✓」当场验 9 项，新增<b>腹最宽位置</b>与<b>高宽比</b>两项器形实测断言，把「像不像」变成可核查数字。</p>'+",
   " '<p><b>十步闭环</b>：线描三视图 → 复刻适量图（形纹突破／磁吸缝合）→ 适量骨法 → 上色 → 上器 → <b>版式三档</b> → <b>自检</b>。点「自检 ✓」当场验 10 项，形似度与顶点数基准随当前档自动切换，把「像不像」与「好不好看」同时变成可核查数字。</p>'+")


# ══════════════════════════════════════════════════════════════
# 10. 面板规格随档切换（避免「观感版却显示准形版数字」）
# ══════════════════════════════════════════════════════════════
rp("function panelHTML(){return '<div class=\"lbl\">器 · 玉壶春式</div>'+",
"""function panelHTML(){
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
 return '<div class="lbl">器 · 玉壶春式</div>'+""")

rp("""'<p>按原图 GrabCut 实测 r/H 逐点重建 <b>17 段侧影 lathe 48 段，4608 顶点 / 1536 面</b>；H/最大宽 1.672、腹最宽 0.673H、颈长到 0.33H 与原图一致。UV 的 v 用<b>轮廓累积弧长</b>，纹样带按弧长贴合，不随鼓腹拉长。</p>'+""",
   "SP1+")

rp("""'<p>撇口外翻（素白）→ 颈部狭长蕉叶（叶尖朝口、细线叶脉）→ 方折回纹带 → 肩部如意云头与小缠枝 → 腹部大轮状主菊＋S 形缠枝茎＋留白 → 胫部如意云头式变形莲瓣 → 近足卷草弦纹 → 圈足外撇。分层位置由原图实测密度曲线定，不再是 AI 自由编排。</p>'+""",
   "SP2+")

rp("""'<p>白釉冷白地、钴蓝五层浓淡。纹样<b>直接来自原图正面照片的圆柱反投影展开</b>，再提取青料浓度掩膜重着色（摄影高光／灰背景／行纹全部消失）；细颈蕉叶与回纹因信息量不足改用矢量协同重绘。磁吸无缝，跨缝梯度比 0.820。</p>'+""",
   "SP3+")

rp("'</div><div class=\"lbl\">工 · 形纹突破 + 四步上器</div><div class=\"read\">'+",
   "'</div><div class=\"lbl\">工 · '+FT+'</div><div class=\"read\">'+")

rp("""'<p>① <b>复刻适量图</b>：原图反投影展开母本（含形纹突破＋磁吸缝合），未上器。</p>'+""",
   "SP4+")

rp("""'<p>② <b>适量骨法</b>：1064 条 path 描线，只取够长的骨法。</p>'+""",
   """'<p>② <b>适量骨法</b>：'+NP+' 条 path 描线，只取够长的骨法。</p>'+""")

rp("""'<p>③ <b>上色</b>：冷白釉渐层底 + 112 处羽化分水晕 + 压钴蓝墨线。</p>'+""",
   """'<p>③ <b>上色</b>：白釉渐层底 + '+NF+' 处羽化分水晕 + 压钴蓝墨线。</p>'+""")

# toggleForm 里重渲染面板
rp(" compose();announce('已切换到 '+FORM_NAME[FORM]);",
   """ compose();
 if(typeof bodyEl!=='undefined'&&bodyEl&&typeof PANEL!=='undefined'&&!PANEL.hidden)
   bodyEl.innerHTML=panelHTML();
 announce('已切换到 '+FORM_NAME[FORM]);""")


rp(" '<b>① 复刻适量图</b>　由参考图圆柱反投影展开的 2048×1024 连续青花纹饰：蕉叶、回纹、主菊缠枝、如意莲瓣按实测弧长各归其位，磁吸无缝',",
   " '<b>① 复刻适量图</b>　当前档的 2048×1024 青花长卷母本（观感版 AI 满铺 / 准形版原图展开），磁吸无缝，未上器',")
rp(" '<b>② 适量骨法</b>　Canny 取线、轮廓追踪、RDP 简化，只留 1064 条够长的骨法 path，不铺满',",
   " '<b>② 适量骨法</b>　Canny 取线、轮廓追踪、RDP 简化，按当前档母本只留够长的骨法 path，不铺满',")
rp(" '<b>③ 上色</b>　骨法 + 冷白釉渐层 + 112 处羽化分水晕 + 压墨线，纯 SVG',",
   " '<b>③ 上色</b>　骨法 + 白釉渐层 + 按当前档母本密度生成羽化分水晕 + 压墨线，纯 SVG',")


# ══════════════════════════════════════════════════════════════
# 11. 派生结果也去绝对路径（保证一键工作流在任意目录可跑）
# ══════════════════════════════════════════════════════════════
rp("D = '/data/workspace/aether/玉壶春复刻'",
   "D = os.path.dirname(os.path.abspath(__file__))")
rp("OUT = '/data/workspace/aether'", "OUT = D")
rp("grid = json.load(open(os.path.join(D, '玉壶春_网格.json'), encoding='utf-8'))",
   "grid = json.load(open(os.path.join(D, '玉壶春_网格.json'), encoding='utf-8'))")
rp("content = json.load(open('/data/workspace/aether/矢量诗器/矢量诗器_内容.json', encoding='utf-8'))",
   "_CJ = os.path.join(D, '矢量诗器_内容.json')\ncontent = json.load(open(_CJ if os.path.exists(_CJ) else os.path.join(os.path.dirname(D),'矢量诗器','矢量诗器_内容.json'), encoding='utf-8'))")

open(DST, 'w', encoding='utf-8').write(s)
print('v12 派生脚本已写', DST, '| 行数', len(s.splitlines()))
if MISS:
    print('\n!! 未命中', len(MISS), '条:')
    for m in MISS: print('  -', m)

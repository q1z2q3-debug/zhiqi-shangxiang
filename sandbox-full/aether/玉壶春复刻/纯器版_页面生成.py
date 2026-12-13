# -*- coding: utf-8 -*-
"""
纯器版：直接复刻成立体可转动，画面上一个字都不留。
线描三视图 → 复刻适量图 → 上色 → 上器；3D 旋转 + 三视同屏 + 八方位。
由 页面生成_派生.py 二次派生，不改原引擎。
"""
import os

BASE = '/data/workspace/aether/玉壶春复刻/页面生成_派生.py'
DST  = '/data/workspace/aether/玉壶春复刻/页面生成_纯器.py'
s = open(BASE, encoding='utf-8').read()

MISS=[]
def rp(old, new, cnt=1, strict=False):
    global s
    if old not in s:
        MISS.append(old[:90].replace('\n',' '))
        if strict: raise AssertionError('NOT FOUND: ' + old[:120])
        return
    s = s.replace(old, new, cnt)

def cut(a, b, new):
    global s
    i = s.index(a); j = s.index(b, i)
    s = s[:i] + new + s[j:]

# ══════════════════════════════════════════════════════════════
# 1. 成品底图＝无字净空的循环长卷（整器一张图，最「统一」）
# ══════════════════════════════════════════════════════════════
rp("   'fi': [b64f('成品_缠枝菊.jpg'), b64f('成品_缠枝菊.jpg')],",
   "   'fi': [b64f('母本_循环.jpg'), b64f('母本_循环.jpg')],")

# ══════════════════════════════════════════════════════════════
# 2. 字层彻底关闭：不加载、不上传、不叠加、不导出
# ══════════════════════════════════════════════════════════════
rp("    if(stage===0||stage===1)paint(null); else loadZi(paint);", "    paint(null);")
rp(" gl.uniform1f(U.uZiOn,(stage===0||stage===1)?0.0:1.0);", " gl.uniform1f(U.uZiOn,0.0);")

rp("""function exportSVG(){
  /* 成品态底图是位图，导出的矢量稿 = 同骨法的上色 SVG + 当前毛笔书法字层 */
  var base=dec((stage===2)?SRC.sk[book]:SRC.co[book]);
  var zi=dec(ziB64());
  var inner=zi.replace(/^[\\s\\S]*?<svg[^>]*>/,'').replace(/<\\/svg>\\s*$/,'');
  return base.replace('</svg>',inner+'</svg>');
}""",
"""function exportSVG(){
  /* 纯器版：画面无任何字，导出的是同骨法的矢量纹样稿 */
  return dec((stage===2)?SRC.sk[book]:SRC.co[book]);
}""")
rp(" announce((stage===0||stage===1)?'⓪① 是 AI 位图；已导出同骨法的矢量上色稿＋毛笔诗字':(stage===4?'④ 是位图上色；已导出同骨法的矢量上色稿＋毛笔诗字':'已导出当前矢量稿＋毛笔诗字'));}",
   " announce(stage>=3?'已导出矢量分水上色稿（纯纹样，无字）':'已导出当前矢量纹样稿（无字）');}")

# ══════════════════════════════════════════════════════════════
# 3. 工作流改名：线描三视图 → 复刻适量图 → 适量骨法 → 上色 → 上器
# ══════════════════════════════════════════════════════════════
cut('var STAGE_NOTE=[', '];',
"""var STAGE_NOTE=[
 '<b>⓪ 线描三视图</b>　AI 三视白描设定稿 + 素坯结构白模，三栏同屏先定撇口、细颈、溜肩、垂腹与圈足',
 '<b>① 复刻适量图</b>　由参考图重绘的 2048×1024 连续青花纹饰长卷：回纹、蕉叶、缠枝菊、如意莲瓣分层满铺，左右无缝循环',
 '<b>② 适量骨法</b>　Canny 取线、轮廓追踪、RDP 简化，只留 1900 条够长的骨法 path，不铺满',
 '<b>③ 上色</b>　同一套骨法 + 338 块矢量淡分水色块 + 压深钴蓝墨线，仍是纯 SVG',
 '<b>④ 上器</b>　长卷按弧长 UV 包覆，一图到底，无字无贴片'""")
rp("""STAGE=['⓪ 设计器','① 设计纹饰','② 矢量化','③ 上色','④ 上器成品'];""",
   """STAGE=['⓪ 线描三视图','① 复刻适量图','② 适量骨法','③ 上色','④ 上器成品'];""")

cut('function syncStage(){', 'function setStage(',
"""function syncStage(){var b=document.getElementById('bStage');
 var tag=stage===0?'线描':(stage===1?'AI 纹样':(stage===4?'整器':'矢量'));
 b.innerHTML=STAGE[stage]+' · <span class="v">'+tag+'</span>';
 b.className=stage===4?'btn on':'btn';
 var sn=document.getElementById('stageNote');if(sn)sn.innerHTML=STAGE_NOTE[stage];
 var sh=document.getElementById('sheet');
 if(stage===0){sh.style.display='block';
  document.getElementById('sheetImg').src='data:image/jpeg;base64,'+SRC.sheet[book];}
 else sh.style.display='none';}
""")
rp("""function setStage(s){stage=((s%5)+5)%5;syncStage();compose();
 announce(stage===4?'上器成品：全身纹饰 + 毛笔诗字':'切到'+STAGE[stage]);}""",
"""function setStage(s){stage=((s%5)+5)%5;syncStage();compose();
 /* ⓪ 自动进入三视同屏；离开 ⓪ 自动退回单视 3D 环绕 */
 if(stage===0&&!S.triview)toggleTri();
 else if(stage!==0&&S.triview)toggleTri();
 announce(stage===4?'上器成品：一整幅长卷包覆，纯器无字':'切到'+STAGE[stage]);}""")
rp("if(coOn){setStage(0);coT=setInterval(function(){setStage(stage+1);},2200);\n  announce('协同五态：设计器 → 设计纹饰 → 矢量化 → 上色 → 上器');}",
   "if(coOn){setStage(0);coT=setInterval(function(){setStage(stage+1);},2200);\n  announce('协同四步：线描三视图 → 复刻适量图 → 上色 → 上器');}")

# ══════════════════════════════════════════════════════════════
# 4. 面板：删掉全部诗句、章名、换书，改成纯工艺说明
# ══════════════════════════════════════════════════════════════
cut('function panelHTML(){', 'function refresh(){',
"""function panelHTML(){return '<div class="lbl">器 · 玉壶春式</div>'+
 '<div class="read">'+
 '<p>撇口外翻、细长颈、溜肩、垂腹最宽处偏下、近足内收、圈足外撇，整体如水滴。参考图不是梅瓶（梅瓶小口丰肩瘦胫），所以器形也按图重做。</p>'+
 '<p>20 段侧影 lathe 48 段，5760 顶点 / 1920 面。UV 的 v 改用<b>轮廓累积弧长</b>而非线性高度，鼓腹上的缠枝菊不被拉长，细颈蕉叶不被压扁。</p>'+
 '</div><div class="lbl">纹 · 青花缠枝菊</div><div class="read">'+
 '<p>口沿细回纹带 → 颈部狭长蕉叶（叶脉细线、叶尖朝口）→ 颈下方折回纹 → 肩部如意云头与小缠枝花 → 腹部大轮状菊花为中心、S 形缠枝茎满铺卷叶碎菊 → 胫部如意云头式变形莲瓣 → 近足卷草弦纹。</p>'+
 '<p>白釉冷白地、钴蓝五层浓淡、深料铁锈斑。整幅由 AI 重绘成平面展开长卷，<b>不是把照片贴上去</b>；左右 128px 渐变循环，接缝列差分 41.890 → 0.000。</p>'+
 '</div><div class="lbl">工 · 四步上器</div><div class="read">'+
 '<p>⓪ <b>线描三视图</b>：三视白描 + 素坯结构白模，三栏同屏定形。</p>'+
 '<p>① <b>复刻适量图</b>：AI 长卷母本铺满，未上器。</p>'+
 '<p>② <b>适量骨法</b>：1900 条 path 描线，只取够长的骨法。</p>'+
 '<p>③ <b>上色</b>：白釉渐层底 + 128 处羽化分水晕 + 压深钴蓝墨线。</p>'+
 '<p>④ <b>上器</b>：长卷按弧长 UV 包覆整器，一图到底，<b>无字、无贴片、无白衬、无净空圆晕</b>——器与纹是一个整体。</p>'+
 '</div><div class="src">当代数字转译，非馆藏复原、不作断代依据；参考图上的网站水印与编号未进入任何资产。画面上不出现任何文字。</div>'+
 '<details class="ver"><summary>版本 · 技术 · 边界</summary><div class="verb">'+
 '<p><b>复 / 兴</b>：复即学习——器形比例、纹样分层、青料浓淡逐项对照参考图；兴即创造——AI 重绘展开长卷、Canny 矢量描摹、弧长 UV、手写 toon shader、三视同屏与 360° 多视图。</p>'+
 '<p><b>好图从哪来</b>：__PROVIMG__</p>'+
 '<p><b>纯器</b>：本版按您的要求拿掉了全部诗词与书法字层，连题头、印文、章名都不留；字层纹理恒为空，导出 SVG 内 <code>&lt;use&gt;</code> 数为 0。画面上出现的每一个笔画都是纹样，不是字。</p>'+
 '<p><b>三维</b>：模型由参数化曲面生成，顶点/法线/UV 与 OBJ 同源；OBJ 由网格实时生成（带 vn/vt），可点「导出 OBJ」进 Blender。</p>'+
 '<p>__PROV__</p>'+
 '<p><b>多视图</b>：⓪ 态自动三栏同屏（正视／侧视／俯视），也可按 <b>T</b> 随时切换；视角条给八方位＋上俯下仰，<b>360 自转</b>与<b>复位</b>（R），拖拽环绕与滚轮缩放照旧。</p>'+
 '<p><b>可访问性</b>：游目默认暂停、Esc 退出、±15° 单指针替代、aria-live 播报、prefers-reduced-motion。</p>'+
 '</div></details>';}
""")

rp("""function refresh(){var B=BOOKS[book];
 document.getElementById('bookTag').textContent=B.tag;
 document.getElementById('bookTitle').textContent=B.title;
 document.getElementById('bookYr').textContent=B.yr;
 bodyEl.innerHTML=panelHTML();
 var lns=bodyEl.querySelectorAll('.ln');
 for(var i=0;i<lns.length;i++)lns[i].addEventListener('click',function(){goTo(+this.getAttribute('data-k'));});
 markCur(frontK());
 if(stage===0)document.getElementById('sheetImg').src='data:image/jpeg;base64,'+SRC.sheet[book];}""",
"""function refresh(){
 document.getElementById('bookTag').textContent='青 花 · 缠 枝 菊';
 document.getElementById('bookTitle').textContent='玉壶春式瓶 · 纹样复刻';
 document.getElementById('bookYr').textContent='线描三视图 → 适量图 → 上色 → 上器';
 bodyEl.innerHTML=panelHTML();
 markCur(frontK());
 if(stage===0)document.getElementById('sheetImg').src='data:image/jpeg;base64,'+SRC.sheet[book];}""")

rp("""function markCur(k){S.cur=k;var B=BOOKS[book];
 badge.innerHTML=B.marks[k]+' · '+B.names[k]+'<small>__BADGESUB__</small>';
 var lns=document.querySelectorAll('#body .ln');for(var i=0;i<lns.length;i++)lns[i].className=(i===k?'ln cur':'ln');
 announce(B.marks[k]+' · '+B.names[k]);}""",
"""function markCur(k){S.cur=k;
 badge.innerHTML='青花缠枝菊<small>__BADGESUB__</small>';
 announce('环绕视角 · 第 '+(k+1)+' 方位');}""")

rp(" b.innerHTML='游目演示 · <span class=\"v\">'+(S.gaze?'ON':'OFF')+'</span>';",
   " b.innerHTML='自动环绕 · <span class=\"v\">'+(S.gaze?'ON':'OFF')+'</span>';")

# ══════════════════════════════════════════════════════════════
# 5. 控件文案 / 去换书 / ⓪ 态三视时线描稿移到顶部居中
# ══════════════════════════════════════════════════════════════
rp('<button class="btn" id="bGaze">游目演示 · <span class="v">OFF</span></button>',
   '<button class="btn" id="bGaze">自动环绕 · <span class="v">OFF</span></button>')
rp('<button class="btn" id="bPrev">上一幅 ◀</button><button class="btn" id="bNext">下一幅 ▶</button>',
   '<button class="btn" id="bPrev">左绕 ◀</button><button class="btn" id="bNext">右绕 ▶</button>')
rp('<button class="btn" id="bFold">收起诗</button>', '<button class="btn" id="bFold">收起说明</button>')
rp('<div id="showWrap"><button id="showPanel">诗 · 展开 ▸</button></div>',
   '<div id="showWrap"><button id="showPanel">说明 · 展开 ▸</button></div>')
cut('<div id="hint">', '<div id="fallback"',
"""<div id="hint"><b>线描三视图 → 复刻适量图 → 上色 → 上器</b>：按 <b>V</b> 看五态，<b>C</b> 看逐层长出　/　
 <b>T</b> 三视同屏 · <b>R</b> 复位 · 视角条八方位与上下俯仰　/　
 拖拽环绕 · 滚轮/双击放大　/　<b>D</b> 昼夜 · <b>O</b> 描边 · <b>空格</b> 自转 · <b>P</b> 收起说明 · <b>Esc</b> 退出</div>
""")
rp(" else if(k==='b'&&bb)bb.click();", " else if(k==='b'){/* 纯器版无换书 */}")
rp("      '__BOOKBTN__': ('<button class=\"btn\" id=\"bBook\">换书 · <span class=\"v\">四支</span></button>'\n                      if is_mp else ''),",
   "      '__BOOKBTN__': '',")

# 三视时线描稿不隐藏 + 移到顶部居中，不遮三栏
rp(""" if(S.triview){
  triPrevHidden=PANEL.hidden;setPanel(true);
  triSheet=(document.getElementById('sheet').style.display!=='none');
  document.getElementById('sheet').style.display='none';
  S.gaze=false;S.spin=false;syncGaze();announce('三视图同屏：正视 / 侧视 / 俯视（已临时收起阅读面板）');
 }else{setPanel(triPrevHidden);if(triSheet)syncStage();announce('已退出三视图');}}""",
""" if(S.triview){
  triPrevHidden=PANEL.hidden;setPanel(true);
  document.body.classList.add('tri');
  S.gaze=false;S.spin=false;syncGaze();announce('线描三视图同屏：正视 / 侧视 / 俯视');
 }else{document.body.classList.remove('tri');setPanel(triPrevHidden);announce('已退出三视图，回到 3D 环绕');}}""")
rp(""" setPanel(triPrevHidden);if(triSheet)syncStage();}""",
   """ document.body.classList.remove('tri');setPanel(triPrevHidden);}""")
rp("#sheetClose{position:absolute;",
   """body.tri #sheet{width:min(280px,32vw);left:50%;transform:translateX(-50%);bottom:auto;top:104px}
body.tri #sheet .cap{font-size:9px}
#sheetClose{position:absolute;""")

# ══════════════════════════════════════════════════════════════
# ══════════════════════════════════════════════════════════════
# 5a. 彻底去诗词：BOOKS 换成纯占位、字层换空 SVG、注释同步
# ══════════════════════════════════════════════════════════════
rp("def b64f(p): return base64.b64encode",
   "EMPTY_SVG = base64.b64encode(b'<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1\" height=\"1\"/>').decode('ascii')\ndef b64f(p): return base64.b64encode")

rp("BOOKS = {'meiping': [content['maoshi'], SIZHI], 'xiaozun': [content['changfa']]}",
"""BOOKS = {'meiping': [
  {'marks':['方位一','方位二','方位三','方位四'],'names':['','','',''],
   'lines':[[''],[''],[''],['']],'note':'纯器版：不载诗词。'},
  {'marks':['方位一','方位二','方位三','方位四'],'names':['','','',''],
   'lines':[[''],[''],[''],['']],'note':'纯器版：不载诗词。'}],
 'xiaozun': [{'marks':['0','1','2','3','4','5','6'],'names':['']*7,
              'lines':[['']]*7,'note':''}]}""")
rp("   'zi': [b64f('书法字_毛诗.svg'), b64f('书法字_四支.svg')],\n   'ziLight': b64f('书法字_毛诗.svg'),",
   "   'zi': [EMPTY_SVG, EMPTY_SVG],\n   'ziLight': EMPTY_SVG,")
rp("/* ---------- 书法字层 ----------\n   页面上每一个「书写出来的字」都出自诗词正文（仅汉字，无标点）。\n   字形由 Ma Shan Zheng 毛笔楷书轮廓提取为 SVG path，页面不依赖运行时字体。\n   章名、题头、朱印、铭文、独立题句全部删除。 */",
   "/* ---------- 字层：纯器版恒空 ----------\n   画面上不出现任何文字；字层纹理为 1×1 空 SVG，保留接口仅为兼容引擎。 */")
rp("④ 成品底图 + 毛笔诗字（字层独立纹理，仅在器腹）。", "④ 成品底图，字层恒空。")
rp(" '<b>③ 上色</b>　同一套骨法 + 338 块矢量淡分水色块 + 压深钴蓝墨线，仍是纯 SVG',",
   " '<b>③ 上色</b>　骨法 + 白釉渐层 + 128 处羽化分水晕 + 压墨线，纯 SVG',")
rp("'<p>③ <b>上色</b>：同骨法 + 338 块矢量淡分水 + 压墨线。</p>'+",
   "'<p>③ <b>上色</b>：白釉渐层底 + 128 处羽化分水晕 + 压深钴蓝墨线。</p>'+")

# 5b. 相机：整器避开左上控件条（口沿回纹与蕉叶必须完整露出）
# ══════════════════════════════════════════════════════════════
rp("var DEF_R=IS_MP?7.8:7.2;", "var DEF_R=IS_MP?9.0:7.2;")
rp("var V=look(eye,[0,-0.30,0],up||[0,1,0]);", "var V=look(eye,[0,-0.05,0],up||[0,1,0]);")
rp("paint(vv[k][0],vv[k][1],ww/ch,S.radius*2.10,", "paint(vv[k][0],vv[k][1],ww/ch,S.radius*1.75,")

# ══════════════════════════════════════════════════════════════
# 6. make 参数：纯器标题与文案
# ══════════════════════════════════════════════════════════════
a = s.index("make('玉壶春复刻·青花缠枝菊'")
s = s[:a] + """make('玉壶春·纯器三视3D', 'meiping', True,
 '玉壶春式瓶 · 青花缠枝菊（纯器 3D）',
 '线描三视图 → 复刻适量图 → 上色 → 上器　｜　3D 可旋转 · 三视同屏 · 全器无字',
 '青花缠枝菊', '玉壶春式 · 复刻', '缠 枝 满 器',
 '纯器版：画面上不出现任何诗词、题头、印文或章名。参考图的网站水印与编号未进入任何资产；当代数字转译，非馆藏复原、不作断代依据。',
 '由参考图重绘的 2048×1024 连续青花长卷，去水印、裁 UV、左右 128px 循环（列差分 41.890 → 0）。纯器版直接以这张无字长卷包覆整器，不题字、不做字周净空、不铺白衬，器与纹一体。矢量描摹与上色稿从同一张母本描出。',
 '玉壶春_青花缠枝菊_矢量纹样.svg', '玉壶春瓶_模型.obj',
 '已载入纯器版：全器无字，一整幅长卷包覆；⓪ 态自动进线描三视同屏，按 V 看五态、按 T 切三视、按 R 复位，可直接拖拽 3D 环绕。',
 '三渲二青花玉壶春式瓶，纯器无字，可拖拽 360° 环绕并切换三视图同屏')
"""
open(DST, 'w', encoding='utf-8').write(s)
print('纯器版派生脚本已写', DST, '| 行数', len(s.splitlines()))
if MISS:
 print('\n!! 未命中替换', len(MISS), '条:')
 for m in MISS: print('  -', m)

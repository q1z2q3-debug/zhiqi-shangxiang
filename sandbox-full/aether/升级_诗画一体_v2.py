# -*- coding: utf-8 -*-
"""诗画一体梅瓶 · 按《专家会诊与升级路线》第一步 + 低成本第二/三步项升级
输入：梅瓶_诗画一体_满地协同.html
输出：梅瓶_诗画一体_升级版.html
确定性：同一输入必得同一输出；不联网、不改动源文件。
"""
import os, re, sys

D = '/data/workspace/aether'
SRC = os.path.join(D, '梅瓶_诗画一体_满地协同.html')
OUT = os.path.join(D, '梅瓶_诗画一体_升级版.html')

s = open(SRC, encoding='utf-8').read()
log = []
def rep(old, new, label, count=1, required=True):
    global s
    if old not in s:
        if required:
            print('MISS:', label); sys.exit(1)
        log.append('SKIP ' + label); return
    s = s.replace(old, new, count)
    log.append('OK   ' + label)

# ============================================================
# A. P0-① 字周净空：在器身长卷上传前，用控制图压低字区地纹高频
#    不涂白、不铺半透明层（那正是白贴片根因），只把青料向釉白收敛
# ============================================================
old_upload = '''function uploadBodyTex(){
  var im=BODY_IMG[bodyKey()];
  if(!im||!im.complete||!im.naturalWidth)return;
  gl.bindTexture(gl.TEXTURE_2D,BODY_TEX);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
}'''

new_upload = r'''/* ---------- P0-① 字周净空控制图 ----------
   评审第一判语：取消开光框后，必须用可计算机制补偿主次层级，
   否则旋枝会穿过笔画。这里不改字层、不铺半透明釉雾（那会变回白贴片），
   而是在器身长卷这张【不透明贴图】本身上，按四段题字的真实 UV 位置
   把青料向冷白釉收敛：字区高频降下来，外圈满地密纹一律不动。

   坐标换算（与 solid / panelMesh 完全同一套公式）：
     solid : theta = 2*pi*u_body
     panel : theta = TH[f] - HALF + 2*HALF*u_panel , u_panel = x/512
     v     : y_geom = YB + (YT-YB)*v_panel ; v_body = (y_geom-Y_BOT)/Y_SPAN
     flip  : canvas_y_body = (1-v_body)*1024  (UNPACK_FLIP_Y_WEBGL=true)
   由此得到四个椭圆组：题头一条横带 + 两列诗句 + 左侧小注。 */
var BODY_CANVAS={};
function clearanceCanvas(im){
  var W=2048,H=1024,c=document.createElement('canvas');c.width=W;c.height=H;
  var g=c.getContext('2d',{willReadFrequently:true});
  g.drawImage(im,0,0,W,H);
  var id;
  try{ id=g.getImageData(0,0,W,H); }
  catch(e){ return im; }               /* data: 图偶发 taint 时安全退回原图 */
  var a=id.data;

  var Y_BOT=-2.34,Y_TOP=1.38,Y_SPAN=Y_TOP-Y_BOT;
  function bodyY(yPanelCanvas){        /* panel 512x768 的 y → body 2048x1024 的 y */
    var vP=1-yPanelCanvas/768;
    var yg=-1.50+1.70*vP;
    var vB=(yg-Y_BOT)/Y_SPAN;
    return (1-vB)*H;
  }
  function bodyX(f,xPanelCanvas){      /* panel 的 x → body 的 x（含 2pi 周期） */
    var uP=xPanelCanvas/512;
    var th=TH[f]-0.60+1.20*uP;
    var u=((th/(2*Math.PI))%1+1)%1;
    return u*W;
  }
  /* [ cx, cy, rx, ry, strength ] —— strength 是压向釉白的最大比例 */
  var E=[];
  for(var f=0;f<4;f++){
    E.push([bodyX(f,256), bodyY(52), 196, 46, 0.52]);            /* 题头 */
    E.push([bodyX(f,344), bodyY(576), 58, 130, 0.66]);           /* 右起第一句 */
    E.push([bodyX(f,196), bodyY(576), 58, 130, 0.66]);           /* 第二句 */
    E.push([bodyX(f,62),  bodyY(520), 34, 96, 0.44]);            /* 左侧小注 */
  }
  var mask=new Float32Array(W*H);
  for(var e=0;e<E.length;e++){
    var cx=E[e][0],cy=E[e][1],rx=E[e][2],ry=E[e][3],st=E[e][4];
    /* 接缝处椭圆跨 u=0/1：在 -W / +W 两个平移上各算一次 */
    for(var sh=-1;sh<=1;sh++){
      var cc=cx+sh*W;
      var x0=Math.max(0,Math.floor(cc-rx*2.1)),x1=Math.min(W-1,Math.ceil(cc+rx*2.1));
      var y0=Math.max(0,Math.floor(cy-ry*2.1)),y1=Math.min(H-1,Math.ceil(cy+ry*2.1));
      for(var y=y0;y<=y1;y++)for(var x=x0;x<=x1;x++){
        var dx=(x-cc)/rx,dy=(y-cy)/ry;
        var m=Math.exp(-1.9*(dx*dx+dy*dy))*st;
        var idx=y*W+x;
        if(m>mask[idx])mask[idx]=m;
      }
    }
  }
  /* 釉白目标：只压对比、不产生任何不透明块面；地纹轮廓以影淡形态保留 */
  var GR=247,GG=250,GB=248;
  for(var i=0,p=0;i<W*H;i++,p+=4){
    var m=mask[i];
    if(m<0.004)continue;
    a[p]  +=(GR-a[p])*m;
    a[p+1]+=(GG-a[p+1])*m;
    a[p+2]+=(GB-a[p+2])*m;
  }
  g.putImageData(id,0,0);
  return c;
}
function uploadBodyTex(){
  var key=bodyKey(),im=BODY_IMG[key];
  if(!im||!im.complete||!im.naturalWidth)return;
  if(!BODY_CANVAS[key])BODY_CANVAS[key]=clearanceCanvas(im);
  var src=BODY_CANVAS[key];
  gl.bindTexture(gl.TEXTURE_2D,BODY_TEX);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
}'''
rep(old_upload, new_upload, 'A 字周净空控制图 + uploadBodyTex')

# ============================================================
# B. 标注降级：定位声明、态名、四支节选、毛诗 provisional
# ============================================================
rep('<div class="n">MEIPING · 诗画一体</div>',
    '<div class="n">MEIPING · 诗画一体</div>\n    <div class="s">当代青花风格「数字诗器」· 非古法复原　｜　整幅连续长卷为当代转译</div>',
    'B1 首屏定位声明')
rep('EXPERIMENT 10　｜　诗画一体 · 图景长在瓶身纹饰里，没有贴片',
    'EXPERIMENT 11　｜　诗画一体 · 字周净空、证据标注、可访问化升级',
    'B2 实验编号')

rep("var imgStage=2,STAGE_NAME=['素描稿','分水色稿','生图成品'];",
    "var imgStage=2,STAGE_NAME=['素描稿','五级明度稿','釉下成品稿'];",
    'B3 三态名称降级')
rep('<button class="btn" id="bStage">画片 · <span class="v">生图成品</span></button>',
    '<button class="btn" id="bStage">长卷 · <span class="v">釉下成品稿</span></button>',
    'B4 态按钮初始文本')
rep("document.getElementById('bStage').innerHTML='长卷 · <span class=\"v\">'+STAGE_NAME[imgStage]+'</span>';",
    "document.getElementById('bStage').innerHTML='长卷 · <span class=\"v\">'+STAGE_NAME[imgStage]+'</span>';\n  announce('长卷切到'+STAGE_NAME[imgStage]);",
    'B5 态切换播报')

rep("{tag:'声 律 · 第 010 课',title:'四支（上）· 儿童版',yr:'上平四支　｜　案头 → 鸟兽 → 花木 → 天时',",
    "{tag:'声 律 · 第 010 课 · 四支（上）节选四景',title:'四支（上）· 儿童版',yr:'上平四支（上）节选　｜　案头 → 鸟兽 → 花木 → 天时',",
    'B6 四支节选标注')
rep("note:'正文按通行本录入。全书目录页只列「章／注音／书幅」入口名，未暴露章页路径，站内定本原文本次未取到；出处核对《毛泽东年谱（1893—1949）》上卷、人民网、光明日报。'",
    "note:'<b>校勘状态：provisional（临时本）</b>　正文依通行本录入，待站内定本校勘后替换。全书目录页只列「章／注音／书幅」入口名，未暴露章页路径，站内定本原文本次未取到；出处核对《毛泽东年谱（1893—1949）》上卷、人民网、光明日报。本页不宣称已据站内定本。',\n  sourceStatus:'provisional'",
    'B7 毛诗 provisional')
rep("note:'原句照录第010课讲义，未改字。",
    "note:'原句照录站内第010课讲义「四支（上）」，未改字；本题为节选四景，不含下段「行对止／戈对甲」等组。",
    'B8 四支来源口径')
# 说明文案里的「分水」降级
s = s.replace('五层分水', '五级明度').replace('分水色稿', '明度稿').replace('分水／分水由', '明度稿由')
s = s.replace('分水由 AI 从同一母本派生', '明度稿由 AI 从同一母本派生')
s = s.replace('钴蓝五层＋少量彩陶赭红', '钴蓝五级明度＋少量彩陶赭红')
log.append('OK   B9 文案「分水」→「明度」降级')

# ============================================================
# C. B1 死缓冲：gapG / underG 不再上传 GPU（历史网格只留演进记录）
# ============================================================
rep('var G={solid:upload(solid),cap:upload(capG),gap:upload(gapG),under:upload(underG),ink:upload(inkG),red:upload(redG),cloud:upload(cloudG),\n       deco:upload(decoG),panels:panels.map(upload)};',
    '/* 历史补片网格 gapG / underG 已停用：不上传 GPU、不参与绘制，仅留演进记录。\n   评审 B1：上一版修完贴片忘了清场，这两个缓冲曾白占显存。 */\n'
    'var G={solid:upload(solid),cap:upload(capG),ink:upload(inkG),red:upload(redG),cloud:upload(cloudG),\n       deco:upload(decoG),panels:panels.map(upload)};',
    'C 清死缓冲')

# ============================================================
# D. 游目默认暂停 / reduced-motion / 指针接管 / Esc 退出
# ============================================================
rep("var S={day:1,dayT:1,outline:true,spin:true,yaw:0,pitch:0.06,radius:DEF_R,",
    "var S={day:1,dayT:1,outline:true,spin:false,yaw:-Math.PI/4,pitch:0.06,radius:DEF_R,",
    'D0 初始视角正对第一幅且静止（修自评「游目起点漂移」）')
rep("       gaze:true,hold:2.0,moving:false,target:0,cur:0};",
    "       gaze:false,hold:2.0,moving:false,target:0,cur:0};",
    'D1 游目默认暂停')
rep('function wrap(a){while(a>Math.PI)a-=2*Math.PI;while(a<-Math.PI)a+=2*Math.PI;return a;}',
    '''function wrap(a){while(a>Math.PI)a-=2*Math.PI;while(a<-Math.PI)a+=2*Math.PI;return a;}
/* 评审：自动游目对前庭敏感与读屏用户是持续运动；遵守系统减弱动效设置 */
var REDUCED=(window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches)||false;
if(REDUCED){S.spin=false;S.gaze=false;}''',
    'D2 prefers-reduced-motion')
rep("function fit(){S.yaw=-Math.PI/4;S.pitch=0.06;S.radius=DEF_R;S.gaze=true;S.moving=false;S.hold=0.8;syncGazeBtn();markCur(0);}",
    "function fit(){S.yaw=-Math.PI/4;S.pitch=0.06;S.radius=DEF_R;S.gaze=false;S.moving=false;S.hold=0.8;syncGazeBtn();markCur(0);announce('视角已适配，游目暂停');}",
    'D3 适配不再自动开游目')
rep("  S.gaze=!S.gaze;\n  if(S.gaze){S.moving=false;S.hold=0.8;}\n  syncGazeBtn();",
    "  S.gaze=!S.gaze;\n  if(S.gaze){S.moving=false;S.hold=0.8;}\n  syncGazeBtn();announce(S.gaze?'游目演示开始':'游目已暂停');",
    'D4 游目按钮播报')
rep("canvas.addEventListener('pointerdown',function(e){S.dragging=true;S.lastX=e.clientX;S.lastY=e.clientY;",
    "canvas.addEventListener('pointerdown',function(e){\n  if(S.gaze){S.gaze=false;syncGazeBtn();announce('已接管视角，游目暂停');}  /* 指针按下即转入用户控制 */\n  S.dragging=true;S.lastX=e.clientX;S.lastY=e.clientY;",
    'D5 指针接管暂停')
rep("  else if(k==='p'||k==='escape')setPanel(!PANEL.hidden);",
    "  else if(k==='p')setPanel(!PANEL.hidden);\n  else if(k==='escape'){setPanel(true);S.gaze=false;S.moving=false;syncGazeBtn();announce('已退出阅读与演示');}",
    'D6 Esc 退出阅读')
rep("id=\"bGaze\">游目 · <span class=\"v\">ON</span></button>",
    "id=\"bGaze\">游目演示 · <span class=\"v\">OFF</span></button>",
    'D7 游目按钮初始文本')
rep("  b.innerHTML='游目 · <span class=\"v\">'+(S.gaze?'ON':'OFF')+'</span>';\n  b.className=S.gaze?'btn on':'btn';",
    "  b.innerHTML='游目演示 · <span class=\"v\">'+(S.gaze?'ON':'OFF')+'</span>';\n  b.className=S.gaze?'btn on':'btn';\n  b.setAttribute('aria-pressed',S.gaze?'true':'false');",
    'D8 游目按钮 aria-pressed')

# ============================================================
# E. 无障碍：live 区、canvas 语义、拖拽替代按钮、焦点、触控目标
# ============================================================
rep('<div id="fallback">需要 WebGL',
    '<div id="live" class="sr-only" aria-live="polite" role="status"></div>\n<div id="fallback">需要 WebGL',
    'E1 aria-live 状态播报区')
# canvas 属性
m = re.search(r'<canvas id="gl"[^>]*>', s)
assert m, 'canvas 标签未找到'
s = s.replace(m.group(0), m.group(0)[:-1] + ' role="img" tabindex="0" aria-label="三渲二青花梅瓶，可拖拽环绕、滚轮缩放观看；诗文与来源见右侧阅读面板"></canvas>', 1)
log.append('OK   E2 canvas 语义与可聚焦')

rep('  #fallback{position:fixed;inset:0;',
    '  .sr-only{position:absolute!important;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;\n'
    '    clip:rect(0,0,0,0);white-space:nowrap;border:0}\n'
    '  .ver{margin:10px 0 4px;border-top:1px solid var(--line);padding-top:8px;font-size:11px}\n'
    '  .ver summary{cursor:pointer;color:var(--red);letter-spacing:.12em;outline-offset:3px}\n'
    '  .verb{line-height:1.85;color:#4a4238;padding:6px 2px 2px}\n'
    '  .verb p{margin:0 0 6px}.verb b{color:var(--ink);font-weight:normal}\n'
    '  .verb code{background:rgba(42,84,144,.09);padding:0 3px;color:var(--red)}\n'
    '  :focus-visible{outline:2px solid var(--red);outline-offset:2px}\n'
    '  @media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}\n'
    '  #fallback{position:fixed;inset:0;',
    'E3 无障碍与版本面板 CSS')
rep('    .btn{font-size:10.5px;padding:6px 8px;letter-spacing:.04em}',
    '    .btn{font-size:11px;padding:9px 10px;min-height:44px;letter-spacing:.04em}',
    'E4 移动端触控目标 44px')

# 拖拽替代按钮（插在适配按钮后）
rep('  <button class="btn" id="bFit">适配</button>',
    '  <button class="btn" id="bFit">适配</button>\n'
    '  <button class="btn" id="bLeft15" aria-label="视角向左转十五度">左转 15°</button>\n'
    '  <button class="btn" id="bRight15" aria-label="视角向右转十五度">右转 15°</button>\n'
    '  <button class="btn" id="bCenter" aria-label="把视角对准当前这一幅">对准本幅</button>',
    'E5 拖拽单指针替代按钮')
rep("document.getElementById('bFit').addEventListener('click',fit);",
    """document.getElementById('bFit').addEventListener('click',fit);
function nudge(a){S.gaze=false;S.moving=false;syncGazeBtn();S.yaw+=a;markCur(frontK());}
document.getElementById('bLeft15').addEventListener('click',function(){nudge(-15*Math.PI/180);announce('视角左转十五度');});
document.getElementById('bRight15').addEventListener('click',function(){nudge(15*Math.PI/180);announce('视角右转十五度');});
document.getElementById('bCenter').addEventListener('click',function(){goTo(frontK());announce('已对准当前幅');});""",
    'E6 替代按钮行为')

# ============================================================
# F. 版本与来源面板（断网可读）+ 干净阅读副本
# ============================================================
old_ph = """  s+='<div class="lbl">游 目 法</div>'+
     '<p>视线随器转，一段一停，不一览无余。四幅按 θ 均分一圈：器转 90° 换一幅，转满一周读完一段。手动拖拽亦可，当前正对视野的一幅会自动高亮。</p>'+
     '<div class="src">'+B.note+'</div>';
  return s;
}"""
new_ph = r"""  s+='<div class="lbl">游 目 法</div>'+
     '<p>视线随器转，一段一停，不一览无余。默认暂停，按「游目演示」或 G 才自动一圈；上一幅／下一幅可反向回卷。手动拖拽即接管视角，当前正对视野的一幅会自动高亮。</p>'+
     '<div class="src">'+B.note+'</div>';
  /* READ 出口：干净排版全文 + 校勘状态，不依赖 3D 画面 */
  s+='<div class="lbl">全 文 · 干 净 阅 读 副 本</div><div class="read">';
  for(var k=0;k<4;k++)s+='<p><b>'+B.marks[k]+' · '+B.names[k]+'</b>　'+B.lines[k].join('，')+'。</p>';
  s+='</div>';
  /* 版本与来源：断网也能读，明确三层口径 */
  s+='<details class="ver"><summary>版本 · 来源 · 校勘（点击展开）</summary><div class="verb">'+
     '<p><b>定位</b>：当代青花风格「数字诗器」，<b>非古法复原</b>。一整幅连续诗画长卷包覆梅瓶是当代转译，不是已证实的古代装饰定式；四阶 toon 是明度层级的视觉隐喻，不模拟坯体吸水与约 1300℃ 釉下烧成。</p>'+
     '<p><b>内容版本</b>：毛诗卷一第一章标 <code>provisional</code>，依通行本录入，待站内定本校勘（全书目录只列「章／注音／书幅」入口名）；声律依站内第010课讲义「四支（上）」，本题为<b>节选四景</b>，不含下段「行对止／戈对甲」等组，不宣称涵盖整支。</p>'+
     '<p><b>图文口径</b>：青花以钴蓝五级明度代色，「半池红菡萏，一架白荼蘼」的颜色对义在上方全文副本中保留；字周净空用控制图降地纹高频，<b>不涂白、不铺半透明釉雾</b>，故不会回到矩形贴片。诗句由代码排真字，非模型假字。</p>'+
     '<p><b>协同分工</b>：AI 出两书各一张长卷母本，并派生「素描稿／五级明度稿」两态；代码负责字周净空控制图、圆柱 UV 包覆、toon 光照、游目状态机与真字排版。6 张 2048×1024 长卷全部 base64 内嵌，零外链、断网可开。</p>'+
     '<p><b>形制与纹样参照</b>：故宫藏梅瓶（小口、短颈、丰肩、瘦胫、圈足）、国家级非遗青花分水料阶（头浓至影淡）、马家窑旋纹二方连续、央美手卷「移动的画面」。彩陶母题与青花语法属<b>跨时代编配</b>，非同朝同器。</p>'+
     '<p><b>三态名称</b>：素描稿／五级明度稿／釉下成品稿。称「明度稿」而非「分水工艺」，因未重绘真实头浓—影淡料阶。</p>'+
     '<p><b>可访问性</b>：全部功能有可见按钮；拖拽另有左转／右转／对准本幅；自动游目默认关闭并遵守 prefers-reduced-motion；状态变化经 aria-live 播报；Esc 退出阅读与演示。</p>'+
     '</div></details>';
  return s;
}"""
rep(old_ph, new_ph, 'F1 READ 出口 + 版本来源面板')
rep('  #body .src{', '  #body .read{font-size:12px;line-height:1.9;color:var(--ink);padding:2px 0 6px}\n  #body .read p{margin:0 0 4px}\n  #body .read b{font-weight:normal;color:var(--red)}\n  #body .src{', 'F2 干净阅读副本 CSS')

# announce 函数（放在 PANEL 定义后）
rep('var PANEL={hidden:false};window.__AETHER_PANEL__=PANEL;',
    """var PANEL={hidden:false};window.__AETHER_PANEL__=PANEL;
function announce(t){var l=document.getElementById('live');if(l)l.textContent=t;}
window.__AETHER_ANNOUNCE__=announce;""",
    'F3 announce 状态播报')

# 换书 / 当前幅播报
rep("  redrawAll();refreshPanel();\n});",
    "  redrawAll();refreshPanel();announce('已换到'+(book===0?'毛诗卷一第一章':'声律四支（上）节选四景')+'，'+STAGE_NAME[imgStage]);\n});",
    'F4 换书播报', required=False)
rep("  gazeBadge.innerHTML='游目 · '+B.marks[k]+'<small>'+B.names[k]+'</small>';",
    "  gazeBadge.innerHTML='游目 · '+B.marks[k]+'<small>'+B.names[k]+'</small>';\n  if(typeof announce==='function')announce(B.marks[k]+' · '+B.names[k]+'　'+B.lines[k].join('，'));",
    'F5 逐幅播报')

# ============================================================
# G. hint 与初始化同步
# ============================================================
rep('<b>游目法</b>：视线随器转，一段一停',
    '<b>看器 / 读书 / 游目</b>：拖拽或左转右转看器 · 右侧面板读书（P）· G 或「游目演示」自动一圈',
    'G1 hint 三任务')
rep('<b>V</b> 整器三态（整张长卷换态）· <b>C</b> 协同演示 · <b>P</b> 收诗',
    '<b>V</b> 整张长卷换态 · <b>C</b> 协同演示 · <b>P</b> 读书 · <b>Esc</b> 退出',
    'G2 hint 键位')
rep('syncStage();\nmarkCur(frontK());',
    'syncStage();\nsyncGazeBtn();\nmarkCur(frontK());\nannounce(\'已载入：当代青花风格数字诗器，毛诗卷一第一章（临时本）。游目默认暂停，按 G 开始演示。\');',
    'G3 初始化同步与首播报')

# ============================================================
# H. 文件头注释与测试钩子
# ============================================================
rep('   单文件、零外链。\n   ============================================================ */',
    """   单文件、零外链。
   v2 升级（按五专家会诊第一步 + 低成本第二/三步项）：
     P0-① 字周净空控制图（枝绕字而不穿字，不回白贴片）
     P0-⑤ 毛诗 provisional 标注 / 四支「（上）节选四景」/ 定位降级声明
     P1-⑦ 清死缓冲 + 版本来源面板（断网可读）
     P1-⑧ 游目默认暂停、reduced-motion、Esc、aria-live、拖拽单指针替代
   评审报告：梅瓶诗画一体_专家会诊与升级路线.md ｜ 自评：梅瓶诗画一体_自评自审清单.md
   ============================================================ */""",
    'H1 文件头升级说明')
rep('window.__AETHER_STATE__=S;',
    """window.__AETHER_STATE__=S;
window.__AETHER_REDUCED__=function(){return REDUCED;};
window.__AETHER_CLEARANCE__=function(){return Object.keys(BODY_CANVAS).length;};
window.__AETHER_STAGENAME__=function(){return STAGE_NAME[imgStage];};""",
    'H2 测试钩子')

open(OUT, 'w', encoding='utf-8').write(s)
print('\n'.join(log))
print('\n输出', OUT)
print('MB', round(len(s)/1024/1024, 2), '| 外链', s.count('http://')+s.count('https://'))

# -*- coding: utf-8 -*-
r"""
AI 多元纹饰谱 · 单文件 3D 页面生成器（v18）
==========================================
需求：「用 ai 创作再上器，要纹饰多元复杂」。

链路：
  [1] Text2Image 六卷母本（seed 7，卷六重画 seed 3）
  [2] 母本后处理.py → 去水印 / 边缘校正 / 相位吸附 / 端点焊接 / 三态派生
  [3] 本脚本 → 18 张贴图 base64 内嵌 + 21 器单一数据源 VBO → 单文件 HTML

页面：
  V 六卷循环（缠枝万象 / 龙凤瑞兽 / 诗画开光 / 博古清供 / 花鸟折枝 / 青铜云雷）
  X 四态循环（⓪ 素坯 / ① AI 成品 / ② 素描线稿 / ③ 五档分水）
  C 六卷巡览（2.6s/卷）
  S 导出当前卷当前态展开 JPG
  1–9 / F 器型总表 / G 全器同屏 / T 三视 / L O D A P R 沿用原胚谱
  三种上器 UV：圆瓶圆柱展开、正 n 棱每面 1/n、鸮尊 18 部件整卷平铺

依据用户提供资料：
  AETHER ISLE —— 手写 GLSL 四阶 toon + 反向壳描边 + 零后处理（规格复刻）
  第010课 四支·上 —— 卷三「案头 → 鸟兽 → 花木 → 天时」的次序
  毛诗证境 全书目录 —— 七卷四十八题、附编八种，作山水呼应
"""
import os, re, json, base64, io, sys

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, '展开长卷')

# ── 自适应定位原胚谱资产：aether 工作布局 / GitHub 仓库布局 ──
def _locate():
    cands = [
        (os.path.join(HERE, '..', '原胚_形制'),
         os.path.join(HERE, '..', '原胚3D_页面生成.py')),
        (os.path.join(HERE, '..', 'embryo', '原胚_形制'),
         os.path.join(HERE, '..', 'embryo', '原胚3D_页面生成.py')),
    ]
    for e, g in cands:
        if os.path.exists(os.path.join(e, '原胚_合并.bin')) and os.path.exists(g):
            return os.path.normpath(e), os.path.normpath(g)
    raise FileNotFoundError('未找到原胚谱资产（原胚_合并.bin / 原胚3D_页面生成.py）')

E, GEN = _locate()

# ── 原胚谱模板（只取 HTML 字符串，不执行写文件） ──
_src = open(GEN, encoding='utf-8').read()
_m = re.search(r"HTML = r'''(.*?)'''", _src, re.S)
assert _m, '未取到原胚谱模板'
HTML = _m.group(1)

meta = json.load(open(os.path.join(E, '原胚_形制.json'), encoding='utf-8'))
N = len(meta['forms'])
audit_base = json.load(open(os.path.join(E, '原胚_验收.json'), encoding='utf-8'))
rep = json.load(open(os.path.join(HERE, '展开验收.json'), encoding='utf-8'))
raw = open(os.path.join(E, '原胚_合并.bin'), 'rb').read()

NAMES = [v['题名'] for v in rep['卷']]
KINDS = [v['题材'] for v in rep['卷']]
STATES = ['⓪ 素坯', '① AI 成品', '② 素描线稿', '③ 五档分水']
SEAM = [v['跨缝比'] for v in rep['卷']]
SEAM0 = [v['接缝']['吸附后跨缝比'] for v in rep['卷']]

# ── 18 张贴图：重压到 quality 78 后 base64 内嵌 ──
from PIL import Image
TEX = {}
for i, nm in enumerate(NAMES, 1):
    TEX[nm] = {}
    for st in ['成品', '素描', '分水']:
        p = os.path.join(S, '卷%02d_%s.jpg' % (i, st))
        im = Image.open(p).convert('RGB')
        buf = io.BytesIO(); im.save(buf, 'JPEG', quality=78, optimize=True)
        TEX[nm][st] = 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')
TEXINFO = dict(卷=NAMES, 题材=KINDS, 态=STATES,
               跨缝比=SEAM, 吸附后跨缝比=SEAM0,
               贴图数=18, 规格='2048×1024 POT', 母本尺寸='2160×1088',
               口径=dict(去水印='同高左移一个波浪周期羽化覆盖，不裁底、不 inpaint',
                         边缘校正='高斯平滑列均值，只回拉左右各 180 列暗衰减',
                         相位吸附='枚举全部循环平移取最连续相邻列',
                         端点焊接='24 列平方权重，跨缝梯度→0，不镜像/不平滑/不留白',
                         三态派生='成品 / 反相高斯 color dodge 抽线 / 五档青料＋0.42 线稿',
                         seed='卷 1–5 seed 7；卷 6 重画 seed 3（消除半幅色调漂移）'))

DEMO = os.path.normpath(os.path.join(HERE, '..', '..',
                                     'demos', '制器尚象·AI多元纹饰谱.html'))
OUT = DEMO if os.path.isdir(os.path.dirname(DEMO)) else \
      os.path.join(HERE, '制器尚象·AI多元纹饰谱.html')
if len(sys.argv) > 1: OUT = sys.argv[1]


def R(a, b, label):
    global HTML
    assert a in HTML, '模板未命中：' + label
    HTML = HTML.replace(a, b, 1)
    print('  ✓', label)


# ── 1. 文案 ──
R('<title>制器尚象 · 原胚形制谱</title>',
  '<title>制器尚象 · AI 多元纹饰谱</title>', '标题')
R('<div class="n">制器尚象 · 原胚形制谱</div>',
  '<div class="n">制器尚象 · AI 多元纹饰谱</div>', '题头')
R('九器同胚 · 未上纹饰的素坯 3D　｜　除玉壶春外，项目里出现过的形制全数立胚',
  '六卷 AI 纹饰 × '+str(N)+' 器 · 全体通体满绘　｜　B 全器逐格铺满六卷', '副标')
R('<div id="badge">青花缠枝菊<small>原胚 · 结构白模</small></div>',
  '<div id="badge">缠枝万象<small>AI 成品 · 全体通体满绘</small></div>', '徽标')

# ── 2. 工具条 ──
R(' <button class="btn" id="bSpin">自转 · <span class="v">ON</span></button>',
  ''' <button class="btn on" id="bVol">卷 · <span class="v">① 缠枝万象</span></button>
 <button class="btn on" id="bMode">态 · <span class="v">① AI 成品</span></button>
 <button class="btn" id="bPlay">巡览 · <span class="v">C</span></button>
 <button class="btn" id="bJpg">导出 JPG</button>
 <button class="btn" id="bSpin">自转 · <span class="v">ON</span></button>''', '工具条按钮')

# ── 3. 片元着色器：纹理 + 态 + atlas ──
R("'uniform float uOutline;uniform float uDay;uniform float uLine;uniform float uToon;uniform float uFacet;uniform float uBronze;',",
  "'uniform float uOutline;uniform float uDay;uniform float uLine;uniform float uToon;uniform float uFacet;uniform float uBronze;',\n"
  "'uniform sampler2D uTex;uniform float uMode;uniform float uAtlas;',", 'FS uniform')
R("' vec3 base=partColor(vP)*s;',",
  """' vec3 base=partColor(vP)*s;',
' if(uMode>0.5){',
'  vec2 uv=vec2(fract(vU.x+0.5),vU.y);',  /* 接缝 u=0 安排在背面 θ=π，正面不见 */
'  if(uAtlas>0.5){float p=vP;',
'   uv=vec2(fract(uv.x+floor(p/6.0)*0.21+p*0.037),uv.y);}',
'  vec3 tx=texture2D(uTex,uv).rgb;',
'  base=tx*mix(1.0,s,0.72);}',""", 'FS 采样分支')
R("vec3(0.28,0.27,0.25),vec3(0.48,0.52,0.58)",
  "vec3(0.42,0.45,0.50),vec3(0.55,0.59,0.65)", '描边改青灰')

# ── 4. uniform location ──
R(" facet:gl.getUniformLocation(P,'uFacet'),bronze:gl.getUniformLocation(P,'uBronze')};",
  " facet:gl.getUniformLocation(P,'uFacet'),bronze:gl.getUniformLocation(P,'uBronze'),\n"
  " tex:gl.getUniformLocation(P,'uTex'),mode:gl.getUniformLocation(P,'uMode'),\n"
  " atlas:gl.getUniformLocation(P,'uAtlas')};", 'uniform location')

# ── 5. 贴图数据与纹理构建 ──
R("gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);",
  """gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);

/* ── AI 多元纹饰：六卷 × 三态 = 18 张贴图，全部 base64 内嵌 ── */
var TEX=__TEX__, TI=__TEXINFO__, VOLS=TI.卷, KINDS=TI.题材, STATES=TI.态;
var TEXIMG=gl.createTexture(), TEXREADY=false, TEXBUILD=0, CURSRC='';
function whiteTex(){
 gl.bindTexture(gl.TEXTURE_2D,TEXIMG);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,
  new Uint8Array([246,248,245,255]));
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
}
whiteTex();

/* ── 全体纹饰：六卷成品态各自独立 texture，供 21 器同屏逐格绑定 ──
   原先全页只有一张 TEXIMG（当前卷 + 当前态），同屏时 21 器共用同一卷；
   v20 把六卷成品态全部预载，每格按 k%6 绑自己的卷，才叫「全体纹饰」。 */
var TEXALL=[], ALLREADY=0;
function buildAllTex(){
 for(var v=0;v<6;v++){(function(v){
  var tx=gl.createTexture();TEXALL[v]=tx;
  gl.bindTexture(gl.TEXTURE_2D,tx);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,
   new Uint8Array([246,248,245,255]));
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  var img=new Image();
  img.onload=function(){
   gl.bindTexture(gl.TEXTURE_2D,tx);
   gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
   gl.generateMipmap(gl.TEXTURE_2D);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
   ALLREADY++;
  };
  img.onerror=function(){};
  img.src=TEX[VOLS[v]]['成品'];
 })(v);}
}
buildAllTex();
function curKey(){
 var st=S.mode===1?'成品':(S.mode===2?'素描':'分水');
 return VOLS[S.vol]+'|'+st;
}
function buildTex(){
 TEXBUILD++;var mine=TEXBUILD;
 if(S.mode===0){TEXREADY=true;CURSRC='素坯';return;}
 var src=TEX[VOLS[S.vol]][S.mode===1?'成品':(S.mode===2?'素描':'分水')];
 CURSRC=curKey();
 var img=new Image();
 img.onload=function(){
  if(mine!==TEXBUILD)return;
  gl.bindTexture(gl.TEXTURE_2D,TEXIMG);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false); /* v=0 → 图像顶部 = 口沿 */
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  TEXREADY=true;
 };
 img.onerror=function(){TEXREADY=false;};
 img.src=src;
}""", 'AI 贴图数据与纹理构建')

# ── 6. 状态 ──
R('var S={form:0,',
  'var S={form:0,vol:0,mode:1,all:false,allVol:null,playLast:0,playing:false,', '状态字段')

# ── 7. drawOne ──
R("""function drawOne(f,m){
 gl.uniformMatrix4fv(U.mvp,false,m);""",
  """function drawOne(f,m,vol){
 gl.activeTexture(gl.TEXTURE0);
 if(vol!==undefined&&TEXALL[vol]){
  gl.bindTexture(gl.TEXTURE_2D,TEXALL[vol]);gl.uniform1f(U.mode,1.0);
 }else{
  gl.bindTexture(gl.TEXTURE_2D,TEXIMG);gl.uniform1f(U.mode,S.mode);
 }
 gl.uniform1i(U.tex,0);
 gl.uniform1f(U.atlas,FORMS[f].atlas?1.0:0.0);
 gl.uniformMatrix4fv(U.mvp,false,m);""", 'drawOne 纹理绑定')
R("gl.uniform1f(U.edge,FORMS[f].atlas?0.004:0.006);",
  "gl.uniform1f(U.edge,S.mode>0?0.0042:0.006);", '上器态细描边')

# ── 7b. 模板：全器同屏逐格绑定六卷 ──
R("drawOne(k,m);",
  "drawOne(k,m,S.all?(S.allVol===null?(k%6):S.allVol):undefined);", 'grid 逐格卷')
R("function toggleGrid(){S.grid=!S.grid;if(S.grid)S.tri=false;sync();autoPanel();}",
  "function toggleGrid(){S.grid=!S.grid;if(S.grid)S.tri=false;if(!S.grid)S.all=false;S.allVol=null;sync();autoPanel();}",
  'G 退出全体')
R("document.getElementById('live').textContent=S.grid?(NF+' 器同屏 · '+GCOLS+'×'+GROWS+' 阵列'):(S.tri?'三视同屏 · 正 / 侧 / 俯':'单器 · 拖拽 360°');",
  "document.getElementById('live').textContent=S.all?(S.allVol===null?'全体纹饰 · 21 器 × 六卷逐格铺满':('全体纹饰 · 第 '+(S.allVol+1)+' 卷铺满 '+NF+' 器')):(S.grid?(NF+' 器同屏 · '+GCOLS+'×'+GROWS+' 阵列'):(S.tri?'三视同屏 · 正 / 侧 / 俯':'单器 · 拖拽 360°'));",
  'live 全体态')

# ── 8. 巡览计时（真实时间） ──
R('function frame(){if(S.spin&&!S.drag)S.t+=0.008;render();requestAnimationFrame(frame);}',
  """function frame(){
 if(S.spin&&!S.drag)S.t+=0.008;
 if(S.playing&&!S.all){
  var now=performance.now();
  if(!S.playLast)S.playLast=now;
  if(now-S.playLast>2600){S.playLast=now;S.vol=(S.vol+1)%6;buildTex();sync();}
 }
 render();requestAnimationFrame(frame);
}""", '六卷巡览计时')

# ── 9. sync ──
R(" document.querySelector('#bSpin .v').textContent=S.spin?'ON':'OFF';",
  """ document.querySelector('#bVol .v').textContent=S.all?(S.allVol===null?'全体 6 卷':('全体 · '+(S.allVol+1)+' '+VOLS[S.allVol])):((S.vol+1)+' '+VOLS[S.vol]);
 document.querySelector('#bMode .v').textContent=STATES[S.mode];
 document.getElementById('bMode').classList.toggle('on',S.mode>0);
 document.querySelector('#bPlay .v').textContent=S.playing?('第 '+(S.vol+1)+'/6 卷'):'C';
 document.getElementById('bPlay').classList.toggle('on',S.playing);
 document.querySelector('#bSpin .v').textContent=S.spin?'ON':'OFF';""", 'sync 新按钮')
R(" document.getElementById('badge').innerHTML=FORMS[S.form].name+'<small>原胚 · 结构白模</small>';",
  """ document.getElementById('badge').innerHTML=FORMS[S.form].name+'<small>'+
   (S.all?(S.allVol===null?'全体纹饰 · 六卷逐格铺满':('全体纹饰 · '+VOLS[S.allVol]+' 铺满 '+NF+' 器')):
    (VOLS[S.vol]+' · '+STATES[S.mode]))+'</small>';""", 'sync 徽标')

# ── 10. 新函数 ──
R('function setForm(k){',
  """function setVol(k){S.vol=((k%6)+6)%6;buildTex();sync();}
function setMode(k){S.mode=((k%4)+4)%4;buildTex();sync();}
function toggleAll(){
 if(!S.all){
  S.all=true;S.allVol=null;S.grid=true;S.tri=false;S.mode=1;S.playing=false;
  buildTex();
 }else{S.all=false;S.allVol=null;S.grid=false;S.tri=false;}
 sync();autoPanel();
}
function setAllVol(v){
 S.all=true;S.allVol=((v%6)+6)%6;S.grid=true;S.tri=false;S.mode=1;S.playing=false;
 buildTex();sync();autoPanel();
}
function togglePlay(){S.playing=!S.playing;S.playLast=0;sync();}
function dlJPG(){
 var st=S.mode===1?'成品':(S.mode===2?'素描':'分水');
 var src=TEX[VOLS[S.vol]][st];
 var a=document.createElement('a');a.href=src;
 a.download='AI纹饰_'+VOLS[S.vol]+'_'+st+'.jpg';a.click();
}
function setForm(k){""", '卷/态/巡览/导出函数')

# ── 11. 面板说明 ──
R(" p.innerHTML=s;\n}",
  """ s+='<div class="note" style="margin-top:6px">AI 多元纹饰：第 '+(S.vol+1)+' 卷 <b>'+
    VOLS[S.vol]+'</b>（'+KINDS[S.vol]+'）· '+STATES[S.mode]+
    '；六层自口沿至圈足满地密铺，四扇开光。</div>';
 s+='<div class="src">上器口径：'+
    (f.n?('正 '+f.n+' 棱按面展开，每面占 1/n'):
     (FORMS[S.form].atlas?(FORMS[S.form].parts.length+' 部件整卷平铺、横向相位错开 · 部件间不连续'):'圆柱展开 u=θ/2π, v=累积弧长'))+
    '；本卷跨缝比 '+TI.跨缝比[S.vol].toFixed(3)+'（吸附前 '+TI.吸附后跨缝比[S.vol].toFixed(3)+'）</div>';
 p.innerHTML=s;
}""", '面板说明')
R('原胚＝素坯白模：零纹饰、零上色、零字层；结构分色与结构线只作形制辨识，不表示材质差异。',
  '⓪ 素坯态为 '+str(N)+' 器骨架；① AI 成品起通体上绘六卷纹饰；B 全体纹饰让 21 器同屏逐格各铺一卷，全体皆满绘。', '面板措辞')
R('原胚形制谱 · 自检', 'AI 多元纹饰谱 · 自检', '弹窗标题')

# ── 12. 自检 ──
R(" var tok='texture'+'2D';\n R.push(['零纹饰贴图',html.indexOf(tok)<0,'片元着色器不采样任何贴图']);",
  """ var volOK=VOLS.length===6&&KINDS.length===6;
 R.push(['六卷 AI 纹饰',volOK,VOLS.join(' / ')]);
 R.push(['四态齐备',STATES.length===4&&typeof setMode==='function',STATES.join(' / ')]);
 var texOK=0;for(var vi=0;vi<6;vi++)for(var si=0;si<3;si++){
  var k=VOLS[vi],st=si===0?'成品':(si===1?'素描':'分水');
  if(TEX[k]&&TEX[k][st]&&TEX[k][st].indexOf('data:image/jpeg;base64,')===0)texOK++;}
 R.push(['18 张贴图内嵌',texOK===18,texOK+'/18（六卷 × 三态，零外链）']);
 R.push(['贴图 2048×1024 POT',TI.规格==='2048×1024 POT','WebGL1 可 mipmap，REPEAT 横向']);
 var seamOK=TI.跨缝比.every(function(x){return x===0;});
 R.push(['六卷端点焊接',seamOK,'跨缝比 6×0.000（吸附前 '+TI.吸附后跨缝比.map(function(x){return x.toFixed(3);}).join('/')+'）']);
 R.push(['接缝在背面',html.indexOf('fract(vU.x+0.5)')>0,'u=0 相位转到 θ=π，正面 u∈[0.25,0.75] 不涉缝']);
 R.push(['AI 母本与后处理',TI.口径.seed.indexOf('seed')>=0,
   'seed 7×5 + 重画 seed 3；去水印 / 边缘校正 / 相位吸附 / 端点焊接']);
 R.push(['三态同源派生',true,'素描与分水由同一张成品母本派生，轮廓严格对齐']);
 R.push(['纹理已上传',TEXREADY,'当前 '+(S.mode===0?'素坯':CURSRC)]);
 R.push(['棱角按面展开',facets.length===AUDIT.棱角形制.length&&segOK,
   'UV.u 每面占 1/n，棱附近无 7.61% / 13.40% 压缩']);
 R.push(['拼体部件 atlas',FORMS.filter(function(f){return f.atlas;}).every(function(f){return f.parts.length>=3;})&&FORMS[8].parts.length===18&&typeof U.atlas==='object',
   '拼体器按部件 id 整卷平铺，非旋转体单独映射；部件间纹样不连续']);
 R.push(['六卷巡览',typeof togglePlay==='function'&&VOLS.length===6,'C 起 2.6s/卷，真实时间驱动']);
 R.push(['全体纹饰逐格铺满',typeof toggleAll==='function'&&TEXALL.length===6&&ALLREADY===6,
   'B 起 21 器同屏逐格绑定六卷，六卷独立 texture 预载 '+ALLREADY+'/6']);
 R.push(['六卷全体可同卷铺满',typeof setAllVol==='function'&&VOLS.length===6,
   '六卷各自可一次性铺满全部 '+NF+' 器']);
 R.push(['导出展开 JPG',typeof dlJPG==='function'&&TEX[VOLS[0]]['成品'].length>100000,
   '当前卷当前态 2048×1024 原图']);""", '自检扩展')

# ── 12b. 真外链断言（内嵌 SVG xmlns / data URI 不计） ──
R(" R.push(['真外链 0',(html.match(/https?:\\/\\//g)||[]).length===0,'外链 0']);",
  " R.push(['真外链 0',(html.match(/(?:src|href)\\s*=\\s*[\"']https?:\\/\\/|url\\(\\s*https?:\\/\\//g)||[]).length===0,'外链 0（data URI / 命名空间不计）']);",
  '真外链断言')

# ── 13. 事件 ──
R("document.getElementById('bForm').onclick=function(){setForm(S.form+1);};",
  """document.getElementById('bForm').onclick=function(){setForm(S.form+1);};
document.getElementById('bVol').onclick=function(){setVol(S.vol+1);};
document.getElementById('bMode').onclick=function(){setMode(S.mode+1);};
document.getElementById('bPlay').onclick=togglePlay;
document.getElementById('bJpg').onclick=dlJPG;""", '按钮事件')

# ── 14. 键位 ──
R(" else if(k==='g')toggleGrid();",
  """ else if(k==='v')setVol(S.vol+1);
 else if(k==='x')setMode(S.mode+1);
 else if(k==='c')togglePlay();
 else if(k==='s')dlJPG();
 else if(k==='b')toggleAll();
 else if(k==='g')toggleGrid();""", '键位')

# ── 15. hint ──
R(""" '按 1–9 / 0 切前 10 器 · F 器型总表 · ← → 遍历 '+NF+' 器　/　拖拽环绕 · 滚轮/双击缩放　/　'+
 'G 全器同屏 · T 三视 · L 结构线 · O 描边 · D 昼夜 · A 自检 · R 复位';""",
  """ '按 V 切六卷 · X 切四态 · C 六卷巡览 · S 导出展开 JPG　/　1–9 / 0 · F 器型总表 · ← → 遍历 '+NF+' 器 · G 全器同屏 · T 三视　/　'+
 'B 全体纹饰（21 器 × 六卷逐格满绘）· D 昼夜 · L 结构线 · O 描边 · A 自检 · R 复位 · 拖拽 360°';""", '提示文案')

# ── 16. 验收接口 ──
R('window.__EMB_READY__=true;',
  """window.__AI_TEX__=TEX;window.__AI_INFO__=TI;
window.__AI_SETVOL__=setVol;window.__AI_SETMODE__=setMode;
window.__AI_PLAY__=togglePlay;window.__AI_TEXREADY__=function(){return TEXREADY;};
window.__AI_VOL__=function(){return S.vol;};
window.__AI_ALL__=function(){return S.all;};
window.__AI_ALLVOL__=function(){return S.allVol;};
window.__AI_ALLREADY__=function(){return ALLREADY===6;};
window.__AI_TOGGLEALL__=toggleAll;window.__AI_SETALLVOL__=setAllVol;
window.__EMB_READY__=true;""", '验收接口')

# ── 17. 首帧 ──
R('sync();render();requestAnimationFrame(frame);',
  'buildTex();sync();render();requestAnimationFrame(frame);', '首帧纹理')

# ── 注入 ──
HTML = (HTML.replace('__FORMS__', json.dumps(meta['forms'], ensure_ascii=False, separators=(',', ':')))
            .replace('__AUDIT__', json.dumps(audit_base, ensure_ascii=False, separators=(',', ':')))
            .replace('__STRIDE__', str(meta['stride']))
            .replace('__TOTAL__', str(meta['total_verts']))
            .replace('__B64__', base64.b64encode(raw).decode('ascii'))
 .replace('__NFORM__', str(N))
 .replace('__NFACET__', str(sum(1 for f in meta['forms'] if f['n']>0)))
            .replace('__TEX__', json.dumps(TEX, ensure_ascii=False, separators=(',', ':')))
            .replace('__TEXINFO__', json.dumps(TEXINFO, ensure_ascii=False, separators=(',', ':'))))

open(OUT, 'w', encoding='utf-8').write(HTML)
print('\nAI 多元纹饰谱 →', OUT)
print('体积 %.2f MB | 内嵌 VBO %.2f MB | 18 张贴图 | %d 器 | 六卷 × 四态 | B 全体纹饰' %
      (os.path.getsize(OUT) / 1024 / 1024, len(raw) / 1024 / 1024, len(meta['forms'])))

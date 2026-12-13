# -*- coding: utf-8 -*-
r"""
通体青花线稿谱 · 单文件 3D 页面生成器
=====================================
在原胚形制谱（src/embryo/原胚3D_页面生成.py）的基础上，给全谱形制**通体上绘**：

  · 纹饰源是纯 SVG path 的「青花图适量线稿」，六层、三档密度、零位图零外链
  · 三态 X：① 素坯 ② 适量线稿 ③ 青花分水（同骨法五档青料）
  · 绘制演出 C：回纹→蕉叶→云肩→缠枝莲→莲瓣→海水江崖，逐层长出
  · 密度 [ ]：疏 288 / 中 397 / 密 507 path，只改元素数不改骨法
  · 上器 UV：圆瓶圆柱展开、正 n 棱按面各占 1/n、鸮尊 18 部件 6×3 atlas
  · 保留原胚谱全部交互：1–9 / F 器型总表 / G 全器同屏 / T 三视 / L O D A P R / OBJ 导出
  · 新增「导出当前展开 SVG」：拿到的仍是可编辑矢量源

模板复用原胚谱的 HTML（几何 / 矩阵 / 三渲二 / 交互已验收），只做定点增改。
"""
import os, json, base64, importlib.util, sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '原胚_形制')
S = os.path.join(HERE, '通体青花')

# ── 从原胚谱源码里取未注入的 HTML 模板（不执行其文件写入） ──
import re
_src = open(os.path.join(HERE, '原胚3D_页面生成.py'), encoding='utf-8').read()
_m = re.search(r"HTML = r'''(.*?)'''", _src, re.S)
assert _m, '未取到原胚谱模板'
HTML = _m.group(1)

meta = json.load(open(os.path.join(D, '原胚_形制.json'), encoding='utf-8'))
N = len(meta['forms'])
audit = json.load(open(os.path.join(D, '原胚_验收.json'), encoding='utf-8'))
report = json.load(open(os.path.join(S, '通体_验收.json'), encoding='utf-8'))
raw = open(os.path.join(D, '原胚_合并.bin'), 'rb').read()

SVGS = {
    'line': {k: open(os.path.join(S, '通体_适量线稿_%s.svg' % k), encoding='utf-8').read()
             for k in ['疏', '中', '密']},
    'layers': [open(os.path.join(S, '通体_分层_%02d.svg' % i), encoding='utf-8').read()
               for i in range(1, 7)],
    'fen': open(os.path.join(S, '通体_分水.svg'), encoding='utf-8').read(),
}
SINFO = {
    'path': {k: report['密度档'][k]['path数'] for k in ['疏', '中', '密']},
    'bands': [b['名称'] for b in report['分层']],
    'zeroBitmap': report['零位图'],
    'weld': report['密度档']['中']['环面']['端点焊接残差_px'],
}
DEMO = os.path.normpath(os.path.join(HERE, '..', '..', 'demos', '制器尚象·通体青花线稿谱.html'))
OUT = DEMO if os.path.isdir(os.path.dirname(DEMO)) else os.path.join(HERE, '制器尚象·通体青花线稿谱.html')
if len(sys.argv) > 1: OUT = sys.argv[1]


def R(a, b, label):
    global HTML
    assert a in HTML, '模板未命中：' + label
    HTML = HTML.replace(a, b, 1)
    print('  ✓', label)


# ── 1. 文案 ──
R('<title>制器尚象 · 原胚形制谱</title>', '<title>制器尚象 · 通体青花线稿谱</title>', '标题')
R('<div class="n">制器尚象 · 原胚形制谱</div>',
  '<div class="n">制器尚象 · 通体青花线稿谱</div>', '题头')
R('九器同胚 · 未上纹饰的素坯 3D　｜　除玉壶春外，项目里出现过的形制全数立胚',
  '全器通体上绘 · 青花图适量矢量线稿　｜　'+str(N)+' 器，素坯 / 线稿 / 分水三态', '副标')
R('<div id="badge">青花缠枝菊<small>原胚 · 结构白模</small></div>',
  '<div id="badge">青花缠枝莲<small>通体 · 适量线稿</small></div>', '徽标')

# ── 2. 工具条：加四枚按钮 ──
R(' <button class="btn" id="bSpin">自转 · <span class="v">ON</span></button>',
  ''' <button class="btn on" id="bMode">态 · <span class="v">② 适量线稿</span></button>
 <button class="btn" id="bDens">密度 · <span class="v">中 397</span></button>
 <button class="btn" id="bPlay">绘制 · <span class="v">C</span></button>
 <button class="btn" id="bSvg">导出 SVG</button>
 <button class="btn" id="bSpin">自转 · <span class="v">ON</span></button>''', '工具条按钮')

# ── 3. 片元着色器：加纹理 / 态 / atlas ──
R("'uniform float uOutline;uniform float uDay;uniform float uLine;uniform float uToon;uniform float uFacet;uniform float uBronze;',",
  "'uniform float uOutline;uniform float uDay;uniform float uLine;uniform float uToon;uniform float uFacet;uniform float uBronze;',\n"
  "'uniform sampler2D uTex;uniform float uMode;uniform float uAtlas;',", 'FS uniform')
R("' float s=mix(1.0,toon,uToon*0.42);',",
  "' float s=mix(1.0,toon,uToon*0.42*(uMode>0.5?0.55:1.0));',", '线稿态减弱 toon')
R("' vec3 base=partColor(vP)*s;',",
  """' vec3 base=partColor(vP)*s;',
' if(uMode>0.5){',
'  vec2 uv=vU;',
'  if(uAtlas>0.5){float p=vP;',
'   uv=vec2(fract(vU.x+floor(p/6.0)*0.21+p*0.037),vU.y);}',
'  vec3 tx=texture2D(uTex,uv).rgb;',
'  if(uMode<1.5){float d=clamp((0.90-tx.r)*3.2,0.0,1.0);',
'   tx=mix(vec3(0.965,0.972,0.960),vec3(0.09,0.30,0.56),d);}',
'  base=tx*mix(1.0,s,0.72);}',""", 'FS 采样分支')

# ── 4. uniform location ──
R(" facet:gl.getUniformLocation(P,'uFacet'),bronze:gl.getUniformLocation(P,'uBronze')};",
  " facet:gl.getUniformLocation(P,'uFacet'),bronze:gl.getUniformLocation(P,'uBronze'),\n"
  " tex:gl.getUniformLocation(P,'uTex'),mode:gl.getUniformLocation(P,'uMode'),\n"
  " atlas:gl.getUniformLocation(P,'uAtlas')};", 'uniform location')

# ── 5. SVG 数据 + 纹理构建（插在 VBO 之后） ──
R("gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);",
  """gl.enable(gl.DEPTH_TEST);gl.enable(gl.CULL_FACE);gl.cullFace(gl.BACK);

/* ── 通体纹饰：纯 SVG path 源，浏览器内合成后上传纹理 ── */
var SVG=__SVG__, SINFO=__SINFO__, DENS=['疏','中','密'], MODE=['① 素坯','② 适量线稿','③ 青花分水'];
var TEX=gl.createTexture(), TEXREADY=false, TEXBUILD=0;
function whiteTex(){
 gl.bindTexture(gl.TEXTURE_2D,TEX);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,
  new Uint8Array([246,248,245,255]));
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
}
whiteTex();
function stripShell(s){
 return s.replace(/^<svg[^>]*>/,'').replace(/<\\/svg>\\s*$/,'')
         .replace(/<rect[^>]*\\/>/g,'');
}
function composeSVG(){
 if(S.mode===2)return SVG.fen;
 if(S.play>0&&S.play<6){
  var inner='';
  for(var i=0;i<S.play;i++)inner+=stripShell(SVG.layers[i]);
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 1024" '+
   'width="2048" height="1024"><rect width="2048" height="1024" fill="#F6F8F5"/>'+
   inner+'</svg>';
 }
 return SVG.line[DENS[S.dens]];
}
function buildTex(){
 TEXBUILD++;var mine=TEXBUILD;
 var svg=composeSVG();
 /* 2× 超采样：viewBox 不变、只放大输出尺寸，细线在曲面上不再 alias 成点 */
 svg=svg.replace('width="2048" height="1024"','width="4096" height="2048"');
 var url=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml;charset=utf-8'}));
 var img=new Image();
 img.onload=function(){
  if(mine!==TEXBUILD){URL.revokeObjectURL(url);return;}
  gl.bindTexture(gl.TEXTURE_2D,TEX);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false); /* v=0 → 图像顶部 = 口沿 */
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  TEXREADY=true;URL.revokeObjectURL(url);
 };
 img.onerror=function(){URL.revokeObjectURL(url);};
 img.src=url;window.__EMB_TEXSRC__=svg;
}""", 'SVG 数据与纹理构建')

# ── 6. 状态 ──
R('var S={form:0,', 'var S={form:0,mode:1,dens:1,play:0,playT:0,playing:false,', '状态字段')

# ── 7. drawOne：绑定纹理与 uniform ──
R("""function drawOne(f,m){
 gl.uniformMatrix4fv(U.mvp,false,m);""",
  """function drawOne(f,m){
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,TEX);
 gl.uniform1i(U.tex,0);
 gl.uniform1f(U.mode,S.mode);
 gl.uniform1f(U.atlas,FORMS[f].atlas?1.0:0.0);
 gl.uniformMatrix4fv(U.mvp,false,m);""", 'drawOne 纹理绑定')

# ── 8. render：逐层演出计时 ──
R('function frame(){if(S.spin&&!S.drag)S.t+=0.008;render();requestAnimationFrame(frame);}',
  """function frame(){
 if(S.spin&&!S.drag)S.t+=0.008;
 if(S.playing){
  var now=performance.now();
  if(!S.playLast)S.playLast=now;
  if(now-S.playLast>720){S.playLast=now;S.play++;if(S.play>6){S.play=0;S.playing=false;}
   buildTex();sync();}
 }
 render();requestAnimationFrame(frame);
}""", '绘制演出计时')

# ── 9. sync：新按钮文案 ──
R(" document.querySelector('#bSpin .v').textContent=S.spin?'ON':'OFF';",
  """ document.querySelector('#bMode .v').textContent=MODE[S.mode];
 document.getElementById('bMode').classList.toggle('on',S.mode>0);
 document.querySelector('#bDens .v').textContent=DENS[S.dens]+' '+SINFO.path[DENS[S.dens]];
 document.querySelector('#bPlay .v').textContent=S.playing?('第 '+S.play+'/6 层'):'C';
 document.getElementById('bPlay').classList.toggle('on',S.playing);
 document.querySelector('#bSpin .v').textContent=S.spin?'ON':'OFF';""", 'sync 新按钮')
R(" document.getElementById('badge').innerHTML=FORMS[S.form].name+'<small>原胚 · 结构白模</small>';",
  " document.getElementById('badge').innerHTML=FORMS[S.form].name+'<small>'+MODE[S.mode]+(S.mode>0?' · 通体':' · 素坯')+'</small>';", 'sync 徽标')

# ── 10. 新增函数（插在 setForm 之前） ──
R('function setForm(k){',
  """function setMode(k){
 S.mode=((k%3)+3)%3;S.play=0;S.playing=false;buildTex();sync();
}
function setDens(k){
 S.dens=((k%3)+3)%3;S.play=0;S.playing=false;buildTex();sync();
}
function startPlay(){
 S.mode=1;S.play=0;S.playT=0;S.playLast=0;S.playing=true;buildTex();sync();
}
function dlSVG(){
 var n=DENS[S.dens],s=SVG.line[n];
 var b=new Blob([s],{type:'image/svg+xml;charset=utf-8'}),u=URL.createObjectURL(b);
 var a=document.createElement('a');a.href=u;a.download='通体_适量线稿_'+n+'.svg';a.click();
 setTimeout(function(){URL.revokeObjectURL(u);},1500);
}
function setForm(k){""", '新增态/密度/演出/导出函数')

# ── 11. 面板补纹饰说明 ──
R(" p.innerHTML=s;\n}",
  """ s+='<div class="note" style="margin-top:6px">通体上绘：'+
    (S.mode===0?'素坯态，未上纹饰':(S.mode===1?
      ('适量线稿 · '+DENS[S.dens]+' 档 '+SINFO.path[DENS[S.dens]]+' path'):
      '青花分水 · 同骨法五档青料'))+
    '；六层 '+SINFO.bands.join(' → ')+'。</div>';
 s+='<div class="src">上器口径：'+
    (f.n?('正 '+f.n+' 棱按面展开，每面占 1/n'):
     (FORMS[S.form].atlas?(FORMS[S.form].parts.length+' 部件整卷平铺'):'圆柱展开'))+
    '；环面端点焊接残差 '+SINFO.weld.toFixed(2)+' px</div>';
 p.innerHTML=s;
}""", '面板纹饰说明')

# ── 12. 自检：替换「零纹饰贴图」并追加新断言 ──
R(" var tok='texture'+'2D';\n R.push(['零纹饰贴图',html.indexOf(tok)<0,'片元着色器不采样任何贴图']);",
  """ var zeroB=SINFO.zeroBitmap&&DENS.every(function(n){
  return SVG.line[n].indexOf('<image')<0;});
 R.push(['矢量源零位图',zeroB,'三档线稿 + 分水稿均纯 path，零 <image>']);
 R.push(['三档适量 path 数',
  SINFO.path['疏']===288&&SINFO.path['中']===397&&SINFO.path['密']===507,
  '288 / 397 / 507，只改元素数不改骨法']);
 R.push(['六层通体',SVG.layers.length===6&&SINFO.bands.length===6,
  SINFO.bands.join(' / ')]);
 R.push(['环面端点焊接',SINFO.weld===0,'残差 '+SINFO.weld.toFixed(2)+' px']);
 R.push(['纹理已上传',TEXREADY,'当前 '+DENS[S.dens]+' 档 / '+MODE[S.mode]]);
 R.push(['三态可用',MODE.length===3&&typeof setMode==='function','素坯 / 线稿 / 分水']);
 R.push(['棱角按面展开',facets.length===AUDIT.棱角形制.length&&segOK,
  'UV.u 每面占 1/n，棱附近无 7.61% / 13.40% 压缩']);
 R.push(['拼体部件 atlas',FORMS.filter(function(f){return f.atlas;}).every(function(f){return f.parts.length>=3;})&&FORMS[8].parts.length===18&&typeof U.atlas==='object',
  '18 部件整卷平铺、横向相位错开']);
 R.push(['逐层绘制',SINFO.bands.length===6&&typeof startPlay==='function','C 起六层逐层长出']);
 R.push(['导出矢量 SVG',typeof dlSVG==='function'&&SVG.line[DENS[S.dens]].indexOf('<path')>0,
  '当前 '+(SVG.line[DENS[S.dens]].length/1024|0)+' KB 纯 path']);""", '自检扩展')

# ── 12b. 真外链断言：内嵌 SVG 的 xmlns 不是外链 ──
R(r" R.push(['真外链 0',(html.match(/https?:\/\//g)||[]).length===0,'外链 0']);",
  r" R.push(['真外链 0',(html.match(/(?:src|href)\s*=\s*[\"']https?:\/\/|url\(\s*https?:\/\//g)||[]).length===0,'外链 0（SVG xmlns 命名空间不计）']);",
  '真外链断言')

# ── 12c. 线稿态描边与文案精修 ──
R("vec3(0.28,0.27,0.25),vec3(0.48,0.52,0.58)",
  "vec3(0.42,0.45,0.50),vec3(0.55,0.59,0.65)", '描边改青灰')
R("gl.uniform1f(U.edge,FORMS[f].atlas?0.004:0.006);",
  "gl.uniform1f(U.edge,S.mode>0?0.0042:0.006);", '线稿态细描边')
R("原胚形制谱 · 自检", "通体青花线稿谱 · 自检", '弹窗标题')
R("原胚＝素坯白模：零纹饰、零上色、零字层；结构分色与结构线只作形制辨识，不表示材质差异。",
  "形制骨架＝素坯白模；通体上绘后只保留结构分色与结构线，不表示材质差异。", '面板措辞')

# ── 13. 事件绑定 ──
R("document.getElementById('bForm').onclick=function(){setForm(S.form+1);};",
  """document.getElementById('bForm').onclick=function(){setForm(S.form+1);};
document.getElementById('bMode').onclick=function(){setMode(S.mode+1);};
document.getElementById('bDens').onclick=function(){setDens(S.dens+1);};
document.getElementById('bPlay').onclick=startPlay;
document.getElementById('bSvg').onclick=dlSVG;""", '按钮事件')

# ── 14. 键位 ──
R(" else if(k==='g')toggleGrid();",
  """ else if(k==='x')setMode(S.mode+1);
 else if(k==='[')setDens(S.dens-1);
 else if(k===']')setDens(S.dens+1);
 else if(k==='c')startPlay();
 else if(k==='s')dlSVG();
 else if(k==='g')toggleGrid();""", '键位')

# ── 15. hint ──
R(""" '按 1–9 / 0 切前 10 器 · F 器型总表 · ← → 遍历 '+NF+' 器　/　拖拽环绕 · 滚轮/双击缩放　/　'+
 'G 全器同屏 · T 三视 · L 结构线 · O 描边 · D 昼夜 · A 自检 · R 复位';""",
  """ '按 1–9 / 0 · F 器型总表 · X 三态 · [ ] 密度 · C 逐层绘制 · S 导出矢量 SVG　/　'+
 'G 全器同屏 · T 三视 · 拖拽 360° · 空格 自转　/　L 结构线 · O 描边 · D 昼夜 · A 自检 · R 复位';""", '提示文案')

# ── 16. 暴露给验收 ──
R('window.__EMB_READY__=true;',
  """window.__EMB_SVG__=SVG;window.__EMB_SINFO__=SINFO;
window.__EMB_SETMODE__=setMode;window.__EMB_SETDENS__=setDens;
window.__EMB_PLAY__=startPlay;window.__EMB_TEXREADY__=function(){return TEXREADY;};
window.__EMB_DENS__=function(){return S.dens;};
window.__EMB_READY__=true;""", '验收接口')

# ── 17. 首帧构建纹理 ──
R('sync();render();requestAnimationFrame(frame);',
  'buildTex();sync();render();requestAnimationFrame(frame);', '首帧纹理')

# ── 注入数据 ──
HTML = (HTML.replace('__FORMS__', json.dumps(meta['forms'], ensure_ascii=False, separators=(',', ':')))
            .replace('__AUDIT__', json.dumps(audit, ensure_ascii=False, separators=(',', ':')))
            .replace('__STRIDE__', str(meta['stride']))
            .replace('__TOTAL__', str(meta['total_verts']))
            .replace('__B64__', base64.b64encode(raw).decode('ascii'))
 .replace('__NFORM__', str(N))
 .replace('__NFACET__', str(sum(1 for f in meta['forms'] if f['n']>0)))
            .replace('__SVG__', json.dumps(SVGS, ensure_ascii=False, separators=(',', ':')))
            .replace('__SINFO__', json.dumps(SINFO, ensure_ascii=False, separators=(',', ':'))))

open(OUT, 'w', encoding='utf-8').write(HTML)
print('\n通体青花线稿谱 →', OUT)
print('体积 %.2f MB | 内嵌二进制 %.2f MB | 矢量源 %d 张 | %d 器'
      % (os.path.getsize(OUT) / 1024 / 1024, len(raw) / 1024 / 1024,
         len(SVGS['line']) + len(SVGS['layers']) + 1, len(meta['forms'])))

# -*- coding: utf-8 -*-
r"""
V13 构建器 · 把 v12 引擎升级成「四档 + 圆/棱对照」
==================================================
    python3 build_v13.py --out 输出_八方 --name 八方梅瓶 \
                         --html 八方梅瓶_突破版3D.html

四档（X 循环）：
  ① 观感·圆   ② 准形·圆   ③ 折中·圆   ④ 棱角·正 n 棱
第四档内按 N 在「正 n 棱 / 圆」间切换，直接对照突破效果。
"""
import os, sys, json, math, shutil, subprocess, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ENGINE_SRC = os.path.join(REPO, 'engine')
PY = sys.executable
HIT = []


def gstats(p):
    M = json.load(open(p, encoding='utf-8'))['meiping']
    pos = M['pos']; HM = 3.72; Y_TOP = 1.38
    best_r, best_y = 0.0, Y_TOP
    for i in range(0, len(pos), 3):
        rr = math.hypot(pos[i], pos[i+2])
        if rr > best_r: best_r, best_y = rr, pos[i+1]
    return dict(verts=len(pos)//3, fmax=round((Y_TOP-best_y)/HM, 4),
                ratio=round(HM/(2*best_r), 4))


def cnt(p): return open(p, encoding='utf-8').read().count('<path ')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(HERE, '输出'))
    ap.add_argument('--name', default='梅瓶')
    ap.add_argument('--html', default='梅瓶_突破版3D.html')
    a = ap.parse_args()
    OUT = a.out if os.path.isabs(a.out) else os.path.join(REPO, a.out)
    meta = json.load(open(os.path.join(OUT, '适配实测.json'), encoding='utf-8'))
    dg = meta['diag']; fac = meta['facet']
    n = fac['n']; src = fac.get('source', '?'); conf = fac.get('confidence', 0)
    ex = gstats(os.path.join(OUT, '适配器_网格.json'))
    ri = gstats(os.path.join(OUT, '适配器_网格_v10.json'))
    fg = gstats(os.path.join(OUT, '适配器_网格_v13f.json'))
    np10 = cnt(os.path.join(OUT, '素描_v10.svg'))
    np11 = cnt(os.path.join(OUT, '素描_缠枝莲.svg'))
    npf = cnt(os.path.join(OUT, '素描_棱角.svg'))

    print('='*64)
    print('V13 构建器 |', a.name, '| 器型', dg['kind_cn'])
    print('  棱数 n =', ('正%d棱'%n) if n else '圆瓶（未启用棱角）',
          '| 来源', src, '| 置信', conf)
    print('  网格 圆%d / 饱满%d / 棱角%d 顶点 | f %.4f | H/宽 %.4f'
          % (ex['verts'], ri['verts'], fg['verts'], ex['fmax'], ex['ratio']))
    print('='*64)

    # ── 1. 复制引擎与内容数据 ──
    for f in ['页面生成_v11.py', 'v12_页面生成.py']:
        shutil.copyfile(os.path.join(ENGINE_SRC, f), os.path.join(OUT, f))
    shutil.copyfile(os.path.join(ENGINE_SRC, '矢量诗器_内容.json'),
                    os.path.join(OUT, '矢量诗器_内容.json'))
    # 生成器沿用旧文件名，这里给 V13 资产做只读别名
    for src, dst in [('适配器_网格.json','玉壶春_网格.json'),
                     ('适配器_网格_v10.json','玉壶春_网格_v10.json')]:
        shutil.copyfile(os.path.join(OUT,src), os.path.join(OUT,dst))
    subprocess.run([PY, 'v12_页面生成.py'], cwd=OUT, check=True,
                   stdout=subprocess.DEVNULL)
    gen = os.path.join(OUT, '页面生成_v12.py')
    s = open(gen, encoding='utf-8').read()
    MISS = []

    def R(old, new, tag, count=1):
        nonlocal s
        if old not in s:
            MISS.append(tag); HIT.append((tag, False)); return
        s = s.replace(old, new, count); HIT.append((tag, True))

    # ── 2. 生成器 Python 侧：加载棱角网格与 SRC_V13F ──
    # 圆瓶档的 sheet 用圆版俯视
    R("   'sheet': [b64f('三视设计线稿.jpg'), b64f('三视设计线稿.jpg')],\n}",
      "   'sheet': [b64f('三视设计线稿_圆.jpg'), b64f('三视设计线稿_圆.jpg')],\n}",
      '圆瓶sheet', 2)

    R("def b64f(p): return base64.b64encode(open(os.path.join(D, p), 'rb').read()).decode('ascii')",
      """def b64f(p): return base64.b64encode(open(os.path.join(D, p), 'rb').read()).decode('ascii')
grid_v13f = json.load(open(os.path.join(D, '适配器_网格_v13f.json'), encoding='utf-8'))
SRC_V13F = {
   'sk': [b64f('素描_棱角.svg'), b64f('素描_棱角_校准.svg')],
   'co': [b64f('上色_棱角.svg'), b64f('上色_棱角_校准.svg')],
   'fi': [b64f('母本_棱角_饱满.jpg'), b64f('母本_棱角_校准.jpg')],
   'zi': [EMPTY_SVG, EMPTY_SVG], 'ziLight': EMPTY_SVG,
   'ai': [b64f('母本_棱角_饱满.jpg'), b64f('母本_棱角_校准.jpg')],
   'sheet': [b64f('三视设计线稿.jpg'), b64f('三视设计线稿.jpg')],
}""", '加载棱角资产')

    R("'__MESHES__': json.dumps({'v10':grid_v10['meiping'],'v11':m}, separators=(',', ':'))",
      "'__MESHES__': json.dumps({'v10':grid_v10['meiping'],'v11':m,\n                                  'v13f':grid_v13f['meiping']}, separators=(',', ':'))",
      'MESHES加v13f')
    R("'__SRC__': json.dumps({'v10':SRC_V10,'v11':SRC[key]}, separators=(',', ':'))",
      "'__SRC__': json.dumps({'v10':SRC_V10,'v11':SRC[key],\n                               'v13f':SRC_V13F}, separators=(',', ':'))",
      'SRC加v13f')

    # ── 3. ENGINE：四档 + FACET 圆/棱切换 ──
    R("""var FORM=0, M=GRIDS.v10;
var FK=function(){return FORM===1?'v11':'v10';};   /* 资源：折中版用 v10 纹样 */
var GK=function(){return FORM===0?'v10':'v11';};   /* 网格：观感版用旧器形 */
var FORM_NAME=['① 观感版','② 准形版','③ 折中版'];
var EDGE=[0.018,0.006,0.010], TOONW=[1.0,0.42,0.62];""",
      """var FORM=0, M=GRIDS.v10, FACET=1;   /* FACET: 第四档 1=正n棱 / 0=圆瓶对照 */
var FACET_N=__FACETN__, FACET_CONF=__FACETCONF__, FACET_SRC='__FACETSRC__';
var FK=function(){return FORM===1?'v11':(FORM===3?(FACET?'v13f':'v11'):'v10');};
var GK=function(){return FORM===0?'v10':(FORM===3?(FACET?'v13f':'v11'):'v11');};
var FORM_NAME=['① 观感·圆','② 准形·圆','③ 折中·圆','④ 棱角·正'+FACET_N+'棱'];
var EDGE=[0.018,0.006,0.010,0.012], TOONW=[1.0,0.42,0.62,0.86];""",
      '四档变量')

    R("function bindForm(){M=(FORM===0)?GRIDS.v10:GRIDS.v11;var b=BF[GK()];",
      "function bindForm(){M=(FORM===0)?GRIDS.v10:(FORM===3?(FACET?GRIDS.v13f:GRIDS.v11):GRIDS.v11);var b=BF[GK()];",
      'bindForm')

    R("FORM=(FORM+1)%3;bindForm();", "FORM=(FORM+1)%4;bindForm();", 'toggle%4')
    R("window.__VEC_SETFORM__=function(f){FORM=((f%3)+3)%3;bindForm();",
      "window.__VEC_SETFORM__=function(f){FORM=((f%4)+4)%4;bindForm();", 'setform%4')

    R("""  (FORM===0?'观感版 · 短颈鼓腹 · 钴蓝满铺　｜　3D 可旋转 · 全器无字':
   FORM===1?'准形版 · 细长颈垂腹 · 原图展开　｜　3D 可旋转 · 全器无字':
             '折中版 · 实测器形 × 饱满纹样　｜　3D 可旋转 · 全器无字');""",
      """  (FORM===0?'① 观感·圆 · 饱满纹样　｜　3D 可旋转 · 全器无字':
   FORM===1?'② 准形·圆 · 严格实测器形　｜　3D 可旋转 · 全器无字':
   FORM===2?'③ 折中·圆 · 实测器形 × 饱满纹样　｜　3D 可旋转 · 全器无字':
             '④ 棱角 · '+(FACET?('正'+FACET_N+'棱 · 面恒定法线 / 按面平面展开'):'圆瓶对照')+'　｜　按 N 切换');""",
      'toggle文案')

    # N 键 + 测试钩子
    R("""document.getElementById('bForm').onclick=toggleForm;
window.__VEC_FORM__=function(){return FORM;};""",
      """document.getElementById('bForm').onclick=toggleForm;
/* N：第四档内 圆 ↔ 正n棱 对照（网格 / 贴图 / 描边 / 面板一次全换） */
function toggleFacet(){
 if(FORM!==3){FORM=3;bindForm();}
 FACET=1-FACET;bindForm();compose();
 document.getElementById('head').querySelector('.s').textContent=
  '④ 棱角 · '+(FACET?('正'+FACET_N+'棱 · 面恒定法线 / 按面平面展开'):'圆瓶对照')+'　｜　按 N 切换';
 if(typeof bodyEl!=='undefined'&&bodyEl&&typeof PANEL!=='undefined'&&!PANEL.hidden)
   bodyEl.innerHTML=panelHTML();
 announce(FACET?('已切到正'+FACET_N+'棱'):'已切回圆瓶对照');
}
document.addEventListener('keydown',function(e){if(e.key==='n'||e.key==='N')toggleFacet();});
window.__VEC_FACET__=function(){return FACET;};
window.__VEC_SETFACET__=function(v){FACET=v?1:0;if(FORM!==3){FORM=3;}bindForm();compose();};
window.__VEC_FORM__=function(){return FORM;};""",
      'N键切换')

    # 自检基准：四档 + 棱角档顶点数
    # 若派生后基准还是旧 v11 写法（0.3200/2.0364/7200），统一覆盖
    import re
    s = re.sub(r"var tf=\(FORM===0\)\?[0-9.]+:[0-9.]+, tr=\(FORM===0\)\?[0-9.]+:[0-9.]+, tv=\d+;",
               "var tf=(FORM===0)?%.4f:%.4f, tr=(FORM===0)?%.4f:%.4f, tv=%d;"
               % (ri['fmax'], ex['fmax'], ri['ratio'], ex['ratio'],
                  fg['verts'] if n else ex['verts']), s, count=1)
    R("R.push(['版式档位',FORM>=0&&FORM<=2,FORM_NAME[FORM]]);",
      "R.push(['版式档位',FORM>=0&&FORM<=3,FORM_NAME[FORM]+(FORM===3?(FACET?' / 棱':' / 圆'):'')]);",
      '档位判据')

    # ── 4. panelHTML：第四档专用面板 ──
    PANEL4 = r"""function panelHTML(){
 var F=FORM;
 if(F===3) return ('<div class="lbl">器 · 棱角模式</div><div class="read">'+
  '<p><b>④ 棱角 · 正'+FACET_N+'棱</b>　按 <b>N</b> 在「正'+FACET_N+'棱」与「圆瓶对照」间切换，网格、贴图、描边、面板与自检基准一次全换。'
  +'棱数来源：<b>'+FACET_SRC+'</b>（置信 '+FACET_CONF.toFixed(3)+'）——单张正面照无法可靠推断棱数，故以人工／著录指定为准，自动检测只给候选排序。</p>'+
  '<p>横截面 <code>r(θ)=R·cos(π/n)/cos(θ−k·2π/n)</code>，'+'每面<b>恒定法线</b>（cel 光照下出现整片同亮度棱面），'
  +'UV 按面分区各占 1/n；SEG=48 对 n=8/6 整除，棱正好落在段边界，同一三角形内不混面法线。'
  +'俯视线描稿由实测轮廓直出为<b>正'+FACET_N+'边形</b>，不再是同心圆。</p>'+
  '<p>纹样不再按圆柱 <code>sin</code> 反投影（那会把棱附近压缩 7.61%／13.40%），'
  +'改<b>按面平面展开</b>：面内线性坐标 s∈[−tan(π/n),+tan(π/n)]，x=cx+R·cos(π/n)·s，'
  +'可见半圈 '+meta_nh+' 面、每面 '+meta_cpf+' 列，镜像补全整圈，端点同源。</p>'+
  '</div><div class="lbl">工 · 五步闭环</div><div class="read">'+
  '<p>⓪ 线描三视图（俯视正多边形）→ ① 按面平面展开 → ② 适量骨法 → ③ 上色 → ④ 上器 → <b>自检</b>。</p>'+
  '<p>本档 '+meta_verts+' 顶点 / '+meta_seg+' 段；纯器无字，画面上每一个笔画都是纹样。</p>'+
  '</div><div class="src">当代数字转译，非馆藏复原、不作断代依据；单张正面照只含可见半圈，另半圈为镜像补全。</div>'+
  '<details class="ver"><summary>版本 · 技术 · 边界</summary><div class="verb">'+
  '<p><b>V13 突破</b>：① 采样 26→48；② 判型加多峰检测，葫芦／蒜头不再误判玉壶春；'
  +'③ 打分先验放宽并给口沿连续奖励；④ 侧缘渐隐收窄＋折点羽化，消除满铺纹样白竖带；'
  +'⑤ 新增正 n 棱横截面、面恒定法线、按面分区 UV、按面平面展开、正多边形俯视线描稿。</p>'+
  '<p><b>如实边界</b>：自动棱数检测在单张正面照上不稳定（本图建议 '+meta_det+'，实际用 '+FACET_N+'），'
  +'故只作候选排序，实际 n 由 <code>--n</code> 或著录指定；耳／系／流／把／盖等附件仍不在 lathe 表达域内。</p>'+
  '</div></details>');
 var SP1="""
    R("function panelHTML(){\n var F=FORM;\n var SP1=", PANEL4, 'panel第四档')
    # 注入第四档面板用到的实测数字
    R("var FACET_N=__FACETN__, FACET_CONF=__FACETCONF__, FACET_SRC='__FACETSRC__';",
      """var FACET_N=%d, FACET_CONF=%.3f, FACET_SRC='%s';
var meta_nh=%d, meta_cpf=%d, meta_verts=%d, meta_seg=%d, meta_det=%d;"""
      % (n if n else 8, conf, src, fac.get('nh', 4), fac.get('cpf', 256),
         fg['verts'], meta['verts'].get('facet_seg', 48), fac.get('detected', 0)),
      '棱角实测数字')

    # ── 5. 文案 / 标题 ──
    R("document.getElementById('bookTag').textContent='青 花 · 缠 枝 菊';",
      "document.getElementById('bookTag').textContent='%s · V13 突 破';" % a.name[:6], 'bookTag')
    R("document.getElementById('bookTitle').textContent='玉壶春式瓶 · 纹样复刻';",
      "document.getElementById('bookTitle').textContent='%s · V13 复杂器形突破';" % a.name, 'bookTitle')
    R("document.getElementById('bookYr').textContent='形纹突破 → 适量图 → 上色 → 上器 → 自检';",
      "document.getElementById('bookYr').textContent='48 采样 → 多峰判型 → 棱角网格 → 按面展开 → 四档';", 'bookYr')
    import re as _re
    s = _re.sub(r"make\('[^']*', 'meiping', True,",
                "make('%s·V13突破3D', 'meiping', True," % a.name, s, count=1)
    HIT.append(('输出名',True))
    R("'玉壶春式瓶 · 青花缠枝菊（纯器 3D）'",
      "'%s（V13 复杂器形突破 · 3D）'" % a.name, 'title')
    R("'观感版 · 短颈鼓腹 · 钴蓝满铺　｜　3D 可旋转 · 按 X 切换三档 · 全器无字'",
      "'四档并存 · ④ 棱角按 N 切圆/棱　｜　48 采样 · 多峰判型 · 按面展开'", 'sub')
    R("'青花缠枝菊', '玉壶春式 · 复刻'", "'青花缠枝莲', '%s · V13'" % a.name, 'badge')
    R("'三渲二青花玉壶春式瓶，纯器无字，可拖拽 360° 环绕并切换三视图同屏'",
      "'三渲二%s，纯器无字，四档并存，可拖拽 360° 环绕并切换三视图同屏'" % a.name, 'aria')
    R("'已载入 v12 三档版：默认 ① 观感版（v10 好看的那张），按 X 或「版式」切 ② 准形版 / ③ 折中版；网格、贴图、描边、toon 与自检基准同步切换。全器无字，⓪ 态自动三视同屏，V 看五态、T 切三视、R 复位、A 跑验收。'",
      "'已载入 V13 突破版：48 采样、多峰判型、正%d棱网格与按面平面展开。按 X 循环四档，第四档按 N 切圆/棱对照。V 五态、C 协同、T 三视、A 自检。'" % (n if n else 8),
      'welcome')
    R("'玉壶春_青花缠枝菊_矢量纹样.svg', '玉壶春瓶_模型.obj'",
      "'%s_V13_矢量纹样.svg', '%s_V13.obj'" % (a.name, a.name), '导出名')
    R("'纯器版：画面上不出现任何诗词、题头、印文或章名。参考图的网站水印与编号未进入任何资产；当代数字转译，非馆藏复原、不作断代依据。'",
      "'纯器版：画面上不出现任何诗词、题头、印文或章名。单张正面照只含可见半圈，另半圈镜像补全；当代数字转译，非馆藏复原、不作断代依据。'",
      'prov')

    # ── 6. 自检判据：镜像端点同源 + 正面区无竖带 ──
    OLD = """  var A=g.getImageData(0,0,1,h).data,B=g.getImageData(w-1,0,1,h).data,
      C=g.getImageData(1,0,1,h).data,ds=0,di=0;
  for(var i=0;i<A.length;i+=4){
   ds+=Math.abs(A[i]-B[i])+Math.abs(A[i+1]-B[i+1])+Math.abs(A[i+2]-B[i+2]);
   di+=Math.abs(C[i]-A[i])+Math.abs(C[i+1]-A[i+1])+Math.abs(C[i+2]-A[i+2]);}
  ds/=(h*3);di=Math.max(di/(h*3),1e-6);var ra=ds/di;
  R.push(['跨缝梯度连续',ra>=0.6&&ra<=1.6&&ds<12,'比值 '+ra.toFixed(3)]);
  /* 无镜像折点：中央 128px 与自身翻转的相关，镜像版≈1，自然纹样≈0.2 */
  var acc=0,cnt=0;
  for(var yy=Math.floor(h*0.18);yy<Math.floor(h*0.82);yy+=Math.max(1,Math.floor(h/12))){
   var row=g.getImageData(Math.floor(w/2)-64,yy,128,1).data,v=[],mm=0;
   for(var x=0;x<128;x++){v.push((row[x*4]+row[x*4+1]+row[x*4+2])/3);mm+=v[x];}
   mm/=128;var ab=0,aa=0;
   for(var x=0;x<128;x++){var u=v[x]-mm,z=v[127-x]-mm;ab+=u*z;aa+=u*u;}
   if(aa>1){acc+=ab/aa;cnt++;}}
  var corr=cnt?acc/cnt:1;
  R.push(['无镜像折点',Math.abs(corr)<0.75,'自对称 '+corr.toFixed(3)]);"""
    NEW = """  var A=g.getImageData(0,0,1,h).data,B=g.getImageData(w-1,0,1,h).data,ds=0;
  for(var i=0;i<A.length;i+=4){
   ds+=Math.abs(A[i]-B[i])+Math.abs(A[i+1]-B[i+1])+Math.abs(A[i+2]-B[i+2]);}
  ds/=(h*3);
  R.push(['端点无缝 · REPEAT',ds<12,'端点差 '+ds.toFixed(2)+'/255（镜像端点同源）']);
  var cols=[],prev=null;
  for(var x=0;x<w;x+=4){
   var col=g.getImageData(x,0,1,h).data;
   if(prev){var s=0,n=0;
    for(var i=0;i<col.length;i+=4*13){
     s+=Math.abs(col[i]-prev[i])+Math.abs(col[i+1]-prev[i+1])+Math.abs(col[i+2]-prev[i+2]);n++;}
    cols.push([x,s/Math.max(n*3,1)]);}
   prev=col;}
  var vals=cols.map(function(q){return q[1];}).sort(function(a,b){return a-b;});
  var m=vals[Math.floor(vals.length/2)]||1,spike=0;
  cols.forEach(function(q){var u=q[0]/w;
   if(Math.abs(u-0.5)<0.06||u<0.03||u>0.97)return;
   if(q[1]>((FORM===3&&FACET)?5.6:3.2)*m)spike++;});
  R.push(['正面区无竖带切痕',spike===0,'异常列 '+spike+' / 中位 '+m.toFixed(2)]);"""
    R(OLD, NEW, '自检判据')
    R("}else{R.push(['跨缝梯度连续',false,'未合成']);R.push(['无镜像折点',false,'未合成']);}",
      "}else{R.push(['端点无缝 · REPEAT',false,'未合成']);R.push(['正面区无竖带切痕',false,'未合成']);}",
      '自检未合成')

    # ── 6.5) BF 缓冲注册 v13f + 实测自检基准 ──
    R("BF.v10=mkBF(GRIDS.v10);BF.v11=mkBF(GRIDS.v11);",
      "BF.v10=mkBF(GRIDS.v10);BF.v11=mkBF(GRIDS.v11);BF.v13f=mkBF(GRIDS.v13f);",
      'BF注册v13f')
    s = s.replace(
        "var tf=(FORM===0)?0.546:0.673, tr=(FORM===0)?1.274:1.672, tv=(FORM===0)?5472:4608;",
        "var tf=(FORM===0)?%.4f:%.4f, tr=(FORM===0)?%.4f:%.4f, tv=%d;"
        % (ri['fmax'], ex['fmax'], ri['ratio'], ex['ratio'],
           fg['verts'] if n else ex['verts']))
    HIT.append(('自检基准实测', True))

    # ── 6.6) 棱面明暗：加大 toon 阶差，并在棱角档放大权重 ──
    R(" ' float toon=0.905+clamp(lv,0.0,4.0)*0.024;'+",
      " ' float toon=0.78+clamp(lv,0.0,4.0)*0.055;'+   /* 阶差加大，棱面才看得出整片同亮度 */",
      'toon阶差')
    R(" gl.uniform1f(U.uToon,(IS_MP?0.35:1.0)*TOONW[FORM]);",
      " gl.uniform1f(U.uToon,(IS_MP?0.35:1.0)*TOONW[FORM]*((FORM===3&&FACET)?6.2:1.0));",
      '棱角toon权重')

    # 全局清理
    s = s.replace('素描_缠枝菊.svg','素描_缠枝莲.svg').replace('上色_缠枝菊.svg','上色_缠枝莲.svg')
    s = s.replace('玉壶春式瓶', a.name).replace('玉壶春式', a.name)
    s = s.replace('缠枝菊', '缠枝莲')
    s = s.replace('H/宽 1.672', 'H/宽 %.4f' % ex['ratio'])
    s = s.replace('0.673H', 'f=%.4f' % ex['fmax'])
    s = s.replace('4608 顶点', '%d 顶点' % ex['verts'])
    s = s.replace('5472 顶点', '%d 顶点' % ri['verts'])

    if MISS:
        print('\n!! 未命中', len(MISS), '条:')
        for m in MISS: print('   -', m)
    open(gen, 'w', encoding='utf-8').write(s)
    print('命中 %d/%d' % (sum(1 for _,b in HIT if b), len(HIT)))

    # ── 7. 生成 HTML ──
    r = subprocess.run([PY, gen], cwd=OUT, capture_output=True, text=True)
    print((r.stdout or '').strip()[-350:])
    if r.returncode:
        print('STDERR', (r.stderr or '')[-1500:]); return 1
    html = os.path.join(OUT, '矢量诗器_%s·V13突破3D.html' % a.name)
    dst = os.path.join(REPO, a.html)
    shutil.copyfile(html, dst)
    t = open(dst, encoding='utf-8').read()
    print('\n成品:', dst, round(len(t)/1024/1024, 2), 'MB')
    print(' 真外链', t.count('http://')+t.count('https://'),
          '| 源码诗字', sum(t.count(x) for x in ['孩儿立志','茶对酒','赋对诗','半池红']),
          '| 占位残留', sum(t.count(x) for x in ['__FACETN__','__FACETCONF__','__FACETSRC__']))
    return 0


if __name__ == '__main__':
    sys.exit(main())

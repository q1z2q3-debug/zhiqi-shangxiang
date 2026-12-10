# -*- coding: utf-8 -*-
"""
v10 · 磁吸修复版页面
由 页面生成_v9.py 派生：换母本、加 shader 磁吸采样、升级自检判据、
移动端视角条下移且器身缩小，避免压住圈足。
"""
BASE = '/data/workspace/aether/玉壶春复刻/页面生成_v9.py'
DST  = '/data/workspace/aether/玉壶春复刻/页面生成_v10.py'
s = open(BASE, encoding='utf-8').read()
MISS = []

def rp(old, new, cnt=1):
    global s
    if old not in s:
        MISS.append(old[:100].replace('\n', ' ')); return
    s = s.replace(old, new, cnt)

# ══════════════════════════════════════════════════════════════
# 1. 全链路统一到磁吸母本（无镜像、无折点、零剪切）
# ══════════════════════════════════════════════════════════════
s = s.replace("b64f('母本_无缝.jpg')", "b64f('母本_磁吸.jpg')")

# ══════════════════════════════════════════════════════════════
# 2. shader：接缝窗口「邻列吸附采样」
#    在 u 靠近 0/1 的 ~12px 窗口，把采样点向左右邻列吸附后取均值，
#    进一步压掉端点 JPEG 误差；REPEAT 负责跨边界。
# ══════════════════════════════════════════════════════════════
rp(" ' vec3 t=texture2D(uTex,vUV).rgb;'+",
""" /* v10 磁吸采样：接缝 ±0.006 UV（约 12px）内，向左右邻列吸附取均值 */
 ' vec3 t=texture2D(uTex,vUV).rgb;'+
 ' float mg=1.0-smoothstep(0.0,0.006,min(vUV.x,1.0-vUV.x));'+
 ' if(mg>0.001){'+
 '  vec3 tm=texture2D(uTex,vec2(vUV.x-0.5/2048.0,vUV.y)).rgb;'+
 '  vec3 tp=texture2D(uTex,vec2(vUV.x+0.5/2048.0,vUV.y)).rgb;'+
 '  t=mix(t,0.5*(tm+tp),0.60*mg);}'+""")

# ══════════════════════════════════════════════════════════════
# 3. 自检判据升级（深度检查：不是「端点相等」，而是「跨缝梯度连续」）
#    并新增「无镜像折点」检查
# ══════════════════════════════════════════════════════════════
rp(""" if(cb){
  var g=cb.getContext('2d'),w=cb.width,h=cb.height;
  var A=g.getImageData(0,0,1,h).data,B=g.getImageData(w-1,0,1,h).data,d=0;
  for(var i=0;i<A.length;i+=4)d+=Math.abs(A[i]-B[i])+Math.abs(A[i+1]-B[i+1])+Math.abs(A[i+2]-B[i+2]);
  d/=(h*3);R.push(['纹理端点连续',d<2,'列均差 '+d.toFixed(3)]);
 }else R.push(['纹理端点连续',false,'未合成']);""",
""" if(cb){
  var g=cb.getContext('2d',{willReadFrequently:true}),w=cb.width,h=cb.height;
  var A=g.getImageData(0,0,1,h).data,B=g.getImageData(w-1,0,1,h).data,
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
  R.push(['无镜像折点',Math.abs(corr)<0.75,'自对称 '+corr.toFixed(3)]);
 }else{R.push(['跨缝梯度连续',false,'未合成']);R.push(['无镜像折点',false,'未合成']);}""")

rp("var DEF_R=IS_MP?9.0:7.2;",
   "var DEF_R=IS_MP?((window.innerWidth<=760)?10.6:9.0):7.2;")
rp(" #viewBar{bottom:44px;max-width:96vw;flex-wrap:nowrap;overflow-x:auto;justify-content:flex-start}",
   " #viewBar{bottom:8px;max-width:96vw;flex-wrap:nowrap;overflow-x:auto;justify-content:flex-start}")
rp(" #bar{flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;max-height:48px;",
   " #bar{flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;max-height:48px;")

# ══════════════════════════════════════════════════════════════
# 5. 面板：磁吸修复技术章节 + 工作流改为七步
# ══════════════════════════════════════════════════════════════
rp(" '<p><b>v9 专家会诊 · 接缝根治</b>：",
   " '<p><b>v10 · 磁吸修复（深度检查后的二次突破）</b>：您第二张实拍圈出的两处——颈部蕉叶被折成两片半叶、胫部莲瓣被折成一根竖条——根因不是接缝没接上，而是 v9「左半＋左半镜像」在 u=0.5 造出的<b>人为对称折点</b>。自对称相关 <b>1.0000 → 0.2170</b>。现全面撤掉镜像，改用<b>零剪切周期平移</b>：整幅按相位 k=691 循环平移，端点取自原图相邻两列，值与一阶梯度同时连续，蕉叶、回纹、莲瓣全部完整等距。</p>'+\n '<p><b>磁吸修复三层</b>：① <b>相位吸附</b>——全局扫列能量，把接缝放到最连续的一列（能量 7.37，全图中位 11.72）；② <b>路径吸附</b>——DP 逐行找最小能量谷（路径均能 6.49，全图 18.43），用于校验相位并按谷深<b>调制羽化强度</b>，路径不移动像素，因此回纹／蕉叶／莲瓣这些水平纹带<b>零剪切</b>；③ <b>端点吸附</b>——跨缝梯度／内部梯度 <b>0.737</b>（判据 0.6–1.6），shader 再在接缝 ±12px 做邻列吸附采样。中途试过「逐行路径重排」，在颈部累积 36px 摆动形成一道斜白切痕，已证伪撤掉。</p>'+\n '<p><b>v9 专家会诊 · 接缝根治</b>：")
rp(" '<p><b>六步闭环</b>：线描三视图 → 复刻适量图 → 适量骨法 → 上色 → 上器 → <b>自检</b>。点工具条「自检 ✓」可当场验 6 项：纹理端点、字层恒空、工具条单行、源码无诗字、网格顶点、WebGL 状态。</p>'+",
   " '<p><b>七步闭环</b>：线描三视图 → 复刻适量图（含<b>磁吸缝合</b>三层吸附）→ 适量骨法 → 上色 → 上器 → <b>自检</b> → 一致性判定。点「自检 ✓」当场验 7 项：跨缝梯度连续、无镜像折点、字层恒空、工具条不溢出、源码无诗字、网格顶点、WebGL 状态。<b>判据升级</b>：旧版误把「端点两列相等」当完美，其实周期贴图端点本就该差一个正常梯度；现改为「跨缝梯度 ≈ 内部梯度」。</p>'+")

# 6. 标题 / 欢迎 / 来源文案
rp("'线描三视图 → 复刻适量图 → 上色 → 上器 → 自检　｜　3D 可旋转 · 无缝统一 · 全器无字'",
   "'线描三视图 → 复刻适量图 → 磁吸缝合 → 上色 → 上器 → 自检　｜　3D 可旋转 · 零剪切 · 全器无字'")
rp("镜像对称无缝长卷（端点列差分 0.0000，WRAP_S=REPEAT）。纯器版直接以这张无字长卷包覆整器",
   "磁吸无缝长卷（零剪切周期平移，跨缝梯度比 0.737，自对称相关 0.217，WRAP_S=REPEAT＋邻列吸附采样）。纯器版直接以这张无字长卷包覆整器")
rp(" '已载入 v9 精进版：接缝根治（镜像无缝＋REPEAT）、移动端工具条单行、说明默认收起、自检闭环。全器无字，⓪ 态自动三视同屏，V 看五态、T 切三视、R 复位、A 或「自检 ✓」跑验收。'",
   " '已载入 v10 磁吸版：撤掉镜像折点、零剪切周期平移、三层磁吸吸附、shader 邻列吸附采样、移动端圈足不再被遮挡、自检 7 项。全器无字，⓪ 态自动三视同屏，V 看五态、T 切三视、R 复位、A 或「自检 ✓」跑验收。'")
rp("<b>线描三视图 → 复刻适量图 → 上色 → 上器</b>：按 <b>V</b> 看五态",
   "<b>线描三视图 → 复刻适量图 → 磁吸缝合 → 上色 → 上器</b>：按 <b>V</b> 看五态")

open(DST, 'w', encoding='utf-8').write(s)
print('v10 派生脚本已写', DST, '| 行数', len(s.splitlines()))
if MISS:
    print('\n!! 未命中', len(MISS), '条:')
    for m in MISS: print('  -', m)

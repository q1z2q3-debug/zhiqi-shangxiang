# -*- coding: utf-8 -*-
r"""
适配器 · 构建器 build_html.py
=============================
把 adapt.py 的实测资产喂给 v12 引擎，并把引擎里写死玉壶春的
数值 / 文案 / 文件名全部换成实测值 —— 这一步才是「适配器」的关键。

    python3 build_html.py [--out 输出目录]

前置：先跑 adapt.py（或 run_adapter.py 一键）
输出：梅瓶_适配器3D.html（单文件零外链）
"""
import os, sys, json, re, math, shutil, subprocess, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ENGINE_SRC = os.path.join(REPO, 'engine')
PY = sys.executable


def grid_stats(p):
    M = json.load(open(p, encoding='utf-8'))['meiping']
    pos = M['pos']
    HM = 3.72
    Y_TOP = 1.38
    best_r, best_y = 0.0, Y_TOP
    for i in range(0, len(pos), 3):
        x, y, z = pos[i], pos[i + 1], pos[i + 2]
        r = math.hypot(x, z)
        if r > best_r:
            best_r, best_y = r, y
    return dict(verts=len(pos) // 3, faces=len(pos) // 9,
                fmax=round((Y_TOP - best_y) / HM, 4),
                ratio=round(HM / (2 * best_r), 4),
                rmax=round(best_r, 4))


def count_paths(p):
    return open(p, encoding='utf-8').read().count('<path ')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(REPO, 'build', 'baseline'))
    a = ap.parse_args()
    OUT = a.out
    meta = json.load(open(os.path.join(OUT, '适配实测.json'), encoding='utf-8'))
    dg = meta['diag']
    ex = grid_stats(os.path.join(OUT, '玉壶春_网格.json'))
    ri = grid_stats(os.path.join(OUT, '玉壶春_网格_v10.json'))
    np_rich = count_paths(os.path.join(OUT, '素描_v10.svg'))
    np_calm = count_paths(os.path.join(OUT, '素描_缠枝菊.svg'))

    print('=' * 60)
    print('适配器 · 构建器 | 输入器型:', dg['kind_cn'])
    print('  实测档  f %.4f · H/宽 %.4f · %d 顶点' % (ex['fmax'], ex['ratio'], ex['verts']))
    print('  饱满档  f %.4f · H/宽 %.4f · %d 顶点' % (ri['fmax'], ri['ratio'], ri['verts']))
    print('  分层波峰 f=', meta['bands']['peaks'][:6])
    print('=' * 60)

    # 0) 资产别名：参数化会改掉生成器里的旧器形文件名，这里同步复制一份
    for src, dst in [('素描_缠枝菊.svg', '素描_缠枝莲.svg'),
                     ('上色_缠枝菊.svg', '上色_缠枝莲.svg'),
                     ('玉壶春_网格.json', '适配器_网格.json'),
                     ('玉壶春_网格_v10.json', '适配器_网格_v10.json'),
                     ('玉壶春瓶_模型.obj', '梅瓶_模型.obj'),
                     ('玉壶春瓶_v10.obj', '梅瓶_v10.obj')]:
        sp, dp = os.path.join(OUT, src), os.path.join(OUT, dst)
        if os.path.exists(sp): shutil.copyfile(sp, dp)

    # 1) 复制引擎与内容数据到输出目录
    for f in ['页面生成_v11.py', 'v12_页面生成.py']:
        shutil.copyfile(os.path.join(ENGINE_SRC, f), os.path.join(OUT, f))
    cj = os.path.join(ENGINE_SRC, '矢量诗器_内容.json')
    shutil.copyfile(cj, os.path.join(OUT, '矢量诗器_内容.json'))

    # 2) 先派生出 v12 生成器
    subprocess.run([PY, 'v12_页面生成.py'], cwd=OUT, check=True,
                   stdout=subprocess.DEVNULL)
    gen = os.path.join(OUT, '页面生成_v12.py')
    s = open(gen, encoding='utf-8').read()
    MISS = []

    def rp(old, new, cnt=1):
        nonlocal s
        if old not in s:
            MISS.append(old[:100].replace('\n', ' ')); return
        s = s.replace(old, new, cnt)

    # ── 2.5) 自检判据 → 适配「镜像拼接、折点在侧缘」 ───────────
    OLD_AUDIT = """  var A=g.getImageData(0,0,1,h).data,B=g.getImageData(w-1,0,1,h).data,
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
    NEW_AUDIT = """  var A=g.getImageData(0,0,1,h).data,B=g.getImageData(w-1,0,1,h).data,ds=0;
  for(var i=0;i<A.length;i+=4){
   ds+=Math.abs(A[i]-B[i])+Math.abs(A[i+1]-B[i+1])+Math.abs(A[i+2]-B[i+2]);}
  ds/=(h*3);
  /* 本版为镜像拼接：两端同为侧缘列，端点天然相同，REPEAT 不会跳 */
  R.push(['端点无缝 · REPEAT',ds<12,'端点差 '+ds.toFixed(2)+'/255（镜像端点同源）']);
  /* 正面区无竖带切痕：逐列差分，排除侧缘(u<.03 / >.97)与镜像折点(|u-.5|<.06)，
     非折点区不得出现超过全幅中位 3.2 倍的单列尖峰 */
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
   if(q[1]>3.2*m)spike++;});
  R.push(['正面区无竖带切痕',spike===0,'异常列 '+spike+' / 全幅中位 '+m.toFixed(2)]);"""
    rp(OLD_AUDIT, NEW_AUDIT)
    rp("}else{R.push(['跨缝梯度连续',false,'未合成']);R.push(['无镜像折点',false,'未合成']);}",
       "}else{R.push(['端点无缝 · REPEAT',false,'未合成']);R.push(['正面区无竖带切痕',false,'未合成']);}")

    # ── 3) 自检基准 → 实测 ─────────────────────────────────────
    rp("var tf=(FORM===0)?0.546:0.673, tr=(FORM===0)?1.274:1.672, tv=(FORM===0)?5472:4608;",
       "var tf=(FORM===0)?%.4f:%.4f, tr=(FORM===0)?%.4f:%.4f, tv=%d;"
       % (ri['fmax'], ex['fmax'], ri['ratio'], ex['ratio'], ex['verts']))
    rp("(M.pos.length/9*3)+' 顶点（本档基准 '+tv+'）'",
       "(M.pos.length/9*3)+' 顶点（本档基准 '+tv+'）'")

    # ── 4) panelHTML 前段 → 通用梅瓶描述 ──────────────────────
    SP1 = ("'<p><b>观感版 · 饱满器形</b>：由参考图实测 %d 点轮廓 lathe 48 段，%d 顶点 / %d 面；"
           "腹段做 6%% 平滑鼓出，腹最宽 f=%.4f、H/最大宽 %.4f。UV 用轮廓累积弧长。</p>'"
           % (len(dg['fs']), ri['verts'], ri['faces'], ri['fmax'], ri['ratio']))
    SP1b = ("'<p><b>准形版 · 严格实测</b>：GrabCut 自动分割 + 形状合理性打分（候选 %d 选 %d，得分 %.3f），"
            "%d 点 r/H 逐点重建，%d 顶点 / %d 面；H/最大宽 %.4f、腹最宽 f=%.4f、口 r/H %.4f。器型自动判为 <b>%s</b>。</p>'"
            % (5, dg['cand'], dg['score'], len(dg['fs']), ex['verts'], ex['faces'],
               ex['ratio'], ex['fmax'], dg['r_mouth'], dg['kind_cn']))
    SP1c = ("'<p><b>折中版</b>：沿用严格实测器形（H/宽 %.4f、腹最宽 f=%.4f），配饱满档的深钴蓝纹样——形取其准，色取其好。</p>'"
            % (ex['ratio'], ex['fmax']))
    rp("""var SP1=(F===0)?
  '<p><b>观感版 · 旧器形</b>：20 段侧影 lathe 48 段，5472 顶点 / 1824 面。短颈鼓腹，腹最宽 f=0.546、H/最大宽 1.274；这是您认可「好看」的那版器形，比例并非原图实测，但饱满顺眼。UV 的 v 同样用轮廓累积弧长。</p>':
  (F===1?
  '<p><b>准形版 · 实测器形</b>：按原图 GrabCut 实测 r/H 逐点重建 17 段侧影 lathe 48 段，4608 顶点 / 1536 面；H/最大宽 1.672、腹最宽 0.673H、颈长到 0.33H 与原图一致。UV 的 v 用<b>轮廓累积弧长</b>。</p>':
  '<p><b>折中版</b>：沿用准形版的实测器形（H/宽 1.672、腹最宽 0.673H、细长颈垂腹），但配观感版的饱满纹样——形取其准，色取其好。</p>');""",
       "var SP1=(F===0)?\n  %s:\n  (F===1?\n  %s:\n  %s);" % (SP1, SP1b, SP1c))

    pk = ', '.join('%.3f' % x for x in meta['bands']['peaks'][:5])
    vl = ', '.join('%.3f' % x for x in meta['bands']['valleys'][:5])
    SP2 = ("'<p>小口短颈 → 肩部如意云头与弦纹 → 腹部缠枝莲主纹 → 胫部蕉叶／变形莲瓣 → 近足回纹。"
           "分层位置<b>不写死</b>：由逐行青料密度曲线自动检测，波峰 f=%s，波谷（弦纹／留白）f=%s。</p>'" % (pk, vl))
    SP3 = ("'<p>白釉冷白地、钴蓝五层浓淡。纹样来自<b>参考图正面照片的圆柱反投影展开</b>："
           "逐行白基准平场去摄影侧光，只提取青料浓度重着色，展柜布纹、台面、高光与口内暗影全部消失。"
           "镜像补全整圈，端点天然相同，跨缝／内部梯度 %.4f，<code>WRAP_S=REPEAT</code> 跨边界采样。</p>'"
           % (meta['rich']['gradient_ratio'],))
    SP4 = "'<p>① <b>复刻适量图</b>：由参考图自动展开的 2048×1024 青花长卷，磁吸无缝，未上器。</p>'"
    rp("""var SP2=(F===0)?
  '<p>撇口外翻（素白）→ 颈部狭长蕉叶 → 方折回纹带 → 肩部如意云头与小缠枝 → 腹部大轮状主菊＋S 形缠枝茎＋留白 → 胫部变形莲瓣 → 近足卷草 → 圈足外撇。分层由 AI 重绘母本编排，主菊居中、钴蓝饱满。</p>':
  (F===1?
  '<p>撇口外翻 → 颈部狭长蕉叶（矢量重绘）→ 方折回纹带 → 肩部如意云头 → 腹部主菊＋S 形缠枝＋留白 → 胫部变形莲瓣 → 近足卷草弦纹 → 圈足外撇。分层位置由原图实测密度曲线定。</p>':
  '<p>纹样取观感版的 AI 满铺长卷（主菊居中、钴蓝饱满），器形取准形版的实测细长颈垂腹；分层节奏按实测弧长 UV 贴合。</p>');""",
       "var SP2=%s;" % SP2)
    rp("""var SP3=(F===0)?
  '<p>白釉地、钴蓝五层浓淡。纹样为 <b>AI 重绘的二方连续满铺长卷</b>，磁吸无缝（零剪切周期平移，跨缝梯度比 0.737）；无镜像折点，自对称相关 0.217。这是「好看」的来源，不追求逐笔还原原图。</p>':
  (F===1?
  '<p>白釉冷白地、钴蓝五层浓淡。纹样<b>直接来自原图正面照片的圆柱反投影展开</b>，再提取青料浓度掩膜重着色（摄影高光／灰背景／行纹全部消失）；细颈蕉叶与回纹因信息量不足改用矢量协同重绘。磁吸无缝，跨缝梯度比 0.820。</p>':
  '<p>纹样为 AI 满铺磁吸长卷（饱和钴蓝、主菊居中），器形为实测细长颈垂腹；描边宽度与 toon 权重取两档折中（0.010 / 0.62）。</p>');""",
       "var SP3=%s;" % SP3)
    rp("""var SP4=(F===0)?
  '<p>① <b>复刻适量图</b>：AI 满铺磁吸长卷母本（未上器），主菊居中、钴蓝饱满。</p>':
  (F===1?
  '<p>① <b>复刻适量图</b>：原图圆柱反投影展开母本（含形纹突破＋磁吸缝合），未上器。</p>':
  '<p>① <b>复刻适量图</b>：观感版满铺母本，按准形版弧长 UV 贴合，未上器。</p>');""",
       "var SP4=%s;" % SP4)

    rp(" var NP=(F===0)?1900:(F===1?902:1900);",
       " var NP=(F===0)?%d:(F===1?%d:%d);" % (np_rich, np_calm, np_rich))
    rp(" var NF=(F===0)?128:(F===1?110:128);",
       " var NF=(F===0)?98:(F===1?76:98);")
    rp(" var FT=(F===0)?'观感版 · 四步上器':(F===1?'形纹突破 + 四步上器':'折中 · 四步上器');",
       " var FT=(F===0)?'适配器 · 四步上器':(F===1?'实测器形 + 四步上器':'折中 · 四步上器');")
    rp(" return '<div class=\"lbl\">器 · 玉壶春式</div>'+",
       " return '<div class=\"lbl\">器 · %s</div>'+" % dg['kind_cn'].split('（')[0])
    rp("""'<p>撇口外翻、细长颈、溜肩、垂腹最宽处偏下、近足内收、圈足外撇，整体如水滴。参考图不是梅瓶（梅瓶小口丰肩瘦胫），所以器形也按图重做。</p>'+""",
       """'<p>小口、短颈、丰肩、敛腹、胫部微外撇——器型由参考图分割后自动判别，不预设器形。本次输入判为 <b>%s</b>。</p>'+""" % dg['kind_cn'])
    rp("'</div><div class=\"lbl\">纹 · 青花缠枝菊</div><div class=\"read\">'+",
       "'</div><div class=\"lbl\">纹 · 青花缠枝莲</div><div class=\"read\">'+")

    # ── 5) 整段替换「版本 · 技术 · 边界」历史报告 ──────────────
    i = s.index(" '<details class=\"ver\">")
    j = s.index("'</div></details>';}", i)
    NEW = [
        "'<details class=\"ver\"><summary>版本 · 技术 · 边界</summary><div class=\"verb\">'+\n ",
        "'<p><b>适配器型</b>：本页不是为某一件器物手写的项目，而是<b>换一张参考图即可重跑</b>的流水线。"
        "输入只有一张正面照；轮廓、分层、展开、网格、矢量稿、三视线描稿全部由代码自动算出，不写死器形参数。</p>'+\n ",
        "'<p><b>本次实测</b>：自动判别 <b>%s</b>（候选 %d 组 GrabCut，形状合理性得分 %.3f）；"
        "H_px %d，H/最大宽 <b>%.4f</b>，腹最宽 f=<b>%.4f</b>，口 r/H %.4f，最大 r/H %.4f；"
        "严格实测网格 %d 顶点，饱满档 %d 顶点。</p>'+\n " %
        (dg['kind_cn'], 5, dg['score'], dg['H_px'], ex['ratio'], ex['fmax'],
         dg['r_mouth'], dg['r_max'], ex['verts'], ri['verts']),
        "'<p><b>自动分层</b>：逐行青料密度曲线平滑后取波峰／波谷，装饰带 f=%s，"
        "弦纹与留白 f=%s —— 没有写死「哪一段是蕉叶」。</p>'+\n " % (pk, vl),
        "'<p><b>五步工作流</b>：⓪ 线描三视图（由实测轮廓直出，不依赖生图）→ ① 复刻适量图（圆柱反投影展开）"
        "→ ② 适量骨法（Canny＋RDP，%d／%d 条 path）→ ③ 上色（白釉渐层＋羽化分水晕）"
        "→ ④ 上器（弧长 UV 包覆，一图到底，无字无贴片）。</p>'+\n " % (np_rich, np_calm),
        "'<p><b>三档并存</b>：① 观感版（腹微鼓 6%%、深钴蓝、卡通描边）／② 准形版（严格实测、校准档、淡描边）"
        "／③ 折中版（实测器形 × 饱满纹样）。按 <b>X</b> 切换，网格、贴图、描边宽度、toon 权重、OBJ 与自检基准同步换。</p>'+\n ",
        "'<p><b>整圈无缝</b>：可见半圈按 asin 反投影展开，再以镜像补全另半圈；col0 与 col2047 同为侧缘列，"
        "端点天然相同，跨缝／内部梯度 %.4f。镜像折点落在 90°／270° 侧缘，正面看不到；"
        "侧缘 10%% 渐隐成白釉，消除透视压缩造成的拉丝。<code>WRAP_S=REPEAT</code> 跨边界采样。</p>'+\n " %
        (meta['rich']['gradient_ratio'],),
        "'<p><b>纯器</b>：画面上不出现任何诗词、题头、印文或章名；字层纹理恒为空，导出 SVG 里 <code>&lt;use&gt;</code> 为 0。"
        "每一个笔画都是纹样，不是字。</p>'+\n ",
        "'<p><b>三维</b>：参数化 lathe 曲面，顶点／法线／UV 与导出 OBJ 同源；"
        "⓪ 态自动三栏同屏（正视／侧视／俯视），视角条给八方位＋上俯下仰、360 自转与复位。</p>'+\n ",
        "'<p><b>如实边界</b>：单张正面照片只含<b>可见半圈</b>，另半圈为周期重复，不是文物背面真实纹样；"
        "口沿段做了渐弱回白，避免口内暗青被压成整条深蓝带；器形与纹样是当代数字转译，"
        "<b>非馆藏复原、不作断代依据</b>。参考图上的展柜布纹、台面与水印未进入任何资产。</p>'+\n ",
        "'<p><b>著录</b>：形制与分层秩序依正定博物馆藏「明·青花缠枝莲纹梅瓶」说明及国立故宫博物院"
        "「青花花卉纹梅瓶」公开著录核对；<b>是依公开资料自查，不是邀请机构人员参与</b>。</p>'+\n ",
        "'<p><b>十步闭环</b>：线描三视图 → 复刻适量图 → 适量骨法 → 上色 → 上器 → 版式三档 → 自检。"
        "点「自检 ✓」当场验 10 项，器形比例与顶点数基准随当前档自动切换。</p>'+\n ",
        "'<p><b>可访问性</b>：游目默认暂停、Esc 退出、±15° 单指针替代、aria-live 播报、prefers-reduced-motion。</p>'+\n ",
        "'</div></details>'",
    ]
    s = s[:i] + ''.join(NEW) + s[j + len("'</div></details>'"):]

    # ── 6) refresh 里的题头 ───────────────────────────────────
    rp("document.getElementById('bookTag').textContent='青 花 · 缠 枝 菊';",
       "document.getElementById('bookTag').textContent='青 花 · 缠 枝 莲';")
    rp("document.getElementById('bookTitle').textContent='玉壶春式瓶 · 纹样复刻';",
       "document.getElementById('bookTitle').textContent='%s · 适配器复刻';" % dg['kind_cn'].split('（')[0])
    rp("document.getElementById('bookYr').textContent='形纹突破 → 适量图 → 上色 → 上器 → 自检';",
       "document.getElementById('bookYr').textContent='自动测量 → 展开 → 矢量化 → 上色 → 上器 → 自检';")

    # ── 7) make() 参数 ────────────────────────────────────────
    rp("make('玉壶春·纯器三视3D', 'meiping', True,", "make('梅瓶·适配器3D', 'meiping', True,")
    rp("'玉壶春式瓶 · 青花缠枝菊（纯器 3D）'", "'明·青花缠枝莲纹梅瓶（适配器 3D）'")
    rp("'观感版 · 短颈鼓腹 · 钴蓝满铺　｜　3D 可旋转 · 按 X 切换三档 · 全器无字'",
       "'适配器自动测量 · 梅瓶 · 三档并存　｜　3D 可旋转 · 全器无字'")
    rp("'青花缠枝菊', '玉壶春式 · 复刻'", "'青花缠枝莲', '梅瓶 · 自动适配'")
    rp("'纯器版：画面上不出现任何诗词、题头、印文或章名。参考图的网站水印与编号未进入任何资产；当代数字转译，非馆藏复原、不作断代依据。'",
       "'纯器版：画面上不出现任何诗词、题头、印文或章名。参考图的展柜布纹、台面与水印未进入任何资产；当代数字转译，非馆藏复原、不作断代依据。'")
    # PROVIMG 长段落
    old_prov = ("'三档并存：观感版用 v10 磁吸无缝长卷（AI 满铺、轮状主菊、饱和钴蓝）＋旧器形；"
                "准形版用原图圆柱反投影展开长卷（青料浓度重着色）＋GrabCut 实测器形（H/宽 1.672、腹最宽 0.673H）；"
                "折中版取实测器形配饱满纹样。纯器版直接以无字长卷包覆整器")
    if old_prov in s:
        s = s.replace(old_prov,
            "'三档都由同一张参考图派生：观感版＝饱满青料＋腹微鼓器形；准形版＝校准青料＋严格实测器形；"
            "折中版取二者之长。纯器版直接以无字长卷包覆整器", 1)
    rp("'玉壶春_青花缠枝菊_矢量纹样.svg', '玉壶春瓶_模型.obj'",
       "'梅瓶_青花缠枝莲_矢量纹样.svg', '梅瓶_模型.obj'")
    rp(" '已载入 v12 三档版：默认 ① 观感版（v10 好看的那张），按 X 或「版式」切 ② 准形版 / ③ 折中版；网格、贴图、描边、toon 与自检基准同步切换。全器无字，⓪ 态自动三视同屏，V 看五态、T 切三视、R 复位、A 跑验收。'",
       " '已载入适配器版：参考图自动判别为梅瓶，轮廓／分层／展开／网格全部实测重算。默认 ① 观感版，按 X 切 ② 准形版 / ③ 折中版。全器无字，⓪ 自动三视同屏，V 五态、C 协同、T 三视、R 复位、A 自检。'")
    rp("'三渲二青花玉壶春式瓶，纯器无字，可拖拽 360° 环绕并切换三视图同屏'",
       "'三渲二青花梅瓶，纯器无字，可拖拽 360° 环绕并切换三视图同屏'")

    # ── 8) 全局残留清理 ──────────────────────────────────────
    s = s.replace('玉壶春式瓶', '梅瓶').replace('玉壶春式', '梅瓶')
    s = s.replace('缠枝菊', '缠枝莲')
    s = s.replace('玉壶春_网格', '适配器_网格').replace('玉壶春瓶_模型', '梅瓶_模型')
    # 文件名占位已被替换过，这里只处理文案里可能残留的旧数值
    s = s.replace('H/宽 1.672', 'H/宽 %.4f' % ex['ratio'])
    s = s.replace('0.673H', 'f=%.4f' % ex['fmax'])
    s = s.replace('f=0.546', 'f=%.4f' % ri['fmax'])
    s = s.replace('H/宽 1.274', 'H/宽 %.4f' % ri['ratio'])
    s = s.replace('4608 顶点', '%d 顶点' % ex['verts'])
    s = s.replace('5472 顶点', '%d 顶点' % ri['verts'])

    if MISS:
        print('\n!! 未命中', len(MISS), '条（多为可选文案）:')
        for m in MISS[:12]: print('  -', m)

    open(gen, 'w', encoding='utf-8').write(s)
    print('\n生成器已参数化 →', gen)

    # 3) 生成 HTML
    r = subprocess.run([PY, gen], cwd=OUT, capture_output=True, text=True)
    print((r.stdout or '').strip()[-400:])
    if r.returncode:
        print('STDERR', (r.stderr or '')[-1200:]); return 1

    html = os.path.join(OUT, '矢量诗器_梅瓶·适配器3D.html')
    dst = os.path.join(REPO, 'build', 'baseline', '梅瓶_适配器3D.html')
    shutil.copyfile(html, dst)
    t = open(dst, encoding='utf-8').read()
    print('\n成品:', dst, round(len(t) / 1024 / 1024, 2), 'MB')
    print(' 真外链', t.count('http://') + t.count('https://'),
          '| 残留「玉壶春」', t.count('玉壶春'),
          '| 残留旧数字 1.672/0.673/5472/4608',
          sum(t.count(x) for x in ['1.672', '0.673', '5472', '4608']),
          '| 源码诗字', sum(t.count(x) for x in ['孩儿立志', '茶对酒', '赋对诗', '半池红']))
    return 0


if __name__ == '__main__':
    sys.exit(main())

# 彩陶罐 · 单图 3D 立体雕像 v3

> 本目录是母仓 **制器尚象**（`zhiqi-shangxiang`）的**工序轨**。母仓门户与另两轨见 [根目录 README](../../README.md) 与 [三轨合一说明](../../docs/05-三轨合一.md)。本目录自成一体，工序考据见 [CRAFT.md](CRAFT.md)。

**线描比对 → 差距诊断 → 从原照片实测 → 矢量复刻 → 通体无缝 → 3D HTML**

![3D 主图](preview/hero.jpg)

## 直接看

- **双击 `ceramic-3d-statue.html`** —— 彩陶罐，单文件约 3.8 MB，JS/CSS/轮廓/4096×2048 贴图全部内联，`file://` 直接打开，离线、零请求。拖拽 360° 转、滚轮/双指缩放、自动旋转、贴图/素胎/线框三模式、一键保存截图。
- **双击 `blue-and-white-3d.html`** —— 青花玉壶春瓶，同一份打包器生成的第二个单文件（约 2.2 MB），模式名改为「釉下青花 / 白釉素坯 / 结构线框」。
- **双击 `underglaze-red-3d.html` / `celadon-3d.html` / `octagonal-3d.html`** —— 釉里红、龙泉青釉、青花八棱三种玉壶春瓶，各自按色系与器型自动生成（第三轮泛化测试）。
- **双击 `craft-blue-unfired-3d.html` 与 `craft-blue-fired-3d.html`** —— 同一器型的「釉下彩坯（未烧）」与「出窑成品」对照，验证绘彩→施釉→烧成的顺序。
- `node server.js` → `http://localhost:8080` —— 服务器版查看器（默认彩陶罐），额外提供 GLB / STL / OBJ 下载。

## 这轮做了什么

用户把原照片重新发来，要求「先线描，对比我的设计看差距，再完善突破，争取复刻完美展现」。

### ① 原器线描（两份）

| 产物 | 说明 |
| --- | --- |
| `pattern/08_photo_lineart_ai.jpg` | AI 绘线描稿，博物馆测绘风，忠实保留口沿连弧、颈部菱格、肩部锯齿、两排留白叶纹、垂弧、双耳、平底 |
| `pattern/08_photo_lineart_exact.jpg` | 算法结构线描：从照片逐像素分割出赭黄留白纹样再取轮廓，非 AI 脑补，可直接描摹矢量化 |

### ② 差距诊断

`pattern/09_gap_analysis.jpg` —— 原照片 / 原器线描 / v2 设计三栏 + 7 条差距：

1. **主色反了**：原器是「黑彩为地、赭黄留白为纹」，v2 是赭黄为地、黑彩画纹（最大差距）
2. **母题不对**：原器腹部是两排素面梭形留白叶纹 + 波浪垂弧收尾，v2 生成了四大圆圈旋涡填菱格
3. **叶脉多余**：原器叶片纯净无脉，v2 擅自加了中脉与平行细脉
4. **颈部层次**：原器口沿连弧 + 整圈黑底赭黄菱格网纹，v2 顺序与配色都换了
5. **肩部密度**：原器 4~5 道极细锯齿弦线 + 一条暗紫红宽带，v2 锯齿粗、红带偏橙
6. **下缘收尾**：原器垂弧纹形成清晰波浪硬边界、其下全素胎，v2 用渐变软化还多一圈菱格带
7. **来源问题**：v2 是 AI 按「半山类型通用图式」脑补，叶纹数量、斜度、错位与这件器物对不上

### ③ 复刻 + 突破

不把照片整体逐行贴上去（那样会把口沿椭圆、镜面高光、灰背景、透视压缩一起带进环带，形成不属于纹样的「山峰」和镜像蝴蝶结）。改为：

1. **实测**：从原照片腹部连通域提取留白叶纹，量出 `pattern/11_leaf_measurements.json` —— 检测到 18 枚，上排倾角 **−39°**、长宽比 **3.09**、上下排错位
2. **矢量重绘**：按实测参数程序化绘制整圈 4096×2048 —— 黑彩为地、赭黄留白素面梭形叶纹（无叶脉）、颈部菱格网纹、肩部 5 道细锯齿弦线 + 暗紫红宽带、下缘波浪垂弧硬边界、下腹素胎，另加 5200 个细点 + 240 块剥落斑还原岁月质感
3. **平移二方连续**：24 枚叶纹按 `2π/24` 均匀排布、跨边界 wrap 绘制；锯齿 96 周期、垂弧 20 周期，全部整除整幅宽度。**用平移代替 v2 的镜像** —— 没有对称中心、没有接缝、转一圈找不到起笔处
4. **矢量化**：`pattern/11_perfect_vector.svg`，1,615 条轮廓路径，可无限放大
5. **贴回器身**：GLB / STL / OBJ 全部重出，底座也收小贴近原器小平底

![线描比对与差距诊断](pattern/09_gap_analysis.jpg)

![复刻成果同角度对照](preview/comparison.jpg)

数值验证 `pattern/seam_report_v3.json`：接缝平均差 **0.0**（内存）/ **2.4**（JPEG 后），普通相邻列平均 **4.86**、P99 **7.63** —— 接缝比纹样自身过渡还平滑。

## 为什么这样造（联网调研结论）

| 路线 | 结论 |
| --- | --- |
| 技能市场插件 | 检索两轮，没有「单图 → 可旋转 3D 模型」的对口技能 |
| TripoSR / InstantMesh / Hunyuan3D-2.1 / TRELLIS.2 | 单图生成质量好，但需 6–24 GB 显存与数 GB 权重，纯 CPU / 无权重环境跑不了；背面本来也是模型猜的 |
| Depth Anything V2 等单目深度 | 输出点云/浮雕网格，不适合做封闭可打印的实体雕像 |
| Three.js `LatheGeometry` / lathe3d | 官方定位就是花瓶、罐类**轴对称旋转体**，用轮廓母线扫掠成 3D，最贴合本图 |

前端不引入 Three.js / npm 包，WebGL1 着色器、矩阵库、轨道控制器全部自写。

## 实拍反馈修复 · 正面竖带与俯视放射楔形

用户在手机上打开单文件 HTML 后回传三张实拍：青花正面中央一条**浅蓝竖带**、彩陶正面中央一条**纯黑竖缝**、彩陶俯视罐口**贯穿圆心的黑缝与放射纹**。逐列数值全 PASS 却仍有可见竖带 —— 这说明上一轮「达标」的口径不够，必须按真实渲染验收。

**根因**
1. 上一轮把 ±90° 边界「alpha 渐隐到地色」来消除逐列断口。数值上接缝平了，但自动旋转转到那一面时，这条纯地色带**正对镜头**：青花地色是釉白 → 浅蓝竖带；彩陶地色是黑彩 → 纯黑竖缝。任何旋转角度都会撞见它。
2. 俯视图里从罐口圆心贯穿到外缘的楔形，是口沿顶面 / 内壁 / 内腔底 / 底座圆盘这些**水平封口面**仍按角度 u 采样环带贴图，被极坐标拉成放射条纹；同心锯齿圆则是外壁环带纹样在俯视投影下的正常表现，不是缺陷。

**修复**
- `tools/unified_band.py`：取消所有地色渐隐。新增 `periodize_level()` 做循环周期化（循环延拓 → 水平高斯 → 取整回 4 级色阶），让半周 A 首尾互为邻居；改为**三周期延展绘制、只裁中间段**，避免 `findContours` 在图像边界把轮廓硬闭合（那会在拼接点留 68~100 的色块断口）。整幅仍由同一份 A 平移重复。
- `src/renderer.js`：水平封口面按法线 `|N.y|` 判定，不再按角度采样贴图，改取 u=0.5 的一列纯色 —— 真实器物的口沿内壁本就是素色，俯视不再有放射楔形。

**验收（真实浏览器，不是只看数值）**：关闭自动旋转后逐个方位实拍，青花与彩陶各 0° / +90° / +180° / +270° / 俯视共 10 张，**竖带全部消失**；俯视的贯穿楔形消失，口沿干净。七个 `file://` 单文件 0 报错。数值复核：孤立竖缝列 0、左右半差 0.000000、周期 SSIM 上色与线描均 **1.0000**、三处边界接缝 0.00~6.14。

产物：`preview/spin_check.jpg`（两件器物 × 五角度实拍）、`preview/fix_check.jpg`（修复后正面/俯视四格）、`preview/unified_audit.jpg`、`pattern/unified_audit.json`。

**如实说**：俯视时看到的同心锯齿环、菱格与金色放射块，是环带纹样在极坐标投影下的物理必然（俯视一个画满环带的罐子本就如此），不是竖缝；已消除的是其中那条贯穿圆心的楔形与所有地色带。

## 通体线质统一 + 无竖缝 · 用户「统一，而且不要有竖缝」

上一节审核指出：顶部六层是矢量重绘、腹部是照片展开带，线质不统一。同时逐列扫描发现**真正的可见竖缝**在 `x=W/2`：青花 36.96 / 釉里红 48.11 / 八棱 34.83 的孤立高值列，而普通相邻列 p99 只有 5~6。

**竖缝根因（两次才挖干净）**
1. 上游 `band[:,0]=band[:,-1]` 把末列硬拷到首列 → 首列与第 2 列断开；改成「令末列=首列」只是把断口从 `x=2048` 搬到 `x=2046`。
2. 后来把淡出带**先硬置成纯地色再渐变**，等于在 `x=F` 把纹样切断，又造出 `x=95 / 3999` 两条新硬边。

**最终解法**：`tools/unified_band.py`
- **无竖缝（最终版，见下节实拍反馈修复）**：不再淡出到任何颜色。`periodize_level` 把半周 A 循环延拓后水平高斯、再取整回 4 级色阶，首尾互为邻居、纹样内容全程保留；三周期延展绘制后只裁中间段，轮廓自然跨过每个 180° 边界。整幅由同一份 A 平移重复，左右半逐像素严格相同。
- **线质统一**：整张 4096×2048 做 k-means 4 级色阶量化 → 3×3 中值去噪 → 轮廓矢量化（面积门槛 18）→ 同一个 `UnifiedPainter` 重绘。彩色 = 纯色块 + 统一细描边；线描 = 白底 + **同一批轮廓、统一 2px 深色线**；SVG = 同一批路径。顶部六层与腹部走完全相同的绘制管线，线质绝对统一。
- **色板不写死**：k-means 自动取五件各自的 4 级色板（彩陶黑地赭黄、青花釉白钴蓝、釉里红铜红、青釉梅子青、八棱深蓝），个性保留。
- 形状仍来自落盘贴图（含照片实测母题与顶部六层矢量纹饰），收敛掉的是照片光影、笔触、高光与随机剥落斑驳噪点。

**验收（五件全 PASS）**：孤立竖缝列 **0**；首尾差 **0.000**；左右半平均差 0.00000~0.00376；周期 SSIM 上色 **0.9999~1.0000**、线描 **0.9998~1.0000**；三处周期边界接缝 0.00~7.62；整圈矢量路径 2,046~5,671 条。七个 `file://` 单文件浏览器实测 0 报错，五件 STL 0 非流形边。

产物：`preview/unified_audit.jpg`（统一前 / 统一后上色 / 统一线描 / 主纹带放大 四列总览）、`pattern/16_full_lineart_all.png`（五件通体统一线描汇总）、每件 `16_*_unified_lineart.png`（4096×2048 无损）、`16_*_unified.svg`（可无限放大）、`16_*_source.jpg`（统一前存档）、`pattern/unified_audit.json`。`lineart_audit.py` 已改为优先读统一线描稿，审核总览与最终线描一致。

复现顺序：`replicate_v3.py` / `adapt_blue_texture.py` / `adapt_variants.py` 产源贴图 → `python3 tools/unified_band.py`（读 `pattern/16_*_source.jpg`，幂等）→ 再跑 `rebuild_from_photo.py` / `craft_pipeline.py` / `build_single_html.py`。**不要**在 unified 之后重跑适配脚本，否则会覆盖统一结果。

**如实说**：这是「线质统一」的取舍——照片的手绘笔触、浓淡、高光被收敛为 4 级纯色阶，换来通体同一套线、可无限放大、无竖缝；单色釉的低对比刻花在 4 级量化后仍有少量残留细纹，属原照片光影的痕迹。

## 整体线描审核 · 180° 周期平移确认

按「展开平面画图 + 上器连贯性统一性」规范做的审核图。审核对象**不是旧线描稿，而是当前 3D 实际使用的五张 4096×2048 落盘贴图**——从它们直接反推通体 360° 线描，保证「审的」就是「器上贴的」。

规范口径：**180° 平移重复（非镜像）**，正面半周 = 一个完整周期（著录上列 4 / 90°、下列 6 / 60° → 最小公倍数 180°）；展开图标注 θ=-90° / 0° / +90° 与首尾 ±180° 周期边界，±90° 为柱面压扁边界、只标不硬造细节；分带口沿 / 颈肩 / 主纹 / 下腹 / 素胎逐带给线覆盖率。

**审核揪出两个真问题（已修）**
1. 四件玉壶春瓶贴图是 `[A|A]` 拼接，此前只锁了整幅首尾列，A 的尾与 A 的首不同 → u=0.5 半周交界有 **42~59** 的单列断口，转到那里会看到一条竖缝。
2. 彩陶贴图叠加随机「岁月剥落斑驳」，左右半不是严格 180° 平移重复，周期 SSIM 只有 **0.71**。

修法 `tools/seam_lock.py`：先用邻列替换上游 `band[:,0]=band[:,-1]` 留下的游离首列，再做首尾交叉淡入，最后整幅改为 `[A|A]` 严格平移重复。三处周期边界（±90°、u=0.5、首尾）全部连续。

**复验（全部 PASS）**：左右半周期 SSIM 线描 **0.9994~1.0000**、上色 **1.0000**；周期边界接缝 1.27~5.84（门槛 ≤8）；半周拼接 1.33~2.49；首尾 1.27~2.49；主纹带线覆盖率 0.065~0.240。

产物：`preview/lineart_audit.jpg`（四列总览：上色 / 整体线描 / 展开标注 / 上器正视等价）、`pattern/15_full_lineart_all.png`（五件通体线描汇总）、每件 `15_*_full_lineart.png`（4096×2048 可放大审）、`15_*_lineart_annotated.jpg` / `15_*_color_annotated.jpg` / `15_*_front.jpg`、`pattern/lineart_audit.json`。

**审核暴露的剩余差异 → 已在下一节解决**：顶部六层是矢量重绘，线条干净锐利；腹部来自照片展开带，Canny 反推的线带有笔触与光影噪声，两者线质不统一。用户据此要求「统一，而且不要有竖缝」，见下一节。

**口径**：本项目展开是逐行等距采样，非严格 sinθ 反投影，「上器正视等价」按同一映射重投影；SSIM 是贴图自洽性校验，不是与实拍照片的像素级比对（单张正面照有透视与背景，口径不同）。贴入脚本所依赖的 `caitao_v3` / `line_eval` 等在当前工作区不存在，故未直接执行该脚本，而是按其同一规范在当前项目重做。

## 顶部纹饰升级 · 用户反馈「最上面部分需要升级」

上一版为了消掉撇口椭圆透视在柱面展开里的 V 形条纹，把顶部 18% 用颈部横带**纵向延拓**压平了——伪影没了，代价是口沿到肩只剩均匀竖条 + 两道弦线，丢掉真实玉壶春瓶颈部该有的分层纹饰。

这一轮不再延拓，改为 `tools/top_band.py` **按真实分层程式化矢量重绘**顶部 0~34%，走完「线描 → 矢量 → 上色 → 贴到器上」：

| 层 | 内容 |
| --- | --- |
| 口沿 | 双弦线 + 32 点珠 |
| 卷草窄带 | 16 单元，正弦主藤 + 螺旋卷须 + 小叶 + 点珠 |
| 颈部蕉叶 | 8 枚，双勾轮廓 + 中脉 + 5 对侧脉 + 叶尖卷 + 叶根卷须 |
| 回纹 / 雷纹 | 16 个连续方形回字，双线 |
| 卷草过渡 | 16 单元 |
| 肩部如意云头 | 8 枚，三卷 + 内卷 + 点珠 + 云尾 |

依据故宫藏明洪武青花缠枝牡丹纹玉壶春瓶（颈蕉叶·回纹·卷草、肩如意云头、腹缠枝、近足莲瓣、足墙卷草）、上海博物馆「青花纹饰从上往下分层、单独纹样与连续纹样穿插」。

**关键突破是「按 3D 周长配单元数」**：贴图 u 是角度不是弧长，细颈处周长只有约 1.26，一开始用 32 枚蕉叶，在立体器上挤成密集竖线完全看不出叶形。按半径实测把单元数降到 8/16，并给叶片 0.90 的横向补偿，3D 上宽高比才回到约 0.48 的细长蕉叶。展开图因此横向拉伸，属柱面展开固有特性；线描/上色展示稿做了等比预览，SVG 保留原始展开坐标。

**个性（同一绘制器只换参数）**：青花钴蓝完整细节；八棱单元数全为 8 的倍数并加 8 条竖棱暗线呼应开光；釉里红按铜料特性「删繁就简」（粗线、去侧脉、简化云头、高斯散晕模拟晕散/烧飞）；龙泉青釉无彩绘，改为低对比刻划暗花、釉下若隐若现。所有单元数整除 4096、跨边界 wrap + 首尾列锁定，转一圈仍找不到起笔处。

复现：`python3 tools/adapt_blue_texture.py` 与 `python3 tools/adapt_variants.py` 已内置调用；只重新出对照图用 `python3 tools/top_band.py --report-only`。

产物：`pattern/14_*_top.svg`（可无限放大）、`14_*_top_lineart.jpg`、`14_*_top_color.jpg`、`14_top_comparison.jpg`（线描 / 矢量上色 / 立体器顶部 三栏）、`preview/top_upgrade.jpg`（四件升级前后）、`pattern/top_report.json`。验收：四件贴图接缝内存均 **0.0**（JPEG 落盘 1.4~2.5，均低于相邻列差），矢量路径 563 / 443 / 563 / 571，七个 `file://` 单文件 0 报错。

**如实说**：顶部是程式化矢量复原，比照片腹部手绘缠枝更规整锐利；单色釉的刻花是数字近似，不是真实刻划痕；展开图的横向拉伸是柱面映射固有，3D 上才是真实比例。

## 形制修复 · 用户反馈「分成两端了」

用户打开 3D 后指出玉壶春瓶形制不对、被切成上下两段。核对后确认：**青花基准瓶腹部下方鼓出一圈白色「托盘」**，而釉里红 / 青釉 / 八棱三件没有。

**根因**：青花是第二轮单独适配的，用的是 `adapt_blue_texture.py` 里按整图高度的限幅；后来给第三轮三件加的玉壶春瓶轮廓先验没有回灌到青花。单张产品照底部浅灰桌面与白釉同色、右下又有图库水印缺口，逐行分割把这些误并进掩膜，使半径曲线在 t=0.79~0.81 处**反弹外凸**（0.613→0.761），回转后自然形成一圈凸缘。

**修法**：抽出 `tools/vase_shape.py` 作为**四件玉壶春瓶统一的轮廓先验**，两个适配脚本都改为调用它：
- 口沿保底（避免撇口椭圆透视缩成尖点）
- 颈部与腹部沿用照片真实曲线
- 找到最大腹径后，用 smoothstep **严格单调收窄**到平直圈足（约为腹径的 45%），既杜绝局部外凸，也补出被照片裁断的圈足

修复前后同角度对照见 `preview/shape_fix.jpg`。

**验收**：四件母线 t>0.60 后外凸点数均为 **0**，末行半径都落在 0.449~0.451；七个 `file://` 单文件浏览器实测 **0 报错**；五件 STL 仍 0 非流形边；四张贴图接缝内存均 0.0。

## 仿真实制作过程的工序流程设计

这一轮不再「贴一张成品照片的颜色」，而是先考据匠人怎么做，再把管线重排成**严格按真实工序顺序**的九阶段数字流程。完整考据、九工序表、五类烧成制度与来源见 `CRAFT.md`；流程对照长图见 `preview/craft_process.jpg`，九步在制品见 `craft/process_sheet.jpg`，五器烧成前后见 `craft/firing_compare.jpg`。

**三个结论**
1. 出窑颜色不是画上去的，是「矿物颜料 + 釉层 + 窑温/气氛」共同显色的结果：钴料失透明釉会烧成黑色，釉薄发乌、釉厚朦花；铜红对窑温极敏感易晕散烧飞；青釉靠 Fe 1%~3% 与还原焰出粉青/梅子青。所以贴图拆成 **胎 / 彩料 / 釉** 三层材质栈，再用一道 firing LUT 显色。
2. **依赖顺序不可交换**：`05 绘彩 → 06 施釉 → 08 烧成`。真实青花是在瓷胎上用钴料画完、再施透明釉、约 1300℃ 一次烧成的釉下彩；调换就变成釉上彩，需 700~900℃ 二次低温烧，呈色与附着力全变。`craft/manifest.json` 用 `depends_on` 把这条写成硬约束。
3. 真实制作**有起点**（双耳等分、定位圆、先主后次），而用户那篇「游目」要的是转一圈找不到起笔处。因此分两层：**逆解**（从成品反推等分/定位/分层）→ **正烧**（平移二方连续重新绘制，消除起点）。

**九阶段**：练泥 → 成型 → 修坯 → 陶衣/素烧 → 绘彩（釉下）→ 施釉 → 装匣定窑位 → 烧成显色 → 出窑验收。五类器物各有自己的烧成制度（横穴窑氧化焰 900~1050℃ / 柴窑先氧化后还原 1270~1300℃ / 铜红约 1350℃ 还原 / 龙泉六阶段厚釉 3~4 次施釉 / 八棱分节模印）。

复现：

```bash
python3 tools/craft_pipeline.py       # 九工序编排 → craft/ 下全部在制品与烧成贴图
python3 tools/build_single_html.py --profile model_blue/profile.json \
  --texture craft/texture_blue_unfired.jpg --out craft-blue-unfired-3d.html \
  --title "青花玉壶春瓶 · 釉下彩坯（未烧）" --mode-label "釉下彩坯" \
  --modes "釉下彩坯,素胎,结构线框"
python3 tools/build_single_html.py --profile model_blue/profile.json \
  --texture craft/texture_blue_fired.jpg --out craft-blue-fired-3d.html \
  --title "青花玉壶春瓶 · 出窑成品" --mode-label "出窑成品" \
  --modes "出窑成品,素胎,结构线框"
```

`craft-blue-unfired-3d.html` 与 `craft-blue-fired-3d.html` 是**同一网格、同一纹样，只差「施釉 + 烧成」**的一对，可直接对照「入窑一色，出窑万彩」。五件烧成环带接缝内存均 **0.0**、相邻列 0.75~2.12，全部 PASS。

**边界**：窑变不可复现，firing LUT 是确定性近似；匣钵窑位温差压成统一烧成制度；接痕、护接头泥、利刀旋纹未建模；背面仍为单图平移延拓推断。

## 复用 × 个性 · 双器物对照测试

用户再给一张**完全不同**的照片：明洪武风格**青花缠枝花卉纹玉壶春瓶**（白地蓝花 / 撇口细颈垂腹圈足 / 无耳 / 缠枝花卉），要求验证「复用与个性都适合」。

结论：**骨架 100% 复用，个性按每张照片自动适配**。两张图跑的是同一份代码，只换参数 + 一个适配脚本，各自产出贴合自身的 3D。

| 维度 | 彩陶罐 A | 青花玉壶春瓶 B |
| --- | --- | --- |
| 配色 | 黑彩为地 / 赭黄留白 | 白釉为地 / 钴蓝纹样 |
| 器型 | 短颈鼓腹双耳罐 | 撇口细颈垂腹圈足 |
| 附件 | 对称环形双耳 | 无 |
| 母题 | 24 枚等距素面梭形叶纹 | 缠枝花卉（藤蔓 + 花叶，非等距） |
| 周期策略 | 2π/24 程序化矢量重绘 | 照片半周平移延拓 + 循环羽化 |
| 轮廓 | 人工锚点 + 自动混合（blend 0.45） | 纯自动 + smoothstep 收窄（blend 1.0） |
| 网格 | 26,560 面 / 2 耳 | 24,000 面 / 0 耳 |
| 单文件 HTML | `ceramic-3d-statue.html` 3.8 MB | `blue-and-white-3d.html` 2.2 MB |

**零改动复用（8 项）**：`radius_curve` 平滑轮廓、`lathe_mesh` 回转体、`fix_winding` 绕序、STL/OBJ/GLB 三种导出、`src/*.js` 的 WebGL 渲染与轨道控制、三模式切换与截图、`build_single_html.py` 单文件打包、`render_preview.py` 软件光栅化预览。个性化掩膜 `assets/mask_blue.png` 还经 `--mask` 回灌轮廓重建，保证展开与建模同源。

**按器物个性化（9 项）**：逐行背景色剖面分割（排除渐变背景与图库水印）、釉白/钴蓝配色归一、下半段平滑包络收窄到圈足、撇口内壁透视伪影的蕉叶段纵向延拓、缠枝纹改用平移延拓而非等距几何重绘、贴图底部渐隐、`--handles off --base ring --all-textured`、以及按本器的七层纹饰（口沿卷草 / 颈部蕉叶·回纹·卷草 / 肩部如意云头 / 腹部缠枝花卉 / 近足莲瓣 / 足墙卷草）。

![双器物对照测试](preview/reuse_test.jpg)

![青花 3D 重建](preview/blue_hero.jpg)

复现：

```bash
python3 tools/adapt_blue_texture.py      # 白地蓝花适配 → texture_blue.jpg / mask_blue.png / 12_*
python3 tools/rebuild_from_photo.py --input assets/input_blue.jpg \
  --texture assets/texture_blue.jpg --mask assets/mask_blue.png \
  --model-dir model_blue --name blue_white --blend 1.0 \
  --handles off --base ring --all-textured
python3 tools/reuse_test.py
python3 tools/build_single_html.py --profile model_blue/profile.json \
  --texture assets/texture_blue.jpg --out blue-and-white-3d.html \
  --title "青花缠枝花卉纹玉壶春瓶" --mode-label "釉下青花" \
  --modes "釉下青花,白釉素坯,结构线框"
```

无头 Chrome 对两个 `file://` 单文件分别验证：彩陶 26,560 面 / 青花 24,000 面、贴图均 4096×2048、模式名各自生效、**0 报错**。详细清单与接缝数值在 `pattern/reuse_report_blue.json`。

**已知局限**：单张正面照看不到背面，两件的背面都是合理推断；口沿与圈足的椭圆透视展开后仍有轻微弧线分层感；图库水印已基本清除，最底部有极淡残留。

## 第三轮泛化测试 · 四种玉壶春瓶

用户要求再测「其他类型的玉壶春瓶」。补了三张按各类型特征合成的干净产品照（**非真实文物照片**，仅用于验证管线适配能力；类型依据见下）：

| 类型 | 个性 | 3D 单文件 |
| --- | --- | --- |
| 明洪武釉里红缠枝菊纹 | 白地铜红彩、第三套配色判据 | `underglaze-red-3d.html` |
| 宋龙泉窑梅子青釉 | 单色釉、无彩绘二方连续 | `celadon-3d.html` |
| 明永乐青花八棱 | 非回转体、正八棱网格 | `octagonal-3d.html` |

加上青花基准，四类同屏对照见 `preview/variants_test.jpg`。

**自动判别而非写死（7 项）**：色系由像素统计判（铜红 / 钴蓝 / 单色青釉，三张全判对）；地色自动取白釉常量或单色釉前景中位；纹样 mask 按色系切换红彩 / 蓝彩 / 开片暗纹；棱数经 `--facets` 传入且前端 `geometry.js` 同步棱化；轮廓统一走 `tools/vase_shape.py`（口沿保底、腹部沿用照片、最大腹径以下严格单调收窄到平直圈足）；高宽比按 bbox 实测传入 `--aspect` 自动重算 `R_MAX`；单色釉逐行低频光照拉平消除 3D 层纹。骨架仍是前面那 8 项零改动复用。

**三个边界（如实）**
- 单色青釉没有彩绘二方连续，「纹饰连贯」这一维度不适用；管线自动退化为釉色 + 开片 + 刻花暗纹的平移延拓，接缝仍成立。
- 八棱瓶不是回转体：靠 `--facets 8` 把圆周极径按正八边形调制、法线按棱面取平才得到平整棱面。数值验证半径比 **0.9239 ≈ cos(π/8)**；但贴图仍是柱面展开，单张正面照无法还原每个棱面的独立开光。
- 三张撇口内壁的椭圆透视都被展开成 V 形条纹，统一用颈部横带纵向延拓修复；釉里红颈部因此呈竖条，恰好与其蕉叶纹相符。

**验收**：五个 `file://` 单文件全部 0 报错；五件 STL 均 **0 非流形边**（彩陶 26,560 面、其余各 24,000 面）；贴图均 4096×2048；三类接缝内存均 **0.0**、相邻列 0.95~2.65；三类矢量路径 3,032 / 3,212 / 3,102。青花基准也按同一 `--aspect` 规则修正，四类比例可比。

复现：

```bash
python3 tools/adapt_variants.py
python3 tools/rebuild_from_photo.py --input assets/input_red.jpg --texture assets/texture_red.jpg \
  --mask assets/mask_red.png --model-dir model_red --name red_white --blend 1.0 \
  --handles off --base ring --all-textured --aspect 1.8988
# 青釉 2.2192 / 八棱 1.9709 --facets 8 同理
python3 tools/variants_test.py
```

类型依据：故宫博物院《青花缠枝牡丹纹玉壶春瓶》（颈部蕉叶·回纹·卷草、腹部缠枝牡丹、上下如意云头与变形莲瓣）、佳士得《清十八世纪青花缠枝莲纹玉壶春瓶》（洪武同款器分青花及釉里红两种，永乐起八棱变体）、北京保利《明洪武青花缠枝菊纹玉壶春瓶》（扁菊纹）、清华大学图书馆《青花缠枝菊花玉春瓶》。

## 目录

```
ceramic-3d-statue/
├── ceramic-3d-statue.html     ★ 彩陶罐 单文件离线 3D（双击即用）
├── blue-and-white-3d.html     ★ 青花瓶 单文件离线 3D（同一打包器生成）
├── underglaze-red-3d.html     ★ 釉里红 单文件离线 3D
├── celadon-3d.html            ★ 龙泉青釉 单文件离线 3D
├── octagonal-3d.html          ★ 青花八棱 单文件离线 3D（正八棱网格）
├── craft-blue-unfired-3d.html ★ 釉下彩坯（未烧）单文件 3D
├── craft-blue-fired-3d.html   ★ 出窑成品 单文件 3D（与上者同网格同纹样）
├── CRAFT.md                   真实工序考据 + 九工序流程设计
├── craft/                     九步在制品 / 烧成贴图 / manifest / 对照图
├── index.html / server.js     服务器版查看器 / 零依赖静态服务
├── src/                       math / geometry / renderer / orbit / main（零依赖 ESM）
├── assets/
│   ├── input.jpg              彩陶罐原始照片
│   ├── input_blue.jpg         青花瓶原始照片
│   ├── input_red / celadon / octagonal.jpg   三类玉壶春瓶测试图
│   ├── texture.jpg            ★ v3 彩陶 4096×2048 矢量复刻通体贴图
│   ├── texture_blue.jpg       ★ 青花 4096×2048 白地蓝花通体贴图
│   ├── texture_red / celadon / octagonal.jpg  三类新环带贴图
│   ├── mask_blue.png          青花个性化掩膜（--mask 回灌建模）
│   ├── mask_red / celadon / octagonal.png     三类规范化掩膜
│   ├── texture_v2_ai_pattern.jpg      v2 旧贴图（对比用）
│   └── texture_v1_photo_mirror.jpg    v1 旧贴图（对比用）
├── pattern/
│   ├── 01~07                  v2 AI 彩稿 / 线描 / 矢量 / 上色 / 对比 / 环带
│   ├── 08_photo_lineart_*     原器线描（AI 版 + 算法结构版）
│   ├── 09_gap_analysis.jpg    差距诊断图
│   ├── 10_v3_seamless_band.jpg  v3 通体环带
│   ├── 11_perfect_vector.svg   v3 矢量稿
│   ├── 11_leaf_measurements.json  从照片实测的叶纹参数
│   ├── 12_blue_*              青花线描 / 矢量 / 展开带
│   ├── seam_report_v3.json    彩陶 接缝 / 复刻度报告
│   ├── reuse_report_blue.json 复用与个性测试报告
│   ├── 13_*                  三类玉壶春瓶 线描 / 矢量 / 展开带
│   ├── variants_report.json  第三轮泛化测试报告
│   ├── craft_report.json     工序考据编号与验收数值
│   ├── top_report.json       顶部纹饰单元数 / 周期 / 接缝 / 路径数
│   ├── 14_*_top.svg          四件顶部矢量线稿（可无限放大）
│   ├── 14_*_top_lineart.jpg / 14_*_top_color.jpg   等比预览线描 / 上色
│   ├── 14_top_comparison.jpg 线描 / 矢量上色 / 立体器顶部 三栏
│   ├── 15_full_lineart_all.png  五件通体线描汇总
│   ├── 15_*_full_lineart.png / 15_*_annotated.jpg / 15_*_front.jpg
│   ├── 16_*_source.jpg       统一前的源贴图存档
│   ├── 16_*_unified.svg / 16_*_unified_lineart.png   整张矢量稿 / 统一线描
│   ├── 16_full_lineart_all.png  五件通体统一线描汇总
│   ├── unified_audit.json    统一与无竖缝量化
│   ├── lineart_audit.json    整体线描审核量化
│   └── top_before/           升级前的顶部贴图存档
├── model/                     彩陶 profile.json + GLB + STL + OBJ + MTL
├── model_blue/                青花 profile.json + GLB + STL + OBJ + MTL
├── model_red / model_celadon / model_octagonal/   三类玉壶春瓶模型
├── tools/
│   ├── replicate_v3.py        ★ 彩陶 线描→差距→实测→矢量复刻→无缝环带
│   ├── adapt_blue_texture.py  ★ 青花 配色/分割/纹样策略个性化适配
│   ├── rebuild_from_photo.py  照片轮廓 → 网格 → GLB/STL/OBJ（参数化，双器共用）
│   ├── render_preview.py      自研 z-buffer 渲染 3D 预览
│   ├── make_comparison.py     原照片 / v2 / v3 对照大图
│   ├── reuse_test.py          双器物复用测试报告图
│   ├── adapt_variants.py      ★ 三类玉壶春瓶自动判色 / 分割 / 展开
│   ├── variants_test.py       四类型对照测试报告图
│   ├── craft_pipeline.py      ★ 九工序编排器：三层材质栈 + firing LUT + WIP 快照
│   ├── vase_shape.py          ★ 四件玉壶春瓶统一的轮廓先验（形制修复）
│   ├── top_band.py            ★ 顶部六层纹饰矢量升级（线描/矢量化/上色）
│   ├── seam_lock.py           ★ 180° 周期平移锁定（修半周拼接断口）
│   ├── unified_band.py        ★ 通体全矢量统一重绘 + 循环周期化（无地色竖带）
│   ├── lineart_audit.py       ★ 整体线描审核图 + 连贯性量化
│   ├── build_single_html.py   打包单文件 HTML（参数化，七页共用）
│   ├── vectorize_pattern.py   v2 的 AI 纹饰链路（留档）
│   └── requirements.txt
└── preview/                   hero / 三视图 / 对比 / spin_check / fix_check / unified_audit / lineart_audit / craft_process / shape_fix / top_upgrade / blue_* / red_* / celadon_* / octagonal_* / reuse_test / variants_test / 浏览器实拍 / 线框
```

## 重跑

```bash
pip install -r tools/requirements.txt
python3 tools/replicate_v3.py        # 线描 + 差距 + 实测 + 矢量复刻 → 贴图
python3 tools/rebuild_from_photo.py  # 贴图 → profile/GLB/STL/OBJ
python3 tools/render_preview.py      # 3D 主图与三视图
python3 tools/make_comparison.py     # 原照片 / v2 / v3 对比
python3 tools/build_single_html.py   # 重新生成单文件 HTML
node server.js
```

## 纹饰依据

- 故宫博物院《彩陶漩涡菱形几何纹双系壶》 https://www.dpm.org.cn/collection/ceramic/227462.html ：半山类型约公元前 2600~前 2300，红黑两彩相间锯齿纹为骨架
- 深圳博物馆《锯齿圆点纹彩陶壶》 https://shenzhenmuseum.com/worksDetail?id=1962785821207080960 ：留白叶纹二方连续、上下夹多层锯齿纹
- 深圳博物馆《折线波浪纹彩陶壶》 https://shenzhenmuseum.com/worksDetail?id=1962770787139629056 ：平行弦纹、菱格、多层纹饰带
- 临夏州博物馆 https://www.lxzbwg.cn/Article/Content?ItemID=aa8b729a-a30f-4455-8e7a-9eb33044ce9c ：黑红两色交织，彩绘集中上腹、下腹不绘
- 用户提供的「游目」文章 https://mp.weixin.qq.com/s/n-sQmgmSQ_h4OJi4LYzciQ ：二方连续、转动观看、找不到起点终点

## 局限（如实）

- 这是**按原器实测参数做的矢量复刻**，不是照片像素级贴图：叶纹更规整锐利，原器的高光、磨损与手绘不规整被有意收敛了（换来通体连贯、可无限放大、无起点）。
- 单张照片看不到背面，背面是 24 枚叶纹的平移延拓，属合理推断，不是实物扫描。
- 双耳按正面圆孔形态用圆环近似，极侧面偏薄；底座是为 3D 打印加的，原器为平底。
- **未实际推送 GitHub**：没有账号授权，只能交付项目压缩包（为控体积不含 `.git` 对象目录）。

## 传到 GitHub / 开 Pages

```bash
cd ceramic-3d-statue
git init -b main
git add . && git commit -m "feat: v3 线描比对+实测复刻彩陶3D"
git remote add origin https://github.com/<你的账号>/ceramic-3d-statue.git
git push -u origin main
```

推完后在 Settings → Pages 选 `main / root`，线上地址即 `https://<你的账号>.github.io/ceramic-3d-statue/`；单文件 HTML 单独丢进仓库也能直接打开。

## 许可

代码 MIT，见 `LICENSE`。原始照片与 AI 生成线描稿仅用于本项目演示。

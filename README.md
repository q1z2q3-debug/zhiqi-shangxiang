# 制器尚象 · 青花器形三渲二复原

> 「《易》有圣人之道四焉……以制器者尚其象。」——《周易·系辞上》
>
> 名取「制器尚象」：造器者先取其象。这里取的是瓷器正面照上的那道轮廓——实测、展开、骨法、上色、上器，一路走回三维。

本仓三条轨，一套方法论：**形 · 象 · 工**。

- **引擎轨 · 器形适配器（V13）** — 面向任意一张瓷器正面照的流水线，专治多棱角（正 n 棱）与复杂曲线（双鼓／收腰）。成品：八方梅瓶、六方瓶。
- **案例轨 · 玉壶春瓶复原（v4.1）** — 一件青花缠枝菊纹玉壶春瓶做到底：四阶段表达、外部复核、runs／shots 证据链、诚实性分级披露。在 `cases/yuhuchun/`。
- **工序轨 · 彩陶与色系（v3）** — 按真实制瓷工序重排管线：胎／彩／釉三层材质栈＋一道烧成显色，平移二方连续做通体无缝，泛化出青花、釉里红、龙泉青釉、八棱与"未烧／出窑"对照。在 `cases/craft/`。

三轨共同的底线：纯器无字、零外链、单文件可离线、数字可复算、边界写在明面上。合一说明见 [`docs/05-三轨合一.md`](docs/05-三轨合一.md)。

三轨共用一套内核 [`core/`](core/)：剖面 `profile`、展平 `svgpath`、贴图 `tex`、单文件页 `page`、根定位 `paths`。
各轨只许调用，不许再抄一份。整合过程与等价性证据见 [`docs/07-内核整合.md`](docs/07-内核整合.md)。

```python
from core.profile import get          # 器形剖面：Catmull-Rom 过控制点
from core.tex import Projector        # 展开图 ⇄ 器身：逆映射 + 接缝 + 法线着色
from core.page import fill, assert_offline   # 单文件页：占位符强校验 + 零外链自检

mp = get('梅瓶', H=1000.0)
mp.r(0.358)        # → 262.0   最大腹径
mp.bulge()         # → 1       单鼓器（圈足微撇不算鼓）
```

验内核：`make test-core`（29 条契约）· 验全仓：`make verify`（56 条）。

任意一张瓷器正面照 → 实测轮廓 → 展开长卷 → 适量骨法／上色 → 弧长 UV 网格 → 手写 toon shader 单文件 3D 页。
纯器无字、零外链、无后处理。V13 起支持**多棱角器形**（正 n 棱）与**复杂曲线**（双鼓／收腰）。

仓库 slug：`zhiqi-shangxiang`（GitHub 仓库名只收 ASCII，故用拼音）。同源姊妹仓：[aether-toon-island](https://github.com/q1z2q3-debug/aether-toon-island)（三渲二浮岛与着色器工具）。

**两句话结论**：基线 lathe 对旋转体表现好，对八方／六方是结构性失明（外接圆高估 7.61%／13.40%）；V13 用「正 n 棱横截面 + 面恒定法线 + 按面平面展开」补上了棱角，并修掉判型误判、白竖带与三个实现 bug。自动判棱数仍不可靠，附件类器形（耳／流／盖钮）仍不在表达域。

完整讨论与结论见 **[DISCUSSION.md](DISCUSSION.md)**。

---

## 先看成品

**在线看（GitHub Pages，点开即转）**：<https://q1z2q3-debug.github.io/zhiqi-shangxiang/>

| 成品 | 轨 | 特点 | 在线 |
|---|---|---|---|
| 八方梅瓶 突破版 | 引擎 | 正八棱，19.39 MB | [打开](https://q1z2q3-debug.github.io/zhiqi-shangxiang/examples/八方梅瓶_突破版3D.html) |
| 六方瓶 突破版 | 引擎 | 正六棱，21.73 MB | [打开](https://q1z2q3-debug.github.io/zhiqi-shangxiang/examples/六方瓶_突破版3D.html) |
| 青花缠枝菊纹玉壶春瓶 | 案例 | 四阶段复原，2.78 MB | [打开](https://q1z2q3-debug.github.io/zhiqi-shangxiang/cases/yuhuchun/青花瓷瓶3D复原.html) |
| 马家窑彩陶罐 | 工序 | 黑彩为地·赭黄留白，3.04 MB | [打开](https://q1z2q3-debug.github.io/zhiqi-shangxiang/cases/craft/ceramic-3d-statue.html) |
| 青花玉壶春瓶 | 工序 | 釉下青花，4.07 MB | [打开](https://q1z2q3-debug.github.io/zhiqi-shangxiang/cases/craft/blue-and-white-3d.html) |
| 釉里红／龙泉青釉 | 工序 | 同器换色系，3.61 / 2.37 MB | [釉里红](https://q1z2q3-debug.github.io/zhiqi-shangxiang/cases/craft/underglaze-red-3d.html) · [青釉](https://q1z2q3-debug.github.io/zhiqi-shangxiang/cases/craft/celadon-3d.html) |
| 青花八棱瓶 | 工序 | 分段轮廓近似棱线，4.16 MB | [打开](https://q1z2q3-debug.github.io/zhiqi-shangxiang/cases/craft/octagonal-3d.html) |
| 未烧坯／出窑成品 | 工序 | 同一器型对照烧成前后 | [坯](https://q1z2q3-debug.github.io/zhiqi-shangxiang/cases/craft/craft-blue-unfired-3d.html) · [成品](https://q1z2q3-debug.github.io/zhiqi-shangxiang/cases/craft/craft-blue-fired-3d.html) |

也可下载后本地打开（无需服务器、无需联网）：

- [`examples/八方梅瓶_突破版3D.html`](examples/八方梅瓶_突破版3D.html) — 19.39 MB，正八棱
- [`examples/六方瓶_突破版3D.html`](examples/六方瓶_突破版3D.html) — 21.73 MB，正六棱
- [`cases/yuhuchun/青花瓷瓶3D复原.html`](cases/yuhuchun/青花瓷瓶3D复原.html) — 2.78 MB，玉壶春瓶，`1`–`7` 七视角、`T` 四格三视、`①`–`④` 四阶段、`B` 推测区
- `cases/craft/` 下 7 个单文件 — 彩陶罐与四色系玉壶春瓶、未烧／出窑对照（交互见 [`cases/craft/README.md`](cases/craft/README.md)）

以下是引擎轨的操作说明（案例轨见 [`cases/yuhuchun/README.md`](cases/yuhuchun/README.md)，工序轨见 [`cases/craft/README.md`](cases/craft/README.md) 与 [`cases/craft/CRAFT.md`](cases/craft/CRAFT.md)）：

默认 ① 观感·圆；按 `X` 循环四档，**第四档按 `N` 在「正 n 棱」与「圆瓶对照」间切换**——网格、贴图、描边、toon、面板、自检基准一次全换，能直接看出突破前后差别。

| 按键 | 作用 |
|---|---|
| 拖拽 / 滚轮 | 旋转 / 缩放 |
| `X` | 四档循环：①观感·圆 ②准形·圆 ③折中·圆 ④棱角 |
| `N` | 第四档内 圆 ↔ 正 n 棱 对照 |
| `V` | 五态（线描三视／复刻适量图／骨法／上色／上器成品） |
| `C` | 协同演出 |
| `T` | 三视同屏 |
| `A` | 自检（10 项） |
| `D` / `O` / `R` | 昼夜 / 描边 / 复位 |
| `空格` | 暂停自转 |

---

## 快速开始

```bash
# 1) 环境
python3 -m pip install -r requirements.txt
# 中文字体（图与诊断板用）：WenQuanYi Micro Hei
# 2) 静态校验整个仓库（不需要浏览器）
python3 tests/verify_repo.py
# 3) 打开成品
#    examples/八方梅瓶_突破版3D.html
```

### 从参考图重跑一张（V13）

```bash
python3 src/adapt_v13.py --ref assets/references/P2_六方瓶.jpg --n 6 --out build/六方
python3 src/build_v13.py --out build/六方 --name 六方瓶 --html 六方瓶_突破版3D.html
# 产物写到仓库根目录；也可在 --html 里给相对路径
```

`--n` 取 `0`（圆瓶）/ `4` / `6` / `8` / `10` / `12`；不写则用自动 6/8 建议（**仅供演示，不可靠**，见边界）。

### 用仓库自带的实测资产直接复现构建

```bash
python3 src/build_v13.py --out examples/workspace/八方 --name 八方梅瓶 --html repro_八方.html
python3 src/build_v13.py --out examples/workspace/六方 --name 六方瓶 --html repro_六方.html
```

`examples/workspace/八方/` 里已放好一整套实测资产（网格、四套母本／矢量稿、三视线描稿、`适配实测.json`），构建器只负责参数化引擎与打包，可离线重跑。

### 一键复现 v12 基线（三档）

```bash
python3 src/run_adapter.py --ref assets/references/baseline_参考图.jpg
# 产物：build/baseline/梅瓶_适配器3D.html
# 或分开跑：
python3 src/adapt.py --ref assets/references/baseline_参考图.jpg --out build/baseline
python3 src/build_html.py --out build/baseline
```

### 重跑压力测试与图版

```bash
python3 src/facet_proto.py     # 棱角横截面原型 + 误差量化
python3 src/board.py           # 六张压力测试对照板
python3 src/make_board_v13.py  # V13 突破对照板
python3 tests/e2e_browser.py --html examples/八方梅瓶_突破版3D.html   # 浏览器终验
```

---

## 工作流

一条链贯通「长卷 → 上器 → 谱系墙 → 首页 → 冷存 → 发布」，每步有命令、有产物、有判据：

```bash
make home      # 重出葫芦封面 + 总站首页
make wall      # 三十卷谱系墙
make manifest  # 重写 MANIFEST.json
make gate      # 八道发布闸（CI 同款）：校验／清单／内链／外链／上器齐全／接缝／贴图／体积
```

细节、新接一批卷的步骤、回滚办法见 [`docs/08-工作流.md`](docs/08-工作流.md)。

## 仓库结构

```
zhiqi-shangxiang/
├── index.html                Pages 落地页（零外链，链到两个成品与图版）
├── README.md                 本文件
├── LICENSE                   MIT
├── DISCUSSION.md             两轮讨论纪要与综合结论矩阵
├── CHANGELOG.md
├── MANIFEST.json             文件清单（便于核对打包内容）
├── requirements.txt
├── Makefile
├── .gitignore
├── .github/workflows/verify.yml     CI：静态校验，不跑浏览器
├── src/                      全部可复现脚本
│   ├── adapt.py              v12 基线适配器（26 采样 / 圆柱反投影 / lathe 圆截面）
│   ├── adapt_v13.py          V13：48 采样 / 多峰判型 / 棱数建议 / 正 n 棱网格 / 按面展开
│   ├── build_v13.py          四档 + N 圆棱切换的引擎参数化构建器
│   ├── build_html.py         v12 三档构建器
│   ├── run_adapter.py        v12 一键工作流
│   ├── facet_proto.py        棱角横截面原型与误差量化
│   ├── input_diag.py         输入类型诊断（投影／立面／展开／AI 渲染式，只报警不判案）
│   ├── board.py              压力测试对照板
│   └── make_board_v13.py     V13 对照板
├── engine/                   v12 三渲二引擎模板（构建器派生用）
├── assets/references/        6 张复杂器形 + v12 基线参考图
├── data/
│   ├── pressure/             6 份压力测试实测 JSON + 棱角量化
│   ├── v13/                  八方／六方／葫芦三份 V13 实测 JSON
│   └── meshes/               棱角原型 n8/n6 网格、V13 棱角网格与 OBJ
├── figures/                  两张大对照板、横截面／俯视原型、诊断板、验收截图
├── examples/
│   ├── 八方梅瓶_突破版3D.html  正八棱成品（单文件）
│   ├── 六方瓶_突破版3D.html    正六棱成品（单文件）
│   └── workspace/            可离线复现的一整套实测资产
├── docs/                     基线实测报告、压力测试评估、V13 报告、验收记录、边界与路线、三轨合一、平面与立体
├── cases/yuhuchun/           案例轨：玉壶春瓶 v4.1（自成一体，可单独复跑）
│   ├── 青花瓷瓶3D复原.html    单文件离线成品（2.78 MB）
│   ├── index.html            案例目录版页面
│   ├── assets/               原图、四阶段贴图、SVG、数据源、评估记录
│   ├── vendor/               three.js r128（本地，含许可）
│   ├── tools/                生成 / 评估 / 截图 / 构建 / 验证 / 备份清单，脚本物理分离
│   ├── runs/                 18 次运行的参数、指标、provenance
│   ├── shots/                01–09 全视角实拍
│   ├── docs/                 评审报告、修订与再评估、实验对比、技术说明
│   └── archive/              v4.1 发布整包（离线备份）
├── cases/craft/              工序轨：彩陶与色系 v3（九阶段工序、三层材质栈、平移二方连续）
│   ├── ceramic-3d-statue.html 彩陶罐单文件（3.04 MB）
│   ├── blue-and-white-3d.html 及其余 6 个单文件（色系 / 棱器 / 未烧出窑）
│   ├── CRAFT.md              工序考据与九阶段数字工序表
│   ├── assets/ model*/       原图、软掩膜、四阶段贴图、STL 与 profile
│   ├── pattern/              线描比对、差距诊断、实测叶纹、矢量稿、接缝与审计 JSON
│   ├── preview/              实拍与对照图
│   ├── src/                  自写 WebGL1 渲染、矩阵、轨道控制
│   └── tools/                重建、适配、打包、审计、截图脚本
└── tests/
    ├── verify_repo.py        静态校验（语法 / JSON / HTML / 数字一致性）
    └── e2e_browser.py        Playwright 四档 × 桌面/移动端终验
```

---

## 技术要点

```
轮廓      GrabCut 5 组打分 → r(f) 48 点 → 自动分层（青料密度波峰）
判型      多峰 + 谷深判据 → 梅瓶 / 玉壶春式 / 多鼓器 / 未归类型
圆瓶网格  弧长 UV lathe，SEG=48，径向连续法线
棱角网格  r(θ)=R·cos(π/n)/cos(θ−k·2π/n)，每面恒定法线，UV 各占 1/n
圆瓶展开  x = cx + r·sinθ（圆柱反投影）
棱角展开  x = cx + R·sin(t_c) + R·cos(π/n)·s，s∈[−tan(π/n),+tan(π/n)]
渲染      手写 GLSL toon 四阶 + 反向壳描边，无后处理；base64 内嵌，零外链
```

误差量化（棱面中心，外接圆相对真正 n 边形）：正八棱 **7.61%**、正六棱 **13.40%**。

---

## 验收

| 项 | 结果 |
|---|---|
| 两页 × 四档 × 桌面/移动端自检 | 各 **10/10** |
| `gl.getError()` / console / pageerror | 0 / 0 / 0 |
| 五态字层非透明像素 | `[0,0,0,0,0]`（纯器无字） |
| 导出 OBJ | 13536 顶点，带 `vn/vt` |
| 导出 SVG | 180 KB，`<use>` 0 |
| 真外链 / 占位残留 | 0 / 0 |

详见 `docs/03-验收记录.md`；重跑 `python3 tests/verify_repo.py` 与 `tests/e2e_browser.py`。

---

## 边界（务必读）

- **自动判棱数不可靠**：八方测出 6、六方测出 8、葫芦测出 4。故只作候选排序，实际 n 由 `--n` 或公开著录指定。
- **单张正面照只含可见半圈**，另半圈为镜像补全，不是文物背面真实纹样。
- **附件类器形未支持**：耳、系、流、把、铺首、盖钮、带盖器需多视图广义曲面重建。
- 全部为当代数字转译，**非馆藏复原、非机构参与、不作断代依据**。
- `AETHER ISLE` 等三个页面仅作渲染风格与内容语境参考，未取用其素材或接口；其文字未进入 3D 成品。

详见 `docs/04-边界与后续路线.md`。

---

## 仓库信息

| 项 | 值 |
|---|---|
| 仓库 | <https://github.com/q1z2q3-debug/zhiqi-shangxiang> |
| 站点 | <https://q1z2q3-debug.github.io/zhiqi-shangxiang/>（Pages：`main` / 根目录） |
| 许可 | 分层：代码 **MIT**（`LICENSE`）；图文/上器/网格 **CC BY-NC-SA 4.0**；字体 SIL OFL 1.1；用户原稿不授出。详见 `LICENSE.md` |
| 版本 | 引擎轨 v13.0 · 案例轨 v4.1 · 工序轨 v3 |

### 冷存（大件不在仓内）

| tag | 装什么 | 资产 |
|---|---|---|
| [`v-coldstore-2026-12-10`](https://github.com/q1z2q3-debug/zhiqi-shangxiang/releases/tag/v-coldstore-2026-12-10) | 二十卷青花母本原图、旧大 3D 页、玉壶春 v4.1 发布包 | `zhiqi-shangxiang-coldstore-2026-12-10.zip` 281 MB |
| [`v-coldstore-daojiao4-2026-12-10`](https://github.com/q1z2q3-debug/zhiqi-shangxiang/releases/tag/v-coldstore-daojiao4-2026-12-10) | 道教纹饰谱第四批（卷 31–40）十张 AI 母本 | `daojiao4-muben-31-40.zip` 49.1 MB |
| [`v-coldstore-tracks-2026-12-10`](https://github.com/q1z2q3-debug/zhiqi-shangxiang/releases/tag/v-coldstore-tracks-2026-12-10) | 早期三轨里未被页面引用的大件：玉壶春 v4.1 发布包（与主冷存重复）、`cases/craft/pattern` 14–16 系列源图与统一 SVG、线描 PNG | `tracks-bigfiles-2026-12-10.zip` 37 MB |

冷存资产名一律 ASCII（平台会把中文名替换成 `_._`），路径结构在包内完整保留，解压按原路径放回即可。

> 十份成品 HTML 合计约 96 MB（base64 内嵌贴图），单文件均 < GitHub 100 MB 上限，可直接随仓托管；若希望仓库轻量，可把 `examples/*.html` 加入 `.gitignore`，用 `make repro8` 本地重建。

---

## 三轨怎么用

| 你要做的事 | 走哪条 | 入口 |
|---|---|---|
| 手上有张多棱／异形瓷器照，想快速出个可转的 3D 页 | 引擎轨 | `make repro8`／`python3 src/adapt_v13.py --n 8` |
| 想看清复原每一步怎么来的、证据与裁决在哪 | 案例轨 | `cases/yuhuchun/docs/修订与再评估.md` |
| 想做釉色／纹样变体，或解释"颜色为什么不能直接当贴图" | 工序轨 | `cases/craft/CRAFT.md`、`tools/craft_pipeline.py` |
| 手上是照片／三视图／展开图／AI 设计图，不确定该怎么还原 | 先判类型 | [`docs/06-平面与立体.md`](docs/06-平面与立体.md)、`python3 src/input_diag.py 图.jpg` |
| 想让通体纹样转一圈找不到接缝 | 工序轨 | `tools/unified_band.py`、`tools/seam_lock.py` |
| 想照坑位改自己的项目 | 都行 | 引擎轨看 `src/`，案例轨看 `tools/` 与 `runs/`，工序轨看 `tools/` 与 `pattern/*.json` |

两条案例轨各自带静态自检：

```bash
cd cases/yuhuchun && python3 tools/ci_check.py     # 12 组
python3 tests/verify_repo.py                       # 全仓（含三轨文件与零外链）
```

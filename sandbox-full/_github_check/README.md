# 制器尚象 · 三渲二青花器形适配器

> 「《易》有圣人之道四焉……以制器者尚其象。」——《周易·系辞上》
>
> 名取「制器尚象」：造器者先取其象。这里取的是瓷器正面照上的那道轮廓——实测、展开、骨法、上色、上器，一路走回三维。

任意一张瓷器正面照 → 实测轮廓 → 展开长卷 → 适量骨法／上色 → 弧长 UV 网格 → 手写 toon shader 单文件 3D 页。
纯器无字、零外链、无后处理。V13 起支持**多棱角器形**（正 n 棱）与**复杂曲线**（双鼓／收腰）。

仓库 slug：`zhiqi-shangxiang`（GitHub 仓库名只收 ASCII，故用拼音）。同源姊妹仓：[aether-toon-island](https://github.com/q1z2q3-debug/aether-toon-island)（三渲二浮岛与着色器工具）。

**两句话结论**：基线 lathe 对旋转体表现好，对八方／六方是结构性失明（外接圆高估 7.61%／13.40%）；V13 用「正 n 棱横截面 + 面恒定法线 + 按面平面展开」补上了棱角，并修掉判型误判、白竖带与三个实现 bug。自动判棱数仍不可靠，附件类器形（耳／流／盖钮）仍不在表达域。

完整讨论与结论见 **[DISCUSSION.md](DISCUSSION.md)**。

---

## 先看成品

**在线看（GitHub Pages，点开即转）**：<https://q1z2q3-debug.github.io/zhiqi-shangxiang/>

- [八方梅瓶 · 突破版 3D](https://q1z2q3-debug.github.io/zhiqi-shangxiang/examples/八方梅瓶_突破版3D.html) — 正八棱
- [六方瓶 · 突破版 3D](https://q1z2q3-debug.github.io/zhiqi-shangxiang/examples/六方瓶_突破版3D.html) — 正六棱

也可下载后本地打开（无需服务器、无需联网）：

- [`examples/八方梅瓶_突破版3D.html`](examples/八方梅瓶_突破版3D.html) — 19.39 MB，正八棱
- [`examples/六方瓶_突破版3D.html`](examples/六方瓶_突破版3D.html) — 21.73 MB，正六棱

默认 ① 观感·圆；按 `X` 循环四档，**第四档按 `N` 在「正 n 棱」与「圆瓶对照」间切换**——网格、贴图、描边、toon、面板、自检基准一次全换，能直接看出突破前后差别。

### 平面 ↔ 立体（落地页 `index.html`）

> 照片是立体器物拍成的一张平面；AI 设计稿是先在平面上画好的立体预设。前者要反解，后者要卷起，两条路在展开长卷之后汇合。

落地页把这件事做成可拖着看的几何：左栏平面设计图、中间 `wrap 0→1` 卷绕滑杆、右栏 WebGL 立体。`wrap=0` 自动切正交图纸视图，摊平后是「中间宽、上下收」的扇形——因为展开宽度 `2π·r(v)` 随实测轮廓变化，**真正的展开图不是等宽矩形**。按 `A` 跑 8 项自检，`B` 换来源（照片反解／AI 平面设计）、`N` 切正八棱、`V` 走五态、`C` 自动卷绕演出。

体例参照：AETHER ISLE（toon 取向）、声律第010课（浅说／深解双档）、毛诗全书目录（一章三入口 → 平面／卷绕／立体）。三页文字与素材均未进入 3D 器身。完整推导见 [`docs/05-平面立体还原方法论.md`](docs/05-平面立体还原方法论.md)。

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

## 仓库结构

```
zhiqi-shangxiang/
├── index.html                Pages 落地页：平面↔立体 可交互演示（零外部资源依赖）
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
├── docs/                     基线实测报告、压力测试评估、V13 报告、验收记录、边界与路线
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
- **展开图边界**：单张正面照只含可见半圈，平面稿的另半圈为镜像补全；AI 稿按棱面分区，平面图上可见面界，卷绕到圆瓶档由弧长 UV 重采样吸收。
- **第三方素材**：`assets/references/` 内的瓷器正面照来自公开网络检索，权利归原收藏机构／摄影者所有，仅作算法研究示例，**不在本仓库 MIT 授权范围内**；来源与待核实项见 `assets/references/CREDITS.md`。
- `AETHER ISLE` 等三个页面仅作渲染风格与内容语境参考，未取用其素材或接口；其文字未进入 3D 成品。

详见 `docs/04-边界与后续路线.md`。

---

## 仓库信息

| 项 | 值 |
|---|---|
| 仓库 | <https://github.com/q1z2q3-debug/zhiqi-shangxiang> |
| 站点 | <https://q1z2q3-debug.github.io/zhiqi-shangxiang/>（Pages：`main` / 根目录） |
| 许可 | MIT（见 `LICENSE`） |
| 版本 | v13.0 |

> 两个成品 HTML 合计约 41 MB（base64 内嵌贴图），单文件均 < GitHub 100 MB 上限，可直接随仓托管；若希望仓库轻量，可把 `examples/*.html` 加入 `.gitignore`，用 `make repro8` 本地重建。

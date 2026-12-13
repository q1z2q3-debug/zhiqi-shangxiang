# 线上仓库审阅报告 · q1z2q3-debug/zhiqi-shangxiang

> 审阅时间：2026-12-10 · 方式：`git clone --depth 1` 本地逐文件核对 + GitHub API + Pages 实测
> 结论：**仓库已正确上线，交付内容 100% 保真**；发现 4 处小问题，已备好可直接 `git apply` 的补丁。

---

## 一、线上状态

| 项 | 实测 |
|---|---|
| 仓库 | `q1z2q3-debug/zhiqi-shangxiang`，Public，默认分支 `main` |
| 提交 | `c6ea73e` · 2026-12-10 00:05 +0800 · 1 commit |
| 许可 | MIT（GitHub API `license.spdx_id = MIT`，`LICENSE` 1069 B，Copyright 2026 q1z2q3-debug） |
| 文件 | 107 个，约 70 MB |
| Pages | <https://q1z2q3-debug.github.io/zhiqi-shangxiang/> 可访问，标题「制器尚象 · 三渲二青花器形适配器」 |
| Actions | `verify` → success；`pages build and deployment` → success（均为 `c6ea73e`） |
| 姊妹仓 | `q1z2q3-debug/aether-toon-island` 确实存在（`git ls-remote` 返回 HEAD） |
| 仓库卫生 | 无 `build/`、无 `__pycache__`、无 `.pyc/.zip/.log` 被提交，`.gitignore` 生效 |

## 二、与交付包逐文件比对

本地交付 105 文件 → 线上 107 文件，**线上缺失 0**。

| 类别 | 结果 |
|---|---|
| 完全一致（md5） | 102 个：两页成品 HTML、全部 `src/` 脚本、`engine/`、13 张参考图、6+3 份实测 JSON、棱角网格与 OBJ、两张对照板、全部 `docs/`、`figures/`、`.gitignore`、CI 之外的配置 |
| 线上新增 | `LICENSE`（MIT）、`index.html`（Pages 落地页，5932 B） |
| 内容不同 | `README.md`（改名/题记/Pages 链接/仓库信息）、`MANIFEST.json`（105→107）、`tests/verify_repo.py`（仅打印名改中文） |

**线上跑 `python3 tests/verify_repo.py` → PASS 38 / FAIL 0**，与我交付时的结果一致。

## 三、你做的 6 处改动（都合理，且补上了我留白的部分）

1. 改名「制器尚象 / zhiqi-shangxiang」，加《周易·系辞上》题记；
2. **补 MIT LICENSE** —— 我打包时明确留白「许可证请所有者自行选定」，你已定；
3. 加 `index.html` 落地页：8 个链接目标全部存在，只有 1 个指向仓库自身的导航外链，无外部资源依赖；
4. README 补 Pages 在线链接、仓库信息表、姊妹仓说明；
5. `MANIFEST.json` 同步到 107 项；
6. 校验脚本打印名中文化。

Pages 上两个成品页均验证可访问且内容正确：八方页标题「八方梅瓶（V13 复杂器形突破 · 3D）」，六方页含「四档并存 · ④ 棱角按 N 切圆/棱」。

## 四、发现的 4 处小问题（补丁已修）

**① 第三方素材权利声明缺失（最值得补）**
MIT 只覆盖代码、文档与本仓库原创产物；`assets/references/` 里 6 张压力测试图 + 5 张基线参考图来自公开网络图片检索（docs 里提到正定博物馆、国立故宫博物院等藏品出处），照片权利不随 MIT 授权。仓库里没有独立的权利说明。
→ 新增 `assets/references/CREDITS.md`，并在 README 边界段补一句。说明中如实标注「原始页面 URL／摄影者／授权条款未留存，待维护者核实」，**没有编造来源链接**。

**② `Makefile` 的 `package` 目标仍输出旧名 `aether-vessel-adapter.zip`** —— 全仓唯一旧名残留。改名后 `make package` 会产出旧名压缩包。
→ 改为 `zhiqi-shangxiang.zip`。

**③ README 结构行写 `index.html`「零外链」**，但落地页有一个指向 GitHub 仓库的导航 `<a href>`。成品页本身确实零外链，措辞易混淆。
→ 改为「零外部资源依赖」。

**④ CI 装了用不到的 Playwright**：`requirements.txt` 把 `playwright>=1.44` 列为必装，而 `verify` workflow 只跑静态校验。
→ 新增 `requirements-ci.txt`（仅 numpy / opencv-headless / Pillow），CI 改用它；`requirements.txt` 里 Playwright 改为可选注释，并写明浏览器验收的安装命令。

> 补丁应用后 MANIFEST 同步到 109 项；已在**全新干净克隆**上做 `git apply --check` + 实际应用 + `verify_repo.py` 预演：**38/38 全过**。

## 五、如实边界

- 本沙箱用 `curl` / Chromium 直连 `github.io` 的子路径被环境侧策略拒为 403（`policy_default_denied`），**不是 Pages 部署失败**：换访问通道后首页与两个成品页都能取到正确内容，Actions 的 `pages build and deployment` 也是 success。因此「线上能转」是通过页面内容 + CI 状态确认的，**没能在浏览器里实跑 WebGL 自检**；建议你在自己浏览器打开成品页按一次 `A` 确认 10/10。
- 线上成品页抬头仍带 v12 引擎继承的「矢 量 诗 器 / CEL-SHADED STUDY」与「① 观感版」等控件文案。按此前约定「纯器无字」指画面与器身，控件文字保留，**不是 bug**；若想让命名更统一，可另做一次抬头清理。
- 本审阅只读取公开仓库与 Pages，**未对远端做任何写操作**；补丁是本地文件，是否应用由你决定。

## 六、补丁用法

```bash
cd zhiqi-shangxiang
git apply /path/to/zhiqi-shangxiang_审阅补丁.patch
python3 tests/verify_repo.py      # 应仍为 PASS 38 / FAIL 0
git add -A && git commit -m "docs: 补第三方素材声明与命名收口"
```

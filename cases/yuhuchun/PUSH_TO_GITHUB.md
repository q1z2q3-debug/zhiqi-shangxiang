# 推送到 GitHub

本备份包内含一个已初始化的本地 git 仓库（`.git/`），解开后**不需要重新 `git init`**。

## ⚠️ 先决定：Public 还是 Private

`assets/参考图.jpg` 是你上传的原始照片，`assets/01*`–`05*` 与
`assets/用户反馈_侧视格.png` 都是它的衍生图。
**仓库设为 Public，这些图片会一并公开。**

- 不介意 → Public，可直接开 GitHub Pages（Public 仓库 Pages 免费）。
- 介意 → **Private**；Pages 在免费版 Private 仓库不可用，用单文件版
  `青花瓷瓶3D复原.html` 直接发给别人即可。
- 想公开代码但不想公开原图 → 开一个发布分支删除 `assets/参考图.jpg`，
  但要清楚这会**破坏一键复现**，并在该分支 README 里写明。

许可边界见 `NOTICE.md`。

## 1. 建仓并推送

```bash
cd 青花瓷瓶3D复原-GitHub仓库

# 方式 A：GitHub CLI（推荐）
gh auth login
gh repo create aether-vase-restoration --private --source=. --remote=origin --push
# 若确定公开，把 --private 换成 --public

# 方式 B：网页建仓后手动关联
# 在 github.com 新建空仓库（不要勾选 README / LICENSE / .gitignore，避免冲突）
git remote add origin https://github.com/<你的用户名>/aether-vase-restoration.git
git branch -M main
git push -u origin main
```

中文文件名在 GitHub 网页与 git 中均按 UTF-8 正常显示，`.gitattributes` 已配置。

> 若执行 git 命令报 `detected dubious ownership`（在容器 / 共享目录里解压时常见），
> 执行一次即可：
> ```bash
> git config --global --add safe.directory "$(pwd)"
> ```
> 这是因为备份包保留了原始文件所有权信息；在你自己机器上正常解压不会遇到。

### 关于提交者信息

本地初始 commit 用的是中性占位身份（`AETHER VASE Backup`）。
想改成自己的：

```bash
git config user.name  "你的名字"
git config user.email "你的邮箱"
git commit --amend --reset-author --no-edit
git push -f origin main     # 仅在你确认仓库刚建、无人协作时这么做
```

## 2. 开启 GitHub Pages

工作流 `.github/workflows/pages.yml` 会在 `main` 分支推送时自动构建并部署：

1. 仓库 → **Settings → Pages**
2. **Build and deployment → Source** 选 **GitHub Actions**
3. 推送一次 `main`，等 Actions 跑完，访问
   `https://<用户名>.github.io/aether-vase-restoration/`

站点只发布静态入口 `index.html` + `青花瓷瓶3D复原.html` + `预览.png` +
`assets/` + `vendor/`，不会把 `tools/`、`runs/`、`archive/` 传上去。
`index.html` 依赖的两个本地文件（`vendor/three.min.js`、`assets/_inline.js`）
都已包含在内，Pages 上同样是零外部引用。

## 3. CI 自检

`.github/workflows/ci.yml` 跑 `tools/ci_check.py`：
零外部引用、内联脚本语法、三方数字一致、gate 状态、关键文件齐全。

它**不跑 WebGL 实拍**（GitHub runner 没有配置 SwiftShader 渲染环境），
完整 12 组视觉回归请在本地执行 `python3 tools/最终验证.py`。

## 4. 仓库体积说明

约 46 MB，主要是 `runs/` 历次运行归档、`shots/` 实拍、
`docs/` 证据图和 `archive/` 历史发布包。这是刻意的：
**备份要能脱离网络独立复现**，不能只留源码。

若只想放轻量源码仓：

```bash
git rm -r --cached archive runs
# 再把这两行加进 .gitignore 后提交
```

但这样会失去「历史可追溯」这项能力，请自行权衡。

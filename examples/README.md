# examples

## 直接打开

- `八方梅瓶_突破版3D.html` — V13，正八棱，19.39 MB
- `六方瓶_突破版3D.html` — V13，正六棱，21.73 MB

单文件、零外链、无需服务器。`X` 切四档，第四档 `N` 切圆/棱对照，`A` 跑 10 项自检。

## workspace/

`workspace/八方/` 放了一整套**实测资产**（网格 JSON、四套母本 JPG 与矢量 SVG、三视线描稿、棱角 OBJ、诊断板、`适配实测.json`），可直接离线复现构建：

```bash
python3 src/build_v13.py --out examples/workspace/八方 --name 八方梅瓶 --html repro_八方.html
```

`workspace/六方/` 只放了参考图与实测 JSON，其余资产用 `make repro6` 一键重建。

## 关于体积

两个 HTML 的贴图是 base64 内嵌，合计约 41 MB。若希望 GitHub 仓库轻量，可在 `.gitignore` 里加 `examples/*.html`，本地用 `make repro8` / `make repro6` 重建；本打包**保留**成品，开箱即可看。

v12 三档基线成品未随包附带（10 MB），用 `make baseline` 重建并输出到 `build/baseline/梅瓶_适配器3D.html`（`build/` 已被 `.gitignore` 忽略）。

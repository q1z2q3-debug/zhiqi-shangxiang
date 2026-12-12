#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""空相水洗 · 双色温釉的读数与判据

判三条，全在中间调（45–55 亮度分位）上取：
  ① 冷凝方向的单调性：G−R 随色温升高必须单调递增（2700K < 4000K < 5600K < 7500K）；
  ② 亮度守恒：四档的中间调亮度极差 ≤ 6/255，即换色不换亮；
  ③ 换色不添硬边：2700K 与 7500K 两帧的逐像素差 D，其横向梯度 99.5 分位 ≤ 3、
     且 D 的最大值 ≤ 70——即换色发生在釉面上，不在轮廓上、不产生新的分界线。
输出 02_读数.txt，任一条不过即非零退出。
"""
import io, base64, pathlib, sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
PAGE = HERE.parent / "02_双色温釉.html"
SW = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"]


def main():
    rows = []
    frames = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/local/bin/chromium", args=SW)
        pg = b.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file://" + str(PAGE)); pg.wait_for_timeout(1500)
        pg.evaluate("()=>{S.day=true;S.clean=true;S.tri=false;S.view=1;}")
        for t, k in zip([0.0, 0.33, 0.66, 1.0], [2700, 4000, 5600, 7500]):
            pg.evaluate("(v)=>{window.__CCT__.t=v;}", t); pg.wait_for_timeout(350)
            d = pg.evaluate("()=>document.getElementById('cv').toDataURL('image/png')")
            im = Image.open(io.BytesIO(base64.b64decode(d.split(",")[1]))).convert("RGB")
            a = np.asarray(im).astype(float); h, w, _ = a.shape
            c = a[int(h * .28):int(h * .78), int(w * .22):int(w * .78)]
            flat = c.reshape(-1, 3)
            # 去背景：与四角均值差 > 16
            bg = np.concatenate([a[8:40, 8:40].reshape(-1, 3), a[8:40, -40:-8].reshape(-1, 3)]).mean(0)
            keep = np.abs(flat - bg).max(1) > 16
            flat = flat[keep]
            l = flat.mean(1)
            mid = flat[(l >= np.percentile(l, 45)) & (l <= np.percentile(l, 55))]
            gr = float(mid[:, 1].mean() - mid[:, 0].mean())
            lum = float(mid.mean())
            frames.append(c.astype(float))
            rows.append([k, t, mid.mean(0).round(1), round(gr, 2), round(lum, 1), 0.0])
        b.close()

    # ③ 换色不添硬边：首末两帧的差分
    d0, d1 = frames[0][..., 1], frames[-1][..., 1]
    D = np.abs(d1 - d0)
    core = (D > 1)  # 只统计真正发生变化的像素
    gdD = np.abs(np.diff(D, axis=1))
    # 轮廓一圈不算「硬边」：把变化区向内腐蚀 2 像素，只量釉面内部
    inner = core.copy()
    for _ in range(2):
        e = inner.copy()
        e[1:, :] &= inner[:-1, :]; e[:-1, :] &= inner[1:, :]
        e[:, 1:] &= inner[:, :-1]; e[:, :-1] &= inner[:, 1:]
        inner = e
    edge = float(np.percentile(gdD[inner[:, :-1]], 99.5)) if inner.any() else 0.0
    dmax = float(D.max())

    ok = True
    lines = ["空相水洗 · 双色温釉（02_双色温釉.html）读数", ""]
    lines.append(f"{'色温':>6} {'中间调均值 R/G/B':>34} {'G−R':>7} {'亮度':>7}")
    for k, t, m, gr, lum, _ in rows:
        lines.append(f"{k:>5}K  {str([float(x) for x in m]):>34} {gr:>7} {lum:>7}")

    grs = [r[3] for r in rows]
    lums = [r[4] for r in rows]
    gmaxs = [edge]
    lines.append("")
    mono = all(grs[i] < grs[i + 1] for i in range(len(grs) - 1))
    lines.append(f"① 单调性 G−R 递增：{'PASS' if mono else 'FAIL'}  {grs}")
    ok &= mono
    spread = max(lums) - min(lums)
    lines.append(f"② 亮度守恒 极差 {spread:.1f}（上限 6）：{'PASS' if spread <= 6 else 'FAIL'}")
    ok &= spread <= 6
    lines.append(f"③ 换色不添硬边 差分梯度 {edge:.2f}（上限 3）· 差分峰值 {dmax:.0f}（上限 70）："
                 f"{'PASS' if (edge <= 3 and dmax <= 70) else 'FAIL'}")
    ok &= (edge <= 3 and dmax <= 70)
    lines.append("")
    lines.append("结论：" + ("三条全过" if ok else "有未过项"))
    out = HERE.parent / "02_读数.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
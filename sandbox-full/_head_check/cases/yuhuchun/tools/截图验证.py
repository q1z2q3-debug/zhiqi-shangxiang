# -*- coding: utf-8 -*-
"""无头 Chromium 截图 + 静态自检。
对照 AETHER ISLE 仓库 tools/check.mjs / tools/screenshot.mjs 的职责：
断言控制台 0 报错、ready 标志、画布尺寸、零外部引用，并实拍各视角。

运行： python3 tools/截图验证.py
产物： shots/*.png（08 供独立 evaluate.py 做外部复核）、预览.png
"""
import subprocess, sys, time, socket, re, json, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "shots"
SHOTS.mkdir(exist_ok=True)
SINGLE = ROOT / "青花瓷瓶3D复原.html"

# --- 静态自检：单文件必须零外部引用、脚本语法可解析 ---
html = SINGLE.read_text(encoding="utf-8")
refs = [u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"', html) if not u.startswith("#")]
assert not refs, f"存在外部引用：{refs}"
scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
tmp = Path("/data/workspace/_standalone_check.js")
tmp.write_text(scripts[-1], encoding="utf-8")
chk = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
assert chk.returncode == 0, chk.stderr
tmp.unlink(missing_ok=True)
print("静态自检 OK：零外部引用 / 内联脚本语法通过")

from playwright.sync_api import sync_playwright
errs = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path="/usr/local/bin/chromium", headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage", "--enable-webgl",
              "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))

    t0 = time.time()
    page.goto(SINGLE.as_uri(), wait_until="load", timeout=90000)
    page.wait_for_function("window.AETHER && window.AETHER.ready === true", timeout=60000)
    print(f"首帧可交互 {time.time()-t0:.2f}s（SwiftShader 软件渲染）")
    page.wait_for_timeout(1500)

    assert page.eval_on_selector("#fallback", "e => getComputedStyle(e).display") == "none"
    assert page.eval_on_selector("canvas", "c => c.width > 0 && c.height > 0")

    def shot(name):
        page.screenshot(path=str(SHOTS / name))
        print("  shot", name)

    # 01 封面必须呈现参考站的默认状态（自转 ON / 描边 ON / DAYLIGHT），
    # 因此先不碰自转；拍完后再关，保证 02–08 与基准帧确定性。
    page.evaluate("window.AETHER.setMood('day')")
    page.wait_for_timeout(1200)
    shot("01_白昼.png")
    shutil.copy(SHOTS / "01_白昼.png", ROOT / "预览.png")
    assert "自转 · ON" in page.inner_text(".panel"), "封面未保持默认自转状态"

    page.evaluate("window.AETHER.setAutoRotate(false)")
    page.evaluate("window.AETHER.setMood('dusk')"); page.wait_for_timeout(1500)
    shot("02_黄昏.png")
    page.evaluate("window.AETHER.setMood('day')"); page.wait_for_timeout(1200)

    for view, name in [("front", "03_正视图.png"), ("left", "03b_侧视图.png"),
                       ("top", "04_俯视图.png"),
                       ("bottom", "05_底视图.png"), ("tri", "06_三视图.png")]:
        page.evaluate(f"window.AETHER.setView('{view}')"); page.wait_for_timeout(1100)
        shot(name)

    page.evaluate("window.AETHER.setView('free'); window.AETHER.setStep('矢量')")
    page.wait_for_timeout(1100); shot("07_矢量表达.png")

    # 外部复核基准帧：固定机位/光照/阶段，关描边、关证据可视化、关舞台、关自转。
    # 同时隐藏所有 HUD 文字层：基准帧只比对器物，不因外证数字/文案更新而漂移。
    # 这保证了「截图 → 评估 → 回写数字 → 重拍」两轮能收敛到同一组结果。
    page.evaluate("""() => {
      const A = window.AETHER;
      A.setView('front'); A.setMood('day'); A.setStep('上色');
      A.setOutline(false); A.setEvidence(false); A.setStage(false); A.setAutoRotate(false);
      A.setFreeze(true, 0);   // 固定 t=0，两次运行基准帧逐像素一致
      document.querySelectorAll('.hud, #triLabels, #loading').forEach(e => e.style.display = 'none');
    }""")
    page.wait_for_timeout(1400)
    shot("08_外部复核_正视.png")
    browser.close()

print("控制台错误数 =", len(errs))
for e in errs: print("  ", e)
assert not errs, "存在控制台错误"
print("截图与自检完成 →", SHOTS)

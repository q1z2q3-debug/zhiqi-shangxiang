# -*- coding: utf-8 -*-
"""最终验证：实开单文件页面，核验口径统一、UV 区间、着色、交互与数字一致性。

与 截图验证.py 的分工：
  截图验证.py = 静态自检 + 实拍（产出 shots/）
  最终验证.py = 端到端交互断言（不产出截图，只把干净默认帧复制为 预览.png）

v4.1 新增四组回归断言（用户截图报的「侧视洗白竖带 / 三视图穿帮」）：
  A. shader 的 uLowA/uLowB 与 assets/_inline.js 的 uv.lowConf 逐位一致
  B. 三视图 tri-mode 生效：大标题/证据卡隐藏、控制面板半透明
  C. 正/背/左/右四视角的「中央蓝占比 / 两侧蓝占比」≥0.75
     —— 若低置信渐隐或 sin(θ) 拖影回归，中央会显著洗白，比值会掉下来
  D. 三视图截图里漂浮碎石（暗紫块）像素数 < 300

由 tools/一键复现.py 在最后一步调用；也可单独运行。
依赖 playwright + Chromium + numpy + Pillow。
"""
import io, json, re, subprocess, tempfile, shutil
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SINGLE = ROOT / "青花瓷瓶3D复原.html"
HEAD = "window.__RESTORATION__ = "

exp = json.loads((ROOT / "assets/外部复核.json").read_text(encoding="utf-8"))
data = json.loads((ROOT / "assets/_inline.js").read_text(encoding="utf-8")[len(HEAD):-1])
uv = data["uv"]

html = SINGLE.read_text(encoding="utf-8")

# --- 静态：零外部引用 + 内联脚本语法 ---
refs = [u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"', html) if not u.startswith("#")]
assert not refs, f"外部引用残留：{refs}"
scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
    f.write(scripts[-1]); tmp = Path(f.name)
try:
    chk = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
    assert chk.returncode == 0, chk.stderr
finally:
    tmp.unlink(missing_ok=True)
print("✓ 零外部引用 / 内联脚本语法通过")


def blue_ratio(png_bytes):
    """瓶身腹部：中央 1/3 与两侧 2/3 的蓝花像素占比之比。"""
    im = np.array(Image.open(io.BytesIO(png_bytes)).convert("RGB"))
    roi = im[360:640, 560:880]
    b, r = roi[..., 2].astype(float), roi[..., 0].astype(float)
    blue = ((b - r) > 25) & (b < 210)
    col = blue.mean(0); n = len(col)
    c = col[n // 3:2 * n // 3].mean()
    s = np.concatenate([col[:n // 3], col[2 * n // 3:]]).mean()
    return float(c / max(s, 1e-6))


def purple_count(png_bytes):
    """漂浮碎石是暗紫低模块；青花深蓝 R<70 不会被计入。"""
    im = np.array(Image.open(io.BytesIO(png_bytes)).convert("RGB")).astype(int)
    R, G, B = im[..., 0], im[..., 1], im[..., 2]
    m = (R > 70) & (G < 95) & (B > 72) & (abs(R - B) < 45) & (R > G + 18)
    return int(m.sum())


errs = []
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path="/usr/local/bin/chromium", headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage", "--enable-webgl",
              "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    pg.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))

    pg.goto(SINGLE.as_uri(), wait_until="load", timeout=90000)
    pg.wait_for_function("window.AETHER && window.AETHER.ready===true", timeout=60000)
    pg.wait_for_timeout(1400)
    assert pg.eval_on_selector("#fallback", "e=>getComputedStyle(e).display") == "none"
    assert pg.eval_on_selector("canvas", "c=>c.width>0 && c.height>0")
    print("✓ file:// 独立打开 / ready / canvas 非零")

    # 页面四项外证数字与独立评估文件逐位一致
    ids = {"exTex": "正面纹理SSIM", "exStruct": "结构SSIM",
           "exEdge": "边界IoU", "exCov": "青花覆盖率偏差"}
    for el, key in ids.items():
        got = pg.inner_text("#" + el)
        assert abs(float(got) - exp[key]) < 1e-6, f"{el}: 页面 {got} != 文件 {exp[key]}"
    print("✓ 页面四项外证数字与独立评估文件完全一致")

    ev = pg.inner_text("#evidence")
    assert "INFERRED" in ev and "UNCALIBRATED" in ev and "LOW-CONF" in ev
    assert "u∈[0.75,1]∪[0,0.25]" in ev and "u∈[0.25,0.75]" in ev
    assert "不可互相比较" in ev
    assert "不淡化贴图" in ev
    print("✓ 证据分级 / UV 口径 / 指标口径警示 / 低置信表现 四处文本统一")

    # A. 低置信区间由数据源下发，且与生成侧同源
    low = pg.evaluate("""() => {
      const mats=[];
      window.AETHER.scene.traverse(o=>{
        if(o.material && o.material.uniforms && o.material.uniforms.uLowA) mats.push(o.material);
      });
      const m=mats[0];
      return {n:mats.length,
              a:[m.uniforms.uLowA.value.x,m.uniforms.uLowA.value.y],
              b:[m.uniforms.uLowB.value.x,m.uniforms.uLowB.value.y],
              backStart:m.uniforms.uBackStart.value, backEnd:m.uniforms.uBackEnd.value};
    }""")
    assert low["n"] > 0
    assert all(abs(low["a"][i] - uv["lowConf"][0][i]) < 1e-6 for i in (0, 1))
    assert all(abs(low["b"][i] - uv["lowConf"][1][i]) < 1e-6 for i in (0, 1))
    assert abs(low["backStart"] - uv["backStart"]) < 1e-9
    assert abs(low["backEnd"] - uv["backEnd"]) < 1e-9
    assert "offset.x=.25" not in html and "t.offset.x" not in html
    print(f"✓ UV 统一：lowConf {low['a']} / {low['b']} = 数据源，渲染侧零 offset")

    # 三色 ramp 真正生效（非注册不生效）
    assert "vec3 ramp = mix(uShadow,uMid,b1)" in html
    assert "base*gain : ramp" in html
    print("✓ 三色 ramp 真正参与着色")

    init_ev = pg.inner_text("#evToggle")
    pg.keyboard.press("b"); pg.wait_for_timeout(300)
    assert pg.inner_text("#evToggle") != init_ev
    pg.keyboard.press("b"); pg.wait_for_timeout(300)
    assert pg.inner_text("#evToggle") == init_ev
    print(f"✓ B 键证据层开关（默认 {init_ev.strip()}）")

    # C. 四个正交视角都不该出现中央洗白竖带
    pg.evaluate("window.AETHER.setAutoRotate(false); window.AETHER.setMood('day')")
    pg.wait_for_timeout(1000)
    ratios = {}
    for v in ["front", "back", "left", "right"]:
        pg.evaluate(f"window.AETHER.setView('{v}')")
        pg.wait_for_timeout(950)
        ratios[v] = blue_ratio(pg.screenshot())
        assert ratios[v] >= 0.75, f"{v} 出现中央洗白带：中央/两侧 = {ratios[v]:.3f}"
    print("✓ 正/背/左/右 无洗白竖带：" +
          " / ".join(f"{k} {v:.2f}" for k, v in ratios.items()))

    # B + D. 三视图：HUD 让位、舞台装饰收起
    pg.evaluate("window.AETHER.setView('tri')"); pg.wait_for_timeout(1000)
    assert pg.eval_on_selector("#triLabels", "e=>getComputedStyle(e).display") == "grid"
    assert pg.evaluate("document.body.classList.contains('tri-mode')")
    assert pg.eval_on_selector(".hud-top", "e=>getComputedStyle(e).display") == "none"
    assert pg.eval_on_selector("#evidence", "e=>getComputedStyle(e).display") == "none"
    op = float(pg.eval_on_selector(".tools", "e=>getComputedStyle(e).opacity"))
    assert op < 0.5, f"三视图控制面板未半透明：opacity={op}"
    pc = purple_count(pg.screenshot())
    assert pc < 300, f"三视图仍有漂浮碎石穿帮：暗紫像素 {pc}"
    print(f"✓ 三视图 HUD 让位（tools opacity {op:.2f}）/ 舞台收起（碎石像素 {pc}）")

    pg.mouse.move(350, 220); pg.mouse.down(); pg.mouse.move(450, 250); pg.mouse.up()
    pg.wait_for_timeout(300)
    assert pg.evaluate("window.AETHER.state.view") == "tri"
    assert "y>=H/2?2:0" in html
    print("✓ 三视图四格标签 + 上半屏命中修正")

    pg.keyboard.press("t"); pg.wait_for_timeout(300)
    assert pg.evaluate("window.AETHER.state.view") == "free"
    assert not pg.evaluate("document.body.classList.contains('tri-mode')")
    pg.evaluate("window.AETHER.setMood('dusk')"); pg.wait_for_timeout(1300)
    assert pg.inner_text("#state-line") == "GOLDEN HOUR"
    pg.evaluate("window.AETHER.setMood('day')"); pg.wait_for_timeout(1200)
    assert pg.inner_text("#state-line") == "DAYLIGHT"
    print("✓ T 退出三视图 / tri-mode 复原 / 昼夜环境状态机 900ms 收尾")

    pg.evaluate("window.AETHER.setStep('矢量')"); pg.wait_for_timeout(400)
    assert pg.evaluate("window.AETHER.state.step") == "矢量"
    pg.evaluate("window.AETHER.setStep('上色')")
    print("✓ 四阶段并联表达切换")
    b.close()

print("控制台错误数 =", len(errs))
for e in errs:
    print("  ", e)
assert not errs, "存在控制台错误"

# 交付预览取干净的默认白昼帧，避免把交互后的临时状态当成封面
shutil.copy(ROOT / "shots" / "01_白昼.png", ROOT / "预览.png")
print("✓ 预览.png 取自干净默认帧")
print("全部最终验证通过")

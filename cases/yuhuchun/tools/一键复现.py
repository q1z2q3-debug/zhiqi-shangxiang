# -*- coding: utf-8 -*-
"""一键复现：把「生成 → 构建 → 实拍 → 独立评估 → 回写 → 再实拍 → 再评估 → 终构建」
串成一条命令，并断言全局数字一致。

解决的问题：外部复核数字由渲染截图算出，又要回写到页面，形成一条反馈回路。
若只跑一遍，页面显示的是上一轮数字、评估文件是这一轮数字、shots 里又是更早的数字，
三处不统一。本脚本让基准帧隐藏 HUD（只比对器物），使回路在两轮内收敛，
最后由 `_assert_consistent()` 做三方逐位校验。

运行： python3 tools/一键复现.py
"""
import json, subprocess, sys, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEAD = "window.__RESTORATION__ = "
NUMKEYS = ["正面纹理SSIM", "结构SSIM", "边界IoU", "青花覆盖率偏差"]


def run(script):
    print(f"\n=== {script} ===", flush=True)
    subprocess.run([sys.executable, "-u", str(ROOT / script)], check=True, cwd=ROOT)


def inline_data():
    return json.loads((ROOT / "assets/_inline.js").read_text(encoding="utf-8")[len(HEAD):-1])


def write_external(e):
    """把独立评估结果回写到单文件数据源（唯一写入点）。"""
    d = inline_data()
    d["external"] = e
    (ROOT / "assets/_inline.js").write_text(
        HEAD + json.dumps(d, ensure_ascii=False) + ";", encoding="utf-8")
    (ROOT / "assets/外部复核.json").write_text(
        json.dumps(e, ensure_ascii=False, indent=2), encoding="utf-8")


def current():
    return json.loads((ROOT / "assets/外部复核.json").read_text(encoding="utf-8"))


def assert_consistent():
    """三方一致（只读）：评估文件 / 单文件数据源 / 最终 HTML 里的数字。"""
    e = current()
    html = (ROOT / "青花瓷瓶3D复原.html").read_text(encoding="utf-8")
    d = inline_data()
    for k in NUMKEYS:
        v = e[k]
        assert d["external"][k] == v, f"_inline.js 不一致: {k}"
        # HTML 里是 json.dumps 后的字面量，用完整小数串核对
        assert f'"{k}":{v}' in html or f'"{k}": {v}' in html, \
            f"单文件 HTML 未内联最新 {k}={v}"
    print("\n✓ 三方一致：外部复核.json / _inline.js / 青花瓷瓶3D复原.html")


def main():
    run("tools/复原流水线.py")          # 生成侧：贴图、轮廓、证据分级、metrics
    run("tools/build_standalone.py")    # 首次构建（external 暂为上轮值）
    run("tools/截图验证.py")             # 8 张实拍；08 隐藏 HUD
    run("tools/evaluate.py")            # 独立外部复核
    first = {k: current()[k] for k in NUMKEYS}

    write_external(current())           # 回写
    run("tools/build_standalone.py")    # 带新数字的构建
    run("tools/截图验证.py")             # 重拍：01–07 显示新数字，08 逐像素不变
    run("tools/evaluate.py")            # 复算，应与上轮逐位相同
    second = {k: current()[k] for k in NUMKEYS}

    print("\n=== 收敛检查 ===")
    for k in NUMKEYS:
        print(f"  {k}: {first[k]} → {second[k]}")
    assert first == second, "两轮评估未收敛：基准帧并非确定性，检查 setFreeze / HUD 层"

    # 幂等回写 + 终构建，然后三方校验
    e = current()
    e["复现性"] = ("基准帧固定 t=0 且隐藏 HUD；一键复现两轮收敛，"
                   "截图与评估输出逐位一致")
    write_external(e)
    run("tools/build_standalone.py")
    assert_consistent()
    run("tools/最终验证.py")        # 实开页面核验交互、UV、数字三方一致
    run("tools/生成对照图.py")      # 用本轮 shots 重生成 v4.1 修复对照证据

    print("\n全部完成。产物：青花瓷瓶3D复原.html / 预览.png / shots/ / docs/对照图 / assets/ / runs/")


if __name__ == "__main__":
    main()

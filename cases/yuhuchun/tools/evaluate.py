# -*- coding: utf-8 -*-
"""独立外部复核：渲染截图 vs 用户原图。

硬约束（对应《专家评审与工作流指导》H1 / G5）：
  * 本脚本不 import 复原流水线任何函数，只读取「渲染截图」与「原图」两个文件；
  * 参考对象一律是用户提供的原图，不是流水线自己的中间产物；
  * 不输出单一合成分，所有指标分列并标注参考对象；
  * 颜色未标定，故不计算 LAB / ΔE，不做色彩精度宣称。

运行： python3 tools/evaluate.py
产物： assets/外部复核.json（复原流水线重跑时会内联进 HTML）
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
import cv2
from skimage.metrics import structural_similarity as ssim

ROOT = Path(__file__).resolve().parents[1]
SHOT = ROOT / "shots" / "08_外部复核_正视.png"
SRC = ROOT / "assets" / "参考图.jpg"
OUT = ROOT / "assets" / "外部复核.json"

def largest_bbox(mask):
    m = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        return (0, 0, mask.shape[1], mask.shape[0]), m
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    x, y, w, h = st[k, :4]
    pad = 6
    return (max(0, x - pad), max(0, y - pad),
            min(mask.shape[1], x + w + pad), min(mask.shape[0], y + h + pad)), (lab == k).astype(np.uint8)

def render_bbox(im):
    """固定机位截图：天空偏蓝、HUD 面板偏暗，只有白釉是「三通道都亮且近中性」。
    在中央带内做行/列投影取 1%–99% 分位，避免把天空当成最大连通域。"""
    h, w = im.shape[:2]
    c0, c1 = int(w * .30), int(w * .70)
    central = im[:, c0:c1]
    diff = central[..., 2].astype(int) - central[..., 0].astype(int)
    white = ((central.min(2) > 205) & (np.abs(diff) < 28))
    rows, cols = white.sum(1), white.sum(0)
    ys, xs = np.where(rows > 4)[0], np.where(cols > 4)[0]
    y0, y1 = int(np.percentile(ys, 1)), int(np.percentile(ys, 99))
    x0, x1 = c0 + int(np.percentile(xs, 1)), c0 + int(np.percentile(xs, 99))
    fg = np.zeros((h, w), np.uint8)
    fg[:, c0:c1] = cv2.dilate(white.astype(np.uint8) * 255, np.ones((15, 15), np.uint8))
    return (x0, y0, x1, y1), fg

def prep(path, is_render):
    im = np.array(Image.open(path).convert("RGB"))
    if is_render:
        box, fg = render_bbox(im)
    else:
        # 原图背景是冷灰蓝渐变：用 GrabCut 做前景/背景分割，避免把亮背景当瓶身
        mask = np.zeros(im.shape[:2], np.uint8)
        rect = (18, 10, im.shape[1] - 36, im.shape[0] - 40)
        bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
        cv2.grabCut(cv2.cvtColor(im, cv2.COLOR_RGB2BGR), mask, rect,
                    bgd, fgd, 6, cv2.GC_INIT_WITH_RECT)
        seed = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
        box, fg = largest_bbox(seed)
    x0, y0, x1, y1 = box
    crop = im[y0:y1, x0:x1]
    fg = fg[y0:y1, x0:x1]
    out = cv2.resize(crop, (256, 512), interpolation=cv2.INTER_AREA)
    fg = cv2.resize(fg, (256, 512), interpolation=cv2.INTER_NEAREST)
    return out, fg

a, fa = prep(SHOT, True)      # 被评对象：固定机位渲染截图
b, fb = prep(SRC, False)      # 参考对象：用户原图（外部真值）

ga = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
gb = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY)
struct = float(ssim(ga, gb, data_range=255))

# 青花发色图：B−R 归一化；只在各自瓶身掩膜内统计，排除天空
ba = np.clip((a[..., 2].astype(float) - a[..., 0].astype(float)) / 130.0, 0, 1)
bb = np.clip((b[..., 2].astype(float) - b[..., 0].astype(float)) / 130.0, 0, 1)
texture = float(ssim((ba * 255).astype(np.uint8), (bb * 255).astype(np.uint8), data_range=255))

# 结构边界：Canny + 膨胀后 IoU（对分割阈值不敏感）
ea = cv2.dilate(cv2.Canny(ga, 45, 130), np.ones((3, 3), np.uint8)) > 0
eb = cv2.dilate(cv2.Canny(gb, 45, 130), np.ones((3, 3), np.uint8)) > 0
inter, union = float((ea & eb).sum()), float((ea | eb).sum())
edge_iou = inter / union if union else 0.0

ca = float(((ba > .25) & (fa > 0)).sum()) / max(float((fa > 0).sum()), 1)
cb = float(((bb > .25) & (fb > 0)).sum()) / max(float((fb > 0).sum()), 1)
coverage = abs(ca - cb) / max(cb, 1e-6)

res = {
    "说明": "独立评估脚本，不 import 生成侧代码；参考对象=用户提供的原图，不是流水线中间产物。",
    "被评对象": "固定机位渲染截图（白昼 / 正视 / ④上色 / 关描边 / 关证据可视化 / 关舞台 / 关自转）",
    "参考对象": "assets/参考图.jpg",
    "对齐方式": "各自自动提取瓶身最大连通域包围盒 → 统一缩放到 256×512；青花覆盖率只在瓶身掩膜内统计",
    "正面纹理SSIM": round(texture, 4),
    "结构SSIM": round(struct, 4),
    "边界IoU": round(edge_iou, 4),
    "青花覆盖率偏差": round(coverage, 4),
    "青花覆盖率": {"渲染": round(ca, 4), "原图": round(cb, 4)},
    "色彩状态": "未标定（原图无色卡/灰卡/光源色温记录），不计算 LAB / ΔE",
    "留出带": "实测半周展开图内相对 u∈[0.75,0.95] 未参与任何参数搜索（非几何 UV 坐标）；记录于 runs/<id>/metrics.json",
    "UV口径": "几何 UV：u=0 正对相机，实测半周 u∈[0.75,1]∪[0,0.25]，推测半周 u∈[0.25,0.75]；渲染截图不含推测区标注（基准帧已关证据可视化）。",
    "指标口径警示": "本文件为【渲染截图 vs 摄影原片】；assets/评估记录.json 为【展开图配准后诊断分】。两者参考对象与配准方式不同，不可互相比较或合成分数。",
    "局限": [
        "渲染为手写 toon 分阶 + 云海环境，与原图摄影光照不同，SSIM 只宜作同版本相对回归，不作为绝对复原精度",
        "单张正面照无背面信息；背面为平移周期延拓推测，不在本复核范围内",
        "包围盒对齐不是特征点配准，器型比例差异会同时压低结构类指标",
    ],
}
OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

# 人工目检并排图：让「自动配准是否配歪」可被一眼验证，避免只看数字
side = np.concatenate([a, np.full((512, 8, 3), 255, np.uint8), b], axis=1)
side_path = ROOT / "shots" / "09_外部复核_并排.png"
side_path.parent.mkdir(exist_ok=True)
Image.fromarray(side).save(side_path)

print(json.dumps({k: v for k, v in res.items() if isinstance(v, (int, float))}, ensure_ascii=False, indent=2))
print("→", OUT)
print("→", side_path)

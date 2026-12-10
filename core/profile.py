# -*- coding: utf-8 -*-
"""器形剖面：Catmull-Rom 过控制点。

输入是 [(v, r)]，v 为归一化器高 0..1（0 在口沿），r 为「半径 / 器高」的无量纲比。
输出 r(v) 乘 H 得图纸单位。用 Catmull-Rom 而非分段线性，是为了轮廓无棱；
用「过点」而非 B 样条，是为了控制点就是实测点（照片量出来的半径不被拉走）。
"""
import numpy as np


def catmull_rom(points, v):
    """单点求值，与 build.py 原实现逐运算一致（含端点钳位）。"""
    v = min(max(v, 0.0), 1.0)
    P_ = points
    i = 0
    while i < len(P_) - 2 and v > P_[i + 1][0]:
        i += 1
    p0 = P_[max(i - 1, 0)]
    p1, p2 = P_[i], P_[i + 1]
    p3 = P_[min(i + 2, len(P_) - 1)]
    span = p2[0] - p1[0] or 1e-9
    t = (v - p1[0]) / span
    t2, t3 = t * t, t * t * t
    r = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
               (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
               (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
    return max(r, 0.0)


class Profile(object):
    """一件器物的侧剖线。H 为图纸器高，points 为归一化控制点。"""

    def __init__(self, points, H=1000.0, name='未命名'):
        self.points = [(float(a), float(b)) for a, b in points]
        self.H = float(H)
        self.name = name
        if len(self.points) < 4:
            raise ValueError('控制点少于 4 个，Catmull-Rom 无定义')

    def r_norm(self, v):
        return catmull_rom(self.points, v)

    def r(self, v):
        return self.r_norm(v) * self.H

    @property
    def rmax(self):
        return max(p[1] for p in self.points)

    def sample(self, n=600):
        """等 v 采样，返回长度 n 的半径数组（图纸单位）。"""
        return np.array([self.r(t) for t in np.linspace(0, 1, n)], dtype=np.float64)

    def slope(self, n=600):
        """dr/dv 的数值导数，与半径采样同长度。"""
        prof = self.sample(n)
        return np.gradient(prof, 1.0 / (n - 1))

    def aspect(self):
        """高径比（高 / 最大直径），梅瓶约 1.9、玉壶春约 2.4。"""
        return self.H / (2 * self.rmax * self.H)

    def bulge(self, n=600, tol=0.05):
        """r(v) 的显著峰数：1 单鼓（梅瓶／玉壶春），2 多鼓（葫芦／蒜头）。

        注意圈足的微撇会在 v≈0.98 造出一个小峰，若只数导数变号，梅瓶会被判成
        多鼓器。所以要求峰的「突出度」——峰顶比左右就近谷底高出的量——超过
        tol × 最大半径才算一个鼓。
        """
        prof = self.sample(n)
        rmax = float(prof.max()) or 1.0
        peaks = [i for i in range(1, len(prof) - 1)
                 if prof[i] >= prof[i - 1] and prof[i] > prof[i + 1]]
        strong = 0
        for i in peaks:
            l = i
            while l > 0 and prof[l - 1] <= prof[l]:
                l -= 1
            r = i
            while r < len(prof) - 1 and prof[r + 1] <= prof[r]:
                r += 1
            prom = prof[i] - max(prof[l], prof[r])
            if prom > tol * rmax:
                strong += 1
        return max(1, strong) if peaks else 0


# 梅瓶：小口、短颈、丰肩、长腹渐收、胫收、足微撇。35 个控制点取自实测侧拍。
MEIPING = [
    (0.000, 0.041), (0.010, 0.043), (0.022, 0.040), (0.034, 0.035),
    (0.050, 0.033), (0.068, 0.034), (0.086, 0.040), (0.104, 0.052),
    (0.124, 0.072), (0.146, 0.100), (0.170, 0.134), (0.196, 0.170),
    (0.224, 0.202), (0.254, 0.228), (0.286, 0.246), (0.320, 0.257),
    (0.358, 0.262), (0.400, 0.261), (0.445, 0.255), (0.490, 0.246),
    (0.535, 0.235), (0.580, 0.222), (0.625, 0.208), (0.670, 0.192),
    (0.715, 0.175), (0.760, 0.158), (0.800, 0.143), (0.840, 0.130),
    (0.875, 0.120), (0.905, 0.114), (0.930, 0.114), (0.950, 0.120),
    (0.968, 0.128), (0.984, 0.132), (1.000, 0.130),
]

# 葫芦瓶：小足、下鼓丰、束腰、上鼓略小、细颈、口沿微撇。双鼓器，bulge()=2。
# 控制点按「腰最细、两鼓各一峰、颈近直壁」定，腰半径约为下鼓的 0.44、上鼓的 0.57。
GOURD = [
    (0.000, 0.030), (0.010, 0.038), (0.025, 0.050), (0.050, 0.072),
    (0.080, 0.105), (0.120, 0.150), (0.160, 0.192), (0.200, 0.215),
    (0.240, 0.222), (0.280, 0.218), (0.320, 0.205), (0.360, 0.185),
    (0.400, 0.160), (0.440, 0.132), (0.470, 0.110), (0.495, 0.098),
    (0.520, 0.100), (0.545, 0.112), (0.575, 0.132), (0.610, 0.152),
    (0.645, 0.166), (0.680, 0.172), (0.715, 0.168), (0.745, 0.155),
    (0.775, 0.132), (0.800, 0.110), (0.820, 0.088), (0.840, 0.072),
    (0.860, 0.062), (0.885, 0.058), (0.910, 0.058), (0.935, 0.060),
    (0.955, 0.064), (0.972, 0.070), (0.986, 0.076), (1.000, 0.074),
]

PRESETS = {'梅瓶': MEIPING, '葫芦': GOURD}


def get(name, H=1000.0):
    return Profile(PRESETS[name], H=H, name=name)
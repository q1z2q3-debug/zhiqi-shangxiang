# -*- coding: utf-8 -*-
"""制器尚象 · 内核 core

五块跨轨重复的代码收在这里，各轨只允许调用，不再各写一份：

    core.paths      仓库根定位（往上找 MANIFEST.json），以及「按名找素材」的解析器
    core.profile    器形剖面：Catmull-Rom 过控制点，r(v) / 采样 / 预设器型
    core.svgpath    SVG path 展平成折线（柱面投影与量化都要它）
    core.tex        展开贴图 ⇄ 器身：逆映射、双线性、接缝交叉淡化、法线着色
    core.page       单文件页：base64 内嵌、占位符强校验、零外链自检

约定：所有模块不写死任何工程的目录，不 import 任何 cases/ 下的东西。
"""
from . import paths, profile, svgpath, tex, page

__all__ = ['paths', 'profile', 'svgpath', 'tex', 'page']
__version__ = '1.0.0'
# -*- coding: utf-8 -*-
"""兼容层：SVG path 展平器已移入 core.svgpath。

本文件只做转发，老脚本里的 `import geo` / `geo.flatten(d)` 继续可用，
新代码请直接 `from core.svgpath import flatten`。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from core.svgpath import (  # noqa: E402,F401
    _bez, _quad, _arc, flatten, bbox, total_length,
)

__all__ = ['flatten', 'bbox', 'total_length']

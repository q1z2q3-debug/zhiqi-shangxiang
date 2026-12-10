# -*- coding: utf-8 -*-
"""仓库根定位与素材解析。

以前每个脚本都写 `ROOT = dirname(dirname(__file__))`，一旦脚本被搬进
`cases/xxx/` 就指到上一层去，`out/`、`ref/` 全错位（咏鹅梅瓶就踩过）。
这里改成「往上找标记文件」，脚本放在哪一层都能自己找对根。
"""
import os

MARKER = 'MANIFEST.json'


def repo_root(start=None, marker=MARKER):
    """从 start（默认本文件所在目录）往上找，直到看见 marker。"""
    p = os.path.abspath(start or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    while True:
        if os.path.exists(os.path.join(p, marker)):
            return p
        parent = os.path.dirname(p)
        if parent == p:
            raise RuntimeError('找不到仓库根（自 %s 往上没有 %s）' % (start, marker))
        p = parent


REPO = repo_root()


def P(*parts):
    return os.path.join(REPO, *parts)


def find_asset(name, near=None, exts=('.png', '.jpg', '.jpeg', '.webp'), subdirs=('ref', 'assets', '.')):
    """按名找素材：先看 near 目录及其 ref/ 子目录，再退到仓库 assets/。

    返回首个存在的绝对路径；找不到返回 None（调用方自己决定怎么报错）。
    """
    stem, ext = os.path.splitext(name)
    cands = []
    for d in ([near] if near else []) + [os.path.join(REPO, 'assets')]:
        for sd in subdirs:
            base = os.path.join(d, sd) if sd != '.' else d
            if ext:
                cands.append(os.path.join(base, name))
            else:
                cands += [os.path.join(base, stem + e) for e in exts]
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def require_asset(name, near=None):
    p = find_asset(name, near)
    if p is None:
        raise FileNotFoundError('缺少素材 %s（在 %s 与 assets/ 下都没找到）' % (name, near))
    return p
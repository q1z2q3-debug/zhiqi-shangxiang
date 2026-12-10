# -*- coding: utf-8 -*-
"""生成 MANIFEST.json：仓库文件清单（路径 + 字节数）。

以前 MANIFEST 是手写的，三轨一增文件就对不上（校验里唯一一条红灯就是它：
清单 372 / 实际 663）。改成生成：

    python3 scripts/mkmanifest.py            # 写 MANIFEST.json
    python3 scripts/mkmanifest.py --check    # 只比对，不一致返回 1

排除项与 tests/verify_repo.py 的 [7] 完全一致，两边都不许各自定义。
"""
import os
import subprocess
import sys
import json

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'__pycache__', '.git', 'build'}
VERSION = 'v14.0+core-1.0'


def tracked():
    """以 git 跟踪为准：gitignore 里的重跑产物不该进清单（CI 上没有这些文件）。"""
    try:
        out = subprocess.run(['git', 'ls-files', '-z'], cwd=REPO,
                             capture_output=True, check=True).stdout
        return [x for x in out.decode('utf-8').split('\0') if x]
    except Exception:
        return None


def walk():
    items = []
    files = tracked()
    if files is not None:
        for rel in files:
            if rel.endswith('.pyc') or rel == 'MANIFEST.json':   # 清单不录自己
                continue
            p = os.path.join(REPO, rel)
            if os.path.exists(p):
                items.append({'path': rel, 'size': os.path.getsize(p)})
    else:
        for dp, dns, fns in os.walk(REPO):
            dns[:] = [d for d in dns if d not in SKIP_DIRS]
            for f in sorted(fns):
                if f.endswith('.pyc') or f == 'MANIFEST.json':
                    continue
                p = os.path.join(dp, f)
                items.append({'path': os.path.relpath(p, REPO).replace(os.sep, '/'),
                              'size': os.path.getsize(p)})
    items.sort(key=lambda x: x['path'])
    return items


def summary():
    return {
        'name': 'zhiqi-shangxiang',
        'version': VERSION,
        'summary': '制器尚象 · 形（器形适配器 V13）· 象（玉壶春瓶 v4.1 案例）· 工（彩陶与色系工序 v3）',
        'layout': 'core 为共用内核，examples/cases/engine 三轨只调用它，不再各写一份剖面、展平、贴图、内嵌',
    }


def build():
    items = walk()
    return dict(summary(), files=len(items),
                total_bytes=sum(x['size'] for x in items), items=items)


def main(argv):
    man = build()
    path = os.path.join(REPO, 'MANIFEST.json')
    if '--check' in argv:
        old = json.loads(open(path, encoding='utf-8').read())
        a = {x['path']: x['size'] for x in old['items']}
        b = {x['path']: x['size'] for x in man['items']}
        miss = sorted(set(b) - set(a))
        extra = sorted(set(a) - set(b))
        diff = sorted(k for k in set(a) & set(b) if a[k] != b[k])
        if not (miss or extra or diff):
            print('MANIFEST 一致：%d 个文件' % len(b))
            return 0
        print('清单 %d / 实际 %d' % (len(a), len(b)))
        for tag, xs in (('新增', miss), ('已删', extra), ('改尺寸', diff)):
            if xs:
                print('  %s %d：%s' % (tag, len(xs), '、'.join(xs[:6])))
        return 1
    open(path, 'w', encoding='utf-8').write(json.dumps(man, ensure_ascii=False, indent=1))
    print('写入 MANIFEST.json：%d 个文件，%.1f MB' % (man['files'], man['total_bytes'] / 1048576))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
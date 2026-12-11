#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""案例可复现校验：在洁净沙箱里照登记册重跑构建脚本，比对产物 md5。

    python3 scripts/case_rebuild.py            # 校验全部登记了 rebuild 的案例
    python3 scripts/case_rebuild.py --case bodhi
    python3 scripts/case_rebuild.py --keep     # 保留沙箱，便于看中间物

判据只有一条：**沙箱产物与仓内成品的 md5 逐字节相同**。不同则报出首个差异偏移，
不做「大致一样」的容忍——这条是案例能不能叫定稿的底线。

沙箱按仓库相对路径镜像，因此构建脚本里的 `HERE`、`../assets/...` 一类相对引用
不必改写即成立。构建脚本本身不在闸门里被修改，只被复制运行。
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def first_diff(a, b):
    """报首个不同字节的偏移，便于定位是不是时间戳/绝对值注水。"""
    with open(a, 'rb') as fa, open(b, 'rb') as fb:
        off = 0
        while True:
            x, y = fa.read(1 << 16), fb.read(1 << 16)
            if not x and not y:
                return None
            for i, (p, q) in enumerate(zip(x, y)):
                if p != q:
                    return off + i
            if len(x) != len(y):
                return off + min(len(x), len(y))
            off += len(x)


def load_registry():
    return json.load(open(os.path.join(ROOT, 'cases', 'registry.json'),
                          encoding='utf-8'))


def rebuild(case, keep=False):
    r = case.get('rebuild')
    if not r:
        return {'case': case['key'], 'ok': None, 'note': '未登记 rebuild'}
    builder = os.path.join(ROOT, r['builder'])
    want = r['md5'].lower()
    out_name = r['out']
    if not os.path.exists(builder):
        return {'case': case['key'], 'ok': False, 'note': '构建脚本缺失：%s' % r['builder']}

    sandbox = tempfile.mkdtemp(prefix='rebuild-%s-' % case['key'])
    t0 = time.time()
    try:
        # 镜像：构建脚本 + 其依赖 + 期望成品（供脚本内部比对时引用）
        for rel in [r['builder']] + list(r.get('needs', [])):
            src = os.path.join(ROOT, rel)
            if not os.path.exists(src):
                return {'case': case['key'], 'ok': False, 'note': '依赖缺失：%s' % rel}
            dst = os.path.join(sandbox, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
        p = subprocess.run([sys.executable, os.path.basename(builder)],
                           cwd=os.path.dirname(os.path.join(sandbox, r['builder'])),
                           capture_output=True, text=True, timeout=600)
        built = os.path.join(sandbox, os.path.dirname(r['builder']), out_name)
        if not os.path.exists(built):
            err = (p.stderr or p.stdout).strip()
            print('  ---- 构建失败 stderr 全文 ----')
            print(err[-3000:])
            print('  ------------------------------')
            return {'case': case['key'], 'ok': False,
                    'note': '未产出 %s；stderr 末行：%s'
                            % (out_name, err.split('\n')[-1][:160])}
        got = md5(built)
        rec = {'case': case['key'], 'ok': got == want, 'want': want, 'got': got,
               'bytes': os.path.getsize(built), 'secs': round(time.time() - t0, 1)}
        ref = os.path.join(ROOT, r.get('ref') or case['entry'])
        if os.path.exists(ref):
            rec['ref_md5'] = md5(ref)
            rec['ref_match'] = rec['ref_md5'] == got
            if not rec['ok']:
                off = first_diff(built, ref)
                rec['first_diff_at'] = off
                # 差异落在内嵌 base64 图里，八成是 Pillow 版本漂移而非几何变了
                with open(built, 'rb') as f:
                    f.seek(max(0, (off or 0) - 4000))
                    back = f.read(4000)
                if b';base64,' in back[-4000:]:
                    rec['hint'] = ('差异在内嵌 base64 图内：疑似 Pillow/字体版本漂移，'
                                   '先对齐 requirements.txt 的 Pillow 版本再看')
        return rec
    except subprocess.TimeoutExpired:
        return {'case': case['key'], 'ok': False, 'note': '构建超时（>600s）'}
    finally:
        if keep:
            print('  沙箱保留：%s' % sandbox)
        else:
            shutil.rmtree(sandbox, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--case', default=None)
    ap.add_argument('--keep', action='store_true')
    a = ap.parse_args()
    reg = load_registry()
    cases = [c for c in reg['cases'] if a.case in (None, c['key'])]
    if not cases:
        sys.exit('登记册里没有这个案例：%s' % a.case)
    bad = 0
    for c in cases:
        r = rebuild(c, a.keep)
        if r['ok'] is None:
            print('  · %-10s %s' % (c['key'], r['note']))
            continue
        if r['ok']:
            print('  ✓ %-10s md5 一致 %s（%.2f MB，%.1fs）'
                  % (c['key'], r['got'][:12], r['bytes'] / 1e6, r['secs']))
        else:
            bad += 1
            print('  ✗ %-10s md5 不符 want %s / got %s%s'
                  % (c['key'], r.get('want', '')[:12], r.get('got', '')[:12],
                     '；首个差异 @%s' % r['first_diff_at']
                     if r.get('first_diff_at') is not None else ''))
            if r.get('note'):
                print('      %s' % r['note'])
            if r.get('hint'):
                print('      提示：%s' % r['hint'])
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
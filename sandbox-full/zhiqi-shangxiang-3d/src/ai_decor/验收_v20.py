# -*- coding: utf-8 -*-
"""v20 验收：AI 先画六卷展开长卷 → 通体铺到全体 21 器（全体纹饰）。

桌面 / 移动端双端实跑，并产出：
  48_全体纹饰总图.jpg          上部六卷展开长卷（先画的图）+ 下部 21 器逐器满绘（上到全体器）
  49_全体纹饰_六卷矩阵.jpg      六卷各自铺满全体 21 器，2×3 矩阵
  50_全体纹饰_全器同屏.jpg      B 模式 5×5 同屏（canvas 裁剪）
"""
from playwright.sync_api import sync_playwright
from PIL import Image, ImageOps, ImageDraw, ImageFont
import os, json, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = os.environ.get('V20_OUT', os.path.join(ROOT, 'screenshots'))
SHOT = os.path.join(ROOT, 'screenshots')
EX = os.path.join(ROOT, 'examples', '09_全体纹饰', '04_关键对照板')
os.makedirs(OUT, exist_ok=True); os.makedirs(EX, exist_ok=True)
os.chdir(HERE)

PAGE = os.path.join(ROOT, 'demos', '制器尚象·AI多元纹饰谱.html')
exe = os.environ.get('CHROMIUM_PATH', '/usr/local/bin/chromium')
if not os.path.exists(exe): exe = None
ARGS = ['--no-sandbox', '--enable-unsafe-swiftshader', '--use-gl=angle',
        '--use-angle=swiftshader', '--disable-gpu-sandbox']

FONT_PATH = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
FONT = ImageFont.truetype(FONT_PATH, 20)
FONT_S = ImageFont.truetype(FONT_PATH, 14)


def close_audit(pg):
    pg.evaluate("document.getElementById('audit').style.display='none'")


def set_ui(pg, hide_labels):
    """canvas 元素截图会带上覆盖其上的 HTML 层，出图前按需隐藏。"""
    sel = '#bar,#hint,.s,.n,#badge,#live,#panel,#audit' + (',#gridLabels' if hide_labels else '')
    pg.evaluate("""(sel)=>{
      var s=document.getElementById('__uistyle__');
      if(!s){s=document.createElement('style');s.id='__uistyle__';document.head.appendChild(s);}
      s.textContent=sel+'{visibility:hidden!important}';
    }""", sel)


def audit(pg):
    pg.evaluate('__EMB_AUDITFN__()'); pg.wait_for_timeout(420)
    A = pg.evaluate('__EMB_AUDIT__||[]')
    close_audit(pg)
    return '%d/%d' % (sum(1 for x in A if x[1]), len(A)), [x[0] for x in A if not x[1]], A


def fit(im, w, h):
    return ImageOps.fit(im.convert('RGB'), (w, h), Image.LANCZOS)


res = {}
with sync_playwright() as pw:
    br = pw.chromium.launch(headless=True, executable_path=exe, args=ARGS) if exe \
        else pw.chromium.launch(headless=True, args=ARGS)
    pg = br.new_page(viewport={'width': 1440, 'height': 900})
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)[:200]))
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text[:160])
          if m.type in ('error', 'warning') else None)
    pg.goto('file://' + PAGE, wait_until='load')
    pg.wait_for_function('window.__AI_ALLREADY__&&window.__AI_ALLREADY__()', timeout=40000)
    pg.wait_for_timeout(1200)

    d = dict(器数=pg.evaluate('__NF__'),
             顶点=pg.evaluate('__EMB_FORMS__.reduce((a,f)=>a+f.verts,0)'),
             六卷预载=pg.evaluate('__AI_ALLREADY__()'),
             默认态=pg.evaluate('__EMB_STATE__.mode'),
             glError=pg.evaluate("document.getElementById('gl').getContext('webgl').getError()"))
    print('=== 基线 ===', json.dumps(d, ensure_ascii=False))
    sc0, f0, A0 = audit(pg)
    print('常规自检', sc0, '| FAIL', f0[:3])

    # ── B：全体纹饰 ──
    pg.keyboard.press('b'); pg.wait_for_timeout(1400)
    st = pg.evaluate("({all:__AI_ALL__(),vol:__AI_ALLVOL__(),grid:__EMB_GRID__(),mode:__EMB_STATE__.mode})")
    live = pg.eval_on_selector('#live', 'e=>e.textContent')
    gl = pg.eval_on_selector_all('#gridLabels .gl', 'e=>e.length')
    sc1, f1, A1 = audit(pg)
    print('\n=== B 全体纹饰 ===', json.dumps(st, ensure_ascii=False))
    print(' live:', live, '| 同屏标签', gl, '| 自检', sc1, '| FAIL', f1[:3])
    print(' 全体两项:', [(x[0], x[1], x[2]) for x in A1 if '全体' in x[0]])

    # 硬证据：hook gl.bindTexture，检查一帧里 21 格是否真的绑了 6 个不同 texture
    pg.evaluate("""() => {
      window.__BINDS__=[];
      var gl=document.getElementById('gl').getContext('webgl');
      var orig=gl.bindTexture.bind(gl);
      window.__UNHOOK__=function(){gl.bindTexture=orig;};
      gl.bindTexture=function(target,tex){
        if(target===gl.TEXTURE_2D)window.__BINDS__.push(tex);
        return orig(target,tex);
      };
    }""")
    pg.wait_for_timeout(260)
    uniq = pg.evaluate("""() => {
      var b=window.__BINDS__.slice(-21),s=[];
      b.forEach(function(t){if(s.indexOf(t)<0)s.push(t);});
      window.__UNHOOK__();
      return {frames:b.length, unique:s.length};
    }""")
    print(' 逐格贴图硬证据:', json.dumps(uniq, ensure_ascii=False),
          '| 21 格出现 6 个独立纹理:', uniq['unique'] >= 6)
    set_ui(pg, False)   # 保留器名标签，隐藏工具条 / 标题 / 自检浮层
    pg.wait_for_timeout(180)
    pg.screenshot(path=os.path.join(OUT, '48_全体纹饰_B模式_21器满纹.png'))
    pg.locator('#gl').screenshot(path=os.path.join(OUT, '_v20_B_canvas.png'))

    # ── 六卷各自铺满全体 21 器 ──
    vol_shots = []
    VOLS = pg.evaluate('__AI_INFO__.卷')
    for v in range(6):
        pg.evaluate('__AI_SETALLVOL__(%d)' % v); pg.wait_for_timeout(800)
        live = pg.eval_on_selector('#live', 'e=>e.textContent')
        g = pg.evaluate("document.getElementById('gl').getContext('webgl').getError()")
        p = os.path.join(OUT, '_v20_全体卷%02d.png' % (v + 1))
        pg.locator('#gl').screenshot(path=p); vol_shots.append(p)
        print('  卷%d %-8s | %s | glError %s' % (v + 1, VOLS[v], live, g))
    sc2, f2, A2 = audit(pg)
    print(' 六卷巡完自检', sc2, '| FAIL', f2[:3])

    # 退出全体 → 回单器
    pg.keyboard.press('b'); pg.wait_for_timeout(450)
    back = pg.evaluate("({all:__AI_ALL__(),vol:__AI_ALLVOL__(),grid:__EMB_GRID__()})")
    print(' 退出 B →', json.dumps(back, ensure_ascii=False))

    # ── 21 器逐器满绘（单器大图，每器绑 k%6 卷）──
    set_ui(pg, True)    # 逐器拼版连器名标签也隐藏，由总图自己标注
    pg.wait_for_timeout(180)
    shots21 = []
    for i in range(21):
        pg.evaluate('__AI_SETVOL__(%d)' % (i % 6))
        pg.evaluate('__EMB_SETFORM__(%d)' % i)
        pg.wait_for_timeout(330)
        nm = pg.evaluate('__EMB_FORMS__[%d].name' % i)
        p = os.path.join(OUT, '_v20_单器%02d.png' % i)
        pg.locator('#gl').screenshot(path=p)
        shots21.append((p, nm, VOLS[i % 6]))
    print(' 21 器逐器满绘截图', len(shots21), '张')

    rows = []
    for i in range(21):
        pg.evaluate('__EMB_SETFORM__(%d)' % i); pg.wait_for_timeout(70)
        rows.append(dict(i=i, id=pg.evaluate('__EMB_FORMS__[%d].id' % i),
                         gl=pg.evaluate("document.getElementById('gl').getContext('webgl').getError()")))
    print(' 21 器 glError 非 0:', [r['id'] for r in rows if r['gl']] or '无')

    # 拼体器在全体态也满纹
    pg.evaluate('__EMB_SETFORM__(20)'); pg.wait_for_timeout(350)
    pg.keyboard.press('b'); pg.wait_for_timeout(700)
    pg.locator('#gl').screenshot(path=os.path.join(OUT, '_v20_圆鼎_全体态.png'))
    print(' 圆鼎全体态 glError', pg.evaluate("document.getElementById('gl').getContext('webgl').getError()"))
    pg.keyboard.press('b'); pg.wait_for_timeout(250)

    res['desktop'] = dict(base=d, auditBeforeAll=sc0, allState=st, gridLabels=gl,
                          auditAll=sc1, bindEvidence=uniq, auditAfterVols=sc2,
                          back=back, vols=VOLS, forms=rows, errs=errs[:4])
    pg.close()

    # ── 移动端 ──
    m = br.new_page(viewport={'width': 390, 'height': 844})
    me = []
    m.on('pageerror', lambda e: me.append(str(e)[:200]))
    m.goto('file://' + PAGE, wait_until='load')
    m.wait_for_function('window.__AI_ALLREADY__&&window.__AI_ALLREADY__()', timeout=40000)
    m.wait_for_timeout(900)
    msc, mf, _ = audit(m)
    m.keyboard.press('b'); m.wait_for_timeout(900)
    mov = m.evaluate("(function(){var b=document.getElementById('bar');return b.scrollHeight>b.clientHeight+2;})()")
    mgl = m.eval_on_selector_all('#gridLabels .gl', 'e=>e.length')
    m.screenshot(path=os.path.join(OUT, '_v20_移动端_全体纹饰.png'))
    print('\n=== 移动端 390×844 === 自检', msc, '| 工具条溢出', mov,
          '| 同屏标签', mgl, '| all', m.evaluate('__AI_ALL__()'), '| err', me[:2])
    res['mobile'] = dict(audit=msc, barOverflow=mov, gridLabels=mgl, errs=me[:2])
    m.close()
    br.close()

# ══ 出图 1：全体纹饰总图 ══
LAN = sorted(glob.glob(os.path.join(ROOT, 'src', 'ai_decor', '展开长卷', '卷*_成品.jpg')))
print('\n展开长卷', len(LAN), '张')
W, head_h, cell_w, gap = 1440, 210, 224, 8
head = Image.new('RGB', (W, head_h + 30), (247, 244, 236))
dr = ImageDraw.Draw(head)
dr.text((16, 6), 'AI 先画 · 六卷展开长卷（2048×1024）', fill=(47, 62, 88), font=FONT)
for i, p in enumerate(LAN[:6]):
    head.paste(fit(Image.open(p), cell_w, head_h - 20), (16 + i * (cell_w + gap), 28))

# 下部：21 器逐器满绘，3 列 × 7 行
CW, CH, PAD, COLS = 460, 400, 10, 3
ROWS = (len(shots21) + COLS - 1) // COLS
board = Image.new('RGB', (CW * COLS + PAD * (COLS + 1),
                          CH * ROWS + PAD * (ROWS + 1) + 34), (247, 244, 236))
bd = ImageDraw.Draw(board)
bd.text((14, 6), '再通体到器 · 21 器逐器满绘（每器各铺一卷）', fill=(47, 62, 88), font=FONT)
for i, (p, nm, vol) in enumerate(shots21):
    im = Image.open(p).convert('RGB')
    # 单器在 canvas 中央，裁中心区域放大
    w, h = im.size
    # 取 canvas 中央竖带、保留完整高度（拼体器三足 / 双耳不被裁）
    crop = im.crop((int(w * .28), 0, int(w * .72), h))
    tile = ImageOps.contain(crop, (CW, CH), Image.LANCZOS)
    x = PAD + (i % COLS) * (CW + PAD)
    y = 34 + PAD + (i // COLS) * (CH + PAD)
    cell = Image.new('RGB', (CW, CH), (237, 231, 214))
    cell.paste(tile, ((CW - tile.width) // 2, (CH - tile.height) // 2))
    board.paste(cell, (x, y))
    bd.rectangle((x + 6, y + 6, x + CW - 6, y + 30), fill=(28, 42, 62))
    bd.text((x + 12, y + 7), '%02d %s · %s' % (i + 1, nm, vol),
            fill=(255, 255, 255), font=FONT_S)

total = Image.new('RGB', (W, head.height + board.height), (247, 244, 236))
total.paste(head.resize((W, head.height), Image.LANCZOS), (0, 0))
total.paste(board.resize((W, int(board.height * W / board.width)), Image.LANCZOS),
            (0, head.height))
total.save(os.path.join(SHOT, '48_全体纹饰总图.jpg'), 'JPEG', quality=86, optimize=True)
total.save(os.path.join(EX, '全体纹饰总图.jpg'), 'JPEG', quality=84, optimize=True)
print(' ✓ 48_全体纹饰总图.jpg', total.size)

# ══ 出图 2：六卷各自铺满全体 21 器 ══
tw, th = 720, 440
mat = Image.new('RGB', (tw * 3 + 16 * 4, th * 2 + 16 * 3 + 36), (247, 244, 236))
dr = ImageDraw.Draw(mat)
dr.text((16, 8), '六卷全体 · 每卷一次性铺满 21 器', fill=(47, 62, 88), font=FONT)
for i, p in enumerate(vol_shots):
    im = fit(Image.open(p), tw, th)
    x = 16 + (i % 3) * (tw + 16); y = 36 + (i // 3) * (th + 16)
    mat.paste(im, (x, y))
    dr.rectangle((x + 6, y + 6, x + 190, y + 32), fill=(28, 42, 62))
    dr.text((x + 10, y + 8), '卷%d %s' % (i + 1, res['desktop']['vols'][i]),
            fill=(255, 255, 255), font=FONT_S)
mat.save(os.path.join(SHOT, '49_全体纹饰_六卷矩阵.jpg'), 'JPEG', quality=84, optimize=True)
mat.save(os.path.join(EX, '六卷全体矩阵.jpg'), 'JPEG', quality=82, optimize=True)
print(' ✓ 49_全体纹饰_六卷矩阵.jpg', mat.size)

# ══ 出图 3：B 模式 5×5 全器同屏 ══
full = Image.open(os.path.join(OUT, '_v20_B_canvas.png')).convert('RGB')
full.save(os.path.join(SHOT, '50_全体纹饰_全器同屏.jpg'), 'JPEG', quality=86, optimize=True)
full.save(os.path.join(EX, 'B模式_全器同屏.jpg'), 'JPEG', quality=84, optimize=True)
print(' ✓ 50_全体纹饰_全器同屏.jpg', full.size)

for src, dst in [('_v20_移动端_全体纹饰.png', '移动端_全体纹饰.jpg'),
                 ('_v20_圆鼎_全体态.png', '圆鼎_全体态.jpg')]:
    p = os.path.join(OUT, src)
    if os.path.exists(p):
        im = Image.open(p).convert('RGB')
        if im.width > 1400: im = im.resize((1400, int(im.height * 1400 / im.width)), Image.LANCZOS)
        im.save(os.path.join(EX, dst), 'JPEG', quality=82, optimize=True)

json.dump(res, open(os.path.join(OUT, '_v20_验收结果.json'), 'w'), ensure_ascii=False, indent=2)
print('\n结果已写', os.path.join(OUT, '_v20_验收结果.json'))

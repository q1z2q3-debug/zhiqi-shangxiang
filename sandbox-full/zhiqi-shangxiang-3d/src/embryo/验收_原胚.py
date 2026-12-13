from playwright.sync_api import sync_playwright
import json, os
import os
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)   # 验收产物统一落在脚本所在目录，不污染调用方 cwd
_DEMOS = os.path.normpath(os.path.join(HERE, '..', '..', 'demos', '制器尚象·原胚形制谱.html'))
PAGE = _DEMOS if os.path.exists(_DEMOS) else os.path.join(HERE, '制器尚象·原胚形制谱.html')
U = 'file://' + PAGE
exe = os.environ.get('CHROMIUM_PATH', '/usr/local/bin/chromium')
if not os.path.exists(exe): exe = None      # 回退到 playwright 自带 Chromium
args=['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--disable-gpu-sandbox']
out={}
def run(pw, vp, tag, reduced=False):
    pg=pw.new_page(viewport=vp, reduced_motion='reduce' if reduced else 'no-preference')
    errs=[]
    pg.on('pageerror', lambda e: errs.append('PAGEERROR '+str(e)[:200]))
    pg.on('console', lambda m: errs.append(m.type+': '+m.text[:160]) if m.type in ('error','warning') else None)
    pg.goto(U); pg.wait_for_timeout(4200)
    d={}
    d['ready']=pg.evaluate('typeof window.__EMB_READY__')
    d['glError']=pg.evaluate("document.getElementById('gl').getContext('webgl').getError()")
    d['forms']=pg.evaluate('__EMB_FORMS__.length')
    d['verts']=pg.evaluate('__EMB_FORMS__.reduce((a,f)=>a+f.verts,0)')
    d['errmsg']=errs[:3]
    return pg,d
with sync_playwright() as pw:
    br=pw.chromium.launch(headless=True,executable_path=exe,args=args) if exe else pw.chromium.launch(headless=True,args=args)
    pg,d=run(br,{'width':1440,'height':900},'desktop')
    print('=== 桌面 ==='); print(json.dumps(d,ensure_ascii=False))
    names=[]
    for i in range(pg.evaluate("__NF__")):
        pg.evaluate('__EMB_SETFORM__(%d)'%i); pg.wait_for_timeout(320)
        names.append(pg.evaluate('__EMB_FORMS__[%d].name'%i))
    print('全谱形制 %d 器'%len(names),names)
    pg.evaluate('__EMB_SETFORM__(0)'); pg.wait_for_timeout(400)
    pg.screenshot(path='验收_原胚_01_梅瓶.png')
    pg.evaluate('__EMB_SETFORM__(6)'); pg.keyboard.press('t'); pg.wait_for_timeout(600)
    pg.screenshot(path='验收_原胚_02_六方三视.png'); pg.keyboard.press('t')
    pg.keyboard.press('g'); pg.wait_for_timeout(700)
    pg.screenshot(path='验收_原胚_03_全器同屏.png')
    print('全器标签',pg.eval_on_selector_all('#gridLabels .gl','e=>e.length'),
          '| 面板收起',pg.evaluate("document.getElementById('panel').classList.contains('hide')"))
    pg.keyboard.press('g'); pg.wait_for_timeout(300)
    pg.keyboard.press('l'); pg.keyboard.press('d'); pg.wait_for_timeout(400)
    print('结构线/昼夜',pg.evaluate('__EMB_STATE__.line'),pg.evaluate('__EMB_STATE__.day'))
    pg.keyboard.press('l'); pg.keyboard.press('d')
    pg.evaluate('__EMB_AUDITFN__()'); pg.wait_for_timeout(400)
    A=pg.evaluate('__EMB_AUDIT__||[]')
    print('自检',sum(1 for x in A if x[1]),'/',len(A))
    for x in A:
        if not x[1]: print('  FAIL',x)
    obj=pg.evaluate('__EMB_OBJ__(0).length')
    print('OBJ 梅瓶字节',obj)
    print('glError 复检',pg.evaluate("document.getElementById('gl').getContext('webgl').getError()"),
          '| errs',d['errmsg'])
    out['desktop']=dict(d,audit='%d/%d'%(sum(1 for x in A if x[1]),len(A)),obj=obj)
    pg.close()
    m,md=run(br,{'width':390,'height':844},'mobile')
    print('\n=== 移动端 390x844 ==='); print(json.dumps(md,ensure_ascii=False))
    print('工具条高',m.evaluate("Math.round(document.getElementById('bar').getBoundingClientRect().height)"),
          '| 溢出',m.evaluate("(function(){var b=document.getElementById('bar');return b.scrollHeight>b.clientHeight+2;})()"))
    m.evaluate('__EMB_AUDITFN__()'); m.wait_for_timeout(350)
    B=m.evaluate('__EMB_AUDIT__||[]')
    print('自检',sum(1 for x in B if x[1]),'/',len(B))
    m.keyboard.press('Escape'); m.keyboard.press('g'); m.wait_for_timeout(700)
    m.screenshot(path='验收_原胚_04_移动端全器.png')
    out['mobile']=dict(md,audit='%d/%d'%(sum(1 for x in B if x[1]),len(B)))
    m.close()
    r,rd=run(br,{'width':1440,'height':900},'reduced',True)
    print('\n=== reduced-motion === 自转',r.evaluate('__EMB_STATE__.spin'),'| err',rd['errmsg'])
    out['reduced']=dict(rd,spin=r.evaluate('__EMB_STATE__.spin'))
    r.close(); br.close()
json.dump(out,open('验收_原胚_结果.json','w'),ensure_ascii=False,indent=2)
print('\n结果已写 验收_原胚_结果.json')

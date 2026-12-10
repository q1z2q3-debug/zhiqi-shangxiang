# -*- coding: utf-8 -*-
"""青花纹饰谱 · 单文件 HTML 浏览页生成器（零外链、双击即开）。

三态：AI 成品缩略 / 线描矢量 / 五档分水上色，全部 base64 内嵌。
卷 1–0、V 切态、G 十卷总览、S 下载当前 SVG、Esc 退出总览。
"""
import os, json, base64

D = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(D, '..'))
M = json.load(open(os.path.join(R, 'manifest.json'), encoding='utf-8'))
V = M['卷']


def b64(p):
    return base64.b64encode(open(p, 'rb').read()).decode('ascii')


JPG = [b64(os.path.join(R, '缩略', '%02d.jpg' % (i + 1))) for i in range(10)]
LINE = [b64(os.path.join(R, 'svg', '线描', v['线描SVG'])) for v in V]
COLOR = [b64(os.path.join(R, 'svg', '上色', v['上色SVG'])) for v in V]
PALETTE = b64(os.path.join(R, 'svg', '分水色阶', '色阶卡.svg'))
TOTAL = b64(os.path.join(R, '图版', '十卷总图.jpg'))
CMP = b64(os.path.join(R, '图版', '三态对照.jpg'))

NAMES = [v['名'] for v in V]
TOPICS = [v['腹部主纹'] for v in V]
KINDS = [v['题材'] for v in V]

HTML = '''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>青花纹饰谱 · 十卷线描矢量存档</title>
<style>
*{box-sizing:border-box}html,body{margin:0;height:100%;background:#f2eee4;color:#2c2a26;
 font-family:system-ui,"PingFang SC","Microsoft YaHei",sans-serif}
#head{position:fixed;left:0;right:0;top:0;padding:11px 16px 9px;pointer-events:none;z-index:4;
 background:linear-gradient(180deg,rgba(242,238,228,.96),rgba(242,238,228,0))}
#head .l{font-size:10px;letter-spacing:.32em;color:#9a6b52}
#head .n{font-size:20px;letter-spacing:.1em;margin-top:2px;font-weight:normal}
#head .s{font-size:10.5px;color:#7a7166;margin-top:2px}
#badge{position:fixed;right:14px;top:14px;background:#8f3a2e;color:#f7f2e6;padding:7px 11px;
 font-size:11px;line-height:1.6;text-align:right;z-index:4;pointer-events:none}
#badge small{display:block;color:#e8c6b8;font-size:9px;letter-spacing:.16em}
#stage{position:absolute;inset:88px 0 96px 0;display:flex;align-items:center;justify-content:center;
 overflow:auto;padding:8px}
#stage img{display:block;max-width:100%;max-height:100%;width:auto;height:auto;
 box-shadow:0 2px 16px rgba(30,40,60,.14)}
#bar{position:fixed;left:0;right:0;bottom:0;background:#f7f2e6;border-top:1px solid #ddd4c2;
 padding:8px 10px;display:flex;gap:6px;flex-wrap:wrap;align-items:center;z-index:5}
.btn{font:inherit;font-size:11px;padding:6px 9px;border:1px solid #c9bfa9;background:#fff;
 cursor:pointer;color:#3a352c;white-space:nowrap}
.btn.on{background:#2a5490;color:#fff;border-color:#2a5490}
.btn.vol{padding:6px 7px;min-width:30px;text-align:center}
#info{font-size:10.5px;color:#7a7166;margin-left:auto;max-width:38%;line-height:1.45;text-align:right}
#hint{position:fixed;left:0;right:0;bottom:52px;text-align:center;font-size:10px;color:#8a8072;
 pointer-events:none;z-index:3}
#grid{position:fixed;inset:88px 0 96px 0;display:none;overflow:auto;padding:10px;
 grid-template-columns:repeat(2,1fr);gap:8px;z-index:3;background:#f2eee4}
#grid.on{display:grid}
#grid .c{background:#fff;border:1px solid #ddd4c2;padding:5px}
#grid img{width:100%;display:block}
#grid .t{font-size:11px;padding:4px 2px;color:#2a5490}
#pal{position:fixed;right:14px;bottom:100px;width:230px;display:none;z-index:6;
 background:#fff;border:1px solid #ddd4c2;padding:5px;box-shadow:0 2px 14px rgba(0,0,0,.14)}
#pal.on{display:block}#pal img{width:100%;display:block}
@media(max-width:640px){#head{padding:8px 10px}#head .n{font-size:16px}#head .s{display:none}
 #stage{inset:66px 0 60px 0}#grid{inset:66px 0 60px 0;grid-template-columns:1fr}
 #bar{height:52px;flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;max-height:none}
 #bar .btn{font-size:10px;padding:5px 7px}
 #vols{display:inline-flex;gap:4px;flex-shrink:0}
 #vols .vol{min-width:24px;padding:5px 4px;font-size:10px}
 #info{display:none}#hint{display:none}
 #stage img{max-height:100%}}
</style></head><body>
<div id="head"><div class="l">CEL-SHADED STUDY / 三渲二 · 纹饰存档</div>
<div class="n">青花纹饰谱 · 十卷线描矢量</div>
<div class="s">AI 复刻 → 线描矢量 → 五档分水上色　｜　按 1–0 选卷 · V 切态 · G 十卷总览</div></div>
<div id="badge">卷 01 · 折枝花果<small>线描矢量 · 2400 path</small></div>
<div id="stage"><img id="view" alt=""></div>
<div id="grid"></div>
<div id="hint">AI 成品缩略 / 线描矢量（纯 path）/ 五档分水上色 —— 同一套骨法，严格对齐</div>
<div id="pal"><img alt="五档分水色阶卡" src="data:image/svg+xml;base64,__PALIMG__"></div>
<div id="bar">
 <button class="btn on" id="bSt0">成品</button>
 <button class="btn" id="bSt1">线描</button>
 <button class="btn" id="bSt2">上色</button>
 <button class="btn" id="bGrid">G 总览</button>
 <button class="btn" id="bPal">色阶</button>
 <button class="btn" id="bDl">S 下载当前 SVG</button>
 <button class="btn" id="bTot">十卷总图</button>
 <button class="btn" id="bCmp">三态对照</button>
 <span id="vols"></span>
 <span id="info"></span>
</div>
<script>
var N=__NAMES__,K=__KINDS__,T=__TOPICS__;
var JPG=__JPG__,LINE=__LINE__,COLOR=__COLOR__,PAL=__PAL__,TOTAL=__TOTAL__,CMP=__CMP__;
var S={v:0,st:1,grid:false,pal:false,special:''};
var $=function(i){return document.getElementById(i)};
function sync(){
 if(S.special){$('view').src=S.special==='total'?('data:image/jpeg;base64,'+TOTAL):('data:image/jpeg;base64,'+CMP);
  $('badge').innerHTML=(S.special==='total'?'十卷总图':'三态对照')+'<small>图版 · 2×5 / 3×3</small>';
  $('info').textContent='';return;}
 var src=S.st===0?JPG[S.v]:(S.st===1?LINE[S.v]:COLOR[S.v]);
 var mime=S.st===0?'image/jpeg':'image/svg+xml';
 $('view').src='data:'+mime+';base64,'+src;
 var stn=['AI 成品','线描矢量','五档分水'][S.st];
 $('badge').innerHTML='卷 '+('0'+(S.v+1)).slice(-2)+' · '+N[S.v]+'<small>'+stn+
   (S.st?' · 2400 path':' · 2048×1024')+'</small>';
 $('info').textContent=K[S.v]+'　'+T[S.v];
 for(var i=0;i<3;i++)$('bSt'+i).classList.toggle('on',i===S.st);
 var bs=document.querySelectorAll('.vol');for(var j=0;j<bs.length;j++)bs[j].classList.toggle('on',j===S.v);
}
function setV(k){S.v=((k%10)+10)%10;S.special='';S.grid=false;$('grid').classList.remove('on');$('bGrid').classList.remove('on');sync();}
function setSt(k){S.st=((k%3)+3)%3;S.special='';sync();}
function toggleGrid(){S.grid=!S.grid;S.special='';$('grid').classList.toggle('on',S.grid);
 $('bGrid').classList.toggle('on',S.grid);
 if(!$('grid').dataset.built){
  var h='';for(var i=0;i<10;i++)h+='<div class="c"><img src="data:image/jpeg;base64,'+JPG[i]+
   '"><div class="t">卷 '+('0'+(i+1)).slice(-2)+' · '+N[i]+'</div></div>';
  $('grid').innerHTML=h;$('grid').dataset.built='1';}
 sync();}
function dl(){if(S.st===0){alert('成品态是 JPG；切到线描或上色态可下载 SVG');return;}
 var a=document.createElement('a');
 a.href='data:image/svg+xml;base64,'+(S.st===1?LINE[S.v]:COLOR[S.v]);
 a.download='青花纹饰谱_卷'+('0'+(S.v+1)).slice(-2)+'_'+N[S.v]+'_'+(S.st===1?'线描':'上色')+'.svg';a.click();}
document.getElementById('bSt0').onclick=function(){setSt(0)};
document.getElementById('bSt1').onclick=function(){setSt(1)};
document.getElementById('bSt2').onclick=function(){setSt(2)};
document.getElementById('bGrid').onclick=toggleGrid;
document.getElementById('bPal').onclick=function(){S.pal=!S.pal;$('pal').classList.toggle('on',S.pal);};
document.getElementById('bDl').onclick=dl;
document.getElementById('bTot').onclick=function(){S.special='total';S.grid=false;$('grid').classList.remove('on');$('bGrid').classList.remove('on');sync();};
document.getElementById('bCmp').onclick=function(){S.special='cmp';S.grid=false;$('grid').classList.remove('on');$('bGrid').classList.remove('on');sync();};
var vh='';for(var i=0;i<10;i++)vh+='<button class="btn vol'+(i===0?' on':'')+'" onclick="setV('+i+')">'+(i+1===10?0:i+1)+'</button>';
$('vols').innerHTML=vh;
addEventListener('keydown',function(e){var k=e.key.toLowerCase();
 if(k>='1'&&k<='9')setV(parseInt(k)-1);
 else if(k==='0')setV(9);
 else if(k==='v')setSt(S.st+1);
 else if(k==='g')toggleGrid();
 else if(k==='s')dl();
 else if(k==='arrowright')setV(S.v+1);
 else if(k==='arrowleft')setV(S.v-1);
 else if(k==='escape'){S.special='';$('pal').classList.remove('on');if(S.grid)toggleGrid();sync();}
});
sync();
</script></body></html>
'''

HTML = (HTML.replace('__NAMES__', json.dumps(NAMES, ensure_ascii=False))
            .replace('__KINDS__', json.dumps(KINDS, ensure_ascii=False))
            .replace('__TOPICS__', json.dumps(TOPICS, ensure_ascii=False))
            .replace('__JPG__', json.dumps(JPG))
            .replace('__LINE__', json.dumps(LINE))
            .replace('__COLOR__', json.dumps(COLOR))
            .replace('__PALIMG__', PALETTE)
            .replace('__PAL__', json.dumps(PALETTE))
            .replace('__TOTAL__', json.dumps(TOTAL))
            .replace('__CMP__', json.dumps(CMP)))

out = os.path.join(R, '青花纹饰谱.html')
open(out, 'w', encoding='utf-8').write(HTML)
print('青花纹饰谱.html → %.2f MB | 10 卷 × 三态全内嵌 | 零外链' %
      (os.path.getsize(out) / 1024 / 1024))

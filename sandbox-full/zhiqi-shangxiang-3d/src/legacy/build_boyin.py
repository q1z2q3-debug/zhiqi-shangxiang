# -*- coding: utf-8 -*-
"""《声律启蒙·四支（上）》播音主持风格朗诵导播工程
说明：当前环境无可用中文语音合成通道，不产出人声音频；
      本工程输出「可进录音棚的导播标注谱 + 停连时间轴 + 提示轨」。
"""
import json, math, wave, struct, random

TEXT_LINES = [
 ("茶对酒，赋对诗，燕子对莺儿。", "A 案头", 205, "茶酒赋诗燕莺", "清雅起调，案头小景，唇齿轻不着力"),
 ("栽花对种竹，落絮对游丝。",     "A 案头", 205, "栽种落游",     "动作字栽/种/落/游稍提，竹入声急收"),
 ("四目颉，一足夔，鸲鹆对鹭鸶。", "B 鸟兽", 205, "四一颉夔鸲鹭", "数目四/一对照分明，鸟名咬准不滑"),
 ("半池红菡萏，一架白荼蘼。",     "B 鸟兽", 205, "半一红白",     "红/白颜色对轻扬，花名稳住不飘"),
 ("几阵秋风能应候，一犁春雨甚知时。","C 天时",195,"几秋风一春雨知时","全篇最阔处，气息铺开不提速，时字稳收"),
 ("智伯恩深，国士吞变形之炭；",   "D 典故", 165, "智伯恩深国士吞炭","庄重沉稳，字腹拉开，炭字压短不扬"),
 ("羊公德大，邑人竖堕泪之碑。",   "D 典故", 165, "羊公德大邑人竖碑","与前句等重不递进，碑字放长沉住收束"),
]

# 停连（秒）：逗号/分号/句号/段间/尾留
GAP_COMMA = 0.34      # 对仗处短气口，断而不散
GAP_SEMI  = 1.20      # 典故两句之间，庄重留白
GAP_PERIOD= 0.90
GAP_SEG   = 0.60      # 段间附加
GAP_TAIL  = 2.50
# 韵脚与末联收束附加
YUN = {'诗':0.28,'儿':0.30,'丝':0.28,'鸶':0.30,'蘼':0.30,'时':0.38}
END_ADJ = {'炭':-0.10,'碑':0.55}   # 呼应讲义：上句压短、下句放长

def char_gaps(ch):
    return YUN.get(ch,0.0) + END_ADJ.get(ch,0.0)

# 逐字时间轴
timeline=[]; t=0.0; line_meta=[]
for li,(s,seg,rpm,stress_chars,note) in enumerate(TEXT_LINES):
    chars=[c for c in s if c not in '，。；']
    punct=[(i,c) for i,c in enumerate(s) if c in '，。；']
    line_start=t
    ci=0; seg_of_line=[]
    for pos,ch in enumerate(s):
        if ch in '，。；':
            # 标点不发音，按类型给停连
            if ch=='，': g=GAP_COMMA
            elif ch=='；': g=GAP_SEMI
            else: g=GAP_PERIOD
            timeline.append(dict(kind='gap',dur=g,after=''.join(chars[:ci]),li=li))
            t+=g
            continue
        dur=60.0/rpm + char_gaps(ch)
        timeline.append(dict(kind='zi',ch=ch,li=li,seg=seg,idx=ci,
                             start=t,end=t+dur,dur=dur,
                             stress=(ch in stress_chars),note=note))
        t+=dur; ci+=1
    # 段间附加（A→B、B→C、C→D）+ 句停已在句号给过
    nxt = TEXT_LINES[li+1][1] if li+1<len(TEXT_LINES) else None
    if nxt and nxt[0]!=seg[0]:
        timeline.append(dict(kind='gap',dur=GAP_SEG,after='段间',li=li)); t+=GAP_SEG
    line_meta.append(dict(li=li,text=s,seg=seg,rpm=rpm,
                          start=round(line_start,3),end=round(t,3),
                          stress_chars=stress_chars,
                          note=note))
timeline.append(dict(kind='gap',dur=GAP_TAIL,after='全篇收束',li=99)); t+=GAP_TAIL
TOTAL=t

# ---------- 导播谱 Markdown ----------
def srt_time(x):
    h=int(x//3600); m=int((x%3600)//60); sec=x%60
    return f"{h:02d}:{m:02d}:{sec:06.3f}".replace('.',',')

srt=[]
for i,m in enumerate(line_meta,1):
    srt += [str(i), f"{srt_time(m['start'])} --> {srt_time(m['end'])}", m['text'], ""]
with open('/data/workspace/四支上_播音朗诵_字幕.srt','w',encoding='utf-8') as f:
    f.write('\n'.join(srt))

# ---------- 结构化 JSON ----------
doc={
 "题名":"《声律启蒙·四支（上）》播音主持风格朗诵导播谱",
 "人声制式":"清雅舒缓｜气沉丹田｜平实克制｜无美声腔｜无夸张起伏｜对仗轻重分明｜典故庄重沉稳",
 "语速":{"常规对句":"205字/分","天时长联":"195字/分","典故两句":"165字/分","上限":"不超过210字/分，全篇不急促"},
 "停连秒":{"对仗逗号":GAP_COMMA,"典故分号":GAP_SEMI,"句号":GAP_PERIOD,"段间附加":GAP_SEG,"全篇尾留":GAP_TAIL},
 "咬字核对":{
   "颉":"jié（仓颉，不读 xié）","夔":"kuí","鸲鹆":"qú yù","鹭鸶":"lù sī",
   "菡萏":"hàn dàn","荼蘼":"tú mí","竹":"zhú，入声急收","白":"bái，入声急收",
   "祜":"hù（羊公即羊祜）","邑":"yì","堕":"duò","炭":"tàn 压短","碑":"bēi 放长"},
 "总时长秒":round(TOTAL,2),"正文字数":sum(len([c for c in s if c not in '，。；']) for s,_,_,_,_ in TEXT_LINES),
 "分句":line_meta,
 "逐字时间轴":[{k:v for k,v in d.items()} for d in timeline],
 "末联处理":"智伯恩深句收『炭』压短，羊公德大句收『碑』放长——上句压短、下句放长，与第010课讲义所述平仄例外念法一致",
 "出处说明":"末联二句为《声律启蒙》四支原联；讲义只述豫让、羊祜其事未录全文，故此前三层谱式工程作人声留白处理，本导播谱按用户给定全文补齐",
}
with open('/data/workspace/四支上_播音朗诵_导播谱.json','w',encoding='utf-8') as f:
    json.dump(doc,f,ensure_ascii=False,indent=2)

# ---------- 停连提示轨（非人声，供配音对轨） ----------
SR=22050; N=int(TOTAL*SR); buf=[0.0]*(N+1); random.seed(4102)
def add(st,dur,p,kind,amp):
    s0=int(st*SR); s1=min(int((st+dur)*SR),N)
    if s1<=s0: return
    f=440*2**((p-69)/12) if p else 0
    for i in range(s0,s1):
        tt=(i-s0)/SR; T=(s1-s0)/SR
        if kind=='tick':   # 重音字头轻击
            v=(random.random()*2-1)*math.exp(-tt*70)*amp + math.sin(2*math.pi*880*tt)*math.exp(-tt*90)*amp*0.4
        elif kind=='soft': # 非重音字极轻触感（几乎不可闻，只给字位）
            v=(random.random()*2-1)*math.exp(-tt*110)*amp
        elif kind=='drone':# 典故两句低沉底衬
            a=min(1,tt/0.35); r=max(0,min(1,(T-tt)/0.6))
            v=(math.sin(2*math.pi*f*tt)+0.14*math.sin(2*math.pi*2*f*tt))*a*r*amp
        else: v=0
        buf[i]+=v

for d in timeline:
    if d['kind']=='zi':
        add(d['start'],min(0.05,d['dur']),0,'tick' if d['stress'] else 'soft',
            0.30 if d['stress'] else 0.035)
    # gap 区不发声 = 停连留白
# 典故两句低沉底衬 + 末字碑放长收束
d1=line_meta[5]['start']; d2=line_meta[6]['end']
add(d1,d2-d1,48,'drone',0.075)
add(line_meta[6]['end'],GAP_TAIL,48,'drone',0.055)

peak=max(abs(x) for x in buf) or 1; g=0.82/peak
out=struct.pack('<'+'h'*N,*[int(max(-1,min(1,x*g))*32767) for x in buf[:N]])
with wave.open('/data/workspace/四支上_朗诵停连提示轨.wav','wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out)

print('正文 %d 字 ｜ 总时长 %.2f 秒 ｜ WAV %.1fs'%(doc['正文字数'],TOTAL,N/SR))
for m in line_meta:
    print(' %-2s %-3s %3d字/分  %6.2f–%6.2fs  重音[%s]'%(m['seg'],m['li'],m['rpm'],m['start'],m['end'],m['stress_chars']))

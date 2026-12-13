# -*- coding: utf-8 -*-
"""按《润泽说·道可道》站内朗读音轨规范复刻「一课一轨」离线音频页。

站内公开参数（系列总目·声律启蒙卷）：
  音轨一条一轨：报题＋分段慢读，rubberband 慢到约 1.6 字/秒，base64 内嵌页面，不必联网。
课页呈现（声律 lesson010）：「朗 诵 · 报题起头，上句一顿，下句一顿」＋ 0:00 / 0:59
课页呈现（宋词 lesson001）：「朗 诵 · 报题起头，一句一顿，一气读下来」＋ 0:00 / 0:16

用法：
  python3 make_daokedao_audio.py --voice 真人干声.wav --out 输出目录
  --voice 缺省时用「停连提示轨」跑通流程（演示页，非人声，仅供验证机制）
产出：单轨 WAV → MP3 → base64 内嵌 HTML（断网可播）＋ 时长/参数校验
"""
import argparse, base64, json, math, os, struct, subprocess, wave

# ---------- 站内规范常量 ----------
ZI_PER_SEC = 1.6          # rubberband 慢到约 1.6 字/秒
SR         = 22050
BITS       = 16

# ---------- 本课分段：报题 + 七句（字数为去标点后的汉字数） ----------
SEGMENTS = [
    dict(label="报题", text="四支·上", zi=3, inner=[], gap=0.50),
    dict(label="句一", text="茶对酒，赋对诗，燕子对莺儿。", zi=11, inner=[0.34, 0.34], gap=0.50),
    dict(label="句二", text="栽花对种竹，落絮对游丝。",    zi=10, inner=[0.34],       gap=0.50),
    dict(label="句三", text="四目颉，一足夔，鸲鹆对鹭鸶。", zi=11, inner=[0.34, 0.34], gap=0.50),
    dict(label="句四", text="半池红菡萏，一架白荼蘼。",    zi=10, inner=[0.34],       gap=0.50),
    dict(label="句五", text="几阵秋风能应候，一犁春雨甚知时。", zi=14, inner=[0.34],  gap=0.50),
    dict(label="句六", text="智伯恩深，国士吞变形之炭；",  zi=11, inner=[0.34],       gap=1.20),  # 典故两句之间留白
    dict(label="句七", text="羊公德大，邑人竖堕泪之碑。",  zi=11, inner=[0.34],       gap=1.50),  # 全篇尾留
]
TOTAL_ZI   = sum(s['zi'] for s in SEGMENTS)
VOICE_DUR  = TOTAL_ZI / ZI_PER_SEC
GAP_DUR    = sum(s['gap'] + sum(s['inner']) for s in SEGMENTS)
TOTAL_DUR  = VOICE_DUR + GAP_DUR

# ---------- 音频工具 ----------
def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def probe_dur(path):
    out = subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration',
                                   '-of','csv=p=0',path], text=True).strip()
    return float(out)

def read_pcm(path):
    w = wave.open(path,'rb')
    assert w.getnchannels()==1 and w.getsampwidth()==2
    n = w.getnframes()
    pcm = w.readframes(n)
    w.close()
    return list(struct.unpack('<'+'h'*n, pcm)), w.getframerate() if False else None

def write_pcm(path, samples, rate=SR):
    with wave.open(path,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(struct.pack('<'+'h'*len(samples), *[int(max(-32768,min(32767,x))) for x in samples]))

def silence(sec, rate=SR):
    return [0]*int(sec*rate)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--voice', default='/data/workspace/四支上_朗诵停连提示轨.wav')
    ap.add_argument('--out',   default='/data/workspace')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    is_demo = '提示轨' in os.path.basename(args.voice)
    tag = '演示' if is_demo else '成品'

    # 1) rubberband 整体慢到 1.6 字/秒（保调不变调）
    slow = os.path.join(args.out, '_slow.wav')
    src_dur = probe_dur(args.voice)
    tempo = src_dur / VOICE_DUR
    flt = f'rubberband=tempo={tempo:.6f}'
    try:
        run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',args.voice,
             '-filter:a',flt,'-ar',str(SR),'-ac','1',slow])
    except subprocess.CalledProcessError:       # 回退 atempo 链式
        t = tempo; chain=[]
        while t < 0.5: chain.append(0.5); t /= 0.5
        while t > 2.0: chain.append(2.0); t /= 2.0
        chain.append(t)
        flt = ','.join(f'atempo={x:.6f}' for x in chain)
        run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',args.voice,
             '-filter:a',flt,'-ar',str(SR),'-ac','1',slow])
    pcm, _ = read_pcm(slow)
    rate = SR

    # 2) 按字数比例切段 + 站内「一顿」插入静音 → 单轨
    out = []
    cursor = 0
    timeline = []
    t_cursor = 0.0
    for s in SEGMENTS:
        dur = s['zi'] / ZI_PER_SEC
        n = int(dur*rate)
        seg = pcm[cursor:cursor+n]
        if len(seg) < n: seg += [0]*(n-len(seg))
        cursor += n
        # 句内「一顿」：均分到 inner 处
        if s['inner']:
            pieces = len(s['inner'])+1
            step = len(seg)//pieces
            for i in range(pieces):
                out += seg[i*step:(i+1)*step] if i<pieces-1 else seg[i*step:]
                if i < len(s['inner']):
                    g = silence(s['inner'][i], rate); out += g
                    t_cursor += s['inner'][i]
        else:
            out += seg
        timeline.append(dict(label=s['label'], text=s['text'], zi=s['zi'],
                             start=round(t_cursor - s['zi']/ZI_PER_SEC, 3),
                             end=round(t_cursor,3)))
        g = silence(s['gap'], rate); out += g
        t_cursor += s['gap']
    wav_path = os.path.join(args.out, f'四支上_站内式音轨_{tag}.wav')
    write_pcm(wav_path, out, rate)

    # 3) MP3（离线页体积小）
    mp3 = os.path.join(args.out, f'_track_{tag}.mp3')
    run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',wav_path,
         '-c:a','libmp3lame','-b:a','96k',mp3])
    b64 = base64.b64encode(open(mp3,'rb').read()).decode('ascii')

    # 4) base64 内嵌单文件 HTML（仿课页「朗诵」控件，断网可播）
    total = probe_dur(mp3)
    mm, ss = divmod(int(total), 60)
    disp = f'{mm}:{ss:02d}'
    sub = '报题起头，上句一顿，下句一顿'   # 声律 lesson010 课页原标注
    html = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>四支·上 · 朗诵音轨（站内式离线页）</title>
<style>
body{{margin:0;padding:28px 20px 60px;background:#f5f1e6;color:#2b2620;
 font-family:"Songti SC","SimSun","Noto Serif CJK SC",serif;}}
.wrap{{max-width:640px;margin:0 auto}}
h1{{font-size:21px;letter-spacing:.18em;font-weight:normal;border-bottom:1px solid #b33b2e;padding-bottom:12px}}
.card{{background:#fffdf7;border:1px solid #d9cfb8;padding:20px;margin-top:22px}}
.tag{{color:#b33b2e;font-size:13px;letter-spacing:.3em}}
.hint{{font-size:15px;line-height:2;margin:12px 0 18px;letter-spacing:.05em}}
audio{{width:100%;margin-top:8px}}
.bar{{display:flex;justify-content:space-between;font-size:13px;color:#7a6f5c;margin-top:10px}}
.note{{font-size:12px;color:#8a7f6b;line-height:1.9;margin-top:26px;border-top:1px dashed #c9bda4;padding-top:14px}}
.poem{{font-size:17px;line-height:2.2;letter-spacing:.08em;margin-top:18px}}
</style></head><body><div class="wrap">
<h1>声律启蒙 · 四支（上）</h1>
<div class="card">
 <div class="tag">朗&nbsp;&nbsp;诵</div>
 <div class="hint">· {sub}　·　rubberband 慢到约 1.6 字/秒　·　base64 内嵌，断网可播</div>
 <audio id="a" controls preload="metadata" src="data:audio/mpeg;base64,{b64}"></audio>
 <div class="bar"><span id="cur">0:00</span><span>0:{disp if mm==0 else disp}</span></div>
</div>
<div class="poem">茶对酒，赋对诗，燕子对莺儿。<br>栽花对种竹，落絮对游丝。<br>
四目颉，一足夔，鸲鹆对鹭鸶。<br>半池红菡萏，一架白荼蘼。<br>
几阵秋风能应候，一犁春雨甚知时。<br>智伯恩深，国士吞变形之炭；<br>
羊公德大，邑人竖堕泪之碑。</div>
<div class="note">一课一轨：报题 + 分段慢读，全篇 {'%.1f'%total} 秒，正文 {sum(s['zi'] for s in SEGMENTS[1:])} 字 / 1.6 字每秒 ≈ {sum(s['zi'] for s in SEGMENTS[1:])/1.6:.1f} 秒发声，其余为句读停顿与尾留。<br>
{'⚠ 当前内嵌为「停连提示轨」变速演示，不是人声；填入真人干声重跑即成正式音轨。' if is_demo else '内嵌为真人干声成品。'}
<br>生成参数：{ZI_PER_SEC} 字/秒 · rubberband tempo={tempo:.3f} · {SR}Hz 单声道 → MP3 96kbps → base64 Data URI</div>
</div>
<script>
const a=document.getElementById('a'),c=document.getElementById('cur');
a.addEventListener('timeupdate',()=>{{let s=Math.floor(a.currentTime);c.textContent=Math.floor(s/60)+':'+String(s%60).padStart(2,'0');}});
</script></body></html>'''
    html_path = os.path.join(args.out, f'四支上_站内式离线朗读页_{tag}.html')
    open(html_path,'w',encoding='utf-8').write(html)

    # 5) 校验报告
    rep = dict(
      规范='一课一轨：报题＋分段慢读，rubberband 慢到约 1.6 字/秒，base64 内嵌页面，不必联网',
      输入=os.path.basename(args.voice), 输入时长秒=round(src_dur,2),
      目标发声秒=round(VOICE_DUR,2), rubberband_tempo=round(tempo,4),
      停顿总秒=round(GAP_DUR,2), 理论总秒=round(TOTAL_DUR,2),
      实际MP3秒=round(total,2), 正文汉字=sum(s['zi'] for s in SEGMENTS[1:]),
      分段数=len(SEGMENTS), 时间轴=timeline,
      base64字符数=len(b64), HTML体积KB=round(os.path.getsize(html_path)/1024,1),
      演示音轨非人声=is_demo,
    )
    with open(os.path.join(args.out,'四支上_站内式音轨_校验.json'),'w',encoding='utf-8') as f:
        json.dump(rep,f,ensure_ascii=False,indent=2)
    os.remove(slow); os.remove(mp3)
    print(json.dumps({k:v for k,v in rep.items() if k!='时间轴'},ensure_ascii=False,indent=2))
    print('HTML:',html_path)
    print('WAV :',wav_path)

if __name__=='__main__':
    main()

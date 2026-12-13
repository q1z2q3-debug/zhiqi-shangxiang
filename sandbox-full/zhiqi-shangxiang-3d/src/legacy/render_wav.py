import math, wave, struct, random
SR = 22050
BPM_US = 714286
SEC_PER_BEAT = BPM_US / 1_000_000
Q = 480
def sec(t): return t / Q * SEC_PER_BEAT

def hz(p): return 440.0 * (2 ** ((p - 69) / 12.0))

# 与 MIDI 同构的音符表：(起始tick, 时长tick, pitch, 轨, 力度)
events = []
lines = [
    (0,   [60,62,64],              False, 'A'),
    (4,   [67,69,72],              True,  'A'),
    (9,   [72,74,72,69,72],        True,  'A'),
    (16,  [64,67,69,67,64],        False, 'A'),
    (22,  [69,72,74,72,72],        True,  'A'),
    (29,  [67,69,72],              False, 'B'),
    (33,  [72,74,72],              False, 'B'),
    (37,  [69,72,74,72,72],        True,  'B'),
    (44,  [72,74,76,74,72],        False, 'B'),
    (50,  [67,69,72,74,72],        True,  'B'),
    (57,  [72,74,72,69,67,64,64],  False, 'C'),
    (65,  [64,67,69,72,74,72,72],  True,  'C'),
    (75,  [55,57,60,62,60,57],     False, 'D'),
    (82,  [57,60,62,60,57,55],     True,  'D'),
]
for sb, ps, tail, seg in lines:
    t = sb * Q; n = len(ps)
    for i, p in enumerate(ps):
        last = i == n - 1
        d = (960 if seg != 'D' else 1440) if (last and tail) else Q
        events.append((t, d, p, 'mel', 0.30))
        t += d
events.append((90*Q, 1920, 48, 'mel', 0.18))
for sb, ps, tail, seg in lines:
    events.append((sb*Q, 1920, 48 if seg!='D' else 43, 'bass', 0.10))
events.append((90*Q, 1920, 48, 'bass', 0.10))
for sb, ps, tail, seg in lines:
    step = 1 if seg != 'D' else 2
    span = 8 if seg != 'D' else 10
    for b in range(0, span, step):
        events.append(((sb+b)*Q, 60, 39, 'perc', 0.10))

total_tick = max(t+d for t,d,_,_,_ in events) + 480
N = int(sec(total_tick) * SR)
buf = [0.0] * (N + 1)
random.seed(7)

for st, du, p, kind, amp in events:
    s0 = int(sec(st) * SR)
    s1 = int(sec(st + du) * SR)
    s1 = min(s1, N)
    f = hz(p)
    for i in range(s0, s1):
        t = (i - s0) / SR
        dur = (s1 - s0) / SR
        if kind == 'perc':
            v = (random.random()*2-1) * math.exp(-t*45) * amp
        else:
            # 包络
            a = min(1.0, t / 0.025)
            r = min(1.0, (dur - t) / 0.14) if dur - t > 0 else 1.0
            env = a * max(0.0, r)
            if kind == 'mel':
                vib = 1 + 0.004 * math.sin(2*math.pi*5.2*t)
                v = (math.sin(2*math.pi*f*vib*t)
                     + 0.22*math.sin(2*math.pi*3*f*vib*t)
                     + 0.06*math.sin(2*math.pi*5*f*vib*t)) * env * amp
            else:
                v = (math.sin(2*math.pi*f*t) + 0.12*math.sin(2*math.pi*2*f*t)) * env * amp
        buf[i] += v

peak = max(abs(x) for x in buf) or 1
gain = 0.85 / peak
out = struct.pack('<' + 'h'*N, *[int(max(-1,min(1,x*gain))*32767) for x in buf[:N]])
with wave.open('/data/workspace/四支上_声律童谣_旋律试听.wav','wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(out)
print('wav seconds:', round(N/SR,1), 'frames:', N)

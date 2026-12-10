import struct, os

TPB = 480  # ticks per beat
TEMPO = 714286  # ~84 BPM, 微秒/拍

def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))

def meta(t, typ, data):
    return vlq(t) + b'\xFF' + bytes([typ]) + vlq(len(data)) + data

def note(t, ch, pitch, vel, dur):
    return vlq(t) + bytes([0x90 | ch, pitch, vel]) + vlq(dur) + bytes([0x80 | ch, pitch, 0])

def prog(t, ch, p):
    return vlq(t) + bytes([0xC0 | ch, p])

def track(events, name):
    ev = []
    ev.append((0, b'\xFF\x03' + vlq(len(name.encode())) + name.encode()))
    for t, raw in events:
        ev.append((t, raw))
    ev.sort(key=lambda x: x[0])
    data = b''
    prev = 0
    for t, raw in ev:
        # raw 已自带 delta? 不，这里 raw 是完整事件（含自身 delta），需重建
        pass
    # 重建：所有事件用绝对时间，统一算 delta
    data = b''
    prev = 0
    ev2 = [(0, b'\xFF\x03' + vlq(len(name.encode())) + name.encode())]
    for t, raw in events:
        ev2.append((t, raw))
    ev2.sort(key=lambda x: x[0])
    for t, raw in ev2:
        d = vlq(t - prev)
        # raw 是 "status+data" 不带 delta 的事件体
        data += d + raw
        prev = t
    data += vlq(0) + b'\xFF\x2F\x00'  # 用 prev 作结束时间
    return b'MTrk' + struct.pack('>I', len(data)) + data

def body_note(t, ch, pitch, vel, dur):
    # 返回 (t, 事件体) 与 (t+dur, 关音事件体)
    on = bytes([0x90 | ch, pitch, vel])
    off = bytes([0x80 | ch, pitch, 0])
    return [(t, on), (t + dur, off)]

# ---------- 旋律内容 ----------
# 每句：(起始拍, 字对应的音高列表, 末字是否拖长, 段标记)
Q = 480      # 一拍
H = 960      # 两拍（韵脚长音）
W = 1440     # 三拍（收束）
E = 1920

lines = [
    # A 案头
    (0,   [60,62,64],              False, 'A'),   # 茶对酒（仄收短）
    (4,   [67,69,72],              True,  'A'),   # 赋对诗（韵脚）
    (9,   [72,74,72,69,72],        True,  'A'),   # 燕子对莺儿
    (16,  [64,67,69,67,64],        False, 'A'),   # 栽花对种竹
    (22,  [69,72,74,72,72],        True,  'A'),   # 落絮对游丝
    # B 鸟兽
    (29,  [67,69,72],              False, 'B'),   # 四目颉
    (33,  [72,74,72],              False, 'B'),   # 一足夔
    (37,  [69,72,74,72,72],        True,  'B'),   # 鸲鹆对鹭鸶
    (44,  [72,74,76,74,72],        False, 'B'),   # 半池红菡萏
    (50,  [67,69,72,74,72],        True,  'B'),   # 一架白荼蘼
    # C 天时
    (57,  [72,74,72,69,67,64,64],  False, 'C'),   # 几阵秋风能应候
    (65,  [64,67,69,72,74,72,72],  True,  'C'),   # 一犁春雨甚知时（长放腔）
    # D 副歌·讲义语，音区下移、节奏放宽
    (75,  [55,57,60,62,60,57],     False, 'D'),   # 士为知己者死
    (82,  [57,60,62,60,57,55],     True,  'D'),   # 民为善政者哭（长收）
]

# 生成主旋律事件
mel = []
for start_beat, pitches, tail_long, seg in lines:
    t = start_beat * Q
    n = len(pitches)
    for i, p in enumerate(pitches):
        last = (i == n - 1)
        if last and tail_long:
            d = H if seg != 'D' else W
        elif last:
            d = Q
        else:
            d = Q
        mel += body_note(t, 0, p, 88 if not last else 100, d)
        t += d

# 末联留白：上句压短（一个短停顿）、下句放长（低音宫长音）
mel += body_note(90 * Q, 0, 48, 60, E)

# 低音衬底：每句句首一个宫/徵长音
bass = []
for start_beat, pitches, tail_long, seg in lines:
    p = 48 if seg != 'D' else 43
    bass += body_note(start_beat * Q, 1, p, 42, E)
bass += body_note(90 * Q, 1, 48, 45, E)

# 木鱼式击拍：正歌每拍一下，副歌每两拍一下
perc = []
for start_beat, pitches, tail_long, seg in lines:
    step = 1 if seg != 'D' else 2
    span = 8 if seg != 'D' else 10
    for b in range(0, span, step):
        t = (start_beat + b) * Q
        perc += body_note(t, 9, 39, 26, 60)

# ---------- 组装 SMF ----------
trk0_events = [
    (0, b'\xFF\x51\x03' + TEMPO.to_bytes(3, 'big')),
    (0, b'\xFF\x58\x04' + bytes([4, 2, 24, 8])),
]
trk0 = track(trk0_events, '四支·上 速度与拍号')
trk1 = track([(0, b'\xC0' + bytes([73]))] + mel, '主旋律 竹笛')
trk2 = track([(0, b'\xC1' + bytes([0]))] + bass, '低音衬底')
trk3 = track(perc, '木鱼击拍')

header = b'MThd' + struct.pack('>IHHH', 6, 1, 4, TPB)
mid = header + trk0 + trk1 + trk2 + trk3
with open('/data/workspace/四支上_声律童谣_旋律小样.mid', 'wb') as f:
    f.write(mid)
print('midi bytes:', len(mid))

"""Tổng hợp âm thanh, chỉ bằng thư viện chuẩn: 44,1 kHz, mono, 16 bit.

Tiếng lặp được dựng trên một vòng P mẫu: mọi thứ tràn qua cuối vòng quay lại đầu.
File có P + 1 mẫu, mẫu cuối trùng mẫu đầu, vì Godot phát cả mẫu loop_end rồi mới
nhảy về loop_begin + 1. Khối `smpl` trong WAV ghi hai số đó, trình nhập của Godot
đọc được khi "loop_mode" để ở "Detect From WAV".
"""
import math
import random
import struct
from array import array

RATE = 44100
TAU = 2 * math.pi


# --- WAV ------------------------------------------------------------------------

def wav(samples, loop=False):
    if loop:
        samples = samples + samples[:1]
    data = array("h", [max(-32768, min(32767, round(s * 32767))) for s in samples])
    if data.itemsize != 2 or struct.pack("=H", 1) != struct.pack("<H", 1):
        raise SystemExit("cần máy little-endian")
    chunks = [(b"fmt ", struct.pack("<HHIIHH", 1, 1, RATE, RATE * 2, 2, 16)),
              (b"data", data.tobytes())]
    if loop:
        head = struct.pack("<9I", 0, 0, 1_000_000_000 // RATE, 60, 0, 0, 0, 1, 0)
        chunks.append((b"smpl", head + struct.pack("<6I", 0, 0, 0, len(samples) - 1, 0, 0)))
    body = b"WAVE" + b"".join(name + struct.pack("<I", len(part)) + part for name, part in chunks)
    return b"RIFF" + struct.pack("<I", len(body)) + body


# --- Lọc và trộn -------------------------------------------------------------------

def white(count, rng):
    rnd = rng.random
    return [2 * rnd() - 1 for _ in range(count)]


def biquad(samples, kind, freq, q=0.707, loop=False):
    """Bộ lọc bậc hai. loop: chạy hai vòng, giữ vòng sau, để đầu nối liền với cuối."""
    w = TAU * freq / RATE
    alpha, c = math.sin(w) / (2 * q), math.cos(w)
    b0, b1, b2 = {"low": ((1 - c) / 2, 1 - c, (1 - c) / 2),
                  "high": ((1 + c) / 2, -1 - c, (1 + c) / 2),
                  "band": (alpha, 0.0, -alpha)}[kind]
    a0 = 1 + alpha
    b0, b1, b2, a1, a2 = b0 / a0, b1 / a0, b2 / a0, -2 * c / a0, (1 - alpha) / a0
    x1 = x2 = y1 = y2 = 0.0
    for _ in range(2 if loop else 1):
        out = []
        for x in samples:
            y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            x2, x1, y2, y1 = x1, x, y1, y
            out.append(y)
    return out


def rms(samples):
    return math.sqrt(sum(s * s for s in samples) / len(samples))


def mix(*parts):
    """Các cặp (lớp, độ lớn): mỗi lớp được đưa về RMS 1 rồi nhân độ lớn."""
    gains = [gain / (rms(layer) or 1.0) for layer, gain in parts]
    return [sum(map(float.__mul__, values, gains)) for values in zip(*[p[0] for p in parts])]


def finish(samples, peak_db, loop=False):
    """Bỏ lệch một chiều, làm êm hai đầu tiếng ngắn, đưa đỉnh về đúng mức dBFS."""
    if not loop:
        samples = biquad(samples, "high", 35)
        fade = min(len(samples) // 4, RATE // 50)
        samples = [s * min(1.0, i / 44, (len(samples) - 1 - i) / fade)
                   for i, s in enumerate(samples)]
    mean = sum(samples) / len(samples)
    if loop:
        samples = [s - mean for s in samples]
    top = max(map(abs, samples))
    gain = 10 ** (peak_db / 20) / top
    return [s * gain for s in samples]


def ping(out, at, freq, decay, gain, bend=0.0, loop=False):
    """Cộng một tiếng gõ: sin tắt dần, freq tăng dần nếu bend > 0."""
    phase = 0.0
    count = int(decay * 7 * RATE)
    for i in range(count):
        t = i / RATE
        place = at + i
        if place >= len(out):
            if not loop:
                return
            place %= len(out)
        phase += TAU * freq * (1 + bend * t / decay) / RATE
        out[place] += gain * math.sin(phase) * math.exp(-t / decay) * min(1.0, i / 12)


def burst(out, at, noise, decay, gain, attack=0.0008):
    """Cộng một đoạn nhiễu tắt dần; nhiễu được đưa về RMS 1 trước."""
    gain /= rms(noise)
    for i in range(min(len(noise), len(out) - at, int(decay * 7 * RATE))):
        t = i / RATE
        out[at + i] += gain * noise[i] * math.exp(-t / decay) * min(1.0, t / attack)


# --- Tiếng lặp -----------------------------------------------------------------------

def mua_lap(seconds=20.0):
    """Mưa trong giếng trời: nền rì rào, tiếng ầm xa, và từng giọt gõ lên xi măng."""
    count = round(seconds * RATE)
    rng = random.Random("mua")
    noise = white(count, rng)
    hiss = biquad(biquad(noise, "band", 2600, 0.45, True), "low", 7000, loop=True)
    body = biquad(noise, "band", 620, 0.5, True)
    rumble = biquad(white(count, rng), "band", 170, 0.6, True)
    # mưa lúc nặng lúc nhẹ; số chu kỳ nguyên nên vòng khép kín
    swell = [(rng.uniform(0.04, 0.09), k, rng.random() * TAU) for k in (1, 2, 3, 5, 8)]
    slow = [1 + sum(a * math.sin(TAU * k * i / count + p) for a, k, p in swell)
            for i in range(0, count, 64)]
    slow.append(slow[0])
    bed = mix((hiss, 1.0), (body, 1.05), (rumble, 0.55))
    bed = [b * (slow[i >> 6] + (slow[(i >> 6) + 1] - slow[i >> 6]) * (i & 63) / 64)
           for i, b in enumerate(bed)]

    drops = [0.0] * count
    for _ in range(int(seconds * 70)):                      # giọt nhỏ, xa
        ping(drops, rng.randrange(count), rng.uniform(1800, 5200), rng.uniform(0.0015, 0.004),
             0.5 * rng.lognormvariate(0, 0.6), loop=True)
    for _ in range(int(seconds * 9)):                       # giọt nặng, gần
        at, gain = rng.randrange(count), rng.lognormvariate(0.2, 0.45)
        ping(drops, at, rng.uniform(650, 1300), rng.uniform(0.005, 0.010), gain, loop=True)
        ping(drops, at, rng.uniform(2600, 4200), 0.002, 0.8 * gain, loop=True)
    for _ in range(int(seconds * 1.6)):                     # giọt rơi vào vũng nước
        ping(drops, rng.randrange(count), rng.uniform(500, 900), rng.uniform(0.018, 0.030),
             rng.uniform(0.5, 1.1), bend=0.25, loop=True)
    return finish([b + 1.35 * d for b, d in zip(bed, drops)], -6, loop=True)


def den_u_lap(seconds=5.0):
    """Tăng phô đèn huỳnh quang: ù 100 Hz (điện 50 Hz) và rè ở các bội số."""
    count = round(seconds * RATE)
    rng = random.Random("den")
    out = [0.0] * count
    harmonics = {100: 1.0, 200: 0.55, 300: 0.42, 400: 0.20, 500: 0.24, 700: 0.13, 900: 0.10,
                 1100: 0.07, 1500: 0.05, 2300: 0.035, 3100: 0.025}
    for freq, gain in harmonics.items():
        period = RATE // 100                                # 441 mẫu: mọi bội số đều khép kín
        phase = rng.random() * TAU
        wave = [gain * math.sin(TAU * freq * i / RATE + phase) for i in range(period)]
        # mỗi bội số phập phồng theo nhịp riêng, số chu kỳ nguyên trong cả vòng
        beat, depth, shift = rng.randint(1, 9), rng.uniform(0.04, 0.16), rng.random() * TAU
        out = [o + wave[i % period] * (1 + depth * math.sin(TAU * beat * i / count + shift))
               for i, o in enumerate(out)]
    # tiếng xì của ống đèn, sáng lên hai lần mỗi chu kỳ điện
    fizz = biquad(white(count, rng), "band", 5200, 0.8, True)
    level = rms(fizz)
    out = [o + 0.05 * f / level * (0.4 + abs(math.sin(TAU * 50 * i / RATE)))
           for i, (o, f) in enumerate(zip(out, fizz))]
    return finish(out, -12, loop=True)


def quat_lap(seconds=8.0):
    """Quạt trần quay chậm: ba cánh lướt gió, ổ trục cọt kẹt một lần mỗi vòng."""
    count = round(seconds * RATE)
    turns = max(1, round(seconds * 1.25))
    rng = random.Random("quat")
    noise = white(count, rng)
    low, air = biquad(noise, "band", 210, 0.6, True), biquad(biquad(noise, "band", 700, 0.5, True), "low", 1800, loop=True)
    blades = (1.0, 0.82, 0.92)
    swish = []
    for i in range(count):
        turn = i / count * turns % 1 * 3
        near = 0.5 + 0.5 * math.cos(TAU * (turn % 1 - 0.5))  # 1 khi cánh lướt qua
        here = blades[int(turn)]
        swish.append(0.30 + here * near ** 2.2)
    wind = mix((low, 1.0), (air, 0.42))
    hum = [math.sin(TAU * 100 * i / RATE) + 0.35 * math.sin(TAU * 200 * i / RATE + 1)
           for i in range(441)]
    out = [w * s + 0.10 * hum[i % 441] for i, (w, s) in enumerate(zip(wind, swish))]
    for turn in range(turns):
        at = int((turn + 0.3) * count / turns + rng.uniform(-0.006, 0.006) * RATE)
        gain = rng.uniform(0.8, 1.2)
        ping(out, at, 1150, 0.006, 0.45 * gain, loop=True)
        ping(out, at + 900, 430, 0.020, 0.40 * gain, bend=0.12, loop=True)
    return finish(out, -12, loop=True)


# --- Tiếng ngắn -----------------------------------------------------------------------

def room(samples, gain, decay=0.10):
    """Hơi vang của hành lang: vài tiếng dội thưa, mờ dần."""
    out = samples[:]
    for ms, level in ((11.3, 0.7), (17.9, 0.6), (26.7, 0.5), (38.1, 0.42), (51.7, 0.33),
                      (68.3, 0.25), (87.1, 0.18), (109.0, 0.12)):
        delay = int(ms * RATE / 1000)
        level *= gain * math.exp(-ms / 1000 / decay)
        for i in range(delay, len(out)):
            out[i] += level * samples[i - delay]
    return out


def buoc_gach(number):
    """Dép trên gạch bông: gót gõ gọn, mũi chạm sau, dội nhẹ trong hành lang."""
    rng = random.Random(f"gach{number}")
    count = int(0.42 * RATE)
    out = [0.0] * count
    slap = biquad(biquad(white(count, rng), "band", rng.uniform(1500, 2100), 0.7), "low", 5000)
    scuff = biquad(white(count, rng), "band", rng.uniform(2400, 3200), 0.8)
    toe = int(rng.uniform(0.075, 0.105) * RATE)
    for at, gain in ((40, 1.0), (toe, rng.uniform(0.35, 0.55))):
        ping(out, at, rng.uniform(105, 135), 0.022, 0.50 * gain)
        ping(out, at, rng.uniform(270, 330), 0.012, 0.42 * gain)
        ping(out, at, rng.uniform(1050, 1300), 0.007, 0.20 * gain)     # viên gạch rung
        burst(out, at, slap, 0.010, 0.42 * gain)
    burst(out, 40 + toe // 3, scuff, 0.030, 0.045, attack=0.015)
    return finish(room(out, 0.42), -12)


def buoc_xi_mang(number):
    """Dép trên xi măng: đục hơn, ít vang, có tiếng cát rào dưới đế."""
    rng = random.Random(f"xi{number}")
    count = int(0.36 * RATE)
    out = [0.0] * count
    slap = biquad(white(count, rng), "band", rng.uniform(600, 850), 0.6)
    raw = white(count, rng)
    # hạt cát: nhiễu thưa, từng tiếng lách tách
    grit = biquad([v * (3.0 if rng.random() < 0.03 else 0.18) for v in raw], "band", 2700, 0.6)
    toe = int(rng.uniform(0.080, 0.115) * RATE)
    for at, gain in ((40, 1.0), (toe, rng.uniform(0.40, 0.60))):
        ping(out, at, rng.uniform(82, 104), 0.024, 0.55 * gain)
        ping(out, at, rng.uniform(190, 235), 0.011, 0.45 * gain)
        burst(out, at, slap, 0.013, 0.34 * gain)
    burst(out, 60, grit, 0.045, 0.09, attack=0.012)
    burst(out, toe + 60, grit[::-1], 0.035, 0.09, attack=0.010)
    return finish(room(out, 0.16), -14)


def chup_anh():
    """Màn trập: hai tiếng tách sắc, cách nhau 70 ms."""
    rng = random.Random("chup")
    count = int(0.28 * RATE)
    out = [0.0] * count
    snap = biquad(white(count, rng), "high", 1800)
    for at, gain in ((44, 0.8), (44 + int(0.070 * RATE), 1.0)):
        burst(out, at, snap, 0.005, 0.55 * gain, attack=0.0003)
        burst(out, at + 260, snap, 0.010, 0.13 * gain)
        for freq, decay, level in ((1750, 0.007, 0.5), (3150, 0.005, 0.45), (620, 0.010, 0.35)):
            ping(out, at, freq * rng.uniform(0.97, 1.03), decay, level * gain)
    return finish(room(out, 0.15), -4)


def cong_keo():
    """Cổng sắt kéo xếp lại: loạt nẹp chéo va nhau dồn dập dần, rồi một tiếng dập ở cuối ray."""
    rng = random.Random("cong")
    count = int(2.1 * RATE)
    out = [0.0] * count
    rub = biquad(white(count, rng), "band", 2300, 0.7)
    scrape = biquad(white(count, rng), "band", 900, 0.8)
    level_a, level_b = rms(rub), rms(scrape)
    for i in range(int(1.35 * RATE)):                       # bánh xe nghiến trên ray
        t = i / RATE
        swell = math.sin(math.pi * t / 1.35) ** 0.6 * (0.7 + 0.3 * math.sin(TAU * 11 * t + 3 * t * t))
        out[i] += swell * (0.035 * rub[i] / level_a + 0.075 * scrape[i] / level_b)
    at, gap = 0.05, 0.105
    while at < 1.33:                                        # từng nhịp nẹp gập vào nhau
        gain = rng.uniform(0.5, 1.0)
        for freq, decay, part in ((760, 0.020, 0.30), (1830, 0.014, 0.24), (3370, 0.009, 0.16)):
            ping(out, int(at * RATE), freq * rng.uniform(0.92, 1.09), decay, part * gain)
        at, gap = at + gap * rng.uniform(0.85, 1.15), gap * 0.955
    slam = int(1.40 * RATE)
    burst(out, slam, scrape, 0.018, 0.55)
    for freq, decay, part in ((118, 0.060, 0.9), (287, 0.070, 0.55), (640, 0.085, 0.36), (1490, 0.060, 0.22),
                              (2710, 0.035, 0.14)):
        ping(out, slam, freq, decay, part)
    return finish(room(out, 0.50, 0.16), -5)


def cua_ken_xa():
    """Bản lề khô ở đâu đó trên lầu: một tiếng kẹt kéo dài, đục đi vì xa."""
    rng = random.Random("ken")
    count = int(2.4 * RATE)
    out = [0.0] * count
    at, gap = 0.10, 0.034
    while at < 1.45:                                        # bản lề dính rồi nhả, từng nấc một
        t = (at - 0.10) / 1.35
        gain = math.sin(math.pi * t) ** 0.7 * rng.uniform(0.6, 1.0)
        high = 310 + 170 * math.sin(2.6 * t)
        for times, decay, part in ((1.0, 0.020, 0.6), (2.03, 0.013, 0.35), (3.1, 0.008, 0.15)):
            ping(out, int(at * RATE), high * times * rng.uniform(0.985, 1.015), decay, part * gain)
        at += gap * (1 - 0.45 * math.sin(math.pi * t)) * rng.uniform(0.85, 1.15)
    return finish(biquad(room(out, 0.9, 0.22), "low", 1100), -10)


def dong_xa():
    """Vật nặng đặt xuống sàn ở tầng khác: một tiếng trầm rồi tiếng dội."""
    rng = random.Random("dong")
    count = int(1.6 * RATE)
    out = [0.0] * count
    thud = biquad(white(count, rng), "band", 160, 0.7)
    for at, gain in ((0.05, 1.0), (0.29, 0.35)):
        start = int(at * RATE)
        ping(out, start, 62, 0.085, 0.9 * gain)
        ping(out, start, 97, 0.055, 0.5 * gain)
        burst(out, start, thud, 0.050, 0.25 * gain, attack=0.004)
    return finish(biquad(room(out, 0.9, 0.22), "low", 420), -10)


LOOPS = {"mua_lap": mua_lap, "den_u_lap": den_u_lap, "quat_lap": quat_lap}
SHOTS = {"chup_anh": chup_anh, "cong_keo": cong_keo, "cua_ken_xa": cua_ken_xa, "dong_xa": dong_xa}
SHOTS |= {f"buoc_gach_{i}": lambda i=i: buoc_gach(i) for i in range(1, 5)}
SHOTS |= {f"buoc_xi_mang_{i}": lambda i=i: buoc_xi_mang(i) for i in range(1, 5)}


def render(name):
    if name in LOOPS:
        return wav(LOOPS[name](), loop=True)
    return wav(SHOTS[name]())


# --- Tiếng từng khu (scenes/areas/am_thanh.tscn) ---------------------------------------

def cycle(count, at, times):
    """Sin đúng `times` chu kỳ trong cả vòng `count` mẫu, nên khép kín."""
    return math.sin(TAU * times * at / count)


def tivi_lap(seconds=8.0):
    """Tivi sau cánh cửa đóng: giọng rì rầm theo từng âm tiết, không ra chữ nào."""
    count = round(seconds * RATE)
    rng = random.Random("tivi")
    out = [0.0] * count
    at = 0
    while at < count:
        size = int(rng.uniform(0.09, 0.24) * RATE)
        pitch = rng.uniform(115, 235)
        weights = [rng.uniform(0.2, 1.0) / k for k in range(1, 7)]
        gain = rng.uniform(0.4, 1.0)
        for i in range(size):
            window = math.sin(math.pi * i / size) ** 2
            phase = TAU * pitch * (1 + 0.08 * i / size) * i / RATE
            out[(at + i) % count] += gain * window * sum(w * math.sin(k * phase)
                                                         for k, w in enumerate(weights, 1))
        at += int(size * rng.uniform(0.7, 1.0)) + (int(0.35 * RATE) if rng.random() < 0.08 else 0)
    voice = biquad(biquad(out, "low", 750, loop=True), "high", 180, loop=True)
    set_noise = biquad(white(count, rng), "band", 500, 0.6, True)
    return finish(mix((voice, 1.0), (set_noise, 0.12)), -14, loop=True)


def mai_lap(seconds=12.0):
    """Trên mái: gió từng cơn, vải phơi đập phần phật, phố ù ở xa bên dưới."""
    count = round(seconds * RATE)
    rng = random.Random("mai")
    noise = white(count, rng)
    wind = biquad(noise, "band", 420, 0.9, True)
    wind = [w * (1 + 0.55 * cycle(count, i, 2) + 0.3 * cycle(count, i, 5)) for i, w in enumerate(wind)]
    city = biquad(white(count, rng), "low", 130, loop=True)
    hum = [cycle(count, i, round(98 * seconds)) + 0.6 * cycle(count, i, round(147 * seconds))
           for i in range(count)]
    cloth = [0.0] * count
    snap = biquad(white(count, rng), "band", 1100, 0.7, True)
    for gust in (1.4, 6.9, 9.6):                            # mỗi cơn gió một tràng đập
        at = gust
        for _ in range(rng.randint(5, 8)):
            start, gain = int(at * RATE), rng.uniform(0.4, 1.0)
            for i in range(int(0.12 * RATE)):
                t = i / RATE
                cloth[(start + i) % count] += gain * snap[(start + i) % count] \
                    * math.exp(-t / 0.022) * min(1.0, t / 0.004)
            at += rng.uniform(0.09, 0.22)
    return finish(mix((wind, 1.0), (city, 0.8), (hum, 0.12), (cloth, 0.45)), -12, loop=True)


def de_lap(seconds=6.0):
    """Dế trong sân: hai con, mỗi con một nhịp, số tiếng nguyên trong cả vòng."""
    count = round(seconds * RATE)
    rng = random.Random("de")
    out = [0.0] * count
    for freq, chirps, gain in ((4300, 7, 1.0), (3750, 5, 0.55)):
        shift = rng.random()
        for n in range(chirps):
            start = int((n + shift) * count / chirps)
            for pulse in range(3):
                ping(out, start + int(pulse * 0.032 * RATE), freq, 0.006, gain, loop=True)
    air = biquad(white(count, rng), "band", 3000, 0.5, True)
    level = rms(air)
    return finish([o + 0.006 * a / level for o, a in zip(out, air)], -14, loop=True)


def tu_lanh_lap(seconds=4.0):
    """Tủ lạnh cũ: máy nén ù 50 Hz và bội số, vỏ tôn rung lạch cạch."""
    count = round(seconds * RATE)
    rng = random.Random("tu_lanh")
    hum = [0.0] * count
    for freq, gain in ((50, 0.7), (100, 1.0), (150, 0.35), (200, 0.3), (300, 0.12)):
        hum = [h + gain * cycle(count, i, round(freq * seconds)) for i, h in enumerate(hum)]
    buzz = biquad(white(count, rng), "band", 900, 1.2, True)
    buzz = [b * abs(cycle(count, i, round(50 * seconds))) ** 3 * (1 + 0.4 * cycle(count, i, 3))
            for i, b in enumerate(buzz)]
    return finish(mix((hum, 1.0), (buzz, 0.22)), -14, loop=True)


def noi_lap(seconds=6.0):
    """Nồi nước lèo sôi liu riu: bong bóng vỡ lục bục trên nền xì của bếp."""
    count = round(seconds * RATE)
    rng = random.Random("noi")
    out = [0.0] * count
    for _ in range(int(seconds * 16)):
        ping(out, rng.randrange(count), rng.uniform(230, 650), rng.uniform(0.008, 0.022),
             rng.uniform(0.3, 1.0), bend=0.5, loop=True)
    fire = biquad(white(count, rng), "band", 1600, 0.4, True)
    return finish(mix((out, 1.0), (fire, 0.3)), -12, loop=True)


def xe_may_qua(seconds=6.0):
    """Một chiếc xe máy chạy ngang ở con đường xa: to dần, hạ giọng khi đi qua rồi mất hẳn."""
    count = round(seconds * RATE)
    rng = random.Random("xe_may")
    road = biquad(white(count, rng), "low", 600)
    level = rms(road)
    out, phase = [], 0.0
    for i in range(count):
        t = i / RATE - seconds / 2
        phase += TAU * 68 * (1 - 0.07 * math.tanh(2 * t)) / RATE
        engine = sum(math.sin(k * phase) / k for k in (1, 2, 3, 4, 5, 7))
        engine *= 0.75 + 0.25 * math.sin(phase / 2)         # máy bốn thì nổ cách vòng
        swell = math.exp(-(t / 1.2) ** 2) * math.sin(math.pi * i / count) ** 2
        out.append(swell * (engine + 0.35 * road[i] / level))
    return finish(biquad(out, "low", 900), -12)


def giot_nuoc():
    """Một giọt nước rơi xuống vũng ở tầng bỏ trống, dội trong hành lang."""
    rng = random.Random("giot")
    count = int(0.9 * RATE)
    out = [0.0] * count
    ping(out, 44, rng.uniform(700, 800), 0.025, 1.0, bend=0.5)
    ping(out, 44, 2900, 0.004, 0.35)
    ping(out, int(0.11 * RATE), 1150, 0.012, 0.25, bend=0.4)
    return finish(room(out, 0.7, 0.18), -12)


def thach_sung():
    """Thạch sùng tặc lưỡi: một tràng thưa dần."""
    rng = random.Random("thach_sung")
    count = int(1.6 * RATE)
    out = [0.0] * count
    snap = biquad(white(count, rng), "band", 2400, 2.0)
    at, gap = 0.02, 0.13
    for n in range(7):
        gain = 1.0 - 0.09 * n
        burst(out, int(at * RATE), snap, 0.006, 0.2 * gain)
        ping(out, int(at * RATE), rng.uniform(1900, 2100), 0.009, 0.5 * gain)
        at, gap = at + gap, gap * 1.09
    return finish(out, -14)


def ton_long():
    """Tấm tôn lỏng trên rào công trường bị gió đập hai ba cái."""
    rng = random.Random("ton")
    count = int(2.6 * RATE)
    out = [0.0] * count
    rattle = biquad(white(count, rng), "band", 1500, 0.8)
    for at, gain in ((0.05, 1.0), (0.34, 0.5), (0.52, 0.3)):
        start = int(at * RATE)
        for freq, decay, part in ((173, 0.20, 0.7), (419, 0.16, 0.5), (931, 0.11, 0.3), (1667, 0.07, 0.2)):
            ping(out, start, freq * rng.uniform(0.98, 1.02), decay, part * gain, bend=-0.02)
        burst(out, start, rattle, 0.050, 0.2 * gain)
    return finish(out, -12)


LOOPS |= {"tivi_lap": tivi_lap, "mai_lap": mai_lap, "de_lap": de_lap, "tu_lanh_lap": tu_lanh_lap,
          "noi_lap": noi_lap}
SHOTS |= {"xe_may_qua": xe_may_qua, "giot_nuoc": giot_nuoc, "thach_sung": thach_sung, "ton_long": ton_long}


def thang_may():
    """Mô tơ và tiếng bánh dẫn, khép vòng sau một giây."""
    out = [sum(g * math.cos(TAU * f * i / RATE + 0.18 * math.sin(TAU * 3 * i / RATE))
               for f, g in ((68, 1), (136, 0.52), (204, 0.25), (413, 0.10), (891, 0.04)))
           for i in range(RATE)]
    return finish(out, -9, loop=True)


def keng():
    out = [0.0] * RATE
    for freq, gain in ((815, 1), (820, 0.42), (2120, 0.34), (3560, 0.18)):
        ping(out, 0, freq, 0.19, gain)
    return finish(out, -6)


LOOPS["thang_may"] = thang_may
SHOTS["keng"] = keng


def knock(reply=""):
    """Ba nhịp gỗ, rồi mới tới tiếng đáp nhỏ hơn."""
    out = [0.0] * (3 * RATE)
    rng = random.Random("go")
    for t, gain in ((0.04, 1), (0.29, 0.87), (0.56, 0.96), (1.37, 0.42), (1.66, 0.35)):
        if t > 1 and reply != "go":
            break
        at = int(t * RATE)
        for freq, weight in ((122, 1), (235, 0.78), (413, 0.46), (910, 0.24)):
            ping(out, at, freq * rng.uniform(0.98, 1.02), 0.065, gain * weight, bend=-0.04)
        burst(out, at, biquad(white(RATE // 5, rng), "band", 1850), 0.015, gain)
    if reply == "dep":
        rng = random.Random("dep")
        for t, gain in ((1.05, 1.5), (1.55, 1.1), (2.13, 0.8)):
            noise = biquad(white(RATE // 3, rng), "low", 1200)
            burst(out, int(t * RATE), noise, 0.07, gain, attack=0.025)
    if reply == "tivi":
        for i, sample in enumerate(tivi_lap(2.0)):
            out[i + RATE] += 6 * sample * min(1, i / (0.15 * RATE), 2 - i / RATE)
    return finish(room(out, 0.15), -3.02)


SHOTS |= {"go_cua": knock, "go_dep": lambda: knock("dep"), "go_tivi": lambda: knock("tivi"),
          "go_dap": lambda: knock("go")}


def chan_tran():
    """Gan bàn chân đập nhẹ rồi miết trên gạch."""
    rng = random.Random("chan_tran")
    out = [0.0] * RATE * 2
    for i in range(6):
        at, gain = int((0.08 + 0.245 * i) * RATE), 0.74 ** i
        ping(out, at, rng.uniform(93, 118), 0.044, gain)
        burst(out, at + 390, biquad(white(RATE // 4, rng), "low", 1850), 0.057, gain, attack=0.009)
    return finish(room(out, 0.18), -16)


SHOTS["chan_tran"] = chan_tran


def buoc_tran():
    """Một bước rời, gót nện trước mũi chân."""
    rng = random.Random("duoi")
    out = [0.0] * int(.16 * RATE)
    for at, gain in ((44, 1), (1900, .56)):
        ping(out, at, 108, .023, gain, bend=-.15)
        ping(out, at, 245, .018, gain * .45)
        burst(out, at, biquad(white(len(out), rng), "low", 2300), .016, gain)
    return finish(out, -2)


def hoi(rit=False):
    rng = random.Random("hoi")
    count = RATE * (3 if rit else 6)
    air = biquad(white(count, rng), "band", 340 if rit else 740, 1.8)
    return finish([s * math.sin(math.pi * i / count * (1 if rit else 7)) ** 2
                   for i, s in enumerate(air)], -12)


def cua_sap():
    rng = random.Random("sap")
    out = [0.0] * RATE
    for at, gain in ((100, 1), (2400, .45)):
        for freq in (76, 136, 290):
            ping(out, at, freq, .075, gain)
        burst(out, at, biquad(white(RATE, rng), "low", 3200), .032, 2 * gain)
    return finish(room(out, .35), -3.1)


SHOTS |= {"buoc_tran": buoc_tran, "hoi_tho": hoi, "rit": lambda: hoi(True), "cua_sap": cua_sap}


def thet_dap():
    # Trộn trước để cả cú đập và giọng vỡ cùng chịu một trần.
    rng = random.Random(340)
    count = int(.8 * RATE)
    noise = biquad(white(count, rng), "band", 2350, 1.4)
    out, phase = [], 0
    for i, s in enumerate(noise):
        t = i / RATE
        phase += TAU * (410 + 310 * math.sin(4*t) + 39 * math.sin(97*t)) / RATE
        voice = math.sin(phase) + .5 * math.sin(phase * 3.02) + .35 * math.sin(phase * .5)
        out.append(math.tanh(2 * voice + s) * min(1, t * 40) * (1 - t))
    ping(out, 0, 68, .17, 2.4)
    burst(out, 0, biquad(white(count, rng), "low", 3100), .064, 5)
    for i in range(1100):
        out[-1-i] *= max(0, i - 220) / 880
    return finish(out, -3.02)


def go_kinh():
    out = [0.] * (RATE * 3)
    for t in (.35, 1.18, 2.14):
        for freq, gain in ((280, 1), (891, .55), (2130, .21)):
            ping(out, int(t * RATE), freq, .064, gain)
    return finish(out, -6)


SHOTS.update(thet_dap=thet_dap, go_kinh=go_kinh)

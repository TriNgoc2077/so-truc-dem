"""Vẽ bề mặt lặp được, chỉ bằng thư viện chuẩn.

Mỗi bề mặt trả về các lớp phẳng n*n: màu (r, g, b từ 0 đến 1, sRGB), độ cao (mm)
và độ nhám. Mọi lớp đều tuần hoàn theo cả hai chiều. Số ngẫu nhiên lấy theo tên
lớp, không theo n, nên bản nhỏ trông giống bản lớn thu lại.
"""
import math
import random
import struct
import zlib
from itertools import chain

SIZE = 1024
# Bề ngang thật của một ô lặp, mét. File .tres dùng nghịch đảo của số này.
METRES = {"gach_bong": 1.6, "tuong_voi": 2.5, "xi_mang": 2.5, "sat_son": 0.8, "go_cua": 1.2}


# --- PNG ---------------------------------------------------------------------

def png(width, height, channels, data):
    """8 bit. Mọi hàng dùng bộ lọc Up để đọc lại một cột mà không phải giải cả ảnh."""
    kind = {1: 0, 3: 2, 4: 6}[channels]
    stride = width * channels
    raw = bytearray()
    before = bytes(stride)
    for start in range(0, height * stride, stride):
        row = data[start:start + stride]
        raw.append(2)
        raw += bytes([(a - b) & 255 for a, b in zip(row, before)])
        before = row

    def chunk(name, body):
        return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
    head = struct.pack(">IIBBBBB", width, height, 8, kind, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


# --- Nhiễu và phép tính trên lớp ----------------------------------------------

def spline(n, cells):
    """Với mỗi điểm: bốn ô lưới quanh nó và trọng số B-spline bậc ba."""
    out = []
    for i in range(n):
        at = (i + 0.5) * cells / n
        k = math.floor(at)
        t = at - k
        s = 1 - t
        out.append(((k - 1) % cells, k % cells, (k + 1) % cells, (k + 2) % cells,
                    s * s * s / 6, (3 * t * t * t - 6 * t * t + 4) / 6,
                    (3 * s * s * s - 6 * s * s + 4) / 6, t * t * t / 6))
    return out


def noise(n, cells_x, cells_y, seed):
    """Nhiễu mượt tuần hoàn, trung bình 0, độ lệch chuẩn gần 1."""
    rng = random.Random(seed)
    grid = [rng.gauss(0, 1) for _ in range(cells_x * cells_y)]
    mean = sum(grid) / len(grid)
    spread = math.sqrt(sum((g - mean) ** 2 for g in grid) / len(grid)) or 1.0
    # B-spline làm phẳng bớt; 0.479 là phần độ lệch chuẩn còn lại
    grid = [(g - mean) / spread / 0.479 for g in grid]
    rows = [grid[i * cells_x:(i + 1) * cells_x] for i in range(cells_y)]
    across = spline(n, cells_x)
    out = []
    for a, b, c, d, wa, wb, wc, wd in spline(n, cells_y):
        r = [p * wa + q * wb + s * wc + t * wd
             for p, q, s, t in zip(rows[a], rows[b], rows[c], rows[d])]
        out += [r[i] * p + r[j] * q + r[k] * s + r[m] * t for i, j, k, m, p, q, s, t in across]
    return out


def fbm(n, cells, octaves, seed, gain=0.5, tall=1):
    """Nhiều tầng nhiễu. tall > 1: vệt kéo dài theo chiều dọc ảnh."""
    total = [0.0] * (n * n)
    power = 0.0
    amp = 1.0
    for octave in range(octaves):
        across = cells << octave
        if across <= n // 2:
            layer = noise(n, across, max(1, across // tall), f"{seed}/{octave}")
            total = [t + amp * v for t, v in zip(total, layer)]
        power += amp * amp
        amp *= gain
    scale = 1 / math.sqrt(power)
    return [t * scale for t in total]


def grain(n, seed):
    """Nhiễu trắng từng điểm, từ -1 đến 1."""
    rnd = random.Random(seed).random
    return [2 * rnd() - 1 for _ in range(n * n)]


def step(low, high, field):
    """smoothstep cho cả lớp; low > high thì đảo chiều."""
    k = 1 / (high - low)
    out = []
    for v in field:
        t = (v - low) * k
        out.append(0.0 if t <= 0 else 1.0 if t >= 1 else t * t * (3 - 2 * t))
    return out


def transpose(field, n):
    return list(chain.from_iterable(zip(*[field[i:i + n] for i in range(0, n * n, n)])))


def blur(field, n, radius):
    """Làm nhòe tròn trịa: hai lượt trung bình trượt mỗi chiều."""
    r = max(1, round(radius * n / SIZE))
    width = 2 * r + 1
    for _ in range(2):
        for _ in range(2):
            out = []
            for start in range(0, n * n, n):
                row = field[start:start + n]
                total = sum(row[i % n] for i in range(-r, r + 1))
                for i in range(n):
                    out.append(total / width)
                    total += row[(i + r + 1) % n] - row[i - r]
            field = transpose(out, n)
    return field


def cracks(n, seed, count, length, wander=0.10, branch=0.004):
    """Vết nứt mảnh: đường đi ngẫu nhiên trên mặt cuộn, có nhánh, nhỏ dần về hai đầu."""
    rng = random.Random(seed)
    field = [0.0] * (n * n)
    todo = [(rng.random() * n, rng.random() * n, rng.uniform(0, 2 * math.pi),
             rng.uniform(0.4, 1) * length, 1.0) for _ in range(count)]
    scale = SIZE / n                     # bản nhỏ bước dài hơn theo tỉ lệ thật
    while todo:
        x, y, angle, reach, strength = todo.pop()
        steps = max(2, int(reach * n))
        turn = drift = 0.0
        heading = angle
        for i in range(steps):
            # giữ hướng chung, chỉ gãy khúc quanh hướng đó
            turn = 0.93 * turn + rng.gauss(0, wander)
            drift += rng.gauss(0, 0.012)
            angle = heading + drift + turn
            x += math.cos(angle)
            y += math.sin(angle)
            fade = strength * min(1.0, 4 * min(i, steps - i) / steps)
            ix, iy = math.floor(x), math.floor(y)
            fx, fy = x - ix, y - iy
            for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)),
                              (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
                at = (iy + dy) % n * n + (ix + dx) % n
                field[at] = max(field[at], min(1.0, 1.5 * w * fade))
            if strength > 0.4 and rng.random() < branch * scale:
                todo.append((x, y, angle + rng.choice((-1, 1)) * rng.uniform(0.5, 1.1),
                             reach * rng.uniform(0.2, 0.5), strength * 0.7))
    return field


def normal_map(height, n, metres):
    """Độ cao (mm) -> ảnh normal kiểu OpenGL: đỏ sang phải, lục lên trên."""
    k = 1 / (2 * metres * 1000 / n)
    out = bytearray()
    for y in range(n):
        above = height[(y - 1) % n * n:(y - 1) % n * n + n]
        below = height[(y + 1) % n * n:(y + 1) % n * n + n]
        row = height[y * n:y * n + n]
        for left, right, up, down in zip(row[-1:] + row[:-1], row[1:] + row[:1], above, below):
            nx, ny = (left - right) * k, (down - up) * k
            inv = 127.5 / math.sqrt(nx * nx + ny * ny + 1)
            out += bytes((int(nx * inv + 128), int(ny * inv + 128), int(inv + 128)))
    return bytes(out)


def to_bytes(*fields):
    """Các lớp 0..1 -> byte xen kẽ từng kênh."""
    out = bytearray(len(fields) * len(fields[0]))
    for i, field in enumerate(fields):
        out[i::len(fields)] = bytes([0 if v <= 0 else 255 if v >= 1 else int(v * 255 + 0.5)
                                     for v in field])
    return bytes(out)


def rgb(text):
    return tuple(int(text[i:i + 2], 16) / 255 for i in (0, 2, 4))


# --- Gạch bông -----------------------------------------------------------------

TILES = 8                               # viên mỗi chiều, 20 cm một viên
CREAM, SLATE, BRICK, INK = rgb("b9a884"), rgb("5a6d75"), rgb("7c3f30"), rgb("3a3f42")


def tile_colour(a, b):
    """Màu một viên tại (a, b), 0..1 tính từ góc có bông hoa.

    Viên đối xứng qua đường chéo. Bốn viên xoay quanh một góc ghép thành bông hoa
    tám cánh trong vòng tròn; bốn góc đối diện ghép thành ngôi sao.
    """
    r = math.hypot(a, b)
    turn = math.atan2(b, a)
    # vòng tròn quanh hoa
    if 0.70 < r < 0.80:
        return INK if r < 0.715 or r > 0.785 else BRICK
    if r < 0.70:
        if r < 0.10:
            return CREAM
        if r < 0.17:
            return BRICK
        # tám cánh hình thoi cong: bốn cánh dọc trục, bốn cánh chéo
        for centre, tip, fat, colour in ((0, 0.64, 0.105, SLATE), (math.pi / 2, 0.64, 0.105, SLATE),
                                         (math.pi / 4, 0.64, 0.105, BRICK)):
            along = r * math.cos(turn - centre)
            side = abs(r * math.sin(turn - centre))
            if 0.17 < along < tip:
                s = (along - 0.17) / (tip - 0.17)
                half = fat * math.sin(math.pi * s ** 0.8)
                if side < half - 0.014:
                    return CREAM if side < 0.010 and 0.25 < s < 0.75 else colour
                if side < half:
                    return INK
        return CREAM
    # ngôi sao tám cánh ở góc đối diện
    p, q = 1 - a, 1 - b
    star = min(max(p, q), (p + q) / math.sqrt(2))
    square, diamond = max(p, q), (p + q) / math.sqrt(2)
    if star < 0.34:
        if max(square, diamond) < 0.13:
            return CREAM
        if max(square, diamond) < 0.21:
            return BRICK
        return INK if star > 0.325 else SLATE
    # nêm ở hai góc còn lại
    for u, v in ((1 - a, b), (a, 1 - b)):
        d = abs(u) + abs(v)
        if d < 0.13:
            return BRICK
        if d < 0.17:
            return INK
    return CREAM


def gach_bong(n):
    side = n // TILES
    sub = 4 if side >= 64 else 6
    face = []                           # một viên, đã khử răng cưa
    for y in range(side):
        for x in range(side):
            total = [0.0, 0.0, 0.0]
            for j in range(sub):
                for i in range(sub):
                    c = tile_colour((x + (i + 0.5) / sub) / side, (y + (j + 0.5) / sub) / side)
                    for k in range(3):
                        total[k] += c[k]
            face.append(tuple(t / sub / sub for t in total))

    rng = random.Random("gach/vien")
    tint = [(1 + rng.gauss(0, 0.045), rng.gauss(0, 0.010), rng.gauss(0, 0.05),
             rng.gauss(0, 2.2), rng.gauss(0, 2.2), rng.random()) for _ in range(TILES * TILES)]
    worn = step(-0.8, 0.9, fbm(n, 4, 5, "gach/mon", gain=0.6))
    dirt = fbm(n, 5, 6, "gach/ban", gain=0.6)
    mottle = fbm(n, 24, 4, "gach/dom", gain=0.7)
    ragged = fbm(n, 40, 4, "gach/me", gain=0.7)
    chip = fbm(n, 44, 3, "gach/vo")
    speck = grain(n, "gach/hat")
    crack = cracks(n, "gach/nut", 6, 0.13, wander=0.05, branch=0)

    red, green, blue, height, rough = [], [], [], [], []
    mm = 200 / side                     # một điểm ảnh rộng bao nhiêu mm
    i = 0
    for y in range(n):
        ty, py = divmod(y, side)
        ey = min(py + 0.5, side - py - 0.5) * mm
        for x in range(n):
            tx, px = divmod(x, side)
            ex = min(px + 0.5, side - px - 0.5) * mm
            light, warm, gloss, tilt_x, tilt_y, old = tint[ty * TILES + tx]
            # viên chẵn lẻ quay mặt để hoa chụm vào góc chung
            fx = px if tx % 2 == 0 else side - 1 - px
            fy = py if ty % 2 == 0 else side - 1 - py
            c = face[fy * side + fx]

            edge = min(ex, ey) + 0.35 * ragged[i]
            corner = math.hypot(ex, ey)
            grout = 1 - min(1.0, max(0.0, (edge - 0.9) / 0.9))
            # mẻ: chỉ ở sát mép, nhiều hơn ở góc viên
            bite = chip[i] * 2.4 + 0.8 * ragged[i] - 4.0 - (edge - 1.0) * 0.42 + 2.2 / (1 + corner / 6)
            bite = 0.0 if bite <= 0 else min(1.0, bite * 1.4)
            w = worn[i] * (0.75 + 0.5 * old)
            w = min(1.0, w)
            grime = max(0.0, 0.10 + 0.055 * dirt[i] + 0.28 * math.exp(-edge / 7)) * (1.15 - 0.6 * w)

            shade = light * (1 + 0.035 * mottle[i] + 0.018 * speck[i])
            fade = 0.10 + 0.20 * w      # màu bạc dần về xám kem ở chỗ mòn
            r = (c[0] * (1 - fade) + 0.60 * fade) * shade + warm
            g = (c[1] * (1 - fade) + 0.565 * fade) * shade
            b = (c[2] * (1 - fade) + 0.49 * fade) * shade - warm
            if bite:
                tone = 0.47 + 0.05 * mottle[i] + 0.05 * speck[i]
                r += (tone * 1.02 - r) * bite
                g += (tone * 0.97 - g) * bite
                b += (tone * 0.88 - b) * bite
            k = 1 - grime
            r, g, b = r * k + 0.13 * grime, g * k + 0.105 * grime, b * k + 0.075 * grime
            line = max(grout, 0.75 * crack[i])
            if line:
                tone = 0.24 + 0.03 * dirt[i]
                r += (tone * 1.05 - r) * line
                g += (tone * 0.96 - g) * line
                b += (tone * 0.84 - b) * line
            red.append(r)
            green.append(g)
            blue.append(b)

            # mặt viên hơi nghiêng mỗi viên một kiểu nên vệt đèn gãy ở từng mạch
            z = (tilt_x * (px / side - 0.5) + tilt_y * (py / side - 0.5)
                 + 0.07 * mottle[i] * (1 - 0.4 * w) - 0.35 * math.exp(-edge / 1.6))
            height.append(z - 0.9 * grout - 0.8 * bite - 0.5 * crack[i])
            rough.append(max(0.18, line * 0.92, bite * 0.9,
                             0.56 - 0.36 * w + 0.03 * mottle[i] + gloss + 0.55 * grime))
            i += 1
    return red, green, blue, height, rough


# --- Vôi tường -------------------------------------------------------------------

def tuong_voi(n):
    """Vôi vàng bạc màu quét trên lớp vôi xanh cũ, chỗ tróc lộ vữa, ố và nứt chân chim."""
    trowel = fbm(n, 9, 4, "voi/bay", gain=0.5)
    fine = fbm(n, 60, 4, "voi/min", gain=0.75)
    sweep_x = transpose(noise(n, 90, 6, "voi/choi_x"), n)      # vệt chổi ngang
    sweep_y = noise(n, 110, 7, "voi/choi_y")                   # và dọc
    tone = fbm(n, 11, 5, "voi/mau", gain=0.7)
    peel = [a + 0.15 * b for a, b in zip(fbm(n, 23, 5, "voi/troc", gain=0.68), fine)]
    bare = [0.5 * a + b for a, b in zip(peel, fbm(n, 31, 4, "voi/vua", gain=0.62))]
    tide = fbm(n, 12, 5, "voi/nuoc", gain=0.55)
    mould = fbm(n, 34, 4, "voi/moc", gain=0.75)
    speck = grain(n, "voi/hat")
    crack = cracks(n, "voi/nut", 18, 0.22, wander=0.13, branch=0.010)
    old = step(1.60, 1.74, peel)                               # lộ vôi xanh
    plaster = step(2.02, 2.16, bare)                            # lộ vữa
    halo = blur(old, n, 5)
    wet = step(0.5, 1.9, tide)
    # viền nước khô: đậm nhất ngay ở mép vệt ố
    rim = [math.exp(-((t - 0.62) / 0.075) ** 2) for t in tide]

    yellow, pale, teal, grey = rgb("b89f63"), rgb("c4b48a"), rgb("7d9389"), rgb("958a74")
    red, green, blue, height, rough = [], [], [], [], []
    for i in range(n * n):
        t = min(1.0, max(0.0, 0.5 + 0.22 * tone[i] + 0.09 * sweep_x[i] + 0.09 * sweep_y[i]))
        o, p = old[i], plaster[i]
        r, g, b = (y + (q - y) * t for y, q in zip(yellow, pale))
        k = o * (0.74 - 0.10 * fine[i])
        r, g, b = r + (teal[0] - r) * k, g + (teal[1] - g) * k, b + (teal[2] - b) * k
        r, g, b = r + (grey[0] - r) * p, g + (grey[1] - g) * p, b + (grey[2] - b) * p
        # bụi bám ngay dưới mép vôi tróc
        lip = max(0.0, halo[i] - o) * 0.5
        shade = (1 + 0.022 * fine[i] + 0.022 * speck[i] + 0.03 * trowel[i]) * (1 - lip)
        w = wet[i]
        r *= shade * (1 - 0.13 * w - 0.05 * rim[i])
        g *= shade * (1 - 0.17 * w - 0.07 * rim[i])
        b *= shade * (1 - 0.21 * w - 0.10 * rim[i])
        m = max(0.0, mould[i] - 1.6) * (0.10 + 0.32 * w)
        m = min(0.55, m) + 0.45 * crack[i]
        k = 1 - m
        red.append(r * k + 0.15 * m)
        green.append(g * k + 0.14 * m)
        blue.append(b * k + 0.11 * m)
        height.append(1.7 * trowel[i] + 0.11 * fine[i] + 0.10 * (sweep_x[i] + sweep_y[i])
                      - 1.0 * o - 2.0 * p + 0.25 * p * fine[i] - 1.4 * crack[i])
        rough.append(0.86 + 0.03 * fine[i] + 0.06 * p - 0.10 * w - 0.05 * o)
    return red, green, blue, height, rough


# --- Xi măng ---------------------------------------------------------------------

def xi_mang(n):
    """Xi măng láng cũ: loang nước, hạt cát, rỗ, nứt chân tóc, chỗ bị giày mài nhẵn."""
    cloud = fbm(n, 12, 5, "xi/may", gain=0.75)
    patch = fbm(n, 15, 5, "xi/loang", gain=0.6)
    fine = fbm(n, 90, 3, "xi/min", gain=0.8)
    pebble = noise(n, min(300, n // 2), min(300, n // 2), "xi/soi")
    pit = noise(n, min(230, n // 2), min(230, n // 2), "xi/ro")
    smooth = step(-0.6, 1.1, fbm(n, 3, 4, "xi/mon"))
    speck = grain(n, "xi/hat")
    crack = cracks(n, "xi/nut", 7, 0.26, wander=0.12, branch=0.004)
    trowel = transpose(fbm(n, 10, 3, "xi/bay", tall=5), n)
    seep = blur(crack, n, 9)
    rim = [math.exp(-((p - 0.7) / 0.09) ** 2) for p in patch]
    damp = step(0.55, 1.1, patch)

    red, green, blue, height, rough = [], [], [], [], []
    for i in range(n * n):
        s = smooth[i]
        stone = max(0.0, pebble[i] - 1.1) * (0.45 + 0.55 * s)   # đá mạt lộ ra ở chỗ mòn
        hole = min(1.0, max(0.0, pit[i] - 2.55) * 2.0)
        v = 0.41 + 0.030 * cloud[i] + 0.014 * trowel[i] + 0.016 * fine[i] + 0.020 * speck[i]
        v += 0.035 * s + 0.045 * stone
        v *= 1 - 0.12 * damp[i] - 0.06 * rim[i] - min(0.22, 1.1 * seep[i])
        warm = 0.016 + 0.006 * cloud[i] + 0.012 * rim[i]
        dark = max(0.5 * crack[i], 0.42 * hole)
        k = 1 - dark
        red.append((v + warm) * k + 0.10 * dark)
        green.append(v * k + 0.095 * dark)
        blue.append((v - 0.9 * warm - 0.004) * k + 0.085 * dark)
        height.append(0.80 * cloud[i] + 0.40 * trowel[i] + 0.085 * fine[i] * (1.3 - s)
                      + 0.20 * stone - 1.6 * hole - 1.6 * crack[i])
        rough.append(max(0.9 * dark, 0.84 - 0.25 * s + 0.04 * fine[i] - 0.10 * damp[i]))
    return red, green, blue, height, rough


# --- Sắt sơn ---------------------------------------------------------------------

def sat_son(n):
    """Sơn dầu xanh nhiều lớp, tróc thành mảng nhỏ lộ gỉ, gỉ loang quanh mép."""
    lumpy = fbm(n, 26, 3, "sat/day", gain=0.45)                # sơn quét tay không đều
    tone = fbm(n, 5, 5, "sat/mau", gain=0.6)
    fine = fbm(n, 70, 3, "sat/min", gain=0.75)
    chip = fbm(n, 34, 5, "sat/troc", gain=0.62)
    rust = fbm(n, 30, 5, "sat/gi", gain=0.8)
    speck = grain(n, "sat/hat")
    bare = step(1.36, 1.44, chip)
    under = step(1.24, 1.30, chip)                             # lớp sơn lót nhạt quanh mép
    halo = blur(bare, n, 11)
    scuff = step(0.9, 2.2, fbm(n, 12, 5, "sat/xuoc", gain=0.7))

    paint, light, primer = rgb("30574a"), rgb("587668"), rgb("8a8f78")
    dark_rust, red_rust, orange = rgb("33211a"), rgb("5f3622"), rgb("86502c")
    red, green, blue, height, rough = [], [], [], [], []
    for i in range(n * n):
        t = min(1.0, max(0.0, 0.30 + 0.20 * tone[i] + 0.5 * scuff[i]))
        q = 0.5 + 0.32 * rust[i]
        q = 0.0 if q < 0 else 1.0 if q > 1 else q
        low, high, u = (dark_rust, red_rust, 2 * q) if q < 0.5 else (red_rust, orange, 2 * q - 1)
        o, e = bare[i], under[i] - bare[i]
        stain = min(0.55, max(0.0, halo[i] * 1.5 * (1 + 0.3 * rust[i])))
        shade = 1 + 0.03 * fine[i] + 0.018 * speck[i]
        gritty = 1 + 0.09 * fine[i] + 0.07 * speck[i]
        c = []
        for k in range(3):
            v = paint[k] + (light[k] - paint[k]) * t
            v += (red_rust[k] - v) * stain
            v += (primer[k] - v) * 0.7 * e
            v *= shade
            c.append(v + ((low[k] + (high[k] - low[k]) * u) * gritty - v) * o)
        red.append(c[0])
        green.append(c[1])
        blue.append(c[2])
        height.append(0.26 * lumpy[i] * (1 - o) - 0.42 * o - 0.12 * e
                      + o * (0.10 * rust[i] + 0.04 * speck[i]))
        rough.append((0.34 + 0.05 * tone[i] + 0.03 * fine[i] + 0.22 * scuff[i] + 0.45 * stain) * (1 - o)
                     + (0.88 + 0.03 * rust[i]) * o)
    return red, green, blue, height, rough


# --- Gỗ cửa ----------------------------------------------------------------------

PLANKS = 8                              # tấm mỗi ô lặp, 15 cm một tấm


def go_cua(n):
    """Ván dọc sơn nâu cũ: vân gỗ nổi qua lớp sơn, mép ván và sống vân mòn lộ gỗ.

    Vật liệu kéo ảnh dài gấp đôi theo chiều đứng, nên vân ở đây chỉ dài một nửa.
    """
    wide = n // PLANKS
    warp = fbm(n, 6, 3, "go/uon", tall=3)
    streak = fbm(n, 64, 4, "go/soi", gain=0.95, tall=24)
    pore = noise(n, n // 3, max(2, n // 48), "go/tho")
    wear = fbm(n, 5, 6, "go/mon", gain=0.66, tall=2)
    flake = fbm(n, 28, 5, "go/troc", gain=0.7, tall=3)
    speck = grain(n, "go/hat")
    rng = random.Random("go/tam")
    planks = [(rng.random() * 50, 1 + rng.gauss(0, 0.06), rng.gauss(0, 0.22),
               rng.uniform(5, 9), rng.gauss(0, 0.5)) for _ in range(PLANKS)]

    paint, faded, wood, pale = rgb("4d2e21"), rgb("70493a"), rgb("6f5641"), rgb("9c8262")
    mm = 150 / wide
    red, green, blue, height, rough = [], [], [], [], []
    i = 0
    for y in range(n):
        for x in range(n):
            tab, px = divmod(x, wide)
            shift, light, more, rings, tilt = planks[tab]
            across = px / wide - 0.5
            edge = min(px + 0.5, wide - px - 0.5) * mm
            # vân: các đường gần song song, uốn theo nhiễu nên thành hình ngọn lửa
            wave = math.sin(2 * math.pi * (rings * across + 0.55 * warp[i] + shift))
            ridge = 0.55 * wave + 0.45 * streak[i]
            groove = max(0.0, 1 - edge / 2.6)
            rim = math.exp(-((edge - 4.5) / 3.5) ** 2)
            bare = 0.62 * wear[i] + 0.72 * flake[i] + 0.42 * ridge + 1.25 * rim + more - 1.62
            bare = 0.0 if bare <= 0 else 1.0 if bare >= 0.4 else bare / 0.4
            old = min(1.0, max(0.0, 0.42 + 0.22 * wear[i] + 0.13 * ridge))
            hole = max(0.0, pore[i] - 1.1) * 0.14
            u = min(1.0, max(0.0, 0.45 + 0.28 * ridge))
            shade = light * (1 + 0.075 * streak[i] + 0.025 * speck[i]) * (1 - hole) * (1 - 0.86 * groove)
            c = [((p + (f - p) * old) * (1 - bare) + (w + (l - w) * u) * bare) * shade
                 for p, f, w, l in zip(paint, faded, wood, pale)]
            red.append(c[0])
            green.append(c[1])
            blue.append(c[2])
            height.append(0.16 * ridge + 0.05 * streak[i] - 0.10 * bare - 2.6 * groove * groove
                          - 0.5 * hole + tilt * across + 0.35 * warp[i])
            rough.append(0.47 + 0.05 * wear[i] - 0.03 * ridge + 0.33 * bare + 0.4 * groove + hole)
            i += 1
    return red, green, blue, height, rough


# --- Vết loang lớn ----------------------------------------------------------------

MAX_STAIN = 0.46


def loang(n):
    """Lớp ố lớn phủ lên các bề mặt ở tỉ lệ khác, để mắt không thấy ô lặp.

    Trả về (r, g, b, a). Độ đục thấp: lớp chi tiết của Godot kéo phẳng normal đúng
    bằng độ đục này.
    """
    big = fbm(n, 4, 7, "loang/lon", gain=0.62)
    small = fbm(n, 8, 5, "loang/nho", gain=0.6)
    hue = fbm(n, 4, 3, "loang/mau")
    red, green, blue, alpha = [], [], [], []
    for a, b, h in zip(big, small, hue):
        h = min(1.0, max(0.0, 0.5 + 0.3 * h))
        red.append(0.20 + 0.10 * h)
        green.append(0.19 + 0.05 * h)
        blue.append(0.17 - 0.01 * h)
        v = 0.42 + 0.24 * a + 0.12 * b + 0.10 * math.exp(-((a - 0.5) / 0.10) ** 2)
        v = min(1.0, max(0.0, v))
        alpha.append(MAX_STAIN * v * v * (3 - 2 * v))
    return red, green, blue, alpha


# --- Bóng giả dưới đồ không bake ----------------------------------------------------

def bong_gia(n):
    """Vệt tối mềm: đậm đều ở giữa, tan hết trước khi chạm mép ảnh. Trả về (r, g, b, a)."""
    alpha = []
    for y in range(n):
        for x in range(n):
            u, v = abs(2 * (x + 0.5) / n - 1), abs(2 * (y + 0.5) / n - 1)
            far = (u ** 2.6 + v ** 2.6) ** (1 / 2.6)        # hơi vuông, hợp cả ghế lẫn dép
            t = min(1.0, max(0.0, (0.97 - far) / 0.62))
            alpha.append(t * t * (3 - 2 * t))
    black = [0.0] * (n * n)
    return black, black, black, alpha

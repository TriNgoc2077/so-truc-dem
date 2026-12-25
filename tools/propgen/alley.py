"""Đồ của con hẻm: các dãy mặt tiền, mặt trước chung cư, cột đèn, dây điện, xe hủ tiếu, rào công trường.

Mặt tiền gộp bốn căn thành một lưới, màu nằm ở đỉnh, nên cả hẻm chỉ tốn vài lượt vẽ mỗi dãy.
Chữ trên biển là Label3D, đặt ở tools/levelgen/outside.py.
"""
import math
import random

from .common import GO_MOC, INOX, NHUA_DO, SAT_DEN, SU, THEP, TON, Joiner, rust
from .houses import row
from .mesh import Material, Mesh, ball, box, cross, curve, drape, lathe, relax, rod, sub, tube, unit
from .street import slab

SON = Material("son_nha", "ffffff", 0.62)                       # màu thật nằm ở đỉnh
CHOP = Material("canh_chop", "ffffff", 0.6, image="van_go")
MAI_TON = Material("mai_ton", "8f9692", 0.42, 0.45)
SANG = Material("cua_sang", "ffd9a0", 0.9, glow="ffb45c", power=1.0)
SANG_LANH = Material("cua_sang_lanh", "d9f0e2", 0.9, glow="bfeed2", power=0.8)
BONG = Material("bong_tron", "fff0c8", 0.4, glow="ffcf86", power=6.0)
BE_TONG = Material("be_tong", "8b8880", 0.9)


def tone(text):
    """Màu sRGB "rrggbb" thành tuyến tính, để nhân vào màu đỉnh."""
    values = [int(text[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values)


def dyed(shape, text, dark=1.0):
    colour = tuple(c * dark for c in tone(text))
    return shape.paint(lambda p: colour)


def aged(shape, text, seed, floor=0.0):
    """Sơn màu `text` có chỗ gỉ, chỗ bạc."""
    colour, old = tone(text), rust(seed, floor)
    return shape.paint(lambda p: tuple(a * b for a, b in zip(colour, old(p))))


def striped(shape, wide, colours):
    """Sọc dọc theo x, mỗi tam giác một màu nên mép sọc không nhoè."""
    tones, corners = [tone(c) for c in colours], shape.corners
    shape.corners = [(p, uv, tones[int(sum(c[0][0] for c in corners[k // 3 * 3:k // 3 * 3 + 3]) / 3 // wide)
                                   % len(tones)]) for k, (p, uv, _) in enumerate(corners)]
    return shape


class Front:
    """Các mảnh gắn lên một mặt tường z = 0."""

    def __init__(self, seed, slat=0.16):
        self.slat = slat                                # khoảng cách hai nan chớp
        self.out, self.rng = Mesh(), random.Random(seed)

    def add(self, material, *shapes):
        self.out.add("than", material, *shapes)

    def paint(self, x, y, z, text, bevel=0.0, dark=1.0):
        shape = box(x, y, z, bevel)
        if z[0] == 0:                                   # mặt lưng áp tường, không bao giờ thấy
            c = shape.corners
            shape.corners = [c[k + n] for k in range(0, len(c), 3) if any(c[k + m][0][2] > 1e-9 for m in range(3))
                             for n in range(3)]
        self.add(SON, dyed(shape, text, dark))

    def glow(self, x, y, cold=False):
        """Ô kính sáng, lưới riêng để không bị bake (levelgen/pieces.gi_mode)."""
        self.out.add("sang", SANG_LANH if cold else SANG, box(x, y, (0.004, 0.020)))

    def leaf(self, x0, x1, y0, y1, colour, swing=0.0, hinge=None):
        """Một cánh chớp; `swing` độ mở quanh bản lề."""
        parts, t = [], 0.045
        for a, b in ((x0, x0 + t), (x1 - t, x1)):
            parts.append(box((a, b), (y0, y1), (0, 0.032)))
        middle = (y0 + y1) / 2
        for a, b in ((y0, y0 + t), (middle - t / 2, middle + t / 2), (y1 - t, y1)):
            parts.append(box((x0 + t, x1 - t), (a, b), (0.002, 0.030)))
        for low, high in ((y0 + t, middle - t / 2), (middle + t / 2, y1 - t)):
            count = max(3, round((high - low) / self.slat))
            for k in range(count):
                y = low + (high - low) * (k + 0.5) / count
                parts.append(box((x0 + t, x1 - t), (-0.42 * self.slat, 0.42 * self.slat), (-0.004, 0.004)).turn("x", 20)
                             .move(0, y, 0.016))
        at = x0 if hinge == "left" else x1
        for shape in parts:
            if swing:
                shape.move(-at).turn("y", -swing if hinge == "left" else swing).move(at)
            shape.move(0, 0, 0.055 if swing else 0.028)
            shape.corners = [(p, (uv[0] * 4, uv[1] * 2), c) for p, uv, c in shape.corners]
            self.add(CHOP, dyed(shape, colour, self.rng.uniform(0.75, 1.0)))

    def window(self, x, y, wide, high, colour, state="dong", trim="c9bfa8"):
        """Cửa sổ chớp: "dong", "sang" (mở, có đèn), "lanh" (đèn ống), "toi" (mở, tối)."""
        a, b, f = x - wide / 2, x + wide / 2, 0.07
        self.paint((a - f, a), (y - f, y + high + f), (0, 0.055), trim)
        self.paint((b, b + f), (y - f, y + high + f), (0, 0.055), trim)
        self.paint((a, b), (y + high, y + high + f), (0, 0.055), trim)
        self.paint((a - f - 0.05, b + f + 0.05), (y - f - 0.05, y - f), (0, 0.13), trim, 0.008)     # bậu
        self.paint((a - f - 0.06, b + f + 0.06), (y + high + f, y + high + f + 0.06), (0, 0.20), trim, 0.008)
        if state == "dong":
            self.paint((a, b), (y, y + high), (0, 0.012), "14110f")
            self.leaf(a, x - 0.004, y, y + high, colour)
            self.leaf(x + 0.004, b, y, y + high, colour)
            return
        if state == "toi":
            self.paint((a, b), (y, y + high), (0, 0.012), "0c0d10")
        else:
            self.glow((a, b), (y, y + high), state == "lanh")
        for across in (x, x - wide / 4, x + wide / 4):                       # song và đố
            self.paint((across - 0.014, across + 0.014), (y, y + high), (0.022, 0.044), "2a211b")
        for up in (0.34, 0.70):
            self.paint((a, b), (y + up * high - 0.012, y + up * high + 0.012), (0.024, 0.042), "2a211b")
        self.leaf(a - wide / 2 + 0.01, a, y, y + high, colour, self.rng.uniform(16, 40), "right")
        self.leaf(b, b + wide / 2 - 0.01, y, y + high, colour, self.rng.uniform(16, 40), "left")

    def vents(self, x, y, columns, rows, cell=0.26, colour="b5ab95"):
        """Gạch thông gió."""
        w, h = columns * cell / 2, rows * cell
        self.paint((x - w, x + w), (y, y + h), (0, 0.010), "0e0d0d")
        for k in range(columns + 1):
            at = x - w + k * cell
            self.paint((at - 0.025, at + 0.025), (y - 0.025, y + h + 0.025), (0.0, 0.070), colour)
        for k in range(rows + 1):
            self.paint((x - w - 0.02, x + w + 0.02), (y + k * cell - 0.024, y + k * cell + 0.024), (0.0, 0.062), colour)
        for i in range(columns):
            for j in range(rows):
                cross_ = box((-0.6 * cell, 0.6 * cell), (-0.016, 0.016), (0.012, 0.05))
                self.add(SON, dyed(cross_.turn("z", 45 if (i + j) % 2 else -45)
                                   .move(x - w + (i + 0.5) * cell, y + (j + 0.5) * cell), colour, 0.85))

    def pipe(self, x, top, colour="7d7a70"):
        self.add(SON, aged(rod((x, 0.0, 0.065), (x, top, 0.065), 0.045, 8), colour, f"ong{x:.1f}", 0.3))
        for k in range(1, int(top / 1.9) + 1):
            self.paint((x - 0.065, x + 0.065), (1.9 * k, 1.9 * k + 0.03), (0, 0.118), "4a4640")

    def balcony(self, x0, x1, y, deep, colour):
        self.paint((x0, x1), (y - 0.13, y), (0, deep), "a59b86", 0.012)
        for x in (x0 + 0.35, x1 - 0.35):
            self.paint((x - 0.05, x + 0.05), (y - 0.32, y - 0.131), (0, deep * 0.5), "988e7a", 0.01)
        z, top = deep - 0.05, y + 0.92
        rails = [box((x0 + 0.02, x1 - 0.02), (top - 0.02, top + 0.02), (z - 0.025, z + 0.025)),
                 box((x0 + 0.02, x1 - 0.02), (y + 0.09, y + 0.115), (z - 0.012, z + 0.012))]
        count = round((x1 - x0) / 0.19)
        for k in range(count + 1):
            at = x0 + 0.04 + (x1 - x0 - 0.08) * k / count
            rails.append(box((at - 0.008, at + 0.008), (y, top - 0.02), (z - 0.008, z + 0.008)))
        for x in (x0 + 0.03, x1 - 0.03):
            rails.append(box((x - 0.012, x + 0.012), (top - 0.015, top + 0.015), (0, z - 0.025)))
            for k in range(1, 5):
                rails.append(box((x - 0.007, x + 0.007), (y, top - 0.015), (z * k / 5 - 0.007, z * k / 5 + 0.007)))
        for shape in rails:
            self.add(SON, aged(shape, colour, f"lan can{x0:.1f}", y - 0.1))

    def awning(self, x0, x1, y, deep, colours):
        """Mái hiên: tôn sóng (colours rỗng) hoặc bạt sọc."""
        wide, drop = x1 - x0, 0.30
        if colours:
            strips = round(wide / 0.3)
            at = lambda lift: (lambda u, v: (x0 + wide * u, y - drop * (1 - v) + lift, 0.02 + deep * (1 - v)))
            self.add(SON, striped(slab(at(0.008), at(-0.008), strips, 3).move(-x0), wide / strips, colours).move(x0))
            hem = slab(lambda u, v: (x0 + wide * u, y - drop - 0.2 * (1 - v) + 0.008, deep + 0.028),
                       lambda u, v: (x0 + wide * u, y - drop - 0.2 * (1 - v) + 0.008, deep + 0.016), strips, 1)
            self.add(SON, striped(hem.move(-x0), wide / strips, colours).move(x0))
        else:
            waves = round(wide / 0.20)
            wave = lambda u: 0.014 * math.cos(math.tau * waves * u)
            at = lambda lift: (lambda u, v: (x0 + wide * u, y - drop * (1 - v) + wave(u) + lift, 0.02 + deep * (1 - v)))
            self.add(MAI_TON, slab(at(0.004), at(-0.004), waves * 4, 1).soft(60).paint(rust(f"hien{x0:.1f}", -9)))
        for x in (x0 + 0.12, x1 - 0.12):
            self.add(SON, dyed(rod((x, y - drop + 0.0, deep - 0.04), (x, y - 0.72, 0.02), 0.011, 6), "33302c"))

    # --- Cửa tầng trệt ---

    def shopfront(self, x0, x1, kind, colour):
        high = 2.42
        self.paint((x0 - 0.08, x0), (0, high + 0.08), (0, 0.07), "b8ad96")
        self.paint((x1, x1 + 0.08), (0, high + 0.08), (0, 0.07), "b8ad96")
        self.paint((x0, x1), (high, high + 0.08), (0, 0.07), "b8ad96")
        self.paint((x0, x1), (0.02, high), (0, 0.010), "100e0d")
        self.paint((x0, x1), (0, 0.02), (0, 0.09), "6f6a60")
        if kind == "lua":                                                    # ván lùa ghép dọc
            count = round((x1 - x0) / 0.24)
            wide = (x1 - x0) / count
            for k in range(count):
                plank = box((x0 + k * wide + 0.004, x0 + (k + 1) * wide - 0.004), (0.02, high - 0.02), (0.012, 0.040), 0.006)
                plank.corners = [(p, (uv[0] * 4 + 0.37 * k, uv[1] * 2), c) for p, uv, c in plank.corners]
                shade = self.rng.uniform(0.7, 1.0)
                low = lambda p, s=shade: tuple(c * s * (0.55 if p[1] < 0.1 else 1) for c in tone(colour))
                self.add(CHOP, plank.paint(low))
            self.paint((x0, x1), (1.15, 1.21), (0.042, 0.070), "3a2f27")
        elif kind == "keo":                                                  # cổng sắt xếp đã kéo kín
            count = round((x1 - x0) / 0.15)
            for k in range(count + 1):
                x = x0 + 0.02 + (x1 - x0 - 0.04) * k / count
                self.add(SON, aged(box((x - 0.012, x + 0.012), (0.03, high - 0.03), (0.030, 0.054)), colour, f"keo{x0:.1f}"))
            for y in (0.07, 1.2, high - 0.09):
                self.add(SON, aged(box((x0, x1), (y, y + 0.035), (0.022, 0.062)), colour, "ray"))
            step = (x1 - x0) / 7
            for k in range(7):
                for side in (-1, 1):
                    for y in (0.65, 1.8):
                        far = math.hypot(step, 0.8)
                        self.add(SON, aged(box((-far / 2, far / 2), (-0.009, 0.009), (0.056, 0.0605) if side > 0 else (0.0615, 0.066))
                                           .turn("z", side * math.degrees(math.atan2(0.8, step)))
                                           .move(x0 + step * (k + 0.5), y), colour, "cheo"))
        elif kind == "cuon":                                                 # cửa cuốn
            bands = 24
            self.add(MAI_TON, *(aged(box((x0 + 0.01, x1 - 0.01), (0.03 + k * 0.098, 0.03 + k * 0.098 + 0.090),
                                          (0.014, 0.034)), colour, f"cuon{x0:.1f}", 0.05) for k in range(bands)))
            self.paint((x0, x1), (high - 0.05, high + 0.34), (0.072, 0.30), "6d6a60", 0.02)
        else:                                                                # cửa hai cánh và ô cửa sổ
            door = x0 + 1.15
            for a, b in ((x0 + 0.02, (x0 + door) / 2 - 0.004), ((x0 + door) / 2 + 0.004, door - 0.02)):
                self.leaf(a, b, 0.03, 2.05, colour)
            self.paint((x0, door), (2.05, 2.11), (0.0, 0.06), "b8ad96")
            for k in range(6):
                x = x0 + (door - x0) * (k + 0.5) / 6
                self.paint((x - 0.010, x + 0.010), (2.11, high), (0.012, 0.034), "2a211b")
            self.paint((door, x1), (0.02, 0.95), (0.0, 0.05), "a89c85")
            self.paint((door, door + 0.08), (0.95, high), (0.0, 0.05), "a89c85")
            self.glow((door + 0.08, x1), (0.95, high), kind == "nha_lanh")
            count = round((x1 - door) / 0.13)
            for k in range(1, count):
                x = door + 0.08 + (x1 - door - 0.08) * k / count
                self.paint((x - 0.009, x + 0.009), (0.95, high), (0.028, 0.046), "25211e")
            for y in (1.35, 1.95):
                self.paint((door + 0.08, x1), (y, y + 0.025), (0.026, 0.048), "25211e")

    def meter(self, x, y):
        self.paint((x - 0.13, x + 0.13), (y, y + 0.34), (0, 0.13), "3d3f3c", 0.01)
        self.paint((x - 0.07, x + 0.07), (y + 0.16, y + 0.28), (0.131, 0.136), "9fb0a8")
        self.add(SON, dyed(rod((x, y + 0.34, 0.05), (x, y + 1.1, 0.05), 0.011, 6), "1c1b1a"))

    def shirt(self, x, y, z, colour, wide=0.5, tall=0.62):
        """Áo phơi trên sào ban công."""
        body = lambda lift: (lambda u, v: (x + (u - 0.5) * wide * (1 + 0.12 * (1 - v)), y - tall * (1 - v),
                                           z + lift + 0.022 * math.sin(9 * u + 5 * v) * (1 - v)))
        self.add(SON, dyed(slab(body(0.006), body(-0.006), 5, 4), colour))
        for side in (-1, 1):
            arm = box((-0.07, 0.07), (-0.34, 0), (-0.005, 0.005)).turn("z", side * 24)
            self.add(SON, dyed(arm.move(x + side * wide * 0.5, y - 0.012, z), colour, 0.9))


FACES = (  # (cửa trệt, màu cửa, mái hiên, tầng trên: trạng thái hai cửa sổ của lầu 1 và lầu 2)
    ("lua", "8c6a48", ("9c3b2c", "d8cdb2"), ("dong", "sang", "toi", "dong")),
    ("keo", "6d8f84", (), ("sang", "dong", "dong", "lanh")),
    ("nha", "5f7f6c", ("3f6a5c", "d8cdb2"), ("dong", "dong", "sang", "dong")),
    ("cuon", "9aa39c", (), ("toi", "sang", "dong", "dong")),
    ("lua", "6b8a94", (), ("dong", "lanh", "dong", "toi")),
    ("nha_lanh", "8a5a40", ("c9a44a", "7d3a2a"), ("dong", "dong", "toi", "sang")),
    ("keo", "8d8a6a", ("55708c", "d8cdb2"), ("sang", "toi", "dong", "dong")),
)
SHUTTERS = ("56806c", "7d6a4a", "5d7f92", "8a4f3a", "6e7f5a", "48626e")


def row_front(side, half):
    houses = row(side, half)
    begin, end = houses[0][1], houses[-1][2]
    f = Front(f"day_nha/{side}/{half}")
    base = (4 * half + (8 if side > 0 else 0))
    for k, (_, z0, z1, high, _) in enumerate(houses):
        # nhìn thẳng vào mặt nhà: bên tây thì z tăng về bên trái, bên đông về bên phải
        a, b = (z0 - (begin + end) / 2, z1 - (begin + end) / 2)
        x0, x1 = (a, b) if side > 0 else (-b, -a)
        kind, door, cover, states = FACES[(base + 3 * k) % len(FACES)]
        shutter, rng, x = SHUTTERS[(base + 5 * k) % len(SHUTTERS)], f.rng, (x0 + x1) / 2
        for p, q in ((x0, x0 + 0.11), (x1 - 0.11, x1)):                       # trụ giáp hai nhà
            f.paint((p, q), (0, high - 0.02), (0, 0.05), "a89f8c")
        f.paint((x0 + 0.11, x1 - 0.11), (high - 0.18, high - 0.02), (0, 0.16), "a89f8c", 0.012)
        f.shopfront(x0 + 0.55, x1 - 0.55, kind, door)
        f.awning(x0 + 0.40, x1 - 0.40, 3.02, 0.92, cover)
        storeys = 2 if high > 8.5 else 1
        for level in range(storeys):
            y = 3.36 + 3.2 * level
            if (k + level + half) % 2 == 0:
                f.balcony(x0 + 0.30, x1 - 0.30, y, 0.72, ("4f6e66", "3a3b3d", "6a5648")[(k + level) % 3])
                if rng.random() < 0.8:                                       # sào phơi
                    f.add(SON, dyed(rod((x0 + 0.5, y + 1.92, 0.42), (x1 - 0.5, y + 1.92, 0.42), 0.012, 6), "8a7348"))
                    for p in (x0 + 0.52, x1 - 0.52):
                        f.paint((p - 0.012, p + 0.012), (y + 1.905, y + 1.935), (0, 0.44), "33302c")
                    for n in range(rng.randrange(2, 4)):
                        f.shirt(x0 + 1.05 + 0.82 * n + rng.uniform(-0.1, 0.1), y + 1.91, 0.42,
                                rng.choice(("cfc7b4", "7f95a3", "a8584c", "d9d2c0", "5c6b58")))
            else:
                f.vents(x, y + 2.16, 5, 2)
            for n, across in enumerate((x - 1.02, x + 1.02)):
                f.window(across, y + (0.12 if (k + level + half) % 2 == 0 else 0.62), 0.95,
                         1.75 if (k + level + half) % 2 == 0 else 1.25, shutter, states[2 * level + n])
        f.pipe(x0 + 0.24, high - 0.2)
        f.meter(x1 - 0.30, 1.55)
        f.paint((x - 1.05, x + 1.05), (3.06, 3.32), (0, 0.045), ("6b2a22", "23424a", "3c4a2c", "5a4424")[k], 0.008)
    return f.out


def day_nha_tay_1():
    """Bốn căn phía tây, nửa gần chung cư."""
    return row_front(-1, 0)


def day_nha_tay_2():
    return row_front(-1, 1)


def day_nha_dong_1():
    return row_front(1, 0)


def day_nha_dong_2():
    return row_front(1, 1)


def cage(f, x, y, wide, seed, plants=True):
    """Chuồng cọp nhìn từ xa: song sắt, mái tôn, vài chậu cây."""
    a, b, deep, high, bars = x - wide / 2, x + wide / 2, 0.68, 1.75, []
    for level in (0.02, 0.6, high):
        bars.append(box((a, b), (y + level, y + level + 0.03), (deep - 0.03, deep)))
        bars += [box((p, p + 0.03), (y + level, y + level + 0.03), (0, deep - 0.03)) for p in (a, b - 0.03)]
    count = round(wide / 0.20)
    for k in range(count + 1):
        at = a + 0.008 + (wide - 0.016) * k / count
        bars.append(box((at - 0.008, at + 0.008), (y + 0.02, y + high), (deep - 0.022, deep - 0.006)))
    for p in (a + 0.012, b - 0.012):
        for k in range(1, 5):
            z = deep * k / 5
            bars.append(box((p - 0.008, p + 0.008), (y + 0.02, y + high), (z - 0.008, z + 0.008)))
    for shape in bars:
        f.add(SON, aged(shape, "5d8078", f"chuong{seed}", y))
    f.paint((a + 0.03, b - 0.03), (y + 0.0, y + 0.02), (0, deep - 0.03), "5a4a3a")
    waves = round(wide / 0.25)
    at = lambda lift: (lambda u, v: (a - 0.06 + (wide + 0.12) * u, y + high + 0.20 - 0.14 * (1 - v)
                                     + 0.012 * math.cos(math.tau * waves * u) + lift, 0.004 + (deep + 0.12) * (1 - v)))
    f.add(MAI_TON, slab(at(0.004), at(-0.004), waves * 4, 1).soft(60).paint(rust(f"mai{seed}", -9)))
    if plants:
        for k in range(2):
            p = a + 0.3 + 0.36 * k
            f.add(SON, dyed(lathe([(0, y + 0.021), (0.07, y + 0.021), (0.10, y + 0.2), (0, y + 0.2)], 8).move(p, 0, 0.45), "8a4a2c"))
            for n in range(6):
                lean = box((-0.012, 0.012), (0, f.rng.uniform(0.25, 0.42)), (-0.004, 0.004)).turn("z", f.rng.uniform(-28, 28))
                f.add(SON, dyed(lean.turn("y", 60 * n).move(p, y + 0.19, 0.45), "4d7340"))


def mat_tien():
    """Mặt trước chung cư nhìn từ hẻm và từ mép mái: bốn tầng cửa sổ, chuồng cọp, ống nước, bảng tên."""
    f, half = Front("mat_tien", 0.21), 7.2
    states = ("dong", "toi", "sang", "dong", "dong", "lanh", "dong", "dong", "sang", "dong",
              "dong", "sang", "dong", "toi", "dong", "dong", "dong", "lanh", "dong", "sang")
    cages = {(0, 1), (0, 4), (1, 0), (1, 3), (2, 2), (3, 1), (3, 4)}
    for level in range(4):
        y = 3.4 * (level + 1)
        f.paint((-half, half), (y - 0.12, y + 0.02), (0, 0.13), "a69a7f", 0.012)
        for bay, x in enumerate((-5.75, -2.9, 0.0, 2.9, 5.75)):
            state = states[5 * level + bay]
            f.window(x, y + 0.98, 1.20, 1.35, SHUTTERS[(bay + 2 * level) % 6], state)
            if (level, bay) in cages:
                cage(f, x, y + 0.62, 2.0, f"{level}{bay}")
        for x in (-4.32, -1.45, 1.45, 4.32):
            f.vents(x, y + 2.32, 2, 2, 0.24)
    f.paint((-half, half), (16.86, 17.04), (0, 0.20), "a69a7f", 0.015)
    f.pipe(-7.0, 16.8)
    f.pipe(1.95, 16.8)
    # tầng trệt phía sân nhỏ
    f.window(-4.6, 1.05, 1.1, 1.2, SHUTTERS[0], "dong")
    f.vents(-2.6, 2.1, 3, 2, 0.24)
    f.vents(-6.3, 2.1, 3, 2, 0.24)
    # bảng tên trên cổng, chữ do outside.py đặt
    f.paint((-2.05, 1.70), (3.46, 4.02), (0, 0.07), "c8bfa6", 0.012)
    f.paint((-1.98, 1.63), (3.52, 3.96), (0.071, 0.078), "2b4a52")
    # mái che nhỏ trên cổng
    f.paint((-1.75, 1.60), (3.02, 3.12), (0, 0.85), "9c927c", 0.015)
    return f.out


def cua_so():
    """Một cửa sổ chớp đóng, cho các tường ngoài nhìn từ mép mái."""
    f = Front("cua_so")
    f.window(0, 0.12, 1.1, 1.3, SHUTTERS[2])
    return f.out


# --- Cột đèn, dây điện --------------------------------------------------------------------

LAMP_OUT, LAMP_Y = 0.92, 5.2


def cot_den():
    """Cột điện bê tông với một ngọn đèn chụp sắt vươn ra +Z."""
    out = Mesh()
    pole = lathe([(0, 0), (0.15, 0), (0.135, 1.2), (0.095, 7.4), (0, 7.4)], 12)
    out.add("than", BE_TONG, pole.paint(lambda p: 0.55 + 0.35 * min(1, p[1] / 2)))
    old = rust("cot_den", -9)
    out.add("than", SAT_DEN, tube(curve([(0, LAMP_Y + 0.05, 0.08), (0, LAMP_Y + 0.42, 0.42), (0, LAMP_Y + 0.30, LAMP_OUT - 0.02),
                                         (0, LAMP_Y + 0.12, LAMP_OUT)], 5), 0.021, 8).paint(old),
            *(box((-0.27, 0.27), (y, y + 0.07), (-0.16, -0.09), 0.006).paint(old) for y in (6.35, 6.95)),
            lathe([(0.205, 0.0), (0.21, 0.006), (0.12, 0.11), (0.04, 0.15), (0, 0.15), (0, 0.14), (0.035, 0.135),
                   (0.11, 0.10), (0.200, 0.0), (0.205, 0.0)], 20).move(0, LAMP_Y - 0.02, LAMP_OUT).paint(old))
    for y in (6.42, 7.02):
        for x in (-0.22, 0.22):
            out.add("than", SU, lathe([(0, 0), (0.03, 0), (0.04, 0.03), (0.022, 0.05), (0.034, 0.08), (0, 0.1)], 8)
                    .move(x, y, -0.125))
    # hộp cầu dao, tờ rao vặt
    out.add("than", SAT_DEN, box((-0.12, 0.12), (2.1, 2.5), (0.125, 0.25), 0.008).paint(old))
    out.add("bong", BONG, ball(0.075, 12, 8, 1.2).move(0, LAMP_Y + 0.02, LAMP_OUT))
    return out


def day_dien():
    """Dây điện chằng dọc và ngang hẻm, chùng khác nhau, có mấy cuộn dây thừa. Gốc ở giữa hẻm (z = 27)."""
    out, rng = Mesh(), random.Random("day_dien")
    black = Material("day_den", "17181a", 0.75)

    def wire(a, b, sag, radius=0.008, steps=9):
        spots = [tuple(p + (q - p) * k / steps - (4 * sag * (k / steps) * (1 - k / steps) if n == 1 else 0)
                       for n, (p, q) in enumerate(zip(a, b))) for k in range(steps + 1)]
        out.add("than", black, tube(spots, radius, 4))
    pole = 23.2 - 27                                                 # cột đèn, xem outside.py
    for x, y, dz in ((2.32, 6.52, 0.22), (2.32, 6.52, -0.22), (2.32, 7.12, 0.22), (2.32, 7.12, -0.22), (2.09, 5.95, 0),
                     (2.09, 5.75, 0)):
        at = (x, y, pole + dz)                                       # chùm toả từ cột ra hai đầu hẻm
        wire((rng.uniform(-2.0, 2.2), rng.uniform(5.6, 8.0), -19.0), at, rng.uniform(0.25, 0.7))
        wire(at, (rng.uniform(-1.8, 2.3), rng.uniform(5.2, 7.0), 19.0), rng.uniform(0.4, 1.1), steps=12)
    for side in (-1, 1):                                             # dây bám dọc mặt nhà
        for n in range(3):
            spots = [(side * (2.36 - 0.03 * n), 3.42 + 0.09 * n + 0.05 * math.sin(1.7 * k + n + side), -19.0 + 2.0 * k)
                     for k in range(20)]
            out.add("than", black, tube(spots, 0.011, 4))
    for z in (-15.5, -11.0, -6.2, -3.6, 1.4, 4.6, 9.8, 13.0):           # dây câu ngang vào từng nhà
        side = rng.choice((-1, 1))
        wire((side * 2.38, rng.uniform(5.0, 6.3), z), (-side * 2.38, rng.uniform(4.6, 6.2), z + rng.uniform(-2, 2)),
             rng.uniform(0.15, 0.55), 0.007)
    for x, y, z, r in ((2.05, 5.75, pole + 0.02, 0.24), (-2.28, 3.62, 2.0, 0.17), (2.28, 3.6, 8.0, 0.19)):
        for n in range(4):                                           # cuộn dây thừa
            ring = [(x + 0.012 * n, y - 0.3 + (r - 0.02 * n) * math.cos(t), z + (r - 0.015 * n) * math.sin(t))
                    for t in (math.tau * k / 12 for k in range(12))]
            out.add("than", black, tube(ring, 0.008, 4, loop=True))
    for a in (-1, 1):
        for b in (-1, 1):
            out.add("than", black, box(sorted((a * 2.36, a * 2.42)), (3.3, 3.75), sorted((b * 19.0, b * 19.06))))
    return out


# --- Xe hủ tiếu, ghế, rào -------------------------------------------------------------------

def xe_hu_tieu():
    """Xe hủ tiếu gõ: tủ kính, nồi nước lèo, chồng tô, mái tôn, một bóng đèn. Người mua đứng phía +Z."""
    out = Mesh()
    w, d = 0.78, 0.34
    wood = Joiner(out, "than", GO_MOC, lambda p: 0.62 + 0.3 * min(1, p[1] / 1.2))
    red = Material("son_xe", "8e2f22", 0.45)
    food = Material("do_an", "ffffff", 0.55)                    # mì, thịt, rau, nước: màu ở đỉnh
    for y0, y1, z in ((0.42, 0.98, d), (0.42, 0.98, -d)):
        a, b = sorted((z, z - math.copysign(0.022, z)))
        out.add("than", red, box((-w, w), (y0, y1), (a, b), 0.004).paint(lambda p: 0.75 + 0.25 * (p[1] > 0.7)))
    for x in (-w, w - 0.022):
        out.add("than", red, box((x, x + 0.022), (0.42, 0.98), (-d + 0.022, d - 0.022)))
    wood((-w - 0.03, w + 0.03), (0.98, 1.012), (-d - 0.04, d + 0.04), 0.005)
    wood((-w + 0.02, w - 0.02), (0.42, 0.44), (-d + 0.02, d - 0.02), 0)
    for x in (-w + 0.02, w - 0.02):
        for z in (-d + 0.02, d - 0.02):
            wood((x - 0.02, x + 0.02), (1.012, 1.96), (z - 0.02, z + 0.02), 0.003)
            if z < 0:
                wood((x - 0.02, x + 0.02), (0, 0.42), (z - 0.02, z + 0.02), 0.003)
    # hai bánh nan hoa phía trước
    for x in (-0.47, 0.47):
        at = lambda s, x=x: s.turn("z", 90).move(x, 0.29, 0.10)
        out.add("than", SAT_DEN, at(lathe([(0.255, -0.016), (0.29, -0.016), (0.29, 0.016), (0.255, 0.016), (0.255, -0.016)], 24)),
                at(lathe([(0, -0.05), (0.035, -0.05), (0.035, 0.05), (0, 0.05)], 10)))
        for k in range(10):
            a = math.tau * k / 10
            out.add("than", INOX, rod((x, 0.29 + 0.03 * math.sin(a), 0.10 + 0.03 * math.cos(a)),
                                      (x, 0.29 + 0.258 * math.sin(a), 0.10 + 0.258 * math.cos(a)), 0.004, 4))
    out.add("than", SAT_DEN, rod((-0.6, 0.29, 0.10), (0.6, 0.29, 0.10), 0.012, 8))
    # tủ kính bên trái: khung gỗ, kệ, đồ ăn; kính chỉ là gờ sáng ở mép
    for x in (-w + 0.05, -0.02):
        for z in (-0.16, d - 0.06):
            wood((x - 0.011, x + 0.011), (1.012, 1.52), (z - 0.011, z + 0.011), 0)
    for y in (1.02, 1.27, 1.52):
        wood((-w + 0.035, -0.005), (y, y + 0.014), (-0.175, d - 0.045), 0)
    out.add("than", food, dyed(box((-w + 0.06, -0.03), (1.036, 1.042), (-0.15, d - 0.07)), "b9c9c4"))
    for k in range(8):
        out.add("than", food, dyed(ball(0.055, 8, 5, 0.6).move(-0.66 + 0.155 * (k % 4), 1.075, 0.02 + 0.13 * (k // 4)), "d9b45c"))
    for k in range(5):
        out.add("than", food, dyed(box((-0.018, 0.018), (-0.16, 0), (-0.013, 0.013), 0.005).turn("z", 4 * (k - 2))
                                   .move(-0.66 + 0.13 * k, 1.505, 0.08), "9c4a36"),
                dyed(ball(0.05, 7, 4, 0.7).move(-0.66 + 0.13 * k, 1.318, 0.16), "5f8a45"))
    # nồi nước lèo, vá, chồng tô, chai nước mắm
    out.add("than", THEP, lathe([(0, 1.012), (0.19, 1.012), (0.20, 1.03), (0.20, 1.33), (0.212, 1.34), (0.20, 1.35), (0.185, 1.34),
                                 (0.185, 1.29), (0, 1.29)], 24).move(0.30, 0, -0.06),
            rod((0.36, 1.27, -0.02), (0.49, 1.56, 0.08), 0.006, 6))
    out.add("than", food, dyed(lathe([(0, 1.291), (0.184, 1.291), (0.184, 1.306), (0, 1.306)], 20)
                               .move(0.30, 0, -0.06), "7a4a20"))
    for k in range(7):
        out.add("than", SU, lathe([(0, 0), (0.04, 0), (0.078, 0.045), (0.074, 0.045), (0.036, 0.008), (0, 0.008)], 16)
                .move(0.63, 1.012 + 0.022 * k, 0.15))
    for k, colour in enumerate(("5a2e16", "8e2f22", "c9c2ae")):
        out.add("than", food, dyed(lathe([(0, 0), (0.026, 0), (0.026, 0.12), (0.011, 0.16), (0.011, 0.20), (0, 0.20)], 10)
                                   .move(0.10 + 0.075 * k, 1.012, d - 0.03), colour))
    # mái tôn và tấm biển, chữ do outside.py đặt
    waves = 14
    top = lambda lift: (lambda u, v: ((2 * u - 1) * (w + 0.10), 1.99 + 0.06 * v + 0.010 * math.cos(math.tau * waves * u) + lift,
                                      (d + 0.14) * (1 - 2 * v)))
    out.add("than", TON, slab(top(0.004), top(-0.004), waves * 4, 2).soft(60).paint(rust("mai_xe", -9)))
    out.add("than", red, box((-0.60, 0.60), (1.72, 1.95), (d + 0.005, d + 0.025), 0.003))
    # đèn treo
    out.add("than", SAT_DEN, rod((0.12, 2.0, 0.05), (0.12, 1.80, 0.05), 0.004, 5),
            lathe([(0, 1.755), (0.018, 1.76), (0.018, 1.80), (0, 1.805)], 8).move(0.12, 0, 0.05))
    out.add("bong", BONG, ball(0.035, 12, 8, 1.25).move(0.12, 1.715, 0.05))
    # tay đẩy
    out.add("than", SAT_DEN, *(rod((w - 0.02, 0.93, z), (w + 0.03, 0.93, z), 0.013, 8) for z in (-0.2, 0.2)),
            *(rod((-w + 0.02, 0.93, z), (-w - 0.03, 0.93, z), 0.013, 8) for z in (-0.2, 0.2)))
    return out


def facing(cloth, j, i):
    """Hướng vuông góc với tấm vải tại một điểm lưới, phía mặt trên."""
    near = lambda k: (max(0, k - 1), min(len(cloth) - 1, k + 1))
    (a, b), (c, d) = near(i), near(j)
    return unit(cross(sub(cloth[d][i], cloth[c][i]), sub(cloth[j][b], cloth[j][a])))


def stool(out):
    """Ghế đẩu nhựa dưới áo mưa; odd.ao_mua_ngoi ngồi trên đúng chiếc này."""
    out.add("than", NHUA_DO, box((-0.14, 0.14), (0.42, 0.45), (-0.14, 0.14), 0.012),
            *(rod((a * 0.11, 0.43, b * 0.11), (a * 0.15, 0, b * 0.15), 0.014, 8) for a in (-1, 1) for b in (-1, 1)))


def coat():
    return Material("ao_mua", "5b7a4a", 0.22)


def ghe_ao_mua():
    """Ghế đẩu nhựa phủ một chiếc áo mưa cánh dơi: thoạt nhìn như có người ngồi co ro."""
    out = Mesh()
    stool(out)
    blocks = [((-0.15, 0.0, -0.15), (0.15, 0.455, 0.15)), ((-0.075, 0.455, -0.075), (0.075, 0.66, 0.075))]
    cloth = drape(lambda u, v: ((u - 0.5) * 1.15, 0.72, (v - 0.5) * 1.15), 1.15, 1.15, 22, 22, blocks,
                  lambda u, v: False, steps=130)
    cloth = relax(cloth)
    # bề dày theo hướng vuông góc với vải: chỗ vải rủ đứng mà dày theo chiều cao thì hai mặt trùng nhau, lộ mặt trong
    ways = [[facing(cloth, j, i) for i in range(23)] for j in range(23)]
    at = lambda lift: (lambda u, v: tuple(p + lift * n for p, n in zip(cloth[round((1 - v) * 22)][round(u * 22)],
                                                                       ways[round((1 - v) * 22)][round(u * 22)])))
    robe = slab(at(0.003), at(-0.003), 22, 22).soft(70)
    x = [c[0][0] for c in robe.corners]
    z = [c[0][2] for c in robe.corners]
    y = min(c[0][1] for c in robe.corners)
    out.add("than", coat(), robe.move(-(min(x) + max(x)) / 2, -y, -(min(z) + max(z)) / 2))
    return out


def rao_cong_truong():
    """Rào công trường chắn hết bề ngang hẻm: tôn cũ trên khung gỗ, thanh chắn sọc đỏ trắng, đèn bão đỏ."""
    out, rng = Mesh(), random.Random("rao")
    half, z = 2.41, 0.03                       # vừa chạm khung cửa hai căn cuối
    wood = Joiner(out, "than", GO_MOC, lambda p: 0.5 + 0.3 * min(1, p[1]))
    for k in range(6):                                              # sáu tấm tôn, cao thấp lệch nhau
        x0, x1 = -half + 2 * half * k / 6 + 0.004, -half + 2 * half * (k + 1) / 6 - 0.004
        high, low, lean = 2.16 + rng.uniform(0, 0.20), rng.uniform(0, 0.05), 0.02 * (k % 2)
        at = lambda lift, x0=x0, x1=x1, high=high, low=low, lean=lean: (lambda u, v: (
            x0 + (x1 - x0) * u, low + (high - low) * v, z + 0.03 + lean + 0.013 * math.cos(math.tau * 6 * u) + lift))
        out.add("than", MAI_TON, slab(at(0.004), at(-0.004), 24, 4).soft(60)
                .paint(lambda p, k=k, r=rust(f"rao{k}", 0.1): tuple(
                    a * b for a, b in zip(r(p), ((1, 1, 1), (0.75, 0.95, 1), (1, 0.9, 0.75))[k % 3]))))
    for x in (-half + 0.04, -0.86, 0.86, half - 0.04):
        wood((x - 0.035, x + 0.035), (0, 2.12), (z + 0.075, z + 0.135), 0.004)
    for y in (0.42, 1.52):
        wood((-half, half), (y, y + 0.09), (z + 0.136, z + 0.166), 0.004)
    # hai giá chữ A đỡ thanh chắn sọc
    for x in (-1.75, 1.75):
        for side in (-1, 1):
            leg = box((-0.03, 0.03), (0, 1.04), (-0.02, 0.02), 0.003).turn("x", side * 14)
            low = min(c[0][1] for c in leg.corners)
            out.add("than", GO_MOC, leg.move(x + 0.032 * side, -low, 0.62 - 0.25 * side))
    pieces = [box((-2.2 + 0.2 * k, -2.0 + 0.2 * k), (0.86, 1.02), (0.655, 0.685)) for k in range(22)]
    out.add("than", SON, *(dyed(p, "b5291f" if k % 2 else "ded8c8", rng.uniform(0.75, 1)) for k, p in enumerate(pieces)))
    # tấm biển, chữ do outside.py đặt
    out.add("than", SON, dyed(box((-0.62, 0.62), (1.10, 1.60), (z + 0.168, z + 0.186), 0.004), "d8a62c"))
    # đèn bão
    out.add("than", SAT_DEN, lathe([(0, 1.02), (0.06, 1.02), (0.06, 1.05), (0.02, 1.06), (0, 1.06)], 12).move(-1.6, 0, 0.67),
            lathe([(0, 1.20), (0.05, 1.20), (0.03, 1.24), (0, 1.25)], 12).move(-1.6, 0, 0.67),
            *(rod((-1.6 + a * 0.055, 1.05, 0.67), (-1.6 + a * 0.055, 1.21, 0.67), 0.004, 5) for a in (-1, 1)))
    out.add("den", Material("den_do_rao", "ff5a3a", 0.3, glow="ff2a12", power=3.0),
            lathe([(0, 1.062), (0.034, 1.062), (0.044, 1.12), (0.034, 1.198), (0, 1.198)], 12).move(-1.6, 0, 0.67))
    return out


def ong_cong():
    """Ba ống cống bê tông xếp chồng cạnh hố đào."""
    out = Mesh()
    ring = [(0.20, -0.55), (0.27, -0.55), (0.27, 0.55), (0.20, 0.55), (0.20, -0.55)]
    for x, y in ((-0.275, 0.27), (0.275, 0.27), (0.0, 0.27 + 0.476)):
        out.add("than", BE_TONG, lathe(ring, 24).turn("x", 90).move(x, y, 0)
                .paint(lambda p: 0.55 + 0.3 * min(1, p[1])))
    return out


ALL = {f.__name__: f for f in (day_nha_tay_1, day_nha_tay_2, day_nha_dong_1, day_nha_dong_2, mat_tien, cua_so,
                               cot_den, day_dien, xe_hu_tieu, ghe_ao_mua, rao_cong_truong, ong_cong)}

"""Các ảnh nhỏ nhúng trong .glb: chân dung, sơn mài, men bát, mâm nhôm, vân gỗ...

Mọi ảnh là RGB hoặc xám, cạnh là lũy thừa của 2 để Godot nén và tạo mipmap được.
"""
import math
import random

from ..assetgen import textures
from ..assetgen.textures import rgb
from .mesh import curve


class Canvas:
    """Ảnh màu tọa độ thực: x sang phải, y đi lên, gốc ở giữa."""

    def __init__(self, width, height, span_x, span_y, colour):
        self.size, self.span = (width, height), (span_x, span_y)
        self.rows = [[rgb(colour)] * width for _ in range(height)]

    def fill(self, mask, colour, box=None):
        """`mask(x, y)` trả độ phủ 0..1; `colour` là "rrggbb" hoặc hàm (x, y) -> ba số."""
        (width, height), (sx, sy) = self.size, self.span
        x0, y0, x1, y1 = box or (-sx, -sy, sx, sy)
        paint = colour if callable(colour) else (lambda x, y, c=rgb(colour): c)
        for j in range(max(0, int((0.5 - y1 / sy) * height)),
                       min(height, int((0.5 - y0 / sy) * height) + 2)):
            y = (0.5 - (j + 0.5) / height) * sy
            row = self.rows[j]
            for i in range(max(0, int((x0 / sx + 0.5) * width)),
                           min(width, int((x1 / sx + 0.5) * width) + 2)):
                x = ((i + 0.5) / width - 0.5) * sx
                a = mask(x, y)
                if a > 0:
                    a, new, old = min(1, a), paint(x, y), row[i]
                    row[i] = tuple(p + (q - p) * a for p, q in zip(old, new))

    def stroke(self, points, radius, colour, soft=None, alpha=1.0):
        """Nét bút qua các điểm; `radius` là số hoặc (đầu, giữa, cuối)."""
        soft = soft or 0.8 * self.span[0] / self.size[0]
        radii = radius if isinstance(radius, tuple) else (radius,) * 3
        count = len(points) - 1

        def thick(t):
            return radii[0] + (radii[1] - radii[0]) * 2 * t if t < 0.5 \
                else radii[1] + (radii[2] - radii[1]) * (2 * t - 1)

        def mask(x, y):
            best = -1.0
            for i, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:])):
                dx, dy = bx - ax, by - ay
                t = min(1, max(0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
                best = max(best, thick((i + t) / count)
                           - math.hypot(x - ax - t * dx, y - ay - t * dy))
            return alpha * min(1, max(0, best / soft + 0.5))
        edge = max(radii) + soft
        xs, ys = zip(*points)
        self.fill(mask, colour, (min(xs) - edge, min(ys) - edge, max(xs) + edge, max(ys) + edge))

    def ellipse(self, x, y, a, b, colour, tilt=0, soft=None, alpha=1.0):
        soft = soft or 0.8 * self.span[0] / self.size[0]
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

        def mask(px, py):
            u, v = ((px - x) * c + (py - y) * s) / a, ((py - y) * c - (px - x) * s) / b
            far = math.hypot(u, v)
            return alpha * min(1, max(0, (1 - far) * min(a, b) / soft + 0.5))
        r = max(a, b) + soft
        self.fill(mask, colour, (x - r, y - r, x + r, y + r))

    def shade(self, field):
        """Nhân cả ảnh vuông với một lớp nhiễu phẳng."""
        width = self.size[0]
        for j, row in enumerate(self.rows):
            self.rows[j] = [tuple(v * k for v in c)
                            for c, k in zip(row, field[j * width:(j + 1) * width])]

    def png(self, grey=False):
        fields = zip(*(c for row in self.rows for c in row))
        fields = [list(f) for f in fields][:1 if grey else 3]
        return textures.png(*self.size, len(fields), textures.to_bytes(*fields))


def clamp(v, low=0.0, high=1.0):
    return low if v < low else high if v > high else v


def ramp(low, high, v):
    """smoothstep một giá trị; low > high thì đảo chiều."""
    t = clamp((v - low) / (high - low))
    return t * t * (3 - 2 * t)


def arc(x, y, radius, start, end, steps=10, squash=1.0):
    return [(x + radius * math.cos(math.radians(start + (end - start) * i / steps)),
             y + radius * squash * math.sin(math.radians(start + (end - start) * i / steps)))
            for i in range(steps + 1)]


# --- Chân dung --------------------------------------------------------------------------

PHOTO = (0.385, 0.502)                   # phần ảnh thấy được trong khung, mét
EYE_X, EYE_Y, EYE_HALF = 0.073, 0.034, 0.050
IRIS, GAZE = 0.0230, 0.0290             # bán kính tròng, độ lệch khi liếc


def jaw(y):
    """Nửa bề rộng khối mặt ở độ cao y, chưa kể phần cong khép lại ở đỉnh và cằm."""
    return 0.160 - 0.052 * ramp(0.0, -0.21, y)


def closing(y):
    """0 ở giữa mặt, 1 ở đỉnh đầu và ở cằm."""
    return (y / 0.235) ** 2 if y >= 0 else (-y / 0.196) ** 4


def face_half(y):
    return jaw(y) * math.sqrt(max(0.0, 1 - closing(y)))


def relief(x, y):
    """Độ nổi của khuôn mặt (mét), để tính sáng tối như ảnh chụp thật."""
    side = abs(x)

    def bump(cx, cy, a, b, height):
        u, v = (side - cx) / a, (y - cy) / b
        far = u * u + v * v
        return height * math.exp(-far) if far < 9 else 0.0
    h = 0.118 * math.sqrt(max(0.0, 1 - (side / jaw(y)) ** 2 - closing(y)))
    h += bump(EYE_X, EYE_Y + 0.040, 0.050, 0.016, 0.0105)       # gờ mày
    h -= bump(EYE_X - 0.006, EYE_Y + 0.004, 0.046, 0.026, 0.0200)   # hốc mắt
    h += bump(EYE_X, EYE_Y, 0.036, 0.019, 0.0110)               # nhãn cầu
    h -= bump(EYE_X + 0.004, EYE_Y - 0.030, 0.040, 0.0060, 0.0042)  # bọng mắt
    h += bump(EYE_X + 0.002, EYE_Y - 0.021, 0.036, 0.0070, 0.0030)
    h += bump(0.108, -0.022, 0.034, 0.028, 0.0110)              # gò má
    h -= bump(0.112, -0.090, 0.030, 0.042, 0.0120)              # má hóp
    h += bump(0, -0.002, 0.0125, 0.046, 0.0190)                 # sống mũi
    h += bump(0, -0.046, 0.0190, 0.0165, 0.0220)                # đầu mũi
    h += bump(0.0245, -0.051, 0.0110, 0.0110, 0.0120)           # cánh mũi
    h -= bump(0, -0.0715, 0.0055, 0.0080, 0.0030)               # nhân trung
    h += bump(0, -0.098, 0.050, 0.026, 0.0080)                  # vùng miệng
    h += bump(0.012, -0.0885, 0.022, 0.0052, 0.0034)            # môi trên
    h += bump(0, -0.1100, 0.026, 0.0062, 0.0042)                # môi dưới
    h -= bump(0, -0.1270, 0.030, 0.0070, 0.0050)
    h += bump(0, -0.156, 0.032, 0.020, 0.0100)                  # cằm
    # nếp mũi má: vòng từ cánh mũi ra ngoài rồi xuống quá khóe miệng
    fold = 0.034 + 0.036 * math.sqrt(clamp((-0.040 - y) / 0.09))
    reach = ramp(-0.036, -0.066, y) * ramp(-0.150, -0.105, y)
    h -= 0.0048 * math.exp(-((side - fold) / 0.0070) ** 2) * reach
    h += 0.0046 * math.exp(-((side - fold - 0.016) / 0.014) ** 2) * reach
    # nếp trán
    wave = y + 0.006 * math.cos(side * 34) - 0.003 * math.sin(x * 60)
    h += 0.0009 * math.sin(wave * math.tau / 0.0175) * ramp(0.078, 0.100, y) \
        * ramp(0.120, 0.050, side)
    # chân chim: vài nếp tỏa ra từ đuôi mắt
    dx, dy = side - EYE_X - EYE_HALF + 0.012, y - EYE_Y + 0.004
    away = math.hypot(dx, dy)
    if dx > 0 and away < 0.045:
        h += 0.0010 * math.sin(math.atan2(dy, dx) * 11) * ramp(0.014, 0.024, away) \
            * ramp(0.044, 0.030, away) * ramp(0.0, 0.012, dx)
    return h


def portrait(gaze):
    """Cụ bà vấn khăn, áo dài cổ đứng. Nhân vật hư cấu. `gaze`: tròng mắt dời theo x."""
    n = 512
    wide, tall = PHOTO
    pores = textures.fbm(n, 40, 3, "di_anh/da", gain=0.7)
    film = textures.grain(n, "di_anh/hat")
    light = (-0.50, 0.52, 0.69)
    half_light = (-0.27, 0.28, 0.92)
    out = []
    for j in range(n):
        y = (0.5 - (j + 0.5) / n) * tall + 0.020
        for i in range(n):
            x = ((i + 0.5) / n - 0.5) * wide
            side, k = abs(x), j * n + i
            # phông sáng, quầng nhạt sau đầu, tối dần ra góc
            far = math.hypot(x / 0.27, (y - 0.02) / 0.36)
            v = 0.60 - 0.27 * ramp(0.45, 1.35, far)

            # vai và áo sẫm có hoa chìm
            shoulder = -0.196 - 0.40 * max(0, side - 0.060) ** 1.15
            if y < shoulder + 0.003:
                cloth = 0.085 + 0.05 * ramp(0.22, 0, abs(x + 0.09)) * ramp(-0.34, -0.21, y)
                ring = math.hypot((x + 0.5) % 0.074 - 0.037, (y + 1) % 0.074 - 0.037)
                cloth += 0.028 * ramp(0.0035, 0.0012, abs(ring - 0.021)) \
                    + 0.022 * ramp(0.010, 0.006, ring)
                cloth *= 1 - 0.55 * ramp(0.004, 0.0, abs(x - 0.42 * (-0.225 - y) - 0.004)) \
                    * ramp(-0.2, -0.235, y)
                v += (cloth - v) * ramp(shoulder + 0.003, shoulder - 0.002, y)
            # cổ và cổ áo đứng
            if side < 0.115 and y < -0.10:
                neck = 0.40 - 0.16 * (side / 0.09) ** 2 + 0.035 * math.sin(side * 170 + 1) \
                    - 0.17 * ramp(-0.225, -0.165, y) - 0.5 * x
                v += (neck - v) * ramp(0.088, 0.082, side)
                collar = -0.204 - 0.22 * max(0.0, 0.055 - side) ** 1.2      # xẻ nhẹ ở giữa
                foot = -0.262 - 0.05 * (1 - side / 0.1)
                if foot < y < collar:
                    band = 0.10 + 0.12 * math.exp(-((x + 0.045) / 0.028) ** 2)
                    band += 0.42 * ramp(0.0045, 0.0020, collar - y)
                    band *= 1 - 0.7 * ramp(0.0016, 0.0, abs(x - 0.002))
                    v += (band - v) * ramp(0.097, 0.092, side - 0.10 * (collar - y))
            # tai, dái tai dài
            for sign in (-1, 1):
                u, w = (x - sign * 0.160) / 0.019, (y - 0.004) / 0.046
                ear = math.hypot(u, w)
                if ear < 1.05:
                    tone = 0.50 - 0.13 * (sign > 0) - 0.22 * ramp(0.75, 0.1, ear)
                    v += (tone - v) * ramp(1.05, 0.93, ear)

            half = face_half(y)
            if half > 0 and side < half + 0.002:
                e = 0.0012
                gx = (relief(x + e, y) - relief(x - e, y)) / (2 * e)
                gy = (relief(x, y + e) - relief(x, y - e)) / (2 * e)
                size = math.sqrt(gx * gx + gy * gy + 1)
                nx, ny, nz = -gx / size, -gy / size, 1 / size
                lit = max(0.0, nx * light[0] + ny * light[1] + nz * light[2])
                skin = 0.13 + 0.62 * lit + 0.07 * nz + 0.05 * max(0, nx)
                skin += 0.16 * max(0, nx * half_light[0] + ny * half_light[1]
                                   + nz * half_light[2]) ** 22
                skin *= 1 + 0.022 * pores[k]
                skin *= 1 - 0.45 * math.exp(-((side - 0.017) / 0.0065) ** 2
                                            - ((y + 0.0615) / 0.0038) ** 2)      # lỗ mũi
                # môi mỏng, khóe miệng hơi trễ
                mouth = -0.0990 - 0.9 * side * side
                lips = ramp(0.052, 0.038, side) * ramp(-0.1190, -0.1130, y) \
                    * ramp(-0.0825 - 0.20 * side, -0.0880 - 0.20 * side, y)
                skin *= 1 - 0.30 * lips
                skin *= 1 - 0.74 * ramp(0.0032, 0.0008, abs(y - mouth)) * ramp(0.056, 0.044, side)
                # mày thưa, bạc, cụp xuống phía đuôi
                brow = EYE_Y + 0.0465 - 2.6 * (side - 0.060) ** 2 - 0.10 * max(0, side - 0.07)
                hair = 0.55 + 0.45 * math.sin(x * 900 + y * 1500 + 2 * pores[k])
                skin *= 1 - 0.46 * hair * ramp(0.0085, 0.0015, abs(y - brow)) \
                    * ramp(0.022, 0.036, side) * ramp(0.118, 0.092, side)
                # vài đốm đồi mồi
                for sx, sy, r in ((-0.112, 0.012, 0.005), (0.095, -0.045, 0.004),
                                  (0.121, 0.030, 0.006), (-0.040, 0.105, 0.004)):
                    skin *= 1 - 0.20 * ramp(r, r * 0.4, math.hypot(x - sx, y - sy))
                v += (skin - v) * ramp(half + 0.002, half - 0.002, side)

                # mắt
                sign = -1 if x < 0 else 1
                t = (x - sign * EYE_X) * sign / EYE_HALF         # -1 đầu mắt, 1 đuôi mắt
                if abs(t) < 1.25 and abs(y - EYE_Y) < 0.04:
                    curve = max(0.0, 1 - t * t)
                    top = EYE_Y + 0.0215 * curve ** 0.75 - 0.0035 * t
                    low = EYE_Y - 0.0140 * curve ** 0.9 - 0.0035 * t
                    if abs(t) < 1:
                        inside = ramp(top + 0.0012, top - 0.0012, y) \
                            * ramp(low - 0.0012, low + 0.0012, y)
                        ball = 0.83 - 0.26 * t * t - 0.40 * ramp(0.013, 0.0, top - y)
                        cx = sign * EYE_X + gaze
                        away = math.hypot(x - cx, y - EYE_Y - 0.0035)
                        iris = 0.17 + 0.12 * ramp(0.004, -0.016, y - EYE_Y) \
                            - 0.12 * ramp(IRIS * 0.72, IRIS, away)
                        iris *= ramp(0.0085, 0.0105, away)
                        ball += (max(0.02, iris) - ball) * ramp(IRIS + 0.0012, IRIS - 0.0012, away)
                        spark = math.hypot(x - cx + 0.0075, y - EYE_Y - 0.0115)
                        ball += (0.95 - ball) * ramp(0.0042, 0.0022, spark)
                        v += (ball - v) * inside
                    lid = ramp(0.0040, 0.0012, abs(y - top - 0.0008)) * ramp(1.16, 0.95, abs(t))
                    v *= 1 - 0.80 * lid
                    v *= 1 - 0.38 * ramp(0.0022, 0.0006, abs(y - low + 0.0006)) \
                        * ramp(1.05, 0.9, abs(t))
                    crease = top + 0.0100 + 0.002 * t
                    v *= 1 - 0.42 * ramp(0.0026, 0.0006, abs(y - crease)) * ramp(1.2, 0.85, abs(t))

            # tóc bạc rẽ ngôi giữa, rồi khăn vấn đen
            line = 0.140 - 2.35 * side ** 1.75                   # chân tóc
            crown = math.hypot(x / 0.176, (y - 0.052) / (0.196 if y > 0.052 else 0.040))
            if crown < 1.02 and y > line - 0.004 and y > 0.010:
                strand = 0.50 + 0.10 * math.sin(side * 900 + 2 * pores[k]) \
                    + 0.08 * math.sin(side * 410 + y * 150) - 0.28 * ramp(0.004, 0, side)
                strand *= 1 - 0.40 * ramp(0.03, 0.16, x)
                v += (strand - v) * ramp(line - 0.004, line + 0.003, y) * ramp(1.02, 0.98, crown)
                edge = line + 0.021 - 0.05 * side                # mép dưới khăn
                if y > edge - 0.003:
                    # vành khăn cuộn: vải quấn chéo, sáng ở lưng cuộn
                    rim = 0.052 + 0.196 * math.sqrt(max(0.0, 1 - (x / 0.176) ** 2))
                    up = clamp((y - edge) / max(0.02, rim - edge))
                    velvet = 0.035 + 0.24 * math.exp(-((up - 0.62) / 0.24) ** 2) * (0.72 - 2.2 * x)
                    turns = math.sin((side * 0.8 + up * 0.055) * 118)
                    velvet *= 1 + 0.30 * turns
                    velvet *= 1 - 0.6 * ramp(0.10, 0.0, up)
                    v += (velvet - v) * ramp(edge - 0.003, edge + 0.001, y) * ramp(1.02, 0.985,
                                                            crown)
            v = v * (1 + 0.018 * film[k]) + 0.02
            out.append(clamp(v))
    grey = textures.to_bytes(out)
    return textures.png(n, n, 1, grey)


def chan_dung_thang():
    return portrait(0.0)


def chan_dung_liec():
    """Tròng mắt dời về -x: phía TAY TRÁI của người đứng xem, cũng là phía cửa căn 203."""
    return portrait(-GAZE)


# --- Đồ thờ -----------------------------------------------------------------------------

GOLD = "d9a441"


def aged(canvas, seed, strength=0.10):
    n = canvas.size[0]
    dirt = textures.fbm(n, 4, 5, seed, gain=0.65)
    canvas.shade([clamp(1 - strength * v, 0.55, 1.15) for v in dirt])
    return canvas


def son_mai():
    """Lưng bàn thờ: sơn đỏ, viền vàng, chữ Thọ tròn cách điệu ở giữa."""
    c = Canvas(512, 512, 2, 2, "7d1410")
    c.ellipse(0, 0.12, 0.95, 0.8, "9c1d14", soft=0.7)
    for reach, r in ((0.93, 0.016), (0.87, 0.006)):
        c.stroke([(-reach, -reach), (reach, -reach), (reach, reach), (-reach, reach),
                  (-reach, -reach)], r, GOLD)
    for sx in (-1, 1):                                           # hồi văn bốn góc
        for sy in (-1, 1):
            c.stroke([(sx * a, sy * b) for a, b in (
                (0.50, 0.80), (0.80, 0.80), (0.80, 0.50), (0.62, 0.50), (0.62, 0.66),
                (0.71, 0.66), (0.71, 0.58))], 0.013, GOLD)
    c.ellipse(0, 0.12, 0.47, 0.47, GOLD)
    c.ellipse(0, 0.12, 0.440, 0.440, "8a1711")
    for r, w in ((0.405, 0.008),):
        c.stroke(arc(0, 0.12, r, 0, 360, 48), w, GOLD)
    bars = [((0, 0.36), (0, -0.36)), ((-0.17, 0.27), (0.17, 0.27)), ((-0.25, 0.16), (0.25, 0.16)),
            ((-0.30, 0.0), (0.30, 0.0)), ((-0.25, -0.16), (0.25, -0.16)),
            ((-0.17, -0.27), (0.17, -0.27))]
    for a, b in bars:
        c.stroke([(a[0], a[1] + 0.12), (b[0], b[1] + 0.12)], 0.020, GOLD)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.stroke([(sx * 0.25, 0.12 + sy * 0.16), (sx * 0.25, 0.12 + sy * 0.075),
                      (sx * 0.13, 0.12 + sy * 0.075)], 0.017, GOLD)
    for sx in (-1, 1):                                           # mây hai bên
        for k, y in enumerate((-0.52, -0.66)):
            c.stroke([(sx * (0.12 + 0.16 * k), y)] + [(sx * px, py) for px, py in
                     arc(0.42 + 0.06 * k, y + 0.045, 0.05, -90, 200, 12)], (0.005, 0.014,
                                                            0.005), GOLD)
    return aged(c, "son_mai").png()


def hoi_van():
    """Dải hồi văn vàng trên nền đỏ, lặp theo chiều ngang."""
    c = Canvas(256, 128, 2, 1, "7d1410")
    for y in (-0.43, 0.43):
        c.stroke([(-1.1, y), (1.1, y)], 0.030, GOLD)
    for x in (-1, 0, 1):
        c.stroke([(x - 0.5, -0.26), (x - 0.5, 0.26), (x + 0.32, 0.26), (x + 0.32, -0.12),
                  (x - 0.16, -0.12), (x - 0.16, 0.06), (x + 0.10, 0.06)], 0.040, GOLD)
        c.stroke([(x - 0.5, -0.26), (x + 0.5, -0.26)], 0.040, GOLD)
    return c.png()


def men_lam():
    """Men trắng vẽ lam: mây cuộn, viền chỉ. Lặp theo chiều ngang."""
    c = Canvas(256, 128, 2, 1, "dfe3dc")
    ink = "24468a"
    for y, r in ((0.45, 0.022), (0.37, 0.010), (-0.45, 0.022), (-0.36, 0.010)):
        c.stroke([(-1.1, y), (1.1, y)], r, ink)
    for x in (-1, 0, 1):
        for turn, y in ((1, 0.04), (-1, -0.04)):
            mid = x + (0.25 if turn > 0 else 0.75) - 0.5
            spiral = [(mid + turn * (0.21 - 0.0165 * k) * math.cos(k * 0.62),
                       y + turn * (0.21 - 0.0165 * k) * math.sin(k * 0.62)) for k in range(12)]
            c.stroke(spiral, (0.008, 0.026, 0.012), ink)
            c.stroke(arc(mid, y, 0.27, 20 if turn > 0 else 200, 130 if turn > 0 else 310),
                     (0.004, 0.018, 0.004), "4a6fb3")
    return c.png()


# --- Mâm cơm ----------------------------------------------------------------------------

def bat_ga():
    """Bát con gà: gà trống đỏ đuôi đen, bụi chuối, bông mẫu đơn. Lặp theo chiều ngang."""
    c = Canvas(512, 256, 2, 1, "e6e4da")
    c.stroke([(-1.1, 0.46), (1.1, 0.46)], 0.012, "6d7f96")
    x, y = -0.42, -0.04
    for k in range(5):                                           # đuôi cong
        c.stroke(curve([(x + 0.10, y + 0.03), (x + 0.20 + 0.015 * k, y + 0.24 - 0.035 * k),
                        (x + 0.32 + 0.02 * k, y + 0.25 - 0.075 * k),
                        (x + 0.38 + 0.012 * k, y + 0.08 - 0.085 * k)]), (0.030, 0.026, 0.004),
                 "1f2a2a" if k % 2 else "2c3f3a")
    c.ellipse(x, y, 0.155, 0.105, "a8321c", 12)
    c.stroke([(x - 0.10, y + 0.02), (x - 0.16, y + 0.15), (x - 0.165, y + 0.24)],
             (0.085, 0.060, 0.042), "c4571f")
    for k in range(6):                                           # lông cổ
        c.stroke([(x - 0.17 + 0.012 * k, y + 0.20), (x - 0.19 + 0.036 * k, y + 0.03)],
                 (0.004, 0.010, 0.003), "e2a03a")
    c.stroke([(x + 0.03, y + 0.03), (x + 0.09, y - 0.02), (x + 0.14, y + 0.02)],
             (0.035, 0.040, 0.008), "23302f")
    for dx, dy in ((-0.205, 0.315), (-0.165, 0.335), (-0.125, 0.315)):
        c.ellipse(x + dx, y + dy, 0.024, 0.034, "c0211a")
    c.ellipse(x - 0.215, y + 0.185, 0.018, 0.032, "c0211a")
    c.stroke([(x - 0.205, y + 0.245), (x - 0.250, y + 0.230)], (0.016, 0.010, 0.003), "d8a030")
    c.ellipse(x - 0.180, y + 0.258, 0.009, 0.009, "101010")
    for dx in (-0.03, 0.05):
        c.stroke([(x + dx, y - 0.09), (x + dx - 0.01, y - 0.22), (x + dx - 0.055, y - 0.235)],
                 (0.016, 0.009, 0.006), "b88a2c")
    for k in range(7):                                           # cỏ dưới chân
        c.stroke([(-0.70 + 0.10 * k, -0.30), (-0.68 + 0.10 * k, -0.235)], (0.010, 0.006, 0.002),
                 "51703c")
    for tip, bend in (((0.34, 0.33), 0.03), ((0.62, 0.28), -0.03), ((0.16, 0.16), 0.05),
                      ((0.80, 0.10), -0.05)):                    # chuối
        c.stroke(curve([(0.46, -0.28), ((0.46 + tip[0]) / 2 + bend, (tip[1] - 0.28) / 2 + 0.07),
                        tip]),
                 (0.010, 0.050, 0.006), "2f5a3a")
        c.stroke(curve([(0.46, -0.28), ((0.46 + tip[0]) / 2 + bend, (tip[1] - 0.28) / 2 + 0.07),
                        tip]),
                 0.004, "7f9a63")
    for a in range(0, 360, 60):                                  # mẫu đơn
        c.ellipse(0.40 + 0.055 * math.cos(math.radians(a)),
                  -0.20 + 0.05 * math.sin(math.radians(a)),
                  0.045, 0.036, "c65f78", a)
    c.ellipse(0.40, -0.20, 0.028, 0.026, "e6b84a")
    return c.png()


def mam_nhom():
    """Mâm nhôm nhìn thẳng từ trên: hoa dập nổi, vòng tiện, vết xước. Ảnh xám."""
    n = 512
    rng = random.Random("mam")
    c = Canvas(n, n, 2, 2, "d2d2d2")
    c.fill(lambda x, y: 0.5 + 0.5 * math.sin(math.hypot(x, y) * 210), "c2c2c2")
    for r in (0.30, 0.62, 0.66, 0.86):
        for off, wide, tone in ((0, 0.010, "8f8f8f"), (-0.013, 0.005, "f4f4f4")):
            c.fill(lambda x, y: ramp(wide + 0.004, wide - 0.002, abs(math.hypot(x, y) - r - off)),
                   tone)

    def flower(x, y, size, petals):
        for k in range(petals):
            a = math.tau * k / petals
            px, py = x + size * 0.58 * math.cos(a), y + size * 0.58 * math.sin(a)
            c.ellipse(px, py, size * 0.42, size * 0.22, "8c8c8c", math.degrees(a))
            c.ellipse(px - 0.006, py + 0.006, size * 0.34, size * 0.15, "ececec", math.degrees(a))
        c.ellipse(x, y, size * 0.2, size * 0.2, "9a9a9a")
    flower(0, 0, 0.27, 8)
    for k in range(8):
        a = math.tau * (k + 0.5) / 8
        flower(0.46 * math.cos(a), 0.46 * math.sin(a), 0.125, 6)
        for flip in (0.09, -0.09):                               # dây lá uốn
            vine = []
            for q in range(9):
                r = 0.76 + flip * math.sin(q / 8 * math.pi)
                turn = a + (q / 8 - 0.5) * 0.36 + (0.2 if flip < 0 else -0.2)
                vine.append((r * math.cos(turn), r * math.sin(turn)))
            c.stroke(vine, (0.004, 0.017, 0.004), "919191")
    for _ in range(70):
        x, y, a = rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(0, math.tau)
        d = rng.uniform(0.03, 0.22)
        c.stroke([(x, y), (x + d * math.cos(a), y + d * math.sin(a))], 0.002,
                 rng.choice(("f2f2f2", "a2a2a2")), alpha=0.6)
    return aged(c, "mam/o", 0.07).png(grey=True)


# --- Bề mặt lặp -------------------------------------------------------------------------

def van_go():
    """Vân gỗ sơn cũ, ảnh xám để nhân với màu gỗ. Một ảnh = 0,25 m ngang, 0,5 m dọc."""
    n = 256
    warp = textures.fbm(n, 3, 3, "do/uon", tall=3)
    streak = textures.fbm(n, 24, 4, "do/soi", gain=0.9, tall=16)
    wear = textures.fbm(n, 4, 5, "do/mon", gain=0.65, tall=2)
    out = []
    for i, (w, s, m) in enumerate(zip(warp, streak, wear)):
        x = i % n / n
        ring = math.sin(math.tau * (6 * x + 0.7 * w))
        v = 0.76 + 0.050 * ring + 0.045 * s + 0.045 * m
        chip = clamp((0.62 * m + 0.4 * s - 1.25) / 0.25)         # chỗ tróc sáng lên
        out.append(clamp(v + 0.24 * chip))
    return textures.png(n, n, 1, textures.to_bytes(out))


def to_ong():
    """Mặt đế dép tổ ong: ô lục giác lõm. Một ảnh = một ô lặp (1 x căn 3) có hai lục giác."""
    width, height, root = 128, 256, math.sqrt(3)
    out = []
    for j in range(height):
        y = (j + 0.5) / height * root
        for i in range(width):
            x = (i + 0.5) / width
            best = 9
            for cx, cy in ((0, 0), (1, 0), (0.5, root / 2), (0, root), (1, root)):
                dx, dy = abs(x - cx), abs(y - cy)
                best = min(best, max(dx, dx * 0.5 + dy * root / 2))
            wall = ramp(0.36, 0.42, best)                        # 0.5 là đúng mép ô
            glint = 0.10 * ramp(0.33, 0.38, best) * ramp(0.42, 0.38, best)
            out.append(clamp(0.50 + 0.46 * wall - glint))
    return textures.png(width, height, 1, textures.to_bytes(out))


# --- Bìa sổ trực ------------------------------------------------------------------------

# chữ nét thẳng trong ô 4 x 6, đủ cho hai chữ trên nhãn
STROKES = {
    "S": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3), (3, 3), (4, 2), (4, 1), (3, 0), (1, 0),
           (0, 1)]],
    "Ổ": [[(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)],
          [(0.7, 7), (2, 8.1), (3.3, 7)], [(3.6, 8.2), (4.5, 8.9), (4.1, 9.7), (3.3, 9.6)]],
    "T": [[(0, 6), (4, 6)], [(2, 6), (2, 0)]],
    "R": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(2, 3), (4, 0)]],
    "Ự": [[(0, 6), (0, 1), (1, 0), (3, 0), (4, 1), (4, 6)], [(4, 5.3), (5.1, 5.8), (5.2, 7)],
          [(2, -1.7), (2, -1.8)]],
    "C": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1)]],
}


def bia_so():
    """Bìa sổ vải xanh đen, gáy đỏ, nhãn giấy ghi SỔ TRỰC."""
    c = Canvas(256, 256, 2, 2, "22304a")
    c.fill(lambda x, y: 0.5 + 0.5 * math.sin(x * 400) * math.sin(y * 400), "2a3a57")
    c.fill(lambda x, y: ramp(-0.78, -0.80, x), "7c211c")
    c.fill(lambda x, y: ramp(0.60, 0.58, abs(x - 0.10)) * ramp(0.42, 0.40, abs(y - 0.18)), "d9cda6")
    c.fill(lambda x, y: ramp(0.54, 0.53, abs(x - 0.10)) * ramp(0.36, 0.35, abs(y - 0.18))
           * (1 - ramp(0.52, 0.51, abs(x - 0.10)) * ramp(0.34, 0.33, abs(y - 0.18))), "8e2a22")
    at = -0.37
    for letter in "SỔ TRỰC":
        for line in STROKES.get(letter, ()):
            c.stroke([(at + px * 0.023, 0.18 + py * 0.023) for px, py in line], 0.011, "2b2230")
        at += 0.085 if letter == " " else 0.137
    for y in (0.05, -0.05):
        c.stroke([(-0.36, y), (0.56, y)], 0.004, "8c8266")
    c.stroke([(-0.26, 0.075), (-0.16, 0.10), (-0.10, 0.07), (0.02, 0.10), (0.12, 0.075)], 0.007,
             "28407c")
    return aged(c, "so/ban", 0.09).png()


def anh_toa_nha():
    """Mười sáu tấm ảnh đen trắng ngả vàng trên một ảnh ghép 4 x 4: mặt nhà, giếng trời, hành lang,
    cửa đóng. Mỗi ô là một góc chụp khác của cùng toà nhà."""
    c = Canvas(512, 512, 4, 4, "cfc5ab")
    rng = random.Random("anh_toa_nha")
    tone = lambda v: "%02x%02x%02x" % (round(v), round(v * 0.95), round(v * 0.84))

    def slab(x0, y0, x1, y1, grey):
        c.fill(lambda x, y: 1.0 if x0 <= x <= x1 and y0 <= y <= y1 else 0.0, tone(grey), (x0, y0, x1, y1))
    for cell in range(16):
        cx, cy = cell % 4 - 1.5, cell // 4 - 1.5
        x0, x1, y0, y1 = cx - 0.43, cx + 0.43, cy - 0.43, cy + 0.43
        kind = cell % 4
        slab(x0, y0, x1, y1, rng.uniform(34, 52))
        if kind == 0:                                            # mặt nhà năm tầng, vài ô sáng
            slab(cx - 0.30, y0, cx + 0.30, cy + 0.32, 92)
            for j in range(5):
                slab(cx - 0.32, y0 + 0.15 * j + 0.13, cx + 0.32, y0 + 0.15 * j + 0.15, 128)
                for i in range(5):
                    lit = rng.random() < 0.18
                    slab(cx - 0.26 + 0.11 * i, y0 + 0.15 * j + 0.03, cx - 0.20 + 0.11 * i,
                         y0 + 0.15 * j + 0.11, 225 if lit else 48)
        elif kind == 1:                                          # giếng trời nhìn lên
            for j in range(5):
                k = 0.43 - 0.075 * j
                slab(cx - k, cy - k, cx + k, cy + k, 58 + 16 * j)
                slab(cx - k + 0.02, cy - k + 0.02, cx + k - 0.02, cy + k - 0.02, 40 + 9 * j)
            slab(cx - 0.09, cy - 0.09, cx + 0.09, cy + 0.09, 190)
        elif kind == 2:                                          # hành lang hút sâu, cuối có người
            for j in range(6):
                k = 0.43 - 0.06 * j
                slab(cx - k, cy - k, cx + k, cy + k * 0.8, 105 - 13 * j)
            slab(cx - 0.055, cy - 0.10, cx + 0.055, cy + 0.07, 150)
            c.ellipse(cx, cy + 0.015, 0.016, 0.018, tone(12))
            slab(cx - 0.018, cy - 0.095, cx + 0.018, cy, 12)
        else:                                                    # một cánh cửa đóng và biển số
            slab(x0, y0, x1, y1, 118)
            slab(cx - 0.17, y0, cx + 0.17, cy + 0.27, 44)
            for j in range(7):
                slab(cx - 0.12, cy - 0.02 + 0.035 * j, cx + 0.12, cy + 0.035 * j, 74)
            slab(cx + 0.23, cy + 0.06, cx + 0.36, cy + 0.12, 40)
        if rng.random() < 0.35:                                  # khoanh bút đỏ
            c.stroke(arc(cx + rng.uniform(-0.14, 0.14), cy + rng.uniform(-0.12, 0.12), 0.11, 0, 350, 16),
                     0.010, "a32a20")
    return aged(c, "anh/toa_nha", 0.12).png()


# --- Màn hình tivi căn 403 ---------------------------------------------------------------

def screen(value, size=256, vignette=True):
    """Ảnh màn hình bóng hình: `value(x, y)` trả độ sáng 0..1, x và y chạy 0..1 từ góc trên trái.

    `vignette`: góc ảnh tối dần. Ảnh sẽ bị dời chỗ lúc chạy thì phải tắt, không thì bốn góc tối nhảy vào giữa."""
    rng = random.Random("man_hinh")
    red, green, blue = [], [], []
    for j in range(size):
        line = 0.86 if j % 2 else 1.0                           # dòng quét
        tear = rng.gauss(0, 0.012)
        for i in range(size):
            x, y = (i + 0.5) / size, (j + 0.5) / size
            edge = 1 - 0.55 * ramp(0.62, 1.02, math.hypot(2 * x - 1, 2 * y - 1) / 1.35) if vignette else 1.0
            v = clamp(value(x, y) + tear) * line * edge
            red.append(0.70 * v)
            green.append(0.92 * v)
            blue.append(v)
    return textures.png(size, size, 3, textures.to_bytes(red, green, blue))


def nhieu_hat():
    """Đài không có sóng: hạt trắng đen dày đặc, vài vệt ngang. tv_screen.gd dời ảnh này ngẫu nhiên nên nó lặp
    liền mạch cả hai chiều và chỗ nào cũng sáng như nhau."""
    rng = random.Random("nhieu_hat")
    streak = [0.12 if rng.random() < 0.06 else 0.0 for _ in range(64)]
    return screen(lambda x, y: 0.10 + 0.62 * rng.random() ** 1.8 + streak[int(y * 64)], vignette=False)


def hanh_lang_4():
    """Hành lang bắc tầng 4 nhìn từ góc trần phía tây như qua ống kính an ninh, và một người đứng đó.

    Dò tia vào một cái hộp dài: tường bên trái có cửa, lan can và giếng trời tối bên phải."""
    eye, wall, deep, high = (0.0, 2.55, 1.35), 0.0, 13.6, 3.2
    ahead, down = (0.985, -0.17, -0.10), 0.62
    side = (-ahead[2], 0.0, ahead[0])
    up = (-ahead[0] * ahead[1], ahead[0] ** 2 + ahead[2] ** 2, -ahead[2] * ahead[1])
    rng = random.Random("hanh_lang_4")
    doors = (2.4, 6.9, 11.7)                                    # tâm cửa 402 cũ, 403 mở, 404
    figure = (4.5, 1.12)

    def light(px, pz):                                          # ống đèn còn cháy ở đầu gần
        return 0.20 + 0.85 / (1 + 0.09 * (px - 4.2) ** 2) + 0.10 * (pz < 1)

    def value(x, y):
        a, b = (x - 0.5) * 2 * down * 1.3, (0.5 - y) * 2 * down
        ray = [ahead[k] + a * side[k] + b * up[k] for k in range(3)]
        grit = 0.86 + 0.28 * rng.random()
        # người: tấm bóng đứng thẳng, quay mặt về ống kính
        t = (figure[0] - eye[0]) / ray[0]
        py, pz = eye[1] + t * ray[1], eye[2] + t * ray[2] - figure[1]
        wide = 0.0
        if 0 < py < 1.68:
            wide = 0.095 if py > 1.44 else 0.055 if py > 1.38 else 0.23 if py > 0.72 else 0.17
            wide *= math.sqrt(max(0.0, 1 - ((py - 1.56) / 0.125) ** 2)) if py > 1.44 else 1 - 0.35 * ramp(1.22, 1.40, py)
            if py < 0.70 and abs(pz) < 0.018:
                wide = 0.0
        best = 1e9
        shade = 0.0
        if abs(pz) < wide:
            best, shade = t, (0.05 + 0.05 * (py > 1.44)) * (1 + 0.8 * ramp(0.6, 1.0, abs(pz) / wide))
        for k, at in ((2, wall), (1, 0.0), (1, high), (0, deep), (2, 2.0)):
            if abs(ray[k]) < 1e-9:
                continue
            t = (at - eye[k]) / ray[k]
            if not 0.05 < t < best:
                continue
            px, py, pz = (eye[n] + t * ray[n] for n in range(3))
            glow = light(px, pz)
            if k == 2 and at == wall:
                tone = 0.62 if py > 1.25 else 0.44
                for n, door in enumerate(doors):
                    if abs(px - door) < 0.45 and py < 2.1:
                        tone = 0.03 if n == 1 else 0.20 if abs(px - door) < 0.40 and py < 2.0 else 0.12
                if abs(px - 3.0) < 0.6 and abs(py - 2.64) < 0.035:
                    best, shade = t, 1.0
                    continue
                if abs(px - 9.9) < 0.45 and 0.75 < py < 1.2:
                    tone = 0.75 if abs(px - 9.9) < 0.06 else 0.14
            elif k == 2:                                        # lan can: thanh dọc, tay vịn; trên là giếng tối
                rail = abs(py - 1.0) < 0.04 or py < 0.10 or py < 1.0 and px % 0.16 < 0.028
                tone = 0.30 if rail else 0.0
                if not rail:
                    best, shade = t, 0.035
                    continue
            elif at == 0.0 and k == 1:
                tone = 0.42 if (int(px / 0.4) + int(pz / 0.4)) % 2 else 0.30
                far = math.hypot((px - figure[0] - 0.45) / 0.75, (pz - figure[1]) / 0.24)
                tone *= 0.35 + 0.65 * min(1.0, far)             # bóng người trên nền gạch
            else:
                tone = 0.40 if k == 1 else 0.30
            best, shade = t, tone * glow
        return clamp(shade) * grit * 0.95 + 0.05 * rng.random()
    return screen(value)


_made = {}


def png(name):
    """Mỗi tiến trình chỉ vẽ một ảnh một lần."""
    if name not in _made:
        _made[name] = globals()[name]()
    return _made[name]

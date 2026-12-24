"""Hai ảnh của cảnh xa: tấm cửa sổ dùng chung cho mọi toà nhà, và bầu trời đêm có mây.

Màu tính ở dạng tuyến tính, lúc ghi mới đổi sang sRGB.
"""
import math
import random

from ..assetgen import textures
from ..propgen.pictures import arc, ramp

# --- Tấm cửa sổ ---------------------------------------------------------------------------

SIZE = 1024
# Mỗi dải là một lớp xa gần: (hàng đầu, cạnh ô, số tầng). Bề ngang dải lặp lại, nên nhà dài mấy cũng được.
STRIPS = {"gan": (0, 32, 8), "giua": (256, 16, 16), "xa": (512, 8, 16), "rat_xa": (640, 8, 16)}
# Tường và cửa sổ trong ảnh sáng gấp đôi lúc nhìn thấy: màu đỉnh chừng 0,5 ở thân nhà, còn chân nhà thì ấm
# và sáng hơn vì ánh đèn đường.
WALL = {"gan": (0.0200, 0.0190, 0.0240), "giua": (0.0250, 0.0220, 0.0280), "xa": (0.0560, 0.0390, 0.0410),
        "rat_xa": (0.1300, 0.0780, 0.0660)}
LIT = {"gan": 0.22, "giua": 0.27, "xa": 0.33, "rat_xa": 0.30}
POWER = {"gan": 1.0, "giua": 1.0, "xa": 0.95, "rat_xa": 0.62}
TONES = ((1.0, 0.62, 0.28), (1.0, 0.70, 0.38), (1.0, 0.52, 0.20), (0.72, 1.0, 0.82), (0.85, 0.95, 0.80),
         (0.45, 0.62, 1.0))                             # bóng tròn, bóng tròn, bóng yếu, hai loại ống, tivi
CHANCE = (30, 26, 18, 12, 8, 6)
SIGN_ROW, SIGN_HIGH = 784, 64
SIGNS = {"KHÁCH SẠN": (0, 400), "RẠP HÁT": (416, 304), "TIỆM MÌ": (736, 272)}      # chữ -> (cột đầu, bề ngang)
# Hai mảng trơn, màu lấy từ đỉnh lưới. Godot giữ màu đỉnh bằng 8 bit nên màu tối phải nhân từ mảng DIM,
# viết thẳng 0,006 vào đỉnh thì chỉ còn một hai bậc.
PLAIN = 896
WHITE, DIM, DIM_LEVEL = (256, 960), (768, 960), 0.06

# chữ nét thẳng trong ô 4 x 6
LETTERS = {
    "K": [[(0, 0), (0, 6)], [(4, 6), (0, 2.6)], [(1.3, 3.6), (4, 0)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "A": [[(0, 0), (2, 6), (4, 0)], [(0.8, 2.2), (3.2, 2.2)]],
    "C": [arc(2.2, 3, 2.4, 50, 310, 10, 1.25)],
    "S": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3), (3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    "N": [[(0, 0), (0, 6), (4, 0), (4, 6)]],
    "R": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(2, 3), (4, 0)]],
    "P": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)]],
    "T": [[(0, 6), (4, 6)], [(2, 6), (2, 0)]],
    "I": [[(2, 0), (2, 6)]],
    "E": [[(4, 6), (0, 6), (0, 0), (4, 0)], [(0, 3), (3, 3)]],
    "M": [[(0, 0), (0, 6), (2, 2.5), (4, 6), (4, 0)]],
}
MARKS = {"Á": ("A", [[(1.8, 6.9), (3.0, 8.0)]]), "Ạ": ("A", [[(2, -1.3), (2, -1.4)]]),
         "Ệ": ("E", [[(0.8, 6.8), (2, 7.7), (3.2, 6.8)], [(2, -1.3), (2, -1.4)]]),
         "Ì": ("I", [[(1.0, 8.0), (2.2, 6.9)]])}
NEON = {"KHÁCH SẠN": (1.0, 0.10, 0.07), "RẠP HÁT": (0.12, 0.85, 0.75), "TIỆM MÌ": (1.0, 0.42, 0.08)}


def sign(pixels, word):
    """Chữ đèn ống trên nền tối, có quầng."""
    left, wide = SIGNS[word]
    step, size = wide / (len(word) + 0.6), 4.9
    lines = []
    for k, letter in enumerate(word):
        shapes, marks = LETTERS.get(letter, []), []
        if letter in MARKS:
            shapes, marks = LETTERS[MARKS[letter][0]], MARKS[letter][1]
        for line in [*shapes, *marks]:
            spots = [(left + step * (k + 0.55) + x * size, SIGN_ROW + 48 - y * size) for x, y in line]
            lines += list(zip(spots, spots[1:]))
    tone = NEON[word]
    for y in range(SIGN_ROW, SIGN_ROW + SIGN_HIGH):
        for x in range(left, left + wide):
            best = 99.0
            for (ax, ay), (bx, by) in lines:
                if min(ax, bx) - 9 < x < max(ax, bx) + 9:
                    dx, dy = bx - ax, by - ay
                    t = min(1, max(0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
                    best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
            core, halo = ramp(2.4, 1.0, best), 0.10 * math.exp(-best / 4)
            pixels[y * SIZE + x] = tuple(0.006 + min(1.0, t * (core + halo) + 0.35 * core * core) for t in tone)


def cua_so():
    """Các dải tường có cửa sổ, ba bảng đèn ống, và hai mảng trơn."""
    rng = random.Random("cua_so")
    pixels = [(0.0, 0.0, 0.0)] * (SIZE * SIZE)
    grain = textures.noise(SIZE, 64, 64, "thanh_pho/vua")
    for name, (top, cell, floors) in STRIPS.items():
        base, across = WALL[name], SIZE // cell
        for j in range(floors):
            dark_floor = rng.random() < 0.12
            for i in range(across):
                lit = not dark_floor and rng.random() < LIT[name]
                tone, power = rng.choices(TONES, CHANCE)[0], POWER[name] * rng.uniform(0.35, 1.0)
                if name == "gan":
                    wide, y0, y1 = rng.choice(((5, 7, 24), (7, 9, 24), (9, 8, 21), (4, 10, 20))), 0, 0
                    wide, y0, y1 = wide
                else:
                    wide, y0, y1 = 0.24 * cell, 0.26 * cell, 0.74 * cell
                half_open = rng.random() < 0.30         # một cánh khép: chỉ sáng nửa ô
                curtain = rng.uniform(0.45, 1.0)
                for y in range(cell):
                    for x in range(cell):
                        at = (top + j * cell + y) * SIZE + i * cell + x
                        shade = 1 + 0.16 * grain[at] - 0.25 * (y < cell / 16 + 0.5)       # vệt tối dưới mỗi sàn
                        colour = tuple(c * max(0.4, shade) for c in base)
                        far = abs(x + 0.5 - cell / 2)
                        inside = far <= wide and y0 <= y <= y1
                        if inside:
                            if lit and not (half_open and x > cell / 2):
                                frame = cell >= 16 and (far < 0.6 or (cell >= 32 and abs(y - (y0 + y1) / 2) < 0.7))
                                glow = power * (0.30 if frame else 1.0) * (
                                    curtain + (1 - curtain) * ramp(y0, y1, y))
                                colour = tuple(t * glow for t in tone)
                            else:
                                colour = tuple(0.45 * c for c in base)
                        elif lit and cell >= 16 and far <= wide + 3 and y1 < y <= y1 + 4:   # bệ cửa hắt sáng
                            colour = tuple(c + 0.06 * power * t for c, t in zip(colour, tone))
                        pixels[at] = colour
    for word in SIGNS:
        sign(pixels, word)
    for y in range(PLAIN, SIZE):
        for x in range(SIZE):
            pixels[y * SIZE + x] = (1.0, 1.0, 1.0) if x < SIZE // 2 else (DIM_LEVEL,) * 3
    return save(pixels, SIZE, SIZE)


def save(pixels, width, height, dither=None):
    rows = [[gamma(p[k]) for p in pixels] for k in range(3)]
    if dither:
        rng = random.Random(dither)
        rows = [[v + rng.uniform(-0.5, 0.5) / 255 for v in row] for row in rows]
    return textures.png(width, height, 3, textures.to_bytes(*rows))


def gamma(v):
    v = min(1.0, max(0.0, v))
    return v * 12.92 if v < 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


# --- Bầu trời -------------------------------------------------------------------------------

SKY = (1024, 512)
SKY_SCALE = 0.45                   # ảnh lưu sáng gấp 1 / số này để khỏi vỡ bậc màu; energy_multiplier nhân lại
DOWNTOWN = 262.0                    # hướng trung tâm, độ: 0 là nam (+Z), 90 là đông (+X), 270 là tây (-X)
GLOWS = ((DOWNTOWN, 46.0, 1.0), (150.0, 34.0, 0.34), (20.0, 40.0, 0.42))     # (hướng, bề rộng, sức) các quầng sáng


def glow_at(turn):
    """Quầng sáng thành phố ở chân trời theo hướng, 0 tới chừng 1."""
    total = 0.16
    for middle, wide, power in GLOWS:
        off = (turn - middle + 180) % 360 - 180
        total += power * math.exp(-(off / wide) ** 2)
    return total


def direction(u, v):
    """Hướng nhìn của một điểm ảnh, theo SKY_COORDS của Godot 4.8 (sky.glsl): atan2(x, -z), acos(y)."""
    turn, down = math.tau * u, math.pi * v          # u = 0 là bắc (-Z), 0,25 là đông (+X)
    return (math.sin(turn) * math.sin(down), math.cos(down), -math.cos(turn) * math.sin(down))


def cloud_field(size=1024):
    """Hai lớp nhiễu trên mặt phẳng mây; tuần hoàn nên lấy mẫu ở đâu cũng được."""
    big = textures.fbm(size, 7, 6, "may/lon", gain=0.55)
    thin = textures.fbm(size, 19, 5, "may/nho", gain=0.6)
    return size, [0.72 * a + 0.28 * b for a, b in zip(big, thin)]


def may_dem():
    """Mây thấp bị đèn thành phố hắt từ dưới lên: cam ở chân trời phía trung tâm, tím xanh trên cao."""
    width, height = SKY
    size, field = cloud_field()

    def sample(x, z):
        x, z = x % 1 * size, z % 1 * size
        i, j = int(x), int(z)
        a, b = x - i, z - j
        i1, j1 = (i + 1) % size, (j + 1) % size
        i, j = i % size, j % size
        return ((field[j * size + i] * (1 - a) + field[j * size + i1] * a) * (1 - b)
                + (field[j1 * size + i] * (1 - a) + field[j1 * size + i1] * a) * b)
    pixels = []
    for y in range(height):
        for x in range(width):
            dx, dy, dz = direction((x + 0.5) / width, (y + 0.5) / height)
            turn = math.degrees(math.atan2(dx, dz)) % 360
            glow = glow_at(turn)
            up = max(0.0, dy)
            warm = (0.420 * glow, 0.180 * glow, 0.080 * glow)
            low = math.exp(-up * 7.5)                               # dải sáng sát chân trời
            wide = math.exp(-up * 2.1)
            base = [0.0045 + 0.0060 * wide + w * (0.72 * low + 0.12 * wide) for w in warm]
            base[1] += 0.0004
            base[2] += 0.0052 + 0.0035 * wide
            if dy > 0:
                # trần mây phẳng: càng gần chân trời đám mây càng dẹt và dày đặc
                far = 1 / (dy + 0.10)
                c = sample(0.5 + dx * far * 0.075, 0.5 + dz * far * 0.075)
                edge = sample(0.5 + dx * far * 0.075 + 0.012 * math.sin(math.radians(DOWNTOWN)),
                              0.5 + dz * far * 0.075 + 0.012 * math.cos(math.radians(DOWNTOWN)))
                cover = ramp(-0.55, 0.95, c)
                rim = min(1.0, max(0.0, 0.5 + 0.55 * (c - edge)))   # mép mây quay về trung tâm sáng hơn
                lit = (0.35 + 0.65 * rim) * (0.30 * low + 0.62 * wide + 0.10)
                fade = ramp(0.0, 0.10, dy)
                hue = (0.178, 0.094, 0.066)
                extra = [cover * lit * fade * (0.30 + glow) * h for h in hue]
                hole = 1 - 0.45 * (1 - cover) * fade                # khoảng hở giữa mây tối hẳn
                base = [b * hole + e for b, e in zip(base, extra)]
            else:
                deep = math.exp(dy * 9)
                base = [b * (0.25 + 0.75 * deep) for b in base]
            pixels.append(tuple(b / SKY_SCALE for b in base))
    return save(pixels, width, height, "may/hat")

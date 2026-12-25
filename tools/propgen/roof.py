"""Đồ trên sân thượng: bồn nước, dây phơi, quần áo phơi, ăng-ten, ghế bố, vũng nước.

Quần áo phơi và áo dài dùng assets/materials/vai_phoi.tres (vải đung đưa bằng shader), nên màu nằm hết ở đỉnh
và điểm treo ở độ cao HANG so với gốc món.
"""
import math
import random

from .alley import BE_TONG, dyed, tone
from .common import GO_MOC, SAT_DEN, THEP, Joiner, rust, wood
from .mesh import Material, Mesh, Shape, box, curve, lathe, rod, tube
from .street import slab

HANG = 1.95                         # cao của dây phơi
LINES = (-0.62, 0.0, 0.62)          # ba sợi dây, theo z
SPAN = 2.2                          # nửa chiều dài dây
VAI = Material("vai_phoi", "ffffff", 0.9)


TON_BON = Material("ton_bon", "9aa09c", 0.45, 0.5)
TANK_R, TANK_FOOT, TANK_TOP, TANK_SIDES = 0.66, 1.57, 2.93, 36


def tank_side():
    """Đường (bán kính, y) của bồn, từ đáy lên nắp."""
    r, y0, y1 = TANK_R, TANK_FOOT, TANK_TOP
    side = [(0, y0), (r, y0)]
    for k in range(5):                                               # gân dập
        y = y0 + 0.12 + 0.26 * k
        side += [(r, y), (r + 0.018, y + 0.02), (r + 0.018, y + 0.05), (r, y + 0.07)]
    return side + [(r, y1), (r + 0.03, y1 + 0.005), (r + 0.02, y1 + 0.03), (0.16, y1 + 0.17), (0.16, y1 + 0.21), (0, y1 + 0.22)]


def tank_tint(p):
    """Màu nhân của tôn bồn: gỉ và vệt nước chảy dọc."""
    wash = 0.62 + 0.38 * abs(math.sin(5 * math.atan2(p[0], p[2]) + 0.6 * math.sin(3 * p[1])))
    return tuple(a * wash for a in rust("bon_nuoc", 0.1)(p))


def bon_nuoc():
    """Bồn tôn tròn trên giàn sắt, thang và ống nước."""
    out, old = Mesh(), rust("bon_nuoc", 0.1)
    h, deck = 0.70, TANK_FOOT - 0.02
    frame = [box((x - 0.035, x + 0.035), (0, deck), (z - 0.035, z + 0.035), 0.004) for x in (-h, h) for z in (-h, h)]
    for y in (0.35, deck - 0.07):
        frame += [box((-h + 0.035, h - 0.035), (y, y + 0.06), (z - 0.02, z + 0.02)) for z in (-h, h)]
        frame += [box((x - 0.02, x + 0.02), (y, y + 0.06), (-h + 0.035, h - 0.035)) for x in (-h, h)]
    far, tall = 2 * h - 0.07, deck - 0.49
    for side in (-1, 1):                                             # giằng chéo
        for n, turn in enumerate((0, 90, 180, 270)):
            strap = box((-math.hypot(far, tall) / 2 + 0.03, math.hypot(far, tall) / 2 - 0.03), (-0.016, 0.016),
                        (0.0, 0.006)).turn("z", side * math.degrees(math.atan2(tall, far)))
            frame.append(strap.move(0, 0.41 + tall / 2, h + 0.004 * side).turn("y", turn))
    frame += [box((-h - 0.06, h + 0.06), (deck - 0.01, deck + 0.02), (-h - 0.06 + 0.31 * k, -h - 0.06 + 0.31 * k + 0.28))
              for k in range(5)]
    out.add("than", SAT_DEN, *(s.paint(old) for s in frame))
    side, y1 = tank_side(), TANK_TOP
    out.add("than", TON_BON, lathe(side, TANK_SIDES).paint(tank_tint))
    # thang tựa, ống lên xuống
    ladder = [rod((x, 0, h + 0.16), (x, deck + 0.9, h + 0.04), 0.014, 6) for x in (-0.17, 0.17)]
    ladder += [rod((-0.17, 0.25 + 0.28 * k, h + 0.16 - 0.12 * (0.25 + 0.28 * k) / (deck + 0.9)),
                    (0.17, 0.25 + 0.28 * k, h + 0.16 - 0.12 * (0.25 + 0.28 * k) / (deck + 0.9)), 0.010, 6) for k in range(8)]
    out.add("than", THEP, *(s.paint(old) for s in ladder),
            tube([(0.45, 0.0, -h - 0.10), (0.45, y1 - 0.2, -h - 0.10), (0.45, y1 - 0.14, -h - 0.04), (0.45, y1 - 0.14, -0.45)], 0.02, 8).paint(old))
    return out


def gian_phoi():
    """Hai trụ chữ T và ba sợi dây kẽm."""
    out, old = Mesh(), rust("gian_phoi", 0.05)
    for x in (-SPAN, SPAN):
        out.add("than", SAT_DEN, rod((x, 0, 0), (x, HANG + 0.03, 0), 0.024, 8).paint(old),
                box((x - 0.018, x + 0.018), (HANG - 0.02, HANG + 0.02), (-0.72, 0.72), 0.004).paint(old))
        out.add("than", BE_TONG, lathe([(0, 0), (0.15, 0), (0.13, 0.12), (0, 0.13)], 12).move(x, 0, 0))
    for z in LINES:
        out.add("than", SAT_DEN, tube([(SPAN * (k / 5 - 1), HANG + 0.022 - 0.035 * (1 - (k / 5 - 1) ** 2), z)
                                       for k in range(11)], 0.0035, 4))
    return out


def hung(x, z, wide, tall, colour, seed, columns=8, rows=9, flare=0.0, shape=None, base=0.0):
    """Một tấm vải treo từ dây. `shape(u, v)`: nửa bề ngang nhân thêm; v = 0 ở gấu."""
    rng = random.Random(seed)
    a, b = rng.uniform(0, 6), rng.uniform(5, 9)

    def spot(lift):
        def at(u, v):
            half = wide / 2 * (1 + flare * (1 - v)) * (shape(v) if shape else 1)
            fold = 0.030 * math.sin(b * u * 2 + a + 1.5 * (1 - v)) * (1 - v) ** 0.7
            return (x + (2 * u - 1) * half, HANG - 0.012 - base - tall * (1 - v), z + fold + lift)
        return at
    made, dark = slab(spot(0.004), spot(-0.004), columns, rows).soft(75), tone(colour)
    folds = lambda p: 0.72 + 0.28 * math.sin(b * 2 * ((p[0] - x) / wide + 0.5) + a + 1.2)
    return made.paint(lambda p: tuple(c * folds(p) for c in dark))


def shirt(x, z, colour, seed, wide=0.50, tall=0.66, sleeve=0.24):
    """Áo kẹp ở vai, tay buông hai bên."""
    parts = [hung(x, z, wide, tall, colour, seed, 6, 6)]
    for side in (-1, 1):
        parts.append(hung(x + side * (wide / 2 + 0.055), z, 0.13, sleeve, colour, f"{seed}{side}", 2, 4))
    return parts


def trousers(x, z, colour, seed, tall=0.98):
    return [hung(x, z, 0.40, 0.26, colour, seed, 6, 3),
            *(hung(x + side * 0.105, z, 0.175, tall - 0.26, colour, f"{seed}{side}", 3, 7, base=0.255) for side in (-1, 1))]


def pegs(spots):
    return [dyed(box((x - 0.006, x + 0.006), (HANG - 0.035, HANG + 0.045), (z - 0.010, z + 0.010)), "a88752") for x, z in spots]


def do_phoi():
    """Quần áo, khăn, tấm ra trải giường trên hai dây ngoài. Dây giữa để cho áo dài."""
    out, near, back = Mesh(), LINES[2], LINES[0]
    parts = [hung(-1.35, near, 1.35, 1.52, "b9b6a6", "ra", 12, 9), *shirt(0.02, near, "7f95a3", "a1"),
             *shirt(0.82, near, "a8584c", "a2", 0.42, 0.52, 0.17), *trousers(1.52, near, "3f4a55", "q1"),
             hung(-1.62, back, 0.55, 0.92, "8d9a72", "khan", 6, 7), *trousers(-0.98, back, "5a4d42", "q2", 0.9),
             hung(-0.02, back, 1.05, 1.40, "9a8fa0", "men", 10, 9), *shirt(1.05, back, "c9c1ab", "a3"),
             hung(1.75, back, 0.42, 0.70, "a9773f", "khan2", 5, 6)]
    parts += pegs([(x, near) for x in (-1.98, -1.35, -0.72, -0.16, 0.20, 0.66, 0.98, 1.38, 1.66)]
                  + [(x, back) for x in (-1.85, -1.39, -1.12, -0.84, -0.48, 0.44, 0.86, 1.24, 1.58, 1.92)])
    out.add("than", VAI, *parts)
    return out


def ao_dai():
    """Một chiếc áo dài trắng ngà phơi riêng, treo móc: node riêng để một sai lệch cho nó bay ngược gió."""
    out, white = Mesh(), "e6e0d0"
    body = lambda v: 0.80 + 0.20 * abs(2 * v - 1) ** 1.3
    parts = [hung(0, 0, 0.42, 0.62, white, "than_ao", 8, 8, shape=body, base=0.075),
             hung(0, 0.012, 0.36, 0.80, white, "ta_truoc", 8, 9, flare=0.38, base=0.69),
             hung(0, -0.014, 0.36, 0.84, "d6cfbd", "ta_sau", 8, 9, flare=0.42, base=0.69)]
    for side in (-1, 1):
        parts.append(hung(side * 0.245, 0, 0.115, 0.70, white, f"tay{side}", 3, 8, base=0.085))
    parts.append(hung(0, 0, 0.11, 0.05, white, "co_ao", 3, 2, base=0.028))
    hook = tube(curve([(0.0, HANG - 0.03, 0), (0.0, HANG + 0.02, 0), (0.018, HANG + 0.035, 0), (0.03, HANG + 0.018, 0)], 4), 0.0028, 5)
    parts += [dyed(hook, "4a4a48"), dyed(rod((-0.19, HANG - 0.085, 0.0), (0.19, HANG - 0.085, 0.0), 0.007, 6), "8a6a45")]
    out.add("than", VAI, *parts)
    return out


def ang_ten():
    """Ăng-ten tivi xương cá trên cột sắt có dây néo."""
    out, old = Mesh(), rust("ang_ten", -9)
    high = 2.9
    parts = [rod((0, 0, 0), (0, high, 0), 0.016, 6), rod((0, high - 0.12, -0.8), (0, high - 0.12, 0.8), 0.010, 6)]
    parts += [rod((-w, high - 0.12, z), (w, high - 0.12, z), 0.005, 5)
              for z, w in ((-0.75, 0.62), (-0.45, 0.56), (-0.12, 0.50), (0.18, 0.44), (0.46, 0.40), (0.74, 0.36))]
    parts += [rod((0, high * 0.6, 0), (0.62 * math.sin(a), 0, 0.62 * math.cos(a)), 0.002, 3)
              for a in (math.tau * k / 4 + 0.785 for k in range(4))]
    parts.append(box((-0.10, 0.10), (0, 0.012), (-0.10, 0.10)))
    out.add("than", THEP, *(p.paint(old) for p in parts))
    return out


def ghe_xep():
    """Ghế bố gập: khung gỗ chéo, tấm bạt võng. Người ngồi nhìn về +Z."""
    out = Mesh()
    piece = Joiner(out, "than", GO_MOC, lambda p: 0.55 + 0.35 * min(1, p[1] / 0.6))
    for side in (-1, 1):
        x = side * 0.27
        for (z0, y0, z1, y1), push in (((0.42, 0.0, -0.42, 0.88), 0), ((-0.40, 0.0, 0.40, 0.42), 0.034)):
            size = math.hypot(z1 - z0, y1 - y0)
            leg = wood(box((x - side * push - 0.014, x - side * push + 0.014), (0.0, size), (-0.021, 0.021), 0.003), f"{side}{push}")
            leg.turn("x", math.degrees(math.atan2(z1 - z0, y1 - y0))).move(0, y0, z0)
            low = min(c[0][1] for c in leg.corners)
            out.add("than", GO_MOC, leg.move(0, -low, 0).paint(lambda p: 0.55 + 0.35 * min(1, p[1] / 0.6)))
    for y, z in ((0.87, -0.405), (0.415, 0.375), (0.045, 0.375), (0.045, -0.36)):
        piece((-0.285, 0.285), (y - 0.016, y + 0.016), (z - 0.016, z + 0.016), 0.003)
    seat = curve([(0, 0.895, -0.415), (0, 0.56, -0.26), (0, 0.315, -0.02), (0, 0.33, 0.20), (0, 0.44, 0.385)], 4)
    count = len(seat) - 1
    at = lambda lift: (lambda u, v: ((2 * u - 1) * 0.215, seat[round((1 - v) * count)][1] + lift
                                     - 0.02 * (1 - (2 * u - 1) ** 2) * math.sin(math.pi * v), seat[round((1 - v) * count)][2] + lift))
    cloth = slab(at(0.003), at(-0.003), 6, count).soft(70)
    bands = ("55708c", "d8cdb2", "55708c")
    out.add("than", Material("bat_ghe", "ffffff", 0.9),
            cloth.paint(lambda p: tuple(c * 0.85 for c in tone(bands[min(2, int((p[0] + 0.215) / 0.1434))]))))
    return out


def vung_nuoc():
    """Vài vũng nước đọng trên mái: mặt phẳng sẫm, rất bóng, soi trời và đèn thành phố."""
    out, water = Mesh(), Material("nuoc_dong", "1a1d22", 0.06)
    for n, (x, z, a, b) in enumerate(((-0.55, 0.9, 0.62, 0.95), (0.35, -0.75, 0.48, 0.70), (0.62, 1.25, 0.26, 0.34),
                                      (-0.72, -1.25, 0.30, 0.42))):
        rng = random.Random(f"vung{n}")
        wave = [(rng.uniform(0, 6), rng.uniform(0.04, 0.13)) for _ in range(4)]
        count, shape = 36, Shape(crease=80)
        edge = []
        for k in range(count):
            t = math.tau * k / count
            r = 1 + sum(w * math.sin((m + 2) * t + p) for m, (p, w) in enumerate(wave))
            edge.append((x + a * r * math.sin(t), 0.0, z + b * r * math.cos(t)))
        for k in range(count):
            shape.tri((x, 0.0, z), edge[k], edge[(k + 1) % count])
        out.add("than", water, shape)
    return out


ALL = {f.__name__: f for f in (bon_nuoc, gian_phoi, do_phoi, ao_dai, ang_ten, ghe_xep, vung_nuoc)}

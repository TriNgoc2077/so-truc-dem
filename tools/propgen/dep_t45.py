"""Đồ trang trí thêm cho tầng 4 và tầng 5 (mốc 4).

403, nhà bé Na: cặp đi học đã soạn sẵn, thau hứng nước dột thả thuyền giấy, tranh dán thấp ngang tầm em với một
chỗ trống, và dây tivi vẫn cắm. Bức tranh thiếu nằm ở 503, trên đầu giường chú Bảy, cạnh năm vạch đếm đêm.
Hành lang tầng 4: dãy đồng hồ điện chỉ còn dây của 403, vữa rụng, khung hoa sắt gỉ. Tầng 5: chổi xô xếp ngay.

Mọi màu nằm ở đỉnh, chung một vật liệu: cả cụm đồ vặt chỉ là một lượt vẽ.
"""
import math
import random

from .common import dyed
from .glb import linear
from .mesh import (Material, Mesh, Shape, box, cross, curve, dot, extrude, lathe, rod, sub, triangulate, tube,
                   unit)
from .pictures import ramp

DO_VAT = Material("do_vat", rough=0.82)
NUOC = Material("nuoc_thau", "2a302d", 0.06)

GIAY, GIAY_CU, CHI, BANG_KEO = "ddd5ba", "cfc4a0", "2f2b2b", "b9a86c"
LAYER = 0.0009                          # các lớp giấy và nét vẽ chồng nhau cách nhau chừng này

# Chữ số viết tay trên lưới 4 x 6
DIGITS = {
    "0": [(2, 6), (0.6, 5), (0.2, 3), (0.6, 1), (2, 0), (3.4, 1), (3.8, 3), (3.4, 5), (2.2, 6)],
    "1": [(0.8, 4.6), (2.2, 6), (2.2, 0)],
    "2": [(0.4, 4.8), (1.4, 6), (3, 5.8), (3.5, 4.4), (0.3, 0), (3.8, 0.2)],
    "3": [(0.4, 5.6), (2.4, 6), (3.4, 4.7), (1.7, 3.3), (3.6, 2), (2.4, 0.1), (0.3, 0.5)],
    "4": [(2.6, 6), (0.2, 2), (3.9, 2.1), (3.0, 2.1), (3.0, 4), (3.0, 0)],
    "5": [(3.5, 6), (0.9, 5.9), (0.6, 3.4), (2.6, 3.6), (3.6, 2), (2.4, 0.1), (0.3, 0.5)],
    "6": [(3.2, 6), (0.9, 3.9), (0.4, 1.6), (1.8, 0), (3.5, 1.3), (2.6, 3), (0.8, 2.2)],
    "7": [(0.3, 5.9), (3.7, 6), (1.5, 0)],
}


def flat(points, z, colour):
    """Mảnh phẳng quay ra +Z; `points` là đa giác bất kỳ chiều nào."""
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(points, points[1:] + points[:1]))
    points = points if area > 0 else points[::-1]
    shape = Shape()
    for i, j, k in triangulate(points):
        shape.tri(*((points[n][0], points[n][1], z) for n in (i, j, k)))
    return dyed(shape, colour)


def sheet(x0, x1, y0, y1, z, colour):
    return flat([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, colour)


def line(points, wide, z, colour):
    """Nét bút liền: dải phẳng nối theo đường phân giác ở mỗi khúc gãy."""
    sides = []
    for i, p in enumerate(points):
        a, b = points[max(i - 1, 0)], points[min(i + 1, len(points) - 1)]
        ways = [unit((q[0] - r[0], q[1] - r[1], 0)) for r, q in ((a, p), (p, b)) if q != r]
        way = unit((sum(w[0] for w in ways), sum(w[1] for w in ways), 0)) if len(ways) == 1 \
            or dot(*ways) > -0.98 else ways[0]
        stretch = min(1.6, 1 / max(0.3, dot(way, ways[0])))
        n = (-way[1] * wide / 2 * stretch, way[0] * wide / 2 * stretch)
        sides.append(((p[0] + n[0], p[1] + n[1], z), (p[0] - n[0], p[1] - n[1], z)))
    shape = Shape()
    for (l0, r0), (l1, r1) in zip(sides, sides[1:]):
        for tri in ((r0, r1, l1), (r0, l1, l0)):
            if cross(sub(tri[1], tri[0]), sub(tri[2], tri[0]))[2] > 1e-8:
                shape.tri(*tri)
    return dyed(shape, colour)


def digits(text, x, y, high, z, colour, wide=None):
    """Số viết tay, góc trái dưới ở (x, y)."""
    k, made = high / 6, []
    for n, letter in enumerate(text):
        made.append(line([(x + (n * 5.4 + a) * k, y + b * k) for a, b in DIGITS[letter]],
                         wide or high * 0.13, z, colour))
    return made


def circle(x, y, r, count=12, squash=1.0):
    return [(x + r * math.cos(math.tau * k / count), y + r * squash * math.sin(math.tau * k / count))
            for k in range(count)]


def solid(points, faces, colour):
    """Khối lồi từ các mặt; tự quay mỗi mặt ra ngoài."""
    middle = tuple(sum(p[k] for p in points) / len(points) for k in range(3))
    shape = Shape(crease=25)
    for face in faces:
        ring = [points[i] for i in face]
        if dot(cross(sub(ring[1], ring[0]), sub(ring[2], ring[0])), sub(ring[0], middle)) < 0:
            ring = ring[::-1]
        for k in range(1, len(ring) - 1):
            shape.tri(ring[0], ring[k], ring[k + 1])
    return dyed(shape, colour)


def slab(x, y, z, colour, bevel=0.0):
    return dyed(box(x, y, z, bevel), colour)


def done(shapes, wall=False, out=None):
    """Gộp hết vào một mặt, đưa gốc về giữa đáy (món gắn tường: giữa cạnh đáy của mặt sau)."""
    points = [p for s in shapes for p, _, _ in s.corners]
    low, high = ([f(p[k] for p in points) for k in range(3)] for f in (min, max))
    move = (-(low[0] + high[0]) / 2, -low[1], -low[2] if wall else -(low[2] + high[2]) / 2)
    out = out or Mesh()
    out.add("than", DO_VAT, *(s.move(*move) for s in shapes))
    return out


# --- 403, nhà bé Na ---------------------------------------------------------------------

def cap_di_hoc():
    """Cặp học trò đã gài khoá, bình nước, áo trắng gấp vuông và khăn quàng đỏ: soạn sẵn cho sáng mai."""
    def belly(p):
        return p[0] * (1 + 0.10 * math.sin(math.pi * min(1, p[1] / 0.34))), p[1], p[2] * (1.12 - 0.35 * p[1])
    red, dark, blue = "a2433c", "5e2723", "34567d"
    bag = [slab((-0.14, 0.14), (0, 0.33), (-0.065, 0.065), blue, 0.028).warp(belly),
           slab((-0.115, 0.115), (0.03, 0.17), (0.055, 0.098), red, 0.016),
           slab((-0.148, 0.148), (0.20, 0.337), (0.050, 0.074), red, 0.010),
           *(slab((x - 0.011, x + 0.011), (0.135, 0.235), (0.070, 0.103), dark, 0.003) for x in (-0.07, 0.07)),
           *(slab((x - 0.015, x + 0.015), (0.150, 0.175), (0.096, 0.108), "c9b67a", 0.003) for x in (-0.07, 0.07)),
           dyed(tube(curve([(-0.045, 0.325, 0), (-0.035, 0.372, 0), (0.035, 0.372, 0), (0.045, 0.325, 0)], 4),
                     0.0065, 7), dark),
           # nhãn vở trắng viền xanh luồn ở quai, có hai dòng chữ
           slab((-0.030, 0.030), (0.236, 0.290), (0.0735, 0.0765), GIAY, 0.0008),
           line([(-0.022, 0.274), (-0.010, 0.279), (0.004, 0.272), (0.020, 0.277)], 0.003, 0.0772, "2b4a86"),
           line([(-0.022, 0.255), (-0.006, 0.260), (0.010, 0.253)], 0.003, 0.0772, "2b4a86"),
           # vở và thước thò ra ở miệng cặp
           slab((-0.10, 0.02), (0.20, 0.352), (-0.035, -0.022), "c7a94c", 0.002),
           slab((0.075, 0.098), (0.20, 0.395), (-0.030, -0.025), "d8c37a", 0.001)]
    bottle = [dyed(lathe([(0, 0), (0.030, 0), (0.033, 0.008), (0.033, 0.130), (0.022, 0.150), (0.022, 0.158)], 18),
                   "6d9aa0"),
              dyed(lathe([(0.026, 0.156), (0.026, 0.182), (0.020, 0.188), (0, 0.188)], 18), "c9d0cc")]
    for part in bottle:
        part.move(0.205, 0, 0.005)
    # áo gấp: ba lớp, cổ áo gập, khăn quàng đỏ gấp tam giác ở trên
    shirt = [slab((-0.12, 0.12), (0.012 * k, 0.012 * k + 0.0125), (-0.095 + 0.004 * k, 0.095 - 0.003 * k), "d9d8d0", 0.005)
             for k in range(3)]
    shirt += [slab((a, b), (0.034, 0.044), (-0.090, -0.045), "e6e5de", 0.004) for a, b in ((-0.062, -0.006), (0.006, 0.062))]
    scarf = extrude([(0.010, -0.078), (0.105, 0.020), (-0.105, 0.030)], 0, 0.006, 0.002).turn("x", -90).move(0, 0.0372, 0.012)
    shirt += [dyed(scarf, "b3261f")]
    for part in shirt:
        part.turn("y", -7).move(0.40, 0, 0.0)
    return done([p.turn("y", 8) for p in bag] + bottle + shirt)


def boat(length, colour, stripe):
    """Thuyền giấy gấp: thân nhọn hai đầu, cánh buồm tam giác giữa."""
    a, w, h = length / 2, length * 0.17, length * 0.26
    hull = solid([(-a, h, 0), (a, h, 0), (0, h * 0.72, w), (0, h * 0.72, -w), (-a * 0.5, 0, 0), (a * 0.5, 0, 0)],
                 [(0, 2, 4), (2, 4, 5), (2, 5, 1), (0, 3, 4), (3, 4, 5), (3, 5, 1), (0, 1, 2), (0, 1, 3)], colour)
    s, b = a * 0.48, h * 0.70
    sail = solid([(-s, b, 0), (s, b, 0), (0, b, w * 0.55), (0, b, -w * 0.55), (0, h * 2.05, 0)],
                 [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (0, 2, 1), (0, 1, 3)], stripe)
    return hull + sail


def thau_thuyen():
    """Thau nhôm hứng chỗ dột, bốn chiếc thuyền gấp bằng giấy vở."""
    out, level = Mesh(), 0.072
    basin = dyed(lathe([(0, 0), (0.150, 0), (0.160, 0.006), (0.205, 0.108), (0.222, 0.112), (0.222, 0.117), (0.202, 0.115),
                        (0.156, 0.012), (0, 0.010)], 32), "8d9290")
    out.add("than", NUOC, lathe([(0.1835, level), (0, level)], 32))
    shapes = [basin]
    for x, z, turn, size, colour in ((-0.075, 0.045, 25, 0.12, "c9c3ab"), (0.060, 0.085, -50, 0.10, "b9b29a"),
                                     (0.045, -0.075, 100, 0.13, "c4bda4")):
        shapes.append(boat(size, colour, "d6d0ba").turn("y", turn).move(x, level - 0.010, z))
    out.add("than", DO_VAT, *shapes)
    out.add("than", DO_VAT, boat(0.13, "c2bca3", "d6d0ba").turn("y", 80).move(-0.12, 0.0, -0.05)
            .move(0, level - 0.006, 0))
    return out


def person(x, y, high, body, skin="c99b78", hair="33261f", cap=None):
    """Người vẽ bút sáp: đầu tròn, thân tam giác, tay chân que."""
    k, z = high / 10, 3 * LAYER
    made = [flat([(x - 1.7 * k, y + 2.6 * k), (x + 1.7 * k, y + 2.6 * k), (x + 0.5 * k, y + 6.6 * k), (x - 0.5 * k, y + 6.6 * k)],
                 z, body),
            flat(circle(x, y + 8.0 * k, 1.5 * k), z, skin),
            *(line([(x + s * 0.8 * k, y + 2.6 * k), (x + s * 0.9 * k, y)], 0.55 * k, z, CHI) for s in (-1, 1)),
            *(line([(x + s * 0.5 * k, y + 6.0 * k), (x + s * 2.6 * k, y + 4.4 * k)], 0.55 * k, z, body) for s in (-1, 1)),
            *(flat(circle(x + s * 0.5 * k, y + 8.1 * k, 0.2 * k, 6), z + LAYER, CHI) for s in (-1, 1)),
            line([(x - 0.6 * k, y + 7.45 * k), (x, y + 7.2 * k), (x + 0.6 * k, y + 7.45 * k)], 0.25 * k, z + LAYER, "8c2a24")]
    if cap:
        made += [sheet(x - 1.5 * k, x + 1.5 * k, y + 9.0 * k, y + 10.0 * k, z + LAYER, cap),
                 sheet(x - 1.5 * k, x + 2.4 * k, y + 8.75 * k, y + 9.1 * k, z + 2 * LAYER, CHI)]
    else:
        made += [line([(x - 1.5 * k, y + 7.4 * k), (x - 1.2 * k, y + 9.1 * k), (x, y + 9.6 * k), (x + 1.2 * k, y + 9.1 * k),
                       (x + 1.5 * k, y + 7.4 * k)], 0.6 * k, z + LAYER, hair)]
    return made


def paper(wide, tall, colour=GIAY):
    """Tờ giấy vẽ, gốc ở giữa, bốn miếng băng keo ở góc."""
    made = [slab((-wide / 2, wide / 2), (-tall / 2, tall / 2), (0, LAYER), colour)]
    return made + tapes(wide, tall)


def tapes(wide, tall, z=2 * LAYER):
    made = []
    for a in (-1, 1):
        for b in (-1, 1):
            tape = sheet(-0.017, 0.017, -0.006, 0.006, 0, BANG_KEO).turn("z", -45 * a * b)
            made.append(tape.move(a * wide / 2, b * tall / 2, z))
    return made


def hang(shapes, x, y, tilt):
    return [s.turn("z", tilt).move(x, y, 0) for s in shapes]


def tranh_be_na():
    """Ba bức vẽ dán ngang tầm một đứa bé, và vệt trống bốn góc còn băng keo của bức thứ tư."""
    z = 2 * LAYER
    house = paper(0.21, 0.29)                                       # toà nhà, một ô ở tầng bốn tô vàng
    house += [sheet(-0.070, 0.070, -0.12, 0.085, z, "a9886f"), line([(-0.095, -0.12), (0.095, -0.12)], 0.006, z, "4f7440"),
              flat(circle(0.070, 0.115, 0.017), z, "d8a62c")]
    for j in range(5):
        for i in range(3):
            lit = (i, j) == (1, 3)
            house.append(sheet(-0.052 + 0.040 * i, -0.028 + 0.040 * i, -0.108 + 0.039 * j, -0.084 + 0.039 * j, z + LAYER,
                               "f0c02c" if lit else "46586a"))
    stools = paper(0.29, 0.21)                                      # Na và chú Bảy đội nón, trên hai ghế nhỏ quay vào nhau
    for x, body, high, cap in ((-0.065, "c0392f", 0.108, None), (0.065, "3d587c", 0.158, "3d587c")):
        side = -1 if x < 0 else 1
        stools += [line([(x + side * 0.030, -0.015), (x + side * 0.030, -0.085)], 0.005, z, "8a5a34"),
                   line([(x - side * 0.022, -0.050), (x - side * 0.022, -0.085)], 0.005, z, "8a5a34"),
                   line([(x - side * 0.026, -0.050), (x + side * 0.032, -0.050)], 0.006, z, "8a5a34"),
                   *person(x, -0.066, high, body, cap=cap)]
    stools.append(line([(-0.125, -0.086), (0.125, -0.086)], 0.004, z, "6d6a62"))
    rain = paper(0.29, 0.21)                                        # mưa, nước ngập, thuyền giấy
    rain += [line([(-0.13 + 0.026 * k, -0.045 + 0.008 * (k % 2)) for k in range(11)], 0.007, z, "3f73a0"),
             line([(-0.13 + 0.026 * k, -0.068 + 0.008 * ((k + 1) % 2)) for k in range(11)], 0.007, z, "3f73a0")]
    rain += [line([(x, y), (x - 0.006, y - 0.022)], 0.003, z, "5b86ab") for x, y in (
        (-0.11, 0.085), (-0.07, 0.060), (-0.03, 0.090), (0.02, 0.065), (0.055, 0.088), (0.10, 0.060), (-0.105, 0.035),
        (0.115, 0.020), (0.035, 0.035))]
    for x, k in ((-0.055, 1.0), (0.060, 0.7)):
        rain += [flat([(x - 0.038 * k, -0.014), (x - 0.022 * k, -0.036), (x + 0.022 * k, -0.036), (x + 0.038 * k, -0.014)], z + LAYER,
                      "c0392f"),
                 flat([(x - 0.017 * k, -0.013), (x + 0.017 * k, -0.013), (x, -0.013 + 0.030 * k)], z + LAYER, "e0b53a")]
    # vệt tường ít bám khói hơn ở chỗ bức bị gỡ, băng keo còn nguyên
    gone = [slab((-0.105, 0.105), (-0.145, 0.145), (0, 0.0006), "aaa58f"), *tapes(0.21, 0.29, 0.0014)]
    return done(hang(house, -0.44, 0.17, 2) + hang(stools, -0.13, 0.22, -3) + hang(rain, 0.19, 0.14, 2)
                + hang(gone, 0.49, 0.18, -1), wall=True)


def day_tivi():
    """Ổ cắm trên tường, phích còn cắm, dây chạy ra sau tivi."""
    r = 0.0035
    cord = curve([(-0.33, 0.33, 0.020), (-0.20, 0.292, r + 0.001), (-0.04, 0.270, r + 0.001), (0.03, 0.150, r + 0.001),
                  (0.075, 0.020, r + 0.002), (0.13, 0.010, 0.014), (0.165, 0.050, 0.030)], 5)
    return done([slab((0.125, 0.205), (0.030, 0.150), (0, 0.018), "b9b39c", 0.004),
                 *(slab((x, x + 0.004), (0.112, 0.128), (0.0175, 0.0188), "26241f") for x in (0.150, 0.176)),
                 slab((0.147, 0.183), (0.045, 0.082), (0.016, 0.036), "2b2a29", 0.005),
                 dyed(tube(cord, r, 6), "2b2a29")], wall=True)


# --- Hành lang tầng 4 -------------------------------------------------------------------

def dong_ho_dien_t4():
    """Bốn đồng hồ điện của tầng. Dây của 405, 406, 407 đã cắt cụt; dây của 403 vẫn chạy về phía cửa."""
    made = [slab((-0.52, 0.52), (0, 0.36), (0, 0.018), "6a5340", 0.003)]
    for k, number in enumerate(("405", "406", "407", "403")):
        x, alive = -0.375 + 0.25 * k, number == "403"
        made += [slab((x - 0.078, x + 0.078), (0.095, 0.325), (0.016, 0.088), "77796f", 0.010),
                 slab((x - 0.055, x + 0.055), (0.185, 0.305), (0.086, 0.094), "24262a", 0.004),
                 slab((x - 0.045, x + 0.045), (0.252, 0.284), (0.093, 0.0955), "d5d0bd"),
                 *(slab((x - 0.041 + 0.017 * n, x - 0.028 + 0.017 * n), (0.256, 0.280), (0.0953, 0.0962),
                        "9c2a22" if n == 4 else "1b1b1d") for n in range(5)),
                 slab((x - 0.042, x + 0.042), (0.208, 0.214), (0.093, 0.0955), "a7a8a4"),
                 slab((x - 0.040, x + 0.040), (0.118, 0.166), (0.087, 0.0895), GIAY_CU),
                 *digits(number, x - 0.030, 0.129, 0.026, 0.0901, "26324f")]
        for dx in (-0.025, 0.025):
            if alive:
                continue
            end = 0.030 + 0.012 * ((k + (dx > 0)) % 3)               # đầu dây cắt, lòi lõi đồng
            made += [dyed(rod((x + dx, 0.100, 0.045), (x + dx * 1.3, end, 0.040), 0.0042, 6), "2a2826"),
                     dyed(rod((x + dx * 1.3, end, 0.040), (x + dx * 1.34, end - 0.010, 0.040), 0.0020, 5), "b0713a")]
    for dx, y in ((-0.012, 0.0), (0.012, 0.018)):                    # hai dây sống: vòng xuống, lên rồi sang cửa 403
        made.append(dyed(tube(curve([(0.375 + dx, 0.100, 0.045), (0.385 + dx, 0.045, 0.036), (0.50 + dx, 0.030 + y, 0.026),
                                     (0.560 + dx, 0.12, 0.0062), (0.562 + dx, 0.50, 0.0052),
                                     (0.575 + dx, 0.80 - y, 0.0052), (0.64, 0.862 - y, 0.0052), (0.85, 0.866 - y, 0.0052),
                                     (1.10, 0.864 - y, 0.0052)], 4), 0.0045, 6), "2a2826" if y else "6c2f29"))
    return done(made, wall=True)


def vua_rot():
    """Mảng vữa rụng lòi gạch, đống vữa vụn dưới chân tường."""
    rng = random.Random("vua_rot")
    count = 30
    rim = [(0.50 * rng.uniform(0.62, 1.0) * math.cos(math.tau * k / count),
            1.12 + 0.42 * rng.uniform(0.62, 1.0) * math.sin(math.tau * k / count)) for k in range(count)]

    def inside(x, y):
        hit = False
        for (x0, y0), (x1, y1) in zip(rim, rim[1:] + rim[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                hit = not hit
        return hit
    made = [flat(rim, 0.0015, "5d564b")]
    # mép vữa gãy: gờ sáng dày 1 cm quanh lỗ
    lip = Shape(crease=30)
    for i in range(count):
        ring = []
        for x, y in (rim[i], rim[(i + 1) % count]):
            ring.append([(x * a, 1.12 + (y - 1.12) * a, z) for a, z in ((0.985, 0.0016), (1.01, 0.011), (1.075, 0.0))])
        a, b = ring
        for k in range(2):
            lip.quad(a[k], a[k + 1], b[k + 1], b[k])
    made.append(dyed(lip, "8f8973"))
    for j in range(13):
        y = 0.72 + 0.062 * j
        for i in range(-5, 6):
            x = 0.205 * i + (0.1025 if j % 2 else 0) + rng.uniform(-0.004, 0.004)
            a, b = x - 0.096, x + 0.096
            while a < x and not all(inside(a * 1.04, v) for v in (y, y + 0.05)):
                a += 0.024
            while b > x and not all(inside(b * 1.04, v) for v in (y, y + 0.05)):
                b -= 0.024
            if b - a > 0.045 and all(inside(u, v) for u in (a, x, b) if a <= u <= b for v in (y, y + 0.05)):
                deep = rng.uniform(0.003, 0.006)
                made.append(slab((a, b), (y, y + 0.052), (0.001, deep), rng.choice(("7d4331", "6e3b2d", "884c36", "5f3a30"))))
    for n in range(46):                                               # vữa vụn dồn sát tường
        size = rng.uniform(0.012, 0.045) * (1.35 if n < 7 else 1)
        x, z = rng.gauss(0, 0.21), size + abs(rng.gauss(0, 0.085))
        x, z = max(-0.5, min(0.5, x)), min(0.30, z)
        lump = box((-size, size), (0, size * rng.uniform(0.4, 0.9)), (-size * 0.7, size * 0.7), size * 0.15)
        made.append(dyed(lump.turn("y", rng.uniform(-35, 35)).move(x, 0, z), rng.choice(("9a937c", "8a836e", "a39c86", "7d4331"))))
    low = min(p[2] for s in made for p, _, _ in s.corners)
    assert abs(low) < 1e-6, low
    return done(made, wall=True)


def hoa_sat():
    """Khung hoa sắt cửa sổ tháo ra, dựng nghiêng vào tường, gỉ từ dưới lên."""
    paint, wide, tall = "5d7a72", 0.46, 1.22
    made = [slab(x, y, (-0.009, 0.009), paint, 0.002) for x, y in (
        ((-wide, -wide + 0.024), (0, tall)), ((wide - 0.024, wide), (0, tall)),
        ((-wide + 0.024, wide - 0.024), (0.0, 0.024)), ((-wide + 0.024, wide - 0.024), (tall - 0.024, tall)),
        ((-wide + 0.024, wide - 0.024), (0.60, 0.618)))]
    bar = lambda x: tube([(x, 0.012 + (tall - 0.024) * n / 8, 0) for n in range(9)], 0.0060, 6)
    for k in range(-2, 3):
        if k != 1:                                                    # một song đã mất
            made.append(bar(0.145 * k))
    made.append(dyed(tube([(0.145, 0.012, 0), (0.150, 0.22, 0.004), (0.185, 0.36, 0.045)], 0.0060, 6), paint))
    for y in (0.31, 0.91):
        made += [dyed(tube([(0.145 * math.sin(a) * k, y + 0.20 * math.cos(a) * k, 0.007) for a in (math.tau * n / 4 for n in range(4))],
                           0.0055, 6, loop=True), paint) for k in (1.0, 0.55)]
    sound, gone = linear(paint), linear("6e3a1f")

    def eaten(p):
        """Sơn còn ở trên, gỉ ăn từ chân lên và thành từng đốm."""
        t = ramp(0.75, 0.10, p[1]) + 0.75 * max(0, math.sin(9 * p[0] + 7 * p[1]) * math.sin(13 * p[1] + 1))
        return tuple(a + (b - a) * min(1, t) for a, b in zip(sound, gone))
    made = [s.paint(eaten) for s in made]
    return done([s.turn("x", -11) for s in made], wall=True)


# --- 503, chú Bảy -----------------------------------------------------------------------

def goc_ao_bay():
    """Thanh móc: năm chìa khoá tầng mà móc số 5 trống, áo bảo vệ trên mắc, nón và đèn pin."""
    dark, steel, blue = "4c3a2c", "9a9c9b", "465a72"
    made = [slab((-0.62, 0.62), (0.62, 0.71), (0, 0.020), dark, 0.004)]
    for k in range(5):
        x = -0.56 + 0.095 * k
        made += [dyed(tube(curve([(x, 0.655, 0.018), (x, 0.650, 0.034), (x, 0.660, 0.042)], 3), 0.0025, 6), steel),
                 slab((x - 0.014, x + 0.014), (0.674, 0.698), (0.0195, 0.0212), GIAY),
                 *digits(str(k + 1), x - 0.005, 0.679, 0.014, 0.0220, "8c2a24")]
        if k == 4:
            continue
        loop = [(x + 0.016 * math.sin(a), 0.636 + 0.016 * math.cos(a), 0.034) for a in (math.tau * n / 12 for n in range(12))]
        tone = ("b08d48", steel, "a88a55", steel)[k]
        made += [dyed(tube(loop, 0.0014, 5, loop=True), steel),
                 dyed(extrude(circle(x, 0.606, 0.015), 0.0325, 0.0355, 0.0006), tone),
                 slab((x - 0.0035, x + 0.0035), (0.545, 0.594), (0.0325, 0.0355), tone),
                 *(slab((x + 0.003, x + 0.012), (y, y + 0.006), (0.0325, 0.0355), tone) for y in (0.549, 0.561)),
                 slab((x - 0.028, x - 0.010), (0.572, 0.614), (0.0290, 0.0310), ("8c3a30", "3f6b58", "b08a34", "3d587c")[k], 0.0006)]
    # áo sơ mi bảo vệ tay ngắn trên mắc gỗ
    cx = 0.235
    made += [dyed(tube(curve([(cx, 0.655, 0.018), (cx, 0.650, 0.050), (cx, 0.662, 0.060)], 3), 0.0035, 6), steel),
             dyed(tube(curve([(cx, 0.598, 0.052), (cx, 0.640, 0.052), (cx - 0.004, 0.668, 0.052), (cx - 0.020, 0.662, 0.052)], 4),
                       0.0020, 6), steel)]
    half = [(0.050, 0.600), (0.120, 0.580), (0.205, 0.548), (0.285, 0.395), (0.212, 0.352), (0.178, 0.420), (0.182, 0.200),
            (0.192, 0.0)]
    outline = [(cx + x, y) for x, y in reversed(half)] + [(cx - x, y) for x, y in half]
    body = extrude(outline[::-1] if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(outline, outline[1:] + outline[:1])) < 0
                   else outline, 0.028, 0.072, 0.010)
    made.append(dyed(body, blue))
    front = 0.0722
    fold = "38495e"
    made += [slab((cx - 0.016, cx + 0.016), (0.004, 0.575), (0.070, 0.0745), "4e647e"),                 # nẹp áo
             *(dyed(lathe([(0.0055, 0), (0.0045, 0.0015), (0, 0.0018)], 8).turn("x", 90).move(cx, 0.05 + 0.095 * n, 0.0744), "c9c6ba")
               for n in range(6)),
             *(flat([(cx + s * 0.004, 0.560), (cx + s * 0.066, 0.545), (cx + s * 0.052, 0.606), (cx + s * 0.022, 0.612)],
                    0.0768, "54697f") for s in (-1, 1)),
             *(slab((cx + s * 0.095 - 0.040, cx + s * 0.095 + 0.040), (0.345, 0.435), (0.071, 0.0755), "4a5f78", 0.001) for s in (-1, 1)),
             *(slab((cx + s * 0.095 - 0.042, cx + s * 0.095 + 0.042), (0.415, 0.440), (0.0745, 0.0785), fold, 0.001) for s in (-1, 1)),
             # bảng tên bên trái người mặc, phù hiệu vải ở tay
             slab((cx + 0.060, cx + 0.130), (0.446, 0.466), (0.071, 0.0765), GIAY, 0.0008),
             line([(cx + 0.070, 0.456), (cx + 0.082, 0.460), (cx + 0.092, 0.453), (cx + 0.106, 0.459), (cx + 0.120, 0.455)],
                  0.003, 0.0773, "26324f"),
             flat([(cx - 0.228, 0.452), (cx - 0.200, 0.468), (cx - 0.182, 0.440), (cx - 0.214, 0.418)], front + 0.001, "b08a34"),
             *(line([(cx + s * 0.13, 0.36), (cx + s * 0.105, 0.20), (cx + s * 0.125, 0.03)], 0.004, front + 0.0004, fold) for s in (-1, 1))]
    # đèn pin treo dây
    fx = 0.575
    made += [dyed(tube(curve([(fx, 0.655, 0.018), (fx, 0.648, 0.036), (fx, 0.660, 0.044)], 3), 0.0025, 6), steel),
             dyed(tube([(fx, 0.655, 0.034), (fx, 0.575, 0.034)], 0.0018, 5), "26272a"),
             dyed(lathe([(0, 0), (0.026, 0), (0.028, 0.006), (0.028, 0.038), (0.016, 0.060), (0.016, 0.165), (0.012, 0.172), (0, 0.172)], 16)
                  .move(fx, 0.405, 0.034), "26272a")]
    # nón kết trên thanh
    dome = lathe([(0.090, 0), (0.094, 0.030), (0.080, 0.062), (0.045, 0.080), (0, 0.084)], 24)
    brim = extrude([(-0.080, 0.030), (0.080, 0.030)] + [(0.092 * math.cos(a), 0.030 + 0.075 * math.sin(a)) for a in
                                                        (math.pi * n / 10 for n in range(1, 10))], 0, 0.004, 0.001)
    cap = [dyed(dome + lathe([(0, 0), (0.090, 0)], 24), blue), dyed(brim.turn("x", 90).move(0, 0.006, 0.030), "2b3440"),
           dyed(lathe([(0.013, 0), (0.010, 0.004), (0, 0.005)], 10).turn("x", 90).move(0, 0.034, 0.0925), "b08a34")]
    made += [s.move(-0.20 + 0.0, 0.7105, 0.096) for s in cap]
    made.append(slab((-0.32, -0.08), (0.700, 0.711), (0.0, 0.185), dark, 0.003))        # tấm kệ nhỏ đỡ nón
    return done(made, wall=True)


def ban_truc_bay():
    """Bàn y như bàn trực dưới sân, bỏ quyển sổ đóng: trên bàn chú Bảy chỉ có một quyển, đang mở (so_ca_bay)."""
    from .props import ban_truc             # props.py nhập file này
    out = ban_truc()
    del out.parts["so_truc"]
    return out


def so_ca_bay():
    """Sổ của chú Bảy mở trên bàn: năm đêm đầu có chữ, đêm năm dở dòng, còn lại là dòng kẻ trống. Năm viên pin
    điện thoại đánh số xếp hàng ở mép trong. Toạ độ theo ban_truc, `done` dời về giữa (SO_BAY ở upper.py)."""
    up = []                                                           # vẽ trong mặt phẳng XY rồi đặt nằm
    half, tall = 0.190, 0.262
    ink = "28407c"
    for side in (-1, 1):
        x = sorted((side * 0.002, side * half))
        up.append(slab(x, (0, tall), (0.003, 0.0125), GIAY, 0.0015))
        for n in range(11):
            up.append(sheet(x[0] + 0.012, x[1] - 0.008, 0.0205 + 0.021 * n, 0.0215 + 0.021 * n, 0.0131, "a7b0a8"))
        up.append(sheet(*sorted((side * (0.158 if side < 0 else 0.030), side * (0.1568 if side < 0 else 0.0312))),
                        0.008, tall - 0.008, 0.0134, "b5665c"))
    up.append(slab((-half - 0.006, half + 0.006), (-0.005, tall + 0.005), (0, 0.0032), "22304a", 0.001))
    rng = random.Random("so_bay")
    for night in range(5):
        y = 0.2145 - 0.042 * night
        up += digits(str(night + 1), -0.182, y + 0.002, 0.017, 0.0139, ink, 0.0024)
        for row, end in ((0, -0.020), (1, (-0.05, -0.09, -0.03, -0.07, None)[night])):
            if end is None:
                continue
            if night == 4:
                end = -0.098                                          # bỏ dở giữa chừng
            x = -0.150
            while x < end - 0.008:
                word = min(end, x + rng.uniform(0.012, 0.028))
                steps = max(2, round((word - x) / 0.0035))
                up.append(line([(x + (word - x) * i / steps, y - 0.021 * row + 0.0030 + (0.0052 if i % 2 else 0) * rng.uniform(0.6, 1.3))
                                for i in range(steps + 1)], 0.0013, 0.0139, ink))
                x = word + 0.007
    made = [s.turn("x", -90).turn("y", 3) for s in up]
    # bút rơi ngang trang phải
    a, b = (0.050, 0.0175, -0.075), (0.165, 0.0175, -0.120)
    made += [dyed(rod(a, b, 0.0040, 8), "26272a"), dyed(tube([(0.040, 0.0175, -0.0711), a], [0.0010, 0.0038], 8), "9a9c9b")]
    made = [s.move(-0.235, 0, 0.278) for s in made]
    for n in range(5):                                                # pin điện thoại, viên thứ năm để lệch ra
        x, z, turn = -0.215 + 0.052 * n, -0.235, 0
        if n == 4:
            x, z, turn = x + 0.012, z + 0.010, 24
        cell = [slab((-0.019, 0.019), (0, 0.0055), (-0.027, 0.027), "2a2c30", 0.001),
                slab((-0.012, 0.012), (0.005, 0.0062), (-0.011, 0.017), "d8d2bd"),
                *(slab((-0.010 + 0.008 * i, -0.006 + 0.008 * i), (0.0052, 0.0061), (-0.025, -0.021), "b08d48") for i in range(3))]
        mark = [s.turn("x", -90) for s in digits(str(n + 1), -0.005, -0.010, 0.016, 0.0068, "8c2a24")]
        made += [s.turn("y", turn).move(x, 0, z) for s in cell + mark]
    return done(made)


def dau_giuong_bay():
    """Trên đầu giường chú Bảy: năm vạch đếm đêm, và bức vẽ của bé Na: chú đội nón dắt tay em, trước toà nhà."""
    z = 2 * LAYER
    draw = paper(0.21, 0.29)
    draw += [line([(-0.095, -0.105), (0.095, -0.105)], 0.007, z, "4f7440"), flat(circle(-0.070, 0.112, 0.018), z, "d8a62c"),
             *(line([(-0.070 + 0.024 * math.cos(a), 0.112 + 0.024 * math.sin(a)),
                     (-0.070 + 0.034 * math.cos(a), 0.112 + 0.034 * math.sin(a))], 0.003, z, "d8a62c")
               for a in (math.tau * (n + 0.5) / 7 for n in range(7))),
             *person(-0.030, -0.103, 0.165, "3d587c", cap="3d587c"), *person(0.045, -0.103, 0.108, "c0392f"),
             line([(0.010, -0.028), (0.018, -0.058)], 0.008, 5 * LAYER, "c99b78")]
    marks = []
    for k in range(4):
        x = 0.020 + 0.042 * k
        marks.append(line([(x + 0.004, 0.150 - 0.004 * (k % 2)), (x + 0.001, 0.080), (x - 0.003, 0.004 * (k % 3))], 0.0065, 0.0010, CHI))
    marks.append(line([(-0.012, 0.022), (0.075, 0.075), (0.172, 0.140)], 0.0070, 0.0016, CHI))
    # chấm đinh nhỏ giữ mặt sau đúng ở mặt tường
    nail = slab((0.150, 0.158), (0.176, 0.184), (0, 0.004), "6a6b69", 0.001)
    return done(hang(draw, -0.23, 0.145, -2) + marks + [nail], wall=True)


# --- Hành lang tầng 5 -------------------------------------------------------------------

def choi_xo_t5():
    """Chổi đót treo thẳng, ky hốt rác úp vào tường, xô có khăn gấp tư: xếp ngay như đo bằng thước."""
    straw, wood_ = "a98a4e", "8a6a45"
    made = [slab((-0.24, 0.10), (1.235, 1.275), (0, 0.016), "4c3a2c", 0.003),
            *(dyed(rod((x, 1.255, 0.014), (x, 1.262, 0.050), 0.003, 6), "9a9c9b") for x in (-0.17, 0.04)),
            dyed(lathe([(0, 0), (0.011, 0), (0.012, 0.72), (0.006, 0.735), (0, 0.735)], 10).move(-0.17, 0.545, 0.036), wood_)]
    head = Shape(crease=35)
    ring = lambda t: [((0.017 + 0.105 * t ** 0.8) * math.cos(a), 0.560 - 0.440 * t, (0.015 + 0.012 * t) * math.sin(a))
                      for a in (math.tau * k / 20 for k in range(20))]
    rows = [ring(k / 5) for k in range(6)]
    for upper, lower in zip(rows, rows[1:]):
        for k in range(20):
            head.quad(lower[(k + 1) % 20], lower[k], upper[k], upper[(k + 1) % 20])
    for row, way in ((rows[0], -1), (rows[-1], 1)):
        middle = tuple(sum(p[i] for p in row) / 20 for i in range(3))
        for k in range(20):
            a, b = row[k], row[(k + 1) % 20]
            head.tri(middle, *((a, b) if way > 0 else (b, a)))
    head.paint(lambda p: 0.80 + 0.20 * math.sin(p[0] * 260) - 0.25 * max(0, 0.3 - p[1]))
    made.append(dyed(head, straw).move(-0.17, 0, 0.036))
    made += [dyed(tube([(-0.17 + r * math.cos(a), y, 0.036 + r * 0.55 * math.sin(a)) for a in (math.tau * k / 14 for k in range(14))],
                       0.0035, 5, loop=True), "8c2a24") for y, r in ((0.505, 0.048), (0.465, 0.060))]
    # ky nhựa treo úp
    made += [slab((-0.055, 0.135), (0.955, 1.150), (0.010, 0.018), "3f6b58", 0.003),
             *(slab(x, (0.965, 1.150), (0.016, 0.062), "3f6b58", 0.003) for x in ((-0.055, -0.047), (0.127, 0.135))),
             slab((-0.056, 0.136), (1.143, 1.151), (0.0155, 0.072), "3f6b58", 0.003),
             slab((0.028, 0.052), (1.146, 1.272), (0.014, 0.026), "3f6b58", 0.004)]
    pail = [dyed(lathe([(0, 0), (0.092, 0), (0.098, 0.008), (0.122, 0.225), (0.129, 0.230), (0.129, 0.238), (0.119, 0.236),
                        (0.094, 0.014), (0, 0.012)], 28), "7a8f9c"),
            dyed(tube([(0.126 * math.cos(a), 0.222 - 0.05 * math.sin(a), 0.132 * math.sin(a)) for a in (math.pi * k / 12 for k in range(13))],
                      0.003, 6), "9a9c9b"),
            slab((-0.055, 0.055), (0.18, 0.252), (0.102, 0.140), "c9c4b2", 0.008)]
    made += [s.move(0.115, 0, 0.145) for s in pail]
    return done(made, wall=True)


ALL = {f.__name__: f for f in (
    cap_di_hoc, thau_thuyen, tranh_be_na, day_tivi, dong_ho_dien_t4, vua_rot, hoa_sat, goc_ao_bay, ban_truc_bay, so_ca_bay,
    dau_giuong_bay, choi_xo_t5)}

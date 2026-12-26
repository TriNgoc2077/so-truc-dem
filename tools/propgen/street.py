"""Đồ của mặt trệt, phòng bảo vệ và nhà xe. Quy ước giống props.py; tên trong ALL là tên file .glb."""
import math
import random

from . import mesh as m
from .common import (DONG, GIAY, GO_SAM, INOX, NHUA_DEN, NHUA_DO, SAT_DEN, SAT_XANH, SU, THEP, TOI, TON,
                     Joiner, rust)
from .mesh import Material, Mesh, Shape, ball, box, curve, extrude, grid, lathe, rod, tube
from .pictures import ramp

# --- Phép dựng dùng chung ---------------------------------------------------------------


def slab(front, back, columns, rows):
    """Tấm cong kín: hai mặt `front(u, v)`, `back(u, v)` và bốn mép. Nhìn từ trước u sang phải, v lên."""
    shape = grid(front, columns, rows) + grid(back, columns, rows).flip()
    for i in range(columns):
        a, b = i / columns, (i + 1) / columns
        shape.quad(front(b, 0), front(a, 0), back(a, 0), back(b, 0))
        shape.quad(front(a, 1), front(b, 1), back(b, 1), back(a, 1))
    for j in range(rows):
        a, b = j / rows, (j + 1) / rows
        shape.quad(front(1, b), front(1, a), back(1, a), back(1, b))
        shape.quad(front(0, a), front(0, b), back(0, b), back(0, a))
    return shape


def loft(rings, crease=45):
    """Nối các vòng cùng số điểm, ngược chiều kim đồng hồ khi nhìn từ phía vòng cuối."""
    shape, count = Shape(crease=crease), len(rings[0])
    for low, high in zip(rings, rings[1:]):
        for j in range(count):
            k = (j + 1) % count
            shape.quad(low[j], low[k], high[k], high[j])
    for ring, order in ((rings[0], -1), (rings[-1], 1)):
        turned = ring[::order]
        middle = tuple(sum(axis) / count for axis in zip(*ring))
        for j in range(count):
            shape.tri(middle, turned[j], turned[(j + 1) % count])
    return shape


def oval(half_a, half_b, sides=14, power=0.75):
    """Vòng bầu dục hơi vuông quanh gốc."""
    bend = lambda v: math.copysign(abs(v) ** power, v)
    return [(half_a * bend(math.cos(math.tau * k / sides)), half_b * bend(math.sin(math.tau * k / sides)))
            for k in range(sides)]


def arc_plate(radius, thick, start, end, wide, steps=11):
    """Chắn bùn: cung vành khăn quanh trục X, tâm ở gốc; góc 0 chỉ +Z, 90 chỉ lên."""
    spots = [math.radians(start + (end - start) * k / steps) for k in range(steps + 1)]
    outline = [((radius + thick) * math.cos(a), (radius + thick) * math.sin(a)) for a in spots]
    outline += [(radius * math.cos(a), radius * math.sin(a)) for a in reversed(spots)]
    return extrude(outline, -wide / 2, wide / 2, thick * 0.3).turn("y", -90)


STROKES = {                                 # nét của chữ số trong ô 0,6 x 1
    "0": [[(0.3, 1), (0.08, 0.85), (0, 0.5), (0.08, 0.15), (0.3, 0), (0.52, 0.15), (0.6, 0.5), (0.52, 0.85),
           (0.3, 1)]],
    "1": [[(0.1, 0.78), (0.34, 1), (0.34, 0)]],
    "2": [[(0.03, 0.78), (0.14, 0.95), (0.32, 1), (0.52, 0.92), (0.57, 0.72), (0.47, 0.5), (0, 0), (0.6, 0)]],
    "3": [[(0.04, 0.88), (0.28, 1), (0.52, 0.9), (0.53, 0.66), (0.26, 0.54), (0.54, 0.42), (0.58, 0.18),
           (0.3, 0), (0.02, 0.12)]],
    "4": [[(0.44, 0), (0.44, 1), (0, 0.3), (0.6, 0.3)]],
    "5": [[(0.55, 1), (0.1, 1), (0.06, 0.56), (0.32, 0.62), (0.56, 0.48), (0.57, 0.18), (0.3, 0), (0.02, 0.1)]],
    "6": [[(0.5, 0.95), (0.24, 0.85), (0.05, 0.5), (0.05, 0.2), (0.3, 0), (0.56, 0.18), (0.54, 0.44),
           (0.3, 0.56), (0.07, 0.4)]],
    "7": [[(0, 1), (0.6, 1), (0.22, 0)]],
    "8": [[(0.3, 0.54), (0.07, 0.66), (0.06, 0.88), (0.3, 1), (0.54, 0.88), (0.53, 0.66), (0.3, 0.54), (0.03, 0.4),
           (0.03, 0.13), (0.3, 0), (0.57, 0.13), (0.57, 0.4), (0.3, 0.54)]],
    "9": [[(0.1, 0.05), (0.36, 0.15), (0.55, 0.5), (0.55, 0.8), (0.3, 1), (0.04, 0.82), (0.06, 0.56), (0.3, 0.44),
           (0.53, 0.6)]],
}


def lettering(text, high, x, y, z, pen=0.13):
    """Chữ số kẻ bằng dải phẳng nhìn về +Z, giữa dòng ở x, chân ở y."""
    shape, wide = Shape(), 0.82 * high
    left = x - (wide * len(text) - 0.22 * high) / 2
    for n, letter in enumerate(text):
        for line in STROKES[letter]:
            spots = [(left + n * wide + a * high, y + b * high) for a, b in line]
            for k, ((ax, ay), (bx, by)) in enumerate(zip(spots, spots[1:])):
                far = math.hypot(bx - ax, by - ay)
                ux, uy = (bx - ax) / far * pen * high / 2, (by - ay) / far * pen * high / 2      # dọc nét
                lift = z + 0.00002 * (k % 2)                # hai nét gối đầu không trùng mặt
                ex, ey = 0.45 * ux, 0.45 * uy
                shape.quad((ax - ex + uy, ay - ey - ux, lift), (bx + ex + uy, by + ey - ux, lift),
                           (bx + ex - uy, by + ey + ux, lift), (ax - ex - uy, ay - ey + ux, lift))
    return shape


def disc(radius, thick, segments=20):
    """Đĩa dẹt nằm trên mặt tường, lưng ở z = 0."""
    return lathe([(0, 0), (radius, 0), (radius, thick * 0.7), (radius * 0.9, thick), (0, thick)],
                 segments).turn("x", 90)


# --- Cổng sắt kéo -----------------------------------------------------------------------

def folding_gate(width, high, above=0.0):
    """Cổng kéo: node "khung" (ray, song cố định phía trên) đứng yên, node "la" co lại về -X khi mở."""
    out, half = Mesh(), width / 2
    steel = Material("sat_cong", "5d7d72", 0.55, 0.2)
    tint = rust(f"cong{width}", 0.0)
    fixed = [box((-half, half), (high - 0.055, high), (-0.032, 0.032)),
             box((-half + 0.03, half - 0.03), (0, 0.008), (-0.02, 0.02)),
             *(box(sorted((side * half, side * (half - 0.026))), (0, high - 0.055), (-0.03, 0.03))
               for side in (-1, 1))]
    if above:
        count = round(width / 0.14)
        fixed += [box((-half, half), (above - 0.04, above), (-0.02, 0.02)),
                  box((-half, half), ((high + above) / 2 - 0.015, (high + above) / 2 + 0.015), (0.0085, 0.0165))]
        fixed += [rod((x, high, 0), (x, above - 0.04, 0), 0.008, 6)
                  for x in (-half + width * (k + 0.5) / count for k in range(count))]
    out.add("khung", steel, *(f.paint(tint) for f in fixed))

    out.part("la", (-half + 0.03, 0, 0))
    count = round(width / 0.105)
    first, last = -half + 0.045, half - 0.045
    xs = [first + (last - first) * k / count for k in range(count + 1)]
    leaves = [box((x - 0.008, x + 0.008), (0.022, high - 0.06), (-0.011, 0.011)) for x in xs]
    for level in (0.18, 0.50, 0.82):                         # các nẹp chéo tự co giãn
        middle, tall = level * high, 0.17
        for k in range(0, count - 1):
            wide = xs[k + 2] - xs[k]
            for side in (1, -1):
                strap = box((-math.hypot(wide, tall) / 2, math.hypot(wide, tall) / 2), (-0.008, 0.008),
                            (-0.0015, 0.0015))
                z = side * (0.0132 + 0.0032 * (k % 2))
                leaves.append(strap.turn("z", side * math.degrees(math.atan2(tall, wide)))
                              .move((xs[k] + xs[k + 2]) / 2, middle, z))
    out.add("la", steel, *(f.paint(tint) for f in leaves))
    lock = 0.98
    for side in (1, -1):                                     # tay nắm và ổ khoá treo ở mép mở
        out.add("la", steel, box((last - 0.03, last + 0.015), (lock, lock + 0.13),
                                 sorted((side * 0.0195, side * 0.0245))).paint(tint))
    out.add("la", DONG, box((last - 0.055, last - 0.012), (lock - 0.055, lock - 0.008), (0.026, 0.044), 0.004))
    out.add("la", THEP, tube(curve([(last - 0.047, lock - 0.010, 0.035), (last - 0.045, lock + 0.024, 0.035),
                                    (last - 0.022, lock + 0.024, 0.035), (last - 0.020, lock - 0.010, 0.035)],
                                   4), 0.0035, 6))
    return out


def cong_xep_140():
    """Lối cầu thang: song cố định che phần trên cho tới gần trần."""
    return folding_gate(1.4, 2.25, 3.18)


def cong_xep_200():
    return folding_gate(2.0, 2.2)


def cong_xep_240():
    return folding_gate(2.4, 2.6)


# --- Xe máy -----------------------------------------------------------------------------

SON_XE = Material("son_xe", "7d1a1c", 0.28)
CAO_SU = Material("cao_su", "1b1b1c", 0.8)
NHUA_XAM = Material("nhua_xam", "8f8d86", 0.55)
KINH_DEN = Material("kinh_den", "dcd9cc", 0.12)
DEN_HAU = Material("den_hau", "a02514", 0.25)
WHEEL, FRONT_AXLE, REAR_AXLE = 0.289, 0.60, -0.62


def wheels(out, spokes=True):
    loop = [(0.255 + 0.034 * math.cos(a), 0.036 * math.sin(a))
            for a in (math.tau * (k / 8 - 0.25) for k in range(9))]
    rim = [(0.210, -0.020), (0.228, -0.022), (0.228, 0.022), (0.210, 0.020), (0.210, -0.020)]
    for z in (FRONT_AXLE, REAR_AXLE):
        at = lambda s, z=z: s.turn("z", 90).move(0, WHEEL, z)
        out.add("than", CAO_SU, at(lathe(loop, 28)))
        out.add("than", INOX, at(lathe(rim, 28)),
                at(lathe([(0, -0.045), (0.050, -0.045), (0.056, 0), (0.050, 0.045), (0, 0.045)], 14)))
        if spokes:
            for k in range(16):
                a, b = math.tau * k / 16, math.tau * (k + (1.6 if k % 2 else -1.6)) / 16
                side = 0.030 if k % 4 < 2 else -0.030
                out.add("than", INOX, rod((side, WHEEL + 0.045 * math.sin(b), z + 0.045 * math.cos(b)),
                                          (0, WHEEL + 0.213 * math.sin(a), z + 0.213 * math.cos(a)),
                                          0.0022, 4, caps=False))


def xe_may():
    """Xe số đời 1990-2000, dựng chân chống giữa. Không nhãn hiệu. Màu thân xe là vật liệu số 0."""
    out = Mesh()
    along_z = lambda made, sides=16: loft([[(a, y + b, z) for a, b in oval(hx, hy, sides)]
                                           for z, y, hx, hy in made])
    # yếm: tấm cong ôm hai chân, mặt trong bằng nhựa xám
    def shield(depth):
        def at(u, v):
            wide = 0.150 + 0.125 * math.sin(math.pi * min(1, v * 0.86 + 0.10)) ** 1.2
            x = (2 * u - 1) * wide
            return (x, 0.30 + 0.56 * v, 0.262 + 0.075 * ramp(0.25, 1.0, v) - 1.35 * x * x - depth)
        return at
    out.add("than", SON_XE, slab(shield(0), shield(0.013), 12, 12).soft(50))
    out.add("than", SON_XE, arc_plate(0.304, 0.014, 18, 168, 0.105).move(0, WHEEL, FRONT_AXLE))
    out.add("than", SON_XE, along_z([(0.285, 0.735, 0.085, 0.120), (0.345, 0.740, 0.080, 0.112),
                                     (0.395, 0.745, 0.052, 0.080), (0.415, 0.745, 0.020, 0.040)]))
    # thân sau: hai ốp hông vuốt lên đuôi
    out.add("than", SON_XE, along_z([
        (-0.945, 0.752, 0.040, 0.024), (-0.900, 0.745, 0.062, 0.036), (-0.76, 0.710, 0.098, 0.062),
        (-0.58, 0.655, 0.122, 0.092), (-0.40, 0.590, 0.132, 0.125), (-0.22, 0.545, 0.115, 0.135),
        (-0.11, 0.510, 0.075, 0.110), (-0.07, 0.500, 0.045, 0.075)]))
    out.add("than", SON_XE, tube(curve([(0, 0.640, 0.262), (0, 0.480, 0.140), (0, 0.430, 0.0),
                                        (0, 0.470, -0.12)], 4), 0.062, 12))
    # đầu xe
    across = [(-0.215, 0.022, 0.024), (-0.15, 0.034, 0.042), (-0.075, 0.050, 0.066), (0, 0.056, 0.074),
              (0.075, 0.050, 0.066), (0.15, 0.034, 0.042), (0.215, 0.022, 0.024)]
    out.add("than", SON_XE, loft([[(x, 0.972 - 0.35 * x * x + a, 0.315 - 0.55 * x * x + b)
                                   for a, b in oval(hy, hz, 14, 0.85)] for x, hy, hz in across]))
    out.add("than", NHUA_XAM, slab(shield(0.0135), shield(0.022), 12, 12).soft(50),
            along_z([(-0.20, 0.352, 0.100, 0.020), (0.0, 0.352, 0.112, 0.022), (0.20, 0.362, 0.112, 0.022)], 10))
    out.add("than", KINH_DEN, lathe([(0.060, 0), (0.054, 0.016), (0.034, 0.028), (0, 0.033)], 20)
            .turn("x", 90).move(0, 0.968, 0.380),
            box((-0.095, 0.095), (0.485, 0.620), (-0.952, -0.946)))             # tấm biển để trắng
    out.add("than", INOX, lathe([(0.052, -0.014), (0.066, -0.014), (0.068, 0.004), (0.058, 0.008)], 20)
            .turn("x", 90).move(0, 0.968, 0.378))
    out.add("than", DEN_HAU, box((-0.052, 0.052), (0.690, 0.742), (-0.962, -0.915), 0.008),
            *(ball(0.021, 10, 6).move(x, y, z) for x in (-0.125, 0.125)
              for y, z in ((0.905, 0.365), (0.675, -0.870))))
    # yên và các phần đen
    out.add("than", CAO_SU, along_z([(-0.755, 0.785, 0.075, 0.022), (-0.70, 0.785, 0.108, 0.036),
                                     (-0.52, 0.770, 0.128, 0.046), (-0.32, 0.732, 0.122, 0.050),
                                     (-0.14, 0.715, 0.088, 0.046), (-0.045, 0.690, 0.048, 0.028)]),
            arc_plate(0.306, 0.010, 30, 178, 0.085).move(0, WHEEL, REAR_AXLE),
            box((-0.070, 0.070), (1.012, 1.032), (0.255, 0.335), 0.006),
            box((-0.128, -0.108), (0.250, 0.345), (-0.62, -0.06), 0.008),        # hộp xích
            box((-0.012, 0.012), (0.46, 0.70), (-0.945, -0.915)),
            rod((0, 0.780, 0.320), (0, 0.950, 0.315), 0.030, 10),                 # cổ lái
            rod((-0.225, 0.262, 0.045), (0.225, 0.262, 0.045), 0.013, 8))
    for side in (-1, 1):
        x = side
        out.add("than", CAO_SU, rod((x * 0.205, 0.960, 0.292), (x * 0.335, 0.948, 0.236), 0.0165, 10),
                rod((x * 0.062, 0.700, 0.420), (x * 0.062, WHEEL, FRONT_AXLE), 0.017, 8),
                rod((x * 0.118, 0.395, -0.565), (x * 0.118, 0.560, -0.480), 0.023, 8),
                lathe([(0, -0.008), (0.044, -0.008), (0.052, 0), (0.046, 0.007), (0, 0.007)], 16)
                .scale(1.15, 1, 0.8).turn("x", 82).move(x * 0.262, 1.112, 0.245))
        out.add("than", INOX, rod((x * 0.155, 0.985, 0.30), (x * 0.252, 1.080, 0.252), 0.0045, 6),
                rod((x * 0.175, 0.955, 0.335), (x * 0.320, 0.945, 0.282), 0.004, 6),
                rod((x * 0.118, WHEEL, REAR_AXLE), (x * 0.118, 0.600, -0.460), 0.010, 6),
                rod((x * 0.050, 0.250, -0.10), (x * 0.150, 0.011, -0.17), 0.010, 6))
    # máy, xi lanh nằm có cánh tản nhiệt, ống xả, bốt sau
    out.add("than", THEP, box((-0.095, 0.095), (0.215, 0.385), (-0.13, 0.115), 0.030),
            *(lathe([(0, 0), (0.070, 0), (0.062, 0.020), (0, 0.024)], 18).turn("z", -90 * side)
              .move(side * 0.093, 0.300, 0.02) for side in (-1, 1)),
            *(lathe([(0, 0), (0.062, 0), (0.062, 0.006), (0, 0.006)], 14).turn("x", 90)
              .move(0, 0.330, 0.120 + 0.016 * k) for k in range(6)),
            rod((0, 0.330, 0.10), (0, 0.330, 0.225), 0.045, 12))
    pipe = curve([(0.030, 0.285, 0.21), (0.095, 0.205, 0.13), (0.125, 0.190, -0.05), (0.140, 0.215, -0.30),
                  (0.150, 0.262, -0.60), (0.156, 0.300, -0.84)], 3)
    out.add("than", INOX, tube(pipe, [0.014] * 9 + [0.018, 0.030, 0.036, 0.037, 0.036, 0.034, 0.026], 12),
            tube(curve([(0.092, 0.700, -0.62), (0.090, 0.822, -0.72), (0.086, 0.826, -0.90), (0, 0.828, -0.985),
                        (-0.086, 0.826, -0.90), (-0.090, 0.822, -0.72), (-0.092, 0.700, -0.62)], 3), 0.008, 6))
    wheels(out)
    return out


def xe_may_phu_bat():
    """Xe phủ bạt: tấm bạt được thả rơi lên các khối xấp xỉ chiếc xe; dưới mép bạt ló hai bánh."""
    out = Mesh()
    blocks = [((-0.33, 0.90, 0.22), (0.33, 1.02, 0.36)), ((-0.23, 0.35, 0.18), (0.23, 0.90, 0.30)),
              ((-0.06, 0.0, 0.31), (0.06, 0.60, 0.89)), ((-0.13, 0.20, -0.72), (0.13, 0.80, -0.06)),
              ((-0.10, 0.45, -0.98), (0.10, 0.82, -0.60)), ((-0.29, 1.02, 0.22), (-0.23, 1.14, 0.27)),
              ((0.23, 1.02, 0.22), (0.29, 1.14, 0.27))]
    wide, tall = 1.95, 3.05
    rows = m.drape(lambda u, v: ((u - 0.5) * wide, 1.20, -0.02 + (0.5 - v) * tall), wide, tall, 34, 46, blocks,
                   lambda u, v: False, steps=150, gap=0.012, grip=0.8)
    squeeze = lambda a, free, most: a if abs(a) < free else math.copysign(      # dây chằng kéo bạt ôm vào xe
        free + (most - free) * math.tanh((abs(a) - free) / (most - free)), a)
    rows = [[(squeeze(x, 0.30, 0.46), y, squeeze(z + 0.03, 0.80, 1.06) - 0.03) for x, y, z in row] for row in rows]
    tarp = Material("bat_nhua", "3c5664", 0.42, two_sided=True)
    sheet = grid(lambda u, v: rows[round(v * 46)][round(u * 34)], 34, 46).soft(70)
    dust = lambda p: 0.60 + 0.40 * ramp(0.05, 0.75, p[1]) + 0.05 * math.sin(9 * p[0] + 4 * p[2])
    out.add("than", tarp, sheet.paint(dust))
    wheels(out, spokes=False)
    out.add("than", CAO_SU, box((-0.095, 0.095), (0.215, 0.70), (-0.60, 0.115), 0.02),
            *(rod((x, 0.250, -0.10), (x * 3, 0.011, -0.17), 0.010, 6) for x in (-0.05, 0.05)))
    return out


def lop_xe():
    """Chồng ba lốp cũ."""
    out, rng = Mesh(), random.Random("lop")
    loop = [(0.250 + 0.040 * math.cos(a), 0.044 + 0.044 * math.sin(a))
            for a in (math.tau * (k / 10 - 0.25) for k in range(11))]
    for k in range(3):
        out.add("than", CAO_SU, lathe(loop, 30).move(rng.uniform(-0.012, 0.012) * (k > 0), 0.086 * k,
                                                     rng.uniform(-0.012, 0.012) * (k > 0))
                .paint(lambda p: 0.75 + 0.25 * math.sin(6 * p[0]) * math.sin(5 * p[2])))
    return out


SLOT_X, SLOT_STEP, SLOTS = -8.0, -1.0, 9          # ô số 1 sát lối vào, mỗi dãy 9 ô

SLOTS_MIDDLE = SLOT_X + SLOT_STEP * (SLOTS - 1) / 2


def slot(number):
    """(x, phía) của ô xe: 1..9 dọc tường bắc (-1), 10..18 dọc tường nam (1)."""
    return SLOT_X + SLOT_STEP * ((number - 1) % SLOTS), -1 if number <= SLOTS else 1


def vach_xe():
    """Vạch và số ô xe sơn trên nền; gốc ở giữa hai dãy (x = SLOTS_MIDDLE, z = 0)."""
    out, paint = Mesh(), Material("son_vach", "e0d49c", 0.75)
    worn = lambda p: 0.74 + 0.24 * math.sin(7.3 * p[0] + 2 * p[2]) * math.sin(5.1 * p[2] - p[0])
    for number in range(1, 2 * SLOTS + 1):
        x, side = slot(number)
        digits = lettering(str(number), 0.30, 0, 0, 0, 0.16).turn("x", -90)
        if side > 0:
            digits.turn("y", 180)
        out.add("than", paint, digits.move(x - SLOTS_MIDDLE, 0, side * 3.55).paint(worn))
    for side in (-1, 1):
        for k in range(SLOTS + 1):
            x = SLOT_X + SLOT_STEP * (k - 0.5) - SLOTS_MIDDLE
            out.add("than", paint, grid(lambda u, v: (x + (u - 0.5) * 0.06, 0,
                                                      side * 4.85 + (0.5 - v) * 2.0), 1, 8).paint(worn))
    return out


# --- Hành lang trệt ---------------------------------------------------------------------

BOX_WIDE, BOX_HIGH = 0.262, 0.172
MAIL = [[f"{storey}0{n}" for n in range(1, 8)] for storey in range(1, 6)]
MAIL[0][6] = ""                         # chỗ thứ bảy của hàng trên cùng bỏ trống, để dành cho kết thúc
PLATE_X, PLATE_Y, PLATE_Z = (0.022, 0.206), (-0.058, 0.040), 0.0072      # thẻ tên của ô bảo vệ, tính theo cánh cửa
AJAR = ("205", "401")                   # cánh không còn khép kín: đừng dán tên lên đây


def hop_thu():
    """Dãy hộp thư năm tầng, tầng trệt ở trên cùng. Góc trên bên phải thiếu một ô, còn hai lỗ vít."""
    out = Mesh()
    tint = rust("hop_thu")
    green, door = Material("son_hop_thu", "47655c", 0.5), Material("cua_hop_thu", "567a6e", 0.45)
    plate, ink = Material("the_ten", "d8ceb0", 0.9), Material("muc_so", "1c1c1e", 0.7)
    high, wide = BOX_HIGH * 5, BOX_WIDE * 7
    for j, row in enumerate(MAIL):
        for i, number in enumerate(row):
            x, y = -wide / 2 + BOX_WIDE * (i + 0.5), high - BOX_HIGH * (j + 0.5)
            hx, hy = BOX_WIDE / 2, BOX_HIGH / 2
            if not number:
                for dx in (-0.08, 0.08):
                    out.add("than", SAT_DEN, disc(0.006, 0.003, 8).move(x + dx, y + 0.03, 0))
                continue
            out.add("than", green, box((x - hx + 0.001, x + hx - 0.001), (y - hy, y + hy - 0.002),
                                       (0, 0.150), 0.003).paint(tint))
            ajar = number in AJAR
            leaf = box((0, 2 * hx - 0.022), (-hy + 0.011, hy - 0.011), (0, 0.006), 0.0015).paint(tint)
            parts = [(door, leaf), (TOI, box((0.055, 0.185), (0.040, 0.051), (0.0061, 0.0068))),
                     (plate, box((0.055, 0.185), (-0.036, 0.004), (0.0061, 0.0072))),
                     (ink, lettering(number, 0.018, 0.120, 0.0125, 0.0074, 0.15)),
                     (DONG, disc(0.008, 0.005, 10).move(0.216, -0.012, 0.0055))]
            for material, shape in parts:
                if ajar:
                    shape.turn("y", -23)
                out.add("than", material, shape.move(x - hx + 0.011, y, 0.1505))
    out.add("than", TON, box((-wide / 2, wide / 2 - BOX_WIDE), (high, high + 0.012), (0, 0.175), 0.002)
            .paint(tint))
    return out


def hop_thu_bao_ve():
    """Ô thư ở chỗ trống của dãy trên, chỉ có ở kết thúc Ở lại: cùng cỡ, cùng màu, cùng gỉ với cả dãy.

    Gốc ở giữa mép dưới, sát tường. Không có số căn, chỉ một thẻ tên to: chữ do cảnh viết lên (scenes/areas/tret.tscn)."""
    out = Mesh()
    tint = rust("hop_thu")
    green, door = Material("son_hop_thu", "47655c", 0.5), Material("cua_hop_thu", "567a6e", 0.45)
    hx, hy = BOX_WIDE / 2, BOX_HIGH / 2
    out.add("than", green, box((-hx + 0.001, hx - 0.001), (0, 2 * hy - 0.002), (0, 0.150), 0.003).paint(tint))
    for material, shape in ((door, box((0, 2 * hx - 0.022), (-hy + 0.011, hy - 0.011), (0, 0.006), 0.0015).paint(tint)),
                            (TOI, box((0.055, 0.185), (0.050, 0.061), (0.0061, 0.0068))),
                            (Material("the_ten", "d8ceb0", 0.9), box(PLATE_X, PLATE_Y, (0.0061, PLATE_Z))),
                            (DONG, disc(0.008, 0.005, 10).move(0.223, -0.012, 0.0055))):
        out.add("than", material, shape.move(-hx + 0.011, hy, 0.1505))
    # nắp tôn của dãy dừng ở mép ô trống: ô này mang phần nắp còn lại
    out.add("than", TON, box((-hx, hx), (2 * hy, 2 * hy + 0.012), (0, 0.175), 0.002).paint(tint))
    return out


def cua_cuon():
    """Cửa cuốn sắt của tiệm tạp hoá, kéo kín, có hộp cuốn, ray và tấm biển hiệu để trơn."""
    out = Mesh()
    tint = rust("cua_cuon", 0.02)
    steel = Material("son_cua_cuon", "7a8d94", 0.5, 0.15)
    slats, high = 27, 2.12
    profile = []
    for k in range(slats):
        y = 0.075 + (high - 0.075) * k / slats
        step = (high - 0.075) / slats
        profile += [(y, 0.030), (y + step * 0.18, 0.047), (y + step * 0.70, 0.047), (y + step * 0.88, 0.030)]
    profile.append((high, 0.030))
    sheet = grid(lambda u, v: ((u - 0.5) * 2.46, *profile[round(v * (len(profile) - 1))]), 6, len(profile) - 1)
    out.add("than", steel, sheet.soft(20).paint(tint))
    out.add("than", steel, box((-1.23, 1.23), (0.004, 0.075), (0.022, 0.060), 0.006).paint(tint))
    for side in (-1, 1):
        out.add("than", steel, box(sorted((side * 1.22, side * 1.30)), (0, high), (0, 0.075), 0.004).paint(tint))
        out.add("than", DONG, box((side * 0.72 - 0.028, side * 0.72 + 0.028), (0.012, 0.062), (0.0605, 0.083),
                                  0.004))
        out.add("than", SAT_DEN, box((side * 0.72 - 0.035, side * 0.72 + 0.035), (0.062, 0.070), (0.060, 0.070)))
    out.add("than", steel, box((-1.30, 1.30), (high, high + 0.27), (0, 0.27), 0.012).paint(tint))
    board, trim = Material("bien_hieu", "244c7a", 0.5), Material("vien_bien", "c9b14a", 0.6)
    out.add("bien", trim, box((-1.26, 1.26), (high + 0.29, high + 0.75), (0.0, 0.050), 0.005))
    out.add("bien", board, box((-1.225, 1.225), (high + 0.325, high + 0.715), (0.0505, 0.056)))
    return out


def cua_thang_may():
    """Thang máy: khung cửa sắt, cửa kéo mắt cáo khép kín trước giếng tối, mặt đồng hồ chỉ tầng."""
    out = Mesh()
    frame, tint = Material("khung_thang", "4b4f50", 0.45, 0.35), rust("thang_may", 0.0)
    for side in (-1, 1):
        out.add("than", frame, box(sorted((side * 0.55, side * 0.68)), (0, 2.30), (0, 0.11), 0.008).paint(tint))
    out.add("than", frame, box((-0.55, 0.55), (2.12, 2.30), (0, 0.11), 0.008).paint(tint),
            box((-0.55, 0.55), (0, 0.018), (0, 0.10), 0.003).paint(tint))
    # Vách và giếng tối chung một lượt vẽ ở mỗi tầng.
    wall = Material("vach_buong", "2d2a26", 0.8)
    out.add("than", wall, box((-0.55, 0.55), (0.018, 2.12), (0, 0.006)).paint(lambda p: (0.23, 0.21, 0.20)))
    for x in (-0.30, 0.02, 0.34):                            # vách buồng thang và dây cáp mờ trong tối
        out.add("than", wall, box((x - 0.14, x + 0.14), (0.05, 2.05), (0.0062, 0.012)))
    brass = Material("cua_mat_cao", "6f6a55", 0.4, 0.5)
    count = 11
    xs = [-0.535 + 1.07 * k / count for k in range(count + 1)]
    for x in xs:
        out.add("than", brass, box((x - 0.006, x + 0.006), (0.020, 2.118), (0.045, 0.060)).paint(tint))
    for level in range(7):
        y, tall = 0.26 + 0.27 * level, 0.25
        for k in range(count):
            wide = xs[1] - xs[0]
            for side in (1, -1):
                far = math.hypot(wide, tall) / 2
                z = 0.0625 if side > 0 else 0.0425
                out.add("than", brass, box((-far, far), (-0.005, 0.005), (-0.0015, 0.0015))
                        .turn("z", side * math.degrees(math.atan2(tall, wide)))
                        .move((xs[k] + xs[k + 1]) / 2, y, z + 0.0008 * (level % 2)).paint(tint))
    out.add("than", DONG, box((-0.022, 0.022), (0.98, 1.16), (0.0665, 0.082), 0.004))
    # mặt nửa tròn trên đầu cửa, kim kẹt ở giữa hai vạch
    face = [(0.17 * math.cos(math.pi * k / 16), 0.17 * math.sin(math.pi * k / 16)) for k in range(17)]
    out.add("than", DONG, extrude([(x * 1.10, y * 1.10 - 0.012) for x, y in face], 0, 0.018).move(0, 2.325, 0))
    out.add("than", SU, extrude(face, 0.0185, 0.021).move(0, 2.325, 0))
    for k in range(5):
        a = math.pi * (k + 0.5) / 5
        out.add("than", SAT_DEN, box((0.120, 0.150), (-0.003, 0.003), (0.0212, 0.0222))
                .turn("z", math.degrees(a)).move(0, 2.325, 0))
    out.add("than", NHUA_DO, box((-0.01, 0.125), (-0.003, 0.003), (0.0235, 0.0255)).turn("z", 71)
            .move(0, 2.330, 0))
    return out


def bang_nut(count=5):
    """Bảng nút thang máy, 1 ở dưới tới 5. Phía trên nút 5 là khoảng đồng trơn cỡ một nút nữa."""
    out = Mesh()
    out.add("than", Material("dong_cu", "8d7440", 0.45, 0.75), box((-0.065, 0.065), (0, 0.46), (0, 0.012), 0.004))
    for x in (-0.050, 0.050):
        for y in (0.018, 0.442):
            out.add("than", SAT_DEN, disc(0.005, 0.0025, 8).move(x, y, 0.0118))
    for k in range(count):
        y = NUT_1 + NUT_STEP * k
        out.add("nut", INOX, lathe([(0.021, 0), (0.026, 0), (0.026, 0.005), (0.021, 0.007)], 20)
                .turn("x", 90).move(0, y, 0.0118))
        lit = k == 5
        face = Material("mat_nut_sang", "ffd9a0", 0.4, glow="ffb04c", power=3.0) if lit else Material("mat_nut", "d9d3c2", 0.35)
        out.add("nut_sang" if lit else "nut", face, disc(0.0205, 0.006).move(0, y, 0.0119))
        out.add("nut", Material("so_nut", "202022", 0.6), lettering(str(k + 1), 0.018, 0, y - 0.009, 0.0181, 0.17))
    return out


def bang_nut_sau():
    """Sai lệch thang_may_tang_6: cùng bảng đó, có thêm nút 6 đang sáng."""
    return bang_nut(6)


NUT_1, NUT_STEP = 0.075, 0.062          # tâm nút 1 tính từ chân bảng, và khoảng cách hai nút


def bang_tin():
    """Bảng thông báo khung gỗ nền nỉ, vài tờ giấy cũ. Giữa bảng chừa chỗ cho một tờ A4 dựng đứng."""
    out, rng = Mesh(), random.Random("bang_tin")
    piece = Joiner(out, "than", GO_SAM)
    out.add("than", Material("ni_xanh", "355840", 1.0), box((-0.60, 0.60), (0.03, 0.82), (0, 0.012)))
    for y in ((0, 0.05), (0.80, 0.85)):
        piece((-0.65, 0.65), y, (0, 0.032), 0.004)
    for x in ((-0.65, -0.60), (0.60, 0.65)):
        piece(x, (0.05, 0.80), (0, 0.030), 0.004)
    line, pin = Material("chu_viet", "4a4a55", 0.9), NHUA_DO
    for k, (x, y, w, h, tilt) in enumerate(((-0.42, 0.56, 0.21, 0.29, 3), (-0.40, 0.21, 0.24, 0.17, -4),
                                            (0.40, 0.60, 0.26, 0.19, -2), (0.36, 0.27, 0.20, 0.27, 5))):
        old = Material(f"giay_{k % 2}", ("cfc39c", "bdb49a")[k % 2], 0.95)
        def pose(shape, tilt=tilt, x=x, y=y):
            return shape.turn("z", tilt).move(x, y, 0.0125 + 0.0006 * k)
        out.add("than", old, pose(box((-w / 2, w / 2), (-h / 2, h / 2), (0, 0.0012))))
        for n in range(int(h / 0.030) - 2):
            reach = rng.uniform(0.45, 0.84) * w
            out.add("than", line, pose(box((-w * 0.42, -w * 0.42 + reach), (-0.0022, 0.0022), (0.0014, 0.0020))
                                       .move(0, h / 2 - 0.045 - 0.030 * n, 0)))
        out.add("than", pin, pose(disc(0.008, 0.007, 10).move(0, h / 2 - 0.018, 0.0012)))
    return out


# --- Phòng bảo vệ -----------------------------------------------------------------------

def lich_treo():
    """Lịch bloc treo tường: bìa đỏ, xấp giấy xé dở, tờ trên cùng ngày 15."""
    out = Mesh()
    card, red = Material("bia_lich", "a3261f", 0.6), Material("muc_do", "b3261d", 0.8)
    out.add("than", card, box((-0.15, 0.15), (0, 0.46), (0, 0.004), 0.001))
    out.add("than", Material("ke_vang_lich", "d8b04a", 0.5), box((-0.135, 0.135), (0.435, 0.441), (0.0041, 0.0050)),
            box((-0.135, 0.135), (0.262, 0.268), (0.0041, 0.0050)))
    for x, y, r in ((-0.075, 0.345, 0.034), (0.0, 0.360, 0.046), (0.075, 0.345, 0.034)):       # ba bông mai
        for k in range(5):
            a = math.tau * k / 5 + 0.3
            out.add("than", Material("canh_mai", "e6bf3f", 0.7), disc(r * 0.42, 0.002, 10)
                    .move(x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), 0.0041 + 0.0005 * k))
    out.add("than", GIAY, box((-0.098, 0.098), (0.020, 0.245), (0.0042, 0.024), 0.001))
    out.add("than", red, lettering("15", 0.105, 0, 0.078, 0.0245, 0.17),
            box((-0.085, 0.085), (0.208, 0.226), (0.0243, 0.0249)))
    out.add("than", Material("muc_den", "2a2a2c", 0.8), box((-0.070, 0.070), (0.050, 0.057), (0.0243, 0.0249)),
            box((-0.050, 0.050), (0.034, 0.040), (0.0243, 0.0249)))
    out.add("than", SAT_DEN, rod((0, 0.448, 0.002), (0, 0.448, 0.016), 0.003, 6))
    return out


def bang_chia_khoa():
    """Bảng gỗ treo chìa khoá các căn, vài móc đã trống."""
    out, rng = Mesh(), random.Random("chia_khoa")
    piece = Joiner(out, "than", GO_SAM)
    for k in range(3):
        piece((-0.30, 0.30), (0.15 * k, 0.15 * k + 0.149), (0, 0.016), 0.003)
    tags = [Material(f"the_khoa_{k}", c, 0.5) for k, c in enumerate(("b8a24c", "8c2f28", "3f6275"))]
    for j in range(4):
        for i in range(7):
            x, y = -0.246 + 0.082 * i, 0.395 - 0.100 * j
            out.add("than", DONG, tube([(x, y, 0.0155), (x, y, 0.030), (x, y + 0.008, 0.034)], 0.0018, 6))
            if rng.random() < 0.22:
                continue
            swing = rng.uniform(-9, 9)
            hang = lambda s: s.turn("z", swing).move(x, y - 0.001, 0.0265)
            key = extrude([(-0.0025, -0.050), (0.0025, -0.050), (0.0025, -0.044), (0.0065, -0.042),
                           (0.0065, -0.036), (0.0025, -0.034), (0.0025, -0.016), (0.009, -0.010), (0.009, 0.000),
                           (0.004, 0.005), (-0.004, 0.005), (-0.009, 0.000), (-0.009, -0.010), (-0.0025, -0.016)],
                          -0.001, 0.001)
            out.add("than", THEP, hang(key))
            tag = tags[j % 3]
            out.add("than", tag, hang(box((-0.011, 0.011), (-0.058, -0.022), (-0.0045, -0.002)).turn("z", 12)))
    return out


def quat_ban():
    """Quạt bàn nhỏ có lồng. Cánh là node "canh", trục quay là Z, tâm đúng gốc của nó."""
    out = Mesh()
    cream, blue = Material("nhua_kem", "d5cdb4", 0.4), Material("nhua_lam", "5d8a9a", 0.35)
    hub = 0.275
    out.add("than", cream, lathe([(0, 0), (0.088, 0), (0.092, 0.010), (0.080, 0.026), (0.030, 0.040), (0, 0.040)], 26),
            tube([(0, 0.035, 0), (0, 0.20, -0.004), (0, hub - 0.02, -0.030)], [0.020, 0.015, 0.018], 12))
    out.add("than", blue, *(box((x - 0.011, x + 0.011), (0.022, 0.034), (0.050, 0.068), 0.002)
                            for x in (-0.036, 0, 0.036)))
    out.add("than", cream, lathe([(0, -0.090), (0.030, -0.082), (0.042, -0.050), (0.042, -0.012), (0, -0.012)], 18)
            .turn("x", 90).move(0, hub, 0))
    for z, radii in ((-0.012, (0.142,)), (0.022, (0.150,)), (0.056, (0.142, 0.095, 0.050))):
        for r in radii:
            ring = [(r * math.cos(a), hub + r * math.sin(a), z) for a in (math.tau * k / 30 for k in range(30))]
            out.add("than", THEP, tube(ring, 0.0022, 5, loop=True))
    for k in range(24):
        a = math.tau * k / 24
        c, s = math.cos(a), math.sin(a)
        out.add("than", THEP, tube([(0.040 * c, hub + 0.040 * s, -0.014), (0.142 * c, hub + 0.142 * s, -0.012),
                                    (0.150 * c, hub + 0.150 * s, 0.022), (0.142 * c, hub + 0.142 * s, 0.056),
                                    (0.030 * c, hub + 0.030 * s, 0.062)], 0.0011, 3, caps=False))
    out.add("than", blue, disc(0.034, 0.008).move(0, hub, 0.060))
    out.part("canh", (0, hub, 0.022))
    out.add("canh", blue, lathe([(0, -0.014), (0.022, -0.014), (0.022, 0.012), (0, 0.016)], 16)
            .turn("x", 90).move(0, hub, 0.022))
    for k in range(3):
        def blade(side):
            def at(u, v):
                r, a = 0.018 + 0.108 * v, (u - 0.5) * (0.75 + 0.85 * v)
                return (r * math.sin(a), r * math.cos(a), 0.010 * (1 - 2 * u) * (0.6 + v) + side)
            return at
        made = slab(blade(0.0008), blade(-0.0008), 8, 6).soft(50)
        out.add("canh", blue, made.turn("z", 120 * k).move(0, hub, 0.022))
    return out


ALL = {f.__name__: f for f in (
    cong_xep_140, cong_xep_200, cong_xep_240, xe_may, xe_may_phu_bat, lop_xe, vach_xe, hop_thu, hop_thu_bao_ve, cua_cuon,
    cua_thang_may, bang_nut, bang_nut_sau, bang_tin, lich_treo, bang_chia_khoa, quat_ban)}

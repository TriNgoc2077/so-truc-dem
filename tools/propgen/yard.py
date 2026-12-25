"""Đồ ngoài sân: miếu nhỏ, lửa nến của miếu và cây bàng trong bồn xi măng.

Mỗi món dùng ít vật liệu nhất có thể, màu nhuộm ở đỉnh: mỗi vật liệu là một draw call.
"""
import math
import random

from .common import dyed
from .glb import linear
from .mesh import Material, Mesh, ball, box, curve, extrude, grid, lathe, rod, tube
from .pictures import clamp, ramp

XAY = Material("mieu_xay", rough=0.72)              # màu thật nằm ở đỉnh
DEAD, FRESH = linear("7a3018"), linear("4c6b2c")

# Hai cây nến trước bát hương: chỗ ngọn lửa, theo gốc của miếu
CANDLE_X, CANDLE_Z, WICK_Y = 0.155, 0.215, 1.105
PAN = 0.054                             # bề ngang một hàng ngói ống


def damp(shape, colour, foot=0.0, high=0.5):
    """Xi măng, gạch ngoài mưa: chân ố rêu, chỗ đậm chỗ nhạt."""
    moss = linear("4f5a3a")

    def tint(p):
        wave = 0.5 + 0.5 * math.sin(9 * p[0] + 5 * p[1]) * math.sin(11 * p[2] - 7 * p[1])
        old = clamp(ramp(foot + high, foot, p[1]) * (0.35 + 0.5 * wave))
        return tuple((1 - 0.22 * wave) * (1 - old) + old * c * 2.2 for c in moss)
    return dyed(shape.paint(tint), colour)


def mieu():
    """Miếu thờ nhỏ: trụ gạch quét vôi, khám ba vách, mái ngói đầu đao, bát hương và hai cây nến.

    Lửa nến là món riêng (`lua_mieu`), vì sai lệch chỉ đổi ngọn lửa."""
    out = Mesh()
    add = lambda *shapes: out.add("than", XAY, *shapes)
    # trụ và mặt bệ
    add(damp(box((-0.29, 0.29), (0, 0.10), (-0.25, 0.25), 0.010), "8d877b"),
        damp(box((-0.20, 0.20), (0.10, 0.80), (-0.17, 0.17), 0.008), "b7a98a", 0.1),
        damp(box((-0.25, 0.25), (0.80, 0.85), (-0.21, 0.23), 0.008), "a3231c", 0.6, 0.1),
        damp(box((-0.32, 0.32), (0.85, 0.90), (-0.26, 0.30), 0.010), "8f8778", 0.7, 0.1))
    # khám: ba vách, hai cột trước, xà
    red, dark = "8e2219", "4a130e"
    add(damp(box((-0.27, 0.27), (0.90, 1.40), (-0.235, -0.205), 0.004), red, 0.9, 0.2))
    for side in (-1, 1):
        a, b = sorted((side * 0.245, side * 0.27))
        add(damp(box((a, b), (0.90, 1.40), (-0.205, 0.115), 0.004), red, 0.9, 0.2))
        add(dyed(rod((side * 0.262, 0.90, 0.150), (side * 0.262, 1.40, 0.150), 0.019, 12), "b8862f"))
    add(dyed(box((-0.30, 0.30), (1.385, 1.425), (0.118, 0.178), 0.005), "b8862f"),
        dyed(box((-0.225, 0.225), (1.305, 1.385), (0.120, 0.134), 0.003), dark),
        # bài vị và hoành phi nhũ vàng trong khám
        dyed(box((-0.075, 0.075), (0.96, 1.24), (-0.205, -0.185), 0.004), "c79a3a"),
        dyed(box((-0.058, 0.058), (0.98, 1.22), (-0.185, -0.180), 0), dark),
        dyed(box((-0.10, 0.10), (0.90, 0.96), (-0.205, -0.120), 0.005), "6e1c14"))
    for k in range(4):
        add(dyed(box((-0.020, 0.020), (1.170 - 0.052 * k, 1.196 - 0.052 * k), (-0.180, -0.177), 0), "c79a3a"))
    for x in (-0.13, 0.0, 0.13):
        add(dyed(ball(0.021, 10, 6).scale(1, 1, 0.35).move(x, 1.345, 0.136), "c79a3a"))
    # mái hai lớp: hai mặt dốc ngói ống, bờ nóc cong, bốn đầu đao
    tile = lambda p: 0.62 + 0.38 * abs(math.sin(math.pi * p[0] / PAN))
    for front in (1, -1):
        ridge_y, ridge_z, eave_z = 1.600, -0.02, (0.335 if front > 0 else -0.325)

        def slope(lift):
            def spot(u, v):
                x = (u - 0.5) * 16 * PAN
                t = 1 - v
                rise = 0.055 * abs(2 * u - 1) ** 3 * t
                bump = 0.012 * abs(math.sin(math.pi * x / PAN))
                return (x * front, ridge_y - 0.175 * t ** 0.85 + rise + lift + bump * (lift > 0),
                        ridge_z + (eave_z - ridge_z) * t)
            return spot
        columns, rows = 64, 5
        add(damp(grid(slope(0.016), columns, rows).paint(tile), "8f3d22", 1.38, 0.10),
            dyed(grid(slope(0.0), columns, rows).flip(), "5c2a1a"))
        # diềm mái
        lip = [slope(0.016)(i / columns, 0) for i in range(columns + 1)]
        low = [slope(0.0)(i / columns, 0) for i in range(columns + 1)]
        edge = grid(lambda u, v: (lip if v > 0.5 else low)[round(u * columns)], columns, 1)
        add(dyed(edge, "9c4a2a"))
        for u in (0, 1):
            along = [(slope(0.016)(u, 1 - j / rows), slope(0.0)(u, 1 - j / rows)) for j in range(rows + 1)]
            side = grid(lambda s, v: along[round(s * rows)][0 if v > 0.5 else 1], rows, 1)
            add(dyed(side.flip() if u else side, "9c4a2a"))
    add(dyed(tube(curve([(-0.45, 1.690, -0.02), (-0.36, 1.632, -0.02), (0, 1.618, -0.02), (0.36, 1.632, -0.02),
                         (0.45, 1.690, -0.02)], 5), 0.019, 8), "b9b2a0"),
        dyed(ball(0.032, 12, 8).move(0, 1.668, -0.02), "c79a3a"))
    # đầu hồi: tấm tam giác bịt hai bên
    for side in (-1, 1):
        a, b = sorted((side * 0.250, side * 0.272))
        gable = extrude([(-0.13, 1.40), (0.13, 1.40), (-0.02 + 0.03, 1.555), (-0.02 - 0.03, 1.555)], a, b)
        add(dyed(gable.warp(lambda p: (p[2], p[1], -p[0])), red))
    # bát hương, chân nhang, nhang đang tàn
    add(dyed(lathe([(0, 0), (0.034, 0), (0.038, 0.008), (0.052, 0.030), (0.056, 0.055), (0.050, 0.078), (0.054, 0.084),
                    (0.047, 0.084), (0.043, 0.072), (0, 0.070)], 20).move(0, 0.90, 0.02), "d9d2bd"))
    rng = random.Random("nhang mieu")
    for k in range(9):
        a, r = rng.uniform(0, math.tau), 0.030 * math.sqrt(rng.random())
        x, z, high = r * math.cos(a), 0.02 + r * math.sin(a), rng.uniform(0.07, 0.15)
        add(dyed(rod((x, 0.965, z), (x * 1.6, 0.965 + high, z + (z - 0.02) * 0.6), 0.0017, 5), "8e2230"))
    # đĩa trái cây, ba chén nước
    add(dyed(lathe([(0, 0), (0.030, 0), (0.060, 0.014), (0.056, 0.014), (0.028, 0.004), (0, 0.004)], 18)
             .move(-0.02, 0.90, 0.215), "cfc9b6"))
    for x, z, r, colour in ((-0.045, 0.205, 0.024, "c4701c"), (0.004, 0.200, 0.025, "b8651a"), (-0.020, 0.238, 0.023, "8a9a35"),
                            (-0.021, 0.213, 0.022, "c4701c")):
        lift = 0.056 if colour == "c4701c" and z > 0.21 else 0.027
        add(dyed(ball(r, 12, 8, 0.9).move(x, 0.90 + lift, z), colour))
    for k in range(3):
        add(dyed(lathe([(0, 0), (0.011, 0), (0.016, 0.026), (0.014, 0.026), (0.010, 0.005), (0, 0.005)], 12)
                 .move(-0.05 + 0.05 * k, 0.90, 0.130), "dcd8ca"))
    # hai cây nến đỏ trên đế
    for side in (-1, 1):
        x = side * CANDLE_X
        add(dyed(lathe([(0, 0), (0.034, 0), (0.036, 0.006), (0.016, 0.016), (0.014, 0.030), (0.022, 0.036), (0, 0.036)], 16)
                 .move(x, 0.90, CANDLE_Z), "b8862f"),
            dyed(lathe([(0, 0.034), (0.0135, 0.034), (0.0130, 0.150), (0.0145, 0.180), (0.0135, 0.193), (0.006, 0.190), (0, 0.189)],
                       14).move(x, 0.90, CANDLE_Z), "a81f1a"),
            dyed(rod((x, 1.087, CANDLE_Z), (x + 0.001, WICK_Y, CANDLE_Z), 0.0014, 5), "1c1712"))
        for a, long in ((0.6, 0.05), (2.7, 0.075), (4.4, 0.035)):       # sáp chảy
            sx, sz = x + 0.0135 * math.cos(a), CANDLE_Z + 0.0135 * math.sin(a)
            add(dyed(tube([(sx, 1.088, sz), (sx, 1.088 - long * 0.6, sz), (sx, 1.088 - long, sz)],
                          [0.0022, 0.0028, 0.0036], 6), "b8302a"))
    return out


def flame(name, colour, glow, down):
    """Hai ngọn lửa của miếu, cùng gốc với `mieu`. `down`: lửa chúc xuống, ôm lấy thân nến."""
    out = Mesh()
    shine = Material(name, colour, 0.6, glow=glow, power=4.0)
    tall, wide = (0.115, 0.0190) if down else (0.092, 0.0165)
    # (phần bán kính, phần chiều cao) từ gốc lửa tới ngọn
    outline = ((0, 0), (0.55, 0.045), (0.90, 0.13), (1.0, 0.24), (0.88, 0.40), (0.62, 0.58), (0.36, 0.76), (0.15, 0.91), (0, 1))
    for side in (-1, 1):
        body = lathe([(wide * r, tall * h) for r, h in outline], 14, 60)
        # ngọn hơi lả sang một bên cho có hướng
        body.warp(lambda p, s=side: (p[0] + s * 0.007 * (p[1] / tall) ** 2, p[1], p[2]))
        if down:
            body.turn("x", 180).move(0, 0.020, 0)
        out.add("than", shine, body.move(side * CANDLE_X, WICK_Y - 0.006, CANDLE_Z))
    return out


def lua_mieu():
    return flame("lua_vang", "ffd08a", "ffae42", False)


def lua_mieu_xanh():
    return flame("lua_xanh", "8ab8ff", "3f86ff", True)


# --- Cây bàng ---------------------------------------------------------------------------

BED = 0.42                              # nửa cạnh bồn xi măng
CROWN = (1.32, 0.98)                    # tâm tán lệch vào giữa sân, để cây nép được vào góc


def cay_bang():
    """Cây bàng già trong bồn vuông, gốc ở giữa bồn. Tán từng tầng xoè ngang, ngả về +X +Z.

    Đặt ở góc tây bắc sân; quay 180 độ là vừa góc đông nam (sai lệch cay_bang_doi_cho).
    Lá thấp nhất cao hơn 2,2 m nên đi dưới tán được."""
    out, rng = Mesh(), random.Random("cay_bang")
    wood = Material("go_bang", rough=0.92)
    leaf = Material("la_bang", rough=0.6, two_sided=True)
    add = lambda *shapes: out.add("than", wood, *shapes)
    t = 0.09
    for a, b in (((-BED, BED), (-BED, -BED + t)), ((-BED, BED), (BED - t, BED)),
                 ((-BED, -BED + t), (-BED + t, BED - t)), ((BED - t, BED), (-BED + t, BED - t))):
        add(damp(box(a, (0, 0.34), b, 0.012), "8e897d", 0, 0.35))
    earth = grid(lambda u, v: ((u - 0.5) * 0.68, 0.285 + 0.03 * math.sin(5 * u) * math.sin(6 * v), (0.5 - v) * 0.68), 6, 6)
    add(dyed(earth, "33271c"))

    def bark(p):
        ridge = 0.5 + 0.5 * math.sin(17 * math.atan2(p[2], p[0]) + 5 * math.sin(3 * p[1]))
        return (0.55 + 0.45 * ridge) * (0.75 + 0.25 * math.sin(6.3 * p[1]))
    trunk = curve([(0, 0.25, 0), (0.03, 0.9, -0.02), (0.10, 1.7, 0.06), (0.34, 2.6, 0.26), (0.72, 3.5, 0.55),
                   (0.98, 4.3, 0.74), (1.10, 4.95, 0.84)], 4)
    size = [0.17 * (1 - k / (len(trunk) - 1)) ** 0.75 + 0.022 for k in range(len(trunk))]
    size[0], size[1] = 0.25, 0.20
    add(dyed(tube(trunk, size, 14).paint(bark), "6a5a49"))
    for k in range(5):                                          # rễ nổi
        a = k * math.tau / 5 + 0.4
        spot = lambda r, y: (r * math.cos(a), y, r * math.sin(a))
        add(dyed(tube([spot(0.10, 0.48), spot(0.20, 0.36), spot(0.29, 0.29)], [0.060, 0.045, 0.020], 7).paint(bark), "6a5a49"))

    def leaf_at(at, way, long, tilt, tone):
        """Lá bàng hình trứng ngược, 6 tam giác, rủ nhẹ ở đầu."""
        wide = long * 0.29
        rows = ((0.0, 0.10), (0.45, 0.72), (0.80, 1.0), (1.0, 0.28))
        c, s = math.cos(way), math.sin(way)

        def spot(u, v):
            j = round(v * 3)
            along, half = rows[j][0] * long, rows[j][1] * wide * (2 * u - 1)
            drop = -math.sin(tilt) * along - 0.25 * along * along / long
            flat = math.cos(tilt) * along
            return (at[0] + c * flat - s * half, at[1] + drop + 0.12 * abs(half), at[2] + s * flat + c * half)
        made = grid(spot, 1, 3)
        return made.paint(lambda p: tone)

    # tầng tán: (độ cao, tâm lệch theo thân, bán kính, số cành, số lá mỗi cành)
    tiers = ((2.62, 1.50, 8, 48), (3.55, 1.38, 8, 44), (4.35, 1.05, 7, 36), (5.0, 0.62, 5, 28))
    for n, (high, reach, arms, leaves) in enumerate(tiers):
        base = min(trunk, key=lambda p: abs(p[1] - high + 0.18))
        middle = (CROWN[0] + 0.05 * n - 0.05, CROWN[1] + 0.03 * n - 0.03)
        for k in range(arms):
            a = (k + 0.5 * (n % 2) + rng.uniform(-0.15, 0.15)) * math.tau / arms
            tip = (middle[0] + 0.80 * reach * math.cos(a), high + rng.uniform(-0.04, 0.10), middle[1] + 0.78 * reach * math.sin(a))
            bend = tuple((p + q) / 2 for p, q in zip(base, tip))
            arm = curve([base, (bend[0], bend[1] + 0.10, bend[2]), tip], 4)
            add(dyed(tube(arm, [0.040 * (1 - j / len(arm)) * (1 - 0.12 * n) + 0.007 for j in range(len(arm))], 6)
                     .paint(bark), "5d4f41"))
            for j in range(leaves):
                along = rng.uniform(0.38, 1.02)
                i = min(len(arm) - 2, int(along * (len(arm) - 1)))
                f = min(1.0, along * (len(arm) - 1) - i)
                spot = [p + (q - p) * f for p, q in zip(arm[i], arm[i + 1])]
                side = rng.uniform(-0.30, 0.30) * (0.4 + along)
                spot[0] += side * -math.sin(a)
                spot[2] += side * math.cos(a)
                spot[1] += rng.uniform(-0.03, 0.06)
                way = a + rng.gauss(0, 0.9)
                old = 1.0 if rng.random() < 0.07 else rng.uniform(0, 0.22)      # vài lá đỏ, mùa rụng lá
                light = rng.uniform(0.55, 1.1)
                tone = tuple(light * ((1 - old) * p + old * q) for p, q in zip(FRESH, DEAD))
                out.add("than", leaf, leaf_at(spot, way, rng.uniform(0.17, 0.27), rng.uniform(-0.1, 0.55), tone))
    for k in range(9):                                          # lá rụng trong bồn
        a, r = rng.uniform(0, math.tau), rng.uniform(0.25, 0.29)
        spot = (max(-0.24, min(0.24, r * math.cos(a) * 1.2)), 0.335, max(-0.24, min(0.24, r * math.sin(a) * 1.2)))
        out.add("than", leaf, leaf_at(spot, rng.uniform(0, math.tau), 0.15, 0.1, DEAD))
    return out


ALL = {f.__name__: f for f in (mieu, lua_mieu, lua_mieu_xanh, cay_bang)}

"""Các lưới chỉ có trong sai lệch đêm 4 và 5: vết tay trên bồn nước, áo mưa ngồi thẳng, bóng người ở bàn trực.

Mâm cơm hai bát nằm ở props.py cùng mâm gốc; cây bàng, xe hủ tiếu, áo dài dùng lại đúng lưới lúc bình thường.
"""
import math

from .alley import coat, dyed, stool
from .common import ramp
from .mesh import Material, Mesh, Shape, ball, curve, grid, mix, tube, unit, sub, cross, add, mul
from .street import slab

# --- Bồn nước ---------------------------------------------------------------------------

TANK_R, TANK_FOOT = 0.66, 1.57          # thành bồn và đáy bồn, theo roof.bon_nuoc
# (góc quanh bồn tính từ mặt trước, cao của lòng bàn tay, độ nghiêng, tay trái hay phải, cỡ)
HANDS = ((-55, 2.13, 8, 1, 1.20), (-29, 2.17, -10, -1, 1.20), (-66, 2.52, 24, 1, 1.15), (-38, 2.60, -4, 1, 1.15),
         (-20, 2.44, -28, -1, 1.15))


def rib(y):
    """Gân dập của thành bồn nhô ra bao nhiêu ở độ cao y."""
    at = (y - TANK_FOOT - 0.12) % 0.26
    return 0.018 * (ramp(0.0, 0.02, at) - ramp(0.05, 0.07, at))


def hand():
    """Một bàn tay xoè, ngón lên trên, ngón cái ở -X, phồng về +Z; các khối kín chồng lên nhau."""
    square = lambda p: (p[0] * (1 + 0.30 * p[1] * p[1]), p[1], p[2])          # lòng bàn tay vuông hơn quả trứng
    parts = [ball(1, 20, 12).warp(square).scale(0.043, 0.055, 0.024)]
    for start, end, fat in (((-0.029, 0.026), (-0.043, 0.122), 0.0100), ((-0.010, 0.032), (-0.013, 0.138), 0.0105),
                            ((0.011, 0.030), (0.018, 0.129), 0.0100), ((0.029, 0.020), (0.047, 0.103), 0.0088),
                            ((-0.024, -0.020), (-0.084, 0.040), 0.0120)):
        tall = math.dist(start, end)
        tip = 1 - fat / tall                                    # đầu ngón tròn
        steps = [tip * k / 6 for k in range(6)] + [tip + (1 - tip) * math.sin(math.pi / 2 * k / 5) for k in range(6)]
        path = [(start[0] + (end[0] - start[0]) * t, start[1] + (end[1] - start[1]) * t, 0) for t in steps]
        thick = [fat * math.sqrt(max(0.01, 1 - max(0.0, (t - tip) / (1 - tip)) ** 2)) * (1 + 0.05 * math.cos(math.tau * 2.4 * t))
                 for t in steps]
        parts.append(tube(path, thick, 10).scale(1, 1, 1.8))
    return parts


def dau_tay_bon():
    """Vết tay trên bồn, gốc trùng gốc bon_nuoc. Tôn bị ấn từ bên trong nên bàn tay PHỒNG ra ngoài: đỉnh căng
    sáng, chân vết nứt sơn tối. Tay tì từ bên ngoài thì phải lõm vào."""
    out, tin = Mesh(), Material("ton_bon", "9aa09c", 0.45, 0.5)            # đúng thứ tôn của bon_nuoc: da bồn căng ra, không phải vết sơn
    for angle, high, lean, side, size in HANDS:
        for part in hand():
            part.paint(lambda p: tuple((0.03 + 0.97 * ramp(0.009, 0.020, p[2])) * c for c in (1.0, 1.0, 1.0)))
            part.scale(side * size, size, 1.35 * size).turn("z", lean)

            def on_tank(p):
                y = high + p[1]
                r = TANK_R + rib(y) + p[2]
                a = math.radians(angle) + p[0] / TANK_R
                return (r * math.sin(a), y, r * math.cos(a))
            out.add("than", tin, part.warp(on_tank).soft(60))
    return out


# --- Áo mưa ngồi ------------------------------------------------------------------------

def shell(at, columns, rows, thick, inner):
    """Vải khép vòng quanh +Y (u đi từ mặt trước sang +X), có bề dày; mặt trong tối theo `inner`."""
    step = 1e-3

    def way(u, v):
        a = sub(at(u + step, v), at(u - step, v))
        b = sub(at(u, min(1, v + step)), at(u, max(0, v - step)))
        return unit(cross(a, b))
    inside = lambda u, v: add(at(u, v), mul(way(u, v), -thick))
    front = grid(at, columns, rows, True)
    back = grid(inside, columns, rows, True).flip().paint(lambda p: inner)
    rims = Shape()
    for v, order in ((0, 1), (1, -1)):
        for i in range(columns):
            a, b = i / columns, (i + 1) % columns / columns
            ring = (at(b, v), at(a, v), inside(a, v), inside(b, v))
            rims.quad(*ring[::order])
    return (front + back + rims).soft(75)


def ao_mua_ngoi():
    """Vẫn chiếc ghế và chiếc áo mưa ấy, nhưng áo ngồi thẳng: vai căng, tay áo gác lên gối, mũ trùm dựng, bên trong
    không có gì. Mặt hướng về +Z."""
    out = Mesh()
    stool(out)
    cloth, dark = coat(), 0.10
    rings = [(0.13, 0.115, 0.275, 0.280), (0.24, 0.110, 0.268, 0.278), (0.36, 0.100, 0.258, 0.270), (0.46, 0.090, 0.250, 0.255),
             (0.505, 0.070, 0.235, 0.215), (0.535, 0.020, 0.205, 0.160), (0.62, -0.010, 0.180, 0.128), (0.76, -0.015, 0.182, 0.122),
             (0.88, -0.022, 0.196, 0.112), (0.950, -0.025, 0.190, 0.096), (0.992, -0.022, 0.140, 0.082), (1.020, -0.014, 0.094, 0.074),
             (1.045, -0.008, 0.082, 0.070)]
    count = len(rings) - 1

    def body(u, v):
        t = min(count - 1e-6, max(0.0, v * count))
        k = int(t)
        y, z, a, b = mix(rings[k], rings[k + 1], t - k)
        angle = math.tau * u
        loose = 1 - ramp(0.13, 0.98, y)                     # nếp vải càng xuống thấp càng sâu
        fold = 1 + loose * (0.060 * math.sin(7 * angle + 0.8) + 0.040 * math.sin(11 * angle + 2.1 + 5 * y))
        return (a * fold * math.sin(angle), y + 0.010 * loose * math.sin(3 * angle + 1), z + b * fold * math.cos(angle))

    # mũ: vòm hở phía trước, thấy lưng mũ tối ở trong
    def hood(lift):
        def at(u, v):
            a = math.radians(-155 + 310 * u)
            t = 1 - v                                       # v = 1 ở vành trước
            w = math.sqrt(max(0.0, 1 - t ** 2.4))
            r = lift
            return ((0.118 + r) * w * math.sin(a),
                    1.150 + (0.142 + r) * (w if math.cos(a) > 0 else 1) * math.cos(a) + 0.012 * v,
                    0.090 - (0.205 + r) * t + 0.016 * math.cos(a) * v)
        return at
    hood_shape = slab(hood(0.0), hood(-0.007), 28, 14).flip()
    outer = len(grid(hood(0.0), 28, 14).corners)            # slab ghép mặt ngoài trước, rồi mặt trong và các mép
    hood_shape.corners = [(p, uv, (1.0,) * 3 if k < outer else (dark,) * 3)
                          for k, (p, uv, _) in enumerate(hood_shape.corners)]
    out.add("than", cloth, shell(body, 44, 36, 0.006, dark),
            hood_shape.soft(70))
    for side in (-1, 1):                                    # tay áo rỗng, cửa tay mở
        path = curve([(side * 0.120, 0.925, -0.02), (side * 0.228, 0.810, 0.00), (side * 0.262, 0.655, 0.06),
                      (side * 0.225, 0.590, 0.19), (side * 0.165, 0.555, 0.30)], 4)
        last, rights, ways = len(path) - 1, [], []
        side_way = (1.0, 0.0, 0.0)
        for k in range(len(path)):                      # mang khung theo ống tay, không bị xoắn
            ways.append(unit(sub(path[min(last, k + 1)], path[max(0, k - 1)])))
            side_way = unit(sub(side_way, mul(ways[k], sum(a * b for a, b in zip(side_way, ways[k])))))
            rights.append(side_way)

        def sleeve(u, v, path=path, last=last, rights=rights, ways=ways):
            t = min(last - 1e-6, max(0.0, v * last))
            k = int(t)
            spot, way, right = (mix(row[k], row[k + 1], t - k) for row in (path, ways, rights))
            up = cross(way, right)
            r = 0.050 + 0.014 * v + 0.005 * math.sin(26 * v) + 0.003 * math.sin(5 * math.tau * u)
            a = math.tau * u
            return add(spot, add(mul(right, r * math.cos(a)), mul(up, r * math.sin(a))))
        out.add("than", cloth, shell(sleeve, 18, 22, 0.005, dark))
    return out


# --- Bóng người -------------------------------------------------------------------------

def bong_nguoi():
    """Người ngồi trên ghe_go (gốc trùng gốc ghế, nhìn về +Z), hai tay đặt lên mặt bàn. Chỉ là một khối tối:
    không mặt, không nếp áo."""
    out, ink = Mesh(), Material("bong_toi", "0a0b0d", 1.0)

    def body(rings, sides=24):
        count = len(rings) - 1

        def at(u, v):
            t = min(count - 1e-6, v * count)
            k = int(t)
            s = t - k
            y, z, a, b = mix(rings[k], rings[k + 1], s * s * (3 - 2 * s) * 0.4 + s * 0.6)
            return (a * math.sin(math.tau * u), y, z + b * math.cos(math.tau * u))
        return grid(at, sides, count * 3, True).soft(80)
    torso = [(0.450, 0.02, 0.0, 0.0), (0.455, 0.02, 0.165, 0.130), (0.56, 0.00, 0.165, 0.115), (0.70, 0.01, 0.160, 0.110),
             (0.86, 0.03, 0.182, 0.115), (0.96, 0.035, 0.200, 0.098), (1.005, 0.040, 0.172, 0.078), (1.035, 0.050, 0.095, 0.062),
             (1.060, 0.060, 0.058, 0.058), (1.130, 0.080, 0.054, 0.056), (1.150, 0.08, 0.0, 0.0)]
    # đầu hơi cúi về phía cửa kính
    head = ball(1, 24, 16).scale(0.078, 0.118, 0.098).warp(
        lambda p: (p[0] * (1 - 0.18 * ramp(0.0, 0.118, -p[1])), p[1], p[2])).turn("x", 9).move(0.004, 1.235, 0.098)
    parts = [body(torso), head]
    parts += [ball(1, 8, 6).scale(0.009, 0.028, 0.017).move(0.004 + side * 0.079, 1.232, 0.092) for side in (-1, 1)]
    for side in (-1, 1):
        arm = curve([(side * 0.150, 0.955, 0.03), (side * 0.225, 0.845, 0.04), (side * 0.250, 0.755, 0.12),
                     (side * 0.200, 0.815, 0.30), (side * 0.120, 0.818, 0.47)], 4)
        fat = [0.058 - 0.024 * k / (len(arm) - 1) for k in range(len(arm))]
        parts.append(tube(arm, fat, 12).soft(80))
        parts.append(ball(0.060, 14, 10).move(side * 0.168, 0.955, 0.032))
        parts.append(ball(1, 12, 8).scale(0.042, 0.020, 0.062).move(side * 0.105, 0.802, 0.505))
        leg = curve([(side * 0.085, 0.530, 0.06), (side * 0.100, 0.530, 0.36), (side * 0.100, 0.440, 0.42),
                     (side * 0.100, 0.10, 0.40)], 4)
        parts.append(tube(leg, [0.078 - 0.030 * k / (len(leg) - 1) for k in range(len(leg))], 12).soft(80))
        parts.append(ball(1, 12, 8).scale(0.044, 0.040, 0.115).move(side * 0.100, 0.040, 0.455))
    out.add("than", ink, *parts)
    return out


ALL = {f.__name__: f for f in (dau_tay_bon, ao_mua_ngoi, bong_nguoi)}

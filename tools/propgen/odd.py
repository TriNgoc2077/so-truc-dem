"""Các lưới chỉ có trong sai lệch đêm 4 và 5: vết tay trên bồn nước, áo mưa ngồi thẳng, bóng người ở bàn trực.

Mâm cơm hai bát nằm ở props.py cùng mâm gốc; cây bàng, xe hủ tiếu, áo dài dùng lại đúng lưới lúc bình thường.
"""
import math

from .alley import coat, dyed, stool
from .common import ramp
from .mesh import Material, Mesh, Shape, ball, curve, grid, mix, tube, unit, sub, cross, add, mul
from .roof import TANK_R, TANK_SIDES, TON_BON, tank_side, tank_tint
from .street import slab

# --- Bồn nước ---------------------------------------------------------------------------

# (góc quanh bồn tính từ mặt trước, cao của lòng bàn tay, độ nghiêng, tay trái hay phải, cỡ)
HANDS = ((-55, 2.13, 8, 1, 1.20), (-29, 2.17, -10, -1, 1.20), (-66, 2.52, 24, 1, 1.15), (-38, 2.60, -4, 1, 1.15),
         (-20, 2.44, -28, -1, 1.15))
# (gốc, ngọn, nửa bề ngang) của bốn ngón và ngón cái, ngón lên trên, ngón cái ở -X
FINGERS = (((-0.027, 0.026), (-0.046, 0.112), 0.0095), ((-0.009, 0.032), (-0.014, 0.128), 0.0100),
           ((0.011, 0.030), (0.019, 0.119), 0.0095), ((0.028, 0.020), (0.051, 0.093), 0.0085),
           ((-0.022, -0.020), (-0.080, 0.036), 0.0110))
SPREAD = 0.046                                  # tôn bị kéo căng ra ngoài viền tay bao xa (m)


def outline(x, y):
    """Khoảng cách từ một điểm tới viền bàn tay xoè, âm là ở trong; ngón và lòng bàn tay liền nhau."""
    wide, tall = abs(x) - 0.020, abs(y) - 0.030                               # lòng bàn tay: chữ nhật bo tròn
    near = math.hypot(max(wide, 0), max(tall, 0)) + min(max(wide, tall), 0) - 0.021
    for (ax, ay), (bx, by), fat in FINGERS:
        dx, dy = bx - ax, by - ay
        t = min(1.0, max(0.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        far = math.hypot(x - ax - t * dx, y - ay - t * dy) - fat
        blend = max(0.0, 0.006 - abs(near - far)) / 0.006                      # chỗ nối bo tròn
        near = min(near, far) - blend * blend * 0.0015
    return near


def swell(x, y):
    """(độ phồng, độ sẫm 0..1) của tôn quanh bàn tay: cả vùng bị căng lên như tấm bạt, trên đó hằn hình tay."""
    d = outline(x, y)
    tent = ramp(SPREAD, -0.012, d) ** 1.6                     # sát mép thì gần như phẳng, tan vào mặt tôn
    mark = ramp(0.009, -0.010, d)
    palm = math.exp(-((x / 0.030) ** 2 + ((y + 0.006) / 0.036) ** 2))            # lòng bàn tay tì mạnh hơn ngón
    return 0.016 * tent + 0.012 * mark + 0.006 * palm, max(4 * mark * (1 - mark), 0.45 * 4 * tent * (1 - tent))


def ticks(low, high, step, through=()):
    """Vạch lưới cách đều chừng `step` từ `low` tới `high`, có vạch đúng tại các chỗ `through`."""
    stops = [low, *(p for p in sorted(through) if low + 1e-4 < p < high - 1e-4), high]
    return [p + (q - p) * k / n for p, q in zip(stops, stops[1:]) for n in (max(1, round((q - p) / step)),)
            for k in range(n)] + [high]


def on_side(a, y):
    """(bán kính mặt phẳng, bán kính nếu tròn đều, màu) của chính tấm tôn bồn ở góc `a` (radian), độ cao y: nội suy
    trong lưới 36 mặt của bon_nuoc."""
    wall = [(r, h) for r, h in tank_side() if r >= TANK_R]
    k = next(n for n in range(len(wall) - 1) if wall[n][1] <= y <= wall[n + 1][1] and wall[n + 1][1] > wall[n][1])
    (r0, y0), (r1, y1) = wall[k], wall[k + 1]
    step = math.tau / TANK_SIDES
    i = math.floor(a / step)
    v, spread = (y - y0) / (y1 - y0), a - (i + 0.5) * step
    u = 0.5 + math.tan(spread) / math.tan(step / 2) / 2
    spot = lambda n, r, h: (r * math.sin(n * step), h, r * math.cos(n * step))
    # Shape.quad chia ô theo đường chéo từ góc dưới trái, nên màu nội suy theo đúng tam giác đó
    near, far = tank_tint(spot(i, r0, y0)), tank_tint(spot(i + 1, r1, y1))
    turn = tank_tint(spot(i + 1, r0, y0) if u >= v else spot(i, r1, y1))
    first, last = (u, v) if u >= v else (v, u)
    tint = tuple(a + first * (b - a) + last * (c - b) for a, b, c in zip(near, turn, far))
    r = r0 + (r1 - r0) * v
    return r * math.cos(step / 2) / math.cos(spread), r, tint


def dau_tay_bon():
    """Vết tay trên bồn, gốc trùng gốc bon_nuoc. Tôn bị ấn từ bên trong nên bàn tay PHỒNG ra ngoài; tay tì từ bên
    ngoài thì phải lõm vào. Mỗi tay là một mảnh da bồn liền: chép mặt tôn, đẩy ra theo `swell`, giữ màu và vệt nước
    của tôn ngay chỗ đó, chỉ sẫm nhẹ ở sườn dốc. Mép mảnh chìm 0,4 mm dưới mặt tôn nên không thấy đường nối."""
    out = Mesh()
    for angle, high, lean, side, size in HANDS:
        c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        # lưới theo trục của bồn, có hàng đúng ở mép từng gân dập nên mép mảnh khít với tôn
        reach = 0.24 * size
        across = ticks(-reach, reach, 0.0064)
        along = ticks(high - reach, high + reach, 0.0068, {h for _, h in tank_side()})
        lift = [[swell(side * (c * x + s * (h - high)) / size, (c * (h - high) - s * x) / size) for x in across]
                for h in along]
        spots = []
        for h, ups in zip(along, lift):
            spots.append([])
            for x, (up, edge) in zip(across, ups):
                a = math.radians(angle) + x / TANK_R
                r, round_r, tint = on_side(a, h)
                # chỗ căng thì các mặt phẳng của bồn tròn ra, gân dập giãn bớt
                taut = ramp(0.0, 0.010, up)
                r += taut * (round_r - r) + up - 0.0004 - 0.5 * ramp(0.004, 0.026, up) * (round_r - TANK_R)
                spots[-1].append(((r * math.sin(a), h, r * math.cos(a)), mul(tint, 1 - 0.42 * edge)))
        columns, rows = len(across) - 1, len(along) - 1
        skin = Shape(crease=70)
        for j in range(rows):
            for i in range(columns):
                cell = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                if any(lift[b][a][0] > 0.0003 for a, b in cell):
                    skin.quad(*(spots[b][a][0] for a, b in cell))
        colours = {p: tint for row in spots for p, tint in row}
        skin.corners = [(p, uv, colours[p]) for p, uv, _ in skin.corners]
        out.add("than", TON_BON, skin)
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

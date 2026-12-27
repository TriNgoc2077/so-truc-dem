"""Đồ vật của khu nhà. Mỗi hàm trả một Mesh; tên trong ALL cũng là tên file .glb.

Mét, Y hướng lên, mặt trước nhìn về +Z ("trái", "phải" là của người đứng xem).
Gốc ở giữa đáy. Đồ gắn tường: giữa cạnh đáy của mặt sau. Quạt trần: chỗ móc trên trần.
Cánh cửa rời: chân bản lề. Phần chính của mỗi món là node "than".
"""
import math
import random

from . import mesh as m
from . import alley, dep_ngoai, dep_t23, dep_t45, dep_tret, odd, roof, street, yard
from .common import (SON_CUA, GO_SAM, TOI, SAT_XANH, SAT_DEN, THEP, INOX, DONG, TON,
                     SU, SON_DO, SON_MAI, HOI_VAN, NHU_VANG, MEN_LAM, VAI_TRANG, NHUA_DO, NHUA_DEN,
                     LA, HOA_VANG, GIAY, DAT, dyed, rust, wood, Joiner)
from .glb import linear
from .mesh import Material, Mesh, Shape, box, curve, extrude, grid, inset, lathe, rod, rounded, tube
from .pictures import clamp, ramp

# --- Cửa --------------------------------------------------------------------------------

HALF, HIGH = 0.45, 2.1                  # ô cửa 0,9 x 2,1 m
JAMB, BAR_LOW, BAR_HIGH = 0.045, 1.785, 1.83
LEAF_WIDTH, LEAF_HIGH = 0.80, 1.77


def leaf(out, part, left, bottom, z0, z1, open_back):
    """Cánh cửa gỗ: nửa trên lá sách, nửa dưới ván pa nô. `left` là mép bản lề."""
    tint = lambda p: 0.62 + 0.38 * ramp(0.0, 0.35, p[1] - bottom) \
        - 0.10 * ramp(0.10, 0.0, math.hypot(p[0] - left - LEAF_WIDTH + 0.07, (p[1] - 0.98) * 0.6))
    wide = Joiner(out, part, SON_CUA, tint)
    right, top, stile = left + LEAF_WIDTH, bottom + LEAF_HIGH, 0.095
    low, high = z0, z1
    wide((left, left + stile), (bottom, top), (low, high), 0.005)
    wide((right - stile, right), (bottom, top), (low, high), 0.005)
    rails = ((bottom, bottom + 0.17), (bottom + 0.80, bottom + 0.92), (top - 0.10, top))
    for a, b in rails:
        wide((left + stile, right - stile), (a, b), (low + 0.002, high - 0.002), 0.004)
    x0, x1 = left + stile, right - stile
    mid = (low + high) / 2
    # pa nô: tấm mỏng và phần giữa nổi lên
    wide((x0, x1), (rails[0][1], rails[1][0]), (mid - 0.006, mid + 0.006), 0)
    for side in (1,) if not open_back else (1, -1):
        a, b = sorted((mid - side * 0.004, mid + side * 0.016))
        wide((x0 + 0.045, x1 - 0.045), (rails[0][1] + 0.045, rails[1][0] - 0.045), (a, b), 0.0095)
    # lá sách nghiêng, nước mưa chảy ra ngoài
    first, last = rails[1][1], rails[2][0]
    count = 14
    for k in range(count):
        y = first + (last - first) * (k + 0.5) / count
        wide((x0, x1), (-0.005, 0.005), (-0.026, 0.026), 0,
             lambda s, y=y: s.turn("x", 38).move(0, y, mid))
    if not open_back:
        out.add(part, TOI, box((x0, x1), (first, last), (low + 0.001, low + 0.003)))


def knob(out, part, x, y, z, side=1):
    """Khoen cài và ổ khóa đồng treo."""
    out.add(part, SAT_DEN,
            box((x - 0.055, x + 0.035), (y - 0.014, y + 0.014), sorted((z, z + side * 0.004)),
                0.0012),
            tube([(x - 0.008 + 0.013 * math.cos(a), y - 0.006 + 0.022 * math.sin(a),
                   z + side * 0.014) for a in (math.pi * k / 8 for k in range(9))], 0.0032, 6),
            rod((x - 0.021, y - 0.026, z + side * 0.014), (x - 0.021, y - 0.004, z + side * 0.014),
                0.0032, 6),
            rod((x + 0.005, y - 0.026, z + side * 0.014), (x + 0.005, y - 0.004, z + side * 0.014),
                0.0032, 6))
    out.add(part, DONG, box((x - 0.030, x + 0.014), (y - 0.062, y - 0.022),
                            sorted((z + side * 0.005, z + side * 0.022)), 0.004))


def hinge(out, part, x, y, z):
    out.add(part, SAT_DEN, rod((x, y - 0.045, z), (x, y + 0.045, z), 0.007, 8))


# Khuôn sẫm hơn cánh, nhuộm ở đỉnh để cả cửa chung một mặt gỗ
KHUNG = tuple(a / b for a, b in zip(linear("543828"), linear(SON_CUA.colour)))


def shade(colour, light):
    return tuple(c * light for c in colour)


def door_frame(out, z0, z1):
    """Khuôn bao và ô thoáng song sắt hoa trên đầu cửa."""
    piece = Joiner(out, "than", SON_CUA, lambda p: shade(KHUNG, 0.6 + 0.4 * ramp(0, 0.3, p[1])))
    piece((-HALF, -HALF + JAMB), (0, HIGH), (z0, z1), 0.005)
    piece((HALF - JAMB, HALF), (0, HIGH), (z0, z1), 0.005)
    piece((-HALF + JAMB, HALF - JAMB), (HIGH - JAMB, HIGH), (z0, z1), 0.005)
    piece((-HALF + JAMB, HALF - JAMB), (BAR_LOW, BAR_HIGH), (z0, z1), 0.005)
    inner, low, high = HALF - JAMB, BAR_HIGH, HIGH - JAMB
    z, mid, r = (z0 + z1) / 2 + 0.004, (low + high) / 2, 0.0055
    tint = rust("o_thoang", -9)
    bars = [rod((-inner, mid, z - 0.004), (inner, mid, z - 0.004), r, 6, False)]
    count = 5
    step = 2 * inner / count
    for k in range(count):
        x = -inner + step * (k + 0.5)
        bars.append(tube([(x + 0.064 * math.cos(a), mid + 0.078 * math.sin(a), z)
                          for a in (math.tau * q / 20 for q in range(20))], r, 6, loop=True))
        if k:
            bars.append(rod((x - step / 2, low, z), (x - step / 2, high, z), r, 6, False))
    out.add("than", SAT_XANH, *(b.paint(tint) for b in bars))


def cua_go():
    """Cửa đóng áp vào tường đặc, nên sau lá sách và ô thoáng là tấm tối."""
    out = Mesh()
    door_frame(out, 0.0, 0.075)
    inner = HALF - JAMB
    out.add("than", TOI, box((-inner, inner), (BAR_HIGH, HIGH - JAMB), (0.001, 0.004)),
            box((-inner, inner), (0, BAR_LOW), (0.001, 0.004)))
    leaf(out, "than", -LEAF_WIDTH / 2, 0.008, 0.012, 0.052, False)
    knob(out, "than", LEAF_WIDTH / 2 - 0.045, 0.98, 0.052)
    for y in (0.25, 0.95, 1.55):
        hinge(out, "than", -LEAF_WIDTH / 2 - 0.001, y, 0.056)
    return out


def khung_cua():
    """Khung cho ô cửa đang mở: dày hơn bức tường 0,2 m để nhô ra mỗi mặt 1,5 cm."""
    out = Mesh()
    door_frame(out, 0.0, 0.23)
    Joiner(out, "than", SON_CUA, lambda p: shade(KHUNG, 0.6))(
        (-HALF + JAMB, HALF - JAMB), (0, 0.012), (0.02, 0.21), 0.004)
    return out


def canh_cua():
    """Cánh rời cho cửa 203. Gốc ở chân bản lề, cánh chạy về +X; quay quanh Y để mở."""
    out = Mesh()
    leaf(out, "than", 0.0, 0.008, -0.02, 0.02, True)
    knob(out, "than", LEAF_WIDTH - 0.045, 0.98, 0.02)
    out.add("than", SAT_DEN, box((LEAF_WIDTH - 0.11, LEAF_WIDTH - 0.012), (1.06, 1.085),
                                 (-0.027, -0.02), 0.001),
            rod((LEAF_WIDTH - 0.13, 1.0725, -0.030), (LEAF_WIDTH - 0.004, 1.0725, -0.030), 0.006,
                8))
    for y in (0.25, 0.95, 1.55):
        hinge(out, "than", 0.007, y, 0.026)
    return out


# --- Chuồng cọp -------------------------------------------------------------------------

def potted(out, part, x, y, z, size, seed, pot):
    """Chậu nhỏ có bụi lá, để bày trong chuồng cọp."""
    rng = random.Random(seed)
    r = 0.075 * size
    out.add(part, pot, lathe([(0, 0), (r * 0.72, 0), (r, r * 1.5), (r * 1.1, r * 1.5),
                              (r * 1.1, r * 1.75),
                              (r * 0.95, r * 1.75), (r * 0.9, r * 1.5), (0, r * 1.45)], 14)
            .move(x, y, z))
    for _ in range(16):
        turn, lean = rng.uniform(0, 360), rng.uniform(0.2, 1.0)
        long, wide = size * rng.uniform(0.14, 0.24), size * rng.uniform(0.014, 0.024)

        def blade(u, v, lean=lean, long=long, wide=wide):
            w = wide * math.sin(math.pi * min(0.97, 0.12 + 0.88 * v)) * (2 * u - 1)
            return (w, long * v * (1.1 - lean * v * 0.75) + abs(w) * 0.5, long * lean * v * v)
        tone = rng.uniform(0.55, 1)
        out.add(part, LA, grid(blade, 2, 5).turn("y", turn).move(x, y + r * 1.4, z)
                .paint(lambda p, t=tone: (t, t, t * 0.9)))


def chuong_cop():
    """Khung sắt cơi ra ngoài cửa sổ, mái tôn, chậu cây, thau, áo phơi."""
    out = Mesh()
    wide, high, deep = 1.2, 1.9, 0.72
    tint = rust("chuong_cop")
    bars, y0 = [], 0.03

    def tube_box(x, y, z):
        bars.append(box(x, y, z, 0.003))
    t = 0.018
    for x in (-wide + t, wide - t):
        for z in (t, deep - t):
            tube_box((x - t, x + t), (0, high), (z - t, z + t))
        for y in (y0, 0.62, high - 0.02):
            tube_box((x - 0.012, x + 0.012), (y - 0.012, y + 0.012), (2 * t, deep - 2 * t))
        for k in range(5):
            z = deep * (k + 1) / 6
            bars.append(rod((x, y0, z), (x, high - 0.02, z), 0.0065, 6, False))
    for y in (y0, 0.62, 1.36, high - 0.02):
        tube_box((-wide + 2 * t, wide - 2 * t), (y - 0.013, y + 0.013),
                 (deep - t - 0.011, deep - t + 0.011))
    count = 21
    for k in range(count):
        x = -wide + 2 * wide * (k + 1) / (count + 1)
        bars.append(rod((x, y0, deep - t), (x, high - 0.02, deep - t), 0.0065, 6, False))
    # hàng thoi hoa sắt ở lưng chừng
    cells = 11
    step = 2 * (wide - 2 * t) / cells
    for k in range(cells):
        x = -wide + 2 * t + step * (k + 0.5)
        for sx in (-1, 1):
            bars.append(m.curve([(x + sx * step * 0.48, 0.99), (x + sx * step * 0.12, 1.10),
                                 (x, 1.34)], 4))
            bars.append(m.curve([(x, 0.64), (x + sx * step * 0.12, 0.88),
                                 (x + sx * step * 0.48, 0.99)], 4))
    bars = [tube([(*p, deep - t + 0.012) for p in b], 0.005, 5, caps=False) if isinstance
            (b, list) else b
            for b in bars]
    for k in range(9):                                           # sàn song
        z = deep * (k + 0.5) / 9
        bars.append(box((-wide + t, wide - t), (y0 - 0.006, y0 + 0.004), (z - 0.011, z + 0.011)))
    out.add("than", SAT_XANH, *(b.paint(tint) for b in bars))
    out.add("than", DONG, box((0.30, 0.345), (0.70, 0.74), (deep - 0.004, deep + 0.014), 0.004))

    # mái tôn sóng, dốc ra ngoài; mép gỉ
    waves = 26
    old = rust("ton", -9)
    roof = grid(lambda u, v: ((2 * u - 1) * (wide + 0.06),
                              high + 0.17 - 0.15 * (1 - v) + 0.011 * math.cos(math.tau * waves * u),
                              (deep + 0.16) * (1 - v)), waves * 4, 3)
    roof.crease = 60
    out.add("than", TON, roof.paint(lambda p: tuple(c * (1 - 0.35 * ramp(deep, deep + 0.16, p[2]))
                                                    for c in old(p))))
    # cửa sổ lá sách phía sau
    piece = Joiner(out, "cua_so", SON_CUA, lambda p: 0.7 + 0.3 * ramp(0.4, 1.2, p[1]))
    for x0, x1 in ((-0.62, -0.57), (0.57, 0.62), (-0.03, 0.03)):
        piece((x0, x1), (0.55, 1.66), (0, 0.055), 0.004)
    for y0_, y1_ in ((0.50, 0.56), (1.62, 1.68)):
        piece((-0.66, 0.66), (y0_, y1_), (0, 0.07), 0.004)
    for side in (-1, 1):
        a, b = sorted((side * 0.03, side * 0.57))
        for x0, x1, low, up in ((a, a + 0.06, 0.56, 1.62), (b - 0.06, b, 0.56, 1.62),
                                (a + 0.06, b - 0.06, 0.56, 0.63), (a + 0.06, b - 0.06, 1.55, 1.62),
                                (a + 0.06, b - 0.06, 1.06, 1.12)):
            piece((x0, x1), (low, up), (0.01, 0.042), 0.003)
        for k in range(20):
            y = 0.63 + 0.92 * (k + 0.5) / 20
            if not 1.05 < y < 1.13:
                piece((a + 0.06, b - 0.06), (-0.004, 0.004), (-0.02, 0.02), 0,
                      lambda s, y=y: s.turn("x", 38).move(0, y, 0.026))
    out.add("cua_so", TOI, box((-0.57, 0.57), (0.56, 1.62), (0.001, 0.005)))

    # đồ trong chuồng
    clay = Material("dat_nung", "9a5236", 0.85)
    potted(out, "do_phoi", -0.98, 0.034, 0.50, 1.5, 1, clay)
    potted(out, "do_phoi", -0.70, 0.034, 0.53, 1.1, 2, MEN_LAM)
    potted(out, "do_phoi", -0.47, 0.034, 0.50, 1.35, 3, clay)
    potted(out, "do_phoi", 1.02, 0.034, 0.52, 1.6, 4, clay)
    out.add("do_phoi", Material("nhua_xanh", "2f6fa5", 0.45),
            lathe([(0, 0), (0.15, 0), (0.205, 0.13), (0.222, 0.132), (0.222, 0.14), (0.200, 0.138),
                   (0.145, 0.01), (0, 0.01)], 28).turn("x", 68).move(0.52, 0.245, 0.30))
    line_y, line_z = 1.60, 0.42
    out.add("do_phoi", THEP, rod((-wide + t, line_y, line_z), (wide - t, line_y, line_z), 0.007, 6))
    shirt(out, "do_phoi", 0.36, line_y, line_z)
    towel = grid(lambda u, v: (0.28 * u - 0.66 + 0.01 * math.sin(9 * v),
                               line_y + 0.012 - 0.62 * abs(v - 0.42) - 0.004 * math.sin(11 * u),
                               line_z + (0.022
                                         + 0.018 * math.sin(11
                                                            * u + 3 * v)) * (1 if v < 0.42 else -1)
                               * min(1, abs(v - 0.42) * 14)), 12, 40)
    towel.corners = [(p, uv, (0.72, 0.10, 0.12) if round(uv[1] * 40) in (2, 3, 5, 35, 37,
                                                            38) else (0.9, 0.88, 0.82))
                     for p, uv, _ in towel.corners]
    out.add("do_phoi", VAI_TRANG, towel)
    return out


def shirt(out, part, x, y, z):
    """Áo sơ mi trên móc: thân và hai tay áo rủ."""
    out.add(part, THEP, tube(curve([(x - 0.17, y - 0.115, z), (x, y - 0.045, z),
                                    (x + 0.17, y - 0.115, z)], 4),
                             0.003, 5),
            tube([(x, y - 0.045, z), (x, y - 0.012, z), (x + 0.012, y + 0.012, z),
                  (x, y + 0.016, z),
                  (x - 0.010, y + 0.008, z)], 0.0025, 5))
    cloth = Material("vai_ao", "a9bccb", 0.95, two_sided=True)

    def body(u, v):
        a = math.tau * u
        wide = 0.175 + 0.03 * (1 - v)
        fold = 0.012 * math.sin(5 * a) * (1 - v)
        drop = 0.05 + 0.075 * abs(math.sin(a)) ** 1.5 * v
        return (x + wide * math.sin(a), y - drop - 0.50 * (1 - v),
                z + (0.035 + fold + 0.02 * (1 - v)) * math.cos(a))
    out.add(part, cloth, grid(body, 32, 10, wrap=True))
    out.add(part, cloth, lathe([(0.062, -0.062), (0.074, -0.082), (0.060, -0.060), (0.050, -0.040)],
                               20, crease=20)
            .scale(1, 1, 0.62).move(x, y, z), box((x - 0.011, x + 0.011), (y - 0.545, y - 0.075),
                                                  (z + 0.050, z + 0.0515))
            .warp(lambda p: (p[0], p[1],
                             p[2] - 0.020 * ramp(y - 0.55, y - 0.08, p[1]))).paint(lambda p: 0.82),
            box((x + 0.050, x + 0.115), (y - 0.29, y - 0.215), (z + 0.030, z + 0.041),
                0.002).paint(lambda p: 0.85))
    for side in (-1, 1):
        def sleeve(u, v, side=side):
            a = math.tau * u * side
            return (x + side * (0.150 + 0.10 * (1 - v)) + 0.055 * math.sin(a) * (0.9 + 0.2 * v),
                    y - 0.135 - 0.20 * (1 - v) + 0.045 * v - side * 0.03 * math.sin(a),
                    z + 0.030 * math.cos(a))
        out.add(part, cloth, grid(sleeve, 14, 5, wrap=True))


# --- Bàn thờ và di ảnh ------------------------------------------------------------------

def fret(x0, x1, y0, y1, z):
    """Dải hồi văn nhìn về +Z, giữ đúng tỉ lệ 2:1 của ảnh."""
    count = max(1, round((x1 - x0) / (2 * (y1 - y0))))
    s = Shape()
    s.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (0, 1), (count, 1), (count, 0),
           (0, 0))
    return s


def ban_tho():
    """Bàn thờ treo tường: thùng sơn đỏ thếp vàng, bát hương, mâm quả, đèn điện đỏ."""
    out = Mesh()
    half, deep, shelf = 0.45, 0.42, 0.22
    red, gold = [], []
    red += [box((-half, half), (0.03, shelf - 0.03), (0, deep - 0.03), 0.004),
            box((-half - 0.035, half + 0.035), (shelf - 0.03, shelf), (0, deep), 0.006),
            box((-half - 0.015, half + 0.015), (0, 0.03), (0, deep - 0.015), 0.006),
            box((-half, half), (shelf, 1.02), (0, 0.018), 0.002),
            box((-half - 0.05, half + 0.05), (1.02, 1.05), (0, deep - 0.05), 0.008),
            box((-half - 0.025, half + 0.025), (1.05, 1.075), (0, deep - 0.09), 0.006)]
    for side in (-1, 1):
        x = side * (half - 0.02)
        a, b = sorted((side * half, side * (half - 0.018)))
        red.append(box((a, b), (shelf, 1.02), (0.018, 0.13), 0.003))
        red.append(lathe([(0, shelf), (0.026, shelf), (0.026, shelf + 0.03), (0.017, shelf + 0.045),
                          (0.021, shelf + 0.10), (0.015, shelf + 0.16), (0.015, 0.86),
            (0.021, 0.92),
                          (0.017, 0.965), (0.026, 0.98), (0.026, 1.021), (0, 1.021)], 14)
                   .move(x, 0, deep - 0.09))
        for y in (shelf + 0.047, 0.90, 0.968):
            gold.append(tube([(x + 0.0195 * math.cos(q), y, deep - 0.09 + 0.0195 * math.sin(q))
                              for q in (math.tau
                                        * k / 14 for k in range(14))], 0.0042, 5, loop=True))
    out.add("than", SON_DO, *red)
    out.add("than", HOI_VAN, fret(-half + 0.02, half - 0.02, 0.052, 0.168, deep - 0.0295))
    back = grid(lambda u, v: ((2 * u - 1) * (half - 0.02), shelf + 0.01 + 0.79 * v, 0.0185), 1, 1)
    out.add("than", SON_MAI, back)
    # riềm chạm thủng dưới mái: các vòm nối nhau
    arches = 5
    top, wide = 1.021, 2 * (half - 0.04)
    outline = [(-wide / 2, top), (-wide / 2, 0.90)]
    for k in range(arches):
        for q in range(1, 9):
            u = q / 8
            outline.append((-wide / 2 + wide * (k + u) / arches,
                            0.90 + 0.060 * math.sin(math.pi * u) ** 0.7 if q < 8 else 0.90))
    outline.append((wide / 2, top))
    out.add("than", NHU_VANG, extrude(outline, deep - 0.096, deep - 0.084), *gold)
    out.add("than", SON_DO, *(m.ball(0.013, 10, 6).move(-wide / 2 + wide * (k + 0.5) / arches,
                                                        0.990, deep - 0.084)
                              for k in range(arches)))

    # bát hương: men lam, đầy tro, ba nén đang tàn và nhiều chân hương đỏ
    z = 0.225
    out.add("do_tho", MEN_LAM, lathe([(0.048, 0), (0.052, 0.012), (0.078, 0.045), (0.086, 0.085),
                                      (0.080, 0.115), (0.088, 0.128)], 28,
                                     uv=lambda u, v: (3 * u, 1 - v)).move(0, shelf, z))
    out.add("do_tho", SU, lathe([(0.088, 0.128), (0.080, 0.130), (0.076, 0.112)], 28)
            .move(0, shelf, z))
    out.add("do_tho", Material("tro", "a89f90", 1.0),
            lathe([(0.077, 0.112), (0.045, 0.121), (0, 0.124)], 20).move(0, shelf, z))
    rng = random.Random("huong")
    stub, stick = Material("chan_huong", "a5202a", 0.8), Material("nen_huong", "7a5a30", 0.9)
    for k in range(26):
        a, r = rng.uniform(0, math.tau), 0.052 * math.sqrt(rng.random())
        x0, z0 = r * math.cos(a), r * math.sin(a)
        lean, h = rng.uniform(0.6, 1.25), rng.uniform(0.045, 0.085)
        out.add("do_tho", stub, rod((x0, shelf + 0.115, z + z0),
                                    (x0 * lean * 1.3, shelf + 0.12 + h,
                                     z + z0 * lean * 1.3), 0.0013, 4))
    for x0 in (-0.016, 0.0, 0.016):
        foot, mid, tip = ((x0 * k, shelf + h, z + 0.004) for k,
                          h in ((1, 0.115), (1.7, 0.20), (3.0, 0.36)))
        out.add("do_tho", stub, rod(foot, mid, 0.0014, 5))
        out.add("do_tho", stick, rod(mid, tip, 0.0021, 5))
        out.add("do_tho", Material("dau_nhang", "ff7a30", 0.9, glow="ff5a1c", power=3.0),
                m.ball(0.0030, 6, 4).move(*tip))

    # mâm quả bên trái
    x, y = -0.255, shelf
    out.add("do_tho", MEN_LAM, lathe([(0.052, 0), (0.044, 0.010), (0.026, 0.030), (0.030, 0.050),
                                      (0.100, 0.072), (0.108, 0.080)], 26,
                                     uv=lambda u, v: (3 * u, 1 - v)).move(x, y, z))
    out.add("do_tho", SU, lathe([(0.108, 0.080), (0.096, 0.077), (0.030, 0.062), (0, 0.060)],
                                26).move(x, y, z))
    banana = Material("chuoi", "c9b23a", 0.6)
    for k in range(7):                                           # nải chuối ôm phía sau
        a = math.radians(-75 + 25 * k)
        path = [(x + math.sin(a) * r, y + h, z - 0.012 - math.cos(a) * r * 0.55) for r, h in
                ((0.012, 0.185), (0.060, 0.165), (0.092, 0.120), (0.090, 0.080))]
        path = curve(path, 3)
        n = len(path) - 1
        out.add("do_tho", banana, tube(path,
                                       [0.004
                                        + 0.0125 * math.sin(math.pi
                                                            * clamp(0.10 + 0.82 * i / n)) ** 0.7
                                              for i in range(n + 1)], 7)
                .paint(lambda p: (0.75, 0.85, 0.5) if p[1] > y + 0.175 else (1, 1, 1)))
    orange, dragon = Material("cam", "d9791c", 0.55), Material("thanh_long", "b92a55", 0.55)
    for dx, dy, dz in ((-0.048, 0.098, 0.052), (0.012, 0.096, 0.066), (0.062, 0.097, 0.035)):
        out.add("do_tho", orange, m.ball(0.034, 14, 9, 0.94).move(x + dx, y + dy, z + dz))
        out.add("do_tho", LA, m.ball(0.005, 6, 4, 0.5).move(x + dx, y + dy + 0.0325, z + dz))
    fruit = m.ball(0.043, 14, 9, 1.25).move(x + 0.012, y + 0.158, z + 0.036)
    out.add("do_tho", dragon, fruit)
    for k in range(16):                                          # tai thanh long
        a, h = k * 2.4, -0.030 + 0.076 * k / 15
        r = 0.043 * math.sqrt(max(0, 1 - (h / 0.054) ** 2))
        c, s = math.cos(a), math.sin(a)
        base = (x + 0.012 + r * c, y + 0.158 + h, z + 0.036 + r * s)
        ear = Shape()
        ear.tri((base[0] - 0.009 * s, base[1], base[2] + 0.009 * c),
                (base[0] + 0.009 * s, base[1], base[2] - 0.009 * c),
                (base[0] + 0.015 * c, base[1] + 0.026, base[2] + 0.015 * s))
        out.add("do_tho", LA, ear)

    # lọ hoa bên phải
    x = 0.255
    out.add("do_tho", MEN_LAM, lathe([(0.036, 0), (0.054, 0.050), (0.050, 0.095), (0.024, 0.135),
                                      (0.028, 0.160), (0.038, 0.172)], 22,
                                     uv=lambda u, v: (2 * u, 1 - v)).move(x, y, z))
    out.add("do_tho", TOI, lathe([(0.038, 0.172), (0.024, 0.160), (0, 0.158)], 22).move(x, y, z))
    rng = random.Random("hoa")
    for k in range(9):                                           # cúc vàng
        a, r = k * 2.4, 0.022 + 0.0085 * k
        tip = (x + r * math.cos(a), y + 0.335 - 0.012 * k + rng.uniform(-0.012, 0.012),
               z + r * 0.8 * math.sin(a))
        out.add("do_tho", LA, rod((x, y + 0.15, z), tip, 0.0022, 4, False))
        flower = lathe([(0.006, -0.010), (0.024, -0.006), (0.031, 0.002), (0.028, 0.009),
                        (0.018, 0.015), (0, 0.018)], 14)
        flower.warp(lambda p: m.mul(p, 1 + 0.09 * math.cos(7 * math.atan2(p[2], p[0]))))
        flower.paint(lambda p: 0.60 + 0.40 * ramp(0.0, 0.016, p[1]) * ramp(0.004, 0.02,
                                                            math.hypot(p[0], p[2])))
        out.add("do_tho", HOA_VANG, flower.turn("x", 26).move(*tip))
    for k in range(8):
        a = k * 2.1 + 0.4
        long = 0.09 + 0.02 * (k % 3)
        leaf_ = grid(lambda u, v: ((2 * u - 1) * 0.013 * math.sin(math.pi * (0.1 + 0.88 * v)),
                                   0.03 + 0.10 * v, long * v), 2, 4)
        out.add("do_tho", LA, leaf_.turn("y", math.degrees(a)).move(x, y + 0.14, z))

    # ba chén nước, hai đèn điện hình nến
    for k in (-1, 0, 1):
        out.add("do_tho", SU, lathe([(0.011, 0), (0.013, 0.004), (0.020, 0.028), (0.0185, 0.028),
                                     (0.012, 0.018),
                                     (0, 0.018)], 14).move(0.055 * k, shelf, deep - 0.055))
    glow = Material("den_do_sang", "ff3a20", 0.4, glow="ff2410", power=2.5)
    for side in (-1, 1):
        x = side * 0.135
        out.add("do_tho", NHU_VANG, lathe([(0, 0), (0.032, 0), (0.030, 0.008), (0.010, 0.016),
                                           (0.008, 0.050),
                                           (0.018, 0.060), (0.018, 0.066), (0, 0.066)], 16)
            .move(x, shelf, 0.30))
        out.add("do_tho", SON_DO, lathe([(0.0115, 0.066), (0.0115, 0.150), (0, 0.150)], 14)
                .move(x, shelf, 0.30))
        out.add("den_do", glow, lathe([(0, 0.150), (0.008, 0.151), (0.0115, 0.164), (0.0085, 0.182),
                                       (0.0025, 0.200), (0, 0.202)], 12).move(x, shelf, 0.30))
    return out


def framed(image):
    out = Mesh()
    x, y, deep = 0.30, 0.76, 0.034
    black = Material("khung_den", "17130f", 0.28)
    # mặt cắt của khung: từ mép ngoài vào mép trong
    section = [(0, 0), (0, 0.024), (0.004, 0.030), (0.018, deep), (0.040, deep), (0.054, 0.024),
               (0.058, 0.021)]
    lip = [(0.058, 0.021), (0.060, 0.024), (0.066, 0.024), (0.070, 0.016)]

    def ring(line):
        s = Shape(crease=35)
        for (a, za), (b, zb) in zip(line, line[1:]):
            def corners(d, z):
                return ((-x + d, d, z), (x - d, d, z), (x - d, y - d, z), (-x + d, y - d, z))
            outer, inner = corners(a, za), corners(b, zb)
            for k in range(4):
                s.quad(outer[k], outer[(k + 1) % 4], inner[(k + 1) % 4], inner[k])
        return s
    out.add("than", black, ring(section))
    out.add("than", NHU_VANG, ring(lip))
    back = Shape()
    back.quad((x, 0, 0), (-x, 0, 0), (-x, y, 0), (x, y, 0))
    out.add("than", black, back)
    out.add("than", Material("anh", "ffffff", 0.35, image=image),
            grid(lambda u, v: ((2 * u - 1) * (x - 0.070), 0.070 + v * (y - 0.140), 0.0165), 1, 1))
    return out


def di_anh_thang():
    return framed("chan_dung_thang")


def di_anh_liec():
    """Mắt liếc về -X: bên TRÁI của người đứng xem, phía cửa ra vào căn 203."""
    return framed("chan_dung_liec")


# --- Dép tổ ong -------------------------------------------------------------------------

FOOT = [(0.000, -0.137), (0.020, -0.132), (0.033, -0.115), (0.037, -0.085), (0.034, -0.045),
        (0.034, -0.005),
        (0.040, 0.035), (0.047, 0.070), (0.048, 0.098), (0.041, 0.121), (0.024, 0.134),
            (0.002, 0.138),
        (-0.022, 0.134), (-0.040, 0.118), (-0.048, 0.090), (-0.048, 0.055), (-0.043,
                                                            0.015), (-0.038, -0.035),
        (-0.037, -0.085), (-0.033, -0.115), (-0.020, -0.132)]


def slipper(side):
    """Một chiếc, mũi về +Z. `side` = 1: chân phải (má trong ở -x)."""
    out = {}
    plastic = Material("nhua_nga", "e2dcc6", 0.62)
    outline = curve([(x, z) for x, z in FOOT], 3, loop=True)
    # đùn trên mặt phẳng (x, y) rồi ngả xuống: y của hình thành -z, nên lật trước
    flat = [(x, -z) for x, z in outline][::-1]
    lift = lambda z: 0.006 * ramp(0.02, -0.12, z) + 0.004 * ramp(0.09, 0.14, z)
    wall = Shape(crease=50)
    levels = [(0.003, 0.0), (0.0, 0.004), (0.0, 0.0125), (-0.0015, 0.0145), (0.0, 0.0165),
              (0.0, 0.024),
              (0.002, 0.0265), (0.0055, 0.0265), (0.0075, 0.0235)]
    rings = []
    for d, h in levels:
        rings.append([(x, h, -y) for x, y in (inset(flat, d) if d else flat)])
    count = len(flat)
    for low, high in zip(rings, rings[1:]):
        for i in range(count):
            k = (i + 1) % count
            wall.quad(low[i], low[k], high[k], high[i])
    pieces = m.triangulate(inset(flat, 0.0075))
    bed = Shape()
    for a, b, c in pieces:
        bed.tri(*(rings[-1][i] for i in (a, b, c)))
    base = Shape()
    for a, b, c in m.triangulate(inset(flat, 0.003)):
        base.tri(*(rings[0][i] for i in (a, c, b)))
    cell = 0.0088
    bed.map_uv(lambda p: (p[0] / cell, p[2] / (cell * math.sqrt(3))))
    raise_ = lambda s: s.warp(lambda p: (p[0], p[1] + lift(p[2]) * ramp(0, 0.012, p[1]), p[2]))
    worn = lambda p: 1 - 0.30 * ramp(1.0, 0.35, math.hypot(p[0] / 0.034, (p[2] + 0.085) / 0.045)) \
        - 0.26 * ramp(1.0, 0.35, math.hypot(p[0] / 0.042, (p[2] - 0.085) / 0.050))
    warm = lambda f: (lambda p: tuple(clamp(f(p) - d) for d in (0, 0.015, 0.05)))
    out["de"] = (Material("mat_de", "e2dcc6", 0.7, image="to_ong"), raise_(bed).paint(warm(worn)))
    out["vien"] = (plastic, raise_(wall + base).paint(lambda p: 0.72 + 0.28 * ramp(0, 0.012, p[1])))

    # quai: tấm nhựa dày uốn vòm, đục thủng từng ô lục giác
    z0, z1, thick = -0.002, 0.084, 0.0052

    def arch(u, v, h):
        """u quanh mu bàn chân (0..1), v dọc bàn chân, h bề dày."""
        z = z0 + (z1 - z0) * v
        z += 0.012 * (1 - (2 * u - 1) ** 2) * (v - 0.35)          # mép quai lượn theo mu bàn chân
        half = 0.0385 + 0.0085 * ramp(-0.01, 0.07, z) - 0.001
        rise = 0.050 - 0.017 * v
        a = math.pi * (1 - u)
        c, s = math.cos(a), math.sin(a)
        wide, tall = half + h, rise + h
        k = (abs(c) ** 2.6 + abs(s) ** 2.6) ** (-1 / 2.6)         # vòm vuông vai hơn hình tròn
        return (c * k * wide, 0.017 + s * k * tall, z)
    strap = Shape(crease=35)
    across, along = 15, 9                                        # số ô theo u và theo v

    def put(p, h):
        return arch(clamp(p[0]), clamp(p[1]), h)
    pitch_u, pitch_v = 1 / across, 1 / (along - 0.5 + 0.75)
    rims = {}                                                    # cạnh ô -> số lần gặp
    for r in range(along):
        for q in range(across + r % 2):
            cx = (q + (0.5 if r % 2 == 0 else 0.0)) * pitch_u
            cy = (r + 0.55) * pitch_v
            hexa = [(cx + pitch_u * 0.5 * a, cy + pitch_v * b) for a, b in
                    ((0, 2 / 3), (-1, 1 / 3), (-1, -1 / 3), (0, -2 / 3), (1, -1 / 3), (1, 1 / 3))]
            hexa = [(clamp(a), clamp(b)) for a, b in hexa]
            half_cell = cx < 0.01 or cx > 0.99
            hole = [(a + (cx - a) * 0.30, b + (cy - b) * 0.30) for a, b in hexa]
            for k in range(6):
                n = (k + 1) % 6
                # k tăng thì đi ngược chiều kim đồng hồ khi nhìn từ trên với v hướng ra xa;
                # v ở đây là +z nên nhìn từ ngoài phải đảo lại
                a0, a1, b0, b1 = hexa[k], hexa[n], hole[k], hole[n]
                key = tuple(sorted((round(a, 6), round(b, 6)) for a, b in (a0, a1)))
                rims.setdefault(key, []).append((a0, a1))
                if half_cell:                                    # ô bị mép quai cắt: để đặc
                    mid = (cx, cy)
                    for p, q, h in ((a1, a0, thick), (a0, a1, 0)):
                        strap.quad(put(p, h), put(q, h), put(mid, h), put(p, h))
                    continue
                strap.quad(put(a1, thick), put(a0, thick), put(b0, thick), put(b1, thick))
                strap.quad(put(b1, thick), put(b0, thick), put(b0, 0), put(b1, 0))
                strap.quad(put(a0, 0), put(a1, 0), put(b1, 0), put(b0, 0))
    for found in rims.values():                                  # bịt thành ngoài của tấm quai
        if len(found) == 1:
            a0, a1 = found[0]
            strap.quad(put(a0, thick), put(a1, thick), put(a1, 0), put(a0, 0))
    # nẹp viền hai mép trước sau, che đường ziczac của các ô
    for v in (0.0, 1.0):
        path = [arch(i / 28, v, thick / 2) for i in range(29)]
        strap += tube(path, 0.0042, 6)
    out["quai"] = (plastic, strap.paint(lambda p: 0.80 + 0.20 * ramp(0.02, 0.05, p[1])))
    if side < 0:
        for _, shape in out.values():
            shape.scale(-1, 1, 1)
    return out.values()


def dep():
    """Đôi dép tổ ong, để hơi lệch nhau như vừa tháo ra."""
    out = Mesh()
    for side, turn, z in ((-1, 4, 0.004), (1, -5, -0.004)):
        for material, shape in slipper(side):
            out.add("than", material, shape.turn("y", turn).move(side * 0.062, 0, z))
    return out


# --- Chậu cây ---------------------------------------------------------------------------

def chau_cay():
    """Cây lưỡi hổ trong chậu men da lươn."""
    out = Mesh()
    pot = Material("men_da_luon", "7a4a22", 0.25)
    drip = lambda p: 0.50 + 0.5 * ramp(0.05, 0.22,
                                       p[1] + 0.022 * math.sin(7 * math.atan2(p[0], p[2]))
                                       + 0.012 * math.sin(17 * math.atan2(p[0], p[2])))
    out.add("than", pot, lathe([(0, 0.012), (0.105, 0.012), (0.112, 0.018), (0.128, 0.070),
                                (0.158, 0.150),
                                (0.168, 0.205), (0.160, 0.235), (0.172, 0.243), (0.180,
                                                            0.252), (0.178, 0.264),
                                (0.164, 0.266), (0.154, 0.256), (0.152, 0.225)], 32).paint(drip))
    out.add("than", pot, lathe([(0, 0), (0.150, 0), (0.185, 0.020), (0.180, 0.024), (0.146, 0.010),
                                (0, 0.010)], 32)
            .paint(lambda p: 0.55))
    bumps = [m.ball(0.0095, 8, 5).scale(1, 1, 0.6).move(0, 0, 0.1665).turn("y",
                                                            360 * k / 24).move(0, 0.196, 0)
             for k in range(24)]
    out.add("than", pot, *(b.paint(lambda p: (1, 0.95, 0.7)) for b in bumps))
    out.add("than", DAT, lathe([(0.153, 0.236), (0.10, 0.246), (0, 0.250)], 24)
            .warp(lambda p: (p[0], p[1] + 0.004 * math.sin(60 * p[0]) * math.sin(50 * p[2]), p[2])))
    rng = random.Random("luoi_ho")
    for k in range(17):
        ring = k / 16
        a = k * 2.4
        r = 0.018 + 0.092 * math.sqrt(ring)
        long = rng.uniform(0.52, 0.70) * (1 - 0.42 * ring)
        wide = rng.uniform(0.024, 0.031) * (1 - 0.15 * ring)
        lean, twist, bend = 0.05 + 0.26 * ring, rng.uniform(-50, 50), rng.uniform(-0.03, 0.03)

        def blade(u, v):
            t = 2 * u - 1
            w = wide * (0.72 + 0.5 * math.sin(math.pi * min(1,
                                                            v * 0.95 + 0.12))) * (1
                                                            - v ** 7) ** 0.6 * t
            if v > 0.999:
                w = 0.0012 * round(t)                            # ngọn còn ba đỉnh, cạnh 1,2 mm
            spin = math.radians(twist * v)
            cup = 0.42 * abs(w)
            return (w * math.cos(spin) + bend * v * v, long * v,
                    lean * long * v * v * 0.9 + cup + w * math.sin(spin))
        seed = rng.uniform(0, 9)
        green = grid(blade, 6, 16)

        def bands(p, seed=seed):
            return 0.62 + 0.30 * math.sin(p[1] * 95 + seed + 1.6 * math.sin(p[0] * 120 + seed)) \
                * (0.6 + 0.4 * math.sin(p[1] * 31 + seed))
        columns = []
        for i, (p, uv, _) in enumerate(green.corners):
            side = abs(2 * uv[0] - 1)
            tone = bands(p)
            columns.append((p, uv, (1.0, 0.98, 0.50) if side > 0.9 else (0.42 * tone + 0.06,
                                                            0.62 * tone + 0.06,
                                                                         0.44 * tone + 0.05)))
        green.corners = columns
        out.add("than", Material("la_luoi_ho", "b9c46a", 0.42, two_sided=True),
                green.move(0, 0.235, r).turn("y", math.degrees(a)))
    return out


# --- Bàn ghế ----------------------------------------------------------------------------

def ban_tron():
    """Bàn tròn inox xếp được, chân ống chữ X. Mặt bàn cao 0,74 m."""
    out = Mesh()
    r, top = 0.40, 0.74
    ringed = lambda p: 0.80 + 0.14 * math.sin(math.hypot(p[0], p[2]) * 260) * ramp(0.41, 0.30,
                                                            math.hypot(p[0], p[2])) \
        + 0.06 * math.sin(3 * math.atan2(p[2], p[0]) + 1)
    out.add("than", INOX, lathe([(0, top - 0.026), (r - 0.016, top - 0.026),
                                 (r - 0.004, top - 0.022), (r, top - 0.012),
                                 (r - 0.002, top - 0.002), (r - 0.010, top),
            (r - 0.018, top - 0.003),
                                 (r - 0.030, top - 0.006), (0.27, top - 0.006), (0.262,
                                                            top - 0.0045), (0.254, top - 0.006),
                                 (0.12, top - 0.006), (0.112, top - 0.0045), (0.104,
                                                            top - 0.006), (0, top - 0.006)], 56)
            .paint(ringed))
    legs = []
    for side in (-1, 1):                                         # hai khung chữ U bắt chéo
        w = 0.235 if side > 0 else 0.212
        foot, high = side * 0.27, -side * 0.22
        legs.append(tube(curve([(-w, 0.013, foot), (-w, 0.36, (foot + high) / 2),
                                (-w, top - 0.040, high)], 3),
                         0.011, 8))
        legs.append(tube(curve([(w, 0.013, foot), (w, 0.36, (foot + high) / 2),
                                (w, top - 0.040, high)], 3),
                         0.011, 8))
        legs.append(rod((-w, top - 0.037, high), (w, top - 0.037, high), 0.011, 8))
        legs.append(rod((-w, 0.115, foot * 0.86 + high * 0.14 * 0.4),
                        (w, 0.115, foot * 0.86 + high * 0.14 * 0.4), 0.008, 8))
    paint = rust("ban_tron")
    out.add("than", THEP, *(s.paint(paint) for s in legs))
    out.add("than", SAT_DEN, rod((-0.245, 0.365, 0.022), (-0.205, 0.365, 0.022), 0.009, 8),
            rod((0.205, 0.365, 0.022), (0.245, 0.365, 0.022), 0.009, 8),
            *(box((x - 0.018, x + 0.018), (top - 0.034, top - 0.0255), (-0.26, 0.26),
                  0.002) for x in (-0.20, 0.20)))
    out.add("than", NHUA_DEN, *(lathe([(0, 0), (0.014, 0), (0.016, 0.006), (0.015, 0.035),
                                       (0, 0.035)], 10)
                                .move(sx * w, 0, z) for sx in (-1, 1) for w, z in ((0.235, 0.27),
                                                            (0.212, -0.27))))
    return out


def ghe_nhua():
    """Ghế đẩu nhựa đỏ: mặt vuông bo góc có lỗ giữa, bốn chân loe. Mặt ngồi cao 0,45 m."""
    out = Mesh()
    top = 0.45

    def side_of(u, half, corner=3.6):
        a = math.tau * u - math.pi / 4
        c, s = math.cos(a), math.sin(a)
        k = (abs(c) ** corner + abs(s) ** corner) ** (-1 / corner)
        return (c * k * half, -s * k * half)

    def bottom(t):
        """Mép dưới của thành ghế: chạm đất ở bốn chân, vòm cao ở giữa mỗi cạnh."""
        if t >= 0.62:
            return 0.0
        return 0.315 * (1 - (t / 0.62) ** 5) ** 0.42

    def half_at(y):
        return 0.182 - 0.040 * (y / top) ** 0.9
    # cột dày hơn ở mép vòm để đường cong không gãy khúc
    half_side = [0.0, 0.15, 0.28, 0.38, 0.46, 0.52, 0.56, 0.59, 0.62, 0.70, 0.78, 0.86, 0.93,
                 1.0]
    spread = [-t for t in half_side[::-1]] + half_side[1:]
    around = [(k + 0.5 + t / 2) / 4 for k in range(4) for t in spread[:-1]]
    outer, inner = Shape(crease=35), Shape(crease=35)
    rows = 9
    shade = lambda p: 0.70 + 0.30 * ramp(0.0, 0.10, p[1])

    def spot(u, j, off):
        t = abs((u * 4) % 1 - 0.5) * 2                           # 0 giữa cạnh, 1 ở góc
        low = bottom(round(t, 6))
        y = low + (top - 0.018 - low) * j / rows
        groove = 0.0016 if 0.66 < t < 0.82 and j < rows else 0   # rãnh dọc trên mỗi chân
        x, z = side_of(u, half_at(y) - off - groove)
        return (x, y, z)
    for a, b in zip(around, around[1:] + around[:1]):
        for j in range(rows):
            outer.quad(spot(a, j, 0), spot(b, j, 0), spot(b, j + 1, 0), spot(a, j + 1, 0))
            inner.quad(spot(b, j, 0.004), spot(a, j, 0.004), spot(a, j + 1, 0.004),
                       spot(b, j + 1, 0.004))
        outer.quad(spot(b, 0, 0), spot(a, 0, 0), spot(a, 0, 0.004), spot(b, 0, 0.004))
    # mặt ghế: vành bo trùm ra ngoài thành, lõm nhẹ, lỗ tròn ở giữa
    seat = Shape(crease=40)
    half = half_at(top)
    rings = [(half_at(top - 0.018), top - 0.018, 3.6), (half + 0.004, top - 0.016, 3.6),
             (half + 0.005, top - 0.008, 3.6),
             (half - 0.002, top - 0.001, 3.6), (half - 0.010, top, 3.6),
            (half - 0.022, top - 0.004, 3.6),
             (0.085, top - 0.007, 2.6), (0.026, top - 0.007, 2.0), (0.021, top - 0.010,
                                                            2.0), (0.021, top - 0.022, 2.0)]
    for (h0, y0, c0), (h1, y1, c1) in zip(rings, rings[1:]):
        for a, b in zip(around, around[1:] + around[:1]):
            (p, q), (r, s) = (side_of(a, h0, c0), side_of(b, h0, c0)), (side_of(b, h1, c1),
                                                            side_of(a, h1, c1))
            seat.quad((p[0], y0, p[1]), (q[0], y0, q[1]), (r[0], y1, r[1]), (s[0], y1, s[1]))
    under = Shape()                                              # mặt dưới, chừa lỗ giữa
    for a, b in zip(around, around[1:] + around[:1]):
        (p, q), (r, s) = (side_of(a, 0.021, 2.0), side_of(b, 0.021, 2.0)), (side_of(b, half, 3.6),
                                                            side_of(a, half, 3.6))
        under.quad(*((x, top - 0.022, z) for x, z in (p, q, r, s)))
    out.add("than", NHUA_DO, *(s.paint(shade) for s in (outer, inner, seat)))
    out.add("than", Material("nhua_do_sam", "4a0c0a", 0.7), under)
    return out


SEAT = 0.45                             # mặt ngồi ghế gỗ


def chair(out, part):
    """Ghế gỗ tựa lưng, lưng ghế ở -Z, người ngồi nhìn về +Z."""
    tint = lambda p: 0.62 + 0.38 * ramp(0.0, 0.16, p[1])
    piece = Joiner(out, part, GO_SAM, tint)
    w, lean = 0.185, 0.16
    back = lambda s: s.warp(lambda p: (p[0], p[1], p[2] - max(0, p[1] - SEAT) * lean))
    for side in (-1, 1):
        x = sorted((side * w, side * (w - 0.036)))
        piece(x, (0, SEAT - 0.02), (0.150, 0.186), 0.004)
        piece(x, (0, SEAT), (-0.195, -0.160), 0.004)
        piece(x, (SEAT, 0.90), (-0.195, -0.160), 0.004, back)
        piece((min(x) + 0.008, max(x) - 0.008), (0.16, 0.185), (-0.162, 0.152), 0.003)
        piece((min(x) + 0.006, max(x) - 0.006), (SEAT - 0.075, SEAT - 0.02), (-0.162, 0.152), 0.003)
    for z0, z1, y0, y1 in ((0.160, 0.178, SEAT - 0.075, SEAT - 0.02),
                           (-0.188, -0.168, SEAT - 0.075, SEAT - 0.02),
                           (0.160, 0.176, 0.23, 0.255), (-0.186, -0.170, 0.23, 0.255)):
        piece((-w + 0.034, w - 0.034), (y0, y1), (z0, z1), 0.003)
    # mặt ngồi ba tấm, hơi lõm
    for k in range(3):
        a = -0.200 + 0.134 * k
        piece((a, a + 0.1325), (SEAT - 0.022, SEAT), (-0.160, 0.200), 0.004)
    bow = lambda s: back(s).warp(lambda p: (p[0], p[1] + 0.018 * (1 - (p[0] / w) ** 2),
                                            p[2] - 0.022 * (1 - (p[0] / w) ** 2)))
    top = Shape()
    n = 10
    for k in range(n):                                           # thanh đầu lưng uốn cong
        a, b = -w - 0.004 + (2 * w + 0.008) * k / n, -w - 0.004 + (2 * w + 0.008) * (k + 1) / n
        slab = box((a, b), (0.825, 0.905), (-0.199, -0.172))
        if k:
            slab.corners = [c for t in range(0, len(slab.corners), 3) for c in slab.corners[t:t + 3]
                            if not all(abs(q[0][0] - a) < 1e-9 for q in slab.corners[t:t + 3])]
        if k < n - 1:
            slab.corners = [c for t in range(0, len(slab.corners), 3) for c in slab.corners[t:t + 3]
                            if not all(abs(q[0][0] - b) < 1e-9 for q in slab.corners[t:t + 3])]
        top += slab
    top.map_uv(lambda p: (p[1], p[0]))
    top = wood(top, "dau")
    out.add(part, GO_SAM, bow(top).paint(tint))
    for x in (-0.09, 0, 0.09):
        piece((x - 0.019, x + 0.019), (SEAT + 0.075, 0.835), (-0.190, -0.180), 0.003,
              lambda s: back(s).warp(
            lambda p: (p[0], p[1], p[2] - 0.02 * (1 - (p[0] / w) ** 2) * ramp(SEAT, 0.83, p[1]))))
    piece((-w + 0.034, w - 0.034), (SEAT + 0.05, SEAT + 0.085), (-0.190, -0.170), 0.003, back)


def ghe_be():
    """Ghế tựa nhựa của trẻ con, mặt ngồi cao 0,26 m. Lưng ghế ở -Z, bé ngồi nhìn về +Z."""
    out, plastic = Mesh(), Material("nhua_ghe_be", rough=0.45)
    body, trim = "c9543a", "e0b04a"
    worn = lambda p: 0.66 + 0.34 * ramp(0.0, 0.10, p[1])
    add = lambda shape, colour=body: out.add("than", plastic, dyed(shape.paint(worn), colour))
    seat, half = 0.26, 0.145
    add(extrude(rounded(half, half, 0.030), 0, 0.016, 0.004).turn("x", -90).move(0, seat - 0.016, 0))
    for a, b in (((-half + 0.012, half - 0.012), (half - 0.026, half - 0.014)),
                 ((-half + 0.012, half - 0.012), (-half + 0.014, -half + 0.026))):
        add(box(a, (seat - 0.045, seat - 0.015), b, 0.003))
    lean = lambda p: (p[0], p[1], p[2] - max(0.0, p[1] - seat) * 0.20)
    for side in (-1, 1):
        splay = lambda p: (p[0] * (1 + 0.16 * (1 - p[1] / seat)), p[1], p[2] * (1 + 0.16 * (1 - p[1] / seat)))
        x = sorted((side * (half - 0.004), side * (half - 0.032)))
        for z in ((half - 0.032, half - 0.004), (-half + 0.004, -half + 0.032)):
            add(box(x, (0, seat - 0.012), z, 0.005).warp(splay))
        add(box(x, (seat - 0.010, 0.54), (-half + 0.006, -half + 0.028), 0.005).warp(lean))
    bow = lambda s: s.warp(lambda p: lean((p[0], p[1] + 0.012 * (1 - (p[0] / half) ** 2), p[2])))
    slices = 6
    for y0, y1, colour in ((0.43, 0.545, trim), (0.345, 0.385, body)):
        front = lambda u, v: ((u - 0.5) * 2 * (half - 0.005), y0 + (y1 - y0) * v, -half + 0.038 - 0.018 * (1 - (2 * u - 1) ** 2))
        back = lambda u, v: (lambda q: (q[0], q[1], q[2] - 0.012))(front(u, v))
        add(bow(street.slab(front, back, slices, 2)), colour)
    # mặt gấu dán trên lưng ghế, mòn gần hết
    for x, y, r in ((0, 0.487, 0.030), (-0.026, 0.514, 0.011), (0.026, 0.514, 0.011)):
        face = lathe([(0, 0), (r, 0), (r * 0.9, 0.0015), (0, 0.0015)], 16).turn("x", 90)
        add(face.move(x, y + 0.010, -half + 0.0208 + 0.018 * (x / half) ** 2).warp(lean), "8a5a3a")
    return out


def ghe_go():
    out = Mesh()
    chair(out, "than")
    return out


def ghe_phu_khan():
    """Ghế gỗ phủ khăn trắng: khăn thả bằng mô phỏng, trùm lưng ghế rồi đổ xuống mặt ngồi."""
    out = Mesh()
    chair(out, "than")
    # đường khăn nhìn ngang: từ sau lưng, qua đầu ghế, xuống mặt ngồi, thả qua mép trước
    side = [(0.34, -0.30), (0.950, -0.304), (0.950, -0.226), (SEAT + 0.014, -0.140),
            (SEAT + 0.014, 0.216), (0.20, 0.222)]
    marks = [0.0]
    for (y0, z0), (y1, z1) in zip(side, side[1:]):
        marks.append(marks[-1] + math.hypot(y1 - y0, z1 - z0))
    long, wide = marks[-1], 0.88

    def start(u, v):
        s = v * long
        k = max(i for i in range(len(marks) - 1) if marks[i] <= s + 1e-9)
        t = (s - marks[k]) / (marks[k + 1] - marks[k])
        (y0, z0), (y1, z1) = side[k], side[k + 1]
        x = (u - 0.5) * wide
        return (x, y0 + (y1 - y0) * t + 0.004 * math.sin(23 * u + 5 * v),
                z0 + (z1 - z0) * t + 0.003 * math.sin(17 * v + 9 * u))
    blocks = [((-0.214, SEAT - 0.09, -0.200), (0.214, SEAT + 0.003, 0.214))]
    for k in range(5):                                           # lưng ghế ngả, xếp bậc
        y0, y1 = SEAT + 0.09 * k, SEAT + 0.09 * (k + 1) + (0.029 if k == 4 else 0)
        z = -0.16 * (y1 - SEAT) - (0.010 if k > 2 else 0)
        blocks.append(((-0.206, y0, -0.216 + z), (0.206, y1, -0.144 + z)))
    columns, rows = 44, 58
    # ma sát giữ khăn khỏi tuột: trên đầu ghế và ở khe giữa lưng với mặt ngồi
    held = lambda u, v: abs(u - 0.5) * wide < 0.18 and (marks[1] <= v * long <= marks[2]
                                                       or abs(v * long - marks[3]) < 0.012)
    spots = m.drape(start, wide, long, columns, rows, blocks, held, steps=150)
    cloth = grid(lambda u, v: spots[round(v * rows)][round(u * columns)], columns, rows)
    cloth.crease = 80
    out.add("khan", VAI_TRANG, cloth.paint(lambda p: (0.80 + 0.20 * ramp(0.1, 0.5, p[1]),) * 3))
    return out


# --- Mâm cơm ----------------------------------------------------------------------------

def bowl(r=0.058, h=0.056):
    """Bát ăn cơm: (mặt ngoài để vẽ gà, phần trong và chân)."""
    outside = lathe([(r * 0.42, 0.007), (r * 0.62, 0.012), (r * 0.86, h * 0.55), (r, h)], 30,
                    uv=lambda u, v: (2 * u, 1 - v))
    rest = lathe([(0, 0.004), (r * 0.36, 0.004), (r * 0.38, 0), (r * 0.42, 0), (r * 0.42, 0.007)],
                 30) \
        + lathe([(r, h), (r * 0.975, h + 0.0012), (r * 0.95, h), (r * 0.80, h * 0.55),
                 (r * 0.5, 0.014), (0, 0.012)], 30)
    return outside, rest


def rice(seed, r=0.050):
    rng = random.Random(seed)
    phase = [rng.uniform(0, 6.3) for _ in range(4)]
    dome = lathe([(r, 0.044), (r * 0.8, 0.060), (r * 0.5, 0.071), (r * 0.22, 0.076), (0, 0.077)],
                 20)
    dome.warp(lambda p: (p[0],
                         p[1] + 0.0018 * math.sin(p[0]
                                                  * 330 + phase[0]) * math.sin(p[2]
                                                            * 310 + phase[1]), p[2]))
    grains = []
    for _ in range(150):
        a, q = rng.uniform(0, math.tau), r * 0.92 * math.sqrt(rng.random())
        y = 0.0445 + 0.033 * (1 - (q / r) ** 1.7)
        grain = m.ball(0.0012, 4, 3, 1).scale(2.6, 1, 1).turn("y", rng.uniform(0, 180)).turn("z",
                                                            rng.uniform(-30, 30))
        grains.append(grain.move(q * math.cos(a), y, q * math.sin(a)).paint(lambda p,
                                                            k=rng.uniform(0.86, 1): k))
    return [dome, *grains]


def mam_com(bowls=2):
    """Mâm nhôm cho hai người. Mỗi bát là một node riêng (bat_1, bat_2) kèm đôi đũa."""
    out = Mesh()
    r = 0.25
    tray = lathe([(0, 0), (0.205, 0), (0.218, 0.004), (0.233, 0.021), (0.246, 0.024), (r, 0.0225),
                  (r, 0.0255),
                  (0.245, 0.0275), (0.231, 0.0245), (0.216, 0.0075), (0.203, 0.0035),
            (0, 0.0035)], 56)
    tray.map_uv(lambda p: (0.5 + p[0] / 0.5, 0.5 + p[2] / 0.5))
    out.add("than", Material("nhom", "dcdcda", 0.38, 0.75, image="mam_nhom"), tray)
    floor = 0.0035
    paint, white = Material("bat_ga", "ffffff", 0.2, image="bat_ga"), SU
    grain = Material("com", "efece0", 0.8)
    chop = Material("dua", "5b2a17", 0.45)
    for name, side in (("bat_1", 1), ("bat_2", -1))[:bowls]:             # bat_1 gần người xem (+Z)
        x, z = 0.0, side * 0.142
        outside, rest = bowl()
        turn = 0 if side > 0 else 180
        out.add(name, paint, outside.turn("y", turn - 38).move(x, floor, z))
        out.add(name, white, rest.move(x, floor, z))
        out.add(name, grain, *(s.move(x, floor, z) for s in rice(name)))
        # đũa gác lên vành mâm, bên tay phải người ăn
        for k in (0, 1):
            a, b = (0.078 + 0.010 * k, floor + 0.003, 0.068 - 0.004 * k), (0.138 + 0.016 * k,
                                                            0.0365, 0.252 - 0.008 * k)
            stick = tube([a, b], [0.0021, 0.0036], 6)
            out.add(name, chop, stick.turn("y", turn))

    # tô canh có nắp đậy
    x, z = -0.108, 0.012
    lid_blue = lambda p: (0.25, 0.38,
                          0.66) if 0.079 < p[1] < 0.0835 or 0.0635 < p[1] < 0.0665 else (1, 1, 1)
    out.add("than", MEN_LAM, lathe([(0.036, 0.004), (0.060, 0.014), (0.076, 0.040), (0.080, 0.058)],
                                   32,
                                   uv=lambda u, v: (3 * u, 1 - v)).move(x, floor, z))
    out.add("than", white, lathe([(0, 0), (0.036, 0), (0.036, 0.004)], 32).move(x, floor, z),
            lathe([(0.080, 0.058), (0.084, 0.0585), (0.084, 0.0615), (0.079, 0.0635),
                   (0.0775, 0.0665), (0.068, 0.0755),
                   (0.0615, 0.079), (0.055, 0.0835), (0.030, 0.0920), (0.012, 0.0945), (0.008,
                                                            0.099), (0.012, 0.106),
                   (0.011, 0.111), (0, 0.114)], 32).paint(lid_blue).move(x, floor, z))

    # chén nước mắm ớt
    x, z = 0.020, 0.012
    out.add("than", white, lathe([(0, 0), (0.017, 0), (0.019, 0.004), (0.036, 0.022),
                                  (0.0345, 0.0225), (0.030, 0.0165)], 24)
            .paint(lambda p: (0.35, 0.45, 0.68) if p[1] > 0.0215 else (1, 1, 1)).move(x, floor, z))
    out.add("than", Material("nuoc_mam", "8a3d0c", 0.08),
            lathe([(0.0305, 0.0165), (0, 0.0165)], 24).move(x, floor, z))
    rng = random.Random("ot")
    chilli = Material("ot", "c41d12", 0.35)
    for _ in range(7):
        a, q = rng.uniform(0, math.tau), rng.uniform(0.004, 0.023)
        ring = [(0.0032 * math.cos(b), 0,
                 0.0032 * math.sin(b)) for b in (math.tau * k / 8 for k in range(8))]
        out.add("than", chilli, tube(ring, 0.0011, 4, loop=True)
                .move(x + q * math.cos(a), floor + 0.0172, z + q * math.sin(a)))

    braised_pork(out, 0.125, floor, -0.012)
    return out


def mam_mot_bat():
    """Mâm của chú Bảy ở căn 503: một mình một bát. Lúc lạ (mam_com_them_bat) là mam_com đủ hai bát."""
    return mam_com(1)


def braised_pork(out, x, y, z):
    """Đĩa thịt kho trứng: trứng nâu, thịt ba chỉ, nước màu."""
    out.add("than", SU, lathe([(0, 0), (0.032, 0), (0.034, 0.003), (0.060, 0.017), (0.0595, 0.0185),
                               (0.046, 0.0125)], 28)
            .paint(lambda p: (0.35, 0.45, 0.68) if p[1] > 0.0165 else (1, 1, 1)).move(x, y, z))
    out.add("than", Material("nuoc_kho", "5a2a0e", 0.12),
            lathe([(0.0465, 0.0125), (0, 0.0128)], 28).move(x, y, z))
    egg, meat, fat = Material("trung", "a8692f", 0.4), Material("thit", "74381c",
                                                            0.45), Material("mo", "c9925c", 0.35)
    for dx, dz, turn in ((-0.017, 0.016, 20), (0.018, 0.019, 80)):
        out.add("than", egg, m.ball(0.0155, 14, 9).scale(1.22, 1, 1).turn("y", turn).move(x + dx,
                                                            y + 0.021, z + dz))
    for dx, dz, turn in ((-0.022, -0.014, 15), (0.003, -0.004, 50), (0.024, -0.012, -20),
                         (0.002, -0.030, 5)):
        lean = box((-0.012, 0.012), (0, 0.011), (-0.010, 0.010), 0.002)
        skin = box((-0.012, 0.012), (0.011, 0.017), (-0.010, 0.010), 0.002)
        for material, piece in ((meat, lean), (fat, skin)):
            out.add("than", material, piece.turn("z", turn * 0.4).turn("y", turn).move(x + dx,
                                                            y + 0.012, z + dz))


# --- Đồ điện ----------------------------------------------------------------------------

def tivi(picture=""):
    """Tivi bóng hình đời 1990, ăng-ten râu, khăn ren phủ nóc. Mặt kính là node man_hinh.

    `picture`: tên ảnh trong pictures.py mà màn hình đang chiếu, bỏ trống là tivi tắt."""
    out = Mesh()
    half, high, front = 0.255, 0.44, 0.215
    foot = 0.018
    shell = Material("vo_nhua", "3b3a3c", 0.55)
    face = Material("mat_nhua", "2c2b2d", 0.38)

    # thân sau thót lại: các vòng chữ nhật bo góc nối nhau
    def loop(hx, y0, y1, corner, z):
        return [(px, (y0 + y1) / 2 + py, z) for px, py in rounded(hx, (y1 - y0) / 2, corner, 3)]
    rings = [loop(half - 0.004, foot + 0.004, high - 0.004, 0.012, front - 0.030),
             loop(half - 0.004, foot + 0.004, high - 0.004, 0.012, 0.075),
             loop(half - 0.022, foot + 0.012, high - 0.022, 0.018, 0.060), loop(0.165, foot + 0.040,
                                                            high - 0.075, 0.03, -0.130),
             loop(0.150, foot + 0.050, high - 0.095, 0.03, -0.205), loop(0.138, foot + 0.062,
                                                            high - 0.107, 0.025, -0.212)]
    body = Shape(crease=35)
    n = len(rings[0])
    for near, back in zip(rings, rings[1:]):
        for i in range(n):
            k = (i + 1) % n
            body.quad(near[i], back[i], back[k], near[k])
    for i in range(1, n - 1):
        body.tri(rings[-1][0], rings[-1][i + 1], rings[-1][i])
    out.add("than", shell, body.paint(lambda p: 0.8 + 0.2 * ramp(-0.2, 0.1, p[2])))
    for k in range(9):                                           # khe tản nhiệt trên lưng
        z = 0.035 - 0.017 * k
        y = m.mix((high - 0.022,), (high - 0.075,), (0.060 - z) / 0.19)[0]
        out.add("than", TOI, box((-0.10, 0.10), (y - 0.002, y + 0.0012), (z - 0.004, z + 0.004)))

    # khung mặt trước: viền ngoài, vát vào màn hình
    sw, s0, s1 = 0.208, foot + 0.085, high - 0.026               # nửa rộng, đáy, đỉnh màn hình
    steps = 6
    plan = [(half, foot, high, 0.016, front - 0.030), (half, foot, high, 0.016, front - 0.006),
            (half - 0.006, foot + 0.006, high - 0.006, 0.014, front),
            (sw + 0.012, s0 - 0.012, s1 + 0.012, 0.034, front), (sw, s0, s1, 0.028, front - 0.018)]
    rim = Shape(crease=35)
    lines = [[(px, (a + b) / 2 + py, z) for px, py in rounded(hx, (b - a) / 2, c, steps)] for hx, a,
             b, c, z in plan]
    n = len(lines[0])
    for outer, inner in zip(lines, lines[1:]):
        for i in range(n):
            k = (i + 1) % n
            rim.quad(outer[i], outer[k], inner[k], inner[i])
    for i in range(1, n - 1):                                    # bịt phía sau khung
        rim.tri(lines[0][0], lines[0][i + 1], lines[0][i])
    out.add("than", face, rim)

    # kính phồng, uv 0..1 xuôi chiều người xem
    def glass(u, v):
        a, b = 2 * u - 1, 2 * v - 1
        bulge = 0.020 * (1 - 0.62 * a * a - 0.38 * b * b)
        return (a * (sw + 0.004), (s0 + s1) / 2 + b * ((s1 - s0) / 2 + 0.004),
                front - 0.024 + bulge)
    out.add("man_hinh", Material("man_hinh_sang", "303438", 0.12, glow="ffffff", power=1.1, image=picture) if picture
            else Material("kinh_man_hinh", "20282a", 0.08), grid(glass, 20, 16))

    # dải điều khiển: loa, nút, đèn báo
    y = foot + 0.040
    for k in range(18):
        x = -half + 0.030 + 0.0085 * k
        out.add("than", TOI, box((x, x + 0.0035), (y - 0.017, y + 0.017),
                                 (front - 0.001, front + 0.0006)))
    for k in range(5):
        out.add("than", shell, box((0.020 + 0.026 * k, 0.040 + 0.026 * k), (y - 0.005, y + 0.005),
                                   (front - 0.001, front + 0.004), 0.0012))
    out.add("than", NHUA_DEN, lathe([(0.0165, 0), (0.0155, 0.010), (0.013, 0.012), (0, 0.012)],
                                    20).turn("x", 90)
            .move(half - 0.040, y, front - 0.0005))
    out.add("than", Material("den_bao", "ff3020", 0.4, glow="ff2010", power=1.5),
            m.ball(0.0028, 8, 6).move(0.168, y, front + 0.001))
    out.add("than", THEP, box((-0.034, 0.034), (s0 - 0.030, s0 - 0.021),
                              (front - 0.001, front + 0.0012), 0.0005))
    out.add("than", NHUA_DEN, *(lathe([(0, 0), (0.016, 0), (0.018, foot + 0.004),
                                       (0, foot + 0.004)], 12).move(sx * 0.19, 0, z)
                                for sx in (-1, 1) for z in (0.165, -0.0)))

    # khăn ren: phủ nóc, thả một mép răng cưa ra trước
    top = high + 0.002

    def lace(u, v):
        x = (2 * u - 1) * 0.215
        hang = 0.020 + 0.012 * (1 - abs(2 * u - 1)) + 0.006 * abs(math.sin(math.pi * 9 * u))
        s = -hang + (0.150 + hang) * v
        if s < 0:
            return (x, top + s, front + 0.0035)
        return (x, top + 0.0012, front + 0.0035 - s)
    cloth = grid(lace, 54, 16)
    cloth.crease = 50
    holes = lambda p: 0.70 if (round(p[0] * 125) + round((p[1] - p[2]) * 125)) % 2 else 1.0
    out.add("than", VAI_TRANG, cloth.paint(holes))
    # ăng-ten râu
    out.add("than", NHUA_DEN, lathe([(0, 0), (0.042, 0), (0.040, 0.012), (0.022, 0.026),
                                     (0, 0.030)], 20).move(0.02, top + 0.002, 0.14))
    for sx, tip in ((-1, (-0.20, 0.36)), (1, (0.23, 0.30))):
        a = (0.02 + sx * 0.010, top + 0.024, 0.14)
        b = (0.02 + tip[0], top + tip[1], 0.12)
        mid = m.mix(a, b, 0.5)
        out.add("than", THEP, rod(a, mid, 0.0028, 6), rod(mid, b, 0.0018, 6),
                m.ball(0.004, 6, 5).move(*b))
    return out


def tivi_nhieu():
    """Tivi căn 403 lúc bình thường: chỉ có nhiễu hạt (src/fx/tv_screen.gd cho nó nhảy)."""
    return tivi("nhieu_hat")


def tivi_hanh_lang():
    """Sai lệch tivi_thay_ban: chiếu hành lang bắc tầng 4, có người đứng."""
    return tivi("hanh_lang_4")


def quat_tran():
    """Quạt trần ba cánh sắt. Cánh là node "canh", tâm quay đúng gốc của nó."""
    out = Mesh()
    cream = Material("son_kem", "c9c7ae", 0.45)
    blade_paint = Material("canh_quat", "a9bba9", 0.5)
    hub = -0.375
    out.add("than", cream, lathe([(0, -0.062), (0.020, -0.060), (0.045, -0.040), (0.058, -0.012),
                                  (0.060, 0), (0, 0)], 24),
            lathe([(0.0, hub + 0.030), (0.058, hub + 0.030), (0.090, hub + 0.044),
                   (0.098, hub + 0.064), (0.088, hub + 0.090),
                   (0.050, hub + 0.108), (0.024, hub + 0.128), (0.020, hub + 0.145), (0,
                                                            hub + 0.145)], 32)
            .paint(lambda p: 0.72 + 0.28 * ramp(hub + 0.03, hub + 0.09, p[1])))
    out.add("than", THEP, rod((0, hub + 0.14, 0), (0, -0.055, 0), 0.0105, 12))
    out.part("canh", (0, hub, 0))
    out.add("canh", cream, lathe([(0, -0.044), (0.022, -0.042), (0.050, -0.028), (0.064, -0.006),
                                  (0.064, 0.012), (0.056, 0.024),
                                  (0, 0.024)], 28).move(0, hub, 0))
    dusty = lambda p: 0.74 + 0.26 * ramp(0.60, 0.25, math.hypot(p[0], p[2]))
    outline = [(-0.045, 0.165), (0.045, 0.165), (0.058, 0.30), (0.066, 0.52), (0.062, 0.635),
               (0.045, 0.668), (0.0, 0.678),
               (-0.045, 0.668), (-0.062, 0.635), (-0.066, 0.52), (-0.058, 0.30)]
    for k in range(3):
        blade = extrude(outline, -0.0012, 0.0012, 0.0005)        # nằm trong (x, y), y là bán kính
        blade.warp(lambda p: (p[0], p[1], p[2] + 0.010 * (1 - (p[0] / 0.066) ** 2)))     # khum nhẹ
        blade.turn("x", -90)
        blade.warp(lambda p: (p[0], p[1] - p[0] * 0.21, p[2]))   # góc cắt gió
        arm = box((-0.019, 0.019), (-0.004, 0.000), (-0.235, -0.050), 0.0012)
        arm.warp(lambda p: (p[0] * (1 + 1.1 * ramp(-0.12, -0.23, p[2])),
                            p[1] - 0.002 - p[0] * 0.21 * ramp(-0.10, -0.17, p[2]), p[2]))
        screws = [m.ball(0.0055, 8, 5, 0.6).move(x, -0.006 - x * 0.21, z) for x,
                  z in ((-0.018, -0.185), (0.018, -0.185), (0, -0.215))]
        for material, shapes in ((blade_paint, [blade.paint(dusty)]), (SAT_DEN, [arm, *screws])):
            for s in shapes:                                     # cánh thứ nhất chỉ về +X
                out.add("canh", material, s.turn("y", -90 + 120 * k).move(0, hub, 0))
    return out


def den_ong():
    """Đèn huỳnh quang 1,2 m gắn tường: máng sắt, chuột, ống sáng là node "ong_sang"."""
    out = Mesh()
    half = 0.612
    case = Material("mang_den", rough=0.5)                    # một vật liệu, màu nhuộm ở đỉnh: có hơn hai chục bộ
    old = rust("den_ong", -9)
    out.add("than", case, dyed(box((-half, half), (0, 0.050), (0, 0.040), 0.004).paint(
        lambda p: tuple(1 - (1 - c) * 0.45 * ramp(0.50, 0.61, abs(p[0])) for c in old(p))), "c6c8bf"))
    y, z = 0.025, 0.072
    for side in (-1, 1):
        a, b = sorted((side * (half - 0.012), side * (half + 0.004)))
        outline = [(-0.020, 0.036), (0.020, 0.036)] + [(0.021 * math.cos(q),
                                                        0.072 + 0.021 * math.sin(q))
                                                        for q in (math.pi
                                                            * k / 10 for k in range(11))]
        cap = extrude(outline, a, b, 0.0015)                     # (y, z) đùn theo x
        cap.warp(lambda p: (p[2], y + p[0], p[1]))
        out.add("than", case, dyed(cap, "dcd9cc"))
        out.add("than", case, dyed(rod((side * 0.572, y, z), (side * 0.601, y, z), 0.0165, 18), "8d8e8c"))
    glow = Material("ong_huynh_quang", "f2f7f4", 0.4, glow="dff0ea", power=4.0)
    out.add("ong_sang", glow, rod((-0.545, y, z), (0.545, y, z), 0.0155, 18, False))
    out.add("than", case, *(dyed(rod((s * 0.5449, y, z), (s * 0.573, y, z), 0.0156, 18, False), "57504a")
                                  for s in (-1, 1)))
    out.add("than", case, dyed(lathe([(0.0105, 0), (0.0105, 0.030), (0.008, 0.034), (0, 0.034)], 14)
                                   .turn("x", 90).move(0.30, y, 0.0395), "d8d6cb"))
    wire = curve([(-0.46, 0.046, 0.012), (-0.47, 0.083, 0.008), (-0.455, 0.123, 0.006),
                  (-0.46, 0.170, 0.005)], 5)
    out.add("than", case, dyed(tube(wire, 0.0035, 6), "2a2624"))
    return out


# --- Thảm và bàn trực -------------------------------------------------------------------

def tham_chan():
    """Thảm vải vụn bện hình bầu dục, các vòng màu lộn xộn."""
    out = Mesh()
    rng = random.Random("tham")
    dyes = [linear(c) for c in ("9a3a30", "35507c", "b98c3c", "3f6a4a", "a69f8c", "75395a",
                                "3a3738", "a8623a")]
    turns, count, wide = 12, 84, 0.0162
    half_line = 0.105                                            # đoạn thẳng ở giữa hình bầu dục

    def spot(ring, i, across, high):
        a = math.tau * i / count
        r = max(0.0, (ring + across) * wide)
        x = r * math.cos(a) + half_line * clamp(math.cos(a) * 3, -1, 1)
        return (x, high, r * math.sin(a))
    lumps = []
    last = None
    for ring in range(turns):
        dye = rng.choice([d for d in dyes if d != last])
        other = rng.choice(dyes)
        last = dye
        braid = Shape(crease=70)
        section = ((0.0, 0.003), (0.22, 0.0115), (0.62, 0.0125), (1.0, 0.003))
        for (a0, h0), (a1, h1) in zip(section, section[1:]):
            for i in range(count):
                k = (i + 1) % count
                # mép hai vòng kề nhau cùng độ cao nên không hở
                puff = lambda j, h: h if h < 0.005 else \
                    h + 0.0025 * (1 if j % 2 else -1) + 0.0015 * math.sin(j * 0.9 + ring)
                braid.quad(spot(ring, i, a1, puff(i, h1)), spot(ring, i, a0, puff(i, h0)),
                           spot(ring, k, a0, puff(k, h0)), spot(ring, k, a1, puff(k, h1)))
        def weave(p, dye=dye, other=other, ring=ring):
            a = math.atan2(p[2], p[0])
            c = other if math.sin(a * (ring + 2) + ring * 1.7) > 0.45 else dye
            dirt = 0.55 + 0.45 * ramp(0.004, 0.013, p[1])
            wear = 1 - 0.25 * ramp(0.16, 0.03, math.hypot(p[0], p[2]))
            return tuple(clamp(v * dirt * wear) for v in c)
        lumps.append(braid.paint(weave))
    edge = Shape()                                               # thành ngoài chạm sàn
    r = turns
    for i in range(count):
        k = (i + 1) % count
        edge.quad(spot(r, k, 0, 0), spot(r, i, 0, 0), spot(r, i, 0, 0.003), spot(r, k, 0, 0.003))
    for i in range(1, count - 1):                                # mặt dưới
        edge.tri(spot(r, 0, 0, 0), spot(r, i, 0, 0), spot(r, i + 1, 0, 0))
    out.add("than", Material("vai_vun", "ffffff", 1.0), *lumps, edge.paint(lambda p: 0.08))
    return out


DESK = 0.775                            # mặt bàn trực, khớp khối va chạm trong san.tscn


def ban_truc():
    """Bàn gỗ của bảo vệ, 1,2 x 0,6 m. Ngăn kéo và chỗ ngồi ở +Z; sổ trực đọc xuôi từ +Z."""
    out = Mesh()
    tint = lambda p: 0.55 + 0.45 * ramp(0.0, 0.18, p[1])
    piece = Joiner(out, "than", GO_SAM, tint)
    for k in range(4):                                           # mặt bàn bốn tấm
        piece((-0.60, 0.60), (DESK - 0.032, DESK), (-0.30 + 0.15 * k, -0.15 + 0.15 * k), 0.003)
    top = DESK - 0.032
    for x in (-0.57, 0.52):
        for z in (-0.275, 0.225):
            piece((x, x + 0.05), (0, top), (z, z + 0.05), 0.004)
    piece((-0.52, 0.52), (top - 0.11, top), (-0.268, -0.248), 0.003)
    piece((-0.52, 0.52), (0.16, top - 0.11), (-0.262, -0.250), 0.002)      # ván che chân
    for x in (-0.562, 0.542):
        piece((x, x + 0.02), (top - 0.11, top), (-0.225, 0.225), 0.003)
        piece((x, x + 0.02), (0.10, 0.14), (-0.225, 0.225), 0.003)
    piece((-0.52, 0.10), (top - 0.028, top), (0.238, 0.262), 0.003)
    # hộc bên phải: ngăn kéo trên, cánh tủ dưới
    piece((0.10, 0.12), (0.14, top), (-0.248, 0.262), 0.003)
    piece((0.12, 0.52), (0.14, 0.16), (-0.248, 0.255), 0.003)
    piece((0.128, 0.512), (top - 0.135, top - 0.008), (0.245, 0.272), 0.005)
    piece((0.128, 0.512), (0.168, top - 0.145), (0.245, 0.262), 0.005)
    piece((0.175, 0.465), (0.215, top - 0.192), (0.254, 0.270), 0.0075)
    out.add("than", TOI, box((0.12, 0.52), (0.16, top - 0.002), (0.236, 0.243)))
    for x, y, z in ((0.32, top - 0.072, 0.272), (0.150, 0.46, 0.262)):
        out.add("than", DONG, lathe([(0.013, 0), (0.007, 0.006), (0.007, 0.012), (0.014, 0.018),
                                     (0.012, 0.026), (0, 0.028)], 16)
                .turn("x", 90).move(x, y, z - 0.0005))

    # sổ trực: bìa có nhãn, ruột giấy, bút bi
    cover = Material("bia_so", "ffffff", 0.75, image="bia_so")
    x, z, w, d = 0.16, 0.06, 0.115, 0.155
    lid = box((-w, w), (0.027, 0.030), (-d, d), 0.001)
    lid.map_uv(lambda p: (0.5 + p[0] / (2 * w), 0.5 + p[2] / (2 * d)))
    base = box((-w, w), (0, 0.003), (-d, d), 0.001).map_uv(lambda p: (0.3, 0.9))
    spine = box((-w - 0.0015, -w + 0.002), (0.001, 0.029), (-d, d),
                0.0008).map_uv(lambda p: (0.03, 0.5))
    pages = box((-w + 0.002, w - 0.005), (0.003, 0.027), (-d + 0.004, d - 0.004))
    for material, shape in ((cover, lid), (cover, base), (cover, spine), (GIAY, pages)):
        out.add("so_truc", material, shape.turn("y", 9).move(x, DESK + 0.0003, z))
    pen = Material("but_bi", "1f4fa0", 0.35)
    a, b = (x + 0.150, DESK + 0.0052, z + 0.075), (x + 0.185, DESK + 0.0052, z - 0.060)
    out.add("so_truc", pen, rod(m.mix(a, b, 0.0), m.mix(a, b, 0.32), 0.0048, 8))
    out.add("so_truc", SU, rod(m.mix(a, b, 0.32), m.mix(a, b, 0.94), 0.0040, 8),
            tube([m.mix(a, b, 0.94), b], [0.0040, 0.0008], 8))

    # đèn bàn: đế gang, cần cong, chao sắt xanh
    green = Material("chao_den", "2d5a47", 0.35)
    lx, lz = -0.36, -0.10
    out.add("den_ban", green, lathe([(0, 0), (0.080, 0), (0.082, 0.010), (0.070, 0.020),
                                     (0.022, 0.028), (0.014, 0.040), (0, 0.040)], 28)
            .move(lx, DESK, lz))
    neck = curve([(lx, DESK + 0.035, lz), (lx, DESK + 0.20, lz - 0.02),
                  (lx + 0.015, DESK + 0.325, lz + 0.03),
                  (lx + 0.035, DESK + 0.345, lz + 0.105), (lx + 0.045, DESK + 0.315,
                                                           lz + 0.145)], 5)
    out.add("den_ban", THEP, tube(neck, 0.006, 8))
    out.add("den_ban", NHUA_DO, lathe([(0.0075, 0), (0.0075, 0.007), (0, 0.009)],
                                      10).move(lx + 0.045, DESK + 0.018, lz + 0.030))
    shade = lathe([(0.088, -0.062), (0.090, -0.060), (0.078, -0.025), (0.048, 0.010),
                   (0.024, 0.024), (0.018, 0.045), (0, 0.048)], 30)
    inside = lathe([(0.088, -0.062), (0.076, -0.027), (0.046, 0.007), (0.022, 0.020), (0, 0.021)],
                   30).flip()
    bulb = m.ball(0.026, 16, 10, 1.15).move(0, -0.020, 0)
    at = lambda s: s.turn("x", -16).turn("z", 6).move(lx + 0.045, DESK + 0.300, lz + 0.148)
    out.add("den_ban", green, at(shade))
    out.add("den_ban", Material("long_chao", "e8e0c8", 0.6), at(inside))
    out.add("bong_den", Material("bong_vang", "fff0c8", 0.4, glow="ffd48a", power=3.0), at(bulb))

    # phích nước và ly trà
    px, pz = 0.47, -0.13
    out.add("do_ban", Material("phich", "a8241f", 0.35),
            lathe([(0.052, 0.012), (0.056, 0.018), (0.056, 0.185), (0.048, 0.212)], 26)
            .move(px, DESK, pz))
    out.add("do_ban", THEP, lathe([(0, 0), (0.056, 0), (0.057, 0.012), (0.052, 0.014)], 26)
            .move(px, DESK, pz),
            lathe([(0.049, 0.210), (0.049, 0.216), (0.034, 0.235), (0.030, 0.240)], 26)
            .move(px, DESK, pz),
            lathe([(0.032, 0.238), (0.033, 0.242), (0.031, 0.282), (0.026, 0.288), (0, 0.289)],
                  22).move(px, DESK, pz),
            tube(curve([(px + 0.054, DESK + 0.190, pz), (px + 0.088, DESK + 0.175, pz),
                        (px + 0.092, DESK + 0.115, pz),
                        (px + 0.086, DESK + 0.060, pz), (px + 0.054, DESK + 0.050,
                                                         pz)], 4), 0.0045, 7))
    petal, heart = Material("hoa_phich", "f0d9c8", 0.4), Material("nhuy_phich", "e0a92e", 0.4)
    # hoa vẽ trên vỏ phích
    for turn, h in ((-18, 0.125), (28, 0.080), (75, 0.130), (-70, 0.075)):
        dots = [(petal, 0.0085, 0.0095 * math.cos(q),
                 0.0095 * math.sin(q)) for q in (math.tau * k / 5 for k in range(5))]
        for material, r, dx, dy in (*dots, (heart, 0.0055, 0, 0)):
            spot = lathe([(r, 0), (r * 0.7, 0.0012 + 0.0006 * (material is heart)),
                          (0, 0.0014 + 0.0006 * (material is heart))], 10)
            spot.turn("x", 90).move(dx, h + dy, 0.0554)
            spot.warp(lambda p: (p[0], p[1], p[2] - 9 * p[0] * p[0]))         # áp theo vỏ tròn
            out.add("do_ban", material, spot.turn("y", turn).move(px, DESK, pz))
    gx, gz = 0.395, 0.005
    out.add("do_ban", Material("thuy_tinh", "b9c9c0", 0.08),
            lathe([(0, 0), (0.021, 0), (0.026, 0.070), (0.0245, 0.070), (0.0215, 0.048)], 18)
            .move(gx, DESK, gz))
    out.add("do_ban", Material("nuoc_tra", "7a4312", 0.08),
            lathe([(0.022, 0.048), (0, 0.048)], 18).move(gx, DESK, gz))
    return out


# --- Đồ của các tầng trên ---------------------------------------------------------------

def ma_no_canh():
    """Ma nơ canh thợ may mặc áo cưới dở dang: thân áo đã ráp, một tay chưa có, gấu chưa lên."""
    out = Mesh()
    out.add("than", GO_SAM, lathe([(0, 0.030), (0.030, 0.030), (0.030, 0.055), (0.016, 0.080),
                                   (0.014, 0.80), (0, 0.80)], 14))
    for k in range(4):                                           # chân gỗ chữ thập
        foot = wood(box((0.02, 0.235), (0.0, 0.030), (-0.017, 0.017), 0.004), f"chan{k}")
        out.add("than", GO_SAM, foot.turn("y", 45 + 90 * k))
    linen = Material("vai_lanh", "b79f78", 0.95)
    out.add("than", linen, lathe([(0.052, 1.395), (0.050, 1.445), (0.046, 1.470), (0, 1.478)], 20)
            .scale(1, 1, 0.9))
    out.add("than", GO_SAM, lathe([(0.018, 1.475), (0.026, 1.490), (0.022, 1.515), (0, 1.522)], 14))

    # (cao, nửa rộng, nửa sâu) của áo từ gấu lên cổ
    rings = [(0.115, 0.330, 0.325), (0.35, 0.285, 0.275), (0.62, 0.225, 0.210), (0.84, 0.172, 0.150),
             (0.96, 0.128, 0.100), (1.03, 0.118, 0.092), (1.10, 0.130, 0.105), (1.20, 0.158, 0.124),
             (1.29, 0.163, 0.112), (1.355, 0.150, 0.088), (1.395, 0.080, 0.062), (1.418, 0.056, 0.052)]

    def dress(u, v):
        at = v * (len(rings) - 1)
        i = min(int(at), len(rings) - 2)
        t = at - i
        y, wide, deep = (a + (b - a) * t for a, b in zip(rings[i], rings[i + 1]))
        a = math.tau * u
        loose = ramp(0.95, 0.15, y)                              # váy càng xuống càng nhiều nếp
        fold = 1 + loose * (0.055 * math.sin(11 * a) + 0.030 * math.sin(7 * a + 1.3))
        drop = 0.018 * loose * math.sin(3 * a + 0.6)
        return (wide * fold * math.sin(a), y + drop, deep * fold * math.cos(a))
    cloth = Material("vai_cuoi", "ece6d8", 0.9, two_sided=True)
    shade = lambda p: 0.72 + 0.28 * ramp(0.05, 0.7, p[1])
    out.add("ao_cuoi", cloth, grid(dress, 66, 33, wrap=True).soft(75).paint(shade))
    # một tay áo phồng bên trái người xem; bên kia mới là lỗ ráp tay còn đường chỉ lược
    puff = lathe([(0.030, -0.100), (0.052, -0.085), (0.066, -0.040), (0.062, 0.005), (0.036, 0.035),
                  (0, 0.044)], 18)
    out.add("ao_cuoi", cloth, puff.turn("z", -24).move(-0.176, 1.315, 0).paint(shade))
    thread = Material("chi_luoc", "9c2f2a", 0.8)
    for k in range(9):
        a = math.tau * k / 9
        at = (0.1585 + 0.004 * math.cos(a), 1.300 + 0.045 * math.sin(a), 0.045 * math.cos(a))
        out.add("ao_cuoi", thread, box((-0.0015, 0.0015), (-0.006, 0.006), (-0.0015, 0.0015))
                .turn("x", -math.degrees(a)).move(*at))
    tape = Material("thuoc_day", "d9b83c", 0.7, two_sided=True)  # thước dây vắt qua cổ
    for side in (-1, 1):
        def strip(u, v, side=side):
            t = 1 - v
            drop = 1.425 - 0.40 * t ** 1.3
            return (side * (0.052 + 0.030 * math.sin(math.pi * min(1, t * 1.2))) + 0.016 * (u - 0.5),
                    drop, 0.062 + 0.080 * ramp(0.0, 0.45, t) - 0.012 * ramp(0.5, 1.0, t))
        out.add("ao_cuoi", tape, grid(strip, 1, 12))
    return out


def may_khau():
    """Máy khâu đạp chân: bàn gỗ, chân gang uốn, đầu máy đen kẻ vàng, tấm vải trắng dưới kim."""
    out = Mesh()
    piece = Joiner(out, "than", GO_SAM, lambda p: 0.62 + 0.38 * ramp(0.60, 0.75, p[1]))
    top = 0.755
    for k in range(3):
        piece((-0.50, 0.50), (top - 0.028, top), (-0.225 + 0.15 * k, -0.075 + 0.15 * k), 0.004)
    piece((-0.44, 0.44), (top - 0.12, top - 0.028), (-0.19, -0.172), 0.003)
    piece((0.16, 0.42), (top - 0.12, top - 0.030), (0.172, 0.196), 0.005)        # ngăn kéo
    out.add("than", DONG, lathe([(0.010, 0), (0.006, 0.006), (0.012, 0.014), (0, 0.022)], 12)
            .turn("x", 90).move(0.29, top - 0.075, 0.1955))
    iron, tint = Material("gang", "24282a", 0.55, 0.4), rust("may_khau")
    for side in (-1, 1):
        x = side * 0.40
        bars = [tube(curve([(x, 0.012, -0.19), (x, 0.24, -0.10), (x, 0.48, -0.15), (x, top - 0.03, -0.17)],
                           6), 0.012, 8),
                tube(curve([(x, 0.012, 0.19), (x, 0.24, 0.10), (x, 0.48, 0.15), (x, top - 0.03, 0.17)],
                           6), 0.012, 8),
                rod((x, 0.012, -0.195), (x, 0.012, 0.195), 0.012, 8),
                rod((x, 0.40, -0.125), (x, 0.40, 0.125), 0.009, 8),
                tube([(x, 0.25 + 0.062 * math.sin(a), 0.062 * math.cos(a))
                      for a in (math.tau * k / 20 for k in range(20))], 0.007, 6, loop=True)]
        out.add("than", iron, *(b.paint(tint) for b in bars))
    out.add("than", iron, rod((-0.40, 0.10, 0.02), (0.40, 0.10, 0.02), 0.010, 8).paint(tint),
            box((-0.17, 0.17), (0.105, 0.118), (-0.10, 0.14), 0.003).turn("x", 6).paint(tint),
            tube([(0.30, 0.42 + 0.145 * math.sin(a), 0.145 * math.cos(a))
                  for a in (math.tau * k / 28 for k in range(28))], 0.011, 8, loop=True).paint(tint))
    for k in range(3):                                           # nan bánh đà
        a = math.pi * k / 3
        out.add("than", iron, rod((0.30, 0.42 - 0.14 * math.sin(a), -0.14 * math.cos(a)),
                                  (0.30, 0.42 + 0.14 * math.sin(a), 0.14 * math.cos(a)), 0.006, 6))
    black = Material("son_den_bong", "121416", 0.18)
    gold = Material("ke_vang", "c79a3e", 0.35, 0.6)
    out.add("dau_may", black, box((-0.21, 0.19), (top + 0.001, top + 0.040), (-0.085, 0.085), 0.010),
            box((0.075, 0.165), (top + 0.038, top + 0.255), (-0.040, 0.040), 0.018),
            box((-0.190, 0.110), (top + 0.185, top + 0.262), (-0.034, 0.034), 0.018),
            box((-0.198, -0.128), (top + 0.105, top + 0.250), (-0.030, 0.030), 0.012))
    out.add("dau_may", gold, box((-0.105, 0.060), (top + 0.222, top + 0.226), (0.0342, 0.0352)),
            box((-0.105, 0.060), (top + 0.208, top + 0.210), (0.0342, 0.0352)),
            box((-0.195, 0.175), (top + 0.018, top + 0.021), (0.0852, 0.0862)))
    out.add("dau_may", THEP, rod((-0.163, top + 0.042, 0), (-0.163, top + 0.112, 0), 0.004, 8),
            lathe([(0.010, 0), (0.054, 0.004), (0.058, 0.012), (0.054, 0.020), (0, 0.022)], 24)
            .turn("z", -90).move(0.166, top + 0.215, 0),
            rod((0.02, top + 0.258, 0), (0.02, top + 0.320, 0), 0.003, 6))
    out.add("dau_may", Material("chi_trang", "e8e2d2", 0.9),
            lathe([(0, 0), (0.013, 0), (0.013, 0.036), (0, 0.036)], 14).move(0.02, top + 0.268, 0))

    def cloth(u, v):
        x, z = -0.42 + 0.36 * u, 0.30 - 0.42 * v
        over = max(0.0, z - 0.238)
        y = top + 0.049 + 0.004 * math.sin(17 * u + 4 * v) - 0.040 * ramp(0.10, 0.20, z) - 2.6 * over
        return (x, y, min(z, 0.238 + 0.010 * math.sin(9 * u) ** 2))
    out.add("dau_may", Material("vai_cuoi", "ece6d8", 0.9, two_sided=True), grid(cloth, 16, 20))
    return out


def tuong_anh():
    """Mảng ảnh dán kín tường: chụp đi chụp lại cùng toà nhà này. Mỗi tấm một ô của ảnh ghép."""
    out = Mesh()
    rng = random.Random("tuong_anh")
    photos, tapes = Shape(), Shape()
    paper = Material("anh_chup", "ffffff", 0.45, image="anh_toa_nha")
    across, down, wide, tall = 9, 5, 0.200, 0.262

    def sheet(shape, x, y, w, h, z, tilt, uv=None):
        c, s = math.cos(tilt), math.sin(tilt)
        spots = [(x + a * w / 2 * c - b * h / 2 * s, y + a * w / 2 * s + b * h / 2 * c, z)
                 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        shape.quad(*spots, *(uv or [(0, 0)] * 4))
    for j in range(down):
        for i in range(across):
            corner = (i in (0, across - 1)) and (j in (0, down - 1))
            if rng.random() < 0.10 and not corner:
                continue                                         # vài tấm đã rơi mất
            x, y = -0.80 + 0.20 * i, 0.131 + 0.27 * j
            tilt = 0.0 if corner else rng.uniform(-0.07, 0.07)
            z = 0.0010 + 0.0012 * ((i + 2 * j) % 4)
            a, b = rng.randrange(4) / 4, rng.randrange(4) / 4
            e = 0.004
            sheet(photos, x, y, wide * 0.93, tall * (1 if corner else 0.96), z, tilt,
                  [(a + e, b + 0.25 - e), (a + 0.25 - e, b + 0.25 - e), (a + 0.25 - e, b + e), (a + e, b + e)])
            sheet(tapes, x + rng.uniform(-0.02, 0.02), y + tall * 0.44, 0.05, 0.018, z + 0.0008,
                  rng.uniform(-0.3, 0.3))
    back = Shape()                                               # lớp giấy báo lót phía sau
    back.quad((-0.893, 0, 0), (0.893, 0, 0), (0.893, 1.342, 0), (-0.893, 1.342, 0))
    out.add("than", Material("giay_lot", "8d8262", 0.95), back)
    out.add("than", paper, photos)
    out.add("than", Material("bang_keo", "c9b678", 0.4), tapes)
    return out


def van_cua():
    """Hai nẹp đứng và bốn tấm ván đóng chéo ngang cửa. Gốc như cửa, úp ra ngoài cua_go."""
    out = Mesh()
    grey = Material("van_cu", "8b7a66", 0.85, image="van_go")
    piece = Joiner(out, "than", grey, lambda p: 0.45 + 0.55 * ramp(-0.2, 0.9, p[1]))
    for side in (-1, 1):
        x = sorted((side * 0.462, side * 0.512))
        piece(x, (0, 1.96), (0, 0.084), 0.004)
    nail = Shape()
    for y, tilt, tall, reach in ((0.36, 5, 0.17, 0.522), (0.83, -8, 0.15, 0.516), (1.25, 3, 0.19, 0.524),
                                 (1.70, -4, 0.14, 0.518)):
        piece((-reach, reach), (-tall / 2, tall / 2), (0.085, 0.107), 0.004,
              lambda s: s.turn("z", tilt).move(0, y, 0))
        for x in (-0.487, 0.487):
            for dy in (-0.035, 0.035):
                head = lathe([(0.006, 0), (0.005, 0.0022), (0, 0.003)], 8).turn("x", 90)
                nail += head.move(x, y + x * math.tan(math.radians(tilt)) + dy, 0.1069)
    out.add("than", Material("dinh_gi", "4a2f22", 0.8, 0.3), nail)
    return out


def dau_chan_uot():
    """Một hàng dấu chân trần còn ướt, đi về +X, dẹt trên mặt phẳng y = 0 và ngửa lên.

    Sai lệch dau_chan_tran lật ngược nó lên trần."""
    out, rng = Mesh(), random.Random("dau_chan")
    wet = Material("nuoc_dau_chan", "2b2721", 0.12)
    for k in range(STEPS):
        side = 1 if k % 2 else -1
        x, z, turn = (k - (STEPS - 1) / 2) * STRIDE, side * 0.085, side * -7 + rng.uniform(-4, 4)
        # (dọc bàn chân, ngang), gót ở -; vòm bàn chân khuyết ở phía trong
        half = [(-0.125, 0.012), (-0.118, 0.028), (-0.090, 0.036), (-0.050, 0.030), (0.0, 0.034), (0.045, 0.046),
                (0.075, 0.045), (0.092, 0.024)]
        inner = [(a, -b * (0.35 if -0.06 < a < 0.02 else 1.0)) for a, b in half]
        sole = [(a, -b * side) for a, b in half] + [(a, -b * side) for a, b in reversed(inner)]
        flats = [sole] + [[(0.120 - 0.0035 * t * t + r * math.cos(q), side * (0.032 - 0.0185 * t) + r * 0.80 * math.sin(q))
                           for q in (math.tau * n / 10 for n in range(10))]
                          for t, r in enumerate((0.0185, 0.0125, 0.0115, 0.0105, 0.0095))]
        if k in (2, 5):                                          # vài giọt rơi cạnh bước chân
            flats += [[(0.02 + 0.008 * math.cos(q), side * 0.075 + 0.008 * math.sin(q))
                       for q in (math.tau * n / 8 for n in range(8))]]
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for flat in flats:
            if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(flat, flat[1:] + flat[:1])) < 0:
                flat = flat[::-1]
            shape = Shape()
            ring = [(x + 1.2 * (a * c - b * s), 0.0, z + 1.2 * (a * s + b * c)) for a, b in flat]
            for i, j, l in m.triangulate(flat):
                shape.tri(ring[i], ring[l], ring[j])            # nhìn từ +Y xuống: x sang phải, z lại gần
            out.add("than", wet, shape)
    return out


STEPS, STRIDE = 8, 0.52


def gach_vo():
    """Đám gạch bông vỡ trên nền vữa lộ ra, 1,1 x 0,9 m, cao chưa tới 3 cm: đi qua được."""
    out = Mesh()
    rng = random.Random("gach_vo")
    count = 28
    rim = []
    for k in range(count):
        a = math.tau * k / count
        r = 1 + (0 if k % (count // 4) == 0 else rng.uniform(-0.22, 0.0))
        rim.append((0.55 * r * math.cos(a), 0.45 * r * math.sin(a)))
    patch = Shape()
    for (x0, z0), (x1, z1) in zip(rim, rim[1:] + rim[:1]):
        patch.tri((0, 0.003, 0), (x1, 0.003, z1), (x0, 0.003, z0))
    patch.map_uv(lambda p: (p[0], p[2]))
    noise = lambda p: 0.70 + 0.30 * math.sin(13 * p[0] + 2) * math.sin(17 * p[2])
    # nền ở đúng 0: một viên vữa thấp giữ mép dưới của khung bao
    ground = Material("vua", rough=0.8)
    out.add("than", ground, dyed(patch.paint(noise), "6f675c"),
            dyed(box((-0.03, 0.03), (0, 0.016), (-0.02, 0.03), 0.003).turn("y", 25), "6f675c"))
    tints = ("a9a08a", "7d5140", "5f7478", "9a927e")
    for n in range(34):
        a, r = rng.uniform(0, math.tau), math.sqrt(rng.random()) * 0.80
        x, z = 0.50 * r * math.cos(a), 0.40 * r * math.sin(a)
        size, corners = rng.uniform(0.025, 0.075), rng.choice((3, 4, 4, 5))
        turn = rng.uniform(0, math.tau)
        outline = [(size * rng.uniform(0.7, 1.0) * math.cos(turn + math.tau * k / corners),
                    size * rng.uniform(0.7, 1.0) * math.sin(turn + math.tau * k / corners))
                   for k in range(corners)]
        shard = extrude(outline, 0, 0.009).turn("x", -90).turn("x", rng.uniform(-7, 7))
        low = min(c[0][1] for c in shard.corners)
        out.add("than", ground, dyed(shard.move(x, 0.0035 - low + 0.004 * (n % 3 == 0), z).soft(20), tints[n % 4]))
    return out


ALL = {f.__name__: f for f in (
    cua_go, khung_cua, canh_cua, chuong_cop, ban_tho, di_anh_thang, di_anh_liec, dep, chau_cay,
    ban_tron, ghe_nhua, ghe_go, ghe_be, ghe_phu_khan, mam_com, tivi, tivi_nhieu, tivi_hanh_lang,
    quat_tran, den_ong, tham_chan, mam_mot_bat,
    ban_truc, ma_no_canh, may_khau, tuong_anh, van_cua, gach_vo, dau_chan_uot)} | street.ALL | alley.ALL | roof.ALL | yard.ALL | odd.ALL \
    | dep_tret.ALL | dep_t23.ALL | dep_t45.ALL | dep_ngoai.ALL


def bong_gay():
    """Dáng gầy, vai xuôi, tóc dài phủ mặt, tay dài quá gối. Các khớp có khối tròn để xoay không hở."""
    out = Mesh()
    out.add("than", TOI,
            lathe([(0, .70), (.150, .705), (.158, .80), (.135, .92), (.112, 1.06), (.140, 1.22), (.162, 1.33),
                   (.135, 1.395), (.080, 1.435), (.052, 1.47), (.047, 1.54), (0, 1.55)], 16).scale(1, 1, .66),
            tube([(-.165, 1.345, 0), (-.08, 1.40, -.005), (0, 1.425, -.01), (.08, 1.40, -.005), (.165, 1.345, 0)],
                 [.056, .062, .066, .062, .056]))
    out.part("dau", (0, 1.48, 0))
    out.add("dau", TOI, m.ball(.124, 16, 10, 1.24).scale(.82, 1, .95).move(y=1.61))
    # Lọn tóc so le quanh đầu, dài tới ngực; mặt trước chỉ chừa một khe.
    for k in range(15):
        a = math.tau * k / 15
        x, z = math.sin(a), math.cos(a)
        low = 1.19 + .055 * math.sin(k * 2.7) + (.04 if z > .9 else 0)
        out.add("dau", TOI, tube([(x * .045, 1.705, z * .05), (x * .090, 1.64, z * .100), (x * .112, 1.48, z * .112),
                                  (x * .120, 1.33, z * .118), (x * .112, low, z * .125)],
                                 [.020, .030, .026, .019, .004]))
    for side in (-1, 1):
        x, name = side * .08, "trai" if side < 0 else "phai"
        out.part("chan_" + name, (x, .86, 0))
        out.add("chan_" + name, TOI, m.ball(.082, 10, 6).move(x, .86, 0),
                tube([(x, .88, 0), (x, .66, .012), (x, .46, .02), (x, .26, -.012), (x, .055, -.03)],
                     [.080, .064, .048, .046, .030]),
                m.ball(.042, 8, 4).scale(1, .9, 2.6).move(x, .04, .025))
        out.part("tay_" + name, (2 * x, 1.36, 0))
        hand = 2.62 * x
        out.add("tay_" + name, TOI, m.ball(.056, 10, 6).move(2 * x, 1.345, 0),
                tube([(2 * x, 1.36, 0), (2.36 * x, 1.20, -.02), (2.56 * x, 1.03, -.03), (2.64 * x, .85, .01), (hand, .68, .05)],
                     [.054, .043, .034, .032, .021]),
                m.ball(.030, 8, 5).scale(.7, 1.5, 1.1).move(hand, .64, .055),
                *(tube([(hand, .62, .055 + d), (hand + side * .006, .55, .062 + d * 1.5), (hand - side * .004, .47, .075 + d * 1.7)],
                       [.0095, .008, .003]) for d in (-.022, -.007, .008, .022)))
    return out


def bong_nam():
    """Đàn ông cao, vai ngang, tóc ngắn, áo sơ mi thả ngoài quần dài. Khớp trùng tên với bong_gay."""
    out = Mesh()
    out.add("than", TOI,
            lathe([(0, .74), (.186, .742), (.184, .86), (.168, 1.00), (.182, 1.16), (.205, 1.32), (.196, 1.41),
                   (.120, 1.462), (.064, 1.49), (.060, 1.57), (0, 1.58)], 16).scale(1, 1, .60),
            tube([(-.215, 1.405, 0), (-.11, 1.445, -.005), (0, 1.462, -.01), (.11, 1.445, -.005), (.215, 1.405, 0)],
                 [.066, .070, .072, .070, .066]))
    out.part("dau", (0, 1.52, 0))
    out.add("dau", TOI, m.ball(.124, 16, 10, 1.22).scale(.86, 1, .96).move(y=1.655),
            m.ball(.108, 14, 8).scale(1, .72, 1.08).move(0, 1.725, -.012),      # tóc cắt ngắn
            *(m.ball(.026, 8, 5).scale(.5, 1.2, .8).move(side * .106, 1.645, -.005) for side in (-1, 1)))
    for side in (-1, 1):
        x, name = side * .095, "trai" if side < 0 else "phai"
        out.part("chan_" + name, (x, .88, 0))
        out.add("chan_" + name, TOI, m.ball(.094, 10, 6).move(x, .88, 0),
                tube([(x, .90, 0), (x, .66, .008), (x, .46, .012), (x, .26, -.008), (x, .07, -.018)],
                     [.094, .082, .070, .067, .066]),
                m.ball(.050, 8, 4).scale(1, .85, 2.0).move(x, .042, .030))
        out.part("tay_" + name, (side * .215, 1.40, 0))
        hand = side * .275
        out.add("tay_" + name, TOI, m.ball(.066, 10, 6).move(side * .215, 1.40, 0),
                tube([(side * .215, 1.41, 0), (side * .248, 1.24, -.018), (side * .266, 1.09, -.022),
                      (side * .274, .93, .008), (hand, .79, .034)], [.064, .056, .047, .043, .031]),
                m.ball(.042, 8, 5).scale(.7, 1.6, 1.1).move(hand, .725, .042))
    return out


ALL.update(bong_gay=bong_gay, bong_nam=bong_nam)

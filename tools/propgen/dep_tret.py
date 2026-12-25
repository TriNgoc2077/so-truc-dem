"""Đồ trang trí thêm cho mặt trệt, sân và nhà xe (mốc 4).

Mỗi cụm là một lưới, một vật liệu, màu nằm ở đỉnh: cả cụm chỉ tốn một lượt vẽ. Cụm nào cũng gọn trong hộp bao
của nó, vì chỗ đứng được soát theo hộp bao. Gốc ở giữa mép lưng, sát sàn; mặt trước nhìn về +Z.
"""
import math
import random

from .common import dyed
from .glb import linear
from .mesh import Material, Mesh, ball, box, curve, extrude, grid, lathe, rod, tube
from .yard import damp

CU = Material("do_cu", rough=0.68)              # màu thật nằm ở đỉnh


def cluster():
    out = Mesh()
    return out, lambda *shapes: out.add("than", CU, *shapes)


def worn(shape, colour, seed=0.0, floor=0.0):
    """Đồ dùng lâu: loang lổ nhẹ, sát sàn thì bẩn."""
    def tint(p):
        wave = math.sin(13 * p[0] + seed) * math.sin(9 * p[1] + 2 * seed) * math.sin(11 * p[2] + 3 * seed)
        low = min(1.0, max(0.0, (p[1] - floor) / 0.14))
        return (0.80 + 0.14 * wave) * (0.62 + 0.38 * low)
    return dyed(shape.paint(tint), colour)


def crate(high=0.24, wide=0.40, deep=0.30, colour="8f2a20", bottles=12):
    """Kết nhựa đựng chai, gốc ở giữa đáy: thành có khe, cổ chai nhô lên."""
    made = [worn(box((-wide / 2, wide / 2), (0, 0.02), (-deep / 2, deep / 2), 0.004), colour)]
    for y0, y1 in ((0.02, 0.085), (0.105, 0.150), (0.170, high)):           # ba nan ngang
        for side in (-1, 1):
            a, b = sorted((side * (deep / 2 - 0.012), side * deep / 2))
            made.append(worn(box((-wide / 2, wide / 2), (y0, y1), (a, b), 0.003), colour, side + y0))
            a, b = sorted((side * (wide / 2 - 0.012), side * wide / 2))
            made.append(worn(box((a, b), (y0, y1), (-deep / 2 + 0.013, deep / 2 - 0.013), 0.003), colour, side - y0))
    for side in (-1, 1):                                                    # trụ góc nằm trong nan
        for end in (-1, 1):
            x, z = side * (wide / 2 - 0.024), end * (deep / 2 - 0.024)
            made.append(worn(box((x - 0.011, x + 0.011), (0.021, high - 0.004), (z - 0.011, z + 0.011)), colour))
    glass = ("3f5a34", "6a4522", "3f5a34")
    for k in range(bottles):
        x, z = -wide / 2 + wide * (k % 4 + 0.5) / 4, -deep / 2 + deep * (k // 4 + 0.5) / 3
        x, z = x * 0.86, z * 0.84
        made.append(dyed(lathe([(0, 0.022), (0.029, 0.022), (0.030, 0.15), (0.012, 0.205), (0.011, 0.238), (0, 0.238)], 6)
                         .move(x, 0, z), glass[k % 3]))
        made.append(dyed(lathe([(0, 0.239), (0.0145, 0.239), (0.0140, 0.250), (0, 0.251)], 6).move(x, 0, z), "b9a24a"))
    return made


def do_tap_hoa():
    """Trước cửa cuốn tạp hoá: ba kết nước ngọt chồng, hai bình nước lớn, xô nhựa úp. 1,5 x 0,42 m."""
    out, add = cluster()
    for (x, y, z, turn, colour, bottles) in ((-0.50, 0, 0.20, 2, "8f2a20", 12), (-0.505, 0.2525, 0.195, -4, "2f5a78", 12),
                                             (-0.49, 0.5050, 0.20, 5, "8f2a20", 9)):
        add(*(s.turn("y", turn).move(x, y, z) for s in crate(colour=colour, bottles=bottles)))
    # hai bình nước 20 lít, một đầy một gần cạn
    for x, z, colour, full in ((-0.10, 0.20, "7fa3b4", 0.31), (0.205, 0.19, "9db4bb", 0.12)):
        body = lathe([(0, 0), (0.118, 0), (0.132, 0.014), (0.132, 0.095), (0.124, 0.105), (0.124, 0.118), (0.132, 0.128),
                      (0.132, 0.215), (0.124, 0.225), (0.124, 0.238), (0.132, 0.248), (0.132, 0.325), (0.100, 0.375),
                      (0.034, 0.402), (0.030, 0.435), (0, 0.435)], 16)
        body.paint(lambda p, full=full: 0.55 + 0.25 * min(1, p[1] / 0.1) if p[1] < full else 0.98)
        add(dyed(body, colour).move(x, 0, z),
            dyed(lathe([(0, 0.4355), (0.036, 0.4355), (0.036, 0.462), (0.030, 0.468), (0, 0.468)], 12).move(x, 0, z), "2c5f8f"))
    # chồng rổ nhựa úp
    for k, (colour, r) in enumerate((("6d7f4a", 0.150), ("a8743a", 0.150), ("6d7f4a", 0.150))):
        add(worn(lathe([(0, 0.150), (0.105, 0.150), (0.112, 0.146), (r, 0.012), (r + 0.010, 0.010), (r + 0.010, 0),
                        (r - 0.008, 0), (0.103, 0.138), (0, 0.140)][::-1], 18).move(0.545, 0.034 * k, 0.20), colour, k))
    return out


def bang_gia():
    """Bảng gỗ sơn dựng nghiêng vào tường: chữ phấn đã nhòe, chỉ còn các vệt. Không đọc ra hiệu gì."""
    out, add = cluster()
    rng = random.Random("bang gia")
    made = []
    for x0, x1, y0, y1 in ((-0.24, 0.24, 0.70, 0.735), (-0.24, 0.24, 0.12, 0.155), (-0.24, -0.205, 0.156, 0.699),
                           (0.205, 0.24, 0.156, 0.699), (-0.22, -0.19, 0, 0.119), (0.19, 0.22, 0, 0.119)):
        made.append(worn(box((x0, x1), (y0, y1), (0, 0.022), 0.003), "6e5234", x0))
    made.append(worn(box((-0.205, 0.205), (0.155, 0.70), (0.004, 0.012)), "2f4a40", 2))
    for line in range(5):
        x, y = -0.165, 0.615 - 0.092 * line
        while x < 0.13:
            wide = rng.uniform(0.012, 0.045)
            made.append(dyed(grid(lambda u, v, x=x, y=y, wide=wide, s=rng.uniform(-0.006, 0.006):
                                  (x + wide * u, y + 0.013 * v + s * u, 0.0135), 1, 1),
                             rng.choice(("74827a", "858d80", "586b62"))))
            x += wide + (0.007 if rng.random() < 0.7 else 0.03)
    add(*(s.turn("x", -13).move(0, -0.0005, 0.172) for s in made))
    return out


def radio(add, x, y, z, turn):
    """Radio cũ: vỏ gỗ ép, lưới loa, mặt kính dò đài đã tắt, hai núm."""
    put = lambda s, c: add(dyed(s, c).turn("y", turn).move(x, y, z))
    put(box((-0.150, 0.150), (0.008, 0.178), (-0.045, 0.045), 0.008), "6a4327")
    put(box((-0.138, 0.030), (0.026, 0.162), (0.0455, 0.049), 0.0015), "b7a67e")
    for k in range(9):
        put(box((-0.128, 0.020), (0.038 + 0.013 * k, 0.043 + 0.013 * k), (0.0492, 0.0515)), "7b6a48")
    put(box((0.042, 0.138), (0.112, 0.162), (0.0455, 0.049), 0.0015), "2e2f2a")
    put(box((0.050, 0.130), (0.135, 0.1375), (0.0492, 0.0498)), "c9b98a")
    put(box((0.0725, 0.0745), (0.118, 0.156), (0.0499, 0.0506)), "a8362a")
    for u in (0.064, 0.116):
        put(lathe([(0, 0), (0.019, 0), (0.018, 0.013), (0, 0.014)], 14).turn("x", 90).move(u, 0.066, 0.0457), "d6cba8")
    for u in (-0.12, 0.12):
        put(box((u - 0.012, u + 0.012), (0, 0.0079), (-0.03, 0.03)), "2a2622")
    put(tube([(0.120, 0.179, -0.030), (0.128, 0.31, -0.034), (0.145, 0.47, -0.040)], [0.0032, 0.0025, 0.0016], 6), "b9bab6")


def mug(add, x, y, z, turn, body, rim, r=0.040, high=0.078):
    """Ca tráng men: thân, miệng viền màu, quai."""
    put = lambda s, c: add(dyed(s, c).turn("y", turn).move(x, y, z))
    put(lathe([(0, 0), (r * 0.94, 0), (r, 0.005), (r, high - 0.008)], 18) +
        lathe([(r - 0.003, high - 0.008), (r - 0.004, 0.006), (0, 0.006)], 18), body)
    put(lathe([(r, high - 0.008), (r + 0.002, high - 0.003), (r, high), (r - 0.003, high - 0.003), (r - 0.003, high - 0.008)], 18), rim)
    put(tube(curve([(r - 0.002, high * 0.80, 0), (r + 0.022, high * 0.78, 0), (r + 0.025, high * 0.40, 0),
                    (r - 0.002, high * 0.24, 0)], 4), 0.0036, 6), rim)


def ke_truc():
    """Kệ thấp sau lưng người trực: radio, ca men, gói mì, cà mèn, chồng báo, đèn bão. 0,8 x 0,32 m."""
    out, add = cluster()
    wood = "7a5434"
    for y in (0.10, 0.36, 0.60):
        add(worn(box((-0.375, 0.375), (y, y + 0.022), (0.012, 0.318), 0.003), wood, y * 9))
    for side in (-1, 1):
        for z in (0.0, 0.29):
            a, b = sorted((side * 0.3755, side * 0.405))
            add(worn(box((a, b), (0, 0.66), (z, z + 0.03), 0.003), "6b4629", side))
        a, b = sorted((side * 0.378, side * 0.398))
        add(worn(box((a, b), (0.625, 0.650), (0.0305, 0.2895), 0.002), "6b4629", side))
    top = 0.6222
    radio(add, 0.17, top, 0.13, -8)
    mug(add, -0.075, top, 0.215, 150, "d8d6c8", "2f4f86")
    # cà mèn ba ngăn
    for k in range(3):
        add(dyed(lathe([(0, 0), (0.060, 0), (0.063, 0.004), (0.063, 0.050), (0.066, 0.052), (0.066, 0.057), (0, 0.057)], 18)
                 .move(-0.235, top + 0.058 * k, 0.140), "b4b7b5"))
    add(dyed(lathe([(0, 0), (0.064, 0), (0.060, 0.012), (0.012, 0.020), (0.012, 0.030), (0, 0.031)], 18)
             .move(-0.235, top + 0.1745, 0.140), "a4a8a6"),
        *(dyed(rod((x, top + 0.01, 0.140), (x, top + 0.212, 0.140), 0.0045, 6), "8d918f") for x in (-0.305, -0.165)),
        dyed(rod((-0.310, top + 0.2165, 0.140), (-0.160, top + 0.2165, 0.140), 0.0045, 6), "8d918f"))
    # ngăn giữa: báo cũ gấp đôi, hộp thiếc, cuộn dây
    for k, (turn, colour) in enumerate(((3, "b9b19a"), (-4, "a9a189"), (6, "c2baa2"), (-2, "aaa38d"), (4, "bcb49c"))):
        add(worn(box((-0.145, 0.145), (0, 0.011), (-0.105, 0.105), 0.003).turn("y", turn)
                 .move(-0.18, 0.3825 + 0.0115 * k, 0.165), colour, k, -1))
    add(dyed(box((-0.095, 0.095), (0, 0.088), (-0.070, 0.070), 0.006).turn("y", 7).move(0.14, 0.3823, 0.160), "8a6a2e"),
        dyed(box((-0.099, 0.099), (0.0885, 0.106), (-0.074, 0.074), 0.004).turn("y", 7).move(0.14, 0.3823, 0.160), "9c3a28"))
    # ngăn dưới: đôi ủng cao su, đèn bão
    for x, turn in ((-0.26, 4), (-0.14, -6)):
        boot = extrude([(-0.105, 0), (0.105, 0), (0.115, 0.025), (0.095, 0.060), (0.030, 0.085), (0.022, 0.205), (-0.082, 0.205),
                        (-0.090, 0.060)], -0.042, 0.042, 0.010)
        add(worn(boot.turn("y", -90 + turn).move(x, 0.1222, 0.170), "31423c", turn, 0.10))
    lx, lz, ly = 0.17, 0.165, 0.1222
    add(worn(lathe([(0, 0), (0.062, 0), (0.066, 0.006), (0.060, 0.034), (0.030, 0.044), (0, 0.045)], 16).move(lx, ly, lz), "4e6a63"),
        dyed(lathe([(0, 0.0455), (0.028, 0.0455), (0.042, 0.080), (0.036, 0.115), (0.026, 0.130), (0, 0.130)], 14)
             .move(lx, ly, lz), "8f9a92"),
        worn(lathe([(0, 0.1305), (0.036, 0.1305), (0.030, 0.150), (0.016, 0.156), (0.016, 0.168), (0, 0.169)], 14)
             .move(lx, ly, lz), "4e6a63"))
    for side in (-1, 1):
        add(dyed(tube(curve([(lx + side * 0.050, ly + 0.034, lz), (lx + side * 0.068, ly + 0.085, lz),
                             (lx + side * 0.030, ly + 0.146, lz)], 4), 0.0042, 6), "4e6a63"))
    return out


def ban_giu_xe():
    """Bàn thu vé cạnh lối vào nhà xe: hộp thiếc đựng tiền lẻ, xấp vé kẹp, cục phấn, khăn lau. 0,6 x 0,42 m."""
    out, add = cluster()
    for k in range(3):
        add(worn(box((-0.30, 0.30), (0.62, 0.645), (0.0 + 0.14 * k, 0.139 + 0.14 * k), 0.003), "7d5b3a", k))
    for x in (-0.275, 0.240):
        for z in (0.02, 0.36):
            add(worn(box((x, x + 0.035), (0, 0.6195), (z, z + 0.035), 0.003), "694a2f", x + z))
    for z in (0.028, 0.368):
        add(worn(box((-0.2395, 0.2395), (0.535, 0.605), (z, z + 0.018), 0.002), "694a2f", z))
    add(worn(box((-0.262, 0.262), (0.17, 0.188), (0.056, 0.358), 0.003), "7d5b3a", 4))
    top = 0.6452
    # hộp thiếc mở nắp, bên trong tối
    x, z = -0.125, 0.155
    add(dyed(box((x - 0.105, x + 0.105), (top, top + 0.075), (z - 0.075, z + 0.075), 0.005), "35556a"),
        dyed(box((x - 0.097, x + 0.097), (top + 0.0752, top + 0.0762), (z - 0.067, z + 0.067)), "15181a"),
        dyed(box((-0.105, 0.105), (0, 0.150), (-0.006, 0.006), 0.003).turn("x", -14).move(x, top + 0.077, z - 0.079), "3d627a"))
    # xấp vé giữ xe kẹp trên bìa
    x, z = 0.135, 0.235
    turned = lambda s: s.turn("y", -11).move(x, top, z)
    add(turned(dyed(box((-0.075, 0.075), (0, 0.005), (-0.105, 0.105), 0.001), "6a4a30")),
        turned(dyed(box((-0.063, 0.063), (0.0052, 0.024), (-0.080, 0.095), 0.001), "cfc4a0")),
        turned(dyed(box((-0.030, 0.030), (0.0242, 0.036), (-0.100, -0.066), 0.003), "a3a6a4")))
    for k in range(5):
        add(turned(dyed(box((-0.048, 0.030 - 0.011 * (k % 3)), (0.0243, 0.0247), (-0.046 + 0.026 * k, -0.040 + 0.026 * k)), "5a5348")))
    add(dyed(rod((0.02, top + 0.0062, 0.345), (0.082, top + 0.0062, 0.362), 0.006, 8), "e2dfd2"))
    # ngăn dưới: giẻ lau, can nhớt nhỏ
    add(worn(box((-0.20, -0.01), (0.1882, 0.222), (0.11, 0.27), 0.012), "7b4a42", 3, -1),
        worn(box((0.07, 0.215), (0.1882, 0.385), (0.13, 0.23), 0.012), "8c6a24", 5, 0),
        dyed(lathe([(0, 0), (0.016, 0), (0.016, 0.022), (0, 0.023)], 10).move(0.105, 0.3852, 0.18), "26272a"))
    return out


def ke_do_nghe():
    """Kệ sắt đồ nghề ở vách tây nhà xe: hộp đồ, lon nhớt, ruột xe, bơm tay. 1,1 x 0,34 m, cao 1,45 m."""
    out, add = cluster()
    steel = "59635f"
    for x in (-0.55, 0.525):
        for z in (0.0, 0.315):
            add(worn(box((x, x + 0.025), (0, 1.45), (z, z + 0.025), 0.002), steel, x + z))
    levels = (0.12, 0.56, 1.00, 1.40)
    for y in levels:
        add(worn(box((-0.524, 0.524), (y, y + 0.020), (0.004, 0.336), 0.002), steel, y * 5, -1))
    # tầng dưới: hai can nhựa, ruột xe cuộn
    for x, colour in ((-0.40, "8a8f8c"), (-0.215, "a08a4e")):
        add(worn(box((x - 0.075, x + 0.075), (0.1402, 0.385), (0.06, 0.28), 0.016), colour, x, 0.10),
            dyed(lathe([(0, 0), (0.022, 0), (0.022, 0.026), (0, 0.027)], 10).move(x - 0.03, 0.3852, 0.22), "8f2a20"),
            dyed(tube(curve([(x - 0.02, 0.380, 0.10), (x - 0.02, 0.425, 0.12), (x - 0.02, 0.425, 0.165),
                             (x - 0.02, 0.380, 0.185)], 3), 0.011, 6), colour))
    for k in range(3):
        ring = [((0.128 - 0.008 * k) * math.cos(a), 0, (0.128 - 0.008 * k) * math.sin(a)) for a in (math.tau * j / 18 for j in range(18))]
        add(dyed(tube(ring, 0.020, 7, loop=True).move(0.22 + 0.012 * k, 0.1605 + 0.041 * k, 0.172), "2b2b2d"))
    # tầng giữa: hộp đồ nghề đỏ, lon nhớt
    add(worn(box((-0.46, -0.07), (0.5802, 0.735), (0.07, 0.27), 0.006), "8f2f22", 1, 0.45),
        worn(box((-0.465, -0.065), (0.7355, 0.785), (0.065, 0.275), 0.010), "7f281d", 2, 0),
        dyed(tube([(-0.36, 0.784, 0.17), (-0.355, 0.830, 0.17), (-0.175, 0.830, 0.17), (-0.17, 0.784, 0.17)], 0.007, 6), "2a2b2c"))
    for k, (x, z, colour, high) in enumerate(((0.06, 0.16, "9c7a2a", 0.17), (0.18, 0.20, "4a6a4e", 0.17), (0.295, 0.13, "9c7a2a", 0.17),
                                              (0.415, 0.18, "77807c", 0.13))):
        add(worn(lathe([(0, 0), (0.050, 0), (0.052, 0.004), (0.050, 0.008), (0.050, high - 0.008), (0.052, high - 0.004), (0.050, high),
                        (0, high)], 14).move(x, 0.5802, z), colour, k, 0.45))
    # tầng trên: khay ốc, cuộn dây, cờ lê
    add(worn(box((-0.44, -0.10), (1.0202, 1.075), (0.08, 0.27), 0.005), "6e5a3a", 6, 0.8),
        dyed(box((-0.425, -0.115), (1.0752, 1.0762), (0.095, 0.255)), "1d1c1a"))
    for k in range(4):
        x = -0.385 + 0.075 * k
        add(dyed(rod((x, 1.084, 0.12), (x + 0.03, 1.092, 0.235), 0.0075, 6), "8b8f8f"),
            dyed(lathe([(0, 0), (0.017, 0), (0.017, 0.011), (0, 0.011)], 6).move(x + 0.03, 1.086, 0.238), "8b8f8f"))
    for k in range(4):
        ring = [(0.085 * math.cos(a), 0, 0.085 * math.sin(a)) for a in (math.tau * j / 16 for j in range(16))]
        add(dyed(tube(ring, 0.010, 6, loop=True).move(0.12 + 0.004 * (k % 2), 1.0305 + 0.0205 * k, 0.175), "a8602c"))
    add(worn(box((0.27, 0.46), (1.0202, 1.17), (0.09, 0.25), 0.004).turn("y", 0), "8a6a45", 8, 0.8))
    # nóc: nón bảo hộ cũ úp, thùng giấy dẹp
    add(worn(box((-0.42, 0.02), (1.4202, 1.4400), (0.04, 0.30), 0.004), "8a6a45", 9, 0),
        dyed(lathe([(0, 0), (0.138, 0), (0.140, 0.008), (0.112, 0.018), (0.100, 0.075), (0.062, 0.118), (0, 0.130)], 18)
             .scale(1, 1, 1.12).move(0.28, 1.4202, 0.17), "b59a3c"))
    return out


ALL = {f.__name__: f for f in (do_tap_hoa, bang_gia, ke_truc, ban_giu_xe, ke_do_nghe)}

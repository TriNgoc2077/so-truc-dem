"""Đồ trang trí thêm cho mặt trệt, sân và nhà xe (mốc 4).

Mỗi cụm là một lưới, một vật liệu, màu nằm ở đỉnh: cả cụm chỉ tốn một lượt vẽ. Cụm nào cũng gọn trong hộp bao
của nó, vì chỗ đứng được soát theo hộp bao. Gốc ở giữa mép lưng, sát sàn; mặt trước nhìn về +Z.
"""
import functools
import math
import random

from .common import dyed
from .glb import linear
from .mesh import Material, Mesh, Shape, ball, box, curve, extrude, grid, lathe, rod, tube
from .yard import damp

CU = Material("do_cu", rough=0.68)              # màu thật nằm ở đỉnh
LA_CU = Material("la_cu", rough=0.68, two_sided=True)       # cụm có lá mỏng nhìn được từ hai phía


def cluster(material=CU):
    out = Mesh()
    return out, lambda *shapes: out.add("than", material, *shapes)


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


def lying(x, z, y, size, turn, colour, bend=0.004):
    """Lá khô nằm trên nền, hơi cong."""
    half = [(0, -1), (0.42, -0.35), (0.40, 0.25), (0, 1), (-0.40, 0.25), (-0.42, -0.35)]
    rim = [(size * a, bend * abs(b), size * b) for a, b in half]
    leaf = Shape(crease=80)
    for a, b in zip(rim, rim[1:] + rim[:1]):
        leaf.tri((0, bend * 0.6, 0), b, a)
    return dyed(leaf.turn("y", turn).move(x, y, z), colour)


def cho_giat():
    """Góc giặt giũ ngoài sân: vòi nước trên trụ, thau nhôm, xô, vòi cao su cuộn, bàn chải. 1,3 x 0,9 m."""
    out, add = cluster()
    # trụ vòi nước
    add(damp(box((-0.56, -0.42), (0, 0.62), (0.03, 0.17), 0.012), "8b857a"),
        dyed(rod((-0.49, 0.6205, 0.10), (-0.49, 0.70, 0.10), 0.013, 8), "7f8583"),
        dyed(tube(curve([(-0.49, 0.675, 0.112), (-0.49, 0.680, 0.190), (-0.49, 0.672, 0.245), (-0.49, 0.630, 0.258)], 4), 0.011, 8),
             "9a8a52"),
        dyed(rod((-0.522, 0.708, 0.10), (-0.458, 0.708, 0.10), 0.0065, 6), "8f2a20"))
    # thau nhôm lớn hứng dưới vòi, còn nước
    basin = lathe([(0, 0), (0.200, 0), (0.212, 0.010), (0.272, 0.135), (0.284, 0.138), (0.284, 0.146), (0.268, 0.146),
                   (0.236, 0.080), (0, 0.080)], 24)
    basin.paint(lambda p: 0.30 if abs(p[1] - 0.08) < 1e-6 else 0.82)
    add(dyed(basin, "a6aaa8").move(-0.42, 0, 0.47))
    # xô nhựa, quai buông một bên
    add(worn(lathe([(0, 0), (0.095, 0), (0.100, 0.006), (0.128, 0.235), (0.136, 0.238), (0.136, 0.252), (0.122, 0.252),
                    (0.112, 0.165), (0, 0.165)], 18).move(0.17, 0, 0.62), "3d5f7d", 2),
        dyed(tube(curve([(0.17 - 0.134, 0.243, 0.62), (0.13, 0.236, 0.735), (0.21, 0.236, 0.735), (0.17 + 0.134, 0.243, 0.62)], 5),
                  0.0032, 5), "8d918f"))
    # vòi cao su: ba vòng cuộn trên nền, đầu buông ra
    path, rng = [], random.Random("voi cao su")
    for k in range(64):
        a, r = math.tau * k / 18, 0.215 - 0.0012 * k + rng.uniform(-0.004, 0.004)
        path.append((0.40 + r * math.cos(a), 0.0135 + 0.0225 * k / 18, 0.235 + r * 0.92 * math.sin(a)))
    add(worn(tube(path, 0.0115, 6), "4b6a45", 4, -0.06))
    # ghế gỗ thấp, bàn chải
    add(worn(box((-0.02, 0.22), (0.125, 0.150), (0.82, 0.98), 0.004), "7a6248", 3),
        *(worn(box((x, x + 0.022), (0, 0.1245), (0.835, 0.965), 0.003), "6a5440", x) for x in (0.005, 0.173)),
        dyed(box((0.04, 0.17), (0.156, 0.174), (0.880, 0.925), 0.005), "a07c50"),
        dyed(box((0.047, 0.163), (0.1502, 0.1558), (0.886, 0.919)), "d2c8ac"))
    return out


def chau_hoa_giay():
    """Ba chậu cảnh ở góc sân, hai chậu hoa giấy thấp dưới một mét. 1,4 x 0,55 m."""
    out, add = cluster(LA_CU)
    rng = random.Random("hoa giay")
    for x, z, r, high, grow, bloom in ((-0.42, 0.26, 0.17, 0.27, 0.60, "a8326a"), (0.10, 0.30, 0.14, 0.22, 0.44, "b8527a"),
                                       (0.50, 0.24, 0.12, 0.19, 0.0, "")):
        add(damp(lathe([(0, 0), (r * 0.68, 0), (r * 0.74, 0.012), (r * 0.94, high - 0.045), (r, high - 0.040), (r, high),
                        (r * 0.86, high), (r * 0.84, high - 0.035), (0, high - 0.028)], 18), "9a5a3c", 0.0, 0.16).move(x, 0, z))
        if not grow:                                    # chậu sả, lá dài
            for k in range(22):
                a, lean, tall = rng.uniform(0, math.tau), rng.uniform(0.05, 0.20), rng.uniform(0.26, 0.42)
                blade = [(0.02 * math.cos(a), high - 0.035, 0.02 * math.sin(a)),
                         ((0.02 + lean * 0.35) * math.cos(a), high + tall * 0.6, (0.02 + lean * 0.35) * math.sin(a)),
                         ((0.02 + lean) * math.cos(a), high + tall * 0.85, (0.02 + lean) * math.sin(a))]
                add(dyed(tube(blade, [0.0055, 0.0045, 0.0008], 3), rng.choice(("5d7a3a", "6f8a44", "4c6a33"))).move(x, 0, z))
            continue
        for k in range(5):
            a = math.tau * k / 5 + rng.uniform(-0.4, 0.4)
            reach, tall = rng.uniform(0.10, 0.19), grow * rng.uniform(0.75, 1.0)
            stem = curve([(0.01 * math.cos(a), high - 0.035, 0.01 * math.sin(a)),
                          (reach * 0.45 * math.cos(a), high + tall * 0.55, reach * 0.45 * math.sin(a)),
                          (reach * math.cos(a), high + tall * 0.95, reach * math.sin(a)),
                          (reach * 1.5 * math.cos(a), high + tall * 0.86, reach * 1.5 * math.sin(a))], 4)
            add(dyed(tube(stem, [0.008 - 0.0004 * i for i in range(len(stem))], 5), "5c4a35").move(x, 0, z))
            for i in range(26):
                p = stem[rng.randrange(3, len(stem))]
                tuft = i % 5 < 2 and p[1] > high + tall * 0.4
                size = rng.uniform(0.018, 0.027) if tuft else rng.uniform(0.024, 0.036)
                leaf = lying(0, 0, 0, size, rng.uniform(0, 360), bloom if tuft else rng.choice(("3f5f30", "4f7038", "385228")), 0.006)
                spot = [v + rng.uniform(-0.055, 0.055) for v in p]
                add(leaf.turn("x", rng.uniform(-48, 48)).turn("z", rng.uniform(-48, 48))
                    .move(x + spot[0], max(spot[1], high + 0.05), z + spot[2]))
    return out


def cong_thoat_nuoc():
    """Nắp cống sắt giữa sân, lá bàng ướt dồn quanh. Dẹt dưới 2 cm, gốc ở giữa."""
    out, add = cluster()
    add(dyed(box((-0.29, 0.29), (0.001, 0.005), (-0.20, 0.20)), "141617"))
    for side in (-1, 1):
        a, b = sorted((side * 0.265, side * 0.30))
        add(worn(box((a, b), (0.0, 0.016), (-0.21, 0.21), 0.002), "4a443e", side, -0.1))
        a, b = sorted((side * 0.185, side * 0.21))
        add(worn(box((-0.2645, 0.2645), (0.0, 0.016), (a, b), 0.002), "4a443e", side, -0.1))
    for k in range(9):
        x = -0.224 + 0.056 * k
        add(worn(box((x - 0.012, x + 0.012), (0.0055, 0.014), (-0.1845, 0.1845), 0.0015), "4a443e", k, -0.1))
    rng = random.Random("la ban san")
    for k in range(34):
        a, r = rng.uniform(0, math.tau), 0.20 + 0.52 * rng.random() ** 1.6
        x, z = 1.25 * r * math.cos(a), r * math.sin(a)
        on = abs(x) < 0.36 and abs(z) < 0.28
        add(lying(x, z, (0.017 if on else 0.002) + 0.0001 * k, rng.uniform(0.045, 0.085), rng.uniform(0, 360),
                  rng.choice(("5e3420", "6e4426", "4a2e1e", "7a3a20", "5a5a2e"))))
    return out


def goc_thu():
    """Cạnh dãy hộp thư: thùng giấy đựng thư không ai nhận, chồng báo buộc dây, cây dù cũ. 0,75 x 0,4 m."""
    out, add = cluster()
    # thùng giấy mở nắp
    add(worn(box((-0.36, 0.02), (0, 0.255), (0.04, 0.34), 0.004), "8a6a45", 1),
        dyed(box((-0.35, 0.01), (0.2552, 0.2562), (0.05, 0.33)), "2a2018"),
        worn(box((-0.36, 0.02), (0, 0.004), (0, 0.13), 0).turn("x", 32).move(0, 0.256, 0.342), "94744d", 2, -1))
    rng = random.Random("thu cu")
    for k in range(9):
        x, z = -0.17 + rng.uniform(-0.05, 0.05), 0.19 + rng.uniform(-0.03, 0.03)
        letter = box((-0.11, 0.11), (0, 0.004), (-0.055, 0.055)).turn("y", rng.uniform(-22, 22))
        add(dyed(letter.move(x, 0.2565 + 0.0045 * k, z), rng.choice(("cbbf9e", "b9b3a0", "c9b48c", "a9b0ae"))))
    # chồng báo
    for k in range(9):
        add(worn(box((-0.135, 0.135), (0, 0.0165), (-0.10, 0.10), 0.004).turn("y", rng.uniform(-3, 3))
                 .move(0.20, 0.017 * k, 0.17), rng.choice(("aaa38c", "b8b098", "9f9883")), k, -1))
    add(dyed(box((0.192, 0.206), (0.153, 0.156), (0.066, 0.274)), "7a3a2a"),
        dyed(box((0.192, 0.206), (0, 0.1525), (0.2745, 0.277)), "7a3a2a"))
    # dù xếp dựng vào tường: mũi chạm sàn, cán cong ở trên
    a, b = (0.395, 0.004, 0.23), (0.37, 0.80, 0.035)
    at = lambda t: tuple(p + (q - p) * t for p, q in zip(a, b))
    add(dyed(rod(at(0), at(0.10), 0.0045, 6), "8d918f"),
        worn(tube([at(0.1005), at(0.16), at(0.45), at(0.70), at(0.74)], [0.012, 0.027, 0.034, 0.024, 0.012], 9), "33424d", 3, -1),
        dyed(rod(at(0.7405), at(0.90), 0.0055, 6), "8d918f"),
        dyed(tube(curve([at(0.9005), at(0.99), (0.367, 0.835, 0.040), (0.366, 0.838, 0.075), (0.367, 0.805, 0.088)], 4), 0.010, 8),
             "4a2f1e"))
    return out


def dong_ho_dien():
    """Bảng sáu đồng hồ điện của các căn hộ, treo tường: mặt kính mờ, dây chạy lên trần. Gốc ở giữa mép dưới."""
    out, add = cluster()
    add(worn(box((-0.46, 0.46), (0, 0.80), (0.0, 0.018), 0.003), "5f4a34", 2, -1))
    for row in range(2):
        for k in range(3):
            x, y = -0.29 + 0.29 * k, 0.07 + 0.39 * row
            add(worn(box((x - 0.080, x + 0.080), (y, y + 0.235), (0.0185, 0.085), 0.010), "2c2f30", k + row, -1),
                dyed(lathe([(0, 0), (0.068, 0), (0.068, 0.022), (0.060, 0.030), (0, 0.030)], 18).turn("x", 90)
                     .move(x, y + 0.145, 0.0852), "8f9a94"),
                dyed(box((x - 0.036, x + 0.036), (y + 0.150, y + 0.172), (0.1154, 0.1162)), "1b1b1c"),
                dyed(box((x - 0.030, x + 0.030), (y + 0.112, y + 0.118), (0.1154, 0.1162)), "a34a35"),
                dyed(box((x - 0.050, x + 0.050), (y + 0.020, y + 0.052), (0.0852, 0.0885), 0.001), "b7ad8e"))
            for side in (-1, 1):
                add(dyed(tube(curve([(x + side * 0.03, y + 0.232, 0.045), (x + side * 0.032, y + 0.275, 0.030),
                                     (x + side * 0.01, y + 0.318, 0.026)], 3), 0.0055, 5), "1f1d1c"))
            add(dyed(box((x - 0.10, x + 0.10), (y + 0.312, y + 0.330), (0.0185, 0.032), 0.002), "8b8d88"))
    for x in (-0.30, -0.02, 0.27):                      # ống dẫn lên trần
        add(worn(rod((x, 0.8005, 0.016), (x, 1.895, 0.016), 0.0125, 8), "8b8d88", x, -1))
        for y in (1.05, 1.55):
            add(dyed(box((x - 0.022, x + 0.022), (y, y + 0.014), (0, 0.032), 0.002), "6b6d69"))
    return out


def choi_xo():
    """Góc để đồ quét dọn: chổi cỏ, cây lau nhà, xô, hốt rác. 0,8 x 0,35 m, cao 1,3 m."""
    out, add = cluster()
    # chổi cỏ dựng ngược: cán tì sàn, bông tựa tường
    a, b = (-0.25, 0.004, 0.26), (-0.27, 0.80, 0.075)
    add(worn(rod(a, b, 0.012, 8), "9a7a48", 1, -0.05))
    broom = extrude([(-0.028, 0), (0.028, 0), (0.115, 0.31), (0.060, 0.36), (0, 0.345), (-0.065, 0.365), (-0.125, 0.30)],
                    -0.022, 0.022, 0.006)
    add(worn(broom.turn("x", -10).move(-0.27, 0.765, 0.080), "a88a4c", 3, -1),
        dyed(tube([(-0.299, 0.80, 0.078), (-0.241, 0.80, 0.078)], 0.027, 8), "7a2f26"))
    # cây lau nhà
    a, b = (0.10, 0.085, 0.23), (0.14, 1.24, 0.030)
    add(worn(rod(a, b, 0.0115, 8), "7f8d92", 5, -1),
        dyed(lathe([(0, 0.082), (0.030, 0.082), (0.034, 0.105), (0.018, 0.120), (0, 0.120)], 12).move(0.10, 0, 0.23), "3d5f7d"))
    rng = random.Random("cay lau")
    for k in range(20):
        t = math.tau * k / 20
        r = rng.uniform(0.07, 0.11)
        add(worn(tube([(0.10 + 0.024 * math.cos(t), 0.090, 0.23 + 0.024 * math.sin(t)),
                       (0.10 + 0.055 * math.cos(t), 0.055, 0.23 + 0.050 * math.sin(t)),
                       (0.10 + r * math.cos(t), 0.0095, 0.23 + r * math.sin(t))], [0.007, 0.010, 0.008], 5), "8d8a7c", k, -0.04))
    # xô và hốt rác
    add(worn(lathe([(0, 0), (0.090, 0), (0.095, 0.006), (0.120, 0.215), (0.128, 0.218), (0.128, 0.232), (0.114, 0.232),
                    (0.092, 0.030), (0, 0.030)], 18).move(0.35, 0, 0.17), "8f3a2c", 7))
    pan = [box((-0.13, 0.13), (0, 0.006), (0, 0.22), 0.001), box((-0.13, 0.13), (0.0062, 0.075), (0, 0.006), 0.001),
           *(box(sorted((s * 0.124, s * 0.13)), (0.0062, 0.050), (0.0065, 0.17), 0.001) for s in (-1, 1)),
           rod((0, 0.055, -0.0005), (0, 0.075, -0.20), 0.010, 8)]
    add(*(worn(p.turn("x", 78).move(-0.06, 0.226, 0.045), "4f6f58", 4) for p in pan))
    return out


def xe_dap():
    """Xe đạp cũ dựng chân chống, đầu xe về +Z, có rổ trước. Dài 1,7 m."""
    out, add = cluster()
    frame, chrome, rubber = "2f5660", "9a9c98", "242425"
    back, front, hub = (0, 0.33, -0.52), (0, 0.33, 0.52), 0.33
    for z in (-0.52, 0.52):
        ring = lambda r, n: [(0, hub + r * math.sin(t), z + r * math.cos(t)) for t in (math.tau * k / n for k in range(n))]
        add(dyed(tube(ring(0.312, 26), 0.0206, 6, loop=True), rubber), worn(tube(ring(0.288, 26), 0.009, 5, loop=True), chrome, z, -1),
            dyed(rod((-0.045, hub, z), (0.045, hub, z), 0.018, 8), chrome))
        for k in range(14):
            t = math.tau * k / 14
            side = 0.025 * (-1) ** k
            add(dyed(rod((side, hub + 0.016 * math.sin(t + 0.6), z + 0.016 * math.cos(t + 0.6)),
                         (0, hub + 0.284 * math.sin(t), z + 0.284 * math.cos(t)), 0.0015, 3), chrome))
        guard = [(0, hub + 0.350 * math.sin(t), z + 0.350 * math.cos(t)) for t in (math.radians(d) for d in range(10, 191, 18))]
        add(worn(tube(guard, 0.0145, 5), frame, z, -1))
    crank, seat, head, neck = (0, 0.29, -0.06), (0, 0.76, -0.24), (0, 0.80, 0.33), (0, 0.62, 0.395)
    for p, q, r in ((crank, seat, 0.0165), (crank, neck, 0.018), ((0, 0.66, -0.202), head, 0.0155), (neck, (0, 0.87, 0.305), 0.021)):
        add(worn(rod(p, q, r, 8), frame, r * 90, -1))
    for side in (-0.05, 0.05):
        add(worn(tube([(side * 0.3, crank[1], crank[2] - 0.02), (side, 0.31, -0.20), (side, back[1], back[2])], 0.0105, 6), frame, 1, -1),
            worn(tube([(side * 0.3, 0.66, -0.205), (side, 0.60, -0.30), (side, back[1], back[2])], 0.0085, 6), frame, 2, -1),
            worn(tube([(side * 0.5, 0.64, 0.39), (side, 0.60, 0.41), (side, front[1], front[2])], 0.0115, 6), frame, 3, -1))
    # ghi đông, yên, yên sau
    add(dyed(rod((0, 0.8705, 0.305), (0, 0.985, 0.262), 0.012, 8), chrome),
        dyed(tube(curve([(-0.27, 0.985, 0.115), (-0.235, 1.00, 0.20), (0, 0.985, 0.262), (0.235, 1.00, 0.20), (0.27, 0.985, 0.115)], 4),
                  0.0105, 7), chrome),
        *(dyed(rod((s * 0.271, 0.9845, 0.112), (s * 0.288, 0.978, 0.010), 0.0165, 8), rubber) for s in (-1, 1)),
        dyed(rod((0, 0.7605, -0.2405), (0, 0.845, -0.270), 0.0115, 8), chrome),
        worn(ball(0.105, 14, 8).scale(0.92, 0.36, 1.0).move(0, 0.878, -0.315), "3a2a20", 4, -1),
        worn(ball(0.055, 10, 6).scale(0.62, 0.40, 1.9).move(0, 0.880, -0.215), "3a2a20", 5, -1))
    for x in (-0.055, 0.0, 0.055):
        add(worn(rod((x, 0.700, -0.80), (x, 0.700, -0.30), 0.0065, 6), chrome, x, -1))
    for z in (-0.74, -0.55, -0.36):
        add(worn(rod((-0.068, 0.7135, z), (0.068, 0.7135, z), 0.0065, 6), chrome, z, -1))
    for side in (-0.055, 0.055):
        add(worn(rod((side, 0.695, -0.62), (side, 0.345, -0.525), 0.0055, 6), chrome, side, -1))
    # đùi đĩa, hộp xích, bàn đạp, chân chống
    add(worn(box((0.030, 0.046), (0.262, 0.372), (-0.545, 0.03), 0.006), frame, 6, -1),
        dyed(rod((-0.075, 0.29, -0.06), (0.075, 0.29, -0.06), 0.013, 8), chrome),
        dyed(rod((0.070, 0.29, -0.06), (0.080, 0.185, 0.065), 0.0085, 6), chrome),
        dyed(rod((-0.070, 0.29, -0.06), (-0.080, 0.395, -0.185), 0.0085, 6), chrome),
        dyed(box((0.082, 0.165), (0.172, 0.196), (0.033, 0.095), 0.004), rubber),
        dyed(box((-0.165, -0.082), (0.384, 0.408), (-0.217, -0.155), 0.004), rubber),
        dyed(rod((-0.020, 0.30, -0.13), (-0.165, 0.008, -0.17), 0.0085, 6), chrome))
    # rổ sắt trước ghi đông
    for y, grow in ((0.70, 0.0), (0.78, 0.014), (0.86, 0.028), (0.93, 0.040)):
        x, z0, z1 = 0.105 + grow, 0.405 - grow * 0.2, 0.60 + grow
        ring = [(-x, y, z0), (x, y, z0), (x, y, z1), (-x, y, z1)]
        for p, q in zip(ring, ring[1:] + ring[:1]):
            add(dyed(rod(p, q, 0.0038, 5), "7f8583"))
    for k in range(5):
        u = -1 + 0.5 * k
        add(dyed(tube([(0.140 * u, 0.93, 0.640), (0.105 * u, 0.70, 0.600), (0.105 * u, 0.70, 0.405), (0.140 * u, 0.93, 0.397)],
                      0.0026, 4), "7f8583"))
    for z0 in (0.47, 0.535):
        add(*(dyed(tube([(-0.140 * s, 0.93, z0), (-0.105 * s, 0.70, z0)], 0.0026, 4), "7f8583") for s in (-1, 1)))
    return out


def vet_dau():
    """Vết dầu nhớt cũ trên nền hai ô xe trống; đậm ở giữa, mép lẫn vào xi măng."""
    out, add = cluster()
    rng = random.Random("vet dau")
    for x, z, r in ((0, 0, 0.27), (0.19, 0.34, 0.11), (-0.15, -0.40, 0.08), (0.06, -0.62, 0.05)):
        waves = [(n, rng.uniform(0.03, 0.10), rng.uniform(0, 6)) for n in (2, 3, 5)]

        def at(u, v, x=x, z=z, r=r, waves=waves):
            a = math.tau * u
            far = r * (1 - v) * (1 + sum(k * math.sin(n * a + c) for n, k, c in waves))
            return (x + far * math.cos(-a), 0, z + far * math.sin(-a))
        stain = grid(at, 26, 5, wrap=True)
        tone, edge = linear("2e2c29"), linear("6e6b65")
        stain.corners = [(p, uv, tuple(e + (t - e) * min(1, (1 - uv[1]) * 2.2) for t, e in zip(tone, edge)))
                         for p, uv, _ in stain.corners]
        add(stain)
    return out


CENTRED = (cong_thoat_nuoc, xe_dap, vet_dau)            # gốc ở giữa; các cụm khác gốc ở giữa mép lưng


def settled(make):
    """Dời cả cụm cho gốc nằm đúng giữa bề ngang, và giữa bề sâu hoặc đúng mép lưng."""
    @functools.wraps(make)
    def build():
        out = make()
        points = [p for part in out.parts.values() for surface in part.surfaces.values() for p in surface.points]
        ends = lambda k: (min(p[k] for p in points), max(p[k] for p in points))
        x, z = sum(ends(0)) / 2, sum(ends(2)) / 2 if make in CENTRED else ends(2)[0]
        for part in out.parts.values():
            for surface in part.surfaces.values():
                surface.points = [(round(p[0] - x, 6), p[1], round(p[2] - z, 6)) for p in surface.points]
        return out
    return build


ALL = {f.__name__: settled(f) for f in (
    do_tap_hoa, bang_gia, ke_truc, ban_giu_xe, ke_do_nghe, cho_giat, chau_hoa_giay, cong_thoat_nuoc, goc_thu, dong_ho_dien,
    choi_xo, xe_dap, vet_dau)}

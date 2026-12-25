"""Đồ trang trí thêm cho tầng 2 và tầng 3 (mốc 4).

Mỗi hàm gộp cả cụm đồ lặt vặt vào một phần, một vật liệu nhuộm theo đỉnh: một cụm là một lượt vẽ.
"""
import math
import random

from .common import dyed
from .mesh import Material, Mesh, ball, box, curve, extrude, lathe, rod, rounded, tube
from .pictures import ramp
from .street import disc, lettering, slab


def gop(name, shapes, wall=False, rough=0.75):
    """Gộp các khối, dời về giữa gốc: đáy ở y = 0; đồ treo tường thì lưng ở z = 0."""
    points = [c[0] for s in shapes for c in s.corners]
    (x0, x1), (y0, _), (z0, z1) = ((min(p[k] for p in points), max(p[k] for p in points)) for k in range(3))
    move = (-(x0 + x1) / 2, -y0, -z0 if wall else -(z0 + z1) / 2)
    return Mesh().add("than", Material(name, "ffffff", rough), *(s.move(*move) for s in shapes))


def lay(outline, y0, y1):
    """Tấm mỏng nằm ngang, cắt theo đường viền (x, -z)."""
    return extrude(outline, y0, y1).turn("x", -90)


def pen(points, wide, z, colour, thick=0.0010):
    """Nét vẽ dày trên mặt đứng; các đoạn lệch nhau một chút để không trùng mặt."""
    out = []
    for k, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:])):
        far, turn = math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax))
        out.append(dyed(box((-wide * 0.3, far + wide * 0.3), (-wide / 2, wide / 2), (z, z + thick + 0.0002 * (k % 2)))
                        .turn("z", turn).move(ax, ay), colour))
    return out


# --- Căn 203: nửa còn lại của nhà ----------------------------------------------------------

def gia_rua_mat():
    """Gương, kệ hai ca hai bàn chải, hai khăn. Bên trái là của người còn dùng: lông bàn chải tòe,
    vệt nước dưới ca, khăn nhàu. Bên phải khô và ngay ngắn."""
    made = [dyed(box((-0.15, 0.15), (0.54, 0.90), (0, 0.014), 0.003), "6b4a35"),
            dyed(box((-0.132, 0.132), (0.558, 0.882), (0.0141, 0.0165)), "7f8f92"),
            dyed(box((-0.23, 0.23), (0.440, 0.454), (0, 0.125), 0.003), "a9b9b4"),
            dyed(box((-0.23, 0.23), (0.462, 0.468), (0.114, 0.120)), "8d9c98"),
            dyed(rod((-0.23, 0.385, 0.060), (0.23, 0.385, 0.060), 0.006), "8c8d8a")]
    for x in (-0.215, 0.215):
        made += [dyed(box((x - 0.008, x + 0.008), (0.375, 0.440), (0, 0.068)), "8c8d8a"),
                 dyed(box((x - 0.005, x + 0.005), (0.450, 0.468), (0.114, 0.120)), "8d9c98")]
    cup = [(0, 0), (0.030, 0), (0.034, 0.010), (0.036, 0.076), (0.0385, 0.079), (0.0335, 0.079), (0.031, 0.012), (0, 0.012)]
    for x, rim, body in ((-0.125, "2f5fa0", "e6e4da"), (0.125, "a8434f", "e6e4da")):
        made.append(dyed(lathe(cup, 18).move(x, 0.4541, 0.062), body))
        made.append(dyed(lathe([(0.0365, 0.070), (0.0392, 0.074), (0.0392, 0.0795), (0.0365, 0.0795)], 18)
                         .move(x, 0.4541, 0.062), rim))
        handle = [(0.034, 0.060, 0), (0.056, 0.056, 0), (0.056, 0.026, 0), (0.034, 0.020, 0)]
        made.append(dyed(tube(curve(handle, 3), 0.0035, 6).turn("y", -35).move(x, 0.4541, 0.062), rim))
    made += [dyed(lathe([(0, 0), (0.050, 0), (0.050, 0.0012), (0, 0.0012)], 18).move(-0.125, 0.4541, 0.062), "5e7274")]

    def brush(x, tilt, colour, bristle, worn):
        parts = [dyed(box((-0.0045, 0.0045), (0, 0.170), (-0.0025, 0.0025), 0.001), colour)]
        for k in range(6):
            for s in (-1, 1):
                out = s * (0.007 if worn else 0.0)
                parts.append(dyed(tube([(0.002 * s, 0.140 + 0.005 * k, 0.002),
                                        (0.002 * s + out, 0.140 + 0.005 * k + (0.002 * (k - 3) if worn else 0), 0.014)],
                                       0.0019, 4), bristle))
        return [p.turn("z", tilt).move(x, 0.468, 0.060) for p in parts]
    made += brush(-0.119, 11, "3f8f6a", "d8d2b4", True) + brush(0.119, -9, "d58a98", "f4f2ea", False)
    # ống kem bóp gần hết, nằm bên người còn dùng
    made += [dyed(box((-0.045, 0.025), (0, 0.007), (-0.013, 0.013), 0.002).turn("y", 18).move(-0.022, 0.4541, 0.066), "dfe6e2"),
             dyed(rod((0.026, 0.005, 0), (0.040, 0.005, 0), 0.005).turn("y", 18).move(-0.022, 0.4541, 0.066), "2f7a56")]

    def towel(x, wide, low, wave, colour):
        def at(side):
            def spot(u, v):
                a = (v - 0.5) * 2
                y = 0.393 - (0.393 - low) * (1 - v)
                bend = wave * (1 - v) * math.sin(9 * u + 5 * v)
                return (x + (u - 0.5) * wide * (1 - 1.6 * wave * (1 - v)) + bend * 0.5, y + 0 * a, 0.069 + bend + side)
            return spot
        return dyed(slab(at(0.006), at(0.0), 12, 8).soft(60).paint(lambda p: 0.75 + 0.25 * ramp(low, 0.35, p[1])), colour)
    made += [towel(-0.115, 0.19, 0.0, 0.022, "8d9486"), towel(0.115, 0.17, 0.10, 0.0, "d9b7b4")]
    made += [dyed(box((0.030, 0.200), (y, y + 0.006), (0.0752, 0.0766)), "b0757c") for y in (0.125, 0.140)]
    return gop("do_rua_mat", made, wall=True, rough=0.5)


def lich_ngay_17():
    """Lịch bloc xé tới ngày 17 tháng 3 thì thôi: xấp giấy còn dày, tờ trên cùng ngả vàng, quăn góc."""
    made = [dyed(box((-0.12, 0.12), (0, 0.36), (0, 0.004), 0.001), "7c3a2c"),
            dyed(box((-0.108, 0.108), (0.250, 0.345), (0.0041, 0.0052)), "b98d4a"),
            dyed(box((-0.092, 0.092), (0.020, 0.232), (0.0042, 0.034), 0.001), "cdbf98"),
            dyed(box((-0.094, 0.094), (0.226, 0.240), (0.0042, 0.037), 0.001), "8a2a22"),
            dyed(rod((0, 0.350, 0.002), (0, 0.350, 0.018), 0.003, 6), "3a3a3a")]
    # tờ trên cùng, góc dưới quăn ra
    page = lambda side: lambda u, v: (0.180 * (u - 0.5), 0.022 + 0.203 * v,
                                      0.0346 + side + 0.020 * ramp(0.55, 1.0, u) * ramp(0.35, 0.0, v))
    made += [dyed(slab(page(0.0008), page(0.0), 8, 8).soft(60), "d6c79c"),
             dyed(lettering("17", 0.095, -0.004, 0.088, 0.0358, 0.17), "8f2a20"),
             dyed(lettering("3", 0.022, 0, 0.196, 0.0358, 0.17), "35302a"),
             dyed(box((-0.060, 0.030), (0.066, 0.071), (0.0350, 0.0360)), "5a5145"),
             dyed(box((-0.060, 0.010), (0.050, 0.054), (0.0350, 0.0360)), "5a5145")]
    # hai bông mai trên bìa
    for x, r in ((-0.05, 0.014), (0.03, 0.018)):
        made += [dyed(disc(r * 0.55, 0.0016, 8).move(x + r * 0.7 * math.cos(a), 0.300 + r * 0.7 * math.sin(a), 0.0053),
                      "e0c56a") for a in (math.tau * k / 5 for k in range(5))]
    return gop("giay_lich", made, wall=True, rough=0.9)


def nua_giuong_trong():
    """Nửa giường của bà: áo bà ba gấp vuông ở chỗ gối, tờ báo với cặp kính lão của ông để bên đó."""
    made = []
    for k, (wide, deep, colour) in enumerate(((0.36, 0.27, "4b3a4e"), (0.352, 0.262, "54425a"), (0.34, 0.25, "5d4a62"))):
        made.append(dyed(box((-wide / 2, wide / 2), (0.015 * k, 0.015 * k + 0.0146), (-0.36, -0.36 + deep), 0.005), colour))
    made += [dyed(box((-0.012, 0.012), (0.0447, 0.0462), (-0.352, -0.112)), "443448"),
             *(dyed(ball(0.005, 8, 4, 0.4).move(0, 0.047, -0.33 + 0.05 * k), "d8cfb8") for k in range(4))]
    paper = lambda s: s.turn("y", 9).move(0.0, 0, 0.17)
    made.append(dyed(paper(box((-0.15, 0.15), (0, 0.005), (-0.105, 0.105), 0.001)), "c9c3b0"))
    made.append(dyed(paper(box((-0.135, 0.135), (0.0051, 0.0058), (-0.092, -0.074))), "4a4742"))
    for col in range(3):
        for row in range(7):
            made.append(dyed(paper(box((-0.135 + 0.093 * col, -0.052 + 0.093 * col - 0.008 * (row % 3)), (0.0051, 0.0057),
                                       (-0.062 + 0.021 * row, -0.055 + 0.021 * row))), "8b877b"))
    glasses = []
    for s in (-1, 1):
        ring = [(s * 0.029 + 0.0225 * math.cos(a), 0.0195 + 0.0185 * math.sin(a), 0) for a in
                (math.tau * k / 16 for k in range(16))]
        glasses += [dyed(tube(ring, 0.0019, 6, loop=True), "3a2418"),
                    dyed(lathe([(0, -0.0006), (0.0205, -0.0006), (0.0205, 0.0006), (0, 0.0006)], 16).turn("x", 90)
                         .scale(1, 0.82, 1).move(s * 0.029, 0.0195, 0), "a9b4b4"),
                    # hai gọng gập chéo sau tròng
                    dyed(tube([(s * 0.052, 0.024, 0), (s * 0.050, 0.022, -0.006 - 0.003 * (s > 0)),
                               (-s * 0.030, 0.010, -0.010 - 0.004 * (s > 0)), (-s * 0.046, 0.004, -0.010 - 0.004 * (s > 0))],
                              0.0017, 6), "3a2418")]
    glasses.append(dyed(tube([(-0.0075, 0.024, 0), (0, 0.027, 0.001), (0.0075, 0.024, 0)], 0.0017, 6), "b58a3c"))
    made += [s.scale(1.15).turn("y", -24).move(0.01, 0.0058, 0.19) for s in glasses]
    return gop("do_tren_phan", made, rough=0.8)


# --- Căn 303: đám cưới dừng lại năm 1998 -----------------------------------------------------

def ao_cat_do():
    """Áo sơ mi đàn ông cắt xong chưa ráp: hai thân trước, thân sau, hai tay, cổ. Kèm kéo, chỉ, thước dây."""
    blue, chalk, made = "8ea6b6", "e8e6dc", []
    body = [(-0.115, -0.29), (0.115, -0.29), (0.108, 0.10), (0.085, 0.17), (0.118, 0.235), (0.045, 0.285),
            (-0.045, 0.285), (-0.118, 0.235), (-0.085, 0.17), (-0.108, 0.10)]
    half = [(0, -0.29), (0.115, -0.29), (0.108, 0.10), (0.085, 0.17), (0.118, 0.235), (0.045, 0.285), (0, 0.215)]
    sleeve = [(-0.055, -0.15), (0.055, -0.15), (0.088, 0.09), (0.045, 0.145), (0, 0.160), (-0.045, 0.145), (-0.088, 0.09)]
    collar = rounded(0.095, 0.017, 0.012, 2)

    def cut(outline, x, z, turn, k, flip=False):
        if flip:
            outline = [(-a, b) for a, b in outline][::-1]
        put = lambda s: s.turn("y", turn).move(x, 0, z)
        made.append(dyed(put(lay(outline, 0, 0.0030 + 0.0004 * k)), blue if k % 2 else "97aebd"))
        for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1]):      # đường phấn sát mép
            ax, ay, bx, by = (v * 0.90 for v in (ax, ay, bx, by))
            far, way = math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax))
            for n in range(max(1, int(far / 0.030))):
                made.append(dyed(put(box((n * 0.030 + 0.004, n * 0.030 + 0.020), (0.0030, 0.0042 + 0.0004 * k), (-0.0008, 0.0008))
                                     .turn("y", way).move(ax, 0, -ay)), chalk))
    cut(body, -0.355, 0.035, 0, 0)
    cut(half, -0.205, 0.035, -2, 1)
    cut(half, 0.055, 0.030, 3, 2, True)
    cut(sleeve, 0.180, 0.165, 6, 3)
    cut(sleeve, 0.195, -0.165, -174, 4)
    cut(collar, 0.375, -0.290, 8, 5)
    # túi áo ngực, trên đó một chiếc cúc
    made += [dyed(box((0.325, 0.405), (0, 0.004), (-0.225, -0.135)), blue),
             dyed(lathe([(0, 0), (0.006, 0), (0.006, 0.002), (0, 0.002)], 12).move(0.365, 0.0041, -0.18), "f0eee4")]
    for k, (x, z, colour) in enumerate(((0.33, 0.27, "e8e2d2"), (0.385, 0.29, "36506b"), (0.44, 0.262, "8c2f28"))):
        spool = lathe([(0, 0), (0.016, 0), (0.016, 0.005), (0.010, 0.006), (0.010, 0.038), (0.016, 0.039), (0.016, 0.044),
                       (0, 0.044)], 14)
        thread = lathe([(0.0100, 0.0065), (0.0138, 0.009), (0.0138, 0.035), (0.0100, 0.0375)], 14)
        made += [dyed(spool.move(x, 0, z), "a07850"), dyed(thread.move(x, 0, z), colour)]
    # gối cắm kim
    made.append(dyed(lathe([(0, 0), (0.030, 0), (0.036, 0.012), (0.028, 0.026), (0, 0.030)], 16).move(0.44, 0, 0.17), "9c2f2a"))
    for k in range(6):
        a = math.tau * k / 6 + 0.4
        made += [dyed(rod((0.44 + 0.012 * math.cos(a), 0.020, 0.17 + 0.012 * math.sin(a)),
                          (0.44 + 0.022 * math.cos(a), 0.048, 0.17 + 0.022 * math.sin(a)), 0.0008, 4), "b9bcbc"),
                 dyed(ball(0.0028, 6, 4).move(0.44 + 0.022 * math.cos(a), 0.049, 0.17 + 0.022 * math.sin(a)), "e3c04a")]
    # kéo thợ may: hai lưỡi bắt chéo, hai khoen
    for s in (-1, 1):
        blade = [(-0.006, 0.0), (0.006, 0.0), (0.002, 0.125), (-0.003, 0.125)]
        ring = [(0.021 * math.cos(a) + s * 0.022, 0, 0.026 * math.sin(a) + 0.075) for a in
                (math.tau * k / 14 for k in range(14))]
        made += [dyed(lay(blade, 0.003 + 0.002 * (s > 0), 0.0048 + 0.002 * (s > 0)).turn("y", 7 * s).turn("y", 62)
                      .move(0.385, 0, 0.055), "a9aaa8"),
                 dyed(tube(ring, 0.0042, 6, loop=True).turn("y", 62).move(0.385, 0.0045, 0.055), "2a2b2c"),
                 dyed(rod((0, 0.0045, 0), (s * 0.014, 0.0045, 0.053), 0.004, 6).turn("y", 62).move(0.385, 0, 0.055), "2a2b2c")]
    # thước dây vắt ngang thân áo, đầu cuộn lại
    path = curve([(-0.47, -0.18), (-0.36, -0.10), (-0.22, -0.16), (-0.06, -0.08), (0.04, -0.13)], 8)
    line = lambda up: lambda u, v: (lambda p: (p[0], 0.0062 + up + 0.001 * math.sin(20 * u), p[1] - 0.015 * (v - 0.5)))(
        path[min(len(path) - 1, round(u * (len(path) - 1)))])
    made.append(dyed(slab(line(0.0008), line(0.0), len(path) - 1, 1).soft(60), "d9b83c"))
    for k in range(2, len(path) - 1, 2):
        x, z = path[k]
        made.append(dyed(box((x - 0.0006, x + 0.0006), (0.0066, 0.0084), (z - 0.006, z + 0.001)), "3a2a1a"))
    return gop("vai_cat_do", made, rough=0.9)


def thiep_cuoi():
    """Hộp giày đựng thiệp trong bao đã đề tên, một chồng còn buộc chỉ, và một tấm thiệp dựng mẫu.

    Chữ là Note do upper.py đặt: mặt tấm thiệp là mặt trước nhất, mặt bao thư đứng sau nó 0,08 m."""
    made, card = [], "8a6a45"
    x0, x1, z0, z1 = -0.31, -0.06, -0.08, 0.07
    made += [dyed(box((x0, x1), (0, 0.003), (z0, z1)), card),
             dyed(box((x0, x1), (0.003, 0.062), (z0, z0 + 0.003)), card), dyed(box((x0, x1), (0.003, 0.062), (z1 - 0.003, z1)), card),
             dyed(box((x0, x0 + 0.003), (0.003, 0.062), (z0 + 0.003, z1 - 0.003)), "7c5f3e"),
             dyed(box((x1 - 0.003, x1), (0.003, 0.062), (z0 + 0.003, z1 - 0.003)), "7c5f3e")]
    rng = random.Random("thiep")
    for k in range(13):                                          # bao thư đứng khít trong hộp; bao đầu tiên là bao có tên
        front = 0.060 - 0.0098 * k
        high, shift = 0.140 + rng.uniform(-0.003, 0.003), rng.uniform(-0.004, 0.004)
        if not k:
            high, shift = 0.146, 0.0
        made.append(dyed(box((-0.185 - 0.108 + shift, -0.185 + 0.108 + shift), (0.003, high), (front - 0.006, front)),
                         "e6dcc2" if k % 2 == 0 else "ddd0b2"))
        made.append(dyed(box((-0.300 + 0.012, -0.288 + 0.030), (high - 0.026, high - 0.010), (front, front + 0.0006)), "a3261f")
                    if k == 0 else dyed(box((-0.20, -0.17), (high - 0.004, high + 0.0006), (front - 0.0055, front - 0.0005)), "a3261f"))
    for k in range(9):                                           # chồng thiệp đỏ chưa bỏ bao
        a = rng.uniform(-1.2, 1.2)
        made.append(dyed(box((-0.10, 0.10), (0.006 * k, 0.006 * k + 0.0055), (-0.07, 0.07)).turn("y", a).move(0.18, 0, -0.02),
                         "8f2420" if k % 2 else "9c2d26"))
    made += [dyed(box((0.178, 0.182), (0, 0.0556), (-0.0925, 0.0525)), "d8cfb0"),
             dyed(box((0.078, 0.282), (0.0005, 0.0562), (-0.022, -0.018)), "d8cfb0"),
             dyed(ball(0.005, 8, 5).move(0.18, 0.058, -0.02), "d8cfb0")]
    # thiệp mẫu mở, dựng đứng trước chồng: tờ trước thẳng đứng, tờ sau choãi ra
    made += [dyed(box((0.095, 0.265), (0, 0.215), (0.137, 0.140)), "ead9b8"),
             dyed(box((0.095, 0.265), (0, 0.2135), (-0.0030, 0)).turn("x", 12).move(0, 0.004, 0.0915), "a3261f")]
    for (x, y) in (((0.101, 0.103), (0.006, 0.209)), ((0.257, 0.259), (0.006, 0.209)),
                   ((0.103, 0.257), (0.006, 0.008)), ((0.103, 0.257), (0.207, 0.209))):
        made.append(dyed(box(x, y, (0.1395, 0.1404)), "a3261f"))
    return gop("giay_thiep", made, rough=0.8)


def gau_ghim():
    """Lai áo cưới gấp lên một nửa vòng trước, ghim kim đầu màu, kèm hộp kim để dưới sàn.

    Bám theo đúng nếp váy trong props.ma_no_canh; đặt cùng góc quay với nó."""
    def hem(a, y, out):
        loose, t = ramp(0.95, 0.15, y), (y - 0.115) / 0.235
        fold = 1 + loose * (0.055 * math.sin(11 * a) + 0.030 * math.sin(7 * a + 1.3))
        drop = 0.018 * loose * math.sin(3 * a + 0.6)
        return ((0.330 - 0.045 * t) * fold * math.sin(a) + out * math.sin(a), y + drop,
                (0.325 - 0.050 * t) * fold * math.cos(a) + out * math.cos(a))
    reach = 1.75
    strip = lambda out: lambda u, v: hem(reach * (2 * u - 1), 0.116 + 0.040 * v, out)
    made = [dyed(slab(strip(0.0050), strip(0.0025), 60, 3).soft(75), "f3eee2")]
    for k in range(17):
        a = reach * (k / 8 - 1) * 0.97
        low, top = hem(a, 0.124, 0.0068), hem(a + 0.012, 0.166, 0.0068)
        made += [dyed(rod(low, top, 0.0011, 5), "b9bcbc"),
                 dyed(ball(0.0050, 8, 5).move(*top), ("c23a34", "e3c04a", "3f6fa0")[k % 3])]
    # chỉ lược đỏ khâu được một đoạn thì dừng, kim còn treo
    for k in range(9):
        a = -reach + 0.075 * k
        made.append(dyed(rod(hem(a, 0.148, 0.0062), hem(a + 0.040, 0.148, 0.0062), 0.0011, 4), "9c2f2a"))
    end = hem(-reach + 0.075 * 9, 0.148, 0.0068)
    hang = [end, (end[0] * 1.02, end[1] - 0.05, end[2] * 1.03), (end[0] * 1.02, end[1] - 0.095, end[2] * 1.03)]
    made += [dyed(tube(curve(hang, 4), 0.0008, 4), "9c2f2a"),
             dyed(rod(hang[-1], (hang[-1][0], hang[-1][1] - 0.035, hang[-1][2]), 0.0011, 5), "b9bcbc")]
    tin = lambda s: s.move(0.0, 0, 0.43)
    made += [dyed(tin(lathe([(0, 0), (0.036, 0), (0.036, 0.016), (0.034, 0.016), (0.034, 0.004), (0, 0.004)], 18)), "7a8b86")]
    rng = random.Random("ghim")
    for k in range(9):
        a, r = rng.uniform(0, math.tau), rng.uniform(0.004, 0.018)
        x, z, b = r * math.cos(a), r * math.sin(a), rng.uniform(0, math.pi)
        made.append(dyed(tin(rod((x - 0.013 * math.cos(b), 0.006 + 0.001 * k, z - 0.013 * math.sin(b)),
                                 (x + 0.013 * math.cos(b), 0.007 + 0.001 * k, z + 0.013 * math.sin(b)), 0.0009, 4)), "b9bcbc"))
    return gop("lai_ghim", made, rough=0.7)


# --- Hành lang ----------------------------------------------------------------------------

def dong_ho_dien_tang():
    """Bảng gỗ ba công tơ điện, cầu dao, chùm dây chạy lên trần."""
    made, rng = [], random.Random("cong_to")
    for k in range(3):
        made.append(dyed(box((-0.42, 0.42), (0.15 * k, 0.15 * k + 0.148), (0, 0.018), 0.003), ("5d4330", "664a34", "573e2c")[k]))
    for k, x in enumerate((-0.28, -0.03, 0.22)):
        made += [dyed(box((x - 0.075, x + 0.075), (0.13, 0.37), (0.018, 0.085), 0.008), "2b2d2e"),
                 dyed(disc(0.058, 0.022, 20).move(x, 0.295, 0.0851), "8f9a98"),
                 dyed(box((x - 0.040, x + 0.040), (0.296, 0.316), (0.106, 0.1082)), "e2dfd2"),
                 dyed(box((x - 0.036, x + 0.036), (0.276, 0.281), (0.106, 0.1082)), "8c2f28"),
                 dyed(box((x - 0.045, x + 0.045), (0.150, 0.195), (0.085, 0.092), 0.002), "47494a")]
        made += [dyed(box((x - 0.030 + 0.014 * n, x - 0.024 + 0.014 * n), (0.300, 0.312), (0.1080, 0.1090)), "2a2a2c")
                 for n in range(5)]
    made += [dyed(box((0.325, 0.395), (0.20, 0.33), (0.018, 0.055), 0.004), "d8d4c6"),
             dyed(box((0.345, 0.375), (0.250, 0.290), (0.055, 0.074), 0.003), "3a3b3c")]
    ends = [-0.28, -0.03, 0.22, 0.36, -0.24, 0.02, 0.27]
    for k, x in enumerate(ends):                                 # dây từ công tơ gom lại rồi lên trần
        gather = -0.05 + 0.013 * k
        z = 0.020 + 0.012 * (k % 3)
        path = [(x, 0.33 if k == 3 else 0.37, 0.040), (x + 0.01, 0.46, 0.046), (0.6 * gather + 0.4 * x, 0.56 + 0.02 * (k % 3), z + 0.01),
                (gather, 0.74, z), (gather + rng.uniform(-0.008, 0.008), 1.15, z + 0.003), (gather, 1.645, z)]
        made.append(dyed(tube(curve(path, 5), 0.0045, 6), ("1f1d1c", "2a2826", "5e2320", "23262b")[k % 4]))
    made += [dyed(box((-0.075, 0.055), (y, y + 0.018), (0, 0.052), 0.002), "8c8d8a") for y in (0.82, 1.22, 1.56)]
    return gop("bang_dien", made, wall=True, rough=0.6)


def xe_dap_dung():
    """Xe đạp mini dựng sát tường, ghi đông bẻ dọc thân cho gọn, giỏ trước có cuộn dây ràng."""
    made, paint, iron, tyre = [], "39695f", "8d8f8c", "1d1d1e"
    r = 0.235
    for x in (-0.44, 0.46):
        wheel = [(x + r * math.cos(a), r + 0.018 + r * math.sin(a), 0) for a in (math.tau * k / 28 for k in range(28))]
        rim = [(x + 0.212 * math.cos(a), r + 0.018 + 0.212 * math.sin(a), 0) for a in (math.tau * k / 28 for k in range(28))]
        made += [dyed(tube(wheel, 0.018, 7, loop=True), tyre), dyed(tube(rim, 0.008, 5, loop=True), iron),
                 dyed(rod((x, 0.253, -0.045), (x, 0.253, 0.045), 0.016, 10), iron)]
        for k in range(14):
            a = math.tau * k / 14
            made.append(dyed(rod((x, 0.253, 0.012 * (-1) ** k), (x + 0.208 * math.cos(a), 0.253 + 0.208 * math.sin(a), 0),
                                 0.0014, 4, caps=False), iron))
        guard = [(x + 0.275 * math.cos(a), 0.253 + 0.275 * math.sin(a), 0) for a in (math.radians(20 + 14 * k) for k in range(11))]
        made.append(dyed(tube(guard, 0.012, 6), paint))
    crank, seat, head = (-0.06, 0.27, 0), (-0.19, 0.66, 0), (0.33, 0.66, 0)
    made += [dyed(tube(curve([head, (0.20, 0.42, 0), crank], 6), 0.020, 10), paint), dyed(rod(crank, seat, 0.017, 10), paint),
             dyed(rod(seat, (-0.21, 0.76, 0), 0.012, 8), iron), dyed(rod((0.35, 0.60, 0), (0.30, 0.86, 0), 0.016, 10), paint)]
    for z in (-0.036, 0.036):
        made += [dyed(rod((crank[0], crank[1], z * 0.6), (-0.44, 0.253, z), 0.008, 6), paint),
                 dyed(rod((-0.155, 0.56, z * 0.4), (-0.44, 0.253, z), 0.008, 6), paint),
                 dyed(rod((0.35, 0.58, z), (0.46, 0.253, z), 0.009, 6), paint)]
    made.append(dyed(rod((0.35, 0.58, -0.040), (0.35, 0.58, 0.040), 0.012, 6), paint))
    # yên, ghi đông bẻ dọc, đùi đĩa, bàn đạp, chân chống
    made += [dyed(ball(0.10, 14, 8, 0.36).scale(1.25, 1, 0.75).move(-0.22, 0.79, 0), "2a201c"),
             dyed(tube(curve([(0.10, 0.93, 0.05), (0.22, 0.94, 0.04), (0.30, 0.88, 0), (0.40, 0.94, -0.03), (0.50, 0.95, -0.03)], 4),
                       0.010, 8), iron),
             dyed(rod((0.02, 0.927, 0.055), (0.12, 0.932, 0.049), 0.016, 8), tyre),
             dyed(rod((0.48, 0.950, -0.03), (0.57, 0.952, -0.03), 0.016, 8), tyre),
             dyed(disc(0.075, 0.008, 22).move(crank[0], crank[1], 0.030), iron),
             dyed(rod(crank[:2] + (-0.06,), crank[:2] + (0.06,), 0.010, 8), iron),
             dyed(rod((-0.06, 0.27, 0.055), (0.03, 0.16, 0.060), 0.008, 6), iron),
             dyed(box((-0.005, 0.065), (0.148, 0.166), (0.060, 0.135), 0.003), tyre),
             dyed(rod((-0.06, 0.27, -0.055), (-0.15, 0.38, -0.060), 0.008, 6), iron),
             dyed(box((-0.185, -0.115), (0.374, 0.392), (-0.135, -0.060), 0.003), tyre),
             dyed(rod((-0.40, 0.24, 0.050), (-0.30, 0.004, 0.130), 0.007, 6), iron)]
    # giỏ nan
    for k in range(5):
        y, g = 0.60 + 0.045 * k, 0.085 + 0.006 * k
        ring = [(0.50 + px, y, pz) for px, pz in rounded(g, g + 0.02, 0.03, 2)]
        made.append(dyed(tube(ring, 0.0035, 5, loop=True), iron))
    for k, (px, pz) in enumerate(rounded(0.085, 0.105, 0.03, 2)):
        made.append(dyed(rod((0.50 + px, 0.60, pz), (0.50 + px * 1.26, 0.78, pz * 1.21), 0.003, 5), iron))
    made += [dyed(box((0.42, 0.58), (0.594, 0.600), (-0.10, 0.10)), iron),
             dyed(tube([(0.50 + 0.05 * math.cos(a), 0.612, 0.06 * math.sin(a)) for a in (math.tau * k / 14 for k in range(14))],
                       0.010, 6, loop=True), "8c2f28")]
    # dây xích khoá bánh sau
    return gop("xe_dap_cu", made, rough=0.5)


def gian_treo_cay():
    """Thanh tre treo dưới trần bằng hai dây kẽm, ba lon sữa cũ trồng trầu bà rủ lá."""
    made, rng = [dyed(rod((-0.60, 0.86, 0), (0.60, 0.86, 0), 0.014, 9), "9a8450")], random.Random("trau_ba")
    made += [dyed(tube([(x, 1.10, 0), (x, 0.872, 0)], 0.002, 5), "6d6e6c") for x in (-0.48, 0.48)]
    for x, y, tin in ((-0.40, 0.44, "a9a08a"), (0.02, 0.34, "7a4b3c"), (0.41, 0.48, "6f8890")):
        made += [dyed(lathe([(0, 0), (0.066, 0), (0.066, 0.006), (0.062, 0.010), (0.062, 0.120), (0.067, 0.124), (0.067, 0.130),
                             (0.058, 0.130), (0.058, 0.112), (0, 0.112)], 18).move(x, y, 0), tin)]
        made += [dyed(tube([(x + 0.062 * math.cos(a), y + 0.126, 0.062 * math.sin(a)), (x, 0.846, 0)], 0.0015, 4), "6d6e6c")
                 for a in (math.tau * k / 3 for k in range(3))]
        for v in range(7):
            a, far = math.tau * v / 7 + rng.uniform(-0.3, 0.3), rng.uniform(0.09, 0.13)
            long = min(y - 0.02, rng.uniform(0.10, 0.42))
            c, s = math.cos(a), math.sin(a)
            vine = curve([(x + 0.03 * c, y + 0.112, 0.03 * s), (x + 0.075 * c, y + 0.150, 0.075 * s),
                          (x + far * c, y + 0.06, far * s), (x + far * c + 0.01, y - long * 0.5, far * s),
                          (x + far * c - 0.008, y - long, far * s)], 4)
            made.append(dyed(tube(vine, 0.0022, 4), "4f6a38"))
            for k in range(2, len(vine), 2):
                px, py, pz = vine[k]
                size = rng.uniform(0.024, 0.036)
                leaf = ball(size, 7, 4, 0.10).scale(1.25, 1, 0.85).move(size, 0, 0).turn("z", -rng.uniform(35, 70))
                made.append(dyed(leaf.turn("y", math.degrees(-a) + rng.uniform(-60, 60)).move(px, py, pz),
                                 rng.choice(("4c7a3a", "5a8844", "6c9048", "3f6b35"))))
    return gop("cay_treo", made, rough=0.65)


def ke_giay():
    """Kệ giày nhôm ba tầng của nhà 302: hai đôi người lớn, mấy đôi con nít. Mũi giày quay vào tường."""
    made = []
    for x in (-0.33, 0.33):
        for z in (-0.12, 0.12):
            made.append(dyed(rod((x, 0, z), (x, 0.52, z), 0.009, 8), "8f918e"))
    for y in (0.07, 0.27, 0.47):
        made += [dyed(rod((-0.33, y, z), (0.33, y, z), 0.007, 6), "9a9c99") for z in (-0.12, -0.04, 0.04, 0.12)]

    def shoe(x, y, long, body, sole, closed):
        wide = long * 0.19
        bottom = [(wide * w, long * (t - 0.5)) for w, t in ((0.75, 0), (0.85, 0.25), (1.0, 0.65), (0.8, 0.92), (0, 1.0),
                                                            (-0.8, 0.92), (-1.0, 0.65), (-0.85, 0.25), (-0.75, 0))]
        parts = [dyed(lay(bottom, 0, 0.014), sole)]
        if closed:
            parts += [dyed(ball(wide, 10, 6, 0.95).scale(0.95, 1, 1.75).move(0, 0.022, -long * 0.18), body),
                      dyed(box((-wide * 0.72, wide * 0.72), (0.0141, 0.058), (long * 0.10, long * 0.47), 0.008), body),
                      dyed(box((-wide * 0.5, wide * 0.5), (0.0582, 0.0592), (long * 0.14, long * 0.42)), "1c1a1a")]
        else:
            strap = [(-wide * 0.95, 0.010, -long * 0.02), (-wide * 0.6, 0.040, -long * 0.12), (0, 0.048, -long * 0.17),
                     (wide * 0.6, 0.040, -long * 0.12), (wide * 0.95, 0.010, -long * 0.02)]
            parts.append(dyed(tube(curve(strap, 3), 0.0085, 6), body))
        return [p.move(x, y + 0.0072, 0) for p in parts]
    rows = ((0.07, ((-0.20, 0.27, "2b2624", "1a1919", True), (0.12, 0.24, "5a3d28", "33261d", False))),
            (0.27, ((-0.22, 0.17, "c23a34", "e8e2d2", False), (-0.02, 0.18, "3f6fa0", "e8e2d2", True), (0.19, 0.23, "b0707a", "6a4048", False))),
            (0.47, ((-0.21, 0.145, "e3b53a", "e8e2d2", False), (0.02, 0.17, "e6e3da", "8a8f93", True))))
    for y, pairs in rows:
        for x, long, body, sole, closed in pairs:
            for s in (-1, 1):
                made += shoe(x + s * long * 0.24, y, long, body, sole, closed)
    return gop("giay_dep", made, rough=0.7)


def tranh_tre_con():
    """Bốn tờ tranh sáp màu dán tường ở tầm tay con nít: nhà và mặt trời, cả nhà nắm tay, con mèo, chiếc ghe."""
    made, back = [], 0.0010

    def sheet(x, y, wide, high, tilt, lines, colour="e4dcc6"):
        parts = [dyed(box((-wide / 2, wide / 2), (-high / 2, high / 2), (0, back)), colour)]
        for points, thick, tone in lines:
            parts += pen(points, thick, back, tone)
        for s in (-1, 1):
            parts.append(dyed(box((-0.018, 0.018), (-0.007, 0.007), (back, back + 0.0018)).turn("z", s * -40)
                              .move(s * wide * 0.47, high * 0.47), "c9b98a"))
        made.extend(p.turn("z", tilt).move(x, y, 0) for p in parts)

    def ring(x, y, r, n=12):
        return [(x + r * math.cos(math.tau * k / n), y + r * math.sin(math.tau * k / n)) for k in range(n + 1)]

    def person(x, foot, tall, tone):
        head = tall * 0.17
        neck, hip = foot + tall - 2 * head, foot + tall * 0.36
        return [(ring(x, foot + tall - head, head, 10), 0.005, "3a2c28"), ([(x, neck), (x, hip)], 0.014, tone),
                ([(x - 0.020, foot), (x, hip), (x + 0.020, foot)], 0.005, "3a2c28"),
                ([(x - 0.034, hip + 0.012), (x, neck - 0.012), (x + 0.034, hip + 0.012)], 0.005, tone)]
    red, blue, green, yellow = "b83a30", "3a5f9c", "4a8446", "dca72e"
    sheet(-0.36, 0.40, 0.30, 0.21, 2, [
        ([(-0.07, -0.07), (-0.07, 0.01), (0.05, 0.01), (0.05, -0.07), (-0.07, -0.07)], 0.006, blue),
        ([(-0.085, 0.01), (-0.01, 0.065), (0.065, 0.01)], 0.008, red), ([(-0.02, -0.07), (-0.02, -0.03), (0.005, -0.03), (0.005, -0.07)], 0.005, "6b4a35"),
        (ring(0.105, 0.065, 0.017), 0.007, yellow), *(([(0.105 + 0.025 * math.cos(a), 0.065 + 0.025 * math.sin(a)),
                                                      (0.105 + 0.036 * math.cos(a), 0.065 + 0.036 * math.sin(a))], 0.004, yellow)
                                                     for a in (math.tau * k / 8 for k in range(8))),
        ([(-0.135, -0.075), (0.135, -0.077)], 0.010, green)])
    sheet(0.01, 0.33, 0.29, 0.21, -3, [*person(-0.088, -0.075, 0.150, blue), *person(-0.020, -0.075, 0.135, red),
                                       *person(0.042, -0.075, 0.085, green), *person(0.098, -0.075, 0.070, yellow),
                                       ([(-0.13, -0.082), (0.13, -0.080)], 0.006, green)], "ded8cc")
    sheet(0.36, 0.42, 0.21, 0.28, 3, [
        (ring(0, 0.035, 0.040), 0.007, "4b4038"), ([(-0.036, 0.060), (-0.030, 0.098), (-0.010, 0.074)], 0.006, "4b4038"),
        ([(0.036, 0.060), (0.030, 0.098), (0.010, 0.074)], 0.006, "4b4038"), (ring(0, -0.055, 0.050), 0.007, "4b4038"),
        ([(0.050, -0.070), (0.080, -0.055), (0.078, -0.015)], 0.006, "4b4038"), ([(-0.066, 0.030), (-0.022, 0.025)], 0.003, "4b4038"),
        ([(0.066, 0.030), (0.022, 0.025)], 0.003, "4b4038"), ([(-0.017, 0.045), (-0.013, 0.045)], 0.007, green),
        ([(0.013, 0.045), (0.017, 0.045)], 0.007, green)])
    sheet(-0.30, 0.115, 0.29, 0.20, -4, [
        ([(-0.09, -0.015), (-0.055, -0.045), (0.055, -0.045), (0.09, -0.015), (-0.09, -0.015)], 0.008, "7a4a2a"),
        ([(0, -0.015), (0, 0.070), (0.050, 0.010), (0, 0.010)], 0.006, red),
        ([(-0.125, -0.060), (-0.09, -0.052), (-0.055, -0.062), (-0.02, -0.053), (0.015, -0.062), (0.05, -0.053), (0.085, -0.062),
          (0.125, -0.054)], 0.007, blue)], "e2dccb")
    # nét sáp vẽ lạc ra tường, cạnh tờ con mèo
    for points, tone in (([(0.17, 0.10), (0.24, 0.16), (0.30, 0.09), (0.37, 0.17), (0.44, 0.11)], blue),
                         ([(0.20, 0.05), (0.30, 0.03), (0.41, 0.06)], red)):
        made += pen(points, 0.006, 0.0, tone)
    return gop("tranh_sap", made, wall=True, rough=0.95)


def co_tuong():
    """Ván cờ tướng bỏ dở, hai ly trà: một ly cạn, một ly còn đầy."""
    made = [dyed(box((-0.18, 0.18), (0, 0.014), (-0.20, 0.20), 0.002), "b48a55")]
    ink, step = "4a2f1c", 0.036
    for i in range(9):
        x = step * (i - 4)
        for z0, z1 in (((-4.5, 4.5),) if i in (0, 8) else ((-4.5, -0.5), (0.5, 4.5))):
            made.append(dyed(box((x - 0.0008, x + 0.0008), (0.0141, 0.0148), (z0 * step, z1 * step)), ink))
    made += [dyed(box((-4 * step, 4 * step), (0.0141, 0.0151), (step * (k - 4.5) - 0.0008, step * (k - 4.5) + 0.0008)), ink)
             for k in range(10)]
    red = ((4, 9), (3, 9), (5, 8), (2, 9), (4, 6), (0, 5), (7, 7), (6, 4), (8, 6))
    black = ((4, 0), (3, 0), (4, 1), (6, 0), (4, 3), (1, 2), (0, 3), (8, 3), (2, 5))

    def piece(x, y, z, tone):
        return [dyed(lathe([(0, 0), (0.0135, 0), (0.0150, 0.004), (0.0135, 0.009), (0, 0.009)], 16).move(x, y, z), "d9bf8c"),
                dyed(lathe([(0.0088, 0.0091), (0.0108, 0.0091), (0.0108, 0.0098), (0.0088, 0.0098), (0.0088, 0.0091)], 16)
                     .move(x, y, z), tone),
                dyed(box((-0.0052, 0.0052), (0.0091, 0.0099), (-0.0010, 0.0010)).move(x, y, z), tone),
                dyed(box((-0.0010, 0.0010), (0.0091, 0.0103), (-0.0055, 0.0055)).move(x, y, z), tone)]
    for tone, spots in (("a3261f", red), ("23262b", black)):
        for i, j in spots:
            made += piece(step * (i - 4), 0.0152, step * (j - 4.5), tone)
    for k, (x, z, tone) in enumerate(((0.215, 0.10, "23262b"), (0.222, 0.06, "23262b"), (0.213, 0.018, "23262b"),
                                      (-0.215, -0.09, "a3261f"), (-0.220, -0.05, "a3261f"))):       # quân đã ăn
        made += piece(x, 0, z, tone)
    for x, z, tea in ((-0.245, 0.10, 0.012), (0.245, -0.10, 0.066)):
        made += [dyed(lathe([(0, 0), (0.024, 0), (0.029, 0.080), (0.0265, 0.080), (0.022, 0.006), (0, 0.006)], 16).move(x, 0, z), "a7b3ae"),
                 dyed(lathe([(0, 0.0065), (0.0218, 0.0065), (0.0218 + 0.004 * tea / 0.074, tea), (0, tea)], 16).move(x, 0, z), "6b3d18")]
    return gop("van_co", made, rough=0.6)


ALL = {f.__name__: f for f in (
    gia_rua_mat, lich_ngay_17, nua_giuong_trong, ao_cat_do, thiep_cuoi, gau_ghim, dong_ho_dien_tang, xe_dap_dung, gian_treo_cay,
    ke_giay, tranh_tre_con, co_tuong)}

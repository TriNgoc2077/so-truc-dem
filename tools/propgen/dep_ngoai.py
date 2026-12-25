"""Đồ trang trí thêm cho sân thượng và hẻm (mốc 4).

Mỗi món gộp cả cụm vào một lưới, một vật liệu, màu nằm ở đỉnh: một lượt vẽ. Lá và hoa là miếng dẹt kín,
nên không cần vật liệu hai mặt.
"""
import math
import random

from .alley import aged, dyed
from .mesh import Material, Mesh, Shape, box, curve, lathe, rod, tube
from .street import slab

DO = Material("do_ngoai_troi", "ffffff", 0.72)
LA_XANH = ("4f7a3a", "3f6a34", "6a8a44", "35582f")
LA_KHO = ("7a5a30", "8c6a34", "5f4526", "6d6a34")
HOA_GIAY = ("b03a72", "c4508a", "9a2f63")


def gather(shapes, wall=False):
    """Gộp vào một phần, dời gốc về giữa đáy; `wall`: lưng ở z = 0."""
    points = [c[0] for s in shapes for c in s.corners]
    low, high = ([f(p[k] for p in points) for k in range(3)] for f in (min, max))
    out, back = Mesh(), low[2] if wall else (low[2] + high[2]) / 2
    out.add("than", DO, *(s.move(-(low[0] + high[0]) / 2, -low[1], -back) for s in shapes))
    return out


def leaf(at, way, long, wide, colour, dark=1.0, thick=0.0025):
    """Lá dẹt kín hình thoi mọc từ `at`; `way`: (góc quanh Y, góc ngóc lên), độ."""
    rim = [(0, 0, 0), (wide / 2, 0, long * 0.42), (0, 0, long), (-wide / 2, 0, long * 0.42)]
    made = Shape(crease=80)
    for k in range(4):
        a, b = rim[k], rim[(k + 1) % 4]
        made.tri(a, b, (0, -thick, long * 0.42))
        made.tri(b, a, (0, thick, long * 0.42))
    return dyed(made.turn("x", -way[1]).turn("y", way[0]).move(*at), colour, dark)


def bush(rng, at, count, reach, long, wide, colours, up=(15, 80)):
    """Khóm lá toả từ một gốc."""
    made = []
    for _ in range(count):
        turn, tilt, far = rng.uniform(0, 360), rng.uniform(*up), rng.uniform(0, reach)
        foot = (at[0] + far * math.sin(math.radians(turn)), at[1] + rng.uniform(0, reach * 0.6),
                at[2] + far * math.cos(math.radians(turn)))
        made.append(leaf(foot, (turn, tilt), long * rng.uniform(0.7, 1.15), wide * rng.uniform(0.8, 1.2),
                         rng.choice(colours), rng.uniform(0.6, 1)))
    return made


def tub(x, z, r, high, colour, seed, y=0.0):
    """Chậu, thùng sơn tròn đựng đất."""
    side = [(0, 0), (r * 0.80, 0), (r, high), (r - 0.012, high), (r - 0.018, high - 0.03), (0, high - 0.025)]
    return [aged(lathe(side[:5], 16).move(x, y, z), colour, seed), dyed(lathe(side[4:], 16).move(x, y, z), "34261b")]


# --- Sân thượng ---------------------------------------------------------------------------

def vuon_thung_xop():
    """Vườn rau trong thùng xốp kê gạch, giàn tre cho dây mướp, thùng tưới."""
    rng, made = random.Random("vuon"), []
    for n, (x, wide) in enumerate(((-0.92, 0.62), (-0.22, 0.62), (0.48, 0.58))):
        h, y0, y1, t = wide / 2, 0.085, 0.36, 0.032
        foam = ("cfcabb", "c2bdae", "d2ccba")[n]
        for bx in (-h + 0.10, h - 0.10):                             # kê hai viên gạch
            made.append(dyed(box((x + bx - 0.05, x + bx + 0.05), (0, y0), (-0.10, 0.10), 0.004), "8a4a34", rng.uniform(0.7, 1)))
        grime = lambda p: 0.55 + 0.45 * min(1, max(0, (p[1] - 0.08) / 0.2)) * (0.85 + 0.15 * math.sin(23 * p[0]))
        for bx, by, bz in (((-h, h), (y0, y0 + t), (-0.2, 0.2)), ((-h, h), (y0 + t, y1), (0.2 - t, 0.2)),
                           ((-h, h), (y0 + t, y1), (-0.2, -0.2 + t)), ((-h, -h + t), (y0 + t, y1), (-0.2 + t, 0.2 - t)),
                           ((h - t, h), (y0 + t, y1), (-0.2 + t, 0.2 - t))):
            piece = dyed(box((x + bx[0], x + bx[1]), by, bz), foam)
            tint = piece.corners[0][2]
            made.append(piece.paint(lambda p, c=tint: tuple(v * grime(p) for v in c)))
        made.append(dyed(box((x - h + t, x + h - t), (y0 + t, 0.325), (-0.2 + t, 0.2 - t)), "34261b"))
        for k in range(8 if n else 5):                               # hành, húng, rau muống
            at = (x - h + 0.09 + (wide - 0.18) * (k % 4 + 0.5) / 4, 0.325, -0.08 + 0.16 * (k // 4))
            if n == 1:
                made += bush(rng, at, 9, 0.02, 0.26, 0.012, ("6f9a4a", "5c8a40"), (62, 88))
            else:
                made += bush(rng, at, 16, 0.07, 0.10, 0.052, LA_XANH)
    # giàn tre và dây mướp ở thùng đầu
    for x in (-1.16, -0.92, -0.68):
        made.append(dyed(rod((x, 0.30, -0.12), (x + 0.02, 1.36, -0.15), 0.008, 6), "9a8250"))
    for y in (0.72, 1.02, 1.28):
        made.append(dyed(rod((-1.22, y, -0.155), (-0.62, y + 0.02, -0.16), 0.006, 5), "8a7444"))
    for k in range(3):
        path = curve([(-1.10 + 0.2 * k, 0.33, -0.10), (-1.16 + 0.2 * k, 0.68, -0.125), (-1.02 + 0.2 * k, 1.0, -0.13),
                      (-1.10 + 0.22 * k, 1.34, -0.14)], 5)
        made.append(dyed(tube(path, 0.0035, 5), "55713a"))
        for p in path[2:]:
            made += bush(rng, p, 4, 0.03, 0.11, 0.095, LA_XANH, (-35, 50))
    made += tub(0.98, 0.02, 0.135, 0.29, "5d7c8c", "thung1")
    made += bush(rng, (0.98, 0.26, 0.02), 34, 0.07, 0.24, 0.045, LA_XANH, (35, 85))
    made += tub(1.27, -0.05, 0.105, 0.21, "9a4a38", "thung2")
    made += bush(rng, (1.27, 0.18, -0.05), 26, 0.05, 0.12, 0.05, ("7a8a3a", "93903f", "5d7a38"))
    return gather(made)


def chuong_bo_cau():
    """Chuồng bồ câu bỏ không: gỗ ván trên bốn chân, mái tôn dốc, cửa lưới mở hé, vài cọng rơm."""
    made, rng = [], random.Random("bo_cau")
    old = lambda s, c="7c6a50", k=1.0: dyed(s, c, k * rng.uniform(0.62, 0.95))
    wide, deep, y0, y1 = 0.54, 0.24, 0.62, 1.34
    for x in (-wide, wide):
        for z in (-deep, deep):
            made.append(old(box((x - 0.022, x + 0.022), (0, y1 + (0.10 if z > 0 else 0)), (z - 0.022, z + 0.022), 0.003)))
    for k in range(5):                                               # sàn ván
        z = -deep + 0.022 + k * 0.0872
        made.append(old(box((-wide + 0.024, wide - 0.024), (y0, y0 + 0.018), (z, z + 0.082))))
    for k in range(6):                                               # vách sau và hai hông
        y = y0 + 0.022 + k * 0.118
        made.append(old(box((-wide + 0.024, wide - 0.024), (y, y + 0.112), (-deep - 0.012, -deep + 0.004))))
        for x in (-1, 1):
            made.append(old(box(tuple(sorted((x * (wide - 0.012), x * (wide + 0.004)))), (y, y + 0.112), (-deep + 0.024, deep - 0.024))))
    for y in (y0 - 0.03, 0.985, y1 + 0.02):                          # khung trước, hai tầng ô
        made.append(old(box((-wide + 0.024, wide - 0.024), (y, y + 0.03), (deep - 0.014, deep + 0.014), 0.002)))
    made.append(old(box((-0.015, 0.015), (y0 + 0.022, y1 + 0.018), (-deep + 0.01, deep - 0.016))))
    made.append(old(box((-wide + 0.03, wide - 0.03), (0.985, 0.998), (-deep + 0.02, deep - 0.02))))
    wire = lambda a, b: dyed(rod(a, b, 0.0022, 4), "8d8f8a", 0.8)
    for x0, x1, y, top in ((-0.51, -0.02, 0.655, 0.982), (0.02, 0.51, 1.02, 1.355), (0.02, 0.51, 0.655, 0.982)):
        made += [wire((x0 + (x1 - x0) * k / 9, y, deep), (x0 + (x1 - x0) * k / 9, top, deep)) for k in range(1, 9)]
    # cửa ô trên bên trái mở ra ngoài, bản lề ở mép trái
    door = [box((0, 0.47), (0, 0.022), (-0.008, 0.008)), box((0, 0.47), (0.305, 0.327), (-0.008, 0.008)),
            box((0, 0.022), (0.023, 0.304), (-0.008, 0.008)), box((0.448, 0.47), (0.023, 0.304), (-0.008, 0.008))]
    door = [old(s, "8a7a5c") for s in door] + [wire((0.022 + 0.0533 * k, 0.02, 0), (0.022 + 0.0533 * k, 0.307, 0)) for k in range(1, 8)]
    made += [s.turn("y", -62).move(-0.51, 1.022, deep + 0.028) for s in door]
    made += [leaf((rng.uniform(-0.45, 0.45), rng.choice((y0 + 0.024, 1.004)), rng.uniform(-0.12, 0.10)), (rng.uniform(0, 360), 4),
                  rng.uniform(0.08, 0.15), 0.006, "b59a58", rng.uniform(0.6, 1)) for _ in range(60)]
    # mái tôn dốc ra sau, một viên gạch chặn
    top = lambda lift: (lambda u, v: (-0.64 + 1.28 * u, 1.475 - 0.115 * v + 0.012 * math.cos(math.tau * 13 * u) + lift, 0.36 - 0.70 * v))
    made.append(aged(slab(top(0.004), top(-0.004), 52, 2).soft(60), "8a9690", "mai_bo_cau"))
    made.append(dyed(box((-0.10, 0.10), (0, 0.06), (-0.05, 0.05), 0.004).turn("x", -9.3).move(0.30, 1.434, -0.02), "8a4a34", 0.8))
    return gather(made)


def ton_gach():
    """Hai tấm tôn cũ dựng nghiêng, chồng gạch thẻ, xô vữa khô."""
    made, rng = [], random.Random("ton_gach")
    for k, (x, wide, high, lean, colour) in enumerate(((-0.14, 0.86, 0.98, 15, "8b8f88"), (0.20, 0.80, 0.80, 21, "6f8a86"))):
        at = lambda lift, wide=wide, high=high: (lambda u, v: (wide * (u - 0.5), high * v, 0.012 * math.cos(math.tau * 9 * u) + lift))
        sheet = slab(at(0.003), at(-0.003), 36, 3).soft(60).turn("x", -lean)
        low = min(c[0][1] for c in sheet.corners)
        made.append(aged(sheet, colour, f"ton{k}", 0.05).move(x, -low, -0.10 + 0.17 * k))
    for row in range(4):                                             # chồng gạch, hàng trên vơi dần
        for k in range(4 - row // 2):
            x, z = 0.36 + 0.052 * row / 2, 0.40
            brick = box((-0.09, 0.09), (0, 0.055), (-0.04, 0.04), 0.004).turn("y", rng.uniform(-5, 5))
            made.append(dyed(brick.move(x - 0.2 * (k % 2), 0.0565 * row, z + 0.09 * (k // 2)), rng.choice(("8f4c35", "7c4330", "9b5a40")),
                             rng.uniform(0.65, 1)))
    made += tub(-0.34, 0.40, 0.13, 0.25, "3f4a4c", "xo_vua")
    return gather(made)


# --- Trên mái mấy căn nhà phố ---------------------------------------------------------------

def aerial(x, z, high, turn, seed):
    """Ăng-ten xương cá, cột sắt."""
    parts = [rod((0, 0, 0), (0, high, 0), 0.020, 6), rod((0, high - 0.1, -0.7), (0, high - 0.1, 0.7), 0.012, 5)]
    parts += [rod((-0.52 + 0.03 * k, high - 0.1, -0.62 + 0.24 * k), (0.52 - 0.03 * k, high - 0.1, -0.62 + 0.24 * k), 0.008, 4)
              for k in range(6)]
    return [aged(p.turn("y", turn).move(x, 0, z), "8a8d8b", f"{seed}{k}", -9) for k, p in enumerate(parts)]


def sag(a, b, drop, radius=0.007):
    return dyed(tube([tuple(p + (q - p) * k / 10 - (4 * drop * k / 10 * (1 - k / 10) if n == 1 else 0) for n, (p, q) in enumerate(zip(a, b)))
                      for k in range(11)], radius, 4), "1d1c1b")


def mai_nha_ang_ten():
    """Mái bằng một căn: cụm ăng-ten nối dây chùng, bể nước xây, chậu kiểng dọc gờ mái (+Z là phía hẻm)."""
    rng, made = random.Random("mai1"), []
    made += aerial(-1.35, 0.95, 2.75, 25, "a") + aerial(-0.35, 1.25, 3.45, -15, "b") + aerial(1.25, 0.75, 2.35, 70, "c")
    made += [sag((-1.35, 2.5, 0.95), (-0.35, 3.0, 1.25), 0.45), sag((-0.35, 2.7, 1.25), (1.25, 2.1, 0.75), 0.55),
             sag((1.25, 1.9, 0.75), (1.45, 1.16, -0.75), 0.2)]
    made.append(aged(box((0.45, 1.75), (0, 1.12), (-1.5, -0.5), 0.02), "8f8a7c", "be_nuoc", 0.1))
    made.append(aged(box((0.40, 1.80), (1.121, 1.19), (-1.55, -0.45), 0.01), "77736a", "nap_be"))
    for k, x in enumerate((-1.7, 0.55, 1.75)):
        made += tub(x, 1.45, 0.17, 0.30, ("9a4a38", "7a7a70", "5d7c8c")[k], f"mai{k}")
        made += bush(rng, (x, 0.27, 1.45), 46, 0.16, 0.42, 0.075, LA_XANH, (20, 85))
    return gather(made)


def mai_nha_ton():
    """Mái một căn: chòi tôn nhỏ, thùng phuy, sào phơi trống, một cột ăng-ten."""
    made = []
    for k in range(9):                                               # chòi ván
        x = -1.75 + 0.182 * k
        made.append(aged(box((x, x + 0.176), (0, 1.62), (-0.03, 0.0)), ("6d7a78", "77705e", "5f6e74")[k % 3], f"choi{k}", 0.1))
    for x in (-1.72, -0.15):
        made.append(aged(box((x, x + 0.03), (0, 1.60), (-1.45, -0.032)), "6a6254", f"hong{x}", 0.1))
    top = lambda lift: (lambda u, v: (-1.92 + 1.96 * u, 1.70 + 0.30 * v + 0.022 * math.cos(math.tau * 14 * u) + lift, 0.22 - 1.86 * v))
    made.append(aged(slab(top(0.006), top(-0.006), 56, 2).soft(60), "93806a", "mai_choi"))
    for x in (-1.2, -0.5):
        made.append(dyed(box((x - 0.10, x + 0.10), (0, 0.06), (-0.05, 0.05)).turn("x", 9.2).move(0, 1.80, -0.25), "8a4a34"))
    for k, (x, z, colour) in enumerate(((0.55, -1.0, "3f6a86"), (1.18, -1.15, "7d4a34"))):
        y = 0.88
        made.append(aged(lathe([(0, 0), (0.28, 0), (0.28, 0.28), (0.292, 0.29), (0.28, 0.30), (0.28, 0.58), (0.292, 0.59), (0.28, 0.60),
                                (0.28, y), (0.26, y), (0.26, y - 0.02), (0, y - 0.02)], 18).move(x, 0, z), colour, f"phuy{k}", 0.1))
    for x in (0.25, 1.75):
        made.append(dyed(rod((x, 0, 0.75), (x, 1.75, 0.75), 0.018, 6), "7a6a48"))
    made.append(dyed(rod((0.1, 1.72, 0.785), (1.9, 1.72, 0.785), 0.014, 6), "8a7850"))
    made += aerial(-0.1, 0.85, 2.9, 40, "d")
    return gather(made)


# --- Hẻm ------------------------------------------------------------------------------------

NET = {  # nét của chữ in trong ô 0,6 x 1; mỗi nét là một đường gấp khúc
    "A": (((0, 0), (0.3, 1), (0.6, 0)), ((0.12, 0.38), (0.48, 0.38))),
    "B": (((0, 0), (0, 1), (0.42, 1), (0.52, 0.88), (0.52, 0.64), (0.42, 0.52), (0, 0.52)), ((0.42, 0.52), (0.58, 0.4), (0.58, 0.12), (0.44, 0), (0, 0))),
    "C": (((0.58, 0.84), (0.42, 1), (0.16, 1), (0, 0.82), (0, 0.18), (0.16, 0), (0.42, 0), (0.58, 0.16)),),
    "D": (((0, 0), (0, 1), (0.36, 1), (0.58, 0.78), (0.58, 0.22), (0.36, 0), (0, 0)),),
    "E": (((0.55, 1), (0, 1), (0, 0), (0.55, 0)), ((0, 0.52), (0.44, 0.52))),
    "G": (((0.58, 0.84), (0.42, 1), (0.16, 1), (0, 0.82), (0, 0.18), (0.16, 0), (0.42, 0), (0.58, 0.16), (0.58, 0.46), (0.34, 0.46)),),
    "H": (((0, 0), (0, 1)), ((0.58, 0), (0.58, 1)), ((0, 0.5), (0.58, 0.5))),
    "K": (((0, 0), (0, 1)), ((0.56, 1), (0, 0.42)), ((0.17, 0.58), (0.58, 0))),
    "M": (((0, 0), (0, 1), (0.32, 0.4), (0.64, 1), (0.64, 0)),),
    "N": (((0, 0), (0, 1), (0.58, 0), (0.58, 1)),),
    "O": (((0.16, 0), (0, 0.18), (0, 0.82), (0.16, 1), (0.42, 1), (0.58, 0.82), (0.58, 0.18), (0.42, 0), (0.16, 0)),),
    "R": (((0, 0), (0, 1), (0.42, 1), (0.56, 0.86), (0.56, 0.62), (0.42, 0.48), (0, 0.48)), ((0.26, 0.48), (0.58, 0))),
    "T": (((0, 1), (0.6, 1)), ((0.3, 1), (0.3, 0))),
    "^": (((0.12, 1.14), (0.3, 1.30), (0.48, 1.14)),), "(": (((0.12, 1.30), (0.2, 1.16), (0.4, 1.16), (0.48, 1.30)),),
    "'": (((0.34, 1.36), (0.48, 1.56)),), "?": (((0.24, 1.40), (0.36, 1.46), (0.32, 1.32)),), ".": (((0.26, -0.20), (0.34, -0.20)),),
}
DAU = {"Ắ": "A('", "Ê": "E^", "Ô": "O^", "Ấ": "A^'", "Đ": "D", "Ổ": "O^?", "Á": "A'"}


def sprayed(text, high, x, y, colour, seed, pen=0.115):
    """Chữ sơn thẳng lên tường ở z = 0, canh giữa quanh x; nét đậm nhạt theo tay phun."""
    rng, made, at, lay = random.Random(seed), [], 0.0, 0
    for letter in text:
        for sign in DAU.get(letter, letter if letter != " " else ""):
            strokes = NET[sign] + ((((-0.14, 0.52), (0.24, 0.52)),) if letter == "Đ" and sign == "D" else ())
            for stroke in strokes:
                for (a, b), (c, d) in zip(stroke, stroke[1:]):
                    lay += 1
                    long, w = math.hypot(c - a, d - b) * high, pen * high / 2
                    piece = box((-w * 0.8, long + w * 0.8), (-w, w), (0, 0.0012 + 0.00015 * (lay % 5)))
                    piece.turn("z", math.degrees(math.atan2(d - b, c - a))).move((at + a) * high, y + b * high, 0)
                    made.append(dyed(piece, colour, rng.uniform(0.7, 1)))
        at += 0.62 if letter == " " else 0.84
    return [s.move(x - (at - 0.24) * high / 2, 0, 0) for s in made]


def tuong_quang_cao():
    """Mảng tường phòng bảo vệ: chữ sơn quảng cáo đã bạc, và trang thờ ông Thiên nhỏ, nhang đã tàn."""
    made = sprayed("KHOAN CẮT", 0.135, -0.42, 1.52, "27406b", "kc") + sprayed("BÊ TÔNG", 0.135, -0.42, 1.22, "27406b", "bt")
    made += sprayed("CẤM ĐỔ RÁC", 0.085, -0.42, 0.86, "7d2a22", "cd")
    # trang thờ: hộp gỗ đỏ sẫm trên hai ke sắt
    x, red = 0.70, "7c2a20"
    made += [dyed(box((x - 0.19, x + 0.19), (1.30, 1.322), (0, 0.22), 0.002), red, 0.8),
             dyed(box((x - 0.17, x + 0.17), (1.323, 1.62), (0, 0.012)), "a5482e", 0.8)]
    for s in (-1, 1):
        made.append(dyed(box(tuple(sorted((x + s * 0.155, x + s * 0.17))), (1.323, 1.62), (0.013, 0.17)), red, 0.9))
        made.append(dyed(rod((x + s * 0.12, 1.12, 0.006), (x + s * 0.12, 1.296, 0.19), 0.006, 5), "2a2b2c"))
        roof = box((0, 0.225), (0, 0.016), (0, 0.23), 0.002).turn("z", -24)
        made.append(dyed(roof if s > 0 else roof.scale(-1, 1, 1), red).move(x, 1.712, 0))
    made.append(dyed(box((x - 0.10, x + 0.10), (1.40, 1.56), (0.0125, 0.016)), "c79a3e", 0.8))       # giấy đỏ viền vàng
    made.append(dyed(box((x - 0.085, x + 0.085), (1.415, 1.545), (0.0165, 0.019)), "8e2018"))
    bowl = [(0, 0), (0.028, 0), (0.042, 0.03), (0.044, 0.05), (0.036, 0.05), (0, 0.044)]
    made.append(dyed(lathe(bowl, 14).move(x, 1.3235, 0.11), "c9c4b4"))
    for k in range(5):
        a = k * 1.3
        made.append(dyed(rod((x + 0.012 * math.sin(a), 1.36, 0.11 + 0.012 * math.cos(a)),
                             (x + 0.034 * math.sin(a), 1.42 + 0.012 * (k % 3), 0.11 + 0.02 * math.cos(a)), 0.0014, 4), "8c3a30"))
    for s in (-1, 1):                                                 # ly nước, bông vạn thọ khô
        made.append(dyed(lathe([(0, 0), (0.016, 0), (0.02, 0.045), (0, 0.045)], 10).move(x + s * 0.095, 1.3235, 0.13), "a9b0a8"))
    rng = random.Random("van_tho")
    made += bush(rng, (x + 0.095, 1.37, 0.13), 26, 0.016, 0.03, 0.016, ("b8791c", "a8661a"), (0, 85))
    return gather(made, wall=True)


def hoa_giay():
    """Giàn bông giấy leo bám tường từ một chậu xi măng, cành rủ, lá và bông chen nhau."""
    rng, made = random.Random("hoa_giay"), []
    made += tub(-0.62, 0.21, 0.19, 0.36, "85827a", "chau_giay")
    trunk = [(-0.62, 0.32, 0.20), (-0.58, 0.75, 0.13), (-0.42, 1.25, 0.07), (-0.20, 1.72, 0.08), (0.15, 2.02, 0.10)]
    made.append(dyed(tube(curve(trunk, 5), [0.024 - 0.0008 * k for k in range(21)], 7), "5a4a38"))
    limbs = [trunk[2:] + [(0.62, 2.12, 0.14), (1.10, 1.98, 0.20)], [trunk[3], (-0.62, 2.02, 0.12), (-1.05, 1.92, 0.20)],
             [trunk[3], (0.06, 1.62, 0.17), (0.18, 1.28, 0.22)], [trunk[4], (0.52, 1.86, 0.20), (0.72, 1.48, 0.25)],
             [(-0.62, 2.02, 0.12), (-0.90, 1.72, 0.20), (-1.0, 1.42, 0.22)], [(0.62, 2.12, 0.14), (1.02, 1.80, 0.24), (1.14, 1.52, 0.25)]]
    for limb in limbs:
        path = curve(limb, 6)
        made.append(dyed(tube(path, 0.007, 5), "5d5238"))
        for p in path[2:]:
            spot = (p[0], p[1], max(p[2], 0.13))
            made += bush(rng, spot, 13, 0.085, 0.075, 0.05, LA_XANH, (-50, 60))
            if rng.random() < 0.72:
                made += bush(rng, (spot[0], spot[1] + 0.02, spot[2] + 0.03), 9, 0.055, 0.05, 0.042, HOA_GIAY, (-40, 70))
    for s in made:                                                    # không lá nào xuyên tường
        s.warp(lambda p: (p[0], p[1], p[2] if p[2] > 0.02 else 0.02 + (p[2] - 0.02) * 0.05))
    for _ in range(26):                                               # bông rụng dưới chân
        made.append(leaf((rng.uniform(-1.0, 1.0), 0.004, rng.uniform(0.08, 0.38)), (rng.uniform(0, 360), 0), 0.045, 0.035,
                         rng.choice(HOA_GIAY), rng.uniform(0.5, 0.8)))
    return gather(made, wall=True)


def chong_ghe():
    """Chồng ghế đẩu nhựa, trên cùng úp cái thau."""
    made = []
    for k in range(5):
        y, colour = 0.078 * k, ("a5231d", "a5231d", "2f5f8c", "a5231d", "8f1f1a")[k]
        turn = (0, 3, -4, 2, 6)[k]
        parts = [box((-0.135, 0.135), (0.42, 0.45), (-0.135, 0.135), 0.012), box((-0.142, 0.142), (0.375, 0.419), (0.128, 0.140)),
                 box((-0.142, 0.142), (0.375, 0.419), (-0.140, -0.128)), box((0.128, 0.140), (0.375, 0.419), (-0.127, 0.127)),
                 box((-0.140, -0.128), (0.375, 0.419), (-0.127, 0.127))]
        for a in (-1, 1):
            for b in (-1, 1):
                leg = box((-0.022, 0.022), (0, 0.374), (-0.022, 0.022), 0.005)
                parts.append(leg.warp(lambda p, a=a, b=b: (p[0] + a * (0.158 - 0.042 * p[1] / 0.374), p[1], p[2] + b * (0.158 - 0.042 * p[1] / 0.374))))
        made += [dyed(p.turn("y", turn).move(0, y, 0), colour, 0.9) for p in parts]
    basin = [(0, 0.085), (0.11, 0.085), (0.165, 0.004), (0.18, 0), (0.18, 0.008), (0.172, 0.012), (0.118, 0.093), (0, 0.093)]
    made.append(dyed(lathe(basin[::-1], 20).flip().move(0, 0.078 * 4 + 0.451, 0), "8d9a98"))
    return gather(made)


def la_rung():
    """Lá khô dạt vào chân tường quanh một nắp cống gang; dẹt sát đất."""
    rng, made = random.Random("la_rung"), []
    made.append(dyed(box((-0.24, 0.24), (0, 0.003), (-0.13, 0.13)), "0f0f0f"))
    made += [dyed(box((-0.24 + 0.053 * k, -0.216 + 0.053 * k), (0.0032, 0.0075), (-0.13, 0.13)), "4a4640", rng.uniform(0.7, 1)) for k in range(10)]
    for k in range(210):
        x = max(-1.7, min(1.7, rng.gauss(0, 0.75)))
        z = 0.16 - abs(rng.gauss(0, 0.13))
        lift = 0.0095 if abs(x) < 0.28 else 0.002 + 0.0008 * (k % 5)
        if abs(x) < 0.30 and rng.random() < 0.55:
            continue
        made.append(leaf((x, lift, z), (rng.uniform(0, 360), 0), rng.uniform(0.05, 0.10), rng.uniform(0.022, 0.045),
                         rng.choice(LA_KHO), rng.uniform(0.55, 1), 0.0012))
    return gather(made)


ALL = {f.__name__: f for f in (vuon_thung_xop, chuong_bo_cau, ton_gach, mai_nha_ang_ten, mai_nha_ton,
                               tuong_quang_cao, hoa_giay, chong_ghe, la_rung)}

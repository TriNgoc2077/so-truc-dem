"""Thành phố quanh khu nhà: một lưới không ánh sáng, không va chạm, không bake.

Bốn lớp xa gần, mỗi lớp một dải cửa sổ và một tông tường: gần thì tối và nét, xa thì nhạt dần vào
quầng sáng chân trời. Độ xa vì thế nằm sẵn trong màu, vật liệu tắt sương (assets/materials/thanh_pho.tres).
Không công trình nào phỏng theo công trình có thật.
"""
import math
import random

from ..levelgen.layout import ALLEY_BACK
from ..propgen.mesh import Material, Mesh, Shape
from . import pictures
from .pictures import DIM, DIM_LEVEL, DOWNTOWN, SIGN_HIGH, SIGN_ROW, SIGNS, SIZE, STRIPS, WHITE, glow_at

NAME = "thanh_pho"
STONE = Material("thanh_pho")
# Chỗ của khu nhà và dãy nhà hai bên hẻm: thành phố chừa ra. (x0, x1, z0, z1)
KEEP = ((-19.5, 14.0, -16.0, 11.0), (-11.5, 11.5, 6.0, ALLEY_BACK + 1.5))
GROUND = -0.35
ROAD, POOL = (0.016, 0.0095, 0.0073), (0.15, 0.072, 0.028)      # mặt đường tối, và ngay dưới đèn
FLOOR = 3.3                         # một hàng cửa sổ cao chừng này
LAMP, RED = (1.0, 0.55, 0.22), (1.0, 0.05, 0.03)
FAR = 330.0                         # không gì đứng xa hơn
STREET = {"gan": (2.0, 1.30, 0.85), "giua": (2.0, 1.25, 0.80), "xa": (2.0, 1.35, 0.95), "rat_xa": (1.9, 1.35, 1.0)}


def tone(layer):
    """Màu tường của lớp nhà lúc nhìn thấy, để các khối trơn cùng tông."""
    return tuple(0.5 * c for c in pictures.WALL[layer])


def bearing(x, z):
    return math.degrees(math.atan2(x, z)) % 360


def toward(x, z, angle):
    """Độ lệch (0..180) giữa hướng của (x, z) và `angle`."""
    return abs((bearing(x, z) - angle + 180) % 360 - 180)


class City:
    def __init__(self):
        self.shape = Shape(crease=1)
        self.rng = random.Random("thanh_pho")
        self.taken = []                                 # (x, z, bán kính) các nhà đã đặt
        self.pools = []                                 # (x, z, bán kính) các vũng sáng trên mặt đường

    # --- Mảnh cơ bản ---

    def quad(self, spots, uv, tints):
        """Bốn góc ngược chiều kim đồng hồ nhìn từ ngoài; `tints` một màu hoặc bốn."""
        if isinstance(tints[0], (int, float)):
            tints = (tints,) * 4
        for k in (0, 1, 2, 0, 2, 3):
            self.shape.corners.append((spots[k], uv[k], tuple(min(1.0, c) for c in tints[k])))

    def flat(self, spots, tint):
        """Tam giác hay tứ giác một màu; `tint` là màu tuyến tính thật, một hoặc mỗi góc một màu."""
        if isinstance(tint[0], (int, float)):
            tint = (tint,) * len(spots)
        bright = max(max(c) for c in tint) > DIM_LEVEL
        spot = tuple(v / SIZE for v in (WHITE if bright else DIM))
        colours = [tuple(min(1.0, c if bright else c / DIM_LEVEL) for c in t) for t in tint]
        for k in ((0, 1, 2, 0, 2, 3) if len(spots) == 4 else (0, 1, 2)):
            self.shape.corners.append((spots[k], spot, colours[k]))

    def block(self, x, z, wide, deep, y0, y1, turn, wall, top, bottom=1.0):
        """Hộp trơn: màu `wall` cho mặt bên, `top` cho nóc. `bottom` nhân màu ở chân."""
        ring = corners(x, z, wide, deep, turn)
        for k in range(4):
            a, b = ring[k], ring[(k + 1) % 4]
            low, high = tuple(c * bottom * self.side(a, b) for c in wall), tuple(c * self.side(a, b) for c in wall)
            self.flat(tuple((p[0], y, p[1]) for p, y in ((a, y0), (b, y0), (b, y1), (a, y1))), (low, low, high, high))
        self.flat(tuple((p[0], y1, p[1]) for p in ring), top)

    def side(self, a, b):
        """Mặt quay về trung tâm bắt sáng hơn mặt khuất."""
        nx, nz = b[1] - a[1], a[0] - b[0]               # pháp tuyến hướng ra
        size = math.hypot(nx, nz) or 1
        angle = math.radians(DOWNTOWN)
        return 0.78 + 0.34 * (-(nx * -math.sin(angle) + nz * -math.cos(angle)) / size)

    def tower(self, x, z, wide, deep, y0, y1, turn, layer, tint=(1, 1, 1)):
        """Khối nhà có cửa sổ: mỗi mặt lấy một đoạn ngẫu nhiên của dải `layer`."""
        top, cell, floors = STRIPS[layer]
        ring = corners(x, z, wide, deep, turn)
        rows = max(1, min(floors, round((y1 - y0) / FLOOR)))
        for k in range(4):
            a, b = ring[k], ring[(k + 1) % 4]
            bays = max(1, round(math.dist(a, b) / 2.9))
            first, row = self.rng.randrange(SIZE // cell), self.rng.randrange(floors - rows + 1)
            u0, u1 = first * cell / SIZE, (first + bays) * cell / SIZE
            v0, v1 = (top + row * cell + 0.5) / SIZE, (top + (row + rows) * cell - 0.5) / SIZE
            shade = self.side(a, b)
            low = tuple(0.5 * c * shade * w for c, w in zip(tint, STREET[layer]))
            high = tuple(0.5 * c * shade for c in tint)
            self.quad(tuple((p[0], y, p[1]) for p, y in ((a, y0), (b, y0), (b, y1), (a, y1))),
                      ((u0, v1), (u1, v1), (u1, v0), (u0, v0)), (low, low, high, high))
        base = tone(layer)
        roof = tuple(1.25 * c for c in base)
        self.flat(tuple((p[0], y1, p[1]) for p in ring), roof)
        return base

    def spark(self, x, y, z, size, colour):
        """Một đốm sáng nhìn được từ mọi phía: hai chóp úp vào nhau."""
        ring = [(x + size * math.cos(math.tau * k / 4), y, z + size * math.sin(math.tau * k / 4)) for k in range(4)]
        for k in range(4):
            a, b = ring[k], ring[(k + 1) % 4]
            self.flat((b, a, (x, y + size, z)), colour)
            self.flat((a, b, (x, y - size, z)), colour)

    def lamp(self, x, y, z, size, pool):
        """Đèn đường và vũng sáng dưới chân nó trên mặt đường ướt."""
        self.spark(x, y, z, size, LAMP)
        # hai vũng cùng độ cao mà chồng lên nhau thì nhấp nháy: vũng sau co lại cho vừa chạm vũng trước
        pool = min([pool, *(math.hypot(x - a, z - b) - radius for a, b, radius in self.pools)])
        if pool < 1.5:
            return
        self.pools.append((x, z, pool))
        edge = [(x + pool * math.sin(math.tau * k / 8), GROUND + 0.12, z + pool * math.cos(math.tau * k / 8))
                for k in range(8)]
        spot, tint = tuple(v / SIZE for v in WHITE), (POOL, ROAD, ROAD)
        for k in range(8):
            for p, c in zip(((x, GROUND + 0.12, z), edge[k], edge[(k + 1) % 8]), tint):
                self.shape.corners.append((p, spot, c))

    def avenue(self):
        """Đại lộ chạy về trung tâm, thẳng từ tường chắn phía tây: một dải đường, ánh các cột đèn cộng dồn vào màu đỉnh."""
        lamps = [(-24.0 - 7.4 * k - (3.7 if z > -9 else 0), z) for k in range(9) for z in (-12.4, -6.6)]
        for x, z in lamps:
            self.spark(x, 5.4, z, 0.22, LAMP)
        xs, zs = [-17.0 - 1.85 * k for k in range(44)], [-15.5 + 1.5 * k for k in range(9)]
        self.pools += [(x, -9.5, 7.0) for x in xs]

        def tint(x, z):
            light = min(1.0, sum(math.exp(-((x - a) ** 2 + (z - b) ** 2) / 7.0) for a, b in lamps))
            light *= min(1.0, (z - zs[0]) / 1.5, (zs[-1] - z) / 1.5, (xs[0] - x) / 3, (x - xs[-1]) / 3)
            return tuple(a + (b - a) * light for a, b in zip(ROAD, POOL))
        spot = tuple(v / SIZE for v in WHITE)
        for x0, x1 in zip(xs[1:], xs):
            for z0, z1 in zip(zs, zs[1:]):
                a, b, c, d = ((x, GROUND + 0.12, z) for x, z in ((x0, z0), (x0, z1), (x1, z1), (x1, z0)))
                for p in (a, b, c, a, c, d):
                    self.shape.corners.append((p, spot, tint(p[0], p[2])))

    def pole(self, x, z, y0, y1, thick, colour):
        self.beam((x, z, y0), (x, z, y1), thick, colour)

    # --- Đồ trên mái ---

    def tank(self, x, z, y, size, colour):
        """Bồn nước trên khung chân."""
        for a in (-1, 1):
            for b in (-1, 1):
                self.pole(x + a * size * 0.42, z + b * size * 0.42, y, y + size * 1.1, 0.09, colour)
        self.prism(x, z, size * 0.62, y + size * 1.1, y + size * 2.1, 8, colour)

    def prism(self, x, z, radius, y0, y1, sides, colour, top=None):
        ring = [(x + radius * math.sin(math.tau * k / sides), z + radius * math.cos(math.tau * k / sides))
                for k in range(sides)]
        last = radius if top is None else top
        upper = [(x + last * math.sin(math.tau * k / sides), z + last * math.cos(math.tau * k / sides))
                 for k in range(sides)]
        for k in range(sides):
            a, b, c, d = ring[k], ring[(k + 1) % sides], upper[(k + 1) % sides], upper[k]
            tint = tuple(v * self.side(a, b) for v in colour)
            if last:
                self.flat(((a[0], y0, a[1]), (b[0], y0, b[1]), (c[0], y1, c[1]), (d[0], y1, d[1])), tint)
            else:
                self.flat(((a[0], y0, a[1]), (b[0], y0, b[1]), (x, y1, z)), tint)
        if last:
            for k in range(1, sides - 1):
                self.flat(tuple((p[0], y1, p[1]) for p in (upper[0], upper[k], upper[k + 1])),
                          tuple(1.3 * v for v in colour))

    def antenna(self, x, z, y, high, colour, turn=0.0):
        """Ăng-ten xương cá."""
        self.pole(x, z, y, y + high, 0.07, colour)
        for k, wide in enumerate((1.5, 1.2, 0.95)):
            a, b, _, _ = corners(x, z, wide, 0, turn)
            top = y + high - 0.08 - 0.3 * k
            face = tuple((p[0], h, p[1]) for p, h in ((a, top - 0.06), (b, top - 0.06), (b, top), (a, top)))
            self.flat(face, colour)
            self.flat(face[::-1], colour)

    # --- Các lớp ---

    def free(self, x, z, r):
        for x0, x1, z0, z1 in KEEP:
            if x0 - r < x < x1 + r and z0 - r < z < z1 + r:
                return False
        return all(math.hypot(x - a, z - b) > r + c for a, b, c in self.taken)

    def houses(self):
        """Mái nhà thấp quanh khu nhà, 14 tới 75 m: thứ thấy khi cúi nhìn qua tường chắn mái."""
        rng = self.rng
        dark = tone("gan")
        for i in range(-13, 14):
            for j in range(-12, 15):
                x, z = i * 6.4 + rng.uniform(-0.5, 0.5), j * 9.6 + rng.uniform(-0.6, 0.6)
                away = math.hypot(x, z)
                if away > 82 or i % 5 == 2 or j % 4 == 3:          # hẻm và đường chừa giữa các dãy
                    continue
                wide, deep = rng.uniform(4.9, 6.2), rng.uniform(7.0, 9.4)
                if not all(x + wide / 2 < x0 or x - wide / 2 > x1 or z + deep / 2 < z0 or z - deep / 2 > z1
                           for x0, x1, z0, z1 in KEEP):
                    continue
                high = rng.choice((3.6, 3.9, 6.6, 6.9, 7.2, 9.6, 10.2)) + rng.uniform(0, 0.6)
                if away > 45 and rng.random() < 0.22:
                    high += rng.uniform(3, 7)
                turn = rng.uniform(-4, 4)
                tint = rng.choice(((1.0, 0.92, 0.80), (0.86, 0.95, 1.0), (1.0, 0.84, 0.76), (0.9, 0.9, 0.95)))
                self.tower(x, z, wide, deep, GROUND, high, turn, "gan", tint)
                self.roof_top(x, z, wide, deep, high, turn, dark)
        # đèn đường trong các hẻm ngang, rồi dọc bốn con lộ chính
        self.avenue()
        for i in range(-2, 3):
            for k in range(-9, 11):
                x, z = (5 * i + 2) * 6.4 + rng.uniform(-1, 1), k * 8.3 + rng.uniform(-3, 3)
                if math.hypot(x, z) < 80 and rng.random() < 0.55 and self.free(x, z, 1.0):
                    self.lamp(x, 4.4, z, 0.13, 4.0)
        for k in range(-9, 11):
            for x, z in ((k * 8.7, -38.5), (k * 8.7, 66.0), (-46.0, k * 8.7), (50.5, k * 8.7)):
                if self.free(x, z, 1.0) and rng.random() < 0.72:
                    self.lamp(x + rng.uniform(-1, 1), 5.2, z + rng.uniform(-1, 1), 0.18, 5.0)

    def roof_top(self, x, z, wide, deep, high, turn, dark):
        rng = self.rng
        kind = rng.random()
        wet = tuple(c * rng.uniform(1.5, 2.6) for c in dark)
        if kind < 0.42:                                            # mái tôn dốc hai bên
            ring = corners(x, z, wide + 0.5, deep + 0.4, turn)
            up = high + rng.uniform(0.9, 1.5)
            middle = [((ring[a][0] + ring[b][0]) / 2, up, (ring[a][1] + ring[b][1]) / 2) for a, b in ((0, 1), (2, 3))]
            low = [(p[0], high + 0.05, p[1]) for p in ring]
            tin = tuple(c * t for c, t in zip(wet, rng.choice(((1.25, 0.85, 0.65), (0.9, 1.0, 1.1), (1, 1, 1)))))
            self.flat((low[1], low[2], middle[1], middle[0]), tuple(c * 0.85 for c in tin))
            self.flat((low[3], low[0], middle[0], middle[1]), tuple(c * 1.35 for c in tin))
            self.flat((low[0], low[1], middle[0]), dark)
            self.flat((low[2], low[3], middle[1]), dark)
            return
        ring = corners(x, z, wide, deep, turn)                     # sân thượng có tường chắn
        inner = corners(x, z, wide - 0.4, deep - 0.4, turn)
        for k in range(4):
            a, b, c, d = ring[k], ring[(k + 1) % 4], inner[(k + 1) % 4], inner[k]
            up, tone = high + 0.7, tuple(v * 1.1 * self.side(a, b) for v in dark)
            self.flat(tuple((p[0], y, p[1]) for p, y in ((a, high), (b, high), (b, up), (a, up))), tone)
            self.flat(tuple((p[0], y, p[1]) for p, y in ((c, high), (d, high), (d, up), (c, up))),
                      tuple(v * 0.8 for v in tone))
            self.flat(tuple((p[0], up, p[1]) for p in (a, b, c, d)), tuple(v * 1.7 for v in dark))
        self.flat(tuple((p[0], high + 0.02, p[1]) for p in inner), wet)
        spot = lambda: (x + rng.uniform(-0.26, 0.26) * wide, z + rng.uniform(-0.30, 0.30) * deep)
        if rng.random() < 0.55:
            a, b = spot()
            self.block(a, b, 1.9, 2.3, high, high + 2.2, turn, tuple(1.15 * c for c in dark), wet)
            if rng.random() < 0.30:                                # ô cửa buồng thang còn sáng
                self.spark(a + 1.1, high + 1.9, b, 0.11, (1.0, 0.6, 0.28))
        if rng.random() < 0.40:
            self.tank(*spot(), high, rng.uniform(0.8, 1.15), tuple(1.2 * c for c in dark))
        if rng.random() < 0.50:
            self.antenna(*spot(), high, rng.uniform(2.6, 4.6), tuple(0.7 * c for c in dark), rng.uniform(0, 180))

    def ring_of(self, layer, near, far, count, size, tall):
        """Rải `count` khối giữa hai bán kính. `tall(x, z)` cho chiều cao."""
        rng = self.rng
        for _ in range(count):
            for _ in range(30):
                angle, away = rng.uniform(0, math.tau), math.sqrt(rng.uniform(near * near, far * far))
                x, z = away * math.sin(angle), away * math.cos(angle)
                wide, deep = rng.uniform(*size), rng.uniform(*size)
                r = math.hypot(wide, deep) * 0.42
                if self.free(x, z, r):
                    break
            else:
                continue
            self.taken.append((x, z, r))
            high, turn = tall(x, z), rng.uniform(-14, 14) + (45 if rng.random() < 0.15 else 0)
            self.building(x, z, wide, deep, high, turn, layer)

    def building(self, x, z, wide, deep, high, turn, layer):
        rng = self.rng
        hue = rng.choice(((1.0, 0.95, 0.88), (0.92, 0.97, 1.0), (1.0, 0.90, 0.85), (0.95, 0.95, 0.95)))
        tint = tuple(c * rng.uniform(0.80, 1.0) for c in hue)
        base = self.tower(x, z, wide, deep, GROUND, high, turn, layer, tint)
        dark = tuple(c * 0.85 for c in base)
        top, style = high, rng.random()
        if style < 0.36 and high > 14:                              # tầng thụt vào
            up = high + rng.uniform(0.12, 0.3) * high
            self.tower(x, z, wide * 0.62, deep * 0.62, high, up, turn, layer, tint)
            top = up
        elif style < 0.70:                                          # buồng thang, bồn nước
            self.block(x + 0.2 * wide * rng.uniform(-1, 1), z + 0.2 * deep * rng.uniform(-1, 1),
                       0.26 * wide, 0.3 * deep, high, high + rng.uniform(2.2, 3.4), turn, dark, base)
            if rng.random() < 0.5:
                self.tank(x - 0.22 * wide, z + 0.2 * deep, high, rng.uniform(1.4, 2.2), dark)
        elif style < 0.80:                                          # mái ngói bốn dốc
            self.pyramid(x, z, wide * 1.06, deep * 1.06, high, high + 0.32 * min(wide, deep), turn, dark)
        if layer != "rat_xa" and rng.random() < 0.4:
            self.antenna(x + 0.3 * wide * rng.uniform(-1, 1), z, top, rng.uniform(3, 6), dark, rng.uniform(0, 180))
        if top > 38:
            mast = top + rng.uniform(4, 9)
            self.pole(x, z, top, mast, 0.35, dark)
            self.spark(x, mast + 0.4, z, 0.55 + math.hypot(x, z) / 420, RED)

    def pyramid(self, x, z, wide, deep, y0, y1, turn, colour):
        ring = corners(x, z, wide, deep, turn)
        for k in range(4):
            a, b = ring[k], ring[(k + 1) % 4]
            self.flat(((a[0], y0, a[1]), (b[0], y0, b[1]), (x, y1, z)),
                      tuple(c * 1.25 * self.side(a, b) for c in colour))

    def ground(self):
        """Nền tối quanh khu nhà, ửng dần lên về phía xa cho liền với chân trời."""
        radii, sides = (0, 60, 130, 230, FAR + 60), 32
        for near, far in zip(radii, radii[1:]):
            for k in range(sides):
                spots, tints = [], []
                for r, a in ((near, k), (far, k), (far, k + 1), (near, k + 1)):
                    angle = math.tau * a / sides
                    x, z = r * math.sin(angle), r * math.cos(angle)
                    haze = (r / FAR) ** 1.3 * (0.25 + glow_at(math.degrees(angle) % 360))
                    spots.append((x, GROUND, z))
                    tints.append((0.0150 + 0.045 * haze, 0.0090 + 0.026 * haze, 0.0070 + 0.020 * haze))
                self.flat(tuple(spots[:4 if near else 3]), tuple(tints[:4 if near else 3]))

    # --- Vài công trình làm mốc, đều bịa ---

    def mast(self, x, z, high):
        """Cột phát sóng ba chân, đèn đỏ ở ba mức. Thấy được cả từ hành lang tầng 4 qua miệng giếng."""
        self.taken.append((x, z, 9))
        colour, steps = (0.016, 0.012, 0.013), 9
        ring = lambda y: [(x + (3.6 * (1 - y / high) + 0.35) * math.sin(math.tau * k / 3),
                           z + (3.6 * (1 - y / high) + 0.35) * math.cos(math.tau * k / 3)) for k in range(3)]
        for j in range(steps):
            y0, y1 = high * j / steps, high * (j + 1) / steps
            a, b = ring(y0), ring(y1)
            for k in range(3):
                self.beam((*a[k], y0), (*b[k], y1), 0.32, colour)
                self.beam((*a[k], y0), (*b[(k + 1) % 3], y1), 0.17, colour)
        self.pole(x, z, high, high + 9, 0.3, colour)
        for y in (high * 0.45, high * 0.75, high + 9.4):
            self.spark(x, y, z, 0.85, RED)

    def beam(self, a, b, thick, colour):
        """Thanh mảnh giữa hai điểm (x, z, y): hai mặt phẳng bắt chéo, thấy từ cả hai phía."""
        for dx, dz in ((thick / 2, 0), (0, thick / 2)):
            spots = ((a[0] - dx, a[2], a[1] - dz), (a[0] + dx, a[2], a[1] + dz),
                     (b[0] + dx, b[2], b[1] + dz), (b[0] - dx, b[2], b[1] - dz))
            self.flat(spots, colour)
            self.flat(spots[::-1], colour)

    def bell_tower(self, x, z):
        """Tháp chuông của một nhà thờ nhỏ."""
        self.taken.append((x, z, 16))
        wall = tuple(1.1 * c for c in tone("giua"))
        self.block(x + 9, z, 17, 9, GROUND, 11, 0, wall, wall)
        self.pyramid(x + 9, z, 18, 10, 11, 17.5, 0, tuple(0.8 * c for c in wall))
        self.block(x, z, 5.4, 5.4, GROUND, 24, 0, wall, wall)
        self.block(x, z, 4.2, 4.2, 24, 29, 0, tuple(0.85 * c for c in wall), wall)
        self.prism(x, z, 3.0, 29, 40, 8, tuple(0.9 * c for c in wall), 0)
        self.spark(x, 26.6, z + 2.3, 0.4, (1.0, 0.62, 0.3))
        self.pole(x, z, 39.4, 42.4, 0.16, wall)
        self.block(x, z, 1.4, 0.16, 41.2, 41.4, 0, wall, wall)

    def water_tower(self, x, z):
        """Thủy đài hình nấm."""
        self.taken.append((x, z, 9))
        wall = tuple(1.05 * c for c in tone("giua"))
        self.prism(x, z, 2.1, GROUND, 24, 10, wall)
        self.prism(x, z, 2.1, 24, 28, 14, tuple(0.8 * c for c in wall), 7.4)
        self.prism(x, z, 7.4, 28, 33, 14, wall)
        self.prism(x, z, 7.4, 33, 35.6, 14, tuple(1.2 * c for c in wall), 0)
        self.spark(x, 36.2, z, 0.42, RED)

    def dome(self, x, z):
        """Rạp hát có vòm tròn, chân vòm viền đèn."""
        self.taken.append((x, z, 18))
        wall = tuple(1.15 * c for c in tone("giua"))
        self.tower(x, z, 27, 22, GROUND, 15, -8, "giua", (1, 0.95, 0.9))
        for k in range(5):
            a, b = math.pi / 2 * k / 5, math.pi / 2 * (k + 1) / 5
            self.prism(x, z, 8.6 * math.cos(a), 15 + 8.2 * math.sin(a), 15 + 8.2 * math.sin(b), 16,
                       tuple(c * (0.9 + 0.08 * k) for c in wall), 8.6 * math.cos(b) if k < 4 else 0)
        for k in range(18):
            angle = math.tau * k / 18
            self.spark(x + 9.0 * math.sin(angle), 15.5, z + 9.0 * math.cos(angle), 0.20, (1.0, 0.66, 0.30))
        self.pole(x, z, 23, 26.5, 0.3, wall)

    def chimneys(self, x, z):
        """Nhà máy với hai ống khói."""
        self.taken.append((x, z, 16))
        wall = tuple(1.0 * c for c in tone("xa"))
        self.tower(x, z, 30, 14, GROUND, 11, 12, "xa")
        for dx, high in ((-7, 44), (4, 38)):
            self.prism(x + dx, z + 3, 1.7, 0, high, 10, wall, 1.1)
            self.spark(x + dx, high + 0.6, z + 3, 0.6, RED)

    def neon(self, word, x, y, z, high, post=True):
        """Bảng đèn ống, mặt quay về khu nhà."""
        (left, wide), size = SIGNS[word], math.hypot(x, z)
        out = (-x / size, -z / size)                                # pháp tuyến, chỉ về gốc
        right, half = (out[1], -out[0]), high * wide / SIGN_HIGH / 2
        spots = tuple((x + right[0] * a * half, y + b * high, z + right[1] * a * half)
                      for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1)))
        u0, u1 = (left + 1) / SIZE, (left + wide - 1) / SIZE
        v0, v1 = (SIGN_ROW + 1) / SIZE, (SIGN_ROW + SIGN_HIGH - 1) / SIZE
        self.quad(spots, ((u0, v1), (u1, v1), (u1, v0), (u0, v0)), (1, 1, 1))
        back = tuple((p[0] - 0.3 * out[0], p[1], p[2] - 0.3 * out[1]) for p in spots)
        self.flat(back[::-1], (0.008, 0.008, 0.01))
        if post:
            for a in (-0.8, 0.8):
                self.pole(x + right[0] * a * half - 0.5 * out[0], z + right[1] * a * half - 0.5 * out[1],
                          y - 3, y + high * 0.8, 0.25, (0.008, 0.008, 0.01))

    def build(self):
        self.ground()
        self.mast(*at(284, 118), 84)
        self.dome(*at(248, 92))
        self.bell_tower(*at(338, 88))
        self.water_tower(*at(118, 96))
        self.chimneys(*at(196, 168))
        # khối nhà cao đứng đúng chỗ thấy được từ hành lang tầng 5 qua miệng giếng, và đỡ các bảng đèn
        for angle, away, wide, deep, high, layer in (
                (262, 128, 20, 17, 52, "giua"), (272, 176, 24, 20, 72, "xa"), (253, 188, 22, 22, 63, "xa"),
                (92, 150, 20, 18, 56, "xa"), (4, 142, 22, 16, 50, "xa"), (178, 150, 20, 20, 54, "xa"),
                (232, 118, 24, 16, 38, "giua"), (300, 84, 22, 15, 21, "giua"), (24, 104, 24, 16, 26, "giua")):
            x, z = at(angle, away)
            self.taken.append((x, z, math.hypot(wide, deep) * 0.45))
            self.building(x, z, wide, deep, high, 90 - angle + 8, layer)
        for word, angle, away, y, high in (("KHÁCH SẠN", 232, 107, 40.4, 3.6), ("RẠP HÁT", 248, 79, 16.6, 2.6),
                                           ("TIỆM MÌ", 24, 94, 28.6, 2.4)):
            self.neon(word, *(lambda p: (p[0], y, p[1]))(at(angle, away)), high)
        self.houses()
        rise = lambda x, z, wide: math.exp(-(toward(x, z, DOWNTOWN) / wide) ** 2)
        roll = self.rng.uniform
        self.ring_of("giua", 84, 138, 105, (10, 19), lambda x, z: roll(8, 17) + 16 * rise(x, z, 40) * roll(0.2, 1))
        self.ring_of("xa", 142, 226, 175, (12, 25), lambda x, z: roll(10, 24) + 40 * rise(x, z, 34) * roll(0.2, 1))
        self.ring_of("rat_xa", 232, FAR - 18, 200, (15, 32),
                     lambda x, z: roll(12, 32) + 62 * rise(x, z, 30) * roll(0.15, 1) + 22 * rise(-x, z, 60) * roll(0, 1))
        out = Mesh()
        out.add("khoi", STONE, self.shape)
        return out


def at(angle, away):
    """(x, z) theo hướng (độ, 0 là nam, 90 là đông) và khoảng cách."""
    return (away * math.sin(math.radians(angle)), away * math.cos(math.radians(angle)))


def corners(x, z, wide, deep, turn):
    """Bốn góc nền, ngược chiều kim đồng hồ nhìn từ trên."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return [(x + a * wide / 2 * c + b * deep / 2 * s, z - a * wide / 2 * s + b * deep / 2 * c)
            for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]


def build():
    return City().build()

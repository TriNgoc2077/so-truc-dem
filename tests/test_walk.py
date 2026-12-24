"""Đi bộ khắp toà nhà bằng capsule thật của người chơi, trên đúng các khối va chạm trong cảnh.

Loang trên lưới 10 cm từ chỗ xuất phát. Mỗi ô: tìm độ cao capsule tựa được, rồi đo khoảng cách
từ trục capsule tới mọi khối quanh đó. Người chơi không có lệnh bước lên bậc, nên gờ nào làm
capsule phải leo dốc hơn cầu thang thì coi như tường.
"""
import math
import re
import unittest
from collections import defaultdict, deque

from tools.levelgen import flatten, layout

ROOT = flatten.ROOT
CELL = 0.1
SLOPE = layout.RISE / layout.RUN            # độ dốc cầu thang, chỗ dốc nhất được đi
UP = CELL * SLOPE + 0.004                   # leo tối đa giữa hai ô kề nhau
DOWN = CELL * SLOPE + 0.004                 # xuống sâu hơn thế là hụt chân
SKIN = 0.002


class Solid:
    """Một hộp va chạm, có thể nghiêng quanh trục Z (mặt dốc cầu thang)."""

    def __init__(self, name, frame, size):
        self.name, self.half = name, tuple(s / 2 for s in size)
        self.at, self.c, self.s = frame[9:], frame[0], frame[3]
        assert abs(frame[8] - 1) < 1e-6 and abs(self.c ** 2 + self.s ** 2 - 1) < 1e-6, name
        reach = (abs(self.c) * self.half[0] + abs(self.s) * self.half[1],
                 abs(self.s) * self.half[0] + abs(self.c) * self.half[1], self.half[2])
        self.low = tuple(a - r for a, r in zip(self.at, reach))
        self.high = tuple(a + r for a, r in zip(self.at, reach))
        self.flat = abs(self.s) < 1e-9

    def rest(self, x, z, r):
        """Độ cao của đáy capsule khi mỏm cầu dưới tựa lên khối này, None nếu không với tới."""
        dz = max(self.low[2] - z, z - self.high[2], 0)
        if self.flat:
            far = math.hypot(max(self.low[0] - x, x - self.high[0], 0), dz)
            return self.high[1] + math.sqrt(r * r - far * far) - r if far < r else None
        # mặt trên của mặt dốc: tâm cầu cách nó đúng r theo pháp tuyến
        top = (self.at[0] - self.s * self.half[1], self.at[1] + self.c * self.half[1])
        along = (x - top[0] + self.s * r) / self.c      # chỗ chạm, đo dọc mặt dốc từ giữa
        if dz:
            return None
        if abs(along) <= self.half[0]:
            return top[1] + along * self.s + self.c * r - r
        end = math.copysign(self.half[0], along)
        far = x - top[0] - end * self.c
        return top[1] + end * self.s + math.sqrt(r * r - far * far) - r if abs(far) < r else None

    def gap(self, x, low, high, z):
        """Khoảng cách từ đoạn thẳng đứng (x, low..high, z) tới khối."""
        dz = max(self.low[2] - z, z - self.high[2], 0)
        if self.flat:
            dx = max(self.low[0] - x, x - self.high[0], 0)
            dy = max(self.low[1] - high, low - self.high[1], 0)
            return math.sqrt(dx * dx + dy * dy + dz * dz)

        def flat_gap(y):
            u, v = x - self.at[0], y - self.at[1]
            a = max(abs(self.c * u + self.s * v) - self.half[0], 0)
            b = max(abs(self.c * v - self.s * u) - self.half[1], 0)
            return math.hypot(a, b)
        for _ in range(40):                 # hàm lồi theo y: chia ba
            a, b = low + (high - low) / 3, high - (high - low) / 3
            if flat_gap(a) < flat_gap(b):
                high = b
            else:
                low = a
        return math.hypot(flat_gap(low), dz)


class Player:
    def __init__(self, solids):
        text = (ROOT / "src/player/player.tscn").read_text(encoding="utf-8")
        self.r = float(re.search(r"^radius = (.+)$", text, re.M).group(1))
        self.tall = float(re.search(r"^height = (.+)$", text, re.M).group(1))
        self.near = defaultdict(list)
        for solid in solids:
            ends = [(math.floor((solid.low[k] - self.r) / CELL), math.ceil((solid.high[k] + self.r) / CELL))
                    for k in (0, 2)]
            for i in range(ends[0][0], ends[0][1] + 1):
                for j in range(ends[1][0], ends[1][1] + 1):
                    self.near[i, j].append(solid)

    def stand(self, i, j, feet):
        """(đáy capsule, khối vướng) khi bước sang ô (i, j) từ độ cao `feet`; đáy None là hụt."""
        x, z, best = i * CELL, j * CELL, None
        for solid in self.near[i, j]:
            if solid.low[1] <= feet + UP and solid.high[1] > feet - 1:
                y = solid.rest(x, z, self.r)
                if y is not None and y <= feet + UP and (best is None or y > best):
                    best = y
        feet = best if best is not None and best > feet - DOWN else feet
        low, high = feet + self.r, feet + self.tall - self.r
        for solid in self.near[i, j]:
            if solid.low[1] < high + self.r and solid.high[1] > feet \
                    and solid.gap(x, low, high, z) < self.r - SKIN:
                return best, solid.name
        return best, None

    def explore(self, x, feet, z):
        """({(i, j): [các độ cao]}, [(ô, độ cao) hụt chân]) của mọi chỗ đi tới được."""
        start = (round(x / CELL), round(z / CELL))
        feet, blocked = self.stand(*start, feet)
        assert blocked is None and feet is not None, blocked
        seen, falls, queue = defaultdict(list), [], deque([(*start, feet)])
        seen[start].append(feet)
        while queue:
            i, j, feet = queue.popleft()
            for cell in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if any(abs(y - feet) < 0.5 for y in seen.get(cell, ())):
                    continue
                y, blocked = self.stand(*cell, feet)
                if blocked:
                    continue
                if y is None or y < feet - DOWN:
                    falls.append((cell, feet))
                    continue
                seen[cell].append(y)
                queue.append((*cell, y))
        return seen, falls


def solids(skip=()):
    """Mọi khối chặn người trong các cảnh khu: tường, tấm chắn ẩn và đồ vật."""
    found = []
    for path, item in flatten.building().items():
        if item.kind != "CollisionShape3D" or "/Vung/" in path or "/TrongNha/" in path:
            continue
        name = path.rpartition("/")[2]
        if name not in skip:
            found.append(Solid(path, item.frame, flatten.size_of(item.props["@shape"])))
    return found


class WalkTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solids = solids()
        cls.player = Player(cls.solids)
        cls.seen, cls.falls = cls.player.explore(0, layout.FLOOR_2, -5)

    def reached(self, x, feet, z, within=0.25):
        """Có đứng được trong vòng `within` mét quanh điểm này không."""
        n = round(within / CELL)
        i, j = round(x / CELL), round(z / CELL)
        return any(abs(y - feet) < 0.1 for a in range(-n, n + 1) for b in range(-n, n + 1)
                   for y in self.seen.get((i + a, j + b), ()))

    def test_every_floor_and_apartment_is_reachable(self):
        for storey in range(1, 6):
            base = layout.base_of(storey)
            for x, z in ((0, -5), (6, -5), (6, 0), (6, 5), (0, 4.8), (-5.6, 4.8), (-5.6, 0), (-5.6, -5)):
                self.assertTrue(self.reached(x, base, z), f"tầng {storey}: {(x, z)}")
        for storey in layout.FLOORS:
            base = layout.base_of(storey)
            for x, z in ((0, -7), (-0.6, -10), (0.3, -11.6), (2.5, -7)):
                self.assertTrue(self.reached(x, base, z), f"căn {storey}03: {(x, z)}")

    def test_stairs_lead_to_the_roof_door(self):
        for storey in range(2, 7):
            top = layout.base_of(storey)
            for x, y, z in ((8.4, top - 2.55, 0.8), (10.5, top - 1.7, 0), (8.4, top - 0.85, -0.8)):
                self.assertTrue(self.reached(x, y + 0.05, z), f"lên mức {storey}: {(x, y, z)}")
        self.assertTrue(self.reached(7.5, layout.ROOF - 0.2, -0.8))     # chân cửa ra mái
        self.assertLess(max(y for ys in self.seen.values() for y in ys), layout.ROOF)

    def test_nothing_to_fall_into(self):
        self.assertEqual(self.falls[:5], [])

    def test_never_leaves_the_building(self):
        for (i, j), heights in self.seen.items():
            x, z = i * CELL, j * CELL
            hall = abs(x) < layout.HALL_X and abs(z) < layout.HALL_Z
            home = abs(x) < layout.APARTMENT_X and layout.APARTMENT_Z < z < 0
            stair = 0 < x < layout.STAIR_X2 and abs(z) < layout.STAIR_Z
            for y in heights:
                self.assertTrue(hall or stair or home and y > 3, (x, y, z))
                over_well = abs(x) < layout.WELL_X and abs(z) < layout.WELL_Z
                self.assertFalse(over_well and y > 1, (x, y, z))

    def test_the_walk_notices_mistakes(self):
        # thiếu một tấm chắn thì hụt chân, có gờ 17 cm ở cửa thì không vào được căn đó
        _, falls = Player(solids({"chan_gieng_4_bac"})).explore(0, layout.FLOOR_4, -5)
        self.assertTrue(falls)
        lip = Solid("gờ", (1, 0, 0, 0, 1, 0, 0, 0, 1, 0, layout.FLOOR_4 + 0.085, -6.1), (0.9, 0.17, 0.2))
        seen, _ = Player(self.solids + [lip]).explore(0, layout.FLOOR_4, -5)
        self.assertFalse([1 for (_, j), ys in seen.items() if j * CELL < -6.6 and 10 < max(ys) < 11])

    def test_headroom_on_the_stairs(self):
        # người cao hơn 25 cm vẫn lên được tới mái: không chỗ nào sát đầu
        tall = Player(self.solids)
        tall.tall += 0.25
        seen, _ = tall.explore(0, layout.FLOOR_2, -5)
        self.assertTrue(any(y > layout.ROOF - 0.3 for ys in seen.values() for y in ys))


if __name__ == "__main__":
    unittest.main()

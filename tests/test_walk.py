"""Đi bộ khắp toà nhà bằng capsule thật của người chơi, trên đúng các khối va chạm trong cảnh.

Loang trên lưới 10 cm từ chỗ xuất phát. Mỗi ô: tìm độ cao capsule tựa được, rồi đo khoảng cách
từ trục capsule tới mọi khối quanh đó. Người chơi không có lệnh bước lên bậc, nên gờ nào làm
capsule phải leo dốc hơn cầu thang thì coi như tường.
"""
import json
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
        if abs(frame[2]) > 1 - 1e-6:            # cổng quay 90 độ: đổi chỗ bề ngang và bề dày
            self.half = (self.half[2], self.half[1], self.half[0])
            self.c, self.s, frame = 1, 0, (1, 0, 0, 0, 1, 0, 0, 0, 1)
        elif abs(frame[8] + 1) < 1e-6:
            self.c, frame = 1, (1, 0, 0, 0, 1, 0, 0, 0, 1)
        elif 1e-6 < abs(frame[2]) < 0.2 or abs(frame[8]) < 1:
            # đồ đặt hơi lệch góc: lấy hộp bao, chỉ rộng hơn chút ít
            c, s = abs(frame[0]), abs(frame[2])
            self.half = (c * self.half[0] + s * self.half[2], self.half[1], s * self.half[0] + c * self.half[2])
            self.c, frame = 1, (1, 0, 0, 0, 1, 0, 0, 0, 1)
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
        self.links = defaultdict(list)          # (i, j, độ cao) -> các chỗ bước tiếp được
        start = (round(x / CELL), round(z / CELL))
        feet, blocked = self.stand(*start, feet)
        assert blocked is None and feet is not None, blocked
        seen, falls, queue = defaultdict(list), [], deque([(*start, feet)])
        seen[start].append(feet)
        while queue:
            i, j, feet = queue.popleft()
            for cell in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                old = [y for y in seen.get(cell, ()) if abs(y - feet) < 0.5]
                if old:
                    self.links[i, j, feet].append((*cell, old[0]))
                    continue
                y, blocked = self.stand(*cell, feet)
                if blocked:
                    continue
                if y is None or y < feet - DOWN:
                    falls.append((cell, feet))
                    continue
                seen[cell].append(y)
                self.links[i, j, feet].append((*cell, y))
                queue.append((*cell, y))
        return seen, falls

    def touches(self, spot, solid):
        i, j, feet = spot
        return solid.gap(i * CELL, feet + self.r, feet + self.tall - self.r, j * CELL) < self.r - SKIN

    def reach(self, start, closed=()):
        """Những chỗ còn tới được khi đóng thêm các khối `closed`, đi theo đường đã loang."""
        seen, queue = {start}, deque([start])
        while queue:
            for spot in self.links[queue.popleft()]:
                if spot not in seen and not any(self.touches(spot, solid) for solid in closed):
                    seen.add(spot)
                    queue.append(spot)
        return seen


def spawn():
    """Chỗ và hướng xuất phát, đọc từ main.tscn."""
    return flatten.scene(ROOT / "src/main/main.tscn")["Player"].frame


def gate_solids():
    """{khu: khối chắn của cổng đang đóng}"""
    found, items = {}, flatten.building()
    for path, item in items.items():
        if path.endswith("/Than/Chan"):
            area = items[path.removesuffix("/Than/Chan")].props["area"].strip('&"')
            assert area not in found, f"hai cổng cho {area}"
            found[area] = Solid(path, item.frame, flatten.size_of(item.props["@shape"]))
    return found


def solids(skip=()):
    """Mọi khối chặn người khi mọi cổng đang mở: tường, tấm chắn ẩn, đồ vật, cổng đã xếp."""
    found = []
    for path, item in flatten.building().items():
        if item.kind != "CollisionShape3D" or "/Vung/" in path or "/TrongNha/" in path:
            continue
        name = path.rpartition("/")[2]
        if item.props.get("disabled") == "true":        # sai lệch: trạng thái lạ chưa bật
            continue
        if name not in skip and not path.endswith("/Than/Chan"):
            found.append(Solid(path, item.frame, flatten.size_of(item.props["@shape"])))
    return found


def area_at(spot):
    """Khu ở tầng trệt của một chỗ đứng, "" nếu là phần còn lại của toà nhà."""
    x, z = spot[0] * CELL, spot[1] * CELL
    if spot[2] > 1:
        return ""
    if x < -layout.HALL_X - layout.WALL:
        return "nha_xe"
    if z > layout.HALL_Z + layout.WALL:
        return "hem" if abs(x) < layout.ALLEY_X else "phong_truc" if x > layout.GUARD_X[0] else ""
    return ""


class WalkTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solids = solids()
        cls.player = Player(cls.solids)
        cls.gates = gate_solids()
        cls.x, _, cls.z = spawn()[9:]
        cls.seen, cls.falls = cls.player.explore(cls.x, 0, cls.z)
        i, j = round(cls.x / CELL), round(cls.z / CELL)
        cls.start = (i, j, cls.seen[i, j][0])

    def reached(self, x, feet, z, within=0.25):
        """Có đứng được trong vòng `within` mét quanh điểm này không."""
        n = round(within / CELL)
        i, j = round(x / CELL), round(z / CELL)
        return any(abs(y - feet) < 0.1 for a in range(-n, n + 1) for b in range(-n, n + 1)
                   for y in self.seen.get((i + a, j + b), ()))

    def test_paper_reach(self):
        items = flatten.building()
        areas = json.loads((ROOT / "data/anomalies.json").read_text(encoding="utf-8"))["areas"]
        # Đêm mở và ô đứng nhìn thẳng vào tờ giấy, đơn vị 10 cm.
        nights = {"ban_truc": (1, 56, 83), "hop_thu": (1, -46, -48), "203": (1, -3, -94),
                  "303": (2, 6, -116), "403": (3, 6, -118), "journal": (4, 16, -104)}
        for path, item in items.items():
            kind = item.props.get("kind", "")[2:-1]
            if kind not in nights:
                continue
            night, x, z = nights.pop(kind)
            target = items[path + "/Khoi"].frame[9:]
            spots = self.closed(*(a for a, d in areas.items() if d["opens"] > night))
            self.assertTrue(any(math.dist((i * CELL, y + 1.6, j * CELL), target) <= 1.8
                                for i, j, y in spots if (i, j) == (x, z)), path)
        self.assertFalse(nights)

    def test_open_interiors(self):
        # Chỉ bỏ đúng những khối tạm nhường đường khi cửa mở.
        def check(scene, at, remove, path, sealed):
            frame = (*flatten.IDENTITY[:9], *at)
            branch = flatten.scene(ROOT / f"scenes/generated/{scene}.tscn", frame=frame)
            bodies = [Solid(name, item.frame, flatten.size_of(item.props["@shape"]))
                      for name, item in branch.items() if item.kind == "CollisionShape3D"]
            self.assertEqual(branch["than"].props["collision_layer"], "2")
            self.assertFalse(branch[""].shown)
            for name, item in branch.items():
                if item.kind in ("glb", "MeshInstance3D", "Label3D", "OmniLight3D"):
                    self.assertEqual(item.props["layers"], "2", name)
                    self.assertNotEqual(item.props.get("gi_mode"), "1")
                    self.assertNotEqual(item.props.get("shadow_enabled"), "true")
                    if item.kind == "OmniLight3D":
                        self.assertEqual(item.props["light_bake_mode"], "0")
            player = Player([s for s in self.solids if s.name.split("/")[-1] not in remove] + bodies)
            feet = at[1]
            for x, z in path:
                feet, obstacle = player.stand(x, z, feet)
                self.assertIsNone(obstacle, (scene, x, z))
                self.assertAlmostEqual(feet, at[1], delta=0.01)
            for x, z in sealed:
                self.assertIsNotNone(player.stand(x, z, feet)[1], (scene, x, z))

        for k in range(1, 6):
            area = "tret" if k == 1 else f"tang{k}"
            check("buong", (1.6, layout.base_of(k), -6), {f"chan_bit_thang_{area}"},
                  [(16, z) for z in range(-50, -73, -1)], [(16, -74), (11, -69), (21, -69)])
        for k in range(2, 6):
            check(f"phong_{k}07", (0, layout.base_of(k), 0), {f"chan_bit_{k}07", "mat_truoc_tren"},
                  [(40, z) for z in range(51, 86)], [(40, 92), (56, 83)])

    def test_elevator_landings(self):
        stops = flatten.scene(ROOT / "scenes/generated/thang_may.tscn")
        floors = {int(item.props["metadata/tang"]): item for item in stops.values() if item.kind == "Area3D"}
        self.assertEqual(set(floors), set(range(1, 6)))
        for number, stop in floors.items():
            x, y, z = stop.frame[9:]
            self.assertEqual((x, y, z), (1.6, layout.base_of(number), -5))
            feet, obstacle = self.player.stand(round(x / CELL), round(z / CELL), y)
            self.assertIsNone(obstacle)
            self.assertAlmostEqual(feet, y)
            self.assertTrue(self.reached(x, y, z, within=0))

    def test_every_floor_and_apartment_is_reachable(self):
        for storey in range(1, 6):
            base = layout.base_of(storey)
            for x, z in ((0, -5), (6, -5), (6, 0), (6, 5), (0, 4.8), (-5.6, 4.8), (-5.6, 0), (-5.6, -5)):
                self.assertTrue(self.reached(x, base, z), f"tầng {storey}: {(x, z)}")
        for x, z in ((3.35, 6.6), (4.4, 8.6), (5.0, 8.5), (-8, 0), (-16.5, 0), (-12, 3.4), (-14, -3.5)):
            self.assertTrue(self.reached(x, 0, z), f"phòng bảo vệ, nhà xe: {(x, z)}")
        for storey in layout.FLOORS:
            base = layout.base_of(storey)
            for x, z in ((0, -7), (-0.6, -10), (0.3, -11.6), (2.5, -7)):
                self.assertTrue(self.reached(x, base, z), f"căn {storey}03: {(x, z)}")

    def test_stairs_lead_to_the_roof(self):
        for storey in range(2, 7):
            top = layout.base_of(storey)
            for x, y, z in ((8.4, top - 2.55, 0.8), (10.5, top - 1.7, 0), (8.4, top - 0.85, -0.8)):
                self.assertTrue(self.reached(x, y + 0.05, z), f"lên mức {storey}: {(x, y, z)}")
        self.assertTrue(self.reached(7.1, layout.ROOF, -0.8))           # ô cửa ra mái

    def test_the_whole_roof_is_walkable(self):
        for x, z in ((6, -0.8), (6, -5), (0, -5), (-6, -5), (-6, 0), (-6, 5), (0, 5), (4.6, 5),     # một vòng
                     (0, -6.5), (-2.4, -9), (-2.4, -12.4), (0.2, -11.5)):                           # mái căn 503
            self.assertTrue(self.reached(x, layout.ROOF, z), f"sân thượng: {(x, z)}")

    def test_the_whole_alley_is_walkable(self):
        for x, z in ((0, 6.1), (0, 8), (0, 15), (0, 22), (0, 30), (0, 38), (0, 45), (-1.6, 12), (1.6, 40)):
            self.assertTrue(self.reached(x, 0, z), f"hẻm: {(x, z)}")
        self.assertFalse(any(j * CELL > layout.ALLEY_END for _, j in self.seen))

    def test_nothing_to_fall_into(self):
        self.assertEqual(self.falls[:5], [])

    def test_never_leaves_the_building(self):
        for (i, j), heights in self.seen.items():
            x, z = i * CELL, j * CELL
            hall = abs(x) < layout.HALL_X and abs(z) < layout.HALL_Z
            home = abs(x) < layout.APARTMENT_X and layout.APARTMENT_Z < z < 0
            stair = 0 < x < layout.STAIR_X2 and abs(z) < layout.STAIR_Z
            low_room = area_at((i, j, 0)) != "" or 5.9 < z < 6.3 or -7.3 < x < -6.9    # và ba ô cửa
            alley = abs(x) < layout.ALLEY_X and layout.HALL_Z < z < layout.ALLEY_END
            for y in heights:
                self.assertTrue(hall or stair or home and y > 3 or (low_room or alley) and y < 0.1, (x, y, z))
                self.assertLess(y, layout.ROOF + 0.05, (x, y, z))       # không leo lên tường chắn hay bồn nước
                over_well = abs(x) < layout.WELL_X and abs(z) < layout.WELL_Z
                self.assertFalse(over_well and y > 1, (x, y, z))

    # --- Cổng khu ---

    def closed(self, *areas):
        return self.player.reach(self.start, [self.gates[a] for a in areas])

    def test_every_area_opened_later_has_exactly_one_gate(self):
        areas = json.loads((ROOT / "data/anomalies.json").read_text(encoding="utf-8"))["areas"]
        self.assertEqual(set(self.gates), {a for a, own in areas.items() if own["opens"] > 0})
        self.assertEqual(len(self.gates), len(layout.GATES))

    def test_open_gates_hide_nothing(self):
        every = {(i, j, y) for (i, j), ys in self.seen.items() for y in ys}
        self.assertGreater(len(self.closed()), 0.999 * len(every))

    def test_each_closed_gate_seals_its_area(self):
        everything = self.closed()
        above = {"tang3": 2, "tang4": 3, "tang5": 4, "san_thuong": 5}      # khu -> tầng ở dưới cổng
        for area in self.gates:
            left = self.closed(area)
            self.assertLess(len(left), len(everything), area)
            for spot in left:
                if area in above:
                    self.assertLess(spot[2], layout.base_of(above[area]) + 0.1, (area, spot))
                else:
                    self.assertNotEqual(area_at(spot), area, spot)
            # chỉ mất đúng khu đó: phía ngoài cổng, cách nó hơn nửa mét, vẫn đi được như cũ
            for spot in everything - left:
                x, z = spot[0] * CELL, spot[1] * CELL
                inside = spot[2] > layout.base_of(above[area]) + 0.05 or x > layout.HALL_X - 0.5 \
                    if area in above else area_at(spot) == area or math.dist(
                        (x, z), self.gates[area].at[::2]) < 1.8
                self.assertTrue(inside, (area, spot))

    def test_all_gates_closed_leaves_the_first_night_areas(self):
        left = self.closed(*self.gates)
        near = lambda x, y, z: any(abs(i * CELL - x) < 0.25 and abs(j * CELL - z) < 0.25 and abs(h - y) < 0.1
                                   for i, j, h in left)
        f = layout.FLOOR_2
        for spot in ((0, 0, 0), (0, 0, 5), (-6, 0, 0), (0, 0, -5), (5.1, 0, 8.4), (3.35, 0, 6.1),
                     (6, f, 0), (0, f, -5), (0, f, 5), (-0.6, f, -10), (10.5, 1.7, 0)):
            self.assertTrue(near(*spot), spot)
        self.assertFalse([s for s in left if s[1] * CELL > layout.HALL_Z + layout.WALL and area_at(s) != "phong_truc"])
        self.assertLess(max(y for _, _, y in left), f + 0.1)
        self.assertEqual({area_at(s) for s in left} & {"nha_xe", "hem"}, set())

    def test_spawn_faces_the_desk_and_no_gate_can_trap_it(self):
        frame, items = spawn(), flatten.building()
        for area, gate in self.gates.items():
            self.assertFalse(self.player.touches(self.start, gate))
            self.assertGreater(math.dist(gate.at, frame[9:]), 2, area)
        desk = items["san/BanTruc"].frame[9:]
        to = (desk[0] - self.x, desk[2] - self.z)
        ahead = -(frame[2] * to[0] + frame[8] * to[1]) / math.hypot(*to)    # -Z của người chơi
        self.assertGreater(ahead, math.cos(math.radians(20)))
        # ngoài vùng bàn trực: đứng sẵn trong đó thì body_entered không tới, không chốt được sổ
        low, high = flatten.bounds(items["san/BanTruc/Vung/Khoi"])
        out = max(low[0] - self.x, self.x - high[0], low[2] - self.z, self.z - high[2])
        self.assertGreater(out, self.player.r + 0.05)
        self.assertGreater(low[2], layout.HALL_Z)               # vùng không thò ra hành lang
        self.assertTrue(any(low[0] < i * CELL < high[0] and low[2] < j * CELL < high[2]
                            for i, j, _ in self.closed(*self.gates)), "không bước tới bàn được")

    def test_player_returns_to_the_start_before_gates_move(self):
        text = (ROOT / "src/main/main.gd").read_text(encoding="utf-8").partition("func _start_night")[2]
        self.assertLess(text.index("_player.respawn()"), text.index(".set_open("))

    def test_area_volumes_follow_the_building(self):
        """Vùng báo vào khu (scenes/generated/vung_khu.tscn) trên mọi chỗ capsule đứng được."""
        areas = json.loads((ROOT / "data/anomalies.json").read_text(encoding="utf-8"))["areas"]
        items = flatten.scene(ROOT / "scenes/generated/vung_khu.tscn")
        zones = defaultdict(list)
        for path, item in items.items():
            if item.kind == "CollisionShape3D":
                zones[path.partition("/")[0]].append(Solid(path, item.frame, flatten.size_of(item.props["@shape"])))
        self.assertEqual(set(zones), set(areas))
        self.assertIn('instance=ExtResource("21_vung_khu")',
                      (ROOT / "src/main/main.tscn").read_text(encoding="utf-8"))
        self.assertIn("res://scenes/generated/vung_khu.tscn",
                      (ROOT / "src/world/area_zones.tscn").read_text(encoding="utf-8"))

        def inside(spot):
            return {area for area, boxes in zones.items() if any(self.player.touches(spot, b) for b in boxes)}

        every = {(i, j, y): inside((i, j, y)) for (i, j), ys in self.seen.items() for y in ys}
        self.assertFalse([(s, a) for s, a in every.items() if len(a) > 1][:5])
        self.assertEqual(every[self.start], {"san"})
        count = defaultdict(int)
        for found in every.values():
            for area in found:
                count[area] += 1
        for area in areas:
            self.assertGreater(count[area], 200, area)          # hơn 2 m2 đứng được trong vùng
        # lối cầu thang không thuộc khu nào
        self.assertFalse([(s, a) for s, a in every.items() if a and s[0] * CELL > layout.HALL_X + 0.05])
        # mỗi đêm, khu chưa mở thì không chạm tới được
        for night in range(6):
            later = {area for area, own in areas.items() if own["opens"] > night}
            found = set().union(*(every[s] for s in self.closed(*later)))
            self.assertEqual(found, set(areas) - later, night)
        # đứng giữa từng khu
        f = layout.FLOOR_2
        for spot, area in (((0, 0, 0), "san"), ((0, 0, 5), "san"), ((3.35, 0, 6.1), "san"), ((-6, 0, 0), "tret"),
                           ((0, 0, -5), "tret"), ((6, 0, 3), "tret"), ((-10, 0, 0), "nha_xe"),
                           ((0, f, -5), "tang2"), ((-0.6, f, -10), "tang2"), ((0, 2 * f, 5), "tang3"),
                           ((0, 3 * f, 5), "tang4"), ((0, 4 * f, 5), "tang5"), ((0, 5 * f, 5), "san_thuong"),
                           ((0, 0, 12), "hem")):
            i, j = round(spot[0] / CELL), round(spot[2] / CELL)
            feet = [y for y in self.seen.get((i, j), ()) if abs(y - spot[1]) < 0.1]
            self.assertTrue(feet, spot)
            self.assertEqual(every[i, j, feet[0]], {area}, spot)

    def test_the_walk_notices_mistakes(self):
        # thiếu một tấm chắn thì hụt chân, có gờ 17 cm ở cửa thì không vào được căn đó
        _, falls = Player(solids({"chan_gieng_4_bac"})).explore(0, layout.FLOOR_4, -5)
        self.assertTrue(falls)
        _, falls = Player(solids({"chan_gieng_mai_nam"})).explore(5.6, layout.ROOF, -5)
        self.assertTrue(falls)
        seen, _ = Player(solids({"tuong_chan_tay"})).explore(5.6, layout.ROOF, -5)
        self.assertTrue([1 for i, _ in seen if i * CELL < -7.1])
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

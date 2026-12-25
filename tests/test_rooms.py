"""Vùng "trong nhà" và kính phòng bảo vệ viết tay trong scenes/areas chép lại số đo của khung nhà
(tools/levelgen/geometry.py). Đổi khung mà quên sửa chúng thì các test này báo.
"""
import unittest

import itertools
import re

from tests.test_dressing import WIDE, pieces
from tools.levelgen import flatten, layout, light
from tools.levelgen.stairs import HOUSE_TOP

NEAR = 0.25                             # vùng được hụt chừng này ở chỗ cửa, không được lố ra ngoài phòng


def rooms():
    """{đường dẫn vùng: (góc nhỏ, góc lớn) lọt lòng của căn phòng nó phải phủ}."""
    g, x = layout, layout.APARTMENT_X
    made = {
        "san/TrongNha/Khoi": ((g.GUARD_X[0], 0, g.GUARD_Z[0]), (g.GUARD_X[1], g.GUARD_HIGH, g.GUARD_Z[1])),
        "nha_xe/TrongNha/Khoi": ((g.GARAGE_X, 0, -g.HALL_Z), (-g.HALL_X - g.WALL, g.GARAGE_HIGH, g.HALL_Z)),
    }
    # buồng thang trên mái, từ chiếu nghỉ của vế cuối
    made["san_thuong/TrongNha/Khoi"] = ((g.STAIR_X0 + g.WALL, g.ROOF - g.STOREY / 2, -g.STAIR_Z),
                                       (g.STAIR_X2, HOUSE_TOP, g.STAIR_Z))
    for storey in layout.FLOORS:
        base = layout.base_of(storey)
        made[f"tang{storey}/TrongNha/Khoi"] = (
            (-x, base, layout.APARTMENT_Z), (x, base + layout.STOREY - layout.SLAB, -layout.HALL_Z - layout.WALL))
    return made


class RoomsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = flatten.building()

    def zones(self, group):
        return {f"{path}/Khoi" for path, item in self.items.items() if group in item.groups}

    def assertSameBox(self, path, got, want, near):
        for k in range(3):
            self.assertGreaterEqual(got[0][k], want[0][k] - 1e-3, (path, "xyz"[k], "lố ra ngoài"))
            self.assertLessEqual(got[1][k], want[1][k] + 1e-3, (path, "xyz"[k], "lố ra ngoài"))
            self.assertLess(got[0][k] - want[0][k], near, (path, "xyz"[k], "hụt"))
            self.assertLess(want[1][k] - got[1][k], near, (path, "xyz"[k], "hụt"))

    def test_indoor_zones_fill_their_rooms(self):
        want = rooms()
        self.assertEqual(self.zones("indoor"), set(want))
        for path, room in want.items():
            self.assertSameBox(path, flatten.bounds(self.items[path]), room, NEAR)

    def test_stair_hut_mutes_the_roof_rain_in_time(self):
        rain = (flatten.ROOT / "src/fx/rain_follow.gd").read_text(encoding="utf-8")
        roof = re.search(r"eye = AABB\(Vector3\(([-\d., ]+)\)", rain).group(1)
        heard = float(roof.split(",")[1]) - 1.6             # chân của người bắt đầu nghe lớp mưa mái
        player = (flatten.ROOT / "src/player/player.tscn").read_text(encoding="utf-8")
        tall = float(re.search(r"^height = ([\d.]+)", player, re.M).group(1))
        low = flatten.bounds(self.items["san_thuong/TrongNha/Khoi"])[0][1]
        self.assertGreater(low, layout.FLOOR_5 + tall)      # đứng ở tầng 5 thì chưa chạm
        self.assertLess(low, heard + tall)

    def test_guard_room_glass_fills_its_window(self):
        (x0, x1), (y0, y1) = layout.GUARD_WINDOW, layout.GUARD_WINDOW_Y
        wall = (layout.HALL_Z, layout.HALL_Z + layout.WALL)
        hole = ((x0, y0, wall[0]), (x1, y1, wall[1]))
        pane = flatten.bounds(self.items["san/KinhPhong/Mat"])
        block = flatten.bounds(self.items["san/KinhPhong/Khoi"])
        for k, frame in ((0, 0.06), (1, 0.06)):         # quanh kính còn khung gỗ rộng 5 cm
            self.assertTrue(0 <= pane[0][k] - hole[0][k] < frame and 0 <= hole[1][k] - pane[1][k] < frame, k)
            self.assertAlmostEqual(block[0][k], hole[0][k])     # khối chắn kín cả ô, không chừa khe
            self.assertAlmostEqual(block[1][k], hole[1][k])
        for box in (pane, block):
            self.assertTrue(wall[0] < box[0][2] and box[1][2] < wall[1])

    def test_probes_do_not_see_the_flashlight(self):
        """Probe chỉ chụp một lần: đèn pin đang rọi lúc đó thì vệt sáng đọng mãi trong ảnh phản chiếu."""
        everything = 2 ** 20 - 1                        # mặc định của cull_mask
        lamp = flatten.scene(flatten.ROOT / "src/player/player.tscn")["Head/Flashlight"]
        own = int(lamp.props.get("layers", 1))
        self.assertEqual(own & 1, 0, "lớp 1 là của mọi thứ khác")
        self.assertTrue(own & everything)               # camera nào cũng để mặc định nên vẫn thấy đèn
        probes = [i for i in self.items.values() if i.kind == "ReflectionProbe"]
        self.assertEqual(len(probes), 8)
        for probe in probes:
            self.assertEqual(int(probe.props.get("cull_mask", everything)), everything & ~own, probe.path)

    def test_room_probes_match_their_rooms(self):
        for path in ("san/PhanChieuSan", "nha_xe/PhanChieu"):
            probe = self.items[path]
            size, middle = probe.numbers("size"), probe.frame[9:]
            if path.startswith("nha_xe"):
                low, high = rooms()["nha_xe/TrongNha/Khoi"]
                for k in range(3):
                    self.assertAlmostEqual(middle[k] - size[k] / 2, low[k])
                    self.assertAlmostEqual(middle[k] + size[k] / 2, high[k])
            else:
                self.assertEqual((size[0], size[2]), (2 * layout.HALL_X, 2 * layout.HALL_Z))

    # --- Khu nào ẩn khi nào (src/world/area_cull.gd) ---

    def test_culled_areas_really_are_out_of_sight(self):
        script = (flatten.ROOT / "src/world/area_cull.gd").read_text(encoding="utf-8")
        level = {name: float(value) for name, value in re.findall(r"^const (\w+) := ([\d.]+)$", script, re.M)}
        self.assertEqual(set(level), {"ABOVE_GATE", "ROOF_EYE", "ALLEY_FAR", "ALLEY_HIGH"})
        solid, faces = [], {}
        for box in layout.build():
            if not box.visible or box.rot_z or box.name.startswith(("lc_", "chan_")):
                continue
            low = tuple(c - s / 2 for c, s in zip(box.center, box.size))
            high = tuple(c + s / 2 for c, s in zip(box.center, box.size))
            if min(box.size) > 0.04:
                solid.append((low, high, None))
            # vài điểm trên mỗi mặt, nhích ra ngoài để chính hộp đó không che
            for axis, side in itertools.product(range(3), (0, 1)):
                for u, v in itertools.product((0.03, 0.35, 0.65, 0.97), repeat=2):
                    p, k = [0, 0, 0], [n for n in range(3) if n != axis]
                    p[axis] = (low, high)[side][axis] + (0.004 if side else -0.004)
                    for n, t in zip(k, (u, v)):
                        p[n] = low[n] + t * (high[n] - low[n])
                    faces.setdefault(box.area, []).append(tuple(p))
        buried = lambda p: any(all(a < v < b for a, v, b in zip(low, p, high)) for low, high, _ in solid)
        for path, item in self.items.items():
            area, _, rest = path.partition("/")
            if area in ("nha_xe", "hem", "tang3", "tang4") and rest.startswith("Do/") and item.kind in ("glb", "MeshInstance3D"):
                # mặt tiền gộp nhiều căn thì xét từng mảnh rời, vì hộp bao của nó trùm cả hẻm
                for low, high in pieces(item) if item.source in WIDE else [flatten.bounds(item)]:
                    faces.setdefault(area + ("/mảnh" if item.source in WIDE else ""), []).extend(itertools.product(*(
                        {a + min(0.02, (b - a) / 4), (a + b) / 2, b - min(0.02, (b - a) / 4)} for a, b in zip(low, high))))
        self.assertGreater(level["ROOF_EYE"], layout.FLOOR_5 + 1.6)
        # mắt ở mọi độ cao mà luật có hiệu lực, không chỉ lúc đứng thẳng: ngay trên ngưỡng ở hành lang
        rim = [(5.1, 3.9), (-5.1, -3.9), (5.1, 0), (-5.1, 0), (0, -4.1), (0, -4.3), (0, 4.1), (6.6, -5.6), (6.6, 0.8), (6.6, -0.8)]
        # trên cầu thang: mắt ở 1,6 m trên từng mặt bậc và chiếu nghỉ, sát hai mép và ở giữa
        steps = [(b.center[0] + i * b.size[0] * 0.45, b.center[1] + b.size[1] / 2 + 1.6, b.center[2] + j * b.size[2] * 0.4)
                 for b in layout.build() if b.name.startswith(("bac_", "chieu_nghi")) for i in (-1, 1) for j in (-1, 0, 1)]
        self.assertGreater(len(steps), 300)
        within = lambda low, high: [e for e in steps if low < e[1] < high]
        flat = lambda low, high: [(x, y, z) for y in (low + 0.01, (low + high) / 2, high - 0.01) for x, z in rim]
        roof = [(x, layout.ROOF + 1.6, z) for x, z in ((-6.7, 0), (-6.7, 5.7), (-6.7, -5.7), (-2.7, -12.7), (0, 5.7), (5.2, 0),
                                                     (5.2, 4.2), (5.2, -4.2), (-5.2, 0), (0, 4.2), (6.6, 0.8))]
        eyes = {"tầng 5": flat(level["ABOVE_GATE"], level["ROOF_EYE"]) + within(level["ABOVE_GATE"], level["ROOF_EYE"]),
                "mái": roof + within(level["ROOF_EYE"], 99),
                "hẻm": [(x, y, z) for x in (-2.0, 0, 2.0) for y in (0.9, 1.6, level["ALLEY_HIGH"])
                        for z in (level["ALLEY_FAR"] + 0.01, 20, 44)]}
        eyes = {place: [e for e in spots if not buried(e)] for place, spots in eyes.items()}
        self.assertGreater(min(len(spots) for spots in eyes.values()), 20)
        rules = {"nha_xe": ("mái",), "hem": ("tầng 5",), "hem/mảnh": ("tầng 5",), "tang3": ("hẻm",), "tang4": ("hẻm",)}
        order = list(solid)

        def seen(eye, p):
            """Hộp vừa che tia trước thường che luôn tia sau, nên đưa nó lên đầu."""
            way = tuple(b - a for a, b in zip(eye, p))
            if light.blocked(order[:12], eye, way, 1.0):
                return False
            for k in range(12, len(order), 12):
                if light.blocked(order[k:k + 12], eye, way, 1.0):
                    hit = next(b for b in order[k:k + 12] if light.blocked([b], eye, way, 1.0))
                    order.remove(hit)
                    order.insert(0, hit)
                    return False
            return True
        for area, places in rules.items():
            spots = [p for p in faces[area][::11] if not buried(p)]
            self.assertGreater(len(spots), 40, area)
            for eye in (e for place in places for e in eyes[place]):
                bad = next((p for p in spots if seen(eye, p)), None)
                self.assertIsNone(bad, f"{area} thấy được từ {eye}")
        # phép thử có mắt: cùng cách đó thì từ sân thấy hẻm qua cổng, từ mái cũng thấy hẻm
        for eye in ((0, 1.6, 0), (0, layout.ROOF + 1.6, 5.7)):
            self.assertTrue(any(seen(eye, p) for p in faces["hem"]), eye)

    def test_steam_rises_from_the_pot(self):
        cart = self.items["hem/Do/xe_hu_tieu"].frame
        pot = flatten.move(cart, (0.30, 1.36, -0.06))           # tâm nồi trong propgen/alley.xe_hu_tieu
        for a, b in zip(self.items["hem/Hoi"].frame[9:], pot):
            self.assertAlmostEqual(a, b, delta=0.03)


if __name__ == "__main__":
    unittest.main()

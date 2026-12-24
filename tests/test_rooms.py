"""Vùng "trong nhà" và kính phòng bảo vệ viết tay trong scenes/areas chép lại số đo của khung nhà
(tools/levelgen/geometry.py). Đổi khung mà quên sửa chúng thì các test này báo.
"""
import unittest

from tools.levelgen import flatten, layout

NEAR = 0.25                             # vùng được hụt chừng này ở chỗ cửa, không được lố ra ngoài phòng


def rooms():
    """{đường dẫn vùng: (góc nhỏ, góc lớn) lọt lòng của căn phòng nó phải phủ}."""
    g, x = layout, layout.APARTMENT_X
    made = {
        "san/TrongNha/Khoi": ((g.GUARD_X[0], 0, g.GUARD_Z[0]), (g.GUARD_X[1], g.GUARD_HIGH, g.GUARD_Z[1])),
        "nha_xe/TrongNha/Khoi": ((g.GARAGE_X, 0, -g.HALL_Z), (-g.HALL_X - g.WALL, g.GARAGE_HIGH, g.HALL_Z)),
    }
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


if __name__ == "__main__":
    unittest.main()

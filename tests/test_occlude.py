"""Vật che khuất trong scenes/generated: lọt trong khối đặc, không phủ ô trống nào.

Đọc từ file cảnh, không từ bộ sinh. Vật che thò ra ngoài tường thật dù chỉ vài cm là đồ đang
nhìn thấy có thể biến mất, mà lỗi đó chỉ lộ ra khi chạy game.
"""
import re
import unittest

from tools.levelgen import flatten, layout
from tools.levelgen.stairs import HOUSE_DOOR

GAP = 0.02
STEP = 2 * layout.RISE
OPAQUE = {"tuong_voi", "gach_bong", "xi_mang", "xi_mang_uot", "nhua_duong", "vua_vang", "vua_xanh", "vua_hong"}


def left_over(box, solids):
    """Các mẩu của `box` không nằm trong khối đặc nào."""
    parts = [box]
    for low, high in solids:
        after = []
        for a, b in parts:
            if any(b[k] <= low[k] + 1e-6 or a[k] >= high[k] - 1e-6 for k in range(3)):
                after.append((a, b))
                continue
            a, b = list(a), list(b)
            for k in range(3):                          # gọt từng phía thò ra
                if a[k] < low[k] - 1e-6:
                    after.append((tuple(a), tuple(low[k] if n == k else b[n] for n in range(3))))
                    a[k] = low[k]
                if b[k] > high[k] + 1e-6:
                    after.append((tuple(high[k] if n == k else a[n] for n in range(3)), tuple(b)))
                    b[k] = high[k]
        parts = after
    return parts


def openings():
    """{tên: (góc nhỏ, góc lớn)} của mọi chỗ nhìn xuyên qua được."""
    g, wall = layout, layout.WALL
    south, north = (g.HALL_Z, g.HALL_Z + wall), (-g.HALL_Z - wall, -g.HALL_Z)
    east, west = (g.HALL_X, g.HALL_X + wall), (-g.HALL_X - wall, -g.HALL_X)
    made = {
        "giếng trời": ((-g.WELL_X, g.WELL_X), (0, 40), (-g.WELL_Z, g.WELL_Z)),
        "cổng hẻm": ((-g.FRONT_X, g.FRONT_X), (0, g.FRONT_HIGH), south),
        "cửa phòng bảo vệ": (g.GUARD_DOOR, (0, g.DOOR_HEIGHT), south),
        "kính phòng bảo vệ": (g.GUARD_WINDOW, g.GUARD_WINDOW_Y, south),
        "cổng nhà xe": (west, (0, g.GARAGE_DOOR_HIGH), (-g.GARAGE_DOOR, g.GARAGE_DOOR)),
        "hẻm": ((-g.ALLEY_X, g.ALLEY_X), (0, 40), (g.HALL_Z + wall + g.LINING, g.ALLEY_END)),
    }
    for side, z in (("lên", (g.SPINE_Z, g.STAIR_Z)), ("xuống", (-g.STAIR_Z, -g.SPINE_Z))):
        made[f"buồng thang mái {side}"] = (east, (g.ROOF + g.RAIL_HEIGHT, HOUSE_DOOR), z)
        for storey in layout.FLOORS:
            base = layout.base_of(storey)
            # trên bậc đầu tiên, vì nó nằm trong bề dày tường
            made[f"cầu thang tầng {storey} {side}"] = (east, (base + STEP, base + g.DOOR_HEIGHT), z)
    made["cầu thang trệt"] = (east, (STEP, g.DOOR_HEIGHT), (g.SPINE_Z, g.STAIR_Z))
    for storey in layout.FLOORS:
        base = layout.base_of(storey)
        made[f"cửa {storey}03"] = ((-g.DOOR_WIDTH / 2, g.DOOR_WIDTH / 2), (base, base + g.DOOR_HEIGHT), north)
    return {name: tuple(zip(*spans)) for name, spans in made.items()}


def meets(a, b):
    return all(a[0][k] < b[1][k] - 1e-6 and b[0][k] < a[1][k] - 1e-6 for k in range(3))


class OccluderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        items = flatten.building()
        cls.found = {p: flatten.bounds(i) for p, i in items.items() if i.kind == "OccluderInstance3D"}
        cls.solid = {}
        for path, item in items.items():
            area, _, rest = path.partition("/")
            if not rest.startswith("Khung/") or not item.shown or item.props.get("layers") == "0":
                continue
            shell = flatten.shell_boxes(item)
            if shell:
                material, boxes = shell
            elif item.kind == "MeshInstance3D":
                material = item.props["@mesh"].props["material"]
                material = re.search(r"mat_(\w+)", material).group(1)
                boxes = [flatten.bounds(item)]
            else:
                continue
            if material in OPAQUE:
                cls.solid.setdefault(area, []).extend(boxes)

    def loose(self, path, box):
        """Vật che, nới lại đủ 2 cm mỗi phía, còn thò ra ngoài khối đặc của chính khu nó không."""
        grown = tuple(v - GAP for v in box[0]), tuple(v + GAP for v in box[1])
        return left_over(grown, self.solid[path.partition("/")[0]])

    def test_every_occluder_is_inside_solid_walls(self):
        for path, box in self.found.items():
            self.assertRegex(path, r"^\w+/Khung/CheKhuat/")         # ẩn cùng tường của khu nó
            self.assertEqual(self.loose(path, box), [], path)

    def test_movable_plugs_do_not_occlude(self):
        items = flatten.building()
        plugs = [i for p, i in items.items() if "/Khung/chan_bit_" in p]
        self.assertEqual(len(plugs), 6)
        for item in plugs:
            self.assertEqual(item.props["layers"], "2")
            self.assertEqual(item.props["gi_mode"], "0")
            self.assertFalse(any(meets(box, flatten.bounds(item)) for box in self.found.values()), item.path)

    def test_no_occluder_covers_an_opening(self):
        for path, box in self.found.items():
            for name, hole in openings().items():
                self.assertFalse(meets(box, hole), f"{path} phủ {name}")

    def test_the_checks_notice_a_bad_one(self):
        thick = ((-7.18, 3.42, 6.0), (7.18, 6.78, 6.18))            # mặt trong lùi 0 cm thay vì 2
        self.assertTrue(self.loose("tang2/x", thick))
        across = ((-7.18, 3.42, -6.18), (7.18, 6.78, -6.02))        # tường bắc phủ luôn cửa 203
        self.assertTrue(self.loose("tang2/x", across))
        self.assertTrue(meets(across, openings()["cửa 203"]))
        for name, hole in openings().items():                       # các ô khai ở trên trống thật
            if name in ("giếng trời", "hẻm"):
                continue
            solid = [b for boxes in self.solid.values() for b in boxes]
            self.assertFalse(any(meets(hole, box) for box in solid), name)

    def test_storeys_are_separated_and_boxes_are_few(self):
        self.assertLess(len(self.found), 130)
        for storey in range(2, 7):                                  # sàn mỗi tầng: bốn cạnh hành lang
            top = layout.base_of(storey)
            for x, z in ((0, -5), (0, 5), (-6, 0), (6, 0), *([(0, -9)])):
                self.assertTrue(any(b[0][0] < x < b[1][0] and b[0][2] < z < b[1][2]
                                    and top - 0.2 < b[0][1] and b[1][1] < top for b in self.found.values()),
                                (storey, x, z))

    def test_culling_is_switched_on(self):
        text = (flatten.ROOT / "project.godot").read_text(encoding="utf-8")
        self.assertIn("occlusion_culling/use_occlusion_culling=true", text)


if __name__ == "__main__":
    unittest.main()

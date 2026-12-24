import itertools
import math
import re
import unittest

from tools.levelgen import layout, tscn
from tools.levelgen.layout import Box

EPS = 1e-6
BODY_HALF = 0.3
# Thân người bắt đầu cao hơn chân 0,35 để không tính mặt dốc ngay dưới chân.
BODY_LOW, BODY_HIGH = 0.35, 1.75


def lo(b, axis):
    return b.center[axis] - b.size[axis] / 2


def hi(b, axis):
    return b.center[axis] + b.size[axis] / 2


def contains(box, point):
    """Chỉ dùng cho khối không xoay. Điểm nằm trên mặt cũng tính là trong."""
    return all(lo(box, i) - EPS <= point[i] <= hi(box, i) + EPS for i in range(3))


def body_hits(boxes, x, feet, z):
    """Tên các khối va chạm cắt vào thân người (không tính mặt dốc)."""
    body_lo = (x - BODY_HALF, feet + BODY_LOW, z - BODY_HALF)
    body_hi = (x + BODY_HALF, feet + BODY_HIGH, z + BODY_HALF)
    return [
        b.name for b in boxes
        if b.collide and not b.name.startswith("doc_")
        and all(lo(b, i) < body_hi[i] - EPS and hi(b, i) > body_lo[i] + EPS
                for i in range(3))
    ]


def walk(points, step=0.05):
    for a, b in zip(points, points[1:]):
        count = max(1, math.ceil(math.dist(a, b) / step))
        for i in range(count + 1):
            yield tuple(a[k] + (b[k] - a[k]) * i / count for k in range(3))


def frange(start, stop, step=0.25):
    count = max(1, math.ceil((stop - start) / step))
    return [start + (stop - start) * i / count for i in range(count + 1)]


class LayoutTest(unittest.TestCase):
    def setUp(self): self.boxes = layout.build()
    def named(self, p): return [b for b in self.boxes if b.name.startswith(p)]

    def test_names_unique(self):
        self.assertEqual(len({b.name for b in self.boxes}), len(self.boxes))

    def test_stairs(self):
        steps = self.named("bac_")
        self.assertEqual(len(steps), 20)
        self.assertAlmostEqual(max(b.center[1] + b.size[1]/2 for b in steps), 3.4)
        self.assertFalse(any(b.collide for b in steps))   # đi trên mặt dốc ẩn

    def test_ramps_walkable(self):
        ramps = self.named("doc_")
        self.assertEqual(len(ramps), 2)
        for r in ramps:
            self.assertTrue(r.collide and not r.visible)
            self.assertAlmostEqual(abs(r.rot_z), 31.26, places=1)

    def test_ramp_ends_meet_floors(self):
        def top_ends(r):
            angle = math.radians(r.rot_z)
            ends = []
            for side in (-1, 1):
                x, y = side * r.size[0] / 2, r.size[1] / 2
                ends.append((r.center[0] + x * math.cos(angle) - y * math.sin(angle),
                             r.center[1] + x * math.sin(angle) + y * math.cos(angle)))
            return ends
        expected = {"doc_1": [(7, 0), (9.8, 1.7)], "doc_2": [(7, 3.4), (9.8, 1.7)]}
        for r in self.named("doc_"):
            for got, want in zip(top_ends(r), expected[r.name]):
                self.assertAlmostEqual(got[0], want[0], places=4, msg=r.name)
                self.assertAlmostEqual(got[1], want[1], places=4, msg=r.name)

    def test_railing_barrier_has_no_gap(self):
        # 4 tấm chắn ẩn quanh giếng trời ở tầng 2, phủ kín cạnh 10 và 8
        walls = self.named("chan_gieng_")
        self.assertEqual(sorted(max(b.size[0], b.size[2]) for b in walls), [8, 8, 10, 10])
        for b in walls:
            self.assertGreaterEqual(b.center[1] + b.size[1]/2, 3.4 + 1.1)

    def test_door_203_open(self):
        # điểm giữa ô cửa không nằm trong khối va chạm nào
        self.assertFalse(any(contains(b, (0, 4.4, -6)) for b in self.boxes if b.collide))

    def test_headroom_on_walking_path(self):
        path = [
            (0, 0, 0), (6, 0, 0.8), (7, 0, 0.8), (9.8, 1.7, 0.8),      # sân, vế 1
            (10.5, 1.7, 0.8), (10.5, 1.7, -0.8), (9.8, 1.7, -0.8),     # chiếu nghỉ
            (7, 3.4, -0.8), (6, 3.4, -0.8), (6, 3.4, -5),              # vế 2, hành lang
            (0, 3.4, -5), (0, 3.4, -9),                                # cửa 203
        ]
        for point in walk(path):
            self.assertEqual(body_hits(self.boxes, *point), [], point)

    def test_floors_supported(self):
        areas = [  # (y, x0, x1, z0, z1)
            (3.4, -7, 7, -6, -4), (3.4, -7, 7, 4, 6),
            (3.4, -7, -5, -4, 4), (3.4, 5, 7, -4, 4),
            (3.4, -3, 3, -13, -6),                      # căn 203, gồm ngưỡng cửa
            (1.7, 9.8, 11.2, -1.5, 1.5),                # chiếu nghỉ
            (0, -7, 7, -6, 6), (0, 7, 11.2, -1.5, 1.5),
        ]
        for y, x0, x1, z0, z1 in areas:
            floors = [b for b in self.boxes if b.rot_z == 0 and abs(hi(b, 1) - y) < EPS]
            for x, z in itertools.product(frange(x0, x1), frange(z0, z1)):
                for flag in ("collide", "visible"):
                    self.assertTrue(
                        any(getattr(b, flag) and contains(b, (x, y, z)) for b in floors),
                        f"{flag}: hổng sàn tại {(x, y, z)}")

    def test_no_coplanar_visible_faces(self):
        shown = [b for b in self.boxes if b.visible and b.rot_z == 0]
        for a, b in itertools.combinations(shown, 2):
            for axis in range(3):
                others = [i for i in range(3) if i != axis]
                overlap = all(min(hi(a, i), hi(b, i)) - max(lo(a, i), lo(b, i)) > EPS
                              for i in others)
                same_face = (abs(lo(a, axis) - lo(b, axis)) < EPS
                             or abs(hi(a, axis) - hi(b, axis)) < EPS)
                self.assertFalse(overlap and same_face, f"{a.name} / {b.name} trục {axis}")

    def assertBlocked(self, x, feet, z):
        self.assertTrue(body_hits(self.boxes, x, feet, z), f"lọt qua tại {(x, feet, z)}")

    def test_drops_blocked(self):
        for x in frange(-5, 5):
            self.assertBlocked(x, 3.4, -4)
            self.assertBlocked(x, 3.4, 4)
        for z in frange(-4, 4):
            self.assertBlocked(-5, 3.4, z)
            self.assertBlocked(5, 3.4, z)
        for z in frange(0.1, 1.5):
            self.assertBlocked(7.05, 3.4, z)     # hụt xuống vế 1
        for x in frange(7, 9.8):
            self.assertBlocked(x, 0.85, 0)       # vách giữa hai vế
            self.assertBlocked(x, 2.55, 0)

    def test_building_closed(self):
        for feet in (0, 3.4):
            for x in frange(-7, 7):
                if not (feet == 3.4 and abs(x) < 0.45):     # ô cửa 203
                    self.assertBlocked(x, feet, -6.1)
                self.assertBlocked(x, feet, 6.1)
            for z in frange(-6, 6):
                self.assertBlocked(-7.1, feet, z)
        for z in frange(-6, 6):
            if not 0.1 < z < 1.5:                # lối lên vế 1
                self.assertBlocked(7.1, 0, z)
            if not -1.5 < z < 1.5:               # lối xuống vế 2 và chỗ có tấm chắn
                self.assertBlocked(7.1, 3.4, z)
        for feet in (0, 1.7):
            for x in frange(7.5, 11.2):
                self.assertBlocked(x, feet, -1.6)
                self.assertBlocked(x, feet, 1.6)
            for z in frange(-1.5, 1.5):
                self.assertBlocked(11.3, feet, z)
        for z in frange(-13, -6.2):
            self.assertBlocked(-3.1, 3.4, z)
            self.assertBlocked(3.1, 3.4, z)
        for x in frange(-3, 3):
            self.assertBlocked(x, 3.4, -13.1)

    def test_gate_closed_on_south(self):
        gate, = self.named("cong")
        self.assertTrue(gate.collide and gate.visible)
        self.assertEqual(gate.area, "san")
        self.assertGreater(gate.center[2], 0)

    def test_closed_doors(self):
        for number in (201, 202, 204, 205, 206, 207):
            self.assertEqual(len(self.named(f"cua_{number}")), 1, number)

    def test_stair_guard_rails_reach_both_walls(self):
        rails = [b for b in self.named("lc_thang_") if "tru" not in b.name]
        self.assertEqual(len(rails), 2)
        for b in rails:                          # không lơ lửng ở đầu cầu thang
            self.assertLessEqual(lo(b, 2), 0.1 + EPS, b.name)
            self.assertGreaterEqual(hi(b, 2), 1.5 - EPS, b.name)

    def test_upper_storeys_have_a_door_above_203(self):
        for number in (303, 403, 503):
            self.assertEqual(len(self.named(f"cua_{number}")), 1, number)
        self.assertEqual(self.named("cua_203"), [])     # 203 để mở

    def test_areas(self):
        self.assertEqual({b.area for b in self.boxes}, {"tang2", "san"})
        for b in self.named("bac_") + self.named("doc_"):
            self.assertEqual(b.area, "tang2")

    def test_upper_storeys_are_facades_only(self):
        upper = [b for b in self.boxes if lo(b, 1) >= 6.8 - EPS]
        self.assertTrue(upper)
        self.assertFalse(any(b.collide for b in upper))


class TscnTest(unittest.TestCase):
    def test_render(self):
        s = tscn.render("Tang2", [Box("a", (1, 2, 3), (4, 5, 6), "xi_mang", "tang2")])
        self.assertTrue(s.startswith("[gd_scene"))
        for part in ('type="BoxMesh"', "add_uv2 = true", "size = Vector3(4, 5, 6)",
                     'type="StaticBody3D"', "res://assets/materials/xi_mang.tres"):
            self.assertIn(part, s)

    def test_deterministic(self):
        self.assertEqual(tscn.render("T", layout.build()), tscn.render("T", layout.build()))

    def test_collision_only(self):
        s = tscn.render("T", [Box("a", (0, 0, 0), (1, 1, 1), "xi_mang", "san", visible=False)])
        self.assertIn('type="StaticBody3D"', s)
        self.assertNotIn("Mesh", s)
        self.assertNotIn("ext_resource", s)

    def test_mesh_only(self):
        s = tscn.render("T", [Box("a", (0, 0, 0), (1, 1, 1), "xi_mang", "san", collide=False)])
        self.assertIn('type="MeshInstance3D"', s)
        self.assertNotIn("StaticBody3D", s)
        self.assertNotIn("Shape", s)

    def test_rotated_transform(self):
        s = tscn.render("T", [Box("a", (1, -0.0, 3), (1, 1, 1), "xi_mang", "san", rot_z=90)])
        self.assertIn("transform = Transform3D(0, -1, 0, 1, 0, 0, 0, 0, 1, 1, 0, 3)", s)

    def test_resources_precede_nodes_and_ids_unique(self):
        s = tscn.render("T", layout.build())
        ids = re.findall(r'^\[(?:ext|sub)_resource .*?\bid="([^"]+)"', s, re.M)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLess(s.rindex("_resource type="), s.index("[node "))
        used = set(re.findall(r'(?:Sub|Ext)Resource\("([^"]+)"\)', s))
        self.assertEqual(used, set(ids))

    def test_barriers_on_their_own_layer(self):
        # chan_* chỉ ở lớp 2 (giá trị 2); mọi thân khác giữ lớp 1 mặc định
        boxes = layout.build()
        s = tscn.render("T", boxes)
        layered = {}
        for block in s.split("\n\n"):
            if "collision_layer" not in block:
                continue
            name, kind = re.match(r'\[node name="([^"]+)" type="([^"]+)"', block).groups()
            self.assertEqual(kind, "StaticBody3D", name)
            layered[name] = re.findall(r"^collision_layer = (\d+)$", block, re.M)
        barriers = {b.name for b in boxes if b.name.startswith("chan_")}
        self.assertEqual(len(barriers), 5)
        self.assertEqual(layered, {name: ["2"] for name in barriers})


if __name__ == "__main__":
    unittest.main()

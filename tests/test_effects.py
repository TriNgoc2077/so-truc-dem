"""Hiệu ứng nhỏ (scenes/areas/hieu_ung.tscn): nước nhỏ giọt, côn trùng, sương. Chỉ soát được chỗ đặt, không soát hình."""
import math
import re
import unittest

from tests import test_dressing
from tests.test_anomaly_scene import STANDS, eye_of, photos
from tools.levelgen import flatten, layout
from tools.levelgen.light import draws_beside, surfaces_of

SCENE = flatten.ROOT / "scenes/areas/hieu_ung.tscn"
DRAWN = ("CPUParticles3D", "GPUParticles3D", "MeshInstance3D", "MultiMeshInstance3D")
QUOTA = 8                           # phần lượt vẽ dành cho cảnh này
DROP = 0.02                         # bề ngang chừa cho một giọt rơi


def triples(text):
    values = [float(v) for v in re.search(r"\((.*)\)", text, re.S).group(1).split(",")]
    return [tuple(values[k:k + 3]) for k in range(0, len(values), 3)]


def apart(p, a, b):
    """Khoảng cách từ điểm p tới đoạn a-b."""
    way = [v - u for u, v in zip(a, b)]
    t = sum((w - u) * d for w, u, d in zip(p, a, way)) / sum(d * d for d in way)
    return math.dist(p, [u + d * min(max(t, 0), 1) for u, d in zip(a, way)])


def drops(node):
    return [flatten.move(node.frame, p) for p in triples(node.props["emission_points"])]


class EffectsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dressed = test_dressing.DressingTest
        dressed.setUpClass()
        cls.made = flatten.scene(SCENE)
        cls.items = dressed.items
        found = flatten.anomalies(cls.items)
        cls.solid = [(b.name, (tuple(c - s / 2 for c, s in zip(b.center, b.size)),
                               tuple(c + s / 2 for c, s in zip(b.center, b.size))))
                     for b in layout.build() if b.visible]          # có cả lan can
        cls.solid += [*dressed.things.items(),
                      *((n, b) for n, boxes in dressed.wide.items() if n != "day_dien" for b in boxes)]
        for items in (cls.items, flatten.with_odd(cls.items, *found)):
            cls.solid += [(p, flatten.bounds(i)) for p, i in items.items() if i.shown and i.kind == "glb"
                          and "/Khung/" not in p and i.source not in test_dressing.WIDE]
        cls.sights = [(ident, eye_of(ident, own.area), cls.items[own.target].frame[9:])
                      for ident, own in found.items()]
        cls.sights += [(p["slug"], p["eye"], p["look"]) for p in photos()]
        assert set(STANDS) <= {name for name, _, _ in cls.sights}

    def node(self, path):
        return self.made[path]

    def test_draws_stay_in_the_quota_and_nothing_costs_more(self):
        drawn = [i for i in self.made.values() if i.kind in DRAWN]
        self.assertEqual(len(drawn), 7)
        # trần 1500 chung có tính cảnh này, cùng mưa theo người (2) và thành phố xa (1)
        self.assertEqual(sum(map(surfaces_of, drawn)), 7)
        self.assertEqual(draws_beside(), 10)
        self.assertLessEqual(len(drawn), QUOTA)
        self.assertEqual({i.kind for i in self.made.values()} - set(DRAWN), {"Node3D"}, "không đèn, không va chạm")
        for item in drawn:
            self.assertEqual((item.props["cast_shadow"], item.props["gi_mode"]), ("0", "0"), item.path)
            self.assertTrue(item.shown, "đêm nào cũng có từ đầu")
        for name in ("con_trung", "suong_thap"):
            text = (flatten.ROOT / f"assets/materials/{name}.gdshader").read_text(encoding="utf-8")
            self.assertNotRegex(text, r"hint_(screen|depth|normal)|SCREEN_|DEPTH|LIGHT")
        main = (flatten.ROOT / "src/main/main.tscn").read_text(encoding="utf-8")
        self.assertEqual(main.count('[node name="HieuUng" parent="." instance='), 1)

    def test_drops_fall_through_open_air(self):
        for place in ("GiengTroi/Giot", "Hem/Giot"):
            for x, y, z in drops(self.node(place)):
                for name, (low, high) in self.solid:        # từ mặt đất lên tới trời, cả lúc có sai lệch
                    if high[1] > 0.02:
                        self.assertFalse(low[0] - DROP < x < high[0] + DROP and low[2] - DROP < z < high[2] + DROP,
                                         f"{place} ({x}, {y}, {z}) vướng {name}")

    def test_drops_leave_from_an_edge(self):
        for place, reach in (("GiengTroi/Giot", 0.06), ("Hem/Giot", 0.06)):
            for p in drops(self.node(place)):
                near = min(math.dist(p, [min(max(v, a), b) for v, a, b in zip(p, low, high)])
                           for _, (low, high) in self.solid)
                self.assertLess(near, reach, (place, p))

    def test_drops_reach_the_ground_inside_their_box(self):
        for place in ("GiengTroi/Giot", "Hem/Giot"):
            node = self.node(place)
            life, spots = node.number("lifetime"), drops(node)
            self.assertEqual(node.props["emission_shape"], "4")
            self.assertEqual(int(node.props["amount"]), len(spots))
            self.assertLessEqual(len(spots), 80)
            pull = -node.numbers("gravity")[1]
            fall, highest = pull * life ** 2 / 2, max(y for _, y, _ in spots)
            self.assertTrue(0 <= fall - highest < 0.6, (place, fall, highest))
            box = node.numbers("visibility_aabb")
            for x, y, z in spots:
                for v, low, size in zip((x, y, z), box[:3], box[3:]):
                    self.assertTrue(low < v < low + size, (place, x, y, z))
            self.assertLessEqual(box[1], min(y for _, y, _ in spots) - 2)

    def test_nothing_comes_between_a_photo_and_its_subject(self):
        for name, eye, at in self.sights:
            for place in ("GiengTroi/Giot", "Hem/Giot"):
                for x, y, z in drops(self.node(place)):
                    for k in range(201):
                        p = [a + (b - a) * k / 200 for a, b in zip(eye, at)]
                        if p[1] < y:
                            self.assertGreater(math.hypot(p[0] - x, p[2] - z), 0.1, (name, x, y, z))
            for path, item in self.made.items():
                if item.kind == "MeshInstance3D":           # tấm sương: đường ngắm không cắt qua
                    low, high = flatten.bounds(item)
                    t = (low[1] - eye[1]) / (at[1] - eye[1]) if at[1] != eye[1] else -1
                    x, z = (a + (b - a) * t for a, b in ((eye[0], at[0]), (eye[2], at[2])))
                    # vật ngắm sát nền (cái bóng dưới xe hủ tiếu) thì tính tiếp tia cho tới nền
                    end = math.inf if 0 < at[1] - low[1] < 0.5 else 1
                    self.assertFalse(0 <= t <= end and low[0] < x < high[0] and low[2] < z < high[2], (name, path))

    def moths(self, path):
        """Hộp bay của cả đàn."""
        item = self.node(path)
        flat = item.props["@multimesh"].props
        rows = [float(v) for v in re.search(r"\((.*)\)", flat["buffer"], re.S).group(1).split(",")]
        self.assertEqual(len(rows), 12 * int(flat["instance_count"]))
        homes = [flatten.move(item.frame, (rows[k + 3], rows[k + 7], rows[k + 11])) for k in range(0, len(rows), 12)]
        shader = (flatten.ROOT / "assets/materials/con_trung.gdshader").read_text(encoding="utf-8")
        reach = [float(v) + 0.02 for v in re.search(r"vec3 tam = vec3\(([^)]*)\)", shader).group(1).split(",")]
        made = (tuple(min(h[k] for h in homes) - reach[k] for k in range(3)),
                tuple(max(h[k] for h in homes) + reach[k] for k in range(3)))
        box, at = item.numbers("custom_aabb"), item.frame[9:]
        for k in range(3):
            self.assertLessEqual(at[k] + box[k], made[0][k], path)
            self.assertGreaterEqual(at[k] + box[k] + box[k + 3], made[1][k], path)
        return made

    def test_moths_fly_in_open_air_round_a_steady_lamp(self):
        level = flatten.encroachment()["lamps"]
        for path, lamp, floor in (("GiengTroi/ConTrungCong", "san/Do/den_cong", 0.0),
                                  ("GiengTroi/ConTrungTang5", "tang5/Do/sang_nam_5", layout.FLOOR_5)):
            low, high = self.moths(path)
            self.assertFalse([k for k in level if lamp.startswith(k)], "đèn đổi theo mức lấn")
            light = self.items[lamp].frame[9:]
            self.assertTrue(all(a < v < b for a, v, b in zip(low, light, high)), (path, light))
            self.assertGreater(low[1], floor + 2.2, "bay trên đầu người")
            for name, box in self.solid:
                self.assertLessEqual(test_dressing.overlap((low, high), box), 0, f"{path} và {name}")
            for name, eye, at in self.sights:
                self.assertGreater(apart(light, eye, at), 0.6, (path, name))

    def test_mist_is_gone_by_daylight(self):
        script = (flatten.ROOT / "src/world/encroachment.gd").read_text(encoding="utf-8")
        shader = (flatten.ROOT / "assets/materials/suong_thap.gdshader").read_text(encoding="utf-8")
        self.assertEqual(re.search(r"const MIST := ([\d.]+)", script)[1], re.search(r"uniform float day = ([\d.]+)", shader)[1])
        self.assertIn('_mist.set_shader_parameter(&"day", MIST * (1.0 - dawn))', script)
        text = SCENE.read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r'type="ShaderMaterial" id="mat_suong"', text)), 1)
        self.assertEqual(text.count('material = SubResource("mat_suong")'), 2)      # hai cỡ tấm, chung một vật liệu

    def test_mist_lies_low_over_a_floor(self):
        for path, ground in (("Hem/SuongGan", 0.0), ("Hem/SuongXa", 0.0), ("Mai/Suong", layout.ROOF)):
            item = self.node(path)
            self.assertEqual(surfaces_of(item), 1)
            low, high = flatten.bounds(item)
            self.assertTrue(0.1 < low[1] - ground < 0.3, path)
            shell = [b for n, b in self.solid if abs(b[1][1] - ground) < 0.03]
            for i in range(9):
                for j in range(9):
                    x, z = (low[k] + (high[k] - low[k]) * (n + 0.5) / 9 for k, n in ((0, i), (2, j)))
                    self.assertTrue(any(a[0] <= x <= b[0] and a[2] <= z <= b[2] for a, b in shell), (path, x, z))


if __name__ == "__main__":
    unittest.main()

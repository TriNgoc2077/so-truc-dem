"""Kiểm cả hai phía cửa nơi bóng chạy và tất cả các tầng có bóng."""
import json
import math
import unittest

from test_anomaly_scene import blockers, solids
from test_walk import CELL, Player, solids as walk_solids, spawn
from tools.levelgen import flatten, layout


class GlimpseTest(unittest.TestCase):
    def test_views(self):
        views = json.loads((flatten.ROOT / "data/glimpses.json").read_text())
        self.assertEqual({v["id"] for v in views}, {"gieng", "chay", "san", "nup", "mai"})
        x, _, z = spawn()[9:]
        reached, _ = Player(walk_solids()).explore(x, 0, z)
        boxes = solids(flatten.building())
        # Tay vịn và trụ có lưới thật nhưng không có hộp va chạm lớp 1.
        for box in layout.build():
            if box.visible and not box.rot_z:
                boxes.append((box.name, *(tuple(c + sign * s / 2 for c, s in zip(box.center, box.size))
                                          for sign in (-1, 1))))
        for v in views:
            with self.subTest(view=v):
                left, back, right, front = v["zone"]
                x = {"san": -5.5, "nup": -5.4, "gieng": -5.4}.get(v["id"], 0)
                z = {"san": .5, "nup": 0.5, "mai": 22, "chay": 5}.get(v["id"], 0)
                self.assertTrue(left <= x <= right and back <= z <= front)
                heights = reached.get((round(x / CELL), round(z / CELL)), ())
                self.assertTrue(any(abs(h - v["floor"]) < .1 for h in heights))
                eye = x, v["floor"] + 1.6, z
                a, b, c = v["at"]
                target = a, b + 1.58, c
                self.assertGreaterEqual(math.dist(eye, target), 8)
                self.assertEqual(blockers(boxes, eye, target), [])
                if v["id"] == "nup":
                    self.assertTrue(blockers(boxes, eye, (a, b + 1.58, c - .65)))
                if v["id"] == "chay":
                    for edge in (-1.6, 1.6):
                        self.assertTrue(blockers(boxes, eye, (edge, b + 1.58, c)))

    def test_courtyard_contrast(self):
        from tools.levelgen import light
        views = json.loads((flatten.ROOT / "data/glimpses.json").read_text())
        ground = light.bakes(flatten.building())[light.block_at((0, 0, 0))]
        for view in views:
            if view["id"] == "san":
                self.assertGreater(sum(ground.direct(view["at"], light.UP)), .2)

    def test_exits(self):
        stops = flatten.scene(flatten.ROOT / "scenes/generated/thang_may.tscn")
        items = flatten.building()
        boxes = solids(items)
        for n in range(1, 6):
            y = layout.base_of(n)
            x, h, z = stops[f"Tang{n}"].frame[9:]
            self.assertEqual((x, h, z), (1.6, y, -5))
            doors = [flatten.move(item.frame, (0, 0, .28)) for item in items.values()
                     if item.props.get("kind") == '&"door"' and int(item.number("room")) // 100 == n]
            self.assertEqual(len(doors), 6)
            for a, b, c in doors + [(x, y, z - .72), (6.9, y, .8)]:
                self.assertAlmostEqual(b, y)
                self.assertEqual(blockers(boxes, (a, b + .18, c), (a, b + 1.65, c)), [])

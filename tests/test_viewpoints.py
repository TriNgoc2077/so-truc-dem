"""Tám góc ngắm trong data/viewpoints.json: đứng được, nhìn thấy đích, không chồng nhau, không dính sai lệch."""
import json
import math
import unittest

from test_anomaly_scene import blockers, solids
from test_walk import CELL, Player, solids as walk_solids, spawn
from tools.levelgen import flatten, layout, zones

ROOT = flatten.ROOT
EYE = 1.6                       # như src/world/viewpoints.gd
SLACK = 0.6


def eye_of(view):
    x, y, z = view["stand"]
    return (x, y + EYE, z)


class ViewpointTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.views = json.loads((ROOT / "data" / "viewpoints.json").read_text(encoding="utf-8"))["viewpoints"]
        cls.areas = json.loads((ROOT / "data" / "anomalies.json").read_text(encoding="utf-8"))["areas"]
        cls.items = flatten.building()
        cls.found = flatten.anomalies(cls.items)
        x, _, z = spawn()[9:]
        cls.seen, _ = Player(walk_solids()).explore(x, 0, z)

    def test_eight_distinct_views(self):
        self.assertEqual(len(self.views), 8)
        for key in ("id", "name"):
            self.assertEqual(len({v[key] for v in self.views}), 8, key)
        for view in self.views:
            with self.subTest(view["id"]):
                self.assertRegex(view["id"], r"^[a-z][a-z0-9_]*$")          # nằm trong tên file ảnh
                self.assertTrue(self.areas[view["area"]]["opens"] <= view["night"] <= 5)
                self.assertTrue(0.5 <= view["radius"] <= 1.5)
                self.assertTrue(10 <= view["angle"] <= 22)

    def test_stands_are_walkable_floor_in_their_area(self):
        for view in self.views:
            with self.subTest(view["id"]):
                x, y, z = view["stand"]
                i, j = round(x / CELL), round(z / CELL)
                self.assertTrue(any(abs(h - y) < 0.1 for h in self.seen.get((i, j), ())), "không đứng được")
                self.assertTrue(any(a - 0.4 <= x <= b + 0.4 and c - 0.4 <= z <= d + 0.4 and abs(base - y) < 0.1
                                    for (a, b), (c, d), base in zones.volumes()[view["area"]]), "ngoài khu")

    def test_target_is_in_clear_sight(self):
        for name, items in (("thường", self.items), ("lạ", flatten.with_odd(self.items, *self.found))):
            boxes = solids(items)
            for view in self.views:
                with self.subTest(view=view["id"], state=name):
                    point = tuple(view["look_at"])
                    self.assertEqual(blockers(boxes, point, point), [], "đích nằm trong khối đặc")
                    self.assertEqual(blockers(boxes, eye_of(view), point), [])

    def test_no_two_overlap(self):
        for k, a in enumerate(self.views):
            for b in self.views[k + 1:]:
                apart = math.hypot(a["stand"][0] - b["stand"][0], a["stand"][2] - b["stand"][2])
                self.assertTrue(apart > a["radius"] + b["radius"] or abs(a["stand"][1] - b["stand"][1]) > 2 * SLACK,
                                (a["id"], b["id"]))

    def test_no_view_is_about_an_anomaly(self):
        for view in self.views:
            for ident, own in self.found.items():
                point = self.items[own.target].frame[9:]
                self.assertGreater(math.dist(point, view["look_at"]), 1.5, (view["id"], ident))


if __name__ == "__main__":
    unittest.main()

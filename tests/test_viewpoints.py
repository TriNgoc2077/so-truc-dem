"""Tám góc ngắm trong data/viewpoints.json: đứng được, nhìn thấy đích, không chồng nhau, không dính sai lệch."""
import itertools
import json
import math
import unittest

from test_anomaly_scene import FRAME, LOOKS, blockers, in_frame, seen, solids
from test_walk import CELL, Player, solids as walk_solids, spawn
from tools.levelgen import flatten, layout, zones

ROOT = flatten.ROOT
EYE = 1.6                       # như src/world/viewpoints.gd
SLACK = 0.6
FOV = FRAME[1]


def eye_of(view):
    x, y, z = view["stand"]
    return (x, y + EYE, z)


class ViewpointTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.views = json.loads((ROOT / "data" / "viewpoints.json").read_text(encoding="utf-8"))["viewpoints"]
        data = json.loads((ROOT / "data" / "anomalies.json").read_text(encoding="utf-8"))
        cls.areas, cls.data = data["areas"], {a["id"]: a for a in data["anomalies"]}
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
                for path in own.targets:
                    self.assertGreater(math.dist(self.items[path].frame[9:], view["look_at"]), 1.5, (view["id"], ident))

    def test_an_anomaly_plain_in_a_view_counts(self):
        """Ảnh chụp đúng góc ngắm mà thấy rõ một sai lệch thì phải tính: người chơi thấy nó, máy cũng phải thấy."""
        checked = set()
        for ident, own in self.found.items():
            tonight = [i for i in self.found if self.data[i]["night"] == self.data[ident]["night"]]
            items = flatten.with_odd(self.items, *tonight)
            boxes = solids(items, (own.path, own.normal, own.odd))
            root, items = (own.odd, items) if seen(items, own.odd) else (own.normal, self.items)
            things = [flatten.bounds(i) or (i.frame[9:],) * 2 for path, i in flatten.under(items, root).items()
                      if i.shown and i.kind in LOOKS and "BongGia" not in path]
            low, high = ([f(b[side][k] for b in things) for k in range(3)] for side, f in ((0, min), (1, max)))
            spots = [tuple(a + (b - a) * (k + 0.5) / 4 for a, b, k in zip(low, high, cell))
                     for cell in itertools.product(range(4), repeat=3)]
            middle, far = [(a + b) / 2 for a, b in zip(low, high)], self.data[ident]["max_distance"]
            for view in self.views:
                eye = eye_of(view)
                clear = lambda p: in_frame(eye, view["look_at"], FOV, p) and not blockers(boxes, eye, p)
                if math.dist(eye, middle) <= far and sum(map(clear, spots)) > len(spots) / 2:
                    checked.add((view["id"], ident))
                    points = [self.items[path].frame[9:] for path in own.targets]
                    self.assertTrue(any(clear(p) and math.dist(eye, p) <= far for p in points), (view["id"], ident))
        self.assertIn(("nha_xe", "xe_tren_tran"), checked)


if __name__ == "__main__":
    unittest.main()

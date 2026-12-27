"""Vùng E theo đồ trong cảnh, không chặn ảnh hay bước chân."""
import unittest
from pathlib import PurePosixPath

from tools.levelgen import flatten


class InteractionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = flatten.building()
        cls.areas = {p: i for p, i in cls.items.items()
                     if i.kind == "Area3D" and i.props.get("collision_layer") == "8"}

    def test_every_closed_door(self):
        doors = {p.removesuffix("/Canh") for p, i in self.items.items()
                 if i.kind == "Node3D" and i.source == "cua_go"}
        self.assertEqual(len(doors), 30)
        self.assertEqual({p.removesuffix("/Vung") for p, i in self.areas.items()
                          if i.props["kind"] == '&"door"'}, doors)
        for door in doors:
            self.assertEqual(self.areas[door + "/Vung"].props["room"], door[-3:])
        path = "tang3/Do/cua_304/Vung/Khoi"
        self.assertTrue(self.items[path].shown)
        self.assertEqual(flatten.with_odd(self.items, "mat_cua_304")[path].props["disabled"], "true")
        level = flatten.at_level(self.items, 2)
        for n in (4, 5):
            self.assertFalse(level[f"tang{n}/Do/cua_{n}04/Vung"].shown)

    def test_sources(self):
        expected = {"fan": ["QuatBan"], "board": ["bang_tin_ngay_mai"],
                    "invite": ["chu_thiep", "chu_bao_thu"], "journal": ["than"], "chair": [],
                    "ban_truc": [], "hop_thu": [], "203": [], "303": [], "403": []}
        for path, item in self.areas.items():
            kind = item.props["kind"][2:-1]
            if kind == "door":
                continue
            for key, name in zip(("source", "envelope"), expected.pop(kind)):
                link = item.props[key].split('"')[1]
                parent = PurePosixPath(path)
                for part in link.split("/"):
                    parent = parent.parent if part == ".." else parent / part
                self.assertEqual(parent.name, name)
                self.assertIn(str(parent), self.items)
        self.assertFalse(expected)

    def test_only_ray_sees_the_shapes(self):
        stops = flatten.scene(flatten.ROOT / "scenes/generated/thang_may.tscn")
        reserved = [flatten.bounds(i) for i in stops.values() if i.kind == "CollisionShape3D"]
        reserved += [flatten.bounds(i) for p, i in self.items.items() if p.startswith("san/BanTruc/Vung/")]
        for path, item in self.areas.items():
            self.assertEqual(item.props["collision_mask"], "0")
            self.assertEqual(item.props["monitoring"], "false")
            low, high = flatten.bounds(self.items[path + "/Khoi"])
            for a, b in reserved:
                self.assertTrue(any(high[k] < a[k] or b[k] < low[k] for k in range(3)), path)

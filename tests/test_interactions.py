"""Vùng E theo đồ trong cảnh, không chặn ảnh hay bước chân."""
import re
import unittest
from pathlib import PurePosixPath

from tools.levelgen import flatten


class InteractionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = flatten.building()
        cls.areas = {p: i for p, i in cls.items.items()
                     if i.kind == "Area3D" and i.props.get("collision_layer") == "8"}

    def test_only_open_rooms_have_a_door_to_use(self):
        doors = {p.removesuffix("/Canh") for p, i in self.items.items()
                 if i.kind == "Node3D" and i.source == "cua_go"}
        self.assertEqual(len(doors), 30)
        used = {p.removesuffix("/Vung"): i.props["room"] for p, i in self.areas.items()
                if i.props["kind"] == '&"door"'}
        self.assertEqual(used, {f"tang{n}/Do/cua_{n}07": f"{n}07" for n in range(2, 6)})
        # Bóng bám theo trốn vào cửa nào cũng được, nên cả 30 cửa phải nằm trong nhóm.
        scenes = "".join(p.read_text() for p in (flatten.ROOT / "scenes/generated").glob("do_*.tscn"))
        self.assertEqual(len(re.findall(r'name="cua_\d+"[^\n]* groups=\["cua"\]', scenes)), 30)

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

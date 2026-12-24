"""Sai lệch và biển số trong scenes/areas: đúng id, nối đúng node, chụp tới được."""
import json
import math
import re
import unittest
from pathlib import Path

from tools.check import project_check
from tools.levelgen import layout

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = "res://src/anomaly/anomaly.gd"
EYE = layout.FLOOR_2 + 1.6

# Chỗ đứng hợp lý để chụp (x, z), mắt cao 1,6 m.
STANDS = {"so_phong_trung": (5.0, -4.4), "dep_quay_ra": (0.0, 4.4), "di_anh_nhin": (-0.6, -10.0)}


def read(path):
    """Đường dẫn node -> (mục trong .tscn, chuỗi, đường dẫn script)."""
    masked, strings = project_check.mask(
        path.read_text(encoding="utf-8"), project_check.CFG_TOKEN)
    parts = project_check.sections(masked, strings)
    scripts = {p.attrs["id"]: p.attrs["path"] for p in parts if p.kind == "ext_resource"}
    nodes = {}
    for part in parts:
        if part.kind != "node":
            continue
        parent = part.attrs.get("parent")
        name = part.attrs["name"]
        at = "." if parent is None else name if parent == "." else f"{parent}/{name}"
        found = re.search(r"^script = (.+)$", part.body, re.M)
        script = scripts[project_check.reference(found.group(1), strings)] if found else None
        nodes[at] = (part, strings, script)
    return nodes


def value(nodes, at, key):
    part, strings, _ = nodes[at]
    found = re.search(rf"^{key} = (.+)$", part.body, re.M)
    if not found:
        return None
    return re.sub(r'"(\d+)"', lambda m: f'"{strings[int(m.group(1))]}"', found.group(1))


def place(nodes, at, point=(0, 0, 0)):
    """Toạ độ trong cảnh của một điểm cục bộ của node."""
    while at != ".":
        text = value(nodes, at, "transform")
        if text:
            n = [float(v) for v in text[text.index("(") + 1:-1].split(",")]
            point = tuple(sum(n[3 * i + j] * point[j] for j in range(3)) + n[9 + i]
                          for i in range(3))
        at = at.rpartition("/")[0] or "."
    return point


def anomalies():
    """(cảnh, node, đường dẫn node) của mọi node gắn anomaly.gd."""
    for path in sorted((ROOT / "scenes").rglob("*.tscn")):
        nodes = read(path)
        for at, (_, _, script) in nodes.items():
            if script == SCRIPT:
                yield path, nodes, at


def walls():
    """Các khối chắn được tia chụp ảnh (lớp 1), dạng (tên, góc nhỏ, góc lớn)."""
    return [(b.name,
             [c - s / 2 for c, s in zip(b.center, b.size)],
             [c + s / 2 for c, s in zip(b.center, b.size)])
            for b in layout.build()
            if b.collide and not b.name.startswith("chan_") and not b.rot_z]


def blockers(start, end):
    """Tên các khối mà đoạn thẳng start-end đi qua."""
    found = []
    for name, low, high in walls():
        enter, leave = 0.0, 1.0
        for a, b, lo, hi in zip(start, end, low, high):
            if a == b:
                if not lo <= a <= hi:
                    break
                continue
            first, last = sorted(((lo - a) / (b - a), (hi - a) / (b - a)))
            enter, leave = max(enter, first), min(leave, last)
            if enter > leave:
                break
        else:
            found.append(name)
    return found


class AnomalySceneTest(unittest.TestCase):
    def setUp(self):
        data = json.loads((ROOT / "data" / "anomalies.json").read_text(encoding="utf-8"))
        self.data = {a["id"]: a for a in data["anomalies"]}
        self.found = {value(nodes, at, "id")[2:-1]: (path, nodes, at)
                      for path, nodes, at in anomalies()}

    def test_ids_are_known_and_unique(self):
        ids = [value(nodes, at, "id")[2:-1] for _, nodes, at in anomalies()]
        self.assertEqual(sorted(ids), sorted(set(ids)), "id trùng")
        self.assertEqual([i for i in ids if i not in self.data], [])
        self.assertEqual(set(STANDS), set(ids), "mỗi sai lệch đã đặt cần một chỗ đứng")
        for ident, (path, _, at) in self.found.items():
            self.assertEqual(at.rpartition("/")[2], ident, "tên node phải là id")
            self.assertEqual(self.data[ident]["area"], path.stem, ident)

    def test_node_exports_are_wired(self):
        # Thiếu node_paths thì Godot lặng lẽ để trống các biến kiểu Node.
        for ident, (_, nodes, at) in self.found.items():
            listed = re.findall(r"\d+", nodes[at][0].attrs.get("node_paths", ""))
            names = [nodes[at][1][int(i)] for i in listed]
            self.assertIn("target", names, ident)
            body = nodes[at][0].body
            for name in ("normal_node", "odd_node", "target"):
                if re.search(rf"^{name} = ", body, re.M):
                    self.assertIn(name, names, f"{ident}: thiếu trong node_paths")
            for name in names:
                child = value(nodes, at, name)
                self.assertIsNotNone(child, f"{ident}.{name}")
                self.assertIn(f"{at}/{child[len('NodePath(') + 1:-2]}", nodes, f"{ident}.{name}")

    def test_starts_normal(self):
        for ident, (_, nodes, at) in self.found.items():
            for key, hidden in (("normal_node", None), ("odd_node", "false")):
                state = value(nodes, at, key)      # có sai lệch chỉ có một trạng thái
                if state:
                    child = f"{at}/{state[len('NodePath(') + 1:-2]}"
                    self.assertEqual(value(nodes, child, "visible"), hidden, f"{ident}.{key}")

    def test_target_can_be_photographed(self):
        for ident, (x, z) in STANDS.items():
            with self.subTest(ident):
                _, nodes, at = self.found[ident]
                point = place(nodes, f"{at}/Diem")
                eye = (x, EYE, z)
                in_hall = (abs(point[0]) < layout.HALL_X and abs(point[2]) < layout.HALL_Z
                           and (abs(point[0]) > layout.WELL_X or abs(point[2]) > layout.WELL_Z))
                in_203 = (abs(point[0]) < layout.APARTMENT_X
                          and layout.APARTMENT_Z < point[2] < -layout.HALL_Z - layout.WALL)
                self.assertTrue(in_hall or in_203, point)
                self.assertTrue(layout.FLOOR_2 < point[1] < layout.FLOOR_3, point)
                self.assertEqual(blockers(point, point), [], "đích nằm trong tường")
                self.assertEqual(blockers(eye, point), [])
                self.assertLessEqual(math.dist(eye, point), self.data[ident]["max_distance"])

    def test_walls_block(self):
        _, nodes, at = self.found["di_anh_nhin"]
        outside = (-3.0, EYE, -5.0)          # ngoài hành lang, sau tường bắc
        self.assertIn("tuong_tang2_bac_trai", blockers(outside, place(nodes, f"{at}/Diem")))

    def test_every_door_has_a_sign_facing_out(self):
        nodes = read(ROOT / "scenes" / "areas" / "tang2.tscn")
        signs = {}
        for at, (part, _, _) in nodes.items():
            if part.attrs.get("type") != "Label3D":
                continue
            number = int(value(nodes, at, "text").strip('"'))
            origin = place(nodes, at)
            front = tuple(a - b for a, b in zip(place(nodes, at, (0, 0, 1)), origin))
            # mặt chữ (+Z) phải hướng từ tường gần nhất vào trong hành lang
            if origin[0] < -6.5:
                self.assertEqual(front, (1, 0, 0), at)
            else:
                self.assertEqual(front, (0, 0, 1 if origin[2] < 0 else -1), at)
            self.assertEqual(blockers(origin, origin), [], at)
            if "/Lech/" not in at:
                signs[number] = origin
        self.assertEqual(sorted(signs), [201, 202, 203, 204, 205, 206, 207])
        doors = {int(b.name[4:]): b.center for b in layout.doors(2)}
        doors[203] = (0, None, -layout.HALL_Z)
        for number, sign in signs.items():
            self.assertLess(math.dist((sign[0], sign[2]),
                                      (doors[number][0], doors[number][2])), 0.8, number)


if __name__ == "__main__":
    unittest.main()

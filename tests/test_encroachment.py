"""Tòa nhà ở bốn mức lấn (src/world/encroachment.gd): đi lại được, đủ sáng, không gì giống một sai lệch.

flatten.at_level() dựng cảnh đúng như Encroachment.set_level(): các bảng số đọc thẳng từ script đó.
"""
import itertools
import json
import math
import random
import re
import unittest

from tests.test_anomaly_scene import STANDS, blockers, eye_of, in_frame, photos, solids as walls
from tests.test_walk import CELL, Player, Solid, spawn
from tools.levelgen import changes, flatten, glb_info, layout, light
from tools.propgen import preview as models

ROOT = flatten.ROOT
DARK = 0.03                             # cùng ngưỡng với test_dressing: tối hơn thì không nhìn ra vật
BASE = layout.base_of(changes.STOREY)
TOP_Y = BASE + layout.STOREY
END_X = layout.HALL_X + layout.WALL + changes.LENGTH
DOORS = {n: ((x - layout.DOOR_WIDTH / 2, layout.base_of(n // 100), -layout.HALL_Z),
             (x + layout.DOOR_WIDTH / 2, layout.base_of(n // 100) + layout.DOOR_HEIGHT, -layout.HALL_Z))
         for n, x in changes.AJAR.items()}


def body(items):
    """Khối chặn người khi mọi cổng đang mở."""
    return [Solid(path, item.frame, flatten.size_of(item.props["@shape"])) for path, item in items.items()
            if item.kind == "CollisionShape3D" and not any(k in path for k in ("/Vung/", "/TrongNha/"))
            and item.props.get("disabled") != "true" and not path.endswith("/Than/Chan")]


def corners(low, high, count=5):
    """Lưới điểm trên một mặt hay trong một hộp."""
    lines = [[a + (b - a) * k / (count - 1) for k in range(count)] if b > a else [a] for a, b in zip(low, high)]
    return list(itertools.product(*lines))


class EncroachmentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.known = flatten.encroachment()
        cls.items = flatten.building()
        cls.levels = [flatten.at_level(cls.items, level) for level in range(4)]
        cls.main = flatten.scene(ROOT / "src/main/main.tscn")
        cls.script = (ROOT / "src/world/encroachment.gd").read_text(encoding="utf-8")

    def test_level_0_is_the_untouched_building(self):
        self.assertEqual(self.levels[0], self.items)
        for name in ("EXPOSURE", "SATURATION", "LAMP_FLOOR_2", "LAMP_GARAGE"):
            row = self.known[name]
            self.assertEqual((len(row), row[0]), (4, 1.0), name)
            self.assertEqual(row, sorted(row, reverse=True), name)
        fog = self.known["FOG"]
        air = self.main["MoiTruong"].props["@environment"].props
        self.assertEqual((len(fog), fog[0], fog), (4, float(air["fog_density"]), sorted(fog)))
        self.assertNotIn("tonemap_exposure", air)           # đang là mặc định 1.0
        self.assertNotIn("adjustment_enabled", air)

    def test_only_the_two_live_lamps_are_dimmed(self):
        live = {l.name.removesuffix("/Sang") for l in light.lights(self.items) if not l.baked}
        self.assertEqual(set(self.known["lamps"]), live)
        for root, strength in self.known["lamps"].items():      # đèn có trong ảnh đối chiếu thì không tắt hẳn
            at = self.items[f"{root}/Den/ong_sang"].frame[9:]
            shot = [p["slug"] for p in photos() if in_frame(p["eye"], p["look"], p["fov"], at, 1.0)
                    and not blockers(walls(self.items), p["eye"], tuple(a + 0.1 * (b - a) / math.dist(at, p["eye"])
                                                                       for a, b in zip(at, p["eye"])))]
            if shot:
                self.assertGreater(min(strength), 0.3, (root, shot))
        self.assertEqual([k for k, v in self.known["lamps"].items() if min(v) == 0], ["nha_xe/DenChapChon"])

    # --- Độ sáng ---

    def seen_light(self, received, far, level):
        """Độ sáng tới mắt: sau phơi sáng và phần sương che mất ở khoảng cách này."""
        return max(received) * self.known["EXPOSURE"][level] * math.exp(-far * self.known["FOG"][level])

    def test_every_aim_point_is_bright_enough_at_every_level(self):
        bakes, found = light.bakes(self.items), flatten.anomalies(self.items)
        self.assertEqual((len(found), set(found)), (20, set(STANDS)))
        glowing = set()
        for ident, own in found.items():
            p, eye = self.items[own.target].frame[9:], eye_of(ident, own.area)
            far = math.dist(p, eye)
            n = tuple((b - a) / far for a, b in zip(p, eye))
            bake = bakes[layout.block_of(own.area)]         # đã bake nên giống nhau ở mọi mức
            baked = [a + b for a, b in zip(bake.direct(p, n), bake.indirect(p, n, 1200, random.Random(5)))]
            for level in range(4):
                live = [l for l in light.lights(self.levels[level]) if not l.baked and l.name.startswith(own.area + "/")]
                got = self.seen_light([v + sum(l.reaches(p, n)[0] * l.color[k] for l in live)
                                       for k, v in enumerate(baked)], far, level)
                if got <= DARK:             # vật nằm chỗ tối thì chính nó phải tự sáng hơn ngưỡng
                    self.assertGreater(self.seen_light(self.glow_of(own.odd), far, level), 10 * DARK, (ident, level, got))
                    glowing.add(ident)
        self.assertEqual(glowing, {"thang_may_tang_6"})     # nút số 6 đang sáng

    def glow_of(self, root):
        """Màu tự phát sáng mạnh nhất (tuyến tính, đã nhân độ mạnh) của các mặt .glb dưới node này."""
        best = (0.0, 0.0, 0.0)
        for source in {i.source for i in flatten.under(self.items, root).values() if i.kind == "glb"}:
            for *_, raw in models.load(glb_info.path_of(source))[0]:
                power = raw.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1)
                best = max(best, tuple(v * power for v in raw.get("emissiveFactor", (0, 0, 0))), key=max)
        return best

    def test_the_longer_hall_is_dim_but_not_black(self):
        bake, rng = light.extension_bake(), random.Random(3)
        near = light.bakes(self.items)["KhuNha"]
        spot, up = lambda x: (x, BASE + 0.013, -5.0), (0, 1, 0)
        value = lambda own, x: self.seen_light([a + b for a, b in zip(
            own.direct(spot(x), up), own.indirect(spot(x), up, 1200, rng))], 3.0, 3)
        inside = [value(bake, x) for x in (7.4, 8.5, 9.7, 11.0, 12.0)]
        self.assertGreater(min(inside), DARK)
        self.assertLess(max(inside), 1.0)
        self.assertTrue(0.3 < inside[0] / value(near, 6.7) < 3, (inside[0], value(near, 6.7)))     # không thấy vạch ở ô mở
        self.assertFalse([l for l in light.lights(flatten.extension()) if not l.baked])

    # --- Đi lại ---

    def test_every_level_is_walkable_without_a_gap(self):
        x, _, z = spawn()[9:]
        far = (round((END_X - 0.5) / CELL), round(-5 / CELL))
        before = None
        for level, items in enumerate(self.levels):
            seen, falls = Player(body(items)).explore(x, 0, z)
            self.assertEqual(falls, [], level)
            inside = {(i, j) for (i, j), feet in seen.items() for y in feet
                      if i * CELL > layout.HALL_X and j * CELL < -layout.WELL_Z and abs(y - BASE) < 0.5}
            if level < self.known["LONGER"]:
                self.assertEqual(inside, set(), level)
                self.assertTrue(before is None or before == set(seen))     # cửa hé không đổi chỗ đi được
                before = set(seen)
            else:
                self.assertIn(far, inside)
                self.assertEqual({round(y, 3) for cell in inside for y in seen[cell] if abs(y - BASE) < 0.5}, {round(BASE, 3)})
                self.assertTrue(before <= set(seen))
                # AABB của script trùm mọi chỗ đứng được trong đoạn này, kể cả chân đang chạm ô tường
                space = [float(v) for v in re.findall(r"-?[\d.]+(?=[,)])", re.search(
                    r"^const EXTENSION_SPACE := AABB\((.*)\)$", self.script, re.M).group(1))]
                for i, j in inside | {(round(6.7 / CELL), j) for _, j in inside}:
                    p = (i * CELL, BASE, j * CELL)
                    self.assertTrue(all(a <= v < a + b for a, v, b in zip(space[:3], p, space[3:])), p)

    def test_nobody_enters_the_ajar_doors(self):
        for n, (low, high) in DOORS.items():
            own = self.items[f"tang{n // 100}/Khung/chan/chan_cua_{n}"]
            got = flatten.bounds(own)
            self.assertEqual([round(v, 4) for v in (*got[0], *got[1])],
                             [round(v, 4) for v in (*low[:2], -layout.HALL_Z - layout.WALL, *high)])

    # --- Không giống một sai lệch ---

    def test_no_reference_photo_shows_what_changes(self):
        spots = {f"cửa {n}": corners(*box) for n, box in DOORS.items()}
        spots["đầu hành lang"] = corners((layout.HALL_X, BASE, -layout.HALL_Z), (layout.HALL_X, TOP_Y - layout.SLAB, -layout.WELL_Z))
        solid = walls(self.items)
        for photo in photos():
            for name, points in spots.items():
                for p in points:
                    if in_frame(photo["eye"], photo["look"], photo["fov"], p, 1.0, 1.8):
                        clear = tuple(b + (a - b) * 0.05 for a, b in zip(photo["eye"], p))
                        self.assertTrue(blockers(solid, photo["eye"], clear), (photo["slug"], name, p))

    def test_no_anomaly_is_at_the_things_that_change(self):
        for ident, own in flatten.anomalies(self.items).items():
            p = self.items[own.target].frame[9:]
            for low, high in [*DOORS.values(), ((layout.HALL_X, BASE, -6), (END_X, TOP_Y, -4))]:
                gap = math.dist(p, [min(max(v, a), b) for a, v, b in zip(low, p, high)])
                self.assertGreater(gap, 1.0, ident)
        self.assertNotIn("anomaly", (ROOT / "scenes/areas/tang4_dai.tscn").read_text(encoding="utf-8"))

    def test_an_ajar_door_swaps_with_the_closed_one_over_a_real_recess(self):
        self.assertEqual({int(a[-3:]) for a in self.known["doors"]}, set(changes.AJAR))
        for closed, ajar in self.known["doors"].items():
            number = int(closed[-3:])
            for level, items in enumerate(self.levels):
                shown = [any(i.shown for i in flatten.under(items, root).values()) for root in (closed, ajar)]
                self.assertEqual(shown, [level < 2, level >= 2], (closed, level))
            for root in (closed, ajar):             # có lúc ẩn thì không được để lại bóng trong lightmap
                parts = [i for i in flatten.under(self.items, root).values() if i.kind == "glb"]
                self.assertTrue(parts and all(i.props["gi_mode"] == "2" for i in parts), root)
            low, high = DOORS[number]
            leaf = flatten.bounds(next(i for p, i in self.items.items() if p.startswith(ajar + "/Canh/") and i.kind == "glb"))
            self.assertLess(leaf[1][2], high[2])                        # cánh mở vào trong, không ra hành lang
            self.assertGreater(leaf[0][2], changes.RECESS_BACK + changes.SHELL)
            solid = [b for b in light.solid_boxes(self.items)]
            for y in (0.3, 1.0, 1.9):                                   # khe hở nhìn vào chỉ gặp vách hốc
                for eye_x in (2.5, 4.0, 5.0, 6.5):
                    eye = (eye_x, low[1] + 1.6, -4.4)
                    way = [a - b for a, b in zip((low[0] + 0.15, low[1] + y, high[2] - 0.3), eye)]
                    size = math.hypot(*way)
                    far, box, _ = light.hit([b for b in solid if b[1][2] - b[0][2] > 0.03], eye, [v / size for v in way])
                    self.assertTrue(-layout.HALL_Z - layout.WALL - changes.RECESS_DEEP - changes.SHELL - 0.01 <= box[0][2]
                                    and far < 6, (number, eye, box))

    def test_the_longer_hall_is_hidden_from_the_yard_alley_and_roof(self):
        """Từ sân nhỏ, hẻm, mái chính: không tia nào tới được mặt ngoài của nó. Chỉ cúi qua tường chắn mái
        căn 503 mới thấy, nên mặt ngoài được trời đêm rọi như tường nhà quanh nó."""
        shell = [(b.name, tuple(c - s / 2 for c, s in zip(b.center, b.size)), tuple(c + s / 2 for c, s in zip(b.center, b.size)))
                 for b in layout.build() if b.visible and not b.rot_z and not b.name.startswith(("lc_", "nha_", "mai_"))]
        low, high = (layout.HALL_X + layout.WALL + 0.01, BASE - layout.SLAB, -layout.HALL_Z - layout.WALL), \
            (END_X + layout.WALL, TOP_Y, -layout.WELL_Z + layout.WALL)
        points = corners(low, high, 4)
        self.assertLess(high[2], -layout.STAIR_Z - layout.WALL)         # không chạm buồng thang
        eyes = [(x, 1.6, z) for x in (-2.2, 0.0, 2.2) for z in (6.6, 7.5, 9, 12, 16, 22, 30, 38, 45)]
        eyes += [(-7.0, 1.6, z) for z in (6.6, 8.0, 9.7)]
        edge = 0.3
        eyes += [(x, layout.ROOF + 1.6, z) for x in (-6.7, -3, 0, 3, 7 - edge) for z in (-6 + edge, -5, -4, -2, 0, 3, 6 - edge)]
        for eye in eyes:
            for p in points:
                self.assertTrue(blockers(shell, eye, p), (eye, p))
        own, near, rng = light.extension_bake(), light.bakes(self.items)["KhuNha"], random.Random(2)
        wall = near.indirect((layout.HALL_X + layout.WALL, BASE + 1, -5), (1, 0, 0), 600, rng)
        for p, n in (((9.5, BASE + 1, -6.2), (0, 0, -1)), ((9.5, BASE + 1, -3.8), (0, 0, 1)), ((9.5, TOP_Y, -5), (0, 1, 0))):
            self.assertTrue(0.5 < max(own.indirect(p, n, 600, rng)) / max(wall) < 2, p)

    # --- Khi ẩn, và khi hiện ---

    def test_hidden_it_neither_draws_collides_lights_nor_occludes(self):
        node = self.main["Tang4Dai"]
        self.assertEqual((node.props.get("visible"), node.frame), ("false", flatten.IDENTITY))
        extra = flatten.extension()
        self.assertTrue(extra[f"{flatten.EXTENSION}/Khung"].shown)      # mở riêng cảnh này thì thấy, để bake
        # đứng yên trong cảnh ẩn mà vẫn có tác dụng: tiếng động, vùng, vật che khuất
        self.assertEqual({i.kind for i in extra.values()} & {"AudioStreamPlayer3D", "Area3D", "OccluderInstance3D", "ReflectionProbe"}, set())
        self.assertIn('find_children("*", "CollisionShape3D", true, false)', self.script)
        self.assertEqual(sum(i.kind == "LightmapGI" for i in extra.values()), 1)
        shapes = [i for i in extra.values() if i.kind == "CollisionShape3D"]
        self.assertEqual(len(shapes), 5)
        self.assertNotIn(flatten.EXTENSION, layout.AREAS)

    def test_no_occluder_stands_in_what_opens(self):
        opened = [((layout.HALL_X, BASE, -layout.HALL_Z), (END_X, TOP_Y - layout.SLAB, -layout.WELL_Z))]
        opened += [((low[0], low[1], changes.RECESS_BACK), high) for low, high in DOORS.values()]
        count = 0
        for path, item in self.items.items():
            if item.kind == "OccluderInstance3D":
                size, count = flatten.size_of(item.props["@occluder"]), count + 1
                for low, high in opened:
                    inside = min(min(c + s / 2, b) - max(c - s / 2, a) for c, s, a, b in zip(item.frame[9:], size, low, high))
                    self.assertLessEqual(inside, 0, path)
        self.assertGreater(count, 40)

    def test_no_two_faces_fight(self):
        boxes = [b for b in layout.build() if b.visible and not b.rot_z and b.name != changes.WALL_NAME]
        extra = [b for b in changes.extension() if b.visible]
        ends = lambda b: [(c - s / 2, c + s / 2) for c, s in zip(b.center, b.size)]
        for a in extra:
            for b in boxes + [e for e in extra if e.name != a.name]:
                one, two = ends(a), ends(b)
                shared = [min(p[1], q[1]) - max(p[0], q[0]) for p, q in zip(one, two)]
                self.assertFalse(min(shared) > 1e-6, f"{a.name} lún vào {b.name}")
                for k in range(3):
                    same = min(abs(one[k][0] - two[k][0]), abs(one[k][1] - two[k][1])) < 1e-6
                    self.assertFalse(same and all(shared[m] > 1e-6 for m in range(3) if m != k), f"{a.name} / {b.name}")

    def test_the_closed_wall_looks_as_before(self):
        """Mảng tường mở được cộng phần còn lại đúng bằng tường cũ, cùng vật liệu."""
        old = next(b for b in layout.floor(changes.STOREY) if b.name == "tuong_tang4_dong_bac")
        new = [b for b in layout.build() if b.name in (old.name, changes.WALL_NAME)]
        self.assertEqual({b.material for b in new}, {old.material})
        self.assertAlmostEqual(sum(math.prod(b.size) for b in new), math.prod(old.size))
        self.assertEqual({(b.center[0], b.center[1], b.size[0], b.size[1]) for b in new},
                         {(old.center[0], old.center[1], old.size[0], old.size[1])})

    def test_draws_and_live_lights_stay_in_budget(self):
        data = json.loads((ROOT / "data/anomalies.json").read_text(encoding="utf-8"))["anomalies"]
        for level, night in itertools.product(range(4), range(6)):
            items = flatten.at_level(flatten.with_odd(self.items, *(a["id"] for a in data if a["night"] == night)), level)
            self.assertLess(sum(map(light.surfaces_of, items.values())), 1500, (level, night))
        for items in self.levels:
            live = [l for l in items.values() if l.kind in ("OmniLight3D", "SpotLight3D") and l.shown
                    and l.props.get("light_bake_mode") != "1"]
            self.assertLessEqual(len(live), 2)

    def test_sounds_come_from_where_nobody_walks(self):
        points = [tuple(map(float, p.split(","))) for p in
                  re.findall(r"Vector3\(([^)]*)\)", self.script.partition("const FAR_POINTS")[2].partition("]\n\n")[0])]
        self.assertGreaterEqual(len(points), 3)
        x, _, z = spawn()[9:]
        seen, _ = Player(body(self.levels[3])).explore(x, 0, z)
        for p in points:
            near = min(math.dist(p, (i * CELL, y + 1.6, j * CELL)) for (i, j), feet in seen.items() for y in feet)
            self.assertGreater(near, 1.5, p)
        self.assertGreaterEqual(float(re.search(r"^const QUIET_MIN := ([\d.]+)", self.script, re.M).group(1)), 30)

    def test_night_start_order(self):
        text = (ROOT / "src/main/main.gd").read_text(encoding="utf-8")
        start = text[text.index("func _start_night()"):text.index("func _open_book(")]
        self.assertLess(start.index("_player.respawn()"), start.index("_encroachment.set_level(level)"))
        self.assertIn("var level := _run.level()", start)
        self.assertEqual(text.count("set_level("), 1)           # công cụ thì đứng yên ở mức 0


class LevelNotesTest(unittest.TestCase):
    def test_one_sentence_per_level_is_the_text_of_the_content_file(self):
        part = (ROOT / "docs/noi-dung.md").read_text(encoding="utf-8").partition("## Câu thêm theo mức lấn")[2].partition("\n## ")[0]
        written = dict(re.findall(r'^- \*\*Mức (\d):\*\* "(.+?)"$', part, re.M))
        saved = json.loads((ROOT / "data/shift_notes.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["levels"], written)
        self.assertEqual(set(written), {"1", "2", "3"})
        for line in written.values():
            self.assertEqual((line.count("."), line[-1]), (1, "."))
            self.assertIn("khỏi chụp", line)
        self.assertTrue(all(note.endswith(" Bảy.") for note in saved["notes"]))
        for level, words in (("1", ["Đèn"]), ("2", ["Đèn", "cửa"]), ("3", ["Đèn", "cửa", "hành lang tầng 4"])):
            for word in words:
                self.assertIn(word, written[level])


if __name__ == "__main__":
    unittest.main()

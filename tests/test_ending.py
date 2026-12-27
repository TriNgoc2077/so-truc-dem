"""Hai kết thúc: câu chữ, đường nối node, lối ra và ô thư tới được, trời sáng, mức vẽ."""
import json
import math
import random
import re
import unittest

from tests.test_anomaly_scene import blockers, solids
from tests.test_encroachment import body
from tests.test_encroachment_light import DARK
from tests.test_walk import CELL, Player, gate_solids, spawn
from tools.levelgen import flatten, layout, light, lower
from tools.propgen import street

ROOT = flatten.ROOT
SRC = ROOT / "src"
STAY_LEVELS = (2, 3)                    # Ở lại chỉ xảy ra khi độ lấn quá 8


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class EndingTextTest(unittest.TestCase):
    def test_lines_are_in_the_code(self):
        part = read("docs/noi-dung.md").partition("## Câu chữ lúc kết thúc")[2].partition("\n## ")[0]
        written = re.findall(r'^- .+?: "(.+)"$', part, re.M)
        self.assertEqual(len(written), 12)
        code = "".join(read(f"src/{name}") for name in ("main/main.gd", "ending/ending_progress.gd",
                                                        "ending/end_screen.gd", "ending/end_screen.tscn"))
        for line in written:
            with self.subTest(line):
                self.assertIn(f'"{line}"', code)

    def test_notes_are_verbatim(self):
        content = read("docs/noi-dung.md")
        endings = json.loads(read("data/shift_notes.json"))["endings"]
        self.assertEqual(set(endings), {"roi_ca", "o_lai"})
        for own in endings.values():
            self.assertEqual(set(own), {"note", "aside"})
            for text in own.values():
                self.assertTrue(text == "" or f'"{text}"' in content, text)
        kinds = set(re.findall(r'^const (?:LEAVE|STAY) := &"(\w+)"$', read("src/ending/ending_progress.gd"), re.M))
        self.assertEqual(kinds, set(endings))

    def test_checklist_saves_lead_to_the_two_endings(self):
        rows = [json.loads(line) for line in re.findall(r'^\s*(\{"version".*"night": ?6.*\})\s*$',
                                                        read("docs/checklists/thu-o-nha.md"), re.M)]
        self.assertEqual([row["encroachment"] > 8 for row in rows], [False, True])
        known = {a["id"] for a in json.loads(read("data/anomalies.json"))["anomalies"]}
        for row in rows:
            self.assertEqual((row["version"], "ended" in row), (1, False))
            self.assertTrue(row["found"] and set(row["found"]) <= known)
            self.assertEqual(len(row["found"]), len(set(row["found"])))


class EndingWiringTest(unittest.TestCase):
    def test_night_undoes_the_ending(self):
        main = read("src/main/main.gd")
        night = main.partition("func _start_night()")[2].partition("\nfunc ")[0]
        for line in ("_ending.stop()", "_phone.enabled = true", "_book.finished = false"):
            self.assertIn(line, night)
        self.assertLess(night.index("_ending.stop()"), night.index("_encroachment.set_level(level)"))
        ending = main.partition("func _start_ending()")[2].partition("\nfunc ")[0]
        self.assertLess(ending.index("_player.respawn()"), ending.index("_ending.start("))
        self.assertIn('call_group("anomaly", "set_odd", false)', ending)
        for word in ("submit", "apply(", "found"):          # không gì trong kết thúc đổi được điểm
            self.assertNotIn(word, ending)

    def test_every_gate_is_in_the_group_that_is_opened(self):
        self.assertIn('[node name="AreaGate" type="Node3D" groups=["area_gate"]]', read("src/world/area_gate.tscn"))
        for path in ("src/main/main.gd", "src/ending/ending.gd"):
            self.assertIn('get_nodes_in_group("area_gate")', read(path))
        self.assertEqual(set(gate_solids()), {"hem", "nha_xe", "tang3", "tang4", "tang5", "san_thuong"})
        self.assertIn('const EXIT_AREA := &"hem"', read("src/ending/ending.gd"))

    def test_finishing_is_saved_before_the_end_screen(self):
        done = read("src/main/main.gd").partition("func _on_ending_finished()")[2].partition("\nfunc ")[0]
        self.assertLess(done.index("_run.ended = true"), done.index("_show_end_screen(_save_run())"))

    def test_a_failed_save_is_told_on_the_end_screen(self):
        main = read("src/main/main.gd")
        save = main.partition("func _save_run()")[2].partition("\n\n")[0]
        self.assertIn("_save_error = SaveFile.write_notice(SaveFile.write(_run))\n\treturn _save_problem()", save)
        self.assertIn("_end_screen.open(_run.found.size(), notice)", main)

    def test_end_buttons_wait_for_the_fade(self):
        screen = read("src/ending/end_screen.gd")
        opened = screen.partition("func open(")[2].partition("\nfunc ")[0]
        allowed = screen.partition("func _allow_buttons()")[2].partition("\nfunc ")[0]
        for button in ("_new_button", "_quit_button"):
            self.assertLess(opened.index(f"{button}.disabled = true"), opened.index("visible = true"))
            self.assertIn(f"{button}.disabled = false", allowed)
        self.assertLess(opened.index("tween_property("), opened.index("tween_callback(_allow_buttons)"))
        self.assertNotIn("grab_focus", opened)

    def test_only_the_desk_counts_as_reading_the_note(self):
        book = read("src/main/main.gd").partition("func _open_book(")[2].partition("\nfunc ")[0]
        self.assertIn("if can_submit:\n\t\t\t_ending.progress.read_note()", book)
        self.assertEqual(read("src/main/main.gd").count("read_note()"), 1)


class EndingSceneTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = flatten.building()
        cls.shown = flatten.with_mailbox(cls.items)
        exit_scene = flatten.scene(SRC / "ending/ending.tscn")
        shape = next(i for i in exit_scene.values() if i.kind == "CollisionShape3D")
        cls.low, cls.high = flatten.bounds(shape)
        cls.zone = exit_scene["NgoaiCong"].props
        start = spawn()[9:]
        cls.player = Player(body(cls.items))
        cls.seen, _ = cls.player.explore(start[0], 0, start[2])

    def inside(self, seen, margin=0.0):
        """Các ô mà chân người chơi nằm trong vùng lối ra."""
        return {(i, j) for (i, j), feet in seen.items() for y in feet
                if self.low[0] - margin <= i * CELL <= self.high[0] + margin and y <= self.high[1]
                and self.low[2] - margin <= j * CELL <= self.high[2] + margin}

    # --- Lối ra ---

    def test_exit_is_reachable_only_through_the_open_gate(self):
        self.assertEqual((self.zone["collision_layer"], self.zone["collision_mask"]), ("0", "4"))
        self.assertGreater(len(self.inside(self.seen)), 1000)
        x, _, z = spawn()[9:]
        shut = Player(body(self.items) + [gate_solids()["hem"]])
        seen, _ = shut.explore(x, 0, z)
        self.assertEqual(self.inside(seen, 0.3), set())

    def test_exit_is_not_touched_by_accident(self):
        self.assertGreater(self.low[2] - 0.3, 6.2 + 3)      # hơn 3 m sau cổng, tính cả bề dày người
        self.assertGreater(math.dist(spawn()[9:], (2.5, 0, self.low[2])), 1)
        # vùng này kín bề ngang: mọi chỗ đứng xa hơn mép gần đều đã ở trong
        past = {(i, j) for (i, j), feet in self.seen.items() if j * CELL > self.low[2] + 0.1
                and any(y < 1 for y in feet)}
        self.assertEqual(past - self.inside(self.seen, 0.3), set())

    # --- Ô thư ---

    def test_box_is_hidden_unbaked_and_in_the_gap(self):
        own = flatten.under(self.items, flatten.MAILBOX)
        self.assertFalse([p for p, i in own.items() if i.shown])
        for name in ("Hop/than", "Ten"):
            self.assertEqual(own[f"{flatten.MAILBOX}/{name}"].props.get("gi_mode"), "2", name)
        self.assertFalse([p for p, i in own.items() if i.kind == "CollisionShape3D"])
        x, y, z = lower.MAIL_GAP                             # tâm ô; gốc của mô hình ở mép dưới
        for a, b in zip(self.items[flatten.MAILBOX].frame[9:], (x, y - street.BOX_HIGH / 2, z)):
            self.assertAlmostEqual(a, b, 3)

    def test_name_fits_its_plate(self):
        label = self.items[f"{flatten.MAILBOX}/Ten"]
        size = float(label.props["pixel_size"])
        lines = label.props["text"].strip('"').split("\n")
        self.assertEqual(" ".join(lines), "Bảo vệ ca đêm")
        wide, high = street.PLATE_X[1] - street.PLATE_X[0], street.PLATE_Y[1] - street.PLATE_Y[0]
        self.assertLess(max(map(len, lines)) * 0.65 * 64 * size, wide)     # chữ rộng cỡ 0,55-0,65 lần cỡ chữ
        self.assertLess(len(lines) * 1.4 * 64 * size, high)
        x, y, z = (a - b for a, b in zip(label.frame[9:], self.items[flatten.MAILBOX].frame[9:]))
        self.assertAlmostEqual(x, sum(street.PLATE_X) / 2 - street.BOX_WIDE / 2 + 0.011, delta=0.002)
        self.assertAlmostEqual(y, street.BOX_HIGH / 2 + sum(street.PLATE_Y) / 2, delta=0.002)
        self.assertAlmostEqual(z, 0.1505 + street.PLATE_Z, delta=0.002)
        self.assertGreater(z, 0.1505 + street.PLATE_Z)

    def test_box_can_be_looked_at(self):
        reach = float(re.search(r"^const LOOK_DISTANCE := ([\d.]+)$", read("src/ending/ending_progress.gd"), re.M)[1])
        at = self.items[f"{flatten.MAILBOX}/Ten"].frame[9:]
        front = (at[0], at[1], at[2] + 0.03)
        walls = solids(self.items)
        spots = [(i, j) for (i, j), feet in self.seen.items() if any(abs(y) < 0.2 for y in feet)
                 and math.dist((i * CELL, 1.6, j * CELL), at) < reach and j * CELL > at[2] + 0.4
                 and not blockers(walls, (i * CELL, 1.6, j * CELL), front)]
        self.assertGreater(len(spots), 50)

    def test_box_name_is_lit(self):
        known, at = flatten.encroachment(), self.items[f"{flatten.MAILBOX}/Ten"].frame[9:]
        bake = light.bakes(self.items)[layout.block_of("tret")]
        n = (0, 0, 1)
        got = [a + b for a, b in zip(bake.direct(at, n), bake.indirect(at, n, 1200, random.Random(5)))]
        for level in STAY_LEVELS:
            self.assertGreater(max(got) * known["EXPOSURE"][level] * math.exp(-1.5 * known["FOG"][level]), DARK)

    # --- Trời sáng và mức vẽ ---

    def test_dawn_starts_from_the_scene_and_is_brighter(self):
        air = flatten.scene(SRC / "main/main.tscn")["MoiTruong"].props["@environment"].props
        dawn = flatten.dawn()
        self.assertGreater(dawn["EXPOSURE"], 1)
        self.assertTrue(0.5 < dawn["SATURATION"] <= 1)
        for key, name in (("FOG_ON_SKY", "fog_sky_affect"), ("SKY_ENERGY", "background_energy_multiplier"),
                          ("AMBIENT_ENERGY", "ambient_light_energy")):
            self.assertGreater(dawn[key], float(air.get(name, 1.0)), name)
        for key, name in (("FOG_COLOR", "fog_light_color"), ("AMBIENT_COLOR", "ambient_light_color")):
            before = [float(v) for v in re.findall(r"[\d.]+", air[name])][:3]
            self.assertTrue(all(a > b for a, b in zip(dawn[key], before)), name)
        # mọi giá trị đi qua lerp từ số đã đọc trong cảnh, nên ở 0 thì trả lại đúng như cũ
        script = read("src/world/encroachment.gd")
        for own in set(re.findall(r"^\t(_air\.\w+) = .*DAWN_", script, re.M)) - {"_air.fog_density"}:     # bảng FOG[0] là số trong cảnh
            self.assertRegex(script, rf"= {re.escape(own)}\b", own)

    def test_only_encroachment_changes_the_environment(self):
        for path in SRC.rglob("*.gd"):
            if path.name != "encroachment.gd":
                self.assertNotRegex(path.read_text(encoding="utf-8"),
                                    r"(tonemap_exposure|adjustment_\w+|fog_\w+|ambient_light_\w+|background_energy_multiplier) = ", path)

    def test_no_new_light_and_draws_stay_low(self):
        self.assertNotIn("Light3D", read("src/ending/ending.tscn"))
        self.assertEqual(len(light.lights(self.shown)), len(light.lights(self.items)))
        for level in STAY_LEVELS:
            made = light.budget(flatten.at_level(self.shown, level))
            self.assertLess(sum(surfaces for _, surfaces, _ in made.values()) + light.draws_beside(), 1500, level)


class FilmTest(unittest.TestCase):
    def test_sightlines(self):
        from tools.levelgen import geometry as g
        items = flatten.building()
        walls = solids(items)
        code = read("src/ending/loss_film.gd")

        def points(name):
            line = re.search(rf"^const {name} := (.+)$", code, re.M)[1]
            return [tuple(map(float, p.split(","))) for p in re.findall(r"Vector3\(([^)]+)\)", line)]

        seat, window = points("SEAT")[0], points("WINDOW")[0]
        chair = items["san/Do/ghe_truc"].frame[9:]
        self.assertEqual(seat[::2], chair[::2])
        self.assertLess(items["san/BanTruc"].frame[11], seat[2])
        self.assertTrue(g.GUARD_WINDOW[0] < window[0] == seat[0] < g.GUARD_WINDOW[1])
        self.assertTrue(g.GUARD_WINDOW_Y[0] < seat[1] < g.GUARD_WINDOW_Y[1])
        self.assertLess(window[2], g.GUARD_Z[0] - g.WALL)
        self.assertLess(seat[2] + .5, g.GUARD_Z[1])
        eyes, feet = points("EYES"), points("FEET")
        self.assertEqual([p[1] for p in feet], [g.FLOOR_5, g.FLOOR_3, 0])
        distances = [math.dist(a, b) for a, b in zip(eyes, feet, strict=True)]
        self.assertTrue(distances[0] > distances[1] > distances[2])
        for eye, (x, y, z) in zip(eyes + [seat], feet + [window]):
            self.assertTrue(g.WELL_Z < z < g.HALL_Z)
            self.assertFalse(blockers(walls, eye, (x, y + 1.35, z)))


if __name__ == "__main__":
    unittest.main()

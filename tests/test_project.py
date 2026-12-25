import re
import tempfile
import unittest
from pathlib import Path

from tools.check import project_check
from tools.levelgen.layout import AREAS, BLOCKS, block_of

ROOT = Path(__file__).resolve().parents[1]

PROJECT = """[application]
run/main_scene="res://main.tscn"

[input]
jump={
"deadzone": 0.2
}
"""
SUB = """[gd_scene format=3]

[node name="Root" type="Node3D"]

[node name="Body" type="Node3D" parent="."]

[node name="Leaf" type="Node3D" parent="Body"]
"""
MAIN = """[gd_scene format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]
[ext_resource type="PackedScene" path="res://sub.tscn" id="2"]
[ext_resource type="Script" path="res://thing.gd" id="3"]

[sub_resource type="BoxShape3D" id="shape"]

[node name="Main" type="Node3D"]
script = ExtResource("1")

[node name="Area" parent="." instance=ExtResource("2")]

[node name="Extra" type="CollisionShape3D" parent="Area/Body/Leaf"]
shape = SubResource("shape")

[node name="Thing" type="Node" parent="."]
script = ExtResource("3")
"""
GD = """extends Node3D
# $Missing và res://missing.png trong chú thích thì không tính
@onready var _thing: Thing = $Thing

func _f(event: InputEvent) -> void:
\tprint($Area/Body/Leaf/Extra, $"Area/Body", get_node("Area"), "giá $Missing")
\tprint(event.is_action_pressed("jump"), event.is_action_pressed("ui_cancel"))
\tprint(Input.get_vector("jump", "jump", &"jump",
\t\t\t"jump"), 10 % 3)
"""
THING = "class_name Thing\nextends Node\n"


class CheckTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name, text in (("project.godot", PROJECT), ("main.tscn", MAIN),
                           ("sub.tscn", SUB), ("main.gd", GD), ("thing.gd", THING)):
            self.write(name, text)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def edit(self, name, old, new):
        text = (self.root / name).read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.write(name, text.replace(old, new, 1))

    def assertError(self, *parts):
        errors = project_check.check(self.root)
        self.assertTrue(any(all(p in e for p in parts) for e in errors),
                        f"thiếu lỗi {parts} trong {errors}")
        self.assertEqual(len(errors), 1, errors)

    def test_good_project(self):
        self.assertEqual(project_check.check(self.root), [])

    def test_missing_res_path_in_scene(self):
        self.edit("main.tscn", "res://thing.gd", "res://Thing.gd")     # sai hoa thường
        errors = project_check.check(self.root)
        self.assertTrue(any("res://Thing.gd" in e for e in errors), errors)

    def test_missing_res_path_in_script(self):
        self.edit("thing.gd", "extends Node\n", 'extends Node\nvar p := "res://gone.png"\n')
        self.assertError("thing.gd", "res://gone.png")

    def test_missing_res_path_in_project(self):
        self.edit("project.godot", "res://main.tscn", "res://gone.tscn")
        self.assertError("project.godot", "res://gone.tscn")

    def test_missing_res_path_in_resource(self):
        self.write("m.tres", '[gd_resource type="Material" format=3]\n\n'
                   '[ext_resource type="Texture2D" path="res://gone.png" id="1"]\n')
        self.assertError("m.tres", "res://gone.png")

    def test_duplicate_id(self):
        self.edit("main.tscn", '[sub_resource type="BoxShape3D" id="shape"]',
                  '[sub_resource type="BoxShape3D" id="shape"]\n\n'
                  '[sub_resource type="BoxShape3D" id="shape"]')
        self.assertError("main.tscn", "trùng", "shape")

    def test_id_characters_godot_rejects(self):
        self.edit("main.tscn", 'id="shape"', 'id="shape_0.5"')
        self.edit("main.tscn", 'SubResource("shape")', 'SubResource("shape_0.5")')
        self.assertError("main.tscn", "shape_0.5", "ký tự")

    def test_id_characters_in_resource_file(self):
        self.write("m.tres", '[gd_resource type="Material" format=3]\n\n'
                   '[ext_resource type="Script" path="res://thing.gd" id="1-a"]\n')
        self.assertError("m.tres", "1-a", "ký tự")

    def test_undeclared_sub_resource(self):
        self.edit("main.tscn", 'SubResource("shape")', 'SubResource("khac")')
        self.assertError("main.tscn", "khac")

    def test_undeclared_ext_resource(self):
        self.edit("main.tscn", 'script = ExtResource("3")', 'script = ExtResource("9")')
        errors = project_check.check(self.root)
        self.assertTrue(any('"9"' in e for e in errors), errors)

    def test_missing_parent(self):
        self.edit("main.tscn", 'parent="Area/Body/Leaf"', 'parent="Area/Body/Gone"')
        errors = project_check.check(self.root)
        self.assertTrue(any("Area/Body/Gone" in e and "parent" in e for e in errors), errors)

    def test_override_of_missing_node(self):
        self.edit("main.tscn", '[node name="Thing"',
                  '[node name="Gone" parent="Area"]\n\n[node name="Thing"')
        self.assertError("main.tscn", "Area/Gone")

    def test_override_of_instanced_node_is_fine(self):
        self.edit("main.tscn", '[node name="Thing"',
                  '[node name="Leaf" parent="Area/Body" index="0"]\n\n[node name="Thing"')
        self.assertEqual(project_check.check(self.root), [])

    def test_missing_input_action(self):
        self.edit("main.gd", 'is_action_pressed("jump")', 'is_action_pressed("jmup")')
        self.assertError("main.gd", "jmup")

    def test_missing_action_in_get_vector(self):
        self.edit("main.gd", '\t"jump")', '\t"nhay")')
        self.assertError("main.gd", "nhay")

    def test_missing_dollar_path(self):
        self.edit("main.gd", "$Area/Body/Leaf/Extra", "$Area/Body/Extra")
        self.assertError("main.gd", "Area/Body/Extra")

    def test_missing_quoted_path_and_get_node(self):
        self.edit("main.gd", '$"Area/Body"', '$"Area/Bodi"')
        self.assertError("main.gd", "Area/Bodi")
        self.edit("main.gd", '$"Area/Bodi"', '$"Area/Body"')
        self.edit("main.gd", 'get_node("Area")', 'get_node("Are")')
        self.assertError("main.gd", "Are")

    def test_path_is_relative_to_the_scripted_node(self):
        self.edit("thing.gd", "extends Node\n",
                  'extends Node\n@onready var a := $"../Area/Body"\n')
        self.assertEqual(project_check.check(self.root), [])
        self.edit("thing.gd", "../Area/Body", "Area/Body")
        self.assertError("thing.gd", "Area/Body")

    def test_wrong_class_at_path(self):
        self.edit("main.gd", "Thing = $Thing", "Thing = $Area")
        self.assertError("main.gd", "Thing", "Area")

    def test_headers_written_by_the_editor(self):
        self.edit("main.tscn", "[gd_scene format=3]",
                  '[gd_scene format=3 uid="uid://abc"]')
        self.edit("main.tscn", 'path="res://main.gd"', 'uid="uid://def" path="res://main.gd"')
        self.edit("main.tscn", '[node name="Thing" type="Node" parent="."]',
                  '[node name="Thing" type="Node" parent="." unique_id=123 '
                  'groups=["a", "b]"] node_paths=PackedStringArray("target")]\n'
                  'ten = "dòng 1\n[node name=\\"Ma\\" parent=\\"X\\"]"\n'
                  'mang = [\n[1], 2]')
        self.assertEqual(project_check.check(self.root), [])

    def test_instance_cycle_does_not_recurse_forever(self):
        self.edit("sub.tscn", '[node name="Root" type="Node3D"]',
                  '[ext_resource type="PackedScene" path="res://main.tscn" id="1"]\n\n'
                  '[node name="Root" type="Node3D"]\n\n'
                  '[node name="Loop" parent="." instance=ExtResource("1")]')
        errors = project_check.check(self.root)
        self.assertTrue(any("vòng" in e for e in errors), errors)

    def test_hidden_directories_are_skipped(self):
        self.write(".godot/x.gd", 'var p := "res://gone"\n')
        self.assertEqual(project_check.check(self.root), [])


class RepoTest(unittest.TestCase):
    def text(self, path):
        return (ROOT / path).read_text(encoding="utf-8")

    def test_repo_is_clean(self):
        self.assertEqual(project_check.check(ROOT), [])

    def assertOneLightmap(self, main_text, scenes):
        """Đọc theo thuộc tính: Godot thêm uid, unique_id vào đầu mục mỗi khi lưu lại."""
        def read(text):
            return project_check.sections(*project_check.mask(text, project_check.CFG_TOKEN)), \
                project_check.mask(text, project_check.CFG_TOKEN)[1]

        parts, strings = read(main_text)
        nodes = [p for p in parts if p.kind == "node"]
        lightmaps = [(p.attrs["name"], p.attrs.get("parent")) for p in nodes
                     if p.attrs.get("type") == "LightmapGI"]
        self.assertEqual(lightmaps, [("LightmapGI", "KhuNha")])
        # LightmapGI bake mọi node dưới cha của nó: khối riêng phải nằm ngoài KhuNha
        self.assertEqual(set(BLOCKS) - {"KhuNha"}, {AREAS["nha_xe"], AREAS["hem"]})
        paths = {p.attrs["id"]: p.attrs["path"] for p in parts if p.kind == "ext_resource"}
        for area, name in AREAS.items():
            child, = [p for p in nodes if p.attrs["name"] == name
                      and p.attrs.get("parent") == ("KhuNha" if block_of(area) == "KhuNha" else ".")]
            ident = project_check.reference(child.attrs.get("instance", ""), strings)
            self.assertEqual(paths.get(ident), f"res://scenes/areas/{area}.tscn")
            inner, _ = read(scenes[area])
            self.assertIn(f"res://scenes/generated/{area}.tscn",
                          [p.attrs["path"] for p in inner if p.kind == "ext_resource"])
            root = next(p for p in inner if p.kind == "node")
            self.assertEqual((root.attrs["name"], root.attrs.get("type")), (name, "Node3D"))
            inside = [(p.attrs["name"], p.attrs.get("parent")) for p in inner if p.kind == "node"
                      and p.attrs.get("type") == "LightmapGI"]
            self.assertEqual(inside, [] if block_of(area) == "KhuNha" else [("LightmapGI", ".")])
        self.assertNotIn("scenes/generated", main_text)

    def test_one_lightmap_beside_the_areas(self):
        main = self.text("src/main/main.tscn")
        scenes = {a: self.text(f"scenes/areas/{a}.tscn") for a in AREAS}
        self.assertOneLightmap(main, scenes)
        saved = lambda text: re.sub(r"^(\[node .*)\]$", r"\1 unique_id=123]", text, flags=re.M)
        self.assertOneLightmap(saved(main), {a: saved(t) for a, t in scenes.items()})
        with self.assertRaises(AssertionError):
            self.assertOneLightmap(main + '\n[node name="Hai" type="LightmapGI" parent="."]\n',
                                   scenes)
        nested = main.replace('[node name="NhaXe" parent="."', '[node name="NhaXe" parent="KhuNha"')
        self.assertNotEqual(nested, main)
        with self.assertRaises((AssertionError, ValueError)):       # bake hai lần
            self.assertOneLightmap(nested, scenes)

    def test_checklist_numbers_match_repo(self):
        checklist = self.text("docs/checklists/thu-o-nha.md")
        tests = sum(len(re.findall(r"^func test_", p.read_text(encoding="utf-8"), re.M))
                    for p in (ROOT / "tests").glob("test_*.gd"))
        loaded = sum(1 for top in ("src", "scenes", "assets")
                     for p in (ROOT / top).rglob("*") if p.suffix in (".gd", ".tscn", ".tres"))
        self.assertEqual(set(re.findall(r"\bPASS (\d+)", checklist)), {str(tests)})
        self.assertEqual(set(re.findall(r"\bLOAD OK (\d+)", checklist)), {str(loaded)})

    def test_reference_photo_counts_match_the_list(self):
        photos = str(len(re.findall(r'\{"slug":', self.text("src/night/reference_photos.gd"))))
        checklist = self.text("docs/checklists/thu-o-nha.md")
        for phrase in (r"REFERENCE OK (\d+)", r"(\d+) ảnh nằm trong\s+`assets\\reference",
                       r"(\d+) ảnh `assets\\reference", r"Ảnh đối chiếu \(gửi kèm (\d+) file\)"):
            with self.subTest(phrase):
                self.assertEqual(re.findall(phrase, checklist), [photos])

    def test_script_for_windows_powershell(self):
        raw = (ROOT / "tools" / "kiem_tra.ps1").read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), "PowerShell 5.1 cần BOM")
        self.assertIn("ket-qua.txt", self.text(".gitignore").split())

    def test_summary_keeps_every_bench_line(self):
        script = self.text("tools/kiem_tra.ps1")
        wanted = re.search(r"\$mau = '(.+)'", script).group(1)
        bench = self.text("src/debug/bench.gd")
        made = re.findall(r'"(BENCH\S* [^"]*)"', bench)
        self.assertEqual(made, ["BENCH avg_fps=%.1f low1_fps=%.1f vram_mb=%.0f",
                                "BENCH_KHU ten=%s avg_fps=%.1f low1_fps=%.1f"])
        for line in made:
            self.assertRegex(line, wanted)
        done = re.search(r"'--path \. -- --bench' '(.+?)'", script).group(1)
        last = re.findall(r'area = &"(\w+)"', bench)[-1]     # khu đo sau cùng mới tính là xong
        self.assertRegex(made[1].replace("%s", last), done)
        self.assertNotRegex(made[0], done)
        self.assertNotRegex(made[1].replace("%s", "san"), done)


if __name__ == "__main__":
    unittest.main()

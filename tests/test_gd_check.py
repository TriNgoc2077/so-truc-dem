import re
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.check import gd_check

ROOT = Path(__file__).resolve().parents[1]

PROJECT = '[input]\njump={\n"deadzone": 0.2\n}\n'
SCENE = """[gd_scene format=3]

[ext_resource type="Script" path="res://thing.gd" id="1"]

[node name="Root" type="Node3D" node_paths=PackedStringArray("other") groups=["things"]]
script = ExtResource("1")
speed = 2.0
other = NodePath("Leaf")

[node name="Leaf" type="Node3D" parent="."]

[node name="Zone" type="Area3D" parent="."]
"""
THING = """class_name Thing
extends Node3D

signal told(what: String, loud: bool)
signal done

@export var speed := 1.0
@export var other: Node3D

var _names: Array[String] = []
var _table := {}

@onready var _leaf: Node3D = $Leaf
@onready var _zone: Area3D = $Zone


func _init(_start := 0) -> void:
\tpass


func _ready() -> void:
\t_zone.body_entered.connect(_on_body.bind(true))
\tdone.connect(_stop)
\ttold.connect(func(what: String, _loud: bool) -> void: print(what))
\ttold.emit("a", false)
\tget_tree().call_group("things", "add", 1, 2)


func _process(delta: float) -> void:
\tspeed += delta


static func add(a: int, b: int, c := 0) -> int:
\treturn a + b + c


func _on_body(body: Node3D, inside: bool) -> void:
\tif body == _leaf and inside:
\t\tdone.emit()


func _stop() -> void:
\tvar total := add(1, 2)
\tvar first: Variant = _table["a"]
\tvar thing := Thing.new(3)
\tthing._stop()
\tfor name_of_one in _names:
\t\tprint(name_of_one.length(), total, first)
"""


class SnippetTest(unittest.TestCase):
    def check(self, *swaps, scene=(), more={}):
        """Lỗi của dự án nhỏ sau khi thay từng cặp (cũ, mới)."""
        texts = {"thing.gd": THING, "thing.tscn": SCENE, "project.godot": PROJECT, **more}
        for name, pairs in (("thing.gd", swaps), ("thing.tscn", scene)):
            for old, new in pairs:
                self.assertEqual(texts[name].count(old), 1, old)
                texts[name] = texts[name].replace(old, new)
        with tempfile.TemporaryDirectory() as folder:
            for name, text in texts.items():
                (Path(folder) / name).write_text(text, encoding="utf-8")
            return gd_check.check(folder)

    def assertCaught(self, part, *swaps, scene=()):
        errors = self.check(*swaps, scene=scene)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(part, errors[0])

    def test_good_code_is_clean(self):
        self.assertEqual(self.check(), [])

    def test_node_paths(self):
        self.assertCaught('"Lea" không có', ("= $Leaf", "= $Lea"))
        self.assertCaught("không phải Area3D", ("= $Zone", "= $Leaf"))
        self.assertCaught("extends Node3D", scene=[('name="Root" type="Node3D"', 'name="Root" type="Control"')])

    def test_calls(self):
        self.assertCaught("add() nhận 2 đến 3", ("add(1, 2)", "add(1)"))
        self.assertCaught("add() nhận 2 đến 3", ("add(1, 2)", "add(1, 2, 3, 4)"))
        self.assertCaught("Thing.new() nhận", ("Thing.new(3)", "Thing.new(3, 4)"))
        self.assertCaught("không có _stap", ("thing._stop()", "thing._stap()"))
        self.assertCaught("không phải static", ("thing._stop()", "Thing._stop()"))

    def test_signals(self):
        self.assertCaught("đưa 1 đối số", ("_on_body.bind(true)", "_on_body"))
        self.assertCaught("đưa 3 đối số", ("bind(true)", "bind(true, 1)"))
        self.assertCaught("không có hàm nhận tín hiệu stop", ("connect(_stop)", "connect(stop)"))
        self.assertCaught("emit() cần 2", ('emit("a", false)', 'emit("a")'))
        self.assertCaught("lambda nhận 1", ("func(what: String, _loud: bool)", "func(what: String)"))

    def test_unknown_native_names_are_not_reported(self):
        player = ("extends Node3D\n", "extends AudioStreamPlayer3D\n")
        scene = [('name="Root" type="Node3D"', 'name="Root" type="AudioStreamPlayer3D"')]
        self.assertEqual(self.check(player, ("connect(_stop)", "connect(play)"), scene=scene), [])

    def test_resource_exports_and_inner_classes(self):
        self.assertEqual(self.check(
            ("@export var other: Node3D", "@export var other: Data"),
            ("signal done\n", "signal done\n\nclass Inner:\n\tvar _own := 1\n\tfunc _go(_x: int) -> int:\n\t\treturn _own + _x\n\n"),
            scene=[('NodePath("Leaf")', 'SubResource("d")')], more={"data.gd": "class_name Data\nextends Resource\n"}), [])

    def test_connection_sections(self):
        good = '[connection signal="body_entered" from="Zone" to="." method="_on_body" binds= [true]]\n'
        leaf = '[node name="Zone" type="Area3D" parent="."]\n'
        self.assertEqual(self.check(scene=[(leaf, leaf + good)]), [])
        self.assertCaught("đưa 1 đối số", scene=[(leaf, leaf + good.replace(" binds= [true]", ""))])
        self.assertCaught("không có hàm _on", scene=[(leaf, leaf + good.replace("_on_body", "_on"))])

    def test_scene_properties(self):
        self.assertCaught("thiếu other trong node_paths",
                          scene=[(' node_paths=PackedStringArray("other")', "")])
        self.assertCaught('không có node "Lea"', scene=[('NodePath("Leaf")', 'NodePath("Lea")')])
        self.assertCaught("không phải float", scene=[("speed = 2.0", 'speed = "2"')])
        self.assertCaught("sped không có", scene=[("speed = 2.0", "sped = 2.0")])
        self.assertCaught("zone_id không có", scene=[("speed = 2.0", "zone_id = 2.0")])
        self.assertEqual(self.check(scene=[("speed = 2.0", "visible = false\nmetadata/a = 1")]), [])
        self.assertCaught("speed không phải @export", ("@export var speed", "var speed"))

    def test_names_in_strings(self):
        self.assertCaught('nhóm "thing" không có', ('call_group("things"', 'call_group("thing"'))
        self.assertCaught("nhận 1 đối số", ('"add", 1, 2)', '"add", 1)'))

    def test_group_calls_to_engine_methods(self):
        for call in ('"hide"', '"set_process", false', '"play"', '"set_visible", true'):
            self.assertEqual(self.check(('"add", 1, 2)', call + ")")), [])
        self.assertCaught("addd()", ('"add", 1, 2)', '"addd", 1, 2)'))

    def test_misspelled_signals(self):
        self.assertCaught("Area3D không có tín hiệu body_enterd", ("_zone.body_entered", "_zone.body_enterd"))
        self.assertCaught("không có tín hiệu donne", ("\t\tdone.emit()", "\t\tdonne.emit()"))
        self.assertCaught("không có tín hiệu tree_exitd", ("done.connect(_stop)", "tree_exitd.connect(_stop)"))
        for good in ("_zone.tree_exiting", "_zone.body_shape_entered", "tree_exiting", "get_tree().process_frame"):
            self.assertEqual(self.check(("done.connect(_stop)", f"{good}.connect(_stop.unbind(4))")), [])

    def test_virtuals(self):
        self.assertCaught("_process phải có 1", ("_process(delta: float)", "_process()"), ("speed += delta", "pass"))
        self.assertCaught("có phải là _process", ("func _process", "func _proccess"))

    def test_names(self):
        self.assertCaught("_leef chưa được khai báo", ("body == _leaf", "body == _leef"))
        self.assertCaught("trùng tên với thành viên của Node", ("signal done\n", "signal done\nvar owner := 1\n"))
        self.assertCaught("khai báo hai lần", ("signal done\n", "signal done\nvar _names := 1\n"))

    def test_variant_inference(self):
        for value in ('_table["a"]', '_table.get("a")', "_names.back()", 'JSON.parse_string("1")', "max(1, 2)"):
            self.assertCaught("Variant", ('first: Variant = _table["a"]', f"first := {value}"))
        for value in ('int(_table["a"])', '_table["a"] as int', "_names[0]", "maxi(1, 2)"):
            self.assertEqual(self.check(('first: Variant = _table["a"]', f"first := {value}")), [])
        for value in ('_table["a"] == 1', '1 + _table["a"]', '_table.get("a") > 2'):
            self.assertCaught("Variant", ('first: Variant = _table["a"]', f"first := {value}"))
        for value in ('_table["a"] == 1 and true', 'not _table["a"]', '_table.size() == 1', "_names.size() + 1",
                      '_table.get("a") == null', '_table["a"] != null'):
            self.assertEqual(self.check(('first: Variant = _table["a"]', f"first := {value}")), [])

    def test_inference_from_an_untyped_function(self):
        untyped = ("c := 0) -> int:", "c := 0):")
        self.assertCaught("Variant", untyped)
        self.assertEqual(self.check(untyped, ("total := add", "total: int = add")), [])

    def test_types(self):
        self.assertCaught("đưa String vào chỗ cần int", ("add(1, 2)", 'add(1, "2")'))
        self.assertCaught("null không phải int", ("add(1, 2)", "add(1, null)"))
        self.assertCaught("đưa String vào chỗ cần int", ("return a + b + c", 'return "a"'))
        self.assertEqual(self.check(("add(1, 2)", "add(1.0, true)")), [])

    def test_returns_and_static(self):
        self.assertCaught("không trả về int", ("return a + b + c", "print(a, b, c)"))
        self.assertCaught("return không khớp", ("\t\tdone.emit()", "\t\treturn 1"))
        self.assertCaught("static không dùng được speed", ("a + b + c", "a + b + c + int(speed)"))


class RealProjectTest(unittest.TestCase):
    """Dự án thật phải sạch, và từng lỗi cấy vào nó phải bị bắt."""

    @classmethod
    def setUpClass(cls):
        cls.project = gd_check.run(ROOT)

    def test_clean(self):
        self.assertEqual(list(dict.fromkeys(self.project.errors)), [])

    def test_it_really_looked(self):
        for kind, least in {"đường dẫn node": 150, "lời gọi": 600, "connect": 25, "emit": 4, "hàm ảo": 30,
                            "@export trong cảnh": 60, "nhóm": 10, "bus": 3, "kiểu suy ra": 100}.items():
            self.assertGreaterEqual(self.project.seen[kind], least, kind)
        self.assertTrue(any(self.project.glb.values()), "không đọc được .glb nào")

    def test_area_cull_places(self):
        """AreaCull ghép đường dẫn lúc chạy, tính từ node cha của nó."""
        text = (ROOT / "src/world/area_cull.gd").read_text(encoding="utf-8")
        places = re.findall(r'&"\w+": \^"([^"]+)"', text)
        parts = re.findall(r'\^"(\w+)"', re.search(r"const PARTS.*", text).group())
        self.assertTrue(places and parts)
        scene = self.project.scene("src/main/main.tscn")
        for place in places:
            for part in parts:
                self.assertIn(f"{place}/{part}", scene.nodes)
        # Hai tầng ẩn cả probe: probe còn hiện mà tầng đang ẩn thì chụp ra ảnh thiếu.
        probe = re.search(r'^const PROBE := \^"(\w+)"$', text, re.M).group(1)
        floors = re.findall(r'&"(\w+)"', re.search(r"^const WITH_PROBE.*", text, re.M).group())
        self.assertEqual(floors, ["tang3", "tang4"])
        for floor in floors:
            self.assertIn(f"KhuNha/{floor.capitalize()}/{probe}", scene.nodes)

    def test_planted_mistakes(self):
        plants = [
            ("src/fx/spin.gd", "$canh", "$canhh", "canhh"),
            ("src/fx/tv_screen.gd", "$man_hinh", "$than/man", "than/man"),
            ("src/world/encroachment.gd", "Do/cua_404", "Do/cua_904", "cua_904"),
            ("src/world/encroachment.gd", '"../NhaXe/PhanChieu"', '"../NhaXe/Phan"', "NhaXe/Phan"),
            ("src/world/area_gate.gd", '"Cong/la"', '"Cong/laa"', "Cong/laa"),
            ("src/player/phone_camera.gd", "set_raised.bind(false)", "set_raised", "set_raised() nhận 1"),
            ("src/fx/rain_muffle.gd", 'BUS := &"Mua"', 'BUS := &"Mu"', 'bus "Mu"'),
            ("src/debug/debug_odd.gd", '"set_odd", odd', '"set_ood", odd', "set_ood"),
            ("src/player/player.tscn", '[node name="Flashlight"', '[node name="Flash"', "Flashlight"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("src", "scenes", "assets"):
                shutil.copytree(ROOT / name, root / name)
            for name in ("project.godot", "default_bus_layout.tres"):
                shutil.copy(ROOT / name, root / name)
            for name, old, new, part in plants:
                text = (root / name).read_text(encoding="utf-8")
                self.assertTrue(old in text, f"mẫu cấy lỗi đã cũ: {name} không còn {old!r}; "
                                             "đổi chuỗi trong test_planted_mistakes")
                (root / name).write_text(text.replace(old, new, 1), encoding="utf-8")
            errors = gd_check.check(root)
        for name, _, _, part in plants:
            self.assertTrue(any(part in error for error in errors), f"{name}: {part}\n" + "\n".join(errors))


if __name__ == "__main__":
    unittest.main()

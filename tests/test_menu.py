import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class MenuWiringTest(unittest.TestCase):
    def test_tools_never_reach_the_menu_or_the_settings(self):
        ready = read("src/main/main.gd").partition("func _ready()")[2].partition("\nfunc ")[0]
        tools, _, play = ready.partition("\t\treturn\n")
        self.assertIn("if _tool_mode:", tools)
        for name in ("_menu", "SettingsApply"):
            self.assertNotIn(name, tools)
            self.assertIn(name, play)

    def test_walk_mode_skips_the_menu(self):
        self.assertIn("'--path . -- --choi'", read("tools/kiem_tra.ps1"))
        self.assertIn('args.has("--choi")', read("src/main/main.gd"))

    def test_interface_scales_but_tools_keep_their_size(self):
        self.assertIn('window/stretch/mode="canvas_items"\nwindow/stretch/aspect="expand"\n', read("project.godot"))
        # chụp đối chiếu và đo phải đúng 1920x1080 dù cửa sổ có hình dạng nào
        for tool in ("bench", "capture_reference"):
            self.assertIn("content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP\n", read(f"src/debug/{tool}.gd"))

    def test_menu_is_drawn_last_and_hidden_in_photos(self):
        nodes = re.findall(r'^\[node name="(\w+)".* parent="GiaoDien"', read("src/main/main.tscn"), re.M)
        self.assertEqual(nodes[-1], "GameMenu")
        self.assertIn('[node name="GiaoDien" type="CanvasLayer" parent="." groups=["hide_in_photo"]]',
                      read("src/main/main.tscn"))

    def test_quitting_the_start_menu_saves_nothing(self):
        save = read("src/main/main.gd").partition("func _save_on_quit()")[2].partition("\nfunc ")[0]
        self.assertLess(save.index("_log == null"), save.index("SaveFile.write("))

    def test_blocked_saving_replaces_the_quit_warning(self):
        main = read("src/main/main.gd")
        self.assertEqual(main.count("QUIT_WARNING"), 2)         # hằng số và _quit_warning()
        self.assertEqual(main.count("_quit_warning()"), 4)

    def test_options_open_from_the_end_screen(self):
        main = read("src/main/main.gd")
        self.assertIn("_end_screen.settings.connect(_on_end_settings)", main)
        self.assertIn("_menu.settings_closed.connect(_end_screen.return_from_settings)", main)

    def test_rain_muffle_still_finds_its_filter_first(self):
        layout = read("default_bus_layout.tres")
        self.assertIn('bus/1/effect/0/effect = SubResource("loc_mua")', layout)
        self.assertIn('bus/1/effect/1/effect = SubResource("to_mua")', layout)


if __name__ == "__main__":
    unittest.main()

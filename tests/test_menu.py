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

    def test_menu_is_drawn_last_and_hidden_in_photos(self):
        nodes = re.findall(r'^\[node name="(\w+)".* parent="GiaoDien"', read("src/main/main.tscn"), re.M)
        self.assertEqual(nodes[-1], "GameMenu")

    def test_rain_muffle_still_finds_its_filter_first(self):
        layout = read("default_bus_layout.tres")
        self.assertIn('bus/1/effect/0/effect = SubResource("loc_mua")', layout)
        self.assertIn('bus/1/effect/1/effect = SubResource("to_mua")', layout)


if __name__ == "__main__":
    unittest.main()

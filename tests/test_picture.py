"""Cấu hình hình trong project.godot, và những chỗ trong script phải khớp với nó."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def setting(section, key):
    """Giá trị của `key` trong [section] của project.godot; None nếu không đặt."""
    part = re.search(rf"^\[{section}\]\n(.*?)(?=^\[|\Z)", read("project.godot"), re.M | re.S).group(1)
    found = re.search(rf"^{re.escape(key)}=(.+)$", part, re.M)
    return found and found.group(1)


def body(script, name):
    return read(script).partition(f"func {name}(")[2].partition("\n\n\n")[0]


class PictureTest(unittest.TestCase):
    def test_every_probe_has_a_place_and_no_more_than_needed(self):
        # Hết chỗ thì Godot 4.8 không dọn chỗ cũ (light_storage.cpp), probe dư không chụp được; mà mỗi chỗ
        # tốn hơn 6 MB VRAM.
        probes = sum(path.read_text(encoding="utf-8").count('type="ReflectionProbe"')
                     for folder in ("scenes", "src") for path in (ROOT / folder).rglob("*.tscn"))
        self.assertGreaterEqual(probes, 8)
        count = int(setting("rendering", "reflections/reflection_atlas/reflection_count"))
        self.assertLessEqual(probes, count)
        self.assertLessEqual(count, 16)

    def test_dark_gradients_are_dithered(self):
        self.assertEqual(setting("rendering", "anti_aliasing/quality/use_debanding"), "true")


if __name__ == "__main__":
    unittest.main()

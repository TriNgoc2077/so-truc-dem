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

    def test_window_fits_a_full_hd_desktop_but_tools_stay_at_1080p(self):
        self.assertEqual(setting("display", "window/size/window_width_override"), "1600")
        self.assertEqual(setting("display", "window/size/window_height_override"), "900")
        self.assertEqual(setting("display", "window/size/viewport_width"), "1920")      # cỡ gốc của giao diện
        self.assertEqual(setting("display", "window/size/viewport_height"), "1080")
        # Ở chế độ VIEWPORT cỡ hình là content_scale_size, không theo cửa sổ.
        for tool, size in (("bench", "Vector2i(1920, 1080)"), ("capture_reference", "RENDER_SIZE")):
            text = read(f"src/debug/{tool}.gd")
            self.assertIn(f"content_scale_size = {size}\n", text)
            self.assertIn("content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT\n", text)
        self.assertIn("const RENDER_SIZE := Vector2i(1920, 1080)\n", read("src/debug/capture_reference.gd"))


if __name__ == "__main__":
    unittest.main()

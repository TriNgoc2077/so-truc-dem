"""Cấu hình hình trong project.godot, và những chỗ trong script phải khớp với nó."""
import math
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

    def test_default_antialiasing_is_the_one_in_the_project(self):
        """--bench và --capture-reference không qua SettingsApply nên chỉ thấy project.godot."""
        item = re.search(r'&"antialias": \{.*?"default": (\d), "names": \[(.*?)\]', read("src/settings/game_settings.gd"), re.S)
        table = re.search(r"const ANTIALIAS\b.*?\n\]", read("src/settings/settings_apply.gd"), re.S).group()
        levels = re.findall(r'"screen": Viewport\.(\w+), "msaa": Viewport\.(\w+)', table)
        self.assertEqual(len(levels), item.group(2).count('"') // 2)
        screen, msaa = levels[int(item.group(1))]
        # số của enum: doc/classes/Viewport.xml bản 4.8
        numbers = {"SCREEN_SPACE_AA_DISABLED": 0, "SCREEN_SPACE_AA_FXAA": 1, "SCREEN_SPACE_AA_SMAA": 2,
                   "MSAA_DISABLED": 0, "MSAA_2X": 1}
        self.assertEqual(numbers[screen], int(setting("rendering", "anti_aliasing/quality/screen_space_aa") or 0))
        self.assertEqual(numbers[msaa], int(setting("rendering", "anti_aliasing/quality/msaa_3d") or 0))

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

    def test_all_options_fit_without_scrolling(self):
        """Cao ảo luôn ít nhất 1080 (canvas_items, expand), nên đủ chỗ ở 1080 là đủ ở mọi cỡ cửa sổ."""
        menu, page = read("src/menu/game_menu.tscn"), read("src/menu/settings_page.tscn")

        def number(text, node, key):
            part = text.partition(f'[node name="{node}"')[2].partition("\n[node")[0]
            return float(re.search(rf"^{key} = ([\d.]+)$", part, re.M).group(1))

        def line(size):         # phông có sẵn của Godot: phần trên 2189/2048, phần dưới 600/2048
            return math.ceil(size * 2189 / 2048) + math.ceil(size * 600 / 2048)

        def margins(style):
            part = menu.partition(f'id="{style}"')[2].partition("[sub_resource")[0]
            return sum(float(v) for v in re.findall(r"content_margin_(?:top|bottom) = ([\d.]+)", part))

        gap = "theme_override_constants/separation"
        button = line(int(re.search(r"default_font_size = (\d+)", menu).group(1))) + margins("nut")
        room = 1080 * (number(menu, "Trang", "anchor_bottom") - number(menu, "Trang", "anchor_top")) - margins("giay")
        room -= line(number(menu, "TenGame", "theme_override_font_sizes/font_size")) + number(menu, "Cot", gap)
        room -= number(page, "TrangTuyChon", gap) + button      # hàng nút dưới cùng
        rows = len(re.findall(r'^\t&"\w+": \{"label"', read("src/settings/game_settings.gd"), re.M))
        self.assertGreaterEqual(rows, 13)
        self.assertGreaterEqual(room - (rows * button + (rows - 1) * number(page, "Danh", gap)), 10)


class SmoothWalkTest(unittest.TestCase):
    PLAYER = "src/player/player.gd"

    def test_head_moves_every_frame_before_anyone_reads_the_camera(self):
        self.assertIn("process_priority = -1", body(self.PLAYER, "_ready"))
        self.assertIn("Engine.get_physics_interpolation_fraction()", body(self.PLAYER, "_process"))
        self.assertNotIn("_head.global", body(self.PLAYER, "_process"))     # sai số dồn dần làm nghiêng đầu
        # Docs 4.8 (Engine.physics_jitter_fix): tự nội suy thì phải tắt; nội suy của cả dự án thì không bật.
        self.assertEqual(float(setting("physics", "common/physics_jitter_fix")), 0.0)
        self.assertNotIn("physics_interpolation", read("project.godot"))

    def test_last_position_is_taken_before_moving(self):
        step = body(self.PLAYER, "_physics_process")
        self.assertLess(step.index("_from = global_position"), step.index("move_and_slide()"))

    def test_respawn_does_not_slide_across_the_map(self):
        reset = body(self.PLAYER, "respawn")
        self.assertLess(reset.index("_crouch = 0.0"), reset.index("place(_start_transform, _start_head_rotation)"))
        place = body(self.PLAYER, "place")
        moved, taken, said = (place.index(part) for part in (
            "global_transform = at", "_from = global_position", "respawned.emit()"))
        self.assertTrue(moved < taken < said)
        self.assertLess(place.index("_head.position = _eye()"), said)


if __name__ == "__main__":
    unittest.main()

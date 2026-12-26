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

    def test_failed_save_is_remembered_until_the_next_save(self):
        main = read("src/main/main.gd")
        body = lambda name: main.partition(f"func {name}(")[2].partition("\n\n\n")[0]
        self.assertIn("return _save_block if _save_block != \"\" else _save_error", body("_save_problem"))
        self.assertIn("_save_problem()", body("_quit_warning"))
        # ghi được thì write_notice trả về "", tức là quên lỗi cũ
        self.assertIn("_save_error = SaveFile.write_notice(SaveFile.write(_run))", body("_save_run"))
        self.assertIn('_save_error = ""', body("_start_new_run"))       # câu đó nói về lượt cũ
        self.assertIn("_save_problem() if _ending.running else _quit_warning()", body("_input"))
        ending = body("_start_ending")
        self.assertIn("var problem := _save_problem()\n", ending)
        self.assertIn('_resume_hint.text = RESUME_TEXT if problem == "" else RESUME_TEXT + "\\n" + problem\n', ending)

    def test_messages_wait_behind_the_menu_and_the_book(self):
        main = read("src/main/main.gd")
        self.assertIn("if _message_left > 0.0 and not (_menu.visible or _book.visible):", main)
        end = main.partition("func _show_end_screen(")[2].partition("\nfunc ")[0]
        self.assertIn("_message_left = 0.0", end)

    def test_opening_the_book_drops_only_the_reminder_it_answers(self):
        book = read("src/main/main.gd").partition("func _open_book(")[2].partition("\nfunc ")[0]
        self.assertIn("if _message.text == BOOK_FULL or (can_submit and _message.text == EndingProgress.HINT_NOTE):\n"
                      "\t\t_message.visible = false\n\t\t_message_left = 0.0\n", book)

    def test_debug_photo_is_written_after_the_flash_is_drawn(self):
        save = read("src/debug/debug_odd.gd").partition("func _save(")[2]
        self.assertLess(save.index("await RenderingServer.frame_post_draw"), save.index("save_png("))

    def test_options_open_from_the_end_screen(self):
        main = read("src/main/main.gd")
        self.assertIn("_end_screen.settings.connect(_on_end_settings)", main)
        self.assertIn("_menu.settings_closed.connect(_end_screen.return_from_settings)", main)

    def test_rain_muffle_still_finds_its_filter_first(self):
        layout = read("default_bus_layout.tres")
        self.assertIn('bus/1/effect/0/effect = SubResource("loc_mua")', layout)
        self.assertIn('bus/1/effect/1/effect = SubResource("to_mua")', layout)


class HelpTest(unittest.TestCase):
    def setUp(self):
        self.menu = read("src/menu/game_menu.gd")
        self.text = re.search(r'^const HELP := "(.+)"$', self.menu, re.M).group(1)

    def test_keys_match_the_input_map(self):
        project = read("project.godot")
        for words, action, event in (("Giữ chuột phải: giơ điện thoại", "phone", '"button_index":2,'),
                                     ("Chuột trái: chụp", "shoot", '"button_index":1,'),
                                     ("F: đèn pin", "flashlight", '"physical_keycode":70,'),
                                     ("Ctrl: ngồi", "crouch", '"physical_keycode":4194326,'),
                                     ("Shift: chạy", "run", '"physical_keycode":4194325,'),
                                     ("Tab: sổ trực", "log_book", '"physical_keycode":4194306,')):
            with self.subTest(action):
                self.assertIn(words, self.text)
                self.assertIn(event, re.search(rf"^{action}=\{{(.+?)^\}}", project, re.M | re.S).group(1))

    def test_shown_on_the_first_shift_and_in_the_menu(self):
        main = read("src/main/main.gd")
        night = main.partition("func _start_night()")[2].partition("\nfunc ")[0]
        self.assertIn("_tutorial = TutorialSteps.new() if _flow.night == 0 else null", night)
        self.assertIn("_help.visible = playing and _tutorial != null", main)
        self.assertIn("_help.text = _tutorial.hint()", main)
        for step in ("NOTE", "PHOTO", "CROUCH", "MARK", "SUBMIT"):
            self.assertIn("TutorialSteps.Step." + step, main)
        self.assertIn("_help.visible = run == null or not run.is_over()\n", self.menu)
        self.assertIn("_help.text = HELP", self.menu)
        # con trực tiếp của GiaoDien, cả lớp đó ẩn lúc chụp
        self.assertIn('[node name="HuongDan" type="Label" parent="GiaoDien"]', read("src/main/main.tscn"))
        self.assertIn('[node name="HuongDan" type="Label" parent="Trang/Cot/Chinh"]', read("src/menu/game_menu.tscn"))

    def test_wording_is_listed_for_the_owner(self):
        waiting = read("docs/noi-dung.md").partition("## Chi tiết do agent thêm")[2].partition("\n## ")[0]
        for line in self.text.split("\\n"):
            self.assertIn(line, waiting)


class DisabledButtonTest(unittest.TestCase):
    def theme_users(self, path):
        """Cảnh có theme mà nút trong cảnh `path` dùng: chính nó, hoặc cảnh đặt nó vào."""
        if "\ntheme = " in read(path):
            return {path}
        found = set()
        for scene in (ROOT / "src").rglob("*.tscn"):
            name = scene.relative_to(ROOT).as_posix()
            if f'path="res://{path}"' in read(name):
                found |= self.theme_users(name)
        return found

    def test_every_theme_can_draw_the_buttons_it_disables(self):
        scenes = set()
        for script in (ROOT / "src").rglob("*.gd"):
            if re.search(r"\.disabled = ", script.read_text(encoding="utf-8")):
                scenes |= self.theme_users(script.with_suffix(".tscn").relative_to(ROOT).as_posix())
        self.assertEqual(scenes, {"src/ending/end_screen.tscn", "src/ui/log_book.tscn"})
        for scene in scenes:
            with self.subTest(scene):
                self.assertIn("\nButton/styles/disabled = SubResource(", read(scene))
                self.assertIn("\nButton/colors/font_disabled_color = Color(", read(scene))


if __name__ == "__main__":
    unittest.main()

import configparser
import re
import unittest
import zlib
from fnmatch import fnmatchcase
from pathlib import Path

from tools.assetgen import icon

ROOT = Path(__file__).resolve().parents[1]
PRESETS = ROOT / "export_presets.cfg"


def presets():
    """{tên bản xuất: (phần chung, phần options)}. Giá trị chuỗi bỏ ngoặc kép."""
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    parser.read_string(PRESETS.read_text(encoding="utf-8"))

    def values(section):
        return {key: value.strip('"') for key, value in parser[section].items()}
    return {values(s)["name"]: (values(s), values(f"{s}.options"))
            for s in parser.sections() if not s.endswith(".options")}


def excluded(path, preset):
    return any(fnmatchcase(path, pattern.strip()) for pattern in preset["exclude_filter"].split(","))


def runtime_texts():
    """Các file game đọc lúc chạy, đã bỏ chú thích."""
    files = [ROOT / "project.godot", ROOT / "default_bus_layout.tres"]
    for folder in ("src", "scenes", "assets", "data"):
        files += [p for p in (ROOT / folder).rglob("*")
                  if p.suffix in (".gd", ".tscn", ".tres", ".gdshader", ".json")]
    for path in files:
        mark = "#" if path.suffix == ".gd" else "//" if path.suffix == ".gdshader" else ";"
        lines = path.read_text(encoding="utf-8").splitlines()
        yield path, "\n".join(line for line in lines if not line.lstrip().startswith(mark))


class ExportTest(unittest.TestCase):
    def test_presets(self):
        found = presets()
        self.assertEqual(sorted(found), ["Linux", "Windows"])
        self.assertEqual(found["Windows"][0]["platform"], "Windows Desktop")
        self.assertEqual(found["Linux"][0]["platform"], "Linux")
        for preset, options in found.values():
            self.assertEqual(preset["export_filter"], "all_resources")
            self.assertEqual(preset["include_filter"], "data/*.json")
            self.assertEqual(preset["encrypt_pck"], "false")
            self.assertEqual(options["binary_format/architecture"], "x86_64")
            self.assertEqual(options["binary_format/embed_pck"], "false")

    def test_runtime_files_do_not_use_excluded_paths(self):
        texts = list(runtime_texts())
        for preset, _ in presets().values():
            for path, text in texts:
                for target in re.findall(r'res://([^"\'\s)]*)', text):
                    self.assertFalse(excluded(target, preset), f"{path.name} dùng res://{target}")

    def test_classes_from_tests_are_not_used_by_the_game(self):
        names = set()
        for path in (ROOT / "tests").glob("*.gd"):
            names |= set(re.findall(r"^class_name\s+(\w+)", path.read_text(encoding="utf-8"), re.M))
        for path, text in runtime_texts():
            for name in names:
                self.assertIsNone(re.search(rf"\b{name}\b", text), f"{path.name} dùng {name}")

    def test_photos_and_baked_light_are_kept(self):
        for preset, _ in presets().values():
            for path in ("assets/reference/hem.jpg", "src/main/main.lmbake", "src/main/main0.exr",
                         "scenes/areas/hem.lmbake", "data/anomalies.json", "src/debug/bench.gd"):
                self.assertFalse(excluded(path, preset), path)
            for path in ("tests/run_tests.gd", "tools/assetgen/manifest.json", "docs/noi-dung.md"):
                self.assertTrue(excluded(path, preset), path)

    def test_script_names_both_presets(self):
        data = (ROOT / "tools" / "xuat_ban.ps1").read_bytes()
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"), "PowerShell 5.1 cần BOM")
        text = data.decode("utf-8-sig")
        for name, (preset, _) in presets().items():
            self.assertIn(f"'{name}'", text)
            self.assertIn(preset["export_path"].replace("/", "\\"), text)
        self.assertNotRegex(text, r"(?i)butler|https?://api|Invoke-WebRequest|Invoke-RestMethod")

    def test_script_lists_what_must_exist_before_export(self):
        text = (ROOT / "tools" / "xuat_ban.ps1").read_text(encoding="utf-8-sig")
        photos = (ROOT / "src" / "night" / "reference_photos.gd").read_text(encoding="utf-8")
        for slug in re.findall(r'"slug": "(\w+)"', photos):
            self.assertIn(f"'{slug}'", text)
        scenes = [p for folder in ("src", "scenes") for p in (ROOT / folder).rglob("*.tscn")
                  if 'type="LightmapGI"' in p.read_text(encoding="utf-8")]
        self.assertGreaterEqual(len(scenes), 4)
        for scene in scenes:
            bake = scene.relative_to(ROOT).with_suffix(".lmbake").as_posix().replace("/", "\\")
            self.assertIn(f"'{bake}'", text)

    def test_linux_script_does_the_same_job(self):
        text = (ROOT / "tools" / "xuat_ban.sh").read_text(encoding="utf-8")
        for name, (preset, _) in presets().items():
            _, folder, binary = preset["export_path"].split("/")
            self.assertIn(f"xuat {name} {folder} {binary}\n", text)
        for name in ("LICENSE.md", "CREDITS.md", "LICENSES", "GIAY-PHEP-GODOT.txt", "HUONG-DAN-CHOI.txt"):
            self.assertIn(name, text)
        self.assertNotIn("README", text)
        self.assertNotRegex(text, r"butler|curl|wget|https?://")

    def test_player_zip_has_licences_but_not_the_repo_readme(self):
        text = (ROOT / "tools" / "xuat_ban.ps1").read_text(encoding="utf-8-sig")
        self.assertNotIn("README", text.split("$muc = @{}")[1])
        for name in ("LICENSE.md", "CREDITS.md", "LICENSES", "GIAY-PHEP-GODOT.txt", "HUONG-DAN-CHOI.txt"):
            self.assertIn(name, text.split("$muc = @{}")[1])

    def test_icon_is_reproducible(self):
        def parts(data):
            # So ảnh đã giải nén: zlib mỗi máy có thể nén ra byte khác nhau.
            at, head, packed = 8, b"", b""
            while at < len(data):
                size = int.from_bytes(data[at:at + 4], "big")
                name, body = data[at + 4:at + 8], data[at + 8:at + 8 + size]
                head += body if name == b"IHDR" else b""
                packed += body if name == b"IDAT" else b""
                at += 12 + size
            return head, zlib.decompress(packed)
        for path, data in icon.generate().items():
            self.assertEqual(parts(data), parts((ROOT / path).read_bytes()))
        # Godot ghi lại file .import khi nhập, nên chỉ soát các dòng script viết ra còn đó.
        lines = (ROOT / f"{icon.PATH}.import").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(set(icon.icon_import(icon.PATH).splitlines()), set(lines))
        self.assertIn(f'config/icon="res://{icon.PATH}"',
                      (ROOT / "project.godot").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

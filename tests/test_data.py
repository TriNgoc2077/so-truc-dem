import collections
import copy
import json
import re
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "anomalies.json"
NOTES = DATA.with_name("shift_notes.json")
CONTENT = DATA.parents[1] / "docs" / "noi-dung.md"


def problems(data):
    """Các luật của danh sách sai lệch; danh sách rỗng nghĩa là đạt."""
    found = []
    areas, items = data["areas"], data["anomalies"]
    if len(items) != 20:
        found.append(f"cần 20 mục, có {len(items)}")
    ids = collections.Counter(a["id"] for a in items)
    found += [f"id trùng: {i}" for i, n in ids.items() if n > 1]
    found += [f"{a['id']}: khu lạ {a['area']}" for a in items if a["area"] not in areas]
    found += [f"{a['id']}: đêm {a['night']}" for a in items if a["night"] not in range(1, 6)]
    for night in range(1, 6):
        mine = [a for a in items if a["night"] == night]
        if len(mine) != 4:
            found.append(f"đêm {night}: cần 4 mục, có {len(mine)}")
        used = {a["area"] for a in mine}
        if len(used) not in (2, 3):
            found.append(f"đêm {night}: cần 2 hoặc 3 khu, có {len(used)}")
        found += [f"đêm {night}: khu {u} chưa mở"
                  for u in sorted(used) if u in areas and areas[u]["opens"] > night]
    compare = sum(a["compare"] is True for a in items)
    if compare != 6:
        found.append(f"cần 6 mục compare, có {compare}")
    return found


class AnomalyDataTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(DATA.read_text(encoding="utf-8"))

    def test_data_follows_rules(self):
        self.assertEqual(problems(self.data), [])

    def test_rules_catch_broken_data(self):
        def broken(change):
            data = copy.deepcopy(self.data)
            change(data["anomalies"], data["areas"])
            return " | ".join(problems(data))

        def one_area_per_night(items, _):
            for a in items[:4]:
                a["area"] = "tang2"

        cases = {
            "cần 20": lambda items, _: items.pop(),
            "id trùng": lambda items, _: items[1].update(id=items[0]["id"]),
            "cần 4": lambda items, _: items[0].update(night=2),
            "2 hoặc 3": one_area_per_night,
            "chưa mở": lambda _, areas: areas["nha_xe"].update(opens=2),
            "khu lạ": lambda items, _: items[0].update(area="mai"),
            "compare": lambda items, _: items[0].update(compare=True),
        }
        for message, change in cases.items():
            with self.subTest(message):
                self.assertIn(message, broken(change))


class ShiftNotesTest(unittest.TestCase):
    def test_papers_match_story(self):
        spec = CONTENT.parent / "superpowers/specs/2026-12-27-cot-truyen.md"
        rows = re.findall(r'### (\w+) \(đêm (\d), (\w+)\) "(.*?)"\n(.*?)\n\n',
                          spec.read_text(encoding="utf-8"), re.S)
        expected = [dict(id=key, night=int(n), place=place, title=title, text=text)
                    for key, n, place, title, text in rows]
        self.assertEqual(len(expected), 14)
        self.assertEqual(json.loads(DATA.with_name("papers.json").read_text(encoding="utf-8")), expected)

    def test_notes_are_the_quoted_text_of_the_content_file(self):
        part = CONTENT.read_text(encoding="utf-8").partition("## Ghi chú nhận ca")[2].partition("\n## ")[0]
        written = re.findall(r'^- \*\*.+?:\*\* "(.+?)"', part, re.M)
        self.assertEqual(len(written), 6)               # ca làm quen và 5 đêm
        self.assertEqual(json.loads(NOTES.read_text(encoding="utf-8"))["notes"], written)

    def test_asides_are_the_text_after_the_quote(self):
        part = CONTENT.read_text(encoding="utf-8").partition("## Ghi chú nhận ca")[2].partition("\n## ")[0]
        written = re.findall(r'^- \*\*Đêm (\d):\*\* ".+?" (.+)$', part, re.M)
        self.assertEqual(json.loads(NOTES.read_text(encoding="utf-8"))["asides"], dict(written))
        self.assertEqual([night for night, _ in written], ["5"])


class SaveTextTest(unittest.TestCase):
    def test_save_and_album_lines_are_in_the_code(self):
        part = CONTENT.read_text(encoding="utf-8").partition("## Câu chữ khi lưu game và trong album")[2]
        written = re.findall(r'^- .+?: "(.+)"$', part.partition("\n## ")[0], re.M)
        self.assertEqual(len(written), 16)
        src = DATA.parent.parent / "src"
        code = "".join((src / name).read_text(encoding="utf-8") for name in
                       ("night/save_file.gd", "main/main.gd", "ui/album.gd", "ui/album.tscn"))
        for line in written:
            with self.subTest(line):
                self.assertIn(line, code.replace('\\"', '"'))


if __name__ == "__main__":
    unittest.main()

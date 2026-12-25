"""Tiếng riêng của từng khu (scenes/areas/am_thanh.tscn): đúng khu, nhỏ hơn bước chân, không chỉ vào sai lệch."""
import math
import re
import unittest

from tests.test_assetgen import db, samples_of
from tools.assetgen import audio, build
from tools.levelgen import flatten, zones

SCENE = flatten.ROOT / "scenes/areas/am_thanh.tscn"
# Bước chân nhỏ nhất: đỉnh -14 dBFS, trừ 1,5 dB ngẫu nhiên (src/audio/footsteps.gd).
QUIETEST_STEP = -15.5
# node -> khu nghe nó, theo từng chỗ phát; None là tiếng ở xa ngoài khu nhà.
WHERE = {"Tivi": ["tang3"], "Mai": ["san_thuong"], "De": ["san"], "TuLanh": ["tret"], "NoiNuocLeo": ["hem"],
         "XeMayXa": [None, None, None], "GiotNuoc": ["tang4", "tang4"], "ThachSung": ["san", "san", "san"],
         "TonLong": ["hem", "nha_xe", "tang5"]}
# Nồi nước lèo nằm trên xe hủ tiếu: tiếng như nhau dù xe có bóng hay không.
NEAR_ANOMALY_OK = {("NoiNuocLeo", "hu_tieu_khong_bong")}


def players():
    """{tên: (tiếng, thuộc tính, [chỗ phát])}"""
    text = SCENE.read_text(encoding="utf-8")
    made = {}
    for block in text.split("\n\n"):
        head = re.match(r'\[node name="(\w+)" type="AudioStreamPlayer3D"', block)
        if not head:
            continue
        props = dict(line.split(" = ", 1) for line in block.splitlines()[1:])
        stream = re.search(r'ExtResource\("(\w+)"\)', props["stream"]).group(1)
        flat = re.search(r"\((.*)\)", props.get("points", props["transform"])).group(1)
        values = [float(v) for v in flat.split(",")]
        if "points" not in props:
            values = values[9:]
        made[head.group(1)] = (stream, props, [tuple(values[i:i + 3]) for i in range(0, len(values), 3)])
    return made


def gap_to_area(point, area):
    """(khoảng cách tới khối của khu, tính cả độ cao tai 1,6 m)."""
    best = math.inf
    for (x0, x1), (z0, z1), base in zones.volumes()[area]:
        near = (min(max(point[0], x0), x1), base + 1.6, min(max(point[2], z0), z1))
        best = min(best, math.dist(point, near))
    return best


class AreaSoundTest(unittest.TestCase):
    def test_every_emitter_is_listed(self):
        self.assertEqual({name: len(made[2]) for name, made in players().items()},
                         {name: len(areas) for name, areas in WHERE.items()})

    def test_loops_play_by_themselves_and_shots_wait(self):
        for name, (stream, props, _) in players().items():
            with self.subTest(name):
                if stream in audio.LOOPS:
                    self.assertEqual(props.get("autoplay"), "true")
                    self.assertNotIn("points", props)
                else:
                    self.assertNotIn("autoplay", props)
                    low, high = float(props["min_wait"]), float(props["max_wait"])
                    self.assertTrue(5 <= low < high)

    def test_quieter_than_footsteps(self):
        for name, (stream, props, _) in players().items():
            with self.subTest(name):
                peak = db(max(map(abs, samples_of((build.AUDIO / f"{stream}.wav").read_bytes()))))
                # max_db chặn trên cả khi đứng sát
                self.assertEqual(props["max_db"], props["volume_db"])
                self.assertLessEqual(peak + float(props["max_db"]), QUIETEST_STEP - 6)

    def test_heard_in_the_right_area(self):
        for name, (_, props, points) in players().items():
            for point, area in zip(points, WHERE[name]):
                with self.subTest(name, point=point):
                    far = float(props["max_distance"])
                    if area is None:
                        self.assertGreater(max(abs(point[0]) - 12, -point[2] - 20), 0)
                    else:
                        self.assertLess(gap_to_area(point, area), 0.7 * far)

    def test_indoor_sounds_do_not_carry_across_the_building(self):
        for name in ("Tivi", "TuLanh"):
            self.assertLessEqual(float(players()[name][1]["max_distance"]), 5)

    def test_keeps_away_from_anomalies(self):
        items = flatten.building()
        aims = {path.split("/")[-2]: item.frame[9:] for path, item in items.items() if path.endswith("/Diem")}
        self.assertEqual(len(aims), 20)
        for name, (_, _, points) in players().items():
            for point in points:
                for anomaly, at in aims.items():
                    if (name, anomaly) not in NEAR_ANOMALY_OK:
                        self.assertGreater(math.dist(point, at), 3.0, f"{name} {point} {anomaly}")

    def test_main_has_one_instance(self):
        text = (flatten.ROOT / "src/main/main.tscn").read_text(encoding="utf-8")
        self.assertEqual(text.count("res://scenes/areas/am_thanh.tscn"), 1)


if __name__ == "__main__":
    unittest.main()

"""Tiếng riêng của từng khu (scenes/areas/am_thanh.tscn): đúng khu, nhỏ hơn bước chân, không chỉ vào sai lệch."""
import math
import re
import unittest

from tests.test_assetgen import db, samples_of
from tools.assetgen import audio, build
from tools.levelgen import flatten, geometry as g, zones

SCENE = flatten.ROOT / "scenes/areas/am_thanh.tscn"
# Bước chân nhỏ nhất: đỉnh -14 dBFS, trừ 1,5 dB ngẫu nhiên (src/audio/footsteps.gd).
QUIETEST_STEP = -15.5
# node -> khu nghe nó, theo từng chỗ phát; None là tiếng ở xa ngoài khu nhà.
WHERE = {"Tivi": ["tang3"], "Mai": ["san_thuong"], "De": ["san"], "TuLanh": ["tret"], "NoiNuocLeo": ["hem"],
         "XeMayXa": [None, None, None], "GiotNuoc": ["tang4", "tang4"], "ThachSung": ["san", "san", "san"],
         "TonLong": ["hem", "nha_xe", "tang5"]}
# Nồi nước lèo nằm trên xe hủ tiếu: tiếng như nhau dù xe có bóng hay không.
NEAR_ANOMALY_OK = {("NoiNuocLeo", "hu_tieu_khong_bong")}
# Tiếng của riêng một tầng: sang tầng kề phải nhỏ đi thấy rõ (Godot không chặn âm qua sàn).
ONE_FLOOR = ("Tivi", "TuLanh", "GiotNuoc")


def rooms_holding(point):
    """Các khu mà điểm này nằm lọt trong lòng phòng, theo tường thật; rỗng là trong tường hay ngoài nhà."""
    x, y, z = point
    if g.GARAGE_X < x < -g.HALL_X - g.WALL and abs(z) < g.HALL_Z and y < g.GARAGE_HIGH:
        return {"nha_xe"}
    if g.GUARD_X[0] < x < g.GUARD_X[1] and g.GUARD_Z[0] < z < g.GUARD_Z[1] and y < g.GUARD_HIGH:
        return {"san"}
    if abs(x) < g.ALLEY_X and g.HALL_Z + g.WALL < z < g.ALLEY_END:
        return {"hem"}
    core = abs(x) < g.HALL_X and abs(z) < g.HALL_Z
    flat = abs(x) < g.APARTMENT_X and g.APARTMENT_Z < z <= -g.HALL_Z and y > g.STOREY
    if not (core or flat):
        return set()
    storey = int(y // g.STOREY) + 1
    if storey == 1:
        return {"san", "tret"}
    return {f"tang{storey}"} if storey in g.FLOORS else {"san_thuong"}


def level(props, point, ear):
    """Độ lớn (dB, chưa tính bộ lọc) theo cách Godot giảm âm: nghịch đảo khoảng cách, chặn ở max_db,
    rồi nhân thêm 1 - d / max_distance."""
    d = max(math.dist(point, ear), 0.1)
    far = float(props["max_distance"])
    if d >= far:
        return -math.inf
    near = float(props["volume_db"]) + 20 * math.log10(float(props["unit_size"]) / d)
    return min(near, float(props["max_db"])) + 20 * math.log10(1 - d / far)


def loudest(props, point, area, storeys_away):
    """Chỗ nghe to nhất khi đứng trong khu `area`, hay đúng chỗ đó ở tầng cách `storeys_away`."""
    best = -math.inf
    for (x0, x1), (z0, z1), base in zones.volumes()[area]:
        ear = base + 1.6 + storeys_away * g.STOREY
        if ear < 0:
            continue
        xs = [x0 + (x1 - x0) * k / 60 for k in range(61)] + [min(max(point[0], x0), x1)]
        zs = [z0 + (z1 - z0) * k / 60 for k in range(61)] + [min(max(point[2], z0), z1)]
        best = max(best, max(level(props, point, (x, ear, z)) for x in xs for z in zs))
    return best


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
                    # thiếu script thì không bao giờ phát; script phải đứng trước các biến của nó
                    keys = list(props)
                    self.assertEqual(props.get("script"), 'ExtResource("thua")')
                    self.assertLess(keys.index("script"), keys.index("points"))

    def test_outdoor_sounds_are_muffled_indoors(self):
        for name, (_, props, _) in players().items():
            self.assertEqual(props.get("bus"), None if name in ONE_FLOOR else '&"Mua"', name)

    def test_not_inside_a_room_of_another_area(self):
        for name, (_, _, points) in players().items():
            for point, area in zip(points, WHERE[name]):
                held = rooms_holding(point)
                self.assertTrue(not held or area in held, f"{name} {point} nằm trong {held}")

    def test_one_floor_away_is_much_quieter(self):
        for name in ONE_FLOOR:
            _, props, points = players()[name]
            for point, area in zip(points, WHERE[name]):
                own = loudest(props, point, area, 0)
                self.assertGreater(own, -30, name)
                for away in (-1, 1):
                    with self.subTest(name, point=point, away=away):
                        self.assertGreaterEqual(own - loudest(props, point, area, away), 8)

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
        aims = {ident: [items[path].frame[9:] for path in own.targets] for ident, own in flatten.anomalies(items).items()}
        self.assertEqual(len(aims), 20)
        for name, (_, _, points) in players().items():
            for point in points:
                for anomaly, at in aims.items():
                    if (name, anomaly) not in NEAR_ANOMALY_OK:
                        self.assertGreater(min(math.dist(point, p) for p in at), 3.0, f"{name} {point} {anomaly}")

    def test_main_has_one_instance(self):
        text = (flatten.ROOT / "src/main/main.tscn").read_text(encoding="utf-8")
        self.assertEqual(text.count("res://scenes/areas/am_thanh.tscn"), 1)


if __name__ == "__main__":
    unittest.main()

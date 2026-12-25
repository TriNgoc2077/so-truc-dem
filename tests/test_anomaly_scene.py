"""Sai lệch và biển số trong scenes/areas: đúng id, nối đúng node, hai trạng thái khác nhau, chụp tới được."""
import json
import math
import re
import unittest
from pathlib import Path

from tools.levelgen import flatten, glb_info, layout, light

ROOT = Path(__file__).resolve().parents[1]
FRAME = 0.9, 50, 16 / 9                 # phần giữa khung ảnh, góc đứng và tỉ lệ của phone_camera.gd
HIGH = {"san": 0, "tret": 0, "nha_xe": 0, "hem": 0, "tang2": layout.FLOOR_2, "tang3": layout.FLOOR_3,
        "tang4": layout.FLOOR_4, "tang5": layout.FLOOR_5, "san_thuong": layout.ROOF}

# Chỗ đứng hợp lý để chụp (x, z), mắt cao 1,6 m trên sàn của khu.
STANDS = {"so_phong_trung": (5.0, -4.4), "dep_quay_ra": (0.0, 4.4), "di_anh_nhin": (-0.6, -10.0),
          "xe_tren_tran": (-14.5, 0.0), "mieu_lua_xanh": (-1.6, 0.2), "bang_tin_ngay_mai": (-1.9, 4.2),
          "chau_cay_nguoc": (-2.6, 4.5), "mat_cua_304": (0.8, -4.5), "thang_may_tang_6": (1.6, -4.3),
          "dau_chan_tran": (0.2, -4.9), "ghe_quay_tuong": (0.2, -7.4), "tivi_thay_ban": (-0.3, -8.4)}
# Chưa đặt: đêm 4 và 5. Đặt cái nào thì bỏ nó khỏi đây và thêm chỗ đứng ở trên.
MISSING = {"so_503_nguoc", "mam_com_them_bat", "quan_ao_nguoc_gio", "bon_nuoc_dau_tay",
           "hu_tieu_khong_bong", "ao_mua_ngoi", "cay_bang_doi_cho", "bong_nguoi_ban_truc"}

# Chỗ lạ không cần có trong ảnh: chỉ cần thấy vật ở chỗ cũ là đủ so (cây bàng sang tận góc kia của sân).
ONLY_NORMAL = {"cay_bang_doi_cho"}
SMALLEST = 0.08                         # cạnh dài nhất của vật so với chiều cao ảnh

LOOKS = ("glb", "MeshInstance3D", "Label3D")


def eye_of(ident, area):
    x, z = STANDS[ident]
    return (x, HIGH[area] + 1.6, z)


def solids(items, skip=()):
    """[(đường dẫn, góc nhỏ, góc lớn)] của các khối chặn tia chụp ảnh (lớp 1) đang bật, trừ những gì dưới `skip`.

    Mặt dốc cầu thang nghiêng nên không tính bằng hộp bao."""
    found = []
    for path, item in items.items():
        if item.kind != "CollisionShape3D" or item.props.get("disabled") == "true":
            continue
        body = items[path.rpartition("/")[0]]
        if body.kind != "StaticBody3D" or body.props.get("collision_layer", "1") != "1" \
                or abs(item.frame[1]) > 1e-6 or path.endswith("/Than/Chan") \
                or any(path == root or path.startswith(root + "/") for root in skip if root):
            continue                            # cổng thì đang mở
        found.append((path, *flatten.bounds(item)))
    return found


def blockers(boxes, start, end):
    """Tên các khối mà đoạn thẳng start-end đi qua."""
    found = []
    for name, low, high in boxes:
        enter, leave = 0.0, 1.0
        for a, b, lo, hi in zip(start, end, low, high):
            if a == b:
                if not lo <= a <= hi:
                    break
                continue
            first, last = sorted(((lo - a) / (b - a), (hi - a) / (b - a)))
            enter, leave = max(enter, first), min(leave, last)
            if enter > leave:
                break
        else:
            found.append(name)
    return found


def seen(items, root):
    """Những gì nhìn thấy được dưới một trạng thái: [(cái gì, chỗ đứng, ảnh hay chữ)]."""
    found = []
    for path, item in flatten.under(items, root).items():
        if item.kind in LOOKS and item.shown:
            mesh = item.props.get("@mesh")
            what = item.source + path.rpartition("/")[2] if item.kind == "glb" else \
                item.props["text"] if item.kind == "Label3D" else (mesh.props["size"], mesh.props["material"])
            found.append((what, tuple(round(v, 3) for v in item.frame)))
    return sorted(found, key=str)


def in_frame(eye, look, fov, point, part=FRAME[0], wide=FRAME[2]):
    """Điểm nằm trong phần giữa của khung ảnh, máy đứng thẳng."""
    back = [a - b for a, b in zip(eye, look)]
    size = math.hypot(*back)
    back = [v / size for v in back]
    flat = math.hypot(back[0], back[2])
    right = (back[2] / flat, 0.0, -back[0] / flat)
    up = (back[1] * right[2] - back[2] * right[1], back[2] * right[0] - back[0] * right[2],
          back[0] * right[1] - back[1] * right[0])
    way = [a - b for a, b in zip(point, eye)]
    x, y, z = (sum(a * b for a, b in zip(way, axis)) for axis in (right, up, back))
    tall = math.tan(math.radians(fov) / 2) * -z
    return z < 0 and abs(y) <= part * tall and abs(x) <= part * tall * wide


def photos():
    """[{slug, area, eye, look, fov}] của ReferencePhotos.LIST."""
    text = (ROOT / "src/night/reference_photos.gd").read_text(encoding="utf-8")
    number = r"\(([^)]+)\)"
    made = []
    for slug, area, eye, look, fov in re.findall(
            rf'"slug": "(\w+)", "area": &"(\w+)".*?"eye": Vector3{number}, "look_at": Vector3{number}, "fov": ([\d.]+)',
            text, re.S):
        point = lambda t: tuple(float(v) for v in t.split(","))
        made.append({"slug": slug, "area": area, "eye": point(eye), "look": point(look), "fov": float(fov)})
    assert len(made) == text.count('"slug":'), "có ảnh không đọc được"
    return made


class AnomalySceneTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((ROOT / "data" / "anomalies.json").read_text(encoding="utf-8"))
        cls.data = {a["id"]: a for a in data["anomalies"]}
        cls.items = flatten.building()
        cls.found = flatten.anomalies(cls.items)        # tự báo nếu trùng id
        cls.odd = {ident: flatten.with_odd(cls.items, ident) for ident in cls.found}

    def test_every_id_is_placed_or_listed_as_missing(self):
        self.assertEqual(len(self.data), 20)
        self.assertEqual(set(self.found) & MISSING, set(), "đã đặt rồi thì bỏ khỏi MISSING")
        self.assertEqual(set(self.found) | MISSING, set(self.data))
        self.assertEqual(set(STANDS), set(self.found), "mỗi sai lệch đã đặt cần một chỗ đứng")
        self.assertEqual({self.data[i]["night"] for i in MISSING}, {4, 5})
        for ident, own in self.found.items():
            self.assertEqual(own.path, f"{own.area}/{ident}", "tên node phải là id, ngay dưới gốc cảnh khu")
            self.assertEqual(self.data[ident]["area"], own.area, ident)

    def test_no_anomaly_outside_the_area_scenes(self):
        for path in (ROOT / "scenes").rglob("*.tscn"):
            text = path.read_text(encoding="utf-8")
            here = re.findall(r'^id = &"(\w+)"$', text, re.M) if "src/anomaly/anomaly.gd" in text else []
            self.assertEqual(sorted(here), sorted(i for i, own in self.found.items()
                                                  if path == ROOT / f"scenes/areas/{own.area}.tscn"), path)

    def test_nodes_are_wired(self):
        # Thiếu node_paths thì Godot lặng lẽ để trống các biến kiểu Node.
        for ident, own in self.found.items():
            text = (ROOT / f"scenes/areas/{own.area}.tscn").read_text(encoding="utf-8")
            head = re.search(rf'^\[node name="{ident}" .*\]$', text, re.M).group(0)
            self.assertIn('node_paths=PackedStringArray("normal_node", "odd_node", "target")', head, ident)
            for path in (own.normal, own.odd, own.target):
                self.assertIn(path, self.items, ident)
            self.assertEqual(self.items[own.target].kind, "Marker3D", ident)
            self.assertFalse(own.normal.startswith(own.odd + "/") or own.odd.startswith(own.normal + "/"), ident)

    def test_starts_normal(self):
        for ident, own in self.found.items():
            self.assertTrue(self.items[own.normal].shown, ident)
            self.assertEqual(self.items[own.odd].props.get("visible"), "false", ident)
            for path, item in flatten.under(self.items, own.odd).items():
                self.assertFalse(item.shown, path)
                if item.kind == "CollisionShape3D":         # chưa chạy _ready thì cũng không chắn ai
                    self.assertEqual(item.props.get("disabled"), "true", path)

    def test_states_differ_and_leave_nothing_behind(self):
        for ident, own in self.found.items():
            odd = self.odd[ident]
            self.assertNotEqual(seen(self.items, own.normal), seen(odd, own.odd), ident)
            self.assertEqual(seen(odd, own.normal), [], ident)
            self.assertEqual(seen(self.items, own.odd), [], ident)
            shapes = {root: [i.props.get("disabled") for i in flatten.under(odd, root).values()
                             if i.kind == "CollisionShape3D"] for root in (own.normal, own.odd)}
            self.assertLessEqual(set(shapes[own.normal]), {"true"}, ident)
            self.assertLessEqual(set(shapes[own.odd]), {"false"}, ident)
            # bóng giả dùng chung chỉ hợp khi vật đứng yên một chỗ
            shared = [p for p in self.items if p.startswith(own.path + "/BongGia")]
            if shared:
                spots = [[flatten.bounds(i) for i in flatten.under(items, root).values()
                          if i.kind == "glb" and i.shown] for items, root in ((self.items, own.normal), (odd, own.odd))]
                for k in (0, 2):
                    middle = [(min(b[0][k] for b in s) + max(b[1][k] for b in s)) / 2 for s in spots]
                    self.assertAlmostEqual(*middle, delta=0.05, msg=ident)

    def test_a_new_night_puts_everything_back(self):
        # main.gd gọi set_odd cho mọi sai lệch đầu mỗi đêm; bật rồi tắt thì y như lúc đầu
        script = (ROOT / "src/main/main.gd").read_text(encoding="utf-8").partition("func _start_night")[2].partition("\nfunc ")[0]
        self.assertRegex(script, r'for \w+: Anomaly in get_tree\(\)\.get_nodes_in_group\("anomaly"\):\s+'
                                 r"\w+\.set_odd\(\w+\.id in ids\)")
        # hai sai lệch không được giành nhau một node, nếu không cái sau bật lại cái trước vừa giấu
        roots = [root for own in self.found.values() for root in (own.normal, own.odd)]
        for a in roots:
            self.assertEqual([b for b in roots if b == a or b.startswith(a + "/")], [a])
        together = flatten.with_odd(self.items, *self.found)
        for ident, own in self.found.items():
            self.assertEqual(seen(together, own.odd), seen(self.odd[ident], own.odd), ident)

    def test_target_can_be_photographed(self):
        for ident, own in self.found.items():
            with self.subTest(ident):
                point, eye = self.items[own.target].frame[9:], eye_of(ident, own.area)
                # phone_camera.gd bỏ qua va chạm của chính sai lệch, cả hai trạng thái
                boxes = solids(self.odd[ident], (own.path, own.normal, own.odd))
                self.assertEqual(blockers(boxes, point, point), [], "đích nằm trong tường")
                self.assertEqual(blockers(boxes, eye, point), [])
                self.assertEqual(blockers(boxes, eye, eye), [], "chỗ đứng nằm trong tường")
                self.assertLessEqual(math.dist(eye, point), self.data[ident]["max_distance"])
                self.assertGreater(math.dist(eye, point), 1.0)
                self.assertLess(HIGH[own.area], point[1])
                self.assertLess(point[1], HIGH[own.area] + layout.STOREY)

    def test_target_sits_on_the_odd_thing(self):
        for ident, own in self.found.items():
            point = self.items[own.target].frame[9:]
            # lúc lạ không có gì để thấy (cửa 304 biến mất): điểm ngắm ở chỗ vật cũ
            items, root = (self.odd[ident], own.odd) if seen(self.odd[ident], own.odd) else (self.items, own.normal)
            near = min(math.dist(point, [min(max(v, lo), hi) for lo, v, hi in zip(low, point, high)])
                       for low, high in (flatten.bounds(i) for i in flatten.under(items, root).values()
                                         if i.kind in ("glb", "MeshInstance3D")))
            self.assertLess(near, 0.15, ident)

    def test_player_can_still_walk_with_everything_odd(self):
        from tests import test_walk as walk
        together = flatten.with_odd(self.items, *self.found)
        boxes = [walk.Solid(path, item.frame, flatten.size_of(item.props["@shape"])) for path, item in together.items()
                 if item.kind == "CollisionShape3D" and "/Vung/" not in path and "/TrongNha/" not in path
                 and not path.endswith("/Than/Chan") and item.props.get("disabled") != "true"]
        x, _, z = walk.spawn()[9:]
        seen_from, falls = walk.Player(boxes).explore(x, 0, z)
        self.assertEqual(falls, [])
        for ident, own in self.found.items():
            i, j = (round(v / walk.CELL) for v in STANDS[ident])
            self.assertTrue(any(abs(y - HIGH[own.area]) < 0.1 for y in seen_from.get((i, j), ())), ident)
        # xe treo trên trần không chắn ô số 7 đang trống
        x, z = (round(v / walk.CELL) for v in (-14, -4.86))
        self.assertIn(0, [round(y, 3) for y in seen_from.get((x, z), ())])

    # --- Ảnh lúc bình thường ---

    def test_every_open_area_has_a_reference_photo(self):
        listed = photos()
        self.assertEqual(len({p["slug"] for p in listed}), len(listed))
        self.assertLessEqual(len(listed), 14)
        self.assertGreaterEqual({p["area"] for p in listed}, {own.area for own in self.found.values()})
        for photo in listed:
            boxes = solids(self.items)
            self.assertEqual(blockers(boxes, photo["eye"], photo["eye"]), [], photo["slug"])

    def good_photos(self, area, normal, own, points=()):
        """Ảnh của khu thấy rõ vật lúc bình thường (dưới node `normal`) và cả `points`; `own` là va chạm của chính nó."""
        things = [flatten.bounds(i) for i in flatten.under(self.items, normal).values() if i.kind == "glb" and i.shown]
        low, high = ([f(b[side][k] for b in things) for k in range(3)] for side, f in ((0, min), (1, max)))
        middle = [(a + b) / 2 for a, b in zip(low, high)]
        boxes, good = solids(self.items, own), []
        for photo in photos():
            tall = 2 * math.tan(math.radians(photo["fov"]) / 2) * math.dist(photo["eye"], middle)
            if photo["area"] == area and max(b - a for a, b in zip(low, high)) / tall >= SMALLEST \
                    and all(in_frame(photo["eye"], photo["look"], photo["fov"], p)
                            and not blockers(boxes, photo["eye"], p) for p in (middle, *points)):
                good.append(photo["slug"])
        return good

    def test_compared_things_are_clear_in_a_reference_photo(self):
        compared = [i for i in self.found if self.data[i]["compare"]]
        self.assertGreaterEqual(len(compared), 4)
        for ident in compared:
            own = self.found[ident]
            points = () if ident in ONLY_NORMAL else (self.items[own.target].frame[9:],)
            self.assertTrue(self.good_photos(own.area, own.normal, (own.path, own.normal, own.odd), points), ident)
        # cây bàng ở góc tây bắc: ảnh giếng trời đã đủ cho đêm 5
        self.assertIn("gieng_troi", self.good_photos("san", "san/Do/cay_bang", ("san/Do/cay_bang",)))

    def test_photo_check_notices_a_bad_view(self):
        eye, look = (0, 1.6, 0), (0, 1.6, -5)
        self.assertTrue(in_frame(eye, look, 50, (0.5, 1.8, -4)))
        self.assertFalse(in_frame(eye, look, 50, (0.5, 1.8, 4)), "sau lưng")
        self.assertFalse(in_frame(eye, look, 50, (0, 3.6, -4)), "quá cao")
        self.assertFalse(in_frame(eye, look, 50, (3.4, 1.6, -4)), "quá lệch")

    def test_walls_block(self):
        point = self.items[self.found["di_anh_nhin"].target].frame[9:]
        outside = (-3.0, layout.FLOOR_2 + 1.6, -5.0)    # ngoài hành lang, sau tường bắc
        self.assertIn("tang2/Khung/than/tuong_tang2_bac_trai", blockers(solids(self.items), outside, point))

    # --- Từng cái một ---

    def test_lookalikes_have_the_same_parts(self):
        """Cặp lưới chỉ khác nhau ở đúng chi tiết lạ: cỡ, số mặt và chế độ sáng như nhau."""
        for plain, odd in (("di_anh_thang", "di_anh_liec"), ("tivi_nhieu", "tivi_hanh_lang"), ("bang_nut", "bang_nut_sau")):
            self.assertEqual(glb_info.bounds(plain), glb_info.bounds(odd))
        modes = lambda root: {i.path.rpartition("/")[2]: i.props.get("gi_mode", "1") for i in flatten.under(self.items, root).values()
                              if i.kind == "glb"}
        checked = 0
        for ident, own in self.found.items():
            # nút 6 đang sáng là phần chỉ bên lạ mới có
            both = modes(own.normal).keys() & modes(own.odd).keys()
            self.assertEqual(*({k: modes(root)[k] for k in both} for root in (own.normal, own.odd)), ident)
            checked += bool(both)
        self.assertGreaterEqual(checked, 6)

    def test_wall_behind_door_304_is_whole(self):
        door = flatten.bounds(self.items["tang3/Do/cua_304/Canh/than"])
        odd = self.odd["mat_cua_304"]
        walls = [(b.name, tuple(c - s / 2 for c, s in zip(b.center, b.size)), tuple(c + s / 2 for c, s in zip(b.center, b.size)))
                 for b in layout.build() if b.material == "tuong_voi" and b.collide]
        for x in (door[0][0], 5.0, door[1][0]):
            for y in (layout.FLOOR_3 + 0.05, layout.FLOOR_3 + 1.0, door[1][1]):
                self.assertTrue(blockers(walls, (x, y, -5.8), (x, y, -6.05)), (x, y))
        self.assertEqual([p for p, i in odd.items() if i.shown and "304" in p and i.kind in LOOKS
                          and "/ten_" not in p], ["tang3/Do/tham_304/than"])
        self.assertFalse([p for p, _, _ in solids(odd) if "304" in p])

    def test_draws_stay_under_the_ceiling_on_every_night(self):
        for night in range(1, 6):
            ids = [i for i in self.found if self.data[i]["night"] == night]
            items = flatten.with_odd(self.items, *ids)
            self.assertLess(sum(map(light.surfaces_of, items.values())), 1500, night)

    # --- Biển số tầng 2 ---

    def test_every_door_has_a_sign_facing_out(self):
        signs = {}
        for path, item in self.items.items():
            if item.kind != "Label3D" or not path.startswith("tang2/"):
                continue
            number, origin = int(item.props["text"].strip('"')), item.frame[9:]
            front = tuple(round(v, 6) for v in item.frame[2:9:3])
            # mặt chữ (+Z) phải hướng từ tường gần nhất vào trong hành lang
            if origin[0] < -6.5:
                self.assertEqual(front, (1, 0, 0), path)
            else:
                self.assertEqual(front, (0, 0, 1 if origin[2] < 0 else -1), path)
            self.assertEqual(blockers(solids(self.items), origin, origin), [], path)
            if "/Lech/" not in path:
                signs[number] = origin
        self.assertEqual(sorted(signs), [201, 202, 203, 204, 205, 206, 207])
        doors = {int(b.name[4:]): b.center for b in layout.doors(2)}
        doors[203] = (0, None, -layout.HALL_Z)
        for number, sign in signs.items():
            self.assertLess(math.dist((sign[0], sign[2]),
                                      (doors[number][0], doors[number][2])), 0.8, number)


if __name__ == "__main__":
    unittest.main()

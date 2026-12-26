"""Sai lệch và biển số trong scenes/areas: đúng id, nối đúng node, hai trạng thái khác nhau, chụp tới được."""
import itertools
import json
import math
import re
import unittest
from collections import Counter
from pathlib import Path

from tools.levelgen import flatten, glb_info, layout, light
from tools.propgen import odd as odd_models, preview as models, roof

ROOT = Path(__file__).resolve().parents[1]
FRAME = 0.9, 50, 16 / 9                 # phần giữa khung ảnh, góc đứng và tỉ lệ của phone_camera.gd
HIGH = {"san": 0, "tret": 0, "nha_xe": 0, "hem": 0, "tang2": layout.FLOOR_2, "tang3": layout.FLOOR_3,
        "tang4": layout.FLOOR_4, "tang5": layout.FLOOR_5, "san_thuong": layout.ROOF}

# Chỗ đứng hợp lý để chụp (x, z), mắt cao 1,6 m trên sàn của khu.
STANDS = {"so_phong_trung": (5.0, -4.4), "dep_quay_ra": (0.0, 4.4), "di_anh_nhin": (-0.6, -10.0),
          "xe_tren_tran": (-14.5, 0.0), "mieu_lua_xanh": (-1.6, 0.2), "bang_tin_ngay_mai": (-1.9, 4.2),
          "chau_cay_nguoc": (-2.6, 4.5), "mat_cua_304": (0.8, -4.5), "thang_may_tang_6": (1.6, -4.3),
          "dau_chan_tran": (0.2, -4.9), "ghe_quay_tuong": (0.2, -7.4), "tivi_thay_ban": (-0.3, -8.4),
          "so_503_nguoc": (0.0, -4.4), "mam_com_them_bat": (-0.4, -8.4), "quan_ao_nguoc_gio": (-2.4, -9.2),
          "bon_nuoc_dau_tay": (0.3, -10.4), "hu_tieu_khong_bong": (0.42, 28.0), "ao_mua_ngoi": (0.4, 11.4),
          "cay_bang_doi_cho": (0.0, 0.4), "bong_nguoi_ban_truc": (4.6, 2.2)}

# Điểm ngắm phụ -> chỗ đứng (x, z, sàn) mà nó sinh ra để phục vụ: ở đó điểm chính bị che hoặc quá xa.
MORE_STANDS = {"san/cay_bang_doi_cho/DiemTan": (-3.3, -4.6, layout.FLOOR_2),
               "san/cay_bang_doi_cho/DiemGocCu": (2.0, 0.4, 0),
               "nha_xe/xe_tren_tran/DiemHong": (-9.4, 1.2, 0),
               "hem/hu_tieu_khong_bong/DiemNen": (0.2, 37.6, 0)}

# Chỗ lạ không cần có trong ảnh: chỉ cần thấy vật ở chỗ cũ là đủ so (cây bàng sang tận góc kia của sân).
ONLY_NORMAL = {"cay_bang_doi_cho"}
SMALLEST = 0.08                         # cạnh dài nhất của vật so với chiều cao ảnh

LOOKS = ("glb", "MeshInstance3D", "Label3D")


def eye_of(ident, area):
    x, z = STANDS[ident]
    return (x, HIGH[area] + 1.6, z)


def sights(items):
    """[(id, mắt, điểm ngắm)] của mọi điểm ngắm, mỗi điểm nhìn từ chỗ đứng của nó."""
    made = []
    for ident, own in flatten.anomalies(items).items():
        for path in own.targets:
            x, z, floor = MORE_STANDS[path] if path != own.target else (*STANDS[ident], HIGH[own.area])
            made.append((ident, (x, floor + 1.6, z), items[path].frame[9:]))
    return made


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
                (item.props["text"], item.props["double_sided"]) if item.kind == "Label3D" else (mesh.props["size"], mesh.props["material"])
            what = what, item.props.get("instance_shader_parameters/chieu_gio")      # vải bay chiều nào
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

    def test_every_id_is_placed(self):
        self.assertEqual(len(self.data), 20)
        self.assertEqual(set(self.found), set(self.data))
        self.assertEqual(set(STANDS), set(self.data), "mỗi sai lệch cần một chỗ đứng")
        self.assertEqual([sum(a["night"] == n for a in self.data.values()) for n in range(1, 6)], [4] * 5)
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
            self.assertEqual(own.targets[0], own.target, ident)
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
        self.assertEqual({p for own in self.found.values() for p in own.targets[1:]}, set(MORE_STANDS))
        for ident, eye, point in sights(self.items):
            with self.subTest(ident, point=point):
                own = self.found[ident]
                # phone_camera.gd bỏ qua va chạm của chính sai lệch, cả hai trạng thái
                boxes = solids(self.odd[ident], (own.path, own.normal, own.odd))
                self.assertEqual(blockers(boxes, point, point), [], "đích nằm trong tường")
                self.assertEqual(blockers(boxes, eye, point), [])
                # các sai lệch khác cùng đêm đang bật cũng không che nó
                night = [i for i in self.found if self.data[i]["night"] == self.data[ident]["night"]]
                boxes = solids(flatten.with_odd(self.items, *night), (own.path, own.normal, own.odd))
                self.assertEqual(blockers(boxes, eye, point), [], "bị sai lệch cùng đêm che")
                self.assertEqual(blockers(boxes, eye, eye), [], "chỗ đứng nằm trong tường")
                self.assertLessEqual(math.dist(eye, point), self.data[ident]["max_distance"])
                self.assertGreater(math.dist(eye, point), 1.0)
                self.assertLess(HIGH[own.area], point[1])
                if point == self.items[own.target].frame[9:]:       # điểm phụ được ở trên cao, như tán cây
                    self.assertLess(point[1], HIGH[own.area] + layout.STOREY)

    def test_target_sits_on_the_odd_thing(self):
        for ident, own, path in ((ident, own, p) for ident, own in self.found.items() for p in own.targets):
            point = self.items[path].frame[9:]
            # lúc lạ không có gì để thấy (cửa 304 biến mất, góc sân cũ của cây bàng): điểm ngắm ở chỗ vật cũ
            gone = not seen(self.odd[ident], own.odd) or path.endswith("/DiemGocCu")
            items, root = (self.items, own.normal) if gone else (self.odd[ident], own.odd)
            near = min(math.dist(point, [min(max(v, lo), hi) for lo, v, hi in zip(low, point, high)])
                       for low, high in (flatten.bounds(i) for i in flatten.under(items, root).values()
                                         if i.kind in ("glb", "MeshInstance3D")))
            self.assertLess(near, 0.15, path)

    def test_extra_points_help_where_the_first_one_fails(self):
        for path, (x, z, floor) in MORE_STANDS.items():
            ident = path.split("/")[1]
            own, eye, point = self.found[ident], (x, floor + 1.6, z), self.items[path.rpartition("/")[0] + "/Diem"].frame[9:]
            boxes = solids(self.odd[ident], (own.path, own.normal, own.odd))
            if path.endswith("/DiemGocCu"):             # góc sân cũ: một ảnh không thấy được cả hai chỗ
                self.assertFalse(in_frame(eye, self.items[path].frame[9:], FRAME[1], point))
            else:
                self.assertTrue(blockers(boxes, eye, point) or math.dist(eye, point) > self.data[ident]["max_distance"], path)

    def test_the_empty_corner_only_counts_when_its_bare_ground_shows(self):
        """Ảnh chụp thứ khác mà chỉ lọt khoảng không phía trên góc cũ thì không tính là thấy thiếu cây."""
        point, ground = self.items["san/cay_bang_doi_cho/DiemGocCu"].frame[9:], (-4.45, 0.02, -3.38)
        far, own = self.data["cay_bang_doi_cho"]["max_distance"], self.found["cay_bang_doi_cho"]
        boxes = solids(self.odd["cay_bang_doi_cho"], (own.path, own.normal, own.odd))
        others = {"hộp thư": (-4.6, 1.2, -5.8), "bảng tin": (-2.35, 1.53, 5.9), "kính phòng bảo vệ": (5.12, 1.2, 6.0),
                  "thang máy": (1.6, 1.3, -5.9), "cửa 201": (-6.9, 4.5, -2.0), "cửa 203": (0.0, 4.5, -6.0)}
        counted = 0
        for floor in (0, layout.FLOOR_2):
            for x, z in itertools.product([k * 0.5 for k in range(-13, 14)], [k * 0.5 for k in range(-11, 12)]):
                if floor and abs(x) < layout.WELL_X and abs(z) < layout.WELL_Z:
                    continue                            # giếng trời
                eye = (x + 0.05, floor + 1.6, z + 0.05)
                if math.dist(eye, point) > far or blockers(boxes, eye, eye) or blockers(boxes, eye, point):
                    continue
                for name, look in others.items():
                    if in_frame(eye, look, FRAME[1], point):
                        counted += 1
                        self.assertTrue(in_frame(eye, look, FRAME[1], ground, 1.0), (name, eye))
        self.assertGreater(counted, 100)
        # đứng trong sân sát góc cũ, chụp thẳng hộp thư ở phía sau nó
        self.assertFalse(in_frame((-4.5, 1.6, -1.0), others["hộp thư"], FRAME[1], point))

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
        self.assertLessEqual(len(listed), 15)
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
        self.assertEqual(len(compared), 6)
        for ident in compared:
            own = self.found[ident]
            points = () if ident in ONLY_NORMAL else (self.items[own.target].frame[9:],)
            self.assertTrue(self.good_photos(own.area, own.normal, (own.path, own.normal, own.odd), points), ident)
        # cây bàng ở góc tây bắc: ảnh giếng trời đã đủ cho đêm 5
        self.assertIn("gieng_troi", self.good_photos("san", "san/Do/cay_bang", ("san/Do/cay_bang",)))

    def test_tv_glow_skips_only_the_tv(self):
        own = self.found["tivi_thay_ban"]
        layer, all_layers = 4, (1 << 20) - 1
        for state in (own.normal, own.odd):
            meshes = {path for path, item in flatten.under(self.items, state).items()
                      if item.kind in ("glb", "MeshInstance3D")}
            self.assertEqual(meshes, {state + "/Tivi/than", state + "/Tivi/man_hinh"})
            for path in meshes:
                self.assertEqual(self.items[path].number("layers", 1), layer, path)
        glow = "tang4/Do/hat_tivi_403"
        self.assertEqual(self.items[glow].number("light_cull_mask", all_layers), all_layers ^ layer)
        for path, item in self.items.items():
            if path != glow and item.kind.endswith("Light3D"):
                self.assertTrue(int(item.number("light_cull_mask", all_layers)) & layer, path)

    def test_the_normal_tv_static_is_clear_in_its_photo(self):
        """Tivi nhiễu hạt lúc bình thường trông như sai lệch, nên phải có ảnh cho thấy rõ cả màn hình."""
        photo = next(p for p in photos() if p["slug"] == "can_403_tivi")
        own = self.found["tivi_thay_ban"]
        self.assertEqual(photo["area"], own.area)
        screen = self.items[own.normal + "/Tivi/man_hinh"]
        self.assertEqual((screen.source, screen.shown), ("tivi_nhieu", True))
        low, high = flatten.bounds(screen)
        # màn hình quay về -X, nhìn không quá chéo
        toward = [a - b for a, b in zip(photo["eye"], (low[0], (low[1] + high[1]) / 2, (low[2] + high[2]) / 2))]
        self.assertGreater(-toward[0] / math.hypot(*toward), math.cos(math.radians(40)))
        tall = 2 * math.tan(math.radians(photo["fov"]) / 2) * math.hypot(*toward)
        self.assertGreater((high[1] - low[1]) / tall, 0.15)
        # đồ không có va chạm cũng không được che
        boxes = solids(self.items, (own.path,)) + [
            (path, *flatten.bounds(i)) for path, i in self.items.items()
            if path.startswith("tang4/") and not path.startswith(own.path + "/") and i.shown
            and (i.kind == "MeshInstance3D" or i.kind == "glb" and not glb_info.is_shell(i.source))]
        for point in itertools.product((low[0],), (low[1], high[1]), (low[2], high[2])):
            self.assertTrue(in_frame(photo["eye"], photo["look"], photo["fov"], point), point)
            self.assertEqual(blockers(boxes, photo["eye"], point), [], point)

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

    def test_night_by_night_nothing_is_left_over(self):
        """Đi lần lượt năm đêm: đêm nào cũng chỉ có đúng bốn cái của nó, cái của đêm trước đã về như cũ."""
        items, plain = self.items, {i: seen(self.items, own.normal) for i, own in self.found.items()}
        for night in range(1, 7):                               # 6: chưa có gì, như ca làm quen của lượt mới
            tonight = {i for i in self.found if self.data[i]["night"] == night}
            items = flatten.with_odd(self.items, *tonight)
            boxes = {p for p, _, _ in solids(items)}
            for ident, own in self.found.items():
                on = ident in tonight
                self.assertEqual(bool(seen(items, own.odd)), on and ident != "mat_cua_304", (night, ident))
                self.assertEqual(seen(items, own.normal), [] if on else plain[ident], (night, ident))
                gone = own.normal if on else own.odd
                self.assertFalse([p for p in boxes if p.startswith(gone + "/")], (night, ident))

    def shape_of(self, items, root):
        """{tên rút gọn: (vị trí theo gốc, cỡ)} của lưới và khối chắn dưới một trạng thái, bỏ tên các node gộp."""
        made = {}
        for path, item in flatten.under(items, root).items():
            if item.kind in ("glb", "CollisionShape3D"):
                size = item.source or str(flatten.size_of(item.props["@shape"]))
                made[path.rpartition("/")[2]] = (size, tuple(round(v, 4) for v in item.frame))
        return made

    def test_moved_and_shadowless_copies_match_the_original(self):
        # xe hủ tiếu: đúng chiếc xe đó ở đúng chỗ đó, cả chữ trên biển; chỉ bóng là mất
        own = self.found["hu_tieu_khong_bong"]
        odd = self.odd["hu_tieu_khong_bong"]
        self.assertEqual(self.shape_of(self.items, own.normal), self.shape_of(odd, own.odd))
        label = lambda items, root: next({k: v for k, v in i.props.items()} | {"at": i.frame}
                                         for i in flatten.under(items, root).values() if i.kind == "Label3D")
        self.assertEqual(label(self.items, own.normal), label(odd, own.odd))
        planes = lambda items, root: [i for i in flatten.under(items, root).values()
                                      if i.kind == "MeshInstance3D" and i.props.get("gi_mode") == "0"]
        self.assertEqual((len(planes(self.items, own.normal)), len(planes(odd, own.odd))), (1, 0))
        meshes = [i for i in flatten.under(odd, own.odd).values() if i.kind == "glb"]
        self.assertEqual({i.props.get("cast_shadow") for i in meshes}, {"0"})       # đèn pin cũng không ra bóng
        self.assertEqual(self.items[f"{own.normal}/Canh/than"].props["gi_mode"], "2")       # không có bóng bake
        # quanh đó: ghế, xe máy, chậu cây vẫn có bóng giả, và chính lưới của chúng vẫn đổ bóng dưới đèn pin
        for name in ("ghe_mi_1", "ghe_mi_2", "ghe_mi_3", "xe_may_hem"):
            self.assertTrue(odd[f"hem/Do/bong_{name}"].shown)
            self.assertNotIn("cast_shadow", odd[f"hem/Do/{name}/than"].props)
        self.assertTrue(odd["hem/Hoi"].shown)
        # cây bàng: cả cây lẫn bồn, bóng và khối chắn sang góc kia, xoay nửa vòng quanh giữa sân
        own = self.found["cay_bang_doi_cho"]
        here, there = self.shape_of(self.items, own.normal), self.shape_of(self.odd["cay_bang_doi_cho"], own.odd)
        self.assertEqual(here.keys(), there.keys())
        for part, (size, frame) in here.items():
            self.assertEqual(size, there[part][0])
            for k, (a, b) in enumerate(zip(frame, there[part][1])):
                self.assertAlmostEqual(-a if k in (0, 1, 2, 6, 7, 8, 9, 11) else a, b, places=3, msg=part)
        shades = [next(i.frame for i in flatten.under(items, root).values() if i.kind == "MeshInstance3D")
                  for items, root in ((self.items, own.normal), (self.odd["cay_bang_doi_cho"], own.odd))]
        for a, b in zip(shades[0][9::2], shades[1][9::2]):
            self.assertAlmostEqual(-a, b, places=3)

    def test_copies_are_lit_and_culled_like_the_original(self):
        """Tầm hiện, chế độ sáng, bóng: chỉ xe hủ tiếu khác, và chỉ ở cái bóng."""
        def ways(items, root, flat):
            return sorted((i.props.get("visibility_range_end"), i.props.get("visibility_range_end_margin"),
                           i.props.get("gi_mode"), i.props.get("cast_shadow"))
                          for i in flatten.under(items, root).values()
                          if i.kind == ("MeshInstance3D" if flat else "glb"))
        for ident in ("ao_mua_ngoi", "cay_bang_doi_cho", "hu_tieu_khong_bong"):
            own, odd = self.found[ident], self.odd[ident]
            if ident == "hu_tieu_khong_bong":
                strip = lambda rows: sorted(r[:3] for r in rows)
                self.assertEqual(strip(ways(self.items, own.normal, False)), strip(ways(odd, own.odd, False)))
                continue
            for flat in (False, True):
                self.assertTrue(ways(self.items, own.normal, flat))
                self.assertEqual(ways(self.items, own.normal, flat), ways(odd, own.odd, flat), ident)

    def test_sign_503_is_like_its_neighbours(self):
        drop = lambda i: {k: float(v) if re.fullmatch(r"[\d.]+", v) else v for k, v in i.props.items()
                          if isinstance(v, str) and k not in ("text", "mesh")}
        for part in ("Tam", "So"):
            one, two = (self.items[f"tang5/{p}/{part}"] for p in ("so_503_nguoc/Thuong", "Do/BienSo/bien_502"))
            self.assertEqual(drop(one), drop(two))
            self.assertAlmostEqual(one.frame[10], two.frame[10], places=4)
        self.assertEqual(self.items["tang5/so_503_nguoc/Thuong/Tam"].props["@mesh"].props["size"],
                         self.items["tang5/Do/BienSo/bien_502/Tam"].props["@mesh"].props["size"])
        paint = [re.search(r'type="StandardMaterial3D" id="%s"\]\n(.*?)\n\n' % name,
                           (ROOT / path).read_text(encoding="utf-8"), re.S).group(1).split("\n")
                 for name, path in (("mat_bien", "scenes/areas/tang5.tscn"), ("son_bien_so", "scenes/generated/do_tang5.tscn"))]
        colour = lambda lines: [round(float(v), 2) for v in re.search(r"Color\((.*)\)", "".join(lines)).group(1).split(",")]
        self.assertEqual(*map(colour, paint))
        self.assertTrue(all("roughness = 0.4" in lines for lines in paint))

    def test_steam_rises_from_the_second_bowl(self):
        low, high = flatten.bounds(self.odd["mam_com_them_bat"]["tang5/mam_com_them_bat/Lech/Mam/bat_2"])
        x, y, z = self.items["tang5/mam_com_them_bat/Lech/Khoi"].frame[9:]
        self.assertTrue(low[0] < x < high[0] and low[2] < z < high[2] and 0 <= y - high[1] < 0.02)

    def test_the_old_tree_corner_is_bare_ground(self):
        """Chỗ cũ không còn gì, kể cả dấu đào: chỉ còn nền sân lành lặn."""
        odd = self.odd["cay_bang_doi_cho"]
        low, high = (-4.95, 0.001, -3.9), (-3.95, 2.0, -2.9)
        left = [p for p, i in odd.items() if i.shown and i.kind in ("glb", "MeshInstance3D")
                and all(a < d and c < b for a, b, (c, d) in zip(low, high, zip(*flatten.bounds(i))))
                and not glb_info.is_shell(i.source or "x")]
        self.assertEqual(left, [])

    def test_wind_blows_one_dress_the_wrong_way(self):
        own, odd = self.found["quan_ao_nguoc_gio"], self.odd["quan_ao_nguoc_gio"]
        one, two = (next(i for i in flatten.under(items, root).values() if i.kind == "glb")
                    for items, root in ((self.items, own.normal), (odd, own.odd)))
        self.assertEqual((one.source, one.frame), (two.source, two.frame))
        same = lambda i: (i.props["gi_mode"], i.props.get("cast_shadow"), i.props.get("visibility_range_end"),
                          i.props["@surface_material_override/0"].path, float(i.props["extra_cull_margin"]))
        self.assertEqual(same(one), same(two))
        self.assertNotIn("instance_shader_parameters/chieu_gio", one.props)
        self.assertEqual(float(two.props["instance_shader_parameters/chieu_gio"]), -1)
        self.assertIn("instance uniform float chieu_gio = 1.0;",
                      (ROOT / "assets/materials/vai_phoi.gdshader").read_text(encoding="utf-8"))
        # nghiêng đủ để thấy từ xa, mà không quệt vào đồ ở hai dây bên cạnh đang nghiêng ngược lại
        cloth = flatten.read(ROOT / "assets/materials/vai_phoi.tres")[2][""].props
        lean, sway = (float(cloth[f"shader_parameter/{k}"]) for k in ("nghieng", "lac"))
        self.assertGreater(lean - sway, 0.08)                   # lúc nào cũng nghiêng về một phía
        self.assertLess(lean + sway + 0.018, float(one.props["extra_cull_margin"]))
        self.assertLess(2 * (lean + sway + 0.018) + 0.10, roof.LINES[1] - roof.LINES[0] + 0.02)

    def test_hands_bulge_out_of_the_tank(self):
        own = self.found["bon_nuoc_dau_tay"]
        tank = self.items["san_thuong/Do/bon_nuoc"].frame
        self.assertEqual(tank, self.items[own.path].frame)      # cùng gốc, nên lưới tính theo bồn
        self.assertEqual(self.items["san_thuong/Do/bon_nuoc/than"].props["gi_mode"], "1")
        (points, normals, _, colours, indices, made), = models.load(glb_info.path_of("dau_tay_bon"))[0]
        walls = [w for w in models.load(glb_info.path_of("bon_nuoc"))[0] if w[5]["name"] == made["name"] == "ton_bon"]
        self.assertEqual(made, walls[0][5])                     # cùng thứ tôn với bồn
        faces = [indices[k:k + 3] for k in range(0, len(indices), 3)]
        # mỗi bàn tay là đúng một mảnh liền
        parent = {}

        def root(p):
            while parent.setdefault(p, p) != p:
                p = parent[p]
            return p
        for face in faces:
            for k in face[1:]:
                parent[root(points[k])] = root(points[face[0]])
        self.assertEqual(len({root(points[k]) for k in indices}), len(odd_models.HANDS))
        edges = Counter((points[a], points[b]) for f in faces for a, b in zip(f, (*f[1:], f[0])))
        rim = {p for (a, b) in edges if (b, a) not in edges for p in (a, b)}
        # so từng đỉnh với chính tấm tôn ở sau nó
        wall, side = {}, math.tau / 36
        for spots, _, _, shades, order, _ in walls:
            for k in range(0, len(order), 3):
                tri = order[k:k + 3]
                if min(math.hypot(spots[n][0], spots[n][2]) for n in tri) > 0.65:
                    x, z = (sum(spots[n][axis] for n in tri) for axis in (0, 2))
                    wall.setdefault(math.floor(math.atan2(x, z) / side), []).append([(spots[n], shades[n]) for n in tri])
        highest = dict.fromkeys((root(points[k]) for k in indices), 0)
        for p, colour in {p: c for p, c in zip(points, colours)}.items():
            found = None
            for tri in wall[math.floor(math.atan2(p[0], p[2]) / side + 1e-6)]:
                (a, ca), (b, cb), (c, cc) = tri
                n = models.cross(models.sub(b, a), models.sub(c, a))
                way = (p[0], 0, p[2])                           # tia nằm ngang từ trục bồn qua đỉnh
                if abs(models.dot(n, way)) < 1e-12:
                    continue
                t = models.dot(n, models.sub(a, (0, p[1], 0))) / models.dot(n, way)
                q = (t * p[0], p[1], t * p[2])
                part = [models.dot(models.cross(models.sub(v, u), models.sub(q, u)), n) / models.dot(n, n)
                        for u, v in ((b, c), (c, a), (a, b))]
                if min(part) > -0.002:
                    found = (1 - t) * math.hypot(p[0], p[2]), [sum(w * s[k] for w, s in zip(part, (ca, cb, cc))) for k in range(3)]
            self.assertIsNotNone(found, p)
            out, tin = found
            highest[root(p)] = max(highest[root(p)], out)
            self.assertGreater(out, -0.0015)
            share = sum(colour) / sum(tin)
            self.assertTrue(0.55 < share < 1.01, (p, share))     # màu của tôn ngay chỗ đó, chỉ sẫm nhẹ ở sườn
            for a, b in zip(colour, tin):
                self.assertAlmostEqual(a / share, b, delta=0.03)
            if p in rim:                                        # mép tan vào mặt tôn: khít, cùng màu
                self.assertLess(out, 0.003)
                self.assertGreater(share, 0.95)
        self.assertEqual(len(highest), len(odd_models.HANDS))
        for out in highest.values():                            # bàn nào cũng phồng ra ngoài
            self.assertTrue(0.025 < out < 0.05, highest)
        # điểm ngắm sát ngay ngoài thành bồn
        x, y, z = (a - b for a, b in zip(self.items[own.target].frame[9:], tank[9:]))
        self.assertAlmostEqual(math.hypot(x, z), odd_models.TANK_R + 0.06, delta=0.03)

    def test_empty_raincoat_faces_whoever_comes_out_of_the_gate(self):
        item = self.items["hem/ao_mua_ngoi/Lech/Ao/than"]
        front = item.frame[2:9:3]
        away = (0.0 - item.frame[9], 7.0 - item.frame[11])
        self.assertGreater((front[0] * away[0] + front[2] * away[1]) / math.hypot(*away), 0.8)

    def test_the_sitter_is_only_seen_from_outside(self):
        """Đêm bắt đầu ngay cạnh ghế: only_from_outside.gd giấu bóng người khi mắt người chơi ở trong phòng."""
        own = self.found["bong_nguoi_ban_truc"]
        self.assertFalse([p for p in flatten.under(self.items, own.path) if self.items[p].kind == "CollisionShape3D"])
        watcher = self.items[own.path + "/NgoaiPhong"]
        self.assertEqual((watcher.props["figure"], watcher.props["room"]),
                         ('NodePath("..")', 'NodePath("../../TrongNha/Khoi")'))
        room = self.items["san/TrongNha/Khoi"]
        script = (ROOT / "src/anomaly/only_from_outside.gd").read_text(encoding="utf-8")
        margin = float(re.search(r"^const MARGIN := ([\d.]+)", script, re.M).group(1))
        half = [v / 2 + margin for v in flatten.size_of(room.props["@shape"])]
        inside = lambda p: all(abs(a - b) < h for a, b, h in zip(p, room.frame[9:], half))
        from tests.test_walk import spawn
        x, _, z = spawn()[9:]
        self.assertTrue(inside((x, 1.6, z)))
        self.assertTrue(inside(self.items[own.target].frame[9:]))
        self.assertFalse(inside(eye_of("bong_nguoi_ban_truc", "san")))
        self.assertFalse(inside((5.2, 1.6, layout.HALL_Z - 0.35)), "dí mặt vào kính từ ngoài thì vẫn thấy")
        door = sum(layout.GUARD_DOOR) / 2
        self.assertTrue(inside((door, 1.6, layout.HALL_Z + 0.1)), "ngưỡng cửa đã là trong phòng")
        # máy ảnh bỏ qua sai lệch không hiện
        phone = (ROOT / "src/player/phone_camera.gd").read_text(encoding="utf-8")
        self.assertIn("not anomaly.is_visible_in_tree()", phone)
        # ngồi đúng ghế, mặt về phía kính
        sitter, chair = (self.items[p].frame for p in (own.path, "san/Do/ghe_truc"))
        for a, b in zip(sitter, chair):
            self.assertAlmostEqual(a, b, places=4)
        self.assertLess(sitter[8], -0.99)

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
            self.assertLess(sum(map(light.surfaces_of, items.values())) + light.draws_beside(), 1500, night)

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

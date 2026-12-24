"""Đồ bày trong khu nhà: đứng đúng chỗ, không chồng nhau, không chắn lối, không chắn ảnh."""
import itertools
import math
import re
import unittest

from tests.test_anomaly_scene import STANDS
from tests.test_levelgen import walk
from tools.levelgen import build, dressing, flatten, glb_info, layout, light, upper

F = layout.FLOOR_2
BASES = [layout.base_of(k) for k in layout.FLOORS]
TOUCH = 0.012                       # được lún vào nhau chừng này (m)
BODY, HEAD = 0.3, 1.75              # thân người chơi
# Khối vỏ nhà mà đồ được phép cắm vào: khung cửa các căn x03 nằm trong ô cửa.
IN_WALL = {"khung_203", "khung_303", "khung_403", "khung_503"}
ON_WALL = ("cua_go", "chuong_cop", "ban_tho", "den_ong", "van_cua", "tuong_anh")
ON_FLOOR = ("cua_go", "chuong_cop", "ban_tho", "dep", "chau_cay", "ban_tron", "ghe_nhua", "ghe_go",
            "ghe_phu_khan", "tham_chan", "khung_cua", "canh_cua",
            "van_cua", "gach_vo", "ma_no_canh", "may_khau", "ban_truc")


def emits(material):
    if material.path:
        material = flatten.read(flatten.local(material.path))[2][""]
    return material.props.get("emission_enabled") == "true"


def glow_state(item):
    """(số mặt tự sáng, số mặt) của một lưới, tính cả vật liệu ghi đè trên node."""
    if item.kind == "glb":
        part = glb_info.parts(item.source)[item.path.rpartition("/")[2]]
        surfaces, own = part.surfaces, set(part.glowing)
    else:
        mesh = item.props["@mesh"]
        material = flatten.link(mesh.props.get("material"), mesh.items)
        surfaces, own = 1, {0} if material and emits(material) else set()
    lit = 0
    for k in range(surfaces):
        over = item.props.get("@material_override") \
            or item.props.get(f"@surface_material_override/{k}")
        lit += emits(over) if over else k in own
    return lit, surfaces


def overlap(a, b):
    """Độ lún nhỏ nhất theo ba trục của hai khung bao; âm hoặc 0 là không chạm."""
    return min(min(a[1][k], b[1][k]) - max(a[0][k], b[0][k]) for k in range(3))


def shell():
    """Khung nhà nhìn thấy được, trừ lan can mảnh."""
    return [(b.name, (tuple(c - s / 2 for c, s in zip(b.center, b.size)),
                      tuple(c + s / 2 for c, s in zip(b.center, b.size))))
            for b in layout.build() if b.visible and not b.rot_z]


class DressingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.areas = dressing.build()
        cls.items = flatten.building()
        cls.shell = shell()
        cls.props = [p for a in cls.areas.values() for p in a.props]
        # mỗi món một khung bao: đồ .glb, nhóm khối, và các món có script trong cảnh khu
        cls.things = {p.name: dressing.prop_bounds(p) for p in cls.props}
        for area in cls.areas.values():
            for block in area.blocks:
                name, box = block.group or block.name, dressing.block_bounds(block)
                old = cls.things.get(name, box)
                cls.things[name] = tuple(tuple(f(a, b) for a, b in zip(o, n))
                                         for f, o, n in zip((min, max), old, box))
        for path in ("tang2/dep_quay_ra/Thuong/Dep", "tang2/di_anh_nhin/Thuong/Anh",
                     "tang2/DenChapChon/Den", "tang2/QuatTran", "san/BanTruc/Ban"):
            boxes = [flatten.bounds(i) for k, i in cls.items.items()
                     if k.startswith(path + "/") and i.kind == "glb"]
            cls.things[path.rpartition("/")[0] or path] = (
                tuple(min(b[0][k] for b in boxes) for k in range(3)),
                tuple(max(b[1][k] for b in boxes) for k in range(3)))
        cls.solid = [(path, flatten.bounds(i)) for path, i in cls.items.items()
                     if i.kind == "CollisionShape3D" and "/Vung/" not in path
                     and "/TrongNha/" not in path and "/chan/" not in path
                     and not path.rpartition("/")[2].startswith("doc_")]

    def area_of(self, prop):
        return next(name for name, area in self.areas.items() if any(p is prop for p in area.props))

    def test_names_are_unique_across_areas(self):
        names = [x.name for a in self.areas.values() for x in (*a.props, *a.blocks, *a.lamps)]
        self.assertEqual(sorted(set(names)), sorted(names))

    def test_nothing_is_inside_the_building(self):
        for name, box in self.things.items():
            if name in IN_WALL:
                continue
            for wall, solid in self.shell:
                self.assertLessEqual(overlap(box, solid), TOUCH, f"{name} lún vào {wall}")

    def test_props_do_not_cross_each_other(self):
        # `under` nêu rõ món nào được nằm trên hay dưới món nào
        allowed = {frozenset((p.name, other)) for p in self.props for other in p.under}
        allowed |= {frozenset(("ban_an", name)) for name in ("thuoc_day", "thuoc_het")}
        for cage in ("chuong_cop", "chuong_cop_3"):                     # bóng treo trong chuồng
            allowed.add(frozenset((f"bong_{cage}", cage)))
        for (a, box), (b, other) in itertools.combinations(self.things.items(), 2):
            if frozenset((a, b)) not in allowed:
                self.assertLessEqual(overlap(box, other), TOUCH, f"{a} và {b}")

    def test_wall_props_touch_their_wall(self):
        for prop in self.props:
            if prop.model not in ON_WALL:
                continue
            back = dressing.turned((0, 0, -1), prop.turn)
            spot = tuple(a + 0.02 * b for a, b in zip(prop.at, back))
            spot = (spot[0], spot[1] + 0.05, spot[2])
            self.assertTrue(any(all(lo <= v <= hi for lo, v, hi in zip(box[0], spot, box[1]))
                                for _, box in self.shell), f"{prop.name} không có tường sau lưng")
            axis = 0 if abs(back[0]) > 0.5 else 2
            self.assertTrue(any(abs(box[k][axis] - prop.at[axis]) < 0.005 for _, box in self.shell
                                for k in (0, 1)), f"{prop.name} hở khỏi tường")

    def test_floor_props_stand_on_the_floor(self):
        for prop in self.props:
            if prop.model not in ON_FLOOR:
                continue
            low, high = dressing.prop_bounds(prop)
            floor = prop.at[1]
            self.assertIn(floor, [0, *BASES], prop.name)
            for x, z in itertools.product((low[0], high[0]), (low[2], high[2])):
                self.assertTrue(any(abs(box[1][1] - floor) < 1e-6
                                    and box[0][0] - 1e-3 <= x <= box[1][0] + 1e-3
                                    and box[0][2] - 1e-3 <= z <= box[1][2] + 1e-3
                                    for _, box in self.shell), f"{prop.name} thò ra ngoài sàn")

    def test_things_on_furniture_rest_on_it(self):
        table = self.things["ban_an"][1][1]
        self.assertLess(abs(self.things["mam_com"][0][1] - table), 0.008)
        for name in ("thuoc_day", "thuoc_het"):
            self.assertLess(abs(self.things[name][0][1] - table), 0.004, name)
            for k in (0, 2):        # nằm gọn trên mặt bàn tròn
                self.assertLess(max(abs(self.things[name][m][k] - dressing.TABLE[k]) for m in (0, 1)), 0.37)
        self.assertLess(abs(self.things["tivi"][0][1] - self.things["tu_tivi"][1][1]), 0.004)

    # --- Lối đi ---

    def hits(self, x, feet, z, half):
        low, high = (x - half, feet + 0.05, z - half), (x + half, feet + HEAD, z + half)
        return [name for name, box in self.solid if overlap((low, high), box) > 1e-6]

    def test_walkways_stay_wide(self):
        # Ô vuông rộng 0,9 m đi hết các lối này mà không chạm gì có va chạm.
        # Tâm hành lang nằm giữa chỗ đồ dựa tường và tấm chắn lan can (dày 5 cm mỗi bên).
        ring = [(5.52, F, -4.52), (-5.52, F, -4.52), (-5.52, F, 4.52), (5.52, F, 4.52), (5.52, F, -4.52)]
        homes = {f"trong {k}03": [(0, layout.base_of(k), -7.6), (-0.65, layout.base_of(k), -8.8),
                                  (-0.65, layout.base_of(k), -10.9)] for k in (3, 4, 5)}
        paths = {
            **{f"vòng hành lang tầng {k}": [(x, layout.base_of(k), z) for x, _, z in ring]
               for k in layout.FLOORS},
            **homes,
            "trong 203, từ sau cửa tới bàn thờ": [(-0.3, F, -7.75), (-0.75, F, -8.4), (-0.75, F, -10.0)],
            "trong 203, ra sau bàn": [(-0.75, F, -10.0), (-0.3, F, -11.0)],
            "sân từ cổng tới cầu thang": [(0, 0, 5.4), (0, 0, 3.2), (4.0, 0, 3.0), (6.4, 0, 0.8)],
            "bàn trực": [(0, 0, 3.6), (-3.4, 0, 3.6)],
        }
        for name, points in paths.items():
            for x, y, z in walk(points, 0.04):
                self.assertEqual(self.hits(x, y, z, 0.45), [], f"{name} tại {(x, y, z)}")

    def test_door_203_and_stairs_stay_free(self):
        for point in walk([(0, F, -4.9), (0, F, -6.1), (-0.05, F, -7.6)], 0.04):
            self.assertEqual(self.hits(*point, BODY), [], point)
        for x, z in itertools.product((6.3, 6.65, 7.3), (-0.9, -0.7)):
            self.assertEqual(self.hits(x, F, z, BODY), [], "đầu cầu thang")
        self.assertEqual(self.hits(6.6, 0, 0.8, BODY), [], "chân cầu thang")

    def test_spawn_is_free(self):
        self.assertEqual(self.hits(0, F, -5, 0.6), [])

    def test_player_cannot_walk_through_big_props(self):
        for prop in self.props:
            low, high = dressing.prop_bounds(prop)
            tall = high[1] - low[1] > 0.4 and prop.at[1] in (0, *BASES)
            # cửa và ván đóng cửa mỏng, áp sát tường có va chạm; cửa mang va chạm riêng thì `apart`
            flat = prop.model in ("cua_go", "van_cua") and not prop.apart
            self.assertEqual(bool(prop.solid), tall and not flat, prop.name)

    def test_colliders_are_on_the_world_layer_and_know_their_surface(self):
        for path, item in self.items.items():
            if item.kind == "StaticBody3D" and "/Do/" in path:
                self.assertNotIn("collision_layer", item.props)
            if item.kind == "CollisionShape3D" and ("/Do/" in path or "BanTruc/Than" in path):
                self.assertRegex(item.props.get("metadata/vat_lieu", ""), r'^"\w+"$', path)

    # --- Ảnh ---

    def blockers(self, start, end):
        way = tuple(b - a for a, b in zip(start, end))
        return [name for name, box in self.solid if light.blocked([(*box, None)], start, way, 1.0)]

    def test_props_do_not_hide_anomalies(self):
        for name, (x, z) in STANDS.items():
            target = self.items[f"tang2/{name}/Diem"].frame[9:]
            self.assertEqual(self.blockers((x, F + 1.6, z), target), [], name)
        # nhìn từ nhiều chỗ khác nữa: từng sai lệch không bị khuất ở phần lớn chỗ đứng gần
        for name, spots in {
                "di_anh_nhin": [(-1, -8.4), (-0.5, -9), (-0.3, -10.6), (-1.5, -11.2), (-0.05, -7.3)],
                "dep_quay_ra": [(-1.5, 4.6), (1.2, 4.4), (0.6, 5.0), (-2.4, 4.5)],
                "so_phong_trung": [(3, -4.6), (4, -5), (6.2, -4.4), (5.4, -3 + -1.5)]}.items():
            for x, z in spots:
                target = self.items[f"tang2/{name}/Diem"].frame[9:]
                self.assertEqual(self.blockers((x, F + 1.6, z), target), [], (name, x, z))

    def test_reference_cameras_and_bench_path_are_free(self):
        photos = (flatten.ROOT / "src/night/reference_photos.gd").read_text(encoding="utf-8")
        vectors = lambda text: [tuple(map(float, v.split(","))) for v in re.findall(r"Vector3\(([^)]+)\)", text)]
        eyes = vectors(photos)
        self.assertEqual(len(eyes), 8)
        bench = (flatten.ROOT / "src/debug/bench.gd").read_text(encoding="utf-8")
        points = vectors(bench.partition("POINTS")[2].partition("]\n")[0])
        self.assertEqual(len(points), 6)
        boxes = list(self.things.items()) + self.shell
        for name, box in boxes:
            for p in [*eyes[::2], *walk(points, 0.05)]:
                near = max(max(lo - v, v - hi) for lo, v, hi in zip(box[0], p, box[1]))
                self.assertGreater(near, 0.05, f"{name} sát máy quay tại {p}")
        # điểm nhìn của ba ảnh có sai lệch không bị đồ nào che
        for eye, look in zip(eyes[:6:2], eyes[1:6:2]):
            toward = tuple(a + 0.93 * (b - a) for a, b in zip(eye, look))
            self.assertEqual(self.blockers(eye, toward), [], eye)

    def test_portrait_looks_at_the_door(self):
        # di_anh_liec liếc về -X của món; từ chỗ treo, phía đó phải là cửa 203
        for state in ("Thuong", "Lech"):
            item = self.items[f"tang2/di_anh_nhin/{state}/Anh/than"]
            low, high = flatten.bounds(item)
            self.assertAlmostEqual(low[0], -layout.APARTMENT_X, places=4)
            self.assertAlmostEqual((low[1] + high[1]) / 2, F + 1.5, delta=0.1)
        here = item.frame[9:]
        glance = tuple(a - b for a, b in zip(flatten.move(item.frame, (-1, 0, 0)), here))
        door = (0 - here[0], 0, -layout.HALL_Z - here[2])
        self.assertGreater(sum(a * b for a, b in zip(glance, door)) / math.hypot(*door), 0.7)
        self.assertEqual(item.source, "di_anh_liec")

    def test_doors_and_signs(self):
        doors = {p.name: p for p in self.props if p.model == "cua_go"}
        self.assertEqual(sorted(doors), [f"cua_{k}0{n}" for k in layout.FLOORS for n in (1, 2, 4, 5, 6, 7)])
        for path, item in self.items.items():
            if not path.endswith("/Tam"):
                continue
            box = flatten.bounds(item)
            for name, other in self.things.items():
                self.assertLessEqual(overlap(box, other), 0, f"{path} chạm {name}")
            touching = [n for n, wall in self.shell if n.startswith("tuong_tang") and any(
                abs(box[a][k] - wall[b][k]) < 1e-4 for a, b, k in ((0, 1, 0), (1, 0, 0), (0, 1, 2), (1, 0, 2)))]
            self.assertTrue(touching, f"{path} hở khỏi tường")

    def test_signs_match_doors_and_skip_the_ones_anomalies_own(self):
        texts = {}
        for path, item in self.items.items():
            if item.kind == "Label3D" and "/Lech/" not in path:
                texts.setdefault(item.props["text"].strip('"'), []).append(path)
        numbers = {str(k * 100 + n) for k in layout.FLOORS for n in range(1, 8)}
        self.assertEqual(set(texts), numbers - {"503"})     # so_503_nguoc sẽ tự mang biển 503
        self.assertEqual({n: p for n, p in texts.items() if len(p) != 1}, {})
        self.assertNotIn("/Do/", texts["204"][0])           # so_phong_trung giữ biển 204
        doors = {p.name[4:]: p.at for p in self.props if p.model == "cua_go"}
        doors |= {f"{k}03": (0, layout.base_of(k), -layout.HALL_Z) for k in layout.FLOORS}
        for number, (path,) in texts.items():
            frame = self.items[path].frame
            self.assertLess(math.dist(frame[9::2], doors[number][::2]), 0.8, number)
            self.assertAlmostEqual(frame[10] - doors[number][1], 1.65, delta=0.1, msg=number)
            front = tuple(a - b for a, b in zip(flatten.move(frame, (0, 0, 1)), frame[9:]))
            inward = (1, 0, 0) if frame[9] < -6.5 else (0, 0, 1 if frame[11] < 0 else -1)
            self.assertLess(math.dist(front, inward), 1e-4, number)

    def test_door_304_can_vanish_whole(self):
        # Cửa, biển số, bóng và va chạm đều nằm trong một node, không gì của cửa ở ngoài.
        # Ẩn node không tắt va chạm: sai lệch mat_cua_304 phải tự tắt Than/Khoi.
        inside = {p.removeprefix("tang3/Do/cua_304/"): i for p, i in self.items.items()
                  if p.startswith("tang3/Do/cua_304/")}
        for child in ("Canh/than", "Than/Khoi", "bong_cua_304", "bien_304/Tam", "bien_304/So"):
            self.assertIn(child, inside)
        self.assertEqual(inside["Canh/than"].props["gi_mode"], "2")
        self.assertEqual([p for p in self.items if "304" in p and "/cua_304" not in p
                          and "tham_304" not in p], [])
        self.assertIn("tang3/Do/tham_304/than", self.items)
        dynamic = {p.name for p in self.props if p.model == "cua_go" and p.dynamic}
        self.assertGreaterEqual(len(dynamic), 4)            # không phải cánh cửa duy nhất không bake

    def test_room_is_left_for_later_anomalies(self):
        x, y, z = upper.POT_306
        kept = {"chậu 306": ((x - 0.25, y, z - 0.25), (x + 0.25, y + 1, z + 0.25)),
                "trần 306": ((x - 0.6, y + 2.7, z - 0.6), (x + 0.6, y + 3.2, z + 0.25))}
        x, y, z = upper.CHAIRS_403
        kept["ghế nhỏ 403"] = ((x - 0.6, y, z - 0.6), (x + 0.6, y + 1, z + 0.6))
        low, high = self.things["tu_tivi_403"]
        kept["tivi 403"] = ((low[0], high[1] + 0.001, low[2]), (high[0], high[1] + 0.5, high[2]))
        x, y, z = upper.TABLE_503
        kept["mâm cơm 503"] = ((x - 0.3, y + 0.75, z - 0.3), (x + 0.3, y + 1, z + 0.3))
        y = layout.FLOOR_4
        for name, (x, z) in {"bắc": ((-7, 7), (-6, -4)), "nam": ((-7, 7), (4, 6)),
                             "tây": ((-7, -5), (-4, 4)), "đông": ((5, 7), (-4, 4))}.items():
            kept[f"trần tầng 4 {name}"] = ((x[0], y + 2.9, z[0]), (x[1], y + 3.2, z[1]))
        for spot, box in kept.items():
            for name, thing in self.things.items():
                self.assertLessEqual(overlap(box, thing), 0, f"{name} chiếm chỗ {spot}")

    def test_floor_4_south_has_no_working_light(self):
        for lamp in light.lights(self.items):
            if layout.FLOOR_4 < lamp.at[1] < layout.FLOOR_5:
                self.assertFalse(lamp.at[2] > 0.5, lamp.name)
        for path, item in self.items.items():
            if path.startswith("tang4/Do/ong_nam") and path.endswith("/ong_sang"):
                self.assertEqual(glow_state(item)[0], 0, path)

    # --- Không bake, bóng giả ---

    def test_unbaked_props_have_a_fake_shadow(self):
        plain = [p for p in self.props if p.dynamic]
        self.assertGreaterEqual(len(plain), 8)          # nhiều hơn hẳn ba sai lệch
        for path, item in self.items.items():
            if item.kind == "glb" and "/Do/" in path and item.source in light.UNBAKED_MODELS:
                self.assertEqual(item.props["gi_mode"], "2", path)
        for prop in plain:
            inside = f"{prop.name}/" if prop.apart else ""
            shadow = self.items[f"{self.area_of(prop)}/Do/{inside}bong_{prop.name}"]
            self.assertEqual((shadow.props["gi_mode"], shadow.props["cast_shadow"]), ("0", "0"))
            low, high = flatten.bounds(shadow)
            under, over = dressing.prop_bounds(prop)
            self.assertTrue(all(low[k] < under[k] and over[k] < high[k] for k in (0, 2)), prop.name)
        ordinary = [p for p in plain if p.model == "dep" and p.at[2] > -6]
        self.assertGreaterEqual(len(ordinary), 2)       # đôi dép lạ không phải đôi duy nhất
        self.assertGreater(len({round(p.turn) for p in ordinary}), 1)

    # --- Đèn ---

    def test_lights_bake_modes(self):
        lamps = {p: i for p, i in self.items.items() if i.kind in ("OmniLight3D", "SpotLight3D")}
        self.assertGreater(len(lamps), 10)
        moving = [p for p, i in lamps.items() if i.props.get("light_bake_mode") != "1"]
        self.assertEqual(moving, ["tang2/DenChapChon/Sang"])
        # tắt hẳn khỏi bake: chế độ động (2) vẫn để lại ánh sáng dội đứng yên trong lightmap
        self.assertEqual(lamps[moving[0]].props["light_bake_mode"], "0")
        shadowed = [p for p, i in lamps.items() if i.props.get("shadow_enabled") == "true"]
        self.assertEqual(shadowed, moving)

    def test_wall_tubes_shine_down_into_the_corridor(self):
        lamps = {lamp.name: lamp for lamp in light.lights(self.items)}
        tubes = [n for n in lamps if "/sang_" in n] + ["DenChapChon/Sang"]
        self.assertGreaterEqual(len(tubes), 5)
        for name in tubes:
            lamp = lamps[name]
            self.assertLess(lamp.aim[1], -0.5, f"{name} rọi lên")
            self.assertLess(lamp.aim[2] * lamp.at[2], 0, f"{name} rọi vào tường")
            floor = lamp.at[1] - (lamp.at[1] % layout.STOREY)
            power, _, _ = lamp.reaches((lamp.at[0], floor, lamp.at[2]), (0, 1, 0))
            self.assertGreater(power * max(lamp.color), 0.15, name)

    def test_baked_lights_hang_in_open_air(self):
        # Đèn nằm trong lưới được bake thì chính lưới đó che mất nó.
        baked = [(p, box) for p, i in self.items.items()
                 if i.kind in ("glb", "MeshInstance3D") and i.shown and i.props.get("gi_mode", "1") == "1"
                 and i.source not in ("chuong_cop", "ban_truc", "ban_tho")
                 for box in (flatten.shell_boxes(i) or (0, [flatten.bounds(i)]))[1]]
        for path, item in self.items.items():
            if item.kind not in ("OmniLight3D", "SpotLight3D"):
                continue
            for name, box in baked:
                near = max(max(lo - v, v - hi) for lo, v, hi in zip(box[0], item.frame[9:], box[1]))
                self.assertGreater(near, 0.05, f"{path} nằm trong hoặc sát {name}")

    def test_glowing_parts_are_not_baked_twice(self):
        glowing = {}
        for path, item in self.items.items():
            if item.kind in ("glb", "MeshInstance3D"):
                lit, surfaces = glow_state(item)
                if lit:
                    glowing[path] = lit == surfaces
        for name in ("den_nam/ong_sang", "ban_tho/den_do", "ban_tho/do_tho", "tivi/than", "Ban/bong_den"):
            self.assertTrue(any(path.endswith(name) for path in glowing), name)
        for path, whole in glowing.items():             # chỉ gi_mode 1 mới vào lightmap
            self.assertEqual(self.items[path].props.get("gi_mode"), "0" if whole else "2", path)

    def test_range_does_not_give_an_anomaly_away(self):
        # Món thường trông giống món lạ phải ẩn hiện cùng tầm; bóng giả cũng vậy.
        def reach(item):
            return item.number("visibility_range_end")
        ranges = {}
        for path, item in self.items.items():
            name = next((n for n in STANDS if f"/{n}/" in path), None)
            if name and item.kind == "glb":
                ranges.setdefault(item.source, set()).add(reach(item))
                shadow = self.items.get(f"tang2/{name}/BongGia")
                if shadow:
                    ranges[item.source].add(reach(shadow))
        self.assertIn("dep", ranges)
        for model, found in ranges.items():
            self.assertEqual(len(found), 1, model)
        twins = [p for p in self.props if p.model in ranges]
        self.assertGreaterEqual(len(twins), 3)
        for prop in twins:
            area = self.area_of(prop)
            for path, item in self.items.items():
                if path.startswith(f"{area}/Do/{prop.name}/") or path == f"{area}/Do/bong_{prop.name}":
                    self.assertEqual({reach(item)}, ranges[prop.model], path)

    def test_every_baked_mesh_gets_texels(self):
        sizes = light.lightmap_texels(self.items)
        self.assertGreater(len(sizes), 200)
        self.assertGreaterEqual(min(min(s) for s in sizes.values()), 2)
        self.assertLess(sum(a * b for a, b in sizes.values()), 4096 * 4096)
        # mọi món .glb bake phải có gi_mode viết rõ
        for path, item in self.items.items():
            if item.kind == "glb" and "/Do/" in path:
                self.assertIn(item.props.get("gi_mode"), ("0", "1", "2"), path)

    def test_every_place_has_light_before_and_after_baking(self):
        import random
        ambient, sky, _ = light.settings()
        self.assertGreater(max(ambient), 0.05)          # chưa bake cũng không đen kịt
        bake = light.Bake(self.items, sky)
        rng = random.Random(3)
        for name, p, n in light.SPOTS:
            before = [a + sum(lamp.reaches(p, n)[0] * lamp.color[k] for lamp in light.lights(self.items))
                      for k, a in enumerate(ambient)]
            after = [a + b for a, b in zip(bake.direct(p, n), bake.indirect(p, n, 120, rng))]
            for lamp in light.lights(self.items):       # ống chập chờn vẫn sáng trực tiếp
                if not lamp.baked:
                    after = [a + lamp.reaches(p, n)[0] * c for a, c in zip(after, lamp.color)]
            for label, value in (("trước", before), ("sau", after)):
                self.assertGreater(max(value), 0.03, f"{name}: {label} bake quá tối")
                self.assertLess(max(value), 4.0, f"{name}: {label} bake cháy sáng")

    def test_desk_is_out_of_the_rain(self):
        low, high = self.things["san/BanTruc"]
        self.assertTrue(low[2] > layout.WELL_Z or high[2] < -layout.WELL_Z)
        desk = self.items["san/BanTruc"].frame[9:]
        self.assertEqual(desk, dressing.DESK)           # ghế và đèn đặt theo số này

    def test_generated_scenes_name_real_children(self):
        for area in self.areas:
            text = (build.ROOT / f"scenes/generated/do_{area}.tscn").read_text(encoding="utf-8")
            for prop in self.areas[area].props:
                for child in glb_info.parts(prop.model):
                    at = f"{prop.name}/Canh" if prop.apart else prop.name
                    self.assertIn(f'[node name="{child}" parent="{at}"]', text)


if __name__ == "__main__":
    unittest.main()

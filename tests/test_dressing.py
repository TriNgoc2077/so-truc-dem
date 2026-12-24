"""Đồ bày trong khu nhà: đứng đúng chỗ, không chồng nhau, không chắn lối, không chắn ảnh."""
import itertools
import math
import re
import unittest

from tests.test_anomaly_scene import STANDS
from tests.test_levelgen import walk
from tools.levelgen import build, dressing, flatten, glb_info, layout, light

F = layout.FLOOR_2
TOUCH = 0.012                       # được lún vào nhau chừng này (m)
BODY, HEAD = 0.3, 1.75              # thân người chơi
# Khối vỏ nhà mà đồ được phép cắm vào: khung cửa 203 nằm trong ô cửa.
IN_WALL = {"khung_203"}
ON_WALL = ("cua_go", "chuong_cop", "ban_tho", "den_ong")
ON_FLOOR = ("cua_go", "chuong_cop", "ban_tho", "dep", "chau_cay", "ban_tron", "ghe_nhua", "ghe_go",
            "ghe_phu_khan", "tham_chan", "khung_cua", "canh_cua")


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
        allowed.add(frozenset(("bong_chuong_cop", "chuong_cop")))       # bóng treo trong chuồng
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
            floor = 0 if prop.at[1] < 1 else F
            self.assertAlmostEqual(prop.at[1], floor, places=6, msg=prop.name)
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
        paths = {
            "vòng hành lang": ring,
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
            tall = high[1] - low[1] > 0.4 and prop.at[1] in (0, F)
            self.assertEqual(bool(prop.solid), tall and prop.model != "cua_go", prop.name)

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
        self.assertEqual(sorted(doors), [f"cua_{n}" for n in (201, 202, 204, 205, 206, 207)])
        for path, item in self.items.items():
            if not path.endswith("/Tam"):
                continue
            box = flatten.bounds(item)
            for name, other in self.things.items():
                self.assertLessEqual(overlap(box, other), 0, f"{path} chạm {name}")
            touching = [n for n, wall in self.shell if n.startswith("tuong_tang2") and any(
                abs(box[a][k] - wall[b][k]) < 1e-4 for a, b, k in ((0, 1, 0), (1, 0, 0), (0, 1, 2), (1, 0, 2)))]
            self.assertTrue(touching, f"{path} hở khỏi tường")

    # --- Không bake, bóng giả ---

    def test_unbaked_props_have_a_fake_shadow(self):
        plain = [p for p in self.props if p.dynamic]
        self.assertGreaterEqual(len(plain), 8)          # nhiều hơn hẳn ba sai lệch
        for path, item in self.items.items():
            if item.kind == "glb" and "/Do/" in path and item.source in light.UNBAKED_MODELS:
                self.assertEqual(item.props["gi_mode"], "2", path)
        for prop in plain:
            area = "tang2" if prop in self.areas["tang2"].props else "san"
            shadow = self.items[f"{area}/Do/bong_{prop.name}"]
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
        baked = [(p, flatten.bounds(i)) for p, i in self.items.items()
                 if i.kind in ("glb", "MeshInstance3D") and i.shown and i.props.get("gi_mode", "1") == "1"
                 and i.source not in ("chuong_cop", "ban_truc", "ban_tho")]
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
            area = "tang2" if prop in self.areas["tang2"].props else "san"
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
            text = (build.OUTPUT / f"do_{area}.tscn").read_text(encoding="utf-8")
            for prop in self.areas[area].props:
                for child in glb_info.parts(prop.model):
                    self.assertIn(f'[node name="{child}" parent="{prop.name}"]', text)


if __name__ == "__main__":
    unittest.main()

"""Đồ bày trong khu nhà: đứng đúng chỗ, không chồng nhau, không chắn lối, không chắn ảnh."""
import itertools
import json
import math
import re
import unittest
from dataclasses import replace

from tests.test_anomaly_scene import STANDS, blockers as ray, photos, sights
from tests.test_levelgen import walk
from tests.test_walk import spawn
from tools.levelgen import build, changes, dressing, flatten, glb_info, layout, light, lower, roof, upper
from tools.levelgen.pieces import SEE, SEE_MARGIN, SIGN_SEE, solids
from tools.propgen import preview as models, street

F = layout.FLOOR_2
BASES = [layout.base_of(k) for k in (*layout.FLOORS, 6)]        # 6 là sân thượng
TOUCH = 0.012                       # được lún vào nhau chừng này (m)
BODY, HEAD = 0.3, 1.75              # thân người chơi
# Khối vỏ nhà mà đồ được phép cắm vào: khung cửa các căn x03 nằm trong ô cửa.
IN_WALL = {"khung_203", "khung_303", "khung_403", "khung_503", "khung_truc", "khung_kinh"}
ON_WALL = ("gia_rua_mat", "lich_ngay_17", "dong_ho_dien_tang", "tranh_tre_con",
           "cua_go", "chuong_cop", "ban_tho", "den_ong", "van_cua", "tuong_anh", "hop_thu", "cua_cuon",
           "cua_so", "cua_thang_may", "bang_nut", "bang_tin", "lich_treo", "bang_chia_khoa",
           "tuong_quang_cao")
ON_FLOOR = ("gau_ghim", "xe_dap_dung", "ke_giay",
            "cua_go", "chuong_cop", "ban_tho", "dep", "chau_cay", "ban_tron", "ghe_nhua", "ghe_go",
            "ghe_phu_khan", "tham_chan", "khung_cua", "canh_cua",
            "van_cua", "gach_vo", "ma_no_canh", "may_khau", "ban_truc", "ban_truc_bay", "cua_cuon", "cua_thang_may",
            "xe_may", "xe_may_phu_bat", "lop_xe", "bon_nuoc", "ghe_xep", "xe_hu_tieu", "ghe_ao_mua", "ong_cong",
            "gian_phoi", "cot_den", "mieu",
            "vuon_thung_xop", "chuong_bo_cau", "ton_gach", "hoa_giay", "chong_ghe")


# Mặt tiền gộp nhiều căn: hộp bao của nó trùm cả hẻm, nên xét từng mảnh rời.
WIDE = ("day_nha_tay_1", "day_nha_tay_2", "day_nha_dong_1", "day_nha_dong_2", "mat_tien", "day_dien")


def pieces(item):
    """Khung bao của từng mảnh rời (các tam giác chung đỉnh) trong một lưới .glb."""
    key = item.path
    if key not in pieces.cache:
        spots, corners = [], []
        start = 0
        surfaces, _ = models.load(glb_info.path_of(item.source))
        for name, part in glb_info.parts(item.source).items():
            if name == item.path.rpartition("/")[2]:
                for points, _, _, _, ids, _ in surfaces[start:start + part.surfaces]:
                    corners += [i + len(spots) for i in ids]
                    spots += [tuple(round(v, 4) for v in p) for p in points]
            start += part.surfaces
        parent = {p: p for p in spots}

        def root(p):
            while parent[p] != p:
                parent[p] = p = parent[parent[p]]
            return p
        for k in range(0, len(corners), 3):
            a, b, c = (root(spots[i]) for i in corners[k:k + 3])
            parent[a] = parent[b] = c
        groups = {}
        for p in parent:
            groups.setdefault(root(p), []).append(flatten.move(item.frame, p))
        pieces.cache[key] = [tuple(tuple(f(p[k] for p in g) for k in range(3)) for f in (min, max))
                             for g in groups.values()]
    return pieces.cache[key]


pieces.cache = {}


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
    """Độ lún của hai hộp vào nhau theo trục nông nhất; âm là rời nhau."""
    (ax, ay, az), (bx, by, bz) = a
    (cx, cy, cz), (dx, dy, dz) = b
    if az >= dz or cz >= bz:                    # đa số cặp rời nhau dọc hẻm: trả lời ngay, chỉ cần dấu đúng
        return min(bz, dz) - max(az, cz)
    return min(min(bx, dx) - max(ax, cx), min(by, dy) - max(ay, cy), min(bz, dz) - max(az, cz))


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
        cls.things = {p.name: dressing.prop_bounds(p) for p in cls.props if p.model not in WIDE}
        cls.wide = {p.name: [box for path, i in cls.items.items() if i.kind == "glb" and i.source == p.model
                             for box in pieces(i)] for p in cls.props if p.model in WIDE}
        for area in cls.areas.values():
            for block in area.blocks:
                name, box = block.group or block.name, dressing.block_bounds(block)
                old = cls.things.get(name, box)
                cls.things[name] = tuple(tuple(f(a, b) for a, b in zip(o, n))
                                         for f, o, n in zip((min, max), old, box))
        for path in ("tang2/dep_quay_ra/Thuong/Dep", "tang2/di_anh_nhin/Thuong/Anh",
                     "tang2/DenChapChon/Den", "tang2/QuatTran", "san/BanTruc/Ban", "san/QuatBan",
                     "nha_xe/DenChapChon/Den", "tang4/ghe_quay_tuong/Thuong", "tang4/tivi_thay_ban/Thuong",
                     "san/mieu_lua_xanh/Thuong"):
            boxes = [flatten.bounds(i) for k, i in cls.items.items()
                     if k.startswith(path + "/") and i.kind == "glb"]
            cls.things[path.rpartition("/")[0] if path.count("/") > 1 else path] = (
                tuple(min(b[0][k] for b in boxes) for k in range(3)),
                tuple(max(b[1][k] for b in boxes) for k in range(3)))
        cls.solid = [(path, flatten.bounds(i)) for path, i in cls.items.items()
                     if i.kind == "CollisionShape3D" and "/Vung/" not in path
                     and "/TrongNha/" not in path and "/chan/" not in path
                     and not path.endswith("/Than/Chan")        # cổng đang mở
                     and i.props.get("disabled") != "true"      # trạng thái lạ, test_anomaly_scene.py soát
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
        allowed.add(frozenset(("mieu", "san/mieu_lua_xanh")))           # ngọn nến trong miếu
        allowed.add(frozenset(("cay_bang", "san/mieu_lua_xanh")))       # hộp bao của tán cây trùm lên miếu
        for cage in ("chuong_cop", "chuong_cop_3"):                     # bóng treo trong chuồng
            allowed.add(frozenset((f"bong_{cage}", cage)))
        for (a, box), (b, other) in itertools.combinations(self.things.items(), 2):
            if frozenset((a, b)) not in allowed:
                self.assertLessEqual(overlap(box, other), TOUCH, f"{a} và {b}")

    # --- Mưa đi theo người (src/fx/rain_follow.gd) ---

    def test_rain_falls_only_in_the_open_and_rings_lie_on_a_floor(self):
        script = (flatten.ROOT / "src/fx/rain_follow.gd").read_text(encoding="utf-8")
        block = script[script.index("const PLACES"):script.index("const HEIGHT")]
        places = re.findall(r"sky = Rect2\(([^)]*)\),\s*ground = ([\d.]+),\s*floors = \[(.*?)\]", block, re.S)
        self.assertEqual(len(places), 2)
        (more,) = re.findall(r"more = \[Rect2\(([^)]*)\)\]", block)
        places.append((more, places[0][1], ""))         # mái căn 503
        rect = lambda text: (lambda x, z, w, d: (x, z, x + w, z + d))(*(float(v) for v in text.split(",")))
        shell = [box for _, box in self.shell]
        covers = [*shell, *(b for name, boxes in self.wide.items() if name != "day_dien" for b in boxes)]
        for sky, ground, floors in places:
            sky, ground = rect(sky), float(ground)
            for low, high in covers:                        # không mái, không mái hiên nào che trên vùng mưa
                if low[1] < ground + 1.8:
                    continue
                inside = min(min(high[0], sky[2]) - max(low[0], sky[0]), min(high[2], sky[3]) - max(low[2], sky[1]))
                self.assertLessEqual(inside, 0.02, (low, high))
            for text in re.findall(r"Rect2\(([^)]*)\)", floors):
                x0, z0, x1, z1 = rect(text)
                for i, j in itertools.product(range(9), repeat=2):
                    x, z = x0 + (x1 - x0) * (i + 0.5) / 9, z0 + (z1 - z0) * (j + 0.5) / 9
                    tops = [h[1] for l, h in shell if l[0] <= x <= h[0] and l[2] <= z <= h[2]
                            and abs(h[1] - ground) < 0.03]
                    self.assertTrue(tops, f"vòng nước lơ lửng ở {x:.2f}, {z:.2f}")

    def test_no_streak_is_seen_to_end_in_mid_air(self):
        scene = (flatten.ROOT / "src/fx/rain_follow.tscn").read_text(encoding="utf-8")
        script = (flatten.ROOT / "src/fx/rain_follow.gd").read_text(encoding="utf-8")
        number = lambda text, key: float(re.search(rf"^{key}([\d.]+)", text, re.M).group(1))
        streaks = scene[scene.index('[node name="Vet"'):]
        fall = number(streaks, "lifetime = ") * number(scene, "initial_velocity_max = ")
        # rơi quá mặt mái là mưa trong hành lang tầng 5
        self.assertLess(abs(fall - number(script, "const HEIGHT := ")), 0.2)
        # mắt sát tường chắn nhất nhìn qua mép ngoài nắp tường: tia đó tới cao độ mặt mái ở cách mặt trong bao xa
        cap = layout.WALL + roof.OVER
        hidden = (BODY + cap) * 1.6 / (1.6 - layout.RAIL_HEIGHT) - BODY
        skies = [tuple(map(float, t.split(","))) for t in re.findall(r"(?:sky = |more = \[)Rect2\(([^)]*)\)", script)]
        hall, room = (layout.HALL_X, -layout.HALL_Z), (layout.APARTMENT_X, layout.APARTMENT_Z)
        for (x, z, wide, deep), (side, back), east in ((skies[0], hall, False), (skies[1], room, True)):
            edges = [-side - x, back - z] + ([x + wide - side] if east else [z + deep - layout.HALL_Z])
            if east:                                    # hai vùng mưa giáp nhau, không hở không chồng
                self.assertAlmostEqual(z + deep, skies[0][1])
            for past in edges:                          # phía đông mái chính dừng trước buồng thang
                self.assertTrue(1.0 < past < hidden, (past, hidden))

    def test_facades_stay_clear_of_walls_and_props(self):
        # Mặt tiền, dây điện: từng mảnh rời không lún vào tường, vào đồ, hay vào mặt tiền khác.
        wires = {"day_dien"}                            # dây câu vào nhà thì chạm nhà
        out = [(n, b) for n, b in [*self.things.items(), *self.shell] if b[1][2] > 6.1]
        self.assertGreater(len(out), 40)
        for name, boxes in self.wide.items():
            self.assertGreater(len(boxes), 20, name)
            for other, box in out:
                # trụ giáp hai nhà dính thành một mảnh, hộp bao trùm cả gờ mái căn thấp bên cạnh
                if name in wires and other == "cot_den" or other.endswith("_go"):
                    continue
                for piece in boxes:
                    self.assertLessEqual(overlap(piece, box), TOUCH, f"{name} và {other}: {piece}")
        for a, b in itertools.combinations(set(self.wide) - wires, 2):
            for piece in self.wide[a]:
                for other in self.wide[b]:
                    self.assertLessEqual(overlap(piece, other), TOUCH, f"{a} và {b}")

    def test_nothing_hangs_at_head_height_outside(self):
        # Mái hiên, ban công, dây điện: trên lối đi giữa hẻm không gì thấp hơn 2,2 m nhô ra quá 40 cm.
        for name, boxes in self.wide.items():
            for low, high in boxes:
                if low[1] < 2.2 and high[2] > layout.HALL_Z + 0.5:
                    if name == "mat_tien":
                        self.assertLess(high[2] - layout.HALL_Z, 0.5, (name, low, high))
                    else:
                        self.assertGreater(min(abs(low[0]), abs(high[0])), layout.ALLEY_X - 0.41, (name, low, high))

    def test_wall_props_touch_their_wall(self):
        for prop in self.props:
            if prop.model not in ON_WALL:
                continue
            back = dressing.turned((0, 0, -1), prop.turn)
            spot = tuple(a + 0.02 * b for a, b in zip(prop.at, back))
            spot = (spot[0], spot[1] + 0.05, spot[2])
            if prop.name in {f"cua_{n}" for n in changes.AJAR}:         # che ô cửa hé: tường ở hai mép ô
                spot = (spot[0] + 0.47, *spot[1:])
            self.assertTrue(any(all(lo <= v <= hi for lo, v, hi in zip(box[0], spot, box[1]))
                                for _, box in self.shell), f"{prop.name} không có tường sau lưng")
            axis = 0 if abs(back[0]) > 0.5 else 2
            self.assertTrue(any(abs(box[k][axis] - prop.at[axis]) < 0.005 for _, box in self.shell
                                for k in (0, 1)), f"{prop.name} hở khỏi tường")

    def test_floor_props_stand_on_the_floor(self):
        for prop in self.props:
            if prop.model not in ON_FLOOR or prop.name == "chuong_cop_bac":     # cơi ngoài cửa sổ, không có sàn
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

    def test_small_stories_rest_on_their_furniture(self):
        for name, under in (("nua_giuong_203", "phan_chieu"), ("ao_cat_do_303", "ban_cat_mat"), ("thiep_303", "ban_cat_mat"),
                            ("co_tuong_3", "ban_co")):
            low, high = self.things[name]
            block = next((b for a in self.areas.values() for b in a.blocks if b.name == under), None)
            below = dressing.block_bounds(block) if block else self.things[under]
            self.assertLess(abs(low[1] - below[1][1]), 0.004, name)
            for k in (0, 2):
                self.assertTrue(below[0][k] <= low[k] and high[k] <= below[1][k], f"{name} thò ra ngoài")

    def test_invitation_text_lies_on_its_card(self):
        low, high = self.things["thiep_303"]
        notes = {n.name: n for a in self.areas.values() for n in a.notes if n.name in ("chu_thiep", "chu_bao_thu")}
        self.assertEqual(len(notes), 2)
        for note, wide, tall in ((notes["chu_thiep"], 0.15, 0.20), (notes["chu_bao_thu"], 0.21, 0.08)):
            lines = note.text.split("\\n")
            self.assertLess(max(map(len, lines)) * 0.8 * note.high, wide)       # phông mặc định, ước lượng dư
            self.assertLess(len(lines) * 1.9 * note.high, tall)
            self.assertTrue(all(low[k] - 0.002 < note.at[k] < high[k] for k in range(3)), note.name)
        self.assertLess(abs(notes["chu_thiep"].at[0] - low[0]), 0.002)
        surfaces, _ = models.load(glb_info.path_of("thiep_cuoi"))
        prop = next(p for p in self.props if p.name == "thiep_303")
        for note in notes.values():                     # không có mặt nào che trước chữ, và chữ nằm sát mặt giấy
            x, y, z = dressing.turned(tuple(a - b for a, b in zip(note.at, prop.at)), -prop.turn)
            fronts = [max(points[i][2] for i in ids[k:k + 3]) for points, _, _, _, ids, _ in surfaces
                      for k in range(0, len(ids), 3)
                      if all(min(points[i][n] for i in ids[k:k + 3]) <= v <= max(points[i][n] for i in ids[k:k + 3])
                             for n, v in ((0, x), (1, y)))]
            self.assertLess(0, z - max(fronts), note.name)
            self.assertLess(z - max(fronts), 0.002, note.name)

    # --- Lối đi ---

    def hits(self, x, feet, z, half):
        low, high = (x - half, feet + 0.05, z - half), (x + half, feet + HEAD, z + half)
        return [name for name, box in self.solid if overlap((low, high), box) > 1e-6]

    def test_elevator_doors_and_panels(self):
        for number in range(1, 6):
            area = self.areas["tret" if number == 1 else f"tang{number}"]
            y = layout.base_of(number)
            parts = [(p.model, p.at) for p in area.props if p.model.startswith(("cua_thang_may", "bang_nut"))]
            self.assertEqual(parts, [("cua_thang_may", (1.6, y, -6)), ("bang_nut", (2.56, y + 1.05, -6))])
            space = ((0.8, y + 0.01, -5.7), (2.4, y + 1.8, -4.3))
            self.assertEqual([name for name, box in self.things.items() if overlap(space, box) > 1e-6], [])

    def test_walkways_stay_wide(self):
        # Ô vuông rộng 0,9 m đi hết các lối này mà không chạm gì có va chạm.
        # Tâm hành lang nằm giữa chỗ đồ dựa tường và tấm chắn lan can (dày 5 cm mỗi bên).
        ring = [(5.52, F, -4.52), (-5.52, F, -4.52), (-5.52, F, 4.52), (5.52, F, 4.52), (5.52, F, -4.52)]
        homes = {f"trong {k}03": [(0, layout.base_of(k), -7.6), (-0.65, layout.base_of(k), -8.8),
                                  (-0.65, layout.base_of(k), -10.9)] for k in (3, 5)}
        # giữa căn 403 là hai ghế nhỏ (ghe_quay_tuong): đi vòng bên phải, phía tivi
        homes["trong 403"] = [(0, layout.FLOOR_4, -7.6), (0.75, layout.FLOOR_4, -8.6), (0.75, layout.FLOOR_4, -10.4)]
        paths = {
            **{f"vòng hành lang tầng {k}": [(x, layout.base_of(k), z) for x, _, z in ring]
               for k in layout.FLOORS},
            **homes,
            "trong 203, từ sau cửa tới bàn thờ": [(-0.3, F, -7.75), (-0.75, F, -8.4), (-0.75, F, -10.0)],
            "trong 203, ra sau bàn": [(-0.75, F, -10.0), (-0.3, F, -11.0)],
            "sân từ cổng tới cầu thang": [(0, 0, 5.4), (0, 0, 3.2), (4.0, 0, 3.0), (6.4, 0, 0.8)],
            "từ sân tới cửa phòng bảo vệ": [(4.0, 0, 3.0), (3.35, 0, 5.2)],
            "vòng sân thượng": [(x, layout.ROOF, z) for x, _, z in ring],
            "mái căn 503, vòng qua đồ phơi": [(0, layout.ROOF, -5.4), (-2.42, layout.ROOF, -7.0),
                                               (-2.42, layout.ROOF, -11.2), (0.4, layout.ROOF, -12.0)],
            "từ buồng thang ra tường chắn phía tây": [(7.6, layout.ROOF, -0.8), (5.55, layout.ROOF, -0.8),
                                                       (5.55, layout.ROOF, 4.55), (-5.55, layout.ROOF, 4.55),
                                                       (-5.55, layout.ROOF, 0), (-6.4, layout.ROOF, 0),
                                                       (-6.4, layout.ROOF, -1.2)],
            "dọc hẻm": [(0, 0, 5.4), (0, 0, 8.0), (0.42, 0, 12.0), (0.42, 0, 43.0)],
            "giữa nhà xe": [(-7.9, 0, 0), (-16.4, 0, 0)],
            "dọc hai dãy xe": [(-8.4, 0, 0), (-8.4, 0, -3.35), (-9.3, 0, -3.35), (-9.3, 0, 1.0), (-9.3, 0, 3.35),
                              (-14.6, 0, 3.35), (-14.6, 0, -3.35), (-9.3, 0, -3.35)],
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
        x, _, z = spawn()[9:]
        self.assertEqual(self.hits(x, 0, z, BODY + 0.05), [])
        for point in walk([(x, 0, z), (3.35, 0, 7.2), (3.35, 0, 5.4)], 0.04):    # ra tới hành lang
            self.assertEqual(self.hits(*point, BODY), [], point)

    def test_player_cannot_walk_through_big_props(self):
        for prop in self.props:
            low, high = dressing.prop_bounds(prop)
            tall = high[1] - low[1] > 0.4 and prop.at[1] in (0, *BASES)
            # cửa và ván đóng cửa mỏng, áp sát tường có va chạm; cửa mang va chạm riêng thì `apart`
            # mặt tiền áp sát tường, dây điện trên cao, quần áo phơi vạch ra mà đi
            flat = prop.model in ("cua_go", "van_cua", *WIDE, "do_phoi", "ao_dai") and not prop.apart
            juts = prop.model in ("hop_thu", "lop_xe")  # nhô ra ngang tầm người; thấp nhưng vướng chân
            self.assertEqual(bool(prop.solid), tall and not flat or juts, prop.name)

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
        placed = flatten.anomalies(self.items)
        self.assertEqual(set(placed), set(STANDS))
        for ident, own in placed.items():
            # kính phòng bảo vệ ở lớp 2, tia chụp ảnh đi xuyên qua
            glass = ["san/KinhPhong/Khoi"] if ident == "bong_nguoi_ban_truc" else []
            for name, eye, point in sights(self.items):
                if name == ident:
                    found = [n for n in self.blockers(eye, point) if not n.startswith(own.normal + "/")]
                    self.assertEqual(found, glass, ident)       # lúc lạ thì vật thường đã mất
        # nhìn từ nhiều chỗ khác nữa: từng sai lệch tầng 2 không bị khuất ở phần lớn chỗ đứng gần
        for name, spots in {
                "di_anh_nhin": [(-1, -8.4), (-0.5, -9), (-0.3, -10.6), (-1.5, -11.2), (-0.05, -7.3)],
                "dep_quay_ra": [(-1.5, 4.6), (1.2, 4.4), (0.6, 5.0), (-2.4, 4.5)],
                "so_phong_trung": [(3, -4.6), (4, -5), (6.2, -4.4), (5.4, -3 + -1.5)]}.items():
            for x, z in spots:
                target = self.items[f"tang2/{name}/Diem"].frame[9:]
                self.assertEqual(self.blockers((x, F + 1.6, z), target), [], (name, x, z))

    def test_reference_cameras_and_bench_path_are_free(self):
        listed = photos()
        vectors = lambda text: [tuple(map(float, v.split(","))) for v in re.findall(r"Vector3\(([^)]+)\)", text)]
        self.assertGreaterEqual(len(listed), 11)
        bench = (flatten.ROOT / "src/debug/bench.gd").read_text(encoding="utf-8")
        points = vectors(bench.partition("POINTS")[2].partition("]\n")[0])
        self.assertEqual(len(points), 6)
        # đứng dưới tán cây được: chỉ gốc và bồn cây mới vướng máy quay
        tree = next(p for p in self.props if p.name == "cay_bang")
        boxes = [(n, b) for n, b in self.things.items() if n != "cay_bang"] + self.shell \
            + [("cay_bang", b) for b in solids(tree)]
        for name, box in boxes:
            for p in [*(photo["eye"] for photo in listed), *walk(points, 0.05)]:
                near = max(max(lo - v, v - hi) for lo, v, hi in zip(box[0], p, box[1]))
                self.assertGreater(near, 0.05, f"{name} sát máy quay tại {p}")
        # điểm nhìn của mỗi ảnh không bị đồ nào che
        for eye, look in ((photo["eye"], photo["look"]) for photo in listed):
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
        self.assertEqual(sorted(doors), [f"cua_10{n}" for n in range(1, 7)]
                         + [f"cua_{k}0{n}" for k in layout.FLOORS for n in (1, 2, 4, 5, 6, 7)])
        for path, item in self.items.items():
            if not path.endswith("/Tam"):
                continue
            box = flatten.bounds(item)
            for name, other in self.things.items():
                self.assertLessEqual(overlap(box, other), 0, f"{path} chạm {name}")
            touching = [n for n, wall in self.shell if n.startswith(("tuong_tang", "tuong_tret")) and any(
                abs(box[a][k] - wall[b][k]) < 1e-4 for a, b, k in ((0, 1, 0), (1, 0, 0), (0, 1, 2), (1, 0, 2)))]
            self.assertTrue(touching, f"{path} hở khỏi tường")

    def test_signs_match_doors_and_skip_the_ones_anomalies_own(self):
        texts = {}
        for path, item in self.items.items():
            if item.kind == "Label3D" and "/Lech/" not in path and path.endswith("/So"):
                texts.setdefault(item.props["text"].strip('"'), []).append(path)
        numbers = {str(k * 100 + n) for k in layout.FLOORS for n in range(1, 8)}
        numbers |= {str(100 + n) for n in range(1, 7)}
        self.assertEqual(set(texts), numbers)
        self.assertEqual({n: p for n, p in texts.items() if len(p) != 1}, {})
        self.assertNotIn("/Do/", texts["204"][0])           # so_phong_trung giữ biển 204
        self.assertEqual(texts["503"], ["tang5/so_503_nguoc/Thuong/So"])
        doors = {p.name[4:]: p.at for p in self.props if p.model == "cua_go"}
        doors |= {f"{k}03": (0, layout.base_of(k), -layout.HALL_Z) for k in layout.FLOORS}
        for number, (path,) in texts.items():
            frame = self.items[path].frame
            self.assertLess(math.dist(frame[9::2], doors[number][::2]), 0.8, number)
            self.assertAlmostEqual(frame[10] - doors[number][1], 1.65, delta=0.1, msg=number)
            front = tuple(a - b for a, b in zip(flatten.move(frame, (0, 0, 1)), frame[9:]))
            inward = (1, 0, 0) if frame[9] < -6.5 else (-1, 0, 0) if frame[9] > 6.5 \
                else (0, 0, 1 if frame[11] < 0 else -1)
            self.assertLess(math.dist(front, inward), 1e-4, number)

    def test_door_304_can_vanish_whole(self):
        # Cửa, biển số, bóng và va chạm đều nằm trong một node, không gì của cửa ở ngoài.
        # Ẩn node không tắt va chạm: anomaly.gd tắt Than/Khoi.
        inside = {p.removeprefix("tang3/Do/cua_304/"): i for p, i in self.items.items()
                  if p.startswith("tang3/Do/cua_304/")}
        for child in ("Canh/than", "Than/Khoi", "bong_cua_304", "bien_304/Tam", "bien_304/So"):
            self.assertIn(child, inside)
        self.assertEqual(inside["Canh/than"].props["gi_mode"], "2")
        self.assertEqual([p for p in self.items if "304" in p.replace("/mat_cua_304", "") and "/cua_304" not in p
                          and "tham_304" not in p and "/ten_" not in p], [])     # nhãn hộp thư
        self.assertIn("tang3/Do/tham_304/than", self.items)
        dynamic = {p.name for p in self.props if p.model == "cua_go" and p.dynamic}
        self.assertGreaterEqual(len(dynamic), 4)            # không phải cánh cửa duy nhất không bake

    def test_odd_states_do_not_cross_anything(self):
        # Vật lạ lúc hiện ra không cắm vào tường hay vào món khác; chỗ của nó lúc bình thường phải trống.
        count = 0
        for ident, own in flatten.anomalies(self.items).items():
            self.assertIn(ident, STANDS)
            mine = {own.path, own.normal.rpartition("/")[2], "mieu" if ident == "mieu_lua_xanh" else ""}
            for path, item in flatten.under(self.items, own.odd).items():
                if item.kind not in ("glb", "MeshInstance3D") or "/BongGia" in path:
                    continue
                box = flatten.bounds(item)
                count += 1
                for wall, solid in self.shell:
                    self.assertLessEqual(overlap(box, solid), TOUCH, f"{path} lún vào {wall}")
                for name, thing in self.things.items():
                    if name not in mine and not name.startswith(own.path) and not (name == "cay_bang" and ident == "mieu_lua_xanh") \
                            and not (name == "bang_tin" and ident == "bang_tin_ngay_mai") \
                            and not (name in ("ghe_truc", "san/BanTruc") and ident == "bong_nguoi_ban_truc") \
                            and not (name in ("gian_phoi", "do_phoi") and ident == "quan_ao_nguoc_gio") \
                            and not (name == "bon_nuoc" and ident == "bon_nuoc_dau_tay"):   # ngồi vào ghế; treo trên dây; in trên tôn
                        self.assertLessEqual(overlap(box, thing), TOUCH, f"{path} chạm {name}")
        self.assertGreater(count, 12)

    def test_the_tree_fits_both_corners(self):
        # cay_bang_doi_cho (đêm 5): cả cây sang TREE_AWAY. Ở đâu cũng không chắn lối, không chạm tường, lan can.
        tree = next(p for p in self.props if p.name == "cay_bang")
        self.assertTrue(tree.apart and tree.dynamic)
        self.assertEqual((tree.at, tree.turn), lower.TREE)
        there = replace(tree, at=lower.TREE_AWAY[0], turn=lower.TREE_AWAY[1])
        self.assertLess(tree.at[0] + tree.at[2], -7)            # tây bắc
        self.assertGreater(there.at[0] + there.at[2], 7)        # đông nam
        rails = [flatten.bounds(i) for p, i in self.items.items() if i.kind == "CollisionShape3D" and "/chan/" in p]
        for place in (tree, there):
            box = dressing.prop_bounds(place)
            for wall, solid in self.shell:
                self.assertLessEqual(overlap(box, solid), 1e-6, wall)
            for rail in rails:
                self.assertLessEqual(overlap(box, rail), 0)
            for name, thing in self.things.items():
                if name not in ("cay_bang", "mieu", "san/mieu_lua_xanh"):
                    self.assertLessEqual(overlap(box, thing), 0, name)
            # tán ở trên đầu người
            leaves = [q for points, _, _, _, _, made in models.load(glb_info.path_of("cay_bang"))[0]
                      if made["name"] == "la_bang" for q in points if q[1] > 1]
            self.assertGreater(min(q[1] for q in leaves), 2.0)
        stems = solids(there)
        blocked = lambda x, z: any(overlap(((x - 0.45, 0.05, z - 0.45), (x + 0.45, HEAD, z + 0.45)), b) > 0 for b in stems)
        for path in ([(0, 0, 5.4), (0, 0, 3.2), (2.6, 0, 1.6), (6.4, 0, 0.8)], [(2.6, 0, 1.6), (3.35, 0, 5.2)],
                     [(5.5, 0, -4.5), (5.5, 0, 0.5)], [(-5.5, 0, 5.0), (5.5, 0, 5.0)]):
            for x, _, z in walk(path, 0.04):
                self.assertFalse(blocked(x, z), (x, z))
        # người ngồi bàn trực vẫn thấy được qua kính, hai sai lệch này cùng một đêm
        x, _, z = next(p for p in self.props if p.name == "ghe_truc").at
        for eye in ((4.8, 1.6, 2.5), (3.0, 1.6, 0.5), (5.0, 1.6, 4.6), (2.6, 1.6, -2.0)):
            boxes = [(f"cây {k}", *b) for k, b in enumerate(stems)]
            self.assertEqual(ray(boxes, eye, (x, 1.25, z)), [], eye)

    def test_room_is_left_for_later_anomalies(self):
        kept = {}
        x, y, z = upper.POT_306
        kept["trần 306"] = ((x - 0.6, y + 2.7, z - 0.6), (x + 0.6, y + 3.2, z + 0.25))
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
        plain = [p for p in self.props if p.dynamic and p.shadow]
        # treo tường, treo dây, hoặc dẹt trên nền
        self.assertEqual({p.model for p in self.props if not p.shadow},
                         {"bang_nut", "do_phoi", "ao_dai", "day_dien", "vung_nuoc"})
        self.assertGreaterEqual(len(plain), 8)          # nhiều hơn hẳn ba sai lệch
        for path, item in self.items.items():
            if item.kind == "glb" and "/Do/" in path and item.source in light.UNBAKED_MODELS \
                    and not glow_state(item)[0]:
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

    def test_only_the_odd_sandals_point_into_the_corridor(self):
        """Mũi dép (+Z) quay về bức tường có cửa gần nhất: đôi thường mà quay ra thì trông y như sai lệch dep_quay_ra."""
        checked = 0
        for path, item in self.items.items():
            x, _, z = item.frame[9:]
            if item.source != "dep" or item.kind != "glb" or not item.shown or abs(x) > layout.HALL_X or abs(z) > layout.HALL_Z:
                continue
            _, side = min((layout.HALL_X - abs(x), (math.copysign(1, x), 0)), (layout.HALL_Z - abs(z), (0, math.copysign(1, z))))
            self.assertGreater(item.frame[2] * side[0] + item.frame[8] * side[1], 0.7, path)
            checked += 1
        self.assertEqual(checked, 15)               # 14 đôi thường và đôi trước 206 lúc bình thường
        odd = self.items["tang2/dep_quay_ra/Lech/Dep/than"]
        self.assertLess(odd.frame[8], -0.7)

    # --- Đèn ---

    def test_lights_bake_modes(self):
        lamps = {p: i for p, i in self.items.items() if i.kind in ("OmniLight3D", "SpotLight3D")}
        self.assertGreater(len(lamps), 10)
        moving = [p for p, i in lamps.items() if i.props.get("light_bake_mode") != "1"]
        # cùng đèn pin là ba đèn có bóng, mức trần của GTX 1650
        self.assertEqual(moving, ["tang2/DenChapChon/Sang", "nha_xe/DenChapChon/Sang"])
        # tắt hẳn khỏi bake: chế độ động (2) vẫn để lại ánh sáng dội đứng yên trong lightmap
        self.assertEqual({lamps[p].props["light_bake_mode"] for p in moving}, {"0"})
        shadowed = [p for p, i in lamps.items() if i.props.get("shadow_enabled") == "true"]
        self.assertEqual(shadowed, moving)

    def test_wall_tubes_shine_down_into_the_corridor(self):
        lamps = {lamp.name: lamp for lamp in light.lights(self.items)}
        tubes = [n for n in lamps if "/sang_" in n] + ["tang2/DenChapChon/Sang"]
        self.assertGreaterEqual(len(tubes), 5)
        for name in tubes:
            lamp = lamps[name]
            self.assertLess(lamp.aim[1], -0.5, f"{name} rọi lên")
            along = 0 if abs(lamp.at[0]) > 6.5 else 2   # tường tây hay tường bắc, nam
            self.assertLess(lamp.aim[along] * lamp.at[along], 0, f"{name} rọi vào tường")
            floor = lamp.at[1] - (lamp.at[1] % layout.STOREY)
            power, _, _ = lamp.reaches((lamp.at[0], floor, lamp.at[2]), (0, 1, 0))
            self.assertGreater(power * max(lamp.color), 0.15, name)

    def test_baked_lights_hang_in_open_air(self):
        # Đèn nằm trong lưới được bake thì chính lưới đó che mất nó.
        baked = [(p, box) for p, i in self.items.items()
                 if i.kind in ("glb", "MeshInstance3D") and i.shown and i.props.get("gi_mode", "1") == "1"
                 and i.source not in ("chuong_cop", "ban_truc", "ban_truc_bay", "ban_tho", "cot_den")   # chụp đèn che từ trên
                 for box in (pieces(i) if i.source in WIDE else
                             (flatten.shell_boxes(i) or (0, [flatten.bounds(i)]))[1])]
        for path, item in self.items.items():
            if item.kind not in ("OmniLight3D", "SpotLight3D"):
                continue
            for name, box in baked:
                near = max(max(lo - v, v - hi) for lo, v, hi in zip(box[0], item.frame[9:], box[1]))
                self.assertGreater(near, 0.05, f"{path} nằm trong hoặc sát {name}")

    def test_glowing_parts_are_not_baked_twice(self):
        glowing = {}
        for path, item in self.items.items():
            if item.kind in ("glb", "MeshInstance3D") and item.props.get("layers") != "0":
                lit, surfaces = glow_state(item)
                if lit:
                    glowing[path] = lit == surfaces
        for name in ("den_nam/ong_sang", "ban_tho/den_do", "ban_tho/do_tho", "tivi/than", "Ban/bong_den"):
            self.assertTrue(any(path.endswith(name) for path in glowing), name)
        for path, whole in glowing.items():             # chỉ gi_mode 1 mới vào lightmap
            self.assertEqual(self.items[path].props.get("gi_mode"), "0" if whole else "2", path)

    def test_range_does_not_give_an_anomaly_away(self):
        # Món thường trông giống món lạ phải ẩn hiện cùng tầm, cả lề, cả bóng giả. Sai lệch sau này có thể dùng
        # món bất kỳ, nên mọi chỗ đặt cùng một món, kể cả trong cảnh viết tay, chỉ có một tầm.
        reach = lambda item: (item.number("visibility_range_end"), item.number("visibility_range_end_margin"))
        want = lambda see: (see, SEE_MARGIN if see else 0)
        count, shadows, signs = {}, 0, 0
        for path, item in self.items.items():
            if item.kind == "glb" and not glb_info.is_shell(item.source):
                self.assertEqual(reach(item), want(SEE.get(item.source, 0)), path)
                count[item.source] = count.get(item.source, 0) + 1
            elif path.rpartition("/")[2] in ("Tam", "So") and item.kind in ("MeshInstance3D", "Label3D"):
                self.assertEqual(reach(item), want(SIGN_SEE), path)
                signs += 1
            elif re.fullmatch(r"BongGia\d?", path.rpartition("/")[2]):    # chung cho hai trạng thái, hoặc riêng một
                model = next(i.source for p, i in self.items.items()
                             if i.kind == "glb" and p.startswith(path.rpartition("/")[0] + "/"))
                self.assertEqual(reach(item), want(SEE.get(model, 0)), path)
                shadows += 1
        for prop in self.props:
            shadow = [i for p, i in self.items.items() if p.endswith(f"/bong_{prop.name}")
                      and i.kind == "MeshInstance3D" and p.startswith(f"{self.area_of(prop)}/")]
            for item in shadow if prop.dynamic and prop.shadow else ():
                self.assertEqual(reach(item), want(SEE.get(prop.model, 0)), prop.name)
                shadows += 1
        self.assertGreater(count["dep"], 10)
        self.assertGreater(min(shadows, signs), 40)
        self.assertEqual(set(SEE) - set(count), set())          # bảng không có tên gõ sai

    def test_ranges_are_beyond_every_photo_and_across_the_well(self):
        data = json.loads((flatten.ROOT / "data/anomalies.json").read_text(encoding="utf-8"))["anomalies"]
        farthest = max(a["max_distance"] for a in data)
        self.assertGreater(min([*SEE.values(), SIGN_SEE]), farthest + 2 * SEE_MARGIN)
        # chéo xa nhất trong nhà: từ góc sân tới góc hành lang tầng 5 bên kia
        across = math.dist((-layout.HALL_X, 1.6, -layout.HALL_Z), (layout.HALL_X, layout.ROOF, layout.HALL_Z))
        lit = garage = 0
        for path, item in self.items.items():
            if item.kind not in ("glb", "MeshInstance3D") or item.props.get("layers") == "0" or not glow_state(item)[0]:
                continue
            x, _, z = item.frame[9:]
            see = item.number("visibility_range_end")
            if abs(x) <= layout.HALL_X and abs(z) <= layout.HALL_Z:
                self.assertTrue(not see or see > across, path)
                lit += 1
            elif path.startswith("nha_xe/"):            # thấy qua lối vào từ tận hành lang đông
                self.assertTrue(not see or see > math.dist((layout.GARAGE_X, -layout.HALL_Z), (layout.HALL_X, layout.HALL_Z)), path)
                garage += 1
        self.assertGreaterEqual(garage, 4)
        self.assertGreater(lit, 20)
        for path, item in self.items.items():                   # biển hiệu ngoài hẻm, từ đầu tới cuối hẻm
            if item.kind == "Label3D" and path.startswith("hem/"):
                see = item.number("visibility_range_end")
                self.assertTrue(not see or see > layout.ALLEY_END - layout.HALL_Z, path)
        self.assertFalse(any(i.props.get("visibility_range_end") for i in flatten.backdrop().values()))

    # --- Đường đo (src/debug/bench.gd) ---

    def test_bench_stands_in_every_area(self):
        data = json.loads((flatten.ROOT / "data/anomalies.json").read_text(encoding="utf-8"))["anomalies"]
        eyes = light.bench_eyes()
        self.assertEqual(set(eyes), set(layout.AREAS))
        self.assertEqual(set(eyes), {a["area"] for a in data})
        storey = {"tret": 1, "tang2": 2, "tang3": 3, "tang4": 4, "tang5": 5, "san_thuong": 6}
        seen = [flatten.bounds(i) for i in self.items.values()
                if i.shown and i.kind in ("glb", "MeshInstance3D") and i.source not in WIDE
                and not glb_info.is_shell(i.source)] + [box for _, box in self.shell]
        for area, (x, y, z) in eyes.items():
            self.assertAlmostEqual(y, layout.base_of(storey.get(area, 1)) + 1.6, msg=area)
            well = abs(x) < layout.WELL_X and abs(z) < layout.WELL_Z
            hall = abs(x) < layout.HALL_X and abs(z) < layout.HALL_Z and not well
            where = {"san": well, "nha_xe": layout.GARAGE_X < x < -layout.HALL_X - layout.WALL and abs(z) < layout.HALL_Z,
                     "hem": abs(x) < layout.ALLEY_X and layout.HALL_Z + layout.WALL < z < layout.ALLEY_END}
            self.assertTrue(where.get(area, hall), area)
            for low, high in seen:                              # không đứng trong tường hay trong đồ
                near = max(max(lo - v, v - hi) for lo, v, hi in zip(low, (x, y, z), high))
                self.assertGreater(near, 0.15, (area, low, high))

    def test_ranges_and_hiding_only_take_draws_away(self):
        whole = sum(map(light.surfaces_of, self.items.values()))
        for area, eye in light.bench_eyes().items():
            shown, near = light.seen_from(self.items, eye)
            self.assertTrue(0 < near <= shown <= whole, area)
            self.assertLess(near + light.draws_beside(), 1500, area)
        self.assertLess(light.seen_from(self.items, light.bench_eyes()["san_thuong"])[0], whole)

    def test_unbaked_things_take_light_from_their_own_bake(self):
        # `interior` của LightmapGI giành vật không bake của mọi hộp probe nó chạm; tâm vật ở ngoài hộp đó thì đen.
        flags = {block: gi.get("interior") == "true" for block, gi in light.lightmaps().items()}
        self.assertEqual(flags, {"KhuNha": True, "NhaXe": False, "Hem": False})
        self.assertEqual(self.items["nha_xe/PhanChieu"].props.get("interior"), "true")
        own = light.block_items(self.items, "KhuNha")
        baked = [flatten.bounds(own[path]) for path in light.lightmap_texels(own)]
        low = [min(b[0][k] for b in baked) - 0.02 for k in range(3)]
        size = [max(b[1][k] for b in baked) + 0.02 - low[k] for k in range(3)]
        cell = max(size) / 16                           # lightmap_gi.cpp: generate_probes_subdiv = 3, làm tròn lên
        high = [low[k] + math.ceil(size[k] / cell - 1e-6) * cell for k in range(3)]
        odd, count = set(), 0
        for path, item in self.items.items():
            if item.props.get("gi_mode") != "2" or item.kind not in ("glb", "MeshInstance3D", "Label3D"):
                continue
            box = (item.frame[9:],) * 2 if item.kind == "Label3D" else flatten.bounds(item)
            count += 1
            middle = [(a + b) / 2 for a, b in zip(*box)]
            inside = all(low[k] <= middle[k] <= high[k] for k in range(3))
            touches = all(box[0][k] < high[k] and box[1][k] > low[k] for k in range(3))
            if touches and not (inside and path in own):
                odd.add(path.split("/")[2])
        self.assertGreater(count, 100)
        self.assertEqual(odd, {"day_dien", "chu_chung_cu"})     # chấp nhận: dây mảnh tối màu, và chữ sát tường nhà

    def test_lightmaps_fit_in_video_memory(self):
        total = 0
        for block in layout.BLOCKS:
            sizes = light.lightmap_texels(light.block_items(self.items, block))
            wide, tall, slices, memory = light.lightmap_memory(sizes)
            self.assertLessEqual(max(wide, tall), 4096, block)      # max_texture_size của LightmapGI
            self.assertGreater(wide * tall * slices, sum(a * b for a, b in sizes.values()), block)
            total += memory
        self.assertLess(total, 600e6)
        self.assertGreater(total, 50e6)                             # phép tính có tính cả ba bản

    def test_every_baked_mesh_gets_texels(self):
        sizes = light.lightmap_texels(self.items)
        self.assertGreater(len(sizes), 200)
        self.assertGreaterEqual(min(min(s) for s in sizes.values()), 2)
        for block in layout.BLOCKS:
            own = light.lightmap_texels(light.block_items(self.items, block))
            self.assertGreater(len(own), 20, block)
            self.assertLess(sum(a * b for a, b in own.values()), 4096 * 4096, block)
        # mọi món .glb bake phải có gi_mode viết rõ
        for path, item in self.items.items():
            if item.kind == "glb" and "/Do/" in path:
                self.assertIn(item.props.get("gi_mode"), ("0", "1", "2"), path)

    def test_every_place_has_light_before_and_after_baking(self):
        import random
        ambient, _ = light.settings()
        self.assertGreater(max(ambient), 0.05)          # chưa bake cũng không đen kịt
        bakes = light.bakes(self.items)
        rng = random.Random(3)
        for name, p, n in light.SPOTS:
            bake = bakes[light.block_at(p)]
            before = [a + sum(lamp.reaches(p, n)[0] * lamp.color[k] for lamp in light.lights(self.items))
                      for k, a in enumerate(ambient)]
            after = [a + b for a, b in zip(bake.direct(p, n), bake.indirect(p, n, 120, rng))]
            for lamp in light.lights(self.items):       # ống chập chờn vẫn sáng trực tiếp
                if not lamp.baked:
                    after = [a + lamp.reaches(p, n)[0] * c for a, c in zip(after, lamp.color)]
            for label, value in (("trước", before), ("sau", after)):
                self.assertGreater(max(value), 0.03, f"{name}: {label} bake quá tối")
                self.assertLess(max(value), 4.0, f"{name}: {label} bake cháy sáng")
            if name.startswith("mái") and "buồng thang" not in name:
                self.assertLess(max(after), 0.4, f"{name}: đêm mà mái sáng như ban ngày")

    def test_desk_stands_in_the_guard_room(self):
        low, high = self.things["san/BanTruc"]
        for k, (a, b) in ((0, layout.GUARD_X), (2, layout.GUARD_Z)):
            self.assertTrue(a < low[k] and high[k] < b)
        self.assertEqual(self.items["san/BanTruc"].frame[9:], dressing.DESK)    # ghế và đèn đặt theo số này
        self.assertIn("$KhuNha/San/BanTruc/Vung", (flatten.ROOT / "src/main/main.gd").read_text(encoding="utf-8"))

    def test_guard_chair_is_seen_from_the_yard(self):
        # sai lệch bong_nguoi_ban_truc: từ sân nhìn qua kính thấy lưng ghế và người ngồi đó
        x, _, z = next(p for p in self.props if p.name == "ghe_truc").at
        for eye in ((4.8, 1.6, 2.5), (3.0, 1.6, 0.5), (5.0, 1.6, 4.6), (2.6, 1.6, -2.0)):
            for high in (0.95, 1.25):
                self.assertEqual(self.blockers(eye, (x, high, z)), ["san/KinhPhong/Khoi"], (eye, high))
        glass = self.items["san/KinhPhong"].props
        self.assertEqual((glass["collision_layer"], glass["collision_mask"]), ("2", "0"))
        self.assertEqual(self.items["san/KinhPhong/Mat"].props["gi_mode"], "0")

    def test_room_is_left_downstairs(self):
        x, y, z = lower.MAIL_GAP
        bike = next(p for p in self.props if p.name == "xe_so_7")
        self.assertTrue(bike.apart and bike.model == "xe_may_phu_bat")
        kept = {"ô thư trống": ((x - 0.12, y - 0.08, z + 0.004), (x + 0.12, y + 0.08, z + 0.2)),
                "trần ô 7": ((bike.at[0] - 0.55, 1.35, bike.at[2] - 1), (bike.at[0] + 0.55, 2.8, bike.at[2] + 1)),
                "gốc cây góc đông nam": ((4.0, 0.001, 2.94), (4.9, 2.5, 3.85))}
        for spot, box in kept.items():
            for name, thing in self.things.items():
                if (spot, name) != ("ô thư trống", "hop_thu"):      # hộp bao của cả dãy trùm lên chỗ trống
                    self.assertLessEqual(overlap(box, thing), 0, f"{name} chiếm chỗ {spot}")
            if spot == "trần ô 7":
                self.assertEqual([n for n, wall in self.shell if overlap(box, wall) > 1e-6], [])
        panel = next(p for p in self.props if p.name == "bang_nut")
        self.assertTrue(panel.dynamic)
        # nút 6 của thang_may_tang_6 nằm gọn trên khoảng đồng trơn của bảng
        six = street.NUT_1 + 5 * street.NUT_STEP
        self.assertLess(six + 0.03, 0.442 - 0.005)

    def test_mailbox_labels_sit_on_their_plates(self):
        flat = [n for a in self.areas.values() for n in a.notes if n.name.startswith("ten_")]
        self.assertGreater(len(flat), 10)
        low, high = self.things["hop_thu"]
        for note in flat:
            self.assertNotIn(note.name[4:], street.AJAR)
            self.assertTrue(low[0] < note.at[0] < high[0] and low[1] < note.at[1] < high[1], note.name)
            self.assertAlmostEqual(note.at[2], -layout.HALL_Z + 0.1505 + 0.0072, delta=0.002)

    # --- Va chạm và ngân sách vẽ ---

    def unseen_colliders(self, extra=()):
        """(các khối chắn không có gì nhìn thấy ở đó, số khối đã xét). `extra`: thêm [(tên, hộp)]."""
        seen = [box for i in self.items.values() if i.shown and i.props.get("layers") != "0"
                and i.kind in ("glb", "MeshInstance3D") and "/bong_" not in i.path
                for box in (flatten.shell_boxes(i) or (0, [flatten.bounds(i)]))[1]]
        whole = {}
        for item in self.items.values():                # món nhiều phần: hộp bao của cả món
            # không gộp khung nhà: hộp bao của cả tầng thì khối nào cũng nằm gọn trong đó
            if item.kind == "glb" and item.shown and not glb_info.is_shell(item.source):
                box, name = flatten.bounds(item), item.path.rpartition("/")[0]
                old = whole.get(name, box)
                whole[name] = tuple(tuple(f(a, b) for a, b in zip(o, n)) for f, o, n in zip((min, max), old, box))
        seen += whole.values()
        rails = [box for p, i in self.items.items() if "lc_" in p and i.shown
                 and i.kind in ("glb", "MeshInstance3D")
                 for box in (flatten.shell_boxes(i) or (0, [flatten.bounds(i)]))[1]]
        solid = [(p, flatten.bounds(i)) for p, i in self.items.items()
                 if i.kind == "CollisionShape3D" and "/Vung/" not in p and "/TrongNha/" not in p
                 and i.props.get("disabled") != "true"
                 and not p.rpartition("/")[2].startswith("doc_")]       # mặt dốc nằm dưới các bậc thang
        missing = []
        for path, (low, high) in [*solid, *extra]:
            if "/chan_cua_" in path:                    # ô cửa hé: cánh cửa đóng áp ngay trước nó
                (x0, y0, _), (x1, y1, z1) = self.things[path.rpartition("/")[2].removeprefix("chan_")]
                fine = max(abs(a - b) for a, b in zip((x0, y0, x1, y1), (*low[:2], *high[:2]))) < 0.02 \
                    and abs(z1 - high[2]) < 0.1
            elif "/chan/chan_bit_" in path:
                mesh = self.items[path.replace("/chan/", "/")]
                fine = mesh.shown and flatten.bounds(mesh) == (low, high)
            elif "/chan/" in path:                      # tấm chắn cao hơn lan can nó bọc
                along = 0 if high[0] - low[0] > high[2] - low[2] else 2
                other = 2 - along
                fine = any(b[0][along] < low[along] + 0.2 and b[1][along] > high[along] - 0.2
                           and b[0][1] < low[1] + 1.2 and b[1][1] > low[1] + 0.9
                           and b[0][other] < high[other] + 0.15 and b[1][other] > low[other] - 0.15 for b in rails)
            else:
                fine = any(all(b[0][k] - 0.06 <= low[k] and high[k] <= b[1][k] + 0.06 for k in range(3))
                           for b in seen)
            if not fine:
                missing.append(path)
        return missing, len(solid)

    def test_every_solid_collider_has_something_to_see(self):
        missing, count = self.unseen_colliders()
        self.assertEqual(missing, [])
        normal = self.items
        try:                                                    # khối chắn của các vật lạ cũng thế
            self.items = flatten.with_odd(normal, *flatten.anomalies(normal))
            self.assertEqual(self.unseen_colliders()[0], [])
        finally:
            self.items = normal
        self.assertGreater(count, 200)
        fakes = [(f"giả {k}", ((-0.3, y, z - 0.3), (0.3, y + 1.8, z + 0.3)))
                 for k, (y, z) in enumerate(((0, 0), (0, -5), (F, -5), (F, -9), (layout.FLOOR_4, 5)))]
        fakes += [("giả nhà xe", ((-12.3, 0, -0.3), (-11.7, 1.8, 0.3))),
                  ("giả/chan/giữa hành lang", ((-5, F, -5.03), (5, F + 1.4, -4.97)))]
        self.assertEqual(self.unseen_colliders(fakes)[0], [name for name, _ in fakes])

    def test_draw_budget(self):
        made = light.budget(self.items)
        self.assertEqual(set(made), set(layout.AREAS))
        self.assertLess(sum(surfaces for _, surfaces, _ in made.values()) + light.draws_beside(), 1500)

    def test_generated_scenes_name_real_children(self):
        for area in self.areas:
            text = (build.ROOT / f"scenes/generated/do_{area}.tscn").read_text(encoding="utf-8")
            for prop in self.areas[area].props:
                for child in glb_info.parts(prop.model):
                    at = f"{prop.name}/Canh" if prop.apart else prop.name
                    self.assertIn(f'[node name="{child}" parent="{at}"]', text)


if __name__ == "__main__":
    unittest.main()

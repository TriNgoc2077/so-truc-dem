import itertools
import math
import re
import unittest
from unittest import mock

from tools.levelgen import batch, build, changes, dressing, glb_info, layout, tscn
from tools.levelgen.layout import Box

EPS = 1e-6
BODY_HALF = 0.3
# Thân người bắt đầu cao hơn chân 0,35 để không tính mặt dốc ngay dưới chân.
BODY_LOW, BODY_HIGH = 0.35, 1.75


def lo(b, axis):
    return b.center[axis] - b.size[axis] / 2


def hi(b, axis):
    return b.center[axis] + b.size[axis] / 2


def contains(box, point):
    """Chỉ dùng cho khối không xoay. Điểm nằm trên mặt cũng tính là trong."""
    return all(lo(box, i) - EPS <= point[i] <= hi(box, i) + EPS for i in range(3))


def body_hits(boxes, x, feet, z):
    """Tên các khối va chạm cắt vào thân người (không tính mặt dốc)."""
    body_lo = (x - BODY_HALF, feet + BODY_LOW, z - BODY_HALF)
    body_hi = (x + BODY_HALF, feet + BODY_HIGH, z + BODY_HALF)
    return [
        b.name for b in boxes
        if b.collide and not b.name.startswith("doc_")
        and all(lo(b, i) < body_hi[i] - EPS and hi(b, i) > body_lo[i] + EPS
                for i in range(3))
    ]


def walk(points, step=0.05):
    for a, b in zip(points, points[1:]):
        count = max(1, math.ceil(math.dist(a, b) / step))
        for i in range(count + 1):
            yield tuple(a[k] + (b[k] - a[k]) * i / count for k in range(3))


def frange(start, stop, step=0.25):
    count = max(1, math.ceil((stop - start) / step))
    return [start + (stop - start) * i / count for i in range(count + 1)]


def nodes(text):
    """(tên, {"type", "parent", "props"}) của từng node trong một cảnh sinh ra."""
    for block in text.strip().split("\n\n"):
        head, *lines = block.split("\n")
        if not head.startswith("[node "):
            continue
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', head))
        yield attrs["name"], {"type": attrs.get("type"), "parent": attrs.get("parent"),
                             "props": dict(line.split(" = ", 1) for line in lines)}


class LayoutTest(unittest.TestCase):
    def setUp(self): self.boxes = layout.build()
    def named(self, p): return [b for b in self.boxes if b.name.startswith(p)]

    def test_names_unique(self):
        self.assertEqual(len({b.name for b in self.boxes}), len(self.boxes))

    def test_stairs(self):
        for level in range(2, 7):
            steps = self.steps(level)
            low, high = layout.base_of(level - 1), layout.base_of(level)
            # tầng trệt: chân thang nằm ngay trong nền xi măng nên thiếu nấc 0
            self.assertEqual(len(steps), 21 if level == 2 else 22)
            tops = sorted(hi(b, 1) for b in steps)
            self.assertAlmostEqual(tops[-1], high)
            gaps = {round(b - a, 6) for a, b in zip([low, *tops], tops)}
            self.assertLessEqual(gaps, {0, layout.RISE})        # mọi cổ bậc bằng nhau
            self.assertFalse(any(b.collide for b in steps))     # đi trên mặt dốc ẩn

    def steps(self, level):
        return self.named(f"bac{layout.tag(level)}_") if level > 2 \
            else [b for b in self.boxes if re.fullmatch(r"bac_\d\d", b.name)]

    def test_steps_hug_the_ramp(self):
        # mặt bậc cách mặt dốc không quá nửa nhịp, nên chân không lún hay lơ lửng thấy rõ
        for level in range(2, 7):
            low = layout.base_of(level - 1)
            for b in self.steps(level):
                for x in (lo(b, 0), hi(b, 0)):
                    climbed = (x - layout.STAIR_X0) * layout.RISE / layout.RUN
                    ramp = low + climbed if b.center[2] > 0 else low + layout.STOREY - climbed
                    self.assertLessEqual(abs(hi(b, 1) - ramp), layout.RISE / 2 + EPS, b.name)

    def test_ramps_walkable(self):
        ramps = self.named("doc_")
        self.assertEqual(len(ramps), 10)
        for r in ramps:
            self.assertTrue(r.collide and not r.visible)
            self.assertAlmostEqual(abs(r.rot_z), 31.26, places=1)

    def test_ramp_ends_meet_floors(self):
        def top_ends(r):
            angle = math.radians(r.rot_z)
            ends = []
            for side in (-1, 1):
                x, y = side * r.size[0] / 2, r.size[1] / 2
                ends.append((r.center[0] + x * math.cos(angle) - y * math.sin(angle),
                             r.center[1] + x * math.sin(angle) + y * math.cos(angle)))
            return ends
        expected = {f"doc{layout.tag(k)}_{flight}": [(7, layout.base_of(k - 2 + flight)),
                                                     (9.8, layout.base_of(k) - 1.7)]
                    for k in range(2, 7) for flight in (1, 2)}
        for r in self.named("doc_"):
            for got, want in zip(top_ends(r), expected[r.name]):
                self.assertAlmostEqual(got[0], want[0], places=4, msg=r.name)
                self.assertAlmostEqual(got[1], want[1], places=4, msg=r.name)

    def test_railing_barrier_has_no_gap(self):
        # mỗi tầng 4 tấm chắn ẩn quanh giếng trời, phủ kín cạnh 10 và 8
        for storey in layout.FLOORS:
            base = layout.base_of(storey)
            walls = [b for b in self.named("chan_gieng") if abs(lo(b, 1) - base) < EPS]
            self.assertEqual(sorted(max(b.size[0], b.size[2]) for b in walls), [8, 8, 10, 10])
            for b in walls:
                self.assertGreaterEqual(hi(b, 1), base + 1.1)

    def test_x03_doors_open(self):
        # điểm giữa ô cửa không nằm trong khối nào
        for storey in layout.FLOORS:
            self.assertFalse(any(contains(b, (0, layout.base_of(storey) + 1, -6)) for b in self.boxes))

    def test_headroom_on_walking_path(self):
        path = [
            (0, 0, 0), (6, 0, 0.8), (7, 0, 0.8), (9.8, 1.7, 0.8),      # sân, vế 1
            (10.5, 1.7, 0.8), (10.5, 1.7, -0.8), (9.8, 1.7, -0.8),     # chiếu nghỉ
            (7, 3.4, -0.8), (6, 3.4, -0.8), (6, 3.4, -5),              # vế 2, hành lang
            (0, 3.4, -5), (0, 3.4, -9),                                # cửa 203
        ]
        for point in walk(path):
            self.assertEqual(body_hits(self.boxes, *point), [], point)

    def test_floors_supported(self):
        areas = [  # (y, x0, x1, z0, z1)
            (3.4, -7, 7, -6, -4), (3.4, -7, 7, 4, 6),
            (3.4, -7, -5, -4, 4), (3.4, 5, 7, -4, 4),
            (3.4, -3, 3, -13, -6),                      # căn 203, gồm ngưỡng cửa
            (1.7, 9.8, 11.2, -1.5, 1.5),                # chiếu nghỉ
            (0, -7, 7, -6, 6), (0, 7, 11.2, -1.5, 1.5),
        ]
        areas += [(round(y + up, 6), *rest) for up in (3.4, 6.8, 10.2) for y, *rest in areas[:6]]
        areas += [(17, *rest) for y, *rest in areas[:5]]                # sân thượng, gồm mái căn 503
        areas.append((0, -2.5, 2.5, 6, 46))                             # hẻm, gồm ngưỡng cổng
        for y, x0, x1, z0, z1 in areas:
            floors = [b for b in self.boxes if b.rot_z == 0 and abs(hi(b, 1) - y) < EPS]
            for x, z in itertools.product(frange(x0, x1), frange(z0, z1)):
                for flag in ("collide", "visible"):
                    self.assertTrue(
                        any(getattr(b, flag) and contains(b, (x, y, z)) for b in floors),
                        f"{flag}: hổng sàn tại {(x, y, z)}")

    def test_no_coplanar_visible_faces(self):
        shown = [b for b in self.boxes if b.visible and b.rot_z == 0]
        for a, b in itertools.combinations(shown, 2):
            for axis in range(3):
                others = [i for i in range(3) if i != axis]
                overlap = all(min(hi(a, i), hi(b, i)) - max(lo(a, i), lo(b, i)) > EPS
                              for i in others)
                same_face = (abs(lo(a, axis) - lo(b, axis)) < EPS
                             or abs(hi(a, axis) - hi(b, axis)) < EPS)
                self.assertFalse(overlap and same_face, f"{a.name} / {b.name} trục {axis}")

    def test_dressing_blocks_do_not_share_faces_with_the_building(self):
        shown = [b for b in self.boxes if b.visible and not b.rot_z]
        for area in dressing.build().values():
            for block in area.blocks:
                low, high = dressing.block_bounds(block)
                for b in shown:
                    for axis in range(3):
                        same = abs(low[axis] - lo(b, axis)) < EPS or abs(high[axis] - hi(b, axis)) < EPS
                        self.assertFalse(same and all(
                            min(high[i], hi(b, i)) - max(low[i], lo(b, i)) > EPS
                            for i in range(3) if i != axis), f"{block.name} / {b.name}")

    def assertBlocked(self, x, feet, z):
        self.assertTrue(body_hits(self.boxes, x, feet, z), f"lọt qua tại {(x, feet, z)}")

    def test_drops_blocked(self):
        for storey in (*layout.FLOORS, 6):
            base = layout.base_of(storey)
            for x in frange(-5, 5):
                self.assertBlocked(x, base, -4)
                self.assertBlocked(x, base, 4)
            for z in frange(-4, 4):
                self.assertBlocked(-5, base, z)
                self.assertBlocked(5, base, z)
        for z in frange(0.1, 1.5):
            self.assertBlocked(7.05, layout.ROOF, z)     # hụt xuống vế 1
        for level in range(2, 7):
            for x in frange(7, 9.8):                    # vách giữa hai vế
                self.assertBlocked(x, layout.base_of(level) - 2.55, 0)
                self.assertBlocked(x, layout.base_of(level) - 0.85, 0)

    def test_building_closed(self):
        for feet in (0, *map(layout.base_of, layout.FLOORS)):
            for x in frange(-7, 7):
                if not (feet and abs(x) < 0.45):        # ô cửa x03
                    self.assertBlocked(x, feet, -6.1)
                south = (-1.2 < x < 1.2, 2.9 < x < 3.8)         # cổng ra hẻm, cửa phòng bảo vệ
                if feet or not any(south):
                    self.assertBlocked(x, feet, 6.1)
            for z in frange(-6, 6):
                if feet or not -1 < z < 1:              # lối vào nhà xe
                    self.assertBlocked(-7.1, feet, z)
                if not -1.5 < z < 1.5:                  # hai lối cầu thang
                    self.assertBlocked(7.1, feet, z)
            if feet:
                for z in frange(-13, -6.2):
                    self.assertBlocked(-3.1, feet, z)
                    self.assertBlocked(3.1, feet, z)
                for x in frange(-3, 3):
                    self.assertBlocked(x, feet, -13.1)
        for x in frange(-17, -7.4):                     # nhà xe
            self.assertBlocked(x, 0, 6.1)
            self.assertBlocked(x, 0, -6.1)
        for z in frange(-6, 6):
            self.assertBlocked(-17.1, 0, z)
        for x in frange(2.7, 6.7):                      # phòng bảo vệ
            self.assertBlocked(x, 0, 9.3)
        for z in frange(6.3, 9.2):
            self.assertBlocked(2.6, 0, z)
            self.assertBlocked(6.8, 0, z)
        for z in frange(6.3, 46):                       # hẻm: hai dãy nhà và rào cuối
            self.assertBlocked(-2.6, 0, z)
            self.assertBlocked(2.6, 0, z)
        for x in frange(-2.5, 2.5):
            self.assertBlocked(x, 0, layout.ALLEY_END + 0.05)
        top = layout.ROOF                               # sân thượng: tường chắn quanh mái và mái căn 503
        for x in frange(-7, 7):
            self.assertBlocked(x, top, 6.1)
            if abs(x) > 3:
                self.assertBlocked(x, top, -6.1)
        for z in frange(-6, 6):
            self.assertBlocked(-7.1, top, z)
            if not -1.5 < z < 0.1:                      # ô cửa buồng thang
                self.assertBlocked(7.1, top, z)
        for z in frange(-13, -6.2):
            self.assertBlocked(-3.1, top, z)
            self.assertBlocked(3.1, top, z)
        for x in frange(-3, 3):
            self.assertBlocked(x, top, -13.1)
        for feet in frange(0, layout.ROOF, 1.7):
            for x in frange(7.5, 11.2):
                self.assertBlocked(x, feet, -1.6)
                self.assertBlocked(x, feet, 1.6)
            for z in frange(-1.5, 1.5):
                self.assertBlocked(11.3, feet, z)

    def test_low_rooms_have_a_roof(self):
        for (x0, x1), (z0, z1) in ((layout.GUARD_X, layout.GUARD_Z), ((layout.GARAGE_X, -7.2), (-6, 6))):
            for x in frange(x0 + 0.05, x1 - 0.05):
                for z in frange(z0 + 0.05, z1 - 0.05):
                    self.assertTrue(any(b.visible and 2.5 < b.center[1] < 3.1 and lo(b, 0) <= x <= hi(b, 0)
                                        and lo(b, 2) <= z <= hi(b, 2) for b in self.boxes), (x, z))

    def test_gates_fill_their_openings(self):
        every = {g.name: g for g in layout.GATES}
        self.assertEqual(len(every), len(layout.GATES))
        self.assertAlmostEqual(every["cong_hem"].width, 2 * layout.FRONT_X)
        for gate in layout.GATES:
            across = 2 if gate.turn == 90 else 0
            for side in (-1, 1):                        # sát hai bên cổng là tường
                spot = list(gate.at)
                spot[across] += side * (gate.width / 2 + 0.05)
                spot[1] += 1
                self.assertTrue([b for b in self.boxes if b.visible and contains(b, spot)], (gate.name, side))
        # bộ dựng lưới và khối va chạm dùng cùng một con số khi xếp cổng
        text = (build.ROOT / "src/world/area_gate.gd").read_text(encoding="utf-8")
        self.assertIn(f"const FOLDED := {layout.GATE_FOLDED}\n", text)

    def test_bake_only_boxes_are_never_drawn(self):
        plugs = [b for b in self.boxes if b.bake_only]
        self.assertEqual([b.name for b in plugs], ["che_troi_nha_xe", "che_cua_404", "che_cua_504",
                                                   "troi_gieng", "troi_gieng_lung"])
        made = {name: head for name, head in nodes(tscn.render("T", self.boxes))}
        for b in plugs:
            self.assertFalse(b.collide or b.visible)
            self.assertEqual((made[b.name]["props"]["layers"], made[b.name]["props"]["cast_shadow"]), ("0", "0"))
            self.assertNotIn("gi_mode", made[b.name]["props"])      # mặc định là Static: có vào bake

    def test_closed_doors(self):
        # Mọi tầng dùng cửa thật (cua_go) đặt đúng chỗ của layout.doors(), không vẽ thêm cửa phẳng.
        self.assertEqual(self.named("cua_"), [])
        for storey in (1, *layout.FLOORS):
            area = "tret" if storey == 1 else f"tang{storey}"
            real = {p.name: p for p in dressing.build()[area].props if p.model == "cua_go"}
            plain = {b.name: b for b in layout.doors(storey)}
            numbers = (1, 2, 3, 4, 5, 6) if storey == 1 else (1, 2, 4, 5, 6, 7)
            self.assertEqual(sorted(plain), [f"cua_{storey}0{n}" for n in numbers])
            self.assertEqual(sorted(real), sorted(plain))
            for name, box in plain.items():
                self.assertLess(math.dist(box.center[::2], real[name].at[::2]), 0.1, name)
                self.assertAlmostEqual(lo(box, 1), real[name].at[1], msg=name)

    def test_the_parapet_is_chest_high_and_nothing_stands_on_it(self):
        walls = self.named("tuong_chan_")
        self.assertEqual(len(walls), 9)
        caps = {b.name.removeprefix("nap_chan_"): b for b in self.named("nap_chan_")}
        for b in walls:
            cap = caps[b.name.removeprefix("tuong_chan_")]
            self.assertAlmostEqual(hi(b, 1), lo(cap, 1))
            self.assertAlmostEqual(hi(cap, 1), layout.ROOF + layout.RAIL_HEIGHT)

    def test_the_sky_panel_covers_the_well_and_only_the_bake_sees_it(self):
        panel, back = self.named("troi_gieng")
        for b in (panel, back):
            self.assertEqual((b.size[0], b.size[2]), (2 * layout.WELL_X, 2 * layout.WELL_Z))
        self.assertAlmostEqual(lo(panel, 1), layout.ROOF)
        self.assertAlmostEqual(lo(back, 1), hi(panel, 1))
        # không vật liệu nào khác tự sáng lúc bake
        self.assertEqual([b.name for b in self.boxes if b.material == "anh_troi"], ["troi_gieng"])

    def test_stair_guard_only_at_the_roof_and_well_built(self):
        self.assertEqual([lo(b, 1) for b in self.named("chan_cau_thang")], [layout.ROOF])
        rails = [b for b in self.named("lc_thang_") if "tru" not in b.name]
        posts = self.named("lc_thang_tru")
        self.assertEqual((len(rails), len(posts)), (2, 3))
        for b in rails + posts:
            self.assertGreaterEqual(lo(b, 1), layout.ROOF - EPS, b.name)
        for b in rails:                          # không lơ lửng ở đầu cầu thang
            self.assertLessEqual(lo(b, 2), 0.1 + EPS, b.name)
            self.assertGreaterEqual(hi(b, 2), 1.5 - EPS, b.name)
        self.assertLessEqual(min(lo(b, 2) for b in posts), 0.1 + EPS)
        self.assertGreaterEqual(max(hi(b, 2) for b in posts), 1.5 - EPS)

    def test_areas(self):
        self.assertEqual({b.area for b in self.boxes}, set(layout.AREAS))
        for level in range(2, 7):               # thang lên mức nào thuộc khu của tầng đó, mái thuộc tầng 5
            for b in self.steps(level) + self.named(f"chieu_nghi{layout.tag(level)}"):
                if level > 2 or re.fullmatch(r"bac_\d\d|chieu_nghi", b.name):
                    self.assertEqual(b.area, f"tang{min(level, 5)}", b.name)

    def test_storeys_repeat(self):
        # tầng 3 đến 5 cùng kích thước
        def shape(storey):
            return {(re.sub(r"_[3-5](03)?(?=_|$)|tang[3-5]", "", b.name).replace(f"{storey}03", ""),
                     round(lo(b, 1) - layout.base_of(storey), 6), b.center[0], b.center[2], b.size[0], b.size[2])
                    for b in layout.floor(storey) + layout.apartment(storey) + layout.stairs(storey, "x")}
        self.assertEqual(shape(3), shape(4))
        self.assertEqual(shape(4), shape(5))


class TscnTest(unittest.TestCase):
    def test_render(self):
        s = tscn.render("Tang2", [Box("a", (1, 2, 3), (4, 5, 6), "xi_mang", "tang2")])
        self.assertTrue(s.startswith("[gd_scene"))
        for part in ('type="BoxMesh"', "add_uv2 = true", "size = Vector3(4, 5, 6)",
                     'type="StaticBody3D"', "res://assets/materials/xi_mang.tres"):
            self.assertIn(part, s)

    def test_deterministic(self):
        self.assertEqual(tscn.render("T", layout.build()), tscn.render("T", layout.build()))

    def test_collision_only(self):
        s = tscn.render("T", [Box("a", (0, 0, 0), (1, 1, 1), "xi_mang", "san", visible=False)])
        self.assertIn('type="StaticBody3D"', s)
        self.assertNotIn("Mesh", s)
        self.assertNotIn("ext_resource", s)

    def test_mesh_only(self):
        s = tscn.render("T", [Box("a", (0, 0, 0), (1, 1, 1), "xi_mang", "san", collide=False)])
        self.assertIn('type="MeshInstance3D"', s)
        self.assertNotIn("StaticBody3D", s)
        self.assertNotIn("Shape", s)

    def test_rotated_transform(self):
        s = tscn.render("T", [Box("a", (1, -0.0, 3), (1, 1, 1), "xi_mang", "san", rot_z=90)])
        self.assertIn("transform = Transform3D(0, -1, 0, 1, 0, 0, 0, 0, 1, 1, 0, 3)", s)

    def test_resources_precede_nodes_and_ids_unique(self):
        s = tscn.render("T", layout.build())
        ids = re.findall(r'^\[(?:ext|sub)_resource .*?\bid="([^"]+)"', s, re.M)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLess(s.rindex("_resource type="), s.index("[node "))
        used = set(re.findall(r'(?:Sub|Ext)Resource\("([^"]+)"\)', s))
        self.assertEqual(used, set(ids))

    def test_one_body_per_layer(self):
        # tối đa một thân cho mỗi lớp, nằm ngay dưới gốc; mỗi khối là một shape con
        boxes = layout.build()
        for area in layout.AREAS:
            mine = [b for b in boxes if b.area == area]
            s = tscn.render("T", mine)
            bodies = {name: head for name, head in nodes(s)
                      if head["type"] == "StaticBody3D"}
            barriers = {b.name for b in mine if b.collide and b.name.startswith("chan_")}
            self.assertEqual(set(bodies), {"than", "chan"} if barriers else {"than"}, area)
            shapes = {"than": set(), "chan": set()}
            for name, head in nodes(s):
                if head["type"] == "CollisionShape3D":
                    shapes[head["parent"]].add(name)
            self.assertEqual(shapes["chan"], barriers, area)
            self.assertEqual(shapes["than"],
                             {b.name for b in mine if b.collide} - barriers, area)
            for head in bodies.values():
                self.assertEqual(head["parent"], ".")
                self.assertNotIn("transform", head["props"])

    def test_barriers_on_their_own_layer(self):
        # chan_* chỉ ở lớp 2 (giá trị 2); mọi thân khác giữ lớp 1 mặc định
        boxes = layout.build()
        s = tscn.render("T", boxes)
        layered = {name: head["props"]["collision_layer"]
                   for name, head in nodes(s) if "collision_layer" in head["props"]}
        self.assertEqual(layered, {"chan": "2"})
        barriers = {b.name for b in boxes if b.name.startswith("chan_")}
        self.assertEqual(len(barriers), 4 * (len(layout.FLOORS) + 1) + 1 + len(changes.AJAR) + 6)
        self.assertEqual({name for name, head in nodes(s) if head["parent"] == "chan"},
                         barriers)

    def test_shapes_carry_box_transform_size_and_material(self):
        boxes = layout.build()
        s = tscn.render("T", boxes)
        shapes = {name: head["props"] for name, head in nodes(s)
                  if head["type"] == "CollisionShape3D"}
        sizes = dict(re.findall(
            r'^\[sub_resource type="BoxShape3D" id="([^"]+)"\]\nsize = (.+)$', s, re.M))
        self.assertEqual(len(shapes), sum(b.collide for b in boxes))
        for b in boxes:
            if not b.collide:
                continue
            props = shapes[b.name]
            self.assertEqual(props["transform"], tscn.transform(b), b.name)
            self.assertEqual(props["shape"], f'SubResource("shape_{b.name}")')
            self.assertEqual(sizes[f"shape_{b.name}"], tscn.vector(b.size), b.name)
            self.assertEqual(props["metadata/vat_lieu"], f'"{b.material}"', b.name)
        self.assertNotEqual(shapes["doc_1"]["transform"].split(", ")[1], "0")   # dốc nghiêng


class BatchTest(unittest.TestCase):
    def test_merged_mesh_holds_every_box(self):
        for area in layout.AREAS:
            found = batch.groups([b for b in layout.build() if b.area == area])
            for name, boxes in found.items():
                read = glb_info.boxes(batch.model_name(area))[name]
                self.assertEqual(len(read), len(boxes), name)
                for b, (low, high) in zip(boxes, read):
                    for k in range(3):
                        self.assertAlmostEqual(low[k], lo(b, k), places=5, msg=b.name)
                        self.assertAlmostEqual(high[k], hi(b, k), places=5, msg=b.name)

    def test_merged_chunks_stay_small_enough_to_cull(self):
        # không lưới gộp nào trải quá một mặt tường, một cạnh lan can hay một vế nhà
        for area in layout.AREAS:
            for name, boxes in batch.groups([b for b in layout.build() if b.area == area]).items():
                size = sorted(max(hi(b, k) for b in boxes) - min(lo(b, k) for b in boxes) for k in range(3))
                self.assertLess(size[1], 7.5, name)
                self.assertLess(size[2], 15, name)

    def test_scene_places_merged_meshes(self):
        for area in layout.AREAS:
            names = set(batch.groups([b for b in layout.build() if b.area == area]))
            text = (build.ROOT / f"scenes/generated/{area}.tscn").read_text(encoding="utf-8")
            placed = {n for n, head in nodes(text) if head["parent"] == "Gop"}
            self.assertEqual(placed, names, area)
            self.assertEqual("[editable path=\"Gop\"]" in text, bool(names), area)


class BuildTest(unittest.TestCase):
    def test_committed_files_match_generator(self):
        made = build.generate()
        committed = {p.relative_to(build.ROOT).as_posix()
                     for folder in build.FOLDERS for p in (build.ROOT / folder).iterdir()
                     if p.suffix != ".unwrap_cache"}
        self.assertEqual(sorted(made), sorted(committed))
        for name, data in made.items():
            self.assertTrue(data == (build.ROOT / name).read_bytes(),
                            f"{name} lệch với script sinh; chạy lại tools.levelgen.build")

    def test_undeclared_area_is_an_error(self):
        lost = Box("a", (0, 0, 0), (1, 1, 1), "xi_mang", "tang9")
        with mock.patch.object(layout, "build", return_value=[lost]), self.assertRaisesRegex(ValueError, "tang9"):
            build.generate()


if __name__ == "__main__":
    unittest.main()

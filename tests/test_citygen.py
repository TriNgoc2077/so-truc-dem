"""Thành phố xa: nhẹ, một lượt vẽ, không bake, không chắn chỗ của khu nhà, và nhìn thấy được từ đúng chỗ."""
import math
import re
import unittest

from tools.citygen import build, city, pictures
from tools.levelgen import flatten, layout
from tools.propgen import preview as models

ROOT = build.ROOT


class CityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.surfaces, _ = models.load(ROOT / build.MODEL)
        cls.points, _, cls.uvs, cls.colours, cls.corners, _ = cls.surfaces[0]

    def test_one_light_surface(self):
        self.assertEqual(len(self.surfaces), 1)
        self.assertLess(len(self.corners) // 3, 30000)
        self.assertLess((ROOT / build.MODEL).stat().st_size, 2.5e6)
        self.assertTrue(all(0 <= v <= 1 for c in self.colours for v in c))

    def test_files_match_their_script(self):
        self.assertEqual(build.problems(), [])

    def test_nothing_is_baked_or_solid(self):
        text = (ROOT / (build.MODEL + ".import")).read_text(encoding="utf-8")
        self.assertIn("meshes/light_baking=0", text)
        items = flatten.backdrop()
        meshes = [i for i in items.values() if i.kind == "glb"]
        self.assertEqual(len(meshes), 1)
        self.assertEqual((meshes[0].props["gi_mode"], meshes[0].props["cast_shadow"]), ("0", "0"))
        self.assertFalse([p for p, i in items.items() if "Collision" in i.kind or "Light" in i.kind])
        main = (ROOT / "src/main/main.tscn").read_text(encoding="utf-8")
        self.assertRegex(main, r'\[node name="ThanhPho" parent="\." ')      # ngoài KhuNha
        paint = (ROOT / "assets/materials/thanh_pho.tres").read_text(encoding="utf-8")
        for line in ("shading_mode = 0", "disable_fog = true", "vertex_color_use_as_albedo = true"):
            self.assertIn(line, paint)

    def test_keeps_off_the_building_and_the_alley(self):
        # nền thành phố nằm dưới sân và hẻm; mọi thứ khác phải ở ngoài
        solid = [b for b in layout.build() if b.visible and not b.rot_z]
        low = [min(b.center[k] - b.size[k] / 2 for b in solid) for k in range(3)]
        high = [max(b.center[k] + b.size[k] / 2 for b in solid) for k in range(3)]
        corners = [(b.center[0] + i * b.size[0] / 2, b.center[2] + j * b.size[2] / 2)
                   for b in solid for i in (-1, 1) for j in (-1, 1)]
        for x, z in corners:
            self.assertTrue(any(x0 <= x <= x1 and z0 <= z <= z1 for x0, x1, z0, z1 in city.KEEP), (x, z))
        self.assertLess(city.GROUND, -layout.SLAB)
        for t in range(0, len(self.corners), 3):
            spots = [self.points[i] for i in self.corners[t:t + 3]]
            if max(p[1] for p in spots) <= city.GROUND + 0.2:
                continue
            for x0, x1, z0, z1 in city.KEEP:
                apart = any(max(p[k] for p in spots) <= a + 1e-4 or min(p[k] for p in spots) >= b - 1e-4
                            for k, a, b in ((0, x0, x1), (2, z0, z1)))
                self.assertTrue(apart, spots)
        self.assertLess(high[1], 30)
        self.assertGreater(low[1], -5)

    def test_street_light_pools_never_share_a_spot(self):
        """Hai mặt phẳng cùng độ cao chồng nhau thì nhấp nháy: rải điểm lên các vũng, mỗi điểm chỉ một tam giác."""
        flat = []
        for t in range(0, len(self.corners), 3):
            spots = [self.points[i] for i in self.corners[t:t + 3]]
            if all(abs(p[1] - city.GROUND - 0.12) < 0.01 for p in spots):
                flat.append([(p[0], p[2]) for p in spots])
        self.assertGreater(len(flat), 500)

        def inside(p, tri):
            side = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(tri, tri[1:] + tri[:1])]
            return min(side) > 1e-3 or max(side) < -1e-3
        for n, tri in enumerate(flat):
            for weight in ((1, 1, 1), (8, 1, 1), (1, 8, 1), (1, 1, 8)):
                p = tuple(sum(w * c[k] for w, c in zip(weight, tri)) / sum(weight) for k in (0, 1))
                self.assertFalse([m for m, other in enumerate(flat) if m != n and abs(other[0][0] - p[0]) < 12
                                  and abs(other[0][1] - p[1]) < 12 and inside(p, other)], p)

    def test_everything_is_inside_the_far_plane(self):
        player = (ROOT / "src/player/player.tscn").read_text(encoding="utf-8")
        far = re.search(r"^far = ([\d.]+)", player, re.M)
        limit = float(far.group(1)) if far else 4000.0
        reach = max(math.hypot(p[0], p[2]) for p in self.points)
        self.assertLess(reach + 60, limit)

    def test_towers_rise_over_the_well_and_the_ground_does_not_see_them(self):
        def above(eye):
            """Các đỉnh lưới thành phố nằm trong ô trời nhìn từ `eye` qua miệng giếng."""
            count = 0
            for x, y, z in self.points:
                if y <= layout.ROOF + layout.RAIL_HEIGHT:
                    continue
                t = (layout.ROOF + layout.RAIL_HEIGHT - eye[1]) / (y - eye[1])      # nơi tia cắt mép tường chắn mái
                at = (eye[0] + t * (x - eye[0]), eye[2] + t * (z - eye[2]))
                count += abs(at[0]) < layout.WELL_X and abs(at[1]) < layout.WELL_Z
            return count
        self.assertGreater(above((6.0, layout.FLOOR_5 + 1.6, 0.0)), 100)
        self.assertEqual(above((0.0, 1.6, 0.0)), 0)

    def test_sky_uses_the_scale_it_was_painted_with(self):
        main = (ROOT / "src/main/main.tscn").read_text(encoding="utf-8")
        self.assertIn(f"energy_multiplier = {pictures.SKY_SCALE}\n", main)

    def test_sky_wraps_and_glows_towards_downtown(self):
        width, height, rows = models.unpack((ROOT / build.PICTURES / "may_dem.png").read_bytes())
        self.assertEqual((width, height), pictures.SKY)
        jump = max(abs(row[0][k] - row[-1][k]) for row in rows for k in range(3))
        self.assertLess(jump, 0.06)
        x = round((180 - pictures.DOWNTOWN) % 360 / 360 * width)
        glow = lambda col: sum(rows[height // 2 - 6][(col + k) % width][0] for k in range(-10, 11))
        self.assertGreater(glow(x), 2 * glow(x + width // 2))


if __name__ == "__main__":
    unittest.main()

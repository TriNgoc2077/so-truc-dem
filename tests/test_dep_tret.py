"""Đồ trang trí thêm của mặt trệt (tools/propgen/dep_tret.py): rẻ, gọn, và không lấn chỗ của các sai lệch."""
import unittest

from tools.levelgen import dressing, glb_info, layout, lower
from tools.levelgen.pieces import prop_bounds
from tools.propgen import dep_tret

ON_WALL = {"dong_ho_dien"}
FLAT = {"cong_thoat_nuoc": 0, "vet_dau": 0.003}


class GroundDressingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.props = [p for area in dressing.build().values() for p in area.props if p.model in dep_tret.ALL]

    def test_every_cluster_costs_one_draw(self):
        self.assertEqual({p.model for p in self.props}, set(dep_tret.ALL))
        for name in dep_tret.ALL:
            self.assertEqual([part.surfaces for part in glb_info.parts(name).values()], [1], name)
        self.assertLessEqual(len(self.props), 24)
        self.assertFalse(any(p.dynamic for p in self.props))         # đồ động tốn thêm một bóng giả

    def test_clusters_stand_on_the_floor(self):
        for prop in self.props:
            low, high = prop_bounds(prop)
            if prop.model in FLAT:
                self.assertLess(high[1], 0.03, prop.name)
                self.assertGreaterEqual(low[1], 0, prop.name)
            elif prop.model not in ON_WALL:
                self.assertAlmostEqual(low[1], 0, delta=0.012, msg=prop.name)

    def test_the_wall_board_hangs_on_the_wall_and_reaches_the_ceiling(self):
        (board,) = (p for p in self.props if p.model == "dong_ho_dien")
        low, high = prop_bounds(board)
        self.assertAlmostEqual(low[2], -layout.HALL_Z)
        self.assertAlmostEqual(high[1], layout.FLOOR_2 - layout.SLAB, delta=0.01)

    def test_nothing_new_stands_behind_the_guard_chair(self):
        # bong_nguoi_ban_truc: nhìn từ sân qua kính, quanh ghế không có dáng gì mới
        chair = next(p for p in lower.guard_props() if p.name == "ghe_truc")
        for prop in self.props:
            low, high = prop_bounds(prop)
            if low[2] > layout.GUARD_Z[0]:
                self.assertTrue(high[0] < chair.at[0] - 0.4 or low[0] > chair.at[0] + 0.4, prop.name)
                self.assertLess(high[1], 1.15, prop.name)

    def test_low_plants_do_not_read_as_the_moved_tree(self):
        for prop in self.props:
            low, high = prop_bounds(prop)
            if max(map(abs, (low[0], high[0]))) < layout.WELL_X and max(map(abs, (low[2], high[2]))) < layout.WELL_Z:
                self.assertLess(high[1], 1.0, prop.name)
                self.assertFalse(low[0] > 0 and high[2] > 0, prop.name)       # góc đông nam


if __name__ == "__main__":
    unittest.main()

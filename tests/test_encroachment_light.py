"""Độ sáng ở bốn mức lấn, theo các bảng số trong src/world/encroachment.gd: mọi điểm ngắm phải nhìn ra được."""
import math
import random
import unittest

from tests.test_anomaly_scene import STANDS, eye_of
from tests.test_encroachment import BASE
from tools.levelgen import flatten, layout, light

DARK = 0.03                             # cùng ngưỡng với test_dressing: tối hơn thì không nhìn ra vật


class EncroachmentLightTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.known = flatten.encroachment()
        cls.items = flatten.building()
        cls.levels = [flatten.at_level(cls.items, level) for level in range(4)]

    def seen_light(self, received, far, level):
        """Độ sáng tới mắt: sau phơi sáng và phần sương che mất ở khoảng cách này."""
        return max(received) * self.known["EXPOSURE"][level] * math.exp(-far * self.known["FOG"][level])

    def test_every_aim_point_is_bright_enough_at_every_level(self):
        bakes, found = light.bakes(self.items), flatten.anomalies(self.items)
        self.assertEqual((len(found), set(found)), (20, set(STANDS)))
        for ident, own in found.items():
            p, eye = self.items[own.target].frame[9:], eye_of(ident, own.area)
            far = math.dist(p, eye)
            n = tuple((b - a) / far for a, b in zip(p, eye))
            bake = bakes[layout.block_of(own.area)]         # đã bake nên giống nhau ở mọi mức
            baked = [a + b for a, b in zip(bake.direct(p, n), bake.indirect(p, n, 1200, random.Random(5)))]
            for level in range(4):
                live = [l for l in light.lights(self.levels[level]) if not l.baked and l.name.startswith(own.area + "/")]
                got = self.seen_light([v + sum(l.reaches(p, n)[0] * l.color[k] for l in live)
                                       for k, v in enumerate(baked)], far, level)
                self.assertGreater(got, DARK, (ident, level))

    def test_the_longer_hall_is_dim_but_not_black(self):
        bake, rng = light.extension_bake(), random.Random(3)
        near = light.bakes(self.items)["KhuNha"]
        spot, up = lambda x: (x, BASE + 0.013, -5.0), (0, 1, 0)
        value = lambda own, x: self.seen_light([a + b for a, b in zip(
            own.direct(spot(x), up), own.indirect(spot(x), up, 1200, rng))], 3.0, 3)
        inside = [value(bake, x) for x in (7.4, 8.5, 9.7, 11.0, 12.0)]
        self.assertGreater(min(inside), DARK)
        self.assertLess(max(inside), 1.0)
        self.assertTrue(0.3 < inside[0] / value(near, 6.7) < 3, (inside[0], value(near, 6.7)))     # không thấy vạch ở ô mở
        self.assertFalse([l for l in light.lights(flatten.extension()) if not l.baked])


if __name__ == "__main__":
    unittest.main()

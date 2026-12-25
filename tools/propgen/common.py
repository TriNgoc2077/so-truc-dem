"""Vật liệu và vài phép đóng đồ dùng chung cho các file đồ vật."""
import math
import random

from .glb import linear
from .mesh import Material, box
from .pictures import clamp, ramp

# --- Vật liệu ---------------------------------------------------------------------------

SON_CUA = Material("son_cua", "6b4a35", 0.55, image="van_go")
GO_SAM = Material("go_sam", "70482c", 0.45, image="van_go")
GO_MOC = Material("go_moc", "a07850", 0.65, image="van_go")
TOI = Material("khoang_toi", "120f0d", 1.0)
SAT_XANH = Material("sat_xanh", "4f7a72", 0.55, 0.0)
SAT_DEN = Material("sat_den", "2a2b2c", 0.5, 0.6)
THEP = Material("thep", "a9aaa8", 0.35, 0.9)
INOX = Material("inox", "c9cac8", 0.28, 0.95)
DONG = Material("dong", "b58a3c", 0.35, 0.9)
TON = Material("ton", "8f9692", 0.5, 0.45, two_sided=True)
SU = Material("su_trang", "e4e3da", 0.22)
SON_DO = Material("son_do", "8c1a13", 0.3)
SON_MAI = Material("son_mai", "ffffff", 0.32, image="son_mai")
HOI_VAN = Material("hoi_van", "ffffff", 0.32, image="hoi_van")
NHU_VANG = Material("nhu_vang", "d39a34", 0.35, 0.7)
MEN_LAM = Material("men_lam", "ffffff", 0.2, image="men_lam")
VAI_TRANG = Material("vai_trang", "e6e3da", 0.95, two_sided=True)
NHUA_DO = Material("nhua_do", "b3211b", 0.42)
NHUA_DEN = Material("nhua_den", "26272a", 0.5)
LA = Material("la", "5f8a45", 0.5, two_sided=True)
HOA_VANG = Material("hoa_vang", "e3a016", 0.8)
GIAY = Material("giay", "ddd3b4", 0.95)
DAT = Material("dat", "3b2a1e", 1.0)


def rust(seed, floor=0.0):
    """Màu nhân cho sắt cũ: chỗ thấp và vài đốm ngả nâu gỉ."""
    rng = random.Random(seed)
    waves = [(rng.uniform(4, 17), rng.uniform(4, 17), rng.uniform(4, 17), rng.uniform(0, 6.3))
             for _ in range(5)]

    def tint(p):
        v = sum(math.sin(a * p[0] + b * p[1] + c * p[2] + d) for a, b, c, d in waves) / 5
        old = clamp(ramp(0.22, 0.62, v) + 0.55 * ramp(floor + 0.16, floor, p[1]))
        return tuple((1 - old) * (0.88 + 0.12 * v) + old * c for c in (0.72, 0.36, 0.20))
    return tint


def dyed(shape, colour, base="ffffff"):
    """Nhuộm vào đỉnh, để nhiều màu chung một vật liệu màu `base`: mỗi vật liệu là một draw call."""
    ratio = [a / b for a, b in zip(linear(colour), linear(base))]
    shape.corners = [(p, uv, tuple(min(1.0, c * k) for c, k in zip(tint, ratio))) for p, uv, tint in shape.corners]
    return shape


def wood(shape, seed=0):
    """Trải ảnh van_go: 0,25 x 0,5 m, lệch theo từng thanh để vân không trùng nhau."""
    rng = random.Random(f"go/{seed}/{len(shape.corners)}")
    a, b = rng.random(), rng.random()
    shape.corners = [(p, (uv[0] * 4 + a, uv[1] * 2 + b), c) for p, uv, c in shape.corners]
    return shape


class Joiner:
    """Đóng các thanh gỗ vào một phần, mỗi thanh một đoạn vân khác nhau."""

    def __init__(self, out, part, material, tint=None):
        self.out, self.part, self.material, self.tint, self.count = out, part, material, tint, 0

    def __call__(self, x, y, z, bevel=0.004, change=None):
        self.count += 1
        shape = wood(box(x, y, z, bevel), f"{self.part}{self.count}")
        if change:
            change(shape)
        if self.tint:
            shape.paint(self.tint)
        self.out.add(self.part, self.material, shape)

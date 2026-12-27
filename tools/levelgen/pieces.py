"""Món đồ, khối gỗ, đèn, biển số: kiểu dữ liệu và phép đặt chỗ dùng chung cho mọi khu.

Món `dynamic` không vào lightmap: nó có bóng giả dưới chân, giống hệt các sai lệch,
nên thiếu bóng thật không tố cáo điều gì.
"""
import math
from dataclasses import dataclass, field

from . import glb_info
from .layout import HALL_X, HALL_Z, base_of, doors

STATIC, DYNAMIC, NO_GI = 1, 2, 0


def gi_mode(part, dynamic, painted=()):
    """Không lưới nào có phần tự sáng được bake: đèn thật đã đặt cạnh nó, bake thêm thì sáng gấp đôi.

    Lưới chỉ có một chấm sáng vài mm (đầu nhang, đèn báo tivi) cũng vậy: một điểm lightmap rộng
    5 cm nên chấm đó thành nguồn sáng to gấp nhiều lần, để lại đốm đỏ. Cả lưới chuyển sang động:
    vẫn được đèn chiếu và nhận ánh sáng dội từ probe, chỉ mất bóng bake của chính nó, là phần nhỏ
    với đồ thờ và cái tivi kê sát tường. Mặt bị sơn đè (`painted`, như ống đèn đã chết) thì không
    còn sáng."""
    glows = len(set(part.glowing) - set(painted))
    if glows == part.surfaces:
        return NO_GI
    return DYNAMIC if dynamic or glows else STATIC


# Tường nào thì quay mặt món đồ bao nhiêu độ (mặt trước là +Z)
NORTH, WEST, SOUTH, EAST = 0, 90, 180, -90

XANH_HUYNH_QUANG = (0.80, 1.0, 0.87)
TRANG = (0.95, 1.0, 0.95)
TRANG_NGA = (1.0, 0.90, 0.70)
VANG_AM = (1.0, 0.68, 0.36)
DO_BAN_THO = (1.0, 0.16, 0.08)


# Xa hơn mức này (m, tính tới tâm món) thì không vẽ. Khai theo món chứ không theo từng chỗ đặt: món thường
# và món lạ cùng kiểu phải ẩn hiện cùng tầm, không thì nhìn từ xa đã biết cái nào lạ. Cảnh viết tay trong
# scenes/areas dùng đúng các số này (tests/test_dressing.py soát). Nhìn chéo qua giếng trời xa nhất chừng 26 m,
# nên ống đèn, cửa, chuồng cọp, và bảng nút thang máy (nút 6 lạ thì sáng) không có ở đây: luôn vẽ.
SEE = {"dep": 18, "tham_chan": 14, "mam_com": 14, "mam_mot_bat": 14, "tivi": 16, "tivi_nhieu": 16, "tivi_hanh_lang": 16,
        "lich_treo": 18, "bang_chia_khoa": 18,
       "ghe_nhua": 24, "ghe_be": 24, "dau_chan_uot": 24, "chau_cay": 25, "ban_tron": 25, "ban_tho": 30, "gach_vo": 30, "vung_nuoc": 30,
       "xe_may": 30, "xe_may_phu_bat": 30}
SIGN_SEE = 22                       # biển số cửa
SEE_MARGIN = 1.0                    # đi quanh đúng mức đó thì không nhấp nháy


@dataclass
class Prop:
    name: str
    model: str
    at: tuple
    turn: float = 0.0               # độ, quanh Y
    dynamic: bool = False           # không bake, có bóng giả
    solid: tuple = ()               # các hộp chắn ((x0, x1), (y0, y1), (z0, z1)) theo gốc món
    feel: str = "go_cua"            # vat_lieu của hộp chắn
    paint: dict = field(default_factory=dict)   # {node con: {số vật liệu: "rrggbb"}}
    detail: float = 1.0             # nhân mật độ lightmap
    under: tuple = ()               # các món nó được phép nằm trong khung bao (để dưới, để trên)
    # Món mà một sai lệch sẽ giấu cả cụm: node riêng gồm lưới `Canh`, thân `Than`, bóng, biển số
    apart: bool = False
    shadow: bool = True             # đồ động treo tường hay treo dây thì không có bóng giả trên sàn
    skin: str = ""                  # vật liệu trong assets/materials thay cho mọi mặt của món

    @property
    def see(self):
        return SEE.get(self.model, 0)


@dataclass
class Block:
    """Đồ đóng từ khối cơ bản: phản, tủ, vỉ thuốc, bóng đèn."""
    name: str
    at: tuple                       # tâm
    size: tuple
    material: str                   # tên file trong assets/materials, hoặc tên trong PAINTS
    shape: str = "box"              # box, ball, rod, shade
    solid: bool = False
    dynamic: bool = False
    see: float = 0.0
    turn: float = 0.0
    group: str = ""                 # các khối cùng nhóm là một món


@dataclass
class Lamp:
    name: str
    at: tuple
    color: tuple
    energy: float
    reach: float
    fade: float = 1.0
    aim: tuple = None               # có hướng thì là SpotLight3D
    angle: float = 80.0
    size: float = 0.05              # đèn càng to, bóng bake càng mềm
    exclude_layers: int = 0         # các lớp không nhận ánh sáng của đèn này
    hum: float = None               # dB của tiếng ù


@dataclass
class Sign:
    """Biển số cửa: chữ hướng ra +Z của node, lưng áp tường."""
    text: str
    at: tuple
    turn: float


@dataclass
class Note:
    """Chữ viết trên một mặt phẳng: hướng ra +Z của node, `high` là chiều cao chữ (m)."""
    name: str
    text: str
    at: tuple
    turn: float
    high: float
    colour: str = "ffffff"
    see: float = 0.0
    owner: str = ""                 # món `apart` mà chữ thuộc về: đi theo món đó, toạ độ theo món


@dataclass
class Dressing:
    root: str
    props: list
    blocks: list
    lamps: list
    signs: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    paper: tuple = ()


# (màu sRGB, độ nhám, kim loại, màu phát sáng, độ sáng)
PAINTS = {
    "bong_den_am": ("fff0c8", 0.4, 0.0, "ffcf86", 5.0),
    "khe_cua": ("ffd9a0", 0.9, 0.0, "ffb45c", 2.2),
    "den_duong": ("c98a4a", 0.9, 0.0, "ff9e4c", 0.55),
    "chao_den": ("2f5b4c", 0.45, 0.0, None, 0),
    "day_dien": ("211e1c", 0.7, 0.0, None, 0),
    "vi_nhom": ("b9bcbc", 0.35, 0.7, None, 0),
    "vien_thuoc": ("e9ddc2", 0.45, 0.0, None, 0),
    "chieu": ("9c8a55", 0.95, 0.0, None, 0),
    "goi": ("8a8f93", 0.95, 0.0, None, 0),
    "num_cua": ("b58a3c", 0.35, 0.9, None, 0),
    "bien_so": ("0f295c", 0.4, 0.0, None, 0),
    "bia_thung": ("8a6a45", 0.95, 0.0, None, 0),
    "vai_do": ("7d2a2c", 0.95, 0.0, None, 0),
    "vai_lam": ("36506b", 0.95, 0.0, None, 0),
    "vai_kem": ("cbbd98", 0.95, 0.0, None, 0),
    "but_chi": ("2b2622", 0.9, 0.0, None, 0),
}


def turned(point, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    x, y, z = point
    return (x * c + z * s, y, z * c - x * s)


def placed(at, turn, box):
    """Khung bao trong cảnh của hộp cục bộ ((x0, x1), (y0, y1), (z0, z1)) sau khi quay."""
    spots = [turned((x, y, z), turn) for x in box[0] for y in box[1] for z in box[2]]
    return (tuple(min(p[k] for p in spots) + at[k] for k in range(3)),
            tuple(max(p[k] for p in spots) + at[k] for k in range(3)))


def prop_bounds(prop):
    low, high = glb_info.bounds(prop.model)
    return placed(prop.at, prop.turn, tuple(zip(low, high)))


def block_bounds(block):
    return placed(block.at, block.turn, tuple((-s / 2, s / 2) for s in block.size))


def solids(prop):
    return [placed(prop.at, prop.turn, box) for box in prop.solid]


def whole(model, grow=0.0):
    low, high = glb_info.bounds(model)
    return (tuple((a - grow, b + grow) for a, b in zip(low, high)),)


def on_wall(side, along, y):
    """Điểm trên mặt trong của tường bao hành lang và góc quay để lưng áp vào đó."""
    return {NORTH: (along, y, -HALL_Z), SOUTH: (along, y, HALL_Z),
            WEST: (-HALL_X, y, along), EAST: (HALL_X, y, along)}[side]


def door_glow(name, side, along, floor):
    """Nhà còn thức: khe sáng dưới chân cửa và vệt vàng hắt ra sàn."""
    out = turned((0, 0, 1), side)
    x, y, z = on_wall(side, along, floor)
    return (Block(f"khe_{name}", (x + out[0] * 0.045, y + 0.0045, z + out[2] * 0.045),
                  (0.72, 0.006, 0.018), "khe_cua", dynamic=True, see=30, turn=side),
            Lamp(f"hat_{name}", (x + out[0] * 0.20, y + 0.10, z + out[2] * 0.20), VANG_AM,
                 0.11, 1.3, 1.0, size=0.02))


def tube(name, side, along, y, energy, hum=None, reach=6.5, color=XANH_HUYNH_QUANG):
    """Đèn của một ống huỳnh quang: spot rộng, không lọt ra phòng sau tường."""
    out = turned((0, 0, 1), side)
    x, _, z = on_wall(side, along, y)
    return Lamp(name, (x + out[0] * 0.30, y - 0.06, z + out[2] * 0.30), color, energy,
                reach, 1.2, aim=(out[0] * 0.5, -0.866, out[2] * 0.5), angle=84.0, size=0.35, hum=hum)


def bulb(name, at, color, energy, reach, fade=1.0, away=(0, -0.14, 0)):
    """Bóng tròn trần: khối phát sáng, và đèn đặt lệch ra khoảng trống cạnh nó."""
    return (Block(f"bong_{name}", at, (0.06, 0.08, 0.06), "bong_den_am", "ball", dynamic=True),
            Lamp(f"den_{name}", tuple(a + b for a, b in zip(at, away)), color, energy, reach, fade))


OPEN_ROOMS = (207, 307, 407, 507)     # bốn căn mở cửa vào được, cùng một chỗ trên mặt bằng


def door_props(storey, dynamic=(), apart=()):
    """Sáu cửa đóng của một tầng, vị trí lấy từ layout.doors() để biển số và cửa không lệch nhau."""
    made = []
    for box in doors(storey):
        x, y, z = box.center
        side = WEST if x < -6.5 else EAST if x > 6.5 else NORTH if z < 0 else SOUTH
        along, number = z if side in (WEST, EAST) else x, int(box.name[4:])
        alone = number in apart
        made.append(Prop(box.name, "cua_go", on_wall(side, along, base_of(storey)), side,
                         alone or number in OPEN_ROOMS or number in dynamic, apart=alone,
                         solid=whole("cua_go") if alone else ()))
    return made


SIGN_ASIDE, SIGN_HIGH = 0.68, 1.65  # tâm biển so với giữa chân cửa, về bên phải người nhìn cửa


def door_signs(storey, skip=()):
    """Biển số mọi cửa của tầng, kể cả căn x03 để mở, trừ các biển do sai lệch giữ."""
    spots = [(int(p.name[4:]), p.at, p.turn) for p in door_props(storey)]
    if storey > 1:
        spots.append((storey * 100 + 3, on_wall(NORTH, 0.0, base_of(storey)), NORTH))
    made = []
    for number, at, turn in sorted(spots):
        aside = turned((SIGN_ASIDE, SIGN_HIGH, 0), turn)
        if number not in skip:
            made.append(Sign(str(number), tuple(round(a + b, 6) for a, b in zip(at, aside)), turn))
    return made


LIFT_X = 1.6


def elevator(storey):
    floor = base_of(storey)
    suffix = "" if storey == 1 else f"_{storey}"
    return [
        Prop("cua_thang_may" + suffix, "cua_thang_may", on_wall(NORTH, LIFT_X, floor), NORTH,
             detail=0.6, solid=tuple((x, (0, 2.12), (0, 0.11))
                                     for x in ((-0.68, -0.55), (0.55, 0.68)))),
        Prop("bang_nut" + suffix, "bang_nut", on_wall(NORTH, 2.56, floor + 1.05), NORTH, True, shadow=False),
    ]

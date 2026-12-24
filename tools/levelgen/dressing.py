"""Bày đồ và đèn bake cho từng khu, ghi ra scenes/generated/do_<khu>.tscn.

Ở đây chỉ có thứ đứng yên và không có luật chơi. Sai lệch, bàn trực, và đèn hay
quạt có script nằm trong scenes/areas/*.tscn.

Món `dynamic` không vào lightmap: nó có bóng giả dưới chân, giống hệt các sai lệch,
nên thiếu bóng thật không tố cáo điều gì.
"""
import math
from dataclasses import dataclass, field

from . import glb_info, layout
from .layout import (APARTMENT_X, APARTMENT_Z, DOOR_WIDTH, FLOOR_2, FLOOR_3, HALL_X, HALL_Z,
                     SLAB, WALL)
from .tscn import MATERIAL_PATH, node, number, vector

CEILING_2 = FLOOR_3 - SLAB
STATIC, DYNAMIC, NO_GI = 1, 2, 0


def gi_mode(part, dynamic):
    """Không lưới nào có phần tự sáng được bake: đèn thật đã đặt cạnh nó, bake thêm thì sáng gấp đôi.

    Lưới chỉ có một chấm sáng vài mm (đầu nhang, đèn báo tivi) cũng vậy: một điểm lightmap rộng
    5 cm nên chấm đó thành nguồn sáng to gấp nhiều lần, để lại đốm đỏ. Cả lưới chuyển sang động:
    vẫn được đèn chiếu và nhận ánh sáng dội từ probe, chỉ mất bóng bake của chính nó, là phần nhỏ
    với đồ thờ và cái tivi kê sát tường."""
    if part.glows == part.surfaces:
        return NO_GI
    return DYNAMIC if dynamic or part.glows else STATIC

# Tường nào thì quay mặt món đồ bao nhiêu độ (mặt trước là +Z)
NORTH, WEST, SOUTH, EAST = 0, 90, 180, -90

XANH_HUYNH_QUANG = (0.80, 1.0, 0.87)
VANG_AM = (1.0, 0.68, 0.36)
DO_BAN_THO = (1.0, 0.16, 0.08)


@dataclass
class Prop:
    name: str
    model: str
    at: tuple
    turn: float = 0.0               # độ, quanh Y
    dynamic: bool = False           # không bake, có bóng giả
    see: float = 0.0                # xa hơn mức này (m) thì ẩn; 0 là luôn vẽ
    solid: tuple = ()               # các hộp chắn ((x0, x1), (y0, y1), (z0, z1)) theo gốc món
    feel: str = "go_cua"            # vat_lieu của hộp chắn
    paint: dict = field(default_factory=dict)   # {node con: {số vật liệu: "rrggbb"}}
    detail: float = 1.0             # nhân mật độ lightmap
    under: tuple = ()               # các món nó được phép nằm trong khung bao (để dưới, để trên)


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
    hum: float = None               # dB của tiếng ù


# (màu sRGB, độ nhám, kim loại, màu phát sáng, độ sáng)
PAINTS = {
    "bong_den_am": ("fff0c8", 0.4, 0.0, "ffcf86", 5.0),
    "khe_cua": ("ffd9a0", 0.9, 0.0, "ffb45c", 2.2),
    "chao_den": ("2f5b4c", 0.45, 0.0, None, 0),
    "day_dien": ("211e1c", 0.7, 0.0, None, 0),
    "vi_nhom": ("b9bcbc", 0.35, 0.7, None, 0),
    "vien_thuoc": ("e9ddc2", 0.45, 0.0, None, 0),
    "chieu": ("9c8a55", 0.95, 0.0, None, 0),
    "goi": ("8a8f93", 0.95, 0.0, None, 0),
    "num_cua": ("b58a3c", 0.35, 0.9, None, 0),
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


# --- Tầng 2 -----------------------------------------------------------------------------

F = FLOOR_2
NAU = {"than": {0: "5a3d28", 1: "6b4630"}}
XANH = {"than": {0: "2f5562", 1: "3c6a78"}}
TABLE = (0.9, F, -9.4)


def doors_2():
    """Sáu cửa đóng. Vị trí lấy từ layout.doors(2) để biển số và cửa không lệch nhau."""
    made = []
    for box in layout.doors(2):
        x, _, z = box.center
        side = WEST if x < -6.5 else NORTH if z < 0 else SOUTH
        along = z if side == WEST else x
        made.append(Prop(box.name, "cua_go", on_wall(side, along, F), side))
    return made


def corridor():
    # Dép không có tầm ẩn: đôi dep_quay_ra luôn được vẽ, nếu dép thường biến mất thì nó tự lộ.
    pot = (((-0.17, 0.17), (0, 0.6), (-0.17, 0.17)),)
    stool = whole("ghe_nhua")
    return [
        # tây: chuồng cọp nằm gọn giữa cửa 201 và 202
        Prop("chuong_cop", "chuong_cop", (-HALL_X, F, -0.14), WEST, solid=whole("chuong_cop"),
             feel="sat_son", detail=0.6),
        Prop("dep_201", "dep", (-6.62, F, -2.06), -82, True, paint=NAU),
        Prop("chau_tay", "chau_cay", (-6.70, F, 3.36), 40, solid=pot, see=22, detail=0.5),
        # góc tây nam: ghế trống dưới ống đèn chập chờn
        Prop("ghe_goc", "ghe_nhua", (-6.55, F, 5.52), 12, True, 20, solid=stool),
        # bắc
        Prop("chau_goc", "chau_cay", (-6.68, F, -5.68), 0, True, 22, solid=pot),
        Prop("ghe_bac", "ghe_nhua", (-2.35, F, -5.74), 5, True, 20, solid=stool),
        Prop("tham_203", "tham_chan", (0.02, F, -5.74), 3, True, 14),
        Prop("chau_bac", "chau_cay", (2.35, F, -5.74), 110, solid=pot, see=22, detail=0.5),
        Prop("dep_204", "dep", (5.12, F, -5.64), 212, True, paint=XANH),
        # nam
        Prop("tham_205", "tham_chan", (-4.0, F, 5.70), 178, see=14),
        Prop("ghe_nam", "ghe_nhua", (-3.05, F, 5.72), 30, True, 20, solid=stool),
        Prop("chau_nam", "chau_cay", (1.72, F, 5.72), 75, True, 22, solid=pot),
        Prop("dep_207", "dep", (3.86, F, 5.66), 9, True),
        Prop("ban_tho_goc", "ban_tho", on_wall(SOUTH, 6.36, F), SOUTH, see=25, detail=0.6,
             solid=whole("ban_tho")),
        # đèn: hai ống bắc, một ống nam, chừa khoảng tối giữa chúng
        Prop("den_bac_trai", "den_ong", on_wall(NORTH, -4.2, F + 2.62), NORTH, detail=0.5),
        Prop("den_bac_phai", "den_ong", on_wall(NORTH, 2.9, F + 2.62), NORTH, detail=0.5),
        Prop("den_nam", "den_ong", on_wall(SOUTH, 2.3, F + 2.62), SOUTH, detail=0.5),
        Prop("den_tang3", "den_ong", (-2.6, 2 * layout.STOREY + 2.62, HALL_Z), SOUTH, detail=0.5),
    ]


def home_203():
    """Cụ Tư vẫn dọn cơm cho hai người. Ghế người kia phủ khăn, dép và phần thuốc còn nguyên."""
    x, y, z = TABLE
    frame = Prop("khung_203", "khung_cua", (0, F, -HALL_Z - WALL - 0.015), 0,
                 solid=(((-0.45, -0.405), (0, 2.1), (0, 0.23)), ((0.405, 0.45), (0, 2.1), (0, 0.23)),
                        ((-0.405, 0.405), (1.785, 2.1), (0, 0.23))))
    return [
        frame,
        # bản lề bên phải người đi vào, mở quá 90 độ: đứng ở cửa đã thấy di ảnh bên trái
        Prop("canh_203", "canh_cua", (0.385, F, -6.262), 80, solid=whole("canh_cua")),
        Prop("ban_tho", "ban_tho", (-APARTMENT_X, F, -10.0), WEST, solid=whole("ban_tho")),
        Prop("ban_an", "ban_tron", TABLE, 0, solid=(((-0.38, 0.38), (0, 0.74), (-0.38, 0.38)),)),
        Prop("mam_com", "mam_com", (x, y + 0.735, z), 0, True, 14, under=("ban_an",)),
        Prop("ghe_cu_tu", "ghe_go", (x, y, z + 0.645), 180, True, solid=whole("ghe_go"),
             under=("ban_an",)),        # mép ghế đẩy vào dưới mặt bàn
        Prop("ghe_phu_khan", "ghe_phu_khan", (x, y, z - 0.73), 0,
             solid=(((-0.24, 0.24), (0, 0.92), (-0.28, 0.24)),), feel="tuong_voi"),
        Prop("dep_nguoi_kia", "dep", (x, y, z - 0.245), 0, True, paint=NAU, under=("ban_an",)),
        Prop("tivi", "tivi", (2.76, F + 0.52, -7.9), EAST, see=16, under=("tu_tivi",)),
    ]


def joinery_203():
    f = F
    side = APARTMENT_X
    back = APARTMENT_Z
    made = [
        # tủ thấp kê tivi
        Block("tu_tivi", (side - 0.24, f + 0.26, -7.9), (0.46, 0.52, 1.0), "go_cua", solid=True),
        # phản gỗ trải chiếu, một gối
        Block("phan_mat", (2.12, f + 0.40, -12.0), (1.70, 0.08, 1.94), "go_cua", solid=True,
              group="phan"),
        *(Block(f"phan_chan_{i}", (2.12 + a * 0.75, f + 0.18, -12.0 + b * 0.87),
                (0.10, 0.36, 0.10), "go_cua", group="phan")
          for i, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))),
        Block("phan_chieu", (2.12, f + 0.445, -12.0), (1.56, 0.01, 1.84), "chieu", group="phan"),
        Block("phan_goi", (1.75, f + 0.495, -12.68), (0.52, 0.09, 0.30), "goi", group="phan"),
        # tủ áo hai cánh
        Block("tu_ao_than", (-1.7, f + 0.95, back + 0.27), (1.20, 1.90, 0.52), "go_cua", solid=True,
              group="tu_ao"),
        *(Block(f"tu_ao_canh_{k}", (-1.7 + a * 0.293, f + 1.0, back + 0.54), (0.565, 1.66, 0.02),
                "go_cua", group="tu_ao") for k, a in enumerate((-1, 1))),
        *(Block(f"tu_ao_num_{k}", (-1.7 + a * 0.06, f + 1.0, back + 0.562), (0.026, 0.026, 0.026),
                "num_cua", "ball", see=10, group="tu_ao") for k, a in enumerate((-1, 1))),
        # đèn thả trên mâm cơm
        Block("den_an_day", (TABLE[0], (CEILING_2 + f + 2.13) / 2, TABLE[2]),
              (0.010, CEILING_2 - f - 2.13, 0.010), "day_dien", "rod", group="den_an"),
        Block("den_an_chao", (TABLE[0], f + 2.07, TABLE[2]), (0.36, 0.12, 0.36), "chao_den",
              "shade", group="den_an"),
        Block("den_an_bong", (TABLE[0], f + 2.03, TABLE[2]), (0.062, 0.075, 0.062), "bong_den_am",
              "ball", group="den_an"),
    ]
    # Bên ghế phủ khăn: vỉ thuốc còn đủ viên. Bên cụ Tư: vỉ đã bóc hết, chỉ còn miếng nhôm.
    top = f + 0.740
    for name, dx, dz, full in (("thuoc_day", 0.312, -0.13, True), ("thuoc_het", -0.312, 0.13, False)):
        cx, cz = TABLE[0] + dx, TABLE[2] + dz
        made.append(Block(f"{name}_vi", (cx, top + 0.0015, cz), (0.052, 0.003, 0.105), "vi_nhom",
                          dynamic=True, see=5, group=name))
        if full:
            made += [Block(f"{name}_{i}{j}", (cx - 0.012 + 0.024 * i, top + 0.005, cz - 0.040 + 0.020 * j),
                           (0.013, 0.007, 0.013), "vien_thuoc", "ball", dynamic=True, see=5,
                           group=name) for i in range(2) for j in range(5)]
    return made


def door_glow(name, side, along):
    """Nhà còn thức: khe sáng dưới chân cửa và vệt vàng hắt ra sàn."""
    out = turned((0, 0, 1), side)
    x, y, z = on_wall(side, along, F)
    return (Block(f"khe_{name}", (x + out[0] * 0.045, y + 0.0045, z + out[2] * 0.045),
                  (0.72, 0.006, 0.018), "khe_cua", dynamic=True, see=16, turn=side),
            Lamp(f"hat_{name}", (x + out[0] * 0.20, y + 0.10, z + out[2] * 0.20), VANG_AM,
                 0.11, 1.3, 1.0, size=0.02))


def tube(name, side, along, y, energy, hum=None, reach=6.5):
    """Đèn của một ống huỳnh quang: spot rộng, không lọt ra phòng sau tường."""
    out = turned((0, 0, 1), side)
    x, _, z = on_wall(side, along, y)
    return Lamp(name, (x + out[0] * 0.30, y - 0.06, z + out[2] * 0.30), XANH_HUYNH_QUANG, energy,
                reach, 1.2, aim=(out[0] * 0.5, -0.866, out[2] * 0.5), angle=84.0, size=0.35, hum=hum)


GLOWS = [door_glow("202", WEST, 2.0), door_glow("205", SOUTH, -4.0)]


def bulb(name, at, color, energy, reach, fade=1.0, away=(0, -0.14, 0)):
    """Bóng tròn trần: khối phát sáng, và đèn đặt lệch ra khoảng trống cạnh nó."""
    return (Block(f"bong_{name}", at, (0.06, 0.08, 0.06), "bong_den_am", "ball", dynamic=True),
            Lamp(f"den_{name}", tuple(a + b for a, b in zip(at, away)), color, energy, reach, fade))


BULBS = [
    bulb("cau_thang", (11.14, 4.55, 0.0), VANG_AM, 1.0, 7.0, 1.1, (-0.16, -0.05, 0)),
    bulb("chuong_cop", (-6.42, F + 1.90, -0.95), VANG_AM, 0.7, 3.5, 1.0),
    bulb("tang5", (-6.94, 16.3, 1.0), VANG_AM, 0.9, 6.0, 1.2, (0.16, -0.05, 0)),
]


def lamps_2():
    x, y, z = TABLE
    return [
        tube("sang_bac_trai", NORTH, -4.2, F + 2.62, 2.6, -19),
        tube("sang_bac_phai", NORTH, 2.9, F + 2.62, 2.6, -20),
        tube("sang_nam", SOUTH, 2.3, F + 2.62, 2.2, -19),
        tube("sang_tang3", SOUTH, -2.6, 2 * layout.STOREY + 2.62, 1.8),
        *(lamp for _, lamp in GLOWS), *(lamp for _, lamp in BULBS),
        # chụp đèn chỉ rọi xuống bàn; phần hắt ra phòng rất yếu, để các góc chìm vào tối
        Lamp("den_an", (x, y + 1.90, z), VANG_AM, 2.4, 5.0, 1.0, aim=(0, -1, 0), angle=62.0, size=0.08),
        Lamp("den_an_hat", (x, y + 1.80, z), VANG_AM, 0.30, 6.0, 1.0, size=0.2),
        Lamp("nen_di_anh", (-APARTMENT_X + 0.75, F + 1.75, -9.7), VANG_AM, 0.30, 2.2, 1.0),
        Lamp("do_203", (-APARTMENT_X + 0.62, F + 0.62, -10.0), DO_BAN_THO, 0.55, 3.2, 1.0),
        Lamp("do_goc", (6.36, F + 0.62, HALL_Z - 0.62), DO_BAN_THO, 0.60, 3.6, 1.0),
        Lamp("do_tang4", (3.0, 3 * layout.STOREY + 0.9, -HALL_Z + 0.6), DO_BAN_THO, 0.6, 4.5, 1.0),
    ]


# --- Sân --------------------------------------------------------------------------------

YARD_BULBS = [
    bulb("cong", (1.75, 2.72, HALL_Z - 0.08), VANG_AM, 2.2, 9.5, 1.2, (0, -0.08, -0.18)),
    bulb("goc_san", (-6.92, 2.62, -4.6), VANG_AM, 1.2, 7.0, 1.1, (0.18, -0.08, 0)),
]
DESK = (-3.4, 0.0, 4.72)            # ngoài cảnh khu, chỉ để đặt ghế và đèn cho khớp


def yard():
    x, y, z = DESK
    return [
        Prop("ghe_truc", "ghe_go", (x + 0.05, y, z + 0.66), 176, solid=whole("ghe_go")),
        Prop("chau_cong", "chau_cay", (1.66, 0, HALL_Z - 0.26), 0, see=25, detail=0.5,
             solid=(((-0.17, 0.17), (0, 0.6), (-0.17, 0.17)),)),
        Prop("ghe_san", "ghe_nhua", (-1.9, 0, HALL_Z - 0.28), 20, True, 20,
             solid=whole("ghe_nhua")),
    ]


def yard_lamps():
    x, y, z = DESK
    # chụp đèn úp xuống mặt bàn: đèn thật nằm dưới bóng, ngoài chụp
    return [*(lamp for _, lamp in YARD_BULBS),
            Lamp("den_ban", (x - 0.27, 0.96, z + 0.10), VANG_AM, 0.42, 4.5, 1.0, size=0.04)]


@dataclass
class Dressing:
    root: str
    props: list
    blocks: list
    lamps: list


def build():
    """{khu: Dressing}"""
    return {
        "tang2": Dressing("DoTang2", doors_2() + corridor() + home_203(),
                          joinery_203() + [b for b, _ in GLOWS + BULBS], lamps_2()),
        "san": Dressing("DoSan", yard(), [b for b, _ in YARD_BULBS], yard_lamps()),
    }


# --- Ghi .tscn --------------------------------------------------------------------------

def place_line(at, turn=0.0, size=(1, 1, 1)):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    values = (c * size[0], 0, s * size[2], 0, size[1], 0, -s * size[0], 0, c * size[2], *at)
    return f"transform = Transform3D({', '.join(map(number, values))})"


def aim_line(at, aim):
    """-Z của node chỉ theo `aim`."""
    length = math.sqrt(sum(v * v for v in aim))
    back = tuple(-v / length for v in aim)
    flat = math.hypot(back[0], back[2])
    right = (back[2] / flat, 0.0, -back[0] / flat) if flat > 1e-6 else (1.0, 0.0, 0.0)
    up = (back[1] * right[2] - back[2] * right[1], back[2] * right[0] - back[0] * right[2],
          back[0] * right[1] - back[1] * right[0])
    rows = [v for k in range(3) for v in (right[k], up[k], back[k])]
    return f"transform = Transform3D({', '.join(map(number, (*rows, *at)))})"


def rgb(text):
    return ", ".join(number(int(text[i:i + 2], 16) / 255) for i in (0, 2, 4))


def shadow_size(model):
    low, high = glb_info.bounds(model)
    return tuple(1.3 * (high[k] - low[k]) + 0.05 for k in (0, 2))


SHADOW_LIFT = 0.004                 # cao hơn sàn chừng này để không nhấp nháy


def material_text(ident, paint):
    colour, rough, metal, glow, power = paint
    lines = [f'[sub_resource type="StandardMaterial3D" id="{ident}"]',
             f"albedo_color = Color({rgb(colour)}, 1)", f"metallic = {number(metal)}",
             f"roughness = {number(rough)}"]
    if ident == "son_chao_den":
        lines.append("cull_mode = 2")
    if glow:
        lines += ["emission_enabled = true", f"emission = Color({rgb(glow)}, 1)",
                  f"emission_energy_multiplier = {number(power)}"]
    return "\n".join(lines)


def mesh_lines(block, material):
    x, y, z = block.size
    kind, lines = {
        "box": ("BoxMesh", [f"size = {vector(block.size)}"]),
        "ball": ("SphereMesh", [f"radius = {number(x / 2)}", f"height = {number(y)}",
                                "radial_segments = 12", "rings = 6"]),
        "rod": ("CylinderMesh", [f"top_radius = {number(x / 2)}", f"bottom_radius = {number(x / 2)}",
                                 f"height = {number(y)}", "radial_segments = 6", "rings = 1"]),
        "shade": ("CylinderMesh", [f"top_radius = {number(x * 0.12)}",
                                   f"bottom_radius = {number(x / 2)}", f"height = {number(y)}",
                                   "radial_segments = 32", "rings = 1", "cap_top = false",
                                   "cap_bottom = false"]),
    }[block.shape]
    return kind, [f"material = {material}", *lines]


def render(area):
    ext, sub, nodes, editable, shapes = {}, {}, [], [], []

    def outside(kind, path):
        return f'ExtResource("{ext.setdefault((kind, path), f"r{len(ext) + 1}")}")'

    def inside(ident, text):
        sub.setdefault(ident, text)
        return f'SubResource("{ident}")'

    def solid(name, low, high, feel):
        shape = inside(f"khoi_{name}", "\n".join([
            f'[sub_resource type="BoxShape3D" id="khoi_{name}"]',
            f"size = {vector(tuple(b - a for a, b in zip(low, high)))}"]))
        middle = tuple((a + b) / 2 for a, b in zip(low, high))
        shapes.append(node(name, "CollisionShape3D", "than", place_line(middle), f"shape = {shape}",
                           f'metadata/vat_lieu = "{feel}"'))

    for prop in area.props:
        model = outside("PackedScene", f"res://assets/models/{prop.model}.glb")
        nodes.append(f'[node name="{prop.name}" parent="." instance={model}]\n'
                     + place_line(prop.at, prop.turn))
        for child, part in glb_info.parts(prop.model).items():
            mode = gi_mode(part, prop.dynamic)
            lines = [f"gi_mode = {mode}"]
            if mode == NO_GI:
                lines.append("cast_shadow = 0")
            elif prop.detail != 1 and mode == STATIC:
                lines.append(f"gi_lightmap_texel_scale = {number(prop.detail)}")
            if prop.see:
                lines += [f"visibility_range_end = {number(prop.see)}",
                          "visibility_range_end_margin = 1.0"]
            for surface, colour in prop.paint.get(child, {}).items():
                ident = f"son_{colour}"
                lines.append(f"surface_material_override/{surface} = " + inside(
                    ident, material_text(ident, (colour, 0.65, 0.0, None, 0))))
            nodes.append("\n".join([f'[node name="{child}" parent="{prop.name}"]', *lines]))
        editable.append(f'[editable path="{prop.name}"]')
        if prop.dynamic:
            wide, deep = shadow_size(prop.model)
            quad = inside("mat_phang", '[sub_resource type="PlaneMesh" id="mat_phang"]\nmaterial = '
                          + outside("Material", MATERIAL_PATH.format("bong_gia"))
                          + "\nsize = Vector2(1, 1)")
            low, high = prop_bounds(prop)           # có món gốc không nằm giữa
            middle = ((low[0] + high[0]) / 2, prop.at[1] + SHADOW_LIFT, (low[2] + high[2]) / 2)
            nodes.append(node(f"bong_{prop.name}", "MeshInstance3D", ".",
                              place_line(middle, prop.turn, (wide, 1, deep)),
                              "cast_shadow = 0", "gi_mode = 0", f"mesh = {quad}",
                              *([f"visibility_range_end = {number(prop.see)}"] if prop.see else [])))
        for k, (low, high) in enumerate(solids(prop)):
            solid(prop.name + (f"_{k + 1}" if k else ""), low, high, prop.feel)

    for block in area.blocks:
        glow = block.material in PAINTS and PAINTS[block.material][3]
        if block.material in PAINTS:
            ident = f"son_{block.material}"
            material = inside(ident, material_text(ident, PAINTS[block.material]))
        else:
            material = outside("Material", MATERIAL_PATH.format(block.material))
        unbaked = block.dynamic or glow or block.shape != "box"
        kind, lines = mesh_lines(block, material)
        size = [number(v).replace(".", "p") for v in block.size]    # id không được có "."
        ident = "luoi_" + "_".join([block.material, block.shape, *size])
        mesh = inside(ident, "\n".join([f'[sub_resource type="{kind}" id="{ident}"]',
                                        *([] if unbaked else ["add_uv2 = true"]), *lines]))
        extra = [f"gi_mode = {NO_GI if glow else DYNAMIC if unbaked else STATIC}"]
        if glow or block.shape == "shade":
            extra.append("cast_shadow = 0")
        if block.see:
            extra.append(f"visibility_range_end = {number(block.see)}")
        nodes.append(node(block.name, "MeshInstance3D", ".", place_line(block.at, block.turn),
                          *extra, f"mesh = {mesh}"))
        if block.solid:
            solid(block.name, *block_bounds(block), "go_cua")

    for lamp in area.lamps:
        kind = "SpotLight3D" if lamp.aim else "OmniLight3D"
        word = "spot" if lamp.aim else "omni"
        nodes.append(node(lamp.name, kind, ".",
                          aim_line(lamp.at, lamp.aim) if lamp.aim else place_line(lamp.at),
                          f"light_color = Color({', '.join(map(number, lamp.color))}, 1)",
                          f"light_energy = {number(lamp.energy)}", f"light_size = {number(lamp.size)}",
                          "light_bake_mode = 1", f"{word}_range = {number(lamp.reach)}",
                          f"{word}_attenuation = {number(lamp.fade)}",
                          *([f"spot_angle = {number(lamp.angle)}"] if lamp.aim else [])))
        if lamp.hum is not None:
            nodes.append(node("U", "AudioStreamPlayer3D", lamp.name,
                              "stream = " + outside("AudioStream", "res://assets/audio/den_u_lap.wav"),
                              f"volume_db = {number(lamp.hum)}", "unit_size = 2.0",
                              "autoplay = true", "max_distance = 9.0"))
    if shapes:
        nodes += [node("than", "StaticBody3D", ".", "collision_mask = 0"), *shapes]
    head = [f'[ext_resource type="{kind}" path="{path}" id="{ident}"]'
            for (kind, path), ident in ext.items()]
    return "\n\n".join(["[gd_scene format=3]", "\n".join(head), *sub.values(),
                        node(area.root, "Node3D"), *nodes, "\n".join(editable)]) + "\n"

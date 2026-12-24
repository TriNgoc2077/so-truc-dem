"""Bày đồ và đèn bake cho từng khu, ghi ra scenes/generated/do_<khu>.tscn.

Ở đây chỉ có thứ đứng yên và không có luật chơi. Sai lệch, bàn trực, và đèn hay
quạt có script nằm trong scenes/areas/*.tscn. Tầng 3 đến 5 ở upper.py.
"""
from . import upper
from .dress_tscn import render  # noqa: F401  (build.py và test lấy từ đây)
from .layout import APARTMENT_X, APARTMENT_Z, FLOOR_2, FLOOR_3, HALL_X, HALL_Z, SLAB, WALL
from .pieces import (DO_BAN_THO, EAST, NORTH, SOUTH, VANG_AM, WEST, Block, Dressing, Lamp, Prop,
                     block_bounds, bulb, door_glow, door_props, on_wall, prop_bounds, tube, turned,
                     whole)

CEILING_2 = FLOOR_3 - SLAB


# --- Tầng 2 -----------------------------------------------------------------------------

F = FLOOR_2
NAU = {"than": {0: "5a3d28", 1: "6b4630"}}
XANH = {"than": {0: "2f5562", 1: "3c6a78"}}
TABLE = (0.9, F, -9.4)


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


GLOWS = [door_glow("202", WEST, 2.0, F), door_glow("205", SOUTH, -4.0, F)]


BULBS = [
    bulb("cau_thang", (11.14, 4.55, 0.0), VANG_AM, 1.0, 7.0, 1.1, (-0.16, -0.05, 0)),
    bulb("chuong_cop", (-6.42, F + 1.90, -0.95), VANG_AM, 0.7, 3.5, 1.0),
]


def lamps_2():
    x, y, z = TABLE
    return [
        tube("sang_bac_trai", NORTH, -4.2, F + 2.62, 2.6, -19),
        tube("sang_bac_phai", NORTH, 2.9, F + 2.62, 2.6, -20),
        tube("sang_nam", SOUTH, 2.3, F + 2.62, 2.2, -19),
        *(lamp for _, lamp in GLOWS), *(lamp for _, lamp in BULBS),
        # chụp đèn chỉ rọi xuống bàn; phần hắt ra phòng rất yếu, để các góc chìm vào tối
        Lamp("den_an", (x, y + 1.90, z), VANG_AM, 2.4, 5.0, 1.0, aim=(0, -1, 0), angle=62.0, size=0.08),
        Lamp("den_an_hat", (x, y + 1.80, z), VANG_AM, 0.30, 6.0, 1.0, size=0.2),
        Lamp("nen_di_anh", (-APARTMENT_X + 0.75, F + 1.75, -9.7), VANG_AM, 0.30, 2.2, 1.0),
        Lamp("do_203", (-APARTMENT_X + 0.62, F + 0.62, -10.0), DO_BAN_THO, 0.55, 3.2, 1.0),
        Lamp("do_goc", (6.36, F + 0.62, HALL_Z - 0.62), DO_BAN_THO, 0.60, 3.6, 1.0),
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


def build():
    """{khu: Dressing}"""
    return {
        "san": Dressing("DoSan", yard(), [b for b, _ in YARD_BULBS], yard_lamps()),
        "tang2": Dressing("DoTang2", door_props(2) + corridor() + home_203(),
                          joinery_203() + [b for b, _ in GLOWS + BULBS], lamps_2()),
        **upper.build(),
    }

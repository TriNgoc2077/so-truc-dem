"""Đồ và đèn của mặt trệt: hành lang, phòng bảo vệ, nhà xe.

Phòng bảo vệ là chỗ ấm duy nhất: đèn ngoài hành lang đều xanh lạnh. Khu của từng món theo
data/anomalies.json: bảng tin và ghế trực thuộc "san", bảng nút thang máy thuộc "tret".

CHỪA RA cho các sai lệch và kết thúc, đừng bày ở đây:
- `ghe_truc`: bong_nguoi_ban_truc (đêm 5) ngồi ở đó.
- Trần trên ô xe số 7 (xe_tren_tran); khoảng tường MAIL_GAP cạnh dãy hộp thư.
- Góc đông nam của sân, TREE_AWAY: cây bàng và cả bồn sang đó ở sai lệch cay_bang_doi_cho (đêm 5).
"""
from ..propgen import street, yard as yard_models
from . import flatten
from .layout import (FRONT_X, GARAGE_HIGH, GARAGE_X, GUARD_DOOR, GUARD_HIGH, GUARD_WINDOW,
                     GUARD_WINDOW_Y, GUARD_X, GUARD_Z, HALL_X, HALL_Z, LINING, WALL)
from .pieces import (EAST, NORTH, SOUTH, VANG_AM, WEST, Block, Dressing, Lamp, Note, Prop, bulb, door_props,
                     door_signs, on_wall, tube, whole)

LANH = (0.62, 1.0, 0.80)                    # ống huỳnh quang cũ, ngả xanh
PHO = (1.0, 0.62, 0.30)                     # đèn đường natri lọt qua lỗ thông gió
POT = (((-0.17, 0.17), (0, 0.6), (-0.17, 0.17)),)
NAU = {"than": {0: "5a3d28", 1: "6b4630"}}
HONG = {"than": {0: "9a5560", 1: "b0707a"}}
CHET = {"ong_sang": {0: "8f918a"}}
TUBE_HIGH = 2.62


def desk():
    """Chỗ bàn trực, khai một lần duy nhất: node BanTruc trong scenes/areas/san.tscn."""
    parts, strings, resources = flatten.read(flatten.ROOT / "scenes" / "areas" / "san.tscn")
    (own,) = (p for p in parts if p.kind == "node" and p.attrs["name"] == "BanTruc")
    text = flatten.body(own, strings, resources)["transform"]
    return tuple(float(v) for v in text.partition("(")[2].rstrip(")").split(",")[9:])


DESK = desk()

# --- Phòng bảo vệ (khu san) -------------------------------------------------------------

CABINET = (6.40, 0.375, 6.52)


def guard_props():
    x, y, z = DESK
    middle = sum(GUARD_DOOR) / 2
    back = HALL_Z + WALL + 0.015
    return [
        Prop("khung_truc", "khung_cua", (middle, 0, back), 180,
             solid=(((-0.45, -0.405), (0, 2.1), (0, 0.23)), ((0.405, 0.45), (0, 2.1), (0, 0.23)),
                    ((-0.405, 0.405), (1.785, 2.1), (0, 0.23)))),
        Prop("canh_truc", "canh_cua", (middle - 0.385, 0, HALL_Z + 0.262), 260, solid=whole("canh_cua")),
        # sai lệch bong_nguoi_ban_truc sẽ ngồi ở đây; ghế quay mặt ra cửa kính
        Prop("ghe_truc", "ghe_go", (x + 0.02, y, z + 0.68), 176, True, solid=whole("ghe_go")),
        Prop("lich_treo", "lich_treo", (GUARD_X[1], 1.32, 6.98), EAST, detail=0.5),
        Prop("bang_chia_khoa", "bang_chia_khoa", (4.75, 1.30, GUARD_Z[1]), SOUTH, detail=0.5),
        Prop("dep_truc", "dep", (3.10, 0, 7.42), 78, True, paint=NAU),
        Prop("tham_truc", "tham_chan", (middle, 0, 5.66), 181, True),
        Prop("ghe_khach", "ghe_nhua", (3.02, 0, 8.92), 40, True, solid=whole("ghe_nhua")),
        # né sang trái ghế trực: khoảng sau lưng ghế để trống cho bóng người của đêm 5
        Prop("ke_truc", "ke_truc", (4.10, 0, GUARD_Z[1] - 0.01), SOUTH, detail=0.5, solid=whole("ke_truc")),
    ]


def guard_blocks():
    (x0, x1), (y0, y1), z = GUARD_WINDOW, GUARD_WINDOW_Y, HALL_Z + WALL / 2
    cx, cy, cz = CABINET
    cot_x, cot_z = GUARD_X[1] - 0.37, 8.16
    made = [Block("tu_quat", CABINET, (0.52, 0.75, 0.50), "go_cua", solid=True)]
    # khung cửa kính; tấm kính là node KinhPhong viết tay trong san.tscn
    for name, wide, across in (("trai", x0, 0.05), ("phai", x1, 0.05), ("giua", (x0 + x1) / 2, 0.04)):
        edge = {"trai": 0.025, "phai": -0.025, "giua": 0}[name]
        made.append(Block(f"kinh_doc_{name}", (wide + edge, (y0 + y1) / 2, z), (across, y1 - y0, 0.07),
                          "go_cua", group="khung_kinh"))
    made += [Block(f"kinh_ngang_{name}", ((x0 + x1) / 2, y, z), (x1 - x0 - 0.1, 0.05, 0.068), "go_cua",
                   group="khung_kinh") for name, y in (("duoi", y0 + 0.025), ("tren", y1 - 0.025))]
    # giường xếp gỗ trải chiếu
    made += [Block("giuong_mat", (cot_x, 0.36, cot_z), (0.72, 0.05, 1.96), "go_cua", solid=True,
                   group="giuong_xep"),
             Block("giuong_chieu", (cot_x, 0.390, cot_z), (0.66, 0.01, 1.88), "chieu", group="giuong_xep"),
             Block("giuong_goi", (cot_x, 0.435, cot_z + 0.74), (0.46, 0.08, 0.28), "goi", group="giuong_xep"),
             Block("giuong_men", (cot_x, 0.425, cot_z - 0.72), (0.50, 0.06, 0.34), "vai_lam",
                   group="giuong_xep")]
    made += [Block(f"giuong_chan_{k}", (cot_x + a * 0.31, 0.1675, cot_z + b * 0.90), (0.05, 0.335, 0.05),
                   "go_cua", group="giuong_xep")
             for k, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1)))]
    made.append(Block("bang_ten_bao_ve", (sum(GUARD_DOOR) / 2, 2.32, HALL_Z - 0.010), (0.70, 0.20, 0.02),
                      "bien_so"))
    return made


# Đèn nằm giữa phòng, thấp hơn trần: rọi ấm cả phòng và hắt qua kính ra hành lang nam.
GUARD_BULB = bulb("phong_truc", (4.35, GUARD_HIGH - 0.10, 7.72), VANG_AM, 1.6, 7.5, 1.0, (0, -0.16, 0))
GATE_BULB = bulb("cong", (1.95, 2.72, HALL_Z - 0.08), VANG_AM, 1.0, 6.0, 1.2, (0, -0.08, -0.18))


# --- Sân: miếu và cây bàng --------------------------------------------------------------

SHRINE = (-2.55, 0, -3.30)              # mặt quay vào sân
TREE = (-4.45, 0, -3.38), 0             # (gốc cây, góc quay): góc tây bắc
TREE_AWAY = (4.45, 0, 3.38), 180        # góc đông nam, tán vẫn ngả vào sân; test_dressing.py soát cả hai chỗ
BED = yard_models.BED


def yard_things():
    return [
        # chỗ hai cây nến không có khối chắn, để tia chụp ảnh tới được ngọn lửa (sai lệch mieu_lua_xanh trong san.tscn)
        Prop("mieu", "mieu", SHRINE, 0, feel="xi_mang", under=("cay_bang",),
             solid=(((-0.32, 0.32), (0, 0.90), (-0.26, 0.30)), ((-0.28, 0.28), (0.90, 1.42), (-0.24, -0.10)),
                    ((-0.43, 0.43), (1.44, 1.66), (-0.32, 0.33)))),
        Prop("cay_bang", "cay_bang", *TREE, True, feel="xi_mang", apart=True, under=("mieu",),
             solid=(((-BED, BED), (0, 0.34), (-BED, BED)), ((-0.18, 0.24), (0.34, 2.2), (-0.20, 0.24))))]


def yard_corners():
    """Góc tây nam: chỗ giặt. Góc đông bắc: chậu cảnh thấp. Nửa bắc sân: nắp cống. Góc đông nam để trống cho cây."""
    return [
        # khối chắn của thau cao hơn thau: thấp đúng bằng thau thì người chơi bước lên miệng thau được
        Prop("cho_giat", "cho_giat", (-4.92, 0, 3.24), WEST, detail=0.5, feel="xi_mang",
             solid=(((-0.52, -0.38), (0, 0.70), (0, 0.14)), ((-0.58, -0.18), (0, 0.32), (0.24, 0.64)),
                    ((0.10, 0.32), (0, 0.25), (0.48, 0.70)))),
        Prop("chau_hoa_giay", "chau_hoa_giay", (4.27, 0, -3.94), NORTH, detail=0.5, feel="xi_mang",
             solid=(((-0.59, -0.29), (0, 0.70), (0.08, 0.38)), ((-0.04, 0.20), (0, 0.55), (0.15, 0.39)),
                    ((0.38, 0.58), (0, 0.45), (0.11, 0.31)))),
        Prop("cong_thoat_nuoc", "cong_thoat_nuoc", (0.95, 0, -2.30), detail=0.5)]


def yard():
    x, _, z = DESK
    return Dressing(
        "DoSan",
        [*guard_props(), *yard_things(), *yard_corners(),
         Prop("bang_tin", "bang_tin", on_wall(SOUTH, -2.35, 1.10), SOUTH, detail=0.5),
         Prop("chau_cong", "chau_cay", (1.66, 0, HALL_Z - 0.26), 0, detail=0.5, solid=POT),
         Prop("ghe_san", "ghe_nhua", (-1.56, 0, HALL_Z - 0.28), 20, True, solid=whole("ghe_nhua"))],
        [*guard_blocks(), GUARD_BULB[0], GATE_BULB[0]],
        # chụp đèn úp xuống mặt bàn: đèn thật nằm dưới bóng, ngoài chụp
        [GUARD_BULB[1], GATE_BULB[1], Lamp("den_ban", (x - 0.27, 0.96, z + 0.10), VANG_AM, 0.42, 4.5, 1.0,
                                           size=0.04)],
        notes=[Note("chu_bao_ve", "BẢO VỆ", (sum(GUARD_DOOR) / 2, 2.32, HALL_Z - 0.0225), SOUTH, 0.115)])


# --- Hành lang trệt ---------------------------------------------------------------------

MAILBOX = (-4.6, 0.78, -HALL_Z)
NAMES = {"101": "Ô. Sáu", "102": "Bà Tám", "104": "Thầy Lễ", "106": "Dì Ba", "202": "Cô Lan", "203": "Cụ Tư",
         "206": "Ô. Phúc", "207": "Bà Chín", "303": "Cô Hạnh", "304": "Ô. Thìn", "305": "Chị Mận",
         "307": "Cậu Út", "403": "Nhà bé Na", "502": "Bà Hai", "503": "Chú Bảy"}


def mail_spot(row, column):
    """Tâm mặt hộp thư, mọi hộp cùng cỡ."""
    x, y, z = MAILBOX
    return (x + street.BOX_WIDE * (column + 0.5 - 3.5), y + street.BOX_HIGH * (4.5 - row), z)


MAIL_GAP = mail_spot(0, 6)              # nơi hiện ra hộp thư "Bảo vệ ca đêm" ở kết thúc Ở lại


def mail_names():
    made = []
    for j, row in enumerate(street.MAIL):
        for i, number in enumerate(row):
            if number in NAMES:
                x, y, z = mail_spot(j, i)
                made.append(Note(f"ten_{number}", NAMES[number], (x, y - 0.016, z + 0.1590), NORTH, 0.021,
                                 "26262b", 5.0))
    return made


def hall():
    crate = lambda name, x, y, z, turn, size=(0.44, 0.27, 0.32), kind="bia_thung": Block(
        name, (x, y + size[1] / 2, z), size, kind, solid=False, turn=turn, group="thung_tap_hoa", dynamic=True)
    return Dressing(
        "DoTret",
        [*door_props(1),
         Prop("cua_cuon", "cua_cuon", on_wall(SOUTH, -4.7, 0), SOUTH, detail=0.5, solid=whole("cua_cuon")),
         Prop("hop_thu", "hop_thu", MAILBOX, NORTH, detail=0.5,
              solid=(((-0.917, 0.917), (0, street.BOX_HIGH * 5), (0, 0.16)),)),
         Prop("cua_thang_may", "cua_thang_may", on_wall(NORTH, 1.6, 0), NORTH, detail=0.6,
              solid=whole("cua_thang_may")),
         Prop("bang_nut", "bang_nut", on_wall(NORTH, 2.56, 1.05), NORTH, True, shadow=False),
         # đồ sinh hoạt
         Prop("tham_103", "tham_chan", (-1.70, 0, -5.72), 2, True),
         Prop("dep_104", "dep", (5.02, 0, -5.64), 205, True, paint=HONG),
         Prop("dep_101", "dep", (-6.62, 0, 3.52), -86, True, paint=NAU),
         Prop("chau_101", "chau_cay", (-6.70, 0, 2.62), 60, True, solid=POT),
         Prop("chau_102", "chau_cay", (-6.70, 0, -2.62), 10, solid=POT, detail=0.5),
         Prop("chau_104", "chau_cay", (6.70, 0, -5.70), 200, True, solid=POT),
         Prop("ghe_106", "ghe_nhua", (6.62, 0, 2.90), 80, True, solid=whole("ghe_nhua")),
         Prop("ghe_tap_hoa", "ghe_nhua", (-6.62, 0, 5.62), 30, True, solid=whole("ghe_nhua")),
         Prop("do_tap_hoa", "do_tap_hoa", (-4.85, 0, 5.69), SOUTH, detail=0.5,
              solid=(((-0.71, -0.27), (0, 0.75), (0, 0.33)), ((-0.23, 0.34), (0, 0.46), (0.02, 0.31)))),
         Prop("bang_gia", "bang_gia", (-3.73, 0, 5.935), SOUTH, detail=0.5, solid=whole("bang_gia"),
              under=("cua_cuon",)),
         Prop("goc_thu", "goc_thu", (-5.99, 0, -HALL_Z + 0.02), NORTH, detail=0.5,
              solid=(((-0.38, -0.01), (0, 0.26), (0.02, 0.31)), ((0.03, 0.31), (0, 0.15), (0.04, 0.25)),
                     ((0.33, 0.38), (0, 0.84), (0, 0.22)))),
         Prop("dong_ho_dien", "dong_ho_dien", on_wall(NORTH, -0.25, 1.30), NORTH, detail=0.5),
         Prop("choi_xo", "choi_xo", (HALL_X - 0.002, 0, 5.15), EAST, detail=0.5, solid=whole("choi_xo")),
         Prop("ghe_thang_may", "ghe_nhua", (3.25, 0, -5.74), 12, True, solid=whole("ghe_nhua")),
         Prop("ong_tret_bac", "den_ong", on_wall(NORTH, -2.9, TUBE_HIGH), NORTH, detail=0.5),
         Prop("ong_tret_dong", "den_ong", on_wall(NORTH, 4.1, TUBE_HIGH), NORTH, detail=0.5, paint=CHET),
         Prop("ong_tret_tay", "den_ong", on_wall(WEST, 2.2, TUBE_HIGH), WEST, detail=0.5)],
        [crate("thung_1", -3.12, 0, 5.72, 4), crate("thung_2", -3.10, 0.27, 5.74, -7),
         crate("thung_3", -3.13, 0.54, 5.73, 10, (0.36, 0.20, 0.28))],
        [tube("sang_tret_bac", NORTH, -2.9, TUBE_HIGH, 2.6, -21, color=LANH),
         tube("sang_tret_tay", WEST, 2.2, TUBE_HIGH, 1.5, -22, color=LANH),
         Lamp("hat_hop_thu", (-4.6, 2.3, -4.7), LANH, 0.45, 3.6, 1.0, size=0.3),       # để đọc được tên
         # ánh ống đèn bắc loang tới cửa thang máy: đủ thấy mặt bảng nút ở mọi mức lấn, vẫn là khúc tối của dãy bắc
         Lamp("hat_thang_may", (1.9, 2.35, -4.6), LANH, 0.16, 3.2, 1.0, size=0.3),
         Lamp("hat_thang", (6.0, 2.45, -4.6), LANH, 0.35, 5.0, 1.0, size=0.3)],
        door_signs(1),
        [Note("chu_tap_hoa", "TẠP HÓA CÔ BA", (-4.7, 2.64, HALL_Z - 0.0585), SOUTH, 0.26, "f0e6c4"),
         *mail_names()])


# --- Nhà xe -----------------------------------------------------------------------------

SLOT_7 = 7
BIKES = {                               # ô -> (độ lệch góc, màu thân xe), màu None là phủ bạt
    1: (3, "1f3f6e"), 2: (-4, "7d1a1c"), 4: (2, None), 5: (-3, "2d2e31"), 6: (4, "245a3c"), 7: (2, None),
    9: (-5, "7d1a1c"), 10: (-3, "3a3b40"), 11: (4, None), 13: (2, "1f3f6e"), 14: (-2, "8a8578"),
    16: (5, "7d1a1c")}
BAT = {4: "6b6a58", 11: "7a4a35"}       # bạt màu khác; ô 7 giữ màu xanh gốc


def bike(number):
    turn, colour = BIKES[number]
    x, side = street.slot(number)
    covered = colour is None
    paint = {"than": {0: colour or BAT[number]}} if colour or number in BAT else {}
    # 11 ô còn lại cũng không bake: xe số 7 không khác gì chúng
    return Prop(f"xe_so_{number}", "xe_may_phu_bat" if covered else "xe_may",
                (x, 0, side * (4.86 if covered else 4.93)), turn + (180 if side > 0 else 0), True,
                solid=(((-0.42, 0.42), (0, 1.0), (-1.08, 0.98)),) if covered
                else (((-0.32, 0.32), (0, 1.1), (-0.98, 0.88)),),
                feel="sat_son", paint=paint, apart=number == SLOT_7)


def vents():
    """Ba ô thông gió sát trần tường tây, ánh đèn đường hắt vào."""
    blocks, lamps = [], []
    for k, z in enumerate((-3.6, 0.0, 3.6)):
        x, y = GARAGE_X, GARAGE_HIGH - 0.42
        blocks.append(Block(f"thong_gio_{k}", (x + 0.004, y, z), (0.008, 0.26, 0.90), "den_duong",
                            dynamic=True, group=f"o_thong_gio_{k}"))
        blocks += [Block(f"thong_gio_{k}_song_{n}", (x + 0.028, y, z - 0.36 + 0.12 * n), (0.03, 0.30, 0.03),
                         "sat_son", group=f"o_thong_gio_{k}") for n in range(7)]
        lamps.append(Lamp(f"pho_{k}", (x + 0.30, y, z), PHO, 0.55, 6.5, 1.0, aim=(0.86, -0.5, 0), angle=70.0,
                          size=0.25))
    return blocks, lamps


def garage():
    blocks, lamps = vents()
    box = lambda name, at, size, turn=0.0, kind="bia_thung", solid=True: Block(
        name, (at[0], at[1] + size[1] / 2, at[2]), size, kind, solid=solid, turn=turn, group="dong_do_cu")
    return Dressing(
        "DoNhaXe",
        [*(bike(n) for n in BIKES),
         Prop("vach_xe", "vach_xe", (street.SLOTS_MIDDLE, 0.002, 0)),
         Prop("lop_xe", "lop_xe", (-14.95, 0, 5.42), 20, solid=whole("lop_xe"), feel="sat_son"),
         Prop("ghe_nha_xe", "ghe_nhua", (-7.92, 0, 2.55), 70, True, solid=whole("ghe_nhua")),
         Prop("ban_giu_xe", "ban_giu_xe", (-HALL_X - WALL - LINING - 0.005, 0, 1.66), EAST, detail=0.5,
              solid=whole("ban_giu_xe")),
         Prop("ke_do_nghe", "ke_do_nghe", (GARAGE_X + 0.005, 0, 1.62), WEST, detail=0.5, solid=whole("ke_do_nghe"),
              feel="sat_son"),
         Prop("xe_dap", "xe_dap", (street.slot(12)[0], 0, 4.93), 175, detail=0.5, solid=(((-0.28, 0.28), (0, 1.0), (-0.87, 0.87)),),
              feel="sat_son"),
         # hai ô trống còn vết dầu; ô số 7 thì sạch
         Prop("vet_dau_8", "vet_dau", (street.slot(8)[0], 0.003, -4.75), 180, detail=0.5),
         Prop("vet_dau_15", "vet_dau", (street.slot(15)[0], 0.003, 4.75), 0, detail=0.5)],
        [box("do_cu_tu", (-16.55, 0, 5.55), (0.80, 1.35, 0.60), kind="go_cua"),
         box("do_cu_thung_1", (-15.70, 0, 5.62), (0.62, 0.46, 0.52)),
         box("do_cu_thung_2", (-15.72, 0.46, 5.64), (0.48, 0.34, 0.42), solid=False),
         box("do_cu_vai", (-15.74, 0.80, 5.64), (0.40, 0.07, 0.34), kind="vai_do", solid=False),
         *blocks],
        [*lamps,
         # Đèn chập chờn không bake: thiếu mấy đèn yếu này thì mỗi lần nó tắt, nhà xe đen kịt.
         Lamp("hat_loi_vao", (-7.95, 1.95, 0), LANH, 0.55, 6.0, 1.0, size=0.4),
         *(Lamp(f"hat_day_{name}", (-12.0, 2.30, z), LANH, 0.55, 7.0, 1.0, size=0.5)
           for name, z in (("bac", -2.0), ("nam", 2.0)))])


def build():
    return {"san": yard(), "tret": hall(), "nha_xe": garage()}


assert FRONT_X < 1.66 - 0.17            # chậu cây không lấn vào ô cổng

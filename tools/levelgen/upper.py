"""Đồ và đèn của tầng 3 đến 5. Càng lên cao càng vắng.

Tầng 3 còn đông người ở; tầng 4 bỏ hoang nửa phía nam; tầng 5 ngăn nắp và im. Mỗi căn x03
kể chuyện người ở bằng đồ vật (docs/noi-dung.md).

Chỗ của các sai lệch trong data/anomalies.json, đừng bày thêm gì vào đó:
- 304: cửa có node riêng `cua_304` gồm cửa, biển, bóng và va chạm; tấm thảm ở ngoài.
- 306: chậu cây `chau_306` ở POT_306 cũng có node riêng; trần ngay trên nó để trống.
- Tầng 4 (đồ của sai lệch viết tay trong scenes/areas/tang4.tscn): trần hành lang bắc; hai ghế nhỏ quanh
  CHAIRS_403 và chỗ chúng quay vào tường dưới vạch đo chiều cao; tivi trên tủ `tu_tivi_403`.
- 503 (viết tay trong scenes/areas/tang5.tscn): biển số; mâm cơm trên bàn `ban_503`.
"""
from .layout import APARTMENT_X, APARTMENT_Z, FLOOR_3, FLOOR_4, FLOOR_5, HALL_Z, SLAB, STOREY, WALL
from .pieces import (DO_BAN_THO, EAST, NORTH, SOUTH, TRANG, TRANG_NGA, VANG_AM, WEST, Block, Dressing,
                     Lamp, Note, Prop, bulb, door_glow, door_props, door_signs, elevator, on_wall, tube, turned, whole)

OWNED_SIGNS = {204, 503}            # so_phong_trung và so_503_nguoc tự mang biển của mình
POT_306 = (0.86, FLOOR_3, 5.74)
LOP_VUA = (((-0.48, 0.48), (0, 1.5), (0, 0.012)),)      # vữa vụn thấp nên bước qua được
CHAIRS_403 = (-0.6, FLOOR_4, -9.6)
TUBE_HIGH = 2.62

NAU = {"than": {0: "5a3d28", 1: "6b4630"}}
XANH = {"than": {0: "2f5562", 1: "3c6a78"}}
HONG = {"than": {0: "9a5560", 1: "b0707a"}}
CHET = {"ong_sang": {0: "8f918a"}}              # ống đèn không còn sáng
HEO = {"than": {0: "6d4a34", 2: "5b4a2a"}}      # chậu cây chết khô
GHE_XANH = {"than": {0: "2c5f8a", 1: "14304a"}}
GHE_BAC = {"than": {0: "8a6258", 1: "3a2a26"}}
XANH_TIVI = (0.62, 0.82, 1.0)
POT = (((-0.17, 0.17), (0, 0.6), (-0.17, 0.17)),)


def tube_prop(name, side, along, floor, dead=False):
    return Prop(name, "den_ong", on_wall(side, along, floor + TUBE_HIGH), side, detail=0.5,
                paint=CHET if dead else {})


# --- Phần chung của căn x03 ---------------------------------------------------------------

def doorway(room, floor, turn):
    """Khung cửa và cánh cửa mở vào trong, bản lề bên phải người đi vào."""
    return [
        Prop(f"khung_{room}", "khung_cua", (0, floor, -HALL_Z - WALL - 0.015), 0,
             solid=(((-0.45, -0.405), (0, 2.1), (0, 0.23)), ((0.405, 0.45), (0, 2.1), (0, 0.23)),
                    ((-0.405, 0.405), (1.785, 2.1), (0, 0.23)))),
        Prop(f"canh_{room}", "canh_cua", (0.385, floor, -6.262), turn, solid=whole("canh_cua"))]


def bed(room, floor, bare=False):
    """Phản gỗ ở góc trong bên phải."""
    x, z, group = 2.12, -12.0, f"phan_{room}"
    made = [Block(f"phan_mat_{room}", (x, floor + 0.40, z), (1.70, 0.08, 1.94), "go_cua", solid=True,
                  group=group),
            *(Block(f"phan_chan_{room}_{i}", (x, floor + 0.18, z + b * 0.87), (1.60, 0.36, 0.10),
                    "go_cua", group=group) for i, b in enumerate((-1, 1)))]
    if not bare:
        made += [Block(f"phan_chieu_{room}", (x, floor + 0.445, z), (1.56, 0.01, 1.84), "chieu",
                       group=group),
                 Block(f"phan_goi_{room}", (x - 0.37, floor + 0.495, z - 0.68), (0.52, 0.09, 0.30),
                       "goi", group=group)]
    return made


def wardrobe(room, floor):
    x, back, group = -1.7, APARTMENT_Z, f"tu_ao_{room}"
    return [Block(f"tu_ao_than_{room}", (x, floor + 0.95, back + 0.27), (1.20, 1.90, 0.52), "go_cua",
                  solid=True, group=group),
            *(Block(f"tu_ao_canh_{room}_{k}", (x + a * 0.293, floor + 1.0, back + 0.54),
                    (0.565, 1.66, 0.02), "go_cua", group=group) for k, a in enumerate((-1, 1)))]


def hanging(room, x, z, floor, energy, reach=6.0, high=2.05):
    """Bóng tròn trần thả dây giữa phòng."""
    ceiling = floor + STOREY - SLAB
    block, lamp = bulb(room, (x, floor + high, z), VANG_AM, energy, reach, 1.0)
    wire = floor + high + 0.04
    return [block, Block(f"day_{room}", (x, (ceiling + wire) / 2, z), (0.010, ceiling - wire, 0.010),
                         "day_dien", "rod")], lamp


def cartons(name, x, z, floor, sizes):
    """Thùng giấy xếp chồng: [(lệch x, rộng, cao, sâu)]."""
    made, high = [], floor
    for k, (dx, wide, tall, deep) in enumerate(sizes):
        made.append(Block(f"{name}_{k + 1}", (x + dx, high + tall / 2, z), (wide, tall, deep),
                          "bia_thung", solid=True, group=name))
        high += tall
    return made


# --- Tầng 3: còn đông người ở ----------------------------------------------------------------

MANNEQUIN, MANNEQUIN_TURN = (0.55, FLOOR_3, -10.3), 14
INVITES = (2.16, FLOOR_3 + 0.7805, -8.55)       # cụm thiệp trên bàn cắt, mặt chữ quay ra lối đi


def story_303():
    """Đám cưới năm 1998 không thành: lai áo ghim nửa chừng, áo chú rể cắt mà chưa ráp, thiệp đề tên
    rồi vẫn nằm trong hộp."""
    x, y, z = MANNEQUIN
    dx, _, dz = turned((-0.0057, 0, 0.2023), MANNEQUIN_TURN)     # gốc món ở giữa khung bao, không ở tâm váy
    props = [
        Prop("gau_ghim_303", "gau_ghim", (x + dx, y, z + dz), MANNEQUIN_TURN, detail=0.6, under=("ma_no_canh",)),
        Prop("ao_cat_do_303", "ao_cat_do", (2.42, y + 0.7805, -9.47), 0, detail=0.6),
        Prop("thiep_303", "thiep_cuoi", INVITES, EAST, detail=0.6),
    ]

    def note(name, text, at, high):
        spot = turned(at, EAST)
        return Note(name, text, tuple(a + b for a, b in zip(INVITES, spot)), EAST, high, "3a2320", 6.0)
    return props, [
        note("chu_thiep", "Lễ vu quy\\nNgọc Hạnh\\n&\\nVăn Toàn\\n12.12.1998", (0.194, 0.107, 0.1172), 0.0135),
        note("chu_bao_thu", "Kính mời\\nCụ Tư, căn 203", (-0.171, 0.095, 0.0370), 0.012)]

def floor_3():
    f = FLOOR_3
    stool, wall = whole("ghe_nhua"), lambda side, along: on_wall(side, along, f)
    props = door_props(3, dynamic={302, 306}, apart={304}) + elevator(3) + [
        # nam: chuồng cọp chen giữa cửa 305 và 306
        Prop("chuong_cop_3", "chuong_cop", wall(SOUTH, -2.16), SOUTH, solid=whole("chuong_cop"),
             feel="sat_son", detail=0.6, paint={"do_phoi": {5: "a8685e", 6: "c9c2a4"}}),
        Prop("dep_305a", "dep", (-4.18, f, 5.66), 4, True, paint=NAU),
        Prop("dep_305b", "dep", (-3.78, f, 5.60), -16, True, paint=HONG),
        Prop("tham_306", "tham_chan", (0.0, f, 5.70), 182),
        Prop("chau_306", "chau_cay", POT_306, 25, True, solid=POT, apart=True),
        Prop("dep_307a", "dep", (3.80, f, 5.64), -9, True, paint=XANH),
        Prop("dep_307b", "dep", (4.24, f, 5.68), 12, True),
        Prop("ghe_307", "ghe_nhua", (5.05, f, 5.70), 20, True, solid=stool, paint=GHE_XANH),
        Prop("chau_dong_nam", "chau_cay", (6.62, f, 5.62), 30, True, solid=POT),
        # tây: bàn xếp và hai ghế, chỗ đánh cờ giữa cửa 301 và 302
        Prop("ban_co", "ban_tron", (-6.58, f, 0.0), 0, solid=(((-0.36, 0.36), (0, 0.74), (-0.36, 0.36)),), detail=0.5),
        Prop("ghe_co_1", "ghe_nhua", (-6.62, f, -0.74), 8, True, solid=stool),
        Prop("ghe_co_2", "ghe_nhua", (-6.58, f, 0.76), -14, True, solid=stool, paint=GHE_XANH),
        Prop("dep_301a", "dep", (-6.64, f, -2.20), -88, True, paint=XANH),
        Prop("dep_301b", "dep", (-6.60, f, -1.84), -96, True, paint=HONG),
        Prop("tham_302", "tham_chan", (-6.70, f, 2.0), 90),
        Prop("chau_tay_bac", "chau_cay", (-6.68, f, -5.68), 70, solid=POT, detail=0.5),
        Prop("chau_tay_bac_2", "chau_cay", (-6.66, f, -5.14), 200, True, solid=POT),
        # bắc: thảm của 304 không thuộc về cánh cửa, mất cửa thì nó vẫn nằm đó
        Prop("tham_304", "tham_chan", (5.0, f, -5.71), 2),
        Prop("tham_303", "tham_chan", (0.04, f, -5.73), -4),
        Prop("dep_303", "dep", (0.62, f, -5.70), 176, True, paint=HONG),
        Prop("chau_bac_3", "chau_cay", (-1.55, f, -5.74), 15, solid=POT, detail=0.5),
        Prop("ghe_bac_3", "ghe_nhua", (3.10, f, -5.72), 40, True, solid=stool),
        tube_prop("ong_bac_trai_3", NORTH, -3.6, f), tube_prop("ong_bac_phai_3", NORTH, 2.9, f),
        tube_prop("ong_nam_trai_3", SOUTH, -2.16, f), tube_prop("ong_nam_phai_3", SOUTH, 2.3, f),
        tube_prop("ong_dong_3", EAST, -3.7, f, dead=True),
        # đồ thường ngày: ván cờ bỏ dở, kệ giày và tranh con nít cạnh cửa 302, công tơ điện
        Prop("co_tuong_3", "co_tuong", (-6.58, f + 0.7402, 0.0), 0, detail=0.6, under=("ban_co",)),
        Prop("ke_giay_302", "ke_giay", (-6.85, f, 3.25), WEST, solid=whole("ke_giay"), feel="sat_son", detail=0.6),
        Prop("tranh_302", "tranh_tre_con", on_wall(WEST, 3.25, f + 0.80), WEST, detail=0.6),
        Prop("dong_ho_3", "dong_ho_dien_tang", on_wall(NORTH, -5.3, f + STOREY - SLAB - 1.6455), NORTH, detail=0.6),
        *doorway(303, f, 86),
        # 303, cô Hạnh thợ may: từ cửa thấy ngay chiếc áo cưới đứng giữa nhà
        Prop("ma_no_canh", "ma_no_canh", MANNEQUIN, MANNEQUIN_TURN,
             solid=(((-0.24, 0.24), (0, 1.5), (-0.24, 0.24)),), feel="tuong_voi"),
        Prop("may_khau", "may_khau", (-APARTMENT_X + 0.24, f, -9.2), WEST, solid=whole("may_khau")),
        Prop("ghe_may", "ghe_nhua", (-2.22, f, -9.32), 10, True, solid=stool, under=("may_khau",)),
    ]
    story, notes = story_303()
    x, z = 2.42, -8.9
    table = [Block("ban_cat_mat", (x, f + 0.76, z), (1.06, 0.04, 1.90), "go_cua", solid=True,
                   group="ban_cat"),
             *(Block(f"ban_cat_chan_{i}", (x, f + 0.37, z + b * 0.80), (0.90, 0.74, 0.06), "go_cua",
                     solid=True, group="ban_cat") for i, b in enumerate((-1, 1)))]
    bolts = [Block(f"cay_vai_{k + 1}", (x + 0.18 + dx, f + 0.78 + y, z + dz), (0.16, 0.12, 0.92), dye,
                   turn=turn, group="cay_vai")
             for k, (dx, y, dz, dye, turn) in enumerate((
                 (-0.06, 0.06, 0.32, "vai_do", 0), (0.12, 0.06, 0.32, "vai_lam", 0),
                 (0.03, 0.18, 0.30, "vai_kem", 0)))]
    room, lamp = hanging("303", -1.55, -9.2, f, 1.5)
    glows = [door_glow("301", WEST, -2.0, f), door_glow("305", SOUTH, -4.0, f),
             door_glow("307", SOUTH, 4.0, f)]
    stair = bulb("cau_thang_3", (11.14, f + 1.15, 0.0), VANG_AM, 0.9, 7.0, 1.1, (-0.16, -0.05, 0))
    cage = bulb("chuong_cop_3", (-2.9, f + 1.90, 5.42), VANG_AM, 0.6, 3.5, 1.0)
    lamps = [
        tube("sang_bac_trai_3", NORTH, -3.6, f + TUBE_HIGH, 2.5, -20, color=TRANG_NGA),
        tube("sang_bac_phai_3", NORTH, 2.9, f + TUBE_HIGH, 2.3, -20),
        tube("sang_nam_trai_3", SOUTH, -2.16, f + TUBE_HIGH, 1.8, color=TRANG_NGA),
        tube("sang_nam_phai_3", SOUTH, 2.3, f + TUBE_HIGH, 2.1, -20),
        lamp, stair[1], cage[1], *(l for _, l in glows)]
    return Dressing("DoTang3", props + story, table + bolts + bed(303, f) + wardrobe(303, f) + room
                    + [stair[0], cage[0], *(b for b, _ in glows)],
                    lamps, door_signs(3, OWNED_SIGNS), notes)


# --- Tầng 4: nửa phía nam bỏ hoang ----------------------------------------------------------

def floor_4():
    f = FLOOR_4
    wall = lambda side, along: on_wall(side, along, f)
    props = door_props(4, dynamic={402, 404}) + elevator(4) + [
        # nam: ván đóng hai cửa, căn 407 thì mở được, gạch vỡ, không đèn nào còn cháy; gạch vỡ thấp nên không va chạm
        *(Prop(f"van_{number}", "van_cua", wall(SOUTH, x), SOUTH, under=(f"cua_{number}",))
          for number, x in ((405, -4.0), (406, 0.0))),
        Prop("gach_vo_1", "gach_vo", (-2.35, f, 4.95), 12, detail=0.5),
        Prop("gach_vo_2", "gach_vo", (1.55, f, 5.25), 97, detail=0.5),
        Prop("gach_vo_3", "gach_vo", (5.45, f, 4.75), 200, detail=0.5),
        Prop("gach_vo_4", "gach_vo", (-6.15, f, 4.35), 60, detail=0.5),
        Prop("chau_chet_nam", "chau_cay", (2.30, f, 5.74), 75, True, solid=POT, paint=HEO),
        Prop("chau_chet_goc", "chau_cay", (-6.66, f, 5.60), 10, True, solid=POT, paint=HEO),
        Prop("dep_406", "dep", (-1.18, f, 5.70), 20, True, paint=NAU),
        # tây và bắc
        Prop("ghe_tay_4", "ghe_nhua", (-6.70, f, 0.20), 33, True, solid=whole("ghe_nhua"),
             paint=GHE_BAC),
        Prop("chau_chet_bac", "chau_cay", (-2.40, f, -5.74), 140, solid=POT, detail=0.5,
             paint=HEO),
        Prop("ban_tho_4", "ban_tho", wall(NORTH, 3.25), NORTH, detail=0.6,
             solid=whole("ban_tho")),
        # đồng hồ điện: bốn cái, chỉ dây của 403 còn nối, chạy vào khung cửa
        Prop("dong_ho_dien_t4", "dong_ho_dien_t4", on_wall(NORTH, -1.27, f + 1.25), NORTH),
        # nửa nam và góc tây nam: vữa rụng lòi gạch, khung hoa sắt tháo ra dựng tường
        Prop("vua_rot_nam", "vua_rot", wall(SOUTH, -2.1), SOUTH, solid=LOP_VUA, feel="tuong_voi", detail=0.6),
        Prop("vua_rot_tay", "vua_rot", wall(WEST, 4.6), WEST, solid=LOP_VUA, feel="tuong_voi", detail=0.6,
             under=("gach_vo_4",)),
        Prop("hoa_sat_4", "hoa_sat", wall(SOUTH, 5.42), SOUTH, solid=whole("hoa_sat"), feel="sat_son", detail=0.6),
        tube_prop("ong_bac_trai_4", NORTH, -4.0, f), tube_prop("ong_bac_phai_4", NORTH, 2.9, f, True),
        tube_prop("ong_tay_4", WEST, 0.0, f, True), tube_prop("ong_nam_trai_4", SOUTH, -2.0, f, True),
        tube_prop("ong_nam_phai_4", SOUTH, 2.0, f, True),
        *doorway(403, f, 52),
        # 403, nhà bé Na: phản trơ, tủ kê tivi, vạch đo chiều cao cạnh cửa
        Prop("gach_vo_403", "gach_vo", (-1.5, f, -11.4), 31, detail=0.5),
        # cặp đã soạn trên phản trơ; tranh dán ngang tầm em, bức thứ tư đang ở 503; thau thuyền giấy vẫn có nước
        Prop("cap_di_hoc", "cap_di_hoc", (1.95, f + 0.44, -11.45), -6, under=("phan_403",)),
        Prop("tranh_be_na", "tranh_be_na", (-APARTMENT_X, f + 0.66, -10.9), WEST),
        Prop("thau_thuyen", "thau_thuyen", (-0.25, f, -12.1), 20),
        Prop("day_tivi", "day_tivi", (APARTMENT_X, f + 0.28, -8.52), EAST, under=("tu_tivi_403",)),
    ]
    marks = [Block(f"vach_{k + 1}", (-APARTMENT_X + 0.0015, f + high, -8.1), (0.003, 0.007, wide),
                   "but_chi", dynamic=True, see=9, group="vach_do")
             for k, (high, wide) in enumerate(((0.74, 0.16), (0.83, 0.13), (0.92, 0.17), (1.03, 0.14),
                                               (1.12, 0.24)))]
    blocks = marks + [
        Block("tu_tivi_403", (APARTMENT_X - 0.24, f + 0.26, -9.0), (0.46, 0.52, 1.0), "go_cua",
              solid=True),
        *cartons("thung_403", -2.62, -7.0, f, ((0, 0.56, 0.38, 0.44), (0.05, 0.42, 0.30, 0.36))),
        *cartons("thung_nam", 6.55, 5.66, f, ((0, 0.62, 0.42, 0.48), (-0.06, 0.46, 0.34, 0.40))),
        *bed(403, f, bare=True), *wardrobe(403, f)]
    stair = bulb("cau_thang_4", (11.14, f + 1.15, 0.0), VANG_AM, 0.35, 7.0, 1.1, (-0.16, -0.05, 0))
    room, lamp = hanging("403", 0.4, -10.6, f, 0.42, 5.5, 2.45)
    lamps = [
        tube("sang_bac_trai_4", NORTH, -4.0, f + TUBE_HIGH, 1.8, -17),
        stair[1], Lamp("do_tang4", (3.25, f + 0.62, -HALL_Z + 0.62), DO_BAN_THO, 0.60, 3.8, 1.0), lamp,
        # ánh màn hình tivi, hai trạng thái sáng như nhau nên bake được
        # Lớp 3 dành riêng cho tivi để ánh hắt không làm trắng màn hình.
        Lamp("hat_tivi_403", (2.30, f + 0.82, -9.0), XANH_TIVI, 0.30, 3.2, 1.0, size=0.3, exclude_layers=4)]
    tall = [Note("chieu_cao_na", "Na: 1 m 12", (-APARTMENT_X + 0.002, f + 1.15, -8.1), WEST, 0.024, "2b2622", see=9)]
    return Dressing("DoTang4", props, blocks + room + [stair[0]], lamps, door_signs(4, OWNED_SIGNS), tall)


# --- Tầng 5: ngăn nắp, im -------------------------------------------------------------------

DESK_503 = (2.68, FLOOR_5, -9.5)
SO_BAY = (-0.206, 0.7755, 0.016)        # giữa cụm sổ và pin so với giữa chân bàn trực
TABLE_503 = (-1.55, FLOOR_5, -9.3)


def floor_5():
    f = FLOOR_5
    wall = lambda side, along, y=0.0: on_wall(side, along, f + y)
    x, y, z = TABLE_503
    props = door_props(5, dynamic={504, 505}) + elevator(5) + [
        # mọi thứ thẳng hàng: năm tấm thảm, ba chậu cây giữa tường tây, hai chậu hai bên cửa 503
        *(Prop(f"tham_{number}", "tham_chan", at, turn) for number, at, turn in (
            (501, (-6.72, f, -2.0), 90), (502, (-6.72, f, 2.0), 90), (504, (5.0, f, -5.72), 0),
            (505, (-4.0, f, 5.72), 180), (507, (4.0, f, 5.72), 180))),
        *(Prop(f"chau_tay_5{k}", "chau_cay", (-6.72, f, 0.62 * k - 0.62), 35 * k, k == 1,
               solid=POT, detail=0.5) for k in range(3)),
        Prop("chau_503_trai", "chau_cay", (-1.15, f, -5.74), 60, solid=POT, detail=0.5),
        Prop("chau_503_phai", "chau_cay", (3.05, f, -5.74), 150, True, solid=POT),
        Prop("dep_501", "dep", (-6.40, f, -1.45), -90, True, paint=NAU),
        # một cái ghế kê sẵn, nhìn xuống giếng trời
        Prop("ghe_nhin_xuong", "ghe_go", (1.9, f, 5.62), 180, solid=whole("ghe_go"), detail=0.5),
        Prop("choi_xo_t5", "choi_xo_t5", wall(SOUTH, -2.0), SOUTH, solid=whole("choi_xo_t5"), detail=0.6),
        tube_prop("ong_bac_trai_5", NORTH, -3.0, f), tube_prop("ong_bac_phai_5", NORTH, 3.0, f),
        tube_prop("ong_nam_5", SOUTH, -2.0, f), tube_prop("ong_nam_phai_5", SOUTH, 2.0, f, True),
        *doorway(503, f, 88),
        # 503, chú Bảy: ảnh toà nhà dán kín hai mảng tường, bàn trực y như bàn của bạn dưới sân
        Prop("anh_dong", "tuong_anh", (APARTMENT_X, f + 1.17, DESK_503[2]), EAST),
        Prop("anh_sau", "tuong_anh", (0.12, f + 0.95, APARTMENT_Z), NORTH),
        Prop("ban_truc_503", "ban_truc_bay", DESK_503, EAST, solid=(((-0.6, 0.6), (0, 0.775), (-0.3, 0.3)),)),
        Prop("ghe_truc_503", "ghe_go", (2.10, f, -9.62), 97, solid=whole("ghe_go"),
             under=("ban_truc_503",)),
        # sổ mở ở đêm thứ năm; vạch đếm và bức vẽ gỡ từ 403 trên đầu giường; áo treo sau cánh cửa, quay ra mới thấy
        Prop("so_ca_bay", "so_ca_bay", tuple(a + b for a, b in zip(DESK_503, turned(SO_BAY, EAST))), EAST,
             under=("ban_truc_503",)),
        Prop("dau_giuong_bay", "dau_giuong_bay", (2.05, f + 0.82, APARTMENT_Z), NORTH),
        Prop("goc_ao_bay", "goc_ao_bay", (-1.85, f + 1.02, -HALL_Z - WALL), SOUTH, detail=1.5),
        Prop("ban_503", "ban_tron", TABLE_503, 0, solid=(((-0.38, 0.38), (0, 0.74), (-0.38, 0.38)),)),
        Prop("ghe_503", "ghe_go", (x, y, z + 0.645), 180, True, solid=whole("ghe_go"), under=("ban_503",)),
    ]
    bulb_5 = bulb("tang5", (-6.94, f + 2.7, 0.0), VANG_AM, 0.9, 6.0, 1.2, (0.16, -0.05, 0))
    stair = bulb("cau_thang_5", (11.14, f + 1.15, 0.0), VANG_AM, 0.7, 7.0, 1.1, (-0.16, -0.05, 0))
    top = bulb("buong_thang", (11.14, f + STOREY + 1.7, 0.0), VANG_AM, 0.6, 6.0, 1.1, (-0.16, -0.05, 0))
    room, lamp = hanging("503", x, z, f, 0.9, 5.5, 2.0)
    aside = turned((-0.27, 0.96, 0.10), EAST)
    lamps = [
        tube("sang_bac_trai_5", NORTH, -3.0, f + TUBE_HIGH, 1.9, -21, color=TRANG),
        tube("sang_bac_phai_5", NORTH, 3.0, f + TUBE_HIGH, 1.9, -21, color=TRANG),
        tube("sang_nam_5", SOUTH, -2.0, f + TUBE_HIGH, 1.6, -21, color=TRANG),
        bulb_5[1], stair[1], top[1], lamp,
        Lamp("den_ban_503", tuple(a + b for a, b in zip(DESK_503, aside)), VANG_AM, 0.55, 4.5, 1.0,
             size=0.04)]
    return Dressing("DoTang5", props, bed(503, f) + wardrobe(503, f) + room
                    + [bulb_5[0], stair[0], top[0]], lamps, door_signs(5, OWNED_SIGNS))


def build():
    return {"tang3": floor_3(), "tang4": floor_4(), "tang5": floor_5()}

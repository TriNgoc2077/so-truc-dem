"""Bày đồ và đèn cho hai khu ngoài trời: sân thượng và con hẻm."""
from ..propgen.houses import HOUSES, row
from .changes import AJAR, RECESS_BACK
from .geometry import ALLEY_END, ALLEY_X, APARTMENT_X, FLOOR_4, FLOOR_5, HALL_X, HALL_Z, LINING, WALL
from .layout import ROOF
from .pieces import EAST, NORTH, SOUTH, VANG_AM, WEST, XANH_HUYNH_QUANG, Dressing, Lamp, Note, Prop, bulb, whole
from .stairs import HOUSE_TOP

DEN_DUONG = (1.0, 0.62, 0.30)       # bóng tròn đèn đường cũ, ngả cam
CHAU = (((-0.17, 0.17), (0, 0.6), (-0.17, 0.17)),)
COOP = (((-0.60, 0.60), (0, 1.50), (-0.51, 0.16)),)    # trừ cánh cửa lưới đang mở
POT = (((-0.81, -0.43), (0, 0.38), (0.02, 0.40)),)      # chỉ chậu của giàn bông giấy
POLE_Z = 23.2                       # cột đèn đứng giữa hai căn, dây điện (propgen/alley.day_dien) chụm về đây


# giàn và thang chắn người; thành bồn tròn ghép ba khối, để điểm ngắm của bon_nuoc_dau_tay ở sát thành không nằm trong khối
TANK = (((-0.78, 0.78), (0, 1.57), (-0.84, 0.88)), ((-0.66, 0.66), (1.57, 2.98), (-0.30, 0.30)),
        ((-0.30, 0.30), (1.57, 2.98), (-0.66, 0.66)), ((-0.47, 0.47), (1.57, 2.98), (-0.47, 0.47)))


def roof():
    """Đồ gom về phía bắc (mái căn 503) và sát tường chắn; đoạn tường chắn phía tây, quay về trung tâm
    thành phố, để trống cho người chơi tựa vào ngắm."""
    f = ROOF
    door = bulb("mai", (6.93, f + 2.30, -0.80), VANG_AM, 1.5, 9.0, 1.0, (-0.16, -0.08, 0))
    out = APARTMENT_X + WALL                                            # mặt ngoài tường căn 503
    props = [
        Prop("bon_nuoc", "bon_nuoc", (1.98, f, -12.0), 0, solid=TANK,
             feel="sat_son", detail=0.7),
        Prop("gian_phoi", "gian_phoi", (0.45, f, -8.9), 0, feel="sat_son", solid=tuple(
            ((x - 0.06, x + 0.06), (0, 1.98), (-0.06, 0.06)) for x in (-2.2, 2.2))),
        Prop("do_phoi", "do_phoi", (0.45, f, -8.9), 0, True, shadow=False, skin="vai_phoi", under=("gian_phoi", "ao_dai")),
        # áo dài phơi riêng ở dây giữa, gần lối đi
        Prop("ao_dai", "ao_dai", (-0.75, f, -8.9), 0, True, shadow=False, skin="vai_phoi", under=("gian_phoi",)),
        Prop("ang_ten_thang", "ang_ten", (9.6, HOUSE_TOP + 0.2, 0.4), 20),
        Prop("ang_ten_bac", "ang_ten", (6.3, f, -5.12), 0, solid=(((-0.05, 0.05), (0, 2.0), (-0.05, 0.05)),),
             feel="sat_son"),
        # ghế bố quay ra đèn thành phố, lệch khỏi chỗ đứng ngắm
        Prop("ghe_xep_mai", "ghe_xep", (-6.50, f, 2.05), EAST - 6, True, solid=whole("ghe_xep")),
        *(Prop(f"chau_mai_{k + 1}", "chau_cay", (x, f, 5.70), turn, k % 2 == 1, solid=CHAU, detail=0.5)
          for k, (x, turn) in enumerate(((-4.3, 20), (-3.7, 130), (2.4, 75), (3.05, 210)))),
        *(Prop(name, "vung_nuoc", at, turn, True, shadow=False)
          for name, at, turn in (("vung_nuoc_tay", (-5.85, f + 0.003, -3.0), 0), ("vung_nuoc_nam", (0.6, f + 0.003, 5.0), 90),
                                 ("vung_nuoc_503", (-1.9, f + 0.003, -11.1), 180))),
        # đồ của mấy nhà trên cùng: vườn rau, chuồng bồ câu bỏ không, tôn cũ; đều nép vào tường chắn
        Prop("vuon_rau", "vuon_thung_xop", (-0.75, f, 5.665), SOUTH, solid=whole("vuon_thung_xop"), feel="xi_mang", detail=0.5),
        Prop("chuong_bo_cau", "chuong_bo_cau", (4.75, f, -5.40), 0, solid=COOP, detail=0.5),
        Prop("ton_gach", "ton_gach", (6.48, f, 4.75), EAST, solid=whole("ton_gach"), feel="sat_son", detail=0.5),
        # tường ngoài phía bắc: thấy được khi cúi qua tường chắn mái căn 503
        Prop("cua_so_tay_5", "cua_so", (-out, FLOOR_5 + 0.78, -9.4), EAST, detail=0.5),
        Prop("cua_so_tay_4", "cua_so", (-out, FLOOR_4 + 0.78, -9.4), EAST, detail=0.5),
        Prop("cua_so_dong_5", "cua_so", (out, FLOOR_5 + 0.78, -9.4), WEST, detail=0.5),
        Prop("chuong_cop_bac", "chuong_cop", (-5.1, FLOOR_5 + 0.3, -HALL_Z - WALL), SOUTH, detail=0.4),
        Prop("cua_so_bac_4", "cua_so", (-5.1, FLOOR_4 + 0.78, -HALL_Z - WALL), SOUTH, detail=0.5),
        Prop("cua_so_bac_5", "cua_so", (AJAR[504], FLOOR_5 + 0.78, RECESS_BACK), SOUTH, detail=0.5),
    ]
    return Dressing("DoSanThuong", props, [door[0]], [door[1]])


# Tên tiệm bịa, chữ kẻ trên tấm biển của từng căn (propgen/alley.row_front): (thứ tự trong HOUSES, chữ)
SHOPS = ((0, "TIỆM MAY"), (2, "HỚT TÓC"), (4, "SỬA RADIO"), (6, "TẠP HÓA"), (9, "SỬA ĐỒNG HỒ"), (11, "THUỐC BẮC"),
         (13, "GIẶT ỦI"), (15, "CHỤP HÌNH"))


def alley():
    gate = bulb("cong_hem", (0.0, 2.95, 6.36), VANG_AM, 0.9, 6.0, 1.1, (0, -0.12, 0.16))
    face = HALL_Z + WALL + LINING
    rows = []
    for side, turn, word in ((-1, WEST, "tay"), (1, EAST, "dong")):
        for half in (0, 1):
            mine = row(side, half)
            name = f"day_nha_{word}_{half + 1}"
            rows.append(Prop(name, name, (side * ALLEY_X, 0, (mine[0][1] + mine[-1][2]) / 2), turn, detail=0.35))
    stools = [Prop(f"ghe_mi_{k + 1}", "ghe_nhua", at, turn, True, solid=whole("ghe_nhua"))
              for k, (at, turn) in enumerate((((-0.62, 0, 29.75), 10), ((-0.55, 0, 30.55), 48), ((-0.95, 0, 31.30), -20)))]
    props = [
        *rows,
        Prop("mat_tien", "mat_tien", (0, 0, face), 0, detail=0.35),
        Prop("cot_den", "cot_den", (2.17, 0, POLE_Z), EAST, solid=(((-0.16, 0.16), (0, 3.0), (-0.16, 0.16)),),
             feel="xi_mang", detail=0.6),
        Prop("day_dien", "day_dien", (0, 0, 27.0), 0, True, shadow=False),
        # xe hủ tiếu và ghế áo mưa: mỗi món một node, bóng giả nằm trong node đó để sai lệch xoá riêng được
        Prop("xe_hu_tieu", "xe_hu_tieu", (-1.78, 0, 30.4), WEST, True, solid=whole("xe_hu_tieu"), apart=True),
        *stools,
        Prop("ghe_ao_mua", "ghe_ao_mua", (1.86, 0, 14.0), 24, True, solid=whole("ghe_ao_mua"), feel="tuong_voi", apart=True),
        Prop("xe_may_hem", "xe_may_phu_bat", (-1.88, 0, 20.6), 4, True, solid=whole("xe_may_phu_bat"), feel="sat_son"),
        *(Prop(f"chau_hem_{k + 1}", "chau_cay", at, turn, k % 2 == 0, solid=CHAU, detail=0.5)
          for k, (at, turn) in enumerate((((-2.10, 0, 14.75), 0), ((2.11, 0, 27.9), 140), ((-2.18, 0, 37.6), 80),
                                          ((-6.6, 0, 6.75), 200)))),
        Prop("rao_cong_truong", "rao_cong_truong", (0, 0, ALLEY_END + 0.10), SOUTH, feel="sat_son",
             solid=(((-2.2, 2.2), (0, 1.05), (0.33, 0.90)),), detail=0.6),
        Prop("ong_cong", "ong_cong", (1.62, 0, 44.25), 6, solid=whole("ong_cong"), feel="xi_mang", detail=0.6),
        *(Prop(name, "vung_nuoc", at, turn, True, shadow=False)
          for name, at, turn in (("vung_hem_1", (0.45, 0.003, 12.0), 0), ("vung_hem_2", (0.55, 0.003, 25.6), 180),
                                 ("vung_hem_3", (-0.2, 0.003, 38.6), 20))),
        # tường thấp và vách phòng bảo vệ ngay ngoài cổng: hai mảng trống người chơi thấy lúc ra vào hẻm
        Prop("hoa_giay", "hoa_giay", (-ALLEY_X, 0, 8.55), WEST, solid=POT, feel="xi_mang", detail=0.4),
        Prop("tuong_quang_cao", "tuong_quang_cao", (ALLEY_X - LINING, 0.86, 8.25), EAST, detail=0.7),
        # gần xe hủ tiếu: có bóng giả như mọi thứ quanh đó
        Prop("chong_ghe", "chong_ghe", (-2.02, 0, 31.85), 80, True, solid=whole("chong_ghe")),
        *(Prop(f"la_rung_{k + 1}", "la_rung", (x, 0.003, z), turn, detail=0.5)
          for k, (x, z, turn) in enumerate(((2.10, 11.9, EAST), (-2.10, 17.2, WEST), (2.10, 34.6, EAST)))),
        # trên mái mấy căn: nhìn xuống từ sân thượng, và in lên trời khi đứng dưới hẻm
        *(Prop(f"mai_nha_{k}", model, (side * (ALLEY_X + 0.20 + deep), HOUSES[k - 1][3] + LINING, (HOUSES[k - 1][1] + HOUSES[k - 1][2]) / 2),
               WEST if side < 0 else EAST, detail=0.3)
          for k, side, model, deep in ((9, 1, "mai_nha_ton", 1.60), (2, -1, "mai_nha_ang_ten", 1.75),
                                       (3, -1, "mai_nha_ton", 1.60), (12, 1, "mai_nha_ang_ten", 1.75))),
    ]
    notes = [Note("chu_chung_cu", "CHUNG CƯ SỐ 9", (-0.175, 3.625, face + 0.082), NORTH, 0.23, "e9dfc4"),
             Note("chu_hu_tieu", "HỦ TIẾU", (0, 1.835, 0.372), NORTH, 0.12, "f0e2bd", owner="xe_hu_tieu"),
             Note("chu_rao", "ĐƯỜNG ĐANG SỬA", (0, 1.35, ALLEY_END - 0.090), SOUTH, 0.085, "1f1a16")]
    for k, text in SHOPS:
        side, z0, z1, _, _ = HOUSES[k]
        notes.append(Note(f"chu_tiem_{k + 1}", text, (side * (ALLEY_X - 0.049), 3.19, (z0 + z1) / 2),
                          WEST if side < 0 else EAST, 0.13, "e9dfc4", 45))
    return Dressing("DoHem", props, [gate[0]], [
        gate[1],
        Lamp("den_duong", (1.28, 5.00, POLE_Z), DEN_DUONG, 7.0, 13.0, 1.1, aim=(-0.10, -1, 0), angle=68.0, size=0.2),
        Lamp("den_xe_mi", (-1.60, 1.66, 30.28), VANG_AM, 1.6, 7.0, 1.0, size=0.1),
        Lamp("den_rao", (1.6, 1.13, 45.16), (1.0, 0.20, 0.08), 0.8, 6.0, 1.0),
        # hắt ra từ mấy ô cửa còn sáng
        Lamp("hat_hem_1", (-1.35, 4.6, 17.6), VANG_AM, 0.55, 6.0, 1.0, size=0.3),
        Lamp("hat_hem_2", (1.30, 4.6, 35.6), VANG_AM, 0.55, 6.0, 1.0, size=0.3),
        Lamp("hat_hem_3", (1.65, 1.7, 11.0), VANG_AM, 0.5, 5.0, 1.0, size=0.3),
        Lamp("hat_hem_4", (-1.65, 1.7, 40.4), XANH_HUYNH_QUANG, 0.35, 5.0, 1.0, size=0.3),
        Lamp("hat_mat_tien", (0.0, 9.0, 9.2), VANG_AM, 0.45, 8.0, 1.0, size=0.4),
    ], notes=notes)


def build():
    return {"san_thuong": roof(), "hem": alley()}

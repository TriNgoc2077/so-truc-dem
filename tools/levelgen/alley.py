"""Khung con hẻm: nền đường, dãy nhà hai bên, và mặt trước toà nhà nhìn từ hẻm.

Hẻm bake riêng, không thấy tường của khối KhuNha, nên mọi mặt nhà nhìn từ hẻm có một lớp vữa của
chính hẻm (LINING). Mặt tiền từng căn (cửa, mái hiên, ban công) là món dựng trong tools/propgen/alley.py.
"""
from ..propgen.houses import FIRST_WEST, HOUSES
from .geometry import (ALLEY_BACK, ALLEY_END, ALLEY_X, FLOOR_2, FRONT_HIGH, FRONT_X, GUARD_HIGH, GUARD_X,
                       GUARD_Z, HALL_X, HALL_Z, HOUSE_DEEP, LINING, RAIL_HEIGHT, ROOF, SLAB, WALL, span)

AREA = "hem"
YARD = FIRST_WEST                   # sân nhỏ phía tây mặt tiền, tới tường căn nhà đầu tiên
YARD_WALL = 1.9
CAP = 0.06


def alley():
    x, front = ALLEY_X, HALL_Z + WALL
    skin, wide = (front, front + LINING), HALL_X + WALL
    boxes = [
        *(span(f"nen_hem_{k + 1}", (-x, x), (-SLAB, 0), z, "nhua_duong", AREA)
          for k, z in enumerate(((HALL_Z, 19.0), (19.0, 33.0), (33.0, ALLEY_BACK)))),
        # mặt trước toà nhà: quanh cổng, rồi cả mảng từ lầu 1 tới mép mái
        span("mat_truoc_trai", (-wide, -FRONT_X), (0, FLOOR_2), skin, "vua_vang", AREA),
        span("mat_truoc_phai", (FRONT_X, GUARD_X[0] - WALL), (0, FLOOR_2), skin, "vua_vang", AREA),
        span("mat_truoc_cong", (-FRONT_X, FRONT_X), (FRONT_HIGH, FLOOR_2), skin, "vua_vang", AREA),
        span("mat_truoc_tren", (-wide, wide), (FLOOR_2, ROOF + RAIL_HEIGHT - CAP), skin, "vua_vang", AREA),
        # phòng bảo vệ: vách tây, và mái nhìn từ sân thượng
        span("vach_truc_hem", (x - LINING, x), (0, GUARD_HIGH + SLAB), (skin[1], GUARD_Z[1] + WALL),
             "vua_vang", AREA),
        span("mai_truc_hem", (x, GUARD_X[1] + WALL), (GUARD_HIGH + SLAB, GUARD_HIGH + SLAB + LINING),
             (skin[1], GUARD_Z[1] + WALL), "xi_mang", AREA, collide=False),
        span("vach_tren_truc", (GUARD_X[0] - WALL, wide), (GUARD_HIGH + SLAB, FLOOR_2), skin, "vua_vang", AREA),
        # sân nhỏ phía tây: tường thấp ra hẻm, tường sau giáp nhà xe
        span("san_nho", (-wide, -x), (-SLAB, 0), (skin[1], YARD), "xi_mang_uot", AREA),
        span("tuong_san_nho", (-x - WALL, -x), (0, YARD_WALL), (skin[1], YARD), "tuong_voi", AREA),
        span("tuong_san_sau", (-wide - WALL, -wide), (0, 3.2), (front, YARD), "tuong_voi", AREA),
        # chắn sau rào công trường; rào nhìn thấy là món rao_cong_truong
        span("rao_cuoi_hem", (-x + 0.05, x - 0.05), (0, 2.1), (ALLEY_END, ALLEY_END + 0.1), "sat_son", AREA, visible=False),
    ]
    for k, (side, z0, z1, high, paint) in enumerate(HOUSES):
        name = f"nha_{'tay' if side < 0 else 'dong'}_{k % 8 + 1}"
        far = HOUSE_DEEP + (k * 7 % 5) * 0.35
        block = tuple(sorted((side * x, side * (x + far))))
        boxes.append(span(name, block, (0, high), (z0, z1), paint, AREA, batch=name))
        # gờ mái: tường chắn thấp nhô khỏi mặt nhà, nhìn từ sân thượng thấy mái có viền
        lip = tuple(sorted((side * (x - 0.10), side * (x + 0.12))))
        boxes.append(span(f"{name}_go", lip, (high, high + 0.42), (z0 + 0.02, z1 - 0.02), paint, AREA,
                          collide=False, batch=name))
        # lớp mặt mái, nhìn từ sân thượng; ba căn một mẻ
        boxes.append(span(f"{name}_mai", tuple(sorted((side * (x + 0.12), side * (x + far)))), (high, high + LINING),
                          (z0, z1), "xi_mang_uot", AREA, collide=False, batch=f"mai_{name[4:7]}_{k % 8 // 3 + 1}"))
    return boxes

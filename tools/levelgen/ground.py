"""Khung của mặt trệt: sân, tường trệt, phòng bảo vệ sau tường nam, nhà xe sau tường tây."""
from .geometry import (APARTMENT_X, DOOR_HEIGHT, FLOOR_2, FRONT_HIGH, FRONT_X, GARAGE_BEAMS, GARAGE_DOOR,
                       GARAGE_DOOR_HIGH, GARAGE_HIGH, GARAGE_X, GUARD_DOOR, GUARD_HIGH, GUARD_WINDOW,
                       GUARD_WINDOW_Y, GUARD_X, GUARD_Z, HALL_X, HALL_Z, LINING, PORCH_Z, RISE, SLAB,
                       SPINE_Z, STAIR_Z, STEP_DEPTH, WALL, WELL_X, WELL_Z, ring, span)

FULL, UNDER = (0, FLOOR_2), (-SLAB, 0)


def pieces(name, area, made, material="tuong_voi", **flags):
    """[(đuôi tên, x, y, z)] -> các khối cùng một mảng tường, gộp thành một lưới."""
    return [span(f"{name}_{part}", x, y, z, material, area, batch=name, **flags) for part, x, y, z in made]


def ground():
    """Sân và tường trệt. Mọi mặt sàn quanh sân nằm chung khu "san" để đi không vấp mối nối."""
    boxes = ring("san_tret", UNDER, "gach_bong", "san")
    boxes.append(span("san_trong", (-WELL_X, WELL_X), UNDER, (-WELL_Z, WELL_Z), "xi_mang_uot", "san"))
    z, corner = (HALL_Z, HALL_Z + WALL), HALL_X + WALL
    door, window = GUARD_DOOR, GUARD_WINDOW
    boxes += pieces("tuong_tret_nam", "san", (
        ("trai", (-corner, -FRONT_X), FULL, z),
        ("tren_cong", (-FRONT_X, FRONT_X), (FRONT_HIGH, FLOOR_2), z),
        ("giua", (FRONT_X, door[0]), FULL, z),
        ("tren_cua", door, (DOOR_HEIGHT, FLOOR_2), z),
        ("tru", (door[1], window[0]), FULL, z),
        ("be_cua_so", window, (0, GUARD_WINDOW_Y[0]), z),
        ("tren_cua_so", window, (GUARD_WINDOW_Y[1], FLOOR_2), z),
        ("phai", (window[1], corner), FULL, z)))
    x, d = (-corner, -HALL_X), GARAGE_DOOR
    boxes += pieces("tuong_tret_tay", "tret", (
        ("bac", x, FULL, (-HALL_Z, -d)), ("nam", x, FULL, (d, HALL_Z)),
        ("tren_cua", x, (GARAGE_DOOR_HIGH, FLOOR_2), (-d, d))))
    # Nhà xe bake riêng nên khối này không thấy nó: thiếu tấm này, ánh trời xanh tràn vào hành lang.
    boxes.append(span("che_troi_nha_xe", (-corner - 0.02, -corner), (-SLAB, GARAGE_DOOR_HIGH + 0.2),
                      (-d - 0.2, d + 0.2), "xi_mang", "tret",
                      collide=False, visible=False, bake_only=True))
    # Tường bắc: đoạn dưới căn 203 thấp hơn để sàn căn đó gác lên, không trùng mặt.
    z = (-HALL_Z - WALL, -HALL_Z)
    for name, x, height in (
            ("tuong_tret_bac_trai", (-corner, -APARTMENT_X), FLOOR_2),
            ("tuong_tret_bac_giua", (-APARTMENT_X, APARTMENT_X), FLOOR_2 - SLAB),
            ("tuong_tret_bac_phai", (APARTMENT_X, corner), FLOOR_2)):
        boxes.append(span(name, x, (0, height), z, "tuong_voi", "tret"))
    # Tường đông: chừa lối lên vế 1; đoạn dưới vế 2 thấp hơn để bậc trên cùng lấp vào.
    x = (HALL_X, corner)
    for name, height, z in (
            ("tuong_tret_dong_bac", FLOOR_2, (-HALL_Z, -STAIR_Z)),
            ("tuong_tret_dong_gam", FLOOR_2 - STEP_DEPTH - RISE, (-STAIR_Z, -SPINE_Z)),
            ("tuong_tret_dong_nam", FLOOR_2, (STAIR_Z, HALL_Z))):
        boxes.append(span(name, x, (0, height), z, "tuong_voi", "tret"))
    return boxes


def guard_room():
    """Phòng bảo vệ, mở ra hành lang nam bằng một cửa và một ô kính (kính ở san.tscn)."""
    (x0, x1), (z0, z1), high = GUARD_X, GUARD_Z, (0, GUARD_HIGH)
    return [
        # sàn chạy tới mép hành lang, làm luôn ngưỡng cửa
        span("san_truc", GUARD_X, UNDER, (HALL_Z, z1), "gach_bong", "san"),
        span("tran_truc", (x0 - WALL, x1 + WALL), (GUARD_HIGH, GUARD_HIGH + SLAB), (z0, z1 + WALL),
             "tuong_voi", "san"),
        *pieces("tuong_truc", "san", (
            ("tay", (x0 - WALL, x0), high, GUARD_Z), ("dong", (x1, x1 + WALL), high, GUARD_Z),
            ("sau", (x0 - WALL, x1 + WALL), high, (z1, z1 + WALL)))),
    ]


def front_porch():
    """Khoảng lùi sau cổng, bịt kín bằng tấm sắt `cong`. Tạm thời: khu hẻm (2C) thay cả nhóm."""
    x, z = FRONT_X, HALL_Z + WALL
    return [
        span("cong_nen", (-x, x), UNDER, (HALL_Z, PORCH_Z), "xi_mang", "san"),
        span("cong", (-x, x), (0, FRONT_HIGH), (PORCH_Z - 0.08, PORCH_Z), "sat_son", "san"),
        span("cong_mai", (-x - WALL, x + WALL), (FRONT_HIGH, FRONT_HIGH + SLAB), (z, PORCH_Z), "xi_mang", "san"),
        *(span(f"cong_{name}", ends, (0, FRONT_HIGH), (z, PORCH_Z), "tuong_voi", "san")
          for name, ends in (("tay", (-x - WALL, -x)), ("dong", (x, x + WALL)))),
    ]


def garage():
    """Nhà xe: thấp, dài. Mặt tường tây của toà nhà thuộc khối bake kia nên ở đây có lớp vữa riêng."""
    x, near, high, d = GARAGE_X, -HALL_X - WALL, (0, GARAGE_HIGH), GARAGE_DOOR
    deep, side = (-HALL_Z, HALL_Z), (near - LINING, near)
    boxes = [
        span("san_nha_xe", (x, -HALL_X), UNDER, deep, "xi_mang", "nha_xe"),
        span("tran_nha_xe", (x - WALL, near), (GARAGE_HIGH, GARAGE_HIGH + SLAB),
             (-HALL_Z - WALL, HALL_Z + WALL), "xi_mang", "nha_xe"),
        span("tuong_xe_bac", (x - WALL, near), high, (-HALL_Z - WALL, -HALL_Z), "tuong_voi", "nha_xe"),
        span("tuong_xe_nam", (x - WALL, near), high, (HALL_Z, HALL_Z + WALL), "tuong_voi", "nha_xe"),
        span("tuong_xe_tay", (x - WALL, x), high, deep, "tuong_voi", "nha_xe"),
        *pieces("tuong_xe_dong", "nha_xe", (
            ("bac", side, high, (-HALL_Z, -d)), ("nam", side, high, (d, HALL_Z)),
            ("tren_cua", side, (GARAGE_DOOR_HIGH, GARAGE_HIGH), (-d, d)))),
    ]
    for k, middle in enumerate(GARAGE_BEAMS):
        across = (middle - 0.12, middle + 0.12)
        boxes.append(span(f"da_nha_xe_{k + 1}", across, (GARAGE_HIGH - 0.22, GARAGE_HIGH), deep, "xi_mang",
                          "nha_xe"))
        boxes += [span(f"cot_nha_xe_{k + 1}{end}", across, (0, GARAGE_HIGH - 0.22), (z - 0.12, z + 0.12),
                       "tuong_voi", "nha_xe") for end, z in (("a", -2.6), ("b", 2.6))]
    return boxes

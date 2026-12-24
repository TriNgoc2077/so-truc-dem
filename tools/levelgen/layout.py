"""Mặt bằng khung nhà, ghép từ geometry.py và stairs.py. Đơn vị mét, trục Y hướng lên.

build() trả từng khối rời: test, ước lượng ánh sáng và vật che khuất đều đọc từ đó. Việc gộp
các khối nhìn thấy thành ít lưới chỉ làm lúc ghi file, theo Box.batch.
"""
# Các file khác lấy mọi kích thước qua layout.
from .geometry import (APARTMENT_X, APARTMENT_Z, AREAS, BARRIER_HEIGHT, DOOR_HEIGHT, DOOR_PROUD,  # noqa: F401
                       DOOR_WIDTH, FINISH, FLOOR_2, FLOOR_3, FLOOR_4, FLOOR_5, FLOORS, HALL_X, HALL_Z,
                       RAIL_HEIGHT, RISE, ROOF, RUN, SLAB, SPINE_Z, STAIR_X0, STAIR_X1, STAIR_X2, STAIR_Z,
                       STEP_DEPTH, STOREY, WALL, WELL_X, WELL_Z, Box, base_of, outer_walls, railing,
                       ring, span, tag)
from .stairs import stair_house, stairs


def doors(storey):
    """Chỗ của sáu cửa đóng. Không nằm trong build(): cửa thật là món cua_go do dressing đặt.
    Căn x03 để mở nên không có ở đây."""
    base = base_of(storey)
    y = (base, base + DOOR_HEIGHT)
    half = DOOR_WIDTH / 2
    west = (-HALL_X, -HALL_X + DOOR_PROUD)
    north = (-HALL_Z, -HALL_Z + DOOR_PROUD)
    south = (HALL_Z - DOOR_PROUD, HALL_Z)
    places = {
        1: (west, (-2 - half, -2 + half)),
        2: (west, (2 - half, 2 + half)),
        4: ((5 - half, 5 + half), north),
        5: ((-4 - half, -4 + half), south),
        6: ((-half, half), south),
        7: ((4 - half, 4 + half), south),
    }
    return [span(f"cua_{storey * 100 + n}", x, y, z, "go_cua", f"tang{storey}", collide=False)
            for n, (x, z) in places.items()]


def well_railing(storey, area):
    base, name = base_of(storey), f"lc_tang{storey}"
    return [
        *railing(f"{name}_bac", (-WELL_X, -WELL_Z), (WELL_X, -WELL_Z), base, area),
        *railing(f"{name}_nam", (-WELL_X, WELL_Z), (WELL_X, WELL_Z), base, area),
        *railing(f"{name}_tay", (-WELL_X, -WELL_Z), (-WELL_X, WELL_Z), base, area, corners=False),
        *railing(f"{name}_dong", (WELL_X, -WELL_Z), (WELL_X, WELL_Z), base, area, corners=False),
    ]


def well_barriers(storey, area):
    y = (base_of(storey), base_of(storey) + BARRIER_HEIGHT)
    t = 0.05
    along, across = (-WELL_X, WELL_X), (-WELL_Z, WELL_Z)
    return [span(f"chan_gieng{tag(storey)}_{side}", x, y, z, "sat_son", area, visible=False)
            for side, x, z in (("bac", along, (-WELL_Z - t, -WELL_Z + t)),
                               ("nam", along, (WELL_Z - t, WELL_Z + t)),
                               ("tay", (-WELL_X - t, -WELL_X + t), across),
                               ("dong", (WELL_X - t, WELL_X + t), across))]


def ground():
    y = (-SLAB, 0)
    boxes = ring("san_tret", y, "gach_bong", "san")
    boxes.append(span("san_trong", (-WELL_X, WELL_X), y, (-WELL_Z, WELL_Z),
                      "xi_mang_uot", "san"))
    boxes += outer_walls("tuong_tret", (0, FLOOR_2), "san")
    # Tường bắc: đoạn dưới căn 203 thấp hơn để sàn căn đó gác lên, không trùng mặt.
    z = (-HALL_Z - WALL, -HALL_Z)
    for name, x, height in (
            ("tuong_tret_bac_trai", (-HALL_X - WALL, -APARTMENT_X), FLOOR_2),
            ("tuong_tret_bac_giua", (-APARTMENT_X, APARTMENT_X), FLOOR_2 - SLAB),
            ("tuong_tret_bac_phai", (APARTMENT_X, HALL_X + WALL), FLOOR_2)):
        boxes.append(span(name, x, (0, height), z, "tuong_voi", "san"))
    # Tường đông: chừa lối lên vế 1; đoạn dưới vế 2 thấp hơn để bậc trên cùng lấp vào.
    x = (HALL_X, HALL_X + WALL)
    for name, height, z in (
            ("tuong_tret_dong_bac", FLOOR_2, (-HALL_Z, -STAIR_Z)),
            ("tuong_tret_dong_gam", FLOOR_2 - STEP_DEPTH - RISE, (-STAIR_Z, -SPINE_Z)),
            ("tuong_tret_dong_nam", FLOOR_2, (STAIR_Z, HALL_Z))):
        boxes.append(span(name, x, (0, height), z, "tuong_voi", "san"))
    boxes.append(span("cong", (-1.2, 1.2), (0, 2.6), (HALL_Z - 0.08, HALL_Z), "sat_son", "san"))
    return boxes


def floor(storey):
    """Hành lang quanh giếng trời của một tầng: sàn, trần, tường có ô cửa x03 và lối cầu thang."""
    area, base, top = f"tang{storey}", base_of(storey), base_of(storey + 1)
    y, name = (base, top), f"tuong_tang{storey}"

    def merged(side):                   # tầng 2 giữ từng khối tường một node như từ đầu
        return dict(batch="" if storey == 2 else f"{name}_{side}")

    # Trần chừa chỗ cho lớp gạch của tầng trên; trên tầng 5 là mái nên đủ dày.
    ceiling = (top - SLAB, top if top == ROOF else top - FINISH)
    boxes = ring(f"san_tang{storey}", (base - FINISH, base), "gach_bong", area)
    if storey == 2:
        boxes += ring("tran_tret", (base - SLAB, base - FINISH), "tuong_voi", area)
    boxes += ring(f"tran_tang{storey}", ceiling, "tuong_voi", area)
    boxes += outer_walls(name, y, area)

    z = (-HALL_Z - WALL, -HALL_Z)
    half = DOOR_WIDTH / 2
    for part, x, height in (
            ("trai", (-HALL_X - WALL, -half), y), ("phai", (half, HALL_X + WALL), y),
            ("tren_cua", (-half, half), (base + DOOR_HEIGHT, top))):
        boxes.append(span(f"{name}_bac_{part}", x, height, z, "tuong_voi", area, **merged("bac")))
    x = (HALL_X, HALL_X + WALL)
    for part, z in (("bac", (-HALL_Z, -STAIR_Z)), ("nam", (STAIR_Z, HALL_Z))):
        boxes.append(span(f"{name}_dong_{part}", x, y, z, "tuong_voi", area, **merged("dong")))
    return boxes + well_barriers(storey, area) + well_railing(storey, area)


def apartment(storey):
    """Căn x03. Sàn căn 203 gác lên tường trệt nên ôm cả ngưỡng cửa; ở các tầng trên, mặt trên
    của tường tầng dưới đã là ngưỡng cửa, sàn căn dừng ở mặt trong tường."""
    area, base, top = f"tang{storey}", base_of(storey), base_of(storey + 1)
    wall, room = "tuong_voi", f"{storey}03"
    y = (base, top)
    x, back, front = APARTMENT_X, APARTMENT_Z, -HALL_Z - WALL
    shell = dict(batch="" if storey == 2 else f"can_{room}")
    floor_y, floor_end = ((base - SLAB, base), -HALL_Z) if storey == 2 else ((base - FINISH, base), front)
    return [
        span(f"san_{room}", (-x, x), floor_y, (back, floor_end), "gach_bong", area),
        span(f"tran_{room}", (-x, x), (top - SLAB, top if top == ROOF else top - FINISH),
             (back, front), wall, area),
        span(f"tuong_{room}_tay", (-x - WALL, -x), y, (back, front), wall, area, **shell),
        span(f"tuong_{room}_dong", (x, x + WALL), y, (back, front), wall, area, **shell),
        span(f"tuong_{room}_sau", (-x - WALL, x + WALL), y, (back - WALL, back), wall, area, **shell),
    ]


def build():
    boxes = ground()
    for storey in FLOORS:
        boxes += floor(storey) + apartment(storey) + stairs(storey, f"tang{storey}")
    return boxes + stairs(6, "tang5") + stair_house("tang5")

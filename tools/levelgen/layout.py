"""Mặt bằng khung nhà, ghép từ geometry.py và stairs.py. Đơn vị mét, trục Y hướng lên.

build() trả từng khối rời: test, ước lượng ánh sáng và vật che khuất đều đọc từ đó. Việc gộp
các khối nhìn thấy thành ít lưới chỉ làm lúc ghi file, theo Box.batch.
"""
import re

# Các file khác lấy mọi kích thước qua layout.
from .geometry import (ALLEY_BACK, ALLEY_END, ALLEY_X, APARTMENT_X, APARTMENT_Z, AREAS, BARRIER_HEIGHT, BLOCKS, DOOR_HEIGHT,  # noqa: F401
                       DOOR_PROUD, DOOR_WIDTH, FINISH, FLOOR_2, FLOOR_3, FLOOR_4, FLOOR_5, FLOORS,
                       FRONT_HIGH, FRONT_X, GARAGE_BEAMS, GARAGE_DOOR, GARAGE_DOOR_HIGH, GARAGE_HIGH,
                       GARAGE_X, GATE_BAR, GATE_FOLDED, GATE_THICK, GUARD_DOOR, GUARD_HIGH, GUARD_WINDOW,
                       GUARD_WINDOW_Y, GUARD_X, GUARD_Z, HALL_X, HALL_Z, LINING, RAIL_HEIGHT,
                       RISE, ROOF, RUN, SLAB, SPINE_Z, STAIR_X0, STAIR_X1, STAIR_X2, STAIR_Z, STEP_DEPTH,
                       STOREY, WALL, WELL_X, WELL_Z, Box, Gate, base_of, block_of, outer_walls, railing,
                       ring, span, tag)
from .alley import alley
from .changes import cut
from .ground import garage, ground, guard_room
from .roof import roof
from .stairs import stair_house, stairs

# Mỗi khu chưa mở có đúng một cổng, ở chân vế thang đi lên nó: lên tầng nào cũng phải qua đó.
GATES = (
    Gate("cong_hem", "san", "hem", (0, 0, HALL_Z + WALL / 2), 180, 2 * FRONT_X),
    Gate("cong_nha_xe", "tret", "nha_xe", (-HALL_X - WALL / 2, 0, 0), 90, 2 * GARAGE_DOOR),
    *(Gate(f"cong_{area}", f"tang{storey}", area,
           (HALL_X + WALL / 2, base_of(storey), (SPINE_Z + STAIR_Z) / 2), 90, STAIR_Z - SPINE_Z)
      for storey, area in ((2, "tang3"), (3, "tang4"), (4, "tang5"), (5, "san_thuong"))),
)


def doors(storey):
    """Chỗ của các cửa đóng. Không nằm trong build(): cửa thật là món cua_go do dressing đặt.
    Căn x03 để mở nên không có ở đây; tầng trệt có sáu cửa, 101 đến 106."""
    base = base_of(storey)
    y = (base, base + DOOR_HEIGHT)
    half = DOOR_WIDTH / 2
    west = (-HALL_X, -HALL_X + DOOR_PROUD)
    east = (HALL_X - DOOR_PROUD, HALL_X)
    north = (-HALL_Z, -HALL_Z + DOOR_PROUD)
    south = (HALL_Z - DOOR_PROUD, HALL_Z)
    along = lambda middle: (middle - half, middle + half)
    if storey == 1:
        places = {1: (west, along(3.6)), 2: (west, along(-3.6)), 3: (along(-1.7), north),
                  4: (along(5.2), north), 5: (east, along(-3.8)), 6: (east, along(3.8))}
    else:
        places = {1: (west, along(-2)), 2: (west, along(2)), 4: (along(5), north),
                  5: (along(-4), south), 6: (along(0), south), 7: (along(4), south)}
    return [span(f"cua_{storey * 100 + n}", x, y, z, "go_cua", "tret" if storey == 1 else f"tang{storey}",
                 collide=False) for n, (x, z) in places.items()]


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


def floor(storey):
    """Hành lang quanh giếng trời của một tầng: sàn, trần, tường có ô cửa x03 và lối cầu thang."""
    area, base, top = f"tang{storey}", base_of(storey), base_of(storey + 1)
    y, name = (base, top), f"tuong_tang{storey}"

    def merged(side):
        return dict(batch=f"{name}_{side}")

    ceiling = (top - SLAB, top - FINISH)            # chừa chỗ cho lớp mặt sàn của tầng trên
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
        if top == ROOF:                 # lớp mặt mái phủ qua đỉnh tường này, vì mái căn 503 cũng đi được
            height = (height[0], top - FINISH)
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
    shell = dict(batch=f"can_{room}")
    floor_y, floor_end = ((base - SLAB, base), -HALL_Z) if storey == 2 else ((base - FINISH, base), front)
    return [
        span(f"san_{room}", (-x, x), floor_y, (back, floor_end), "gach_bong", area),
        span(f"tran_{room}", (-x, x), (top - SLAB, top - FINISH),
             (back, front), wall, area, **shell),
        span(f"tuong_{room}_tay", (-x - WALL, -x), y, (back, front), wall, area, **shell),
        span(f"tuong_{room}_dong", (x, x + WALL), y, (back, front), wall, area, **shell),
        span(f"tuong_{room}_sau", (-x - WALL, x + WALL), y, (back - WALL, back), wall, area, **shell),
    ]


def build():
    boxes = ground() + guard_room() + garage() + alley()
    for storey in FLOORS:
        boxes += floor(storey) + apartment(storey) + stairs(storey, f"tang{storey}")
    boxes += stairs(6, "tang5") + stair_house("tang5")
    return list(openings(cut(boxes))) + roof() + well_railing(6, "san_thuong") + well_barriers(6, "san_thuong")


def openings(boxes):
    """Cắt sau các hốc 404, 504. Tấm bịt rời, không gộp và không che khuất."""
    for box in boxes:
        south = re.fullmatch(r"tuong_tang\d_nam", box.name)
        if not (south or box.name == "tuong_tret_bac_giua" or box.name.endswith("_bac_phai")
                and box.name.startswith("tuong_tang")):
            yield box
            continue
        x, y, z = [(round(c - s / 2, 6), round(c + s / 2, 6)) for c, s in zip(box.center, box.size)]
        left, right, high = (3.55, 4.45, DOOR_HEIGHT) if south else (1.05, 2.15, 2.12)
        top = y[0] + high
        for suffix, width, height in (("", (x[0], left), y), ("_cuoi", (right, x[1]), y),
                                      ("_da", (left, right), (top, y[1]))):
            yield span(box.name + suffix, width, height, z, box.material, box.area, batch=box.batch or box.name)
        # Mặt ngoài liền tường, lùi mặt trong tránh trùng lưng cửa.
        depth = (6.01, 6.2) if south else (-6.2, -6.01)
        yield span(f"chan_bit_{box.area[4:]}07" if south else f"chan_bit_thang_{box.area}", (left, right), (y[0], top),
                   depth, box.material, box.area)

"""Mặt bằng khung nhà. Đơn vị mét, trục Y hướng lên.

Tường nằm ngoài kích thước lọt lòng; các khối đặt sát nhau, không lồng vào nhau,
để không có hai mặt trùng nhau gây nhấp nháy.
"""
import math
from dataclasses import dataclass

STOREY = 3.4
FLOOR_2 = STOREY
FLOOR_3 = 2 * STOREY
SLAB = 0.2
FINISH = 0.05                       # lớp gạch trên sàn tầng 2
WALL = 0.2
WELL_X, WELL_Z = 5.0, 4.0           # nửa cạnh giếng trời
HALL_X, HALL_Z = 7.0, 6.0           # nửa cạnh mép ngoài hành lang
RAIL_HEIGHT = 1.1
BARRIER_HEIGHT = 1.4

STEPS_PER_FLIGHT = 10
RISE, RUN = 0.17, 0.28
STEP_DEPTH = 2 * RISE               # khối bậc dày hai nhịp để nhìn ngang vẫn liền
STAIR_X0, STAIR_X1, STAIR_X2 = HALL_X, 9.8, 11.2
STAIR_Z, SPINE_Z = 1.5, 0.1
RAMP_THICKNESS = 0.1

APARTMENT_X, APARTMENT_Z = 3.0, -13.0     # căn 203: nửa bề ngang, mặt trong tường sau

DOOR_WIDTH, DOOR_HEIGHT, DOOR_PROUD = 0.9, 2.1, 0.06


@dataclass
class Box:
    name: str
    center: tuple
    size: tuple
    material: str
    area: str                       # "tang2" hoặc "san"
    collide: bool = True
    visible: bool = True
    rot_z: float = 0.0              # độ, quanh trục Z


def span(name, x, y, z, material, area, **flags):
    """Khối không xoay, cho bằng hai đầu trên mỗi trục."""
    ends = (x, y, z)
    return Box(name,
               tuple(round((a + b) / 2, 6) for a, b in ends),
               tuple(round(b - a, 6) for a, b in ends),
               material, area, **flags)


def ring(name, y, material, area, **flags):
    """Vành hành lang quanh giếng trời, ghép từ 4 khối."""
    strips = {
        "bac": ((-HALL_X, HALL_X), (-HALL_Z, -WELL_Z)),
        "nam": ((-HALL_X, HALL_X), (WELL_Z, HALL_Z)),
        "tay": ((-HALL_X, -WELL_X), (-WELL_Z, WELL_Z)),
        "dong": ((WELL_X, HALL_X), (-WELL_Z, WELL_Z)),
    }
    return [span(f"{name}_{side}", x, y, z, material, area, **flags)
            for side, (x, z) in strips.items()]


def outer_walls(name, y, area, sides=("bac", "nam", "tay", "dong"), **flags):
    """Tường bao ngoài hành lang; tường bắc và nam ôm luôn bốn góc."""
    across = (-HALL_X - WALL, HALL_X + WALL)
    along = (-HALL_Z, HALL_Z)
    walls = {
        "bac": (across, (-HALL_Z - WALL, -HALL_Z)),
        "nam": (across, (HALL_Z, HALL_Z + WALL)),
        "tay": ((-HALL_X - WALL, -HALL_X), along),
        "dong": ((HALL_X, HALL_X + WALL), along),
    }
    return [span(f"{name}_{side}", walls[side][0], y, walls[side][1],
                 "tuong_voi", area, **flags) for side in sides]


def doors(storey):
    """Cửa đóng: tấm gỗ nhô ra khỏi mặt tường.

    Tầng 2 chỉ lấy vị trí từ đây: cửa thật ở đó là món cua_go do dressing.py đặt."""
    base = storey * STOREY - STOREY
    y = (base, base + DOOR_HEIGHT)
    half = DOOR_WIDTH / 2
    west = (-HALL_X, -HALL_X + DOOR_PROUD)
    north = (-HALL_Z, -HALL_Z + DOOR_PROUD)
    south = (HALL_Z - DOOR_PROUD, HALL_Z)
    places = {
        201: (west, (-2 - half, -2 + half)),
        202: (west, (2 - half, 2 + half)),
        204: ((5 - half, 5 + half), north),
        205: ((-4 - half, -4 + half), south),
        206: ((-half, half), south),
        207: ((4 - half, 4 + half), south),
    }
    if storey != 2:                     # tầng 2 thì căn 203 để mở
        places[203] = ((-half, half), north)
    return [span(f"cua_{storey * 100 + n % 100}", x, y, z,
                 "go_cua", "tang2", collide=False) for n, (x, z) in places.items()]


def railing(name, start, end, base, *, corners=True):
    """Lan can nhìn thấy (trụ và hai tay vịn) dọc một đoạn thẳng theo X hoặc Z.

    Chỉ để nhìn; việc chặn người là của các tấm chắn ẩn.
    """
    axis = 0 if start[1] == end[1] else 1
    a, b, across = start[axis], end[axis], start[1 - axis]
    def piece(label, along, y, half_across):
        side = (across - half_across, across + half_across)
        x, z = (along, side) if axis == 0 else (side, along)
        return span(f"{name}_{label}", x, y, z, "sat_son", "tang2", collide=False)

    boxes = []
    for label, low, high, half in (("tay_vin", RAIL_HEIGHT - 0.06, RAIL_HEIGHT, 0.03),
                                   ("thanh_giua", 0.5, 0.54, 0.02)):
        # ở góc: cạnh dọc X ôm góc, cạnh dọc Z lùi vào để không chồng nhau
        grow = half if corners else -half
        ends = (a - grow, b + grow) if axis == 0 else (a + half, b - half)
        boxes.append(piece(label, ends, (base + low, base + high), half))
    count = max(1, round(b - a))
    posts = [a + (b - a) * i / count for i in range(count + 1)]
    if not corners:
        posts = posts[1:-1]
    for i, p in enumerate(posts):
        boxes.append(piece(f"tru_{i}", (p - 0.025, p + 0.025),
                           (base, base + RAIL_HEIGHT - 0.06), 0.025))
    return boxes


def well_railing(storey):
    base = storey * STOREY - STOREY
    name = f"lc_tang{storey}"
    return [
        *railing(f"{name}_bac", (-WELL_X, -WELL_Z), (WELL_X, -WELL_Z), base),
        *railing(f"{name}_nam", (-WELL_X, WELL_Z), (WELL_X, WELL_Z), base),
        *railing(f"{name}_tay", (-WELL_X, -WELL_Z), (-WELL_X, WELL_Z), base, corners=False),
        *railing(f"{name}_dong", (WELL_X, -WELL_Z), (WELL_X, WELL_Z), base, corners=False),
    ]


def well_barriers():
    y = (FLOOR_2, FLOOR_2 + BARRIER_HEIGHT)
    t = 0.05
    flags = dict(visible=False)
    boxes = [span(f"chan_gieng_{side}", (-WELL_X, WELL_X), y, (z - t, z + t),
                  "sat_son", "tang2", **flags)
             for side, z in (("bac", -WELL_Z), ("nam", WELL_Z))]
    boxes += [span(f"chan_gieng_{side}", (x - t, x + t), y, (-WELL_Z, WELL_Z),
                   "sat_son", "tang2", **flags)
              for side, x in (("tay", -WELL_X), ("dong", WELL_X))]
    return boxes


def ground():
    y = (-SLAB, 0)
    boxes = ring("san_tret", y, "gach_bong", "san")
    boxes.append(span("san_trong", (-WELL_X, WELL_X), y, (-WELL_Z, WELL_Z),
                      "xi_mang_uot", "san"))
    boxes += outer_walls("tuong_tret", (0, FLOOR_2), "san", sides=("nam", "tay"))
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
            ("tuong_tret_dong_gam", FLOOR_2 - STEP_DEPTH, (-STAIR_Z, -SPINE_Z)),
            ("tuong_tret_dong_nam", FLOOR_2, (STAIR_Z, HALL_Z))):
        boxes.append(span(name, x, (0, height), z, "tuong_voi", "san"))
    boxes.append(span("cong", (-1.2, 1.2), (0, 2.6), (HALL_Z - 0.08, HALL_Z), "sat_son", "san"))
    return boxes


def floor_2():
    core = (FLOOR_2 - SLAB, FLOOR_2 - FINISH)
    boxes = ring("san_tang2", (FLOOR_2 - FINISH, FLOOR_2), "gach_bong", "tang2")
    boxes += ring("tran_tret", core, "tuong_voi", "tang2")   # trần của tầng trệt
    y = (FLOOR_2, FLOOR_3)
    boxes += outer_walls("tuong_tang2", y, "tang2", sides=("nam", "tay"))

    # Tường bắc có ô cửa 203.
    z = (-HALL_Z - WALL, -HALL_Z)
    half = DOOR_WIDTH / 2
    for name, x, height in (
            ("tuong_tang2_bac_trai", (-HALL_X - WALL, -half), y),
            ("tuong_tang2_bac_phai", (half, HALL_X + WALL), y),
            ("tuong_tang2_bac_tren_cua", (-half, half), (FLOOR_2 + DOOR_HEIGHT, FLOOR_3))):
        boxes.append(span(name, x, height, z, "tuong_voi", "tang2"))

    # Tường đông mở ra cầu thang.
    x = (HALL_X, HALL_X + WALL)
    boxes.append(span("tuong_tang2_dong_bac", x, y, (-HALL_Z, -STAIR_Z), "tuong_voi", "tang2"))
    boxes.append(span("tuong_tang2_dong_nam", x, y, (STAIR_Z, HALL_Z), "tuong_voi", "tang2"))
    return boxes + well_barriers() + well_railing(2)


def apartment_203():
    wall = "tuong_voi"
    y = (FLOOR_2, FLOOR_3)
    x, back = APARTMENT_X, APARTMENT_Z
    front = -HALL_Z - WALL
    return [
        span("san_203", (-x, x), (FLOOR_2 - SLAB, FLOOR_2), (back, -HALL_Z),
             "gach_bong", "tang2"),
        span("tran_203", (-x, x), (FLOOR_3 - SLAB, FLOOR_3), (back, front), wall, "tang2"),
        span("tuong_203_tay", (-x - WALL, -x), y, (back, front), wall, "tang2"),
        span("tuong_203_dong", (x, x + WALL), y, (back, front), wall, "tang2"),
        span("tuong_203_sau", (-x - WALL, x + WALL), y, (back - WALL, back), wall, "tang2"),
    ]


def ramp(name, x0, y0, x1, y1, z):
    """Mặt dốc ẩn: mặt trên đi đúng từ (x0, y0) tới (x1, y1), với x0 < x1."""
    run, rise = x1 - x0, y1 - y0
    tilt = math.atan2(rise, run)
    # tâm khối = trung điểm mặt trên, lùi nửa bề dày theo pháp tuyến
    center = ((x0 + x1) / 2 + math.sin(tilt) * RAMP_THICKNESS / 2,
              (y0 + y1) / 2 - math.cos(tilt) * RAMP_THICKNESS / 2,
              (z[0] + z[1]) / 2)
    return Box(name, tuple(round(c, 6) for c in center),
               (round(math.hypot(run, rise), 6), RAMP_THICKNESS, round(z[1] - z[0], 6)),
               "xi_mang", "tang2", visible=False, rot_z=round(math.degrees(tilt), 6))


def stairs():
    mid = FLOOR_2 / 2
    flight_1, flight_2 = (SPINE_Z, STAIR_Z), (-STAIR_Z, -SPINE_Z)
    boxes = []
    for i in range(2 * STEPS_PER_FLIGHT):
        upper, k = divmod(i, STEPS_PER_FLIGHT)
        if upper:           # vế 2 đi ngược về phía tây
            x, z = (STAIR_X1 - (k + 1) * RUN, STAIR_X1 - k * RUN), flight_2
        else:
            x, z = (STAIR_X0 + k * RUN, STAIR_X0 + (k + 1) * RUN), flight_1
        top = (i + 1) * RISE
        boxes.append(span(f"bac_{i + 1:02d}", x, (max(0, top - STEP_DEPTH), top), z,
                          "xi_mang", "tang2", collide=False))
    boxes.append(ramp("doc_1", STAIR_X0, 0, STAIR_X1, mid, flight_1))
    boxes.append(ramp("doc_2", STAIR_X0, FLOOR_2, STAIR_X1, mid, flight_2))

    both = (-STAIR_Z, STAIR_Z)
    inner_x = (HALL_X + WALL, STAIR_X2)
    walls_y = (0, FLOOR_3)
    boxes += [
        span("chieu_nghi", (STAIR_X1, STAIR_X2), (mid - SLAB, mid), both, "xi_mang", "tang2"),
        span("san_thang", (STAIR_X0, STAIR_X2), (-SLAB, 0), both, "xi_mang", "tang2"),
        span("tran_thang", (STAIR_X0, STAIR_X2), (FLOOR_3 - SLAB, FLOOR_3), both,
             "tuong_voi", "tang2"),
        span("tuong_thang_bac", inner_x, walls_y, (-STAIR_Z - WALL, -STAIR_Z),
             "tuong_voi", "tang2"),
        span("tuong_thang_nam", inner_x, walls_y, (STAIR_Z, STAIR_Z + WALL),
             "tuong_voi", "tang2"),
        span("tuong_thang_cuoi", (STAIR_X2, STAIR_X2 + WALL), walls_y,
             (-STAIR_Z - WALL, STAIR_Z + WALL), "tuong_voi", "tang2"),
        # vách giữa hai vế, không cho bước ngang từ vế trên xuống vế dưới
        span("vach_thang", (STAIR_X0, STAIR_X1), (0, FLOOR_2 + RAIL_HEIGHT),
             (-SPINE_Z, SPINE_Z), "tuong_voi", "tang2"),
        span("chan_cau_thang", (HALL_X, HALL_X + 0.1), (FLOOR_2, FLOOR_2 + BARRIER_HEIGHT),
             flight_1, "sat_son", "tang2", visible=False),
    ]
    rail_x = HALL_X + 0.05
    boxes += railing("lc_thang", (rail_x, SPINE_Z - 0.03), (rail_x, STAIR_Z + 0.03),
                     FLOOR_2, corners=False)
    return boxes


def facades():
    """Tầng 3 đến 5: chỉ là mặt ngoài nhìn từ giếng trời, không va chạm."""
    boxes = []
    for storey in (3, 4, 5):
        base, top = (storey - 1) * STOREY, storey * STOREY
        boxes += outer_walls(f"tuong_tang{storey}", (base, top), "tang2", collide=False)
        # sàn tầng trên; vành trên cùng là mái
        boxes += ring(f"san_tang{storey + 1}", (top - SLAB, top), "tuong_voi", "tang2",
                      collide=False)
        boxes += doors(storey)
        boxes += well_railing(storey)
    # sàn tầng 3, cũng là trần hành lang tầng 2
    boxes += ring("tran_tang2", (FLOOR_3 - SLAB, FLOOR_3), "tuong_voi", "tang2")
    return boxes


def build():
    return ground() + floor_2() + apartment_203() + stairs() + facades()

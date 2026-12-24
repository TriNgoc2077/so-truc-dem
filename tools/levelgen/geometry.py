"""Kích thước chung và các khối cơ bản của khung nhà. Đơn vị mét, trục Y hướng lên.

Tường nằm ngoài kích thước lọt lòng; các khối đặt sát nhau, không lồng vào nhau,
để không có hai mặt trùng nhau gây nhấp nháy.
"""
import math
from dataclasses import dataclass

STOREY = 3.4
FLOORS = (2, 3, 4, 5)               # các tầng có hành lang và căn x03
FLOOR_2, FLOOR_3, FLOOR_4, FLOOR_5, ROOF = (round(STOREY * k, 6) for k in range(1, 6))
SLAB = 0.2
FINISH = 0.05                       # lớp gạch trên sàn các tầng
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

APARTMENT_X, APARTMENT_Z = 3.0, -13.0     # căn x03: nửa bề ngang, mặt trong tường sau

DOOR_WIDTH, DOOR_HEIGHT, DOOR_PROUD = 0.9, 2.1, 0.06

# Mặt trệt. Phòng bảo vệ ở sau tường nam, nhà xe ở sau tường tây; cả hai có mái riêng.
FRONT_X, FRONT_HIGH = 1.2, 2.6              # ô cổng ra hẻm: nửa bề ngang, cao
GUARD_X, GUARD_Z, GUARD_HIGH = (2.7, 6.7), (6.2, 9.2), 2.8
GUARD_DOOR = (2.9, 3.8)
GUARD_WINDOW, GUARD_WINDOW_Y = (4.0, 6.4), (0.85, 2.15)
GARAGE_X, GARAGE_HIGH = -17.0, 2.8          # nhà xe: x từ đây tới mặt ngoài tường tây
GARAGE_DOOR, GARAGE_DOOR_HIGH = 1.0, 2.2    # nửa bề ngang lối vào, cao
GARAGE_BEAMS = (-9.9, -12.9, -15.9)
LINING = 0.05                               # lớp vữa riêng của một khối bake trên tường của khối khác

# Hẻm: chạy từ mặt trước toà nhà về phía nam. Hai bên là nhà phố, cuối hẻm là rào công trường.
ALLEY_X, ALLEY_END = 2.5, 46.0
ALLEY_BACK = 48.0                           # nền còn chạy qua sau rào
HOUSE_DEEP = 5.5

# Khu (cũng là tên file cảnh) -> tên node gốc. build.py báo lỗi nếu có khối thuộc khu lạ.
AREAS = {"san": "San", "tret": "Tret", "tang2": "Tang2", "tang3": "Tang3", "tang4": "Tang4",
         "tang5": "Tang5", "san_thuong": "SanThuong", "nha_xe": "NhaXe", "hem": "Hem"}
# Mỗi khối bake một LightmapGI, chỉ thấy các node cùng nhánh với nó: khối -> các khu trong đó.
# "KhuNha" là node trong main.tscn; khối khác có LightmapGI nằm trong cảnh của chính nó.
BLOCKS = {"KhuNha": ("san", "tret", "tang2", "tang3", "tang4", "tang5", "san_thuong"),
          "NhaXe": ("nha_xe",), "Hem": ("hem",)}


def block_of(area):
    return next(block for block, areas in BLOCKS.items() if area in areas)


def base_of(storey):
    """Độ cao mặt sàn của tầng; tầng trệt là 1, mái là 6."""
    return round((storey - 1) * STOREY, 6)


def tag(storey):
    """Đuôi tên khối: tầng 2 giữ các tên có từ đầu, mức mái là "_mai"."""
    return {2: "", 6: "_mai"}.get(storey, f"_{storey}")


@dataclass
class Box:
    name: str
    center: tuple
    size: tuple
    material: str
    area: str                       # một khoá của AREAS
    collide: bool = True
    visible: bool = True
    rot_z: float = 0.0              # độ, quanh trục Z
    # Các khối nhìn thấy cùng khu, cùng `batch`, cùng vật liệu được ghi thành một lưới (batch.py).
    # Rỗng thì khối là một BoxMesh riêng. Va chạm không bao giờ gộp.
    batch: str = ""
    # Đi cùng visible=False. Chỉ để LightmapGI thấy (chắn ánh trời lọt qua ô trống sang khối bake khác):
    # không camera hay đèn nào vẽ nó, vì `layers = 0`; bộ bake 4.8 chỉ xét gi_mode, visible và UV2.
    bake_only: bool = False


@dataclass(frozen=True)
class Gate:
    """Cổng sắt kéo chắn lối vào `area`. Rộng dọc trục X của nó, xếp lại về phía -X."""
    name: str
    scene: str                      # khu có cảnh chứa cổng
    area: str                       # khu nó mở ra, theo data/anomalies.json
    at: tuple                       # giữa chân ô cổng
    turn: float
    width: float


GATE_THICK, GATE_BAR = 0.1, 2.1     # bề dày và chiều cao khối chắn người
GATE_FOLDED = 0.16                  # phần bề ngang còn lại khi xếp gọn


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


def outer_walls(name, y, area):
    """Tường bao nam và tây của hành lang; tường nam ôm luôn hai góc."""
    return [span(f"{name}_nam", (-HALL_X - WALL, HALL_X + WALL), y, (HALL_Z, HALL_Z + WALL),
                 "tuong_voi", area),
            span(f"{name}_tay", (-HALL_X - WALL, -HALL_X), y, (-HALL_Z, HALL_Z), "tuong_voi", area)]


def railing(name, start, end, base, area, *, corners=True, posts=None):
    """Lan can nhìn thấy (trụ và hai tay vịn) dọc một đoạn thẳng theo X hoặc Z.

    Chỉ để nhìn; việc chặn người là của các tấm chắn ẩn. `posts` là chỗ đặt trụ, không cho
    thì chia đều chừng một mét một trụ.
    """
    axis = 0 if start[1] == end[1] else 1
    a, b, across = start[axis], end[axis], start[1 - axis]

    def piece(label, along, y, half_across):
        side = (across - half_across, across + half_across)
        x, z = (along, side) if axis == 0 else (side, along)
        return span(f"{name}_{label}", x, y, z, "sat_son", area, collide=False, batch=name)

    boxes = []
    for label, low, high, half in (("tay_vin", RAIL_HEIGHT - 0.06, RAIL_HEIGHT, 0.03),
                                   ("thanh_giua", 0.5, 0.54, 0.02)):
        # ở góc: cạnh dọc X ôm góc, cạnh dọc Z lùi vào để không chồng nhau
        grow = half if corners else -half
        ends = (a - grow, b + grow) if axis == 0 else (a + half, b - half)
        boxes.append(piece(label, ends, (base + low, base + high), half))
    if posts is None:
        count = max(1, round(b - a))
        posts = [a + (b - a) * i / count for i in range(count + 1)]
        if not corners:
            posts = posts[1:-1]
    for i, p in enumerate(posts):
        boxes.append(piece(f"tru_{i}", (p - 0.025, p + 0.025),
                           (base, base + RAIL_HEIGHT - 0.06), 0.025))
    return boxes

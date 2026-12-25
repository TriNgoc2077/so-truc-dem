"""Những chỗ khung nhà chừa sẵn cho các mức lấn (src/world/encroachment.gd).

- Hai cửa 404 và 504 hé ra ở mức 2: sau chúng luôn có một hốc tối thật. Lúc đóng, cua_go che kín ô.
- Hành lang bắc tầng 4 dài thêm về phía đông ở mức 3: một mảng tường đông tách riêng để ẩn được, và
  đoạn nối thêm nằm ở cảnh riêng tang4_dai.tscn, có LightmapGI của nó, không thuộc AREAS: building()
  luôn là khu nhà ở mức 0.

Các tầng vẫn dựng giống nhau trong layout.floor(); ở đây chỉ cắt lại vài khối tường sau đó.
"""
from .geometry import (DOOR_HEIGHT, DOOR_WIDTH, FINISH, HALL_X, HALL_Z, LINING, ROOF, SLAB, STAIR_Z, WALL, WELL_Z,
                       base_of, span)

AJAR = {404: 5.0, 504: 5.0}         # số cửa -> giữa cửa theo X; cả hai ở tường bắc
RECESS_X, RECESS_DEEP, SHELL = 0.6, 1.3, 0.1
CAP = 0.3                           # trần hốc dày hơn: nhìn từ mái căn 503 nó là một phòng cơi nới có cửa sổ

RECESS_BACK = round(-HALL_Z - WALL - RECESS_DEEP - SHELL, 6)      # mặt ngoài của hốc, có cửa sổ gắn vào

EXTENSION, ROOT = "tang4_dai", "Tang4Dai"
STOREY = 4
LENGTH = 5.0                        # lọt lòng, tính từ mặt ngoài tường đông
WALL_NAME = "tuong_mo_tang4"        # occlude.py bỏ qua: tường này có lúc không còn


def recess(number):
    """Tường bắc quanh cửa, và hốc tối phía sau."""
    storey, middle = number // 100, AJAR[number]
    area, name, base, top = f"tang{storey}", f"tuong_tang{storey}", base_of(storey), base_of(storey + 1)
    half, wall = DOOR_WIDTH / 2, (-HALL_Z - WALL, -HALL_Z)
    end = top - FINISH if top == ROOF else top
    door = (middle - half, middle + half)
    solid = dict(batch=f"{name}_bac")
    x0, x1 = middle - RECESS_X, middle + RECESS_X
    front, back = wall[0], wall[0] - RECESS_DEEP
    high = (base, base + DOOR_HEIGHT)
    box = lambda part, x, y, z: span(f"hoc_{number}_{part}", x, y, z, "xi_mang_uot", area, collide=False,
                                     batch=f"hoc_{number}")
    return [
        span(f"{name}_bac_phai", (half, door[0]), (base, end), wall, "tuong_voi", area, **solid),
        span(f"{name}_bac_goc", (door[1], HALL_X + WALL), (base, end), wall, "tuong_voi", area, **solid),
        span(f"{name}_bac_tren_{number}", door, (high[1], end), wall, "tuong_voi", area, **solid),
        # người không vào được, còn tia chụp ảnh thì chạm vách hốc hay không cũng vậy
        span(f"chan_cua_{number}", door, high, wall, "go_cua", area, visible=False),
        # lúc bake coi như cửa đóng: hành lang không mất sáng vào hốc, còn trong hốc thì đen
        span(f"che_cua_{number}", door, high, (-HALL_Z - 0.02, -HALL_Z), "go_cua", area,
             collide=False, visible=False, bake_only=True),
        box("san", (x0, x1), (base - SHELL, base), (back, front)),
        box("tran", (x0, x1), (high[1], high[1] + CAP), (back, front)),
        box("tay", (x0 - SHELL, x0), (base - SHELL, high[1] + CAP), (back, front)),
        box("dong", (x1, x1 + SHELL), (base - SHELL, high[1] + CAP), (back, front)),
        box("sau", (x0 - SHELL, x1 + SHELL), (base - SHELL, high[1] + CAP), (back - SHELL, back)),
    ]


def cut(boxes):
    """Khung nhà sau khi chừa chỗ cho các mức lấn."""
    made = []
    for box in boxes:
        ajar = [n for n in AJAR if box.name == f"tuong_tang{n // 100}_bac_phai"]
        if ajar:
            made += recess(ajar[0])
        elif box.name == f"tuong_tang{STOREY}_dong_bac":
            x, y = (HALL_X, HALL_X + WALL), (base_of(STOREY), base_of(STOREY + 1))
            made += [span(box.name, x, y, (-WELL_Z, -STAIR_Z), box.material, box.area, batch=box.batch),
                     span(WALL_NAME, x, y, (-HALL_Z, -WELL_Z), box.material, box.area)]
        else:
            made.append(box)
    return made


def extension():
    """Đoạn hành lang nối thêm. Mặt cắt giống hệt hành lang bắc: rộng 2 m, cùng cao độ sàn và trần."""
    base, top = base_of(STOREY), base_of(STOREY + 1)
    near, start = HALL_X, HALL_X + WALL
    end = start + LENGTH
    north, south = -HALL_Z, -WELL_Z
    y, ceiling = (base, top), top - SLAB
    make = lambda name, *ends, **flags: span(f"dai_{name}", *ends, EXTENSION, **flags)
    trim = dict(collide=False)
    return [
        make("san", (start, end), (base - SLAB, base), (north, south), "gach_bong"),
        make("tran", (start, end), (ceiling, top), (north, south), "tuong_voi"),
        make("tuong_bac", (start, end + WALL), y, (north - WALL, north), "tuong_voi"),
        make("tuong_nam", (start, end + WALL), y, (south, south + WALL), "tuong_voi"),
        make("tuong_cuoi", (end, end + WALL), y, (north, south), "tuong_voi"),
        # Nẹp quanh ô tường mở ra: các mặt cắt của tường cũ bị mảng tường áp vào lúc bake nên đen.
        make("nep_bac", (near, start), (base, ceiling), (north, north + LINING), "tuong_voi", **trim),
        make("nep_nam", (near, start), (base, ceiling), (south - LINING, south), "tuong_voi", **trim),
        make("nep_tren", (near, start), (ceiling - LINING, top), (north + LINING, south - LINING),
             "tuong_voi", **trim),
        # chỉ bộ bake thấy: bịt ô hở, để trời đêm sáng mặt ngoài mà không tràn vào trong
        make("che", (near - 0.02, near), (base - SLAB, top), (north, south), "xi_mang", **trim,
             visible=False, bake_only=True),
        make("nguong", (near, start), (base, base + 0.012), (north + LINING, south - LINING), "gach_bong", **trim),
    ]

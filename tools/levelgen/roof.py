"""Khung sân thượng: lớp mặt mái, tường chắn mái có nắp, và tấm sáng thay bầu trời của giếng trời."""
from .geometry import (APARTMENT_X, APARTMENT_Z, FINISH, HALL_X, HALL_Z, RAIL_HEIGHT, ROOF, STAIR_Z, WALL,
                       WELL_X, WELL_Z, ring, span)

AREA = "san_thuong"
CAP, OVER = 0.06, 0.08              # nắp tường chắn mái: dày, nhô ra mỗi bên


def parapet():
    """Tường chắn quanh mái chính và quanh mái căn 503. Phía đông chừa buồng thang."""
    x, z, a, back = HALL_X, HALL_Z, APARTMENT_X, APARTMENT_Z
    runs = [  # (nhóm, đuôi tên, x, z, có đội trên tường bắc thấp hơn một lớp mặt không)
        ("nam", "", (-x - WALL, x + WALL), (z, z + WALL), False),
        ("tay", "", (-x - WALL, -x), (-z, z), False),
        ("dong", "_bac", (x, x + WALL), (-z, -STAIR_Z - WALL), False),
        ("dong", "_nam", (x, x + WALL), (STAIR_Z + WALL, z), False),
        ("bac", "_trai", (-x - WALL, -a), (-z - WALL, -z), True),
        ("bac", "_phai", (a, x + WALL), (-z - WALL, -z), True),
        ("503", "_tay", (-a - WALL, -a), (back, -z - WALL), False),
        ("503", "_dong", (a, a + WALL), (back, -z - WALL), False),
        ("503", "_sau", (-a - WALL, a + WALL), (back - WALL, back), False),
    ]
    boxes, top = [], ROOF + RAIL_HEIGHT
    for group, tail, across, deep, low in runs:
        name = f"tuong_chan_{group}"
        boxes.append(span(name + tail, across, (ROOF - FINISH * low, top - CAP), deep, "tuong_voi", AREA,
                          batch=name))
        # nắp chỉ nhô ngang, hai đầu cắt bằng tường để các nắp không chồng nhau ở góc
        side = 0 if across[1] - across[0] < 0.3 else 2
        cap = [across, deep]
        cap[side // 2] = (cap[side // 2][0] - OVER, cap[side // 2][1] + OVER)
        ends = 1 - side // 2
        low_end, high_end = cap[ends]
        if group in ("tay", "dong"):            # nằm giữa hai nắp nam và bắc
            low_end += OVER if low_end == -z else 0
            high_end -= OVER if high_end == z else 0
        if group == "503" and tail != "_sau":
            low_end, high_end = low_end + OVER, high_end - OVER
        cap[ends] = (low_end, high_end)
        boxes.append(span(f"nap_chan_{group}{tail}", cap[0], (top - CAP, top), cap[1], "xi_mang", AREA,
                          collide=False, batch=name))
    return boxes


def roof():
    level = (ROOF - FINISH, ROOF)
    boxes = ring("san_mai", level, "xi_mang_uot", AREA)
    boxes.append(span("san_mai_503", (-APARTMENT_X, APARTMENT_X), level, (APARTMENT_Z, -HALL_Z),
                      "xi_mang_uot", AREA))
    # Bầu trời lúc bake (LightmapGI của KhuNha) là trời đêm tối cho mái và tường ngoài. Giếng trời cần
    # sáng hơn nhiều, nên miệng giếng có một tấm sáng: mọi chỗ bên dưới thấy nó y như thấy trời.
    # Tấm tối phía trên giữ ánh sáng đó khỏi hắt lên mái.
    for name, y, material in (("troi_gieng", (ROOF, ROOF + 0.02), "anh_troi"),
                              ("troi_gieng_lung", (ROOF + 0.02, ROOF + 0.04), "xi_mang")):
        boxes.append(span(name, (-WELL_X, WELL_X), y, (-WELL_Z, WELL_Z), material, AREA,
                          collide=False, visible=False, bake_only=True))
    return boxes + parapet()

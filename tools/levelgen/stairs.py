"""Giếng thang phía đông: cùng một cầu thang hai vế, lặp lại từ sân lên mái."""
import math

from .geometry import (HALL_X, RAIL_HEIGHT, BARRIER_HEIGHT, RAMP_THICKNESS, RISE, ROOF, RUN, SLAB,
                       SPINE_Z, STAIR_X0, STAIR_X1, STAIR_X2, STAIR_Z, STEP_DEPTH, STEPS_PER_FLIGHT,
                       STOREY, WALL, Box, base_of, railing, span, tag)

UP, BACK = (SPINE_Z, STAIR_Z), (-STAIR_Z, -SPINE_Z)     # vế 1 đi về đông, vế 2 quay về tây
HOUSE_TOP = ROOF + 2.6              # trần buồng thang trên mái
HOUSE_DOOR = ROOF + 2.1             # mép trên ô cửa ra mái


def ramp(name, x0, y0, x1, y1, z, area):
    """Mặt dốc ẩn: mặt trên đi đúng từ (x0, y0) tới (x1, y1), với x0 < x1."""
    run, rise = x1 - x0, y1 - y0
    tilt = math.atan2(rise, run)
    # tâm khối = trung điểm mặt trên, lùi nửa bề dày theo pháp tuyến
    center = ((x0 + x1) / 2 + math.sin(tilt) * RAMP_THICKNESS / 2,
              (y0 + y1) / 2 - math.cos(tilt) * RAMP_THICKNESS / 2,
              (z[0] + z[1]) / 2)
    return Box(name, tuple(round(c, 6) for c in center),
               (round(math.hypot(run, rise), 6), RAMP_THICKNESS, round(z[1] - z[0], 6)),
               "xi_mang", area, visible=False, rot_z=round(math.degrees(tilt), 6))


def treads(storey, area):
    """Bậc nhìn thấy, bám quanh mặt dốc ẩn: mọi cổ bậc cao đúng RISE, mặt bậc lệch mặt dốc
    không quá nửa nhịp. Muốn vậy bậc đầu và bậc cuối mỗi vế chỉ sâu nửa bậc."""
    low, name = base_of(storey - 1), f"bac{tag(storey)}"
    boxes = []
    for flight, z in enumerate((UP, BACK)):
        start = low + flight * STOREY / 2
        for k in range(STEPS_PER_FLIGHT + 1):
            if storey == 2 and not flight and not k:
                continue                        # chân thang ở sân: nằm trong san_thang
            near, far = ((max(0, k - 0.5) * RUN), min(STEPS_PER_FLIGHT, k + 0.5) * RUN)
            x = (STAIR_X1 - far, STAIR_X1 - near) if flight else (STAIR_X0 + near, STAIR_X0 + far)
            top = start + k * RISE
            deep = STEP_DEPTH + (RISE if flight and k == STEPS_PER_FLIGHT else 0)
            boxes.append(span(f"{name}_{len(boxes) + 1:02d}", x, (max(0, top - deep), top), z,
                              "xi_mang", area, collide=False, batch=f"thang{tag(storey)}"))
    return boxes


def stairs(storey, area):
    """Hai vế từ tầng dưới lên `storey`, và vách giếng thang của tầng đó (2 đến 6, 6 là mái)."""
    low, high, end = base_of(storey - 1), base_of(storey), tag(storey)
    mid = (low + high) / 2
    both = (-STAIR_Z, STAIR_Z)
    top = HOUSE_TOP if high == ROOF else high + STOREY
    walls_y = (0 if storey == 2 else high, top)
    inner_x = (HALL_X + WALL, STAIR_X2)
    shell = dict(batch="" if storey == 2 else f"gieng_thang{end}")
    boxes = treads(storey, area) + [
        ramp(f"doc{end}_1", STAIR_X0, low, STAIR_X1, mid, UP, area),
        ramp(f"doc{end}_2", STAIR_X0, high, STAIR_X1, mid, BACK, area),
        span(f"chieu_nghi{end}", (STAIR_X1, STAIR_X2), (mid - SLAB, mid), both, "xi_mang", area),
        span(f"tuong_thang_bac{end}", inner_x, walls_y, (-STAIR_Z - WALL, -STAIR_Z),
             "tuong_voi", area, **shell),
        span(f"tuong_thang_nam{end}", inner_x, walls_y, (STAIR_Z, STAIR_Z + WALL),
             "tuong_voi", area, **shell),
        span(f"tuong_thang_cuoi{end}", (STAIR_X2, STAIR_X2 + WALL), walls_y,
             (-STAIR_Z - WALL, STAIR_Z + WALL), "tuong_voi", area, **shell),
        # vách giữa hai vế, không cho bước ngang từ vế trên xuống vế dưới
        span(f"vach_thang{end}", (STAIR_X0, STAIR_X1),
             (0 if storey == 2 else low + RAIL_HEIGHT, high + RAIL_HEIGHT),
             (-SPINE_Z, SPINE_Z), "tuong_voi", area, **shell),
    ]
    if storey == 2:
        boxes.append(span("san_thang", (STAIR_X0, STAIR_X2), (-SLAB, 0), both, "xi_mang", area))
    return boxes


def stair_house(area):
    """Buồng thang trên mái: vế cuối tới sát cửa `cua_mai`, vế kia có lan can để không hụt xuống.

    `cua_mai*` là cửa sắt khoá tạm, sân thượng (2C) thay nó bằng cổng của khu. Ô trống phía trên
    lan can nhìn ra mái."""
    x = (HALL_X, HALL_X + WALL)
    front = dict(batch="buong_thang")
    boxes = [
        span("tuong_mai_bac", x, (ROOF, HOUSE_TOP), (-STAIR_Z - WALL, -STAIR_Z), "tuong_voi", area,
             **front),
        span("tuong_mai_nam", x, (ROOF, HOUSE_TOP), (STAIR_Z, STAIR_Z + WALL), "tuong_voi", area,
             **front),
        span("tuong_mai_tren_cua", x, (HOUSE_DOOR, HOUSE_TOP), (-STAIR_Z, STAIR_Z), "tuong_voi",
             area, **front),
        span("tuong_mai_giua", x, (ROOF + RAIL_HEIGHT, HOUSE_DOOR), (-SPINE_Z, SPINE_Z),
             "tuong_voi", area, **front),
        span("tran_buong_thang", (HALL_X, STAIR_X2 + WALL), (HOUSE_TOP, HOUSE_TOP + SLAB),
             (-STAIR_Z - WALL, STAIR_Z + WALL), "tuong_voi", area),
        span("cua_mai", (HALL_X + 0.07, HALL_X + 0.11), (ROOF, HOUSE_DOOR), BACK, "sat_son", area,
             batch="cua_mai"),
        span("chan_cau_thang", (HALL_X, HALL_X + 0.1), (ROOF, ROOF + BARRIER_HEIGHT), UP,
             "sat_son", area, visible=False),
    ]
    middle = sum(BACK) / 2
    for k, (y, z) in enumerate((
            ((0.08, 0.14), (-1.46, -0.14)), ((1.02, 1.08), (-1.46, -0.14)),
            ((1.98, 2.04), (-1.46, -0.14)),                         # ba nẹp ngang
            ((0.16, 1.00), (middle - 0.02, middle + 0.02)),         # khe giữa hai cánh
            ((1.10, 1.96), (middle - 0.02, middle + 0.02)))):
        boxes.append(span(f"cua_mai_nep_{k + 1}", (HALL_X + 0.11, HALL_X + 0.13),
                          tuple(ROOF + v for v in y), z, "sat_son", area, collide=False,
                          batch="cua_mai"))
    rail_x = HALL_X + 0.05
    return boxes + railing("lc_thang", (rail_x, SPINE_Z - 0.03), (rail_x, STAIR_Z + 0.03), ROOF, area,
                           corners=False, posts=(SPINE_Z + 0.025, (SPINE_Z + STAIR_Z) / 2,
                                                 STAIR_Z - 0.025))
